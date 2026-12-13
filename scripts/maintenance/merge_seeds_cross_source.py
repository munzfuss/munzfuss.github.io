#!/usr/bin/env python3
"""V2 Phase 3.2 — cross-source merge of per-resource seeds into one
unified seed entry per physical coin.

Input  : data/v2/seed/<source>/<entity>.yml         (per-resource seeds)
Output : data/v2/seed_unified/<entity>.yml          (cross-source merged)
         data/v2/match_uncertainty/<entity>.yml     (gitignored — low-confidence)

Per docs/V2_PIPELINE.md §5.2, the matcher applies a strict-primary +
loose-fallback signal hierarchy:

  PRIMARY (all must match for confident auto-merge):
    1. Metal — with billon/silver normalisation when fineness < 0.5
    2. Nominal — verbatim string equality after period-spelling normalise
    3. Catalog index chain — refs cross-checked respecting scopes:
         KM restarts per Krause volume (use entity context)
         Hede restarts per ruler (use catalog.hede_volume)
         Sieg, Schou, Lange, Galster, MB also per-author/per-volume
    4. Ruler — canonical-form equality

  FALLBACK (loose — break ties, never sole signal):
    5. Year-range overlap (≥1 year)
    6. Fineness within ±5 %
    7. Mint overlap

Decisions:
  - All 4 primary match + ≥1 fallback consistent + 0 fallback inconsistent
      → confident auto-merge
  - All primary match + fallback disagrees (e.g. weights inconsistent)
      → low-confidence (surface for curator)
  - ≥3 primary match + remaining primary missing-not-disagreeing
      → low-confidence candidate
  - Primary mismatch → no_match

Curator decision surfaces:
  - data/v2/merge_decisions/<entity>.yml   (committed; authoritative)
      merges: list of {members: [seed_ids], reason: "..."}
      no_merges: list of {members: [seed_a, seed_b], reason: "..."}
  - data/v2/match_uncertainty/<entity>.yml (gitignored; diagnostic only)

Idempotent — fresh re-runs on unchanged input produce zero file changes
(deterministic id ordering + sorted output).

Unified entry id rule (V2_PIPELINE.md §5.2 authority-based):
  Priority order for source-id prefixes: dk-hede- > dk-galster- >
  dk-bruun- > dk-numista- > ngc- > dk-numismaster-. The unified entry's id
  is `unified-<top-authority-member-id>`. Prefix prevents collision
  with the seed-side id; remains readable for debugging.

Usage:
  scripts/maintenance/merge_seeds_cross_source.py --dry-run    # report only
  scripts/maintenance/merge_seeds_cross_source.py --apply      # write outputs
  scripts/maintenance/merge_seeds_cross_source.py --entity X   # one entity
"""

from __future__ import annotations

import argparse
import gc
import multiprocessing as mp
import os
import pickle
import re
import sys
from collections import Counter, defaultdict
from datetime import date
from functools import lru_cache
from pathlib import Path

import yaml

# libyaml's C loader — same documents as SafeLoader, ~6x faster; parsing was
# ~98 % of a merge run (measured 2026-10-08).
_FASTLOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


def _fast_load(text):
    # Through the cross-run parse cache (lib/yaml_cache.py): same document,
    # unpickled when this exact text was parsed before.
    from lib import yaml_cache
    return yaml_cache.load(text)

# Ensure `scripts/` is on sys.path so `from lib.nominal_synonyms ...`
# below resolves regardless of how the script is invoked (direct
# `python scripts/maintenance/merge_seeds_cross_source.py` puts only
# `scripts/maintenance/` on the default path).
_SCRIPTS_DIR = str(Path(__file__).resolve().parent.parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from lib.mint_registry import strip_mint_suffix as _strip_mint_suffix  # noqa: E402
from lib.weight_range import collect_fineness_traces, collect_weight_ranges  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
V2_SEED = ROOT / "data" / "v2" / "seed"
V2_SEED_UNIFIED = ROOT / "data" / "v2" / "seed_unified"
V2_MERGE_DECISIONS = ROOT / "data" / "v2" / "merge_decisions"
V2_ATTRIBUTIONS = ROOT / "data" / "v2" / "attributions"
V2_MATCH_UNCERTAINTY = ROOT / "data" / "v2" / "match_uncertainty"
V2_EXCLUSIONS = ROOT / "data" / "v2" / "exclusions"


def _excluded_seed_ids() -> set[str]:
    """Seed ids excluded with `scope: member` in data/v2/exclusions/*.yml.
    The merger keeps each one a SINGLETON (UnionFind.isolated), so the record
    leaves the class it had joined (on nominal + ruler + mint alone, say) and
    absorb drops the singleton by its own id. Plain exclusions (no scope) keep
    the old meaning — the whole coin the seed belongs to is removed — because
    earlier curator decisions rely on it: isolating them surfaced 5 coins the
    curator had removed and dropped 3 finals (measured 2026-10-16).

    Read once per run (the files do not change during it; every entity used
    to re-parse them, ~0.5 s each); each call returns a fresh set."""
    global _EXCLUDED_SEED_IDS
    if _EXCLUDED_SEED_IDS is None:
        _EXCLUDED_SEED_IDS = frozenset(_read_excluded_seed_ids())
    return set(_EXCLUDED_SEED_IDS)


_EXCLUDED_SEED_IDS: frozenset | None = None


_ALL_EXCLUDED_SEED_IDS: frozenset | None = None


def _all_excluded_seed_ids() -> frozenset:
    """EVERY seed id named in data/v2/exclusions/*.yml, plain exclusions
    included. A plain exclusion removes the whole coin its seed belongs to, so
    the Hede-base rule must never pull such a seed into a real class: absorb
    would then drop the real coin with it (an off-strike joined to its
    mother coin's Hede group, say). Curator 2026-11-07."""
    global _ALL_EXCLUDED_SEED_IDS
    if _ALL_EXCLUDED_SEED_IDS is None:
        out: set[str] = set()
        if V2_EXCLUSIONS.exists():
            for f in sorted(V2_EXCLUSIONS.glob("*.yml")):
                doc = yaml.safe_load(f.read_text()) or {}
                for e in doc.get("exclusions") or []:
                    if isinstance(e, dict) and e.get("id"):
                        out.add(str(e["id"]))
        _ALL_EXCLUDED_SEED_IDS = frozenset(out)
    return _ALL_EXCLUDED_SEED_IDS


def _read_excluded_seed_ids() -> set[str]:
    out: set[str] = set()
    if not V2_EXCLUSIONS.exists():
        return out
    for f in sorted(V2_EXCLUSIONS.glob("*.yml")):
        doc = yaml.safe_load(f.read_text()) or {}
        for e in doc.get("exclusions") or []:
            # An undocumented stub is isolated too (2026-10-17): it carries
            # nothing — no index, no weight, no photo — so whatever it joins
            # is someone else's coin, and the plain-exclusion meaning («drop
            # the whole coin») then deleted a real record (KMM 533276,
            # Schou 187-190) that had matched the stub on nominal + ruler.
            if isinstance(e, dict) and e.get("id") and (
                    e.get("scope") == "member"
                    or e.get("category") == "undocumented_stub"):
                out.add(str(e["id"]))
    return out


# ---------------------------------------------------------------------------
# cf-form + unlisted detection — user policy 2026-05-18
# ---------------------------------------------------------------------------
# «cf. X» refs point at a similar OTHER coin, not at this entry's own
# catalogue index. «X-unlisted» is a negative claim («this coin is NOT
# in catalogue X»). Neither belongs in catalog columns. Filter at
# ingest in _deep_merge_catalog so future seeds carrying either shape
# (e.g. Bruun harvester reading Stack's-Bowers «Fr-cf. 3089» / Lange's
# «KM-unlisted») don't re-introduce them.
_SCALAR_CF_RE = re.compile(r"^\s*(?:cf\.?\s*\S|unlisted\s*$)", re.IGNORECASE)
_OTHERS_CF_RE = re.compile(
    r"^\s*[A-Za-zÄÖÜäöüß][\w./\- ]*?(?:[-\s]+cf\.?(?:\s|\d)|[-\s]+unlisted\b)",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# Authority order — V2_PIPELINE.md §5.2 choice (a) confirmed by user
# ---------------------------------------------------------------------------

_ID_AUTHORITY_ORDER = [
    "dk-hede-",          # Hede 1971 (primary scholarly DK)
    "dk-galster-",       # Galster (pre-1541 specialist catalogue)
    "dk-bruun-",         # Stack's Bowers Bruun auction
    "dk-numista-",       # community Numista
    # NGC World Coin Price Guide — the live custodian of the Krause-Mishler
    # catalogue after NumisMaster went offline (docs/SOURCES.md §1.4); above
    # our frozen 2026-05 NumisMaster snapshot.
    "ngc-",
    "dk-numismaster-",   # Krause-Mishler, frozen 2026-05 snapshot
]


# The score each prefix carries. The absolute values matter, not only the
# order: `_thin_line_consensus_metal` adds them up as vote weights against the
# floor weight 1 of an unlisted source, so a reorder must be measured on every
# final (deriving the scores from list positions once flipped silver/billon in
# classes with no member of the moved source). Order, curator 2026-11-09:
# Hede > Galster > Bruun > Numista > NGC > NumisMaster.
_ID_AUTHORITY_SCORE = {
    "dk-hede-": 6,
    "dk-galster-": 5.5,
    "dk-bruun-": 5,
    "dk-numista-": 4.5,
    "ngc-": 4,
    "dk-numismaster-": 3,
}
assert list(_ID_AUTHORITY_SCORE) == _ID_AUTHORITY_ORDER


def _authority_score(coin_id: str) -> float:
    """Higher = more authority. Used to choose unified id."""
    if not coin_id:
        return -1
    for prefix in _ID_AUTHORITY_ORDER:
        if coin_id.startswith(prefix):
            return _ID_AUTHORITY_SCORE[prefix]
    return 0


# ---------------------------------------------------------------------------
# Catalog-ref scoping
# ---------------------------------------------------------------------------
#
# User-confirmed (chat 2026-05-18):
#   «KM різних локацій стартують з 1 (Ш-Г vs данія, наприклад) і тому може
#    бути клеш, внутрішньо треба розрізняти це КМ данії чи КМ Ш-Г.
#    Хеде теж клешить але per ruler — Хеде#1 рулера_1 і Хеде#1 рулера_2
#    це різні монети, як і KM-DK# 1 ≠ KM-SH# 1.»
#
# Within-entity matching: per-entity loop isolates KM volumes naturally
# (danish_realm coins compare only among themselves; royal_holstein
# coins likewise). But two failure modes survive within ONE entity:
#
#   1. Mixing bare-form `catalog.km: '75'` with dict-form
#      `catalog.km: {dk: '75'}` inside one entity. Same physical KM but
#      different dict-keys (`km` vs `km/dk`) → false no_overlap.
#      FIX: entity-aware register inference — translate bare KM to
#      `km/<inferred_register>` based on entity's natural Krause volume.
#
#   2. Bare-form `catalog.hede: '156'` (no `hede_volume`) within one
#      entity that spans multiple rulers. Christian IV's Hede-156 and
#      Frederik III's Hede-156 would false-match on bare key.
#      FIX: ruler-aware scoping — when `hede_volume` is absent, derive
#      scope from the coin's `ruler` field (normalised). Always present
#      from any non-trivial source; if both sides lack ruler too, fall
#      back to bare `hede` key (still risky but rare in practice).

from lib.km_registers import ENTITY_TO_KM_REGISTER as _ENTITY_TO_KM_REGISTER  # noqa: E402


# ---------------------------------------------------------------------------
# Field normalisation
# ---------------------------------------------------------------------------


# One type struck in copper and in lead (Hede C5 132-135, Christiansstad):
# a record carrying `copper_lead` agrees with a copper record and with a lead
# record, and a class holding both metals carries `copper_lead` (curator
# 2026-11-07). Copper against lead on their own stays a disagreement.
_COPPER_LEAD = frozenset({"copper", "lead", "copper_lead"})


def _copper_lead_compatible(a, b) -> bool:
    return "copper_lead" in (a, b) and {a, b} <= _COPPER_LEAD


def _normalise_metal(metal, fineness):
    """billon/silver collapse when fineness < 0.5 (per §5.2 primary rule 1)."""
    if metal is None:
        return None
    m = str(metal).lower()
    # Pull a representative fineness value
    f_val = None
    if isinstance(fineness, (int, float)):
        f_val = float(fineness)
    elif isinstance(fineness, list):
        vals = [
            e.get("value") for e in fineness
            if isinstance(e, dict) and isinstance(e.get("value"), (int, float))
        ]
        if vals:
            f_val = min(vals)
    if m == "silver" and f_val is not None and f_val < 0.5:
        return "billon"
    # a type assayed on both sides of 50 % Ag compares as billon: against
    # silver that is the billon/silver «no contradiction» case
    if m == "silver_billon":
        return "billon"
    # bronze / brass collapse to the copper base-metal tier FOR COMPARISON
    # (mirrors lib/categorize.py grouping copper/bronze/brass together).
    # A source's precise «bronze» (danskmoent.dk Rigsmønt 1856+) and a
    # museum's coarser «copper» (KMM) name the SAME base-metal coin — the
    # granularity difference must not block a merge or read as a real metal
    # disagreement. The precise stored value survives via `_collect_metal`
    # (authority-ranked), which reads the raw metal, not this normalised one.
    if m in ("bronze", "brass", "copper_nickel", "nickel"):
        return "copper"
    return m


# Nominal normalisation delegates to the shared synonym table in
# `lib.nominal_synonyms` so the cross-source matcher AND the
# auto-classifier's denomination-anchor rules apply the same
# Danish↔English/German fold. Keep this thin wrapper for backwards
# compatibility — `_normalise_nominal` is called from many places
# in this module.
from lib.yaml_io import dump_v2_canonical
from lib.nominal_synonyms import normalise_nominal as _normalise_nominal_shared
from lib.ruler_reigns import normalise_ruler_key as _normalise_ruler_shared
from lib.ruler_reigns import reign_window_exact as _reign_window_exact  # noqa: E402
from lib.ruler_reigns import is_reign_span as _is_reign_span  # noqa: E402
from lib.ruler_reigns import reign_window_placeholder as _reign_window_placeholder  # noqa: E402
_HANS_REIGN_START = _reign_window_placeholder("Hans", "danish_realm")[0]
from lib.catalog_codes import normalise_catalog as _fold_catalog_indices
from lib.catalog_codes import split_multi_ref as _split_multi_ref
from lib.v2_seed_writer import _canonicalise_mint
from lib.v2_entity_classify import classify_mint_to_entity
from lib.gen_stamp import resolve_generated_at
from lib.seed_merge import _CURATION_MARK_KEYS
from lib.seed_merge import (apply_catalog_marks, apply_metal_mark, apply_mint_mark,
                            apply_nominal_mark, apply_ruler_mark, attested_catalog,
                            collect_catalog_unverified, drop_catalog_numbers)


# The Danish Krone is 4 Mark Danske: Hede names the same coin «4 Mark» where
# NumisMaster, NGC and KMM name it «1 Krone» (curator decision on the
# Frederik III Krone, Hede 87/91/95, merge_decisions/danish_realm.yml:
# «1 Krone Frederik III (= 4 Mark Danske), ONE coin»). The shared synonym
# table keeps the two apart on purpose (an accounting equivalence, which the
# classifier must not fold). For matching the pair is NOT a nominal
# contradiction — but not evidence either: it only lifts the veto
# (2026-10-17; as evidence it fused KM 428.2 «1 Krone» with Hede 104
# «4 Mark» on year + weight alone).
_MATCH_NOMINAL_EQUIV = {"4 mark": "krone", "8 mark": "2 krone", "2 mark": "1/2 krone"}


def _normalise_nominal(nominal):
    return _normalise_nominal_shared(nominal)


def _nominal_equivalent(na: str, nb: str) -> bool:
    """Normalised nominals that differ in name only (Krone ≡ 4 Mark)."""
    return bool(na) and bool(nb) and na != nb and (
        _MATCH_NOMINAL_EQUIV.get(na, na) == _MATCH_NOMINAL_EQUIV.get(nb, nb))


def _nominal_wildcard_match(na: str, nb: str) -> bool:
    """True when two NORMALISED nominals cannot be a GENUINE denomination
    difference because one side is a bare ambiguous accounting unit and the
    other a specific compound of the SAME unit at the SAME quantity:
    «daler» (could be Specie-/Rigs-/Kurant-daler) vs «speciedaler»,
    «gylden» (Sølv-/Rhinsk-) vs «rhinsk gylden». The bare unit is a
    wildcard so the nominal discriminator never SPLITS on it. Same quantity
    required; the shared unit must be ≥4 chars to avoid trivial coincidence."""
    def _split_qty(n: str):
        # A mixed number («2 1/2 skilling», normalised from «2½») is ONE
        # quantity: read as «2» it made «2½ Schilling» the wildcard of
        # «2 Skilling» (curator 2026-11-07).
        m = re.match(r"^(\d+(?:\s+\d+/\d+|/\d+)?)\s+(.+)$", n)
        return (m.group(1), m.group(2)) if m else ("1", n)
    qa, ba = _split_qty(na)
    qb, bb = _split_qty(nb)
    if qa != qb or ba == bb:
        return False
    short, lng = (ba, bb) if len(ba) <= len(bb) else (bb, ba)
    return len(short) >= 4 and lng.endswith(short)


# A contemporary forgery / imitation is a DIFFERENT physical object from the
# genuine coin it copies — yet it is catalogued BY what it imitates (Hede
# tags «KMM 521» as a forfalskning of Hede 119B), so it shares the genuine
# coin's catalogue ref. Without a guard, that shared ref demotes the nominal
# discriminator and the forgery merges into the genuine type (caught 2026-06-09:
# the «1 Skilling samtidig forfalskning» bouncing onto genuine Hede 119B).
_FORGERY_RE = re.compile(
    r"forfalskning|forfalsk|\bfalsk\b|efterligning|forgery|imitation|"
    r"f[äa]lschung|nachahmung",
    re.IGNORECASE,
)


def _is_forgery_nominal(nominal) -> bool:
    """True when a nominal string carries a forgery / imitation marker
    («samtidig forfalskning», «falsk 8 Skilling», «efterligning», …)."""
    return bool(nominal and _FORGERY_RE.search(str(nominal)))


def _normalise_ruler(ruler):
    """Canonicalise a ruler string for cross-source comparison.

    The implementation lives in `lib.ruler_reigns.normalise_ruler_key`, beside
    the reign table it serves and beside `normalise_ruler_name`, which is the
    DISPLAY form of the same subject. It sat here until 2026-09-21 — the last
    comparison normaliser still owned by a caller, after nominals had already
    moved to `lib.nominal_synonyms` — which left `lib.seed_thin` unable to
    bucket specimens by the signals this matcher matches on without importing
    the whole merger.

    `@lru_cache` is applied at the definition, so the memoisation the 2026-06-04
    perf pass added (1.55 M calls, 21 s uncached) still holds through this
    delegation."""
    return _normalise_ruler_shared(ruler)



def _coin_years(coin: dict) -> set[int]:
    """All years this coin's type was attested for, expanded from either
    `year_ranges: [[lo, hi], ...]` or `year_first`..`year_last`.

    Used by `_build_reign_index` (which years does this coin's ruler
    cover?) and by `_infer_ruler` (which years does this coin claim,
    so we can look up the unambiguous ruler?).
    """
    years: set[int] = set()
    yr = coin.get("year_ranges")
    if isinstance(yr, list) and yr:
        for r in yr:
            if isinstance(r, (list, tuple)) and len(r) == 2:
                try:
                    lo, hi = int(r[0]), int(r[1])
                    if hi < lo:
                        lo, hi = hi, lo
                    years.update(range(lo, hi + 1))
                except (TypeError, ValueError):
                    continue
    else:
        yf, yl = coin.get("year_first"), coin.get("year_last")
        if isinstance(yf, int):
            yl_int = yl if isinstance(yl, int) else yf
            if yl_int < yf:
                yf, yl_int = yl_int, yf
            years.update(range(yf, yl_int + 1))
    return years


# ---------------------------------------------------------------------------
# Hede-volume reign windows — per-volume parser-anomaly filter for D33
# ---------------------------------------------------------------------------
# danskmoent.dk Hede catalog is organised by ruler-volumes: `c4h*` is the
# Christian IV volume, `f3h*` is Frederik III, etc. The volume code is
# the parser's canonical attribution of WHICH ruler a Hede entry
# documents — it's encoded in the URL path and never ambiguous. The
# `year_first` / `year_last` fields, by contrast, occasionally suffer
# parser-anomalies (an OCR-or-regex glitch reads 1746 as 1646, or a
# type-continuity range overshoots the issuing ruler's death-year by
# decades — captured 2026-05-18 audit found 11 such cases).
#
# When building the D33 reign index, we use this table to drop
# (year, ruler) attestations whose year falls OUTSIDE the volume's
# documented reign window — the bad year never poisons the index,
# while genuinely-attested in-window years contribute as normal. The
# seed itself stays untouched (parser-fix is a separate task; this is
# a defensive filter at the merger layer).
#
# Window endpoints are inclusive on both sides. Transition years (king
# A dies + king B crowned same calendar year) appear in BOTH adjacent
# windows by design — both rulers can legitimately have struck coins
# in that year, so multi-ruler attestation is the correct outcome.
#
# Source: Wilcke 1950 / Hede 1957 (Danish royal reign chronology) — a
# well-established historical record, not invented; per CLAUDE.md §0
# this category of attested historical knowledge is a valid source.
# Hede volume codes (`c4h`, `f3h`, …) carry both the ruler attribution
# (encoded in the volume letter + roman-numeral integer) AND the reign
# window. Together they let the D33 reign-index construction:
#   (a) OVERRIDE the seed's `ruler` field with the volume-canonical
#       label when they disagree (real cases captured 2026-05-18:
#       `dk-hede-c9h1a` has ruler="Christian VIII." but volume=`c9h`
#       means Christian IX — the page's catalog scope is authoritative);
#   (b) FILTER per-year attestations to the ruler's actual reign window
#       (real cases captured 2026-05-18: `dk-hede-f5h3ab` parsed year
#       1646 for a Frederik V coin — FR V reigned 1746-1766; the
#       attestation is dropped so it doesn't poison the index).
#
# The reign window is also exposed by ruler-name (`_dk_reign_window`)
# so non-Hede sources (NumisMaster, Numista, Bruun, Galster) can use
# the SAME filter when their seed's `ruler` field attests a king for
# a year outside that king's reign (captured 2026-05-18:
# `denmark-numismaster-165534` attests Frederik III for year 1633 —
# FR III reigned 1648-1670, that 1633 attestation is wrong).
#
# Source: Wilcke 1950 / Hede 1957 (Danish royal reign chronology) — a
# well-established historical record, not invented; per CLAUDE.md §0
# this category of attested historical knowledge is a valid source.
# (Reign windows scoped to the Danish realm. Other entities like
# `gottorp_duchy`, `schauenburg_pinneberg` use entirely different
# ruler timelines and would need their own tables when D33 fires for
# those — currently they have ≤3 cross-source low-confidence pairs,
# so the Danish table covers the 99 %+ case.)
_HEDE_VOLUME_TO_RULER: dict[str, str] = {
    "c2h": "christian ii",
    "f1h": "frederik i",
    "c3h": "christian iii",
    "f2h": "frederik ii",
    "c4h": "christian iv",
    "f3h": "frederik iii",
    "c5h": "christian v",
    "f4h": "frederik iv",
    "c6h": "christian vi",
    "f5h": "frederik v",
    "c7h": "christian vii",
    "f6h": "frederik vi",
    "c8h": "christian viii",
    "f7h": "frederik vii",
    "c9h": "christian ix",
    "f8h": "frederik viii",
    "c10h": "christian x",
}

# The reign windows themselves live in ONE place, `lib.ruler_reigns`
# (`RULER_REIGNS`, looked up through `reign_window`), so a ruler added there —
# Hans I, the Rigsråd's 1481-1483 interregnum — reaches this matcher too. Until
# 2026-10-17 the merger kept its own copy (Christian II → Christian X only), so
# every pre-1513 attestation in the DK-realm entities was dropped by the strict
# filter below as «not in the Danish chronology» (curator: «об'єднати функції,
# щоб не додавати нових правителів в два місця»).
def _dk_reign_window(rn: str | None) -> tuple[int, int] | None:
    """Reign window of a normalised ruler key, from the shared kings' table —
    exact names only, as the old private table was: «frederik 3 som
    ærkebiskop» (Bremen, 1634-1645) is not King Frederik III, and borrowing
    1648-1670 for it dropped its attestation and split two merges."""
    return _reign_window_exact(rn) if rn else None


def _hede_volume_to_ruler(coin: dict) -> str | None:
    """Map the coin's Hede volume code to its canonical normalised
    ruler label. The `n` prefix (Norge sub-catalogue) is stripped first
    since the same monarch ruled both kingdoms in personal union.
    Returns None for non-Hede entries or Hede entries lacking a parsed
    volume code.
    """
    vol = ((coin.get("catalog") or {}).get("hede_volume") or "").strip().lstrip("n")
    if not vol:
        return None
    return _HEDE_VOLUME_TO_RULER.get(vol)


def _attestation_ruler(coin: dict) -> str | None:
    """Pick the authoritative normalised-ruler attestation for an
    index-building pass:
      • Hede sources → derive from `hede_volume` code (parser-canonical,
        immune to ruler-field mislabels);
      • Non-Hede sources → fall back to `_normalise_ruler(coin.ruler)`.
    Returns None when neither path yields a ruler.
    """
    rn = _hede_volume_to_ruler(coin)
    if rn:
        return rn
    return _normalise_ruler(coin.get("ruler")) or None


# Entities where the ruler is unambiguously a Danish-monarchy king
# (Danish-Norwegian personal union 1380-1814, plus Holstein-Glückstadt
# under Danish sovereignty 1544+). For these we apply STRICT reign
# filtering: an attestation whose normalised ruler isn't in
# `lib.ruler_reigns` is dropped entirely (treated as parser-anomaly
# bad data). Real example caught 2026-05-18: NumisMaster MC pages
# for Danish 1809-1810 coins of Frederik VI rendered as «Frederick IX»
# (FR IX reigned 1947-1972, never could have signed 1809 coins) —
# visual VI / IX confusion in their data entry.
# Same set as lib.ruler_reigns.DANISH_CROWN_ENTITIES (royal_slesvig, the king's
# share of Schleswig, was missing here until 2026-10-17).
from lib.ruler_reigns import DANISH_CROWN_ENTITIES as _DK_REALM_ENTITIES  # noqa: E402


def _build_reign_index(coins: list[dict], entity_id: str | None = None) -> dict[int, set[str]]:
    """Build `{year → set(normalised_rulers)}` index from coins of ONE
    entity that DO carry an attested ruler. Per CLAUDE.md §0 / D33 the
    inference downstream is conservative: it ONLY fires when a year
    maps to a singleton ruler set in this index.

    The index is built in two passes:

    1. **Raw attestation pass** — each coin's `(year, ruler)` pair
       contributes to the raw index. Years where multiple distinct
       rulers are attested across the corpus (real transition years
       like 1648 / 1670 / 1808 + data anomalies where some source
       mislabelled a ruler) end up with a multi-element set.

    2. **Contiguous-reign gap-fill pass** — for any year `y` between
       the min and max attested years that is NOT covered by step 1,
       look at the closest preceding attested year `p` and closest
       following attested year `n`. When BOTH `index[p]` and
       `index[n]` are the SAME singleton set `{R}`, fill `y` with
       `{R}`. Rationale: if the reign-corpus says CHR IV alone in
       1605 and CHR IV alone in 1612, the gap years 1606-1611 are
       unambiguously also CHR IV — no seed coin happens to be dated
       to those in-between years, but the bracket guarantees no king
       changed in the interval. The two-sided bracket ensures the
       fill never extends past either end of a reign.

    Transition years (king-A dies + king-B crowned in same calendar
    year), separatist / co-regent windows, and any year where two
    different ruler labels were attested across the corpus end up with
    a multi-element set — `_infer_ruler` returns None for those and
    leaves the ruler null. Better null than a false attribution per
    user direction 2026-05-18.
    """
    raw: dict[int, set[str]] = {}
    strict_dk = entity_id in _DK_REALM_ENTITIES
    for c in coins:
        # Pick the authoritative ruler for this attestation: Hede →
        # volume-canonical (immune to seed-field mislabels); other
        # sources → seed's `ruler` field. See `_attestation_ruler`.
        rn = _attestation_ruler(c)
        if not rn:
            continue
        # The Danish kings' windows only for an issuer of the Danish crown: a
        # same-named ruler of another issuer is another man (curator
        # 2026-10-17) — Bremen's archbishop «Frederik II» struck in 1641, far
        # outside King Frederik II's 1559-1588, and that attestation is right.
        reign_window = _dk_reign_window(rn) if (strict_dk or entity_id is None) else None
        if strict_dk and reign_window is None:
            # Strict DK-realm filter: a ruler-name not in the Danish
            # royal chronology (e.g. NumisMaster's «Frederick IX» on
            # an 1809 coin) is parser-anomaly bad data. Drop the
            # entire attestation rather than letting it poison the
            # year's ruler-set.
            continue
        for y in _coin_years(c):
            if reign_window is not None:
                lo, hi = reign_window
                if y < lo or y > hi:
                    continue
            raw.setdefault(y, set()).add(rn)

    if not raw:
        return raw

    extended = dict(raw)
    known = sorted(raw)
    min_y, max_y = known[0], known[-1]
    # Build a sparse lookup for prev/next attested year per gap year.
    # Walk forward through the year range once, tracking the most-recent
    # singleton-attested year on the left; for each gap year, look ahead
    # to the next singleton-attested year on the right.
    last_singleton: tuple[int, str] | None = None
    next_singleton_after: dict[int, tuple[int, str]] = {}
    next_known: tuple[int, str] | None = None
    for y in range(max_y, min_y - 1, -1):
        if y in raw and len(raw[y]) == 1:
            next_known = (y, next(iter(raw[y])))
        if next_known is not None:
            next_singleton_after[y] = next_known
    for y in range(min_y, max_y + 1):
        if y in raw and len(raw[y]) == 1:
            last_singleton = (y, next(iter(raw[y])))
            continue
        if y in raw:
            # multi-attest year — never gap-fill, never advance singleton
            continue
        next_pair = next_singleton_after.get(y + 1)
        if last_singleton is None or next_pair is None:
            continue
        # Both bracket years attest the same single ruler with no
        # multi-attest year in between (we'd have hit `continue` above
        # before reaching this y).
        if last_singleton[1] == next_pair[1]:
            extended[y] = {last_singleton[1]}
    return extended


def _infer_ruler(coin: dict, reign_index: dict[int, set[str]]) -> str | None:
    """Look up the coin's year(s) in the entity-scoped reign index.

    Resolves to a single inferred ruler under the «singleton-anchored
    + transition-tolerant» rule:

    1. Walk every year in the coin's covered span. Each year contributes
       its ruler-set from the index (singleton, multi-element, or
       missing).
    2. Years where the index is missing the year entirely → return None
       (genuine ignorance — better null than guess).
    3. Collect the set of SINGLETON rulers across the coin's years
       (`singletons`) and the list of MULTI-ELEMENT ruler-sets
       (`multi_sets`).
    4. Require ≥1 singleton anchor — if every year touches a transition
       year only, the coin is genuinely ambiguous and the inference
       returns None. This handles real single-year-on-transition coins
       (e.g. a 1648 1/4 Speciedaler can be CHR IV's or FR III's; we
       refuse to pick).
    5. All singletons must agree on one ruler R. If two years attest
       different singletons, the coin crosses reigns → None.
    6. Every multi-ruler year's set must CONTAIN R. This allows a
       coin whose span includes a transition year (e.g. 1667-1670
       with all of 1667-1669 attesting FR III alone and 1670
       attesting both CHR V + FR III) to confidently infer FR III —
       the transition year's set is a superset of the singleton.
       But disallows inferring R when a multi-set excludes R
       (meaning we're conflating two reigns).
    7. With all checks passed, return R.

    Per user direction 2026-05-18 «краще мати null і продовжити
    шукати правду ніж поставити неправдивий nonull value».
    """
    years = _coin_years(coin)
    if not years:
        return None

    singletons: set[str] = set()
    multi_sets: list[set[str]] = []
    for y in years:
        rulers = reign_index.get(y)
        if not rulers:
            return None
        if len(rulers) == 1:
            singletons.add(next(iter(rulers)))
        else:
            multi_sets.append(set(rulers))

    if not singletons:
        # All covered years are multi-ruler (transition-only span) —
        # genuinely ambiguous, stay null.
        return None
    if len(singletons) > 1:
        # Span crosses two distinct reigns — can't pick one.
        return None

    R = next(iter(singletons))
    for s in multi_sets:
        if R not in s:
            # A multi-set in the span excludes our singleton ruler —
            # the coin's coverage doesn't cohere around a single
            # reign; stay null.
            return None
    return R


# Davenport `dav` VALUE normaliser — for MATCHING comparison only (stored
# values keep their source form per §data-accumulation). Davenport's regional
# sub-catalogues label the number with a series + roman volume: «European
# Crowns» EC I-IV, «German Talers» GT I-III, plus ST / CCT / SG / Lg / BrSL /
# AAO / ECT. Sources differ on including it — Numista «EC II 3682» vs Bruun
# bare «3682» for the SAME coin — so a bare number never matched a prefixed
# one and the catalog chain falsely disagreed (caught 2026-06-03 on Gottorp
# KM-21 Taler/Thaler). Strip the series prefix + «#» so the numeric core
# matches. Cross-series same-number collision (EC 8982 vs GT 8982) is
# tolerated: dav is one of several catalog signals; the holistic chain +
# primary signals (km / hede / ruler / metal) still separate distinct coins.
_DAV_SERIES_PREFIX_RE = re.compile(
    r"^(?:ECT|EC|GT|ST|CCT|SG|Lg|BrSL|AAO)\b\s*[IVX]*\s*#?\s*", re.IGNORECASE)


def _normalise_dav_value(v: str) -> str:
    s = str(v).strip()
    stripped = _DAV_SERIES_PREFIX_RE.sub("", s).strip()
    return stripped or s


def _split_multi(val) -> list[str]:
    """Flatten a catalog value (scalar or list) into individual ref values,
    splitting an «A / B» slash-multi scalar into its members. ucoin / Numista
    pack sub-variants as «125A / 125B» / «3679 / 3679A» in ONE string; left
    whole that value equals NEITHER «125A» nor «125B», so the matcher misses
    the overlap and a same-coin cross-source merge is silently blocked.

    Delegates to catalog_codes.split_multi_ref, so the split rule is identical
    to the one applied at write/display time: «/» reads as «and», re-attaching a
    shared prefix to a bare continuation — Jensen-Skjoldager «T-91/96» → [«T-91»,
    «T-96»] (not the prefix-less «96»). A non-number «/» (publisher abbreviation
    «Divo/S») is left whole by the number-list guard. (km does NOT pass through
    here — it has its own join in _catalog_refs.)"""
    out: list[str] = []
    for v in (val if isinstance(val, list) else [val]):
        out.extend(_split_multi_ref(v))
    return out


# Per-coin memo for _catalog_refs. _catalog_refs is a pure function of
# (coin, entity_id), but within ONE process_entity run the entity_id is
# constant and the coin dicts are stable objects (held in seeds_by_id), so
# we key by id(coin) alone. The O(n²) pre-pass calls _catalog_refs 4× per
# pair (≈179M times on danish_realm) though there are only n distinct coins
# — memoising collapses that to n computations.
#
# DANGER — id(coin) is reused after GC. The memo is therefore ONLY safe when
# (a) it is cleared between entities, and (b) the cached coin objects are not
# mutated. The cross-source merger satisfies both, so it OPTS IN by setting
# `_CATALOG_REFS_MEMO_ENABLED = True` inside process_entity (after the clear).
# Every OTHER caller — notably absorb_seeds_into_final_v2.py, which imports
# match_pair / _catalog_refs and runs many entities in ONE process WITHOUT
# clearing AND mutates catalog during enrichment — leaves the flag at its
# default False and so always computes fresh. (Caught 2026-06-02: with the
# memo unconditionally on, a full absorb run cross-contaminated entities via
# id() reuse, e.g. danish_realm reported 17 self-foundation folds instead of
# the correct 1.)
_CATALOG_REFS_MEMO: dict[int, dict[str, str]] = {}
_CATALOG_REFS_MEMO_ENABLED: bool = False


_GALSTER_UNION_SCOPES = {
    # keys POST-_normalise_ruler, like the aliases below
    "margrethe i": "galster1972-margrethe1", "margrete i": "galster1972-margrethe1",
    "erik vii": "galster1972-erik7",
    "christoffer iii": "galster1972-christoffer3",
    "christopher iii": "galster1972-christoffer3",   # Bruun, Numista (English)
}

_GALSTER_RULER_ALIASES = {
    # source spelling (as _normalise_ruler leaves it) -> canonical
    # keys are POST-_normalise_ruler (lowercased, ordinal romanised)
    "cristian iii": "christian iii",
    "chrsitian ii": "christian ii",
    "chrsitan ii": "christian ii",
}


def _catalogue_section(coin: dict) -> str | None:
    """A section inside one ruler's catalogue that restarts Hede and Schou.

    Christian IV's 1627 Wolfenbüttel coinage is catalogued as its own section
    (danskmoent «Hede Wolfenbüttel 3A / 3B / 5», pages `chr/c4wolfh*.htm`;
    Schou 4 = 2 Speciedaler, 5-11 Speciedaler, 12-16 Gutergroschen), so its
    «Hede 5» is not the Danish or Norwegian Hede 5 of the same king
    (curator 2026-10-18). Recognised by `hede_volume` «c4wolf…» or, for the
    sources that cite a bare number (Bruun, IKMK, KMM), by the mint
    Wolfenbüttel under Christian IV. Returns «wolfenbüttel» or None."""
    cat = coin.get("catalog") or {}
    if (cat.get("hede_volume") or "").strip().lower().startswith("c4wolf"):
        return "wolfenbüttel"
    # Frederik VI's Lauenburg coinage is Hede's own «Lauenborg» section
    # (f6hede.htm: «L1 … 2/3 Thaler … 1830 Altona»; danskmoent lauenbor.htm
    # «Hede Lauenborg 1»), so its «Hede 1» is not the Danish Hede 1 of the
    # same king (curator 2026-11-07). Recognised by the issuing entity.
    _ie = coin.get("issuing_entity")
    _ies = _ie if isinstance(_ie, list) else [_ie]
    if "herzogtum_sachsen_lauenburg" in _ies:
        return "lauenborg"
    mint = coin.get("mint")
    mints = mint if isinstance(mint, list) else [mint]
    if any(isinstance(m, str) and "wolfenb" in m.lower() for m in mints):
        if _normalise_ruler(coin.get("ruler")) == _normalise_ruler("Christian IV"):
            return "wolfenbüttel"
    return None


def _scope_ruler(coin: dict):
    """The ruler that scopes this coin's reign-numbered catalogue refs
    (Hede, Schou, Sieg, Galster): its own `ruler`, else the one its years
    name unambiguously in the entity's reign index (`_catalog_scope_ruler`,
    stamped in memory by `_stamp_catalog_scope_rulers`). Without the
    fallback a record that names no ruler — Numista 474449 «Hede 7,
    Sieg 32» — keyed its refs bare `hede` / `sieg`, which never meets the
    `hede/<ruler>` of the Hede page itself."""
    return coin.get("ruler") or coin.get("_catalog_scope_ruler")


def _stamp_catalog_scope_rulers(seeds: list[dict],
                                reign_index: dict[int, set[str]]) -> int:
    """Stamp `_catalog_scope_ruler` (in memory) on every seed that names no
    ruler, gives no `hede_volume`, and whose years resolve to exactly one
    ruler under D33's `_infer_ruler`. Transition-year or unknown-year
    records stay unscoped. Returns how many were stamped."""
    n = 0
    for s in seeds:
        if _normalise_ruler(s.get("ruler")):
            continue
        if ((s.get("catalog") or {}).get("hede_volume") or "").strip():
            continue
        r = _infer_ruler(s, reign_index)
        if r:
            s["_catalog_scope_ruler"] = r
            n += 1
    return n


# Register → the scope `_catalog_refs` compares it under (see there).
from lib.km_registers import (  # noqa: E402
    entity_match_scope as _entity_km_scope,
    is_named_section as _is_named_km_section,
    match_group as _km_match_group,
    split_km as _split_km_numbers,
)


def _km_section_pairs(coin: dict) -> set[tuple[str, str]]:
    """(section, number) for every KM the coin's source files under a NAMED
    Krause S-H section (km_registers.KRAUSE_SECTIONS) — a bare KM gives none."""
    km = (coin.get("catalog") or {}).get("km")
    out: set[tuple[str, str]] = set()
    if isinstance(km, dict):
        for reg, v in km.items():
            r = str(reg).strip().lower()
            if _is_named_km_section(r):
                for n in _split_km_numbers(v):
                    out.add((r, n))
    return out


def _km_section_conflict(coin_a: dict, coin_b: dict) -> str | None:
    """A number both coins give, each under a different NAMED Krause section,
    with no (section, number) in common: two different coins that happen to
    share a number (Glückstadt KM 5 Denning 1619 vs Rendsborg KM 5 Skilling
    1719). Curator 2026-11-23: named sections that differ never match; a bare
    number still meets any section of its group. Returns a reason or None."""
    pa, pb = _km_section_pairs(coin_a), _km_section_pairs(coin_b)
    if not pa or not pb or (pa & pb):
        return None
    shared = {n for _r, n in pa} & {n for _r, n in pb}
    if not shared:
        return None
    n = sorted(shared)[0]
    sa = sorted(r for r, x in pa if x == n)
    sb = sorted(r for r, x in pb if x == n)
    return f"KM {n} in different Krause sections: {'/'.join(sa)} vs {'/'.join(sb)}"


def _catalog_refs(coin: dict, entity_id: str | None = None, *,
                  fresh: bool = False) -> dict[str, str]:
    """Return dict of {scope_key: ref_value} for every catalog ref.
    Keys encode scope so cross-volume / cross-ruler collisions don't
    false-match (per user reminder: KM-DK#1 ≠ KM-SH#1; Hede#1 of
    Christian IV ≠ Hede#1 of Christian VII).

    Scope-key shape:
      'km/{register}' — for KM. Dict-form contributes one key per
                        register. Bare-form maps to the entity's
                        default register (`_ENTITY_TO_KM_REGISTER`)
                        OR drops to bare `'km'` when entity has no
                        mapping.
      'hede/{ruler}'  — for Hede. Derived from coin's `ruler` field
                        (normalised) when present, else from
                        `catalog.hede_volume` lookup. Falls back to
                        bare `'hede'` only when both unavailable.
      Single-source refs (sieg/schou/lange/galster_volume/fr/dav/mb/
        jensen_skjoldager/schive/skaare/friedberg/davenport) — verbatim
        field name (publication-stable scope, no ruler clash).
    """
    if _CATALOG_REFS_MEMO_ENABLED and not fresh:
        _cached = _CATALOG_REFS_MEMO.get(id(coin))
        if _cached is not None:
            return _cached
    # A «(?)» number of a class is no index to match on (absorb compares
    # classes with finals; a seed's own marks never enter its catalog).
    cat = attested_catalog(coin)
    refs: dict[str, str] = {}

    km = cat.get("km")
    if km is not None:
        def _km_join(vals):
            # "|"-join distinct values so _catalog_chain_consistent's
            # set-intersection sees every KM of a multi-KM (curator-merged)
            # coin — same convention as hede/sieg list-form refs.
            seen: list[str] = []
            for v in vals:
                s = str(v).strip()
                if s and s not in seen:
                    seen.append(s)
            return "|".join(seen)
        if isinstance(km, dict):
            for reg, v in km.items():
                vv = v if isinstance(v, list) else [v]
                # Matching scope, not the displayed volume: Krause's own
                # Glückstadt section («glu») is compared as «sh», the volume
                # in which every bare royal_holstein KM (ucoin, Bruun) is read
                # — a bare Glückstadt number cannot say which section it is,
                # so separating the two here would cut it from the same
                # number written «glu». It still never meets Denmark main.
                key = f"km/{_km_match_group(reg)}"
                if key in refs:
                    vv = [*refs[key].split("|"), *vv]
                refs[key] = _km_join(vv)
        else:
            vals = km if isinstance(km, list) else [km]
            # Bare KM — infer the matching scope from entity context (an S-H
            # house entity compares under the group «sh», km_registers).
            register = _entity_km_scope(entity_id or "")
            refs[f"km/{register}" if register else "km"] = _km_join(vals)

    hede = cat.get("hede")
    if hede is not None:
        # Scope = ruler-canonical first (preferred since ruler field is
        # the authoritative «which king's Hede catalog» signal); fall
        # back to hede_volume code from URL; finally bare-key.
        ruler_norm = _normalise_ruler(_scope_ruler(coin))
        vol = (cat.get("hede_volume") or "").strip()
        if ruler_norm:
            scope = ruler_norm
        elif vol:
            scope = vol
        else:
            scope = ""
        key = f"hede/{scope}" if scope else "hede"
        _section = _catalogue_section(coin)
        if _section:
            key = f"{key}/{_section}"
        hede_vals = _split_multi(hede)
        if (scope in ("christian iv", "c4h")) and hede_vals:
            # Hede numbers whose letters are VALUES, not variants of one
            # coin (the Breddaler: Hede 63A-F «i værdierne 1, 1-1/2, 2, 3, 4
            # og 6 speciedalere», 64A-D «1, 1-1/2, 2 og 3»; curator
            # 2026-11-06). A colon keeps the letter from being read as a
            # sub-variant suffix (`_CHAIN_CORE_RE`), so 63D and 63F differ.
            hede_vals = [
                (f"{m.group(1)}:{m.group(2).upper()}"
                 if (m := re.match(r"^(\d+)([A-Za-z])$", v.strip()))
                 and m.group(1) in _HEDE_LETTER_IS_VALUE_C4 else v)
                for v in hede_vals]
        refs[key] = "|".join(sorted(hede_vals)) if hede_vals else str(hede).strip()

    # Per-publication catalog identifiers — each is unique within its own
    # scope. Disagreement on any of these = different physical coins.
    # `numista` + `bruun_collection_id` included: same physical coin
    # generally has one Numista N# and one Bruun collection-id; two
    # records with different IDs = different specimens (Bruun) or sub-
    # variants (Numista) and should NOT auto-merge without curator
    # decision via merge_decisions/<entity>.yml.
    #
    # Catalog-key synonym table. Different parsers / catalogues use different
    # short tokens for the same publication; map them all to one canonical
    # ref-key so the cross-source matcher sees overlap. Without this:
    #   - Numista publishes `cat.fr: "3"` (Friedberg «Gold Coins of the World»)
    #   - Bruun parser emits `cat.friedberg: "3"` (same Friedberg)
    #   - `_catalog_chain_consistent` saw refs[{fr:3}] vs refs[{friedberg:3}]
    #     → zero overlap → primary["catalog"] = None → match_pair couldn't
    #     promote the merge.
    # Likewise `dav` (Numista) ↔ `davenport` (Bruun) reference the same
    # Davenport «European Crowns» catalogue; canonical is `dav`.
    CATALOG_KEY_SYNONYMS = {
        "friedberg": "fr",
        "davenport": "dav",
    }
    for field in ("lange", "fr", "dav", "mb",
                  "jensen_skjoldager", "schive", "skaare", "friedberg",
                  "davenport", "numista", "bruun_collection_id",
                  # Jesse, Der wendische Münzverein (1928): Bruun and Lindahl
                  # (NNÅ 1955) cite it per type (2026-10-26)
                  "jesse"):
        val = cat.get(field)
        if val is None:
            continue
        canonical = CATALOG_KEY_SYNONYMS.get(field, field)
        _items = _split_multi(val)
        if canonical == "dav":
            _items = [_normalise_dav_value(x) for x in _items]
        new_val = "|".join(sorted(_items)) if _items else str(val).strip()
        # When both synonyms attest the same key (e.g. coin has both `fr` and
        # `friedberg` set), merge values rather than letting the later one
        # overwrite. Preserves §«Data-accumulation principle».
        if canonical in refs and refs[canonical] != new_val:
            joined = sorted(set(refs[canonical].split("|")) | set(new_val.split("|")))
            refs[canonical] = "|".join(joined)
        else:
            refs[canonical] = new_val

    # ── Catalogue-index RESTART-SCOPE registry (§9.4, user direction
    # 2026-06-08: «всі індекси … зважати на те коли вони рестартують») ──
    # Two records that share an index VALUE identify the same coin ONLY
    # when they also share that index's RESTART-SCOPE. Each catalogue
    # restarts its numbering along a different dimension:
    #
    #   per RULER    Hede, Schou, Sieg — Danish royal reign-numbered
    #                catalogues; sequence restarts at 1 each reign.
    #                (empirical xRuler-collision: Hede 59 %, Schou 64 %,
    #                Sieg 42 % of distinct values span ≥2 reigns).
    #                → key «<idx>/<ruler>».  hede + schou handled in their
    #                own blocks (hede above, schou+sieg here).
    #   per VOLUME   Galster — keyed «galster/<vol>» (vol ≈ reign).
    #   per REGISTER KM — Krause restarts per country/region; keyed
    #                «km/<register>» (xEntity-collision 43 %).
    #   GLOBAL       Friedberg, Davenport(Dav), Numista N#,
    #                bruun_collection_id, Lange, mb, NMD, Schive, Skaare,
    #                Jensen-Skjoldager, FP, Behrens, … — continuous /
    #                world catalogues (all <5 % xRuler, ~0–6 % xEntity):
    #                bare key, handled by the global loop above.
    #
    # Schou + Sieg share the reign-scope derivation (ruler field first,
    # else the hede_volume code which encodes the reign). Within the
    # per-entity matcher the ruler is the right granularity (Danish vs
    # Norwegian numbering is already separated by entity).
    _reign = _normalise_ruler(_scope_ruler(coin)) or (
        cat.get("hede_volume") or "").strip()
    # Sieg takes only a ruler the record itself names: Hede 1971 prints the
    # Sieg numbers of its day and Bruun / Numista the modern ones (Christian
    # IV's Speciedaler 1590: Sieg 109 on the Hede page, Sieg 93 at Bruun and
    # Numista, docs/SOURCES.md §13.12). A record with no ruler of its own kept
    # its Sieg number bare and so out of that conflict; scoping it by the
    # inferred ruler would turn the edition shift into a veto.
    _reign_own = _normalise_ruler(coin.get("ruler")) or (
        cat.get("hede_volume") or "").strip()
    _section = _catalogue_section(coin)
    for _ridx in ("schou", "sieg"):
        _v = cat.get(_ridx)
        if _v is None:
            continue
        _r = _reign if _ridx == "schou" else _reign_own
        _key = f"{_ridx}/{_r}" if _r else _ridx
        # Schou restarts inside the Wolfenbüttel section; Sieg does not
        # (Sieg 187-196 continue Christian IV's sequence).
        if _section and _ridx == "schou":
            _key = f"{_key}/{_section}"
        _vals = _split_multi(_v)
        refs[_key] = "|".join(sorted(_vals)) if _vals else str(_v).strip()
    # A Sieg / Friedberg number a source names as being in the OTHER country
    # volume (schema `sieg_denmark` … `fr_norway`, curator 2026-11-17): its own
    # key, so it meets the same volume's number on another record and never
    # the record's bare number, which is in its own volume.
    for _vfield in ("sieg_denmark", "sieg_norway", "fr_denmark", "fr_norway"):
        _v = cat.get(_vfield)
        if _v is None:
            continue
        _base, _vol = _vfield.split("_", 1)
        if _base == "sieg":
            _key = f"sieg/{_reign_own}/{_vol}" if _reign_own else f"sieg/{_vol}"
        else:
            _key = f"fr/{_vol}"
        _vals = _split_multi(_v)
        refs[_key] = "|".join(sorted(_vals)) if _vals else str(_v).strip()

    galster = cat.get("galster")
    if galster is not None:
        # Galster catalogue is per-ruler (Christian II = c2g, Frederik I = f1g,
        # Christian III = c3g, ...). When the entry carries galster_volume
        # explicitly, scope by that. Otherwise fall back to ruler-derived
        # scope so two records pointing at the same ruler's Galster volume
        # compare as same-scope. Without this, Numista entries (which
        # publish galster ref but no galster_volume) end up in the bare
        # `galster` scope while Galster-source entries land in
        # `galster/<vol>` → no_overlap → false-positive merges with
        # disagreeing galster numbers (caught 2026-05-20 audit on Numista
        # 474583 — Galster 101 vs Galster 103 silently merged).
        vol = (cat.get("galster_volume") or "").strip()
        if not vol:
            # Derive volume code from ruler. Pattern: lowercase initial
            # of forename + numeral + 'g'. «Christian III» → «c3g»,
            # «Frederik I» → «f1g», «Christian II» → «c2g». For Erik VII
            # and other less-common rulers no mapping yet — fall through
            # to bare scope.
            ruler_norm = _normalise_ruler(_scope_ruler(coin))
            if ruler_norm:
                # _normalise_ruler returns lowercase, so match case-insens.
                # The ordinal is OPTIONAL: Hans (1481-1513) carries no
                # ordinal («Hans», not «Hans I» — he's the only
                # Danish-Norwegian Hans), and his Galster volume code is
                # the bare-initial «hg». Without the optional-numeral
                # branch, a no-ordinal Hans ref stayed bare `galster`
                # while the Galster-source entry sat in `galster/hg`, so
                # the same Galster 24 (1 Nobel) never merged across
                # sources (caught 2026-06-10 on Bruun-3831 ↔ galster-hg-24).
                # Spellings the SOURCE publishes. natmus.dk's own `authority`
                # field carries these verbatim — «Cristian 3» (kmk-317953),
                # «Chrsitian 2» (kmk-684506), «Chrsitan 2» (kmk-733358) — and
                # the seed records them faithfully, as it should. Correcting
                # the stored value would be a §CN source erratum and needs the
                # curator; correcting how we DERIVE A KEY from it does not.
                # Listed explicitly rather than fuzzy-matched: an alias table
                # is auditable, a similarity threshold silently mis-maps.
                ruler_norm = _GALSTER_RULER_ALIASES.get(ruler_norm, ruler_norm)
                # The Union kings before Hans carry the scope the Galster and
                # metal-analysis seeds write explicitly (galster1972-*); the
                # initial+ordinal rule below would give Erik VII «e7g».
                vol = _GALSTER_UNION_SCOPES.get(ruler_norm, "")
                m = None if vol else re.match(r"(christian|frederik|hans|erik|knud)"
                             r"(?:\s+([ivx]+|\d+))?\.?", ruler_norm,
                             flags=re.IGNORECASE)
                if m:
                    name_initial = m.group(1)[0].lower()
                    num = m.group(2)
                    roman_map = {"I": "1", "II": "2", "III": "3",
                                 "IV": "4", "V": "5", "VI": "6",
                                 "VII": "7", "VIII": "8", "IX": "9", "X": "10"}
                    if num:
                        arabic = roman_map.get(num.upper(), num)
                        if arabic.isdigit():
                            vol = f"{name_initial}{arabic}g"
                    elif m.group(1).lower() == "hans":
                        # Hans — no ordinal; Galster volume code is «hg».
                        vol = "hg"
        key = f"galster/{vol}" if vol else "galster"
        if isinstance(galster, list):
            refs[key] = "|".join(sorted(str(g).strip() for g in galster))
        else:
            refs[key] = str(galster).strip()

    if _CATALOG_REFS_MEMO_ENABLED and not fresh:
        _CATALOG_REFS_MEMO[id(coin)] = refs
    return refs


# Lange (Holstein) citations are list- and range-rich: a single value can be a
# comma list («404A, 405»), an inclusive range («124-131»), an abbreviated range
# («462-63» = 462-463, «280-90» = 280-290), a letter-bounded range («357A-357B»),
# or any mix («431-32, 434, 436-38»). The generic «|»-split + numeric-core path
# treats such a string as ONE opaque token, so «405» falsely disagrees with
# «404A, 405». `_lange_numbers` expands a Lange value to the SET of base catalogue
# numbers it covers; two Lange values then agree iff those sets intersect.
#
# Scoped to the `lange` register ONLY — range-expansion would corrupt registers
# where «-» is a code separator, not a range (Sieg «C3-16» is one code; Dav
# «ST 6515-6517»; etc.). It changes nothing about how the OTHER fields drive the
# consolidated match decision — it only makes Lange's own agree/disagree correct.
_LANGE_RANGE_RE = re.compile(r"^(\d+)[a-z]*-(\d+)[a-z]*$", re.IGNORECASE)
_LANGE_SINGLE_RE = re.compile(r"^(\d+)[a-z]*$", re.IGNORECASE)


def _lange_numbers(value: str) -> set[str]:
    """Expand a Lange catalogue value to the set of base numbers it covers.

    «405» → {405}; «404A, 405» → {404, 405}; «462-63» → {462, 463};
    «280-90» → {280..290}; «357A-357B» → {357}; «431-32, 434, 436-38» →
    {431, 432, 434, 436, 437, 438}. Letter suffixes collapse to the base
    number (die-variant, per §9.4). Non-numeric tokens are kept verbatim so an
    unparseable citation still self-matches."""
    out: set[str] = set()
    for tok in re.split(r"[|,]", str(value)):
        tok = tok.strip()
        if not tok:
            continue
        mr = _LANGE_RANGE_RE.match(tok)
        if mr:
            lo_s, hi_s = mr.group(1), mr.group(2)
            lo = int(lo_s)
            # Complete an abbreviated upper bound: «462-63» → hi «463»
            # (replace the lo's trailing digits with the shorter hi suffix).
            hi = int(lo_s[: len(lo_s) - len(hi_s)] + hi_s) if len(hi_s) < len(lo_s) else int(hi_s)
            if hi < lo:
                lo, hi = hi, lo
            if 0 <= hi - lo <= 60:      # sane series; avoid pathological blow-up
                out.update(str(n) for n in range(lo, hi + 1))
            else:                        # too wide → keep endpoints only
                out.update({str(lo), str(hi)})
            continue
        ms = _LANGE_SINGLE_RE.match(tok)
        if ms:
            out.add(ms.group(1))         # numeric core (drops the letter suffix)
        else:
            out.add(tok.lower())         # unparseable → verbatim self-match
    return out


_SUB_VARIANT_REFS = frozenset({
    "schou", "nmd", "aagaard", "schive", "skjoldager",
    "bruun_collection_id", "sieg",
})


# (sub-variant key, number, normalised nominal) → the type-level index bases
# whose records list that number (e.g. Christian IV Schou 2 → Hede 25 AND
# Hede 28). Built per entity by `_build_subvariant_claims`; a match resting on
# such a number alone is not evidence (Schou restarts per type, §9.4).
_SUBVAR_CLAIMS: dict = {}


def _build_subvariant_claims(seeds_by_id: dict, entity_id) -> dict:
    claims: dict = defaultdict(set)
    for coin in seeds_by_id.values():
        refs = _catalog_refs(coin, entity_id)
        bases = {f"{k}={m.group(1)}" for k, v in refs.items()
                 if k.split("/", 1)[0] in ("hede", "galster", "km")
                 for x in str(v).split("|") if (m := re.match(r"\s*(\d+)", x))}
        if not bases:
            continue
        nom = _normalise_nominal(coin.get("nominal"))
        for k, v in refs.items():
            if k.split("/", 1)[0] in _SUB_VARIANT_REFS:
                for n in _lange_numbers(v):
                    claims[(k, n, nom)].update(bases)
    return claims


def _subvariant_only_ambiguous(refs_a: dict, refs_b: dict, coin_a: dict) -> bool:
    """True when the two records share only sub-variant registers and every
    number they agree on is listed by two or more type-level indices of the
    same nominal — the agreement then cannot tell which type it is."""
    shared = set(refs_a) & set(refs_b)
    if not shared or any(k.split("/", 1)[0] not in _SUB_VARIANT_REFS for k in shared):
        return False
    nom = _normalise_nominal(coin_a.get("nominal"))
    for k in shared:
        common = _lange_numbers(refs_a[k]) & _lange_numbers(refs_b[k])
        if any(len(_SUBVAR_CLAIMS.get((k, n, nom), ())) <= 1 for n in common):
            return False
    return True


def _subvariant_only_disagreement(refs_a: dict, refs_b: dict) -> list[str] | None:
    """The shared keys on which two records disagree, when EVERY one of them
    is a sub-variant register (Schou, Sieg, …) and nothing type-level is
    shared; otherwise None."""
    shared = set(refs_a) & set(refs_b)
    if not shared or any(k.split("/", 1)[0] not in _SUB_VARIANT_REFS for k in shared):
        return None
    bad = [k for k in shared
           if _catalog_chain_consistent({k: refs_a[k]}, {k: refs_b[k]})[0] == "disagree"]
    return bad or None


def _weak_veto_keys(result: dict, a: dict, b: dict, refs_a: dict, refs_b: dict):
    """For a `no_match`, the catalogue keys a unifying record must cover when
    the contradiction is WEAK (a list, possibly empty); None when it is strong.
    Weak: only sub-variant numbers differ (Schou 50 / Schou 41), only the year
    or mint fallback differs, or the weight differs by 5-10 %. Strong (always
    a veto): nominal, a type-level index, both-attested metal, forgery, the
    2.5x weight gate, the Hede series."""
    last = (result.get("why") or [""])[-1]
    if last.startswith("catalog disagree"):
        return _subvariant_only_disagreement(refs_a, refs_b)
    if last.startswith("fallback disagrees"):
        return []
    if last.startswith("weight:") and "Δ > 5%" in last:
        # Up to 10 % with the same nominal is specimen wear, not a
        # contradiction (curator 2026-10-17); beyond that the band of the
        # class's specimens decides (`_WeakVetoIndex._continuous`).
        if _nominals_equal(a, b) and _weight_diverges(a, b, tol_rel=0.10) is False:
            return ["@free"]
        return ["@weight"]
    return None


def _tl_bases(v) -> set[str]:
    """Base numbers of a type-level index value as `_type_level_conflict`
    reads them («99D» → 99, «A433» → A433, «EC 1 340.2» → 340)."""
    return {m.group(1) for x in str(v).split("|")
            if (m := re.match(r"\s*(?:EC\s+\w+\s+)?([A-Za-z]?\d+)", x))}


def _type_level_conflict(refs_a: dict, refs_b: dict) -> bool:
    """True when the two records share a type-level register (Hede, KM,
    Galster, Dav, Fr, …) whose BASE numbers do not overlap — two different
    types, not sub-variants of one (§9.4)."""
    def bases(v):
        return {m.group(1) for x in str(v).split("|")
                if (m := re.match(r"\s*(?:EC\s+\w+\s+)?([A-Za-z]?\d+)", x))}
    for k in set(refs_a) & set(refs_b):
        if k.split("/", 1)[0] in _SUB_VARIANT_REFS or k in ("hede_volume", "others", "numista"):
            continue
        ba, bb = bases(refs_a[k]), bases(refs_b[k])
        if ba and bb and not (ba & bb):
            return True
    return False


class _WeakVetoIndex:
    """Per confident-connected component: decides whether a WEAK `no_match`
    between x and y is overruled by a third member z whose type-level index
    unifies them (`_unifies`), with z's nominal equal to both. Built once per
    component so the per-pair test stays cheap.

    Why (curator 2026-10-17, undated-coins plan row 4): PASS 2 used to turn
    EVERY `no_match` inside a component into a transitive no_merge, so a
    weak contradiction between two thin records (KMM «Schou 50» vs «Schou
    41», no shared Hede; a year difference with no shared catalogue) split a
    type whose own Hede page lists both — Hede 139A came out in eleven
    classes. A strong contradiction (nominal, a type-level index, a
    both-attested metal, forgery) is never overruled."""

    def __init__(self, members, seeds_by_id, entity_id):
        self.seeds = seeds_by_id
        self.refs = {m: _catalog_refs(seeds_by_id[m], entity_id) for m in members}
        self.nom = {m: (lambda n: _MATCH_NOMINAL_EQUIV.get(n, n))(
                        _normalise_nominal(seeds_by_id[m].get("nominal"))) for m in members}
        self.cands: dict = defaultdict(list)
        for m in members:
            if self.nom[m] and any(k.split("/", 1)[0] not in _SUB_VARIANT_REFS
                                   for k in self.refs[m]):
                self.cands[self.nom[m]].append(m)
        self._agree: dict = {}
        # Weight breaks per nominal: steps wider than 5 % in the sorted band.
        self.breaks: dict = {}
        by_nom: dict = defaultdict(list)
        for m in members:
            w = _weight_repr(seeds_by_id[m])
            if w and self.nom[m]:
                by_nom[self.nom[m]].append(w)
        for n, ws in by_nom.items():
            ws = sorted(ws)
            self.breaks[n] = [x for x, y in zip(ws, ws[1:]) if (y - x) / ((x + y) / 2) > 0.05]

    def _agrees(self, x):
        if x not in self._agree:
            rx = self.refs[x]
            self._agree[x] = {z for z in self.cands.get(self.nom[x], ())
                              if z != x and _catalog_chain_consistent(self.refs[z], rx)[0] == "agree"}
        return self._agree[x]

    def _continuous(self, nom, wa, wb):
        lo, hi = sorted((wa, wb))
        return not any(lo <= b < hi for b in self.breaks.get(nom, ()))

    def overruled(self, result, x, y) -> bool:
        a, b = self.seeds[x], self.seeds[y]
        keys = _weak_veto_keys(result, a, b, self.refs[x], self.refs[y])
        if keys is None or not self.nom[x] or self.nom[x] != self.nom[y]:
            return False
        # match_pair reports only the FIRST contradiction it meets: a weight
        # gap can hide a different type-level index behind it (Hede 29 vs
        # Hede 57, two Christian V Ducats — fused 2026-10-17 once the weight
        # alone was judged weak). A strong conflict anywhere keeps the veto.
        if _type_level_conflict(self.refs[x], self.refs[y]):
            return False
        if keys == ["@free"]:
            return True
        if "@weight" in keys:
            wa, wb = _weight_repr(a), _weight_repr(b)
            if not (wa and wb):
                return False
            # Worn and full-weight specimens of one type form a continuous
            # band: the two ends may differ by more than 5 % as long as the
            # component's specimens of this nominal leave no step wider than
            # 5 % between them (curator 2026-10-17).
            if not self._continuous(self.nom[x], wa, wb):
                return False
        for z in self._agrees(x) & self._agrees(y):
            if _unifies(self.refs[z], self.refs[x], self.refs[y], keys):
                return True
        return False


def _unifies(refs_z: dict, refs_x: dict, refs_y: dict, keys: list[str]) -> bool:
    """True when record z carries a type-level index and, on every key in
    `keys`, agrees with both x and y — z's catalogue (e.g. a Hede page listing
    «Schou 41-54») makes x's and y's different Schou numbers variants of one
    type (§9.4)."""
    if not any(k.split("/", 1)[0] not in _SUB_VARIANT_REFS
               and k.split("/", 1)[0] not in ("hede_volume",) for k in refs_z):
        return False
    for k in keys:
        if k.startswith("@"):
            continue
        if k not in refs_z:
            return False
        if _catalog_chain_consistent({k: refs_z[k]}, {k: refs_x[k]})[0] != "agree":
            return False
        if _catalog_chain_consistent({k: refs_z[k]}, {k: refs_y[k]})[0] != "agree":
            return False
    return (_catalog_chain_consistent(refs_z, refs_x)[0] == "agree"
            and _catalog_chain_consistent(refs_z, refs_y)[0] == "agree")


# `_catalog_chain_consistent`'s two value patterns, compiled once (it runs
# ~25 M times in a full merge; `re.match` with a pattern string pays the
# re-module cache lookup on every call).
# Christian IV Hede numbers whose sub-letters name different values (see
# `_catalog_refs`); the seed builder splits the same pages per letter
# (`build_hede_denmark_seed._MULTI_VALUE_PAGES`).
_HEDE_LETTER_IS_VALUE_C4 = frozenset({"63", "64"})
_CHAIN_CORE_RE = re.compile(r"^(\d+(?:\.\d+)?)[A-Za-z]{1,2}$")
_CHAIN_DOTNUM_RE = re.compile(r"^(\d+)\.\d+$")


# Krause volumes Hede covers: there a Krause decimal may be a different Hede
# type (KM 32.1 = Hede 91, KM 32.4 = Hede 96), and a record without a Hede
# number cannot show which, so its decimals stay apart.
_HEDE_KM_SCOPES = frozenset({"km/dk", "km/nor", "km/sh"})


def _decimals_may_agree(key: str, refs_a: dict, refs_b: dict) -> bool:
    """Two decimals of one Krause number («172.1» / «172.2») are sub-variants
    of one coin (§9.4) where nothing separates them: in a volume Hede does
    not cover, or when both records carry a Hede / Galster number of the
    same base. Curator 2026-11-16: «правило не повинно бути абсолютним»."""
    if not key.split("/", 1)[0] == "km":
        return False          # Friedberg, Dav, … decimals keep their old reading
    if _page_base_conflict(refs_a, refs_b):
        return False
    if key not in _HEDE_KM_SCOPES:
        return True
    return _shares_load_base(
        {k: v for k, v in refs_a.items() if k.split("/", 1)[0] in ("hede", "galster")},
        {k: v for k, v in refs_b.items() if k.split("/", 1)[0] in ("hede", "galster")})


def _catalog_chain_consistent(refs_a: dict, refs_b: dict):
    """Returns (state, has_overlap):
      state ∈ {'agree', 'disagree', 'no_overlap'}
      has_overlap: True if any shared key

    Multi-catalog tolerance: when ≥2 shared refs AGREE and only ONE
    disagrees, treat the chain as 'agree'. Rationale: catalogue families
    cross-classify the same physical type with different granularities.
    Galster covers parent types; Schou enumerates die / sub-variant
    refinements within a Galster type; Davenport runs at a parallel
    level. So three Bruun lots with Galster=102, Sieg=19, Dav=8226 but
    Schou=8/12/13 are by Galster's reckoning ONE coin with three Schou
    sub-variants — per CLAUDE.md §9a these merge into one entry with
    list-form Schou. Without this tolerance the merger leaves them as
    three phantom unified entries (caught 2026-05-20 audit on Bruun
    4276/4277/4278 Joachimsdaler 1537).

    Schou is the canonical «sub-variant» field on Danish coins (Schou
    catalogue numbers die-variants explicitly). Other sub-variant-style
    fields (`nmd`, `aagaard`, `schive`) follow the same pattern and
    join the sub-variant tolerance list.
    """
    shared = set(refs_a) & set(refs_b)
    if not shared:
        return ("no_overlap", False)
    # Identify «sub-variant» refs — disagreements here are weaker signal
    # because they identify die-variants, sub-types, or specimens rather
    # than coin types themselves. Bruun-collection-id is specimen-level
    # by Bruun's own cataloguing convention (every physical specimen has
    # its own collection id even when of the same coin type) — see §9a.
    # `sieg` is also added: between Hede 1971's printing and modern Sieg-
    # Møntkatalog editions, numbering has shifted (e.g. Hede prints
    # Sieg-112 while modern catalogues use Sieg-96 for the same coin
    # type — see schema.CatalogRefs.sieg_hede1971 docstring). The
    # disagreement is a printing-edition artefact, not a coin-type
    # identity signal — the «what coin is this» question is answered
    # by Hede / Galster / KM / Dav (parent type-level refs), and Sieg
    # follows whichever edition each source happened to cite.
    SUB_VARIANT_REFS = _SUB_VARIANT_REFS

    def _numeric_core(v: str) -> str:
        """Strip trailing alphabetic sub-variant suffix («8226A» →
        «8226»). Catalogue convention: a single letter (occasionally
        two) appended to a base catalogue number marks a die-variant
        or sub-type of the same parent. Tolerated as same when the
        broader catalogue chain confirms identity."""
        m = _CHAIN_CORE_RE.match(v.strip())
        return m.group(1) if m else v.strip()

    def _parent_of_dotnum(v: str) -> str | None:
        """Return parent of a dot-numeric sub-variant («70.1» → «70»),
        or None if the value isn't dot-numeric. Used for bare-vs-sub
        catalog-ref tolerance: when ucoin/Numista publish bare «KM-70»
        and Hede/NumisMaster publish specific «KM-70.1», they refer to
        the same Krause-Mishler parent type and should merge.

        Asymmetric: ONLY when one side is bare and the other is
        dot-form is this loosening applied — two distinct dot-form
        sub-variants («70.1» and «70.2») remain different so curator
        sub-variant distinctions stay intact. Same applies to KM «1.1»
        ↔ «1» (parent type) but NOT KM «1.1» ↔ «1.2»."""
        m = _CHAIN_DOTNUM_RE.match(v.strip())
        return m.group(1) if m else None

    agreeing: list[str] = []
    disagreeing: list[str] = []
    for k in shared:
        va, vb = refs_a[k], refs_b[k]
        # Lange-specific value comparison (comma lists + numeric ranges) —
        # see `_lange_numbers`. Bypasses the generic «|»-split path for this
        # register only; other registers fall through unchanged.
        if k.split("/", 1)[0] == "lange":
            if _lange_numbers(va) & _lange_numbers(vb):
                agreeing.append(k)
            else:
                disagreeing.append(k)
            continue
        if (k.split("/", 1)[0] in ("schou", "sieg")
                and _lange_numbers(va) & _lange_numbers(vb)):
            # A number inside a printed range of the same scoped sub-variant
            # catalogue («Schou 32» ∈ «Schou 29-32»), letter suffixes collapsed
            # (§9.4; curator 2026-10-17). Not for type-level registers: a
            # museum's «Hede 21-23» means «one of three types», not a range of
            # die variants of one.
            agreeing.append(k)
            continue
        sa = set(va.split("|"))
        sb = set(vb.split("|"))
        # Case-insensitive value match (§9.4 index normalisation, user
        # direction 2026-06-08): «55C» ≡ «55c». Compare lower-cased sets
        # so a pure case-variant counts as agreement, not disagreement.
        if {x.lower() for x in sa} & {x.lower() for x in sb}:
            agreeing.append(k)
            continue
        # Loosened match: compare numeric cores (8226A ≡ 8226). Applied
        # only when both sides have non-empty numeric cores; cross-
        # variant identity is the catalogue-convention reading.
        cores_a = {_numeric_core(v) for v in sa}
        cores_b = {_numeric_core(v) for v in sb}
        if cores_a & cores_b:
            agreeing.append(k)
            continue
        # Bare-vs-dot-numeric tolerance («70» ≡ «70.1»). Asymmetric: one
        # side must be bare (no dot-form), the other side's dot-num
        # parent must equal the bare side. Two distinct dot-forms
        # («70.1» ≢ «70.2») stay disagreeing: Krause's decimals of one
        # number often belong to different Hede types (KM 32.1 = Hede 91,
        # KM 32.4 = Hede 96, the rest of KM 32 = Hede 93 — measured
        # 2026-11-12, when treating them as one coin fused all three).
        parents_a = {p for p in (_parent_of_dotnum(v) for v in sa) if p}
        parents_b = {p for p in (_parent_of_dotnum(v) for v in sb) if p}
        # bare-a meets dot-b: cores_a (which equals sa for bare values)
        # intersects with parents_b
        if (cores_a & parents_b) or (cores_b & parents_a):
            agreeing.append(k)
        elif (parents_a & parents_b) and _decimals_may_agree(k, refs_a, refs_b):
            # Two decimals of one Krause number («172.1» / «172.2») are
            # sub-variants of one coin by default (§9.4); they stay apart
            # only when Hede or Galster gives the two records different
            # bases (KM 32.1 = Hede 91 against KM 32.4 = Hede 96). Curator
            # 2026-11-16: «правило не повинно бути абсолютним».
            agreeing.append(k)
        else:
            disagreeing.append(k)
    if not disagreeing:
        return ("agree", True)
    # Tolerance: at least ONE type-level (non-sub-variant) ref agrees
    # AND every disagreement is a sub-variant field → still agree.
    # Type-level agreement (Hede, Galster, KM, Dav, Davenport, Fr,
    # Lange) establishes coin-type identity; sub-variant disagreements
    # (Schou, Sieg, NMD, Aagaard, Schive, Skjoldager, bruun_collection_
    # id) are die-variants / specimens / catalogue-edition splits.
    # Concrete cases:
    #   - Hede agrees + Schou differs → same coin (Schou = die-variants)
    #   - Hede agrees + Sieg differs → same coin (Sieg-1971 vs modern)
    #   - Galster agrees + Schou + bruun_coll_id differ → same coin
    #     (multi-specimen merge per §9a)
    # Scope-aware sub-variant test: scoped keys («schou/christian iv»,
    # «hede/frederik iii», «galster/c4g») carry a «base/scope» shape.
    # Strip the scope so the membership test matches the bare catalogue
    # name in SUB_VARIANT_REFS. Without this, ruler-scoped `schou` keys
    # would be mis-classified as type-level (they contain «/») and the
    # «Hede agrees + Schou differs → same coin» tolerance would break.
    def _base(k):
        return k.split("/", 1)[0]
    # Numista N# is a SOFT type-level ref: Numista routinely mints a SEPARATE
    # N# for each sub-letter variant of ONE strong-catalogue type (Hede 32A →
    # N#444851, 32B → N#444852; Hede 11A/11C → two N#). When a STRONG parent
    # catalogue (Hede / KM / Galster / Dav / Fr / Lange — one number per coin
    # TYPE within scope) AGREES, a Numista N# disagreement is a sub-variant
    # split, not different-type evidence → tolerate it (the two N# accumulate
    # into the merged entry's list-form `numista` per §9a). When numista is the
    # ONLY shared type-level ref (no strong parent agrees), it stays a HARD
    # discriminator: two distinct N# with nothing else shared are different
    # types. (2026-06-09 — verified the 7 flagged pairs are Numista typology in
    # the harvested data, not a project split.)
    _STRONG_PARENT_CATALOGUES = {
        "hede", "km", "galster", "dav", "davenport", "fr", "friedberg", "lange",
    }
    strong_parent_agrees = any(
        _base(k) in _STRONG_PARENT_CATALOGUES for k in agreeing
    )
    tolerable_disagree = set(SUB_VARIANT_REFS)
    if strong_parent_agrees:
        tolerable_disagree.add("numista")
    non_subvariant_agree = [
        k for k in agreeing if _base(k) not in SUB_VARIANT_REFS
    ]
    blocking_disagree = [
        k for k in disagreeing if _base(k) not in tolerable_disagree
    ]
    if (len(non_subvariant_agree) >= 1
            and not blocking_disagree):
        return ("agree", True)
    return ("disagree", True)


def _year_first(coin):
    return coin.get("year_first")


def _year_last(coin):
    return coin.get("year_last") or coin.get("year_first")


# One register written two ways: Bruun «FL# 2», the Galster seeds «Fritze
# Lindahl# 34-41» (Lindahl, NNÅ 1955).
_OTHERS_REGISTER_ALIASES = {"fl": "fritze lindahl"}

_OTHERS_RE = re.compile(r"^\s*(.*?)\s*#\s*(.+?)\s*$")


def _others_registers(coin: dict) -> dict[str, set[str]]:
    """`catalog.others` («Jesse# 484», «Fritze Lindahl# 34-41») as
    {register (case-folded): {values}}."""
    out: dict[str, set[str]] = {}
    oth = (coin.get("catalog") or {}).get("others") or []
    for t in (oth if isinstance(oth, list) else [oth]):
        m = _OTHERS_RE.match(str(t))
        if m and m.group(1):
            reg = m.group(1).casefold()
            reg = _OTHERS_REGISTER_ALIASES.get(reg, reg)
            out.setdefault(reg, set()).add(m.group(2).casefold())
    return out


def _span(v: str):
    m = re.fullmatch(r"(\d+)(?:\s*-\s*(\d+))?", v)
    return (int(m.group(1)), int(m.group(2) or m.group(1))) if m else None


def _others_agree(a: dict, b: dict) -> str | None:
    """The first register both records give in `others` with a common value —
    equal, or overlapping printed numbers / ranges («34-41» and «34-41», «23»
    inside «10-50»). Agreement only: a register both give with different values
    is NOT a disagreement, because `others` mixes concordances of every
    granularity (curator 2026-10-26: «матчер не читає регістр others»).
    Matching is per entity, so a register name shared by two works in
    different entities (IKMK's «Jesse» for Braunschweig kipper coins vs Jesse's
    Wendischer Münzverein) never meets the other. Reviewed 2026-10-26: the 31
    pairs this joins across all entities are specimens of one type (same
    number, nominal and year) — IKMK Braunschweig 1620-22, Aagaard, B, Jungk,
    JSJ, Lindahl."""
    ra, rb = _others_registers(a), _others_registers(b)
    for reg in sorted(set(ra) & set(rb)):
        if ra[reg] & rb[reg]:
            return reg
        for x in ra[reg]:
            sx = _span(x)
            for y in rb[reg]:
                sy = _span(y)
                if sx and sy and max(sx[0], sy[0]) <= min(sx[1], sy[1]):
                    return reg
    return None


def _years_overlap(a, b):
    af, al = _year_first(a), _year_last(a)
    bf, bl = _year_first(b), _year_last(b)
    if af is None or bf is None:
        return None
    return max(af, bf) <= min(al, bl)


def _accepted(entries):
    """The readings of a list-form measurement field that are not `erroneous`.

    Scoped to MATCHING, and to `erroneous` alone. Both markers are otherwise
    presentational — a marked reading renders and reaches the Δ like any other
    (FieldValue.suspect / .erroneous) — but deciding whether two records are the
    same coin is neither of those. This is §4's «an unverified value cannot
    DISPROVE a merge», one step stronger: a value SHOWN to be wrong cannot
    disprove one either. Without it, the five ducal Goldgulden's blanket
    3,5 g / .986 kept a real KMM specimen of the 1624 Sonderburg type from
    merging into the type it belongs to.

    `suspect` deliberately does NOT filter here: a reading we have not disproved
    is still evidence, and treating a doubt as a disproof is the very confidence
    the two-tier marker exists to avoid.
    """
    if not isinstance(entries, list):
        return entries
    return [e for e in entries
            if not (isinstance(e, dict) and e.get("erroneous"))]


def _fineness_repr(coin) -> float | None:
    f = _accepted(coin.get("fineness"))
    if isinstance(f, (int, float)):
        return float(f)
    if isinstance(f, list):
        vals = [
            e.get("value") for e in f
            if isinstance(e, dict) and isinstance(e.get("value"), (int, float))
        ]
        if vals:
            return sum(vals) / len(vals)
    return None


def _fineness_within(a, b, tol=0.05):
    fa = _fineness_repr(a)
    fb = _fineness_repr(b)
    if fa is None or fb is None:
        return None
    return abs(fa - fb) <= tol


# ---------------------------------------------------------------------------
# Weight tier-1 disambiguator (user-confirmed 2026-05-22)
# ---------------------------------------------------------------------------
#
# Per user direction, weight + fineness form the primary identity vector
# for sub-variant disambiguation. When BOTH coins carry weight_rough_g
# AND the relative gap exceeds the tolerance (default 5%), the matcher
# returns no_match REGARDLESS of catalog-letter agreement.
#
# Rationale — encoded numismatic intuition.
# -----------------------------------------
# Cataloguers regularly cite the same Galster sub-letter (e.g. «92B»)
# for specimens whose physical weight clearly differs beyond expected
# variance. Example: chr_c3g92.htm publishes Galster 92B at 12.12g; the
# Bruun catalogue lot 13057 attests a specimen at 11.05g — both labelled
# «Galster 92B», but with auxiliary catalog refs that diverge (Sieg 4
# vs 16, Schou 48,50 vs 48 alone) and weights ~8.8% apart.
#
# In this regime the physical-specimen identity is the relevant atomic
# unit; cataloguer's sub-letter is an approximation across multiple
# physical specimens. We surface this by keeping the two records as
# distinct unified entries; a curator can later decide whether to fold
# them via §9a multi-specimen merge AFTER additional verification.
#
# Specimen-variance considerations.
# ---------------------------------
# Standard Reichsthaler / well-defined types: ±1-2% specimen variance is
# typical (≤5% covers extremes). Emergency Klippinge / Notmünze:
# variance can reach ±10-15%, but the >5% gap then ALSO usually has
# divergent sub-cataloguing (Sieg numbers, mintmark variants) — which is
# exactly what we want to surface as separate entries. The 5% threshold
# is conservative for cross-source merge; within-source §9a multi-
# specimen merge (where catalog identity is established by the source
# cataloguer themselves) is unaffected.


def _weight_repr(coin) -> float | None:
    """Single representative weight from `weight_rough_g`. Mirrors
    `_fineness_repr` shape: scalar OR list-of-FieldValue.

    A weight marked `suspect` is left out here, unlike in `_accepted`: the
    mark records that the reading cannot stand for the TYPE's weight (a
    clipped or corroded piece), and every caller of this function compares
    types. The reading still renders with its mark (curator 2026-11-03:
    KMM «H 151B» at 0.31 g kept apart from Hede 151 by the 2.5x gate)."""
    w = _accepted(coin.get("weight_rough_g"))
    if isinstance(w, list):
        w = [e for e in w if not (isinstance(e, dict) and e.get("suspect"))]
    if isinstance(w, (int, float)):
        return float(w)
    if isinstance(w, list):
        vals = [
            e.get("value") for e in w
            if isinstance(e, dict) and isinstance(e.get("value"), (int, float))
        ]
        if vals:
            return sum(vals) / len(vals)
    return None


def _same_type_but_for_weight(a: dict, b: dict) -> bool:
    """True when two records agree on EVERY field the merger treats as
    type-identifying — nominal, ruler, both year bounds, mint, metal and the
    whole catalogue dict — and differ only in what they weigh.

    Why this has to bypass the >5%-needs-two-refs gate (curator direction
    2026-09-12). That gate was written for the cross-source case: Bruun's
    8 Skilling at 2.72 g citing «Galster 93» against Galster's own 3.32 g, one
    shared ref, plainly not the same piece. A museum's own specimens of ONE
    type are a different situation: KMM records carry a single Hede number and
    nothing else, so two specimens of the same coin can never reach two shared
    refs, and any wear above 5% split them apart. On a sub-gram billon
    Skilling that is ordinary circulation wear — 1.11 g against 0.948 g is
    17%, and it fragmented one Christian IV 2 Skilling lybsk into three
    unified entries. Measured across the corpus it had split 191 types whose
    every catalogue field agreed.

    The exemption cannot widen into an over-merge: it demands the catalogue be
    IDENTICAL, so it never lets weight similarity stand in for catalogue
    evidence (the 83 different-catalogue groups a looser tolerance would have
    admitted include `Hede 1 / Schou 24` against `Hede 5A / Schou 3`, and a
    `Galster 155` against a `Schou 170` with no shared catalogue at all —
    §9.4 distinct coins). The 2.5x hard gate upstream still applies, so a
    genuine denomination mismatch is still refused.
    """
    for field in ("nominal", "ruler", "year_first", "year_last", "metal"):
        if a.get(field) != b.get(field):
            return False
    if str(a.get("mint")) != str(b.get("mint")):
        return False
    cat_a, cat_b = a.get("catalog") or {}, b.get("catalog") or {}
    if not cat_a or cat_a != cat_b:
        return False          # no catalogue at all proves nothing
    return True


def _nominals_equal(a: dict, b: dict) -> bool:
    """Both nominals present and identical after the synonym fold (or the
    same denomination under two names, `_nominal_equivalent`)."""
    na = _normalise_nominal(a.get("nominal"))
    nb = _normalise_nominal(b.get("nominal"))
    return bool(na) and (na == nb or _nominal_equivalent(na, nb))


def _weight_close_relaxed(a, b) -> bool:
    """With the same nominal and an agreeing scoped index, the weight gate
    widens from 5 % to 10 % (curator 2026-10-17): the index identifies the
    type, the weight only has to stay within specimen wear."""
    return _weight_diverges(a, b, tol_rel=0.10) is False


def _weight_diverges(a, b, tol_rel: float = 0.05) -> bool | None:
    """Tier-1 weight disambiguator.

    Returns:
      True  — both sides have weight AND relative Δ > tol_rel → BLOCK merge.
      False — both sides have weight AND relative Δ ≤ tol_rel → ok.
      None  — at least one side lacks weight → not evaluable, no decision.

    Relative tolerance is computed against the average of the two
    readings to avoid asymmetry. Default 5% covers normal specimen
    variance; gaps beyond it signal a likely different physical type.
    """
    wa = _weight_repr(a)
    wb = _weight_repr(b)
    if wa is None or wb is None:
        return None
    if wa <= 0 or wb <= 0:
        return None
    avg = (wa + wb) / 2
    rel = abs(wa - wb) / avg
    return rel > tol_rel


def _weight_ratio(a, b) -> float | None:
    """Ratio max(w)/min(w) of the two representative weights, or None
    when either side lacks a usable weight. Always ≥ 1.0 when defined."""
    wa = _weight_repr(a)
    wb = _weight_repr(b)
    if wa is None or wb is None or wa <= 0 or wb <= 0:
        return None
    hi, lo = (wa, wb) if wa >= wb else (wb, wa)
    return hi / lo


def _shares_unique_id_ref(refs_a: dict, refs_b: dict) -> bool:
    """True iff the two ref dicts share an AGREEING globally-unique
    identity ref — a Numista N# or a Bruun collection-id.

    These two refs are identity-proof: a Numista N# names exactly one
    catalogue type empire-wide; a Bruun collection-id names exactly one
    physical specimen. A shared+agreeing value on either is conclusive
    same-coin evidence that does NOT collide cross-reign / cross-register
    (unlike a bare km, which can be reused across reigns — e.g. KM#461 on
    both a Christian V and a Frederik IV «2 Ducats» around 1699).

    Used to NARROWLY gate the ruler-string-divergence override in
    `match_pair`: ruler is demoted to advisory only on a shared unique-ID
    ref, never on a bare km/hede-volume collision. See the §dup-audit T1
    note (2026-05-30) at the ruler block.
    """
    GLOBALLY_UNIQUE = {"numista", "bruun_collection_id"}
    for k in (GLOBALLY_UNIQUE & set(refs_a) & set(refs_b)):
        va, vb = refs_a[k], refs_b[k]
        sa = set(va.split("|")) if isinstance(va, str) else {str(va)}
        sb = set(vb.split("|")) if isinstance(vb, str) else {str(vb)}
        if sa & sb:
            return True
    return False


# Base-tier agreement (curator 2026-11-12). Two records whose type-level
# catalogue gives them the same BASE number (Hede 2B / 2C / 2D = Hede 2,
# KM 340.1 / 340.2 = KM 340) are one coin under §9.4 — the sub-letters are
# variations within it (a year, a mint, a mintmaster, a die), and danskmoent
# prints them on one page as the norm. So once ruler, nominal and metal agree,
# a year or mint difference must not vote against the merge, nor may the 5 %
# weight gate split it; a differing Schou / Sieg / Bruun number is the
# sub-variant's own number, not a disagreement. What still separates records
# on a shared base: a different nominal (Hede F2 7A–7G: Portugaløser,
# Rosenobel, Dukat), a different base on another shared type catalogue
# (KM 66 = Hede 118 against KM 67 = Hede 119), a different metal, the 2.5×
# weight gate, and a curator no_merge.
_BASE_LOAD_REGS = ("hede", "galster")         # + scoped km/<register>
_BASE_CONFLICT_REGS = frozenset({"hede", "galster", "km", "dav", "fr", "lange"})


def _km_type_bases(value) -> set[str]:
    """Krause type numbers with their letter, sub-variant decimal dropped:
    «340.2» → 340, «39a» → 39A, «A433» → A433."""
    out = set()
    for tok in re.split(r"[|,]", str(value)):
        mb = re.match(r"\s*([A-Za-z]{0,2}\d+[A-Za-z]?)", tok)
        if mb:
            out.add(mb.group(1).upper())
    return out


def _shares_load_base(ra: dict, rb: dict) -> bool:
    """True when Hede, Galster or a volume-scoped KM gives both records one
    base number (whatever else they disagree on)."""
    for k in set(ra) & set(rb):
        reg = k.split("/", 1)[0]
        if not (reg in _BASE_LOAD_REGS or k.startswith("km/")):
            continue
        _b = _km_type_bases if reg == "km" else _index_bases
        if _b(ra[k]) & _b(rb[k]):
            return True
    return False


def _page_base_conflict(ra: dict, rb: dict) -> bool:
    """True when Hede or Galster gives the two records different bases."""
    for k in set(ra) & set(rb):
        if k.split("/", 1)[0] not in _BASE_LOAD_REGS:
            continue
        ba, bb = _index_bases(ra[k]), _index_bases(rb[k])
        if ba and bb and not (ba & bb):
            return True
    return False


def _base_tier_agrees(ra: dict, rb: dict) -> bool:
    """True when a type-defining catalogue (Hede, Galster, or KM scoped to
    its volume) gives both records the same base number and no shared
    type catalogue gives them different bases. Bare `km` and Dav / Fr /
    Lange can refuse but never carry (bare KM restarts per volume; Sieg is
    left out — its Christian VII numbering changed between editions)."""
    load = False
    for k in set(ra) & set(rb):
        reg = k.split("/", 1)[0]
        if reg not in _BASE_CONFLICT_REGS:
            continue
        # Krause marks a separate type with a letter (KM 39 / 39a, 237 /
        # 237a) and a sub-variant with a decimal (KM 340.1 / 340.2): only
        # the decimal is stripped. Hede / Galster letters are sub-variants.
        _b = _km_type_bases if reg == "km" else _index_bases
        ba, bb = _b(ra[k]), _b(rb[k])
        if not ba or not bb:
            continue
        if not (ba & bb):
            return False
        if reg in _BASE_LOAD_REGS or k.startswith("km/"):
            load = True
    return load


def _index_bases(value) -> set[str]:
    """Base numbers of a type-level index value: «99D» → 99, «340.2» → 340,
    «92AB» → 92; tokens split on «|» and «,»."""
    out = set()
    for tok in re.split(r"[|,]", str(value)):
        mb = re.match(r"\s*(\d+)", tok)
        if mb:
            out.add(mb.group(1))
    return out


def _catalog_strongly_agrees(refs_a: dict, refs_b: dict,
                              min_shared_agreeing: int = 2) -> bool:
    """Strong catalog-agreement test for the weight tier-1 disambiguator.

    Returns True iff:
      (a) refs share ≥ `min_shared_agreeing` keys AND
      (b) every shared key's values overlap (no disagreement on any
          shared key) — strict equality WITHOUT numeric-core normalisation.

    Used to gate weight tier-1 disambiguation:
      - SAME physical type, different preservation (e.g. two specimens
        of KM 19 / Hede 56A with weights 28.8g vs 24.5g due to wear):
        ≥2 type+sub-variant refs agree → True → weight guard does NOT
        fire → merge allowed (per §9a multi-specimen merge).
      - DIFFERENT physical types loosely cataloguing as same parent
        (e.g. Bruun's 8 Skilling 2.72g cited «Galster 93» vs Galster's
        own reference at 3.32g — only galster=93 in common): only 1
        shared ref → False → weight guard fires → no_match.
      - Same parent letter but auxiliary refs disagree (e.g. 92B Galster
        sieg=4 vs 92B Bruun sieg=16): galster agrees + sieg disagrees
        → False (disagreement detected) → weight guard fires.

    Why a strict-equality + min-shared count:
      Per user direction 2026-05-22, when weight diverges > 5% the
      identity of the physical type must be more strongly evidenced
      than a single catalog letter agreement. Wear-only divergence
      typically appears in catalogues that cite ALL the standard refs
      (KM + Hede + Sieg + Schou); cross-source same-letter coincidence
      typically lacks that depth. The min-2 threshold separates these
      two cases cleanly.

    Numeric-core normalisation («92B» ≡ «92») from
    `_catalog_chain_consistent` is INTENTIONALLY NOT applied here —
    Galster letter-suffix is meaningful at the sub-variant level
    («Galster 92» base ≠ «Galster 92B» sub-variant).
    """
    shared = set(refs_a) & set(refs_b)
    # Type-defining authoritative catalogs — one number per coin type
    # within their scope. A single shared+agreeing ref from this set is
    # strong-enough evidence by itself (used to relax min_shared_agreeing
    # for sources that publish only one catalog ref). The check still
    # requires zero disagreements across ALL shared keys.
    #
    # SCOPE-CRITICAL: only keys that are GLOBALLY UNIQUE or already scoped
    # qualify. Per CLAUDE.md §9.4 «catalogue numbers restart within each
    # country / register»:
    #   - bare `km` is AMBIGUOUS (Denmark KM 75 ≠ SH KM 75) — must NOT
    #     count as authoritative on its own. Only the SCOPED form
    #     `km/<register>` (km/dk, km/sh, km/no, etc.) qualifies.
    #   - bare `numista` IS safe — Numista N#s are globally unique.
    #   - bare `bruun_collection_id` IS safe — Bruun catalogue's own
    #     single-source numbering.
    #   - galster/<vol> and hede/<vol> already scoped per ruler-volume.
    #
    # If a coin's catalog has bare `km` (entity without register mapping
    # in `_ENTITY_TO_KM_REGISTER`), it stays bare — and intentionally
    # falls back to the classic ≥2-shared-refs requirement.
    AUTHORITATIVE_TYPE_DEFINING = {
        "numista", "bruun_collection_id",
    }
    has_authoritative_agreement = False
    n_agreeing = 0
    for k in shared:
        va, vb = refs_a[k], refs_b[k]
        sa = set(va.split("|")) if isinstance(va, str) else {str(va)}
        sb = set(vb.split("|")) if isinstance(vb, str) else {str(vb)}
        _reg = k.split("/", 1)[0]
        if sa & sb:
            n_agreeing += 1
            if (k in AUTHORITATIVE_TYPE_DEFINING
                    or k.startswith("km/")
                    or k.startswith("galster/")
                    or k.startswith("hede/")):
                has_authoritative_agreement = True
        elif _reg in _SUB_VARIANT_REFS and (_lange_numbers(va) & _lange_numbers(vb)
                                            or _index_bases(va) & _index_bases(vb)):
            # A number inside the other side's range («Schou 20» against
            # Hede 99D's «20-21») agrees (curator 2026-11-03).
            n_agreeing += 1
        elif _reg in ("hede", "galster", "km") and _index_bases(va) & _index_bases(vb):
            # Same base, different sub-variant (Hede 99D / 99, KM 340.1 /
            # 340.2): §9.4 one coin. A weaker agreement than the full index —
            # it counts, but cannot carry the merge alone; a real
            # disagreement on another shared index still refuses it
            # (Hede 999A = KM 999 against Hede 999B = KM 998; curator
            # 2026-11-03).
            n_agreeing += 1
        else:
            # Any disagreement on a shared key disqualifies — strong
            # agreement requires zero disagreements across shared keys.
            return False
    # Two paths to «strongly agrees»:
    #   (a) classic: ≥ min_shared_agreeing refs in agreement, OR
    #   (b) single-source carry: ≥1 authoritative type-defining ref
    #       (KM / Numista / Bruun-coll-id / galster/vol / hede/vol).
    #       Use this when a source publishes only one catalog ref
    #       (Galster-derived seeds typically have just galster/vol;
    #        Numista pages often carry just N# + a Friedberg cross-ref).
    return n_agreeing >= min_shared_agreeing or has_authoritative_agreement


# Mint spelling aliases — map source-specific variants to a single
# project-canonical lowercased form so cross-source mint comparison
# doesn't false-fail on language / orthography. Each entry: source
# spelling (lowercase) → canonical spelling (lowercase).
#
# Discovered 2026-05-19 during D40 H-case categorisation: 27 of 33
# residual pending entries were «Copenhagen» (NumisMaster English) vs
# «Kopenhagen» (project-canonical Danish/German). 1 case was
# «Rendsborg» (Danish) vs «Rendsburg» (project-canonical German for SH
# towns). Pure normaliser gap, not actual mint divergence.
#
# When extending: keep map-keys lowercase. Match is applied after
# `lower()` + paren-suffix stripping in `_normalise_mints`. Add
# variants ONLY when they refer to the SAME historical mint town —
# never collapse functionally-distinct mints into one canonical form.
_MINT_SPELLING_ALIASES = {
    # Copenhagen — English / historical Danish / Latin → project canonical
    # (German-Danish «Kopenhagen» is the convention per CLAUDE.md §2 / §i18n
    # «mint names use standard academic spellings, identical across languages»;
    # the «Kopenhagen» form is what V1 foundation entries carry).
    "copenhagen": "kopenhagen",
    "københavn": "kopenhagen",
    "kjøbenhavn": "kopenhagen",       # historical Danish (pre-1948 spelling)
    "hafnia": "kopenhagen",            # Latin (Christian IV / Frederik III legends)
    # Rendsburg — Danish vs German for the Schleswig-Holstein town.
    # Project convention: German spelling for SH mints (consistent with
    # other SH towns like Flensburg, Eckernförde, Husum).
    "rendsborg": "rendsburg",
    # Haderslev (DK) ↔ Hadersleben (DE) — same town in Sønderjylland.
    # Carve-out from the «German for SH mints» convention per user
    # direction 2026-05-22 — collapse to the Danish form (matching
    # Hede 1971 + the town's post-1920 official name + majority of
    # our existing data). German-source variants like Numista's
    # «Hadersleben» fold to «Haderslev» at merge time.
    "hadersleben": "haderslev",
    # Helsingør — English «Elsinore» variant
    "elsinore": "helsingør",
    "elseneur": "helsingør",           # French (rare, appears in old auction catalogues)
    # KMM names the island where the coin was struck; the mint on Gotland in
    # the Danish period was Visby (Søren Norby's skillings, Galster 144:
    # «Visby Mint», coinvarieties.com; curator 2026-10-18).
    "gotland": "visby",
}


# Country / region prefix tokens that ucoin and similar sources
# sometimes prepend to mint strings — e.g. ucoin's «Denmark, Copenhagen»,
# «Norway, Christiania», «Sweden, Stockholm». These prefixes carry no
# information beyond what the issuing_entity already encodes; stripping
# them lets the city token reach the alias map.
_MINT_COUNTRY_PREFIXES = frozenset({
    "denmark", "norway", "sweden", "germany", "holstein", "schleswig",
    "schleswig-holstein", "lübeck", "hamburg",
})


def _normalise_mints(mint) -> set[str]:
    if mint is None:
        return set()
    mints = mint if isinstance(mint, list) else [mint]
    out = set()
    for m in mints:
        if not isinstance(m, str):
            continue
        # Strip trailing paren tail «Altona (FK VS)» → «Altona», then
        # split on comma so multi-token shapes like «Denmark, Copenhagen»
        # or «Altona, Kopenhagen» (V1 list-style joined into a string)
        # decompose into individual mint tokens.
        # Also strip a trailing « Mint» / « mint» suffix common in Bruun
        # auction meta («Copenhagen Mint», «Christiania mint» —
        # capitalisation varies) so Bruun mint tokens align with the
        # project-canonical bare-mint form. Shared helper with the seed
        # writer's `_canonicalise_mint`, so the rule cannot drift.
        base = re.sub(r"\s*\([^)]*\)\s*$", "", m).strip()
        base = _strip_mint_suffix(base)
        if not base:
            continue
        tokens = [t.strip().lower() for t in base.split(",") if t.strip()]
        for t in tokens:
            # Skip pure country-prefix tokens (they're scope qualifiers,
            # not mint towns). Keeps the city token for comparison.
            if t in _MINT_COUNTRY_PREFIXES:
                continue
            # Apply spelling-alias canonicalisation so cross-source
            # comparison doesn't false-fail on English/Danish/German
            # variants of the same mint town.
            canonical = _MINT_SPELLING_ALIASES.get(t, t)
            out.add(canonical)
    return out


def _mints_overlap(a, b):
    ma = _normalise_mints(a.get("mint"))
    mb = _normalise_mints(b.get("mint"))
    if not (ma and mb):
        return None
    if ma & mb:
        return True
    # No overlap — check whether either side's mint is curator-attested
    # (`mint_verified: True`). An UNVERIFIED mint is a V1-bootstrap
    # fallback (typically «Kopenhagen» as default for Danish coins) or
    # a parser guess — it cannot DISPROVE a merge against a verified
    # authority like Hede 1971's page header. When one side is verified
    # and the other isn't, return None (unknown) instead of False.
    #
    # When BOTH sides are unverified, the mint signal is fully advisory;
    # also return None to let other signals drive the decision.
    av = bool(a.get("mint_verified"))
    bv = bool(b.get("mint_verified"))
    if av != bv or (not av and not bv):
        return None
    # Both verified, no overlap — real divergence
    return False


# Type-level catalogues: one number == one numismatic TYPE within scope
# (KM register, Hede reign, Galster volume, the global Dav/Fr/Lange/mb/Numista/
# Bruun-collection ids). A shared+agreeing ref here ties two records as the
# SAME type (so a verified mint disagreement between them is a mint-VARIANT,
# not a different coin). The collision-prone sub-variant refs Schou/Sieg/NMD/
# Aagaard/Schive/Skaare are EXCLUDED — a shared Schou number alone does not
# establish type identity (§9.4: Schou restarts per reign and collides across
# minting contexts, e.g. Wolfenbüttel war coinage «Sch 5» vs København
# Speciedaler Schou 5).
_TYPE_LEVEL_CATALOGUES = frozenset({
    "km", "hede", "galster", "dav", "fr", "lange", "davenport",
    "friedberg", "mb", "numista", "bruun_collection_id",
})


def _type_level_numeric_core(v: str) -> str:
    """«8226A» → «8226»: strip a trailing 1-2 letter sub-variant suffix.
    Module-level twin of the nested helper in `_catalog_chain_consistent`."""
    m = re.match(r"^(\d+(?:\.\d+)?)[a-z]{1,2}$", v.strip())
    return m.group(1) if m else v.strip()


def _shares_type_level_catalog(refs_a: dict, refs_b: dict) -> bool:
    """True iff refs_a and refs_b share an AGREEING type-level catalogue ref
    (scope-aware: «km/dk», «hede/christian iv» strip to «km», «hede»). Uses
    case-insensitive + numeric-core («55A»≡«55») value tolerance, matching
    `_catalog_chain_consistent`."""
    for k in (set(refs_a) & set(refs_b)):
        if k.split("/", 1)[0] not in _TYPE_LEVEL_CATALOGUES:
            continue
        va = {x.strip().lower() for x in str(refs_a[k]).split("|")}
        vb = {x.strip().lower() for x in str(refs_b[k]).split("|")}
        if va & vb:
            return True
        ca = {_type_level_numeric_core(x) for x in va}
        cb = {_type_level_numeric_core(x) for x in vb}
        if ca & cb:
            return True
        # Bare-vs-dot-parent tolerance («579» ≡ «579.1»), matching
        # `_catalog_chain_consistent` — KM sub-variants of one parent type
        # are the SAME type for the mint-discriminator's purposes.
        pa = {m.group(1) for x in va if (m := re.match(r"^(\d+)\.\d+$", x))}
        pb = {m.group(1) for x in vb if (m := re.match(r"^(\d+)\.\d+$", x))}
        if (ca & pb) or (cb & pa):
            return True
    return False


# ---------------------------------------------------------------------------
# Match algorithm
# ---------------------------------------------------------------------------


def _hede_series(coin: dict) -> str | None:
    """Which Hede volume series a coin's index belongs to.

    Returns «no» (Hede Norge — danskmoent basenames `nc5h…`, `nf3h…`),
    «dk» (the Danish volumes `c5h…`, `f3h…`), or None when the record
    cites a bare Hede number with no volume (Bruun / KMK / Numista /
    IKMK) — None means «unknown», never «the other one».

    Deliberately keyed on `hede_volume` rather than on the coin's entity:
    a Norwegian coin can legitimately carry a DANISH Hede number. Bruun
    prints exactly that on lot 17085 — a Christiania 2 Ducat catalogued
    «Hede-39 (Denmark)» — and our own `dk-hede-f5h36a/b/c` (Kongsberg,
    Danish volume `f5h`) sit in the `danish_norway` bucket. Deriving the
    series from the entity would mislabel both.
    """
    if not coin:
        return None
    # The Wolfenbüttel section is a series of its own (see
    # `_catalogue_section`); it is known even without a volume code.
    _sec = _catalogue_section(coin)
    if _sec:
        return _sec
    vol = ((coin.get("catalog") or {}).get("hede_volume") or "").strip()
    if not vol:
        return None
    return "no" if vol.lower().startswith("n") else "dk"


# ---------------------------------------------------------------------------
# Shared-register evidence gate (§9.4) — EXPERIMENTAL, default OFF
# ---------------------------------------------------------------------------
#
# Under investigation 2026-07-26. Both gates are no-ops unless the env var
# MERGE_EVIDENCE_GATE is set, so the default build is byte-identical.
#
#   MERGE_EVIDENCE_GATE=r1     — R1 only
#   MERGE_EVIDENCE_GATE=r1r2n  — R1 + narrow R2
#
# R1: a «confident» verdict may not rest on metal+nominal+ruler alone when
#     BOTH records carry catalogue refs and share NO register (§9.4 over-merge
#     trap). Demoted to low_confidence so it surfaces in match_uncertainty.
# R2 (narrow): a no_match produced ONLY by the SOFT weight tier-1 gate between
#     two records sharing no register is «absence of evidence», not evidence of
#     difference — returned as `abstain` so PASS 2 does not register it as an
#     auto no_merge that vetoes a legitimate transitive union. Hard gates
#     (hede-series, ratio>2.5, both-metal-attested, forgery, §9.4 nominal/mint)
#     stay real no_match.
_EVIDENCE_GATE = os.environ.get("MERGE_EVIDENCE_GATE", "").strip().lower()
_SOFT_WEIGHT_MARK = "tier-1 disambiguator"


def _no_shared_register(coin_a: dict, coin_b: dict, entity_id: str | None) -> bool:
    """True when both sides carry catalogue refs and the register-key sets are
    disjoint. A ref-less side is «unknown», never «disjoint» (§4 convention)."""
    ra = _catalog_refs(coin_a, entity_id)
    rb = _catalog_refs(coin_b, entity_id)
    return bool(ra) and bool(rb) and not (set(ra) & set(rb))


# --- corpus-wide index-equivalence graph (R1 corroboration) ---------------
#
# A pair whose register KEYS are disjoint may still be catalogue-evidenced
# INDIRECTLY: if any third record in the corpus carries BOTH registers with
# those values, it ATTESTS that the two indices name one coin. Example —
# `dk-numista-98995` publishes km/nor=133 together with hede/christian v=52,
# so a km-only NumisMaster record and a hede-only Hede page for that type are
# tied by a real catalogue chain, not by ruler+nominal coincidence. Splitting
# such a pair would destroy a useful merge; only the UNCORROBORATED disjoint
# pairs are the §9.4 over-merge trap.
_INDEX_EQUIV: set | None = None


def _ref_value_variants(v) -> set[str]:
    """Value forms to index: verbatim, numeric core («55a»→«55»), and
    dot-parent («70.1»→«70») — mirroring `_catalog_chain_consistent`."""
    out: set[str] = set()
    for x in str(v).split("|"):
        x = x.strip().lower()
        if not x:
            continue
        out.add(x)
        if (m := re.match(r"^(\d+(?:\.\d+)?)[a-z]{1,2}$", x)):
            out.add(m.group(1))
        if (m := re.match(r"^(\d+)\.\d+$", x)):
            out.add(m.group(1))
    return out


def _index_equiv_graph() -> set:
    """Lazily build the corpus-wide co-occurrence edge set."""
    global _INDEX_EQUIV
    if _INDEX_EQUIV is not None:
        return _INDEX_EQUIV
    edges: set = set()
    by_id, home = _load_all_seeds()
    for cid, coin in by_id.items():
        refs = _catalog_refs(coin, home.get(cid))
        nodes = [(k, v) for k, vv in refs.items() for v in _ref_value_variants(vv)]
        for i in range(len(nodes)):
            for j in range(i + 1, len(nodes)):
                if nodes[i][0] != nodes[j][0]:
                    edges.add(frozenset({nodes[i], nodes[j]}))
    _INDEX_EQUIV = edges
    return edges


def _index_equivalence_corroborated(coin_a: dict, coin_b: dict,
                                    entity_id: str | None,
                                    skip: tuple = ()) -> bool:
    """True when some third record attests that a register/value of A names
    the same coin as a register/value of B."""
    g = _index_equiv_graph()
    na = {(k, v) for k, vv in _catalog_refs(coin_a, entity_id).items()
          if not k.startswith(skip) for v in _ref_value_variants(vv)}
    nb = {(k, v) for k, vv in _catalog_refs(coin_b, entity_id).items()
          if not k.startswith(skip) for v in _ref_value_variants(vv)}
    for x in na:
        for y in nb:
            if x[0] != y[0] and frozenset({x, y}) in g:
                return True
    return False


def _shared_value_unscoped(coin_a, coin_b, entity_id) -> bool:
    """A register value both sides give, ignoring the ruler / volume scope
    suffix (a record without a ruler carries bare «hede»)."""
    def _n(c):
        return {(k.split("/")[0], v) for k, vv in _catalog_refs(c, entity_id).items()
                if k.split("/")[0] not in ("numista", "bruun_collection_id")
                for v in _ref_value_variants(vv)}
    return bool(_n(coin_a) & _n(coin_b))


# Reign gate (curator 2026-11-03): a record dated only by its ruler's reign
# says nothing about WHICH coin of that reign it is. `REIGN_GATE=0` switches
# it off for a comparison run.
_REIGN_GATE = os.environ.get("REIGN_GATE", "1") != "0"


# Hede-base rule (curator 2026-11-05, CLAUDE.md §9.4): classes of one entity
# that share a Hede base number under the same ruler («130», «130B», «130c»)
# are ONE coin, whatever their years — the sub-letter is a variation of the
# base type. The pairwise matcher could not see it: a sub-letter record met
# its base only through a stale bare «N» (dropped since 27cc049), and year /
# weight fallbacks refused the rest, so one Hede type sat in two to five
# classes (Hede 134 in two classes of 248 and 240 seeds; Hede 95 / 116 in five).
# The rule joins the classes AFTER the confident pass, and only a whole group
# whose every pair of classes is compatible — same nominal (`_nominals_equal`,
# a class with no nominal is neutral), same metal (silver = billon; sources
# label the same alloy either way), one Hede base, no explicit curator
# no_merges between them. A chain through a neutral class must not carry a
# conflict («1 Skilling» — «(?)» — «4 Skilling»), so one incompatible pair
# refuses the whole group, which is then left to the curator. ON by default
# since 2026-11-23 (V2_DECISIONS D57): the curator reviewed every group the
# rule would join across finals (output/review/hede_base_groups.html, down to
# 0) and named the members absorb's self-union alone held to their coin.
# `HEDE_BASE=0` turns it off for a comparison run (`HEDE_BASE_DUMP=<file>`
# writes every refused group with its classes' members, `HEDE_BASE_EQUIV_LOG=1`
# prints groups joined only through a nominal equivalence).
_HEDE_BASE_RULE = os.environ.get("HEDE_BASE", "1") != "0"
# Untied-edge gate (step 2a', curator 2026-11-12). UNTIED_GATE=0 turns it off.
_UNTIED_GATE = os.environ.get("UNTIED_GATE", "0") == "1"
_HEDE_BASE_TOKEN = re.compile(r"^\s*(\d+)[A-Za-z]*\s*$")


def _class_majority(values):
    vals = [v for v in values if v]
    if not vals:
        return None
    return Counter(vals).most_common(1)[0][0]


_YEAR_KEYS = ("year_first", "year_last", "year_label", "year_ranges", "year_verified")


def _shm_yields(members: list[dict]) -> list[dict]:
    """The members of one class, SHM's dating and mint left out where another
    source has them. SHM's dating is the reign or an older literature's frame
    with no basis stated and differs between records of one type (Galster 4:
    also 1403–1420; Galster 23D: 1481–1483), and single records give another
    town (Galster 36 Aalborg: 2 of 243 «Malmø»). The museum attests the piece,
    its weight and its number; the rest fills gaps only (2026-12-02). Copies:
    the seeds stay whole. A marked mint or year stays, to be shown as marked.
    Its doubt between two issuers («Kristofer av Bayern; Kristian I») goes too
    once the coin sits in a class whose other sources name the issuer.
    Its «Silver», written on every alloy, confirms no billon: a class whose
    other sources say billon only keeps their flag."""
    def shm(m):
        return (m.get("id") or "").startswith("shm-")
    others = [m for m in members if not shm(m)]
    dated = any(m.get("year_first") for m in others)
    minted = any(m.get("mint") for m in others)
    ruled = any(m.get("ruler") for m in others)
    billon = {m.get("metal") for m in others if m.get("metal")} == {"billon"}
    if not (others and (dated or minted or ruled or billon)):
        return members
    out = []
    for m in members:
        if shm(m):
            m = dict(m)
            unc = dict(m.get("uncertainty") or {})
            if dated:
                for k in _YEAR_KEYS:
                    m.pop(k, None)
                unc.pop("year", None)
            if minted and not m.get("mint_mark"):
                m["mint"] = None
                m["mint_verified"] = False
                unc.pop("mint", None)
            if ruled and not m.get("ruler"):
                unc.pop("ruler", None)
            if billon and m.get("metal") == "silver":
                m["metal_verified"] = False
            m.pop("uncertainty", None)
            if unc:
                m["uncertainty"] = unc
        out.append(m)
    return out


def _galster_bases(refs: dict) -> set[str]:
    """«galster/hans:31», «…:31B» of a `_catalog_refs` result → scoped bases."""
    return {f"{reg}:{b}" for reg, val in refs.items()
            if reg.split("/")[0] == "galster" for b in _index_bases(val)}


def _hede_base_groups(uf, seeds_by_id, entity_id):
    """Groups of class roots sharing a ruler-scoped Hede base, and per root
    its Hede bases {scope: {base}}, majority nominal and metal."""
    info: dict[str, dict] = {}
    key_roots: dict[tuple, set] = defaultdict(set)
    for root, members in uf.classes().items():
        # A curator-excluded seed is no member of any group (curator
        # 2026-11-07). A plain exclusion removes the WHOLE class its seed sits
        # in (absorb `_coin_exclusion_hit`), so a class holding even ONE such
        # seed is already gone from final: it must neither count as a refusal
        # nor be joined to a live class, which absorb would then drop with it
        # (curator 2026-11-10; the gold off-strikes of Hede 98 / 99 / 100A /
        # 61 sat in classes with an NGC or Numista record of the same piece,
        # so the former `all(...)` test kept them in and reported 6 false
        # refusals).
        _excl = _all_excluded_seed_ids()
        if any(m in uf.isolated or m in _excl for m in members):
            continue
        bases: dict[str, set] = defaultdict(set)
        # Hede series of the members giving each base (`_hede_series`: Norge,
        # Danish volumes, a section such as Wolfenbüttel; None = unknown).
        series: dict[tuple, set] = defaultdict(set)
        noms, metals = [], []
        for mid in members:
            c = seeds_by_id.get(mid)
            if c is None:
                continue
            for k, v in _catalog_refs(c, entity_id).items():
                if not k.startswith("hede/"):
                    continue
                for tok in str(v).split("|"):
                    m = _HEDE_BASE_TOKEN.match(tok)
                    if m:
                        bases[k].add(m.group(1))
                        _s = _hede_series(c)
                        if _s:
                            series[(k, m.group(1))].add(_s)
            n = _normalise_nominal(c.get("nominal"))
            if n and n != "(?)":
                noms.append(n)
            mt = c.get("metal")
            if mt:
                metals.append("silver" if mt in _SILVER_BILLON else mt)
        info[root] = {"bases": bases, "series": series,
                      "nominal": _class_majority(noms),
                      "metal": _class_majority(metals)}
        for k, bs in bases.items():
            for b in bs:
                key_roots[(k, b)].add(root)
    par: dict[str, str] = {}

    def f(x):
        par.setdefault(x, x)
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    def link(rs):
        rs = sorted(rs)
        for r in rs[1:]:
            a, b = f(rs[0]), f(r)
            if a != b:
                par[max(a, b)] = min(a, b)
    # One base number in two Hede series (Norge 39 and Danish 39, Danish 6
    # and Wolfenbüttel 6) names two coins: link classes only within their
    # series, and leave a class of unknown series out, since it cannot be
    # told which one it belongs to (curator 2026-11-07, type Ж).
    for key, roots in key_roots.items():
        present = set().union(*(info[r]["series"].get(key, set()) for r in roots))
        if len(present) <= 1:
            link(roots)
            continue
        for s in present:
            link([r for r in roots if s in info[r]["series"].get(key, set())])
    groups: dict[str, list] = defaultdict(list)
    for r in par:
        groups[f(r)].append(r)
    return [sorted(g) for g in groups.values() if len(g) > 1], info


# Nominal equivalences the SOURCES declare (curator 2026-11-05: «врахування
# еквівалентів номіналу»). A source that prints one coin under two names —
# «16 Skilling = 1 Mark», «⅛ Speciedaler (12 Skilling)», «12 Mark = 3 Kroner»,
# «1 Dukat (12 Mark)», «1/6 Speciedaler/10 Schilling …» — attests that the two
# names are one value. Collected from every seed's raw nominal; used ONLY by
# the Hede-base group check, where the shared Hede base already identifies the
# type. Direct pairs only, no transitive chaining (a value gloss is valid for
# its own coin and period: 1 Speciedaler is 60 S.-H. Schilling and 96 Danish
# skilling at once). Either side may additionally match through the bare-unit
# wildcard (`_nominal_wildcard_match`: «daler» ~ «speciedaler»).
_NOMINAL_GLOSS_SPLIT = re.compile(r"\s*=\s*|\s*\(|\)|\s+/\s*|(?<=[^\W\d_])/(?=\s*\S)")
_DECLARED_NOMINAL_EQUIV: dict[frozenset, str] = {}


def _declared_nominal_pairs(raw) -> list[tuple[str, str]]:
    """Normalised (A, B) pairs one raw nominal declares equal."""
    if not raw or not isinstance(raw, str):
        return []
    parts = [p for p in (_normalise_nominal(x) for x in _NOMINAL_GLOSS_SPLIT.split(raw))
             if p and p != "(?)"]
    parts = list(dict.fromkeys(parts))
    return [(a, b) for i, a in enumerate(parts) for b in parts[i + 1:]]


# Numista titles a type by both its names («1 Speciesthaler / 60 Schilling
# Courant - Christian VII») while its value field carries one («1
# Speciesthaler»), and the seed takes the value field. The title's first
# segment is Numista's own declaration that the two names are one coin
# (curator 2026-11-07, Hede C7 39). Only a «A / B» segment counts: other
# title segments are type descriptions, not names.
_NUMISTA_TITLE_RE = re.compile(r"^Numista N#\d+ — (.+?)(?: - |$)")


def _numista_title_names(c) -> str | None:
    for s in c.get("sources") or []:
        m = _NUMISTA_TITLE_RE.match(str((s or {}).get("ref") or ""))
        if m and " / " in m.group(1):
            return m.group(1)
    return None


def _collect_declared_nominal_equiv(seeds) -> None:
    for c in seeds:
        for a, b in _declared_nominal_pairs(c.get("nominal")):
            _DECLARED_NOMINAL_EQUIV.setdefault(frozenset({a, b}), f"{c.get('id')}: {c.get('nominal')}")
        title = _numista_title_names(c)
        for a, b in _declared_nominal_pairs(title):
            _DECLARED_NOMINAL_EQUIV.setdefault(frozenset({a, b}), f"{c.get('id')}: Numista title «{title}»")


def _nominal_like(x: str, y: str) -> bool:
    return x == y or _nominal_wildcard_match(x, y)


# An off-strike, trial strike, forgery or lead piece is never «the same name»
# as the circulation coin whose name it carries («Guldafslag af Skilling»).
_NOMINAL_SPECIAL_RE = re.compile(
    r"afslag|off-?strike|off-?metal|forfalsk|falsk|forgery|pr[oø]vem[oø]nt|\blead\b|\bbly\b")


# Spelling noise in the names the Hede-base check compares (curator 2026-11-05:
# «нормалізація номіналів (toskilling = 2 skilling, krone-skilling =
# kroneskilling, gold krone = krone, etc)»). Comparison only: the stored
# nominals are untouched, and nothing here reaches the pair matcher or the
# classifier (the shared table `lib.nominal_synonyms` is left alone).
#
# - a tail after «;» is a remark, not the name («2 skilling; samtidig
#   forfalskning?» keeps its forgery word for `_NOMINAL_SPECIAL_RE`, which runs
#   on the raw class nominal first);
# - a trailing «?» is the source's own doubt: the name stays, marked uncertain;
# - a name that is only digits or only «?» is not a name, and is not let
#   through: the one live case is a Hede page title for three coins cut to
#   «1» («1, 2 og 3 speciedaler», Hede 61); KMM's year-for-nominal records
#   («1624», «1525») are all scope-dropped stubs;
# - Danish number words fused with «skilling» are the number («toskilling»);
# - a mint name inside the nominal is not part of it («dukat kobenhavn»);
# - qualifiers of the unit — lybsk, norsk, dansk(e), kurant, rigsmont,
#   hebraeisk, rigsbank(tegn), schleswig-holsteinisch(er) — are kept as a set
#   beside the core name, so word order does not matter
#   («lybsk blaffert» = «blaffert lybsk») and a bare name
#   matches a qualified one («sosling» ~ «sosling lybsk»; curator: not a strict
#   red flag), while two DIFFERENT qualifiers still conflict (norsk vs lybsk).
_SKILLING_NUMBER_WORDS = {
    "to": "2", "tre": "3", "fire": "4", "fir": "4", "seks": "6", "otte": "8",
    "tolv": "12", "seksten": "16", "fireogtyve": "24",
}
_SKILLING_WORD_RE = re.compile(
    r"\b(" + "|".join(sorted(_SKILLING_NUMBER_WORDS, key=len, reverse=True)) + r")skilling\b")
_NOMINAL_QUALIFIERS = {
    "lybsk": "lybsk", "lybske": "lybsk", "lubisch": "lybsk", "lubsch": "lybsk",
    "lubische": "lybsk", "lubsche": "lybsk", "norsk": "norsk", "norske": "norsk",
    "dansk": "dansk", "danske": "dansk", "kurant": "kurant", "courant": "kurant",
    "rigsmont": "rigsmont", "hebraeisk": "hebraeisk",
    "rigsbanktegn": "rigsbank", "rigbanktegn": "rigsbank",
    "schleswig-holsteinischer": "sh", "schleswig-holsteinisch": "sh",
}
_NOMINAL_MINT_WORDS = frozenset({
    "kobenhavn", "altona", "gluckstadt", "kongsberg", "christiania", "helsingor",
    "ribe", "malmo", "flensborg", "rendsburg", "aarhus", "arhus",
})


def _hede_base_nominal_key(n: str):
    """(core name, qualifier set, uncertain) for a NORMALISED class nominal,
    or None when the name says nothing about the denomination."""
    s = n.split(";")[0].strip()
    uncertain = s.endswith("?")
    s = s.rstrip("?").strip()
    if not s or re.fullmatch(r"[\d\s/]+", s):
        return None
    s = s.replace("krone-skilling", "kroneskilling")
    s = re.sub(r"\bgold\s*krone\b|\bgoldkrone\b", "krone", s)
    s = re.sub(r"\bpenny\b|\bpence\b", "penning", s)
    # Sechsling is the German name of the søsling: Hede prints «søsling lybsk»
    # for Hede 150, 171 and 178, Numista «Sechsling» for the same numbers
    # (313339, 313335, 301740). KMM's «Sechling» (275562, Hede 178A) and
    # «Secholing» (149115, Schou 108) are slips of the same word.
    s = re.sub(r"\bsech(?:s|o)?ling\b", "sosling", s)
    s = re.sub(r"(\w)\s*d'or\b", r"\1dor", s)
    s = _SKILLING_WORD_RE.sub(lambda m: f"{_SKILLING_NUMBER_WORDS[m.group(1)]} skilling", s)
    # «N rigsbankskilling rigsbanktegn» = «rigsbanktegn for N skilling»; a bare
    # «rigsbankskilling» stays a name of its own (it meets «skilling» only
    # through the bare-unit wildcard, which the curator reviews).
    if "banktegn" in s:
        s = re.sub(r"\brigsbank(skilling)\b", r"rigsbanktegn \1", s)
    s = re.sub(r"\bfor\b", " ", s)
    quals, core = set(), []
    for w in s.split():
        if w in _NOMINAL_QUALIFIERS:
            quals.add(_NOMINAL_QUALIFIERS[w])
        elif w not in _NOMINAL_MINT_WORDS:
            core.append(w)
    if not core:
        return None
    # The count stands first whatever the word order («rigsbanktegn 2 skilling»).
    nums = [w for w in core if re.fullmatch(r"\d+(?:/\d+)?", w)]
    rest = [w for w in core if w not in nums]
    return " ".join(nums + rest), frozenset(quals), uncertain


_NOMINAL_METAL_WORDS = frozenset({"gold", "guld", "solv", "silver", "kobber", "copper"})


def _hede_base_keys_match(ka, kb) -> str | None:
    """«spelling» when the folded names are one name, «wildcard» / «krone»
    when they meet through the bare-unit or Krone ≡ 4 Mark rule, else None."""
    (ca, qa, _), (cb, qb, _) = ka, kb
    if qa and qb and qa != qb:
        return None
    # A metal word left in one name only marks another strike («gold 16
    # skilling» against «16 skilling»); «gold krone» was folded to «krone».
    if (set(ca.split()) & _NOMINAL_METAL_WORDS) != (set(cb.split()) & _NOMINAL_METAL_WORDS):
        return None
    if ca == cb:
        return "spelling"
    if _nominal_wildcard_match(ca, cb):
        return "wildcard"
    if _nominal_equivalent(ca, cb):
        return "krone"
    return None


def _hede_base_nominal_equiv(na: str, nb: str) -> str | None:
    """Why two class nominals count as one in the Hede-base check, or None.
    «same» / «wildcard» / «source: <seed>: <raw>»."""
    if _nominals_equal({"nominal": na}, {"nominal": nb}):
        return "same"
    if _NOMINAL_SPECIAL_RE.search(na) or _NOMINAL_SPECIAL_RE.search(nb):
        return None
    ka, kb = _hede_base_nominal_key(na), _hede_base_nominal_key(nb)
    if ka is None or kb is None:
        return None
    if (set(ka[0].split()) & _NOMINAL_METAL_WORDS) != (set(kb[0].split()) & _NOMINAL_METAL_WORDS):
        return None
    # A dual name («speciedaler / 3 mark») is left to the dual-name test below.
    if len(_NOMINAL_GLOSS_SPLIT.split(na)) == 1 and len(_NOMINAL_GLOSS_SPLIT.split(nb)) == 1:
        how = _hede_base_keys_match(ka, kb)
        if how:
            return "uncertain" if (ka[2] or kb[2]) else how

    def like(x: str, y: str, strict: bool = False) -> bool:
        """One name, raw or after the spelling fold (a declared pair is
        written in the source's spelling: «6 Skilling Lybsk»). `x` is the
        class name, `y` the declared one. `strict`: the declaration names the
        same unit on both sides and only the qualifier tells them apart
        («2 Skilling Lybsk = 4 Skilling Dansk») — then the qualifier IS the
        information, and the class name must carry the declared one. A pair of
        different units («1/6 Speciedaler / 10 Schilling … Courant») keeps
        the soft qualifier rule."""
        if _nominal_like(x, y):
            return True
        kx, ky = _hede_base_nominal_key(x), _hede_base_nominal_key(y)
        if not (kx and ky):
            return False
        if strict and not ky[1] <= kx[1]:
            return False
        return bool(_hede_base_keys_match(kx, ky))

    # A dual name kept whole by the normaliser («speciedaler / 3 mark»): either
    # of its names stands for the coin.
    pa = [x.strip() for x in _NOMINAL_GLOSS_SPLIT.split(na) if x and x.strip()]
    pb = [x.strip() for x in _NOMINAL_GLOSS_SPLIT.split(nb) if x and x.strip()]
    if len(pa) > 1 or len(pb) > 1:
        if any(x == y or like(x, y) for x in pa for y in pb):
            return "dual name"
    if _nominal_wildcard_match(ka[0], kb[0]):
        return "wildcard"
    for pair, src in _DECLARED_NOMINAL_EQUIV.items():
        if len(pair) != 2:
            continue
        a, b = tuple(pair)
        ka_, kb_ = _hede_base_nominal_key(a), _hede_base_nominal_key(b)
        strict = bool(ka_ and kb_ and ka_[0].split()[-1] == kb_[0].split()[-1])
        if (like(na, a, strict) and like(nb, b, strict)) or \
                (like(na, b, strict) and like(nb, a, strict)):
            return f"source {src}"
    return None


_RECKONING_QUALIFIERS = frozenset({"lybsk", "norsk", "dansk"})


def _adds_reckoning(base_raw, cand_raw) -> bool:
    """True when `cand_raw` is `base_raw` plus one reckoning qualifier —
    lybsk / norsk / dansk(e), any spelling (curator 2026-11-11: the class
    nominal must not lose it). The qualifier names the unit: the Lübeck
    schilling is two Danish ones (Hede c4h167 «4 skilling lybsk svarer til 8
    skilling dansk»), so «2 Skilling» beside a source's «2 Skilling Lybsk»
    drops what tells the two coins apart. A base that already carries a
    reckoning qualifier is left alone, as is an off-strike or forgery name."""
    if not isinstance(base_raw, str) or not isinstance(cand_raw, str):
        return False
    nb, nc = _normalise_nominal(base_raw), _normalise_nominal(cand_raw)
    if not nb or not nc or base_raw.strip() == cand_raw.strip():
        return False
    if _NOMINAL_SPECIAL_RE.search(nb) or _NOMINAL_SPECIAL_RE.search(nc):
        return False
    # A dual name («1 Denning = ½ Skilling Dansk») carries the qualifier on
    # its other name, not on this one.
    if len(_NOMINAL_GLOSS_SPLIT.split(cand_raw)) > 1:
        return False
    rc = set(re.findall(r"[a-zæøåäöü]+", cand_raw.lower()))
    # the normaliser folds «Danske» away: read the printed qualifier
    printed = {_NOMINAL_QUALIFIERS.get(w.replace("ü", "u"), w) for w in rc} & _RECKONING_QUALIFIERS
    kb, kc = _hede_base_nominal_key(nb), _hede_base_nominal_key(nc)
    if not kb or not kc or kb[0] != kc[0]:
        return False
    if kb[1] & _RECKONING_QUALIFIERS:
        return False
    base_printed = {_NOMINAL_QUALIFIERS.get(w.replace("ü", "u"), w)
                    for w in re.findall(r"[a-zæøåäöü]+", base_raw.lower())} & _RECKONING_QUALIFIERS
    if base_printed:
        return False
    return len(printed | (kc[1] & _RECKONING_QUALIFIERS)) == 1


_DANSKE_RE = re.compile(r"\b(skilling|skil|mark|marck)\s*,?\s+danske?\b", re.IGNORECASE)


def _danske_form(nominal):
    """«dansk», «Dansk», «danske» after the unit → «Danske», the form the coins
    carry («VIII SKILLING DANSKE», «IIII MARCK DANSKE»; Numista legends;
    CLAUDE.md §1 «8 Skilling Danske»). One spelling on the page (curator
    2026-11-11)."""
    if not isinstance(nominal, str):
        return nominal
    return _DANSKE_RE.sub(lambda m: f"{m.group(1)} Danske", nominal)


def _reckoning_nominal(base_raw, members: list[dict]):
    """The first member nominal (members in authority order) that is
    `base_raw` plus one reckoning qualifier, when every such member names the
    same qualifier; else None."""
    found, quals = None, set()
    for m in members:
        c = m.get("nominal")
        if _adds_reckoning(base_raw, c):
            words = {_NOMINAL_QUALIFIERS.get(w.replace("ü", "u"), w)
                     for w in re.findall(r"[a-zæøåäöü]+", c.lower())}
            quals |= words & _RECKONING_QUALIFIERS
            found = found or c
    if len(quals) != 1:
        return None
    # KMM separates the qualifier with a comma («2 Skilling, norsk»).
    return re.sub(r",\s*(?=(?:lybsk|lybske|norsk|norske|dansk|danske)\b)", " ",
                  found, flags=re.IGNORECASE)


def _base_tier_nominal_ok(a: dict, b: dict) -> bool:
    """Nominal side of the base tier: the same denomination, possibly under
    two names (`_match_nominal_compatible`)."""
    if _nominals_equal(a, b):
        return True
    ra, rb = str(a.get("nominal") or ""), str(b.get("nominal") or "")
    na, nb = _normalise_nominal(ra), _normalise_nominal(rb)
    return bool(na and nb) and _match_nominal_compatible(na, nb, ra.lower(), rb.lower())


def _match_nominal_compatible(na: str, nb: str, raw_a: str = "", raw_b: str = "") -> bool:
    """Two NORMALISED nominals the pair matcher must not read as two coins
    (curator 2026-11-11): the names the Hede-base check already accepts —
    (1) a source declares both names of one coin («⅛ Reichsdaler (6 Skilling
    Lybsk)», a Numista «A / B» title, a dual name kept whole); (2) one name
    simplifies the other («8 skilling» ~ «8 krone-skilling», «4 skilling
    rigsmont» ~ «4 skilling», «speciedaler» ~ «daler», «rigsbanktegn 2
    skilling» ~ «2 rigsbankskilling rigsbanktegn»); (3) a spelling of one name
    («2 christian d'or» ~ «2 christiandor», «toskilling» ~ «2 skilling»).
    It only lifts the nominal veto: the pair is then judged on its other
    signals, the names count for nothing (Krone ≡ 4 Mark taught that a
    name-equivalence as evidence fuses different coins, 2026-10-17).

    «lybsk» (curator 2026-11-11): «X lybsk» ~ «X» is one name — a source
    that leaves the qualifier out does not name another coin. Every other
    equivalence that involves lybsk (a declared «⅛ Reichsdaler (6 Skilling
    Lybsk)», a bare-unit wildcard) is left out for now. «lybsk» against
    «dansk» / «norsk» still separates: the Lübeck schilling is two Danish
    ones (Hede c4h167 «4 skilling lybsk svarer til 8 skilling dansk»). An
    off-strike, forgery or metal word still separates
    (`_hede_base_nominal_equiv`)."""
    if not na or not nb or na == nb:
        return False
    if "lybsk" in na or "lybsk" in nb:
        if _NOMINAL_SPECIAL_RE.search(na) or _NOMINAL_SPECIAL_RE.search(nb):
            return False
        # The normaliser folds «2 Skilling Danske» to «2 skilling»: read the
        # printed name for the other reckoning (`raw_a` / `raw_b`, lower case).
        other = re.compile(r"\bdansk|\bnorsk")
        if (other.search(raw_a) and "lybsk" in nb) or (other.search(raw_b) and "lybsk" in na):
            return False
        ka, kb = _hede_base_nominal_key(na), _hede_base_nominal_key(nb)
        return bool(ka and kb and ka[0] == kb[0] and (ka[1] ^ kb[1]) <= {"lybsk"})
    return _hede_base_nominal_equiv(na, nb) is not None


def _hede_base_conflicts(group, info, uf, equivs: list | None = None) -> list[str]:
    """Why the group cannot be joined (empty → compatible)."""
    why = []
    _gm = {info[r]["metal"] for r in group if info[r]["metal"]}
    _cu_pb = "copper_lead" in _gm and _gm <= _COPPER_LEAD
    for i, a in enumerate(group):
        for b in group[i + 1:]:
            ia, ib = info[a], info[b]
            if ia["nominal"] and ib["nominal"]:
                eq = _hede_base_nominal_equiv(ia["nominal"], ib["nominal"])
                if eq is None:
                    why.append(f"nominal {ia['nominal']!r} vs {ib['nominal']!r}")
                elif eq != "same" and equivs is not None:
                    equivs.append(f"{ia['nominal']!r} ~ {ib['nominal']!r} ({eq})")
            if ia["metal"] and ib["metal"] and ia["metal"] != ib["metal"] \
                    and not _cu_pb:
                why.append(f"metal {ia['metal']} vs {ib['metal']}")
            ma, mb = uf._class_members(a), set(uf._class_members(b))
            for x in ma:
                for y in mb:
                    if frozenset({x, y}) in uf.explicit_no_merge:
                        why.append(f"curator no_merges {x} / {y}")
    scopes: dict[str, set] = defaultdict(set)
    for r in group:
        for k, bs in info[r]["bases"].items():
            scopes[k] |= bs
    for k, bs in scopes.items():
        if len(bs) > 1:
            why.append(f"several bases {k} {sorted(bs, key=int)}")
    return sorted(set(why))


def _reign_gate_blocks(coin_a, coin_b, primary, entity_id) -> bool:
    """A side dated only by its ruler's reign says nothing about WHICH coin of
    that reign it is: without a catalogue tie the pair is not evidenced."""
    return bool((coin_a.get("_year_demoted") or coin_b.get("_year_demoted"))
                and primary.get("catalog") is not True
                and not _index_equivalence_corroborated(
                    coin_a, coin_b, entity_id, skip=("schou",))
                and not _shared_value_unscoped(coin_a, coin_b, entity_id))


def match_pair(coin_a: dict, coin_b: dict, entity_id: str | None = None,
               reign_index: dict[int, set[str]] | None = None) -> dict:
    """Thin wrapper applying the experimental evidence gate (default OFF)
    over `_match_pair_core`. See `_EVIDENCE_GATE` above."""
    r = _match_pair_core(coin_a, coin_b, entity_id, reign_index=reign_index)
    # An SHM record, or a class of SHM records (absorb), never matches on
    # issuer, denomination and dating alone (see `_shm_without_number`).
    if (r["decision"] == "confident"
            and any("shm-" in (c.get("id") or "") or
                    (c.get("label") or "").startswith("unified-shm-")
                    for c in (coin_a, coin_b))
            and not set(_catalog_refs(coin_a, entity_id))
            & set(_catalog_refs(coin_b, entity_id))):
        return {**r, "decision": "low_confidence"}
    if not _EVIDENCE_GATE:
        return r
    d = r["decision"]
    if d == "confident" and _EVIDENCE_GATE in ("r1", "r1r2n", "r1c", "r1cr2n"):
        if (r["primary"].get("catalog") is None
                and _no_shared_register(coin_a, coin_b, entity_id)
                and not (_EVIDENCE_GATE in ("r1c", "r1cr2n")
                         and _index_equivalence_corroborated(
                             coin_a, coin_b, entity_id))):
            return dict(r, decision="low_confidence",
                        why=list(r["why"]) + [
                            "R1: no shared catalogue register — cannot rest on "
                            "metal+nominal+ruler alone (§9.4)"])
    elif d == "no_match" and _EVIDENCE_GATE in ("r1r2n", "r1cr2n"):
        whys = " ".join(r.get("why") or [])
        if (_SOFT_WEIGHT_MARK in whys and "hard gate" not in whys
                and _no_shared_register(coin_a, coin_b, entity_id)):
            return dict(r, decision="abstain",
                        why=list(r["why"]) + [
                            "R2: soft weight gate fired only for lack of "
                            "catalogue evidence — abstain, not no_merge"])
    return r


def _match_pair_core(coin_a: dict, coin_b: dict, entity_id: str | None = None,
                     reign_index: dict[int, set[str]] | None = None) -> dict:
    """Apply §5.2 hierarchy. Returns:
        {'decision': 'confident' | 'low_confidence' | 'no_match' | 'abstain',
         'primary': {metal, nominal, catalog, ruler},
         'fallback': {years, fineness, mint},
         'why': [str, ...]}
    Primary booleans: True (match), False (mismatch), None (cannot evaluate).

    `no_match` means CONTRADICTED — some signal actively disagreed, so PASS 2
    may register the pair as a transitive no_merge. `abstain` means NOT ENOUGH
    EVIDENCE — nothing disagreed, there was simply too little to affirm; it is
    inert and must never become a no_merge constraint. Keep that distinction
    when adding a return path: an absent field belongs in `abstain`.

    `entity_id` is used to scope bare-form catalog refs (KM register
    inference per `_ENTITY_TO_KM_REGISTER`) — both coins are assumed
    to belong to the same entity (matcher is per-entity).

    `reign_index` (D33) is an optional `{year → set(rulers)}` map for
    THIS entity, built from members that DO have an attested ruler.
    When either coin's `ruler` is null, the matcher falls back to
    looking up its year(s) in the index — but ONLY adopts the inferred
    value when the union of rulers across every covered year is
    exactly one (transition / co-regent years leave the ruler null per
    user direction). The inference is reported in `why` as
    «ruler inferred: <name> (year(s) X)» so a curator audit can trace
    the chain.
    """
    primary = {}
    fallback = {}
    why = []

    # ── Hede SERIES gate (§9.4 «indices restart per catalogue volume») ──
    # Hede numbers the Danish and the Norwegian volumes as two INDEPENDENT
    # series: danskmoent.dk prints the Danish ones as «Hede 39» and the
    # Norwegian ones as «Hede Norge 39», and they are different coins
    # (Hede 39 DK = 2 Dukat gold; Hede Norge 39 = 1 Speciedaler silver).
    # `_catalog_refs` scopes the Hede key by RULER, which both series share
    # — so «hede/frederik iii = 39» collides by construction. Within one
    # entity the two series never meet, but a cross-entity curator pull
    # (`_cross_entity.yml`) deliberately puts a Danish-bucket record into
    # the Norwegian run, where the collision becomes reachable.
    #
    # Only `catalog.hede_volume` carries the discriminating «n» prefix, and
    # only the danskmoent-derived seeds have it — Bruun / KMK / Numista /
    # IKMK cite a BARE «Hede-4». So this is a VETO, not a key component:
    # it fires ONLY when BOTH sides know their series and they differ.
    # An unknown series is «inherit», never a mismatch — exactly the
    # `*_verified` comparison convention (§4) and the `KMRef.register`
    # convention (`None` = inherit the page default). Requiring the series
    # on both sides would instead strand the 1614 volume-less Hede records
    # in `danish_norway` against the 259 that have it.
    _sa, _sb = _hede_series(coin_a), _hede_series(coin_b)
    if _sa and _sb and _sa != _sb:
        return {"decision": "no_match",
                "primary": {}, "fallback": {},
                "why": [f"hede series differs: {_sa} vs {_sb} "
                        f"(Danish and Norwegian Hede volumes number "
                        f"independently)"]}

    # A catalogue SECTION (Christian IV's Wolfenbüttel coinage, see
    # `_catalogue_section`) numbers Hede and Schou on its own. Once its keys
    # carry the section, a Danish «Hede 55» and a Wolfenbüttel «Hede 3» no
    # longer collide — and therefore no longer DISAGREE, which let nominal +
    # year pull KMM «H 55» (København) into Hede W3. So: when exactly one side
    # is in the section and both sides cite a Hede or Schou number, the
    # numbers belong to different series — no match (curator 2026-10-18).
    _seca, _secb = _catalogue_section(coin_a), _catalogue_section(coin_b)
    if _seca != _secb:
        _ca = coin_a.get("catalog") or {}
        _cb = coin_b.get("catalog") or {}
        if (any(_ca.get(k) for k in ("hede", "schou"))
                and any(_cb.get(k) for k in ("hede", "schou"))):
            return {"decision": "no_match",
                    "primary": {}, "fallback": {},
                    "why": [f"catalogue section differs: {_seca or 'main'} vs "
                            f"{_secb or 'main'} (Hede and Schou restart "
                            f"inside the Wolfenbüttel section)"]}

    # Weight tier-1 disambiguator (user-confirmed 2026-05-22, refined
    # same day to be catalog-strength-aware).
    #
    # The naïve rule «block merge when weight Δ > 5%» is too aggressive:
    # same-type specimens with different preservation states (wear,
    # corrosion, slight planchet variance) legitimately differ by 5-10%
    # in weight even when cataloguers unanimously assign the same
    # KM/Hede/Sieg/Schou/Galster. Per §9a these merge into ONE entry
    # with a multi-source `weight_rough_g` list.
    #
    # The refined rule combines TWO signals:
    #   1. weight Δ > 5% relative AND
    #   2. catalog does NOT strongly agree (i.e. fewer than 2 shared
    #      catalog refs ALL in agreement, strict equality without
    #      numeric-core / sub-variant tolerance)
    #
    # Both must hold to block merge. Otherwise the merge proceeds
    # through the standard primary-signal path.
    #
    # Worked examples (1535 Galster cluster):
    #   - 92B Galster (12.12g) vs 92B Bruun (11.05g): Δ ≈ 9%; shared
    #     {galster, schou, sieg} but sieg=4 vs sieg=16 disagree → not
    #     strongly-agreeing → no_match ✓
    #   - 93 Galster (3.32g) vs 93 Bruun (2.72g): Δ ≈ 20%; only
    #     {galster=93} shared → 1 ref < 2 threshold → no_match ✓
    #   - Wear-only KM 19 specimens 28.8 vs 24.5g: Δ ≈ 16%; shared
    #     {km=19, hede=56A} both agree → strongly-agreeing → merge ✓
    refs_a_pre = _catalog_refs(coin_a, entity_id)
    refs_b_pre = _catalog_refs(coin_b, entity_id)

    # EXTREME-weight hard gate (2026-07-23) — NOT suppressible by any
    # catalogue tie. Wear / corrosion / planchet variance explains ~±20%
    # (KM 19 / Hede 56A: 28.8g vs 24.5g ≈ ratio 1.18); larger legitimate
    # spreads (heavy klippe / emergency Notmünze planchets, off-standard
    # specimens) can push a genuine same-type pair well past that. A weight
    # RATIO beyond 2.5 (heavier ≥ 2.5× lighter) means a different
    # DENOMINATION, never the same type in a different preservation state.
    # Such a gap must block the merge regardless of how strongly the
    # catalogue agrees — because the catalogue tie may itself be a source
    # mis-tag, and the weight signal is strongest exactly here. (Threshold
    # raised 1.5 → 2.5 per curator 2026-07-23 to leave more headroom above
    # the legitimate-variance band; the target denomination-confusion cases
    # sit far higher, e.g. the Portugaløser below at ~4.9×.)
    #
    # Root cause this guards against: a Numista-mis-tagged «Hede 39» on a
    # 1 Portugaløser (34.47g, ~10 ducats of gold) let a SINGLE shared
    # authoritative Hede ref (via `_catalog_strongly_agrees`' relaxed
    # min=1 for authoritative catalogues) suppress the tier-1 weight
    # disambiguator AND demote the «1 Portugaløser ≠ 2 Dukat» nominal
    # discriminator at once — so it auto-merged into a 6.98g 2-Dukat
    # (dk-hede-f3h39). A 5× weight difference must not be overridable by
    # one catalogue number. Threshold 2.5 sits above the wear + emergency-
    # planchet variance band and far below the different-denomination gap.
    _WR = _weight_ratio(coin_a, coin_b)
    if _WR is not None and _WR > 2.5:
        wa = _weight_repr(coin_a)
        wb = _weight_repr(coin_b)
        why.append(
            f"weight: {wa:.3f}g vs {wb:.3f}g — ratio {_WR:.2f}× > 2.5 "
            f"(different denomination) — hard gate, catalogue agreement "
            f"cannot suppress"
        )
        return {"decision": "no_match", "primary": primary,
                "fallback": fallback, "why": why}

    if (_weight_diverges(coin_a, coin_b, tol_rel=0.05) is True
            and not _catalog_strongly_agrees(refs_a_pre, refs_b_pre,
                                              min_shared_agreeing=2)
            and not _same_type_but_for_weight(coin_a, coin_b)
            and not (_base_tier_agrees(refs_a_pre, refs_b_pre)
                     and _base_tier_nominal_ok(coin_a, coin_b))
            and not (_nominals_equal(coin_a, coin_b)
                     and _catalog_chain_consistent(refs_a_pre, refs_b_pre)[0] == "agree"
                     and _weight_close_relaxed(coin_a, coin_b))):
        wa = _weight_repr(coin_a)
        wb = _weight_repr(coin_b)
        why.append(
            f"weight: {wa:.3f}g vs {wb:.3f}g — Δ > 5% "
            f"AND catalog not strongly-agreeing (<2 shared refs match) — "
            f"tier-1 disambiguator"
        )
        return {"decision": "no_match", "primary": primary,
                "fallback": fallback, "why": why}

    # Metal — verified-wins rule (CLAUDE.md §4, extended 2026-05-19
    # operational consequence #1: a `metal_verified: false` value
    # cannot DISPROVE a merge). Without this rule, a builder-inferred
    # billon guess on a Tn-token blocks the merge with a source-attested
    # copper reading from NumisMaster.
    ma = _normalise_metal(coin_a.get("metal"), _accepted(coin_a.get("fineness")))
    mb = _normalise_metal(coin_b.get("metal"), _accepted(coin_b.get("fineness")))
    a_metal_verified = bool(coin_a.get("metal_verified"))
    b_metal_verified = bool(coin_b.get("metal_verified"))
    if ma and mb:
        if ma == mb or _copper_lead_compatible(ma, mb):
            primary["metal"] = True
        elif {ma, mb} == {"billon", "silver"}:
            # Billon is low-grade silver; a museum record often writes «sølv»
            # where the catalogue says billon. Not an obstacle to a merge
            # (curator 2026-10-17) — and not evidence for one either.
            primary["metal"] = None
            why.append(f"metal: {ma} vs {mb} — billon/silver, not a contradiction")
        elif a_metal_verified and b_metal_verified:
            # Both sides attest a metal — genuine disagreement, no merge
            primary["metal"] = False
            why.append(f"metal: {ma} ≠ {mb} (both attested)")
            return {"decision": "no_match", "primary": primary,
                    "fallback": fallback, "why": why}
        else:
            # At least one side is unverified (builder-inferred guess).
            # Don't let an unverified value disprove a verified one.
            primary["metal"] = None
            why.append(
                f"metal: {ma}({'✓' if a_metal_verified else '?'}) vs "
                f"{mb}({'✓' if b_metal_verified else '?'}) — unverified "
                "side ignored per §4"
            )
    else:
        primary["metal"] = None

    # Nominal — bookkeeping only. Per CLAUDE.md §9.4 «catalog index is
    # THE discriminating signal»; nominal is a descriptive label that
    # varies between sources (e.g. NumisMaster's «4 Speciedaler» vs
    # Hede's «4 Daler» for the same Christian IV 1604 KM-25 Klippe).
    # We compute the agreement state here but DON'T hard-fail when it
    # disagrees — instead let the catalog check below override.
    # Verdict made later: if catalog strongly agrees, accept the merge;
    # if catalog has no overlap, fall through to fallback-driven low-
    # confidence path.
    from lib.nominal_synonyms import danish_display_nominal
    na = _normalise_nominal(danish_display_nominal(coin_a.get("nominal"), entity_id))
    nb = _normalise_nominal(danish_display_nominal(coin_b.get("nominal"), entity_id))
    if not na or not nb:
        primary["nominal"] = None
    elif na == nb:
        primary["nominal"] = True
    elif _nominal_wildcard_match(na, nb) or _nominal_equivalent(na, nb):
        # Bare ambiguous unit («daler»/«gylden») vs a specific compound of
        # the same unit + quantity — can't be a genuine difference.
        primary["nominal"] = None
    elif _match_nominal_compatible(na, nb, str(coin_a.get("nominal") or "").lower(),
                                   str(coin_b.get("nominal") or "").lower()):
        # Two names of one denomination (`_match_nominal_compatible`): no
        # veto, and no vote either.
        primary["nominal"] = None
        why.append(f"nominal: {na!r} ~ {nb!r} — one denomination under two names")
    else:
        primary["nominal"] = False

    # Catalog chain (entity-aware scoping for bare KM + ruler-aware for Hede)
    refs_a = _catalog_refs(coin_a, entity_id)
    refs_b = _catalog_refs(coin_b, entity_id)
    _sec = _km_section_conflict(coin_a, coin_b)
    if _sec:
        why.append(f"catalog disagree: {_sec}")
        primary["catalog"] = False
        return {"decision": "no_match", "primary": primary,
                "fallback": fallback, "why": why}
    chain_state, has_overlap = _catalog_chain_consistent(refs_a, refs_b)
    if chain_state == "disagree":
        why.append(f"catalog disagree: {refs_a} vs {refs_b}")
        primary["catalog"] = False
        return {"decision": "no_match", "primary": primary,
                "fallback": fallback, "why": why}
    if chain_state == "agree":
        primary["catalog"] = True
        if _subvariant_only_ambiguous(refs_a, refs_b, coin_a):
            primary["catalog"] = None
            why.append("catalog: agreement rests only on a sub-variant number "
                       "that several types list — not evidence")
    else:
        # no_overlap: one or both sides lack catalog refs that intersect.
        # NOT a mismatch — can't be evaluated. Tri-state primary signal.
        primary["catalog"] = None
        _oreg = _others_agree(coin_a, coin_b)
        if _oreg:
            primary["catalog"] = True
            why.append(f"catalog: both give {_oreg!r} with a common number (others)")

    # Nominal-mismatch handling (refined 2026-05-22 per user direction):
    # only HARD-fail nominal disagreement when catalog ALSO can't carry
    # the merge. When catalog STRONGLY agrees (shared KM / Hede ref),
    # nominal disagreement reflects cross-source cataloguing convention
    # — e.g. NumisMaster's «4 Speciedaler» vs Hede's «4 Daler» for the
    # 1604 Christian IV Gold-Klippinge KM-25 series. The catalog match
    # is the identity-evidence; nominal label difference is noise.
    #
    # When the override fires we DEMOTE primary["nominal"] from False
    # to None (advisory) so the confidence-calc below doesn't count it
    # as a primary-disagreement (which would re-trigger no_match via
    # the `if primary_false` short-circuit on line ~1275).
    if primary["nominal"] is False:
        # FORGERY GUARD (2026-06-09) — runs BEFORE the catalogue-tie demotion.
        # A contemporary forgery / imitation is a different physical object
        # from the genuine coin it copies, yet it is catalogued BY what it
        # imitates (so it shares the genuine coin's Hede/KM). When exactly one
        # side is forgery-marked, that shared catalogue must NOT demote the
        # nominal mismatch — block the merge HARD so the forgery stays its own
        # record (e.g. «1 Skilling samtidig forfalskning» (billon) vs the
        # genuine Hede 119B 1 Skilling).
        if (_is_forgery_nominal(coin_a.get("nominal"))
                != _is_forgery_nominal(coin_b.get("nominal"))):
            why.append(
                f"forgery≠genuine: {coin_a.get('nominal')!r} vs "
                f"{coin_b.get('nominal')!r} — shared catalogue does NOT merge "
                f"a forgery into the type it imitates"
            )
            return {"decision": "no_match", "primary": primary,
                    "fallback": fallback, "why": why}
        # Nominal discriminator (shipped 2026-06-08 after the synonym table
        # was expanded to fold the false-split label-variance categories).
        # The normalised nominals GENUINELY differ (synonym folds + the
        # daler/gylden wildcard above already excluded label-only variance).
        # The catalogue decides whether that's two distinct coins or one
        # type catalogued differently across sources:
        #   • A TYPE-LEVEL catalogue tie (shared KM / Hede / Galster / Dav /
        #     Fr / Lange / N#, NOT a weak per-reign Schou/Sieg) carries the
        #     type identity → DEMOTE the nominal-mismatch to advisory (§9.4),
        #     e.g. NumisMaster's «4 Speciedaler» vs Hede's «4 Daler» (KM-25).
        #   • Only a weak Schou/Sieg tie, or no catalogue overlap → the
        #     nominals are real different-denomination evidence and nothing
        #     ties them → BLOCK the merge.
        if _shares_type_level_catalog(refs_a, refs_b):
            why.append(
                f"nominal: {coin_a.get('nominal')!r} ≠ {coin_b.get('nominal')!r} "
                f"— demoted to advisory via type-level catalogue agreement (§9.4)"
            )
            primary["nominal"] = None  # don't count as primary_false
        else:
            why.append(
                f"nominal: {coin_a.get('nominal')!r} ≠ {coin_b.get('nominal')!r} "
                f"(genuinely different) AND no type-level catalogue tie "
                f"(only Schou/Sieg or none) — different coin (§9.4 nominal discriminator)"
            )
            return {"decision": "no_match", "primary": primary,
                    "fallback": fallback, "why": why}

    # Ruler — direct values first; reign-index inference (D33) when null.
    ra = _normalise_ruler(coin_a.get("ruler"))
    rb = _normalise_ruler(coin_b.get("ruler"))
    if reign_index:
        if not ra:
            inferred_a = _infer_ruler(coin_a, reign_index)
            if inferred_a:
                ra = inferred_a
                why.append(f"ruler_a inferred: {inferred_a!r} from year(s) {sorted(_coin_years(coin_a))}")
        if not rb:
            inferred_b = _infer_ruler(coin_b, reign_index)
            if inferred_b:
                rb = inferred_b
                why.append(f"ruler_b inferred: {inferred_b!r} from year(s) {sorted(_coin_years(coin_b))}")
    if ra and rb:
        if ra == rb:
            primary["ruler"] = True
        else:
            # Honour `ruler_verified` like mint_verified does (CLAUDE.md
            # §4 + V2_DECISIONS §«Ruler verified-wins extension»): a
            # source whose ruler attribution failed the reign-window
            # check (e.g. ucoin tagging 1807 with Frederik VI) carries
            # `ruler_verified: False` and MUST NOT disprove a merge
            # against a verified attestation. When one side is
            # ruler_verified=True and the other is False, return None
            # so other signals drive the decision. When BOTH sides are
            # unverified, also defer (the conflict is between two
            # guesses). Only when BOTH are verified AND values differ
            # do we treat ruler as a genuine primary disagreement.
            a_rv = bool(coin_a.get("ruler_verified", True))
            b_rv = bool(coin_b.get("ruler_verified", True))
            if a_rv and b_rv:
                # Globally-unique-ID override (NARROW — §dup-audit T1
                # 2026-05-30). A ruler-string divergence is demoted to
                # advisory ONLY when the two coins share an agreeing
                # GLOBALLY-UNIQUE identity ref — a Numista N# or a Bruun
                # collection-id. Those are identity-proof: a Numista N# is
                # one catalogue type empire-wide, a Bruun coll-id is one
                # physical specimen. When they agree, a ruler-string
                # difference is cross-source naming / language convention
                # (Numista's English «Christian Albert» vs German
                # «Christian Albrecht von Gottorp» on the coin both cite
                # as N#301216) — not different-ruler evidence.
                #
                # The gate is deliberately NARROWER than
                # `_catalog_strongly_agrees`: it does NOT accept a shared
                # bare km / hede-volume ref, which can collide cross-reign
                # (KM#461 cited on both a Christian V and a Frederik IV
                # «2 Ducats» around 1699). A shared Numista N# / Bruun
                # coll-id never collides cross-reign, so it is safe.
                # (Cross-reign coins that legitimately share a Bruun
                # specimen / N# — same physical coin catalogued under two
                # reign-volumes — DO merge; the hede_volume scalar-handling
                # in _deep_merge_catalog keeps the output well-formed.)
                if _shares_unique_id_ref(refs_a, refs_b):
                    primary["ruler"] = None
                    why.append(
                        f"ruler: {ra!r} ≠ {rb!r} — demoted to advisory via "
                        f"shared globally-unique ID ref (numista N# / "
                        f"bruun coll-id) — identity-proof"
                    )
                else:
                    primary["ruler"] = False
                    why.append(f"ruler: {ra!r} ≠ {rb!r}")
            else:
                primary["ruler"] = None
                why.append(
                    f"ruler-disagreement-suppressed: {ra!r}(verified={a_rv}) "
                    f"vs {rb!r}(verified={b_rv})"
                )
    else:
        primary["ruler"] = None

    # Fallback signals
    fallback["years"] = _years_overlap(coin_a, coin_b)
    fallback["fineness"] = _fineness_within(coin_a, coin_b)
    fallback["mint"] = _mints_overlap(coin_a, coin_b)

    # Verified-mint divergence disqualifier (§9.4, user direction 2026-06-08).
    # `_mints_overlap` returns False ONLY when both sides have a VERIFIED,
    # disjoint mint (per §4 an unverified guess can't disprove). That is a
    # different-coin signal UNLESS a strong TYPE-level catalogue ref ties the
    # two as a mint-VARIANT of one type. Without that tie, block — otherwise
    # the §9a multi-specimen tolerance below would let a bare-Schou collision
    # carry the merge. Catches Christian-IV's 1627 Wolfenbüttel war coinage
    # (mint Wolfenbüttel verified) false-merging into the København Hede 55
    # (mint Kopenhagen verified) via a colliding Schou number.
    if fallback["mint"] is False and not _shares_type_level_catalog(
            refs_a, refs_b):
        why.append(
            f"mint: {coin_a.get('mint')!r} ≠ {coin_b.get('mint')!r} (both "
            "verified, disjoint) AND no strong type-level catalogue tie "
            "(only Schou/Sieg or none) — different coin (§9.4 mint discriminator)"
        )
        return {"decision": "no_match", "primary": primary,
                "fallback": fallback, "why": why}

    # Confidence calc
    primary_true = sum(1 for v in primary.values() if v is True)
    primary_unknown = sum(1 for v in primary.values() if v is None)
    primary_false = sum(1 for v in primary.values() if v is False)

    fallback_true = sum(1 for v in fallback.values() if v is True)
    fallback_false = sum(1 for v in fallback.values() if v is False)

    if primary_false:
        return {"decision": "no_match", "primary": primary,
                "fallback": fallback, "why": why or ["primary signal disagreed"]}

    # §9a multi-specimen rule (catalog-driven multi-year/multi-mint tolerance).
    #
    # Two seeds attesting the SAME physical type minted across multiple years
    # (each Bruun specimen has its OWN year_first=year_last for the year it
    # was struck) inevitably disagree on `years` fallback even when catalog
    # evidence is overwhelming (KM + Hede + Sieg + Schou agree). Mint
    # orthographic variation registers as `mint` fallback False before
    # normalisation. Bruun specimens of the same type also disagree on
    # bruun_collection_id (per-specimen) and Schou (per-die-variant).
    #
    # Gate: catalog has TYPE-LEVEL strong agreement — ≥2 non-sub-variant refs
    # agree OR ≥1 shared authoritative type-defining ref (km/<reg>, hede/<vol>,
    # galster/<vol>, numista) agrees — AND no non-sub-variant disagreements.
    # Sub-variant disagreements (Schou, Sieg, bruun_collection_id, NMD,
    # Aagaard, Schive, Skjoldager) are tolerated as expected for §9a.
    #
    # Additional safety: ruler + metal primaries also True. Cross-edition KM
    # drift on different physical coins under the same ruler + metal would
    # be the main false-merge risk, but it's vanishingly rare within a
    # single per-entity bucket.
    AUTHORITATIVE_TYPE_DEFINING_REFS = {"numista", "bruun_collection_id"}
    SUB_VARIANT_REFS_FOR_MULTISPECIMEN = {
        "schou", "nmd", "aagaard", "schive", "skjoldager",
        "bruun_collection_id", "sieg",
    }

    def _has_type_strong_agreement(ra: dict, rb: dict) -> bool:
        shared = set(ra) & set(rb)
        if not shared:
            return False
        non_subvariant_agree = 0
        has_authoritative = False
        for k in shared:
            va, vb = ra[k], rb[k]
            sa = set(va.split("|")) if isinstance(va, str) else {str(va)}
            sb = set(vb.split("|")) if isinstance(vb, str) else {str(vb)}
            overlap = bool(sa & sb)
            # Scope-aware: «schou/christian iv» → base «schou» so the
            # ruler-scoped Schou key still reads as a sub-variant ref.
            is_subvar = k.split("/", 1)[0] in SUB_VARIANT_REFS_FOR_MULTISPECIMEN
            if not overlap and not is_subvar:
                # Non-sub-variant disagreement disqualifies
                return False
            if overlap and not is_subvar:
                non_subvariant_agree += 1
                if (k.startswith("km/")
                        or k.startswith("hede/")
                        or k.startswith("galster/")
                        or k == "galster"
                        or k in AUTHORITATIVE_TYPE_DEFINING_REFS):
                    # `galster` is a TYPE-level catalogue (Galster N = one
                    # numismatic type, like KM/Hede) — but `_catalog_refs`
                    # scopes it as the bare key «galster» (no «/vol» suffix),
                    # so the `galster/` prefix check never matched it. That
                    # left same-Galster specimens from different mints (e.g.
                    # Galster 24 Hans Nobel struck at Malmø AND København)
                    # blocked by the mint-fallback disagreement. Ruler must
                    # still agree (§9a gate), which prevents cross-volume
                    # Galster-number collisions.
                    has_authoritative = True
        return non_subvariant_agree >= 2 or has_authoritative

    # Metal may be unknown on one side (KMM often records none) when the
    # nominal agrees too: an unknown metal is an absent field, not a
    # contradiction, and a year difference must not outweigh a shared
    # type-level index (curator 2026-10-17).
    if (fallback_false > 0
            and primary.get("catalog") is True
            and primary.get("ruler") is True
            and (primary.get("metal") is True
                 or (primary.get("metal") is None and primary.get("nominal") is True))
            and (_has_type_strong_agreement(refs_a, refs_b)
                 or _base_tier_agrees(refs_a, refs_b))):
        why.append(
            f"§9a multi-specimen promotion: catalog type-strong + ruler + "
            f"metal True; fallback disagreement tolerated ({fallback})"
        )
        return {"decision": "confident", "primary": primary,
                "fallback": fallback, "why": why}

    # All available primary signals agree (no False); some may be None
    # (not evaluable — e.g. catalog no_overlap when refs come from
    # different cataloguing systems, or metal not stated). Decision:
    #
    #   CONFIDENT  — primary_true ≥ 3 AND fallback_true ≥ 1 AND no fallback_false
    #   LOW_CONF   — primary_true == 4 AND fallback_false > 0
    #                (catalog/ruler/nominal/metal all match but specimen
    #                 weight or year disagrees — curator inspect)
    #   LOW_CONF   — primary_true ≥ 2 AND fallback_true ≥ 1 AND no fallback_false
    #   ABSTAIN    — everything else (see the tail return)
    if primary_true == 4 and fallback_false > 0:
        why.append(f"all 4 primary match but fallback disagrees: {fallback}")
        return {"decision": "low_confidence", "primary": primary,
                "fallback": fallback, "why": why}

    if fallback_false > 0:
        why.append(f"fallback disagrees ({fallback}), primary_true={primary_true}")
        return {"decision": "no_match", "primary": primary,
                "fallback": fallback, "why": why}

    if primary_true >= 3 and fallback_true >= 1:
        return {"decision": "confident", "primary": primary,
                "fallback": fallback, "why": [f"primary_true={primary_true}/4, fallback_true={fallback_true}"]}

    if primary_true >= 2 and fallback_true >= 1:
        why.append(f"primary_true={primary_true} (<3) — review")
        return {"decision": "low_confidence", "primary": primary,
                "fallback": fallback, "why": why}

    # Scoped index + nominal + ruler agree and NOTHING disagreed (every
    # contradiction returned above) — only year and metal are unknown. That
    # is enough (curator 2026-10-17): the index identifies the type, the
    # missing fields can only be absent, never in conflict.
    if (primary.get("catalog") is True
            and primary.get("nominal") is True and primary.get("ruler") is True):
        why.append("scoped catalogue + nominal + ruler agree; no year/metal to "
                   "corroborate")
        return {"decision": "confident", "primary": primary,
                "fallback": fallback, "why": why}

    # Nothing DISAGREED — every contradiction path above returns early with an
    # explicit `no_match` (hede series, weight hard/soft gate, both-metal-
    # attested, catalog disagree, forgery, §9.4 nominal/mint discriminator,
    # `primary_false`, `fallback_false`). Reaching here means only that too few
    # signals were EVALUABLE to affirm the merge: primary_true < 2, or no
    # fallback corroboration. That is absence of evidence, not evidence of
    # difference — the §4 convention that an unverified value «cannot DISPROVE
    # a merge» applies a fortiori to an ABSENT one, which asserts nothing at all.
    #
    # This MUST NOT be `no_match`: PASS 2 turns every `no_match` inside a
    # confident-connected component into a TRANSITIVE `UnionFind.no_merge`
    # constraint, which then vetoes unions between OTHER records that do match
    # confidently. So a record that merely fails to describe itself acquires the
    # power to expel its own peers. Concrete case (2026-08-01): KMM museum
    # records of the 1813-1815 Rigsbanktegn carry no metal and no weight; each
    # scored primary_true=0 against `denmark-numismaster-66282` (which in turn
    # carries no ruler), the resulting `no_merge` blocked `kmk-122613 ↔
    # kmk-152042` — a `confident` pair on hede 23 + nominal + ruler — and 15
    # specimens were expelled from the Rigsbanktegn classes into kmk-only ones.
    #
    # `abstain` is inert by construction: PASS 1 collects only `confident` /
    # `low_confidence`, and PASS 2 tests `== "no_match"`. Same token, and same
    # rationale, as the experimental R2 gate above — but unconditional, because
    # this is a semantic correctness fix, not an evidence-weighting heuristic.
    return {"decision": "abstain", "primary": primary,
            "fallback": fallback, "why": why or [f"insufficient signals (primary_true={primary_true}, fallback_true={fallback_true}) — abstain, not evidence of difference"]}


# ---------------------------------------------------------------------------
# Union-Find with explicit no-merge support
# ---------------------------------------------------------------------------


class UnionFind:
    """Union-Find with explicit no-merge that respects TRANSITIVITY:
    when A↔B and A↔C are confident merges but B↔C is no_match, the
    transitive union {A, B, C} would silently override B↔C's no_match.
    To prevent this, union(x, y) checks every cross-class member pair
    for a registered no_merge constraint; if any pair conflicts, the
    union is refused.

    This means processing order matters: register all no_merges FIRST
    (matcher pass for no_match decisions), then process confident
    unions. A confident union that violates a no_merge stays separate
    + surfaces in match_uncertainty via the unmerged pair.
    """

    def __init__(self):
        self.parent: dict[str, str] = {}
        self.no_merge: set[frozenset] = set()
        # Curator-declared no_merges (merge_decisions::no_merges). These are
        # NEVER auto-cleared — a curator-forced merge that conflicts with one
        # is refused (genuine curator contradiction → caller warns). Auto
        # no_merges (matcher no_match opinions) live only in `no_merge` and
        # ARE cleared by `force_union` since a curator merge outranks a
        # heuristic no_match.
        self.explicit_no_merge: set[frozenset] = set()
        # root → its members, in first-seen order (the order the old
        # full `self.parent` scan produced, so the conflicting pair a
        # union reports stays the same). Replaces an O(N) scan of every
        # id per union — 17 s of a 30 s danish_norway run (2026-10-08).
        self._members: dict[str, list[str]] = {}
        self._member_set: dict[str, set[str]] = {}
        self._seq: dict[str, int] = {}
        # id → the ids it has a no_merge with (auto or explicit), kept in
        # step with `no_merge`. The cross-class check walks one class and
        # intersects, instead of testing every member pair — the pair loop
        # was 42 s of a 204 s Denmark-page merge (2026-10-24; KMM classes run
        # to hundreds of members).
        self._nm_by: dict[str, set[str]] = {}
        # Seeds that never join a class (curator exclusions) — see
        # `_excluded_seed_ids`. Both `union` and `force_union` refuse them.
        self.isolated: set[str] = set()

    def find(self, x):
        if x not in self.parent:
            self.parent[x] = x
            self._seq[x] = len(self._seq)
            self._members[x] = [x]
            self._member_set[x] = {x}
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def can_union(self, x, y) -> bool:
        return frozenset({x, y}) not in self.no_merge

    def _class_members(self, root: str) -> list[str]:
        return self._members[root]

    def _link(self, rx: str, ry: str) -> None:
        """Attach the larger root under the smaller (stable root choice:
        lexicographically smaller wins) and merge member lists."""
        keep, gone = (rx, ry) if rx < ry else (ry, rx)
        self.parent[gone] = keep
        merged = self._members[keep] + self._members.pop(gone)
        merged.sort(key=self._seq.__getitem__)
        self._members[keep] = merged
        self._member_set[keep] |= self._member_set.pop(gone)

    def union(self, x, y) -> tuple[bool, frozenset | None]:
        """Returns (succeeded, conflicting_pair_or_None).
        On no_merge violation, returns (False, frozenset({a, b}))
        so caller can log which pair blocked the transitive union."""
        rx, ry = self.find(x), self.find(y)
        if rx == ry:
            return (False, None)
        if x in self.isolated or y in self.isolated:
            return (False, frozenset({x, y}))
        # Direct pair check
        if not self.can_union(x, y):
            return (False, frozenset({x, y}))
        # Cross-class check: any member of rx's class has a no_merge
        # with any member of ry's class?
        # Same first pair as the full member×member scan: rx's members in
        # order, then ry's members in order.
        if self.no_merge:
            set_y = self._member_set[ry]
            for mx in self._class_members(rx):
                partners = self._nm_by.get(mx)
                if partners and not partners.isdisjoint(set_y):
                    for my in self._class_members(ry):
                        if my in partners:
                            return (False, frozenset({mx, my}))
        # Stable root choice: lexicographically smaller wins
        self._link(rx, ry)
        return (True, None)

    def add_no_merge(self, x, y, explicit: bool = False):
        fs = frozenset({x, y})
        self.no_merge.add(fs)
        self._nm_by.setdefault(x, set()).add(y)
        self._nm_by.setdefault(y, set()).add(x)
        if explicit:
            self.explicit_no_merge.add(fs)
        # Touch both ids so they appear as singleton classes if not
        # subsequently merged with anything else.
        self.find(x)
        self.find(y)

    def force_union(self, x, y) -> tuple[bool, frozenset | None]:
        """Curator-forced union (merge_decisions::merges). Clears AUTO
        no_merges between the two classes — a curator merge outranks any
        heuristic matcher no_match — but REFUSES if an EXPLICIT curator
        no_merge conflicts (a genuine curator contradiction). Returns
        (succeeded, conflicting_explicit_pair_or_None). Apply AFTER the
        confident-merge pass so both classes are fully formed and every
        cross-class auto no_merge gets cleared."""
        rx, ry = self.find(x), self.find(y)
        if rx == ry:
            return (True, None)
        if x in self.isolated or y in self.isolated:
            return (False, frozenset({x, y}))
        members_x = self._class_members(rx)
        members_y = self._class_members(ry)
        # Refuse on explicit curator no_merge conflict.
        for mx in members_x:
            for my in members_y:
                if frozenset({mx, my}) in self.explicit_no_merge:
                    return (False, frozenset({mx, my}))
        # Clear AUTO no_merges between the two classes (heuristic opinions
        # overridden by the curator merge).
        set_y = self._member_set[ry]
        for mx in members_x:
            partners = self._nm_by.get(mx)
            if not partners:
                continue
            for my in partners & set_y:
                fs = frozenset({mx, my})
                if fs in self.explicit_no_merge:
                    continue
                self.no_merge.discard(fs)
                partners.discard(my)
                self._nm_by[my].discard(mx)
        self._link(rx, ry)
        return (True, None)

    def classes(self) -> dict[str, list[str]]:
        groups: dict[str, list[str]] = defaultdict(list)
        for k in self.parent:
            groups[self.find(k)].append(k)
        return dict(groups)


# ---------------------------------------------------------------------------
# Unified entry construction
# ---------------------------------------------------------------------------


def _collect_year_alts(members: list[dict]) -> list[dict]:
    """Year alternatives from members that carry a `year_mark` (schema
    Coin.year_mark): one `{value, source, kind, reason}` per marked member,
    labelled by its source. Whether the member's year also drives the displayed
    year is the merge's business (`year_demote`); the template hides an alt
    whose value is already in the label. Order: member order; duplicates by
    (value, source) collapse."""
    return _collect_marked_alts(members, "year", "year_label")


def _collect_ruler_alts(members: list[dict]) -> list[dict]:
    """Ruler alternatives from members that carry a `ruler_mark` (schema
    Coin.ruler_mark) — the ruler-column analogue of `_collect_year_alts`."""
    return _collect_marked_alts(members, "ruler", "ruler")


def _collect_mint_alts(members: list[dict]) -> list[dict]:
    """Mint alternatives from members that carry a `mint_mark` (schema
    Coin.mint_mark). For an «erroneous» mark the seed's `mint` is already
    empty (`apply_mint_mark`) and the printed value sits in `mint_mark.value`,
    so the alt is shown and the value takes part in nothing else."""
    return _collect_marked_alts(members, "mint", "mint")


def _collect_nominal_alts(members: list[dict]) -> list[dict]:
    """Nominal alternatives from members that carry a `nominal_mark` (schema
    Coin.nominal_mark). For an «erroneous» mark the seed's `nominal` is
    already empty (`apply_nominal_mark`) and the printed value sits in
    `nominal_mark.value`."""
    return _collect_marked_alts(members, "nominal", "nominal")


def _collect_metal_alts(members: list[dict]) -> list[dict]:
    """Metal alternatives from members that carry a `metal_mark` (schema
    Coin.metal_mark); same shape as `_collect_mint_alts`."""
    return _collect_marked_alts(members, "metal", "metal")


def _catalog_values(cat, register: str) -> set[str]:
    v = (cat or {}).get(register) if isinstance(cat, dict) else None
    if v is None:
        return set()
    return {str(x).strip() for x in (v if isinstance(v, list) else [v]) if x is not None}


def _apply_catalog_marks_to_class(members: list[dict], out: dict) -> None:
    """Carry the members' catalogue-number marks (schema Coin.catalog_marks)
    onto the class.

    A «suspect» / «erroneous» number becomes a `catalog_alts` entry — shown,
    muted, beside the class's numbers; it is not in any member's catalog
    (`apply_catalog_marks` took it out at load), so it never reaches the
    class's own catalog. An «unverified» number is put into the class's
    catalog and listed in `catalog_unverified` («(?)»), unless another member
    carries the same number unmarked — then the attested number wins and the
    «(?)» goes (§4 verified-wins, applied to catalogue numbers), or unless it
    is one of several a source left open («20/23») and another of them is
    attested (`seed_merge.collect_catalog_unverified`). Alts and
    unverified entries a seed_unified member already carries pass through
    under the same rule."""
    alts: list[dict] = []
    alt_seen: set[tuple[str, str, str]] = set()
    for m in members:
        if not isinstance(m, dict):
            continue
        src = _source_label_of(m)
        for mk in m.get("catalog_marks") or []:
            if not isinstance(mk, dict) or not mk.get("register") or mk.get("value") is None:
                continue
            reg, val, kind = mk["register"], str(mk["value"]).strip(), mk.get("kind")
            if kind in ("suspect", "erroneous") and isinstance(mk.get("reason"), dict):
                k = (reg, val, src)
                if k not in alt_seen:
                    alt_seen.add(k)
                    alts.append({"register": reg, "value": val, "source": src,
                                 "kind": kind, "reason": dict(mk["reason"])})
        for a in m.get("catalog_alts") or []:
            if isinstance(a, dict) and a.get("register") and a.get("value") and a.get("source"):
                k = (a["register"], str(a["value"]), a["source"])
                if k not in alt_seen:
                    alt_seen.add(k)
                    alts.append(dict(a))
    if alts:
        out["catalog_alts"] = alts
    kept, gone = collect_catalog_unverified(members, _source_label_of)
    if not kept and not gone:
        return
    cat = out.setdefault("catalog", {})
    drop_catalog_numbers(cat, gone)
    for u in kept:
        cur = cat.get(u["register"])
        vals = [] if cur is None else (list(cur) if isinstance(cur, list) else [cur])
        if u["value"] not in {str(x).strip() for x in vals}:
            vals.append(u["value"])
        cat[u["register"]] = vals[0] if len(vals) == 1 else vals
    if kept:
        out["catalog_unverified"] = kept
    if not cat:
        out.pop("catalog", None)


def _collect_marked_alts(members: list[dict], key: str, label_field: str) -> list[dict]:
    out: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for m in members:
        if not isinstance(m, dict):
            continue
        mark = m.get(f"{key}_mark")
        # `value` = the source's printed value when an erratum replaced the
        # seed's own one; otherwise the seed's field IS the source's value.
        label = (mark.get("value") if isinstance(mark, dict) else None) or m.get(label_field)
        if not isinstance(mark, dict) or not label:
            continue
        kind = mark.get("kind")
        reason = mark.get("reason")
        if kind not in ("suspect", "erroneous", "approximate", "variant", "hedged") or not isinstance(reason, dict):
            continue
        src = _source_label_of(m)
        k = (str(label), src)
        if k in seen:
            continue
        seen.add(k)
        out.append({"value": str(label), "source": src, "kind": kind,
                    "reason": dict(reason)})
    # Alts a member already carries (a seed_unified member re-merged) pass through.
    for m in members:
        for a in (m.get(f"{key}_alts") or []) if isinstance(m, dict) else []:
            if isinstance(a, dict) and a.get("value") and a.get("source"):
                k = (str(a["value"]), str(a["source"]))
                if k not in seen:
                    seen.add(k)
                    out.append(dict(a))
    return out


def _collect_field_list(members: list[dict], field: str,
                          skip_first_list: bool = False) -> list[dict]:
    """For weight_rough_g / fineness / diameter_mm — collect ALL readings
    from every member as multi-source list entries. Dedupe by (value, source)
    so re-runs are deterministic.

    `skip_first_list`: when True, the FIRST member's list-form values
    are IGNORED (its scalar value still counts). Used by absorb when
    the first member is the foundation (final entry) and its list-form
    is absorb-cached output from a prior run. The fresh re-derivation
    should rebuild from composed_of members' attestations rather than
    propagating cached values. Concrete case: `unified-dk-numista-474583`
    foundation had cached list [14.38 galster, 36.31 numista] from a
    previous merger output that merged Numista + Galster c3g-103.
    After the Galster ruler-scope fix split them, seed_unified now
    has only 36.31 from Numista. Without `skip_first_list`, the
    foundation's cached 14.38 (Galster) survives re-enrichment as a
    phantom reading.
    """
    seen: set[tuple] = set()
    out: list[dict] = []
    shared = _shared_scalar_labels(members)
    for idx, m in enumerate(members):
        val = m.get(field)
        if val is None:
            continue
        if isinstance(val, (int, float)):
            # A non-positive measurement (0.0 / negative) is a source
            # placeholder for «not recorded», not a real reading — drop it
            # (schema requires value > 0; common in IKMK/KMM specimens whose
            # weight field is blank → harvested as 0.0).
            if val <= 0:
                continue
            # bare-number form — synthesise source from member id
            entry = {"value": float(val), "source": _source_label_of(m)}
            # Two members of the class publish under the same label (two
            # Numista types, two Hede sub-variants): the reading names its
            # seed, so the render pairs it with that specimen's own other
            # readings and never with the other specimen's (curator
            # 2026-11-05; Galster 172: 6,45 g × .875 was a pairing no source
            # gives).
            if entry["source"] in shared and m.get("id"):
                entry["specimen"] = m["id"]
            key = _reading_key(entry)
            if key not in seen:
                seen.add(key)
                out.append(entry)
        elif isinstance(val, list):
            # When the caller marks the first member as foundation
            # (absorb's existing final entry), skip its cached list-
            # form values. Its scalar reading (if any) still counts;
            # the list is purely the previous-absorb output and may
            # contain stale entries (now-removed composed_of sources).
            if idx == 0 and skip_first_list:
                continue
            # A fineness RANGE whose lower bound is 0 («Finhed: 0,000-0,212»,
            # Lindahl 1955 p. 79 «0/1000—212/1000»): the source says the
            # specimens run from copper to billon, so the 0 is a reading, not
            # a «not recorded» placeholder (curator 2026-11-05). It is kept
            # only beside a positive reading of the same source in the same
            # member; a lone 0 is still a placeholder.
            _zero_ok: set = set()
            if field == "fineness":
                _zero_ok = {it.get("source") for it in val
                            if isinstance(it, dict)
                            and isinstance(it.get("value"), (int, float))
                            and it["value"] > 0}
                # On a coin attested as copper the 0 is the alloy itself (the
                # copper issue of Galster 5; curator 2026-12-13).
                if m.get("metal") == "copper" and m.get("metal_verified"):
                    _zero_ok |= {it.get("source") for it in val
                                 if isinstance(it, dict)}
            for item in val:
                if not isinstance(item, dict):
                    continue
                v = item.get("value")
                if not isinstance(v, (int, float)):
                    continue
                if v < 0 or (v == 0 and item.get("source") not in _zero_ok):
                    continue  # non-positive = source «not recorded» placeholder
                raw_src = item.get("source", "?")
                # Detect & fix stale synthesised labels from a prior buggy
                # split — when the source string matches a dash-segment
                # of ANY member's id (e.g. `'26'` from `km-26-fr-karl-
                # plon-1760` via the old `split('-')[1]` fallback), re-
                # synthesise from the matching member's id so the
                # user-facing tooltip shows the correct source name.
                if (isinstance(raw_src, str)
                        and raw_src
                        and " " not in raw_src
                        and len(raw_src) <= 8):
                    # Look across all members for an id whose segments
                    # contain this stale label. Prefer the first match.
                    for cand in members:
                        cid = cand.get("id")
                        if cid and raw_src in str(cid).split("-"):
                            correct = _source_label_from_id(cid)
                            if correct and correct != "?":
                                raw_src = correct
                                break
                entry = {"value": float(v), "source": raw_src}
                # A curation mark (`erroneous` / `suspect` / `template`) travels
                # with the reading, and the list of kinds is the one in
                # seed_merge, so a new kind is added in one place. Each is a
                # curator's judgement about the source that must survive every
                # merge: dropping `erroneous` here would silently re-admit the
                # value to Δ on the next re-flow, and dropping `template` lost
                # the Nobel (§) marks until 2026-09-28. When two members carry the
                # same (value, source) and only one is marked, the mark wins —
                # a disbelief is never cancelled by an unmarked duplicate.
                for _mk in _CURATION_MARK_KEYS:
                    if item.get(_mk):
                        entry[_mk] = item[_mk]
                if item.get("specimen"):
                    entry["specimen"] = item["specimen"]
                # «heaviest / lightest piece of the type» (FieldValue.extreme)
                if item.get("extreme"):
                    entry["extreme"] = item["extreme"]
                # the wrong figure printed for the same specimen
                if item.get("misprint"):
                    entry["misprint"] = item["misprint"]
                # `fragment` is no disbelief in the figure: a fragment and a
                # whole coin of one source can weigh the same (SHM, Galster 5:
                # 12 such weights), and the whole coin's reading stays unmarked
                # — so the two are separate readings (curator 2026-12-12).
                key = _reading_key(entry)
                if key not in seen:
                    seen.add(key)
                    out.append(entry)
                elif any(entry.get(_mk) for _mk in _CURATION_MARK_KEYS):
                    for prior in out:
                        if _reading_key(prior) == key:
                            for _mk in _CURATION_MARK_KEYS:
                                if entry.get(_mk):
                                    prior.setdefault(_mk, entry[_mk])
                            break
    # Drop stale numeric / dash-segment source labels (e.g. '15', '156',
    # 'dk') unconditionally — these are residue from historical absorb
    # runs where the now-fixed `_source_label_from_id` returned the
    # wrong split segment of curator V1 ids (`km-N-ruler-year`,
    # `dk-tid-N`, etc.). The actual measurement readings carry their
    # correct source (`hede`, `numismaster`, `ucoin`, `bruun`, etc.)
    # via the fresh re-derivation pass above. A stale numeric-only
    # source label refers to no real source — it is a leftover that
    # would otherwise show as a meaningless number in the rendered
    # tooltip.
    import re as _re
    _stale_src = _re.compile(r"^[a-z]?\d+[a-z]?$|^dk$|^sh$|^lu$|^hb$|^en$|^de$|^uk$")
    cleaned: list[dict] = []
    for e in out:
        s = e.get("source", "")
        if isinstance(s, str) and _stale_src.match(s):
            continue  # unconditional drop of synthesised-from-bad-split labels
        cleaned.append(e)
    # Collapse same-value entries whose source labels are nested
    # variants of one another. Pattern: same `value`, sources
    # `[X, X tid N]` or `[X, X N# N]` — both refer to the same external
    # citation (the more-specific form annotates which entry on X). Keep
    # only the MORE SPECIFIC label (drop the bare prefix). Real
    # multi-source attestations (Hede + Bruun + ucoin) keep all
    # distinct labels.
    by_value: dict[float, list[dict]] = {}
    for e in cleaned:
        by_value.setdefault(e["value"], []).append(e)
    nested_pruned: list[dict] = []
    for val, entries in by_value.items():
        if len(entries) > 1:
            srcs = [e.get("source", "") for e in entries
                    if isinstance(e.get("source"), str)]
            # If any source is a prefix of another (e.g. «ucoin» of
            # «ucoin tid 97375»), the prefix is redundant — drop it.
            to_drop_idx: set[int] = set()
            for i, src_i in enumerate(srcs):
                for j, src_j in enumerate(srcs):
                    if i == j or not src_i or not src_j:
                        continue
                    # src_i is a prefix of src_j with a space boundary
                    if (len(src_i) < len(src_j)
                            and src_j.startswith(src_i + " ")):
                        to_drop_idx.add(i)
            for k, e in enumerate(entries):
                if k not in to_drop_idx:
                    nested_pruned.append(e)
        else:
            nested_pruned.extend(entries)
    # Deterministic order: by value, then source, then specimen
    nested_pruned.sort(key=lambda e: (e["value"], e["source"], e.get("specimen") or "",
                                      bool(e.get("fragment"))))
    return nested_pruned


def _reading_key(e: dict) -> tuple:
    """Identity of a measured reading inside one class's list."""
    return (e["value"], e["source"], e.get("specimen"), bool(e.get("fragment")))


_MEASURE_FIELDS = ("weight_rough_g", "fineness", "diameter_mm")


def _shared_scalar_labels(members: list[dict]) -> set[str]:
    """Source labels that two or more members publish SCALAR measurements
    under, at least one of them a fineness. Only such readings need
    `specimen`: with one member per label the label alone already says which
    weight goes with which fineness, and where no member of the label gives a
    fineness there is nothing to pair (KMM / IKMK specimens) — the data stays
    as it was."""
    from collections import Counter
    def _pos(x):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and x > 0
    n: Counter = Counter()
    with_fin: set[str] = set()
    for m in members:
        if not isinstance(m, dict):
            continue
        if any(_pos(m.get(f)) for f in _MEASURE_FIELDS):
            lab = _source_label_of(m)
            n[lab] += 1
            if _pos(m.get("fineness")):
                with_fin.add(lab)
    return {lab for lab, k in n.items() if k > 1 and lab in with_fin}


def _source_label_of(entry: dict | None) -> str:
    """Source label of a seed / unified / final entry. A class id (`c-<hex>`,
    D49) carries no source signature — the entry's `label` (the
    `unified-<top-authority member>` name) does; a seed's id is its own."""
    if not isinstance(entry, dict):
        return "?"
    return _source_label_from_id(entry.get("label") or entry.get("id"))


def _source_label_from_id(coin_id: str | None) -> str:
    if not coin_id:
        return "?"
    # Strip the `unified-` wrapper that the cross-source merger prefixes
    # to its output ids — the underlying source signature lives in the
    # post-prefix part.
    if coin_id.startswith("unified-"):
        coin_id = coin_id[len("unified-"):]
    if coin_id.startswith("dk-hede-") or coin_id.startswith("hede-"):
        return "hede"
    if coin_id.startswith("dk-bruun-") or coin_id.startswith("bruun-"):
        return "bruun"
    if coin_id.startswith("dk-numismaster-"):
        return "numismaster"
    if coin_id.startswith("dk-numista-"):
        return "numista"
    if coin_id.startswith("dk-galster-") or coin_id.startswith("galster-"):
        return "galster"
    # KMM (Den kgl. Mønt- og Medaillesamling / Nationalmuseet) specimen ids
    # `kmk-NNNNN`. Without this branch the generic split returned the numeric
    # object-id segment («156725»), which the stale-source regex
    # (`^[a-z]?\d+[a-z]?$`) then PURGED — silently dropping every KMM-sourced
    # weight/diameter reading from the multi-source list (e.g. the 17.4 g of
    # the Frederik I Ribe Nobel kmk-156725). Label as «kmk» so the reading
    # survives + the tooltip shows a real source.
    if coin_id.startswith("kmk-"):
        return "kmk"
    # IKMK Berlin specimen ids `ikmk-NNNNN`. Same trap as kmk: the generic
    # split returned the numeric object-id («18203389»), purged by the
    # stale-source regex → every IKMK weight/diameter reading silently dropped
    # from multi-source lists (4000+ entries). Label as «ikmk».
    if coin_id.startswith("ikmk-"):
        return "ikmk"
    # ucoin V1 ids also appear as `tid-tid-NNNN` (the bare `tid` query-param
    # prefix doubled). Same source as dk-/sh-/hb-/lu-tid → label «ucoin», not
    # the literal «tid» the generic split would yield.
    if coin_id.startswith("tid-tid-") or coin_id.startswith("tid-"):
        return "ucoin"
    # ucoin V1 carryover ids — `dk-tid-`, `sh-tid-`, `hb-tid-`,
    # `lu-tid-`. The «tid» token is the URL query-param name from
    # ucoin (`?tid=NNNN`); the actual SOURCE is ucoin.net, so label
    # as such for human-readable provenance tooltips.
    if (coin_id.startswith("dk-tid-")
            or coin_id.startswith("sh-tid-")
            or coin_id.startswith("hb-tid-")
            or coin_id.startswith("lu-tid-")):
        return "ucoin"
    # ucoin V1 curator-named ids — `km-N-ruler-YYYY` / `km-xNNN-ruler-YYYY`
    # / `km-NNN-YYYY` / `bruun-NNNNN-ruler-mint-YYYY` / `lange-NNN-ruler-
    # mint-YYYY` and similar V1 curator hand-shaped ids that end with a
    # 4-digit year. Per `build_ucoin_seed.py` §«Preserve V1's custom id»,
    # curator-named entries (no `tid` query-param assigned) carry this
    # shape. The V1-foundation entries came through V1 curator imports
    # where ucoin was the primary source — label them so the
    # weight/fineness multi-source list shows «ucoin» rather than the
    # numeric KM/Bruun/Lange catalog index segment.
    if (coin_id.startswith("km-")
            or coin_id.startswith("bruun-")
            or coin_id.startswith("lange-")) and coin_id.count("-") >= 2:
        # End-of-id year check — pattern `…-YYYY` with 4-digit year
        last = coin_id.rsplit("-", 1)[-1]
        if last.isdigit() and len(last) == 4:
            return "ucoin"
        # km-N-ruler-… without trailing year — still ucoin V1 carryover
        if coin_id.startswith("km-") and coin_id.count("-") >= 3:
            return "ucoin"
    # NumisMaster-prefixed entity IDs from the location-aware builder
    # (e.g. `schleswig_holstein-numismaster-X`).
    if "-numismaster-" in coin_id:
        return "numismaster"
    if "-numista-" in coin_id:
        return "numista"
    # Generic fallback. SAFETY NET (the ikmk/kmk-class trap): when the second
    # segment is a bare numeric object-id (`<source>-<NNNNN>`), the SOURCE is
    # the FIRST segment, not the number — returning the number would be purged
    # by the stale-source regex, silently dropping that source's measurement
    # readings. So fall back to the source prefix for any future `src-NNNNN`
    # shape rather than the numeric id.
    parts = coin_id.split("-")
    if len(parts) >= 2:
        return parts[0] if parts[1].isdigit() else parts[1]
    return "?"


_GALSTER_REF_RE = re.compile(r"Galster (\d+)")


def _collect_sources(members: list[dict],
                       skip_first_list: bool = False) -> list[dict]:
    """Union members' source lists with smart de-duplication.

    Two regimes by URL shape:

    * **Single-page sources** (each URL == one cited record): URL is
      the primary identity; multiple entries with the same URL but
      different `ref` / `type` labels are RE-LABELS of the same
      citation, NOT distinct references. Dedupe by URL alone, keep
      the first occurrence. Covers `danskmoent.dk/*.htm`,
      `en.numista.com/<id>`, `en.ucoin.net/coin/.../?tid=<n>`,
      `numismaster.com/MC_<n>`, `numista.com/`, IKMK `ikmk.smb.museum/`.
    * **Multi-record sources** (one URL hosts many citations, with
      `ref` carrying the per-citation discriminator — page / lot / etc.):
      dedupe by (URL, ref, type) — keep distinct refs even when URL
      collides. Covers Bruun PDFs (Stack's Bowers catalogues — one
      PDF, hundreds of lots), institutional library PDFs.

    `skip_first_list`: when True, the FIRST member's sources list is
    ignored. Used by absorb when the first member is the foundation
    (final entry) and its sources list is absorb-cached output from a
    prior run — may contain phantom citations from composed_of sources
    that have since been split off (e.g. Galster c3g-103 ref left in
    Numista 474583's sources after the Galster ruler-scope split). Re-
    derive from composed_of unified members only.

    Triggers for the «single-page» regime: known host substrings.
    Anything else falls through to the strict (url, ref, type) key.
    """
    _SINGLE_PAGE_HOSTS = (
        "danskmoent.dk",
        "en.numista.com",
        "en.ucoin.net",
        "numismaster.com",
        "ikmk.smb.museum",
        "samlingar.shm.se",
    )
    galster_bases: dict[str, set[str]] = {}
    for idx, m in enumerate(members):
        if idx == 0 and skip_first_list:
            continue
        for s in m.get("sources") or []:
            if isinstance(s, dict):
                g = _GALSTER_REF_RE.match(s.get("ref") or "")
                if g:
                    galster_bases.setdefault(s.get("url") or "", set()).add(g.group(1))
    seen_keys: set[tuple] = set()
    out: list[dict] = []
    for idx, m in enumerate(members):
        if idx == 0 and skip_first_list:
            continue
        for s in m.get("sources") or []:
            if not isinstance(s, dict):
                continue
            url = s.get("url") or ""
            ref = s.get("ref") or ""
            stype = s.get("type") or ""
            # A .pdf URL is ALWAYS a multi-record source (one catalogue PDF
            # hosts hundreds of lots, the per-lot discriminator living in
            # `ref`), regardless of host. This guard must precede the
            # single-page-host check. The Bruun catalogue PDFs are hosted
            # per-part on DIFFERENT origins: Parts I/III/IV on stacksbowers.com
            # (never a _SINGLE_PAGE_HOST, so already triple-keyed and correct),
            # but Part II on danskmoent.dk/pdf/SBG_Mar2025_LEBruunPtII…pdf —
            # whose "danskmoent.dk" host substring mis-classified it as
            # single-page, collapsing every Part-II lot to ONE citation under
            # url-only dedup. (Caught 2026-06-02: a 2-Speciedaler type lost
            # "Bruun Part II, lot 14032" because "lot 14013" of the same PtII
            # PDF was seen first.) The .pdf guard fixes Part II and is
            # host-agnostic, so a future danskmoent mirror of any other part
            # is covered too.
            if url.lower().endswith(".pdf"):
                key = ("trip", url, ref, stype)
            elif any(host in url for host in _SINGLE_PAGE_HOSTS):
                # A danskmoent Galster index page (pommgals.htm, hans.htm …)
                # carries several Galster numbers: each base number is its
                # own citation (Galster 8 and 12 both on pommgals.htm,
                # 2026-11-03). A page with one base number keeps url-only
                # dedup, so «92» / «92A» and unlabelled refs stay one.
                g = _GALSTER_REF_RE.match(ref)
                key = (("url", url, g.group(1))
                       if g and len(galster_bases.get(url, ())) > 1
                       else ("url", url))
            else:
                key = ("trip", url, ref, stype)
            if key in seen_keys:
                continue
            seen_keys.add(key)
            out.append(s)
    return out


def _collect_mints(members: list[dict]) -> str | list[str] | None:
    """Collect mint(s) from unified members per verified-wins precedence.

    Per CLAUDE.md §4 «verified-wins-over-unverified» principle applied
    to mint specifically (user-confirmed 2026-05-19): a `mint_verified:
    False` value is a curator GUESS (typically V1 bootstrap default
    «Kopenhagen» for Danish coins, or a parser heuristic). It cannot
    OVERRIDE a `mint_verified: True` authoritative attestation, and
    when no verified attestation exists, the lower-authority guess
    must yield to the higher-authority source's mint.

    Precedence:
      Tier 1: ANY member has `mint_verified: True`
              → use ONLY those members' mints (drop unverified guesses)
      Tier 2: All members unverified
              → use only the HIGHEST-_authority_score source's mints
              (e.g. Hede outranks ucoin even when neither flips the
              verified flag; the ucoin curator's «Kopenhagen» default
              is dropped in favour of Hede's parser-extracted mint)
      Tier 3: All members at authority score 0
              → fall back to UNION of all mints (legitimate joint-mint
              coins like Altona+Kopenhagen where both attest the same
              physical issue)

    A mint the curator marked «suspect» (`mint_mark.kind == suspect`) is
    shown as a `mint_alts` entry «(*)» and does not enter the class's mint
    when another member gives an unmarked one (curator 2026-11-08, Hede 23
    Blaffert: Malmø the mint, KMM's Flensborg «(*)»). When every member
    with a mint is marked, the marked mints stay.
    """
    def _suspect(m):
        mk = m.get("mint_mark")
        return isinstance(mk, dict) and mk.get("kind") == "suspect"
    if any(m.get("mint") is not None and not _suspect(m) for m in members):
        members = [m for m in members if not _suspect(m)]
    # Tier 1: verified mints, when any exist (with non-empty mint)
    source_members = [m for m in members
                      if bool(m.get("mint_verified")) and m.get("mint") is not None]
    if not source_members:
        # Tier 2: keep only the highest-authority members WITH a mint.
        # Members lacking a mint contribute no information at this tier —
        # filtering them out lets lower-authority members with attested
        # mints (e.g. Galster authority=1 with mint=['Kopenhagen','Malmö'])
        # carry the result when higher-authority members lack mint
        # (e.g. Numista authority=2 with mint=None).
        with_mint = [(m, _authority_score(m.get("id", ""))) for m in members
                     if m.get("mint") is not None]
        max_score = max((s for _, s in with_mint), default=0)
        if max_score > 0:
            source_members = [m for m, s in with_mint if s == max_score]
        elif with_mint:
            # Tier 3: all with-mint members at score 0 — keep them all
            source_members = [m for m, _ in with_mint]
        else:
            # Nothing has a mint
            source_members = []
    raw_mints: list[str] = []
    for m in source_members:
        mint = m.get("mint")
        if mint is None:
            continue
        for mt in (mint if isinstance(mint, list) else [mint]):
            if isinstance(mt, str):
                raw_mints.append(mt)
    # Canonicalise spelling + de-dup + certain-wins across the WHOLE union
    # (Kopenhagen ≡ København ≡ K�benhavn ≡ Kbh. → «Kopenhagen»; «Altona;
    # Copenhagen» split; «X?» dropped when certain «X» also attested). One
    # call so the certain-wins pass sees every member's mints together,
    # instead of «[Kopenhagen, K�benhavn]» / «[Kopenhagen, Kopenhagen?]».
    return _canonicalise_mint(raw_mints)


class MetalConflictError(Exception):
    """Raised when merged members carry >=2 distinct `metal_verified: True`
    metals that are NOT one of the thin-line alloy pairs — a real divergence
    the curator must resolve, not have the merger silently pick one. Shipped
    2026-06-20 after a KMM museum «soelv» (metal_verified:True) silently beat
    Hede «copper» (metal_verified:True) on unified-dk-hede-f6h17."""


# Thin-line alloy pairs: a verified-vs-verified disagreement WITHIN one of
# these is NOT a real conflict — it's the same metal under a looser-vs-tighter
# label, so warn (pick by authority) instead of aborting. Each pair is checked
# as a self-contained set: a conflict spanning two pairs (e.g. silver/copper)
# is NOT in any single pair → still raises.
#   {silver, billon}  — low-grade billon vs silver (user-set 2026-06-20)
#   {bronze, copper}  — bronze IS a copper alloy (~95% Cu); museums tag a
#                       bronze coin «kobber»/copper. The numismatic catalogue
#                       (Hede/Numista/NumisMaster) carries the precise «bronze»;
#                       authority resolves it (user-set 2026-06-22, c9h18b).
_THIN_LINE_METAL_PAIRS = ({"silver", "billon"}, {"bronze", "copper"})

# Sources whose METAL label is precise enough to DECIDE a thin-line ambiguity
# (curator 2026-06-25). Hede/Numista/Bruun carry the precise alloy; Galster too.
# numismaster/ucoin/kmk/ikmk routinely use the looser umbrella term («sølv» for
# a low-grade billon, «kobber»/copper for a bronze) so they VOTE but cannot
# DECIDE alone — at a tie or with no precise source the refinement wins.
_AUTHORITATIVE_METAL_SOURCES = {"hede", "numista", "bruun", "galster"}

# Populated by the ABSORB pass (absorb_seeds_into_final_v2) with {id: coin} for
# every seed / seed_unified entry so a unified member's composed_of chain can be
# flattened back to its leaf specimens for the per-resource metal vote. Stays
# EMPTY in the merger run (build_unified passes leaf seed members directly), so
# `_flatten_metal_leaves` is a no-op there.
_LEAF_INDEX: dict[str, dict] = {}


def _flatten_metal_leaves(members: list[dict]) -> list[dict]:
    """Expand each member to its leaf specimens via `_LEAF_INDEX`. A member with
    no composed_of (a leaf seed entry — the merger case) is returned as-is."""
    if not _LEAF_INDEX:
        return list(members)
    out: list[dict] = []
    seen: set = set()

    def _rec(cid: str):
        if cid in seen:
            return
        seen.add(cid)
        c = _LEAF_INDEX.get(cid)
        if c is None:
            return
        kids = [x for x in (c.get("composed_of") or []) if x != cid]
        if kids:
            for k in kids:
                _rec(k)
        else:
            out.append(c)

    for m in members:
        # NB: do NOT strip a composed_of entry equal to m's own id — a FINAL
        # entry lists its absorbed seed_unified entry (SAME id, different layer)
        # in composed_of; that entry resolves via _LEAF_INDEX to the real leaf
        # specimens. `seen` prevents true infinite loops.
        kids = m.get("composed_of") or []
        if kids:
            before = len(out)
            for k in kids:
                _rec(k)
            if len(out) == before:           # nothing resolved → keep member
                out.append(m)
        else:
            out.append(m)
    return out


_SILVER_BILLON = frozenset({"silver", "billon", "silver_billon"})


def _assay_metal(specimens: list[dict]) -> str | None:
    """Metal of the assayed leaf specimens (Metallanalyser av mynt), combined:
    one kind → that kind; silver and billon together → silver_billon."""
    kinds: set[str] = set()
    for s in specimens:
        if _source_label_of(s) != "metallanalyser" or not s.get("metal_verified"):
            continue
        m = s.get("metal")
        if m == "silver_billon":
            kinds |= {"silver", "billon"}
        elif m in _SILVER_BILLON:
            kinds.add(m)
    if not kinds:
        return None
    return "silver_billon" if len(kinds) > 1 else kinds.pop()


def _thin_line_fineness_floats(specimens: list[dict]) -> list[float]:
    out: list[float] = []
    for s in specimens:
        fv = s.get("fineness")
        for x in (fv if isinstance(fv, list) else [fv] if fv is not None else []):
            v = x.get("value") if isinstance(x, dict) else x
            try:
                out.append(float(v))
            except (TypeError, ValueError):
                pass
    return out


def _thin_line_consensus_metal(specimens: list[dict], pair: set) -> str:
    """Resolve a {silver,billon} or {bronze,copper} ambiguity by per-resource,
    authority-weighted consensus (curator decision 2026-06-25):

      1. HARD guard (silver/billon): fineness ≥ 0.50 → silver (billon is
         physically impossible above the standard ~30% Danish billon line, and
         certainly above 50%).
      2. Per-resource collapsed vote (5 kmk specimens = ONE kmk vote = the
         resource's internal verified-majority metal; internal tie → abstain),
         weighted by `_authority_score` (Hede 5 > Bruun 4 > Numista 2 > Galster 1
         > loose 1). Verified attestations preferred; unverified only if no
         verified vote exists.
      3. The vote DECIDES only if a precise source
         (`_AUTHORITATIVE_METAL_SOURCES`) voted AND one metal has a strictly
         higher weighted score.
      4. Otherwise (no precise source, or weighted tie) → tiebreak: silver/billon
         by fineness (< 0.30 → billon, ≥ 0.40 → silver, 0.30–0.40 or unknown →
         billon); bronze/copper → bronze. Refinement (billon/bronze) is the
         standing default because the looser umbrella label is the lossy one.
    """
    refine = "bronze" if pair == {"bronze", "copper"} else "billon"
    gen = "copper" if pair == {"bronze", "copper"} else "silver"
    fvals = _thin_line_fineness_floats(specimens)
    if pair == {"silver", "billon"} and fvals and min(fvals) >= 0.50:
        return "silver"

    def _vote(verified_only: bool):
        by_res: dict[str, dict] = {}
        rep: dict[str, str] = {}
        for s in specimens:
            m = s.get("metal")
            if m not in pair:
                continue
            if verified_only and not s.get("metal_verified"):
                continue
            r = _source_label_of(s)
            by_res.setdefault(r, {})[m] = by_res.setdefault(r, {}).get(m, 0) + 1
            rep.setdefault(r, s.get("id") or "")
        score: dict[str, int] = {}
        has_auth = False
        for r, counts in by_res.items():
            ranked = sorted(counts.items(), key=lambda kv: -kv[1])
            if len(ranked) == 1 or ranked[0][1] > ranked[1][1]:
                w = max(1, _authority_score(rep[r]))
                score[ranked[0][0]] = score.get(ranked[0][0], 0) + w
                if r in _AUTHORITATIVE_METAL_SOURCES:
                    has_auth = True
        return score, has_auth

    score, has_auth = _vote(True)
    if not score:
        score, has_auth = _vote(False)
    if has_auth and score.get(gen, 0) != score.get(refine, 0):
        return gen if score.get(gen, 0) > score.get(refine, 0) else refine
    # tiebreak
    if pair == {"silver", "billon"}:
        if fvals:
            if max(fvals) < 0.30:
                return "billon"
            if min(fvals) >= 0.40:
                return "silver"
        return "billon"
    return "bronze"


def _collect_metal(members: list[dict], *, foundation_first: bool = False,
                   foundation_holds: frozenset | set = frozenset()) -> str | None:
    """Pick metal across unified members per verified-wins precedence.

    `foundation_first` — set by the ABSORB path, where `members[0]` is the FINAL
    entry itself rather than an independent source (see `_enrich_final_entry`).
    It tells the verified-vs-verified guard below to treat a foundation-vs-members
    disagreement as a stale derived value rather than as two sources in conflict.
    `foundation_holds` carries that final's `_curation_holds` so a deliberately
    frozen metal is respected instead of being recomputed. Both default off, so
    the MERGER path — where every member really is an independent source —
    behaves exactly as before.

    Per CLAUDE.md §4 «verified-wins-over-unverified» applied to metal:
    a `metal_verified: False` value is typically a builder inference
    (ucoin builder maps Müntzfuß → metal, NumisMaster builder maps
    composition → metal). When two builders disagree on metal AND only
    one side is `metal_verified: True`, the verified side wins.

    Precedence (mirrors `_collect_mints`):
      Tier 1: ANY member has `metal_verified: True`
              → use the highest-_authority_score member among those.
              Ties broken in REVERSE insertion order — i.e. members
              appended LAST win when authority tied, because absorb's
              members list is [fc, *composed_of_unified]: the
              composed_of unified entries are FRESHER cross-source
              merge results, while fc is the (potentially stale)
              foundation. When fc and a composed_of member tie on
              authority but disagree on metal, the fresh unified
              attestation should win.
      Tier 2: All members unverified
              → fall back to first non-None metal among the highest-
              authority-scored members
      Tier 3: No metal anywhere → None

    THIN-LINE SHORT-CIRCUIT (curator 2026-06-25): a {silver,billon} or
    {bronze,copper} spread is NOT a real conflict but an umbrella-vs-precise
    labelling ambiguity — resolved by `_thin_line_consensus_metal` (per-resource
    authority-weighted vote + fineness tiebreak) over the flattened leaf
    specimens, BEFORE the verified-wins precedence below.
    """
    # Thin-line short-circuit: resolve a pure silver/billon or bronze/copper
    # spread by consensus over the leaf specimens (flattened via _LEAF_INDEX in
    # the absorb run; identity in the merger run).
    _specimens = _flatten_metal_leaves(members)
    _distinct = {s.get("metal") for s in _specimens if s.get("metal")}
    # An assayed composition decides a silver/billon question outright
    # (curator 2026-10-26): its metal follows the 50 % Ag line per coin, and
    # the umbrella «silver» / «billon» of a catalogue or museum record does
    # not outvote it. Any other metal in the class keeps the rules below.
    _assay = _assay_metal(_specimens)
    if (_assay is not None and _distinct <= _SILVER_BILLON
            and "metal" not in foundation_holds):
        return _assay
    _thin = next((p for p in _THIN_LINE_METAL_PAIRS if _distinct == p), None)
    if _thin is not None:
        return _thin_line_consensus_metal(_specimens, _thin)
    # copper and lead strikes of one type → both metals (curator 2026-11-07)
    if (len(_distinct) > 1 and _distinct <= _COPPER_LEAD
            and "metal" not in foundation_holds):
        return "copper_lead"
    # Tier 1: verified attestations. Sort key: (-authority, -insertion_index)
    # so high-authority wins; ties broken by later insertion (fresher).
    indexed = list(enumerate(members))
    verified = [(idx, m) for idx, m in indexed
                if bool(m.get("metal_verified")) and m.get("metal")]
    if verified:
        # Verified-vs-verified metal-conflict guard (2026-06-20). Two sources
        # both `metal_verified: True` but disagreeing on metal is a genuine
        # divergence the curator must resolve — silently picking by authority
        # once shipped a wrong metal (KMM museum «soelv» beat Hede «copper» on
        # unified-dk-hede-f6h17). EXCEPTION: the thin-line alloy pairs
        # (silver<->billon, bronze<->copper) are NOT real conflicts — same metal
        # under looser-vs-tighter labels — so warn and let authority pick. Any
        # other disagreement (copper/silver, gold/silver, …) raises so the run
        # stops and the curator reviews + decides the metal.
        verified_metals = {m.get("metal") for _, m in verified}
        if len(verified_metals) >= 2:
            host = members[0].get("id") if members else "?"
            detail = ", ".join(f"{m.get('metal')}={m.get('id')}"
                               for _, m in verified)
            thin = next((p for p in _THIN_LINE_METAL_PAIRS
                         if verified_metals <= p), None)
            if thin is not None:
                label = "<->".join(sorted(thin))
                print(f"  ⚠ metal-conflict {label} (thin line — picking "
                      f"by authority) on {host}: {detail}", file=sys.stderr)
            elif foundation_first:
                # The absorb passes the FINAL itself as members[0] so a curated
                # foundation wins scalar gap-fill. That makes the guard below
                # misfire: it was written for two independent SOURCES that
                # disagree (the 2026-06-20 f6h17 case, KMM «soelv» beating Hede
                # «copper»), and it cannot tell that apart from a final whose
                # own STORED value disagrees with the members it is derived
                # from. The two are different things and only the first is a
                # divergence anyone must resolve.
                #
                # The tell in the error text was that both sides printed the
                # SAME id — «billon=unified-dk-bruun-8027, copper=unified-dk-
                # bruun-8027» — because a final named after its unified class
                # collides with that very class in the member list. So the
                # partition CANNOT key on id; it keys on position, which is the
                # documented contract of `_enrich_final_entry`.
                #
                # When the real members agree among themselves and only the
                # stored foundation value differs, the project already has the
                # rule: `_curation_holds` marks a value as deliberate, and a
                # field without one is derived and regenerable (CLAUDE.md,
                # «Manual-override preservation»). So a held value stands and a
                # loose one follows its members. A disagreement WITHIN the
                # members still raises — that guard is untouched.
                member_metals = {m.get("metal") for i, m in verified if i != 0}
                found = next((m for i, m in verified if i == 0), None)
                if found is not None and len(member_metals) == 1:
                    members_say = next(iter(member_metals))
                    if "metal" in foundation_holds:
                        print(f"  ⚠ metal {found.get('metal')} on {host} is "
                              f"curation-held; members attest {members_say} "
                              f"— keeping the held value", file=sys.stderr)
                        return found.get("metal")
                    print(f"  ⚠ metal on {host}: stored {found.get('metal')!r} "
                          f"→ {members_say!r} (members agree and the field "
                          f"carries no _curation_holds)", file=sys.stderr)
                    return members_say
                raise MetalConflictError(
                    f"verified-vs-verified metal conflict on {host}: {detail}. "
                    f"Two sources both metal_verified:True disagree on metal "
                    f"(not a thin-line alloy pair). The merger must NOT silently "
                    f"pick one — resolve the wrong source's metal (curator value "
                    f"/ _source_errata) and re-run.")
            else:
                raise MetalConflictError(
                    f"verified-vs-verified metal conflict on {host}: {detail}. "
                    f"Two sources both metal_verified:True disagree on metal "
                    f"(not a thin-line alloy pair). The merger must NOT silently "
                    f"pick one — resolve the wrong source's metal (curator value "
                    f"/ _source_errata) and re-run.")
        verified_sorted = sorted(
            verified,
            key=lambda im: (-_authority_score(im[1].get("id", "")), -im[0]))
        return verified_sorted[0][1].get("metal")
    # Tier 2: highest-authority unverified, fresher when tied
    sorted_members = sorted(
        indexed,
        key=lambda im: (-_authority_score(im[1].get("id", "")), -im[0]))
    for _, m in sorted_members:
        v = m.get("metal")
        if v:
            return v
    return None


def _merge_km_field(members: list[dict], entity_id: str | None) -> tuple[
    str | dict | None, list[tuple[str, str, str]]
]:
    """Merge `catalog.km` across members into MAXIMAL representation:
    every distinct register-value pair is preserved. Handles bare-form
    + dict-form mixture across sources without losing cross-volume info.

    Example: hede.km = "75" (bare, danish_realm entity → infer dk),
             numismaster.km = {dk: "75", sh: "29"}
    Output:  km = {dk: "75", sh: "29"}   ← cross-volume sh="29" preserved
    (was being silently lost before this fix — see commit message).

    Returns (merged_km, conflicts). conflicts is a list of
    (scope_key, top_auth_value, conflicting_value) — items where two
    members disagreed on the same register's KM. Top-auth wins for the
    merged output; conflicts are surfaced for diagnostic logging.
    """
    # Accumulate DISTINCT values per register (authority order, top-auth
    # first) into a list — data-accumulation principle. Post the §9.4
    # over-merge fix the matcher never auto-merges different-base-KM coins,
    # so divergent same-register KM only reaches here via a curator
    # merge_decision (one Hede type Krause split across e.g. KM 14/15/20) or
    # a genuine multi-citation (two sources cite different KM for the SAME
    # coin). Either way ALL the numbers belong on the one coin → list-form,
    # never drop. (Pre-fix this kept one value/register + dropped the rest to
    # `conflicts`, losing KM 14/20 on a curator-merged Hede-156 type.)
    sorted_members = sorted(members, key=lambda c: -_authority_score(c.get("id", "")))
    by_register: dict[str, list[str]] = {}
    bare_values: list[str] = []
    conflicts: list[tuple[str, str, str]] = []
    # Bare numbers are placed after the register-keyed ones: a bare number
    # whose Krause base another member gives in exactly ONE volume belongs to
    # that volume (NumisMaster {dk: 695.1} beside Bruun's bare «695.4» on an
    # Altona coin: Denmark KM 695, not an SH KM 695). Only when no member
    # names a volume for that base is it read in the entity's volume
    # (lib.km_registers) — the former rule for every bare number.
    deferred_bare: list[str] = []
    # Registers some member names explicitly ({sh: …}), as opposed to a bare
    # number read in the entity's volume. The entity's own volume collapses to
    # a bare KM only when no member names it — otherwise the page would label
    # an attested section «inferred» (curator 2026-11-24: 312 rows on the
    # Denmark / S-H pages showed «the citing source gives only the number»
    # while NumisMaster / NGC / Numista / ucoin named the section).
    named_regs: set[str] = set()

    def _add(bucket: list[str], val: str):
        if val and val not in bucket:
            bucket.append(val)

    for m in sorted_members:
        km = (m.get("catalog") or {}).get("km")
        if km is None:
            continue
        if isinstance(km, list):
            km_vals = km
        else:
            km_vals = [km]
        for kv in km_vals:
            if isinstance(kv, dict):
                for reg, val in kv.items():
                    # A register value may itself be a list (multi-KM in one
                    # register, e.g. {sh: ['651', '651.1']}). Iterate it —
                    # `str(val)` on the whole list would emit the str-repr
                    # «['651', '651.1']» (the form-#2 corruption). See
                    # docs/SOURCES.md §13.x / catalog_codes._flatten_str_repr_list.
                    for vv in (val if isinstance(val, list) else [val]):
                        _add(by_register.setdefault(reg.lower(), []), str(vv).strip())
                    named_regs.add(reg.lower())
                continue
            deferred_bare.append(str(kv).strip())

    def _base(v: str) -> str:
        return v.split(".", 1)[0].upper()

    for val_str in deferred_bare:
        regs = [r for r, vals in by_register.items()
                if any(_base(v) == _base(val_str) for v in vals)]
        if len(regs) == 1:
            _add(by_register[regs[0]], val_str)
            continue
        if regs and any(val_str in by_register[r] for r in regs):
            continue      # the number is already given, in each of its volumes
        register = _ENTITY_TO_KM_REGISTER.get(entity_id or "")
        if register:
            _add(by_register.setdefault(register, []), val_str)
        else:
            _add(bare_values, val_str)

    def _shape(vals: list[str]):
        """1 value → scalar (V1-compat); ≥2 → list-form (multi-KM)."""
        return vals[0] if len(vals) == 1 else list(vals)

    # Output shape — preserve maximal info:
    #   - cross-volume (≥2 registers) → dict-form, each value scalar-or-list
    #   - single register → bare scalar (1) or bare list (≥2)
    #   - only bare-without-register input → scalar (1) or list (≥2)
    if by_register:
        if len(by_register) == 1:
            (only_reg, only_vals), = by_register.items()
            # Collapse to bare ONLY when the register is the entity's own Krause
            # volume — a bare KM renders + scopes to the entity default. A
            # cross-register single KM (register != entity volume, e.g. a
            # Denmark-volume «479 (Denmark)» on a Norway coin) MUST keep the
            # dict-form, else the register is lost and the value mis-scopes to
            # the entity default (re-opening the §9.4 cross-volume clash).
            if (only_reg == _ENTITY_TO_KM_REGISTER.get(entity_id or "")
                    and only_reg not in named_regs):
                return _shape(only_vals), conflicts
            return {only_reg: _shape(only_vals)}, conflicts
        return {reg: _shape(vals) for reg, vals in by_register.items()}, conflicts
    if bare_values:
        return _shape(bare_values), conflicts
    return None, conflicts


def _deep_merge_catalog(members: list[dict], entity_id: str | None = None
                        ) -> tuple[dict, list]:
    """Catalog refs accumulated across members per CLAUDE.md
    «Data-accumulation principle». Special-cases KM via `_merge_km_field`
    (cross-volume preservation). For other refs that schema declares as
    `str | list[str]`, accumulates distinct values into list-form when
    members disagree — no silent data loss.

    Top-authority value comes FIRST in the list (preserves display
    preference); distinct lower-auth values append in authority order.

    Returns (merged_catalog, conflicts). `conflicts` only logs cases
    where two members disagreed on a STRICTLY single-value field (e.g.
    hede_volume — can't list-form).
    """
    sorted_members = sorted(members, key=lambda c: -_authority_score(c.get("id", "")))
    out: dict = {}
    all_conflicts: list[tuple[str, str, str]] = []

    # KM — special-case cross-volume merge
    km, km_conflicts = _merge_km_field(members, entity_id)
    if km is not None:
        out["km"] = km
    all_conflicts.extend(km_conflicts)

    # Fields that schema lets us accumulate to list-form
    # (per CatalogRefs `str | list[str]` declaration). Distinct values
    # across members are PRESERVED.
    _LIST_FORM_FIELDS = {
        "hede", "sieg", "schou", "fr", "dav",
        "galster", "galster_volume", "jensen_skjoldager",
        "schive", "skaare", "friedberg", "davenport",
        "mb", "bruun_collection_id", "bruun_lot", "numista", "lange",
        "nmd", "fp",
        # registers typed after the merger's list was written (2026-10-26:
        # the second Jesse number of the Lindahl kobbersterling was dropped)
        "jesse", "thomsen", "bergsoe", "hauberg", "aagaard", "welter",
        "fiala", "behrens", "gaedechens", "kreber",
        "sieg_denmark", "sieg_norway", "fr_denmark", "fr_norway",
    }
    # Fields that stay single-value (specimen-level or strict literal).
    # Conflict = log; top-auth wins for output.
    #
    # `hede_volume` is scalar-only in the schema (`str | None`) — it is
    # the per-ruler Hede volume code (c5h, f4h, …). A coin is catalogued
    # in ONE Hede volume; when two cross-source members disagree (e.g. a
    # 1699-transition coin that one source files under Christian V «c5h»
    # and another under Frederik IV «f4h» — same physical coin, divergent
    # reign-attribution), top-authority (foundation / curated) wins and
    # the divergence is logged as a conflict. It must NOT list-form —
    # that produced `hede_volume: ['c5h','f4h']` which violates the
    # schema (§dup-audit T-fix 2026-05-30). Unlike `galster_volume`
    # (`str | list[str]`, list-allowed), `hede_volume` is strictly scalar.
    _SINGLE_VALUE_FIELDS = {
        "sieg_hede1971", "schou_hede1971", "hede_volume",
    }
    # `others` is already list-form; just union.

    # Defensive filter — drop cf-form values (user policy 2026-05-18):
    # «cf. X» references point at a similar OTHER coin, not at this entry's
    # own catalogue index, so they don't belong in catalog columns. Skip at
    # ingest time so future seeds carrying cf don't leak through.
    def _is_cf(value: str) -> bool:
        v = value.strip()
        if _SCALAR_CF_RE.match(v):
            return True
        if _OTHERS_CF_RE.match(v):
            return True
        return False

    # Collect distinct values per field across members
    per_field_values: dict[str, list[str]] = defaultdict(list)
    for m in sorted_members:
        cat = m.get("catalog") or {}
        for k, v in cat.items():
            if k == "km" or v is None:
                continue
            # Normalise to list of string values for comparison + accumulation
            if isinstance(v, list):
                value_list = [str(x).strip() for x in v if x is not None and str(x).strip()]
            else:
                value_list = [str(v).strip()] if str(v).strip() else []
            for val in value_list:
                if _is_cf(val):
                    continue
                if val not in per_field_values[k]:
                    per_field_values[k].append(val)

    # Emit per-field output
    for k, values in per_field_values.items():
        if not values:
            continue
        if k in _LIST_FORM_FIELDS:
            # str when single value (V1-compatible compact form);
            # list[str] when ≥2 distinct (data accumulation).
            out[k] = values[0] if len(values) == 1 else values
        elif k == "others":
            # `others: list[str]` — always list, union deduped
            out[k] = values
        elif k in _SINGLE_VALUE_FIELDS:
            # Single-value forced (schema constraint). Top-auth wins.
            out[k] = values[0]
            if len(values) > 1:
                for extra in values[1:]:
                    all_conflicts.append((f"catalog.{k}", values[0], extra))
        else:
            # Unknown field — defensive: keep first non-None
            out[k] = values[0]
            if len(values) > 1:
                for extra in values[1:]:
                    all_conflicts.append((f"catalog.{k}", values[0], extra))

    # Catalog-key synonym canonicalisation on OUTPUT (the same canonical
    # map used for matcher input in `_catalog_refs`). When per-source data
    # populates both forms (Bruun emits `friedberg`, Numista emits `fr`),
    # the merged output catalog ends up with both keys redundantly — the
    # rendered table shows «Fr#» from `fr` and «Friedberg#» from
    # `friedberg` as two separate columns even though they cite the same
    # catalogue. Fold synonyms to canonical at write time so the YAML
    # carries a single canonical key per catalogue.
    OUTPUT_CATALOG_KEY_SYNONYMS = {"friedberg": "fr", "davenport": "dav"}
    for syn, canonical in OUTPUT_CATALOG_KEY_SYNONYMS.items():
        if syn not in out:
            continue
        syn_val = out.pop(syn)
        canon_val = out.get(canonical)
        if canon_val is None:
            out[canonical] = syn_val
            continue
        # Both populated — union deduped, preserve list-form when ≥2 distinct
        merged_set = set()
        for v in (canon_val if isinstance(canon_val, list) else [canon_val]):
            if v is not None:
                merged_set.add(str(v).strip())
        for v in (syn_val if isinstance(syn_val, list) else [syn_val]):
            if v is not None:
                merged_set.add(str(v).strip())
        merged_list = sorted(merged_set)
        out[canonical] = merged_list[0] if len(merged_list) == 1 else merged_list

    # A number a source names as being in the other country volume
    # (`sieg_denmark` … `fr_norway`) is not also a number of the class's own
    # volume because another member cites it bare: the named volume wins over
    # the volume a bare number is read in. The Norwegian 3 Krone 1699: Bruun
    # «Sieg-21 (Denmark); Sieg-13 (Norway)», the Hede page bare «Sieg 21» →
    # sieg 13, sieg_denmark 21 (curator 2026-11-17).
    for _base in ("sieg", "fr"):
        _named: set[str] = set()
        for _vol in ("denmark", "norway"):
            _nv = out.get(f"{_base}_{_vol}")
            for x in (_nv if isinstance(_nv, list) else [_nv] if _nv is not None else []):
                _named.add(str(x).strip())
        _bare = out.get(_base)
        if not _named or _bare is None:
            continue
        _kept = [x for x in (_bare if isinstance(_bare, list) else [_bare])
                 if str(x).strip() not in _named]
        if not _kept:
            del out[_base]
        else:
            out[_base] = _kept[0] if len(_kept) == 1 else _kept

    return out, all_conflicts


def _take_first_non_none(members: list[dict], field: str):
    """Return the first non-None / non-empty value across members
    (already sorted top-authority first). Gap-fills from lower-authority
    sources when top-authority lacks the field — no data loss when
    upper has None and lower has a real value."""
    for m in members:
        v = m.get(field)
        if v is None:
            continue
        if isinstance(v, str) and not v.strip():
            continue
        return v
    return None


def _union_year_ranges(members: list[dict]) -> list[list[int]] | None:
    """Cross-source year-range merge with span-comparison displacement.

    Each member contributes `year_ranges` (list of `[lo, hi]` pairs) or
    falls back to `year_first` / `year_last`. A member's year_ranges
    is CLASSIFIED in one of two flavours:

      LOOSE     single non-singleton range `[[lo, hi]]` with lo < hi.
                Typical: Numista / ucoin's «1640-1646» date-range field
                published without per-year breakdown.
      DISCRETE  anything else — multiple entries, single singleton, or
                multiple singletons. A multi-year range INSIDE a
                multi-entry list (e.g. `[1618, 1619]` alongside other
                entries) is exploded into its full year set and counts
                as discrete attestation.

    Cross-source merge (user direction, 2026-05-23 + 2026-05-26 refinement):

      1. discrete_years = union of attested years from every DISCRETE
         member (each range `[lo, hi]` in such a member is exploded
         into years lo..hi inclusive).
      2. loose_ranges = (lo, hi) tuples from every LOOSE member.
      3. Span comparison: when discrete_years is non-empty, compute
         discrete_min = min(discrete_years), discrete_max = max(...).
         For each loose range (lo, hi):
            • If discrete_min ≤ lo AND discrete_max ≥ hi → discrete
              attestations span same-or-wider than the loose window
              → DROP the loose range. Discrete wins.
            • Otherwise (discrete narrower than loose) → KEEP loose.
              Final compression will absorb the discrete singletons
              into the loose envelope.
      4. Result = (discrete years as `[y, y]`) + surviving loose ranges,
         sorted and compressed (adjacent / overlapping ranges merge).

    Returns None when no member contributes any year info.

    Rationale: when discrete sources collectively span the SAME window
    a loose source describes, the loose source is by definition a
    less-precise version of the same claim and is supplanted by the
    granular form. When discrete sources span a NARROWER window than
    the loose source, the loose source carries information about years
    the discrete attestations don't reach (often a reign-window or a
    date-range field), so the loose envelope is retained.
    """
    def _collect(subset: list[dict]) -> tuple[set[int], list[tuple[int, int]]]:
        """Classify a member subset into discrete years + loose ranges."""
        discrete: set[int] = set()
        loose: list[tuple[int, int]] = []
        for m in subset:
            yr = m.get("year_ranges")
            source_pairs: list[tuple[int, int]] = []
            if isinstance(yr, list) and yr:
                for r in yr:
                    if isinstance(r, (list, tuple)) and len(r) == 2:
                        try:
                            a, b = int(r[0]), int(r[1])
                        except (TypeError, ValueError):
                            continue
                        if a > b:
                            a, b = b, a
                        source_pairs.append((a, b))
            else:
                yf, yl = m.get("year_first"), m.get("year_last")
                if isinstance(yf, int):
                    a = yf
                    b = int(yl) if isinstance(yl, int) else yf
                    if a > b:
                        a, b = b, a
                    source_pairs = [(a, b)]

            if not source_pairs:
                continue

            # Classify: LOOSE if a single non-singleton range AND nothing else;
            # DISCRETE otherwise (multi-entry list, single singleton, or multiple
            # singletons).
            is_loose = (
                len(source_pairs) == 1
                and source_pairs[0][0] < source_pairs[0][1]
            )
            if is_loose:
                loose.append(source_pairs[0])
            else:
                # Explode every range into its year set (singleton ranges
                # contribute just one year; multi-year ranges inside a
                # multi-entry list contribute every year between lo and hi).
                for lo, hi in source_pairs:
                    for y in range(lo, hi + 1):
                        discrete.add(y)
        return discrete, loose

    # Primary pass: NON-muted members only. A curator `year_demote`
    # (merge_decisions::year_demote) stamps `_year_demoted` on reign-window
    # placeholder members (a catalogue/museum record carrying the ruler's whole
    # reign rather than the coin's strike years) so their loose span never
    # widens the union. Last-resort fallback: muted members are consulted ONLY
    # when no non-muted member contributes any year — their years are demoted,
    # never deleted (§CU curator-mute; see docs/TODO.md).
    # Within them, a museum's own dating span (KMM, IKMK) and a bare terminus
    # post quem («efter ca. 1405») yield to any other source that dates the
    # coin (curator 2026-10-31, Galster 9: «датування від kmm/ikmk варто
    # сприймати одразу з низьким пріоритетом якщо є інші джерела … роки
    # galster мають перекривати»); they still count when nothing else does.
    def _low_priority(m):
        # A museum's dating SPAN, not a year it records: a KMM specimen dated
        # 1782 is the year on the coin and keeps counting.
        if _source_label_from_id(m.get("id")) in ("kmk", "ikmk"):
            yr = m.get("year_ranges")
            if isinstance(yr, list) and len(yr) == 1 and isinstance(yr[0], (list, tuple)):
                return yr[0][0] != yr[0][1]
            yf, yl = m.get("year_first"), m.get("year_last")
            return isinstance(yf, int) and isinstance(yl, int) and yf != yl
        ys = (m.get("uncertainty") or {}).get("year") or []
        return bool(ys) and all(e.get("how") == "after" for e in ys)
    _live = [m for m in members if not m.get("_year_demoted")]
    discrete_years, loose_ranges = _collect(
        [m for m in _live if not _low_priority(m)])
    if not discrete_years and not loose_ranges:
        discrete_years, loose_ranges = _collect(_live)
    if not discrete_years and not loose_ranges:
        # A year a curator marked (`year_mark`) is shown as an alternative,
        # never as the class's year — even here, when every member is muted
        # (Galster 140: the Christian I reign span vs KMM's 1520 after Schou,
        # curator 2026-10-26). It counts only if no unmarked year is left.
        muted = [m for m in members if m.get("_year_demoted")]
        discrete_years, loose_ranges = _collect(
            [m for m in muted if not m.get("year_mark")] or muted)

    if not discrete_years and not loose_ranges:
        return None

    # Step 3: drop loose ranges fully covered by the discrete span.
    surviving_loose: list[tuple[int, int]] = []
    if discrete_years:
        d_min = min(discrete_years)
        d_max = max(discrete_years)
        for lo, hi in loose_ranges:
            if d_min <= lo and d_max >= hi:
                continue  # discrete spans wider-or-equal → drop loose
            surviving_loose.append((lo, hi))
    else:
        surviving_loose = list(loose_ranges)

    # Step 4: assemble discrete singletons + surviving loose ranges,
    # then compress (sort + merge adjacent or overlapping).
    all_ranges: list[tuple[int, int]] = sorted(
        [(y, y) for y in discrete_years] + surviving_loose
    )
    merged: list[list[int]] = []
    for lo, hi in all_ranges:
        if merged and lo <= merged[-1][1] + 1:
            merged[-1][1] = max(merged[-1][1], hi)
        else:
            merged.append([lo, hi])
    return merged


def _format_year_label(year_ranges) -> str | None:
    """Render year_ranges as a compact `year_label` display string.

    Singletons render as bare year strings; multi-year ranges render
    with a hyphen; entries are joined with «, ». Returns None when
    the input is None or empty.

    Examples:
      [[1640, 1640]]                              → "1640"
      [[1640, 1646]]                              → "1640-1646"
      [[1640, 1640], [1642, 1642], [1646, 1646]]  → "1640, 1642, 1646"
      [[1611, 1611], [1613, 1614], [1618, 1620]]  → "1611, 1613-1614, 1618-1620"

    Always render from the cross-source MERGED year_ranges (after
    `_union_year_ranges` applied) rather than from any single source's
    published year_label — discrete attestations win over loose ranges
    when they span same-or-wider per the merge rule, and the label
    must reflect the merged truth, not the loose source's original
    «1640-1646» form.
    """
    if not year_ranges:
        return None
    parts: list[str] = []
    for pair in year_ranges:
        if not (isinstance(pair, (list, tuple)) and len(pair) == 2):
            continue
        lo, hi = pair[0], pair[1]
        if lo == hi:
            parts.append(str(lo))
        else:
            parts.append(f"{lo}-{hi}")
    if not parts:
        return None
    return ", ".join(parts)


# Sources whose builders never flag an undated coin: their year carries no
# `year_verified` even when it is an attribution span («Hans 1505-1510» on
# Numista), so a span from them is not an attestation (it still is when it
# stands alone — then nothing contradicts it).
_YEAR_UNFLAGGED_SOURCES = frozenset({"numista", "ucoin", "kmk", "ikmk"})


def _year_reading(m: dict) -> dict:
    return {"seed": m.get("id"), "source": _source_label_from_id(m.get("id")),
            "years": m.get("year_label") or _format_year_label(
                m.get("year_ranges") or [[m.get("year_first"),
                                          m.get("year_last") or m.get("year_first")]])}


def _unc_add_year(m: dict, how: str, src: str) -> None:
    """Stamp a not-counted year onto the member (in memory) so the union
    in build_unified carries it with the member's seed id."""
    from lib import uncertainty as _u
    ys = (m.get("uncertainty") or {}).get("year") or []
    if any(e.get("how") == how for e in ys):
        return
    e = _u.make(how, src, value=_year_reading(m)["years"])
    m.setdefault("uncertainty", {}).setdefault("year", []).append(e)


def _year_attestation(members: list[dict]) -> tuple[bool | None, dict | None]:
    """(year_verified, year_conflict) of a class.

    A member attests the year when it gives one, it is not held out of the
    year union (a reign span, a curator `year_demote`, a `year_mark`) and its
    `year_verified` is not False — the key absent means attested (schema
    default; builders flag only the unverified case). Not counted as an
    attestation: a single span from a source in `_YEAR_UNFLAGGED_SOURCES`,
    and a KMM year whenever another member is uncertain (KMM writes
    approximate museum datings as plain years; curator 2026-10-29).

    Only a class with a False member is decided here; otherwise the plain
    OR-merge stands. Before 2026-10-29 the OR-merge counted an absent key as
    «no information», so one undated member, or one without any year (NGC),
    put «(?)» on a year four other sources print (Christian V 1671, Hede
    «u. år» against Numista, ucoin, NGC and NumisMaster).

    A source that prints the year uncertainly (`year_verified: False`, not a
    reign placeholder) next to a source that prints it plainly is a conflict:
    the year stays unverified and the class records both sides in
    `year_conflict`, for review (curator 2026-10-29: the confident source is
    not necessarily right)."""
    if not any(m.get("year_verified") is False for m in members):
        return _or_merge_verified(members, "year_verified"), None

    def _has_year(m):
        return isinstance(m.get("year_first"), int) or bool(m.get("year_ranges"))

    def _span(m):
        yr = m.get("year_ranges")
        if isinstance(yr, list) and yr:
            return yr
        return [[m.get("year_first"), m.get("year_last") or m.get("year_first")]]

    def _inferred_only(m):
        # Coin.uncertainty says the member's year is the pipeline's own
        # inference (reign, a year read from text, …), not the source's
        # reservation: a placeholder, like a reign span.
        ys = (m.get("uncertainty") or {}).get("year") or []
        return bool(ys) and all(e.get("kind") == "inferred" for e in ys)

    dated = [m for m in members if _has_year(m)]
    held = [m for m in dated if m.get("_year_demoted") or m.get("year_mark")
            or (m.get("year_verified") is False and _inferred_only(m))]
    live = [m for m in dated if m not in held]
    hedged = [m for m in live if m.get("year_verified") is False]
    plain = [m for m in live if m.get("year_verified", True) is not False
             and not (_source_label_from_id(m.get("id")) in _YEAR_UNFLAGGED_SOURCES
                      and len(_span(m)) == 1 and _span(m)[0][0] != _span(m)[0][1])]
    uncertain_other = bool(hedged) or any(m.get("year_verified") is False
                                          or m.get("_year_demoted") for m in held)
    attesting = [m for m in plain
                 if not (_source_label_from_id(m.get("id")) == "kmk" and uncertain_other)]
    # Years a member gives that are not counted as attestation stay visible
    # as Coin.uncertainty (curator 2026-10-29: a Numista «1505-1510» shown
    # under a Galster reign placeholder is the source's year, not ours).
    _not_counted = [m for m in live if m.get("year_verified", True) is not False
                    and m not in attesting]
    for m in _not_counted:
        src = _source_label_from_id(m.get("id"))
        _unc_add_year(m, "museum" if src == "kmk" else "span", src)
    conflict = None
    if plain and hedged:
        conflict = {"confident": [_year_reading(m) for m in plain],
                    "uncertain": [_year_reading(m) for m in hedged]}
    return bool(attesting) and not hedged, conflict


def _or_merge_verified(members: list[dict], field: str) -> bool | None:
    """OR-merge for verification flags: if ANY source attests (True),
    the unified entry is `True`. False otherwise (no source confirmed)."""
    seen_any_attestation = False
    seen_any_value = False
    for m in members:
        if field in m:
            seen_any_value = True
            if bool(m[field]):
                seen_any_attestation = True
                break
    if not seen_any_value:
        return None
    return seen_any_attestation


def _canonical_nominal_out(out: dict, members: list[dict],
                           entity_id: str | None) -> None:
    """Write a gold gulden's nominal on the unified entry as «Goldgulden»
    (`lib.nominal_synonyms.canonical_nominal_display`, curator 2026-10-24).
    The seed keeps its source's spelling. A member holding `nominal`
    freezes it. The class is gold when every member that gives a metal
    says gold (`out["metal"]` is set further down)."""
    from lib.nominal_synonyms import (canonical_nominal_display, danish_display_nominal,
                                      split_nominal)
    from lib.ruler_reigns import DISPLAY_NAME_ENTITIES
    raw = out.get("nominal")
    if not isinstance(raw, str):
        return
    # A member that gives this nominal with its own doubt (Galster 79: the
    # denomination pages disagree, 2026-11-02) passes the «(?)» on.
    if any(m.get("nominal") == raw and m.get("nominal_verified") is False
           for m in members):
        out["nominal_verified"] = False
    for m in members:
        h = m.get("_curation_holds")
        if "nominal" in (h.keys() if isinstance(h, dict) else (h or [])):
            return
    # Danish-crown entities: a penning equivalent leaves the nominal for the
    # note, a plain «1 Hvid?» becomes «1 Hvid» with «(?)» (curator 2026-10-26).
    # TOWN_ENTITIES: the town coinages on the Denmark page take the same
    # Danish names (curator 2026-11-02); they name no king, so they stay out
    # of DISPLAY_NAME_ENTITIES.
    from lib.ruler_reigns import TOWN_ENTITIES
    if entity_id in DISPLAY_NAME_ENTITIES or entity_id in TOWN_ENTITIES:
        raw, equiv, doubt = split_nominal(danish_display_nominal(raw, entity_id))
        out["nominal"] = raw
        if equiv:
            out["nominal_equiv"] = equiv
        if doubt:
            out["nominal_verified"] = False
    if {m.get("metal") for m in members if m.get("metal")} != {"gold"}:
        return
    out["nominal"] = canonical_nominal_display(raw, "gold", entity_id)


def _canonical_ruler_out(out: dict, members: list[dict],
                         entity_id: str | None) -> None:
    """Write a Danish king's name on the unified entry in its canonical
    display form (`lib.ruler_reigns.canonical_ruler_display`, «Christian IV»).

    Here and not in the seed writer (curator 2026-10-23): a seed keeps the
    spelling its source printed, and only the merger knows the coin's entity
    for certain — it works on one entity's file. The writer normalised BEFORE
    entity routing, so four Bruun Christian II lots got the form as
    danish_realm coins and kept it after moving to christian_ii_*. A member
    holding `ruler` freezes the spelling; a trailing «?» (the source's own
    doubt) sets `ruler_verified: false` unless a member holds that flag."""
    from lib.ruler_reigns import TOWN_ENTITIES, canonical_ruler_display
    if entity_id in TOWN_ENTITIES:
        # A town coinage names no king (curator 2026-11-03): a source that
        # files it under a reign (Galster 1 under Margrethe I) keeps that in
        # the seed, the class shows none.
        out.pop("ruler", None)
        out.pop("ruler_verified", None)
        return
    raw = out.get("ruler")
    if not isinstance(raw, str):
        return

    def _held(m, f):
        h = m.get("_curation_holds")
        return f in (h.keys() if isinstance(h, dict) else (h or []))
    if any(_held(m, "ruler") for m in members):
        return
    new, doubt = canonical_ruler_display(raw, entity_id)
    out["ruler"] = new
    if not doubt:
        return
    # The source doubts the king («Christian 1?»). The coin's own years settle
    # it when they are a real date and fall in ONE king's reign (curator
    # 2026-10-24: «за роками вивести правителя»). Not a real date: a demoted
    # or unverified year, or a span that is just a reign window (an undated
    # coin whose years were borrowed from that very guess).
    by_years = (_ruler_from_years(out, raw, entity_id)
                if any(m.get("year_verified", True) is not False for m in members)
                else None)
    if by_years:
        out["ruler"] = by_years
        return
    if not any(_held(m, "ruler_verified") for m in members):
        out["ruler_verified"] = False


def _ruler_from_years(out: dict, raw: str, entity_id: str | None) -> str | None:
    """The one Danish king whose reign covers every year of `out`, in display
    form; None when the years are no real date or two kings share them."""
    from lib.ruler_reigns import (RULER_REIGNS, _KING_DISPLAY_RE,
                                  canonical_ruler_display, is_reign_span)
    if out.get("_year_demoted") or out.get("year_verified") is False:
        return None
    yf, yl = out.get("year_first"), out.get("year_last")
    if not isinstance(yf, int) or not isinstance(yl, int):
        return None
    if is_reign_span(raw.rstrip(" ?"), entity_id, yf, yl):
        return None
    kings = [k for k, (a, b) in RULER_REIGNS.items()
             if _KING_DISPLAY_RE.match(k) and a <= yf and yl <= b]
    if len(kings) != 1:
        return None
    name, _ = canonical_ruler_display(kings[0], entity_id)
    return name


def build_unified(members: list[dict], unified_id: str,
                  entity_id: str | None = None
                  ) -> tuple[dict, list]:
    """Construct one unified entry from N member seed entries.

    Returns (unified_coin_dict, conflicts).
    `conflicts` lists scalar / catalog conflicts where members disagreed
    on a non-list field's value (top-auth wins for the output value but
    caller can log for visibility).

    Data-preservation rules per user direction («жодні дані не повинні
    бути перетерті, лише змерджені»):

      - Multi-source measurements (weight_rough_g, fineness, diameter_mm)
        → multi-source list with every reading preserved (`_collect_field_list`).
      - Sources → union, deduped by (url, ref, type).
      - Mint → union (list-form if multi-mint across members).
      - Catalog refs → max representation via `_deep_merge_catalog` —
        cross-volume KM preserved as dict-form, other refs gap-filled
        top-authority first.
      - Scalar text fields (nominal, ruler, year_label, year_first,
        year_last, year_ranges, mintmaster, fraction, kind, note,
        verification_note, inscription_obv, inscription_rev, metal):
        → `_take_first_non_none` walks members top-authority first;
        lower-authority's value fills gap when top-authority has None.
        On real conflict (both have non-None DIFFERENT values), top-auth
        wins; conflict logged.
      - Verification flags (metal_verified, fineness_verified,
        weight_rough_verified, diameter_mm_verified, mint_verified):
        → `_or_merge_verified` — any source attests → True. (A source's
        confirmation is never lost when its peer says False.)
    """
    sorted_members = sorted(members, key=lambda c: -_authority_score(c.get("id", "")))
    composed_of = sorted(set(m["id"] for m in members if m.get("id")))
    conflicts: list[tuple[str, str, str]] = []

    out: dict = {"id": unified_id}

    # Required schema fields (must have a value)
    out["fuss"] = _take_first_non_none(sorted_members, "fuss") or "seed_unsorted"
    out["phase"] = _take_first_non_none(sorted_members, "phase") or "unified"
    out["kind"] = _take_first_non_none(sorted_members, "kind") or "kurant"
    # `nominal` is schema-required. Some Galster pre-1541 seed entries
    # come with empty-string nominal (parser couldn't extract) — gap-fill
    # to '(?)' placeholder so schema validates; curator inspects pending
    # list and fills in real nominal via classification_decisions or by
    # fixing the parser.
    out["nominal"] = _take_first_non_none(sorted_members, "nominal") or "(?)"
    # `year_label` similar — synthesise from year_first/_last below if absent.

    # year_ranges + year_first/_last — UNION across members per
    # data-accumulation principle. The widest combined range envelope
    # drives year_first/_last; year_ranges keeps the de-overlapped
    # detail so per-year specimen markers in the timeline reflect every
    # source's recorded minting year.
    union_yr = _union_year_ranges(members)
    # Every dated member gives only its ruler's reign (step 1c) and they name the
    # same reign → the class shows the reign as the central table has it
    # (curator 2026-10-20, Hans: KMM's «1481-1513» / «1482-1513» and Bruun's
    # «1481-1512» are one reign, 1483-1513). The members keep their own years.
    # Members that give no year at all do not count against it.
    _dated = [m for m in members
              if m.get("year_first") is not None or m.get("year_ranges")]
    _rws = [m.get("_year_reign_window") for m in _dated]
    if (union_yr is not None and _rws and all(_rws)
            and len({tuple(w) for w in _rws}) == 1):
        union_yr = [[_rws[0][0], _rws[0][1]]]
    if union_yr is not None:
        if len(union_yr) == 1 and union_yr[0][0] == union_yr[0][1]:
            # Single-year — drop year_ranges (V1-compat: omit when trivial)
            out["year_first"] = union_yr[0][0]
            out["year_last"] = union_yr[0][1]
        else:
            out["year_first"] = min(r[0] for r in union_yr)
            out["year_last"] = max(r[1] for r in union_yr)
            out["year_ranges"] = union_yr
    # year_label — ALWAYS synthesise from the merged year_ranges, never
    # take from a source verbatim. When discrete attestations from one
    # source supersede a loose date-range from another (per
    # `_union_year_ranges` rules), the display label has to reflect the
    # merged truth «1611, 1613-1614, 1618-1620», not the loose
    # source's original «1611-1619» label.
    if union_yr is not None:
        out["year_label"] = _format_year_label(union_yr)

    # Propagate the year-demote flag when the WHOLE cluster is muted (a
    # reign-window source that is the sole member of its own unified entry,
    # e.g. dk-numista-355730 → unified-dk-numista-355730). The absorb-level
    # union then demotes this seed_unified entry too, so it can't widen the
    # final's year. `_`-prefixed → stripped before Coin validation, not
    # rendered. Mixed clusters are NOT flagged: their non-muted members already
    # carry the true years (§CU curator-mute).
    if members and all(m.get("_year_demoted") for m in members):
        out["_year_demoted"] = True

    # Other scalar text fields — gap-fill across members (log conflicts).
    # `ruler` uses _normalise_ruler equivalence to suppress pure-punctuation
    # variants («Frederik IV.» vs «Frederik IV») from the conflict log:
    # those are NOT real disagreements about who the ruler was, just
    # different spelling conventions across sources. The merger preserves
    # the top-authority spelling verbatim in `out[field]` — only the
    # conflict log is normalised.
    for field in ("fraction", "nominal", "ruler", "mintmaster",
                  "inscription_obv", "inscription_rev"):
        v = _take_first_non_none(sorted_members, field)
        if v is not None:
            out[field] = v
            # Log conflicts when ≥2 distinct values exist across members
            def _conflict_key(val):
                s = val if isinstance(val, str) else str(val)
                if field == "ruler":
                    return _normalise_ruler(s)
                return s
            seen: list[str] = [v if isinstance(v, str) else str(v)]
            seen_keys: set[str] = {_conflict_key(seen[0])}
            for m in sorted_members[1:]:
                mv = m.get(field)
                if mv is None:
                    continue
                mv_repr = mv if isinstance(mv, str) else str(mv)
                mv_key = _conflict_key(mv_repr)
                if mv_key not in seen_keys:
                    seen.append(mv_repr)
                    seen_keys.add(mv_key)
                    conflicts.append((field, seen[0], mv_repr))

    _canonical_ruler_out(out, members, entity_id)
    # A member's lybsk / norsk / dansk on the same name is kept (curator
    # 2026-11-11; `_adds_reckoning`) — after the scalar loop above, which
    # re-takes the top-authority nominal.
    _rk = _reckoning_nominal(out.get("nominal"), sorted_members)
    if _rk and not any("nominal" in (m.get("_curation_holds") or {}) for m in members):
        out["nominal"] = _rk
    out["nominal"] = _danske_form(out.get("nominal"))
    _canonical_nominal_out(out, members, entity_id)

    # Multi-mint union
    mint = _collect_mints(members)
    if mint is not None:
        out["mint"] = mint

    # Catalog deep-merge (entity-aware KM)
    cat, cat_conflicts = _deep_merge_catalog(members, entity_id)
    if cat:
        # §9.4 index hygiene on the assembled unified catalog: fold any
        # `others: <code># N` overflow into its typed list-field (case-
        # insensitive code) + case-insensitive value de-dup. Keeps the
        # seed_unified layer clean so the matcher AND the absorb both see
        # normalised indices (a residual «schou# 185» in `others` would
        # otherwise be invisible to the matcher and survive to the final).
        _fold_catalog_indices(cat)
        out["catalog"] = cat
    conflicts.extend(cat_conflicts)

    # Metal — verified-wins (CLAUDE.md §4 / consequence #2).
    metal = _collect_metal(members)
    if metal:
        out["metal"] = metal

    # Verification flags — OR-merge (any source attests counts)
    for field in ("metal_verified", "fineness_verified", "weight_rough_verified",
                  "diameter_mm_verified", "mint_verified", "verified"):
        v = _or_merge_verified(sorted_members, field)
        if v is not None:
            out[field] = v
    # year_verified: written explicitly, True included, so absorb's OR-merge
    # sees the attestation over a final's stored False.
    yv, year_conflict = _year_attestation(sorted_members)
    if yv is not None:
        out["year_verified"] = yv
    if year_conflict:
        out["year_conflict"] = year_conflict
    # ruler_verified on a SEED is mostly a matching signal (ucoin flips it when
    # its ruler name falls outside a reign window — often a name collision, e.g.
    # Hesse-Kassel «Frederick I»), not a display flag. It reaches the unified
    # entry (and so the page's (?)) only when a curator froze it on a member via
    # `_curation_holds: {ruler_verified: …}` and no member attests the ruler
    # (absent key = schema default True = attested). 2026-10-15, KMM «Hans?».
    def _rv_held(m):
        h = m.get("_curation_holds")
        return "ruler_verified" in (h.keys() if isinstance(h, dict) else (h or []))
    if (members and any(_rv_held(m) for m in members)
            and not any(bool(m.get("ruler_verified", True)) for m in members)):
        out["ruler_verified"] = False

    # Multi-source measurement lists (every reading preserved)
    fine = _collect_field_list(members, "fineness")
    if fine:
        out["fineness"] = fine
    weights = _collect_field_list(members, "weight_rough_g")
    if weights:
        out["weight_rough_g"] = weights
    # Catalogue type ranges — union, never a reading (lib/weight_range).
    wranges = collect_weight_ranges(members)
    if wranges:
        out["weight_range_g"] = wranges
    # Silver in traces, no figure (FinenessTrace) — union, never a reading.
    ftrace = collect_fineness_traces(members)
    if ftrace:
        out["fineness_trace"] = ftrace
    diameters = _collect_field_list(members, "diameter_mm")
    if diameters:
        out["diameter_mm"] = diameters
    year_alts = _collect_year_alts(members)
    if year_alts:
        out["year_alts"] = year_alts
    # Coin.uncertainty: every member's entries, each with its seed id.
    from lib import uncertainty as _unc
    uncertainty = _unc.union(members) or {}
    # A member whose fineness the curator froze as the standard's value.
    for m in members:
        e = _unc.held_standard_fineness(m, m.get("_curation_holds"))
        if e and not any(x.get("how") == "standard" and x.get("seed") == m.get("id")
                         for x in uncertainty.get("fineness") or []):
            uncertainty.setdefault("fineness", []).append({**e, "seed": m.get("id")})
    if uncertainty:
        out["uncertainty"] = uncertainty
    ruler_alts = _collect_ruler_alts(members)
    if ruler_alts:
        out["ruler_alts"] = ruler_alts
    mint_alts = _collect_mint_alts(members)
    if mint_alts:
        out["mint_alts"] = mint_alts
    nominal_alts = _collect_nominal_alts(members)
    if nominal_alts:
        out["nominal_alts"] = nominal_alts
    metal_alts = _collect_metal_alts(members)
    if metal_alts:
        out["metal_alts"] = metal_alts
    _apply_catalog_marks_to_class(members, out)

    # Sources union
    sources = _collect_sources(members)
    if sources:
        out["sources"] = sources

    # Notes — gap-fill (next non-None from lower authority if primary lacks)
    note = _take_first_non_none(sorted_members, "note")
    if note is not None:
        out["note"] = note
    vnote = _take_first_non_none(sorted_members, "verification_note")
    if vnote is not None:
        out["verification_note"] = vnote

    # issuing_entity — gap-fill (regroup classifier already set on every member)
    ie = _take_first_non_none(sorted_members, "issuing_entity")
    if ie is not None:
        out["issuing_entity"] = ie

    # Hede-attested Müntzfuß ratio (per-page «Marken fin udbragt til N
    # speciedaler/rd.kr/...» quote). Only ONE source publishes this —
    # the Hede 1971 catalogue via danskmoent.dk pages — so authority-
    # ordering doesn't apply; take whichever member carries it. Pass-
    # through the dict verbatim.
    yld = _take_first_non_none(sorted_members, "hede_muentzfuss_yield")
    if yld is not None:
        out["hede_muentzfuss_yield"] = yld

    # Audit trail
    out["composed_of"] = composed_of

    # Propagate `_entity_routing_hint` from members — last-writer-wins
    # is acceptable since hints are metadata-class. Primary member's
    # hint preferred when present, falling back to others.
    for m in sorted_members:
        if isinstance(m, dict) and m.get("_entity_routing_hint"):
            out["_entity_routing_hint"] = m["_entity_routing_hint"]
            break

    # §CN: aggregate per-member source-index errata into an `_errata_applied`
    # audit trail on the unified entry, so the composed record shows which
    # member-source had which index corrected (and to what). Underscore-keyed
    # → stripped before render, kept in the YAML for audit.
    errata_trail = []
    for m in sorted_members:
        if not isinstance(m, dict):
            continue
        for rec in (m.get("_errata_applied") or m.get("_source_errata") or []):
            if isinstance(rec, dict) and rec.get("field"):
                entry = {"source": m.get("id"), "field": rec["field"],
                         "printed": rec.get("printed"), "correct": rec.get("correct")}
                if entry not in errata_trail:
                    errata_trail.append(entry)
    if errata_trail:
        out["_errata_applied"] = errata_trail

    return out, conflicts


def _xentity_issuing_entity(by_mint, entity_id: str):
    """issuing_entity for a class holding a curator-pulled cross-entity member.

    `by_mint` is `classify_mint_to_entity(mint)` — str, list[str] or None.

      * no resolvable mint  → the pull target (never drop to _unclassified)
      * mint entity covers the pull target → the mint value verbatim, so a
        joint-mint coin keeps its full list form
      * mint entity EXCLUDES the pull target → union of both. The two signals
        disagree only for occupation coinage (struck in one jurisdiction's
        mint town, issued in another's name), which is a dual home, not a
        relocation; letting the mint win would contradict the curator's pull
        and break the I1 home-file invariant.
    """
    if not by_mint:
        return entity_id
    homes = by_mint if isinstance(by_mint, list) else [by_mint]
    if entity_id in homes:
        return by_mint
    return sorted({entity_id, *homes})


def _unified_id_for_class(members: list[dict]) -> str:
    """Pick the unified id per §5.2 authority rule: top-authority member's id
    with `unified-` prefix."""
    sorted_members = sorted(members, key=lambda c: -_authority_score(c.get("id", "")))
    primary = sorted_members[0]
    return f"unified-{primary['id']}"


# ---------------------------------------------------------------------------
# Decision file I/O
# ---------------------------------------------------------------------------


class DecisionsIntegrityError(ValueError):
    """A merge_decisions/<entity>.yml (or _cross_entity.yml) is structurally
    malformed — duplicate mapping key, or an entry missing its `members`.
    Raised LOUDLY at merger load-time so a hand-edit that silently corrupts
    the file (e.g. a clobbered `- members:` block leaving a duplicate `reason:`
    key, caught 2026-06-26) can never again be ignored: PyYAML's default
    loader keeps the LAST duplicate value, which silently drops the real
    decision (a force-merge then never fires, with no warning)."""


class _StrictDecisionsLoader(yaml.SafeLoader):
    """SafeLoader that RAISES on a duplicate mapping key instead of silently
    keeping the last value. Used only for the small curator-edited decisions
    files — never for the large machine-generated seed/seed_unified files."""


def _no_dup_mapping(loader, node, deep=False):
    mapping = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in mapping:
            raise DecisionsIntegrityError(
                f"duplicate key {key!r} at line {key_node.start_mark.line + 1} "
                f"— a clobbered/merged entry?")
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


_StrictDecisionsLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _no_dup_mapping)


def validate_decisions_doc(doc: dict, path) -> list[str]:
    """Structural integrity check for a decisions document. Returns a list of
    human-readable problems (empty = OK). Every `merges` / `no_merges` entry
    MUST carry `members` = a list of >= 2 non-empty string ids; every
    `year_demote` entry MUST carry `member_id` or `members`. This catches the
    «members block clobbered» corruption that a duplicate-key check alone can
    miss (e.g. an entry that lost its members but did NOT gain a duplicate key)."""
    errs: list[str] = []
    if not isinstance(doc, dict):
        return [f"{path}: top-level is not a mapping"]
    for key in ("merges", "no_merges"):
        seq = doc.get(key) or []
        if not isinstance(seq, list):
            errs.append(f"{path}::{key} is not a list")
            continue
        for i, e in enumerate(seq):
            if not isinstance(e, dict):
                errs.append(f"{path}::{key}[{i}] is not a mapping")
                continue
            members = e.get("members")
            # A cross-entity RELOCATE of a one-seed class names one member: the
            # entry moves the coin, it does not merge it (v2-merge-coins RELOCATE).
            _min = 1 if (str(path).endswith("_cross_entity.yml")
                         and key == "merges") else 2
            if not isinstance(members, list) or len(members) < _min:
                errs.append(
                    f"{path}::{key}[{i}] 'members' must be a list of >={_min} ids, "
                    f"got {members!r}")
            elif not all(isinstance(m, str) and m.strip() for m in members):
                errs.append(
                    f"{path}::{key}[{i}] members must be non-empty strings: "
                    f"{members!r}")
    for i, e in enumerate(doc.get("year_demote") or []):
        if not isinstance(e, dict) or not (e.get("member_id") or e.get("members")):
            errs.append(f"{path}::year_demote[{i}] needs 'member_id' or 'members'")
    if doc.get("year_window"):
        errs.append(f"{path}::year_window is retired — a class's year from works "
                    f"is an attribution (data/v2/attributions/<entity>.yml, D52)")
    return errs


def load_decisions_yaml(path) -> dict:
    """Strict load (dup-key-raising) + structural validation of a decisions
    file. Raises DecisionsIntegrityError on either failure. Shared by the
    merger and the standalone validate_decisions.py (pre-commit)."""
    from pathlib import Path as _P
    path = _P(path)
    doc = yaml.load(path.read_text(encoding="utf-8"), Loader=_StrictDecisionsLoader) or {}
    errs = validate_decisions_doc(doc, path.name)
    if errs:
        raise DecisionsIntegrityError(
            f"merge_decisions integrity check FAILED for {path}:\n  - "
            + "\n  - ".join(errs))
    return doc


# ---------------------------------------------------------------------------
# Attributions (data/v2/attributions/<entity>.yml, curator 2026-10-29, D52)
# ---------------------------------------------------------------------------
#
# The value a class shows for a field when it rests on scholarly WORKS rather
# than on the specimen sources that are its members: «Hans' gulden 1497»
# (Zinck, Galster 1936, Märcher 2018), the Ribe hvid's 1373-1381 (Ernst 1948 +
# Märcher 2018). A record names the TYPE by its catalogue number(s), the way
# the works name it, and is found by the same scoped catalogue keys the
# matcher uses (`_catalog_refs`: «galster/<volume>», «hede/<ruler>», …;
# sub-letters and case folded), so no seed id it could outlive is involved.
# Applied after the class is built; the members' own values stay in the data.
# Only `year` is implemented: the merger builds it from the members and
# absorb rebuilds the final's year from the class, so it reaches every final.
# A foundation-immutable field (ruler, nominal) would be applied in absorb.

ATTRIBUTION_FIELDS = ("year", "standard")
ATTRIBUTION_BASES = ("given", "compiled")


def load_attributions(entity_id: str) -> list[dict]:
    path = V2_ATTRIBUTIONS / f"{entity_id}.yml"
    if not path.exists():
        return []
    doc = yaml.load(path.read_text(encoding="utf-8"), Loader=_StrictDecisionsLoader) or {}
    errs = validate_attributions_doc(doc, path.name)
    if errs:
        raise DecisionsIntegrityError(
            f"attributions integrity check FAILED for {path}:\n  - " + "\n  - ".join(errs))
    return doc.get("attributions") or []


def validate_attributions_doc(doc: dict, path: str = "<attributions>") -> list[str]:
    from lib import uncertainty as _u
    errs: list[str] = []
    for i, a in enumerate((doc or {}).get("attributions") or []):
        w = f"{path}::attributions[{i}]"
        if not isinstance(a, dict):
            errs.append(f"{w} must be a mapping")
            continue
        if not isinstance(a.get("type"), dict) or not a["type"]:
            errs.append(f"{w} needs 'type' (catalogue number(s) naming the type)")
        if a.get("field") not in ATTRIBUTION_FIELDS:
            errs.append(f"{w} 'field' must be one of {ATTRIBUTION_FIELDS}")
        if a.get("basis") not in ATTRIBUTION_BASES:
            errs.append(f"{w} 'basis' must be one of {ATTRIBUTION_BASES}")
        if a.get("field") == "year" and _attribution_year_ranges(a.get("value")) is None:
            errs.append(f"{w} year 'value' must be a year, [first, last], "
                        f"or a list of [first, last]")
        if a.get("field") == "standard" and not _attribution_standards_ok(a.get("value")):
            errs.append(f"{w} standard 'value' must be a list of {{norm: <id>, s: <Lot> | null}}")
        works = a.get("works")
        if not isinstance(works, list) or not works:
            errs.append(f"{w} needs 'works'")
            continue
        for j, wk in enumerate(works):
            if not isinstance(wk, dict) or not wk.get("work") or not wk.get("quote"):
                errs.append(f"{w}.works[{j}] needs 'work' and 'quote'")
            elif wk.get("how") not in _u.HEDGED | {"plain"}:
                errs.append(f"{w}.works[{j}] 'how' must be 'plain' or a hedged basis")
            if (a.get("field") == "year" and isinstance(wk, dict) and "value" in wk
                    and _attribution_year_ranges(wk["value"]) is None):
                errs.append(f"{w}.works[{j}] 'value' must be a year, [first, last], "
                            f"or a list of [first, last]")
            tr = wk.get("translation") if isinstance(wk, dict) else None
            if tr is not None and not (isinstance(tr, dict) and all(tr.get(k) for k in ("de", "en", "uk"))):
                errs.append(f"{w}.works[{j}] 'translation' needs de/en/uk")
        if "approx_first" in a and (a.get("field") != "year" or not isinstance(a["approx_first"], bool)):
            errs.append(f"{w} 'approx_first' is a boolean on a year attribution")
        rr = _attribution_year_ranges(a.get("value")) if a.get("field") == "year" else None
        if "first_or" in a and not (rr and isinstance(a["first_or"], int) and not isinstance(a["first_or"], bool)
                                     and rr[0][0] < a["first_or"] <= max(r[1] for r in rr)):
            errs.append(f"{w} 'first_or' must be a later year inside the year value")
        if "last_or" in a and not (rr and isinstance(a["last_or"], int) and not isinstance(a["last_or"], bool)
                                    and rr[0][0] <= a["last_or"] < max(r[1] for r in rr)):
            errs.append(f"{w} 'last_or' must be an earlier year inside the year value")
        for nk in ("note", "basis_note"):
            note = a.get(nk)
            if note is not None and not (isinstance(note, dict) and all(note.get(k) for k in ("de", "en", "uk", "da"))):
                errs.append(f"{w} '{nk}' needs de/en/uk/da")
    return errs


def _attribution_standards_ok(v) -> bool:
    """A `field: standard` value: a non-empty list of {norm, s} — the norm a
    key of the Fuß's `norms`, s the real fineness (Lot) of the mint's «pure»
    silver or null when no assay gives it (curator 2026-12-10)."""
    if not isinstance(v, list) or not v:
        return False
    for x in v:
        if not isinstance(x, dict) or not isinstance(x.get("norm"), str) or set(x) - {"norm", "s"}:
            return False
        s = x.get("s")
        if s is not None and (isinstance(s, bool) or not isinstance(s, (int, float))):
            return False
    return True


def _attribution_year_ranges(v) -> list[list[int]] | None:
    """An attribution's year value as sorted year_ranges, or None if malformed.

    Accepted: a year (1497), one span ([1496, 1497]), or several spans
    ([[1518, 1518], [1531, 1532]]) when the works give different datings
    and the curator keeps them all (Galster 174: Schive 1865 dates the type
    1518, Galster 1531-32; curator 2026-11-10)."""
    def span(x):
        if (isinstance(x, list) and len(x) == 2 and all(isinstance(y, int) for y in x)
                and x[0] <= x[1]):
            return [x[0], x[1]]
        return None
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return [[v, v]]
    one = span(v)
    if one:
        return [one]
    if isinstance(v, list) and v:
        spans = [span(x) if not isinstance(x, int) or isinstance(x, bool) else [x, x] for x in v]
        if all(spans):
            return sorted(spans)
    return None


def _metal_group(metal: str) -> str:
    """silver / billon / silver_billon are one group, the rest themselves."""
    return "silver" if metal in _SILVER_BILLON else metal


def _attribution_matches(attr: dict, member_coins: list[dict], entity_id: str) -> bool:
    """Every catalogue register the attribution names is carried, with the
    same type-level number, by some member of the class."""
    # fresh: the spec dict is transient, so its id() may be one the memo
    # already holds for a freed coin — a cached hit would be another coin's refs.
    # `ruler` in the type is not a register: it scopes the reign-numbered
    # ones (Hede, Sieg, Schou), which the members key by their ruler
    # («hede/christian iii»), not by the volume code («hede/c3h»).
    cat = dict(attr["type"])
    ruler = cat.pop("ruler", None)
    # Nor is `metal`: it tells apart two issues under one catalogue number
    # (Galster 5, billon and copper; curator 2026-12-13).
    metal = cat.pop("metal", None)
    if metal is not None:
        mets = {_metal_group(m["metal"]) for m in member_coins
                if m.get("metal") and m.get("metal_verified")}
        if mets != {_metal_group(metal)}:
            return False
    spec = _catalog_refs({"catalog": cat, **({"ruler": ruler} if ruler else {})},
                         entity_id, fresh=True)
    if not spec:
        return False
    member_refs = [_catalog_refs(m, entity_id) for m in member_coins]
    for key, val in spec.items():
        want = {_type_level_numeric_core(x.lower()) for x in str(val).split("|")}
        if not any(key in r and want & {_type_level_numeric_core(x.strip().lower())
                                        for x in str(r[key]).split("|")}
                   for r in member_refs):
            return False
    return True


def _work_label(wk: dict) -> str:
    return wk["work"] + (f", s. {wk['page']}" if wk.get("page") else "")


def apply_attribution(unified: dict, attr: dict) -> None:
    """Set the class's field from the attribution, record each work in
    Coin.uncertainty (with its quote). The works do not enter `sources`."""
    from lib import uncertainty as _u
    if attr["field"] == "standard":
        # The norms a type can be regarded as struck to (with S); the note is
        # the tooltip of the table's standard cell. The works stay out of
        # `sources` like a dating's (curator 2026-12-10).
        unified["standards"] = [{"norm": x["norm"], "s": x.get("s")} for x in attr["value"]]
        if attr.get("note"):
            unified["standards_note"] = dict(attr["note"])
        else:
            unified.pop("standards_note", None)
        return
    ranges = _attribution_year_ranges(attr["value"])
    unified["year_first"], unified["year_last"] = ranges[0][0], max(r[1] for r in ranges)
    unified["year_ranges"] = ranges
    unified["year_label"] = _format_year_label(ranges)
    plain = attr["basis"] == "given" and all(wk.get("how") == "plain" for wk in attr["works"])
    unified["year_verified"] = plain
    unified.pop("year_conflict", None)
    if attr.get("note"):
        unified["year_note"] = dict(attr["note"])
    else:
        unified.pop("year_note", None)
    # The «[ ]» of a compiled range explains only the years taken for it; the
    # «(?)» keeps the survey of every work's dating (curator 2026-11-30).
    if attr.get("basis_note"):
        unified["year_basis_note"] = dict(attr["basis_note"])
    else:
        unified.pop("year_basis_note", None)
    # «~» before the first year (curator 2026-12-11); the label stays plain.
    if attr.get("approx_first"):
        unified["year_first_approx"] = True
    else:
        unified.pop("year_first_approx", None)
    # «1379/81» as a bound: the other of the two years (curator 2026-12-11).
    for k, f in (("first_or", "year_first_or"), ("last_or", "year_last_or")):
        if attr.get(k):
            unified[f] = attr[k]
        else:
            unified.pop(f, None)
    entries = []
    for wk in attr["works"]:
        # a work may date the type to one part of the class's years
        val = (_format_year_label(_attribution_year_ranges(wk["value"]))
               if "value" in wk else unified["year_label"])
        if attr["basis"] == "compiled":
            e = _u.make("compiled", _work_label(wk), as_printed=wk["quote"], value=val)
        elif wk.get("how") == "plain":
            continue
        else:
            e = _u.make(wk["how"], _work_label(wk), as_printed=wk["quote"], value=val)
        if wk.get("translation"):
            e["translation"] = dict(wk["translation"])
        e["seed"] = "attribution"
        entries.append(e)
    unc = unified.setdefault("uncertainty", {})
    # A plain dating replaces the year the members only inferred (a reign
    # span for an undated coin): their «[ ]» entry explained a year the class
    # no longer shows (Hede c3h24, Nöbbe 1546; curator 2026-11-25).
    kept = [e for e in unc.get("year") or [] if e.get("seed") != "attribution"
            and not (plain and e.get("kind") == "inferred")]
    unc["year"] = entries + kept
    if not unc["year"]:
        unc.pop("year")
    # The works are NOT added to `sources`: that column lists the sources of
    # the specimen data, and a study that dates the type is not one (curator
    # 2026-11-02). The works reach the reader through the year's tooltip.


def _load_decisions(entity_id: str) -> dict:
    """Load explicit merge_decisions/<entity>.yml if present.
    Returns {merges: [{members, reason}], no_merges: [...],
    year_demote: [{member_id|members, reason}]} — year_demote names
    reign-window placeholder members whose year span must not widen the union
    (§CU curator-mute; applied in process_entity, honoured by
    _union_year_ranges via the `_year_demoted` flag).

    Strict-loads (dup-key-raising) + validates structure so a clobbered
    decisions file fails the merger LOUDLY instead of silently dropping a
    force-merge (see DecisionsIntegrityError)."""
    path = V2_MERGE_DECISIONS / f"{entity_id}.yml"
    if not path.exists():
        return {"merges": [], "no_merges": [], "year_demote": []}
    doc = load_decisions_yaml(path)
    return {
        "merges": doc.get("merges", []) or [],
        "no_merges": doc.get("no_merges", []) or [],
        "year_demote": doc.get("year_demote", []) or [],
    }


# ---------------------------------------------------------------------------
# Per-entity processing
# ---------------------------------------------------------------------------


# Each seed file as parsed by `_load_all_seeds`, pickled before anything
# touched it. `_load_seeds_for_entity` needs FRESH dicts (process_entity
# stamps `_year_demoted`, uncertainty, … on them), and unpickling one is ~30x
# faster than parsing the YAML again — re-parsing was ~10 s of a full merge
# (2026-11-03). Same objects: the seed YAML holds only plain scalars, lists
# and dicts, and pickle keeps a document's shared (aliased) nodes shared.
_SEED_DOC_PICKLES: dict[str, bytes] = {}


def _seed_doc_fresh(path: Path) -> dict:
    blob = _SEED_DOC_PICKLES.get(str(path))
    if blob is not None:
        return pickle.loads(blob)
    return _fast_load(path.read_text(encoding="utf-8")) or {}


def _load_seeds_for_entity(entity_id: str) -> list[dict]:
    """Walk data/v2/seed/<source>/<entity>.yml across all sources.
    Returns flat list of coin dicts; each dict has its `id` for identification."""
    coins: list[dict] = []
    if not V2_SEED.exists():
        return coins
    for src_dir in sorted(V2_SEED.iterdir()):
        if not src_dir.is_dir():
            continue
        path = src_dir / f"{entity_id}.yml"
        if not path.exists():
            continue
        doc = _seed_doc_fresh(path)
        for c in doc.get("coins") or []:
            if isinstance(c, dict) and c.get("id"):
                # An «erroneous» mint mark takes the printed mint out of play
                # even on a seed hand-marked since its last regen.
                apply_mint_mark(c)
                apply_metal_mark(c)
                apply_ruler_mark(c)
                apply_nominal_mark(c)
                apply_catalog_marks(c)
                coins.append(c)
    return coins


def build_thinned_index(coins) -> dict[str, list[str]]:
    """{thinned-away specimen id: [surviving representative ids]}.

    Built from the `_thinned_from` lists §9a thinning writes onto the
    representative that absorbed a bucket's redundant specimens
    (lib/seed_thin._record_thinned_from). Pass the result to
    `_expand_member_against` so a curator decision naming a since-thinned
    specimen still resolves — to the representative that now stands for that
    type, which is what the decision was always about."""
    out: dict[str, list[str]] = {}
    for c in coins:
        rep = c.get("id")
        if not rep:
            continue
        for dead in c.get("_thinned_from") or []:
            out.setdefault(dead, []).append(rep)
    return {k: sorted(v) for k, v in out.items()}


def _expand_member_against(mid: str, id_set, thinned=None) -> list[str]:
    """Resolve a merge-decision member id against an arbitrary id set,
    expanding a Hede bare-id («dk-hede-c4h112») to its sub-letter seeds
    («…112a», «…112b»). Mirrors the per-entity `_expand_member` closure but
    takes the id set explicitly so the global cross-entity pre-scan can resolve
    members that live in OTHER buckets.

    With `thinned` (see `build_thinned_index`), a member naming a specimen §9a
    thinning has since dropped resolves to the representative(s) that absorbed
    it, instead of reading as an orphan. Tried LAST, so a live id always wins.
    Returns [] when nothing matches."""
    if mid in id_set:
        return [mid]
    if re.search(r"\d$", mid):
        subs = sorted(k for k in id_set
                      if k.startswith(mid) and k[len(mid):].isalpha())
        if subs:
            return subs
    if thinned:
        reps = [r for r in thinned.get(mid) or [] if r in id_set]
        if reps:
            return sorted(reps)
    return []


def _load_all_seeds() -> tuple[dict[str, dict], dict[str, str]]:
    """Global seed index across ALL buckets. Returns
    ({id: coin}, {id: home_entity}). Used by the cross-entity pre-scan to
    resolve + pull member ids that live in a different entity's seed files."""
    by_id: dict[str, dict] = {}
    home: dict[str, str] = {}
    if not V2_SEED.exists():
        return by_id, home
    for src_dir in sorted(V2_SEED.iterdir()):
        if not src_dir.is_dir():
            continue
        for path in sorted(src_dir.glob("*.yml")):
            entity = path.stem
            doc = _fast_load(path.read_text(encoding="utf-8")) or {}
            _SEED_DOC_PICKLES[str(path)] = pickle.dumps(
                doc, protocol=pickle.HIGHEST_PROTOCOL)
            for c in doc.get("coins") or []:
                if isinstance(c, dict) and c.get("id"):
                    apply_mint_mark(c)
                    apply_metal_mark(c)
                    apply_ruler_mark(c)
                    apply_nominal_mark(c)
                    apply_catalog_marks(c)
                    by_id[c["id"]] = c
                    home[c["id"]] = entity
    return by_id, home


# Cross-entity curator merges live in ONE global file (target_entity explicit),
# distinct from the per-entity merge_decisions/<entity>.yml. The «_» prefix
# keeps it out of the entity namespace (`_all_entities` walks seed dirs only;
# `_load_decisions` reads `<entity>.yml`, never this file).
V2_CROSS_ENTITY_DECISIONS = V2_MERGE_DECISIONS / "_cross_entity.yml"


def _load_cross_entity_decisions(
    all_ids: set[str], thinned: dict[str, list[str]] | None = None,
) -> tuple[dict[str, list[list[str]]], dict[str, str]]:
    """Pre-scan `data/v2/merge_decisions/_cross_entity.yml`. Each `merges` entry
    carries an explicit `target_entity` + `members` (ids from ANY bucket).

    Returns:
      pull_groups:   {target_entity: [[member_id, ...], ...]}  — force-union groups
      member_target: {member_id: target_entity}                — drives pull + exclude
      member_ie:     {member_id: issuing_entity}               — optional per-group
                     override of the mint-derived issuing_entity stamp

    `issuing_entity` override (optional per `merges` entry): pins the resulting
    unified class's `issuing_entity` verbatim, BYPASSING the mint-derived stamp.
    Needed when the mint town alone cannot disambiguate the issuer and the
    curator resolves it by ruler — e.g. c3h15, a 1546 ROYAL Christian III issue
    struck at Flensburg + Schleswig-town: the Schleswig-town mint at 1546 (≥1544)
    routes to gottorp_duchy, so the stamp would yield [gottorp_duchy,
    royal_slesvig], but the coin is the king's royal Schleswig coinage →
    scalar royal_slesvig. Without the override the joint's alphabetical-first
    home (gottorp_duchy) contradicts the royal_slesvig target and breaks I1.

    Members are resolved (+ Hede sub-letter expansion) against the global id
    set. A member absent from every bucket warns + is skipped; a member mapped
    to two different targets is a curator error → hard assert."""
    pull_groups: dict[str, list[list[str]]] = {}
    member_target: dict[str, str] = {}
    member_ie: dict[str, str | list] = {}
    if not V2_CROSS_ENTITY_DECISIONS.exists():
        return pull_groups, member_target, member_ie
    # Strict-load + structural validate (dup-key-raising) — same integrity gate
    # as the per-entity merge_decisions, so a clobbered _cross_entity.yml fails
    # loudly instead of silently dropping a cross-entity force-merge.
    doc = load_decisions_yaml(V2_CROSS_ENTITY_DECISIONS)
    for entry in doc.get("merges") or []:
        target = entry.get("target_entity")
        if not target:
            print("  ⚠ cross-entity merge with no target_entity — skipped")
            continue
        ie_override = entry.get("issuing_entity")
        expanded: list[str] = []
        for m in (entry.get("members") or []):
            exp = _expand_member_against(m, all_ids, thinned)
            if not exp:
                print(f"  ⚠ cross-entity member {m!r} absent from all seeds — skipped")
                continue
            expanded.extend(exp)
        for mid in expanded:
            prior = member_target.get(mid)
            assert prior in (None, target), (
                f"cross-entity member {mid!r} mapped to two targets: "
                f"{prior!r} and {target!r}")
            member_target[mid] = target
            if ie_override is not None:
                member_ie[mid] = ie_override
        # A single expanded member is a RELOCATE: still a group, so the class
        # is stamped with the target entity like a multi-member pull.
        if expanded:
            pull_groups.setdefault(target, []).append(expanded)
    return pull_groups, member_target, member_ie


def _completeness_base_keys(coin: dict, entity_id: str | None) -> set:
    """(scope_key, base) pairs for a coin, restricted to the PRIMARY identity
    signals — KM (register-aware) + Hede (ruler-aware). Reuses `_catalog_refs`
    so cross-volume KM / cross-ruler Hede collisions can't false-match; sub-
    letters / sub-decimals are stripped (761.2 -> 761, 6A -> 6, 33 -> 33)."""
    out: set = set()
    for k, v in _catalog_refs(coin, entity_id).items():
        if not (k.startswith("km") or k.startswith("hede")):
            continue
        for part in str(v).split("|"):
            m = re.match(r"^([A-Za-z ]*?\d+)", part.strip())
            b = m.group(1) if m else part.strip()
            if b:
                out.add((k, b))
    return out


def _norm_nominal_key(n) -> str:
    """Normalise a nominal for the completeness guard's peer screen.

    Delegates to the canonical key the matcher itself uses. It was a local
    whitespace-strip until 2026-09-21 — the last copy of a nominal key that
    diverged from `lib.nominal_synonyms` after `_normalise_nominal` had already
    moved there — and the divergence was not academic: the guard HARD-BLOCKS a
    merger run over a forgotten cross-entity member, and with the weak key it
    reported none while the canonical key found real ones. «1 Frederik d’Or»
    and «Frederik d'Or» differed to it over a leading «1 » and a typographic
    apostrophe; «3 Sk.» and «3 Skilling» over the abbreviation. Both were peers
    of an existing group, dropped by the nominal screen after passing the metal
    pre-screen and the shared catalogue base."""
    return _normalise_nominal_shared(n)


def _check_cross_entity_completeness(all_by_id: dict, home: dict,
                                     thinned: dict[str, list[str]] | None = None) -> list:
    """Completeness guard. For each `_cross_entity.yml` group, find seeds that
    share a member's KM/Hede base AND nominal AND metal but aren't listed (nor
    in the entry's `excludes:` escape-hatch) — a forgotten member that would
    fragment / phantom in the source entity (the exact hole
    the absorber's relocation filter cannot see, since an unlisted seed is not
    in `relocated_out`). Per-case it is a curator call: add to `members` per
    §9a, or list in `excludes` when it is genuinely a different coin (or an
    out-of-scope weightless KMM fragment). Returns
    (target, seed, shared_keys, nominal, metal, home) tuples."""
    if not V2_CROSS_ENTITY_DECISIONS.exists():
        return []
    doc = load_decisions_yaml(V2_CROSS_ENTITY_DECISIONS)
    all_ids = set(all_by_id)
    index: dict = {}
    for sid, coin in all_by_id.items():
        for key in _completeness_base_keys(coin, home.get(sid)):
            index.setdefault(key, set()).add(sid)
    out: list = []
    for entry in doc.get("merges") or []:
        target = entry.get("target_entity")
        members: set = set()
        for m in (entry.get("members") or []):
            members |= set(_expand_member_against(m, all_ids, thinned))
        excludes: set = set()
        for x in (entry.get("excludes") or []):
            excludes |= set(_expand_member_against(x, all_ids, thinned))
        member_metals = {all_by_id[m].get("metal") for m in members if m in all_by_id}
        member_noms = {_norm_nominal_key(all_by_id[m].get("nominal"))
                       for m in members if m in all_by_id}
        keys: set = set()
        for m in members:
            if m in all_by_id:
                keys |= _completeness_base_keys(all_by_id[m], home.get(m))
        peers: set = set()
        for k in keys:
            peers |= index.get(k, set())
        for p in sorted(peers - members - excludes):
            c = all_by_id[p]
            if c.get("metal") not in member_metals:
                continue                      # metal pre-screen (drops off-metal)
            if _norm_nominal_key(c.get("nominal")) not in member_noms:
                continue                      # nominal pre-screen (drops KM/Hede base collisions)
            shared = sorted(k for k in _completeness_base_keys(c, home.get(p)) if k in keys)
            out.append((target, p, shared, c.get("nominal"), c.get("metal"), home.get(p)))
    return out


# ---------------------------------------------------------------------------
# Parallel PASS-1 workers
# ---------------------------------------------------------------------------
# The O(n²) PASS-1 matcher (every pair → confident / low_confidence; no_match
# discarded, re-derived within components in PASS 2) is embarrassingly
# parallel: each pair's verdict depends ONLY on the two coins, the entity's
# reign_index, and the explicit-curator no_merge set — never on other pairs or
# on accumulated state. We split the i-rows across worker PROCESSES (macOS
# spawn → these must be module-level functions + module globals, not
# closures). Results are re-sorted by (a_id, b_id) in the parent, which
# reproduces the serial (i<j) ordering EXACTLY, so PASS 2 / 2b / union see
# byte-identical input → byte-identical output. Each worker memoises
# _catalog_refs in its own address space (one entity per pool, coins stable).
# ---------------------------------------------------------------------------
# Per-record memo for PASS 1 / PASS 2
# ---------------------------------------------------------------------------
# PASS 1 calls match_pair on ~28 M candidate pairs of danish_realm, and these
# helpers — each a pure function of ONE record — were recomputed on every
# pair: _catalogue_section 111 M calls, _hede_series 55 M, _weight_repr 118 M
# (serial profile, 2026-11-03: about a quarter of PASS 1). The memo is live
# only while a PASS-1 row (`_pass1_eval_i`) or a PASS-2 row (`_pass2_eval_row`)
# is being evaluated — pure match_pair work that changes no record — and the
# memos are emptied when PASS 1 starts and when PASS 2 starts and ends. The
# steps in between (2a reign gate, 2b promotions) and everything else, absorb
# included, call straight through, so a record changed there is never served
# a value memoised before the change. Each memo entry keeps the record
# itself, so an id() can never be reused for another dict while its entry
# lives. The wrappers are applied here, not on the definitions, so the
# functions' bodies stay as they are.
_PER_RECORD_MEMO_ON = False
_PER_RECORD_MEMOS: list[dict] = []


def _per_record_memo(fn):
    memo: dict = {}
    _PER_RECORD_MEMOS.append(memo)

    def wrapper(coin):
        if not _PER_RECORD_MEMO_ON:
            return fn(coin)
        hit = memo.get(id(coin))
        if hit is not None and hit[0] is coin:
            return hit[1]
        val = fn(coin)
        memo[id(coin)] = (coin, val)
        return val
    wrapper.__name__ = fn.__name__
    wrapper.__doc__ = fn.__doc__
    wrapper.__wrapped__ = fn
    return wrapper


def _per_record_memo_reset() -> None:
    """Empty every per-record memo (a new pass starts, or one ended)."""
    for m in _PER_RECORD_MEMOS:
        m.clear()


def _with_record_memo(fn):
    """Run `fn` (a PASS-1 / PASS-2 row evaluator) with the per-record memo
    live. Keeps fn's name, so the worker pool still pickles it by name."""
    def wrapper(*args):
        global _PER_RECORD_MEMO_ON
        _PER_RECORD_MEMO_ON = True
        try:
            return fn(*args)
        finally:
            _PER_RECORD_MEMO_ON = False
    wrapper.__name__ = fn.__name__
    wrapper.__qualname__ = fn.__qualname__
    wrapper.__module__ = fn.__module__
    wrapper.__doc__ = fn.__doc__
    wrapper.__wrapped__ = fn
    return wrapper


_catalogue_section = _per_record_memo(_catalogue_section)
_hede_series = _per_record_memo(_hede_series)
_weight_repr = _per_record_memo(_weight_repr)
_fineness_repr = _per_record_memo(_fineness_repr)
_others_registers = _per_record_memo(_others_registers)


def _string_memo(fn):
    """Memo for a pure function of hashable (string) arguments. A set result
    is handed out as a fresh copy, so a caller can never alter the cached one."""
    cache: dict = {}

    def wrapper(*args):
        try:
            hit = cache.get(args)
        except TypeError:          # an unhashable argument — compute directly
            return fn(*args)
        if hit is None:
            hit = fn(*args)
            cache[args] = frozenset(hit) if isinstance(hit, set) else hit
        return set(hit) if isinstance(hit, frozenset) else hit
    wrapper.__name__ = fn.__name__
    wrapper.__doc__ = fn.__doc__
    wrapper.__wrapped__ = fn
    return wrapper


_lange_numbers = _string_memo(_lange_numbers)
_nominal_wildcard_match = _string_memo(_nominal_wildcard_match)
_match_nominal_compatible = _string_memo(_match_nominal_compatible)


_MP_IDS: list = []
_MP_SEEDS: dict = {}
_MP_ENTITY = None
_MP_REIGN = None
_MP_EXPLICIT: frozenset = frozenset()
# Blocking candidate adjacency {i: sorted [j>i, ...]}; None = no blocking
# (full O(n²) — the baseline path, kept for the MERGE_BLOCKING=0 regression
# gate). See _build_candidate_adjacency for the soundness proof.
_MP_CANDIDATES: dict | None = None

# Candidate-blocking toggle. Default ON. MERGE_BLOCKING=0 forces the full
# O(n²) baseline (used to prove byte-identical output vs the blocked path).
_MERGE_BLOCKING = os.environ.get("MERGE_BLOCKING", "1") != "0"


def _build_candidate_adjacency(ids, seeds_by_id, entity_id, reign_index):
    """Blocking index → {i: sorted [j>i, ...]} of candidate pairs to compare.

    SOUNDNESS (zero regression by construction). match_pair NEVER returns a
    non-no_match verdict unless `primary_true >= 2` (confidence calc lines
    ~1713/1723/1727) OR the §9a path (line ~1700, which requires
    `primary["catalog"] is True`). The four primary signals are {metal,
    nominal, catalog, ruler}. Since `metal` is a SINGLE signal, `>=2 primary
    TRUE` is impossible without at least one TRUE among {nominal, catalog,
    ruler}. A primary signal is TRUE only when the two coins AGREE on that
    value. Therefore EVERY non-no_match pair shares at least one of:
      • the normalised nominal,
      • a catalog ref (entity-scoped, same scope+value — or same numeric
        core, to cover sub-variant tolerance like «15a» ≈ «15»),
      • the normalised-or-D33-inferred ruler.
    Indexing on exactly those tokens and emitting every co-posting pair yields
    a strict SUPERSET of all confident + low_confidence pairs. The skipped
    pairs are all guaranteed no_match — which neither union nor surface (PASS 2
    registers no_merge only within confident components; no_match pairs aren't
    written to match_uncertainty). So the merged output is unchanged. A
    MERGE_BLOCKING=0 byte-identical diff gate confirms this empirically on top
    of the proof. (2026-06-04 perf pass — turns danish_realm's 89.7 M O(n²)
    match_pair calls into the ~shared-token candidate set.)
    """
    n = len(ids)
    postings: dict = defaultdict(list)
    for idx in range(n):
        coin = seeds_by_id[ids[idx]]
        toks = set()
        nom = _normalise_nominal(coin.get("nominal"))
        if nom:
            toks.add(("n", nom))
        ra = _normalise_ruler(coin.get("ruler"))
        if not ra and reign_index:
            ra = _infer_ruler(coin, reign_index)
        if ra:
            toks.add(("r", ra))
        for scope, val in _catalog_refs(coin, entity_id).items():
            for v in str(val).split("|"):
                v = v.strip()
                if not v:
                    continue
                toks.add(("c", scope, v))
                m = re.match(r"\d+", v)        # numeric core → sub-variant tolerance
                if m and m.group(0) != v:
                    toks.add(("c", scope, m.group(0)))
        for t in toks:
            postings[t].append(idx)            # appended in ascending idx order
    adj: dict = defaultdict(set)
    for plist in postings.values():
        L = len(plist)
        for a in range(L):
            ia = plist[a]
            for b in range(a + 1, L):
                adj[ia].add(plist[b])          # plist ascending → only j>ia
    return {i: sorted(js) for i, js in adj.items()}


def _pass1_set_globals(ids, seeds_by_id, entity_id, reign_index, explicit_no_merge,
                       candidates=None):
    """Populate the PASS-1 worker globals. Called directly in the parent for
    the serial path, and as the Pool initializer for the parallel path."""
    global _MP_IDS, _MP_SEEDS, _MP_ENTITY, _MP_REIGN, _MP_EXPLICIT, _MP_CANDIDATES
    global _CATALOG_REFS_MEMO_ENABLED
    _MP_IDS = ids
    _MP_SEEDS = seeds_by_id
    _MP_ENTITY = entity_id
    _MP_REIGN = reign_index
    _MP_EXPLICIT = explicit_no_merge
    _MP_CANDIDATES = candidates
    _CATALOG_REFS_MEMO.clear()
    _CATALOG_REFS_MEMO_ENABLED = True
    _per_record_memo_reset()
    # Move everything alive now (the seed corpus, this entity's records) out
    # of the cyclic collector's reach: the full collections kept walking
    # millions of data dicts that never become garbage (~27 s of a full
    # merge, 2026-11-03), and the PASS-1 / PASS-2 workers fork from here, so
    # a frozen heap is also not copied page by page when a collection would
    # touch it. Frozen objects are still freed by reference counting.
    gc.freeze()


def _pass1_eval_i(i: int):
    """Evaluate every pair (i, j>i) for row i; return (confident, low) sublists.
    no_match verdicts are intentionally discarded (PASS 2 re-derives them
    within confident components). Reads only module globals + i → safe to run
    in a worker process."""
    ids = _MP_IDS
    seeds = _MP_SEEDS
    entity_id = _MP_ENTITY
    reign_index = _MP_REIGN
    explicit = _MP_EXPLICIT
    a_id = ids[i]
    coin_a = seeds[a_id]
    n = len(ids)
    conf: list[dict] = []
    low: list[dict] = []
    # Candidate blocking: when an adjacency is supplied, only the j>i that
    # SHARE >=1 of {nominal, catalog-ref, ruler} with i are compared — a
    # provable superset of all non-no_match pairs (match_pair needs >=2
    # primary TRUE, so >=1 of those three must agree). None → full O(n²).
    js = _MP_CANDIDATES.get(i, ()) if _MP_CANDIDATES is not None else range(i + 1, n)
    for j in js:
        b_id = ids[j]
        if frozenset({a_id, b_id}) in explicit:
            continue
        result = match_pair(coin_a, seeds[b_id], entity_id, reign_index=reign_index)
        d = result["decision"]
        if d == "confident":
            conf.append({"a": a_id, "b": b_id,
                         "primary": result["primary"],
                         "fallback": result["fallback"]})
        elif d == "low_confidence":
            low.append({"members": [a_id, b_id],
                        "primary": result["primary"],
                        "fallback": result["fallback"],
                        "why": result["why"]})
    return conf, low


# PASS 2 (auto no_merge within confident-connected components) is the same
# kind of work: every pair's verdict depends only on the two coins, the
# entity's reign_index and the component's _WeakVetoIndex. The original loop
# tested `uf.can_union` before each pair; the only no_merges PASS 2 itself adds
# are for the pair just tested, and a pair belongs to one component and is
# visited once, so testing against the no_merge set as it stood before PASS 2
# is the same test. Workers return the pairs to register; the parent
# registers them in the serial order (components in order, then i<j), so
# UnionFind sees the identical call sequence. The _WeakVetoIndex objects are
# built in the parent before the fork — as the serial loop built them, so the
# parent's _catalog_refs memo ends up holding the same entries.
_P2_COMPONENTS: list = []
_P2_BLOCKED: frozenset = frozenset()
_P2_SEEDS: dict = {}
_P2_ENTITY = None
_P2_REIGN = None

# PASS 2 runs in worker processes from this many within-component pairs on.
_PASS2_PARALLEL_PAIRS = int(os.environ.get("MERGE_PASS2_PARALLEL_PAIRS", "200000"))


def _pass2_eval_row(task):
    """No_merge pairs of row `ii` of component `ci`, in j order."""
    ci, ii = task
    ms, weak = _P2_COMPONENTS[ci]
    seeds = _P2_SEEDS
    a_id = ms[ii]
    coin_a = seeds[a_id]
    out = []
    for jj in range(ii + 1, len(ms)):
        b_id = ms[jj]
        if frozenset({a_id, b_id}) in _P2_BLOCKED:
            continue
        r = match_pair(coin_a, seeds[b_id], _P2_ENTITY, reign_index=_P2_REIGN)
        if r["decision"] != "no_match":
            continue
        if weak.overruled(r, a_id, b_id):
            continue
        out.append((a_id, b_id))
    return out


_pass1_eval_i = _with_record_memo(_pass1_eval_i)
_pass2_eval_row = _with_record_memo(_pass2_eval_row)


def _pass2_no_merges(components, uf, seeds_by_id, entity_id, reign_index):
    """Ordered (a, b) pairs PASS 2 registers as auto no_merge."""
    global _P2_COMPONENTS, _P2_BLOCKED, _P2_SEEDS, _P2_ENTITY, _P2_REIGN
    _per_record_memo_reset()   # nothing memoised in PASS 1 carries over
    comps = []
    for members in components:
        if len(members) < 2:
            continue
        ms = sorted(members)
        # A weak contradiction a unifying member resolves is not a veto.
        comps.append((ms, _WeakVetoIndex(ms, seeds_by_id, entity_id)))
    _P2_COMPONENTS = comps
    _P2_BLOCKED = frozenset(uf.no_merge)
    _P2_SEEDS = seeds_by_id
    _P2_ENTITY = entity_id
    _P2_REIGN = reign_index
    tasks = [(ci, ii) for ci, (ms, _w) in enumerate(comps) for ii in range(len(ms) - 1)]
    n_pairs = sum(len(ms) * (len(ms) - 1) // 2 for ms, _w in comps)
    try:
        if n_pairs >= _PASS2_PARALLEL_PAIRS:
            n_workers = max(1, (os.cpu_count() or 2) - 1)
            ctx = mp.get_context("fork")
            with ctx.Pool(n_workers) as pool:
                rows = pool.map(_pass2_eval_row, tasks, chunksize=16)
        else:
            rows = [_pass2_eval_row(t) for t in tasks]
    finally:
        _P2_COMPONENTS = []
        _P2_SEEDS = {}
        _per_record_memo_reset()
    return [pair for row in rows for pair in row]


# Entities at/above this seed count run PASS 1 across worker processes; below
# it the pool spawn/pickle overhead outweighs the gain, so we stay serial.
# Override via MERGE_PARALLEL_THRESHOLD (e.g. =0 forces parallel for tests).
_PASS1_PARALLEL_THRESHOLD = int(os.environ.get("MERGE_PARALLEL_THRESHOLD", "4000"))


def _explain_seeds() -> set[str]:
    """Seeds named by `--explain a,b` (carried in MERGE_EXPLAIN so PASS-1
    worker processes see it too)."""
    return {s.strip() for s in os.environ.get("MERGE_EXPLAIN", "").split(",") if s.strip()}


def _explain_pairs(entity_id, classes, confident_pairs, seeds_by_id, reign_index) -> None:
    """`--explain`: for each named seed, print the class it ended in, every
    automatic confident pair it took part in (the edges that pulled it), and
    `match_pair`'s decision + reasons against every other named seed and every
    member of its class. Added 2026-10-24: a curator merge «left separate»
    by a no_merge says nothing about WHICH auto edge had already joined the
    classes; this prints it."""
    want = _explain_seeds() & set(seeds_by_id)
    if not want:
        return
    cls_of = {m: root for root, ms in classes.items() for m in ms}
    print(f"\n  ── explain [{entity_id}] ──")
    for s in sorted(want):
        root = cls_of.get(s)
        members = sorted(classes.get(root, ())) if root is not None else []
        print(f"  {s}  → class of {len(members)}: {', '.join(members)}")
        for cp in confident_pairs:
            if s in (cp["a"], cp["b"]):
                other = cp["b"] if cp["a"] == s else cp["a"]
                prim = {k: v for k, v in (cp.get("primary") or {}).items() if v is not None}
                print(f"      auto-confident with {other}  primary={prim}")
        peers = (want | set(members)) - {s}
        for o in sorted(peers):
            r = match_pair(seeds_by_id[s], seeds_by_id[o], entity_id, reign_index=reign_index)
            why = "; ".join(r.get("why") or [])
            print(f"      vs {o}: {r['decision']}  {why[:300]}")


def process_entity(entity_id: str,
                   member_target: dict[str, str] | None = None,
                   pull_groups: dict[str, list[list[str]]] | None = None,
                   all_seeds_by_id: dict[str, dict] | None = None,
                   member_ie: dict[str, "str | list"] | None = None) -> dict:
    """Returns:
      {
        'entity_id': str,
        'seeds_count': int,
        'unified_entries': [unified_coin_dict, ...],
        'unified_count': int,
        'confident_merges': [{members, score}, ...],
        'low_confidence_pairs': [{members, why, signals}, ...],
        'forced_merges': [{members, reason}, ...],
        'forced_no_merges': [{members, reason}, ...],
      }
    """
    # Reset the per-coin _catalog_refs memo and OPT IN to memoisation for
    # this entity. id(coin) keys from a prior entity's (now-GC'd) coin dicts
    # could otherwise collide; the merger never mutates member catalogs, so
    # within one entity the memo stays valid. The flag stays True for the
    # rest of the process (each entity re-clears at its own start); it is
    # never set by absorb / audit / build callers, which therefore always
    # compute fresh — see the _CATALOG_REFS_MEMO_ENABLED note.
    global _CATALOG_REFS_MEMO_ENABLED
    _CATALOG_REFS_MEMO.clear()
    _CATALOG_REFS_MEMO_ENABLED = True
    seeds = _load_seeds_for_entity(entity_id)
    # Drop synthetic «catalog-overview» entries the parser sometimes
    # emits when a catalog index page (rather than a coin page) gets
    # processed as if it were a real entry. Their `nominal` field
    # carries page-title fragments like «- oversigt efter Galster» /
    # «overview of Y» — clearly not a numismatic denomination. The
    # seed file itself is left untouched (fix belongs in the parser,
    # tracked separately); we just skip them here so they don't
    # generate spurious low-confidence pairs against real coins.
    def _is_overview_page(c: dict) -> bool:
        nom = (c.get("nominal") or "").strip()
        if not nom:
            return False
        nom_lower = nom.lower()
        return (
            nom_lower.startswith("-")  # catalog-overview title prefix
            or "oversigt" in nom_lower
            or "overview" in nom_lower
        )
    pre_filter_count = len(seeds)
    seeds = [c for c in seeds if not _is_overview_page(c)]
    overview_dropped = pre_filter_count - len(seeds)

    # Cross-entity curator merges (pull-at-processing-time). `member_target`
    # maps a member id → the entity it was curator-declared to belong to.
    #   EXCLUDE: drop own-bucket seeds curator-routed to ANOTHER entity, so this
    #            entity doesn't also emit them as standalone unified entries.
    #   PULL IN: add foreign seeds curator-routed to THIS entity, so the
    #            force-union below + build_unified see them in one bucket.
    member_target = member_target or {}
    pull_groups = pull_groups or {}
    all_seeds_by_id = all_seeds_by_id or {}
    member_ie = member_ie or {}
    if member_target:
        seeds = [c for c in seeds
                 if member_target.get(c["id"], entity_id) == entity_id]
        present = {c["id"] for c in seeds}
        for mid, tgt in member_target.items():
            if tgt == entity_id and mid not in present and mid in all_seeds_by_id:
                seeds.append(all_seeds_by_id[mid])
                present.add(mid)
    # ids force-merged into THIS entity by a cross-entity decision (drives the
    # issuing_entity stamp on the resulting unified class).
    xentity_members_here: set[str] = {
        mid for grp in pull_groups.get(entity_id, []) for mid in grp}

    decisions = _load_decisions(entity_id)
    attributions = load_attributions(entity_id)
    attribution_hits: dict[int, list[str]] = {}

    # D33 reign index — built ONCE per entity from members that DO
    # carry an attested ruler. Used by `match_pair` to fill ruler=null
    # gaps when (and ONLY when) a coin's covered year(s) attest a
    # single ruler. Transition / co-regent years carry multi-element
    # sets and stay null per user direction («краще null ніж
    # неправдивий nonull»).
    reign_index = _build_reign_index(seeds, entity_id)
    _stamp_catalog_scope_rulers(seeds, reign_index)
    _CATALOG_REFS_MEMO.clear()

    seeds_by_id: dict[str, dict] = {c["id"]: c for c in seeds}
    uf = UnionFind()
    uf.isolated = _excluded_seed_ids() & set(seeds_by_id)
    # Ensure all ids are in uf so singleton classes show up.
    for cid in seeds_by_id:
        uf.find(cid)

    _thinned_here = build_thinned_index(seeds_by_id.values())

    def _expand_member(mid: str) -> list[str]:
        """Resolve a merge_decision member id to the real seed id(s) present.

        A Hede BARE id (e.g. `dk-hede-c4h112`) whose page the parser now splits
        into sub-letter entries (`c4h112a`, `c4h112b`) expands to those — the
        curator decision was made at the «whole Hede 112» level, so it applies
        to every sub-variant (force_union: they ARE one coin; no_merge: each
        sub-variant differs from the other-coin members). A genuinely-missing id
        resolves to `[]` so the caller warns + skips (never KeyError-crashes).
        Non-Hede ids (numista/ucoin/numismaster) have no alpha-suffix siblings,
        so this is a no-op identity for them.

        A member naming a specimen §9a thinning has since dropped resolves to
        the representative that absorbed it, via `_thinned_from`. This body
        delegates to `_expand_member_against` rather than repeating its rules:
        the two were separate copies until 2026-09-21, and when the thinned
        fallback was added to one of them, `validate_decisions` reported every
        member resolving while THIS closure still skipped them — the gate
        passing on a decision the merger silently dropped."""
        return _expand_member_against(mid, seeds_by_id, _thinned_here)

    # 1. Apply explicit no_merges first (curator decisions take precedence
    #    over any auto-rule). Expand each member; pair ONLY across distinct
    #    original members (never within one member's sub-letter expansion —
    #    112a/112b are sub-variants of one coin, not a curator no_merge pair).
    forced_no_merges: list[dict] = []
    for entry in decisions["no_merges"]:
        groups = []
        for m in (entry.get("members") or []):
            exp = _expand_member(m)
            if exp:
                groups.append(exp)
            else:
                print(f"  ⚠ no_merge member {m!r} absent from seed — skipped")
        for gi in range(len(groups)):
            for gj in range(gi + 1, len(groups)):
                for a in groups[gi]:
                    for b in groups[gj]:
                        uf.add_no_merge(a, b, explicit=True)
        forced_no_merges.append(entry)

    # 1b. Stamp `_year_demoted` on reign-window placeholder members named in
    #     `year_demote` (§CU curator-mute). `_union_year_ranges` holds these
    #     back to a last-resort pass so a member carrying the ruler's whole
    #     reign (rather than the coin's strike years) never widens the merged
    #     year. In-memory on the seed dicts (which ARE build_unified's
    #     `members`); the decision file re-applies it every run, so nothing is
    #     written to the seed YAML. `_expand_member` covers bare-Hede→sub-letter.
    for entry in decisions.get("year_demote", []):
        ids = entry.get("members") or (
            [entry["member_id"]] if entry.get("member_id") else [])
        for mid in ids:
            exp = _expand_member(mid)
            if not exp:
                print(f"  ⚠ year_demote member {mid!r} absent from seed — skipped")
                continue
            for sid in exp:
                seeds_by_id[sid]["_year_demoted"] = True

    # 1c. The same, without a decision, for every member whose year range IS
    #     its ruler's reign window (lib.ruler_reigns.is_reign_span) — KMM's
    #     «Hans 1483-1513», a Hede page that gives only «1670-1699». Curator
    #     direction 2026-10-19: the reign stays visible when it is all a class
    #     has, but any narrower date from another member wins. In-memory only,
    #     re-derived every run; a curator `year_demote` above says the same.
    for sid, s in seeds_by_id.items():
        if s.get("_year_demoted"):
            continue
        yr = s.get("year_ranges")
        if isinstance(yr, list) and len(yr) > 1:
            continue
        if isinstance(yr, list) and yr and isinstance(yr[0], (list, tuple)) and len(yr[0]) == 2:
            yf, yl = yr[0][0], yr[0][1]
        else:
            yf, yl = s.get("year_first"), s.get("year_last")
        # A span that contains the whole reign (KMM «1500-1599» for a
        # Frederik II coin) says no more than the reign does (curator
        # 2026-10-31, Hede f2h12: the century widened «1562, 1563»).
        _w0 = (_reign_window_placeholder(s.get("ruler"), s.get("issuing_entity"))
               if isinstance(yf, int) and isinstance(yl, int) and yf < yl else None)
        if (_is_reign_span(s.get("ruler"), s.get("issuing_entity"), yf, yl)
                or (_w0 and yf <= _w0[0] and yl >= _w0[1])):
            s["_year_demoted"] = True
            # The span is the SOURCE's own dating, even when it matches the
            # reign (KMM «1449-1480» for Christian I): record it as the
            # source's, so the page shows «(?)» with that source, not «[ ]»
            # as our reign inference (curator 2026-10-30). A seed whose builder
            # already called its year an inference keeps that entry.
            _ys = (s.get("uncertainty") or {}).get("year") or []
            if not any(e.get("kind") == "inferred" for e in _ys):
                _src = _source_label_from_id(sid)
                _unc_add_year(s, "museum" if _src == "kmk" else "span", _src)
            # The table's own window, so a class whose every member gives
            # only the reign shows the table's reign, not whichever accession
            # year a cataloguer chose (build_unified).
            # Hans only (curator 2026-10-20): other reigns keep the sources'
            # years until the table is checked per realm (Norway's Frederik I
            # from 1524, Frederik III's 1648/1649).
            _w = _reign_window_placeholder(s.get("ruler"), s.get("issuing_entity"))
            if _w and _w[0] == _HANS_REIGN_START:
                s["_year_reign_window"] = _w

    # 2. PRE-PASS: run matcher on every pair, register no_match pairs in
    #    union-find BEFORE attempting any union. This guarantees that
    #    transitive merges (A↔B, A↔C both confident, B↔C no_match) DO
    #    NOT silently override the B↔C no_match — union() refuses any
    #    cross-class merge that would put a no_merge pair in the same
    #    class.
    confident_pairs: list[dict] = []
    low_confidence: list[dict] = []
    ids = sorted(seeds_by_id)
    # PASS 1 (hot O(n²)): collect confident + low_confidence ONLY. The
    # no_match → no_merge registration is DEFERRED to PASS 2 below. Storing
    # every no_match pair (≈ all O(n²) pairs for a large entity — 89.7M for
    # danish_realm) would balloon UnionFind.no_merge to >10 GB and OOM-kill
    # the process (observed 2026-06-02). PASS 2 registers no_merge only WITHIN
    # confident-connected components, which is the complete set union() ever
    # consults (proof in the PASS 2 note), so the deferral is behaviour-
    # identical. Skipping explicit-curator no_merge pairs here mirrors the
    # original `can_union` guard: during the original loop `can_union` only
    # ever filtered EXPLICIT no_merges, because auto no_merges are added for
    # the SAME pair being processed and so never pre-block a not-yet-visited
    # pair (each pair is visited exactly once, i<j).
    _explicit = frozenset(uf.explicit_no_merge)
    # Candidate blocking (sound superset of all non-no_match pairs) — collapses
    # the O(n²) PASS-1 fan-out to shared-token pairs. MERGE_BLOCKING=0 disables
    # it (full O(n²) baseline) for the regression gate.
    _candidates = (_build_candidate_adjacency(ids, seeds_by_id, entity_id, reign_index)
                   if _MERGE_BLOCKING else None)
    global _SUBVAR_CLAIMS
    _SUBVAR_CLAIMS = _build_subvariant_claims(seeds_by_id, entity_id)
    _pass1_set_globals(ids, seeds_by_id, entity_id, reign_index, _explicit, _candidates)
    if len(ids) >= _PASS1_PARALLEL_THRESHOLD:
        # Parallel across worker processes. imap_unordered scrambles row
        # order, so we re-sort by (a_id, b_id) afterwards — which is exactly
        # the serial i<j iteration order (ids is sorted) → PASS 2 / 2b / union
        # receive byte-identical input.
        n_workers = max(1, (os.cpu_count() or 2) - 1)
        # FORK context (not the macOS-default spawn): the parent already set
        # the PASS-1 globals via _pass1_set_globals(...) above, and forked
        # workers inherit them through copy-on-write memory — so we pass NO
        # initializer/initargs. Spawn instead pickles `seeds_by_id` (13398
        # entries for danish_realm) to EVERY worker as initargs, which
        # deadlocked / was pathologically slow (workers idle at 0% CPU while
        # the pool stalled in setup — observed 2026-06-03). Fork inherits the
        # dict for free → no large-object pickling, no hang. macOS allows fork
        # for this pure-compute script (verified: fork-Pool smoke test passes).
        ctx = mp.get_context("fork")
        with ctx.Pool(n_workers) as pool:
            for conf, low in pool.imap_unordered(
                    _pass1_eval_i, range(len(ids)), chunksize=8):
                confident_pairs.extend(conf)
                low_confidence.extend(low)
        confident_pairs.sort(key=lambda p: (p["a"], p["b"]))
        low_confidence.sort(key=lambda p: (p["members"][0], p["members"][1]))
    else:
        for i in range(len(ids)):
            conf, low = _pass1_eval_i(i)
            confident_pairs.extend(conf)
            low_confidence.extend(low)
        # no_match → deferred to PASS 2 (within-component only)

    # 2a. Reign gate (curator 2026-11-03): a record dated only by its ruler's
    #     reign (`_year_demoted`) joins a class without a catalogue tie only
    #     when ONE type is on offer. Its partners are grouped by the tied /
    #     dated pairs; more than one group means the reign says nothing about
    #     which coin it is, and its untied pairs drop to low_confidence. Before
    #     this, whichever pair the union reached first decided (Hede Chr V 52,
    #     a reign-dated Dukat page, had 89 candidates and landed on KM 375).
    if _REIGN_GATE:
        _gated = [cp for cp in confident_pairs
                  if _reign_gate_blocks(seeds_by_id[cp["a"]], seeds_by_id[cp["b"]],
                                        cp["primary"], entity_id)]
        _gk = {(cp["a"], cp["b"]) for cp in _gated}
        _par: dict[str, str] = {}
        def _f(x):
            _par.setdefault(x, x)
            while _par[x] != x:
                _par[x] = _par[_par[x]]
                x = _par[x]
            return x
        for cp in confident_pairs:
            if (cp["a"], cp["b"]) not in _gk:
                _par[_f(cp["a"])] = _f(cp["b"])
        _offer: dict[str, set] = defaultdict(set)
        for cp in _gated:
            for d, o in ((cp["a"], cp["b"]), (cp["b"], cp["a"])):
                if seeds_by_id[d].get("_year_demoted"):
                    _offer[d].add(_f(o))
        # A type the record is tied to by catalogue counts as an offer too:
        # KMM «H 81» dated 1602-1648 must not join KM 123 (1631) on nominal
        # and reign alone when Hede 81 is on offer (curator 2026-11-03).
        for cp in confident_pairs:
            if (cp["a"], cp["b"]) in _gk:
                continue
            for d, o in ((cp["a"], cp["b"]), (cp["b"], cp["a"])):
                if d in _offer and (cp.get("primary") or {}).get("catalog") is True:
                    _offer[d].add(_f(o))
        _drop = set()
        for cp in _gated:
            if any(len(_offer[d]) > 1 for d in (cp["a"], cp["b"]) if d in _offer):
                _drop.add((cp["a"], cp["b"]))
                low_confidence.append({"members": [cp["a"], cp["b"]],
                                       "primary": cp["primary"],
                                       "fallback": cp["fallback"],
                                       "why": ["REIGN_GATE: reign-span year, no catalogue tie, "
                                               "more than one candidate type"]})
        confident_pairs = [cp for cp in confident_pairs
                           if (cp["a"], cp["b"]) not in _drop]
        print(f"  REIGN_GATE: {len(_gated)} untied reign pairs, {len(_drop)} held back")

    # 2a'. Untied-edge gate (curator 2026-11-12). An edge with no catalogue
    #      tie (primary catalog not True: metal + nominal + ruler + year
    #      alone) says only «the same kind of coin». When a record's confident
    #      partners are themselves of different types — two partners whose
    #      type-level index has different bases (Hede 87 against Hede 95,
    #      KM 186 against KM 194) — the untied edge cannot tell which of them
    #      it belongs to, and greedy union would let it chain the two types
    #      together; a curator force merge then clears the no_merges between
    #      them. Such a record keeps its tied edges; its untied ones drop to
    #      low_confidence. Same idea as the reign gate, for every untied edge.
    if _UNTIED_GATE:
        _partners: dict[str, set] = defaultdict(set)
        for cp in confident_pairs:
            _partners[cp["a"]].add(cp["b"])
            _partners[cp["b"]].add(cp["a"])
        _ambig_memo: dict[str, bool] = {}

        def _ambiguous(d: str) -> bool:
            if d not in _ambig_memo:
                sig: dict[str, set] = defaultdict(set)
                for _p in _partners[d]:
                    for _k, _v in _catalog_refs(seeds_by_id[_p], entity_id).items():
                        if (_k.split("/", 1)[0] in _SUB_VARIANT_REFS
                                or _k in ("hede_volume", "others", "numista")):
                            continue
                        _bs = _tl_bases(_v)
                        if _bs:
                            sig[_k].add(frozenset(_bs))
                _amb = False
                for _fs in sig.values():
                    _fs = list(_fs)
                    if any(not (_fs[i] & _fs[j]) for i in range(len(_fs))
                           for j in range(i + 1, len(_fs))):
                        _amb = True
                        break
                _ambig_memo[d] = _amb
            return _ambig_memo[d]

        _udrop = set()
        for cp in confident_pairs:
            if (cp.get("primary") or {}).get("catalog") is True:
                continue
            if _ambiguous(cp["a"]) or _ambiguous(cp["b"]):
                _udrop.add((cp["a"], cp["b"]))
                low_confidence.append({"members": [cp["a"], cp["b"]],
                                       "primary": cp["primary"],
                                       "fallback": cp["fallback"],
                                       "why": ["UNTIED_GATE: no catalogue tie, and the "
                                               "record's partners differ in type-level base"]})
        confident_pairs = [cp for cp in confident_pairs
                           if (cp["a"], cp["b"]) not in _udrop]
        print(f"  UNTIED_GATE: {len(_udrop)} untied pairs held back")

    # 2b. POST-PRE-PASS: Single-candidate promotion for null primary
    # signals (`ruler`, `nominal`).
    #
    # When a coin's `ruler` is null AND its D33 reign-index inference
    # also returns None (single-year-on-transition like 1648 or 1670),
    # OR its `nominal` is null (parser-gap on Galster / Bruun / etc.),
    # `match_pair` leaves the pair as low_confidence even though the
    # other side carries an attested value — primary_true stalls at 2.
    # To recover safely without inviting cross-reign / cross-type
    # mismerges, scan the low_confidence pairs FOR EACH null-attribute
    # coin and check whether every cross-source candidate attests THE
    # SAME value for that field. When the candidate set's union is
    # exactly one, promote ALL of that coin's low_confidence pairs to
    # confident — the other side has uniquely identified the missing
    # attribute. When the union has >1 distinct values (e.g. a 1648
    # 1/4 Speciedaler with both CHR IV and FR III Hede candidates),
    # it's genuinely ambiguous and stays low_confidence for curator
    # review.
    def _attested_value(coin: dict, field: str) -> str | None:
        if field == "ruler":
            return _attestation_ruler(coin)
        if field == "nominal":
            return _normalise_nominal(coin.get("nominal")) or None
        return None

    def _coin_self_value(coin: dict, field: str) -> str | None:
        if field == "ruler":
            return _normalise_ruler(coin.get("ruler")) or None
        if field == "nominal":
            return _normalise_nominal(coin.get("nominal")) or None
        return None

    pairs_to_promote: dict[tuple[str, str], dict] = {}
    null_attribute_coins: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for lcp in low_confidence:
        a_id, b_id = lcp["members"]
        if _REIGN_GATE and _reign_gate_blocks(
                seeds_by_id[a_id], seeds_by_id[b_id], lcp["primary"], entity_id):
            continue
        for field in ("ruler", "nominal"):
            # The pair must be at the «one null one attested» pattern
            # for this specific field — primary[field] is None in the
            # matcher's output.
            if lcp["primary"].get(field) is not False and lcp["primary"].get(field) is not True:
                # field is None (or absent) on the pair
                for null_side, attested_side in [(a_id, b_id), (b_id, a_id)]:
                    if _coin_self_value(seeds_by_id[null_side], field):
                        continue
                    # For ruler: skip if the index would have inferred it
                    # (those would already be confident). For nominal:
                    # no inference path, all genuine nulls qualify.
                    if field == "ruler" and _infer_ruler(seeds_by_id[null_side], reign_index):
                        continue
                    attested = _attested_value(seeds_by_id[attested_side], field)
                    if not attested:
                        continue
                    null_attribute_coins[(null_side, field)].append({
                        "pair": lcp,
                        "attested_value": attested,
                    })
                    break

    def _coin_weight(coin: dict) -> float | None:
        w = coin.get("weight_rough_g")
        if isinstance(w, (int, float)):
            return float(w)
        if isinstance(w, list):
            for item in w:
                if isinstance(item, dict) and isinstance(item.get("value"), (int, float)):
                    return float(item["value"])
        return None

    for (null_id, field), candidates in null_attribute_coins.items():
        values_attested = {c["attested_value"] for c in candidates}
        winning_candidates = candidates
        winning_value = None

        if len(values_attested) == 1:
            # Unique attested value across all candidates — promote all.
            winning_value = next(iter(values_attested))
        else:
            # Multiple distinct attested values for this null field.
            # Weight tie-breaker: if the null-coin has a recorded weight
            # AND exactly ONE candidate's weight matches within ±2%, the
            # weight uniquely identifies the matching type — promote ONLY
            # that pair, leave the others as low_confidence. Same-weight
            # across different nominals is essentially impossible in
            # numismatic practice (1 Gulden ≈ 30g, ½ Gulden ≈ 15g — the
            # weight IS the denomination signature).
            null_coin = seeds_by_id.get(null_id)
            if null_coin is None:
                continue
            null_weight = _coin_weight(null_coin)
            if null_weight is None or null_weight <= 0:
                continue
            weight_matched = []
            for c in candidates:
                other_id = next(
                    iid for iid in c["pair"]["members"] if iid != null_id
                )
                other_coin = seeds_by_id.get(other_id)
                if other_coin is None:
                    continue
                ow = _coin_weight(other_coin)
                if ow is None or ow <= 0:
                    continue
                if abs(ow - null_weight) / null_weight < 0.02:
                    weight_matched.append(c)
            if len(weight_matched) != 1:
                continue
            winning_candidates = weight_matched
            winning_value = weight_matched[0]["attested_value"]

        for c in winning_candidates:
            a_id, b_id = c["pair"]["members"]
            key = (a_id, b_id)
            if key not in pairs_to_promote:
                primary = dict(c["pair"]["primary"])
                primary[field] = True
                why_lines = list(c["pair"]["why"])
                if len(values_attested) == 1:
                    why_lines.append(
                        f"promoted: single cross-source candidate's {field} attestation is consistent ({winning_value!r})"
                    )
                else:
                    why_lines.append(
                        f"promoted: weight tie-breaker uniquely selects {field}={winning_value!r} (weight {null_weight} ± 2 %)"
                    )
                pairs_to_promote[key] = {
                    "a": a_id, "b": b_id,
                    "primary": primary,
                    "fallback": c["pair"]["fallback"],
                    "why": why_lines,
                }
            else:
                pairs_to_promote[key]["primary"][field] = True
                if len(values_attested) == 1:
                    pairs_to_promote[key]["why"].append(
                        f"promoted: single cross-source candidate's {field} attestation is consistent ({winning_value!r})"
                    )
                else:
                    pairs_to_promote[key]["why"].append(
                        f"promoted: weight tie-breaker uniquely selects {field}={winning_value!r} (weight {null_weight} ± 2 %)"
                    )

    if pairs_to_promote:
        promoted_keys = set(pairs_to_promote.keys())
        confident_pairs.extend(pairs_to_promote.values())
        low_confidence = [
            lcp for lcp in low_confidence
            if tuple(lcp["members"]) not in promoted_keys
        ]

    # PASS 2: register auto no_merge ONLY within confident-connected
    # components. union() (step 3) consults UnionFind.no_merge solely in its
    # cross-class check (members of class rx × members of class ry) — and
    # classes are built EXCLUSIVELY by unioning confident_pairs. Hence every
    # pair union() ever tests lies within ONE confident-connected component;
    # no_match pairs spanning two different components are never consulted, so
    # omitting them changes no merge outcome while bounding the no_merge set
    # to Σ(component²) (≈0.5 % of O(n²) — 42 k vs 7.6 M on danish_norway).
    # Tentative components are built from confident_pairs INCLUDING the §2b
    # promotions appended just above; the component UF here is a throwaway for
    # grouping only — the real unions run in step 3. (The `can_union` guard
    # skips pairs already carrying an EXPLICIT curator no_merge.)
    _comp_parent: dict[str, str] = {}

    def _cfind(x: str) -> str:
        _comp_parent.setdefault(x, x)
        while _comp_parent[x] != x:
            _comp_parent[x] = _comp_parent[_comp_parent[x]]
            x = _comp_parent[x]
        return x

    def _cunion(a: str, b: str) -> None:
        ra, rb = _cfind(a), _cfind(b)
        if ra != rb:
            lo, hi = (ra, rb) if ra < rb else (rb, ra)
            _comp_parent[hi] = lo

    for cp in confident_pairs:
        _cunion(cp["a"], cp["b"])
    _components: dict[str, list[str]] = defaultdict(list)
    for cid in _comp_parent:
        _components[_cfind(cid)].append(cid)
    # The verdicts are computed by _pass2_no_merges (in worker processes for a
    # large entity) and registered here in the serial (component, i<j) order.
    for _a, _b in _pass2_no_merges(_components.values(), uf, seeds_by_id,
                                   entity_id, reign_index):
        uf.add_no_merge(_a, _b)

    # 3. Apply confident auto-merges. union() refuses any merge that would
    #    create a class containing a no_match pair. Run this BEFORE curator
    #    forced-merges so every equivalence class is fully formed first —
    #    force_union (step 4) then clears auto no_merges between the two
    #    COMPLETE classes, so a curator merge of e.g. a Hede-156 type pulls
    #    in all its KM-15 siblings even though they each carry an auto
    #    no_merge against the KM-20 variant being merged in.
    confident_merges: list[dict] = []
    transitivity_blocks: list[dict] = []
    # A seed the curator has placed (a member of a curator merge, regular or
    # cross-entity) is what the curator said it is. An auto edge from it to a
    # record whose type-level index contradicts another member of that
    # curator group must not attach the record: step 4's force_union would
    # then pull it in, clearing the auto no_merges that keep it apart
    # (curator 2026-11-12 — a KMM «1 Mark» with no Hede, curated into Hede 9B,
    # had dragged Hede 14B in through a nominal + ruler + year edge).
    _cur_group: dict[str, int] = {}
    _cur_members: list[list[str]] = []
    for _e in list(decisions["merges"]) + [{"members": g} for g in pull_groups.get(entity_id, [])]:
        _ms = [x for m in (_e.get("members") or []) for x in (_expand_member(m) or [m])
               if x in seeds_by_id]
        if len(_ms) < 2:
            continue
        for _x in _ms:
            _cur_group.setdefault(_x, len(_cur_members))
        _cur_members.append(_ms)
    _cur_refs: dict[str, dict] = {}

    def _crefs(x):
        if x not in _cur_refs:
            _cur_refs[x] = _catalog_refs(seeds_by_id[x], entity_id)
        return _cur_refs[x]

    def _hitchhiker(cp) -> bool:
        a, b = cp["a"], cp["b"]
        ga, gb = _cur_group.get(a), _cur_group.get(b)
        if ga == gb:
            return False
        for g, other in ((ga, b), (gb, a)):
            if g is None:
                continue
            ro = _crefs(other)
            if not any(_type_level_conflict(ro, _crefs(m)) for m in _cur_members[g]):
                continue
            # A record that shares a type-level base with the group (Hede 67
            # with KM 157 against the group's Hede 67 with KM 167) is a
            # §9.4 sub-variant the curator group unifies, not a hitchhiker.
            if any(_shares_load_base(ro, _crefs(m)) for m in _cur_members[g]):
                continue
            return True
        return False

    # SHM Stockholm, half of it hoard coins: a record without a number of its
    # own (none, or one the museum leaves open) has only issuer, denomination
    # and dating in common with others, and that is no identity (§9.4). It
    # stays alone until a curator merge places it (2026-12-02).
    # Nor does a numbered one take in a numberless record of another source.
    def _shm_without_number(a, b) -> bool:
        return ((a.startswith("shm-") or b.startswith("shm-"))
                and not set(_crefs(a)) & set(_crefs(b)))

    _hh = 0
    for cp in confident_pairs:
        if _shm_without_number(cp["a"], cp["b"]):
            continue
        if _cur_group and _hitchhiker(cp):
            _hh += 1
            continue
        ok, blocking = uf.union(cp["a"], cp["b"])
        if ok:
            confident_merges.append({
                "members": [cp["a"], cp["b"]],
                "primary": cp["primary"],
                "fallback": cp["fallback"],
            })
        elif blocking:
            transitivity_blocks.append({
                "would_merge": [cp["a"], cp["b"]],
                "blocked_by_no_match": sorted(blocking),
            })

    if _hh:
        print(f"  curator-placed: {_hh} auto edge(s) refused (type-level conflict with the curator group)")

    # 3b. Hede-base rule (see `_HEDE_BASE_RULE`): join whole compatible
    #     groups of classes sharing a ruler-scoped Hede base. force_union, so
    #     the matcher's year / weight no_match opinions between sub-variants
    #     are cleared — only an explicit curator no_merges stops it, and the
    #     group check refuses those before any link is made.
    hede_base_joined: list[list[str]] = []
    hede_base_refused: list[dict] = []
    hede_base_split: list[list[str]] = []
    if _HEDE_BASE_RULE:
        _hb_groups, _hb_info = _hede_base_groups(uf, seeds_by_id, entity_id)
        for _g in _hb_groups:
            _eq: list[str] = []
            _why = _hede_base_conflicts(_g, _hb_info, uf, _eq)
            if _eq and not _why and os.environ.get("HEDE_BASE_EQUIV_LOG"):
                print(f"    equiv-joined {_g[:3]}{'…' if len(_g) > 3 else ''}: {'; '.join(sorted(set(_eq)))}")
            if _why:
                # A group refused on metal: classes of one Hede base in
                # different metals are different coins (a gold strike from
                # the silver dies), but the classes of ONE metal among them
                # are still sub-variants of one coin. Split by metal and try
                # each part on its own; a part with any conflict of its own
                # (nominal, curator no_merges, several bases) stays refused.
                _parts: dict = defaultdict(list)
                for _r in _g:
                    _parts[_hb_info[_r]["metal"]].append(_r)
                _split = (len(_parts) > 1
                          and any(w.startswith("metal ") for w in _why))
                if _split:
                    for _p in _parts.values():
                        if len(_p) < 2:
                            continue
                        _pwhy = _hede_base_conflicts(_p, _hb_info, uf)
                        if _pwhy:
                            continue
                        for _r in _p[1:]:
                            uf.force_union(_p[0], _r)
                        hede_base_joined.append(_p)
                        hede_base_split.append(_p)
                hede_base_refused.append({"classes": _g, "why": _why})
                continue
            for _r in _g[1:]:
                uf.force_union(_g[0], _r)
            hede_base_joined.append(_g)
    # 4. Apply explicit curator merges LAST via force_union: a curator merge
    #    outranks the heuristic matcher, so auto no_merges between the member
    #    classes are CLEARED; only an EXPLICIT curator no_merge can block it
    #    (genuine curator contradiction → warn, leave separate).
    forced_merges: list[dict] = []
    for entry in decisions["merges"]:
        expanded: list[str] = []
        for m in (entry.get("members") or []):
            exp = _expand_member(m)
            if exp:
                expanded.extend(exp)
            else:
                print(f"  ⚠ merge member {m!r} absent from seed — skipped")
        # union every expanded id into one class (a curator bare-Hede merge
        # implies its sub-letters are the same coin → they join the class too).
        for i in range(1, len(expanded)):
            ok, conflict = uf.force_union(expanded[0], expanded[i])
            if not ok:
                print(f"  ⚠ forced merge {expanded[0]} + {expanded[i]} "
                      f"conflicts with explicit no_merge {sorted(conflict)} "
                      f"— left separate")
        forced_merges.append(entry)

    # 4b. Cross-entity curator merges. The members were pulled into this
    #     entity's `seeds_by_id` above, so the union is the same force_union
    #     path as a regular merge — it just spans coins whose home buckets
    #     differ. The resulting unified class is stamped issuing_entity=this
    #     entity in the build loop below.
    for grp in pull_groups.get(entity_id, []):
        present = [m for m in grp if m in seeds_by_id]
        for i in range(1, len(present)):
            ok, conflict = uf.force_union(present[0], present[i])
            if not ok:
                print(f"  ⚠ cross-entity merge {present[0]} + {present[i]} "
                      f"conflicts with explicit no_merge {sorted(conflict)} "
                      f"— left separate")
        if len(present) >= 2:
            forced_merges.append({"members": present, "cross_entity": True})

    # 4c. Curator groups extend over shared bases (curator 2026-11-12). A
    #     curator merge names a few seeds of a type («Hede 105 is ONE type»:
    #     105A + one ucoin record), and force_union clears the auto no_merges
    #     only between the classes those seeds sit in. Whether the rest of the
    #     type comes along then depends on which auto class each named seed
    #     happened to land in — the base-tier rule, by joining 105A to its
    #     ucoin partner earlier, made that force a no-op and left 105B with
    #     KM 60 apart. So: a confident pair refused only by AUTO no_merges,
    #     one side in a curator group's class, the two sides sharing a Hede /
    #     Galster / scoped-KM base with no different Hede or Galster base, is
    #     joined with the same force. Explicit no_merges still refuse it.
    _THIN = {frozenset({"silver", "billon"}), frozenset({"copper", "bronze"})}

    def _classes_clash(xs, ys) -> bool:
        """A force join must not bring two members together that are plainly
        different coins: both metals attested and different (beyond the
        silver / billon, copper / bronze thin line), different Hede or
        Galster bases, or nominals that are not one denomination."""
        for x in xs:
            cx = seeds_by_id[x]
            for y in ys:
                cy = seeds_by_id[y]
                mx, my = cx.get("metal"), cy.get("metal")
                if (mx and my and mx != my and cx.get("metal_verified")
                        and cy.get("metal_verified")
                        and frozenset({mx, my}) not in _THIN):
                    return True
                if _page_base_conflict(_crefs(x), _crefs(y)):
                    return True
                if (cx.get("nominal") and cy.get("nominal")
                        and not _base_tier_nominal_ok(cx, cy)):
                    return True
        return False

    if _cur_group:
        _cur_roots = lambda: {uf.find(m) for ms in _cur_members for m in ms}
        for _pass in range(5):
            _roots = _cur_roots()
            _joined = 0
            for _tb in transitivity_blocks:
                _a, _b = _tb["would_merge"]
                _ra, _rb = uf.find(_a), uf.find(_b)
                if _ra == _rb or not (_ra in _roots or _rb in _roots):
                    continue
                _fa, _fb = _crefs(_a), _crefs(_b)
                if not _shares_load_base(_fa, _fb) or _page_base_conflict(_fa, _fb):
                    continue
                if _classes_clash(uf._class_members(_ra), uf._class_members(_rb)):
                    continue
                _ok, _ = uf.force_union(_a, _b)
                if _ok:
                    _joined += 1
                    _roots = _cur_roots()
            if not _joined:
                break
            print(f"  curator-group extension pass {_pass + 1}: {_joined} join(s)")

    # 4d. SHM hoard coins of a type join it on the number alone (curator
    #     2026-12-02: «most should land in the existing entries»). The matcher
    #     keeps some apart — worn or broken pieces on weight, reign datings on
    #     the year. A class of SHM records only, all of one ruler-scoped
    #     Galster base, joins the class of other sources that has it (of
    #     several, the one with danskmoent's Galster page), unless the metals
    #     contradict or no denomination of the two classes is the same. The museum's contradictions
    #     («Galster 31», Hans, under Christian I) share no ruler-scoped base
    #     and stay apart.
    _type_class: dict[str, set[str]] = defaultdict(set)
    _shm_only: dict[str, list[str]] = {}
    for _r in {uf.find(x) for x in seeds_by_id if x.startswith("shm-")}:
        _ms = sorted(uf._class_members(_r))
        if all(m.startswith("shm-") for m in _ms):
            _shm_only[_r] = _ms
    if _shm_only:
        for _x in seeds_by_id:
            if not _x.startswith("shm-"):
                for _b in _galster_bases(_crefs(_x)):
                    _type_class[_b].add(uf.find(_x))
        _sj = 0
        for _r, _ms in sorted(_shm_only.items()):
            _bases = {b for m in _ms for b in _galster_bases(_crefs(m))}
            if len(_bases) != 1:
                continue
            _hosts = {uf.find(h) for h in _type_class.get(next(iter(_bases)), ())}
            # two issues of one number in different metals (Galster 5, billon
            # and copper): only the one whose metal the records can have
            _own = {_metal_group(seeds_by_id[m]["metal"]) for m in _ms
                    if seeds_by_id[m].get("metal") and seeds_by_id[m].get("metal_verified")}
            if len(_hosts) > 1 and len(_own) == 1:
                _hosts = {h for h in _hosts
                          if {_metal_group(seeds_by_id[m]["metal"])
                              for m in uf._class_members(h)
                              if seeds_by_id[m].get("metal")
                              and seeds_by_id[m].get("metal_verified")} <= _own}
            if len(_hosts) > 1:
                _hosts = {h for h in _hosts if any(
                    m.startswith("dk-galster-") for m in uf._class_members(h))}
            if len(_hosts) != 1:
                continue
            _h = next(iter(_hosts))
            _cs = [seeds_by_id[m] for m in _ms]
            _ch = [seeds_by_id[m] for m in uf._class_members(_h)]
            _mets = {"silver" if c["metal"] in _SILVER_BILLON else c["metal"]
                     for c in _cs + _ch if c.get("metal") and c.get("metal_verified")}
            if len(_mets) > 1 or not any(
                    _base_tier_nominal_ok(x, y) for x in _cs for y in _ch
                    if x.get("nominal") and y.get("nominal")):
                continue
            _sj += bool(uf.force_union(_ms[0], _h)[0])
        print(f"  SHM: {_sj} of {len(_shm_only)} class(es) joined their type by Galster number")

    # 3c. Report the Hede-base result only now: a group the curator merges
    #     above have joined anyway is no refusal (curator 2026-11-07).
    if _HEDE_BASE_RULE:
        hede_base_refused = [
            _rf for _rf in hede_base_refused
            if len({uf.find(r) for r in _rf["classes"]}) > 1]
        if _hb_groups:
            print(f"  HEDE_BASE: {len(hede_base_joined)} groups joined "
                  f"({sum(len(g) for g in hede_base_joined)} classes), "
                  f"{len(hede_base_refused)} refused")
            for _p in hede_base_split:
                print(f"    joined within one metal {_p[:3]}{'…' if len(_p) > 3 else ''}")
            _dump = os.environ.get("HEDE_BASE_DUMP")
            if _dump:
                import json as _json
                with open(_dump, "a") as _fh:
                    if os.environ.get("HEDE_BASE_DUMP_JOINED"):
                        for _jg in hede_base_joined:
                            _fh.write(_json.dumps({
                                "entity": entity_id, "joined": True,
                                "classes": {r: [
                                    {"id": m, "nominal": (seeds_by_id.get(m) or {}).get("nominal"),
                                     "metal": (seeds_by_id.get(m) or {}).get("metal"),
                                     "metal_verified": (seeds_by_id.get(m) or {}).get("metal_verified")}
                                    for m in uf._class_members(uf.find(r))] for r in _jg},
                            }, ensure_ascii=False, default=str) + "\n")
                    for _rf in hede_base_refused:
                        _fh.write(_json.dumps({
                            "entity": entity_id, "why": _rf["why"],
                            "classes": {r: [
                                {"id": m, "nominal": (seeds_by_id.get(m) or {}).get("nominal"),
                                 "hede": {k: v for k, v in _catalog_refs(seeds_by_id.get(m) or {}, entity_id).items()
                                          if k.startswith("hede/")}}
                                for m in uf._class_members(uf.find(r))] for r in _rf["classes"]},
                        }, ensure_ascii=False, default=str) + "\n")
            for _rf in hede_base_refused:
                print(f"    refused {_rf['classes'][:3]}{'…' if len(_rf['classes']) > 3 else ''}: "
                      f"{'; '.join(_rf['why'][:3])}")


    # 4. Build unified entries from equivalence classes
    classes = uf.classes()
    _explain_pairs(entity_id, classes, confident_pairs, seeds_by_id, reign_index)
    unified_entries: list[dict] = []
    merge_conflicts: list[dict] = []  # data-loss visibility: per-unified conflicts
    for class_root, member_ids in sorted(classes.items()):
        member_coins = [seeds_by_id[mid] for mid in sorted(member_ids)]
        unified_id = _unified_id_for_class(member_coins)
        unified, conflicts = build_unified(_shm_yields(member_coins), unified_id, entity_id)
        for _ai, _attr in enumerate(attributions):
            if _attribution_matches(_attr, member_coins, entity_id):
                apply_attribution(unified, _attr)
                attribution_hits.setdefault(_ai, []).append(unified_id)
        # Cross-entity stamp: a class containing a member curator-pulled into
        # this entity is a real coin of this jurisdiction. Derive its
        # issuing_entity from the merged MINT (the circulation signal) rather
        # than scalar-stamping `entity_id` — so a joint-mint coin (e.g. KM 631
        # struck Altona+Kopenhagen) keeps its full VALUE
        # `[danish_realm, royal_holstein]` and homes to the overlap file
        # `royal_holstein.yml` (visible on both pages via Pass 1), instead of
        # collapsing to scalar `danish_realm` and hiding from SH except via
        # the fragile Pass-2 intersection. `entity_id` is the fallback when the
        # merged coin has no resolvable mint (preserves the curator's pull
        # target so we never drop the class to `_unclassified`).
        #
        # When the mint resolves to an entity that does NOT include the pull
        # target, the two signals disagree — occupation coinage: struck in
        # jurisdiction B's mint town, issued in jurisdiction A's name (Christian
        # IV's 1627 Wolfenbüttel Ducat, `dk-bruun-5528` + `kmk-290902`). That is
        # a DUAL HOME, not a relocation: replacing the curator's pull target
        # with the mint's entity both contradicts the pull and violates the I1
        # home-file invariant (the class is written to the target's file while
        # claiming to belong elsewhere). Union the two so the coin surfaces on
        # both pages and homes to the alphabetically-first file, matching the
        # dual-home the Bruun builder's `_ENTITY_PIN` already gives this coin's
        # siblings (the 1627 Wolfenbüttel Speciedaler, commit f48f73e).
        if xentity_members_here & set(member_ids):
            # Curator `issuing_entity` override on the cross-entity decision
            # (member_ie) wins over the mint-derived stamp — for the case where
            # the mint town alone cannot disambiguate the issuer and the curator
            # resolves it by ruler (c3h15: royal Christian III Schleswig issue,
            # Schleswig-town mint at 1546 would otherwise pull in gottorp_duchy).
            _ie_ovr = next((member_ie[m] for m in member_ids if m in member_ie),
                           None)
            if _ie_ovr is not None:
                unified["issuing_entity"] = _ie_ovr
            else:
                unified["issuing_entity"] = _xentity_issuing_entity(
                    classify_mint_to_entity(
                        unified.get("mint"), year=unified.get("year_first")),
                    entity_id)
        unified_entries.append(unified)
        if conflicts and len(member_coins) > 1:
            merge_conflicts.append({
                "unified_id": unified_id,
                "members": sorted(member_ids),
                # Convert tuples → dicts so yaml.safe_load can read them back
                "field_conflicts": [
                    {"field": f, "top_authority_value": t, "other_value": o}
                    for (f, t, o) in conflicts
                ],
            })

    # An attribution must name exactly one class: none (its catalogue number
    # left the data) or several (the type is split) is reported, never applied
    # silently to the wrong coin.
    for _ai, _attr in enumerate(attributions):
        _hits = attribution_hits.get(_ai, [])
        if len(_hits) != 1:
            print(f"  ⚠ ATTRIBUTION-{'MISS' if not _hits else 'AMBIGUOUS'} "
                  f"{entity_id} attributions[{_ai}] type={_attr.get('type')} → {_hits}")

    # Deterministic order
    unified_entries.sort(key=lambda u: u["id"])

    return {
        "entity_id": entity_id,
        "seeds_count": len(seeds),
        "unified_entries": unified_entries,
        "unified_count": len(unified_entries),
        "confident_merges": confident_merges,
        "low_confidence_pairs": low_confidence,
        "forced_merges": forced_merges,
        "forced_no_merges": forced_no_merges,
        "merge_conflicts": merge_conflicts,
        "transitivity_blocks": transitivity_blocks,
    }


# ---------------------------------------------------------------------------
# Output writers
# ---------------------------------------------------------------------------


def _recognise_classes(results: dict[str, dict], all_seeds_by_id: dict[str, dict]):
    """D49: map every emitted class to its registry record and stamp the
    unified entries. Returns (registry, {(entity, specimens): class id}).

    Membership is counted in SPECIMENS (seeds ∪ `_thinned_from`), so a §9a
    fold re-cut does not move a class's identity. `label` keeps the
    `unified-<head>` name — the render reads it where it used to parse `id`."""
    from lib.class_registry import (Registry, rep_to_dead_index, specimens_of)
    rep_dead = rep_to_dead_index(all_seeds_by_id.values())
    registry = Registry.load_all()
    # A seed excluded from the render (`scope: member`, undocumented stub) is
    # isolated as a singleton; it claims a class identity by itself only, not
    # with the specimens §9a thinning folded into it, and only after every
    # live class (`weak`). Otherwise a thinned KMM
    # representative excluded from a class outweighs the class it left and
    # walks off with its id (2026-10-26: c-5be595df, Galster 23, went to the
    # excluded kmk-643061 and the class's assignment with it).
    excluded = _excluded_seed_ids()

    def _spec(u: dict) -> frozenset:
        members = u.get("composed_of") or []
        if members and all(m in excluded for m in members):
            return frozenset(members)
        return specimens_of(members, rep_dead)

    def _weak(u: dict) -> bool:
        members = u.get("composed_of") or []
        return bool(members) and all(m in excluded for m in members)

    parts: dict[str, list[tuple[frozenset, str]]] = {}
    weak: set[tuple[str, frozenset]] = set()
    for ent, r in results.items():
        parts[ent] = [(_spec(u), u["id"]) for u in r["unified_entries"]]
        weak |= {(ent, _spec(u)) for u in r["unified_entries"] if _weak(u)}
    # An all-excluded class yields an old id to any live class that shares it,
    # even on a tie (2026-10-26: kmk-290997 lost its final when the excluded
    # kmk-290995 kept the id of their old three-member class).
    assigned = registry.inherit(parts, weak=weak)
    stats = Counter()
    for ent, r in results.items():
        stamped = []
        for u in r["unified_entries"]:
            cid = assigned[(ent, _spec(u))]
            rec = registry.records[cid]
            stats["new" if rec.created == date.today().isoformat() and rec.legacy_id is None
                  else "inherited"] += 1
            # D49 stage 3: the class id IS the unified id; the name the class
            # was given by its composition stays as `label`.
            stamped.append({"id": cid, "class_id": cid, "label": u["id"],
                            **{k: v for k, v in u.items() if k != "id"}})
        # Deterministic, human-readable order: by the name, not the hash.
        stamped.sort(key=lambda u: (u["label"], u["id"]))
        r["unified_entries"] = stamped
    retired = sum(1 for rec in registry.records.values()
                  if rec.status != "active" and rec.retired == date.today().isoformat())
    print(f"  class registry: {stats['inherited']} inherited, {stats['new']} new, "
          f"{retired} retired today; shards touched: "
          f"{', '.join(sorted(registry.touched)) or 'none'}\n")
    return registry, assigned


def _emit_unified_yaml(entity_id: str, unified_entries: list[dict],
                       seeds_count: int) -> str:
    payload = {
        "id": entity_id,
        "generated_at": None,  # placeholder — resolved below
        "coins": unified_entries,
    }
    # Content-stable timestamp: reuse the prior `generated_at` when the coins
    # payload is unchanged, so a no-op merger re-run leaves this committed file
    # byte-identical instead of a daily one-line churn (`generated_at` is
    # informational — nothing branches on it). See lib/gen_stamp.py.
    existing = None
    _existing_text = None
    _existing_path = V2_SEED_UNIFIED / f"{entity_id}.yml"
    if _existing_path.exists():
        try:
            _existing_text = _existing_path.read_text(encoding="utf-8")
            existing = _fast_load(_existing_text)
        except Exception:
            existing = None
    stamp = resolve_generated_at(payload, existing)
    payload["generated_at"] = stamp
    header = (
        f"# V2 seed_unified for political entity `{entity_id}`.\n"
        f"# Generated {stamp} by scripts/maintenance/merge_seeds_cross_source.py\n"
        f"# from data/v2/seed/<source>/{entity_id}.yml across all sources.\n"
        f"#\n"
        f"# Input: {seeds_count} per-source seed entries.\n"
        f"# Output: {len(unified_entries)} unified entries (one per physical coin).\n"
        f"#\n"
        f"# Each unified entry's `composed_of` lists the per-source seeds\n"
        f"# it absorbed via the §5.2 match hierarchy. `weight_rough_g[]`,\n"
        f"# `fineness[]`, `diameter_mm[]` are multi-source lists preserving\n"
        f"# every reading per CLAUDE.md §9a. `sources[]` is the union.\n\n"
    )
    # Unchanged content → the file as it is: the ruamel dump was ~20 s of a
    # Denmark-page merge that changed nothing (2026-10-24). Only an exact
    # match of the loaded data and of the header skips it.
    if (existing is not None and _existing_text is not None
            and _existing_text.startswith(header)
            and existing.get("generated_at") == stamp
            and existing.get("id") == entity_id
            and existing.get("coins") == unified_entries):
        return _existing_text
    # Canonical ruamel width=200/offset=2 (unified 2026-07, see lib/yaml_io).
    return header + dump_v2_canonical(payload)


def _write_departed(entity_id: str, unified_entries: list[dict]) -> None:
    """Before overwriting seed_unified, record the seeds that LEFT a class
    which kept its id: `match_uncertainty/<entity>.departed.json`,
    {class id: [departed seed ids]}. Absorb removes what they alone contributed
    to the host final (`_surgical_decontaminate`). Without it the final kept a
    departed seed's indices — Hede 87 still showed KM 192.x after the KM 192
    records moved to Hede 91 (2026-10-19). Gitignored like the rest of
    match_uncertainty: it describes one merge → absorb run.

    (Until D49 stage 4 this also wrote `prev_classes.json`, the map a RENAMED
    class's classification was inherited through; class ids are stable now,
    so nothing renames and the map was always empty.)"""
    import json
    path = V2_SEED_UNIFIED / f"{entity_id}.yml"
    old = (_fast_load(path.read_text(encoding="utf-8")) or {}) if path.exists() else {}
    old_members = {e["id"]: set(e.get("composed_of") or [])
                   for e in (old.get("coins") or []) if e.get("id")}
    departed = {}
    for u in unified_entries:
        uid = u.get("id")
        if uid in old_members:
            gone = old_members[uid] - set(u.get("composed_of") or [])
            if gone:
                departed[uid] = sorted(gone)
    V2_MATCH_UNCERTAINTY.mkdir(parents=True, exist_ok=True)
    (V2_MATCH_UNCERTAINTY / f"{entity_id}.departed.json").write_text(
        json.dumps(departed, indent=1, sort_keys=True), encoding="utf-8")


def _emit_match_uncertainty(entity_id: str, low_conf: list[dict],
                             merge_conflicts: list[dict] | None = None,
                             transitivity_blocks: list[dict] | None = None) -> str:
    today = date.today().isoformat()
    header = (
        f"# Match uncertainty for entity `{entity_id}` — gitignored diagnostic.\n"
        f"# Regenerated {today} by merge_seeds_cross_source.py.\n"
        f"#\n"
        f"# Two sections (both surface data the auto-merger couldn't handle\n"
        f"# without losing information):\n"
        f"#\n"
        f"# 1. low_confidence_pairs — seed-pairs that look LIKE same coin\n"
        f"#    but matcher's primary signals were insufficient to confirm.\n"
        f"#    Resolution: add to merge_decisions/{entity_id}.yml::merges\n"
        f"#    OR extend matcher rules.\n"
        f"#\n"
        f"# 2. merge_conflicts — successful merges where scalar fields\n"
        f"#    DISAGREED across members (top-authority value kept in\n"
        f"#    unified entry; lower-authority value would be lost without\n"
        f"#    this log). Resolution: either accept top-auth, OR widen\n"
        f"#    the unified schema to preserve both, OR fix the parser\n"
        f"#    that emitted the wrong value.\n"
        f"#\n"
        f"# DO NOT edit this file — it's overwritten on every run.\n"
        f"# Curator decisions go into data/v2/merge_decisions/{entity_id}.yml.\n\n"
    )
    payload = {
        "entity_id": entity_id,
        "generated_at": today,
        "low_confidence_pairs": low_conf,
        "merge_conflicts": merge_conflicts or [],
        "transitivity_blocks": transitivity_blocks or [],
    }
    # Unchanged diagnostics → the file as it is (its «Regenerated» date then
    # names the run that last changed it). Dumping — or even loading — the
    # 74 MB danish_realm file was ~20-30 s of a no-op Denmark-page merge
    # (2026-10-24), so the content is compared by a hash kept beside it.
    import hashlib
    import json as _json
    _p = V2_MATCH_UNCERTAINTY / f"{entity_id}.yml"
    _h = V2_MATCH_UNCERTAINTY / f".{entity_id}.sha1"
    digest = hashlib.sha1(_json.dumps(
        {k: v for k, v in payload.items() if k != "generated_at"},
        sort_keys=True, default=str).encode("utf-8")).hexdigest()
    if _p.exists() and _h.exists() and _h.read_text().strip() == digest:
        return _p.read_text(encoding="utf-8")
    _UNC_OUT_DIR.mkdir(parents=True, exist_ok=True)
    (_UNC_OUT_DIR / _h.name).write_text(digest + "\n")
    # CDumper: byte-identical to the pure-Python Dumper on this payload
    # (checked 2026-10-08), ~3x faster on the 10 MB danish_norway file.
    return header + yaml.dump(payload, Dumper=getattr(yaml, "CDumper", yaml.Dumper),
                              sort_keys=False, allow_unicode=True,
                              default_flow_style=False, width=120)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


_WRITE_RESULTS: dict = {}


def _write_entity_output(task) -> None:
    """One file group of one entity: «unified» (departed sidecar, then the
    seed_unified yaml it is computed against) or «uncertainty»."""
    ent, part = task
    result = _WRITE_RESULTS[ent]
    if part == "unified":
        V2_SEED_UNIFIED.mkdir(parents=True, exist_ok=True)
        _write_departed(ent, result["unified_entries"])
        (V2_SEED_UNIFIED / f"{ent}.yml").write_text(
            _emit_unified_yaml(ent, result["unified_entries"],
                               result["seeds_count"]),
            encoding="utf-8",
        )
    elif (result["low_confidence_pairs"] or result.get("merge_conflicts")
            or result.get("transitivity_blocks")):
        _UNC_OUT_DIR.mkdir(parents=True, exist_ok=True)
        (_UNC_OUT_DIR / f"{ent}.yml").write_text(
            _emit_match_uncertainty(
                ent,
                result["low_confidence_pairs"],
                result.get("merge_conflicts"),
                result.get("transitivity_blocks"),
            ),
            encoding="utf-8",
        )
    elif _UNC_OUT_DIR != V2_MATCH_UNCERTAINTY:
        # staged (early) writer: the removal is done at commit time
        _UNC_OUT_DIR.mkdir(parents=True, exist_ok=True)
        (_UNC_OUT_DIR / f"{ent}.unlink").write_text("")
    else:
        stale = V2_MATCH_UNCERTAINTY / f"{ent}.yml"
        if stale.exists():
            stale.unlink()


def _write_outputs(entities: list[str], results: dict) -> None:
    """Write every entity's seed_unified + match_uncertainty. Each file group
    depends only on its own entity's result and its own files on disk, so the
    groups are dumped in parallel worker processes (fork: `results` is
    inherited, not pickled); a single entity is written in-process. The
    danish_realm uncertainty dump alone is ~20 s, the unified dumps another
    ~15 s (2026-11-03)."""
    global _WRITE_RESULTS
    _WRITE_RESULTS = results
    V2_SEED_UNIFIED.mkdir(parents=True, exist_ok=True)
    V2_MATCH_UNCERTAINTY.mkdir(parents=True, exist_ok=True)
    # Largest entities first, so the long dumps start at once.
    order = sorted(entities, key=lambda e: -results[e]["seeds_count"])
    tasks = [(e, part) for e in order for part in ("uncertainty", "unified")
             if not (part == "uncertainty" and e in _EARLY_UNCERTAINTY)]
    try:
        if len(entities) > 1:
            n_workers = max(1, min(len(tasks), (os.cpu_count() or 2) - 1))
            with mp.get_context("fork").Pool(n_workers) as pool:
                pool.map(_write_entity_output, tasks, chunksize=1)
        else:
            for t in tasks:
                _write_entity_output(t)
    finally:
        _WRITE_RESULTS = {}
    for ent, proc in _EARLY_UNCERTAINTY.items():
        proc.join()
        if proc.exitcode != 0:
            raise RuntimeError(f"match_uncertainty writer for {ent} failed "
                               f"(exit code {proc.exitcode})")
    # The early writers wrote into the staging directory; move their files
    # into place now that the run has reached its writing stage.
    for ent in _EARLY_UNCERTAINTY:
        yml, sha = f"{ent}.yml", f".{ent}.sha1"
        if (_UNC_STAGE / f"{ent}.unlink").exists():
            (V2_MATCH_UNCERTAINTY / yml).unlink(missing_ok=True)
            continue
        if (_UNC_STAGE / sha).exists():
            os.replace(_UNC_STAGE / sha, V2_MATCH_UNCERTAINTY / sha)
        os.replace(_UNC_STAGE / yml, V2_MATCH_UNCERTAINTY / yml)
    if _EARLY_UNCERTAINTY:
        import shutil
        shutil.rmtree(_UNC_STAGE, ignore_errors=True)


# entity → the process writing its match_uncertainty (see below).
_EARLY_UNCERTAINTY: dict = {}
# Where the uncertainty writer puts its files: the real directory, or — in an
# early writer — a staging directory that `_write_outputs` moves into place,
# so a run that fails after the entity loop leaves match_uncertainty as it was.
_UNC_STAGE = V2_MATCH_UNCERTAINTY / ".early"
_UNC_OUT_DIR = V2_MATCH_UNCERTAINTY


def _start_early_uncertainty(ent: str, result: dict) -> None:
    """Write `ent`'s match_uncertainty in a forked process as soon as its
    process_entity has returned, while the parent goes on with the next
    entities — danish_realm's 74 MB dump alone is ~20 s. Only on a full run:
    there the class-registry check after the loop can never refuse the write
    (no shard of an unprocessed entity can be touched), so the file is the
    one the end-of-run writer would have produced. The process writes into
    `_UNC_STAGE`; `_write_outputs` waits for it, fails the run if it failed,
    and only then moves the files into place."""
    global _WRITE_RESULTS, _UNC_OUT_DIR
    if not _EARLY_UNCERTAINTY:
        import shutil
        shutil.rmtree(_UNC_STAGE, ignore_errors=True)   # an aborted run's leftovers
    _WRITE_RESULTS = {ent: result}
    _UNC_OUT_DIR = _UNC_STAGE
    # A forked child flushes the stdio buffers it inherited when it exits;
    # empty them first, or the parent's pending output would appear twice.
    sys.stdout.flush()
    sys.stderr.flush()
    try:
        proc = mp.get_context("fork").Process(
            target=_write_entity_output, args=((ent, "uncertainty"),))
        proc.start()
    finally:
        _WRITE_RESULTS = {}
        _UNC_OUT_DIR = V2_MATCH_UNCERTAINTY
    _EARLY_UNCERTAINTY[ent] = proc


def _all_entities() -> list[str]:
    """All entity ids that have at least one seed yaml."""
    seen: set[str] = set()
    if not V2_SEED.exists():
        return []
    for src_dir in V2_SEED.iterdir():
        if not src_dir.is_dir():
            continue
        for p in src_dir.glob("*.yml"):
            seen.add(p.stem)
    return sorted(seen)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", default=True,
                        help="Report only — do NOT write outputs (default)")
    parser.add_argument("--apply", action="store_true",
                        help="Write data/v2/seed_unified/ + data/v2/match_uncertainty/")
    parser.add_argument("--entity", help="Process only this entity")
    parser.add_argument("--verbose", "-v", action="store_true",
                        help="Show all low-confidence pairs (default: top 10 per entity)")
    parser.add_argument("--explain", metavar="SEED[,SEED…]",
                        help="Print, for each named seed, its final class, the automatic "
                             "confident pairs that pulled it there, and the match decision "
                             "with reasons against the other named seeds and its class")
    args = parser.parse_args()
    if args.explain:
        os.environ["MERGE_EXPLAIN"] = args.explain
    if args.apply:
        args.dry_run = False

    # `--entity a,b,c` runs several entities in ONE process: the global seed
    # load and indices are built once (2026-10-23: 11 single-entity runs of
    # the Denmark page cost ~10 s of overhead each).
    _ent_list = [e.strip() for e in args.entity.split(",") if e.strip()] if args.entity else []
    entities = _ent_list if _ent_list else _all_entities()
    if not entities:
        print("No V2 seed files found under data/v2/seed/.")
        return 0
    # An --entity nobody has a seed for used to run the whole flow over zero
    # coins and still report success, «Per-source seeds total: 0» being the
    # only sign. That is the §9b failure exactly: a measurement against a
    # baseline that isn't what the caller thinks it is. Costs nothing to catch,
    # and the comma-separated form (--entity a,b) is the way to hit it.
    if _ent_list:
        known = _all_entities()
        unknown = [e for e in _ent_list if e not in known]
        if unknown:
            print(f"Unknown entity {', '.join(repr(e) for e in unknown)} — no seed under "
                  f"data/v2/seed/.\nKnown: {', '.join(known)}")
            return 2

    # Cross-entity curator merges: scan ONCE, globally, before the per-entity
    # loop (a member's exclude from its source entity must agree with its pull
    # into the target — both sides need the same map).
    all_by_id, _home = _load_all_seeds()
    _collect_declared_nominal_equiv(all_by_id.values())
    # One index for every member-resolution path in this run: the per-entity
    # closure, the cross-entity pre-scan and the completeness guard. They are
    # three call sites of ONE resolver, and a member thinning has dropped must
    # read the same either way — wiring only some of them is how a decision
    # ends up live in one path and silently skipped in another.
    _thinned_all = build_thinned_index(all_by_id.values())
    pull_groups, member_target, member_ie = _load_cross_entity_decisions(
        set(all_by_id), _thinned_all)
    if member_target and _ent_list:
        affected = set(_ent_list) | {member_target[m] for m in member_target}
        if affected - set(_ent_list):
            print("  ⚠ --entity with active cross-entity merges: run WITHOUT "
                  "--entity (or process every affected entity) so source-side "
                  "excludes also apply — single-entity --apply can leave a "
                  "duplicate in the un-processed bucket.\n")

    _xe_incomplete = _check_cross_entity_completeness(all_by_id, _home, _thinned_all)
    if _xe_incomplete:
        print(f"  ✗ cross-entity COMPLETENESS — BLOCKED: {len(_xe_incomplete)} "
              f"forgotten member(s). A seed shares a group member's KM/Hede base + "
              f"nominal + metal but is NOT listed; it would fragment/phantom in its "
              f"source entity. Resolve EACH before the merge can proceed — add it "
              f"to the group's `members` (§9a), or to the entry's `excludes:` if it "
              f"is a different coin / out-of-scope KMM fragment:")
        for _t, _p, _sh, _nom, _met, _h in _xe_incomplete:
            print(f"      [{_t}] {_p}  (home={_h}, {_met} «{_nom}»)  shares {_sh}")
        sys.exit(1)

    print(f"Processing {len(entities)} entit(y/ies)...\n")

    totals = Counter()
    results: dict[str, dict] = {}
    for ent in entities:
        result = process_entity(ent, member_target=member_target,
                                pull_groups=pull_groups,
                                all_seeds_by_id=all_by_id,
                                member_ie=member_ie)
        results[ent] = result
        if args.apply and not _ent_list:
            _start_early_uncertainty(ent, result)
        totals["seeds"] += result["seeds_count"]
        totals["unified"] += result["unified_count"]
        totals["confident_merges"] += len(result["confident_merges"])
        totals["low_confidence"] += len(result["low_confidence_pairs"])
        totals["forced_merges"] += len(result["forced_merges"])
        totals["forced_no_merges"] += len(result["forced_no_merges"])
        totals["merge_conflicts"] += len(result.get("merge_conflicts", []))

        reduction = result["seeds_count"] - result["unified_count"]
        line = (f"{ent:36s}  "
                f"seeds:{result['seeds_count']:4d}  → "
                f"unified:{result['unified_count']:4d}  "
                f"(−{reduction:3d})  "
                f"conf:{len(result['confident_merges']):3d}  "
                f"lowconf:{len(result['low_confidence_pairs']):3d}  "
                f"conflicts:{len(result.get('merge_conflicts', [])):3d}")
        if result["forced_merges"] or result["forced_no_merges"]:
            line += (f"  forced:{len(result['forced_merges'])}/"
                     f"{len(result['forced_no_merges'])}")
        print(line)

        if args.verbose and result["low_confidence_pairs"]:
            for pair in result["low_confidence_pairs"][:5]:
                print(f"    ? {pair['members']}: {pair['why']}")
            if len(result["low_confidence_pairs"]) > 5:
                print(f"    ? ... and {len(result['low_confidence_pairs']) - 5} more")

    # D49 class identity — recognise the partition ONCE over every processed
    # entity (a per-entity call inside the loop would depend on entity order:
    # cross-entity pulls move specimens between entities in one run), then
    # stamp `class_id` / `label` on the unified entries. Nothing is written
    # before this, so a refusal leaves the tree untouched.
    registry, assigned = _recognise_classes(results, all_by_id)
    foreign = registry.touched - set(entities)
    if foreign:
        msg = (f"  ✗ class registry: this run would change the shard(s) of "
               f"{sorted(foreign)}, which are not being processed (a class moved "
               f"between entities). Run without --entity.")
        if args.apply:
            print(msg + "  BLOCKED — nothing written.")
            return 1
        print(msg + "  (dry-run)")

    if args.apply:
        _write_outputs(entities, results)

    if args.apply:
        written = registry.save(entities=set(entities) | registry.touched)
        print(f"  class registry: {len(written)} shard(s) written "
              f"({', '.join(written) if written else 'no change'})")

    print()
    print(f"=== Totals ===")
    print(f"  Per-source seeds total:     {totals['seeds']:>5d}")
    print(f"  Unified entries total:      {totals['unified']:>5d}")
    print(f"  Reduction (merges):         {totals['seeds'] - totals['unified']:>5d}")
    print(f"  Confident auto-merges:      {totals['confident_merges']:>5d}")
    print(f"  Low-confidence pairs:       {totals['low_confidence']:>5d}")
    print(f"  Merge conflicts (logged):   {totals['merge_conflicts']:>5d}")
    print(f"  Forced merges (decisions):  {totals['forced_merges']:>5d}")
    print(f"  Forced no_merges (decisions): {totals['forced_no_merges']:>3d}")

    if args.dry_run:
        print("\n--- DRY RUN — no files written. Re-run with --apply to commit. ---")
    else:
        print(f"\n✓ Wrote unified yamls to {V2_SEED_UNIFIED}/")
        print(f"  Match uncertainty diagnostics to {V2_MATCH_UNCERTAINTY}/ "
              f"(gitignored)")

    return 0


if __name__ == "__main__":
    sys.exit(main())
