#!/usr/bin/env python3
"""V2 Phase 4 — absorb seed_unified entries into existing V2 final foundation.

Input  : data/v2/seed_unified/<entity>.yml  (cross-source merged per coin)
         data/v2/final/<entity>.yml          (V1-bootstrap foundation, frozen
                                              per D3 except for additive
                                              enrichment from this script)
Output : updated data/v2/final/<entity>.yml
         data/v2/classification_decisions/<entity>.yml  (pending genuinely-new
                                                         coins for curator)

For each entry in seed_unified, find a matching entry in final via the
§5.2 match hierarchy (D10). When matched, ENRICH the final entry:
  - Add unified.id to final.composed_of (D9)
  - UNION year_ranges across final + all composed_of members (D19)
  - Multi-source merge of weight_rough_g / fineness / diameter_mm (D17, §9a)
  - Union sources / mint
  - Accumulate catalog refs to list-form on conflict (D18)
  - OR-merge verification flags (D20)
  - Gap-fill scalar fields when final lacks (D21)

Foundation-immutable fields per DF1 (current default — strict):
  fuss, phase, kind, fraction, nominal, ruler, mintmaster, issuing_entity

If no match found → genuinely new physical coin. Two paths:
  1. Auto-classify via CLAUDE.md §8a (Müntzfuß-disambiguation pipeline) —
     to-be-built; for MVP, surface to classification_decisions/<entity>.yml
     pending list.
  2. Curator declares in classification_decisions/<entity>.yml::assignments
     {coin_id: {fuss, phase, kind}}; on next run, absorb adds the entry
     to final with the declared classification.

The script is IDEMPOTENT (D25):
  - already-absorbed unified entries (in some final.composed_of) skipped
  - re-derived enrichment fields stable across runs given stable input
  - merge_seed write preserves curator edits on final entries

Usage:
  scripts/maintenance/absorb_seeds_into_final_v2.py --dry-run    # report
  scripts/maintenance/absorb_seeds_into_final_v2.py --apply      # write
  scripts/maintenance/absorb_seeds_into_final_v2.py --entity X   # one entity
"""

from __future__ import annotations

import argparse
import copy
import gc
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
V2_SEED_UNIFIED = ROOT / "data" / "v2" / "seed_unified"
V2_SEED = ROOT / "data" / "v2" / "seed"
V2_FINAL = ROOT / "data" / "v2" / "final"
V2_CLASSIFICATION_DECISIONS = ROOT / "data" / "v2" / "classification_decisions"
V2_MERGE_DECISIONS = ROOT / "data" / "v2" / "merge_decisions"
V2_EXCLUSIONS = ROOT / "data" / "v2" / "exclusions"
# Curator coin Notes keyed by SEED id (curator 2026-11-05) — see _apply_coin_notes.
V2_NOTES = ROOT / "data" / "v2" / "notes"
V2_OVERMERGE_PURGE = ROOT / "data" / "v2" / "overmerge_purge_allowlist.yml"

sys.path.insert(0, str(ROOT / "scripts"))
from lib.fraction_infer import infer_fraction, load_fuss_fractions  # noqa: E402
from lib.gen_stamp import resolve_generated_at  # noqa: E402
from lib.weight_range import collect_fineness_traces, collect_weight_ranges  # noqa: E402
from lib.seed_merge import (  # noqa: E402
    _CURATION_MARK_KEYS, collect_catalog_unverified, drop_catalog_numbers, merge_seed)
from lib.specimen_exclusions import (  # noqa: E402
    load_excluded_specimens, strip_excluded_specimens)
from lib.yaml_io import dump_v2_canonical  # noqa: E402
from lib import confident_blocking as _cblock  # noqa: E402
from lib import yaml_cache as _yaml_cache  # noqa: E402
from lib.v2_seed_writer import (  # noqa: E402
    _is_out_of_scope_nominal,
    _is_out_of_scope_catalog,
    _is_out_of_scope_year,
    _normalise_nominal,
    _canonicalise_mint,
    _normalise_catalog,
    _extract_mint_from_nominal,
)

# Reuse match-strategy + enrichment helpers from Phase 3.2.
# Both files share the same data-accumulation conventions (D17-D21).
from maintenance.thin_final_weight_lists import thin_coin as _thin_weights  # noqa: E402
from maintenance.merge_seeds_cross_source import (  # noqa: E402
    match_pair,
    _build_reign_index,
    _collect_field_list,
    _collect_sources,
    _collect_mints,
    _collect_metal,
    _deep_merge_catalog,
    _union_year_ranges,
    _format_year_label,
    _take_first_non_none,
    _authority_score,
    _or_merge_verified,
    _source_label_from_id,
    _source_label_of,
    _catalog_refs,
    _shares_unique_id_ref,
    _shares_type_level_catalog,
    _nominal_wildcard_match,
    _is_forgery_nominal,
    # The merge module's nominal normaliser applies the FULL synonym table
    # (Ducat→dukat, Dobbelt X→2 X, Guldkrone→gold krone, «(?)»→empty); the
    # v2_seed_writer `_normalise_nominal` imported above does NOT. The
    # re-validate identity check MUST use the same normaliser as match_pair's
    # nominal discriminator, else synonym pairs («1 Ducat» vs «1 Dukat») read
    # as genuine mismatches and get false-evicted.
    _normalise_nominal as _mg_normalise_nominal,
    _reckoning_nominal,
    _danske_form,
)
from lib.catalog_codes import normalise_catalog as _fold_catalog_indices  # noqa: E402
from lib.ruler_reigns import (  # noqa: E402
    reign_window as _reign_window,
    normalise_ruler_name as _norm_ruler,
    is_reign_span as _is_reign_span,
)


def _set_reign_span_flag(out: dict) -> None:
    """Set `year_is_reign_span: true` where a re-run will find it.

    The flag is foundation-immutable, so from the second absorb on it is
    copied from the stored final, which places it right after
    `issuing_entity`. Setting it fresh with `out[k] = True` appended it at the
    END of the entry, so every coin that gained the flag moved it on the next
    run — a two-line diff per coin that no data change caused (noticed
    2026-10-17 after the reign-window placeholder, ~1000 coins). Insert it
    where the copy puts it instead."""
    if out.get("year_is_reign_span") is True:
        return
    if "year_is_reign_span" in out or "issuing_entity" not in out:
        out["year_is_reign_span"] = True
        return
    items = list(out.items())
    out.clear()
    for k, v in items:
        out[k] = v
        if k == "issuing_entity":
            out["year_is_reign_span"] = True


# Shared with the merger since 2026-10-17 (lib.ruler_reigns); the name is kept
# for the tests and the call sites below.
from lib.ruler_reigns import reign_lookup_is_exact as _reign_lookup_is_exact  # noqa: E402
from lib.ruler_reigns import reign_window_placeholder as _reign_window_placeholder  # noqa: E402
from lib.ruler_reigns import DANISH_CROWN_ENTITIES as _DANISH_CROWN_ENTITIES  # noqa: E402
from lib.mb_concordance import mb_window as _mb_window, nominal_window as _nominal_window  # noqa: E402


# ---------------------------------------------------------------------------
# I/O
# ---------------------------------------------------------------------------


# libyaml's C loader: same documents as SafeLoader (checked on every seed /
# seed_unified / final yml, 2026-10-08), ~6x faster — parsing was >99 % of
# an absorb run.
_FASTLOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


def _load_yaml(p: Path) -> dict:
    """The file's document, as a FRESH object (callers mutate it).

    Through lib/yaml_cache: a text parsed before — by this run (the finals
    are read by the snapshot, by their entity, before the write and by the
    KMM prune; the seed_unified files by the shared index and by their
    entity) or by an earlier one — is unpickled instead of parsed again.
    Re-parsing was ~2/3 of an absorb run (2026-11-03)."""
    if not p.exists():
        return {}
    return _yaml_cache.load(p.read_text(encoding="utf-8")) or {}


_UNIFIED_DOCS: list[tuple[Path, dict]] | None = None


def _all_unified_docs() -> list[tuple[Path, dict]]:
    """Every seed_unified file, parsed once per run and shared READ-ONLY by
    the index builders below (each used to re-parse the whole directory)."""
    global _UNIFIED_DOCS
    if _UNIFIED_DOCS is None:
        _UNIFIED_DOCS = [(path, _load_yaml(path))
                         for path in sorted(V2_SEED_UNIFIED.glob("*.yml"))]
    return _UNIFIED_DOCS


def _ruamel_to_dict(c):
    """Delegate to lib.v2_resolver.ruamel_to_plain."""
    from lib.v2_resolver import ruamel_to_plain
    return ruamel_to_plain(c)


NOTE_LANGS = ("de", "en", "uk", "da")


def _load_coin_notes(entity_id: str) -> dict[str, dict]:
    """Curator coin Notes — `data/v2/notes/<entity>.yml`, keyed by SEED id.

    The Note column is curator prose, so it has one home of its own (curator
    2026-11-05): a seed id is the only stable handle (§9b), the final is never
    hand-edited, and a Note on a seed only gap-filled (a final that already
    carried a Note kept it, so an edited seed Note never reached the page).
    Returns {seed_id: note}; every note must carry de/en/uk/da."""
    doc = _load_yaml(V2_NOTES / f"{entity_id}.yml")
    out: dict[str, dict] = {}
    for i, e in enumerate(doc.get("notes") or []):
        sid, note = e.get("seed"), e.get("note")
        if not sid or not isinstance(note, dict) or not all(note.get(l) for l in NOTE_LANGS):
            raise SystemExit(f"notes/{entity_id}.yml::notes[{i}] needs 'seed' and a "
                             f"'note' with {'/'.join(NOTE_LANGS)}")
        if str(sid) in out:
            raise SystemExit(f"notes/{entity_id}.yml: seed {sid} listed twice")
        out[str(sid)] = dict(note)
    return out


def _apply_coin_notes(entity_id: str, entries: list, unified_by_id: dict) -> None:
    """Set each final's `note` from the Notes file when one of its seeds has an
    entry. The file wins over whatever the final carried; a final without an
    entry keeps its own Note (the older Notes live only on finals and move to
    the file when they are next edited). Two Notes on one final is an error —
    the curator decides which one the coin shows."""
    notes = _load_coin_notes(entity_id)
    if not notes:
        return
    used: set[str] = set()
    for fe in entries:
        if not isinstance(fe, dict):
            continue
        hit = sorted(_entry_seed_ids(fe, unified_by_id) & notes.keys())
        if len(hit) > 1:
            raise SystemExit(f"notes/{entity_id}.yml: final {fe.get('id')} has Notes on "
                             f"several seeds {hit} — keep one")
        if hit:
            fe["note"] = dict(notes[hit[0]])
            used.add(hit[0])
    orphan = sorted(notes.keys() - used)
    if orphan:
        print(f"  ⚠ [{entity_id}] {len(orphan)} Note(s) in notes/{entity_id}.yml "
              f"reached no final: {orphan[:6]}")


def _load_exclusions(entity_id: str) -> dict[str, dict]:
    """Curator per-coin EXCLUSIONS — `data/v2/exclusions/<entity>.yml`.

    Coins the curator has decided are out-of-scope and must NOT render even in
    seed_unsorted — patterns / Prøvemønter, off-strikes, exonumia, undocumented
    stubs — that the rule-based §9 seed filters missed (usually because the
    SOURCE mislabelled the piece: IKMK tags a gold pattern «Rosenobel»). Distinct
    from classification_decisions (which classify) and merge_decisions (which
    reshape): this REMOVES a coin with a recorded reason. Returns
    {seed_id: {category, reason}}. The coin's seed / seed_unified survive
    (provenance / audit trail); the absorb drops it from `final` so it never
    reaches the render (see process_entity's exclusion purge)."""
    doc = _load_yaml(V2_EXCLUSIONS / f"{entity_id}.yml")
    out: dict[str, dict] = {}
    for e in (doc.get("exclusions") or []):
        cid = e.get("id")
        if cid:
            out[str(cid)] = {"category": e.get("category"), "reason": e.get("reason"),
                             "scope": e.get("scope")}
    return out


def _coin_exclusion_hit(entry: dict, excluded_ids: set,
                        member_ids: set = frozenset()) -> set:
    """Which excluded seed ids a final entry matches — the HEAD seed of its own
    class or of ANY composed_of member (`_seed_of`). Empty set = the
    coin is not excluded. A non-empty set means drop it and mark those ids matched.
    A `scope: member` id (`member_ids`) matches the entry's OWN id only: it
    removes that record (a singleton — the merger isolates it), never the class
    whose composed_of still names it from an earlier merge."""
    own = _seed_of(str(entry.get("id") or ""))
    members = {_seed_of(str(m)) for m in (entry.get("composed_of") or [])}
    seeds = {own} | members
    own_hit = {own} & member_ids
    # The final's own id can name a class that now holds only the isolated
    # record while the final still composes other, live classes (a final's id
    # is the class it was first built from, not a statement of its members).
    # Removing the record must not take those with it: 146 non-stub seeds lost
    # their final that way when the 2026-11-05 KMM stub exclusions isolated a
    # stub whose class id a richer final carried (Hede Norge 67, Galster 37).
    if own_hit and members - excluded_ids:
        own_hit = set()
    return (seeds & (excluded_ids - member_ids)) | own_hit


def _entities_with_seed_unified() -> list[str]:
    if not V2_SEED_UNIFIED.exists():
        return []
    return sorted(p.stem for p in V2_SEED_UNIFIED.glob("*.yml"))


def _km_bases(coin: dict) -> set:
    """SET of base KM tokens of a coin — handles scalar, list-form
    (multi-source / curator-merged KM accumulation, e.g. ['21','21.1']), and
    dict-form (register-keyed). Each token: leading optional-letter + integer
    part, dropping dot-subvariant + trailing letters ('A110'→'A110', '70.1'→
    '70', '11a'→'11', '156,3'→'156'). Empty set when KM is absent.

    Two coins SHARE a KM type iff their base-sets intersect; they are GENUINELY
    KM-divergent (different Krause type per CLAUDE.md §9.4) iff both base-sets
    are non-empty AND DISJOINT. Sub-variants tolerated ('11'≡'11a','70'≡'70.1');
    the A-prefix is PRESERVED (KM A110 ≠ KM 110). List-form KM must NOT be
    str()'d whole (that yields garbage like "['21','21.1']" → false divergence
    — the 44-false-positive bug, 2026-05-31)."""
    km = (coin.get("catalog") or {}).get("km")
    if km in (None, "", []):
        return set()
    if isinstance(km, dict):
        vals = [v for v in km.values() if v not in (None, "", [])]
    elif isinstance(km, list):
        vals = [v for v in km if v not in (None, "", [])]
    else:
        vals = [km]
    out = set()
    for v in vals:
        m = re.match(r"^([A-Za-z]*)(\d+)", str(v).strip())
        out.add((m.group(1).upper() + m.group(2)) if m else str(v).strip())
    return out


# ---------------------------------------------------------------------------
# Weightless-museum specimen suppression (§9a fallback — thin by HIDING, not
# deleting). The §9a weight-sort thinning keeps min/middle/max of a weight
# cluster; it can't fire when the specimens carry NO weight (KMM rarely
# weighs small billon coins). For those over-collections we SUPPRESS the
# surplus citations — keep them in the data, hide them from the render —
# per the data-accumulation principle (nothing is lost). Keep ~3 visible:
# imaged-first (the KMM record has a still photo), then lowest object-id.
# User decision 2026-06-04.
# ---------------------------------------------------------------------------
import json as _json  # noqa: E402

from lib.paths import KMK_CACHE as _KMK_CACHE_DIR  # noqa: E402
_KMM_IMAGE_MEMO: dict[str, bool] = {}
_KMM_WEIGHT_MEMO: dict[str, bool] = {}


def _kmm_nid_from_url(url):
    if not url:
        return None
    m = re.search(r"/KMM/object/(\d+)", str(url))
    return m.group(1) if m else None


def _kmm_web_record(nid: str) -> dict | None:
    """The cached natmus object page (`kmk/web/<nid>.json` or `.html`) when it describes
    the SAME object as the API record, else None. The seed builder fills
    weight from this page when the API record has none (`_raadata_enrich`),
    so a reading in `weight_rough_g` can come from here — and the citation
    selection below must see it too (2026-10-20: Galster 36 showed four KMM
    weights and none of their four citations; all four live only on the
    page). Same-object test is the builder's own."""
    web = _KMK_CACHE_DIR / "web"
    try:
        rd = _json.loads((web / f"{nid}.json").read_text())
    except (FileNotFoundError, ValueError):
        # A page saved whole (`fetch_kmk_web.py <id>` without --bulk) holds the
        # same record; the seed builder reads it, so this must too.
        from fetch_kmk_web import parse_raadata  # noqa: E402
        try:
            rd = parse_raadata((web / f"{nid}.html").read_text("utf-8"))
        except FileNotFoundError:
            return None
        if rd is None:
            return None
    try:
        src = _json.loads((_KMK_CACHE_DIR / f"{nid}.json").read_text())
    except (FileNotFoundError, ValueError):
        return rd    # cached only as a web page: there is no API record to differ from
    from build_kmk_seed import _raadata_other_object  # noqa: E402
    return None if _raadata_other_object(src, rd) else rd


def _kmm_specimen_has_image(nid: str) -> bool:
    """True when the KMM (Nationalmuseet) record has a still-photo asset.
    Memoised cache read — maintenance-side only; the build never reads cache.
    Verified equivalent to the natmus page state: records with a still asset
    show photo(s); records without show «Genstanden er endnu ikke
    affotograferet» (2026-06-08 live spot-check, KMM 290904 vs 123284)."""
    if nid in _KMM_IMAGE_MEMO:
        return _KMM_IMAGE_MEMO[nid]
    has = False
    try:
        d = _json.loads((_KMK_CACHE_DIR / f"{nid}.json").read_text())
        rel = d.get("related") or {}
        assets = rel.get("assets") or [] if isinstance(rel, dict) else []
        has = any(isinstance(a, dict) and a.get("type") == "still" for a in assets)
    except (FileNotFoundError, ValueError):
        has = False
    if not has:
        rd = _kmm_web_record(nid)
        has = bool(rd and rd.get("billeder"))
    _KMM_IMAGE_MEMO[nid] = has
    return has


_KMM_WEIGHT_VALUE_MEMO: dict[str, float | None] = {}


def _kmm_specimen_weight(nid: str) -> float | None:
    """The KMM record's Vægt (weight, g) value, or None when absent.
    Memoised cache read — maintenance-side only."""
    if nid in _KMM_WEIGHT_VALUE_MEMO:
        return _KMM_WEIGHT_VALUE_MEMO[nid]
    val = None
    try:
        d = _json.loads((_KMK_CACHE_DIR / f"{nid}.json").read_text())
        ms = d.get("measurements") or []
        for m in ms:
            if (isinstance(m, dict) and m.get("dimension") == "Vægt"
                    and isinstance(m.get("data"), (int, float))):
                val = float(m["data"])
                break
    except (FileNotFoundError, ValueError):
        val = None
    if val is None:
        rd = _kmm_web_record(nid)
        for m in ((rd or {}).get("maalinger") or []):
            if m.get("enhed") == "g" and isinstance(m.get("vaerdi"), (int, float)):
                val = float(m["vaerdi"])
                break
    _KMM_WEIGHT_VALUE_MEMO[nid] = val
    return val


def _kmm_specimen_has_weight(nid: str) -> bool:
    """True when the KMM record carries a Vægt (weight) measurement.
    Memoised cache read — maintenance-side only."""
    if nid in _KMM_WEIGHT_MEMO:
        return _KMM_WEIGHT_MEMO[nid]
    has = _kmm_specimen_weight(nid) is not None
    _KMM_WEIGHT_MEMO[nid] = has
    return has


_KEEP_KMM_IMAGE_ONLY = 3   # image but no weight → keep 3
_KEEP_KMM_PURE = 1         # neither weight nor image → keep 1
# §9a weight-specimen thinning: when one resource (KMM) over-collects
# weight-giving specimens of the same coin, keep only min / middle / max
# by weight — the intermediates add no variance-envelope information.
_KMM_WEIGHT_THIN_THRESHOLD = 5   # thin only when ≥5 weight-giving KMM specimens


def _suppress_weightless_museum_overcollection(coin: dict) -> int:
    """Hide surplus low-information KMM specimen citations via `display: false`
    (data kept — §9a accumulation — just not rendered on the page). Three
    categories, keyed by what the KMM record carries (user direction
    2026-06-08):

      • WEIGHT (with or without an image) — §9a weight-specimen thinning:
        when ≥5 weight-giving KMM specimens of the same coin pile up, keep
        only min / middle / max by weight (the intermediates add no
        variance-envelope info — all KMM specimens share absent fineness,
        so the bucket is uniform per §9a). The dropped specimens' CITATIONS
        are hidden here AND their matching `weight_rough_g` readings are
        hidden (by value) so the weight column collapses to 3 spans. Catalog
        refs are NOT touched — they're accumulated on the merged entry, so
        unique Schou/sub-variant indices survive (user direction).
      • IMAGE only (no weight) — keep 3 (lowest object-id), hide the rest.
      • NEITHER weight nor image (natmus «Genstanden er endnu ikke
        affotograferet»; 79 % of all KMM cites — bare «museum holds a
        specimen») — keep 1, hide the rest; keep NONE when the coin has
        another resource's source, or a KMM citation with a photo or a
        weight (curator 2026-10-20: the bare «museum holds one» adds nothing
        beside a better attestation).

    Fires regardless of whether the coin has weight from other sources.
    Idempotent + deterministic. Returns the count newly hidden."""
    srcs = coin.get("sources") or []
    kmm = [s for s in srcs
           if isinstance(s, dict) and _kmm_nid_from_url(s.get("url"))]
    if not kmm:
        return 0
    # A specimen whose page misprints the weight (FieldValue.misprint, label
    # «KMM <object id> (…)»): its citation is always shown, as a marked reading
    # is never thinned, and the misprinted figure is no bound of the envelope.
    misprinted = {m.group(1) for fv in (coin.get("weight_rough_g") or [])
                  if isinstance(fv, dict) and fv.get("misprint")
                  and (m := re.match(r"KMM (\d+)\b", str(fv.get("source"))))} \
        if isinstance(coin.get("weight_rough_g"), list) else set()
    weight_giving, image_only, pure = [], [], []
    for s in kmm:
        nid = _kmm_nid_from_url(s["url"])
        if nid in misprinted:
            s.pop("display", None)
            continue
        w = _kmm_specimen_weight(nid)
        if w is not None:
            weight_giving.append((s, nid, w))
        elif _kmm_specimen_has_image(nid):
            image_only.append(s)
        else:
            pure.append(s)
    n = 0

    def _cap(group, keep):
        nonlocal n
        ordered = sorted(group, key=lambda s: int(_kmm_nid_from_url(s["url"])))
        for i, s in enumerate(ordered):
            if i < keep:
                s.pop("display", None)
            else:
                if s.get("display") is not False:
                    n += 1
                s["display"] = False

    # --- §9a weight-specimen thinning over the weight-giving KMM bucket ---
    kept_weights: set[float] | None = None  # None = no thinning (keep all)
    if len(weight_giving) >= _KMM_WEIGHT_THIN_THRESHOLD:
        # deterministic sort: by weight, tie-break by object-id
        wg = sorted(weight_giving, key=lambda t: (t[2], int(t[1])))
        keep_idx = {0, len(wg) // 2, len(wg) - 1}
        kept_weights = set()
        for i, (s, nid, w) in enumerate(wg):
            if i in keep_idx:
                s.pop("display", None)
                kept_weights.add(round(w, 5))
            else:
                if s.get("display") is not False:
                    n += 1
                s["display"] = False
    else:
        for s, nid, w in weight_giving:
            s.pop("display", None)

    _cap(image_only, _KEEP_KMM_IMAGE_ONLY)
    # A bare KMM citation is shown only when nothing better attests the coin:
    # no source from another resource, no KMM specimen with weight or photo.
    other_resource = any(isinstance(x, dict) and not _kmm_nid_from_url(x.get("url"))
                         for x in srcs)
    _cap(pure, 0 if (other_resource or weight_giving or image_only or misprinted)
         else _KEEP_KMM_PURE)

    # Hide the weight_rough_g readings of the dropped KMM specimens. The
    # KMM weight entries carry source label "kmk" with no nid, so we match
    # by value: keep only entries whose rounded value is one of the kept
    # min/middle/max weights; flag the rest display:false (data kept).
    if kept_weights is not None:
        wfield = coin.get("weight_rough_g")
        if isinstance(wfield, list):
            for fv in wfield:
                if not isinstance(fv, dict):
                    continue
                if str(fv.get("source", "")).strip().lower() != "kmk":
                    continue
                val = fv.get("value")
                if not isinstance(val, (int, float)):
                    continue
                if round(float(val), 5) in kept_weights:
                    fv.pop("display", None)
                else:
                    fv["display"] = False
    return n


# SHM Stockholm (`shm-*`): hundreds of hoard coins of one type, one citation
# each (Galster 4: 576). The same rule as for KMM — §9a lightest / middle /
# heaviest, the rest hidden, nothing deleted — but computed AFTER the weight
# thinning, so the citations shown are those of the readings shown.
_SHM_KEEP_IMAGE_ONLY = 3
_SHM_INDEX: dict[str, dict] | None = None


def _shm_index() -> dict[str, dict]:
    """Object uuid (lower case) → its record in `shm/_parsed_index.json`."""
    global _SHM_INDEX
    if _SHM_INDEX is None:
        from lib.paths import SHM_CACHE
        try:
            idx = _json.loads((SHM_CACHE / "_parsed_index.json").read_text(encoding="utf-8"))
        except FileNotFoundError:
            idx = {}
        _SHM_INDEX = {r["uuid"].lower(): r for r in idx.values()}
    return _SHM_INDEX


def _shm_weights() -> dict[str, float]:
    return {u: r["weight_g"] for u, r in _shm_index().items()
            if r.get("weight_g") is not None}


def _shm_fragments() -> set[str]:
    """Objects the record calls a fragment (`parse_shm.fragment_raw`)."""
    return {u for u, r in _shm_index().items() if r.get("fragment")}


def _suppress_shm_overcollection(coin: dict) -> int:
    """Hide surplus SHM citations (and, where the §9a thinner left five or more
    readings because the coin's fineness readings differ, surplus SHM weights:
    SHM gives no fineness, so its own readings are one bucket). The weights of
    fragments («(f)») are a second bucket, hidden by the same rule and never
    counted among the whole coins (curator 2026-12-12). Kept: per
    weight shown one citation, a photographed specimen first; without any
    weight, three with a photograph, else one unless another resource attests
    the coin. Recomputed from scratch on every run. Returns the count hidden."""
    cites = [s for s in coin.get("sources") or [] if isinstance(s, dict)
             and "samlingar.shm.se/object/" in (s.get("url") or "")]
    if not cites:
        return 0
    weights, fragments = _shm_weights(), _shm_fragments()
    # keyed by (weight, is a fragment): a citation stands for its own kind
    by_value: dict[tuple, list[dict]] = {}
    bare: list[dict] = []
    for s in sorted(cites, key=lambda s: (not s.get("image"), str(s.get("ref")))):
        s.pop("display", None)
        uuid = s["url"].rsplit("/", 1)[1].lower()
        w = weights.get(uuid)
        if w is None:
            bare.append(s)
        else:
            by_value.setdefault((round(float(w), 5), uuid in fragments), []).append(s)

    field = coin.get("weight_rough_g")
    readings = [fv for fv in (field if isinstance(field, list) else [])
                if isinstance(fv, dict) and fv.get("source") == "shm"
                and isinstance(fv.get("value"), (int, float))]
    for fv in readings:
        fv.pop("display", None)
    def marks(fv):
        return [k for k in _CURATION_MARK_KEYS if fv.get(k)]
    for bucket in ([], ["fragment"]):
        group = sorted((fv for fv in readings if marks(fv) == bucket),
                       key=lambda fv: fv["value"])
        if len(group) >= 5:
            keep = {0, len(group) // 2, len(group) - 1}
            for i, fv in enumerate(group):
                if i not in keep:
                    fv["display"] = False
    shown = {(round(float(fv["value"]), 5), bool(fv.get("fragment")))
             for fv in readings if fv.get("display") is not False}

    visible = [group[0] for value, group in by_value.items() if value in shown]
    if not visible:
        imaged = [s for s in bare if s.get("image")]
        other = any(isinstance(s, dict) and all(s is not c for c in cites)
                    for s in coin["sources"])
        visible = imaged[:_SHM_KEEP_IMAGE_ONLY] or ([] if other else cites[:1])
    n = 0
    for s in cites:
        if all(s is not v for v in visible):
            s["display"] = False
            n += 1
    return n


# ---------------------------------------------------------------------------
# Foundation-immutable rule (per DF1, current default)
# ---------------------------------------------------------------------------

# Fields that NEVER change on an existing final entry. V1 bootstrap set
# these via curator decisions baked into V1; V2 doesn't second-guess
# until DF1 is resolved.
_FOUNDATION_IMMUTABLE_FIELDS = frozenset({
    "fuss", "phase", "kind", "fraction", "nominal",
    "ruler", "mintmaster", "issuing_entity",
    # Curator-filled, source-attributed mintmaster list (schema
    # MintmasterEntry, 2026-10-13). No seed carries it, so without this
    # entry the enrich rebuild silently drops it on every run.
    "mintmasters",
    # A hand-set reign-span flag survives regen (the auto override below re-sets
    # it for Danish rulers; for German dukes/counts, whose ruler names
    # normalise_ruler_name can't resolve, this verbatim copy is the only way the
    # curator's flag persists — e.g. km-44 Frederik III von Gottorp).
    "year_is_reign_span",
})

# Foundation-immutable fields that may be GAP-FILLED (never overridden) from a
# composed_of member when the foundation value is None — the «non-None wins
# over None» rule. The V1 bootstrap dropped descriptive attributes (ruler:
# 67 entries, mintmaster: 258) that the V2 merger has since resolved on the
# seed_unified bridge; without gap-fill the absorb step copies the None
# verbatim and the resolved value never reaches the rendered final.
#
# fuss / phase / kind are DELIBERATELY excluded: a composed_of member carries
# the seed-pass placeholder («seed_unsorted»), not the curated classification,
# so its "non-None" is not an authoritative value — gap-filling them would
# pull a placeholder into a curated slot. A NON-None foundation value is
# never overridden for any field (V1 curation stays intact).
_FOUNDATION_GAPFILL_FIELDS = _FOUNDATION_IMMUTABLE_FIELDS - {"fuss", "phase", "kind"}

# What a final contributes to its OWN rebuild when the self-union is off
# (`--no-self-union`, docs/plans/rebuild_final_from_members.md stage A).
# Enrichment used to run on `[final] + classes`: the final was its own first
# member, so every value it ever held was re-unioned on every run and a seed
# that left its class left its citations, readings, catalogue numbers and
# scalars behind (947 citations on 394 finals, 2026-10-22). With the switch
# the final supplies only what no member can — identity, the curator's
# classification and holds, curator prose and bookkeeping — and, for a V1
# foundation, the descriptive scalars the V1 curator chose. On a promoted
# final those scalars come from the class (4 261 promoted finals carried a
# `ruler` their class had since corrected, frozen at promotion time).
_SKELETON_CARRY = frozenset({
    "id", "label", "origin", "composed_of", "legacy_id", "class_id",
    "fuss", "phase", "kind", "_curation_holds",
    "note",
    "_weights_thinned", "_entity_routing_hint", "_migration_note",
    "_migration_dup_origin_id", "v1_home_location", "promoted_to",
    "mintmasters",
    # `fraction` is never member data (no seed carries it): absorb infers it
    # from fuss + nominal, or the curator set it. The inference re-runs on
    # the rebuilt entry and corrects a legacy shape, so carrying the stored
    # value keeps only what inference cannot derive (49 curator fractions on
    # promoted finals in stage B run 4).
    "fraction",
    # absorb's own bookkeeping of the reign-window placeholder: the override
    # in `_enrich_final_entry` recognises a placeholder year by this flag
    # (`_set_reign_span_flag`: «where a re-run will find it»), so without it
    # 191 placeholder years lost their «(?)» on the first switch run.
    "year_is_reign_span",
})

# A V1 foundation's verification flags are the V1 curator's claims («this
# value is / is not attested»), not member data: the skeleton keeps them, and
# the enrichment OR-merges them with the members' as it always did. Without
# this the first switch run dropped `fineness_verified: false` on 102
# foundations — and the schema default is true, so the «(?)» vanished.
_FOUNDATION_FLAGS = frozenset({
    "metal_verified", "fineness_verified", "weight_rough_verified",
    "diameter_mm_verified", "mint_verified", "year_verified", "ruler_verified",
    "verified",
})

# A V1 foundation's own record that the enrichment reads from `members[0]`
# (`_take_first_non_none`) or from `[final_entry]` when it has no class: the
# curator's prose and the years the V1 curator recorded (CLAUDE.md «source
# years are immutable»; `_MIGRATION_PRESERVED_FIELDS` carries the same set
# when a foundation is purged). Source data a harvest can supply — citations,
# catalogue numbers, readings, mint, metal — is deliberately NOT here
# (curator 2026-10-23: V1 untouched, the harvests are expected to cover it).
_FOUNDATION_OWN = frozenset({
    "inscription_obv", "inscription_rev", "weight_rough_label",
    "verification_note",
    "year_first", "year_last", "year_ranges", "year_label",
})


_YEAR_FAMILY = frozenset({"year_first", "year_last", "year_label", "year_ranges",
                          "year_verified", "year_is_reign_span"})

# A value a class can carry in a scalar slot that is not a value at all.
_PLACEHOLDERS = frozenset({"(?)", ""})


def _head_class_order(fc: dict, composed, unified_by_id: dict) -> list[str]:
    """The final's classes with its HEAD class first — the one the final's
    `label` names (D49: the label is the head class's), else the class with
    the final's own id, else the highest-authority class — the rest by
    authority, then id. With the self-union off the first class decides a
    scalar the skeleton no longer carries (nominal, the note template, a
    single-slot catalogue register); by id alone an IKMK class outranked
    the Hede class of a final labelled `unified-dk-hede-nf3h8` (2026-10-23:
    «1 Taler» for «1 Speciedaler», 98 Hede-headed finals with the IKMK /
    KMM note template)."""
    fid, label = fc.get("id"), fc.get("label")

    def _key(mid: str):
        u = unified_by_id.get(mid) or {}
        lab = str(u.get("label") or mid)
        # exact label, or the label's sub-letter class (a final labelled
        # `unified-dk-hede-nf3h8` whose Hede class is `…-nf3h8b`)
        is_label = bool(label) and (lab == label or lab.startswith(str(label)))
        is_self = mid == fid
        auth = _authority_score(lab[len("unified-"):] if lab.startswith("unified-") else lab)
        # authority before the final's own id: D49 gave the final the id of
        # whichever class came first, which is no statement about the coin
        return (not is_label, -auth, not is_self, mid)
    return sorted(composed, key=_key)


def _first_real(members, field):
    """`_take_first_non_none` that also skips a placeholder («(?)»): a class
    whose head record has no nominal carries the literal «(?)», and as the
    head class it won over the other class's real value (2 finals,
    2026-10-23)."""
    for m in members:
        v = m.get(field)
        if v is None or (isinstance(v, str) and v.strip() in _PLACEHOLDERS):
            continue
        return v
    return None


def _skeleton(fc: dict) -> dict:
    """The final reduced to its own contribution (see `_SKELETON_CARRY`); a
    held field travels with its `_verified` companion; a foundation keeps its
    `_FOUNDATION_IMMUTABLE_FIELDS`."""
    keep = set(_SKELETON_CARRY)
    if not _is_promoted(fc):
        keep |= _FOUNDATION_IMMUTABLE_FIELDS | _FOUNDATION_FLAGS | _FOUNDATION_OWN
    h = fc.get("_curation_holds")
    held = set(h.keys() if isinstance(h, dict) else (h or []))
    for f in held:
        keep.add(f)
        keep.add(f"{f}_verified")
    # A year hold names one field («year_ranges», «year_first», …) but the
    # enrichment reads the frozen years as a family: a stored single year has
    # no `year_ranges` key, so a hold on `year_ranges` alone carried nothing
    # and the year-hold path read None (c4h144a lost its 1629, 2026-10-23).
    if held & _YEAR_FAMILY:
        keep |= _YEAR_FAMILY
    # An explicit «not attested» (`*_verified: false`) is a claim about a
    # value, made by the curator or by an absorb pass (the undated-coin
    # placeholders, the NGC attributed spans); no member can supply it and
    # the schema default is true, so dropping it would silently upgrade the
    # value to «attested» (§4). Carried on every final; a member that does
    # attest the value still wins through the OR-merge in the enrichment.
    # (First switch run: 173 promoted finals lost the «(?)» on their year.)
    for k, v in fc.items():
        if v is False and (k.endswith("_verified") or k == "verified"):
            keep.add(k)
    sk = {k: copy.deepcopy(v) for k, v in fc.items() if k in keep}
    # The stored year hedges travel with a carried year False, so the
    # enrichment can tell when that False has lost its only reason
    # (curator 2026-11-19). Consumed by `_enrich_final_entry`, never written.
    if fc.get("year_verified") is False:
        sk["__stored_year_unc__"] = copy.deepcopy(
            (fc.get("uncertainty") or {}).get("year") or [])
    # The stored key order, so the rebuilt entry serialises as the stored
    # one did (the order of a final is historical, not canonical — three
    # orders of nominal / ruler / fraction / mintmaster coexist) and a
    # second run is byte-identical. Consumed by `_enrich_final_entry`.
    sk["__order__"] = list(fc.keys())
    return sk


def _norm_km_register(r) -> str:
    c = str(r).strip().lower()
    return "nor" if c in ("no", "false") else c


def _drop_relabelled_km(members: list[dict], entity_id: str | None) -> list[dict]:
    """Drop from the final's own KM (members[0]) a number filed under a
    Krause volume in which no member gives that number any more, when the
    members DO give the same number under another volume.

    The final self-unions its stored catalogue with its members' (D18), so a
    volume reading that changed upstream — a bare number once read in the
    entity's volume, now named explicitly by its source as another volume —
    left the old volume behind: KM 696 under both `sh` and `dk` on the
    Rigsbankdaler 1826, while every member says `dk`. That is a relabel, not a
    second number. A number no member gives at all is left alone (the
    self-union keeps it, as before), and so is a number a member gives with no
    resolvable volume. `_curation_holds` on catalog / catalog.km wins."""
    if len(members) < 2:
        return members
    fc = members[0]
    h = fc.get("_curation_holds")
    held = set(h.keys() if isinstance(h, dict) else (h or []))
    if held & {"catalog", "catalog.km"}:
        return members
    km = (fc.get("catalog") or {}).get("km")
    if not isinstance(km, dict):
        return members
    from lib.km_registers import entity_register, split_km
    supplied: dict[str, set[str]] = defaultdict(set)
    for m in members[1:]:
        if not isinstance(m, dict):
            continue
        mk = (m.get("catalog") or {}).get("km")
        if mk in (None, "", []):
            continue
        default = entity_register(m.get("issuing_entity")) or "?"
        for v in (mk if isinstance(mk, list) else [mk]):
            if isinstance(v, dict):
                for r, x in v.items():
                    for n in split_km(x):
                        supplied[n].add(_norm_km_register(r))
            else:
                for n in split_km(v):
                    supplied[n].add(default)
    new_km: dict = {}
    changed = False
    for r, x in km.items():
        nums = split_km(x)
        reg = _norm_km_register(r)
        keep = [n for n in nums
                if not (n in supplied and "?" not in supplied[n]
                        and reg not in supplied[n])]
        if len(keep) != len(nums):
            changed = True
        if keep:
            new_km[r] = keep if (isinstance(x, list) or len(keep) > 1) else keep[0]
    if not changed:
        return members
    cat = dict(fc.get("catalog") or {})
    if new_km:
        cat["km"] = new_km
    else:
        cat.pop("km", None)
    return [{**fc, "catalog": cat}, *members[1:]]


def _unwrap_own_km(members: list[dict], entity_id: str | None) -> list[dict]:
    """The final's own KM (members[0]) in the entity's single own volume
    («{sh: '116'}» on a royal_holstein final) enters the merge as the bare
    number, so whether the volume is named or inferred is decided by the
    member seeds alone (`_merge_km_field`, named_regs) and a label the final
    once stored does not keep itself alive. Multi-volume dicts and a
    `_curation_holds` on catalog / catalog.km are left as they are."""
    if not members:
        return members
    fc = members[0]
    h = fc.get("_curation_holds")
    held = set(h.keys() if isinstance(h, dict) else (h or []))
    if held & {"catalog", "catalog.km"}:
        return members
    km = (fc.get("catalog") or {}).get("km")
    if not isinstance(km, dict) or len(km) != 1:
        return members
    (reg, val), = km.items()
    from lib.km_registers import ENTITY_TO_KM_REGISTER
    if _norm_km_register(reg) != ENTITY_TO_KM_REGISTER.get(entity_id or ""):
        return members
    cat = dict(fc.get("catalog") or {})
    cat["km"] = val
    return [{**fc, "catalog": cat}, *members[1:]]


def _apply_catalog_km_hold(enriched: dict, fc: dict) -> None:
    """`_curation_holds: {catalog.km: "why"}` freezes ONLY the KM register of
    a final, in the exact shape stored (2026-10-23, km-105-chr-v-1683). A
    hold on the whole `catalog` would also freeze every other index; the
    point is the Krause VOLUME tags (`{dk: '73', sh: '105'}`), which no seed
    carries — the merger reads a bare KM's volume from the entity, so a
    Glückstadt coin's Danish KM 73 and German KM 105 both land in `sh` and
    the tags a curator set are lost on every rebuild. The other registers
    keep following the members."""
    h = fc.get("_curation_holds")
    held = set(h.keys() if isinstance(h, dict) else (h or []))
    if "catalog.km" not in held:
        return
    km = (fc.get("catalog") or {}).get("km")
    if km is None:
        return
    cat = enriched.get("catalog")
    if not isinstance(cat, dict):
        cat = {}
        enriched["catalog"] = cat
    cat["km"] = copy.deepcopy(km)


def _scope_decision_keys() -> set[str]:
    """Every id an assignment INTO a scoped Fuß resolves to, across all
    entities: a final the curator moves into the Fuß is in scope before
    absorb applies the move, and so is one whose stored `fuss` the rebuild
    would lose (the Lybsk final c-bbb03d20 went to seed_unsorted, 2026-10-24)."""
    global _SCOPE_DECISION_KEYS
    if _SCOPE_DECISION_KEYS is None:
        keys: set[str] = set()
        for p in sorted(V2_CLASSIFICATION_DECISIONS.glob("*.yml")):
            for a in _load_yaml(p).get("assignments") or []:
                if (isinstance(a, dict) and a.get("coin_id")
                        and not a.get("superseded_by")
                        and a.get("fuss") in REBUILD_FUSS):
                    keys |= _decision_keys(a["coin_id"])
        _SCOPE_DECISION_KEYS = keys
    return _SCOPE_DECISION_KEYS


def _rebuilds(fc: dict) -> bool:
    """Is this final rebuilt from its members (its skeleton, never its stored
    copy)? Every final with the self-union off; else a final of a scoped Fuß
    — by its stored `fuss` or by an assignment reaching its id or classes."""
    if not SELF_UNION_ENABLED:
        return True
    if not REBUILD_FUSS:
        return False
    if fc.get("fuss") in REBUILD_FUSS:
        return True
    ids = {str(fc.get("id"))} | {str(m) for m in fc.get("composed_of") or []}
    return bool(ids & _scope_decision_keys())


def _own(fc: dict) -> dict:
    """`fc` as the enrichment's `final_entry` / first member: the skeleton
    when the final is rebuilt (`_rebuilds`), the stored final otherwise."""
    return _skeleton(fc) if _rebuilds(fc) else fc


def _apply_migrated_merge_fields(entry: dict, fid: str,
                                 composed: list[str],
                                 curator_migrations: dict[str, dict]) -> None:
    """Union a purged stale foundation's merge-fields onto its NEW HOST.

    The stale-foundation purge drops a V1-bootstrap foundation once the merger
    has consolidated its source seed into a different unified host, and snapshots
    what must survive into `curator_migrations[host]` — including, under the
    `__merge__sources` key, the foundation's OWN citations (§9a: «Reconciliation
    NEVER replaces `sources` — always UNION»).

    That table used to be read on the bulk-promote path only. A host that is
    already a final is never bulk-promoted, so its migration was built and then
    silently discarded, and every citation living solely on the retired
    foundation went with it. The purge line still reported the entry as «merged
    into peers» — the merge simply never reached the peer.

    Caught 2026-08-02 on `unified-kmk-279034` and `unified-kmk-642893`
    (danish_realm): both retired into hosts that already existed as finals,
    dropping KMM 307931 / 307934 / 642976 — three museum specimens present in
    the harvest cache and cited by nothing afterwards.

    Only MERGE-shaped fields are applied here. The replace-shaped classification
    fields deliberately stay on the bulk-promote path: an existing final already
    carries its own curator classification, and a retired peer must not clobber
    it.
    """
    migrated = curator_migrations.get(fid)
    if migrated is None:
        # The host may be composed INTO this final under a different id
        # (a `km-*` foundation whose composed_of lists the unified host).
        for mid in composed:
            if mid in curator_migrations:
                migrated = curator_migrations[mid]
                break
    if not migrated:
        return
    # Classification travels only onto an UNCLASSIFIED host, and only when
    # every retired peer agrees on it (2026-10-17). A merge that renames a
    # classified class — its seeds re-grouped under another unified id, so
    # the old final retires into a host that was a seed_unsorted singleton —
    # used to land the coin in seed_unsorted: the replace-shaped fields were
    # applied on the bulk-promote path only, and an existing host is never
    # bulk-promoted. A host that already carries a classification keeps it.
    # De-duplicated by a canonical key, not by `set()`: `phase` may be a
    # per-location dict ({denmark: …, schleswig_holstein: …}), which is
    # unhashable — `set()` crashed absorb on royal_holstein (2026-10-18).
    classes: dict[str, tuple] = {}
    for cls in migrated.get("__classes__") or []:
        classes.setdefault(_json.dumps(cls, sort_keys=True, default=str), cls)
    if len(classes) == 1 and entry.get("fuss") in (None, "", "seed_unsorted"):
        entry["fuss"], entry["phase"], entry["kind"] = next(iter(classes.values()))
    for key, value in migrated.items():
        if not key.startswith("__merge__"):
            continue
        bare = key[len("__merge__"):]
        existing = list(entry.get(bare) or [])
        seen = {e["url"] for e in existing
                if isinstance(e, dict) and e.get("url")}
        for v in (value if isinstance(value, list) else [value]):
            url = v.get("url") if isinstance(v, dict) else None
            if url and url in seen:
                continue
            if url:
                seen.add(url)
            existing.append(v)
        if existing:
            entry[bare] = existing


def _enrich_final_entry(final_entry: dict, members: list[dict],
                        entity_id: str | None) -> tuple[dict, list]:
    """Re-derive enrichment fields on a final entry from itself + members
    listed in composed_of. Foundation-immutable fields stay untouched.

    `members` includes the final entry itself FIRST (highest authority —
    foundation wins on scalar gap-fill) and every composed_of member
    after (from seed_unified). Authority sort within members preserves
    foundation-first ordering.
    """
    conflicts: list = []
    # Foundation-immutable fields: copy from final_entry verbatim
    out = {k: v for k, v in final_entry.items()
           if k in _FOUNDATION_IMMUTABLE_FIELDS}
    out["id"] = final_entry["id"]

    # A curator's ruler correction on a member (`_source_errata` field ruler,
    # carried up as the class's `_errata_applied`) outranks the ruler the
    # foundation froze on an earlier absorb (curator 2026-10-18). Without it a
    # KMM «Frederik 3» corrected to Frederik I stayed «Frederik III.» on a coin
    # that kept its final. Only one agreed correction applies; a ruler hold on
    # the final still wins.
    _rh = final_entry.get("_curation_holds")
    _rh = set(_rh.keys() if isinstance(_rh, dict) else (_rh or []))
    if "ruler" not in _rh:
        _rc = {str(r["correct"]) for m in members[1:] if isinstance(m, dict)
               for r in (m.get("_errata_applied") or [])
               if isinstance(r, dict) and r.get("field") == "ruler"
               and r.get("correct") not in (None, "")}
        # in the display form the merger writes (an erratum may spell the
        # king «Christian I.», the German ordinal — 2026-10-26)
        from lib.ruler_reigns import canonical_ruler_display
        _rc = {canonical_ruler_display(r, entity_id)[0] for r in _rc}
        if len(_rc) == 1:
            out["ruler"] = next(iter(_rc))

    # A reckoning qualifier the class carries on the same name — «2 Skilling»
    # frozen on the foundation, «2 Skilling Lybsk» on its class — reaches the
    # final (curator 2026-11-11: lybsk / norsk / dansk must not be lost;
    # `_adds_reckoning`). Only that addition: a different name stays frozen,
    # and a nominal hold wins.
    if "nominal" not in _rh:
        _rk = _reckoning_nominal(out.get("nominal"), members[1:])
        if _rk:
            out["nominal"] = _rk
        out["nominal"] = _danske_form(out.get("nominal"))

    # «non-None wins over None» gap-fill: when a foundation descriptive field
    # is None, adopt the first composed_of member's non-None value. Members are
    # authority-sorted (foundation first), so members[1:] are the seed_unified
    # entries whose values the merger already resolved (incl. its transition-
    # year ruler-null rule). Never overrides a non-None foundation value;
    # never touches fuss/phase/kind (see _FOUNDATION_GAPFILL_FIELDS).
    for _fld in _FOUNDATION_GAPFILL_FIELDS:
        if out.get(_fld) is None or (isinstance(out.get(_fld), str)
                                     and out[_fld].strip() in _PLACEHOLDERS):
            _ph = None
            for _m in members[1:]:
                _mv = _m.get(_fld)
                if _mv in (None, []):
                    continue
                if isinstance(_mv, str) and _mv.strip() in _PLACEHOLDERS:
                    _ph = _ph or _mv   # a real value anywhere beats it; else it stays
                    continue
                out[_fld] = _mv
                break
            else:
                if out.get(_fld) is None and _ph is not None:
                    out[_fld] = _ph

    # issuing_entity — subset-scalar → joint upgrade (2026-07-10). A foundation
    # freezes issuing_entity verbatim (it is in _FOUNDATION_IMMUTABLE_FIELDS), so
    # a foundation-reset final can carry a STALE SCALAR left over from before the
    # coin's second mint / cross-entity joint was resolved. When that scalar is a
    # SUBSET of a composed_of member's list-form (joint) issuing_entity — the
    # merger's mint-derived value on the seed_unified bridge, which is
    # authoritative AND strictly richer — adopt the joint. Fires ONLY for the
    # subset case (S ∈ L, len(L) > 1), so a genuine commission strike (issuer ≠
    # mint, S ∉ L) is left untouched; an explicit `issuing_entity` curation-hold
    # also opts out. Fixes joint-mint finals whose immutable scalar hid the joint
    # badge — c3h14 (Flensburg+Roskilde), c8h4a / c8h8ba / c8h8bb (Altona+Kbh).
    _ie = out.get("issuing_entity")
    _ie_holds = set(final_entry.get("_curation_holds") or [])
    if isinstance(_ie, str) and "issuing_entity" not in _ie_holds:
        for _m in members[1:]:
            _mie = _m.get("issuing_entity")
            if isinstance(_mie, list) and len(_mie) > 1 and _ie in _mie:
                out["issuing_entity"] = list(_mie)
                break

    # year_ranges UNION across members (D19), with a refresh path for
    # pure-absorbed foundations:
    # When `final_entry` is itself a `unified-*` foundation whose
    # composed_of references a SINGLE seed_unified member with the same
    # id (i.e. the foundation IS just a pulled-through seed_unified copy
    # from a previous absorb run, no curator additions), trust the
    # seed_unified member's year_ranges directly. Otherwise — curator-
    # composed foundation with N>=2 members or a foreign id — union
    # across all members so curator-attested years and seed-attested
    # years both survive.
    final_id = final_entry.get("id") or ""
    composed = final_entry.get("composed_of") or []
    pure_absorbed = (
        _is_promoted(final_entry)
        and len(composed) == 1
        and composed[0] == final_id
    )
    seed_member = None
    if pure_absorbed and len(members) >= 2:
        # Curator year-freeze wins even on a pure-absorbed foundation.
        # `_curation_holds: {year_ranges|year_first}` marks a hand-corrected
        # year that the seed's (often loose / mis-read «ND(a-b)») value must
        # NOT overwrite. The pure-absorbed fast-path below trusts the seed
        # member's year_ranges directly; without this guard it silently
        # reverts the curation — e.g. sonderburg numismaster-120994, curator-
        # corrected to 1622 (Numista N#151529) but seed «ND(1618-22)» carries
        # the range-start 1618. Mirrors the hold-honouring `else` branch.
        _holds = final_entry.get("_curation_holds")
        _hk = set(_holds.keys() if isinstance(_holds, dict) else (_holds or []))
        if "year_ranges" in _hk or "year_first" in _hk:
            authoritative_yr = _union_year_ranges([final_entry])
        else:
            # `members` is [final_entry, seed_unified_member]. Pick the
            # seed_unified one (member with the matching id, NOT the final
            # entry itself) and use its year_ranges as authoritative.
            seed_member = next(
                (m for m in members[1:] if m.get("id") == final_id),
                None,
            )
            if seed_member is not None:
                authoritative_yr = _union_year_ranges([seed_member])
            else:
                authoritative_yr = _union_year_ranges(members)
    else:
        # Curator foundation with seed_unified composed_of members.
        # The foundation's stored `year_first/year_last/year_ranges`
        # are themselves OUTPUTS of prior absorb-run unions, so they
        # can carry years from a stale seed_unified state (e.g.
        # parser-bug years that have since been removed). Re-derive
        # cleanly: when seed_unified members exist, use ONLY them
        # for the year-ranges union — they accumulate everything
        # attested across all current sources. Curator intent that
        # genuinely needs to override (rare) is expressible via
        # `_curation_holds: {year_ranges: "reason"}` on the V1 entry.
        # When no seed_unified members exist (pure-curator entry,
        # composed_of empty), preserve foundation's own year info.
        seed_unified_members = members[1:]
        if seed_unified_members:
            holds = final_entry.get("_curation_holds")
            holds_keys = set(holds.keys() if isinstance(holds, dict)
                             else (holds or []))
            if "year_ranges" in holds_keys or "year_first" in holds_keys:
                # Curator explicitly froze year data — OVERRIDE: the frozen
                # foundation year is authoritative; member year-ranges
                # (including loose reign-window placeholders) must NOT widen
                # it. Was union-preserve until 2026-06-15 — the union let a
                # galster reign-window member (1481-1513, year_verified=false)
                # widen the curated 1497 on unified-dk-bruun-3839, so the hold
                # only froze the display label while year_first/last still
                # leaked to the reign window (and year_first drives §8.2 phase
                # placement). Override blast radius: 0 existing coins — that
                # entry is the only one carrying a year-hold.
                authoritative_yr = _union_year_ranges([final_entry])
            else:
                authoritative_yr = _union_year_ranges(seed_unified_members)
        else:
            authoritative_yr = _union_year_ranges(members)
    # No member attests ANY year, but the ruler is known: give the coin its
    # ruler's reign window as a placeholder (curator direction 2026-10-17:
    # «вставляти роки правління з (?), щоб монета не зникала»). Without a year
    # the page assembly drops the coin («no year information»). The reign-span
    # override below then marks it year_verified: false + year_is_reign_span,
    # so it renders «(?)» and never drives phase outer-span expansion. It is a
    # final-layer placeholder only: years are re-derived from the live members
    # on every absorb, so the first attested year replaces it. A curator year
    # hold leaves the coin alone.
    _reign_placeholder = False
    if authoritative_yr is None:
        _yh = final_entry.get("_curation_holds")
        _yhk = set(_yh.keys() if isinstance(_yh, dict) else (_yh or []))
        if not (_yhk & {"year_ranges", "year_first", "year_last", "year_label"}):
            # Whose window it is matters: a Gottorp duke reads the ducal
            # table, an open alternative («Christian I/Hans ?») spans both
            # reigns, and a qualified name the tables do not know («Frederik 3
            # som ærkebiskop») stays undated (lib.ruler_reigns).
            # Before the ruler: an MB number (the Hauberg/MB concordance
            # gives that type's own ruler and years) and a nominal struck in
            # one period only (the Kobbersterling) — both for the Danish
            # crown's issuers only, where those catalogues apply (curator
            # 2026-10-17, undated-coins plan row 3; lib.mb_concordance).
            _ie = out.get("issuing_entity")
            _ies = set(_ie) if isinstance(_ie, list) else {_ie}
            _rw0 = None
            if _ies & _DANISH_CROWN_ENTITIES:
                # `out["catalog"]` is assembled further down — read the MB
                # numbers from the members themselves.
                _mb = []
                for _m in members:
                    _v = (_m.get("catalog") or {}).get("mb")
                    for _x in (_v if isinstance(_v, list) else [_v]):
                        if _x and str(_x) not in _mb:
                            _mb.append(str(_x))
                _rw0 = (_mb_window(_mb) if _mb else None) or _nominal_window(
                    out.get("nominal"), out.get("metal") or next(
                        (_m.get("metal") for _m in members if _m.get("metal")), None))
            if _rw0 is None:
                _rw0 = _reign_window_placeholder(out.get("ruler"), _ie)
            if _rw0 is not None:
                authoritative_yr = [[_rw0[0], _rw0[1]]]
                _reign_placeholder = True
    if authoritative_yr is not None:
        if len(authoritative_yr) == 1 and authoritative_yr[0][0] == authoritative_yr[0][1]:
            out["year_first"] = authoritative_yr[0][0]
            out["year_last"] = authoritative_yr[0][1]
        else:
            out["year_first"] = min(r[0] for r in authoritative_yr)
            out["year_last"] = max(r[1] for r in authoritative_yr)
            out["year_ranges"] = authoritative_yr
    # year_label — ALWAYS synthesise from the resolved year_ranges
    # (via `_format_year_label`). This guarantees the display label
    # reflects the merged truth «1611, 1613-1614, 1618-1620» rather
    # than a single source's loose «1611-1619» that may have been
    # supplanted by discrete attestations during cross-source merge.
    #
    # The curator-foundation case is the exception: when a V1-curator
    # entry has frozen year info via `_curation_holds: {year_label}`,
    # the curator's hand-written label survives regen unchanged.
    holds = final_entry.get("_curation_holds")
    holds_keys = set(holds.keys() if isinstance(holds, dict)
                     else (holds or []))
    if "year_label" in holds_keys and final_entry.get("year_label"):
        out["year_label"] = final_entry["year_label"]
    elif authoritative_yr is not None:
        out["year_label"] = _format_year_label(authoritative_yr)
    elif "year_first" in out and "year_last" in out:
        out["year_label"] = (str(out["year_first"]) if out["year_first"] == out["year_last"]
                              else f"{out['year_first']}-{out['year_last']}")

    # year_verified OR-merge (any source attests counts)
    yv = _or_merge_verified(members, "year_verified")
    if yv is not None:
        out["year_verified"] = yv

    # year_note (a curator year_window's explanation) comes from the live
    # members only, so it leaves with the window.
    out.pop("year_note", None)
    out.pop("year_basis_note", None)
    out.pop("year_first_approx", None)
    out.pop("year_first_or", None)
    out.pop("year_last_or", None)
    for _m in (members[1:] if len(members) > 1 else members):
        if isinstance(_m, dict) and _m.get("year_note"):
            out["year_note"] = dict(_m["year_note"])
            if _m.get("year_basis_note"):
                out["year_basis_note"] = dict(_m["year_basis_note"])
            break
    # «~» before the first year: from the live members only, like year_note.
    for _m in (members[1:] if len(members) > 1 else members):
        if isinstance(_m, dict) and _m.get("year_first_approx"):
            out["year_first_approx"] = True
            break
    for _f in ("year_first_or", "year_last_or"):
        for _m in (members[1:] if len(members) > 1 else members):
            if isinstance(_m, dict) and _m.get(_f):
                out[_f] = _m[_f]
                break

    # standards (attribution `field: standard`): from the live members only,
    # so they leave with the attribution (curator 2026-12-10).
    out.pop("standards", None)
    out.pop("standards_note", None)
    for _m in (members[1:] if len(members) > 1 else members):
        if isinstance(_m, dict) and _m.get("standards"):
            out["standards"] = [dict(x) for x in _m["standards"]]
            if _m.get("standards_note"):
                out["standards_note"] = dict(_m["standards_note"])
            break

    # year_conflict (merger's `_year_attestation`): the live members' sides,
    # unioned by seed — never the final's stored copy.
    out.pop("year_conflict", None)
    _yc: dict[str, list[dict]] = {"confident": [], "uncertain": []}
    _yc_seen: set[tuple[str, str]] = set()
    for _m in (members[1:] if len(members) > 1 else members):
        for _side in ("confident", "uncertain"):
            for _r in ((_m.get("year_conflict") or {}).get(_side) or []
                       if isinstance(_m, dict) else []):
                if isinstance(_r, dict) and (_side, _r.get("seed")) not in _yc_seen:
                    _yc_seen.add((_side, _r.get("seed")))
                    _yc[_side].append(dict(_r))
    if _yc["confident"] and _yc["uncertain"]:
        out["year_conflict"] = _yc

    # Coin.uncertainty: unioned from the live members only, never the final's
    # stored copy (docs/plans/uncertainty_markers.md).
    from lib import uncertainty as _unc
    out.pop("uncertainty", None)
    _u = _unc.union([_m for _m in (members[1:] if len(members) > 1 else members)
                     if isinstance(_m, dict)])
    if _u:
        out["uncertainty"] = _u

    # A stale «(?)» whose only reason has left (curator 2026-11-19). The
    # year_verified OR-merge reads the final's stored flag as a member, so a
    # False the final once took from a member's year hedge outlives the hedge
    # — the plain datings («ND (1670)», «(1616-59)») stopped counting as
    # hedges and 96 finals kept «(?)» with nothing behind it. The stored False
    # is dropped when every hedged year entry the final carried came from a
    # seed that is still a member and now records no year entry, and no live
    # member flags the year itself. V1 foundations included: the curator
    # dropped the flag on all 13 such foundations on 2026-11-19 («одобрюю»);
    # a hold still freezes it. A reign span is re-flagged below.
    if (out.get("year_verified") is False
            and "year_verified" not in holds_keys):
        _live = [_m for _m in members[1:] if isinstance(_m, dict)]
        _stored = [e for e in (final_entry.get("__stored_year_unc__")
                               or (final_entry.get("uncertainty") or {}).get("year") or [])
                   if isinstance(e, dict) and e.get("kind") == "hedged"]
        _live_seeds = {str(s) for _m in _live for s in (_m.get("composed_of") or [])} \
            | {str(_m.get("id")) for _m in _live}
        _now = {str(e.get("seed")) for e in ((_u or {}).get("year") or [])}
        if (_live and _stored
                and not any(_m.get("year_verified") is False for _m in _live)
                and all(e.get("seed") and str(e["seed"]) in _live_seeds
                        and str(e["seed"]) not in _now for e in _stored)):
            out.pop("year_verified", None)

    # nominal_equiv / nominal_verified travel with the nominal they belong to:
    # taken from the live member whose nominal the final shows (2026-10-26).
    for _k in ("nominal_equiv", "nominal_verified"):
        out.pop(_k, None)
    for _m in (members[1:] if len(members) > 1 else members):
        if isinstance(_m, dict) and _m.get("nominal") == out.get("nominal"):
            if _m.get("nominal_equiv"):
                out["nominal_equiv"] = _m["nominal_equiv"]
            if _m.get("nominal_verified") is False:
                out["nominal_verified"] = False
            break

    # year_alts / ruler_alts — union across members (foundation first), deduped
    # by (value, source). The merger emits them from the seeds' `year_mark` /
    # `ruler_mark`; the final never carries one the current members do not, so
    # a mark removed on the seed disappears here on the next absorb.
    for _fld in ("year_alts", "ruler_alts", "mint_alts", "nominal_alts", "metal_alts"):
        _alts: list[dict] = []
        _alt_seen: set[tuple[str, str]] = set()
        for _m in members:
            for _a in (_m.get(_fld) or []):
                if not isinstance(_a, dict) or not _a.get("value") or not _a.get("source"):
                    continue
                _k = (str(_a["value"]), str(_a["source"]))
                if _k not in _alt_seen:
                    _alt_seen.add(_k)
                    _alts.append(dict(_a))
        # Only members[1:] (the live seed_unified side) may introduce an alt;
        # the foundation's own copy is kept only while a live member still
        # carries it. A bulk-promoted class is enriched with itself as the
        # only member — it IS the live side then (without this a newly
        # promoted or relocated coin lost its KMM «(!)» ruler, 2026-10-18).
        # The kind and reason are the live ones: a reason reworded on the seed
        # must reach final, the foundation only keeps the order (2026-12-03).
        _live: dict[tuple[str, str], dict] = {}
        for _m in (members[1:] if len(members) > 1 else members):
            for _a in (_m.get(_fld) or []):
                if isinstance(_a, dict) and _a.get("value") and _a.get("source"):
                    _live.setdefault((str(_a["value"]), str(_a["source"])), _a)
        _alts = [dict(_live[_k]) for _k in
                 ((str(a["value"]), str(a["source"])) for a in _alts) if _k in _live]
        if _alts:
            out[_fld] = _alts
        else:
            out.pop(_fld, None)

    # Reign-span override (curator direction 2026-07-09). When the resolved
    # year range is EXACTLY a ruler's reign window — «Christian IV 1588-1648»,
    # «Frederik I 1523-1533» — the year is not an attested mint date but a
    # placeholder for an unknown one (the cataloguer tagged the piece with the
    # reign). Force year_verified: false so the renderer shows «(?)» AND the
    # coin never drives phase outer-span expansion (build._expand_outer_phase_span),
    # regardless of what any source «attested». Reign windows come from the
    # central `lib.ruler_reigns` table. Skipped when the curator has frozen
    # year_verified via `_curation_holds` — an explicit curator flag wins.
    if "year_verified" not in holds_keys and authoritative_yr is not None:
        _rw = _reign_window(_norm_ruler(out.get("ruler")))
        # Exact table match, or the same reign as a source writes it (KMM's
        # «Hans 1483-1513»; lib.ruler_reigns.is_reign_span, 2026-10-19).
        if len(authoritative_yr) == 1 and (
                (_rw is not None and list(authoritative_yr[0]) == [_rw[0], _rw[1]])
                or _is_reign_span(out.get("ruler"), out.get("issuing_entity"),
                                  authoritative_yr[0][0], authoritative_yr[0][1])):
            out["year_verified"] = False
            # Flag WHICH kind of unverified this is: a reign-placeholder, not an
            # imprecise estimate (schema.year_is_reign_span). Data-only — render
            # + expansion already key on year_verified=False; the flag lets an
            # audit tell «1588-1648 reign» apart from «1496-1497 approximate».
            _set_reign_span_flag(out)
        elif (_rw is not None and out.get("year_is_reign_span") is True
                and _reign_lookup_is_exact(out.get("ruler"))):
            # …and the reverse, which the rule used to be unable to express.
            # The flag is carried verbatim across regens (it is in the
            # foundation-immutable set, so a curator's hand-set flag on a
            # German duke survives), and the override could only ever SET it.
            # So a coin whose year stops being the reign window keeps saying
            # it is one: f3h81 went from «1648-1670» to an attested 1669 when
            # a parser fix gave the row its own year, and still rendered «(?)»
            # as a reign placeholder afterwards.
            #
            # Clearing it here is safe precisely because the flag means one
            # narrow thing: «this range EQUALS the ruler's reign window». We
            # have just measured that it doesn't. A curator flag on a ruler
            # `_reign_window` can't resolve is untouched — that path never
            # reaches this branch, since `_rw is None` leaves the whole
            # override alone. The paired year_verified: False goes with it,
            # but only when nothing else asserts it. Note that `yv` is NOT the
            # thing to ask: `members[0]` is the foundation itself, so the stale
            # False this very rule wrote in a previous run re-elects itself
            # through the OR-merge. The question is whether any OTHER member
            # says anything about year_verified; if none does, the field goes
            # back to its default and the «(?)» comes off.
            out.pop("year_is_reign_span", None)
            others = _or_merge_verified(members[1:], "year_verified")
            if others is not None:
                out["year_verified"] = others
            elif out.get("year_verified") is False:
                out.pop("year_verified", None)

    # The placeholder is a reign span by construction, whatever the override
    # above concluded: for a Gottorp duke or an open alternative («Christian
    # I/Hans ?») it compares against the first KING's window and does not match.
    if _reign_placeholder and "year_verified" not in holds_keys:
        out["year_verified"] = False
        _set_reign_span_flag(out)

    # A year that is the ruler's reign is an inference; say so in
    # Coin.uncertainty when no member already recorded it.
    if out.get("year_is_reign_span") and out.get("year_verified") is False:
        _yu = (out.get("uncertainty") or {}).get("year") or []
        # A member that prints this very span (merger: a source's dating that
        # matches the reign) already explains it; the reign is not ours then.
        if not any(e.get("how") == "reign"
                   or str(e.get("value") or "") == str(out.get("year_label") or "")
                   for e in _yu):
            out.setdefault("uncertainty", {})["year"] = _yu + [
                _unc.make("reign", "ruler_reigns", value=out.get("year_label"))]

    # Ambiguity-split sweep across members: any member with a scalar
    # mint containing «eller / oder / or / /» indicators (Hede/Galster
    # cataloguer-documented uncertainty) is split in-place to list-form
    # AND its mint_verified forced to False. This matches the seed-writer
    # hygiene step and ensures stale foundation entries from pre-2026-05-25
    # absorb runs don't bleed legacy «X eller Y» scalars into the union.
    _AMBIG_MINT_RE = re.compile(
        r"\s*(?:\beller\b|\boder\b|\bor\b|\bell?\.|/)\s*", re.IGNORECASE)

    def _split_ambig(value):
        """Return (new_value, split_happened) — splits scalar AND list-form
        cases (legacy data may have «eller»-scalar embedded as a list item)."""
        if isinstance(value, str) and _AMBIG_MINT_RE.search(value):
            tokens = [t.strip() for t in _AMBIG_MINT_RE.split(value) if t.strip()]
            if len(tokens) >= 2:
                return tokens, True
        if isinstance(value, list):
            out_list = []
            did_split = False
            for item in value:
                if isinstance(item, str) and _AMBIG_MINT_RE.search(item):
                    tokens = [t.strip() for t in _AMBIG_MINT_RE.split(item) if t.strip()]
                    if len(tokens) >= 2:
                        out_list.extend(tokens)
                        did_split = True
                        continue
                out_list.append(item)
            if did_split:
                # De-dupe while preserving order
                seen = set()
                dedup = []
                for x in out_list:
                    if isinstance(x, str) and x not in seen:
                        seen.add(x)
                        dedup.append(x)
                return dedup, True
        return value, False

    for m in members:
        new_v, did = _split_ambig(m.get("mint"))
        if did:
            # Canonicalise each token after split so «København» and
            # «Kopenhagen» both fold to project-canonical «Kopenhagen».
            canonical = _canonicalise_mint(new_v)
            m["mint"] = canonical if canonical is not None else new_v
            m["mint_verified"] = False
    # Foundation-verified-override-cleanup: when a seed_unified member
    # explicitly publishes mint_verified=False AND its mint is multi-mint
    # list-form, the foundation's mint_verified=True is residue from
    # pre-ambiguity-split absorb runs. Force foundation to False so the
    # OR-merge below produces the correct unverified verdict. (OR-merge
    # alone cannot regress True → False; this explicit cleanup closes
    # that gap.)
    if len(members) >= 2 and members[0].get("mint_verified") is True:
        fc_mint = members[0].get("mint")
        if isinstance(fc_mint, list) and len(fc_mint) >= 2:
            for m in members[1:]:
                if (m.get("mint_verified") is False
                        and isinstance(m.get("mint"), list)
                        and set(m.get("mint", [])) == set(fc_mint)):
                    members[0]["mint_verified"] = False
                    break
    # mint UNION across members (D17 list-form when multi-mint)
    mint = _collect_mints(members)
    # A mint a live member marks «erroneous» (seed `mint_mark` → `mint_alts`
    # kind erroneous) leaves the final unless a live member still attests it;
    # otherwise the stored copy's self-union keeps re-adding the very value
    # the curator struck out (2026-11-08, ucoin 70717 «Copenhagen (FF)»).
    _live_m = members[1:] if len(members) > 1 else members
    _struck = {str(a.get("value")) for _m in _live_m if isinstance(_m, dict)
               for a in (_m.get("mint_alts") or [])
               if isinstance(a, dict) and a.get("kind") == "erroneous"}
    if _struck and mint is not None:
        _attested: set[str] = set()
        for _m in _live_m:
            _v = _m.get("mint") if isinstance(_m, dict) else None
            _attested.update(str(x) for x in (_v if isinstance(_v, list) else [_v]) if x)
        _ml = mint if isinstance(mint, list) else [mint]
        _kept = [x for x in _ml if str(x) not in _struck or str(x) in _attested]
        if _kept != _ml and _kept:
            mint = _kept if len(_kept) > 1 else _kept[0]
            # The joint issuing_entity was derived from the struck mint: when
            # every live member now gives one scalar entity that is part of
            # the stored joint, the final follows it (the mirror of the
            # subset-scalar → joint upgrade above; a curation hold opts out).
            _ie2 = out.get("issuing_entity")
            if (isinstance(_ie2, list) and len(_ie2) > 1
                    and "issuing_entity" not in _ie_holds):
                _mies = {(_m.get("issuing_entity") if isinstance(_m.get("issuing_entity"), str)
                          else None) for _m in _live_m if isinstance(_m, dict)}
                if len(_mies) == 1:
                    _s = next(iter(_mies))
                    if _s and _s in _ie2:
                        out["issuing_entity"] = _s
    # A mint only a source's own alternative names («København eller
    # Christiania», a hedged `uncertainty.mint` entry) does not stand beside
    # the mint the verified members give: it leaves the final — the stored
    # copy's self-union kept it — and the page shows it as a «(?)»
    # alternative from that entry (curator 2026-11-08, Frederik III Hede 39).
    if mint is not None:
        from lib.mint_registry import canon_for_alias as _cfa
        _ver: set[str] = set()
        _alt: set[str] = set()
        for _m in _live_m:
            if not isinstance(_m, dict):
                continue
            _v = _m.get("mint")
            if _m.get("mint_verified") is True:
                _ver |= {_cfa(str(x)) or str(x) for x in (_v if isinstance(_v, list) else [_v]) if x}
            for u in ((_m.get("uncertainty") or {}).get("mint") or []):
                if isinstance(u, dict) and u.get("kind") == "hedged" and u.get("how") == "alternatives":
                    for _n in re.split(r"\s+(?:eller|or|oder)\s+|\s*,\s*|/", str(u.get("as_printed") or "")):
                        if _n.strip() and _cfa(_n.strip()):
                            _alt.add(_cfa(_n.strip()))
        _alt -= _ver
        if _ver and _alt:
            _ml = mint if isinstance(mint, list) else [mint]
            _kept = [x for x in _ml if (_cfa(str(x)) or str(x)) not in _alt]
            if _kept and _kept != _ml:
                mint = _kept if len(_kept) > 1 else _kept[0]
    if mint is not None:
        out["mint"] = mint

    # Catalog: accumulate list-form on conflict (D18). Foundation entries
    # come first → their values take authority position in the list.
    cat, cat_conflicts = _deep_merge_catalog(
        _unwrap_own_km(_drop_relabelled_km(members, entity_id), entity_id),
        entity_id)
    if cat:
        out["catalog"] = cat
    conflicts.extend(cat_conflicts)

    # Metal — verified-wins (CLAUDE.md §4): when foundation carries an
    # unverified builder-inferred metal (e.g. ucoin's billon-by-
    # Müntzfuß-default) and a composed_of member attests verified
    # copper/silver/gold, the verified value wins. Without this rule
    # foundation's wrong inference outranks a real source attestation.
    # `members[0]` is the final itself, so the guard must not read a
    # foundation-vs-members disagreement as two sources in conflict; a stored
    # value with no `_curation_holds` is derived and follows its members.
    metal = _collect_metal(members, foundation_first=True,
                           foundation_holds=set(final_entry.get("_curation_holds") or []))
    if metal:
        out["metal"] = metal

    # Verification flags: OR-merge (D20)
    for field in ("metal_verified", "fineness_verified", "weight_rough_verified",
                  "diameter_mm_verified", "mint_verified", "verified"):
        v = _or_merge_verified(members, field)
        if v is not None:
            out[field] = v
    # ruler_verified (schema default True): False only when every seed_unified
    # member says False — the foundation's own absent key is not an attestation,
    # it is the previous absorb's output.
    _rv_src = members[1:] if len(members) > 1 else members
    if _rv_src and not any(bool(m.get("ruler_verified", True)) for m in _rv_src):
        out["ruler_verified"] = False

    # Multi-source measurement lists (D17 / §9a).
    # `skip_first_list=True` — the first member is the foundation (fc),
    # and its list-form values are absorb-cached from prior runs. The
    # cache may carry phantom readings from composed_of sources that
    # have since been split off (e.g. Galster ruler-scope split). Re-
    # derive from composed_of unified members only; foundation's scalar
    # (when present) still counts via the same call.
    #
    # Exception — bulk-promote path (`members = [unified_self]`,
    # `len(members) == 1`). Here `members[0]` IS the freshly-merged
    # unified entry, not a stale-cached foundation; its list-form
    # values came from the current seed/merger and should pass
    # through verbatim. Skipping them would silently drop every
    # per-source weight/fineness/diameter reading on every bulk-
    # promoted entry — observed cooccurrence with the catalog bug
    # (see comment above), same root cause.
    _skip_first = len(members) > 1
    fine = _collect_field_list(members, "fineness", skip_first_list=_skip_first)
    if fine:
        out["fineness"] = fine
    weights = _collect_field_list(members, "weight_rough_g", skip_first_list=_skip_first)
    if weights:
        out["weight_rough_g"] = weights
    # Catalogue type ranges — union over final + members (lib/weight_range).
    wranges = collect_weight_ranges([final_entry] + list(members))
    if wranges:
        out["weight_range_g"] = wranges
    # Silver in traces, no figure (FinenessTrace) — union, never a reading.
    ftrace = collect_fineness_traces([final_entry] + list(members))
    if ftrace:
        out["fineness_trace"] = ftrace
    diameters = _collect_field_list(members, "diameter_mm", skip_first_list=_skip_first)
    if diameters:
        out["diameter_mm"] = diameters

    # Honor `_curation_holds` for measurement fields, reconciling the two
    # rules that govern measurement merges:
    #   • §9a «preserve-all»: every distinct source reading of a list-form
    #     measurement (fineness / weight_rough_g / diameter_mm) is kept.
    #   • §4 «verified-wins»: a SOURCE-VERIFIED reading displaces an
    #     UNVERIFIED curator placeholder (which must NOT propagate).
    #
    # `skip_first_list=True` drops the foundation-self's readings on regen,
    # so a curator-set value that no source attests (e.g. the canonical
    # 23½-Karat .979 Nobel-fineness anchor) would otherwise vanish. Freezing
    # it via `_curation_holds: {fineness: "…"}` brings it back — but the way
    # it re-enters depends on what the sources now say:
    #
    #   (a) a source member attests the field VERIFIED while the hold is
    #       UNVERIFIED → §4: the source displaces the hold. `out[_hf]`
    #       (collected source readings) + the OR-merged `*_verified` flag
    #       already carry the source value; the held value is dropped.
    #   (b) otherwise (no verified source, OR the hold is itself verified)
    #       → §9a: UNION the held value with the collected source readings.
    #       A source's UNVERIFIED reading does NOT suppress the curator
    #       anchor and vice-versa — both survive as distinct list entries.
    for _hf, _vf in (("fineness", "fineness_verified"),
                     ("weight_rough_g", "weight_rough_verified"),
                     ("diameter_mm", "diameter_mm_verified")):
        if _hf not in holds_keys or final_entry.get(_hf) is None:
            continue
        held_verified = bool(final_entry.get(_vf))
        src_verified = (_or_merge_verified(members[1:], _vf)
                        if len(members) > 1 else None)
        if (not held_verified) and src_verified:
            # (a) §4 verified-wins: let the collected source readings +
            #     OR-merged verified flag stand; drop the unverified hold.
            continue
        # (b) §9a preserve-all: union the held value(s) with GENUINE source
        # readings. Subtlety: `_collect_field_list` round-trips the foundation's
        # own SCALAR hold into a FieldValue whose source it SYNTHESISES from the
        # coin id (`_source_label_from_id`, e.g. 0.77 on unified-dk-hede-… →
        # {value: 0.77, source: "hede"}). That collected entry is NOT a genuine
        # peer attestation — it is the held anchor itself. Blindly unioning it
        # back produced a schema-INVALID mixed list [0.77, {value:0.77,
        # source:"hede"}] (the `(value, source)` dedup can't collapse a bare
        # scalar with its own synthesised FieldValue). So: drop any collected
        # reading that is the anchor round-trip (source == the coin's own
        # id-label AND its value is already held). If nothing genuine remains,
        # keep the hold VERBATIM (a scalar anchor stays scalar — no fake source,
        # honours the «no source attests this fineness» curator note). Only
        # genuinely-new readings force a homogeneous FieldValue list.
        held_val = final_entry[_hf]
        held_list = held_val if isinstance(held_val, list) else [held_val]
        def _vof(x):
            return x.get("value") if isinstance(x, dict) else x
        held_vals = {round(_vof(x), 6) for x in held_list if _vof(x) is not None}
        own_src = _source_label_of(final_entry)
        collected = out.get(_hf)
        collected_list = (collected if isinstance(collected, list)
                          else ([] if collected is None else [collected]))
        genuine = [e for e in collected_list
                   if not (isinstance(e, dict) and e.get("source") == own_src
                           and _vof(e) is not None and round(_vof(e), 6) in held_vals)]
        if not genuine:
            out[_hf] = held_val
        else:
            def _norm(x):
                return x if isinstance(x, dict) else {"value": x, "source": None}
            merged = [_norm(x) for x in held_list]
            seen = {(m.get("value"), m.get("source")) for m in merged}
            for e in genuine:
                k = (e.get("value"), e.get("source"))
                if k not in seen:
                    merged.append(e)
                    seen.add(k)
            out[_hf] = merged
        # `out[_vf]` already holds the OR-merge over all members (foundation
        # + sources), which is the correct «any verified ⇒ verified» status.

    # Catalog rebuild: same principle as measurements — drop foundation's
    # absorb-cached list-form catalog values for cross-source fields
    # before re-deriving. Foundation's SCALAR catalog entries are V1-
    # bootstrap and stay (DF1-immutable for some — see schema notes).
    # The merger's `_deep_merge_catalog` already runs above; we just
    # need to scrub fc's list-form for cross-source accumulation
    # fields before that. Done in-place on the `out` catalog after
    # merge by intersecting with members[1:]'s actual values.
    _CROSS_SOURCE_CATALOG_FIELDS = {
        "hede", "sieg", "schou", "galster", "galster_volume",
        "jensen_skjoldager", "schive", "skaare", "friedberg",
        "davenport", "lange", "fr", "dav", "nmd",
    }
    # Skip the cross-source intersect entirely for bulk-promote entries
    # (where the foundation IS the unified entry and `composed_members`
    # is empty). In that case there's no «prior absorb-cached list-form»
    # to clean up — the catalog values came directly from the current
    # seed and are trustworthy as-is. Running the intersect would
    # incorrectly drop every cross-source field because the composed-set
    # is empty by definition. Observed 2026-05-26 — Hans Galster entries
    # bulk-promoted in their first absorb run lost their entire
    # catalog dict (galster, schou, sieg, schive, galster_volume).
    if isinstance(out.get("catalog"), dict) and len(members) > 1:
        # Build the union of cross-source catalog values from composed_of
        # members (excluding fc which is members[0]).
        composed_members = members[1:]
        composed_values: dict[str, set[str]] = {}
        for k in _CROSS_SOURCE_CATALOG_FIELDS:
            for cm in composed_members:
                cat = cm.get("catalog") or {}
                v = cat.get(k)
                if v is None:
                    continue
                vals = v if isinstance(v, list) else [v]
                composed_values.setdefault(k, set()).update(
                    str(x).strip() for x in vals if x is not None)
        # For each cross-source catalog field in out, intersect with
        # composed_values — drop any value that no current member attests.
        for k in _CROSS_SOURCE_CATALOG_FIELDS:
            if k not in out["catalog"]:
                continue
            current = out["catalog"][k]
            current_list = current if isinstance(current, list) else [current]
            keep = composed_values.get(k, set())
            filtered = [v for v in current_list if str(v).strip() in keep]
            if not filtered:
                # No composed_of member attests this field → drop entirely
                del out["catalog"][k]
            elif len(filtered) == 1:
                out["catalog"][k] = filtered[0]
            else:
                out["catalog"][k] = filtered

    # Catalogue-number marks (schema Coin.catalog_alts / catalog_unverified):
    # carried only from the live seed_unified side, like year/ruler/mint alts,
    # so a mark removed on the seed disappears from the final on the next
    # absorb. A «(?)» number is dropped once any other live member carries
    # the same number unmarked (§4 verified-wins on catalogue numbers), or
    # attests another of the numbers its source left open («20/23»).
    _live_members = members[1:] if len(members) > 1 else members
    _calts: list[dict] = []
    _calt_seen: set[tuple[str, str, str]] = set()
    for _m in _live_members:
        for _a in (_m.get("catalog_alts") or []):
            if isinstance(_a, dict) and _a.get("register") and _a.get("value") and _a.get("source"):
                _k = (str(_a["register"]), str(_a["value"]), str(_a["source"]))
                if _k not in _calt_seen:
                    _calt_seen.add(_k)
                    _calts.append(dict(_a))
    if _calts:
        out["catalog_alts"] = _calts
    else:
        out.pop("catalog_alts", None)
    _cunv, _cgone = collect_catalog_unverified(_live_members, _source_label_of)
    if isinstance(out.get("catalog"), dict):
        drop_catalog_numbers(out["catalog"], _cgone)
    if _cunv:
        out["catalog_unverified"] = _cunv
    else:
        out.pop("catalog_unverified", None)

    # §9.4 index hygiene on the assembled catalog: fold any `others:
    # <code># N` overflow into its typed list-field (case-insensitive
    # code) and de-dup list-form values case-insensitively («Hede 55C»
    # + «55c» → one «55C»). Runs whenever the entry has a catalog dict
    # (including the bulk-promote / single-member path skipped above).
    if isinstance(out.get("catalog"), dict):
        _fold_catalog_indices(out["catalog"])

    # Sources union — preserve curator-added entries on the foundation
    # alongside fresh seed-source citations, deduplicated by URL (single-
    # page hosts) or by (url, ref, type) (multi-record sources like the
    # Bruun PDF catalogues). The earlier `skip_first_list=True` dropped
    # the foundation's entire sources list to avoid phantom citations
    # from prior absorb runs — but it also dropped V1-curator-added
    # Numista / ucoin / auction refs that have no seed equivalent.
    # Phantom-citation persistence is a smaller issue than curator data
    # loss; dedup ensures legitimate duplicates collapse anyway.
    #
    # NB — a blanket `members[1:]` skip for `unified-*` foundations was
    # tried and reverted: even pure-absorbed-looking foundations (final
    # composed_of == [self]) can carry V1-curator sources merged in by a
    # prior absorb (e.g. a `km-*` V1 member's Bruun / Numista / Heritage
    # citations) that live ONLY on the foundation-self and are absent from
    # the seed_unified member's own sources list. Skipping the foundation-
    # self dropped 471 such legitimate citations across 224 entries.
    # True phantoms (a museum citation the merger has since re-homed to a
    # sibling entry — the f1g-68 / KMM 156725 case) are cleaned surgically
    # at the data layer instead.
    sources = _collect_sources(members)
    if sources:
        out["sources"] = sources
        # Curator-excluded KMM specimens (exclusions `specimens:`) leave the
        # coin; one with a weight or a photo is never stripped (guard).
        strip_excluded_specimens(
            out, load_excluded_specimens(),
            keeps=lambda nid: (_kmm_specimen_weight(nid) is not None
                               or _kmm_specimen_has_image(nid)))
        # Hide (not delete) surplus weightless KMM specimen citations.
        _suppress_weightless_museum_overcollection(out)

    # Inscriptions — gap-fill (foundation primary)
    for field in ("inscription_obv", "inscription_rev", "weight_rough_label"):
        v = _take_first_non_none(members, field)
        if v is not None:
            out[field] = v

    # Note / verification_note — gap-fill from foundation
    for field in ("note", "verification_note"):
        v = _take_first_non_none(members, field)
        if v is not None:
            out[field] = v

    # Hede-attested Müntzfuß ratio — pass-through dict from whichever
    # member carries it (only Hede sources publish it; no conflict
    # resolution needed across multiple sources).
    yld = _take_first_non_none(members, "hede_muentzfuss_yield")
    if yld is not None:
        out["hede_muentzfuss_yield"] = yld

    # composed_of: union of final's existing + new members (deterministic
    # order). When a member has the SAME id as the final entry, it's the
    # «promoted unified entry» case — a final entry whose id is the
    # unified id (created by the bulk-promote path or absorbed via direct
    # match by self-id). In that case the SELF-REFERENCE is meaningful: it
    # marks the final as «this is the absorbed projection of the unified
    # cluster». Without self-reference, `already_absorbed` index on next
    # absorb run can't recognise this entry → it gets re-processed forever
    # and stays as an orphan (composed_of=[]).
    #
    # Heuristic: include self-id when the final-id matches a unified id
    # (starts with `unified-` AND the member with same id IS the unified
    # cluster representation of this final). Otherwise (foundation entry
    # with curator-set id that happens to also be a unified-id collision
    # — rare), exclude.
    existing_composed = list(final_entry.get("composed_of") or [])
    final_id = final_entry.get("id") or ""
    member_ids = []
    for m in members:
        mid = m.get("id")
        if not mid:
            continue
        if mid != final_id:
            member_ids.append(mid)
            continue
        # Self-reference: only meaningful if final-id is a unified-shape
        # id (the promoted-unified pattern). For other foundation entries
        # with a name-collision risk, stay safe and exclude.
        if _is_promoted(final_entry):
            member_ids.append(mid)
    composed = sorted(set(existing_composed) | set(member_ids))
    out["composed_of"] = composed

    # D49 identity fields: the name the render reads (`label`), the id the
    # coin carried before stage 3 (`legacy_id`), the foundation marker.
    for k in ("label", "origin"):
        if final_entry.get(k):
            out[k] = final_entry[k]
    if not out.get("label"):
        out["label"] = next((m.get("label") for m in members
                             if isinstance(m, dict) and m.get("label")), None) or final_id
    if not out.get("origin"):
        out["origin"] = "promoted" if _is_promoted(final_entry) else "foundation"

    # Preserve other V2 bookkeeping fields from foundation
    for k in ("v1_home_location", "_migration_note", "_migration_dup_origin_id",
              "promoted_to", "_curation_holds", "_entity_routing_hint"):
        if k in final_entry:
            out[k] = final_entry[k]

    # When the foundation didn't already carry an `_entity_routing_hint`,
    # promote one from a composed_of member if any of them carries one.
    # The hint is metadata-class — last-writer-wins is acceptable;
    # foundation precedence handled above.
    if "_entity_routing_hint" not in out:
        for m in members:
            if isinstance(m, dict) and m.get("_entity_routing_hint"):
                out["_entity_routing_hint"] = m["_entity_routing_hint"]
                break

    # A fineness the curator froze on the FINAL as the standard's value (§4
    # canonical anchor): the rebuild keeps it through `_skeleton`, and this
    # names it as inferred, so it renders in «[ ]». Checked here, after the
    # fineness hold has been applied to `out`.
    _sf = _unc.held_standard_fineness(out, final_entry.get("_curation_holds"))
    if _sf:
        _fu = (out.get("uncertainty") or {}).get("fineness") or []
        if not any(e.get("how") == "standard" for e in _fu):
            out.setdefault("uncertainty", {})["fineness"] = _fu + [_sf]

    # A skeleton (`_skeleton`, --no-self-union) carries the stored key order;
    # re-impose it so the rebuilt entry serialises as the stored one did.
    out.pop("__stored_year_unc__", None)
    order = final_entry.get("__order__")
    if order:
        out.pop("__order__", None)
        out = {**{k: out[k] for k in order if k in out},
               **{k: v for k, v in out.items() if k not in order}}

    return out, conflicts


# ---------------------------------------------------------------------------
# Per-entity processing
# ---------------------------------------------------------------------------


_SPLIT_PARENTS: dict[str, list[str]] | None = None


def _split_parents() -> dict[str, list[str]]:
    """{class id → registry records that split into it or retired into it}."""
    global _SPLIT_PARENTS
    if _SPLIT_PARENTS is None:
        _SPLIT_PARENTS = defaultdict(list)
        for r in _registry().records.values():
            for c in r.split_into or []:
                _SPLIT_PARENTS[c].append(r.id)
            if r.merged_into:
                _SPLIT_PARENTS[r.merged_into].append(r.id)
    return _SPLIT_PARENTS


def _split_parent_classification(uid: str, prior_finals: list[dict]):
    """((fuss, phase), [parent final ids]) for a class the merger split off
    classified finals, or None.

    A seed that leaves a classified class (a reign-dated record held back by
    the merger, a curator split) used to land in seed_unsorted and vanish from
    its standard's table. Its parents are the registry records whose
    `split_into` names it, or that retired `merged_into` it. When every parent
    sits in a prior final, and all those finals carry the same real fuss and
    phase, the class keeps them (curator 2026-11-03). `kind` is not compared:
    it is nowhere recorded with confidence yet. A parent without a classified
    final, or a disagreement, leaves the class in seed_unsorted."""
    parents = _split_parents().get(uid)
    if not parents:
        return None
    classes: dict[str, tuple] = {}
    froms: list[str] = []
    for pid in parents:
        hosts = [fe for fe in prior_finals
                 if fe.get("id") == pid or pid in (fe.get("composed_of") or [])]
        if not hosts:
            return None
        for fe in hosts:
            if fe.get("fuss") in (None, "", "seed_unsorted"):
                return None
            cls = (fe.get("fuss"), fe.get("phase"))
            classes.setdefault(_json.dumps(cls, sort_keys=True, default=str), cls)
            froms.append(fe["id"])
    if len(classes) != 1:
        return None
    return next(iter(classes.values())), sorted(set(froms))


def _bulk_promote_mode(entity_id: str) -> str | None:
    """Curator-decision flag — returns the promote mode or None.

    Four accepted shapes of `bulk_promote_pending` in
    `data/v2/classification_decisions/<entity>.yml`:

      bulk_promote_pending: true                          → "all"  (D37)
      bulk_promote_pending: all                           → "all"
      bulk_promote_pending: no_basic_peer_only            → "no_basic_peer_only"  (D39)
      bulk_promote_pending: no_match_primary_disagrees    → "no_match_primary_disagrees"  (D40)
      (absent or false)                                   → None  (no auto-promote)

    Mode "all" (D37): promote EVERY unmatched unified entry. Use when
    the entity has no V1 foundation at all — no conflict is possible
    because there's nothing to conflict with.

    Mode "no_basic_peer_only" (D39): promote ONLY unified entries
    whose metal+nominal combination has NO peer in the existing
    foundation. The most conservative mode — keeps every «matcher-
    recoverable» case (D/E/H/C categories) in pending for review.

    Mode "no_match_primary_disagrees" (D40): superset of D39. Promotes
    a unified entry when EITHER (a) no basic peer exists OR (b) every
    basic peer's match_pair returned `decision: no_match` with an
    explicit primary-signal disagreement (`catalog: False` ≡ different
    KM/Hede/Sieg number → genuinely different sub-variant, OR `ruler:
    False` ≡ different reign attribution → genuinely different type).
    Keeps `low_confidence` cases (almost-match) AND `no_match` cases
    where only fallback signals disagreed (suspicious — primary is
    True/None for all peers) in pending for curator review.

    Promoting D + E cases is safe because the matcher's explicit
    primary disagreement is itself a confident signal of «different
    coin» — the same numismatic catalog logic that distinguishes KM-
    DK#92 from KM-DK#107 as separate 1625 16-Skilling sub-variants.
    """
    # Default mode = "no_basic_peer_only" (post-2026-05-20 D43).
    # V1 is frozen, V2 is the canonical pipeline going forward — new
    # coins flowing through harvest → seed → seed_unified MUST land in
    # V2 final automatically, otherwise they're invisible to the
    # rendered page. The old default (None = «stuck in pending») was a
    # bootstrap-era safety that doesn't apply to steady-state V2.
    # `no_basic_peer_only` is the safe choice: promotes only when NO
    # existing peer at all (no metal+nominal collision) — the
    # «genuinely new coin» case. Cases where the matcher found peers
    # but couldn't decide (D/E/H/C ambiguities) still land in pending
    # for curator review.
    # Default mode = "all" (curator direction 2026-09-28): nothing parks in
    # `pending`, which renders nowhere and drains only by hand — 703 Brunswick
    # coins sat there invisibly after the 2026-08-26 IKMK re-routing. An
    # unmatched class becomes a `seed_unsorted` final (visible in the page's
    # holding pens); the stale shell finals its seeds left behind are dropped,
    # not re-promoted (see `_superseding_class`), and a promoted class with a
    # metal+nominal peer is listed under `promoted_near_peers` in the
    # classification_decisions file as a merge candidate. The narrower modes
    # below stay available as an explicit per-entity opt-in.
    DEFAULT_MODE = "all"
    path = V2_CLASSIFICATION_DECISIONS / f"{entity_id}.yml"
    if not path.exists():
        return DEFAULT_MODE
    doc = _load_yaml(path)
    val = doc.get("bulk_promote_pending")
    if val is True or val == "all":
        return "all"
    if val == "no_basic_peer_only":
        return "no_basic_peer_only"
    if val == "no_match_primary_disagrees":
        return "no_match_primary_disagrees"
    # Explicit `false` / `none` keeps None (curator opts out); absence
    # falls through to the new default.
    if val in (False, "false", "none"):
        return None
    return DEFAULT_MODE


def _has_basic_peer(unified: dict, finals: list[dict], entity_id: str | None,
                    reign_index: dict | None = None) -> bool:
    """Return True if any final entry shares the unified's
    metal AND nominal (the strict «basic peer» check per
    `_compute_coin`'s match-pair primary signals). Used by
    bulk_promote mode «no_basic_peer_only» to safely promote
    only the «genuinely new type» subset of pending entries.

    `reign_index` (D33 / D41) is forwarded to `match_pair` so that
    coins with `ruler: None` get year→reign inference applied
    consistently with the merger's pre-pass behaviour.
    """
    for f in finals:
        result = match_pair(unified, f, entity_id, reign_index=reign_index)
        pri = result.get("primary") or {}
        if pri.get("metal") is True and pri.get("nominal") is True:
            return True
    return False


def _all_basic_peers_no_match_primary(unified: dict, finals: list[dict],
                                       entity_id: str | None,
                                       reign_index: dict | None = None) -> bool | None:
    """Return True if EVERY basic-peer (metal+nominal match) returns
    `decision: no_match` AND at least one peer's no_match was caused
    by an EXPLICIT primary-signal disagreement (`catalog: False` or
    `ruler: False`). Returns False if any peer returned `confident`
    or `low_confidence`, OR if every peer's no_match was caused by
    fallback-only disagreement (H-category — primary all True/None
    but secondary signals diverged).

    Returns None when there are no basic peers at all — the caller
    falls back to the `no_basic_peer_only` check.

    Used by bulk_promote mode «no_match_primary_disagrees» (D40) to
    safely promote D + E category pending entries (different sub-
    variant by explicit catalog/ruler signal) while keeping H + C
    category entries in pending for curator review.

    `reign_index` (D33 / D41) is forwarded to `match_pair`.
    """
    saw_basic_peer = False
    saw_primary_disagreement = False
    for f in finals:
        result = match_pair(unified, f, entity_id, reign_index=reign_index)
        pri = result.get("primary") or {}
        # Skip non-basic-peers (metal/nominal not both True)
        if not (pri.get("metal") is True and pri.get("nominal") is True):
            continue
        saw_basic_peer = True
        decision = result.get("decision")
        if decision != "no_match":
            # confident OR low_confidence — NOT safe to promote
            return False
        # decision == "no_match" — check primary disagreement
        if pri.get("catalog") is False or pri.get("ruler") is False:
            saw_primary_disagreement = True
    if not saw_basic_peer:
        return None  # caller falls back to no_basic_peer_only
    # All basic peers said no_match. Safe iff at least one had primary
    # disagreement (D/E category). Pure fallback-only disagreement
    # (H category) is NOT promotable — keep pending for review.
    return saw_primary_disagreement


# Module-level cache for `fuesse.yml::<fuss>.fractions` keys. Built once
# on first call to process_entity, reused across every entity. Reading
# fuesse.yml on every fraction-inference invocation would be wasteful.
_FUSS_FRACTIONS_CACHE: dict[str, set] | None = None

# Re-validate composed_of membership each run (evict identity-mismatched
# members per `_revalidate_composed_of`). Default on; `--no-revalidate`
# disables for a one-off debug run that must not mutate existing membership.
REVALIDATE_ENABLED: bool = True
# `--no-self-union`: a final is rebuilt from its members and its skeleton
# (`_skeleton`), never from its stored copy. Off by default until stage F of
# docs/plans/rebuild_final_from_members.md.
SELF_UNION_ENABLED: bool = True
# The rebuild for some Fuß only (curator 2026-10-24, docs/plans/
# per_fuss_rebuild.md): with the self-union on, a final whose Fuß is in
# REBUILD_FUSS is still rebuilt from its members. Set from `--rebuild-fuss`,
# else `ABSORB_REBUILD_FUSS`, else `data/v2/_rebuild_scope.yml::fuss` — the
# file is the record of which Fuß a branch has reviewed and ships rebuilt.
REBUILD_FUSS: frozenset[str] = frozenset()
REBUILD_SCOPE_FILE = ROOT / "data" / "v2" / "_rebuild_scope.yml"
_SCOPE_DECISION_KEYS: set[str] | None = None
# §9a final-layer weight thinning runs inside absorb (see the write path).
THIN_ENABLED: bool = True


def _get_fuss_fractions_cache() -> dict[str, set]:
    global _FUSS_FRACTIONS_CACHE
    if _FUSS_FRACTIONS_CACHE is None:
        _FUSS_FRACTIONS_CACHE = load_fuss_fractions()
    return _FUSS_FRACTIONS_CACHE


def _nominal_genuinely_differs(a, b) -> bool:
    """True iff two nominals are a GENUINE identity mismatch.

    Mirrors the merger's nominal discriminator (merge_seeds_cross_source,
    shipped 2026-06-08): normalise both via `_normalise_nominal`, treat
    them as the same coin when equal OR when the bare-unit / same-unit-
    compound wildcard (`_nominal_wildcard_match`) holds. Anything else is
    a genuine difference («8 Skilling» vs «1 Denning», «2 Guldkrone» vs
    «2 Dukat»). Empty / unparseable nominals are NOT a genuine difference
    (can't assert a mismatch from missing data).
    """
    na, nb = _mg_normalise_nominal(a), _mg_normalise_nominal(b)
    if not na or not nb or na == nb:
        return False
    if _nominal_wildcard_match(na, nb):
        return False
    return True


_REGISTRY = None
# The entity's live seed_unified classes, keyed by class id — set at the top of
# `process_entity` so the id helpers below can read a class's label / members.
_LIVE_UNIFIED: dict[str, dict] = {}


def _registry():
    """The D49 class registry (data/v2/class_registry/), loaded once."""
    global _REGISTRY
    if _REGISTRY is None:
        from lib.class_registry import Registry
        _REGISTRY = Registry.load_all()
    return _REGISTRY


def _is_promoted(fe: dict) -> bool:
    """A pipeline-promoted final (its id is a class id) as opposed to a curated
    V1 foundation. `origin` is the marker (D49 stage 3); a record without it is
    a foundation. (The `unified-` prefix fallback went with stage 4.)"""
    return isinstance(fe, dict) and fe.get("origin") == "promoted"


def _seed_of(uid: str) -> str:
    """The HEAD seed an id stands for: a class id → the seed its name
    (`label`, `unified-<top-authority member>`) was built from, read from the
    live seed_unified entry or the registry; a `unified-<seed>` name → the
    seed; anything else (a seed id, a curated foundation id) → itself."""
    if not isinstance(uid, str) or not uid:
        return uid
    name = uid
    u = _LIVE_UNIFIED.get(uid)
    if u is not None and u.get("label"):
        name = str(u["label"])
    else:
        rec = _registry().records.get(uid)
        if rec is not None and rec.label:
            name = str(rec.label)
    return name[len("unified-"):] if name.startswith("unified-") else name


def _resolve_class(cid: str) -> str | None:
    """The live class id a (possibly retired) class id resolves to through the
    registry's `merged_into` chain, or None."""
    rec = _registry().resolve(str(cid))
    return rec.id if rec is not None and rec.status == "active" else None


def _load_no_merge_pairs(entity_id: str) -> set:
    """Curator `no_merges` as a set of frozenset({seed_a, seed_b}) pairs.

    Reads BOTH this entity's `merge_decisions/<entity>.yml` AND the global
    `_cross_entity.yml` — a coin whose seeds span entity buckets carries its
    split decision in the latter, and the absorb must honour it just as the
    merger does. Members are SEED ids (per the merge_decisions contract), so
    every comparison against pipeline ids must go through `_seed_of` first.
    """
    pairs: set = set()
    for src in (V2_MERGE_DECISIONS / f"{entity_id}.yml",
                V2_MERGE_DECISIONS / "_cross_entity.yml"):
        for nm in (_load_yaml(src).get("no_merges") or []):
            mem = [_seed_of(str(x)) for x in (nm.get("members") or []) if x]
            for i in range(len(mem)):
                for j in range(i + 1, len(mem)):
                    if mem[i] != mem[j]:
                        pairs.add(frozenset({mem[i], mem[j]}))
    return pairs


def _entry_seed_ids(entry: dict, unified_by_id: dict) -> set:
    """Every SEED id an entry (final foundation OR unified) stands for.

    Walks the entry's own id + its composed_of members + each member's own
    composed_of (unified → source seeds), stripping the `unified-` prefix at
    EVERY hop. A final foundation is routinely keyed `unified-dk-bruun-6737`
    while the curator's no_merges names the bare seed `dk-bruun-6737`.

    The strip matters most in the DEGENERATE shape — composed_of empty or a
    bare self-link — which is exactly what the self-foundation fold operates
    on, and what the stale-composed_of purge leaves behind when a member's
    unified id vanishes (2026-07-23, f3h39/6737 vs tid-145589). With live
    members present, expansion through them already reaches the bare seeds;
    with none, the prefixed id is the only identity signal there is.
    """
    out: set = set()
    eid = entry.get("id")
    if eid:
        out.add(_seed_of(str(eid)))
    for m in (entry.get("composed_of") or []):
        if not m:
            continue
        out.add(_seed_of(str(m)))
        um = unified_by_id.get(m) or unified_by_id.get(str(m))
        if um is not None:
            out |= {_seed_of(str(s))
                    for s in (um.get("composed_of") or []) if s}
    return {x for x in out if x}


def _curator_no_merged(a: dict, b: dict, no_merge_pairs: set,
                       unified_by_id: dict) -> bool:
    """True when the curator declared ANY seed of `a` a different coin from
    ANY seed of `b` — in which case the two must never be fused, at ANY
    pipeline layer (unified→final absorb, final↔final fold, re-absorb)."""
    if not no_merge_pairs:
        return False
    by = _no_merge_index(no_merge_pairs)
    sa = [x for x in _entry_seed_ids(a, unified_by_id) if x in by]
    if not sa:
        return False
    sb = _entry_seed_ids(b, unified_by_id)
    return any(not by[x].isdisjoint(sb - {x}) for x in sa)


_NM_INDEX: tuple[int, int, dict] | None = None


def _no_merge_index(pairs: set) -> dict[str, set[str]]:
    """{seed → seeds it is no_merged with} for one pair set, rebuilt when the
    set changes (identity or size). `_curator_no_merged` ran 1.4 M times per
    Denmark-page absorb, each a full cross product (38 s, 2026-10-24)."""
    global _NM_INDEX
    if _NM_INDEX is None or _NM_INDEX[0] != id(pairs) or _NM_INDEX[1] != len(pairs):
        idx: dict[str, set[str]] = {}
        for p in pairs:
            if len(p) == 2:
                x, y = tuple(p)
                idx.setdefault(x, set()).add(y)
                idx.setdefault(y, set()).add(x)
        _NM_INDEX = (id(pairs), len(pairs), idx)
    return _NM_INDEX[2]


def _revalidate_composed_of(
    final_by_id: dict, unified_by_id: dict, entity_id: str,
    force_merge_pairs=None, no_merge_pairs=None
) -> dict[str, set]:
    """Re-validate existing composed_of membership; return per-host evict set.

    The ABSORB stage is additive + STICKY: once a unified entry lands in a
    foundation's `composed_of`, no later run re-checks whether it still
    belongs. Earlier-pipeline mis-groupings (and V1-bootstrap composed_of
    carried forward) therefore persist forever — e.g. the «1 Denning»
    (unified-kmk-137199) + «4 Skilling lybsk» (unified-kmk-294714) members
    fused into the KM 42 «8 Skilling» foundation, dragging a 0.44 g weight
    onto an 8-Skilling row (caught 2026-06-08).

    SAFE criterion — IDENTITY mismatch only, never specimen variance:
    a member is evicted iff its normalised nominal GENUINELY differs from
    the foundation's (`_nominal_genuinely_differs`) AND the two share NO
    agreeing type-level catalogue (`_shares_type_level_catalog` — km / hede
    / galster / dav / lange / numista / bruun_collection_id, NOT weak per-
    reign Schou/Sieg). This is exactly the merger's nominal discriminator,
    applied to existing membership. The weight-tier-1 disambiguator is
    DELIBERATELY NOT used here: a same-nominal member whose weight diverges
    >5 % is legitimate specimen variance (a worn / off-standard piece),
    not a different coin — re-validating on weight would false-drop real
    specimens (verified 2026-06-08: 24 of 38 weight-tier drops were
    same-nominal). Once a member is evicted it re-enters the unabsorbed
    pool and re-homes via the standard force-promote path; the shipped
    nominal discriminator then prevents it re-absorbing into the same
    foundation (no type-level tie → match_pair no_match).

    Returns `{host_id: {evict_member_id, ...}}` for every foundation with
    at least one identity-mismatched member.
    """
    evictions: dict[str, set] = {}
    for fid, fc in final_by_id.items():
        comp = fc.get("composed_of") or []
        if len(comp) < 2:
            continue
        fa = _catalog_refs(fc, entity_id)
        host_nom = fc.get("nominal")
        for mid in comp:
            if mid == fid:
                continue  # self-link foundation contribution — never evict
            m = unified_by_id.get(mid)
            if m is None:
                continue  # raw-seed / unknown member — not a unified entry
            # Curator-forced merge (merge_decisions::merges + _cross_entity::
            # merges) is AUTHORITATIVE: never evict a member the curator
            # explicitly merged, whatever the nominal / forgery / catalogue
            # signals say. The absorb already honours the negative curator
            # direction (no_merges below); this honours the positive one.
            # Without it, a curator §9a merge of a museum specimen whose
            # nominal differs from the host (e.g. «1 Dobbelt ungarsk gylden»
            # into «2 Ungersk Gylden», «1 Goldgulden» into «1 Rhinsk Gylden»)
            # is silently re-validate-evicted on the next absorb run — i.e.
            # a re-absorb undoes the merge (caught 2026-06-20).
            if force_merge_pairs and frozenset(
                    {_seed_of(fid), _seed_of(mid)}) in force_merge_pairs:
                continue
            # Forgery-asymmetry: a contemporary forgery / imitation is never
            # the same object as the genuine coin it copies, even sharing its
            # catalogue (it's catalogued BY what it imitates). Evict REGARDLESS
            # of a type-level tie — the shared Hede/KM is exactly why it stuck
            # (caught 2026-06-09: «1 Skilling samtidig forfalskning» bouncing
            # between genuine Hede 119B hosts).
            if _is_forgery_nominal(host_nom) != _is_forgery_nominal(m.get("nominal")):
                evictions.setdefault(fid, set()).add(mid)
                continue
            # A curator no_merge between this member and the rest of the
            # host binds membership already absorbed, not only new absorbs
            # (2026-10-18: two KMM «1 Krone» stubs, 1651 Schou 43 / 1660
            # Schou 39, that no Hede type of their year lists, had been
            # folded into the Frederik III Krone final dk-tid-97152).
            if no_merge_pairs:
                rest = dict(fc, composed_of=[c for c in comp if c != mid])
                if _curator_no_merged(m, rest, no_merge_pairs, unified_by_id):
                    evictions.setdefault(fid, set()).add(mid)
                    continue
            if not _nominal_genuinely_differs(host_nom, m.get("nominal")):
                continue
            if _shares_type_level_catalog(fa, _catalog_refs(m, entity_id)):
                continue  # type-level catalogue tie overrides nominal diff
            evictions.setdefault(fid, set()).add(mid)
    return evictions


def _wkey(v):
    """Round-to-5 numeric key for weight/fineness/diameter value matching."""
    try:
        return round(float(v), 5)
    except (TypeError, ValueError):
        return None


_SEED_RECORDS: dict[str, dict] = {}


def _seed_record(entity_id: str, seed_id: str) -> dict | None:
    """The current seed record for `seed_id`, looked up in this entity's seed
    files first and the whole seed tree second. Loaded lazily (a stale purge is
    rare) and cached per process. None when the seed no longer exists."""
    if seed_id in _SEED_RECORDS:
        return _SEED_RECORDS[seed_id]
    import yaml as _yaml
    _L = getattr(_yaml, "CSafeLoader", _yaml.SafeLoader)
    for pat in (f"*/{entity_id}.yml", "*/*.yml"):
        for p in sorted(V2_SEED.glob(pat)):
            text = p.read_text(encoding="utf-8")
            if f"id: {seed_id}\n" not in text:
                continue
            for c in (_yaml.load(text, Loader=_L) or {}).get("coins") or []:
                if c.get("id"):
                    _SEED_RECORDS.setdefault(c["id"], c)
            if seed_id in _SEED_RECORDS:
                return _SEED_RECORDS[seed_id]
    return None


def _other_departed_members(gone, kept, staying_seeds, already) -> list[str]:
    """Members of vanished classes, other than each class's label seed, that
    now compose a DIFFERENT live class.

    `_seed_of(cid)` names one seed per vanished class — the one its label was
    built from. When that seed stays (it heads a kept class) while the class's
    other members move to another class, their baked sources and indices were
    left on the host final (Hede 132 / KM 249, 2026-11-23: class c-958a9cec
    «unified-dk-hede-f3h132» held four KM 249 records). The registry keeps a
    retired class's members, so they are read from there.

    Deliberately narrow: a member counts only when `_seed_class_index` places
    it in a live class that is not one of this final's kept classes. A member
    that vanished from every class (excluded, removed, thinned away) is NOT
    added — that case is left exactly as before."""
    sci = _seed_class_index()
    kept_set = set(kept)
    seen = set(already) | set(staying_seeds)
    out: list[str] = []
    for cid in gone:
        rec = _registry().records.get(cid)
        for m in (rec.members if rec is not None else []):
            if m in seen:
                continue
            home = sci.get(m)
            if home and home not in kept_set:
                out.append(m)
                seen.add(m)
    return out


def _surgical_decontaminate(
    fc: dict, evicted_members: list[dict], remaining_members: list[dict]
) -> None:
    """Strip ONLY the evicted members' EXCLUSIVE accumulated contributions.

    Prior enrichment runs bake every member's measurements + sources onto
    the foundation entry itself (members[0] == fc in `_enrich_final_entry`),
    so dropping a member from composed_of is not enough — its 0.44 g weight,
    its source URLs etc. survive on fc and re-pollute the next re-enrichment.

    Twin-INDEPENDENT removal (no clean-foundation snapshot needed): for each
    list-form measurement field (weight_rough_g / fineness / diameter_mm) and
    for `sources`, drop a value from fc iff it is contributed by SOME evicted
    member AND by NO remaining member. Values that no evicted member carries
    (genuine foundation-own data, or orphan baked data with no current backer
    — e.g. km-74's 4 Bruun/KMM source URLs) are PRESERVED untouched, honouring
    §9a «preserve all data, never collapse». Mutates `fc` in place.

    Years follow the same rule (curator direction 2026-09-28): a year the
    departing specimen alone attested leaves with it; a year a remaining
    member also attests, or one no evicted member carries (the foundation's
    own), stays. This is not clipping a source's range — the departed years
    were never this coin's. A year hold in `_curation_holds` freezes them.
    """
    def _val_source_keys(members, field):
        keys = set()
        for m in members:
            v = m.get(field)
            if isinstance(v, list):
                for x in v:
                    if isinstance(x, dict) and _wkey(x.get("value")) is not None:
                        keys.add((_wkey(x["value"]), x.get("source")))
        return keys

    def _source_keys(members):
        keys = set()
        for m in members:
            for s in (m.get("sources") or []):
                if isinstance(s, dict):
                    keys.add((s.get("url"), s.get("ref"), s.get("type")))
        return keys

    for field in ("weight_rough_g", "fineness", "diameter_mm"):
        cur = fc.get(field)
        if not isinstance(cur, list):
            continue  # scalar (curator / canonical Müntzfuß value) — leave it
        ev_keys = _val_source_keys(evicted_members, field)
        if not ev_keys:
            continue
        keep_keys = _val_source_keys(remaining_members, field)
        kept = [
            x for x in cur
            if not (
                isinstance(x, dict)
                and (_wkey(x.get("value")), x.get("source")) in ev_keys
                and (_wkey(x.get("value")), x.get("source")) not in keep_keys
            )
        ]
        if kept:
            fc[field] = kept
        else:
            fc.pop(field, None)

    _hy = fc.get("_curation_holds")
    _hyk = set(_hy.keys() if isinstance(_hy, dict) else (_hy or []))
    if not _hyk & {"year_ranges", "year_first", "year_last", "year_label"}:
        def _yearset(members):
            out = set()
            for lo, hi in (_union_year_ranges(members) or []):
                out.update(range(int(lo), int(hi) + 1))
            return out
        own = _yearset([fc])
        drop = (own & _yearset(evicted_members)) - _yearset(remaining_members)
        left = sorted(own - drop)
        if drop and left:
            ranges, lo = [], left[0]
            for a, b in zip(left, left[1:] + [None]):
                if b != a + 1:
                    ranges.append([lo, a])
                    lo = b
            fc["year_first"], fc["year_last"] = left[0], left[-1]
            if len(ranges) == 1 and ranges[0][0] == ranges[0][1]:
                fc.pop("year_ranges", None)
            else:
                fc["year_ranges"] = ranges
            fc["year_label"] = _format_year_label(ranges)

    # Catalogue indices, same rule: drop a value iff an evicted member carries
    # it in that register and no remaining member does. Covers `others`
    # («B# 5a»), which the cross-source intersect in _enrich_final_entry does
    # not touch. A foundation that froze `catalog` via `_curation_holds` keeps
    # it whole.
    cat = fc.get("catalog")
    _holds = fc.get("_curation_holds")
    _held = set(_holds.keys() if isinstance(_holds, dict) else (_holds or []))
    if isinstance(cat, dict) and "catalog" not in _held:
        # A register may be volume-keyed (`km: {dk: "249.1"}`, the seed form
        # NGC / NumisMaster write). Keys carry the volume (None for a flat
        # value); the KEEP side ignores it on purpose, so a number a remaining
        # member gives in ANY volume stays (Hede 132 / KM 249, 2026-11-23:
        # the dict form was skipped and KM 249.1 / 249.2 stayed).
        def _cat_keys(members):
            keys = set()
            for m in members:
                mc = m.get("catalog")
                if not isinstance(mc, dict):
                    continue
                for f, v in mc.items():
                    items = (v.items() if isinstance(v, dict) else [(None, v)])
                    for vol, vv in items:
                        for x in (vv if isinstance(vv, list) else [vv]):
                            if x is not None and not isinstance(x, dict):
                                keys.add((f, vol, str(x).strip()))
            return keys
        ev_cat = _cat_keys(evicted_members)
        if ev_cat:
            keep_any = {(f, x) for f, _vol, x in _cat_keys(remaining_members)}
            ev_any = {(f, x) for f, _vol, x in ev_cat}

            def _drop(f, vol, x):
                x = str(x).strip()
                if (f, x) in keep_any:
                    return False
                if vol is None:
                    return (f, x) in ev_any
                return (f, vol, x) in ev_cat or (f, None, x) in ev_cat

            def _thin(f, vol, v):
                vals = v if isinstance(v, list) else [v]
                kept = [x for x in vals if not _drop(f, vol, x)]
                if len(kept) == len(vals):
                    return v, False
                if not kept:
                    return None, True
                return (kept if isinstance(v, list) else kept[0]), True

            for f in list(cat.keys()):
                v = cat[f]
                if isinstance(v, dict):
                    nv, changed = {}, False
                    for vol, vv in v.items():
                        r, ch = _thin(f, vol, vv)
                        changed |= ch
                        if r is not None:
                            nv[vol] = r
                    if not changed:
                        continue
                    if nv:
                        cat[f] = nv
                    else:
                        del cat[f]
                    continue
                r, ch = _thin(f, None, v)
                if not ch:
                    continue
                if r is None:
                    del cat[f]
                else:
                    cat[f] = r

    cur_sources = fc.get("sources")
    if isinstance(cur_sources, list):
        ev_src = _source_keys(evicted_members)
        if ev_src:
            keep_src = _source_keys(remaining_members)
            kept = [
                s for s in cur_sources
                if not (
                    isinstance(s, dict)
                    and (s.get("url"), s.get("ref"), s.get("type")) in ev_src
                    and (s.get("url"), s.get("ref"), s.get("type")) not in keep_src
                )
            ]
            if kept:
                fc["sources"] = kept
            else:
                fc.pop("sources", None)


# ---------------------------------------------------------------------------
# Stale-final detection (2026-06-10) — module-level so it is unit-testable.
# See the STALE-FINAL DROP block in process_entity() for the full rationale.
# ---------------------------------------------------------------------------

# Seed-source phase tags. A bare phase like "kmk"/"bruun" on a final is the
# SEED's source tag, not a curator decision — so it does NOT count as curation.
#
# DERIVED from the seed tree, never hand-listed. Every per-source seed builder
# writes `phase: <source>` with the source name identical to its directory under
# `data/v2/seed/`, so the directory listing IS the authoritative tag set. A
# hand-maintained literal is exactly what went stale when the NGC harvest landed
# 2026-08-10: `ngc` was missing from this set AND from the placeholder tuple in
# the curator-migration applier below, so a migrated foundation moved its `fuss`
# onto the new NGC host while the `phase` stayed at the literal string «ngc».
# 108 finals ended up fully classified and invisible — the render's per-coin
# pre-filter drops a phase no fuss declares. Deriving the set means the next
# source added cannot reintroduce the bug.
_STATIC_SEED_TAG_PHASES = frozenset({
    "bruun", "hede", "kmk", "galster", "ikmk",
    "numista", "numismaster", "ngc", "ucoin", "seed_unsorted",
})


def _discover_seed_tag_phases() -> frozenset[str]:
    """Seed-source tags = the source directory names under data/v2/seed/,
    unioned with the known-static set so the check never gets WEAKER than it
    was if the seed tree is absent (fresh clone, test fixture)."""
    found = set()
    if V2_SEED.is_dir():
        found = {d.name for d in V2_SEED.iterdir() if d.is_dir()}
    return frozenset(found | _STATIC_SEED_TAG_PHASES)


_SEED_TAG_PHASES = _discover_seed_tag_phases()


def _final_is_curated(fe: dict) -> bool:
    """True if a final entry carries a curator decision that must survive an
    automated drop: a real Müntzfuß (`fuss` not seed_unsorted/None), a `note`,
    `_curation_holds`, `promoted_to`, or a curator-assigned `phase` (a bare
    seed-source phase tag is NOT curation)."""
    if fe.get("fuss") not in (None, "seed_unsorted"):
        return True
    if fe.get("note") or fe.get("_curation_holds") or fe.get("promoted_to"):
        return True
    ph = fe.get("phase")
    if ph and (not isinstance(ph, str) or ph not in _SEED_TAG_PHASES):
        return True
    return False


def _final_has_live_backing(fe: dict, live_unified_ids: set, live_ids: set) -> bool:
    """True if the final's own id is a current seed_unified head OR any of its
    composed_of members resolves to a current seed_unified head / seed id.

    A standalone-promoted final is keyed by its class id and its `composed_of`
    is SELF-referential. Since D49 a class id never renames; what can still
    happen is that the class was merged into another (the registry retires it
    with `merged_into`) — hence the head seed (`_seed_of`) and the registry
    lineage (`_resolve_class`) are checked before a final counts as unbacked.
    (Real case 2026-08-10: adding the NGC seeds renamed 98 classes whose
    top-authority member changed; every one of the 98 prior finals was dropped
    as «no backing» and the renamed class landed in `pending`, silently
    removing 98 coins from the render while seeds and citations were intact —
    `audit_lost_citations` reported 0, `verify_reflow` reported COIN GONE.)
    """
    if fe.get("id") in live_unified_ids:
        return True
    for cand in [fe.get("id"), *(fe.get("composed_of") or [])]:
        if not isinstance(cand, str) or not cand:
            continue
        if cand in live_ids:
            return True
        if _seed_of(cand) in live_ids:
            return True
        if _resolve_class(cand) in live_unified_ids:
            return True
    return False


def _is_vanished_stale_final(fe: dict, live_unified_ids: set, live_ids: set) -> bool:
    """A PIPELINE-PROMOTED (`unified-*`) final whose backing seed_unified entry
    has vanished and which carries no curation — safe to drop.

    The `origin: promoted` gate is the primary guard: a V1-bootstrap foundation
    (real id, e.g. `dk-tid-…`) is the coin's OWN data, never seed-derived, so it
    is never dropped here regardless of backing. The curation guard is the
    second line of defence (keeps a bulk-promoted entry a curator has since
    classified)."""
    return (
        _is_promoted(fe)
        and not _final_has_live_backing(fe, live_unified_ids, live_ids)
        and not _final_is_curated(fe)
    )


V2_SCOPE_DROPPED = ROOT / "data" / "v2" / "_scope_dropped"
_SCOPE_DROPPED_IDS: set[str] | None = None
_KMM_OBJECT_RE = re.compile(r"/KMM/object/(\d+)")


def _scope_dropped_ids() -> set[str]:
    """Seed ids a source builder's scope rule keeps out of the corpus
    (`data/v2/_scope_dropped/<src>.yml`, `dropped:` keys — the KMM stub rule,
    curator 2026-11-05)."""
    global _SCOPE_DROPPED_IDS
    if _SCOPE_DROPPED_IDS is None:
        ids: set[str] = set()
        for p in sorted(V2_SCOPE_DROPPED.glob("*.yml")) if V2_SCOPE_DROPPED.exists() else []:
            ids |= set((_load_yaml(p).get("dropped") or {}).keys())
        _SCOPE_DROPPED_IDS = ids
    return _SCOPE_DROPPED_IDS


def _is_scope_dropped_final(fe: dict, live_unified_ids: set, live_ids: set) -> bool:
    """A final no live seed reaches whose EVERY source is a KMM object the scope
    rule dropped — the coin existed only through those records, so it leaves
    with them, curated or not (curator 2026-11-06: 356 such finals had stayed,
    e.g. KMM 150153 / 150155 / 673522 under 8_daler_fod, because the vanished-
    backing drop spares any final with a real Fuß). A final with any other
    source (danskmoent, Bruun, a live KMM record …) is never matched here."""
    if _final_has_live_backing(fe, live_unified_ids, live_ids):
        return False
    srcs = fe.get("sources") or []
    if not srcs:
        return False
    dropped = _scope_dropped_ids()
    if not dropped:
        return False
    for s in srcs:
        n = _kmm_object_of(s)
        if not n or f"kmk-{n}" not in dropped:
            return False
    return True


_KMM_REF_RE = re.compile(r"^\s*KMM\s+(\d+)\b")


def _kmm_object_of(src) -> str | None:
    """KMM object number a citation points at: from its url
    («…/KMM/object/<n>»), or — for an older citation stored without a url —
    from its label («KMM <n> (Inv. …)»; 2026-11-07, five such finals)."""
    if not isinstance(src, dict):
        return None
    m = _KMM_OBJECT_RE.search(str(src.get("url") or ""))
    if m:
        return m.group(1)
    if not src.get("url"):
        m = _KMM_REF_RE.match(str(src.get("ref") or ""))
        if m:
            return m.group(1)
    return None


_CROSS_ENTITY_DOC: dict | None = None


def _cross_entity_doc() -> dict:
    """`_cross_entity.yml`, parsed once per run (absorb never writes it;
    `_cross_entity_relocated_out` is called ~1000 times, ~3 s of re-parsing).
    Read-only for the callers."""
    global _CROSS_ENTITY_DOC
    if _CROSS_ENTITY_DOC is None:
        _CROSS_ENTITY_DOC = _load_yaml(V2_MERGE_DECISIONS / "_cross_entity.yml")
    return _CROSS_ENTITY_DOC


def _cross_entity_relocated_out(entity_id: str) -> set:
    """Member seed ids that `_cross_entity.yml` pulls OUT of `entity_id` into a
    DIFFERENT target entity.

    When the merger applies such a pull it EXCLUDES the member from
    `entity_id`'s seed processing, so `entity_id`'s seed_unified no longer heads
    it. But a stale source-side FINAL (the pre-move foundation) survives the
    `_is_vanished_stale_final` gate whenever it carries curation (a real
    `fuss`/`phase`), because the per-entity `seed_to_unified` map can't see that
    the seed moved to ANOTHER entity's bucket. Those source-side finals are
    relocation orphans — the coin now lives in the target, which gap-fills the
    curation from them (`_cross_entity_carry_in`) before they are dropped. Two shapes result: a same-id duplicate (audit_v2 I3 catches it) and
    a folded orphan under a now-unique id (I3 does NOT — it would render as a
    silent phantom row). Both are dropped by `_final_is_relocated`.

    Members are matched as the explicit seed ids written in `_cross_entity.yml`
    (every current entry lists sub-variant seeds explicitly; a bare Hede code
    would need sub-letter expansion — add it when such a case appears)."""
    doc = _cross_entity_doc()
    out: set = set()
    for e in (doc.get("merges") or []):
        if e.get("target_entity") == entity_id:
            continue          # this entity IS the target — its members belong here
        out.update(str(m) for m in (e.get("members") or []))
    return out


_UNIFIED_HOME_INDEX: dict[str, str] | None = None


def _unified_home_index() -> dict[str, str]:
    """{seed_unified id → the entity file it lives in}, across all entities.

    Cached; the files do not change during a run.
    """
    global _UNIFIED_HOME_INDEX
    if _UNIFIED_HOME_INDEX is None:
        idx: dict[str, str] = {}
        for path, doc in _all_unified_docs():
            for c in (doc.get("coins") or []):
                if c.get("id"):
                    idx[c["id"]] = path.stem
        _UNIFIED_HOME_INDEX = idx
    return _UNIFIED_HOME_INDEX


_SEED_CLASS_INDEX: dict[str, str] | None = None
_CLASS_NOTES: dict[str, object] = {}


def _seed_class_index() -> dict[str, str]:
    """{seed id → the seed_unified class that composes it}, across all
    entities. Cached; the files do not change during a run. Also caches each
    class's `note` (for `_shell_is_curated`)."""
    global _SEED_CLASS_INDEX
    if _SEED_CLASS_INDEX is None:
        idx: dict[str, str] = {}
        for path, doc in _all_unified_docs():
            for c in (doc.get("coins") or []):
                _CLASS_NOTES[c.get("id")] = c.get("note")
                for m in c.get("composed_of") or []:
                    idx.setdefault(m, c.get("id"))
        _SEED_CLASS_INDEX = idx
    return _SEED_CLASS_INDEX


def _shell_is_curated(fe: dict, cls: str) -> bool:
    """`_final_is_curated`, except that a `note` the superseding class carries
    too is source text copied from the seed (an IKMK description), not a
    curator's decision. Measured 2026-09-28: 122 _unclassified shells counted as
    curated on such a note alone."""
    if not _final_is_curated(fe):
        return False
    if fe.get("note") and fe.get("note") == _CLASS_NOTES.get(cls):
        stripped = {k: v for k, v in fe.items() if k != "note"}
        return _final_is_curated(stripped)
    return True


def _superseding_class(fe: dict, live_member_ids: set) -> str | None:
    """The live seed_unified class that has SUPERSEDED this final, or None.

    A standalone-promoted final is keyed `unified-<seed>`. When the merger
    later folds that seed into a bigger class (a new source joins, a merge
    decision, a re-routing), the class gets another id; the final's own
    composed_of id vanishes and the stale purge empties it — but the final
    itself stays, a shell with no live member, still rendering its old row.
    `_final_has_live_backing` counts it as backed because its seed is alive,
    so no drop gate ever fires — worse, the stale-foundation purge does drop
    it and the monotonic guard re-promotes it verbatim on the same run.
    Measured 2026-09-28: 159 finals were such shells (most in _unclassified,
    left behind by the 2026-08 IKMK re-routing), and 34 of the 758 pending
    classes were the live classes that superseded them.

    A final is a shell when its id is `unified-<seed>`, none of its
    composed_of members is live, and `<seed>` now sits in a class with a
    different id. Returns that class id."""
    fid = str(fe.get("id") or "")
    if not _is_promoted(fe):
        return None
    if any(m in live_member_ids for m in (fe.get("composed_of") or [])):
        return None
    # D49: a retired class records where its members went.
    _lin = _resolve_class(fid)
    if _lin and _lin != fid and _lin in live_member_ids:
        return _lin
    idx = _seed_class_index()
    bare = _seed_of(fid)
    if bare not in idx:
        # The parser split a Hede page into sub-letter seeds (`dk-hede-nc5h30`
        # → `nc5h30a`, 202a5c1): the bare seed no longer exists, so the lookup
        # below would miss and the curated final would stay as a shell beside
        # a new seed_unsorted class holding every member — the type rendered
        # twice (12 such pairs measured 2026-10-09). Follow the sub-letters,
        # but only when they all landed in ONE class; siblings split across
        # classes (nc5h56a / nc5h56b) are a curator question, not a rename.
        subs = {idx[k] for k in _sub_letter_seeds(bare)}
        if not subs:
            # §9a thinning folded the bare seed into a representative seed,
            # whose `_thinned_from` lists it: the seed is gone, its specimen
            # lives on in the representative's class. Same rename, one hop
            # further (2026-10-21: unified-kmk-130729, thinned into
            # kmk-130791 → Galster 31, rendered as a sourceless row).
            subs = {idx[r] for r in _thinned_rep_index().get(bare, []) if r in idx}
        if len(subs) > 1 and fe.get("fuss") not in (None, "seed_unsorted"):
            _SPLIT_SUB_LETTER_SHELLS.add(fid)
        return subs.pop() if len(subs) == 1 and fid not in subs else None
    cls = idx.get(bare)
    return cls if cls and cls != fid else None


_THINNED_REP_INDEX: dict[str, list[str]] | None = None


_SEED_COINS: list[dict] | None = None


def _seed_coins_once() -> list[dict]:
    """Every coin of every seed file, read once per run (seeds do not change
    during absorb). Read-only for the callers: the two seed-wide indices
    below each read all ~130 files themselves, ~12 s apiece (2026-10-24)."""
    global _SEED_COINS
    if _SEED_COINS is None:
        _SEED_COINS = [c for sf in sorted(V2_SEED.glob("*/*.yml"))
                       for c in (_seed_doc(sf).get("coins") or [])]
    return _SEED_COINS


_SEED_DOCS: dict[str, dict] = {}


def _seed_doc(path: Path) -> dict:
    """A seed file, parsed once per run and shared READ-ONLY by every seed-wide
    reader here (`_seed_coins_once`, the leaf index, the KMM prune): absorb
    never writes seeds, and each of them used to parse all ~140 files on its
    own (2026-11-03)."""
    key = str(path)
    if key not in _SEED_DOCS:
        _SEED_DOCS[key] = _load_yaml(path)
    return _SEED_DOCS[key]


def _thinned_rep_index() -> dict[str, list[str]]:
    """{thinned-away seed id → [representative seed ids whose `_thinned_from`
    lists it]}, across every seed file. Cached."""
    global _THINNED_REP_INDEX
    if _THINNED_REP_INDEX is None:
        out: dict[str, list[str]] = {}
        for c in _seed_coins_once():
            for dead in c.get("_thinned_from") or []:
                out.setdefault(dead, []).append(c.get("id"))
        _THINNED_REP_INDEX = out
    return _THINNED_REP_INDEX


_SUB_LETTER_INDEX: dict[str, list[str]] | None = None
# Classified shells whose sub-letter seeds landed in SEVERAL classes — left
# for the curator (one coin or several?) and reported by process_entity.
_SPLIT_SUB_LETTER_SHELLS: set[str] = set()


def _sub_letter_seeds(bare: str) -> list[str]:
    """Seed ids `<bare><letters>` (dk-hede-nc5h30 → nc5h30a, nc5h30b)."""
    global _SUB_LETTER_INDEX
    if _SUB_LETTER_INDEX is None:
        import re as _re
        idx: dict[str, list[str]] = {}
        for k in _seed_class_index():
            m = _re.match(r"^(.*\d)([a-z]+)$", k)
            if m:
                idx.setdefault(m.group(1), []).append(k)
        _SUB_LETTER_INDEX = idx
    return _SUB_LETTER_INDEX.get(bare, [])


_SHELL_TRANSFER_FIELDS = ("fuss", "phase", "kind", "fraction")


def _resolve_decision_key(cid: str, seed_class: dict[str, str],
                          sub_letters, thinned: dict[str, list[str]]) -> set[str]:
    """Every id a classification decision keyed `cid` may match (D49, stage 1).

    `cid` is the stable form — a SEED id, which may be a bare Hede code
    (`dk-hede-c4h112` → the sub-letter seeds) or a specimen §9a thinning folded
    into a representative (`_thinned_from`) — or, for backward compatibility, a
    class / final id, which still matches itself. The result is {cid} ∪ the
    class ids (seed_unified `composed_of` holders) of every seed it resolves to,
    so the apply block can match it against a final's `id` or `composed_of`
    exactly as before. A seed's class changes name on every re-merge; the seed
    does not — which is why the key is the seed (238 of 498 decisions pointed
    at dead class ids on 2026-10-22).

    Pure: the three indices are passed in so the rule can be tested on a
    synthetic tree; `_decision_keys` binds the cached live ones."""
    out = {cid}
    seeds = [cid] if cid in seed_class else []
    if not seeds:
        seeds = list(sub_letters(cid) or [])
    if not seeds:
        seeds = [r for r in (thinned.get(cid) or []) if r in seed_class]
    for sd in seeds:
        cls = seed_class.get(sd)
        if cls:
            out.add(cls)
    return out


def _decision_keys(cid: str) -> set[str]:
    return _resolve_decision_key(str(cid), _seed_class_index(),
                                 _sub_letter_seeds, _thinned_rep_index())


def _cls_value(a: dict) -> tuple[str, str, str]:
    """Hashable (fuss, phase, kind) of an assignment — a value may be a dict
    (per-language phase label), so compare the canonical text."""
    import json as _j
    return tuple(_j.dumps(a.get(k), sort_keys=True, default=str, ensure_ascii=False)
                 for k in ("fuss", "phase", "kind"))


def _index_assignments(assignments: list) -> tuple[dict[str, list[dict]], list[dict]]:
    """{resolved key → [assignments]} plus the conflicts: two assignments
    reaching one key with different fuss / phase / kind. Agreeing duplicates
    (several seeds of one class each carrying the same decision) are fine."""
    by_key: dict[str, list[dict]] = {}
    for a in assignments:
        if not isinstance(a, dict) or not a.get("coin_id") or a.get("superseded_by"):
            continue   # `superseded_by`: kept as a record, inert (migration rule)
        for k in _decision_keys(a["coin_id"]):
            by_key.setdefault(k, []).append(a)
    conflicts: list[dict] = []
    for k, lst in by_key.items():
        vals = {_cls_value(a) for a in lst}
        if len(vals) > 1:
            conflicts.append({"key": k, "coin_ids": sorted(a["coin_id"] for a in lst),
                              "values": sorted(map(str, vals))})
    return by_key, conflicts


_SHELL_REMOVALS: dict[str, str] | None = None


def _shell_removals() -> dict[str, str]:
    """{head seed → reason} of superseded shells the curator folded by
    decision (`_recorded_removals.yml`, `kind: shell`). A curated shell is
    otherwise kept for review forever; this is the record that the review
    happened (2026-10-22: 17 shells from the merge-candidate tables)."""
    global _SHELL_REMOVALS
    if _SHELL_REMOVALS is None:
        out: dict[str, str] = {}
        for e in (_load_yaml(ROOT / "data" / "v2" / "_recorded_removals.yml")
                  .get("removals") or []):
            if isinstance(e, dict) and e.get("kind") == "shell" and e.get("seed"):
                out[str(e["seed"])] = str(e.get("reason") or "")
        _SHELL_REMOVALS = out
    return _SHELL_REMOVALS


_EMPTY_DUPLICATES: dict[str, list[str]] | None = None
_ALL_FINAL_IDS: set[str] | None = None


def _empty_duplicate_removals() -> dict[str, list[str]]:
    """{final id → host final ids} of empty duplicates the curator let go
    (`_recorded_removals.yml`, `kind: empty_duplicate`, 2026-10-23). A V1
    foundation with no member left keeps only its skeleton and renders as
    an empty row; every value it carried on `main` was shown to sit on its
    hosts (`find_empty_duplicates.py`). Keyed by FINAL id: such a record
    has no seed of its own."""
    global _EMPTY_DUPLICATES
    if _EMPTY_DUPLICATES is None:
        out: dict[str, list[str]] = {}
        for e in (_load_yaml(ROOT / "data" / "v2" / "_recorded_removals.yml")
                  .get("removals") or []):
            if isinstance(e, dict) and e.get("kind") == "empty_duplicate" and e.get("final"):
                out[str(e["final"])] = [str(h) for h in e.get("hosts") or []]
        _EMPTY_DUPLICATES = out
    return _EMPTY_DUPLICATES


def _all_final_ids() -> set[str]:
    """Every final id on disk across all entities (read once, before any
    write of this run), for checking that an empty duplicate's hosts exist."""
    global _ALL_FINAL_IDS
    if _ALL_FINAL_IDS is None:
        out: set[str] = set()
        for ff in sorted((ROOT / "data" / "v2" / "final").glob("*.yml")):
            for c in (_load_yaml(ff).get("coins") or []):
                if c.get("id"):
                    out.add(str(c["id"]))
        _ALL_FINAL_IDS = out
    return _ALL_FINAL_IDS


def _is_released_empty_duplicate(fe: dict, live_ids: set[str],
                                 entity_ids: set[str]) -> bool:
    """True when `fe` is a recorded empty duplicate that may go now: no live
    member, and every recorded host is a final (this entity's output or any
    entity on disk). A host that vanished keeps the record — its values
    would otherwise have nowhere left to live."""
    hosts = _empty_duplicate_removals().get(str(fe.get("id")))
    if hosts is None:
        return False
    if any(m in live_ids for m in (fe.get("composed_of") or [])):
        return False
    known = entity_ids | _all_final_ids()
    return bool(hosts) and all(h in known for h in hosts)


_ALL_SEED_IDS: set[str] | None = None


def _all_seed_ids() -> set[str]:
    """Every seed id in data/v2/seed/, cached."""
    global _ALL_SEED_IDS
    if _ALL_SEED_IDS is None:
        out: set[str] = set()
        for c in _seed_coins_once():
            if c.get("id"):
                out.add(str(c["id"]))
        _ALL_SEED_IDS = out
    return _ALL_SEED_IDS


def _settle_curated_shell(shell: dict, successor: dict | None) -> bool:
    """A curated shell whose class was superseded: hand its curation to the
    successor and report True (drop the shell), or report False (keep it).

    Before 2026-10-09 every curated shell was kept, with a «review» line
    nobody read: the classification stayed on a final with no members and
    the successor sat in seed_unsorted, so the type rendered twice. Settled
    automatically only in the two unambiguous cases:
      * the successor is unclassified and carries no curation hold — it
        takes fuss / phase / kind / fraction, and the note and holds it lacks;
      * the successor already has the same fuss and phase — only a missing
        note is handed over.
    A successor with a DIFFERENT classification is a curator question and the
    shell is kept for review, as before."""
    if successor is None:
        return False
    s_fuss = successor.get("fuss")
    if shell.get("fuss") in (None, "seed_unsorted"):
        # An unclassified shell kept only for its note: hand over the note,
        # never its phase/kind — on an unsorted entry those are source tags.
        pass
    elif s_fuss in (None, "seed_unsorted") and not successor.get("_curation_holds"):
        for f in _SHELL_TRANSFER_FIELDS:
            if shell.get(f) is not None:
                successor[f] = shell[f]
    elif not (s_fuss == shell.get("fuss") and successor.get("phase") == shell.get("phase")):
        return False
    if shell.get("note") and not successor.get("note"):
        successor["note"] = shell["note"]
    if shell.get("_curation_holds"):
        holds = shell["_curation_holds"]
        if isinstance(holds, list):
            holds = {h: None for h in holds}
        mine = successor.get("_curation_holds") or {}
        if isinstance(mine, list):
            mine = {h: None for h in mine}
        successor["_curation_holds"] = {**holds, **mine}
    return True


def _entries_by_member(entries: list[dict]) -> dict[str, dict]:
    """{final id or composed_of id → its entry} for locating a successor."""
    out: dict[str, dict] = {}
    for e in entries:
        for k in [e.get("id"), *(e.get("composed_of") or [])]:
            if k:
                out.setdefault(str(k), e)
    return out


def _final_is_routed_away(fe: dict, entity_id: str) -> bool:
    """True if every seed_unified member of this final now lives in ANOTHER
    entity — a relocation orphan produced by ROUTING rather than by a decision.

    `_final_is_relocated` above covers the declared case (`_cross_entity.yml`).
    A coin also crosses the boundary with no decision at all: `issuing_entity`
    is derived from the mint, so the moment a mint the pipeline could not read
    becomes readable, the classifier writes the coin's seed and seed_unified
    into a different entity file — and the source-side FINAL is left behind.
    The per-entity `seed_to_unified` map cannot see it: the member id still
    exists, just not here, so the «no backing» gate passes it through and the
    coin ends up in two entity files at once (audit_v2 I3).

    Observed 2026-08-21: fixing the region-word/mint collision routed four IKMK
    groups out of `_unclassified` into sonderburg_duchy, hochstift_osnabrueck
    and herzogtum_braunschweig_lueneburg, and left eight duplicate finals
    behind, which the pre-commit I3 gate caught.

    Conservative on purpose: drops ONLY when the final has members AND every
    one of them is known to live elsewhere. A member that is absent entirely is
    the «no backing» case and stays with the gate that owns it; a member still
    in this entity keeps the final here.
    """
    members = [str(m) for m in (fe.get("composed_of") or [])]
    if not members:
        return False
    home = _unified_home_index()
    homes = {home.get(m) for m in members}
    if None in homes or not homes:
        return False
    return entity_id not in homes


def _final_is_relocated(fe: dict, relocated_out: set) -> bool:
    """True if this pipeline-promoted (`unified-*`) final's underlying seed was
    pulled to a different entity via `_cross_entity.yml` — a stale source-side
    copy, safe to drop even if curated (the curation lives on the target host).
    Matches the head-seed (id minus the `unified-` prefix) and every
    composed_of member (raw + `unified-`-stripped) against `relocated_out`."""
    if not _is_promoted(fe):
        return False
    return bool(_final_relocation_keys(fe) & relocated_out)


# ---------------------------------------------------------------------------
# Cross-entity relocation CARRY (2026-10-15).
#
# `_final_is_relocated` drops the source-side final of a coin that
# `_cross_entity.yml` moves to another entity. Its curator-only fields — the
# Note, a classification no decision backs, curator-added sources — lived on
# that final alone, and the target entity rebuilt the coin from seed_unified
# without them. That is how ten classifications had to be «Restored
# 2026-10-09», and how the MB 57 Note was lost on 2026-10-15.
#
# The fix: the TARGET gap-fills those fields from the source final (never
# overriding a value it already has), and the SOURCE keeps its copy until the
# target has had the chance. Both read a snapshot of every final taken before
# any entity is written, so the order entities are processed in does not
# matter within one run; across separate `--entity` runs the source keeps its
# copy (with a warning) until the target entity has been absorbed.
# ---------------------------------------------------------------------------
_FINAL_SNAPSHOT: dict[str, list[dict]] | None = None
_RUN_ENTITIES: set[str] = set()


def _final_snapshot() -> dict[str, list[dict]]:
    """{entity → its finals} as on disk before this run wrote anything."""
    global _FINAL_SNAPSHOT
    if _FINAL_SNAPSHOT is None:
        _FINAL_SNAPSHOT = {
            path.stem: list(_load_yaml(path).get("coins") or [])
            for path in sorted(V2_FINAL.glob("*.yml"))
        }
    return _FINAL_SNAPSHOT


def _cross_entity_member_targets() -> dict[str, str]:
    """{member seed id → target entity} over every `_cross_entity.yml` merge."""
    doc = _load_yaml(V2_MERGE_DECISIONS / "_cross_entity.yml")
    out: dict[str, str] = {}
    for e in (doc.get("merges") or []):
        tgt = e.get("target_entity")
        for m in (e.get("members") or []):
            if tgt:
                out[str(m)] = str(tgt)
    return out


def _final_relocation_keys(fe: dict) -> set:
    """The ids `_final_is_relocated` matches a final by."""
    fid = str(fe.get("id") or "")
    keys = {_seed_of(fid)} if _is_promoted(fe) else set()
    for c in (fe.get("composed_of") or []):
        cs = str(c)
        keys.add(cs)
        keys.add(_seed_of(cs))
    return keys


# entity → the process writing its final (see `_start_final_write`).
_PENDING_FINAL_WRITES: dict = {}


def _start_final_write(ent: str, write) -> None:
    """Run `write()` — fold, thin, dump and write `ent`'s final — in a forked
    process, so the ruamel dump (~10 s for danish_realm) and the thinning
    overlap the next entities. Everything that reads another entity's final
    from disk waits for that entity's writer first (`_await_final_writes`):
    `_target_holds_relocated` for one target, the KMM prune for all.
    ABSORB_BACKGROUND_WRITES=0 writes in-process."""
    if os.environ.get("ABSORB_BACKGROUND_WRITES") == "0":
        write()
        return
    import multiprocessing as mp
    # A forked child flushes the stdio buffers it inherited when it exits;
    # empty them first, or the parent's pending output would appear twice.
    sys.stdout.flush()
    sys.stderr.flush()
    proc = mp.get_context("fork").Process(target=write)
    proc.start()
    _PENDING_FINAL_WRITES[ent] = proc


def _await_final_writes(ents=None) -> None:
    """Wait for the final writers of `ents` (all when None); fail the run if
    one failed."""
    for ent in (list(_PENDING_FINAL_WRITES) if ents is None else ents):
        proc = _PENDING_FINAL_WRITES.pop(ent, None)
        if proc is None:
            continue
        proc.join()
        if proc.exitcode != 0:
            raise RuntimeError(f"final writer for {ent} failed "
                               f"(exit code {proc.exitcode})")


def _target_holds_relocated(target: str, members: set) -> bool:
    """True when `target`'s final ON DISK already carries a coin built from
    any of `members` — i.e. the relocation has landed there."""
    _await_final_writes([target])
    for fe in (_load_yaml(V2_FINAL / f"{target}.yml").get("coins") or []):
        if _final_relocation_keys(fe) & members:
            return True
    return False


def _relocation_drop_is_safe(fe: dict, targets: set) -> bool:
    """A relocated source-side final may be dropped only once its curation can
    reach every entity the coin moved to: that entity is processed in this run
    (it reads the pre-run snapshot), or its final already holds the coin."""
    keys = _final_relocation_keys(fe)
    for tgt in targets:
        if tgt in _RUN_ENTITIES:
            continue
        if not _target_holds_relocated(tgt, keys):
            return False
    return True


def _relocation_targets(fe: dict, entity_id: str, relocated_out: set,
                        member_targets: dict[str, str]) -> set:
    """Entities a source-side final's coin moved to — by `_cross_entity.yml`
    (declared) or by mint routing (its seed_unified members now live there)."""
    out = {member_targets[m] for m in (_final_relocation_keys(fe) & relocated_out)
           if m in member_targets}
    home = _unified_home_index()
    out |= {home[str(m)] for m in (fe.get("composed_of") or [])
            if str(m) in home and home[str(m)] != entity_id}
    out.discard(entity_id)
    return out


def _final_keeps_a_class_in(fe: dict, entity_id: str) -> bool:
    """True when one of the final's composed_of classes lives in
    `entity_id`'s seed_unified after this run's merge."""
    home = _unified_home_index()
    return any(home.get(str(m)) == entity_id
               for m in (fe.get("composed_of") or []))


def _cross_entity_carry_in(entity_id: str, unified_entries: list[dict]
                           ) -> list[tuple[str, str, dict]]:
    """(host unified id in `entity_id`, source entity, source final) for every
    final in ANOTHER entity built from a seed or seed_unified that now lives
    HERE — whether `_cross_entity.yml` pulled it or mint routing moved it.
    Restricted to finals the source entity drops as relocated
    (`_final_is_relocated` / `_final_is_routed_away`) — superseded shells kept
    for review are a different case and carry nothing."""
    host_of: dict[str, str] = {}
    for u in unified_entries:
        uid = u.get("id")
        if not uid:
            continue
        host_of[str(uid)] = uid
        for m in (u.get("composed_of") or []):
            host_of[str(m)] = uid
    if not host_of:
        return []
    out: list[tuple[str, str, dict]] = []
    for ent, finals in _final_snapshot().items():
        if ent == entity_id:
            continue
        ent_relocated_out = _cross_entity_relocated_out(ent)
        for fe in finals:
            if not _is_promoted(fe):
                continue
            # Only a final the source entity will itself DROP as relocated
            # (declared or routed). A superseded shell that absorb keeps for
            # curator review is not a relocation and must not seed another
            # coin's fields.
            if not (_final_is_relocated(fe, ent_relocated_out)
                    or _final_is_routed_away(fe, ent)):
                continue
            # The snapshot predates the source's stale-composed_of purge, so a
            # final that only LOST one class to the relocation still lists it
            # and matches above. If any of its classes still lives in its own
            # entity, the coin stays there — only the departed class moved,
            # and the host must not inherit the remaining coin's fields.
            # (2026-11-22: NGC 1051156 left Hede 45 for Hede 63, and the carry
            # copied Hede 45's 45 sources onto Hede 63.)
            if _final_keeps_a_class_in(fe, ent):
                continue
            hosts = {host_of[k] for k in _final_relocation_keys(fe) if k in host_of}
            for host in sorted(hosts):
                out.append((host, ent, fe))
    return out


def _normalise_final_entry(fe: dict, unified_by_id: dict) -> None:
    """Absorb's in-place normalisation of a final (nominal adoption and
    hygiene, mint split and canonical spelling, catalogue normalisation,
    the flag rules). Runs on every stored final before enrichment, as it
    always did, and — with the self-union off — on the REBUILT entry as
    well, because the skeleton carries none of these transforms and the
    class's raw value would otherwise come back (stage B run 3: 60
    nominals and ~300 flags differed for this reason alone)."""
    raw_nom = fe.get("nominal")
    # Placeholder-nominal adoption: when foundation carries a
    # literal «(?)» (or empty) nominal AND the matching unified
    # entry now publishes a real nominal (e.g. after a builder
    # fix supplied title-derived value), adopt that nominal.
    # Foundation-immutable per DF1 normally — but a placeholder
    # is by definition unset; replacing it isn't a curator
    # override, it's a gap-fill.
    # Same rule extended: foundation nominal with the
    # «X og Y» Danish-conjunction pattern is an obsolete
    # multi-coin merged form from before the Hede multi-Hede
    # parser fix. The unified entry now publishes the clean
    # single-coin nominal — adopt it. Concrete case:
    # `unified-dk-hede-nf3h39` foundation had «1 Og 2
    # Speciedaler» (merged Hede 39 + Hede 40); fresh Hede
    # parser splits into `nf3h39` (1 Speciedaler) +
    # `nf3h40` (2 Speciedaler) — foundation adopts the
    # clean Hede 39's «1 Speciedaler».
    fid = fe.get("id")
    needs_adoption = False
    if raw_nom in ("(?)", "", None):
        needs_adoption = True
    elif isinstance(raw_nom, str) and re.search(
            r"\b[Oo]g\b", raw_nom):
        needs_adoption = True
    if needs_adoption:
        # The head class first, then the other classes: a head whose own
        # nominal is the placeholder must not keep the final at «(?)» when
        # another class of the final names the coin.
        for mid in _head_class_order(fe, [x for x in [fid, *(fe.get("composed_of") or [])]
                                          if x and x in unified_by_id], unified_by_id):
            ue_nom = unified_by_id[mid].get("nominal")
            if ue_nom and ue_nom not in _PLACEHOLDERS and ue_nom != raw_nom:
                fe["nominal"] = ue_nom
                raw_nom = ue_nom
                break
    # Mint-from-nominal extraction first (so the string-level
    # normaliser sees the clean nominal).
    nom_after_mint, mint_after_split = _extract_mint_from_nominal(
        raw_nom, fe.get("mint"))
    if nom_after_mint != raw_nom:
        fe["nominal"] = nom_after_mint
        raw_nom = nom_after_mint
    if mint_after_split != fe.get("mint"):
        fe["mint"] = mint_after_split
    new_nom = _normalise_nominal(raw_nom)
    if new_nom is not None and new_nom != raw_nom:
        fe["nominal"] = new_nom
    raw_mint = fe.get("mint")
    new_mint = _canonicalise_mint(raw_mint)
    if (new_mint != raw_mint
            and not (new_mint is None and raw_mint in (None, ""))):
        fe["mint"] = new_mint
    cat = fe.get("catalog")
    if isinstance(cat, dict):
        _normalise_catalog(cat)
    # fineness-implies-metal rule (parallel to seed-writer hygiene)
    if (fe.get("metal")
            and bool(fe.get("fineness_verified"))
            and not bool(fe.get("metal_verified"))):
        fe["metal_verified"] = True
    # sources-imply-mint rule — with the guards its seed-writer twin
    # carries. It exists for V1 under-claims; it must not overrule a
    # class whose own members decline to vouch for the mint. Without
    # these, every absorb re-promoted the «Clausthal-Zellerfeld» finals
    # that f7527f2 set unverified and whose seeds hold
    # `mint_verified: false` (2026-10-06): the flag came back on a
    # plain re-flow, the value unchanged, only the claim about it.
    sources_fe = fe.get("sources") or []
    _fe_holds = set(fe.get("_curation_holds") or [])
    _members = [unified_by_id[x] for x in [fe.get("id"), *(fe.get("composed_of") or [])]
                if x in unified_by_id]
    _members_decline = bool(_members) and all(
        m.get("mint_verified") is False for m in _members)
    if (fe.get("mint")
            and not isinstance(fe.get("mint"), list)
            and isinstance(sources_fe, list)
            and any(isinstance(s, dict) and s.get("url") for s in sources_fe)
            and not bool(fe.get("mint_verified"))
            and "mint_verified" not in _fe_holds
            and not _members_decline):
        fe["mint_verified"] = True
    # A verified flag attests a value (§4): with the mint empty, the
    # OR-merge above must not leave it `true` (a member seed that still
    # carried a stale flag re-verified the emptied mint of 5614fad's
    # «Tysk» finals on every re-flow, 2026-10-09).
    # Scoped to `mint`; other flag/value pairs show the same shape on
    # ~180 finals and have not been examined.
    if (fe.get("mint_verified") is True and fe.get("mint") in (None, "", [])
            and "mint_verified" not in _fe_holds and "mint" not in _fe_holds):
        fe["mint_verified"] = False


def process_entity(entity_id: str) -> dict:
    """Returns:
      {
        'entity_id': str,
        'unified_total': int,
        'final_total_before': int,
        'final_total_after': int,
        'already_absorbed': int,
        'newly_absorbed': int,
        'genuinely_new': int,
        'bulk_promoted': int,           # entries auto-promoted to final under D37
        'unmatched_unified_ids': [...],
        'multi_match_warnings': [{unified_id, candidates}, ...],
        'enrichment_conflicts': [{final_id, members, conflicts}, ...],
        'enriched_final_entries': [...] (dicts ready to write),
      }
    """
    unified_doc = _load_yaml(V2_SEED_UNIFIED / f"{entity_id}.yml")
    unified_entries: list[dict] = unified_doc.get("coins") or []
    unified_by_id = {u["id"]: u for u in unified_entries if u.get("id")}
    _LIVE_UNIFIED.clear()
    _LIVE_UNIFIED.update(unified_by_id)
    # {head seed → its live class id} — what `"unified-" + seed` used to spell.
    head_to_class = {_seed_of(u): u for u in unified_by_id}
    # The merger's «a Schou number that two types list is not evidence» guard
    # reads a per-entity claims table the merger builds for its own run. Absorb
    # calls the same match_pair against finals, so without the table here the
    # guard was off at the final layer: KMM «1 Krone» records carrying only a
    # Schou number, kept apart by the merger, were folded into the broad
    # Frederik III Krone final (dk-tid-97152) on the next absorb — absorb was
    # not idempotent (2026-10-18).
    import maintenance.merge_seeds_cross_source as _mg_claims
    _mg_claims._SUBVAR_CLAIMS = _mg_claims._build_subvariant_claims(
        unified_by_id, entity_id)

    # Curator no_merges — loaded ONCE, up-front, because every consolidation
    # path below must honour them: the final↔final self-foundation fold, the
    # unified→final absorb loop, and the globally-unique-id absorb fallback.
    # Loading here (rather than just before the absorb loop, as the code did
    # until 2026-07-24) is what puts the fold path under the same authority.
    no_merge_pairs = _load_no_merge_pairs(entity_id)

    final_path = V2_FINAL / f"{entity_id}.yml"
    final_doc = _load_yaml(final_path)
    final_entries: list[dict] = final_doc.get("coins") or []

    # Monotonic-absorb snapshot: the coins currently in `final` (references —
    # in-place normalisation below mutates these same dicts). A post-pass
    # before return re-promotes any of these that a re-run DROPS for a
    # NON-legitimate reason (stale-foundation-purge regroup churn / D40
    # bulk-promote peer-check shift when a new source like IKMK is merged
    # in) — so adding a new source can never silently DE-PROMOTE a coin
    # that was already on the page. It re-adds the prior entry VERBATIM
    # (never a new merge — that stays the merger's job, surfaced for curator
    # review). Legitimate drops (out-of-scope, article-page, genuinely
    # consolidated-into-a-peer) are excluded in the post-pass. See TODO §CH.
    _prior_final_for_monotonic: list[dict] = [
        fc for fc in final_entries if isinstance(fc, dict) and fc.get("id")
    ]

    # Out-of-scope purge: when the pre-write hygiene filter rules are
    # tightened (broader Piaster filter, etc.) entries previously absorbed
    # into final survive because absorb iterates `final_by_id` from the
    # existing file. Drop them here before they re-enter the enrichment
    # cycle — keeps final in sync with the current scope policy.
    # Apply nominal + mint normalisation in-place too — the V1-foundation
    # entries were seeded with raw values; data quality rules
    # (U.År strip, bare-noun prefix, mojibake fix, canonical mint
    # spelling) apply retroactively across the whole pipeline.
    # Curator per-coin exclusions (patterns / stubs the §9 seed filters missed).
    # Loaded here; the AUTHORITATIVE drop is a single filter on the final list
    # right before write (below) so it catches EVERY path a coin can enter final
    # (foundation, bulk-promote, monotonic-guard re-promotion). The bulk-promote
    # skip below is a cheap early-out; the final filter is the source of truth.
    exclusions = _load_exclusions(entity_id)
    excluded_ids = set(exclusions)
    # An undocumented stub is a singleton in the merger (isolated like a
    # `scope: member` id), so it too matches only its own id here.
    member_ids = {k for k, v in exclusions.items()
                  if v.get("scope") == "member" or v.get("category") == "undocumented_stub"}
    # ids matched ANYWHERE this run (bulk-promote skip OR final filter) — an id
    # not matched anywhere is a true orphan (typo / coin already gone from seed).
    excluded_matched: set[str] = set()

    out_of_scope_final_dropped = 0
    kept_finals: list[dict] = []
    for fe in final_entries:
        if isinstance(fe, dict) and (
            _is_out_of_scope_nominal(fe.get("nominal"))
            or _is_out_of_scope_catalog(fe.get("catalog"))
            or _is_out_of_scope_year(fe.get("year_first"))
        ):
            out_of_scope_final_dropped += 1
            continue
        if isinstance(fe, dict):
            _normalise_final_entry(fe, unified_by_id)
        kept_finals.append(fe)
    final_entries = kept_finals

    # Stale-foundation purge: when a V1-bootstrap foundation entry has
    # been merged AWAY by the cross-source merger (its source seed id
    # now belongs to a different unified entry's composed_of), the
    # foundation copy is a stale duplicate. Three shapes:
    #   A. `unified-X` foundation where the cross-source merger has
    #      consolidated `X` into a different unified entry.
    #   B. `X` foundation (V1-direct bootstrap, e.g. `dk-tid-70722`)
    #      where `X` now appears as a source-seed in some unified's
    #      composed_of, but `X` itself is not a unified entry id.
    #   C. Article-page foundations (`*-ernst_*`, `*-artikler_*` —
    #      danskmoent.dk narrative articles ABOUT coins, not coin-
    #      catalog pages themselves). The cache parser correctly
    #      marks these `skip: true`; historical V2 final foundations
    #      from before the skip rule landed persist as phantoms. The
    #      coins these articles describe are already covered by the
    #      canonical Galster pages (f1g-71 Ribe / f1g-74 Ålborg cover
    #      ernst_14p1524's two coins; f1g-50 covers ernst_f1g50ern).
    # All three shapes need purging — the consolidated unified entry's
    # final wrapper subsumes the original V1-foundation data via its
    # composed_of seed-id membership; leaving the orphan foundation
    # results in DUPLICATE coin rows (caught 2026-05-20 audit on
    # KM# 688 / 696 / Tn6 — V1 ucoin foundation + NumisMaster unified
    # appearing as two rows in seed_unsorted).
    stale_foundation_dropped = 0
    article_page_dropped = 0
    # Build: source seed id → its current unified host
    seed_to_unified: dict[str, str] = {}
    for uid, ue in unified_by_id.items():
        for sid in ue.get("composed_of") or []:
            seed_to_unified[sid] = uid
    # When a stale foundation is purged because the merger has consolidated
    # its source seed id into a different unified host, the V1-bootstrap
    # foundation's curator-attested classification (fuss / phase / kind /
    # ruler-spelling / mintmaster, etc.) must MIGRATE to the new host —
    # otherwise the absorb's bulk-promote path would emit the new unified
    # entry with the source's raw `fuss: seed_unsorted` default, silently
    # losing months of curator work.
    #
    # Build a migration table `{new_host_fid: classification_dict}` so the
    # later bulk-promote step can look it up and apply the curator override
    # to the freshly-promoted final entry. Observed 2026-05-26: relocation
    # of Bruun `dk-bruun-5631` from `danish_realm` to `royal_holstein`
    # caused the merger to compose 3 sources (Bruun + V1 `km-29-chr-iv-1640`
    # + NumisMaster) into a new unified id `unified-dk-bruun-5631`. The
    # stale-foundation purge then dropped the V1 entry, taking with it
    # the `fuss: reichsdukatenfuss, phase: I` classification — the merged
    # entry rendered into the seed_unsorted bucket instead of Reichsdukatenfuß.
    curator_migrations: dict[str, dict] = {}

    # Fields migrated from a dropped V1-bootstrap foundation onto its
    # new unified host. Superset of `_FOUNDATION_IMMUTABLE_FIELDS` plus
    # curator-prose fields that hold V1's hand-written description text
    # (Stempelschneider initials, mint-master attribution, Reichsdukatenfuß
    # standard recap — content that's not derivable from any source seed
    # and would otherwise vanish into the void).
    _MIGRATION_PRESERVED_FIELDS = _FOUNDATION_IMMUTABLE_FIELDS | {
        "note",
        # Curator-set year metadata is irreplaceable: V1 entry «1791-1792,
        # 1794, 1802» (4 discrete years) is more accurate than the
        # merger's «1791-1802» wide-span derived from year_first/year_last
        # of the source seeds. Per CLAUDE.md «Source years are immutable
        # — never truncate to fit our taxonomy». Caught 2026-05-27 on
        # KM-650 Christian VII Species-Dukat.
        "year_first", "year_last", "year_ranges", "year_label",
        # Curator-set diameter (V1 scalar, manually verified against
        # specimen catalogues) is dropped by the merger when no cache
        # source provides diameter — preserve it as a fallback.
        "diameter_mm", "diameter_mm_verified",
        # Verification flags travel with the curator's intent.
        "weight_rough_verified", "fineness_verified", "metal_verified",
        "mint_verified",
    }
    # Fields that MERGE rather than replace. `sources` from V1
    # foundations carry curator-handpicked URLs (NGC price guides,
    # Smithsonian collection links, museum pages, Wikipedia analyses)
    # that NO source seed produces. The merger's unified entry has
    # cache-derived sources (Bruun PDFs, ucoin tids, NumisMaster); we
    # want BOTH sets on the final entry, deduplicated by URL.
    _MIGRATION_MERGE_FIELDS = frozenset({"sources"})

    def _migrate_classification(fe: dict, new_host_fid: str) -> None:
        """Snapshot curator-set fields for migration to new host.

        Includes foundation-immutable (fuss/phase/kind/etc.) AND
        curator-prose `note` field — the V1 entry's hand-written
        description that captures mint-master initials, engraver names,
        and other context not encoded in any source seed's structured
        fields. ALSO year-metadata fields when the V1 curator set
        discrete years that merger's range-derivation would lose.
        """
        snapshot = {
            field: fe[field]
            for field in _MIGRATION_PRESERVED_FIELDS
            if field in fe and fe[field] not in (None, "", [], {})
        }
        # Merge-fields: collect curator-added entries (sources list)
        # under a separate key so the bulk-promote applier knows to
        # MERGE not REPLACE.
        merge_snapshot = {}
        for field in _MIGRATION_MERGE_FIELDS:
            v = fe.get(field)
            if v not in (None, "", [], {}):
                merge_snapshot[field] = v
        if not snapshot and not merge_snapshot:
            return
        existing = curator_migrations.get(new_host_fid) or {}
        existing.update(snapshot)
        # Every retired peer's classification, so the applier can tell one
        # agreed classification from a contradiction (see
        # `_apply_migrated_merge_fields`).
        if fe.get("fuss") not in (None, "", "seed_unsorted"):
            existing.setdefault("__classes__", []).append(
                (fe.get("fuss"), fe.get("phase"), fe.get("kind")))
        # Accumulate merge-field entries across multiple stale-foundations
        # pointing at the same new host.
        for k, vlist in merge_snapshot.items():
            mkey = f"__merge__{k}"
            ex_merge = existing.get(mkey) or []
            if isinstance(vlist, list):
                ex_merge.extend(vlist)
            else:
                ex_merge.append(vlist)
            existing[mkey] = ex_merge
        curator_migrations[new_host_fid] = existing

    relocated_out = _cross_entity_relocated_out(entity_id)

    # Cross-entity CARRY-IN: snapshot the curator fields of every source-side
    # final whose coin moves HERE, keyed by its host unified id. They reach a
    # bulk-promoted host through `curator_migrations` (gap-fill semantics),
    # and an already-existing host through `_gapfill_cross_carry` below.
    # issuing_entity never travels — the coin's entity is what changed.
    cross_carry: dict[str, dict] = {}
    for host, src_ent, src_fe in _cross_entity_carry_in(entity_id,
                                                       unified_entries):
        carried = {k: v for k, v in src_fe.items() if k != "issuing_entity"}
        before = set(curator_migrations.get(host) or {})
        _migrate_classification(carried, host)
        snap = curator_migrations.get(host) or {}
        cross_carry[host] = {k: v for k, v in snap.items()
                             if not k.startswith("__")}
        print(f"  [{entity_id}] cross-entity carry: {src_ent}/"
              f"{src_fe.get('id')} → {host} "
              f"({len(set(snap) - before) or len(snap)} field(s))")

    def _gapfill_cross_carry(entry: dict, fid: str, composed: list) -> None:
        snap = cross_carry.get(fid)
        if snap is None:
            for mid in composed:
                if mid in cross_carry:
                    snap = cross_carry[mid]
                    break
        if not snap:
            return
        for field, value in snap.items():
            cur = entry.get(field)
            if field == "fuss" and cur in (None, "seed_unsorted"):
                entry[field] = value
            elif field == "phase" and (cur is None or (
                    isinstance(cur, str) and cur in _SEED_TAG_PHASES)):
                # A per-page phase dict ({denmark: I, …}) is a curator
                # value, never a seed tag — and unhashable for the set test.
                entry[field] = value
            elif field not in ("fuss", "phase") and cur in (None, "", [], {}):
                entry[field] = value

    surviving_finals: list[dict] = []
    for fe in final_entries:
        fid = fe.get("id") if isinstance(fe, dict) else None
        if not fid:
            surviving_finals.append(fe)
            continue
        composed = fe.get("composed_of") or []
        # «Effectively empty» composed_of: either truly empty OR a
        # self-link (foundation points only to itself, which is a
        # V1-bootstrap artefact, not a real cross-source composition).
        composed_real = [c for c in composed if c != fid]
        # Shape C: article-page foundation. Check sources[] for known
        # article-page URL paths (danskmoent.dk /ernst/ / /artikler/).
        # The cache parser marks these `skip: true`; the canonical
        # Galster catalog pages cover their coins. Pure narrative
        # foundations have empty composed_of (no source seed entry)
        # or a self-link only.
        if not composed_real:
            srcs = fe.get("sources") or []
            is_article = False
            for s in srcs:
                if not isinstance(s, dict):
                    continue
                url = str(s.get("url") or "")
                if "/ernst/" in url or "/artikler/" in url:
                    is_article = True
                    break
            if is_article:
                article_page_dropped += 1
                continue
        # Shape A: `unified-X` foundation
        if (_is_promoted(fe)
                and fid not in unified_by_id):
            source_id = _seed_of(fid)
            new_host = seed_to_unified.get(source_id) or _resolve_class(fid)
            if new_host and new_host != fid:
                _migrate_classification(fe, new_host)
                stale_foundation_dropped += 1
                continue
            # Shape D: orphan unified-X foundation where X is gone from
            # EVERY unified entry's composed_of (no `new_host` lookup
            # hit). The source seed id was removed from seed entirely
            # (e.g. phantom-cleanup after the parser learned to skip
            # the page that originally produced it). The final entry
            # is now a true orphan with no live data feed and would
            # otherwise persist indefinitely. Only fire when the
            # foundation is a bulk-promoted self-link (composed_of
            # == [fid]) — a curator-composed unified entry with N>=2
            # different composed_of members is a different shape that
            # needs explicit curator decision before dropping.
            if (new_host is None
                    and source_id not in seed_to_unified
                    and composed == [fid]):
                stale_foundation_dropped += 1
                continue
        # Shape B: V1-direct bootstrap foundation whose id is now a
        # source-seed in some unified's composed_of. Detection requires
        # both: (a) fid is composed BY a unified, (b) fid itself is not
        # a unified entry id, (c) foundation has empty composed_of (not
        # the host of any seed itself — pure leaf foundation).
        elif (fid in seed_to_unified
                and fid not in unified_by_id
                and not composed):
            new_host = seed_to_unified[fid]
            if new_host != fid:
                _migrate_classification(fe, new_host)
                stale_foundation_dropped += 1
                continue
        surviving_finals.append(fe)
    if stale_foundation_dropped:
        print(f"  [{entity_id}] stale-foundation purge: "
              f"{stale_foundation_dropped} entries dropped (merged into peers)")
    if article_page_dropped:
        print(f"  [{entity_id}] article-page purge: "
              f"{article_page_dropped} entries dropped (narrative articles)")

    # Shape E: self-foundation reconciliation. When a unified entry was
    # bulk-promoted as `composed_of: [self]` in a previous run AND a
    # V1-bootstrap foundation peer now `confident`-matches it (4/4
    # primary signals), the self-foundation is a duplicate. Drop it from
    # final; the iteration loop below will pick up the unified entry
    # from seed_unified/ and absorb it into the V1-foundation peer's
    # composed_of via the standard match_pair path. Caught 2026-05-26
    # on KM-94 1642 1 Ducat: V1-bootstrap `km-94-fr-iii-1642` (carrying
    # mintmaster HG + Bruun catalog refs + curator note prose) and
    # self-promoted `unified-schleswig_holstein-numismaster-99481`
    # (carrying NumisMaster fineness+weight) sat side-by-side as two
    # separate rows even though match_pair returned confident for the
    # pair.
    #
    # Trigger conditions (ALL must hold):
    #   - fid.startswith("unified-")
    #   - fid in unified_by_id (the underlying unified still exists)
    #   - composed_of == [fid] (pure self-link, not a curator-composed
    #     entry with multiple members)
    #   - exactly ONE non-`unified-`-prefixed peer in `surviving_finals`
    #     returns `decision: confident` from match_pair
    #   - classification fields (fuss/phase/kind/issuing_entity) either
    #     agree exactly OR the self-foundation carries the default
    #     `seed_unsorted` fuss (i.e. no curator decision has fired yet
    #     on the self-foundation, so V1's classification is authoritative)
    #
    # Strict 1-peer requirement: if multiple V1 peers match confidently,
    # fold direction is ambiguous and needs curator review. If zero V1
    # peers match, the self-foundation stays as its only home.
    #
    # Classification-disagreement guard: when both sides carry curator-
    # set fuss/phase/kind that DIFFER, don't silently lose either —
    # surface as a skip and let the curator resolve.
    v1_foundations_for_fold = [
        fe for fe in surviving_finals
        if isinstance(fe, dict) and fe.get("id")
        and not _is_promoted(fe)
    ]
    _CLASSIFICATION_FIELDS = ("fuss", "phase", "kind", "issuing_entity")

    def _classifications_compatible(self_fe: dict, v1_fe: dict) -> bool:
        """Self-foundation may fold into V1-foundation iff classifications
        agree exactly OR self has the default `seed_unsorted` fuss.
        Returns False if there's a curator-set disagreement on any field."""
        sf_fuss = self_fe.get("fuss")
        if sf_fuss in (None, "seed_unsorted"):
            # No curator decision on self yet → V1 is authoritative.
            return True
        for field in _CLASSIFICATION_FIELDS:
            sv = self_fe.get(field)
            vv = v1_fe.get(field)
            if sv in (None, "", "seed_unsorted"):
                continue
            if vv in (None, "", "seed_unsorted"):
                continue
            if sv != vv:
                return False
        return True

    self_foundation_folded = 0
    # Self-foundations dropped on the PREDICTION that the absorb loop will
    # fold their unified into the matched peer. When the loop does not (its
    # match runs unified-vs-final, the prediction final-vs-final, and the two
    # can disagree), the unified reaches the bulk-promote path as if new and
    # loses the classification its own final carried — Hede 5B, 4 Skilling
    # Rigsmønt, 18_5_thaler at HEAD, seed_unsorted after (2026-10-17). The
    # promote path restores the dropped final instead.
    _folded_self: dict[str, dict] = {}
    self_foundation_fold_skipped_multi: list[str] = []
    self_foundation_fold_skipped_clash: list[str] = []
    final_after_fold: list[dict] = []
    _fold_blocker = _cblock.ConfidentBlocker(v1_foundations_for_fold, entity_id)
    for fe in surviving_finals:
        if not isinstance(fe, dict):
            final_after_fold.append(fe)
            continue
        fid = fe.get("id")
        composed = fe.get("composed_of") or []
        if not (fid and _is_promoted(fe)
                and fid in unified_by_id
                and composed == [fid]):
            final_after_fold.append(fe)
            continue
        # Self-foundation candidate. Find V1-peer matches via match_pair.
        matches = []
        # Only peers sharing a ruler or catalogue token can be confident
        # (lib/confident_blocking.py) — the verdicts are match_pair's own.
        _cblock.verify(_fold_blocker, fe, v1_foundations_for_fold,
                       lambda vf: not _curator_no_merged(fe, vf, no_merge_pairs, unified_by_id)
                       and match_pair(fe, vf, entity_id).get("decision") == "confident")
        for vf in _cblock.select(_fold_blocker, fe, v1_foundations_for_fold):
            # Curator no_merge outranks any content match. Without this the
            # fold re-glues at the FINAL layer a pair the merger correctly
            # kept apart at seed_unified — the failure only surfaces once the
            # self-foundation loses its exact-id tie to its final (e.g. a
            # cross-entity merge renames the unified id), at which point the
            # content match by shared KM takes over (2026-07-23: km A119
            # fused dk-bruun-6737's group with dk-tid-145589).
            if _curator_no_merged(fe, vf, no_merge_pairs, unified_by_id):
                continue
            result = match_pair(fe, vf, entity_id)
            if result.get("decision") == "confident":
                matches.append(vf)
        if len(matches) == 1:
            if _classifications_compatible(fe, matches[0]):
                # Safe to fold. Drop self-foundation; loop below will
                # absorb the unified into V1 via the normal match_pair path.
                self_foundation_folded += 1
                _folded_self[fid] = fe
                continue
            # Classification disagreement — needs curator review.
            self_foundation_fold_skipped_clash.append(fid)
        elif len(matches) > 1:
            self_foundation_fold_skipped_multi.append(fid)
        final_after_fold.append(fe)
    if self_foundation_folded:
        print(f"  [{entity_id}] self-foundation fold: "
              f"{self_foundation_folded} entries dropped "
              f"(re-absorb into V1 peers via match_pair)")
    if self_foundation_fold_skipped_multi:
        print(f"  [{entity_id}] self-foundation fold: "
              f"skipped {len(self_foundation_fold_skipped_multi)} "
              f"(multiple V1 peers match): "
              f"{self_foundation_fold_skipped_multi[:3]}")
    if self_foundation_fold_skipped_clash:
        print(f"  [{entity_id}] self-foundation fold: "
              f"skipped {len(self_foundation_fold_skipped_clash)} "
              f"(curator classification clash): "
              f"{self_foundation_fold_skipped_clash[:3]}")
    surviving_finals = final_after_fold

    final_entries = surviving_finals
    final_by_id = {f["id"]: f for f in final_entries if f.get("id")}

    bulk_promote_mode = _bulk_promote_mode(entity_id)

    # D41 — reign-index ruler inference, extended from Phase 3.2 to
    # Phase 4 absorb. The merger pre-pass (`merge_seeds_cross_source.py`)
    # builds a `{year → set(rulers)}` index from members that DO carry
    # an attested ruler and uses it to infer ruler on null-ruler coins
    # via singleton-year lookup (D33). Until D41 the absorb script did
    # NOT forward that index into its `match_pair` calls, so the H-case
    # pending entries that the merger's pre-pass had inferred ruler on
    # were still treated as ruler=None in absorb's match — losing the
    # inference at the Phase 3.2 → Phase 4 boundary. Building the index
    # here from BOTH unified + foundation entries (both carry attested
    # rulers) and forwarding to every match_pair / _has_basic_peer /
    # _all_basic_peers_no_match_primary call restores the inference.
    reign_index = _build_reign_index(
        list(unified_entries) + list(final_entries), entity_id
    )

    # PURGE stale composed_of entries — when the cross-source merger
    # consolidates two previously-separate unified entries into one
    # (e.g. unified-denmark-numismaster-65046 + unified-dk-hede-c4h134
    # → unified-dk-hede-c4h134 after D33 ruler-inference unlocks the
    # merge), the old unified id no longer exists in seed_unified.
    # Without this purge those stale ids linger in final.composed_of
    # and trip audit_v2 I2 «composed_of references unknown id». The
    # replacement unified id gets added by the normal match-pair pass
    # below, so we don't lose information — just drop dangling refs.
    # `unified_by_id` is built from THIS entity's seed_unified alone, so
    # «not in unified_by_id» answers two different questions at once: the class
    # is gone, or the class MOVED to another entity. Purging on the second
    # answer deletes the membership record — the coin stops being traceable
    # through composed_of at all, which is worse than the dangling ref this
    # purge exists to remove.
    #
    # It had never fired that way because a coin had never changed entity file:
    # measured across the 40 most recent commits touching data/v2/final/
    # (2026-07-31 … 2026-08-20), zero coins moved. The 2026-08-21 mint fixes
    # made many mints readable for the first time, and `issuing_entity` is
    # derived from the mint, so relocation stopped being hypothetical.
    #
    # A relocated member is left in place: the coin lives in the destination
    # entity per the home-file rule (audit_v2 I1 / D5 / D2 — every coin lives in
    # the ONE file `_home_entity` picks, and the build's Pass 2 inverse index
    # renders a multi-entity coin on every consuming page), and this entity's
    # stale final is dropped by `_final_is_routed_away` further down. Purging
    # its composed_of first would strip the very evidence that filter reads.
    #
    # A purged id whose seed now lives in ANOTHER class (a split, or an errata
    # that re-homed it — KMM 439647 → 4 Dukat, 2026-09-28) leaves its baked
    # contributions on this host: sources, catalogue indices. Those are
    # removed surgically — only what that seed alone supplied; anything a
    # remaining member also attests stays (_surgical_decontaminate). A purged
    # id whose seed is still inside a kept class is a rename, not a departure,
    # and removes nothing.
    purged_count = 0
    departed_decontaminated = 0
    _home = _unified_home_index()
    for fid, fc in final_by_id.items():
        original_composed = fc.get("composed_of") or []
        kept = [cid for cid in original_composed
                if cid in unified_by_id or cid in _home]
        if len(kept) != len(original_composed):
            gone = [cid for cid in original_composed if cid not in kept]
            staying_seeds = set()
            for cid in kept:
                staying_seeds |= set((unified_by_id.get(cid) or {}).get("composed_of") or [])
                staying_seeds.add(_seed_of(cid))
            departed = [_seed_of(cid) for cid in gone
                        if _seed_of(cid) not in staying_seeds]
            departed += _other_departed_members(gone, kept, staying_seeds, departed)
            departed_recs = [r for r in (_seed_record(entity_id, sid) for sid in departed) if r]
            if departed_recs:
                remaining = [unified_by_id[c] for c in kept if c in unified_by_id]
                _surgical_decontaminate(fc, departed_recs, remaining)
                departed_decontaminated += len(departed_recs)
            fc["composed_of"] = kept
            purged_count += len(original_composed) - len(kept)
    # Seeds that left a class which KEPT its id (merger sidecar
    # `<entity>.departed.json`): same surgical removal as above. The purge
    # only sees ids that vanished, so a split that keeps the class id left
    # the departed seeds' indices on the host final.
    import json as _json
    _dep_path = ROOT / "data" / "v2" / "match_uncertainty" / f"{entity_id}.departed.json"
    _departed_by_class = (_json.loads(_dep_path.read_text(encoding="utf-8"))
                          if _dep_path.exists() else {})
    if _departed_by_class:
        for fid, fc in final_by_id.items():
            comp = fc.get("composed_of") or []
            if not any(c in _departed_by_class for c in comp):
                continue
            staying = set()
            for cid in comp:
                staying |= set((unified_by_id.get(cid) or {}).get("composed_of") or [])
                staying.add(_seed_of(cid))
            gone = {s for c in comp for s in _departed_by_class.get(c, [])} - staying
            recs = [r for r in (_seed_record(entity_id, sid) for sid in sorted(gone)) if r]
            if recs:
                remaining = [unified_by_id[c] for c in comp if c in unified_by_id]
                _surgical_decontaminate(fc, recs, remaining)
                departed_decontaminated += len(recs)
    if departed_decontaminated:
        print(f"  stale-purge: removed the exclusive contributions of "
              f"{departed_decontaminated} departed seed(s)")

    # PURGE over-merge composed_of members (CLAUDE.md §9.4 base-KM split).
    # Older pipeline code fused entries of DIFFERENT base KM into one final
    # (e.g. dk-tid-97364 km=248 absorbing unified-dk-hede-f3h61 km=240 +
    # f3h82 km=169 → three Krause types in one row). The current matcher
    # returns no_match on these, but the additive absorb never re-validated
    # existing composed_of, so the stale fusion persisted across runs. The
    # curator-reviewed SAFE allowlist (data/v2/overmerge_purge_allowlist.yml)
    # lists, per host, the members to evict: each carries a different base KM
    # than the host AND self-attributes (own KM, no orphan no-KM member
    # entangled, no two evicted members sharing a KM).
    #
    # CRITICAL: simply dropping the member from composed_of is NOT enough —
    # the host's accumulated fields (catalog, weights, sources, year) were
    # BAKED INTO the foundation entry by prior enrichment runs (_deep_merge_
    # catalog merges members[0]=fc's own catalog, so an evicted member's
    # km/hede survives in fc even after it leaves composed_of). That stale
    # km then lets the matcher RE-ABSORB the evicted member this very run
    # (48==48). So we RESET each host's accumulated fields to its clean
    # foundation twin (the seed_unified or raw-seed entry of the same id),
    # then drop evicted members + re-enrich from the remaining members only.
    # Curator-immutable fields (fuss/phase/kind/nominal/ruler/…) + composed_of
    # are preserved on fc. Evicted members are force-promoted standalone (or
    # re-matched into an existing same-KM home) below. COMPLEX cases (no-KM
    # member / A-prefix / same-km-multi / no clean twin) are NOT in the
    # allowlist — they await curator image verification.
    forced_evict_promote: set[str] = set()
    _purge_allow = _load_yaml(V2_OVERMERGE_PURGE)
    if isinstance(_purge_allow, dict) and any(
            h in final_by_id for h in _purge_allow):
        # Clean-foundation twin lookup: seed_unified (this entity) ∪ raw seeds.
        _twin: dict[str, dict] = dict(unified_by_id)
        for _sf in V2_SEED.rglob(f"*/{entity_id}.yml"):
            _sdoc = _load_yaml(_sf)
            for _sc in (_sdoc.get("coins") or []):
                if isinstance(_sc, dict) and _sc.get("id"):
                    _twin.setdefault(_sc["id"], _sc)
        # Fields the over-merge accumulated onto the foundation — reset from
        # the twin so they re-derive cleanly from the post-purge member set.
        _ACCUM = ("catalog", "weight_rough_g", "weight_range_g", "fineness", "diameter_mm",
                  "sources", "year_first", "year_last", "year_ranges",
                  "year_label", "year_verified")
        for host_id, evict_ids in _purge_allow.items():
            fc = final_by_id.get(host_id)
            if not fc or not isinstance(evict_ids, list):
                continue
            comp = fc.get("composed_of") or []
            evict_set = {e for e in evict_ids if e in comp}
            if not evict_set:
                continue
            twin = _twin.get(host_id)
            if twin is None:
                # No clean twin → cannot safely un-bake; leave merged (the
                # allowlist generator already filtered these to COMPLEX, so
                # this branch is a defensive no-op).
                continue
            for fld in _ACCUM:
                if fld in twin:
                    fc[fld] = copy.deepcopy(twin[fld])
                else:
                    fc.pop(fld, None)
            fc["composed_of"] = [c for c in comp if c not in evict_set]
            forced_evict_promote |= evict_set
    if forced_evict_promote:
        print(f"  over-merge purge: evicted {len(forced_evict_promote)} "
              f"different-KM member(s) + reset host(s) to clean twin "
              f"→ re-match + force-promote standalone")

    # RE-VALIDATE composed_of membership (IDENTITY mismatch eviction).
    # The over-merge purge above only handles the curator-reviewed base-KM
    # allowlist; this pass is criterion-driven and catches the broader
    # «wrong-nominal member fused into a foundation» class (e.g. KM 42
    # «8 Skilling» dragging in «1 Denning» + «4 Skilling lybsk»). Criterion
    # = genuine nominal differ + no type-level catalogue tie (= the shipped
    # merger nominal discriminator, applied to existing membership). Each
    # evicted member is surgically decontaminated off the host (its weight /
    # source contributions removed, orphan + remaining-member data kept),
    # dropped from composed_of, and force-promoted standalone so it re-homes
    # — the discriminator then blocks it re-absorbing (no type-level tie).
    if REVALIDATE_ENABLED:
        # Curator-forced merges are authoritative — exempt their member pairs
        # from re-validate eviction (positive direction of merge_decisions,
        # mirroring the no_merges authority below). Sources: this entity's
        # merge_decisions::merges + the global _cross_entity::merges.
        _fm_pairs: set = set()
        for _src in (V2_MERGE_DECISIONS / f"{entity_id}.yml",
                     V2_MERGE_DECISIONS / "_cross_entity.yml"):
            for _mg in (_load_yaml(_src).get("merges") or []):
                _mem = [x for x in (_mg.get("members") or []) if x]
                for _i in range(len(_mem)):
                    for _j in range(_i + 1, len(_mem)):
                        _fm_pairs.add(frozenset({_mem[_i], _mem[_j]}))
        revalid = _revalidate_composed_of(
            final_by_id, unified_by_id, entity_id, _fm_pairs, no_merge_pairs)
        revalid_evicted = 0
        for host_id, evict_set in revalid.items():
            fc = final_by_id.get(host_id)
            if not fc:
                continue
            comp = list(fc.get("composed_of") or [])
            evict_now = {e for e in evict_set if e in comp}
            if not evict_now:
                continue
            evicted_members = [unified_by_id[e] for e in evict_now
                               if e in unified_by_id]
            remaining_members = [unified_by_id[c] for c in comp
                                 if c not in evict_now and c in unified_by_id]
            _surgical_decontaminate(fc, evicted_members, remaining_members)
            fc["composed_of"] = [c for c in comp if c not in evict_now]
            forced_evict_promote |= evict_now
            revalid_evicted += len(evict_now)
            for e in sorted(evict_now):
                m = unified_by_id.get(e, {})
                print(f"  re-validate: {host_id} ({fc.get('nominal')!r}) "
                      f"✗ evict {e} ({m.get('nominal')!r}) — identity mismatch")
        if revalid_evicted:
            print(f"  re-validate: evicted {revalid_evicted} identity-"
                  f"mismatched member(s) across {len(revalid)} host(s) "
                  f"→ decontaminated + force-promote standalone")

    # Build: already-absorbed unified ids (across all final composed_of lists)
    already_absorbed: dict[str, str] = {}
    for fid, fc in final_by_id.items():
        # A recorded empty duplicate keeps no class: the registry may hand
        # the id it still lists to a class re-cut by a split (km-271-fr-iii-1666
        # listed c-e4b0ea48, which the Hede 116 class inherited, 2026-11-08) —
        # it must then go through the host search like any other class.
        if str(fid) in _empty_duplicate_removals():
            fc["composed_of"] = []
            continue
        for cid in fc.get("composed_of") or []:
            already_absorbed[cid] = fid

    # Curator no_merges (merge_decisions::no_merges) are authoritative over
    # the absorb matcher too: a member the curator declared a DIFFERENT coin
    # from a foundation must NOT be absorbed into it — even when match_pair
    # says confident on nominal+ruler+year. The §9.4 base-KM guard cannot
    # catch the no-KM case (e.g. dk-tid-94338 KM 564 vs Hede 9 f5h9: f5h9 has
    # no KM, so it would re-fuse on nominal+year confidence). Resolve each
    # entry to its underlying SEED set (a final foundation's composed_of holds
    # unified ids → expand via unified_by_id to their seeds; its own id is a
    # seed for raw-seed foundations) and refuse any absorb that would unite a
    # registered no_merge seed pair.
    # `no_merge_pairs` is loaded at the top of process_entity (it also gates
    # the final↔final fold above); `_curator_no_merged` / `_entry_seed_ids`
    # are module-level so the same seed-id resolution — including the
    # `unified-` prefix strip — applies identically on every path.

    # SHELLS — finals superseded by a live class (see `_superseding_class`).
    # Dropped after enrichment and never re-promoted by the monotonic guard,
    # unless they carry curation (kept and reported).
    _live_members = set(unified_by_id) | set(_unified_home_index())

    # Iterate unified entries, find matches in final
    new_links: dict[str, list[str]] = defaultdict(list)
    unmatched: list[str] = []
    multi_match: list[dict] = []
    already_in = 0
    _cand_finals = list(final_by_id.values())
    _cand_blocker = _cblock.ConfidentBlocker(_cand_finals, entity_id, reign_index)

    for unified in unified_entries:
        uid = unified.get("id")
        if not uid:
            continue
        if uid in already_absorbed:
            already_in += 1
            continue
        # A curator-excluded class never joins an existing final: the
        # exclusion purge below drops every final that lists an excluded
        # member, so absorbing it would remove the host coin with it
        # (2026-10-17: the off-strike kmk-136896 matched the Portugaløser
        # final dk-tid-163077, an undocumented stub matched the Hvid Galster
        # 36 class, and both hosts vanished). The excluded class itself is
        # dropped as before.
        if excluded_ids:
            _x_hit = _coin_exclusion_hit(unified, excluded_ids, member_ids)
            if _x_hit:
                excluded_matched |= _x_hit
                continue
        # Find match against final entries (per §5.2 hierarchy)
        candidates = []
        _u_has_catalog = bool(_catalog_refs(unified, entity_id))
        # A class the merger split off classified finals keeps their
        # classification (`_split_parent_classification`); it must not be
        # re-hosted by an unclassified final, which would drop it into
        # seed_unsorted after all (sonderburg KMM 200983-5, 2026-11-03).
        _u_carries = _split_parent_classification(uid, _prior_final_for_monotonic)
        _cblock.verify(_cand_blocker, unified, _cand_finals,
                       lambda fc: not _curator_no_merged(unified, fc, no_merge_pairs, unified_by_id)
                       and not (_u_has_catalog and fc.get("fuss") in (None, "", "seed_unsorted")
                                and not _catalog_refs(fc, entity_id))
                       and match_pair(unified, fc, entity_id,
                                      reign_index=reign_index)["decision"] == "confident")
        for fc in _cblock.select(_cand_blocker, unified, _cand_finals):
            fid = fc["id"]
            if _curator_no_merged(unified, fc, no_merge_pairs, unified_by_id):
                continue  # curator no_merge: different coin — never absorb
            # A final the curator recorded as an empty duplicate never hosts
            # a new class: emptied by a merge, its catalogue shrinks to what no
            # member gives and it matched an unrelated class on nominal + year
            # alone (km-a445-chr-v-1696 took Hede 26, 2026-11-08).
            if str(fid) in _empty_duplicate_removals():
                continue
            if _u_carries and fc.get("fuss") in (None, "", "seed_unsorted"):
                continue
            # An unclassified final with no catalogue index at all (a bare
            # KMM «1 Krone», no year) is never the host of a class that has
            # one: matched on nominal + ruler alone it became a hub that
            # pulled in Hede 104 (kronemont) and KM 428 (kronemont_fine)
            # together and dropped both to seed_unsorted (2026-10-17).
            if (_u_has_catalog and fc.get("fuss") in (None, "", "seed_unsorted")
                    and not _catalog_refs(fc, entity_id)):
                continue
            result = match_pair(unified, fc, entity_id, reign_index=reign_index)
            if result["decision"] == "confident":
                candidates.append(fid)
        # Globally-unique-ID absorb fallback (§dup-audit T1 residual,
        # 2026-05-30). When no confident match_pair candidate exists, a
        # unified entry STILL absorbs into a foundation that shares an
        # AGREEING globally-unique ref (numista N# / bruun coll-id) —
        # PROVIDED exactly one foundation qualifies AND match_pair's
        # failure was not on a hard physical signal (metal / nominal).
        # This catches the «same Numista type, divergent Lange sub-number»
        # case (e.g. unified-dk-numista-301095 vs km-132-chr-a-1681 —
        # both cite N#301095 + km=132, but lange «405» vs «404A,405» makes
        # the catalog chain «disagree» → match_pair no_match). The shared
        # N# is identity-proof; the Lange divergence is cross-source noise.
        #
        # Scoped to ABSORB only (not the merger's union-find) so it can't
        # trigger transitive over-merge across seeds. The exactly-one
        # guard rejects the year-variant false-positive (Numista groups
        # multiple struck years under one N#; OUR data splits them into
        # several foundations → multiple share the N# → ambiguous → skip).
        if not candidates:
            u_refs = _catalog_refs(unified, entity_id)
            id_fallback = []
            for fid, fc in final_by_id.items():
                if _curator_no_merged(unified, fc, no_merge_pairs, unified_by_id):
                    continue  # curator no_merge: different coin — never absorb
                if str(fid) in _empty_duplicate_removals():
                    continue  # recorded empty duplicate: never a host
                f_refs = _catalog_refs(fc, entity_id)
                if not _shares_unique_id_ref(u_refs, f_refs):
                    continue
                r = match_pair(unified, fc, entity_id, reign_index=reign_index)
                # Don't override a hard physical-signal disagreement.
                if r["primary"].get("metal") is False:
                    continue
                if r["primary"].get("nominal") is False:
                    continue
                # §9.4 guard: never absorb across genuinely different BASE KM,
                # even on a shared globally-unique ref. Numista groups multiple
                # Krause KM under one N#, so a shared N# must NOT fuse KM 40
                # with KM 48 (this fallback was the over-merge root cause —
                # 2026-05-31 audit). Bare-vs-subvariant (KM 70 ≡ 70.1) and
                # absent-KM still pass: divergent ONLY when both base-sets are
                # non-empty AND disjoint (list-form KM that shares a base, e.g.
                # 21.2 vs ['21','21.1'], is the SAME coin).
                ub, fb = _km_bases(unified), _km_bases(fc)
                if ub and fb and ub.isdisjoint(fb):
                    continue
                id_fallback.append(fid)
            if len(id_fallback) == 1:
                candidates = id_fallback
        if not candidates:
            unmatched.append(uid)
        elif len(candidates) == 1:
            new_links[candidates[0]].append(uid)
        else:
            # Multi-match — ambiguous; flag for review, link to first
            new_links[candidates[0]].append(uid)
            multi_match.append({"unified_id": uid, "candidates": candidates})

    # Re-derive enrichment on each final entry whose composed_of CHANGED
    # OR re-derive on all (idempotent — same output for stable input).
    # We choose «re-derive on all» so the data-accumulation invariant is
    # always enforced fresh: every final's multi-source lists reflect
    # the current composed_of state without growing or shrinking
    # accidentally.
    enriched_entries: list[dict] = []
    enrichment_conflicts: list[dict] = []
    for fid, fc in final_by_id.items():
        # Compose member list: final itself (foundation, top priority) +
        # any unified entries in composed_of (after new links applied)
        full_composed = sorted(set(fc.get("composed_of") or []) | set(new_links.get(fid, [])))
        base = _own(fc)
        members = [base]
        # With the self-union off the first class decides a scalar the
        # skeleton no longer carries (nominal, ruler, a single-slot catalogue
        # register); that must be the final's HEAD class (D49: the final's id
        # is its head class's id), not whichever class id sorts first.
        for mid in _head_class_order(fc, full_composed, unified_by_id):
            if mid in unified_by_id:
                members.append(unified_by_id[mid])
        enriched, conflicts = _enrich_final_entry(base, members, entity_id)
        if _rebuilds(fc):
            _normalise_final_entry(enriched, unified_by_id)
        _apply_migrated_merge_fields(enriched, fid, full_composed,
                                     curator_migrations)
        _gapfill_cross_carry(enriched, fid, full_composed)
        _apply_catalog_km_hold(enriched, fc)
        enriched_entries.append(enriched)
        if conflicts:
            enrichment_conflicts.append({
                "final_id": fid,
                "members": full_composed,
                "conflicts": [
                    {"field": f, "foundation_value": t, "absorbed_value": o}
                    for f, t, o in conflicts
                ],
            })

    # D37 BULK-PROMOTE PENDING: when the curator-decision flag is set,
    # the unmatched unified entries (= no V1-foundation conflict possible
    # because there IS no V1 foundation, by assertion) become the
    # entity's INITIAL foundation. Each unified entry's data is written
    # into final verbatim, with the `composed_of` audit-trail listing
    # the unified id itself (a self-promote — distinguishes a bulk-
    # promoted entry from a V1-bootstrap-foundation entry that has
    # `composed_of: []`).
    # Pre-load curator assignments so the bulk-promote loop can force-
    # promote any pending unified entry that the curator has explicitly
    # classified. Without this, an assignment on a pending entry whose
    # bulk_promote mode would otherwise skip it (e.g.
    # `no_basic_peer_only` when a basic peer exists) goes unapplied —
    # the assignment is the curator's explicit «yes, add this row»
    # decision, so the policy gate should be bypassed for it.
    # Keys are resolved through `_decision_keys` (D49 stage 1): a decision on a
    # SEED id force-promotes the pending class that holds the seed.
    _decisions_pre = _load_yaml(V2_CLASSIFICATION_DECISIONS / f"{entity_id}.yml")
    _assignment_by_key, assign_conflicts = _index_assignments(
        _decisions_pre.get("assignments") or [])
    _assignment_ids: set[str] = set(_assignment_by_key)

    bulk_promoted: list[str] = []
    bulk_skipped: list[str] = []  # mode="no_basic_peer_only" — peer-exists cases stay pending
    promoted_near_peers: list[str] = []  # mode="all" — promoted despite a metal+nominal peer
    carried_classifications: list[dict] = []  # split-off classes that kept their parents' fuss/phase
    if bulk_promote_mode is not None:
        existing_finals_for_peer_check = list(final_by_id.values())
        for uid in unmatched:
            unified = unified_by_id.get(uid)
            if not unified:
                continue
            # Curator exclusion (cheap early-out): never bulk-promote an excluded
            # coin. Record the match so the orphan check below stays correct on
            # re-runs (once dropped, the coin only reappears here as unmatched).
            if excluded_ids:
                _u_hit = _coin_exclusion_hit(unified, excluded_ids, member_ids)
                if _u_hit:
                    excluded_matched |= _u_hit
                    continue
            # Curator-assignment force-promote: if this unified id has
            # an explicit fuss/phase assignment, promote regardless of
            # the bulk_promote_mode gate. Curator decided — the gate
            # exists to keep ambiguous cases parked in pending, not
            # to override decisions.
            force_promote = uid in _assignment_ids or uid in forced_evict_promote
            # Mode «no_basic_peer_only» (D39): only promote when the
            # unified entry has NO metal+nominal peer in foundation.
            # Skips D/E/H/C-category cases where promoting would
            # silently duplicate an existing foundation entry whose
            # auto-match was blocked by a fixable signal disagreement.
            if bulk_promote_mode == "no_basic_peer_only" and not force_promote:
                if _has_basic_peer(unified, existing_finals_for_peer_check,
                                   entity_id, reign_index=reign_index):
                    bulk_skipped.append(uid)
                    continue
            # Mode «no_match_primary_disagrees» (D40): superset of D39.
            # Promote when EITHER no basic peer exists OR every basic
            # peer's match_pair returned `no_match` with explicit
            # primary-signal disagreement (catalog False ≡ different
            # KM/Hede sub-variant, ruler False ≡ different reign).
            # Keeps `low_confidence` AND fallback-only-disagreement
            # cases in pending for curator review.
            elif bulk_promote_mode == "no_match_primary_disagrees" and not force_promote:
                primary_disagreement = _all_basic_peers_no_match_primary(
                    unified, existing_finals_for_peer_check,
                    entity_id, reign_index=reign_index,
                )
                if primary_disagreement is False:
                    # Basic peer exists but matcher didn't say
                    # «definitively different by primary signal»
                    # (H or C category) — skip for curator review.
                    bulk_skipped.append(uid)
                    continue
                # primary_disagreement is True (D/E case — safe promote)
                # OR None (no basic peer — falls through to promote,
                # same path as D39 «no_basic_peer_only»).
            # Bake the promoted entry's `composed_of` to include the
            # self-id so subsequent runs recognise it as already-
            # absorbed (via the `already_absorbed` index built from
            # final.composed_of at the top of process_entity). Then
            # route through `_enrich_final_entry` so the output has
            # the SAME canonical field layout as V1-foundation entries
            # — guarantees idempotency on re-runs.
            if uid in _folded_self:
                restored = dict(_folded_self[uid])
                restored["composed_of"] = [uid]
                restored.setdefault("origin", "promoted")
                _stored = _folded_self[uid]
                restored = _own(restored)  # P2: the stored dict is a self-union entrance too
                enriched, _ = _enrich_final_entry(restored, [restored, unified], entity_id)
                if _rebuilds(_stored):
                    _normalise_final_entry(enriched, unified_by_id)
                _apply_catalog_km_hold(enriched, _stored)
                enriched_entries.append(enriched)
                continue
            promoted_stub = dict(unified)
            promoted_stub["composed_of"] = [uid]
            promoted_stub["origin"] = "promoted"
            # Apply curator-classification migration from any V1-bootstrap
            # foundation(s) that the merger consolidated into this unified
            # host (see `curator_migrations` build above). This ensures the
            # bulk-promoted entry inherits the V1 curator's fuss / phase /
            # kind / mintmaster / etc. instead of falling back to the
            # source seed's raw defaults («fuss: seed_unsorted»).
            migrated = curator_migrations.get(uid)
            if migrated:
                for field, value in migrated.items():
                    # Merge-form keys carry «__merge__<field>» prefix —
                    # union with existing list under the bare field name,
                    # deduped by URL (or full repr for non-URL entries).
                    if field.startswith("__merge__"):
                        bare = field[len("__merge__"):]
                        existing_list = promoted_stub.get(bare) or []
                        if not isinstance(existing_list, list):
                            existing_list = [existing_list]
                        seen_urls: set[str] = set()
                        for e in existing_list:
                            if isinstance(e, dict) and e.get("url"):
                                seen_urls.add(e["url"])
                        for v_entry in value:
                            url = v_entry.get("url") if isinstance(v_entry, dict) else None
                            if url and url in seen_urls:
                                continue
                            if url:
                                seen_urls.add(url)
                            existing_list.append(v_entry)
                        promoted_stub[bare] = existing_list
                        continue
                    if field.startswith("__"):
                        continue   # bookkeeping (e.g. «__classes__»), not a field
                    # Don't overwrite a non-trivial value the seed already
                    # carries — but DO overwrite when the seed has the
                    # default placeholder («seed_unsorted» for fuss, the
                    # source's raw phase name like «bruun» / «ucoin»).
                    seed_val = promoted_stub.get(field)
                    if field == "fuss" and seed_val == "seed_unsorted":
                        promoted_stub[field] = value
                    elif field == "phase" and (
                            seed_val is None or seed_val in _SEED_TAG_PHASES):
                        # Placeholder phases are the SEED-SOURCE TAGS, resolved
                        # from one canonical set (see _SEED_TAG_PHASES). This
                        # used to be a second, independently hand-maintained
                        # literal tuple and drifted out of sync with the first.
                        promoted_stub[field] = value
                    elif seed_val in (None, "", [], {}):
                        promoted_stub[field] = value
                    # else: seed already has a curator-set value; keep it.
            if promoted_stub.get("fuss") in (None, "", "seed_unsorted"):
                _carried = _split_parent_classification(uid, _prior_final_for_monotonic)
                if _carried:
                    (promoted_stub["fuss"], promoted_stub["phase"]), _from = _carried
                    carried_classifications.append(
                        {"class": uid, "fuss": promoted_stub["fuss"],
                         "phase": promoted_stub["phase"], "from": _from})
                    print(f"  [{entity_id}] carried {promoted_stub['fuss']}/"
                          f"{promoted_stub['phase']} onto split-off {uid} from {_from}")
            enriched, _ = _enrich_final_entry(
                promoted_stub, [promoted_stub], entity_id
            )
            enriched_entries.append(enriched)
            bulk_promoted.append(uid)
            if bulk_promote_mode == "all" and not force_promote and _has_basic_peer(
                    unified, existing_finals_for_peer_check, entity_id,
                    reign_index=reign_index):
                promoted_near_peers.append(uid)
        # Update pending lists. Skipped entries (mode "no_basic_peer_only"
        # with a matchable peer) stay in unmatched for curator review.
        unmatched = bulk_skipped
        if bulk_promote_mode == "all":
            multi_match = []  # mode «all» subsumes multi-match decisions

    # CURATOR ASSIGNMENTS — apply explicit fuss/phase/kind overrides
    # declared in `data/v2/classification_decisions/<entity>.yml::assignments`.
    # The docstring at top of file states: «Curator declares ... {coin_id:
    # {fuss, phase, kind}}; on next run, absorb adds the entry to final
    # with the declared classification.» Without this block the file's
    # assignments were merely PRESERVED on writeback but never APPLIED,
    # leaving curator-classified entries stuck at `fuss=seed_unsorted`
    # after they had been bulk-promoted. (Observed 2026-05-25 for the
    # Galster f1g-68/f1g-69 Frederik I Nobel u.år Ribe pair: assignments
    # to nobel_fod/I/kurant were declared and preserved, but the final
    # entries kept fuss=seed_unsorted/phase=galster.)
    #
    # Matching (D49 stage 1): `coin_id` is a SEED id (the stable key — a bare
    # Hede code and a §9a-folded specimen resolve too) or, for backward
    # compatibility, a class / final id. `_index_assignments` expands every key
    # to {itself} ∪ the class ids holding its seeds, and the expanded keys are
    # looked up against each enriched entry's `id` and `composed_of`. Override
    # touches only fuss / phase / kind; all other data on the entry stays
    # intact. Two assignments reaching one entry with different values are a
    # conflict — reported, nothing applied to that entry, and `main` refuses
    # to write under --apply.
    raw_assignments = _decisions_pre.get("assignments") or []
    applied_assignments: list[str] = []
    unapplied_assignments: list[str] = []
    inert_excluded_assignments: list[str] = []
    reached_coin_ids: set[str] = set()
    if _assignment_by_key:
        conflict_keys = {c["key"] for c in assign_conflicts}
        for entry in enriched_entries:
            keys = [entry.get("id")] + list(entry.get("composed_of") or [])
            hits = [a for k in keys if k for a in _assignment_by_key.get(k, ())]
            if not hits:
                continue
            if any(k in conflict_keys for k in keys if k):
                continue
            assignment = hits[0]
            applied_assignments.append(assignment["coin_id"])
            reached_coin_ids |= {a["coin_id"] for a in hits}
            for field in ("fuss", "phase", "kind"):
                if assignment.get(field):
                    entry[field] = assignment[field]
            # Curator nominal for the class (`assignments[].nominal`,
            # 2026-10-26): the reader-facing nominal, set here rather than in
            # a seed, which keeps what its source printed. Any hit of the
            # class may carry it; two different ones are left unapplied.
            _noms = {a["nominal"] for a in hits if a.get("nominal")}
            if len(_noms) == 1:
                entry["nominal"] = _noms.pop()
            elif _noms:
                print(f"  ⚠ ASSIGN-NOMINAL-CONFLICT {entry.get('id')}: {sorted(_noms)}")
        # Diagnostic: assignments none of whose resolved keys matched anything.
        # A decision on an EXCLUDED coin (exclusions/<entity>.yml) is inert by
        # definition — counted apart, so ASSIGN-MISS names only real misses.
        for a in raw_assignments:
            if isinstance(a, dict) and a.get("coin_id") and not a.get("superseded_by") \
                    and a["coin_id"] not in reached_coin_ids:
                _reps = set(_thinned_rep_index().get(str(a["coin_id"])) or ())
                if a["coin_id"] in (excluded_ids or ()) or (_reps & set(excluded_ids or ())):
                    # the coin, or the representative its specimen is folded
                    # into, is excluded: nothing to classify
                    inert_excluded_assignments.append(a["coin_id"])
                else:
                    unapplied_assignments.append(a["coin_id"])

    # FRACTION INFERENCE — when a final entry has fuss != seed_unsorted +
    # a parseable nominal but NO fraction, derive it from the fuss+nominal
    # rules in `lib.fraction_infer`. Without `fraction` set, the build's
    # `_compute_coin` (scripts/lib/compute.py:558) can't look up
    # `fuss.fractions[fraction]` and the Soll-Feingewicht + Δ columns
    # render blank — hiding analysis that could be done from data the
    # entry already carries (weight + fineness). User direction
    # 2026-05-27: «ці дані мають прораховуватись як тільки коін отримує
    # своє місце в стопі».
    #
    # Two paths:
    #   (a) FILL — fraction is currently None → inferred value emitted.
    #   (b) CORRECT — fraction was set by a PRIOR (buggy) inference run
    #       AND the fresh inference returns a different value. The
    #       common bug-pattern: «½ Skilling» under 9_25_thaler used to
    #       infer `1/2` (leading_frac applied as-if head was the base
    #       unit) when the correct answer is `1/192` (½ × 1/96 sub-unit
    #       fraction). The fix at the lib level (sub-unit-aware path 1)
    #       only kicks in for new None values; we ALSO replace existing
    #       values that match the buggy shape so the data converges on
    #       the fresh logic without manual cleanup.
    #
    # Curator overrides via `_curation_holds: [fraction, ...]` always
    # win — neither path touches `fraction` when it's in holds. This is
    # the lever the curator uses to pin a value across regens (e.g.
    # «½ Krone» of a Kipper-period coin that doesn't follow the textbook
    # ratio).
    fuss_fractions_cache = _get_fuss_fractions_cache()
    inferred_fractions_count = 0
    corrected_fractions_count = 0
    for entry in enriched_entries:
        holds = set(entry.get("_curation_holds") or [])
        if "fraction" in holds:
            continue  # curator-pinned, never touch
        existing = entry.get("fraction")
        cand = infer_fraction(entry, fuss_fractions_cache)
        # A stored fraction the coin's CURRENT fuss does not define is stale:
        # it was inferred under a former fuss (a Flensborg Skilling 1566 kept
        # the 9-Thaler-Fuß «1/96» after moving to the Lybsk Møntfod —
        # curator 2026-11-04). Replace it with the fresh inference, or drop
        # it when none applies; the build's cross-reference check rejects it.
        fuss_fracs = fuss_fractions_cache.get(entry.get("fuss"))
        if (existing and fuss_fracs
                and str(existing) not in {str(x) for x in fuss_fracs}):
            if cand:
                entry["fraction"] = cand
            else:
                entry.pop("fraction", None)
            corrected_fractions_count += 1
            continue
        if not cand:
            continue
        if not existing:
            entry["fraction"] = cand
            inferred_fractions_count += 1
            continue
        # existing is set; consider replacement only when the prior value
        # matches the LEGACY buggy-path output AND fresh inference gives
        # a different (correct) value. The legacy path returned the bare
        # leading_frac of the nominal regardless of whether the head was
        # a sub-unit; that's exactly the shape to overwrite.
        if str(existing) == str(cand):
            continue
        # Reproduce the legacy path-1 output: if nominal has a leading
        # unicode/text fraction AND that fraction is the current value,
        # this entry was likely set by the buggy code. Overwrite.
        nom = entry.get("nominal") or ""
        from lib.fraction_infer import _parse_nominal_head as _pnh
        leading_frac, _count, _rest = _pnh(nom)
        if leading_frac and str(existing) == leading_frac:
            entry["fraction"] = cand
            corrected_fractions_count += 1
    if inferred_fractions_count:
        print(f"  [{entity_id}] fraction-inference: "
              f"set on {inferred_fractions_count} entries from nominal+fuss")
    if corrected_fractions_count:
        print(f"  [{entity_id}] fraction-inference: "
              f"corrected {corrected_fractions_count} entries "
              f"(prior buggy leading-frac path output)")

    # STALE-FINAL DROP (2026-06-10). Absorb is otherwise additive/sticky: a
    # final entry persists across runs even when the seed_unified entry that
    # backed it disappears (its seed source was deleted or filtered out). The
    # "stale composed_of refs purged" step above only trims dead REFS inside a
    # surviving final — it never drops a WHOLE final whose every backing member
    # has vanished. That left 622 stale exonumia finals behind during the
    # 2026-06-09 KMM-exonumia suppress; they had to be removed by hand. This
    # closes the loop: parallel to the out-of-scope and stale-foundation purges
    # above, drop a final iff ALL of:
    #   (a) it is a PIPELINE-PROMOTED entry (id form `unified-*`). A
    #       V1-bootstrap foundation (real id, e.g. `dk-tid-…`) is the coin's
    #       OWN data and is never seed-derived — it is NEVER dropped here, even
    #       if its seed enrichment vanished (the curation guard (c) is a second
    #       line of defence, but the id-form gate is the primary one);
    #   (b) it has NO live backing — neither its own id nor any composed_of
    #       member resolves to a CURRENT seed_unified head. Assessed HERE, after
    #       enrichment has refreshed composed_of via `new_links`, so a unified
    #       that was merely RE-KEYED (not deleted) is re-linked and still counts
    #       as backed → no false drop;
    #   (c) it carries NO curation — fuss is seed_unsorted/None, no `note`, no
    #       `_curation_holds`, no `promoted_to`, and no curator-assigned phase
    #       (a bare seed-source phase tag like `kmk`/`bruun` is not curation).
    # A CURATED entry whose backing vanished is KEPT (surfaced, not silently
    # dropped) — same spirit as §4 / the D-series "curated/verified wins": never
    # lose curator work to an automated pass. The dropped ids are excluded from
    # the monotonic guard below so it cannot re-promote them.
    _live_unified_ids = set(unified_by_id)
    _live_seed_ids = {
        s for u in unified_entries for s in (u.get("composed_of") or [])
    }
    _live_ids = _live_unified_ids | _live_seed_ids

    stale_dropped_ids: set[str] = set()
    scope_dropped_final_ids: set[str] = set()
    _kept_after_stale: list[dict] = []
    shell_dropped: set[str] = set()
    shell_kept_curated: list[str] = []
    shell_settled: list[str] = []
    _by_member = _entries_by_member(enriched_entries)
    shell_by_decision: list[str] = []
    _entity_final_ids = {str(x.get("id")) for x in enriched_entries}
    for e in enriched_entries:
        if _is_vanished_stale_final(e, _live_unified_ids, _live_ids):
            stale_dropped_ids.add(str(e.get("id")))
            continue
        if _is_scope_dropped_final(e, _live_unified_ids, _live_ids):
            stale_dropped_ids.add(str(e.get("id")))
            scope_dropped_final_ids.add(str(e.get("id")))
            continue
        _eid = str(e.get("id"))
        # A V1 foundation the curator let go as an empty duplicate (2026-10-23).
        if _is_released_empty_duplicate(e, _live_ids, _entity_final_ids):
            shell_dropped.add(_eid)
            shell_by_decision.append(_eid)
            continue
        # A shell the curator folded by decision (`kind: shell` removal on its
        # head seed): its specimen lives in another class, the review is done.
        # Only a SHELL: an id that is no live class of this entity. The record's
        # own live class (same head seed) must never match (2026-10-22: the
        # ikmk-18296479 removal dropped its real Braunschweig final).
        if (_is_promoted(e) and _eid not in _live_unified_ids
                and _seed_of(_eid) in _shell_removals()):
            shell_dropped.add(_eid)
            shell_by_decision.append(_eid)
            continue
        _cls = _superseding_class(e, _live_members)
        if _cls:
            if _shell_is_curated(e, _cls):
                if _settle_curated_shell(e, _by_member.get(_cls)):
                    shell_settled.append(_eid)
                    shell_dropped.add(_eid)
                    continue
                shell_kept_curated.append(_eid)
            else:
                shell_dropped.add(_eid)
                continue
        _kept_after_stale.append(e)
    enriched_entries = _kept_after_stale
    if stale_dropped_ids:
        print(f"  [{entity_id}] stale finals dropped: "
              f"{len(stale_dropped_ids)} entries (backing seed_unified gone, "
              f"no curation): {sorted(stale_dropped_ids)[:8]}")
    if scope_dropped_final_ids:
        print(f"  [{entity_id}] of which every source a scope-dropped KMM record: "
              f"{len(scope_dropped_final_ids)}: {sorted(scope_dropped_final_ids)[:8]}")

    # MONOTONIC-ABSORB GUARD (TODO §CH). A coin already on the page must
    # not silently vanish from final just because a new source (IKMK, …)
    # was merged in and shifted the stale-foundation-purge / bulk-promote
    # decisions. Re-promote any prior-final coin that is NOT represented in
    # the new final, EXCEPT the legitimately-dropped kinds:
    #   • out-of-scope (nominal / catalog) — correctly purged;
    #   • article-page narrative foundation (Shape C) — not a real coin;
    #   • genuinely consolidated — its id / source-ids appear in some new
    #     entry's id or composed_of (the merger merged it into a peer).
    # The re-add is VERBATIM (the prior standalone entry) — it never fuses
    # two coins; genuine cross-source merges stay the merger's job and are
    # surfaced for curator image-review, never auto-decided here.
    new_repr_ids: set[str] = set()
    for e in enriched_entries:
        if e.get("id"):
            new_repr_ids.add(e["id"])
        for m in e.get("composed_of") or []:
            new_repr_ids.add(m)
            # Resolve a unified composed_of member → its underlying seeds, so
            # a prior STANDALONE final (id form `unified-<seed>`) that a
            # curator merge_decision has since consolidated into this entry
            # (its seed now sits in the host unified's composed_of) is
            # recognised as consolidated and NOT spuriously re-promoted by
            # the monotonic guard. Add both the bare seed id and its
            # `unified-`-prefixed standalone-promote form.
            um = unified_by_id.get(m)
            if um:
                for s in um.get("composed_of") or []:
                    new_repr_ids.add(s)
                    if s in head_to_class:
                        new_repr_ids.add(head_to_class[s])
    monotonic_restored: list[str] = []
    monotonic_verbatim: list[str] = []
    for fc in _prior_final_for_monotonic:
        fid = fc.get("id")
        if not fid or fid in new_repr_ids:
            continue
        # Vanished-backing stale final — do NOT resurrect. Checked directly on
        # the prior-final entry (not via `stale_dropped_ids`) because such an
        # entry may have been removed by an EARLIER purge (stale-foundation /
        # self-fold) before the explicit stale-final filter above could see it;
        # without this the monotonic guard re-promotes it verbatim and the
        # whole point is defeated. Only fires for entries ABSENT from the new
        # final (guarded by the `fid in new_repr_ids` check above), so a merely
        # re-keyed unified — which would be present, re-linked via new_links —
        # never reaches here. Same id-form + no-backing + no-curation gate as
        # the explicit filter; both feed `stale_dropped_ids` for the stat.
        if _is_vanished_stale_final(fc, _live_unified_ids, _live_ids):
            stale_dropped_ids.add(str(fid))
            continue
        if _is_scope_dropped_final(fc, _live_unified_ids, _live_ids):
            stale_dropped_ids.add(str(fid))
            scope_dropped_final_ids.add(str(fid))
            continue
        if ((_is_promoted(fc) and str(fid) not in _live_unified_ids
                and _seed_of(str(fid)) in _shell_removals())
                or _is_released_empty_duplicate(fc, _live_ids, _entity_final_ids)):
            shell_dropped.add(str(fid))
            if fid not in shell_by_decision:
                shell_by_decision.append(str(fid))
            continue
        _cls = _superseding_class(fc, _live_members)
        if _cls:
            if _shell_is_curated(fc, _cls):
                if _settle_curated_shell(fc, _entries_by_member(enriched_entries).get(_cls)):
                    shell_settled.append(str(fid))
                    shell_dropped.add(str(fid))
                    continue
                if fid not in shell_kept_curated:
                    shell_kept_curated.append(fid)
            else:
                shell_dropped.add(str(fid))
                continue  # superseded shell — its seed lives on in a live class
        if (_is_out_of_scope_nominal(fc.get("nominal"))
                or _is_out_of_scope_catalog(fc.get("catalog"))
                or _is_out_of_scope_year(fc.get("year_first"))):
            continue  # OOS — correctly dropped
        src_ids = {fid} | set(fc.get("composed_of") or [])
        if src_ids & new_repr_ids:
            continue  # consolidated into a peer — its data is in final
        composed_real = [c for c in (fc.get("composed_of") or []) if c != fid]
        if not composed_real:
            srcs = fc.get("sources") or []
            if any(isinstance(s, dict)
                   and ("/ernst/" in str(s.get("url") or "")
                        or "/artikler/" in str(s.get("url") or ""))
                   for s in srcs):
                continue  # article-page narrative foundation (Shape C)
        if _rebuilds(fc):
            # P5: a verbatim re-add is a self-union entrance. Re-add the
            # skeleton enriched from its live classes; with no live class the
            # stored entry comes back as it was, but reported, never silently.
            _live = [unified_by_id[m] for m in (fc.get("composed_of") or [])
                     if m in unified_by_id]
            if _live:
                fc, _ = _enrich_final_entry(_skeleton(fc), [_skeleton(fc), *_live], entity_id)
                _normalise_final_entry(fc, unified_by_id)
            else:
                monotonic_verbatim.append(str(fid))
        enriched_entries.append(fc)
        new_repr_ids.add(fid)
        monotonic_restored.append(fid)
    if shell_dropped:
        print(f"  [{entity_id}] superseded shells dropped: {len(shell_dropped)} "
              f"(their seed lives on in another class)")
    if shell_by_decision:
        print(f"  [{entity_id}] superseded shells folded by curator decision "
              f"(_recorded_removals kind: shell): {len(shell_by_decision)}: "
              f"{sorted(shell_by_decision)[:8]}")
    if shell_settled:
        print(f"  [{entity_id}] superseded curated shells settled: "
              f"{len(shell_settled)} (curation handed to the successor class): "
              f"{sorted(shell_settled)[:8]}")
    _split_here = sorted(_SPLIT_SUB_LETTER_SHELLS & {str(e.get("id")) for e in enriched_entries})
    if _split_here:
        print(f"  [{entity_id}] ⚠ {len(_split_here)} classified shell(s) whose Hede "
              f"sub-letters split across several classes — curator: {_split_here}")
    if shell_kept_curated:
        print(f"  [{entity_id}] ⚠ {len(shell_kept_curated)} superseded shell(s) "
              f"KEPT because they carry curation — review: "
              f"{shell_kept_curated[:8]}")
    if monotonic_restored:
        print(f"  [{entity_id}] monotonic guard: re-promoted "
              f"{len(monotonic_restored)} prior-final coin(s) a re-merge "
              f"would have de-promoted (verbatim, no merge): "
              f"{monotonic_restored[:8]}")
    if monotonic_verbatim:
        print(f"  [{entity_id}] monotonic guard: {len(monotonic_verbatim)} of "
              f"those have NO live class and came back as stored "
              f"(--no-self-union cannot rebuild them): {monotonic_verbatim[:8]}")

    # Cross-entity relocation filter (FINAL, post-monotonic-guard): drop any
    # source-side final whose seed was pulled to a DIFFERENT entity via
    # _cross_entity.yml. This is the guaranteed-effective drop point — the
    # stale-foundation purge alone doesn't stick because the monotonic guard
    # re-promotes vanished prior-finals verbatim. Removes both the same-id dup
    # (audit_v2 I3-visible) AND the folded orphan under a now-unique id
    # (I3-invisible — otherwise a silent phantom row on the source page). The
    # coin lives in the target entity; its curation moved with it. (2026-07-01,
    # KM 761 «2 Rigsdaler» f7h6a/f7h6c danish_realm -> royal_holstein.)
    _reloc_before = len(enriched_entries)
    _member_targets = _cross_entity_member_targets()
    _kept_for_carry: list[str] = []
    _reloc_kept: list[dict] = []
    for fc in enriched_entries:
        if not _final_is_relocated(fc, relocated_out):
            _reloc_kept.append(fc)
        elif not _relocation_drop_is_safe(
                fc, _relocation_targets(fc, entity_id, relocated_out,
                                        _member_targets)):
            # The target has not received the coin yet and is not in this
            # run: dropping now would lose this final's curation for good.
            _reloc_kept.append(fc)
            _kept_for_carry.append(str(fc.get("id")))
    enriched_entries = _reloc_kept
    if _kept_for_carry:
        print(f"  ⚠ [{entity_id}] cross-entity relocation: KEPT "
              f"{len(_kept_for_carry)} source-side final(s) until the target "
              f"entity is absorbed (its curation is carried from here): "
              f"{', '.join(_kept_for_carry[:5])} — run absorb for the target "
              f"or without --entity")
    if len(enriched_entries) != _reloc_before:
        print(f"  [{entity_id}] cross-entity relocation: dropped "
              f"{_reloc_before - len(enriched_entries)} stale source-side "
              f"final(s) (coin moved to its target entity)")

    # Routing-driven relocation — same shape, no decision file to consult.
    # `issuing_entity` is derived from the mint, so a mint that becomes readable
    # moves the seed and its seed_unified to another entity while the old final
    # stays behind, leaving the coin in two entity files (audit_v2 I3).
    _routed_before = len(enriched_entries)
    _routed_kept: list[dict] = []
    for fc in enriched_entries:
        if not _final_is_routed_away(fc, entity_id):
            _routed_kept.append(fc)
        elif not _relocation_drop_is_safe(
                fc, _relocation_targets(fc, entity_id, relocated_out,
                                        _member_targets)):
            _routed_kept.append(fc)
            _kept_for_carry.append(str(fc.get("id")))
            print(f"  ⚠ [{entity_id}] routing relocation: KEPT "
                  f"{fc.get('id')} until its new entity is absorbed "
                  f"(its curation is carried from here)")
    enriched_entries = _routed_kept
    if len(enriched_entries) != _routed_before:
        print(f"  [{entity_id}] routing relocation: dropped "
              f"{_routed_before - len(enriched_entries)} final(s) whose "
              f"members now live in another entity")

    # Curator per-coin exclusions — AUTHORITATIVE drop. A single filter over the
    # fully-assembled final list, so it catches a coin no matter which path put
    # it there (foundation, bulk-promote, monotonic-guard re-promotion). The
    # coin's seed / seed_unified are untouched (provenance); it just never
    # renders. Warn on orphaned exclusion ids (matched nothing — typo / already
    # gone) so the list stays honest.
    exclusion_dropped = 0
    if excluded_ids:
        _kept_after_excl: list[dict] = []
        for fc in enriched_entries:
            hit = _coin_exclusion_hit(fc, excluded_ids, member_ids) if isinstance(fc, dict) else set()
            if hit:
                excluded_matched |= hit
                exclusion_dropped += 1
                continue
            # A member-scope record left this class: drop its stale composed_of
            # reference (the class no longer contains it).
            if member_ids and isinstance(fc, dict) and fc.get("composed_of"):
                _co = [m for m in fc["composed_of"]
                       if _seed_of(str(m)) not in member_ids]
                if not _co:
                    _co = [m for m in fc["composed_of"]
                           if _seed_of(str(m)) == _seed_of(str(fc.get("id") or ""))]
                if len(_co) != len(fc["composed_of"]):
                    fc["composed_of"] = _co
            # …and its citation: the record was removed, so the class must not keep
            # citing it (absorb unions the foundation's stored sources, so without
            # this the KMM object URL would survive the record's removal).
            if member_ids and isinstance(fc, dict) and fc.get("sources"):
                _kmm_gone = {m.removeprefix("kmk-") for m in member_ids if m.startswith("kmk-")}
                _src = [x for x in fc["sources"]
                        if not (isinstance(x, dict)
                                and "/KMM/object/" in str(x.get("url") or "")
                                and str(x.get("url")).rstrip("/").rsplit("/", 1)[-1] in _kmm_gone)]
                if len(_src) != len(fc["sources"]):
                    fc["sources"] = _src
            _kept_after_excl.append(fc)
        enriched_entries = _kept_after_excl
        if exclusion_dropped:
            print(f"  [{entity_id}] curator exclusions: dropped {exclusion_dropped} "
                  f"coin(s) from final ({len(excluded_matched)} id(s) matched)")
        # A member-scope id whose singleton class exists did its job: the record
        # sits alone in seed_unified and never reached final.
        excluded_matched |= {m for m in member_ids if head_to_class.get(m) in unified_by_id}
        orphan_exclusions = sorted(excluded_ids - excluded_matched)
        # An exclusion whose seed no longer exists anywhere did its job and the
        # builder now filters the record: spent, not orphaned (no ⚠).
        _spent = [x for x in orphan_exclusions if x not in _all_seed_ids()
                  and x not in _thinned_rep_index()]
        orphan_exclusions = [x for x in orphan_exclusions if x not in _spent]
        if _spent:
            print(f"  [{entity_id}] {len(_spent)} exclusion id(s) spent — seed gone "
                  f"from every seed file (builder filters it now): {_spent[:6]}")
        if orphan_exclusions:
            print(f"  ⚠ [{entity_id}] {len(orphan_exclusions)} exclusion id(s) matched "
                  f"nothing (orphan — check exclusions/{entity_id}.yml): "
                  f"{orphan_exclusions[:6]}")

    _apply_coin_notes(entity_id, enriched_entries, unified_by_id)

    return {
        "entity_id": entity_id,
        "unified_total": len(unified_entries),
        "final_total_before": len(final_entries),
        "final_total_after": len(enriched_entries),
        "already_absorbed": already_in,
        "newly_absorbed": sum(len(v) for v in new_links.values()),
        "genuinely_new": len(unmatched),
        "bulk_promoted": len(bulk_promoted),
        "stale_purged": purged_count,
        "exclusion_dropped": exclusion_dropped,
        "out_of_scope_dropped": out_of_scope_final_dropped,
        "stale_finals_dropped": len(stale_dropped_ids),
        "unmatched_unified_ids": unmatched,
        "multi_match_warnings": multi_match,
        "promoted_near_peers": promoted_near_peers,
        "carried_classifications": carried_classifications,
        "enrichment_conflicts": enrichment_conflicts,
        "enriched_final_entries": enriched_entries,
        "applied_assignments": applied_assignments,
        "unapplied_assignments": unapplied_assignments,
        "inert_excluded_assignments": inert_excluded_assignments,
        "assign_conflicts": assign_conflicts,
    }


# ---------------------------------------------------------------------------
# Output writers
# ---------------------------------------------------------------------------


def _emit_final_yaml(entity_id: str, coins: list[dict],
                     prior_doc: dict | None) -> str:
    """Render `data/v2/final/<entity>.yml`. Preserve prior doc-level
    metadata (id, source_locations, migrated_from_v1, …) while replacing
    the coins[] list with the re-derived enriched entries."""
    payload = {
        "id": entity_id,
        "source_locations": (prior_doc or {}).get("source_locations") or [],
        "migrated_from_v1": (prior_doc or {}).get("migrated_from_v1") or "",
        "coins": coins,
    }
    # Unchanged content → the file as it is: the ruamel dump was ~40 s of a
    # Denmark-page absorb that changed nothing (2026-10-24). Only an exact
    # match of the data loaded from the file on disk skips it.
    _path = V2_FINAL / f"{entity_id}.yml"
    if _path.exists():
        try:
            _text = _path.read_text(encoding="utf-8")
            _old = _load_yaml(_path)
            if all(_old.get(k) == payload[k] for k in payload):
                return _text
        except Exception:
            pass
    # Canonical ruamel width=200/offset=2 (unified 2026-07, see lib/yaml_io).
    return dump_v2_canonical(payload)


def _emit_classification_decisions(entity_id: str, unmatched_ids: list[str],
                                    multi_match: list[dict],
                                    near_peers: list[str] | None = None,
                                    carried: list[dict] | None = None) -> str:
    today = date.today().isoformat()
    header = (
        f"# Classification decisions for entity `{entity_id}` (Phase 4).\n"
        f"# Curator-authoritative file (committed). Two sections:\n"
        f"#\n"
        f"# 1. `assignments:` — explicit fuss/phase/kind for a coin, applied on\n"
        f"#    every absorb run to the final holding it (and promoting a pending\n"
        f"#    class the bulk-promote gate would otherwise park).\n"
        f"#    `coin_id` is a SEED id of the coin (D49 stage 1): stable across\n"
        f"#    re-merges, unlike a `unified-<head>` class id, which renames when\n"
        f"#    a higher-authority member joins. A bare Hede code and a specimen\n"
        f"#    folded by §9a thinning resolve too. Class / final ids still work.\n"
        f"#    Example:\n"
        f"#      assignments:\n"
        f"#        - coin_id: dk-numismaster-12345\n"
        f"#          fuss: 9_25_thaler\n"
        f"#          phase: A\n"
        f"#          kind: kurant\n"
        f"#          reason: 'specimen Δ ambiguous; per Hede assignment'\n"
        f"#\n"
        f"# 2. `pending:` — auto-populated diagnostic list of unified\n"
        f"#    entries with no match in current final. Curator either:\n"
        f"#    moves an entry to `assignments:` with classification,\n"
        f"#    OR fixes the matcher rules so the coin gets absorbed,\n"
        f"#    OR confirms it's a genuinely new coin needing addition\n"
        f"#    (will be auto-routed by §8a once that's built).\n"
        f"#\n"
        f"# This file is REGENERATED on every absorb run for the\n"
        f"# `pending:` section; existing `assignments:` entries are\n"
        f"# preserved.\n\n"
    )
    # Try to preserve existing assignments + the bulk_promote_pending flag.
    # Critical: PRESERVE the original value verbatim — D37 carries
    # `bulk_promote_pending: true` (mode "all"), D39 carries
    # `bulk_promote_pending: no_basic_peer_only` (mode "no_basic_peer_only").
    # Collapsing to `bool(...)` silently downgrades D39 → D37 on the
    # next run because `True` round-trips as YAML `true`, which the
    # `_bulk_promote_mode` reader maps to mode "all" (bug observed
    # 2026-05-19, see V2_DECISIONS D39 note).
    existing = _load_yaml(V2_CLASSIFICATION_DECISIONS / f"{entity_id}.yml")
    existing_assignments = existing.get("assignments") or []
    bulk_value = existing.get("bulk_promote_pending")
    payload: dict = {
        "entity_id": entity_id,
        "generated_at": today,
    }
    if bulk_value:
        payload["bulk_promote_pending"] = bulk_value
    payload["assignments"] = existing_assignments
    payload["pending"] = [{"unified_id": uid, "status": "no_match_in_final"}
                          for uid in unmatched_ids]
    payload["multi_match_warnings"] = multi_match
    # Classes promoted to seed_unsorted although a final with the same metal +
    # nominal existed — the likely double rows. Computed only at the moment of
    # promotion (next run the class is already absorbed), so the list is
    # ACCUMULATED across runs; the curator prunes it as merges are decided
    # through merge_decisions (v2-merge-coins).
    _np = sorted(set(existing.get("promoted_near_peers") or []) | set(near_peers or []))
    if _np:
        payload["promoted_near_peers"] = _np
    # Split-off classes that kept their parents' fuss/phase
    # (`_split_parent_classification`) — for the curator to confirm or move.
    # Accumulated like `promoted_near_peers`: the carry happens once, at the
    # promotion; the curator prunes the list as each case is settled.
    _cc = {c["class"]: c for c in (existing.get("carried_classifications") or [])}
    for c in carried or []:
        _cc[c["class"]] = c
    if _cc:
        payload["carried_classifications"] = [_cc[k] for k in sorted(_cc)]
    # Content-stable timestamp: reuse the prior `generated_at` when the payload
    # (pending / multi_match_warnings / assignments) is unchanged, so a no-op
    # absorb re-run leaves this committed file byte-identical instead of a
    # daily one-line churn (`generated_at` is informational — nothing branches
    # on it). See lib/gen_stamp.py.
    payload["generated_at"] = resolve_generated_at(payload, existing)
    # Canonical ruamel width=200/offset=2 (unified 2026-07, see lib/yaml_io).
    return header + dump_v2_canonical(payload)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


_KMM_OBJECT_RE = re.compile(r"/KMM/object/(\d+)")


_IKMK_OBJECT_RE = re.compile(r"ikmk\.smb\.museum/object\?(?:[^#]*&)?id=(\d+)")


def _specimen_seed_of(src: dict) -> str | None:
    """Seed id of the museum specimen a citation points at: KMM object N →
    «kmk-N», IKMK object N → «ikmk-N»; None for any other citation."""
    url = str(src.get("url") or "")
    m = _KMM_OBJECT_RE.search(url)
    if m:
        return f"kmk-{m.group(1)}"
    m = _IKMK_OBJECT_RE.search(url)
    return f"ikmk-{m.group(1)}" if m else None


def _prune_foreign_kmm_citations(entities: list[str]) -> int:
    """Drop from each final the KMM citations of specimens that belong to
    ANOTHER final (curator 2026-10-19).

    Absorb unions a final's `sources` with its cluster's and never removes
    one (§9a), so when a KMM specimen leaves a class — a split, a re-merge,
    a thinning representative that changed — its citation stays on the old
    final for good. Measured 2026-10-19: 10 316 KMM citations on 365 finals
    whose specimen sat in another final (`unified-kmk-402840`, a Hede 124
    2 Skilling, carried 3 362 of them, 858 of Hede 122 / 126).

    A KMM citation (`…/KMM/object/N`) is foreign to final F when the seed
    that now stands for object N — `kmk-N` itself, or the seed whose
    `_thinned_from` lists it — is a member of a final other than F; there it
    is cited, so nothing is lost — and when that final does not carry the
    citation yet, it is moved there. A specimen in no final keeps its
    citations where they are. Runs after every entity is written, so membership is the
    one this run produced; only the processed entities' files are rewritten.
    """
    try:
        from lib.v2_index import V2Index
    except Exception:  # pragma: no cover
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from lib.v2_index import V2Index
    _unified_docs = {str(p): d for p, d in _all_unified_docs()}
    _unified_by_id = {u.get("id"): u for d in _unified_docs.values()
                      for u in ((d or {}).get("coins") or []) if isinstance(u, dict)}
    idx = V2Index.load(loader=lambda p: (
        _seed_doc(p) if p.parent.parent == V2_SEED
        else _unified_docs.get(str(p)) or _load_yaml(p)))
    holder: dict[str, str] = {}
    # IKMK Berlin specimens too (curator 2026-11-07): an IKMK seed that left a
    # class through an old over-merge (a Klagenfurt taler beside a Hamburg
    # thaler on nominal + year) left its citation on the old final the same way.
    for sf in [*(V2_SEED / "kmk").glob("*.yml"), *(V2_SEED / "ikmk").glob("*.yml")]:
        for c in (_seed_doc(sf).get("coins") or []):
            cid = c.get("id")
            if not cid:
                continue
            holder[cid] = cid
            for t in c.get("_thinned_from") or []:
                holder.setdefault(t, cid)
    owner: dict[str, str] = {}   # kmk object seed id → final id holding it
    for obj, h in holder.items():
        try:
            pl = idx.seed(h)
        except KeyError:
            continue
        if pl.final:
            owner[obj] = pl.final
    docs: dict[str, dict] = {}
    where: dict[str, dict] = {}   # final id → its coin dict (processed files)
    for ent in entities:
        path = V2_FINAL / f"{ent}.yml"
        if path.exists():
            docs[ent] = _load_yaml(path)
            for c in docs[ent].get("coins") or []:
                if isinstance(c, dict) and c.get("id"):
                    where[c["id"]] = c
    changed: set[str] = set()
    moved = dropped = 0
    ent_of = {c["id"]: e for e, d in docs.items()
              for c in (d.get("coins") or []) if isinstance(c, dict) and c.get("id")}
    for ent, doc in docs.items():
        for c in doc.get("coins") or []:
            if not isinstance(c, dict) or not c.get("sources"):
                continue
            fid = c.get("id")
            # A final that exists ONLY through foreign specimen citations (a
            # pre-V2 record awaiting review, e.g. hs-ikmk-18286306) keeps them:
            # stripping its last source would leave a sourceless coin on the
            # page (2026-11-07). Its fate is a curator decision, not this rule.
            _owners = [owner.get(_specimen_seed_of(s)) if isinstance(s, dict) else None
                       for s in c["sources"]]
            if all(o is not None and o != fid and o in where for o in _owners):
                continue
            # A citation the final's own classes carry stays (a seed lists a
            # specimen it absorbed by §9a thinning; audit_lost_citations holds
            # every member citation to the final).
            _member_urls = {str(ms.get("url")) for m in (c.get("composed_of") or [])
                            for ms in ((_unified_by_id.get(m) or {}).get("sources") or [])
                            if isinstance(ms, dict) and ms.get("url")}
            keep = []
            for src in c["sources"]:
                own = owner.get(_specimen_seed_of(src)) if isinstance(src, dict) else None
                if own is not None and str(src.get("url")) in _member_urls:
                    own = None
                if own is None or own == fid:
                    keep.append(src)
                    continue
                target = where.get(own)
                if target is None:
                    # owner's file not processed in this (scoped) run — leave it
                    keep.append(src)
                    continue
                # The specimen's own coin keeps the citation: move it there if
                # that coin does not carry it yet (a specimen thinned before
                # thinning carried citations left it only on the old final —
                # KMM 402840).
                if not any(isinstance(t, dict) and t.get("url") == src.get("url")
                           for t in target.get("sources") or []):
                    target.setdefault("sources", []).append(src)
                    changed.add(ent_of[own])
                    moved += 1
                dropped += 1
            if len(keep) != len(c["sources"]):
                c["sources"] = keep
                changed.add(ent)
    for ent in sorted(changed):
        (V2_FINAL / f"{ent}.yml").write_text(
            _emit_final_yaml(ent, docs[ent].get("coins") or [], docs[ent]),
            encoding="utf-8")
    if dropped:
        print(f"  KMM / IKMK citations of specimens that belong to another final: "
              f"{dropped} removed from the old final, {moved} of them moved to "
              f"the specimen's final (which lacked them)")
    total = dropped
    return total


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", default=True,
                        help="Report only — do NOT write outputs (default)")
    parser.add_argument("--apply", action="store_true",
                        help="Write data/v2/final/ + data/v2/classification_decisions/")
    parser.add_argument("--entity", help="Process only this entity")
    parser.add_argument("--verbose", "-v", action="store_true")
    parser.add_argument("--no-thin", action="store_true",
                        help="Skip the §9a final-layer weight thinning "
                             "(debugging only; the written final is then "
                             "not a thinning fixed point)")
    parser.add_argument("--no-revalidate", action="store_true",
                        help="Skip composed_of re-validation (identity-"
                             "mismatch eviction) for this run")
    parser.add_argument("--no-self-union", action="store_true",
                        help="Build every final from its members and its own "
                             "skeleton (identity, classification, holds, "
                             "curator prose) — never from its stored copy. "
                             "docs/plans/rebuild_final_from_members.md stage A")
    parser.add_argument("--rebuild-fuss",
                        help="Comma list of Fuß whose finals are rebuilt from "
                             "their members while every other final keeps the "
                             "self-union (default: ABSORB_REBUILD_FUSS, else "
                             "data/v2/_rebuild_scope.yml). --no-self-union "
                             "rebuilds all and overrides this.")
    args = parser.parse_args()
    if args.apply:
        args.dry_run = False
    if args.no_thin:
        global THIN_ENABLED
        THIN_ENABLED = False
    if args.no_revalidate:
        global REVALIDATE_ENABLED
        REVALIDATE_ENABLED = False
    if args.no_self_union or os.environ.get("ABSORB_NO_SELF_UNION") == "1":
        # the env form lets `scripts/run_v2_pipeline.sh` and the prune-rerun
        # child run the switch without a flag
        global SELF_UNION_ENABLED
        SELF_UNION_ENABLED = False
    global REBUILD_FUSS
    _scope = args.rebuild_fuss
    if _scope is None:
        _scope = os.environ.get("ABSORB_REBUILD_FUSS")
    if _scope is None and REBUILD_SCOPE_FILE.exists():
        _scope = ",".join(map(str, _load_yaml(REBUILD_SCOPE_FILE).get("fuss") or []))
    REBUILD_FUSS = frozenset(f.strip() for f in (_scope or "").split(",") if f.strip())
    if not SELF_UNION_ENABLED:
        print("Rebuild from members: every final (--no-self-union).")
    elif REBUILD_FUSS:
        print(f"Rebuild from members: finals of {', '.join(sorted(REBUILD_FUSS))}; "
              f"every other final keeps the self-union.")

    # `--entity a,b,c`: several entities in ONE process — the global seed /
    # unified / final indices are built once (2026-10-23: ~50 s of overhead
    # per single-entity run), and the «before this run wrote anything»
    # snapshot spans all of them, as in the full runner.
    _ent_list = [e.strip() for e in (args.entity or "").split(",") if e.strip()]
    if _ent_list:
        _known = set(_entities_with_seed_unified())
        _unknown = [e for e in _ent_list if e not in _known]
        if _unknown:
            print(f"Unknown entity {', '.join(repr(e) for e in _unknown)} — no seed_unified file.")
            return 2
    entities = _ent_list or _entities_with_seed_unified()
    if not entities:
        print("No V2 seed_unified files found.")
        return 0
    # Cross-entity carry reads every final as it was BEFORE this run wrote
    # anything (see «Cross-entity relocation CARRY»).
    _RUN_ENTITIES.update(entities)
    _final_snapshot()

    print(f"Processing {len(entities)} entit(y/ies)...\n")

    # Populate the merge module's leaf index so `_collect_metal`'s thin-line
    # consensus can flatten a unified member's composed_of chain back to its leaf
    # specimens for the per-resource metal vote (curator 2026-06-25). Covers ALL
    # entities' seed + seed_unified entries — composed_of can reference any id.
    import maintenance.merge_seeds_cross_source as _mgmod
    _leaf_idx: dict[str, dict] = {}
    for _sf in V2_SEED.rglob("*/*.yml"):
        for _c in (_seed_doc(_sf).get("coins") or []):
            if _c.get("id"):
                _leaf_idx.setdefault(_c["id"], _c)
    for _uf, _udoc in _all_unified_docs():
        for _c in (_udoc.get("coins") or []):
            if _c.get("id"):
                _leaf_idx.setdefault(_c["id"], _c)
    _mgmod._LEAF_INDEX = _leaf_idx
    print(f"  leaf index: {len(_leaf_idx)} entries (for thin-line metal consensus)\n")

    totals = Counter()
    for ent in entities:
        # Keep what is alive now — the parsed seeds, unified docs, snapshot —
        # out of the cyclic collector's full passes: they were ~25 s of a
        # ~70 s absorb (2026-11-03), walking data dicts that never become
        # garbage. Frozen objects are still freed by reference counting.
        gc.freeze()
        result = process_entity(ent)
        if result.get("assign_conflicts"):
            print(f"  [{ent}] ✗ ASSIGN-CONFLICT — assignments reaching one coin "
                  "with different values (neither applied to it):")
            for c in result["assign_conflicts"]:
                print(f"      {c['key']}: {', '.join(c['coin_ids'])} → {c['values']}")
            totals["assign_conflicts"] += len(result["assign_conflicts"])
        if result.get("unapplied_assignments") and not args.dry_run:
            _mu = ROOT / "data" / "v2" / "match_uncertainty"
            _mu.mkdir(parents=True, exist_ok=True)
            import json as _json
            (_mu / f"{ent}.assign_miss.json").write_text(
                _json.dumps(sorted(map(str, result["unapplied_assignments"])),
                            indent=1) + "\n", encoding="utf-8")
        totals["unified_total"] += result["unified_total"]
        totals["final_total_after"] += result["final_total_after"]
        totals["already_absorbed"] += result["already_absorbed"]
        totals["newly_absorbed"] += result["newly_absorbed"]
        totals["genuinely_new"] += result["genuinely_new"]
        totals["bulk_promoted"] += result.get("bulk_promoted", 0)
        totals["stale_purged"] += result.get("stale_purged", 0)
        totals["out_of_scope_dropped"] += result.get("out_of_scope_dropped", 0)
        totals["stale_finals_dropped"] += result.get("stale_finals_dropped", 0)
        totals["multi_match"] += len(result["multi_match_warnings"])
        totals["enrichment_conflicts"] += len(result["enrichment_conflicts"])
        totals["applied_assignments"] += len(result.get("applied_assignments") or [])
        totals["unapplied_assignments"] += len(result.get("unapplied_assignments") or [])

        line = (
            f"{ent:36s}  "
            f"unified:{result['unified_total']:4d}  "
            f"final:{result['final_total_before']:>4d}→{result['final_total_after']:>4d}  "
            f"abs(prev):{result['already_absorbed']:3d}  "
            f"abs(new):{result['newly_absorbed']:3d}  "
            f"new_coins:{result['genuinely_new']:3d}"
        )
        if result.get("bulk_promoted"):
            line += f"  bulk_promote:{result['bulk_promoted']}"
        if result.get("applied_assignments"):
            line += f"  assigned:{len(result['applied_assignments'])}"
        if result.get("unapplied_assignments"):
            line += f"  ASSIGN-MISS:{len(result['unapplied_assignments'])}"
        if result.get("inert_excluded_assignments"):
            line += f"  assigned-excluded:{len(result['inert_excluded_assignments'])}"
        if result["multi_match_warnings"]:
            line += f"  multi:{len(result['multi_match_warnings'])}"
        if result["enrichment_conflicts"]:
            line += f"  conflicts:{len(result['enrichment_conflicts'])}"
        print(line)
        # Name the decisions that matched nothing: usually a coin that moved
        # to another entity (its decision did not move with it) or a decision
        # left under a class id the merger has since renamed. A bare count
        # hid exactly those for months.
        if result.get("unapplied_assignments") and not args.verbose:
            miss = result["unapplied_assignments"]
            print(f"      ASSIGN-MISS ids: {', '.join(map(str, miss[:8]))}"
                  + (f" … (+{len(miss) - 8})" if len(miss) > 8 else ""))

        if args.verbose and result.get("unapplied_assignments"):
            print(f"    assignments with unknown coin_id (skipped):")
            for cid in result["unapplied_assignments"]:
                print(f"      • {cid}")

        if args.verbose and result["unmatched_unified_ids"]:
            print(f"    pending (no match in final):")
            for uid in result["unmatched_unified_ids"][:5]:
                print(f"      • {uid}")
            if len(result["unmatched_unified_ids"]) > 5:
                print(f"      • ... and {len(result['unmatched_unified_ids']) - 5} more")

        if args.apply:
            # Write enriched final yaml directly (not via merge_seed):
            # `_enrich_final_entry` already preserves V1-foundation
            # immutable fields verbatim from each existing final entry,
            # so the enriched list IS the canonical state. Going through
            # merge_seed would re-trigger CURATED_FIELDS preservation —
            # which would block composed_of updates (existing empty list
            # is treated as «present» and wins over the fresh non-empty
            # list per the «existing wins when present» rule). Direct
            # write is correct here because we read+enrich every existing
            # entry — no orphan curator data possible.
            # Fold, thin and write this entity's final in a forked process
            # while the next entity is processed (`_start_final_write`).
            def _write_this_final(ent=ent, result=result):
                V2_FINAL.mkdir(parents=True, exist_ok=True)
                final_path = V2_FINAL / f"{ent}.yml"
                prior_doc = _load_yaml(final_path)
                # §9.4 blanket index hygiene: fold `others: <code># N` → typed
                # list-field + case-insensitive value de-dup on EVERY final
                # entry — including V1-carryover / prior-absorb foundations that
                # were not re-enriched this run (no current seed_unified member),
                # whose stale overflow would otherwise survive. Skips entries
                # that froze `catalog` via `_curation_holds`.
                for _fc in result["enriched_final_entries"]:
                    if not isinstance(_fc, dict):
                        continue
                    if isinstance(_fc.get("catalog"), dict):
                        _h = _fc.get("_curation_holds")
                        _hk = set(_h.keys() if isinstance(_h, dict)
                                  else (_h or []))
                        if "catalog" not in _hk:
                            _fold_catalog_indices(_fc["catalog"])
                    # Uninformative-KMM thinning on EVERY final entry (incl.
                    # V1-carryover foundations not re-enriched this run).
                    _suppress_weightless_museum_overcollection(_fc)
                    # §9a envelope thinning (min / middle / max per resource).
                    # Absorb re-derives every weight list from seed_unified, so
                    # without this the written final carries the full un-thinned
                    # envelope and reads as thousands of lines of churn. Running
                    # it here makes the thinner a part of absorb rather than a
                    # separate step that has been forgotten three times.
                    if THIN_ENABLED:
                        _thin_weights(_fc)
                    _suppress_shm_overcollection(_fc)
                final_path.write_text(
                    _emit_final_yaml(ent, result["enriched_final_entries"],
                                      prior_doc),
                    encoding="utf-8",
                )
            _start_final_write(ent, _write_this_final)

            # Write classification_decisions pending list (always — regenerated).
            # Also rewrite when the file ALREADY EXISTS even if pending is
            # now empty — bulk-promote (D37) clears the pending list and
            # we need to drop stale entries from the previous run. The
            # existing-assignments + bulk_promote_pending flag are preserved
            # by `_emit_classification_decisions` reading the prior file.
            existing_decisions_path = V2_CLASSIFICATION_DECISIONS / f"{ent}.yml"
            if (
                result["unmatched_unified_ids"]
                or result["multi_match_warnings"]
                or existing_decisions_path.exists()
            ):
                V2_CLASSIFICATION_DECISIONS.mkdir(parents=True, exist_ok=True)
                existing_decisions_path.write_text(
                    _emit_classification_decisions(
                        ent,
                        result["unmatched_unified_ids"],
                        result["multi_match_warnings"],
                        result.get("promoted_near_peers") or [],
                        result.get("carried_classifications") or [],
                    ),
                    encoding="utf-8",
                )

    _await_final_writes()
    if args.apply and _prune_foreign_kmm_citations(entities):
        # The display picks and §9a weight thinning above were computed on the
        # lists before the prune; a second pass recomputes them on the pruned
        # lists, so this run writes the state the next run would (checked
        # 2026-10-19: the second pass is a fixed point). Guarded against
        # recursion: the second pass prunes nothing.
        if not os.environ.get("ABSORB_PRUNE_RERUN"):
            print("\n  re-running absorb once on the pruned finals …")
            import subprocess
            rc = subprocess.call([sys.executable, __file__, *sys.argv[1:]],
                                 env={**os.environ, "ABSORB_PRUNE_RERUN": "1"})
            if rc:
                return rc

    print()
    print(f"=== Totals ===")
    print(f"  Unified entries total:           {totals['unified_total']:>5d}")
    print(f"  Final entries after run:         {totals['final_total_after']:>5d}")
    print(f"  Already absorbed (prev runs):    {totals['already_absorbed']:>5d}")
    print(f"  Newly absorbed this run:         {totals['newly_absorbed']:>5d}")
    print(f"  Bulk-promoted (D37):             {totals['bulk_promoted']:>5d}")
    print(f"  Genuinely new (pending):         {totals['genuinely_new']:>5d}")
    print(f"  Stale composed_of refs purged:   {totals['stale_purged']:>5d}")
    print(f"  Out-of-scope finals dropped:     {totals['out_of_scope_dropped']:>5d}")
    print(f"  Stale finals dropped (no backing):{totals['stale_finals_dropped']:>5d}")
    print(f"  Multi-match warnings:            {totals['multi_match']:>5d}")
    print(f"  Enrichment conflicts (logged):   {totals['enrichment_conflicts']:>5d}")
    print(f"  Curator assignments applied:     {totals['applied_assignments']:>5d}")
    if totals['unapplied_assignments']:
        print(f"  Curator assignments unmatched:   {totals['unapplied_assignments']:>5d}  (coin_id not in unified/final)")

    if args.dry_run:
        print("\n--- DRY RUN — no files written. Re-run with --apply to commit. ---")
    else:
        print(f"\n✓ Wrote enriched final yamls to {V2_FINAL}/")
    if totals.get("assign_conflicts"):
        print(f"\n✗ {totals['assign_conflicts']} ASSIGN-CONFLICT(s) — the entries "
              "concerned were left unclassified; resolve them in "
              "classification_decisions/ (validate_decisions.py --check-classification).")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
