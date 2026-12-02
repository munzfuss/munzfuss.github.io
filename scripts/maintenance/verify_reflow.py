#!/usr/bin/env python3
"""Field-diff every `data/v2/final/*.yml` against git HEAD, and call the losses.

WHY THIS EXISTS
---------------
Every other auditor in this project measures INSIDE the working tree:

    audit_curation_loss    final  vs  recomputed-from-unified  (what the NEXT apply would change)
    audit_lost_citations   final  vs  its own current members
    audit_v2               invariants within one state
    trace_coin             snapshot vs snapshot — both taken by hand

None of them answers the one question that actually gates a commit: **is the
rendered data worse than what is already committed?** That measurement had no
tool, so it got hand-rolled in a shell heredoc each time — and on 2026-08-01
four such hand-rolled baselines were each wrong in a different way:

  * an inventory keyed on the cached `body_excerpt`, which is `body[:600]` — a
    truncation — reported 25 suppressed lots and a table of 17 that included
    ordinary silver Speciedaler. The real figure, read from the full body, was 5.
  * a dangling-`composed_of` sweep resolved ids against ONE entity's
    seed_unified; cross-entity members live in other files, so it flagged six
    healthy records as dead and was one keystroke from writing that to disk.
  * a `trace_coin` snapshot taken with seeds updated but seed_unified/final
    stale measured a MIXTURE of two changes and reported «16 coins lost their
    final» where a comparison against real HEAD showed none.
  * a one-line merge change that looked obviously right rewrote 872 of 1695
    lines across 23 seed files into a wrong scalar shape, caught only by
    reading the diff.

The pattern is single: the comparison BASELINE was not what the author assumed.
Prose cannot fix that — CLAUDE.md §0b already demands verification from real
data, and all four happened anyway. A committed baseline is the one reference
that cannot be half-applied, mid-flight or silently truncated, so this tool
takes it from `git show HEAD:` and nothing else.

WHAT IT REPORTS
---------------
Per entity and in total: coins added, coins removed, coins changed, and for each
changed coin which fields moved — classified as a GAIN or a LOSS.

A LOSS is any of:
  * a coin present at HEAD that is gone now and was NOT folded into a survivor
    (a fold is recognised by the survivor listing it in `composed_of`, by one
    survivor having absorbed its source URLs, or by the survivors between them
    covering every one of those URLs — see REDISTRIBUTION below);
  * a scalar field that had a value at HEAD and is now empty;
  * a list field (sources / weight_rough_g / fineness / diameter_mm / catalog
    registers) that lost an entry NOTHING in the entity attests any more;
  * a change of `fuss` or `phase` from a real assignment back to `seed_unsorted`.

Everything else — new coins, new readings, a scalar filling in, a catalogue
register gaining a value — is a GAIN and never blocks.

A list entry is matched on its IDENTITY (a source's url, a reading's source
label), not on its whole content, so a CORRECTED value under an unchanged
identity is reported as a change and never as a loss. Keying on content cannot
tell the two apart: on 2026-08-02 that reported km-82-chr-iv-1640 as losing a
source and a weight while the coin had gained both — one kmk specimen's weight
had merely been corrected to 0.932. The gate's errors are safe in direction
(false alarm, never a missed loss), which is exactly why they must stay rare:
a gate that cries loss over a non-loss trains its reader to skim past it.

REDISTRIBUTION — why «gone from this coin» is not «gone»
--------------------------------------------------------
The unit that carries data through the pipeline is the SEED, and a merge
decision re-assigns seeds between classes (CLAUDE.md §9b: seed ids are the only
stable handle). When a seed changes class it takes its citations, weights and
catalogue indices with it: the old class shrinks, the new one grows, and the
project has lost nothing. Judged strictly per coin that reads as a loss on
every such move — which is how this tool first reported 56 «losses» for a
re-flow that, measured across the entity, dropped not one citation, not one
catalogue index (case-folded, as absorb folds them) and not one attested year.

So a dropped value blocks only when NOTHING in the entity attests it any more.
Values that merely changed owner are counted separately as `moved`, kept
visible in the summary rather than silently swallowed. Two normalisations are
likewise not losses: a `display: false` flip (absorb HIDES a surplus museum
citation, the citation stays) and a `year_ranges` de-overlap (the tuple
[1813,1813] folding into [1813,1815] loses the tuple, not the year).

Exit 0 = no losses. Exit 1 = at least one loss (the commit should not go out).

USAGE
-----
    .venv/bin/python scripts/maintenance/verify_reflow.py                # all entities
    .venv/bin/python scripts/maintenance/verify_reflow.py --entity danish_realm
    .venv/bin/python scripts/maintenance/verify_reflow.py --verbose      # list every changed coin
    .venv/bin/python scripts/maintenance/verify_reflow.py --base <ref>   # baseline other than HEAD
"""
from __future__ import annotations

import argparse
import io
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import yaml
# libyaml-backed loader when available (~5× faster than the pure-Python
# SafeLoader on the multi-MB entity files, and this script parses each final
# twice — working tree + git-show HEAD baseline); identical output structure.
_FASTLOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)

ROOT = Path(__file__).resolve().parent.parent.parent
FINAL_REL = "data/v2/final"
EXCLUSIONS_REL = "data/v2/exclusions"
UNIFIED_REL = "data/v2/seed_unified"
RETRACTED_REL = "data/v2/_retracted_refs.yml"
# Second ledger of the same shape, and separate for a mechanical reason:
# heal_hede_retracted_refs.py rewrites _retracted_refs.yml WHOLESALE, so a
# second author writing into that file would be silently wiped on the next
# heal run. This one records values a SOURCE-SANITY gate refused at parse.
SANITY_RETRACTED_REL = "data/v2/_source_sanity_retractions.yml"
RECORDED_REMOVALS_REL = "data/v2/_recorded_removals.yml"

sys.path.insert(0, str(ROOT / "scripts"))
from lib.catalog_codes import normalise_catalog as _normalise_catalog  # noqa: E402
from lib.seed_merge import attested_catalog, query_settled  # noqa: E402

# Fields whose disappearance or shrinkage is a real regression. `note` and the
# prose fields are excluded on purpose — they are curator-edited and a rewrite
# legitimately replaces them.
SCALAR_FIELDS = (
    "nominal", "ruler", "year_label", "year_first", "year_last",
    "mint", "metal", "kind", "fuss", "phase", "mintmaster",
)
LIST_FIELDS = ("sources", "weight_rough_g", "fineness", "diameter_mm", "year_ranges")

# Keys on a list entry that carry RENDER VISIBILITY, not data. `display: false`
# is set by absorb's `_suppress_weightless_museum_overcollection` to hide — not
# delete — surplus weightless KMM specimen citations; the citation stays in the
# YAML in full. Keying a list entry on the whole dict therefore reads a pure
# visibility flip as «lost 1, gained 1» and blocks a re-flow that lost nothing.
# (Observed 2026-08-02: km-82-chr-iv-1640 was reported as losing KMM 693125,
# which the very same file demonstrably still carried, one key richer.)
PRESENTATION_KEYS = frozenset({"display"})

# What makes one list entry THE SAME entry across the two sides, independent of
# its value. Keying an entry on its whole serialisation — which is what the
# set-difference below used to do — cannot tell a CORRECTED reading from a
# DROPPED one: both read as «one key vanished». On 2026-08-02 that reported
# km-82-chr-iv-1640 as losing a source and a weight while the coin had in fact
# gained both (sources 7 → 8, weights 6 → 7); one kmk specimen's weight had
# merely been corrected to 0.932. An entry whose IDENTITY is still present is a
# modification, never a loss — reported, but it does not block.
IDENTITY_KEYS: dict[str, tuple[str, ...]] = {
    "sources": ("url", "ref"),              # url; ref when the source has no url
    "weight_rough_g": ("source",),
    "fineness": ("source",),
    "diameter_mm": ("source",),
}


def _ident(field: str, v) -> str:
    """Identity of one list entry — what it IS, not what it says.

    Falls back to the full value key when the entry is not a dict or carries
    none of the field's identity keys: then content is all the identity there
    is, and the old strict behaviour applies.
    """
    if isinstance(v, dict):
        for k in IDENTITY_KEYS.get(field, ()):
            got = v.get(k)
            if got not in (None, ""):
                return f"{k}={got}"
    return _key(v)


# Parsed-YAML caches. libyaml speeds up only the PARSER; the constructor and
# implicit-tag resolver stay pure Python and dominate (≈20 s of resolver calls
# per run, measured 2026-10-09). The same seed_unified / exclusions files were
# parsed up to four times per run by separate helpers; each is now parsed once.
# Callers treat the returned objects as read-only.
_GIT_CACHE: dict[tuple[str, str], dict | None] = {}
_FILE_CACHE: dict[str, tuple[int, dict]] = {}


def _yaml_cache():
    """lib/yaml_cache — the cross-run parse cache: the same document as
    CSafeLoader, unpickled when this exact text was parsed before (HEAD's
    blobs and the just-written finals usually were, by absorb)."""
    if str(ROOT / "scripts") not in sys.path:
        sys.path.insert(0, str(ROOT / "scripts"))
    from lib import yaml_cache
    return yaml_cache


def _git_show(ref: str, rel: str) -> dict | None:
    """Parse `<ref>:<rel>` as YAML; None when the path does not exist there."""
    key = (ref, rel)
    if key not in _GIT_CACHE:
        r = subprocess.run(["git", "show", f"{ref}:{rel}"],
                           capture_output=True, text=True, cwd=ROOT)
        _GIT_CACHE[key] = (None if r.returncode != 0 else
                           _yaml_cache().load(r.stdout) or {})
    return _GIT_CACHE[key]


def _read_yaml(path: Path) -> dict:
    """Parse a working-tree YAML once per run (keyed by path + mtime)."""
    st = path.stat().st_mtime_ns
    hit = _FILE_CACHE.get(str(path))
    if hit is None or hit[0] != st:
        hit = (st, _yaml_cache().load(path.read_text()) or {})
        _FILE_CACHE[str(path)] = hit
    return hit[1]


def _coins(doc: dict | None) -> dict[str, dict]:
    return {c["id"]: c for c in (doc or {}).get("coins") or [] if c.get("id")}


def _urls(coin: dict) -> set[str]:
    return {s.get("url") for s in (coin.get("sources") or []) if isinstance(s, dict) and s.get("url")}


def _as_list(v) -> list:
    if v is None:
        return []
    return list(v) if isinstance(v, list) else [v]


def _key(v) -> str:
    """Identity of a value for set-difference purposes.

    Dict entries drop `PRESENTATION_KEYS` first, so a render-visibility flip is
    not mistaken for a dropped reading.
    """
    if isinstance(v, dict):
        v = {k: x for k, x in v.items() if k not in PRESENTATION_KEYS}
    return json.dumps(v, sort_keys=True, default=str)



def _is_span_refinement(old, new) -> bool:
    """One coarse range replaced by a finer enumeration within the SAME envelope.

    `[[1727, 1758]]` → `[[1727,1729],[1733,1733],[1758,1758]]` is a precision
    GAIN: the coarse span merely bounded the issue, the enumeration names the
    years actually struck. Returns False for anything else — in particular for a
    shrink of an already-discrete list, which stays a reportable loss.
    """
    def norm(v):
        out = []
        for r in (v or []):
            if isinstance(r, (list, tuple)) and len(r) == 2:
                try:
                    out.append((int(r[0]), int(r[1])))
                except (TypeError, ValueError):
                    return None
            else:
                return None
        return out
    o, n = norm(old), norm(new)
    if not o or not n or len(o) != 1 or len(n) <= 1:
        return False
    lo, hi = o[0]
    return (min(a for a, _ in n) == lo and max(b for _, b in n) == hi
            and all(lo <= a and b <= hi for a, b in n))

def _covered_years(ranges) -> set[str]:
    """Every individual year a `year_ranges` list attests, as comparable keys."""
    out: set[str] = set()
    for r in _as_list(ranges):
        try:
            lo, hi = int(r[0]), int(r[1])
        except (TypeError, ValueError, IndexError, KeyError):
            out.add(_key(r))
            continue
        if hi < lo:
            lo, hi = hi, lo
        out.update(str(y) for y in range(lo, hi + 1))
    return out


def _catalog_key(v) -> str:
    """Case-folded identity of one catalogue index value.

    Absorb's `_fold_catalog_indices` de-dups list-form catalogue values
    case-insensitively («Hede 55c» + «55C» → one «55C»). A case-sensitive
    comparison therefore reads that normalisation as a lost index: seed
    kmk-348205's Hede «75a» merging into unified-dk-hede-c5h75, which carries
    «75A», is the SAME index in the catalogue's own casing, not a loss.
    """
    return str(v).strip().upper()


# Catalog keys that are no catalogue index and were retired (curator
# 2026-11-10): the Bruun specimen anchor. Never rendered; every lot is cited
# in `sources`, and the stored anchor rode onto other coins through the
# self-union. A baseline that still carries them is not a loss.
_RETIRED_CATALOG_KEYS = frozenset({"bruun_part", "bruun_lot_no", "bruun_page"})


def _catalog_registers(coin: dict) -> dict[str, set[str]]:
    """catalog → {register: {values}}, so a register losing a value is visible."""
    out: dict[str, set[str]] = {}
    for reg, val in (coin.get("catalog") or {}).items():
        if reg in _RETIRED_CATALOG_KEYS:
            continue
        if isinstance(val, dict):
            # Volume-separated KM ({sh: [...], dk: ...}): compare the values,
            # not the dict's string — a grown list is not a lost index.
            val = [x for v in val.values() for x in _as_list(v)]
        vals = _as_list(val)
        if reg == "others":
            # Same token canonicalisation the merger applies, so a spelling
            # change in catalog_codes (2026-10-22: «Ernst# 1940 3-13» →
            # «Ernst 1940# 3-13») is not read as a lost index.
            _c = {"others": [x for x in vals]}
            _normalise_catalog(_c)
            vals = _as_list(_c.get("others"))
        out[reg] = {_catalog_key(x) for x in vals}
    return out


_LEGACY: dict[str, str] | None = None
_SEED_CLASS: dict[str, str] | None = None


def _legacy_map() -> dict[str, str]:
    """{old id → class id} — the registry's `legacy_id` / `label` and every
    current final's `legacy_id` (D49 stage 3). HEAD coins written before the
    migration are translated through it so both sides compare in class-id
    space; after the migration it is the identity and costs nothing."""
    global _LEGACY
    if _LEGACY is None:
        out: dict[str, str] = {}
        for path in sorted((ROOT / "data/v2/class_registry").glob("*.yml")):
            for r in (_read_yaml(path).get("classes") or []):
                for k in (r.get("legacy_id"), r.get("label")):
                    if k and r.get("id"):
                        out.setdefault(str(k), str(r["id"]))
        for path in sorted((ROOT / FINAL_REL).glob("*.yml")):
            for fid, c in _coins(_read_yaml(path)).items():
                if c.get("legacy_id"):
                    out.setdefault(str(c["legacy_id"]), fid)
        _LEGACY = out
    return _LEGACY


def _translate(coins: dict[str, dict]) -> dict[str, dict]:
    """A HEAD final dict re-keyed into class-id space (id and composed_of)."""
    lm = _legacy_map()
    if not lm:
        return coins
    out: dict[str, dict] = {}
    for cid, c in coins.items():
        nid = lm.get(cid, cid)
        comp = c.get("composed_of")
        if comp:
            c = {**c, "composed_of": [lm.get(str(m), m) for m in comp]}
        out[nid] = c
    return out


def _seed_class_map() -> dict[str, str]:
    """{seed id → its live class id} over the working tree's seed_unified."""
    global _SEED_CLASS
    if _SEED_CLASS is None:
        out: dict[str, str] = {}
        for path in sorted((ROOT / "data/v2/seed_unified").glob("*.yml")):
            for uid, u in _coins(_read_yaml(path)).items():
                for m in (u.get("composed_of") or []):
                    out.setdefault(str(m), uid)
        _SEED_CLASS = out
    return _SEED_CLASS


def _head_seed(cid: str) -> str:
    """The head seed a final / class id stands for: a class id → the seed its
    registry label names; `unified-<seed>` → the seed; else itself."""
    if cid.startswith("unified-"):
        return cid[len("unified-"):]
    lbl = _class_labels().get(cid)
    if lbl and lbl.startswith("unified-"):
        return lbl[len("unified-"):]
    return cid


_LABELS: dict[str, str] | None = None


def _class_labels() -> dict[str, str]:
    global _LABELS
    if _LABELS is None:
        out: dict[str, str] = {}
        for path in sorted((ROOT / "data/v2/class_registry").glob("*.yml")):
            for r in (_read_yaml(path).get("classes") or []):
                if r.get("id") and r.get("label"):
                    out[str(r["id"])] = str(r["label"])
        _LABELS = out
    return _LABELS


def _relocated_ids(entity: str) -> set[str]:
    """Seed ids a cross-entity decision moves OUT of `entity`.

    `data/v2/merge_decisions/_cross_entity.yml` declares coins whose source
    seeds were bucketed into different entities. The merger pulls every member
    into `target_entity` and EXCLUDES them from their source entity — so from
    this file's per-entity vantage the coin simply vanishes, while globally
    nothing was lost: it is alive, whole, in another final.

    Without this the gate hard-blocks the very commit that records a legitimate
    cross-entity merge — the same failure mode `_excluded_ids` exists to avoid,
    and the same one the module docstring already notes for the dangling-
    `composed_of` sweep («cross-entity members live in other files, so it
    flagged six»).

    Returns the member seed ids of every decision whose `target_entity` is NOT
    `entity`; the caller matches them against the vanished coin's own id and its
    `composed_of`, exactly as it does for exclusions.
    """
    path = ROOT / "data/v2/merge_decisions/_cross_entity.yml"
    if not path.exists():
        return set()
    doc = _read_yaml(path)
    out: set[str] = set()
    for d in (doc.get("merges") or []):
        if d.get("target_entity") == entity:
            continue
        for m in (d.get("members") or []):
            out.add(m)
            out.add(f"unified-{m}")
            cls = _seed_class_map().get(str(m))
            if cls:
                out.add(cls)
    return out


_MEMBER_KMM_CACHE: dict[str, set[str]] = {}


def _member_excluded_kmm(entity: str) -> set[str]:
    """KMM object numbers whose citation an isolating exclusion removes.

    An exclusion with `scope: member`, or with `category: undocumented_stub`
    (the merger and absorb isolate both, see `_excluded_seed_ids`), removes ONE
    record from a merged class; absorb then drops that record's KMM citations
    from the class. The citations leaving the class are the recorded decision,
    not a loss — excused citation by citation, nothing else.

    A KMM seed can carry several specimens of one find (the seed builder folds
    them, one `sources` entry each), so every KMM object number in the excluded
    seed's own `sources` is excused, not only the seed's id (2026-10-20: 191
    stub seeds carried 987 specimen citations)."""
    if entity in _MEMBER_KMM_CACHE:
        return _MEMBER_KMM_CACHE[entity]
    path = ROOT / EXCLUSIONS_REL / f"{entity}.yml"
    if not path.exists():
        return set()
    doc = _read_yaml(path)
    ids = {str(e["id"]) for e in (doc.get("exclusions") or [])
           if e.get("id") and str(e["id"]).startswith("kmk-")
           and (e.get("scope") == "member"
                or e.get("category") == "undocumented_stub")}
    out = {i.removeprefix("kmk-") for i in ids}
    seed_path = ROOT / "data" / "v2" / "seed" / "kmk" / f"{entity}.yml"
    if ids and seed_path.exists():
        for c in _read_yaml(seed_path).get("coins") or []:
            if c.get("id") in ids:
                for src in c.get("sources") or []:
                    m = re.search(r"/KMM/object/(\d+)", str(src.get("url") or ""))
                    if m:
                        out.add(m.group(1))
    # Per-specimen exclusions (`specimens:` — one KMM object inside a seed):
    # absorb strips exactly those citations (lib.specimen_exclusions).
    for e in doc.get("specimens") or []:
        if isinstance(e, dict) and e.get("kmm") is not None:
            out.add(str(e["kmm"]).strip())
    _MEMBER_KMM_CACHE[entity] = out
    return out


def _member_excluded_kmm_any() -> set[str]:
    """`_member_excluded_kmm` over EVERY entity's exclusions file.

    A KMM stub excluded in one entity can have left its citations on a final
    of another: the class it sat in moved, and the old self-union carried the
    citations along (2026-10-24: 161 KMM citations of stubs excluded in
    danish_realm on 2026-10-16, still on the danish_norway Hvid c-afd707d6 at
    HEAD; a rebuild from members drops them). The exclusion is about the KMM
    object, not about the file it is listed in, so the citation leaving is
    the recorded decision wherever it sat (curator 2026-10-24)."""
    out: set[str] = set()
    for p in sorted((ROOT / EXCLUSIONS_REL).glob("*.yml")):
        if not p.stem.startswith("_"):
            out |= _member_excluded_kmm(p.stem)
    return out


_MEMBER_RECORDS_CACHE: dict | None = None


def _member_excluded_records() -> dict:
    """What an isolating exclusion takes out of a class, for EVERY source.

    `_member_excluded_kmm` covers KMM by object number. A `scope: member` or
    `undocumented_stub` exclusion of any other record (ucoin, NGC, …) removes
    that record's own `sources` entry and its own readings from the class it
    sat in. Returns {"seeds": ids, "urls": its source urls, "readings":
    {(field, source label, value)}} — the label is the seed's source
    directory, which is how absorb labels a reading without `specimen`."""
    global _MEMBER_RECORDS_CACHE
    if _MEMBER_RECORDS_CACHE is not None:
        return _MEMBER_RECORDS_CACHE
    out = {"seeds": set(), "urls": set(), "readings": set()}
    by_entity: dict[str, set[str]] = {}
    for p in sorted((ROOT / EXCLUSIONS_REL).glob("*.yml")):
        if p.stem.startswith("_"):
            continue
        for e in _read_yaml(p).get("exclusions") or []:
            if e.get("id") and (e.get("scope") == "member"
                                or e.get("category") == "undocumented_stub"):
                by_entity.setdefault(p.stem, set()).add(str(e["id"]))
    for ent, ids in by_entity.items():
        out["seeds"] |= ids
        for sp in (ROOT / "data" / "v2" / "seed").glob(f"*/{ent}.yml"):
            src = sp.parent.name
            for c in _read_yaml(sp).get("coins") or []:
                if not isinstance(c, dict) or c.get("id") not in ids:
                    continue
                for s in c.get("sources") or []:
                    if isinstance(s, dict) and s.get("url"):
                        out["urls"].add(s["url"])
                for f in ("weight_rough_g", "fineness", "diameter_mm"):
                    for v in _as_list(c.get(f)):
                        val = v.get("value") if isinstance(v, dict) else v
                        if val is not None:
                            out["readings"].add((f, src, val))
    _MEMBER_RECORDS_CACHE = out
    return out


def _excluded_ids(entity: str) -> set[str]:
    """Seed ids the curator has excluded for `entity` (data/v2/exclusions/).

    A curator exclusion is the one REMOVAL this project sanctions that is not a
    fold: the coin is deliberately dropped from the render with a recorded
    reason (§9 + PB-12), and by construction no survivor absorbs it. Without
    this the gate reports every exclusion as data falling on the floor and hard-
    blocks the very commit that records the decision — which is how the check
    would teach people to reach for --no-verify.
    """
    path = ROOT / EXCLUSIONS_REL / f"{entity}.yml"
    if not path.exists():
        return set()
    doc = _read_yaml(path)
    raw = {e["id"] for e in (doc.get("exclusions") or []) if e.get("id")}
    if not raw:
        return set()

    # An exclusion names a SEED id; a final's `composed_of` names the UNIFIED
    # classes it was built from. Bridge the two through seed_unified, which is
    # the only place that maps a unified class to its member seeds — the
    # `unified-<head member>` naming is a convention, not something to parse.
    seed_ids = set(raw)
    unified_path = ROOT / UNIFIED_REL / f"{entity}.yml"
    if unified_path.exists():
        udoc = _read_yaml(unified_path)
        for c in udoc.get("coins") or []:
            if c.get("id") and raw & set(c.get("composed_of") or []):
                raw.add(c["id"])

    # A FOUNDATION-only final (a V1-bootstrap coin the V2 merger never re-derived
    # — e.g. a non-coin the merger's scope filter drops) carries NO seed_unified
    # entry to bridge through, so the loop above cannot reach it. But the absorber
    # matches such a coin's exclusion on the `unified-<seed id>` naming directly
    # (see data/v2/exclusions header: «dropped when its own unified id … resolves
    # to a listed id»), and drops it correctly. Mirror that convention here so the
    # deliberate drop is recognised, not hard-blocked as a phantom loss.
    raw |= {f"unified-{sid}" for sid in seed_ids}
    raw |= {_seed_class_map()[sid] for sid in seed_ids if sid in _seed_class_map()}
    return raw


def _retracted_refs(entity: str) -> dict[str, set[str]]:
    """{field: {value identities}} the parser retracted, for coins of `entity`.

    Covers TWO shapes, because a parser withdraws two kinds of thing:
      * a catalogue register value — «KM 82» — matched case-insensitively;
      * a whole measurement-list entry — «{source: ngc, value: 35.5}» — matched
        on the same identity the list comparison uses, so the excuse is exact.

    Third member of the same family as the curator exclusions above: a removal
    that is deliberate, recorded, and invisible to a gate that only sees a
    register shrink. `catalog` is deep-merged and accumulates, so a parser fix
    that stops emitting a wrong value cannot remove it — only a heal can, and
    the heal is what makes the register shrink.

    Written by heal_hede_retracted_refs.py into data/v2/_retracted_refs.yml.
    Keyed by SEED id there; resolved to the coins that carry it here, the same
    way `_excluded_ids` bridges seed → unified.
    """
    entries = []
    for rel in (RETRACTED_REL, SANITY_RETRACTED_REL, RECORDED_REMOVALS_REL):
        path = ROOT / rel
        if not path.exists():
            continue
        doc = _read_yaml(path)
        # `_recorded_removals.yml` keys its list `removals` and marks each entry
        # with a `kind`; only its field removals belong here (a `thinning` entry
        # excuses a whole coin and is handled in the vanished branch). The two
        # machine-written ledgers key theirs `retractions` and carry no `kind`.
        entries += (doc.get("retractions") or [])
        entries += [e for e in (doc.get("removals") or [])
                    if isinstance(e, dict) and e.get("kind") == "field"]
    if not entries:
        return {}
    by_seed: dict[str, dict[str, set[str]]] = {}
    for e in entries:
        if e.get("seed") and e.get("field"):
            # A catalogue register drops bare strings («KM 82»); a measurement
            # list drops whole entries («{source: ngc, value: 35.5}»). Key the
            # dict form through _key so it matches the very identity the
            # list-field comparison below builds, instead of a str() of a dict.
            by_seed.setdefault(e["seed"], {}).setdefault(e["field"], set()).update(
                _key(v) if isinstance(v, dict) else str(v)
                for v in (e.get("dropped") or []))
    if not by_seed:
        return {}
    # Which of those seeds live in THIS entity, and under which class.
    unified_path = ROOT / UNIFIED_REL / f"{entity}.yml"
    if not unified_path.exists():
        return {}
    out: dict[str, set[str]] = {}
    for c in _read_yaml(unified_path).get("coins") or []:
        for m in c.get("composed_of") or []:
            for field, vals in by_seed.get(m, {}).items():
                out.setdefault(field, set()).update(vals)
    return out


_RELOCATION_INDEX: dict[str, set[str]] | None = None


def _cross_entity_targets() -> list[str]:
    """Entities that a cross-entity merge can RELOCATE a coin INTO.

    `data/v2/merge_decisions/_cross_entity.yml` is the only sanctioned way a
    coin — and with it every reading and citation it carries — leaves one
    entity file for another. Its `target_entity` values are therefore the
    complete set of destinations, and today a small one (4 of 22 entities).
    """
    path = ROOT / "data/v2/merge_decisions/_cross_entity.yml"
    if not path.exists():
        return []
    doc = _read_yaml(path)
    return sorted({m.get("target_entity") for m in (doc.get("merges") or [])
                   if m.get("target_entity")})


def _relocation_attestation_index() -> dict[str, set[str]]:
    """What the cross-entity RELOCATION TARGETS attest, in the working tree.

    `_attestation_index` answers «is this still attested anywhere?» — but it is
    built from ONE entity file, so «anywhere» stops at the entity boundary. A
    cross-entity merge walks a coin straight across that boundary: the value is
    alive and well in the target's final, and the source entity's comparison,
    unable to see it, reports a loss. Every such merge would need --no-verify.

    So the source side additionally consults the destinations. Scoped to the
    declared `target_entity` set rather than every final: a value that vanished
    from one entity is excused only where the relocation mechanism could
    actually have put it, so an unrelated coin in an unrelated entity that
    happens to carry the same reading still cannot launder a real loss.

    Cached — the same handful of files would otherwise be re-read per entity.
    """
    global _RELOCATION_INDEX
    if _RELOCATION_INDEX is None:
        idx: dict[str, set[str]] = {f: set() for f in LIST_FIELDS}
        idx["catalog"] = set()
        for ent in _cross_entity_targets():
            path = ROOT / f"{FINAL_REL}/{ent}.yml"
            if not path.exists():
                continue
            for f, vals in _attestation_index(
                    _coins(_read_yaml(path))).items():
                idx.setdefault(f, set()).update(vals)
        _RELOCATION_INDEX = idx
    return _RELOCATION_INDEX


# {(ref or None for the working tree, entity) → {id: coin}} — filled by
# compare_entity so the seed-level pass does not parse every final twice.
_LOADED_FINALS: dict[tuple, dict[str, dict]] = {}


_SCOPE_IDX: dict | None = None


def _scope_dropped_index(base: str) -> dict:
    """What a seed builder's SCOPE rule took out (`data/v2/_scope_dropped/<src>.yml`,
    written by the builder on every full run — the KMM stub rule, curator
    2026-11-05): the dropped seed ids, and every value those seeds carried at
    `base` — their KMM object numbers (own and §9a-thinned specimens), catalogue
    indices, measurement readings and years. A record the source layer keeps
    out of the corpus takes exactly these values with it; they are a recorded
    decision, not a loss. Anything the dropped seeds did not carry still blocks.
    """
    global _SCOPE_IDX
    if _SCOPE_IDX is not None:
        return _SCOPE_IDX
    idx = {"seeds": set(), "kmm": set(), "catalog": set(), "lists": {}, "years": set(),
           "scalars": set()}
    d = ROOT / "data" / "v2" / "_scope_dropped"
    for p in sorted(d.glob("*.yml")) if d.exists() else []:
        doc = _read_yaml(p)
        src = doc.get("source") or p.stem
        ids = set((doc.get("dropped") or {}).keys())
        idx["seeds"] |= ids
        if not ids:
            continue
        # A dropped KMM seed's own object number is its id (kmk-<n>), so its
        # citation (…/KMM/object/<n>) is excused even when the seed no longer
        # exists at `base` — the case once the scope rule itself is committed
        # and a later re-flow moves the class into a rebuilt Fuß (2026-11-06).
        idx["kmm"] |= {i[4:] for i in ids if str(i).startswith("kmk-")}
        rels = subprocess.run(["git", "ls-tree", "-r", "--name-only", base, f"data/v2/seed/{src}/"],
                              capture_output=True, text=True, cwd=ROOT).stdout.split()
        for rel in rels:
            for cid, c in _coins(_git_show(base, rel)).items():
                if cid not in ids:
                    continue
                for t in [cid, *(c.get("_thinned_from") or [])]:
                    if str(t).startswith("kmk-"):
                        idx["kmm"].add(str(t)[4:])
                for sref in c.get("sources") or []:
                    m = re.search(r"/KMM/object/(\d+)", str((sref or {}).get("url") or ""))
                    if m:
                        idx["kmm"].add(m.group(1))
                for reg, val in (c.get("catalog") or {}).items():
                    for x in _as_list(val):
                        idx["catalog"].add(f"{reg}={_catalog_key(x)}")
                for f in ("weight_rough_g", "fineness", "diameter_mm"):
                    for e in _as_list(c.get(f)):
                        idx["lists"].setdefault(f, set()).add(_key(e))
                        if isinstance(e, dict) and "value" in e:
                            idx["lists"][f].add(_key({"source": e.get("source"), "value": e.get("value")}))
                        elif isinstance(e, (int, float)):
                            # A scalar seed reading reaches final as {source, value}.
                            idx["lists"][f].add(_key({"source": src, "value": e}))
                if c.get("year_ranges"):
                    idx["years"] |= _covered_years(c.get("year_ranges"))
                elif c.get("year_first") is not None:
                    lo, hi = c.get("year_first"), c.get("year_last") or c.get("year_first")
                    idx["years"] |= _covered_years([[lo, hi]])
                for f in ("year_label", "year_first", "year_last", "mint", "ruler", "nominal"):
                    if c.get(f) not in (None, "", []):
                        idx["scalars"].add(f"{f}={_key(c.get(f))}")
    _SCOPE_IDX = idx
    return idx


def _without_scope_dropped(urls: set) -> set:
    """`urls` less the KMM object pages of records a source scope rule took
    out of the corpus. A coin that folds into another final takes such a
    citation with it on purpose — the record was already gone from the seeds
    (2026-11-13: c-37ab7655, 2 Skilling 1648, folded into Hede 151 while its
    KMM 139642 stub had been dropped by the stub rule of 2026-11-05)."""
    kmm = (_SCOPE_IDX or {}).get("kmm") or set()
    if not kmm:
        return set(urls)
    return {u for u in urls
            if not ((m := re.search(r"/KMM/object/(\d+)", str(u))) and m.group(1) in kmm)}


def compare_entity(entity: str, base: str) -> dict:
    """Load both sides for `entity` and delegate to `compare_coins`."""
    rel = f"{FINAL_REL}/{entity}.yml"
    head = _translate(_coins(_git_show(base, rel)))
    path = ROOT / rel
    cur = _coins(_read_yaml(path) if path.exists() else None)
    _LOADED_FINALS[(base, entity)] = head
    _LOADED_FINALS[(None, entity)] = cur
    _scope_dropped_index(base)
    return compare_coins(entity, head, cur, excluded=_excluded_ids(entity),
                         retracted=_retracted_refs(entity),
                         elsewhere=(_all_entities_attestation_index(entity)
                                    if entity == "_unclassified"
                                    else _relocation_attestation_index()),
                         head_members=_head_unified_members(base))


_ALL_ATTEST: dict[str, set[str]] | None = None


def _all_entities_attestation_index(exclude_entity: str) -> dict[str, set[str]]:
    """What every OTHER entity's current finals attest — consulted only for
    `_unclassified`. That file holds seeds no routing rule could place; when a
    rule learns their issuer (2026-11-07: 618 Numista seeds, «Free Hanseatic
    city of Lübeck», «City of Bremen», Hesse-Cassel …) they leave for a real
    entity with their values, which the per-entity comparison of
    `_unclassified` cannot see. A real entity's comparison is never widened
    this way."""
    global _ALL_ATTEST
    if _ALL_ATTEST is None:
        idx: dict[str, set[str]] = {f: set() for f in LIST_FIELDS}
        idx["catalog"] = set()
        idx["catalog_bare"] = set()
        idx["source_urls"] = set()
        for path in sorted((ROOT / FINAL_REL).glob("*.yml")):
            if path.stem == exclude_entity:
                continue
            for f, vals in _attestation_index(_coins(_read_yaml(path))).items():
                idx.setdefault(f, set()).update(vals)
        _ALL_ATTEST = idx
    return _ALL_ATTEST


_ELSEWHERE_COINS: dict[str, tuple[str, str]] | None = None
# (entity, final id) → that final's current fuss. Filled alongside
# _ELSEWHERE_COINS so a relocation can be checked for a lost classification.
_ELSEWHERE_FUSS: dict[tuple[str, str], str | None] = {}


def _demoted_in_move(was: dict, host_fuss: str | None) -> bool:
    """A coin that moved — to another entity, into another class, or into a
    renamed class — must not arrive in `seed_unsorted` when it left a real
    Müntzfuß behind. Classification can live ONLY on the final (no curator
    assignment backs it), so the move silently drops it; the identity checks
    below then excuse the vanished id because the coin is «alive elsewhere».
    Observed 2026-10-09: eleven royal_slesvig and four royal_holstein coins
    lost their fuss this way on the royal_slesvig split, plus a Denning whose
    class was renamed by a Hede stub joining it."""
    old = was.get("fuss")
    return bool(old) and old != "seed_unsorted" and host_fuss == "seed_unsorted"


_HEAD_UNIFIED: dict[str, dict[str, list[str]]] = {}


_RECORDED_REMOVALS: tuple[set[str], dict[str, set[str]]] | None = None


def _recorded_removals() -> tuple[set[str], dict[str, set[str]]]:
    """(seeds thinned away, {field: seeds whose value was removed}).

    Third member of the family that already holds `data/v2/exclusions/` for
    coins, `_retracted_refs.yml` for catalogue registers and
    `_source_sanity_retractions.yml` for refused readings: a removal that is
    deliberate and recorded, and that the gate would otherwise be unable to
    tell from data falling on the floor.

    Two shapes, because two legitimate operations leave a loss signature:
    §9a thinning drops a redundant museum specimen, taking with it any final
    that specimen alone backed; and a manual field clearance removes a value
    the finals had ACCUMULATED, which no re-flow can undo because
    `_collect_mints` feeds a final's own stored value back in as a member.

    Keyed by SEED id (§9b), resolved to the coins that carry it by the caller,
    exactly as `_excluded_ids` and `_retracted_refs` are.
    """
    global _RECORDED_REMOVALS
    if _RECORDED_REMOVALS is None:
        thinned: set[str] = set()
        fields: dict[str, set[str]] = {}
        path = ROOT / RECORDED_REMOVALS_REL
        if path.exists():
            for e in _read_yaml(path).get("removals") or []:
                seed = e.get("seed")
                if not seed:
                    continue
                if e.get("kind") == "thinning":
                    thinned.add(seed)
                elif e.get("kind") == "field" and e.get("field"):
                    fields.setdefault(e["field"], set()).add(seed)
        _RECORDED_REMOVALS = (thinned, fields)
    return _RECORDED_REMOVALS


_SHELLS: set[str] | None = None


_EMPTY_DUPS: dict[str, list[str]] | None = None


def _empty_duplicate_removals() -> dict[str, list[str]]:
    """{final id → host final ids} of empty duplicates (`kind: empty_duplicate`)."""
    global _EMPTY_DUPS
    if _EMPTY_DUPS is None:
        out: dict[str, list[str]] = {}
        path = ROOT / RECORDED_REMOVALS_REL
        if path.exists():
            for e in _read_yaml(path).get("removals") or []:
                if e.get("kind") == "empty_duplicate" and e.get("final"):
                    out[str(e["final"])] = [str(h) for h in e.get("hosts") or []]
        _EMPTY_DUPS = out
    return _EMPTY_DUPS


def _shell_removals() -> set[str]:
    """Head seeds of superseded shells the curator folded (`kind: shell`)."""
    global _SHELLS
    if _SHELLS is None:
        out: set[str] = set()
        path = ROOT / RECORDED_REMOVALS_REL
        if path.exists():
            for e in _read_yaml(path).get("removals") or []:
                if e.get("kind") == "shell" and e.get("seed"):
                    out.add(str(e["seed"]))
        _SHELLS = out
    return _SHELLS


def _head_unified_members(base: str) -> dict[str, list[str]]:
    """{unified id → its seed members} as of the BASELINE commit.

    The vanished final is described by the baseline, so its members must be
    resolved against the baseline's seed_unified, not the working tree's —
    the working tree may have renamed or dissolved that very class.
    """
    if base not in _HEAD_UNIFIED:
        out: dict[str, list[str]] = {}
        listing = subprocess.run(
            ["git", "ls-tree", "-r", "--name-only", base, "data/v2/seed_unified/"],
            capture_output=True, text=True, cwd=ROOT).stdout.split()
        lm = _legacy_map()
        for rel in listing:
            for uid, u in _coins(_git_show(base, rel)).items():
                out[lm.get(uid, uid)] = list(u.get("composed_of") or [])
        _HEAD_UNIFIED[base] = out
    return _HEAD_UNIFIED[base]


_DECLASSIFY_OK: set[str] | None = None


def _declassify_recorded() -> set[str]:
    """Seeds whose classification the curator removed on purpose.

    `_recorded_removals.yml` entries of `kind: declassify` — written only after
    the curator agreed in chat, like every other recorded removal. Keyed by
    SEED id (§9b)."""
    global _DECLASSIFY_OK
    if _DECLASSIFY_OK is None:
        out: set[str] = set()
        path = ROOT / RECORDED_REMOVALS_REL
        if path.exists():
            for e in _read_yaml(path).get("removals") or []:
                if e.get("kind") == "declassify" and e.get("seed"):
                    out.add(str(e["seed"]))
        _DECLASSIFY_OK = out
    return _DECLASSIFY_OK


def _seed_classification(finals: dict[str, dict[str, dict]],
                         unified: dict[str, list[str]]
                         ) -> dict[str, tuple[str, str, str | None]]:
    """{seed id → (entity, final id, fuss)} — where each SEED is rendered.

    `final.composed_of` names unified ids and, on older entries, seed ids
    directly (lib/v2_index.py); both are resolved. A composed_of id that is
    neither a unified id nor a seed (a stale or foundation id) may be keyed
    too; it is harmless — it either persists unchanged or vanishes, and a
    vanished key is skipped. Seed files are deliberately NOT read: doing so
    from git for the baseline quadrupled the gate's runtime (26 s → 99 s)."""
    out: dict[str, tuple[str, str, str | None]] = {}
    for ent, coins in finals.items():
        for fid, c in coins.items():
            for ref in c.get("composed_of") or []:
                for s in unified.get(ref, [ref]):
                    if not s.startswith("unified-"):
                        out[s] = (ent, fid, c.get("fuss"))
    return out


def _load_finals_unified(ref: str | None) -> tuple[dict, dict]:
    """({entity → {final id → coin}}, {unified id → member ids}) at `ref`
    (None = the working tree)."""
    finals: dict[str, dict[str, dict]] = {}
    unified: dict[str, list[str]] = {}
    if ref is None:
        for p in sorted((ROOT / FINAL_REL).glob("*.yml")):
            finals[p.stem] = (_LOADED_FINALS.get((None, p.stem))
                              or _coins(_read_yaml(p)))
        for p in sorted((ROOT / "data/v2/seed_unified").glob("*.yml")):
            for uid, u in _coins(_read_yaml(p)).items():
                unified[uid] = list(u.get("composed_of") or [])
        return finals, unified
    def ls(d):
        return subprocess.run(["git", "ls-tree", "-r", "--name-only", ref, d],
                              capture_output=True, text=True, cwd=ROOT).stdout.split()
    for rel in ls(FINAL_REL + "/"):
        finals[Path(rel).stem] = (_LOADED_FINALS.get((ref, Path(rel).stem))
                                  or _coins(_git_show(ref, rel)))
    unified = _head_unified_members(ref)
    return finals, unified



def seed_declassifications(base: str, entities: list[str]) -> list[str]:
    """Seeds that sat in a CLASSIFIED final at `base` and sit in a
    seed_unsorted final now.

    The per-coin checks key on final ids, and a final id is not stable (§9b):
    a class renamed by a new member, a Hede page split into sub-letters
    (`nc5h30` → `nc5h30a`), a fragment split off its host — each leaves the old
    final either gone (DEMOTED IN MOVE catches that) or still present as a
    classified shell beside a NEW seed_unsorted row, which every id-keyed check
    reads as a gain. Measured on history 2026-10-09: the 202a5c1 Hede re-seed
    left twelve such pairs and passed this gate; the type rendered twice, once
    classified with no members, once unsorted with all of them. Keyed by seed,
    the one stable handle, the case is a plain loss.

    Excused: seeds recorded as `kind: declassify` (curator-agreed), seeds a
    curator exclusion names, and seeds no final carries any more (thinning,
    exclusion — the coin-level checks own those)."""
    h_fin, h_uni = _load_finals_unified(base)
    c_fin, c_uni = _load_finals_unified(None)
    excluded: set[str] = set()
    for ent in set(h_fin) | set(c_fin):
        excluded |= _excluded_ids(ent)
    return declassified(_seed_classification(h_fin, h_uni),
                        _seed_classification(c_fin, c_uni),
                        _declassify_recorded() | excluded, entities)


def seed_orphans(base: str, entities: list[str]) -> list[str]:
    """Seeds that sat in a final at `base`, are still members of a
    seed_unified class now, and sit in NO final now.

    The coin-level checks key on final ids and count a final that vanished
    under a curator exclusion as «excluded». That hides one trap: absorb folds
    a live class into a seedless pre-V2 foundation FIRST, and excluding the
    foundation then drops the live class with it (2026-11-07, Hede 6 into
    km-733-chr-v-1842 — every seed of the coin left the render and the gate
    reported «no losses»). Keyed by seed, that is a plain loss.

    Excused: a seed an exclusion names, or whose current class has a member an
    exclusion names (the curator removed that coin on purpose). A seed in no
    seed_unified class left the corpus (builder filter, scope rule) — the
    coin-level checks own those."""
    h_fin, h_uni = _load_finals_unified(base)
    c_fin, c_uni = _load_finals_unified(None)
    excluded: set[str] = set()
    for ent in set(h_fin) | set(c_fin):
        excluded |= _excluded_ids(ent)
    return orphaned(_seed_classification(h_fin, h_uni),
                    _seed_classification(c_fin, c_uni), c_uni, excluded, entities)


def orphaned(was: dict, now: dict, unified_now: dict[str, list[str]],
             excluded: set[str], entities: list[str] | None = None) -> list[str]:
    """The comparison behind `seed_orphans`, kept pure for tests.
    `was` / `now`: {seed → (entity, final id, fuss)}; `unified_now`:
    {unified id → member seeds} of the working tree."""
    class_of: dict[str, str] = {}
    for uid, members in unified_now.items():
        for m in members:
            class_of[m] = uid
    hits: dict[tuple, list[str]] = {}
    for s, (ent, fid, fuss) in was.items():
        if s in now or s not in class_of or s in excluded:
            continue
        if set(unified_now.get(class_of[s], [])) & excluded:
            continue
        if entities and ent not in entities:
            continue
        hits.setdefault((ent, fid, fuss, class_of[s]), []).append(s)
    return [f"[{ent}] SEED ORPHANED  seed(s) {', '.join(sorted(v)[:4])}"
            f"{' …' if len(v) > 4 else ''} of {fid} ({fuss!r}) are in class {uid} "
            f"but in no final"
            for (ent, fid, fuss, uid), v in sorted(hits.items())]


def declassified(was: dict, now: dict, excused: set[str],
                 entities: list[str] | None = None) -> list[str]:
    """The comparison behind `seed_declassifications`, kept pure for tests.
    `was` / `now`: {seed → (entity, final id, fuss)}."""
    hits: dict[tuple, list[str]] = {}
    for s, (ent, fid, fuss) in was.items():
        if fuss in (None, "seed_unsorted") or s in excused or s not in now:
            continue
        n_ent, n_fid, n_fuss = now[s]
        if n_fuss != "seed_unsorted":
            continue
        if entities and ent not in entities and n_ent not in entities:
            continue
        hits.setdefault((n_ent, n_fid, ent, fid, fuss), []).append(s)
    return [f"[{n_ent}] SEED DECLASSIFIED  {n_fid} is seed_unsorted, but its seed(s) "
            f"{', '.join(sorted(v)[:4])}{' …' if len(v) > 4 else ''} were in {fid} "
            f"[{ent}] as {fuss!r}"
            for (n_ent, n_fid, ent, fid, fuss), v in sorted(hits.items())]


_THINNED_REPS: dict[str, list[str]] | None = None


def _thinned_reps() -> dict[str, list[str]]:
    """{thinned-away seed id → [representative seed ids whose `_thinned_from`
    lists it]} over the working tree's seeds. Cached per process."""
    global _THINNED_REPS
    if _THINNED_REPS is None:
        out: dict[str, list[str]] = {}
        for sf in sorted((ROOT / "data/v2/seed").glob("*/*.yml")):
            for c in (_read_yaml(sf).get("coins") or []):
                for dead in c.get("_thinned_from") or []:
                    out.setdefault(dead, []).append(c.get("id"))
        _THINNED_REPS = out
    return _THINNED_REPS


_GLOBAL_URLS: dict[str, tuple[str, str]] | None = None


def _global_url_carriers(exclude_entity: str) -> dict[str, tuple[str, str]]:
    """{source url → (entity, final id)} over the CURRENT finals of every
    entity other than `exclude_entity`. Cached; parsed through _read_yaml."""
    global _GLOBAL_URLS
    if _GLOBAL_URLS is None:
        idx: dict[str, tuple[str, str]] = {}
        for path in sorted((ROOT / FINAL_REL).glob("*.yml")):
            for fid, coin in _coins(_read_yaml(path)).items():
                for u in _urls(coin):
                    idx.setdefault(u, (path.stem, fid))
        _GLOBAL_URLS = idx
    return {u: v for u, v in _GLOBAL_URLS.items() if v[0] != exclude_entity}


def _coin_home_index() -> dict[str, tuple[str, str]]:
    """{id seen in some final → (entity, that final's id)} across EVERY entity.

    `_relocation_attestation_index` answers the same question one layer down —
    "is this VALUE still attested somewhere the relocation mechanism could have
    put it?" — but only for coins moved by a declared `_cross_entity.yml`
    decision. A coin can also cross the boundary without any decision at all:
    `issuing_entity` is derived from the mint, so the moment a mint the
    pipeline could not read becomes readable, the classifier routes the coin to
    a different entity and its final is written to a different file. From this
    file's per-entity vantage the coin simply vanishes — the exact wording the
    `_relocated_ids` docstring already uses — while globally it is alive, whole,
    and better placed than before.

    Observed 2026-08-21: making `Kongsborg` resolve to Kongsberg moved 118
    seeds from danish_realm to danish_norway, where 50 of them stopped being
    `seed_unsorted` and merged into their Hede types. The gate reported 65
    coins gone and hard-blocked the commit that improved them.

    Indexes both a final's own id and every id in its `composed_of`, because
    the vanished side is keyed by a unified id while the survivor may name it
    as a member. This is an IDENTITY test, not a value test: a coin that is
    genuinely gone appears in no final anywhere, so unlike a value-based
    excuse this one cannot launder a real loss.
    """
    global _ELSEWHERE_COINS
    if _ELSEWHERE_COINS is None:
        idx: dict[str, tuple[str, str]] = {}
        # A final's `composed_of` names UNIFIED ids, so the index has to walk
        # one layer further to reach the seed ids — the only stable handle
        # (§9b). Without that step a coin whose seed joined a DIFFERENT class
        # in the new entity is invisible here: the old unified id is gone and
        # the new final never mentions it.
        unified: dict[str, list[str]] = {}
        for path in sorted((ROOT / "data/v2/seed_unified").glob("*.yml")):
            for uid, u in _coins(_read_yaml(path)).items():
                unified[uid] = list(u.get("composed_of") or [])
        for path in sorted((ROOT / FINAL_REL).glob("*.yml")):
            ent = path.stem
            for cid, coin in _coins(_read_yaml(path)).items():
                idx.setdefault(cid, (ent, cid))
                _ELSEWHERE_FUSS[(ent, cid)] = coin.get("fuss")
                for m in (coin.get("composed_of") or [cid]):
                    idx.setdefault(m, (ent, cid))
                    for seed in unified.get(m, []):
                        idx.setdefault(seed, (ent, cid))
        _ELSEWHERE_COINS = idx
    return _ELSEWHERE_COINS


def _attestation_index(coins: dict[str, dict]) -> dict[str, set[str]]:
    """Every value the entity still attests, per comparison dimension.

    A re-flow moves MEMBERS between classes, and a member takes its readings
    with it: when a seed leaves `unified-kmk-131360` for another class, that
    class's `year_ranges` shrink and the destination's grow. Judged per coin
    that reads as a loss; judged across the entity nothing was lost at all.
    Since the members that move live a layer below `final` (inside a
    seed_unified class that can shrink while the final's own `composed_of` is
    unchanged), the final layer cannot attribute the move to a destination —
    so retention is measured entity-wide, which is the question the gate
    actually asks: is anything no longer attested anywhere?
    """
    idx: dict[str, set[str]] = {f: set() for f in LIST_FIELDS}
    idx["catalog"] = set()
    idx["catalog_bare"] = set()
    idx["source_urls"] = set()
    for coin in coins.values():
        for f in LIST_FIELDS:
            if f == "year_ranges":
                idx[f] |= _covered_years(coin.get(f))
            else:
                idx[f] |= {_key(x) for x in _as_list(coin.get(f))}
        for reg, vals in _catalog_registers(coin).items():
            idx["catalog"] |= {f"{reg}={v}" for v in vals}
            idx["catalog_bare"] |= {f"{reg}={_EDITION_PREFIX.sub('', str(v))}" for v in vals}
        # A number moved into a curation mark (Coin.catalog_alts) is still
        # shown and still attested — marked, not lost.
        for alt in _as_list(coin.get("catalog_alts")):
            if isinstance(alt, dict) and alt.get("register") and alt.get("value"):
                v = _catalog_key(alt["value"])
                idx["catalog"].add(f"{alt['register']}={v}")
                idx["catalog_bare"].add(f"{alt['register']}={_EDITION_PREFIX.sub('', str(v))}")
        idx["source_urls"] |= {s["url"] for s in _as_list(coin.get("sources"))
                               if isinstance(s, dict) and s.get("url")}
    return idx


# Davenport's numbers carry their volume as a prefix in some sources («EC II
# 3534») and not in others («3534»). When two members merge and the catalogue
# de-duplicates to the prefixed form, the bare form is the same index, not a
# lost one (2026-10-17).
# 2026-11-07: every Davenport series, not EC alone — a bare «2414» beside
# «GT II 2414», «5457» beside «CCT 5457 A» are promoted to the series form by
# catalog_codes._promote_bare_dav and are the same index.
_EDITION_PREFIX = re.compile(
    r"^(?:ECT|EC|GT|ST|CCT|SG|Lg|BrSL|AAO)\s+(?:[IVX]+\s+)?", re.IGNORECASE)


def compare_coins(entity: str, head: dict[str, dict], cur: dict[str, dict],
                  excluded: set[str] | frozenset = frozenset(),
                  retracted: dict[str, set[str]] | None = None,
                  elsewhere: dict[str, set[str]] | None = None,
                  head_members: dict[str, list[str]] | None = None) -> dict:
    """Classify every difference between two {id: coin} maps as gain or loss.

    Split out from the loading so the classification — the part with judgement
    in it — is directly testable without a git tree or a filesystem.

    `excluded` carries the curator's exclusion ids for this entity; a coin that
    vanished because one of them names it is a recorded decision, not a loss.
    `retracted` carries {register: values} the parser withdrew and a heal then
    removed — same idea, one level down: a recorded removal INSIDE a coin.
    `elsewhere` carries what the cross-entity relocation TARGETS attest, so a
    value that left this entity by the one mechanism that moves coins between
    entity files is not reported as lost (see _relocation_attestation_index).
    """
    retracted = retracted or {}
    losses: list[str] = []
    dropped: list[str] = []
    retractions: list[str] = []
    gains: list[str] = []
    changed: dict[str, dict] = {}
    changes: list[str] = []
    moved_only = 0
    attested = _attestation_index(cur)
    entity_thinned = {_key(e) for x in cur.values()
                      for e in _as_list(x.get("_weights_thinned"))}
    for f, vals in (elsewhere or {}).items():
        attested.setdefault(f, set()).update(vals)

    # {seed or class id → the current final that holds it}; a seed is found
    # directly in a final's composed_of or through its live seed_unified class.
    _final_of: dict[str, str] = {}
    for _fid, _c in cur.items():
        for _m in (_fid, *(_c.get("composed_of") or [])):
            _final_of.setdefault(str(_m), _fid)

    def _specimen_home(seed: str) -> str | None:
        if seed in _final_of:
            return _final_of[seed]
        cls = _seed_class_map().get(seed)
        return _final_of.get(cls) if cls else None

    # --- coins that vanished -------------------------------------------------
    # A vanished coin is fine ONLY if a survivor absorbed it: either it is named
    # in a survivor's composed_of, or a survivor carries all of its source URLs.
    # That is exactly the dedup_final_foundations fold, and exactly what makes a
    # deliberate dedup distinguishable from data quietly falling on the floor.
    def _declassified(fid: str, coin: dict) -> bool:
        # A curator-agreed declassify (`kind: declassify`, keyed by seed)
        # excuses a demotion that happens in a move too — same ledger and seed
        # expansion as the in-place DEMOTED check below.
        seeds_here = [fid, *(coin.get("composed_of") or [])]
        seeds_here += [x for m in list(seeds_here)
                       for x in (head_members or {}).get(m, [])]
        seeds_here += [_head_seed(x) for x in list(seeds_here)
                       if _head_seed(x) != x]
        return bool(set(seeds_here) & _declassify_recorded())

    for cid in sorted(set(head) - set(cur)):
        was = head[cid]
        # A curator exclusion removes the coin ON PURPOSE, with a recorded
        # reason, and nothing absorbs it. Match on the vanished id itself or on
        # any of its members, since an exclusion names a SEED id (§9b) while the
        # final that disappears is keyed by its unified id.
        # The class id itself may have been re-minted by the run (c-c0bc2687 →
        # c-c0bc2687-2 when the excluded seed is isolated, 2026-11-06), so the
        # seed_unified bridge in _excluded_ids misses it: also match the head
        # seed the vanished class stands for.
        hit = ({cid, _head_seed(cid)} | set(was.get("composed_of") or [])) & set(excluded)
        if hit:
            dropped.append(f"{cid} ({was.get('nominal')} {was.get('year_label')}) "
                           f"— curator exclusion: {', '.join(sorted(hit))}")
            continue
        # An empty duplicate the curator let go (`kind: empty_duplicate`, keyed
        # by FINAL id, 2026-10-23): a memberless V1 foundation whose every
        # value lives on its hosts. Excused only while every host is a final.
        # A source's scope rule kept every seed of this coin out of the corpus
        # (`data/v2/_scope_dropped/`): the coin goes with them, on purpose.
        _sd = (_SCOPE_IDX or {}).get("seeds") or set()
        _probe = [cid, *(was.get("composed_of") or [])]
        _members = {x for m in _probe for x in (head_members or {}).get(m, [])} or (
            set(_probe) - {cid})
        if _sd and _members and _members <= _sd:
            dropped.append(f"{cid} ({was.get('nominal')} {was.get('year_label')}) "
                           f"— source scope rule (all {len(_members)} seed(s) dropped)")
            continue
        # The same, for a final whose seeds were already gone at `base` (a
        # self-referential composed_of): every source is a KMM object the scope
        # rule dropped — absorb's `_is_scope_dropped_final` (curator 2026-11-06).
        _kmm_sd = (_SCOPE_IDX or {}).get("kmm") or set()
        _srcs = [s or {} for s in (was.get("sources") or [])]
        _objs = [re.search(r"/KMM/object/(\d+)", str(s.get("url") or ""))
                 or (None if s.get("url") else
                     re.match(r"\s*KMM\s+(\d+)\b", str(s.get("ref") or "")))
                 for s in _srcs]
        if _kmm_sd and _srcs and all(o and o.group(1) in _kmm_sd for o in _objs):
            dropped.append(f"{cid} ({was.get('nominal')} {was.get('year_label')}) "
                           f"— source scope rule (every source a dropped KMM record)")
            continue
        _ed_hosts = _empty_duplicate_removals().get(cid)
        if _ed_hosts:
            _home = _coin_home_index()
            if all(h in _home for h in _ed_hosts):
                dropped.append(f"{cid} ({was.get('nominal')} {was.get('year_label')}) "
                               f"— empty duplicate, curator decision; lives in {', '.join(_ed_hosts)}")
                continue
        # A cross-entity merge moves the coin to another entity's final. It is
        # gone from THIS file and alive in that one; per-entity differencing
        # cannot see the survivor, so consult the decision that moved it.
        moved = ({cid} | set(was.get("composed_of") or [])) & _relocated_ids(entity)
        if moved:
            _home = _coin_home_index()
            _host = next((_home[m] for m in sorted(moved) if m in _home), None)
            if (_host and _demoted_in_move(was, _ELSEWHERE_FUSS.get(_host))
                    and not _declassified(cid, was)):
                losses.append(f"DEMOTED IN MOVE  {cid}.fuss: {was.get('fuss')!r} → "
                              f"seed_unsorted as {_host[1]} [{_host[0]}] (cross-entity merge)")
                continue
            dropped.append(f"{cid} ({was.get('nominal')} {was.get('year_label')}) "
                           f"— cross-entity merge: {', '.join(sorted(moved))}")
            continue
        # A §9a thinning dropped the seed this final was standing on. Recorded
        # in `_recorded_removals.yml` with the surviving bucket members, since
        # the drop is invisible here: the final simply has nothing left to
        # stand on.
        thinned, _ = _recorded_removals()
        probe_seeds = [cid, *(was.get("composed_of") or [])]
        probe_seeds += [x for m in list(probe_seeds)
                        for x in (head_members or {}).get(m, [])]
        thin_hit = sorted(set(probe_seeds) & thinned)
        if thin_hit:
            dropped.append(f"{cid} ({was.get('nominal')} {was.get('year_label')}) "
                           f"— §9a thinning: {', '.join(thin_hit)}")
            continue
        # A superseded shell the curator folded by decision (`kind: shell`,
        # keyed by the shell's head seed): its specimen lives in another class.
        # Excused only while the specimen still lives in ANOTHER final: a
        # removal keyed by head seed must not hide the record's own final.
        _home = _coin_home_index()
        _shell_hit = sorted(s for s in {_head_seed(p) for p in probe_seeds}
                            & _shell_removals()
                            if s in _home and _home[s][1] != cid)
        if _shell_hit:
            dropped.append(f"{cid} ({was.get('nominal')} {was.get('year_label')}) "
                           f"— shell folded by curator decision: {', '.join(_shell_hit)}")
            continue
        # Routing-driven relocation: the coin left this entity because its
        # derived `issuing_entity` changed, with no decision file to consult.
        # Same phenomenon as the cross-entity merge above, different trigger.
        home = _coin_home_index()
        probes = [cid, *(was.get("composed_of") or [])]
        probes += [s for m in list(probes)
                   for s in (head_members or {}).get(m, [])]
        elsewhere_hit = next(
            ((m, home[m]) for m in probes
             if m in home and home[m][0] != entity), None)
        # Superseded shell: a final keyed `unified-<seed>` whose seed now sits
        # in ANOTHER final (any entity, this one included) — absorb drops such
        # shells since 2026-09-28. Its identity survives through the seed id,
        # the one stable handle (§9b), so this is still an identity test.
        if elsewhere_hit is None and _head_seed(cid) != cid:
            _seed = _head_seed(cid)
            if _seed in home and home[_seed][1] != cid:
                elsewhere_hit = (_seed, home[_seed])
            elif _seed not in home:
                # §9a thinning folded the seed into a representative whose
                # `_thinned_from` lists it — the same identity, one hop on
                # (absorb's `_superseding_class` follows it since 2026-10-21).
                _rep = next((r for r in _thinned_reps().get(_seed, [])
                             if r in home and home[r][1] != cid), None)
                if _rep:
                    elsewhere_hit = (_rep, home[_rep])
        if elsewhere_hit is not None:
            member, (ent, host) = elsewhere_hit
            _hf = (cur[host].get("fuss") if ent == entity and host in cur
                   else _ELSEWHERE_FUSS.get((ent, host)))
            if _demoted_in_move(was, _hf) and not _declassified(cid, was):
                losses.append(f"DEMOTED IN MOVE  {cid}.fuss: {was.get('fuss')!r} → "
                              f"seed_unsorted as {host} [{ent}]")
                continue
            dropped.append(f"{cid} ({was.get('nominal')} {was.get('year_label')}) "
                           f"— {'relocated to ' + ent if ent != entity else 'superseded in ' + ent} as {host}"
                           + (f" (via {member})" if member != cid else ""))
            continue
        absorbed_by = None
        for sid, sc in cur.items():
            if cid in (sc.get("composed_of") or []):
                absorbed_by = sid
                if _demoted_in_move(was, sc.get("fuss")) and not _declassified(cid, was):
                    losses.append(f"DEMOTED IN MOVE  {cid}.fuss: {was.get('fuss')!r} → "
                                  f"seed_unsorted as {sid} (folded)")
                    absorbed_by = "__demoted__"
                break
            u = _without_scope_dropped(_urls(was))
            if u and u <= _urls(sc):
                absorbed_by = sid
                break
        if absorbed_by is None:
            # REDISTRIBUTION. A merge decision can DISSOLVE a class rather than
            # fold it whole: when the seeds of a `unified-*` foundation join
            # different new classes, each survivor receives only its share, so
            # no single survivor is a superset and the two tests above both
            # miss. That is not data falling on the floor — every citation is
            # still cited, just by more than one coin. Accept it only when the
            # survivors COVER the URL set completely; any URL that no survivor
            # carries is a real loss and still reports.
            # (Observed 2026-08-02: unified-kmk-155180's 13 KMM citations split
            # 6/7 between km-x005-chr-iv-1620 and km-82-chr-iv-1640 after the
            # abstain fix legitimately unblocked the merges.)
            want = _without_scope_dropped(_urls(was))
            if want:
                carriers = sorted(
                    sid for sid, sc in cur.items() if want & _urls(sc)
                )
                covered: set[str] = set()
                for sid in carriers:
                    covered |= _urls(cur[sid]) & want
                if covered != want:
                    # A citation the vanished coin had ACCUMULATED from a member
                    # that has since moved to a coin in another entity is still
                    # cited there — redistribution across the entity boundary,
                    # not loss. (2026-10-09: the c7h28 24-Skilling shell kept
                    # ucoin tid 79089, whose seed now heads a danish_realm coin.)
                    elsewhere = _global_url_carriers(entity)
                    far = {u: elsewhere[u] for u in want - covered if u in elsewhere}
                    if far:
                        covered |= set(far)
                        carriers += sorted({f"{f} [{e}]" for e, f in far.values()})
                if covered == want:
                    absorbed_by = ", ".join(carriers)
        if absorbed_by == "__demoted__":
            continue
        if absorbed_by:
            gains.append(f"{cid} folded into {absorbed_by}")
        else:
            losses.append(f"COIN GONE  {cid} ({was.get('nominal')} {was.get('year_label')}) "
                          f"— no survivor lists it in composed_of and none carries its sources")

    for cid in sorted(set(cur) - set(head)):
        gains.append(f"{cid} new")

    # --- field-level ---------------------------------------------------------
    for cid in sorted(set(head) & set(cur)):
        h, c = head[cid], cur[cid]
        moved: dict[str, tuple] = {}

        for f in SCALAR_FIELDS:
            hv, cv = h.get(f), c.get(f)
            if _key(hv) == _key(cv):
                continue
            moved[f] = (hv, cv)
            if hv not in (None, "", []) and cv in (None, "", []):
                # A recorded field removal is the scalar twin of a parser
                # retraction: the value is gone on purpose and the ledger names
                # exactly which field of which seed it was.
                _, field_removals = _recorded_removals()
                seeds_here = [cid, *(c.get("composed_of") or [])]
                seeds_here += [x for m in list(seeds_here)
                               for x in (head_members or {}).get(m, [])]
                if set(seeds_here) & field_removals.get(f, set()):
                    retractions.append(f"{cid}.{f}: {hv!r} (recorded removal)")
                    continue
                if _SCOPE_IDX and f"{f}={_key(hv)}" in _SCOPE_IDX["scalars"] and (
                        set(seeds_here) & _SCOPE_IDX["seeds"]):
                    retractions.append(f"{cid}.{f}: {hv!r} (source scope rule)")
                    continue
                losses.append(f"FIELD EMPTIED  {cid}.{f}: {hv!r} → empty")
            elif f in ("fuss", "phase") and cv == "seed_unsorted":
                # A curator-agreed declassify (`kind: declassify`, keyed by
                # seed) excuses the demotion of the final that carries it —
                # the same ledger the seed-keyed SEED DECLASSIFIED pass reads.
                seeds_here = [cid, *(c.get("composed_of") or [])]
                seeds_here += [x for m in list(seeds_here)
                               for x in (head_members or {}).get(m, [])]
                seeds_here += [_head_seed(s) for s in list(seeds_here)
                               if _head_seed(s) != s]
                if set(seeds_here) & _declassify_recorded():
                    retractions.append(f"{cid}.{f}: {hv!r} → seed_unsorted (recorded declassify)")
                    continue
                losses.append(f"DEMOTED  {cid}.{f}: {hv!r} → seed_unsorted")

        for f in LIST_FIELDS:
            if f == "year_ranges":
                # Compare COVERED YEARS, not range tuples. The merger unions and
                # de-overlaps ranges across members (D19), so [1813,1813] joining
                # a class that also attests 1814-1815 legitimately re-shapes into
                # [1813,1815]: the tuple is gone, the year is not. Only a year
                # that nothing attests any more is a loss.
                hl = _covered_years(h.get(f))
                cl = _covered_years(c.get(f))
            else:
                hl = {_key(x) for x in _as_list(h.get(f))}
                cl = {_key(x) for x in _as_list(c.get(f))}
            if hl == cl:
                continue
            if f == "year_ranges" and _is_span_refinement(h.get(f), c.get(f)):
                # A single COARSE span replaced by a discrete enumeration inside
                # the same envelope is the accumulation principle working as
                # designed («the richer breakdown wins», CLAUDE.md
                # §Data-accumulation): ucoin publishes «1727-1758», NGC's date
                # table publishes the actual 1727/1728/1729/1733/1758. The
                # covered-years set shrinks because the coarse span IMPLIED
                # years nobody ever struck — dropping those is a gain in
                # precision, not a loss of attestation.
                # Deliberately narrow: only fires when the old side was ONE
                # range, the new side has strictly more, every new range sits
                # inside the old one, and the outer envelope is identical. A
                # shrink of an already-discrete list is untouched and still
                # reported.
                continue
            moved[f] = (len(hl), len(cl))
            dropped = hl - cl
            if dropped:
                if f == "year_ranges":
                    modified: set[str] = set()
                else:
                    # An entry whose identity is still here in the same number
                    # only had its VALUE corrected — a modification, not a loss.
                    hi = Counter(_ident(f, x) for x in _as_list(h.get(f)))
                    ci = Counter(_ident(f, x) for x in _as_list(c.get(f)))
                    ident_of = {_key(x): _ident(f, x) for x in _as_list(h.get(f))}
                    modified = {k for k in dropped
                                if ci[ident_of.get(k, k)] >= hi[ident_of.get(k, k)]}
                    for k in sorted(modified):
                        changes.append(
                            f"{cid}.{f}: value changed under {ident_of.get(k, k)[:60]}")
                gone = (dropped - modified) - attested[f]
                # A reading tagged with its specimen (`specimen: <seed>`, set by
                # the merger only when one source gives SEVERAL readings to a
                # class) whose tag went away: the seed left for another final,
                # or the source now gives this class a single reading and the
                # tag is dropped. Value-only attestation cannot see it (the tag
                # is part of the key). Excused only when the final that holds
                # the seed NOW (this one or another of the entity) shows the same
                # source with the same value. A seed in no final, a changed
                # value, another source, or a reading gone from the seed's own
                # final still block (curator 2026-11-09, Hede 93 / 96 split).
                if gone and f != "sources":
                    hd = {_key(x): x for x in _as_list(h.get(f))}
                    carried = set()
                    for k in gone:
                        x = hd.get(k)
                        if not (isinstance(x, dict) and x.get("specimen")):
                            continue
                        home = _specimen_home(str(x["specimen"]))
                        if not home:
                            continue
                        if any(isinstance(y, dict) and y.get("source") == x.get("source")
                               and y.get("value") == x.get("value")
                               for y in _as_list(cur[home].get(f))):
                            carried.add(k)
                            changes.append(f"{cid}.{f}: {x.get('source')} {x.get('value')} "
                                           f"of {x['specimen']} now untagged on {home}")
                    gone -= carried
                # A source whose URL another coin still cites moved with its
                # member and was de-duplicated there under that coin's label
                # (one danskmoent page, «Hede c4h79C» vs «Hede c4h79A»).
                if f == "sources":
                    keep_urls = attested["source_urls"]
                    gone = {k for k in gone
                            if not any(isinstance(x, dict) and x.get("url") in keep_urls
                                       and _key(x) == k for x in _as_list(h.get(f)))}
                    # A museum specimen's citation (KMM / IKMK object) moved to
                    # the final its seed now sits in, which may be another
                    # entity (absorb's foreign-specimen-citation prune,
                    # 2026-11-07): still cited there, not lost.
                    if gone:
                        far = _global_url_carriers(entity)
                        gone = {k for k in gone
                                if not any(isinstance(x, dict) and _key(x) == k
                                           and re.search(r"/KMM/object/|ikmk\.smb\.museum/object",
                                                         str(x.get("url") or ""))
                                           and x.get("url") in far
                                           for x in _as_list(h.get(f)))}
                # A reading the parser REFUSED is a recorded removal, not a
                # loss. This is the measurement-list twin of the catalog branch
                # below: a source-sanity gate (parse_ngc.sift_fineness) declines
                # a value the source printed but that cannot be what it claims,
                # the ledger records exactly which value of exactly which field
                # on exactly which seed, and only that one is excused. Anything
                # else in the same shrink still blocks — a ledger entry can
                # never become a blanket amnesty for the coin or the field.
                excused = gone & retracted.get(f, set())
                if excused:
                    retractions.extend(
                        f"{cid}.{f}: {v[:70]} (parser retraction)"
                        for v in sorted(excused))
                    gone -= excused
                # Same ledger discipline, one field over: §9a keeps min /
                # middle / max of a coin's readings per source, and
                # thin_final_weight_lists now records each reading it removed
                # on the coin itself. Excuse EXACTLY those, value by value —
                # a list that also lost a reading the thinner never touched
                # still blocks, and a coin carrying the marker gets no blanket
                # amnesty for its other fields. Before the marker existed this
                # gate could not tell a §9a trim from a real loss and
                # hard-blocked the correct one (unified-kmk-714790, 2026-09-21).
                thinned = {_key(e) for e in _as_list(c.get("_weights_thinned"))}
                # A reading that LEFT this coin with its specimen and was
                # §9a-trimmed in the coin it joined is recorded there, on that
                # coin's own `_weights_thinned` — the same ledger, one coin
                # over. Excuse exactly those values (2026-10-16: KMM specimens
                # that gained a year moved from an undated class into a dated
                # one whose envelope kept min / middle / max).
                trimmed_elsewhere = gone & entity_thinned - thinned
                if trimmed_elsewhere:
                    retractions.extend(
                        f"{cid}.{f}: {v[:70]} (§9a envelope trim in the coin it moved to)"
                        for v in sorted(trimmed_elsewhere))
                    gone -= trimmed_elsewhere
                if thinned:
                    trimmed = gone & thinned
                    if trimmed:
                        retractions.extend(
                            f"{cid}.{f}: {v[:70]} (§9a envelope trim)"
                            for v in sorted(trimmed))
                        gone -= trimmed
                if gone and _SCOPE_IDX and f in _SCOPE_IDX["lists"]:
                    _sg = gone & _SCOPE_IDX["lists"][f]
                    if _sg:
                        retractions.extend(f"{cid}.{f}: {v[:70]} (source scope rule)"
                                           for v in sorted(_sg))
                        gone -= _sg
                if gone and _SCOPE_IDX and f == "year_ranges":
                    _sg = gone & _SCOPE_IDX["years"]
                    if _sg:
                        retractions.append(f"{cid}.{f}: {len(_sg)} year(s) (source scope rule)")
                        gone -= _sg
                if gone and f == "sources":
                    _mx = _member_excluded_kmm_any() | ((_SCOPE_IDX or {}).get("kmm") or set())
                    if _mx:
                        # A KMM citation may carry no url, only its label
                        # «KMM <n> (Inv. …)» (c-48545e33, KMM 403023).
                        member_gone = {v for v in gone
                                       if any(f"/KMM/object/{n}\"" in v
                                              or f"\"KMM {n} (" in v for n in _mx)}
                        if member_gone:
                            retractions.extend(
                                f"{cid}.{f}: {v[:70]} (member exclusion)"
                                for v in sorted(member_gone))
                            gone -= member_gone
                if gone:
                    # The same decision for a record of any other source: the
                    # isolated record's own citation and its own readings
                    # leave the class with it (ucoin stubs, 2026-11-20).
                    _mr = _member_excluded_records()
                    _hd = {_key(x): x for x in _as_list(h.get(f))}
                    member_gone = set()
                    for k in gone:
                        x = _hd.get(k)
                        if not isinstance(x, dict):
                            continue
                        if f == "sources":
                            if x.get("url") in _mr["urls"]:
                                member_gone.add(k)
                        elif x.get("specimen"):
                            if x["specimen"] in _mr["seeds"]:
                                member_gone.add(k)
                        elif (f, x.get("source"), x.get("value")) in _mr["readings"]:
                            member_gone.add(k)
                    if member_gone:
                        retractions.extend(
                            f"{cid}.{f}: {v[:70]} (member exclusion)"
                            for v in sorted(member_gone))
                        gone -= member_gone
                if gone:
                    losses.append(f"LIST SHRANK  {cid}.{f}: lost {len(gone)} "
                                  f"({sorted(gone)[0][:70]}…)")
                elif dropped - modified:
                    moved_only += 1

        hcat, ccat = _catalog_registers(h), _catalog_registers(c)
        for reg in sorted(set(hcat) | set(ccat)):
            hv, cv = hcat.get(reg, set()), ccat.get(reg, set())
            if hv == cv:
                continue
            moved.setdefault("catalog", []).append(reg)
            dropped = hv - cv
            if dropped:
                # A truncated index replaced by the RANGE the source actually
                # prints is a refinement, not a loss: «MB 569» becomes «MB
                # 569-570», «Lange 759» becomes «759-762». The old value is the
                # head of the new one and is strictly contained in it. Same
                # reasoning as `_is_span_refinement` above for year_ranges — a
                # coarse value replaced by a more exact one inside the same
                # envelope is the accumulation principle working, and it must
                # not read as a shrink.
                #
                # Deliberately narrow: only a value that is the literal head of
                # a NEW value in the SAME register, separated by «-». A value
                # that merely disappears, or is a substring somewhere in the
                # middle, still blocks.
                _refined = {v for v in dropped
                            if any(n.startswith(f"{v}-") for n in (cv - hv))}
                dropped = dropped - _refined
                if _refined:
                    changes.extend(
                        f"{cid}.catalog.{reg}: {v} refined to the printed range"
                        for v in sorted(_refined))
                if not dropped:
                    continue
                gone = {v for v in dropped if f"{reg}={v}" not in attested["catalog"]
                        and f"{reg}={_EDITION_PREFIX.sub('', str(v))}"
                        not in attested["catalog_bare"]}
                # One of several numbers a source left open («Galster 20/23»),
                # shown «(?)» until another of them was attested: settled, not
                # lost (seed_merge.query_settled; the seed keeps the mark).
                _now = attested_catalog(c).get(reg)
                _now = [x for x in (_now if isinstance(_now, list) else [_now]) if x]
                _open = {_catalog_key(u["value"]) for u in _as_list(h.get("catalog_unverified"))
                         if u.get("register") == reg and query_settled(u, _now)}
                if gone & _open:
                    changes.extend(f"{cid}.catalog.{reg}: open number {v} settled"
                                   for v in sorted(gone & _open))
                    gone -= _open
                # A value the parser retracted is a recorded removal, not a
                # loss — but ONLY that value of ONLY that register. Anything
                # else in the same shrink still blocks, so a ledger entry can
                # never turn into a blanket amnesty for the coin.
                excused = {v for v in gone if v.upper() in
                           {x.upper() for x in retracted.get(reg, set())}}
                if excused:
                    retractions.extend(
                        f"{cid}.catalog.{reg}: {v} (parser retraction)"
                        for v in sorted(excused))
                    gone -= excused
                if gone and _SCOPE_IDX:
                    _sg = {v for v in gone if f"{reg}={v}" in _SCOPE_IDX["catalog"]}
                    if _sg:
                        retractions.extend(f"{cid}.catalog.{reg}: {v} (source scope rule)"
                                           for v in sorted(_sg))
                        gone -= _sg
                if gone:
                    losses.append(
                        f"CATALOG SHRANK  {cid}.catalog.{reg}: lost {sorted(gone)}")
                else:
                    moved_only += 1

        if moved:
            changed[cid] = moved

    return {
        "entity": entity, "head": len(head), "cur": len(cur),
        "changed": changed, "losses": losses, "gains": gains,
        "moved": moved_only, "changes": changes, "dropped": dropped,
        "retractions": retractions,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--entity", help="single entity (default: every final yaml)")
    ap.add_argument("--base", default="HEAD", help="baseline git ref (default: HEAD)")
    ap.add_argument("--verbose", action="store_true", help="list every changed coin")
    args = ap.parse_args()

    final_dir = ROOT / FINAL_REL
    entities = ([args.entity] if args.entity
                else sorted(p.stem for p in final_dir.glob("*.yml")))

    total_loss: list[str] = []
    total_dropped: list[str] = []
    total_retractions: list[str] = []
    total_changed = total_gain = total_moved = 0
    total_changes: list[str] = []
    print(f"===== verify_reflow — working tree vs {args.base} =====\n")

    for ent in entities:
        r = compare_entity(ent, args.base)
        if not (r["changed"] or r["losses"] or r["gains"] or r.get("dropped")):
            continue
        total_changed += len(r["changed"])
        total_gain += len(r["gains"])
        total_loss += [f"[{ent}] {m}" for m in r["losses"]]
        total_dropped += [f"[{ent}] {m}" for m in r.get("dropped") or []]
        total_retractions += [f"[{ent}] {m}" for m in r.get("retractions") or []]
        total_moved += r["moved"]
        total_changes += [f"[{ent}] {m}" for m in r.get("changes") or []]
        flag = "✗" if r["losses"] else "✓"
        print(f"{flag} {ent:38} coins {r['head']} → {r['cur']}   "
              f"changed {len(r['changed'])}   gains {len(r['gains'])}   "
              f"losses {len(r['losses'])}"
              + (f"   excluded {len(r['dropped'])}" if r.get("dropped") else "")
              + (f"   moved {r['moved']}" if r["moved"] else ""))
        if args.verbose:
            for cid, moved in r["changed"].items():
                print(f"      {cid}: {', '.join(sorted(moved))}")
            for g in r["gains"]:
                print(f"      + {g}")

    declass = seed_declassifications(args.base, [args.entity] if args.entity else [])
    total_loss += declass
    if declass:
        print(f"\n✗ seed-level: {len(declass)} class(es) hold seeds that were "
              f"classified at {args.base} and are seed_unsorted now")
    orphans = seed_orphans(args.base, [args.entity] if args.entity else [])
    total_loss += orphans
    if orphans:
        print(f"\n✗ seed-level: {len(orphans)} group(s) of seeds were in a final at "
              f"{args.base} and are in no final now")

    print(f"\nchanged coins: {total_changed}   gains: {total_gain}   "
          f"losses: {len(total_loss)}   moved: {total_moved}")
    if total_moved:
        print("  (moved = a value that left one coin and is still attested by "
              "another — a member changed class, not a loss)")

    if total_retractions:
        # Deliberate, recorded removals INSIDE a coin — printed so the gate
        # still shows what left, without failing on it.
        print(f"\n----- PARSER RETRACTIONS ({len(total_retractions)}) — not losses -----")
        for m in total_retractions:
            print(f"  {m}")

    if total_dropped:
        # Deliberate removals, printed so the gate still SHOWS what left the
        # render even though it does not block on it.
        print(f"\n----- CURATOR EXCLUSIONS ({len(total_dropped)}) — not losses -----")
        for m in total_dropped:
            print(f"  {m}")

    if total_changes:
        # Not a loss — the entry is still here, its reading was corrected. Worth
        # SEEING all the same: a measurement that silently changed value is the
        # kind of thing a re-flow should be deliberate about.
        print(f"\n----- CHANGED VALUES ({len(total_changes)}) — not losses -----")
        for m in total_changes:
            print(f"  {m}")

    if total_loss:
        print("\n----- LOSSES -----")
        for m in total_loss:
            print(f"  {m}")
        print("\nThe working tree is WORSE than the baseline on the lines above.")
        print("Fix them, or — if a removal is deliberate — make it a recognised")
        print("fold: the survivor must list the removed id in composed_of")
        print("(the v2-merge-coins skill does this through merge_decisions).")
        return 1

    print("\n✓ no losses — every change is an addition or a recognised fold.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
