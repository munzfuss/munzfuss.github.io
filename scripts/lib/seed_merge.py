"""Manual-override preservation for seed builders — shared module (§BL).

Per `docs/ARCHITECTURE.md §«Manual-override preservation»` + CLAUDE.md §«Project
state — pipeline overview»: when a curator manually edits a field on an existing
seed entry, the seed-regenerator MUST preserve that edit on subsequent runs.

Pattern: existing-seed entries identified by `id` field; `merge_one(existing,
fresh)` applies the 4-mechanism merge:

  1. **CURATED_FIELDS** — soft-curated. Existing wins if present; absence means
     the field hasn't been curated yet, so fresh's default value (typically a
     sentinel like `seed_unsorted`) is taken.

  2. **DEEP_MERGE_FIELDS** — dict deep-merge. Keys present in existing win;
     fresh's keys fill gaps. `catalog` is the only such field in practice
     (curation often adds Bruun citation keys on top of the parser's KM/Hede/
     Sieg keys).

  3. **_VERIFIABLE_FIELDS** — verified-wins-over-unverified. Per CLAUDE.md §4,
     when both candidates have a value for a measurement field (fineness /
     weight_rough_g / diameter_mm / mint), and EXISTING is source-attested
     (`*_verified: true`) while FRESH is unverified (`(?)` marker — absent flag
     or false), the source-attested existing value wins.

  4. **`_curation_holds`** — per-entry escape hatch. Field names whose
     EXISTING state (present-or-absent) is frozen across regen. Stronger than
     CURATED_FIELDS — used when the curator REMOVED a default field, or
     REPLACED a parser-output verbatim.

     **Two accepted shapes** (both yield the same set of frozen field
     names via `set(...)` parsing; freeze semantics identical):

       List form (legacy, bare field list — backward-compatible):
         _curation_holds: [fineness, fineness_verified, verification_note]

       Dict form (PREFERRED — carries «why» rationale per field):
         _curation_holds:
           fineness: "Wilcke 1950 places c4h120 at .8889, not Hede's later .875"
           fineness_verified: ~                     # null = freeze without commentary
           verification_note: "removed — see fineness reason"

     The dict-form values are documentary only (free-text or `null`);
     `merge_seed` consumes only the keys via `set(_curation_holds)`.
     Curator authoring a NEW hold SHOULD use dict-form with a reason
     so future sessions understand the manual override without
     archaeological reconstruction.

Reference implementation: `scripts/maintenance/build_hede_denmark_seed.py`. This
module extracts the same logic for sibling builders (bruun / galster /
numismaster / numista) so the 4 mechanisms stay in sync across the seed pipeline
without 4× copy-paste.

Usage (in a builder):

    from lib.seed_merge import merge_seed

    entries, stats = merge_seed(entries, OUT_PATH)
    print(f"merge: merged={stats['merged_existing']}, "
          f"new={stats['added_new']}, orphan={stats['orphan_curated']}")

    # ... existing yaml.dump(out, f) path unchanged
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import ruamel.yaml
from ruamel.yaml.comments import CommentedMap

# Soft-curated fields: existing wins when present.
CURATED_FIELDS = frozenset({
    "fuss",
    "phase",
    "fraction",
    "issuing_entity",
    "kind",
    "note",
    "mint_verified",
    "verified",
    # Structured, source-attributed mintmaster list (schema MintmasterEntry,
    # curator 2026-10-13). No seed builder emits it yet — it is curator-filled
    # on the final entry — so without this a regen drops it as stale.
    "mintmasters",
    # Curation mark on the seed's own year (schema YearMark) — curator-filled,
    # no builder emits it; the merger turns it into `year_alts` on the class.
    "year_mark",
    # Same for the ruler (schema Coin.ruler_mark → ruler_alts).
    "ruler_mark",
    # Same for the mint (schema Coin.mint_mark → mint_alts).
    "mint_mark",
    # Same for the nominal (schema Coin.nominal_mark → nominal_alts).
    "nominal_mark",
    # Same for the metal (schema Coin.metal_mark → metal_alts).
    "metal_mark",
    # Marks on catalogue numbers (schema CatalogMark → catalog_alts /
    # catalog_unverified on the class).
    "catalog_marks",
    # V2 bidirectional seed↔curated link (Phase 6) — both fields are
    # curator-maintained or relink-script-derived audit trail of the
    # §9a multi-specimen merge. They MUST persist across regen so that:
    #   - a curated coin with `composed_of: [seed_a, seed_b]` keeps that
    #     list when V2 curated regen runs;
    #   - a seed coin with `promoted_to: <curated_id>` keeps the pointer
    #     when V2 seed regroup runs (build assembly drops it from
    #     rendering, so losing the pointer would re-surface the seed as
    #     duplicate of its curated host).
    "composed_of",
    "promoted_to",
})

# Deep-merged dict fields: existing keys win, fresh fills gaps.
DEEP_MERGE_FIELDS = frozenset({
    "catalog",
})

# Per-entry meta-field listing additional frozen fields. Stripped from output
# entry (private to merge logic; survives via existing across regen).
_CURATION_HOLDS_KEY = "_curation_holds"
# Coin field name → its Coin.uncertainty key (lib/uncertainty.FIELDS).
_UNC_KEY_OF = {"weight_rough_g": "weight", "diameter_mm": "diameter",
               "year_label": "year", "year_first": "year", "year_ranges": "year"}
_UNC_FIELDS = ("year", "ruler", "mint", "metal", "fineness", "weight", "diameter", "nominal")

# §CN — inline source-index errata. A curator-recorded list, on the seed entry
# itself, of catalogue-index values a SOURCE mis-printed:
#   _source_errata:
#     - field: km          # the (catalog or top-level) field
#       printed: "48"      # what the source faithfully printed (provenance)
#       correct: "40"      # curator-verified correct value
#       reason: |          # why (evidence; survives without the chat)
#         Bruun Part III lot 12073 prints KM-48 on a Hede-14 coin; KM 48 = Hede 17.
#       curator: serg
# The block is curator-input, co-located with the source's own data (not a
# separate file), and is PRESERVED across regen exactly like _curation_holds.
# `apply_source_errata` overwrites the mis-printed value with `correct` AFTER
# the merge (so it wins over the parser, which keeps re-emitting the wrong
# value from the immutable cache), and records what it changed in
# `_errata_applied` for audit. Both keys are `_`-prefixed → auto-stripped
# before Coin validation + not rendered (build.py strips all `_`-keys).
_SOURCE_ERRATA_KEY = "_source_errata"
_ERRATA_APPLIED_KEY = "_errata_applied"

# Meta keys that NEVER flow from fresh and are NEVER dropped as stale — they
# carry curator intent that must survive every regen.
_THINNED_FROM_KEY = "_thinned_from"
# `_thinned_from` records which specimens a surviving representative
# absorbed during §9a thinning (see lib/seed_thin._record_thinned_from).
# It must survive a re-seed: it is the only record of the link, and a
# merge_decision naming a thinned specimen resolves through it.
_PRESERVE_ALWAYS_KEYS = frozenset({_CURATION_HOLDS_KEY, _SOURCE_ERRATA_KEY,
                                   _THINNED_FROM_KEY})


def apply_mint_mark(entry) -> None:
    """Neutralise a mint the curator marked «erroneous» (schema Coin.mint_mark).

    The printed value moves into `mint_mark.value` (kept there for the
    `mint_alts` display) and `mint` is cleared, so every downstream rule — the merger's mint union and matching, entity
    routing by mint, absorb — sees «no mint from this source», which is what
    the source's value is worth (curator 2026-10-18: shown for honesty towards
    the source, reacted to by nothing). Idempotent: a re-run finds `mint`
    already empty and `value` already set. A «suspect» mark changes nothing
    here — a suspect mint stays in play, like a suspect reading."""
    mark = entry.get("mint_mark")
    if not isinstance(mark, dict) or mark.get("kind") != "erroneous":
        return
    printed = entry.get("mint")
    if printed and not mark.get("value"):
        mark["value"] = ", ".join(printed) if isinstance(printed, list) else str(printed)
    if printed is not None:
        entry["mint"] = None


def apply_nominal_mark(entry) -> None:
    """Neutralise a nominal the curator marked «erroneous» (schema
    Coin.nominal_mark) — the nominal-column analogue of `apply_ruler_mark`.

    The printed nominal moves into `nominal_mark.value` (shown as a
    `nominal_alts` entry with «(!)») and `nominal` is cleared, so the
    merger's nominal matching and the class's nominal never use it; the
    class takes its nominal from the other members (curator 2026-11-06,
    founding case dk-hede-c5h59: «1 Dukat» on a 2 Dukat). A nominal that a
    `_source_errata` already replaced is kept. Idempotent. A «suspect» mark
    changes nothing here. A «hedged» mark (the source's own «(?)», curator
    2026-11-09) is neutralised the same way: the value is shown beside the
    class's nominal with «(?)», not taken as the class's nominal."""
    mark = entry.get("nominal_mark")
    if not isinstance(mark, dict) or mark.get("kind") not in ("erroneous", "hedged"):
        return
    printed = entry.get("nominal")
    if printed is None:
        return
    if not mark.get("value"):
        mark["value"] = str(printed)
    if str(mark["value"]) == str(printed) or (
            mark.get("kind") == "hedged"
            and _bare_nominal(printed) == _bare_nominal(mark["value"])):
        entry["nominal"] = None


def _bare_nominal(v) -> str:
    """A nominal without the source's «(?)» and without an implicit count of
    one: the seed builder writes «1 Søsling(?)» where the page prints
    «Søsling(?)» (Galster 174), and both name the same printed value."""
    s = str(v).replace("(?)", "").strip()
    return re.sub(r"^1\s+", "", s)


def apply_metal_mark(entry) -> None:
    """Neutralise a metal the curator marked «erroneous» (schema
    Coin.metal_mark) — the metal-column analogue of `apply_mint_mark`: the
    printed metal moves into `metal_mark.value` (shown as a `metal_alts` entry
    with «(!)») and `metal` is cleared with `metal_verified` false, so the
    merger's metal matching and its verified-vs-verified conflict check never
    see it (curator 2026-11-07, KMM 152038 «kobber»). Idempotent. A «suspect»
    mark keeps the metal (shown with «(*)») but takes away `metal_verified`:
    a doubted value cannot outrank another source's attested one in the
    verified-vs-verified check (curator 2026-11-07, NGC / NumisMaster 166851
    «Silver» without a fineness against Hede's «Kobber»)."""
    mark = entry.get("metal_mark")
    if isinstance(mark, dict) and mark.get("kind") == "suspect":
        entry["metal_verified"] = False
        return
    # «variant»: a second metal the sources attest for this coin. It leaves the
    # matching and the class's metal to the other members exactly like an
    # erroneous one, and is shown beside it without «(!)».
    if not isinstance(mark, dict) or mark.get("kind") not in ("erroneous", "variant"):
        return
    printed = entry.get("metal")
    if printed and not mark.get("value"):
        mark["value"] = str(printed)
    if printed is not None:
        entry["metal"] = None
        entry["metal_verified"] = False


def apply_ruler_mark(entry) -> None:
    """Neutralise a ruler the curator marked «erroneous» (schema
    Coin.ruler_mark) — the ruler-column analogue of `apply_mint_mark`.

    The printed ruler moves into `ruler_mark.value` (shown as a `ruler_alts`
    entry with «(!)») and `ruler` is cleared, so the merger's ruler matching,
    absorb and the displayed ruler never use it (curator 2026-10-24, founding
    case dk-bruun-10726: Bruun prints «Christian VI» for a 24 Skilling 1753,
    struck under Frederik V). Without this the mark was invisible — the
    template hides an alt equal to the displayed ruler — and the wrong ruler
    still took part in matching.

    A ruler that a `_source_errata` already replaced is the CURATOR's value,
    not the source's: when `value` is set and differs from `ruler`, the ruler
    is kept (the kmk «Hans» → «?» pattern). Idempotent. A «suspect» mark
    changes nothing here."""
    mark = entry.get("ruler_mark")
    if not isinstance(mark, dict) or mark.get("kind") != "erroneous":
        return
    printed = entry.get("ruler")
    if printed is None:
        return
    if not mark.get("value"):
        mark["value"] = str(printed)
    if str(mark["value"]) == str(printed):
        entry["ruler"] = None


def _catalog_tokens(cat, register: str) -> set[str]:
    v = cat.get(register) if isinstance(cat, dict) else None
    return {str(x).strip() for x in (v if isinstance(v, list) else [v]) if x is not None}


def attested_catalog(coin: dict) -> dict:
    """The coin's catalog without its «(?)» numbers (Coin.catalog_unverified):
    what may justify or refute a match. The catalog itself when it has none."""
    cat = coin.get("catalog") or {}
    unver = coin.get("catalog_unverified")
    if not unver:
        return cat
    out = dict(cat)
    drop_catalog_numbers(out, [(u["register"], str(u["value"]).strip()) for u in unver])
    return out


def query_settled(mark: dict, attested) -> bool:
    """True when the class's attested numbers of the register answer a source's
    «(?)» number: they carry the number itself — as printed, with a sub-letter
    («23A», «23A-D» for «23») or inside a range («8-13» for «9») — or, when the
    source left several open («20/23», mark `options`), any one of those. A
    number in doubt on its own («23?») is never settled by a different number:
    the reader would miss the discrepancy (curator 2026-12-02)."""
    have = {str(a).strip().upper() for a in attested}
    have |= {m[1] for a in have if (m := re.match(r"^(\d+)[A-Z]", a))}
    spans = [(int(m[1]), int(m[2])) for a in have
             if (m := re.match(r"^(\d+)\s*-\s*(\d+)$", a))]
    return any(
        (n := str(o).strip().upper()) in have
        or (n.isdigit() and any(lo <= int(n) <= hi for lo, hi in spans))
        for o in mark.get("options") or [mark["value"]])


def drop_catalog_numbers(cat: dict, numbers) -> None:
    """Take the (register, number) pairs out of a catalog, in place."""
    for reg, val in numbers:
        cur = cat.get(reg)
        if cur is None or isinstance(cur, dict):
            continue
        kept = [x for x in (cur if isinstance(cur, list) else [cur])
                if str(x).strip() != val]
        if kept:
            cat[reg] = kept[0] if len(kept) == 1 else kept
        else:
            del cat[reg]


def collect_catalog_unverified(members: list[dict], source_of) -> tuple[list[dict], list[tuple[str, str]]]:
    """(the class's `catalog_unverified`, the «(?)» numbers it does not show).

    A number goes when another member attests it, or when it is one of several
    a source left open and another is attested (`query_settled`). Reads both
    the marks of a seed and the `catalog_unverified` of a class; every source's
    entry is kept, one per (register, number, source, printed text).
    `source_of(member)` names the source of a seed's own mark."""
    attested: dict[str, set[str]] = {}
    unver: list[dict] = []
    for m in members:
        if not isinstance(m, dict):
            continue
        cat = attested_catalog(m)
        for mk in m.get("catalog_marks") or []:
            if isinstance(mk, dict) and mk.get("kind") == "unverified" \
                    and mk.get("register") and mk.get("value") is not None:
                unver.append({**mk, "source": source_of(m)})
        unver += [u for u in m.get("catalog_unverified") or []
                  if isinstance(u, dict) and u.get("register") and u.get("value")
                  and u.get("source")]
        for reg in cat:
            if not isinstance(cat[reg], dict):
                attested.setdefault(reg, set()).update(_catalog_tokens(cat, reg))
    kept: list[dict] = []
    for u in unver:
        reg, val = u["register"], str(u["value"]).strip()
        if query_settled(u, attested.get(reg, ())):
            continue
        item = {"register": reg, "value": val, "source": u["source"]}
        if u.get("as_printed"):
            item["as_printed"] = u["as_printed"]
        if u.get("options"):
            item["options"] = list(u["options"])
        if item not in kept:
            kept.append(item)
    shown = {(k["register"], k["value"]) for k in kept}
    gone = [k for k in dict.fromkeys((u["register"], str(u["value"]).strip()) for u in unver)
            if k not in shown and k[1] not in attested.get(k[0], set())]
    return kept, gone


def apply_catalog_marks(entry) -> None:
    """Take every catalogue number the curator marked (schema Coin.catalog_marks)
    out of the entry's `catalog`, so it neither justifies nor refutes a merge.

    The number itself lives on in the mark: a «suspect» / «erroneous» one is
    shown via the class's `catalog_alts`, an «unverified» one is put back into
    the class's catalog by the merger (`catalog_unverified`) unless another
    member already carries it. Idempotent. Runs after `apply_source_errata`,
    so a mark applies to the number as corrected."""
    marks = entry.get("catalog_marks")
    cat = entry.get("catalog")
    if not marks or not isinstance(marks, (list, tuple)) or not isinstance(cat, dict):
        return
    for mk in marks:
        if not isinstance(mk, dict) or not mk.get("register") or mk.get("value") is None:
            continue
        reg, val = mk["register"], str(mk["value"]).strip()
        if reg not in cat:
            # The mark names the CatalogRefs field («dav»), the seed may still
            # hold the source's alias key («davenport», Bruun builder): take
            # the number out of that key (2026-11-10, Bruun Dav = Bruun no.).
            from lib.catalog_codes import CATALOG_CODE_MAP
            alias = next((k for k in cat if k != reg
                          and CATALOG_CODE_MAP.get(str(k).lower()) == reg), None)
            if alias is not None:
                reg = alias
        cur = cat.get(reg)
        if cur is None:
            # A register with no field of its own lives in `others` as
            # «<register># <value>» («Ernst 1940# 3-13»); the mark takes that
            # token out, and the class shows it as a marked alternative.
            others = cat.get("others")
            if isinstance(others, list):
                tok = f"{reg}# {val}"
                kept = [o for o in others if str(o).strip() != tok]
                if len(kept) != len(others):
                    if kept:
                        cat["others"] = kept
                    else:
                        del cat["others"]
            continue
        if isinstance(cur, dict):
            # A KM number filed under its Krause volume ({glu: '80'}): the
            # mark names the register and the number, and takes that number
            # out of whichever volume holds it (2026-11-22, Glückstadt KM 80
            # on the 4 Mark Danske laurel type).
            new = {}
            for vol, v in cur.items():
                vals = v if isinstance(v, list) else [v]
                kept = [x for x in vals if str(x).strip() != val]
                if kept:
                    new[vol] = kept[0] if len(kept) == 1 else kept
            cat[reg] = new or None
        elif isinstance(cur, list):
            kept = [v for v in cur if str(v).strip() != val]
            if len(kept) != len(cur):
                cat[reg] = kept[0] if len(kept) == 1 else (kept or None)
        elif str(cur).strip() == val:
            cat[reg] = None
        if cat.get(reg) is None and reg in cat:
            del cat[reg]
        # A volume tag left without its number goes with it.
        if reg == "galster" and "galster" not in cat:
            cat.pop("galster_volume", None)


def apply_source_errata(entry) -> None:
    """Apply the entry's `_source_errata` corrections in place (§CN).

    For each record, overwrite the mis-printed source value (catalog sub-field
    when `field` is a CatalogRefs field, else a top-level field) with the
    curator-verified `correct` value, and append a `{field, printed, correct}`
    record to `_errata_applied`. Idempotent. Must run LAST in the build so the
    correction wins over the parser/merge value (the source keeps printing the
    wrong index from the immutable harvest cache)."""
    errata = entry.get(_SOURCE_ERRATA_KEY)
    if not errata or not isinstance(errata, (list, tuple)):
        return
    try:
        from lib.catalog_codes import schema_catalog_fields
        cat_fields = schema_catalog_fields()
    except Exception:
        cat_fields = set()
    applied = []
    for e in errata:
        if not isinstance(e, dict):
            continue
        field = e.get("field")
        if not field or "correct" not in e:
            continue
        correct = e.get("correct")
        if field in cat_fields:
            cat = entry.get("catalog")
            if not isinstance(cat, dict):
                cat = {}
                entry["catalog"] = cat
            before = cat.get(field)
            cat[field] = correct
        else:
            before = entry.get(field)
            entry[field] = correct
        applied.append({
            "field": field,
            "printed": e.get("printed", before),
            "correct": correct,
        })
    if applied:
        entry[_ERRATA_APPLIED_KEY] = applied

# Verifiable measurement fields paired with their boolean «is source-attested?»
# flag. Verified-wins rule applies (CLAUDE.md §4).
_VERIFIABLE_FIELDS = {
    "fineness": "fineness_verified",
    "weight_rough_g": "weight_rough_verified",
    "diameter_mm": "diameter_mm_verified",
    "mint": "mint_verified",
    # Ruler attribution joined the verified set 2026-05-22 (after the
    # ucoin reign-window check landed). Per §4 generalisation: «any
    # `<field>` paired with a `<field>_verified` flag follows the
    # same precedence pattern». A reign-window-flagged unverified
    # ucoin ruler value defers to a verified Hede / NumisMaster /
    # Bruun attestation during merge.
    "ruler": "ruler_verified",
}

# Curator display marks (CLAUDE.md §4) that ride INSIDE a list-form measurement
# value's FieldValue entries — «this reading is suspect / shown erroneous». A
# parser NEVER emits them, so on a plain re-seed of the same source the fresh
# value is the bare re-emission and the verified-wins branch (both sides
# verified → fresh wins) would silently overwrite the curated list-form and
# strip the mark. `_carries_curation_mark` lets the merge keep existing whenever
# it carries a mark the fresh value lacks. (Caught 2026-09-13: the 5.62 g KMM
# suspect on the 1531 Ungersk Gylden was clobbered by a re-seed's verified
# scalar — no `_curation_holds` had been placed on the field.)
_CURATION_MARK_KEYS = ("suspect", "erroneous", "fragment", "template", "approximate")


def _carries_curation_mark(value) -> bool:
    """True when `value` is a list-form measurement whose any entry carries a
    curation mark or a `misprint` (schema FieldValue.misprint)."""
    if not isinstance(value, list):
        return False
    return any(
        isinstance(entry, dict) and any(
            entry.get(k) for k in (*_CURATION_MARK_KEYS, "misprint"))
        for entry in value
    )


def _make_yaml_loader() -> ruamel.yaml.YAML:
    """Round-trip YAML loader. Matches the dumper config used in the builders so
    style + comments + key order survive the merge cycle."""
    yaml = ruamel.yaml.YAML()
    yaml.preserve_quotes = True
    yaml.width = 200
    yaml.indent(mapping=2, sequence=4, offset=2)
    return yaml


def load_existing_seed(out_path: Path) -> tuple[Any, dict[str, CommentedMap]]:
    """Read the existing on-disk seed at `out_path` if any. Returns
    (full_doc_or_None, id → coin map). When the file doesn't exist or has no
    `coins` list, returns (None, {})."""
    if not out_path.exists():
        return None, {}
    yaml = _make_yaml_loader()
    doc = yaml.load(out_path.read_text())
    if doc is None:
        return None, {}
    coins = doc.get("coins") if isinstance(doc, dict) else None
    if not coins:
        return doc, {}
    by_id: dict[str, CommentedMap] = {}
    for c in coins:
        cid = c.get("id") if isinstance(c, dict) else None
        if cid:
            by_id[cid] = c
    return doc, by_id


def _union_others(existing_v, fresh_v) -> list:
    """Union two `catalog.others` values, ALWAYS returning a list.

    `others` carries the catalogues the schema does not type, as «Label# value»
    strings. It is declared `list[str]`, so unlike `km` / `hede` / `sieg` — which
    are `str | list` and may collapse to a scalar — a one-element result here
    must stay a list. Existing entries lead; order is preserved; duplicates are
    dropped case-insensitively after whitespace normalisation, so a repeated
    re-seed is idempotent.
    """
    out: list = []
    seen: set = set()
    for src in (existing_v, fresh_v):
        if src is None:
            continue
        for v in (src if isinstance(src, list) else [src]):
            if v is None:
                continue
            key = re.sub(r"\s+", " ", str(v)).strip().casefold()
            if key and key not in seen:
                seen.add(key)
                out.append(v)
    return out


def _union_cat_values(existing_v, fresh_v):
    """Union two catalogue-field values (each scalar or list) into a
    deduped, order-preserving result; collapses a singleton back to
    scalar. String values dedup case-insensitively («406.1» vs «406.1»);
    non-string entries (e.g. KMRef dicts) pass through without string
    de-dup so dict-form km is never corrupted. Structured entries
    (KMRef dicts, nested lists) are deduped by normalised content so a
    repeated re-seed stays idempotent (a re-run must not append a second
    identical `{register: value}` dict to a list-form km). Existing
    values lead."""
    items: list = []
    for src in (existing_v, fresh_v):
        for v in (src if isinstance(src, list) else [src]):
            if v is not None:
                items.append(v)
    out: list = []
    seen: set = set()
    seen_struct: set = set()
    for v in items:
        if isinstance(v, (dict, list)):
            # Content-key dedup for structured entries (KMRef dicts etc.):
            # a stable JSON serialisation with sorted keys so
            # {'nor': '260', 'dk': '645'} == {'dk': '645', 'nor': '260'}.
            try:
                sk = json.dumps(v, sort_keys=True, ensure_ascii=False, default=str)
            except TypeError:  # pragma: no cover — unserialisable, keep as-is
                out.append(v)
                continue
            if sk not in seen_struct:
                seen_struct.add(sk)
                out.append(v)
            continue
        k = str(v).strip().lower()
        if k not in seen:
            seen.add(k)
            out.append(v)
    if not out:
        return existing_v
    return out[0] if len(out) == 1 else out


def _drop_bare_superseded_by_letter(v, fresh_v):
    """A bare «N» is dropped when the parser now reads the same statement as
    «N<letter>» — the same re-reading case as `_drop_bare_superseded_by_cf`.
    IKMK prints «Hede … Nr. 9 b»; the builder used to cut it to «9» and,
    once it kept the letter, the union held `['9', '9B']`, so the stale base
    still tied the coin to its sibling type (2026-10-27, 19 IKMK seeds).
    Only a bare value the FRESH reading no longer gives is dropped, and only
    when fresh gives a lettered value on that base; anything else is the
    ordinary accumulation of different readings."""
    if not isinstance(v, list):
        return v
    fr = [str(x).strip() for x in (fresh_v if isinstance(fresh_v, list) else [fresh_v])
          if isinstance(x, (str, int))]
    lettered = {m.group(1) for x in fr for m in [re.fullmatch(r"(\d+)[A-Za-z]+", x)] if m}
    if not lettered:
        return v
    out = [x for x in v if not (isinstance(x, (str, int)) and str(x).strip() in lettered
                                and str(x).strip() not in fr)]
    return out[0] if len(out) == 1 else out


_RULER_PREFIXED_DOT_RE = re.compile(r"[CFH]\d{0,2}\s+(\d+)\.([A-Za-z]{1,2})")


def _drop_prefixed_superseded(v, fresh_v):
    """A ruler-prefixed dotted reading «C4 80.C» is dropped when the fresh
    reading gives the same number in plain form «80C» — the same re-reading
    case as `_drop_bare_superseded_by_letter`. Numista prints some Hede numbers
    that way (N#307035); once the builder reduced it to «80C» the union held
    `['80C', 'C4 80.C']` and the stale form stood beside the number as a second
    index (2026-11-23). Only a prefixed value whose plain form the FRESH
    reading gives is dropped."""
    if not isinstance(v, list):
        return v
    fr = {str(x).strip().upper()
          for x in (fresh_v if isinstance(fresh_v, list) else [fresh_v])
          if isinstance(x, (str, int))}

    def _stale(x) -> bool:
        m = _RULER_PREFIXED_DOT_RE.fullmatch(str(x).strip()) if isinstance(x, str) else None
        return bool(m) and f"{m.group(1)}{m.group(2)}".upper() in fr

    out = [x for x in v if not _stale(x)]
    return out[0] if len(out) == 1 else out


def _drop_bare_superseded_by_cf(v):
    """«cf. X» supersedes a bare «X» in the same catalogue field.

    The union above is accumulation, and accumulation is right for two
    DIFFERENT readings. It is wrong when the parser re-reads the SAME source
    statement more precisely: KMM «Sch. 44, cf.» was first stored as
    `schou: '44'` and, once the parser kept the qualifier, re-emitted as
    `'cf. 44'` — the union then kept both, so the seed still claimed Schou 44
    as the coin's own index (2026-10-17, 9 KMM seeds). A cf-form names the
    same number as a SIMILAR coin, so the bare twin is the stale reading and
    is dropped. Values without a cf twin are untouched; a singleton collapses
    to a scalar exactly as `_union_cat_values` does."""
    if not isinstance(v, list):
        return v
    cf = {str(x).strip()[3:].strip().lower() for x in v
          if isinstance(x, str) and str(x).strip().lower().startswith("cf.")}
    if not cf:
        return v
    out = [x for x in v if not (isinstance(x, str) and str(x).strip().lower() in cf)]
    return out[0] if len(out) == 1 else out


# List-form fields that UNION existing + fresh entries instead of letting fresh
# replace existing (§9a data-accumulation: «Reconciliation NEVER replaces
# `sources` — always UNION»). A curator MAY add a primary-source citation to a
# seed entry (e.g. a danskmoent.dk Hede page pinned onto a bare Numista
# placeholder); a naive «fresh wins» would silently drop that citation on the
# next re-seed — the exact §9a violation this guards against. Dedup is by a
# key-order-insensitive JSON serialisation so a plain re-seed stays byte-
# idempotent (fresh re-emits the same Numista source dict every run).
_LIST_UNION_FIELDS = frozenset({"sources"})


_NUMISTA_LABEL = re.compile(r"^Numista N#(\d+) — ")


def _numista_label_key(v) -> tuple | None:
    """(type, url, N#) for a builder-made Numista citation, else None."""
    if not isinstance(v, dict):
        return None
    m = _NUMISTA_LABEL.match(str(v.get("ref") or ""))
    if not m or not v.get("url"):
        return None
    return (v.get("type"), v.get("url"), m.group(1))


def _union_source_lists(existing_v, fresh_v) -> list:
    """Union two `sources`-style lists of dicts into a deduped, order-preserving
    result; existing entries lead so a curator-added citation keeps its slot.
    Dedup key is a sorted-key JSON serialisation of each entry (so re-ordered
    keys collapse); unserialisable entries pass through as-is."""
    items: list = []
    for src in (existing_v, fresh_v):
        if isinstance(src, list):
            items.extend(src)
        elif src is not None:
            items.append(src)
    # A Numista citation is the builder's own label «Numista N#<id> — <title>»;
    # when Numista renames the type the fresh label supersedes the old one for
    # the same URL instead of standing beside it (refresh 2026-11-12: 51 types
    # renamed). Only entries of that exact shape are replaced, so a curator-
    # added citation is never touched.
    fresh_label = {}
    for v in (fresh_v if isinstance(fresh_v, list) else [fresh_v]):
        k = _numista_label_key(v)
        if k:
            fresh_label[k] = v
    if fresh_label:
        items = [v for v in items
                 if not (_numista_label_key(v) in fresh_label
                         and fresh_label[_numista_label_key(v)] is not v)]
    out: list = []
    seen: set = set()
    for v in items:
        try:
            sk = json.dumps(v, sort_keys=True, ensure_ascii=False, default=str)
        except TypeError:  # pragma: no cover — unserialisable, keep as-is
            out.append(v)
            continue
        if sk not in seen:
            seen.add(sk)
            out.append(v)
    return out


def _same_value_but_uncertainty(existing_v, fresh_v) -> bool:
    """True when the two values differ only by a trailing «?» on the
    existing side («Malmø?» vs «Malmø»). The writer now records a source's
    «?» in `mint_verified: false` instead of the name (curator 2026-10-19);
    the old «X?» + `true` must not win over «X» + `false` under the
    verified-wins rule, since it is the same value with a stale claim."""
    def _norm(v):
        if isinstance(v, str):
            return v[:-1].rstrip() if v.endswith("?") else v
        if isinstance(v, list):
            return sorted({_norm(x) for x in v if isinstance(x, str)})
        return v
    if existing_v == fresh_v or fresh_v is None:
        return False
    return _norm(existing_v) == _norm(fresh_v)


# Fields for which a SOURCE-hedged fresh value overrides a verified existing
# one. «Malmø eller København», «Altona/Poppenbüttel Mint»: the source itself
# names alternatives, so the fresh entry carries `uncertainty.mint` (kind
# hedged) and `mint_verified: false`. An existing `true` from an older parse
# that kept only one town — or kept the list but never dropped the flag — is a
# stale claim about the same reading, not a stronger attestation; under plain
# verified-wins it would survive every regen (25 seeds in Bruun, Galster and
# KMM, 2026-11-05). Scoped to `mint`, where it was measured.
_HEDGED_FRESH_WINS = frozenset({"mint"})


def _fresh_source_hedged(fresh, field: str) -> bool:
    """True when `fresh` records the source's own hedge on `field`."""
    if field not in _HEDGED_FRESH_WINS:
        return False
    unc = (fresh.get("uncertainty") or {}).get(_UNC_KEY_OF.get(field, field)) or []
    # An inferred mint (the source names the town elsewhere, not on the coin:
    # Hauberg 1886 Fig. 21, curator 2026-12-08) is the same case: the fresh
    # `false` is the builder's statement about the value, the old `true` was
    # the writer's sources-imply-mint promotion.
    return any(isinstance(u, dict) and u.get("kind") in ("hedged", "inferred")
               for u in unc)


def merge_one(
    existing: CommentedMap, fresh: CommentedMap,
    extra_curated: frozenset = frozenset(),
) -> CommentedMap:
    """Apply the 4-mechanism merge: fresh values flow into existing, preserving
    curated decisions. Mutates and returns `existing`.

    `extra_curated` — per-builder field names treated as soft-curated for THIS
    call only (existing wins if present), on top of the global CURATED_FIELDS.
    Used e.g. by the Bruun builder to preserve `nominal` (its display
    normalisation lives outside the current parser; a naive regen would degrade
    «½ Portugaløser» → «1/2 Portugaloser»). Existing wins; fresh fills gaps."""
    holds = set(existing.get(_CURATION_HOLDS_KEY) or [])
    curated = CURATED_FIELDS | extra_curated
    fresh_keys = set(fresh.keys())
    existing_keys = set(existing.keys())

    # Field-consistency guard (§4, 2026-07-22): a `<field>_verified` flag must
    # NOT be preserved from `existing` when its paired `<field>` VALUE is being
    # replaced by a differing fresh value. The flag describes a specific value;
    # once the value changes, the old flag is stale. This matters because some
    # companion flags (`mint_verified`, `verified`) sit in CURATED_FIELDS and
    # would otherwise be soft-preserved from existing — e.g. a corrected mint
    # (None → «Christiania», fresh source-attested) would keep the stale
    # `mint_verified: false`, and the writer's sources-imply-mint hygiene ran
    # BEFORE merge so it can't re-fire. Pre-write hygiene already derived the
    # correct flag on `fresh`, so the flag must follow fresh whenever the value
    # is replaced. Non-curated companion flags (fineness_verified, …) already
    # default to fresh-wins, but computing the set uniformly keeps the rule
    # explicit and covers the drop-when-fresh-omits-flag case below.
    # Coin.uncertainty entries that explain a FROZEN field (a curator-set
    # fineness «17¾ Karat — the standard's fineness») belong to the hold: they
    # survive regen with it, whatever the builder now emits for that field.
    _held_unc_keys = {_UNC_KEY_OF.get(h, h) for h in holds} & set(_UNC_FIELDS)
    _held_unc = {k: v for k, v in (existing.get("uncertainty") or {}).items()
                 if k in _held_unc_keys and v}

    _flag_follows_fresh: set[str] = set()
    for _val_field, _flag_field in _VERIFIABLE_FIELDS.items():
        if _val_field not in fresh_keys or _val_field in holds:
            continue
        # Mirror the verified-wins branch decision below: existing keeps its
        # value only when it is source-attested and fresh is not.
        if _fresh_source_hedged(fresh, _val_field) and not bool(fresh.get(_flag_field)):
            # Source-hedged fresh value: its flag wins even when the value
            # itself is unchanged (a list kept with a stale `true`).
            _flag_follows_fresh.add(_flag_field)
            continue
        _existing_wins = (
            _val_field in existing_keys
            and not _same_value_but_uncertainty(existing.get(_val_field),
                                                fresh.get(_val_field))
            and (
                (bool(existing.get(_flag_field)) and not bool(fresh.get(_flag_field)))
                or (
                    _carries_curation_mark(existing.get(_val_field))
                    and not _carries_curation_mark(fresh.get(_val_field))
                )
            )
        )
        if not _existing_wins and fresh.get(_val_field) != existing.get(_val_field):
            _flag_follows_fresh.add(_flag_field)

    for key in fresh_keys:
        if key in _PRESERVE_ALWAYS_KEYS:
            continue  # never flows from fresh; survives via existing
        if key in holds:
            # Frozen field: existing state wins (present-or-absent).
            continue
        if key in _flag_follows_fresh:
            # Companion verified-flag whose paired value is being replaced —
            # take fresh's flag, overriding any CURATED_FIELDS preservation.
            existing[key] = fresh[key]
            continue
        if key in curated:
            # Soft-curated: existing wins if present, fresh fills gaps.
            if key in existing_keys:
                continue
            existing[key] = fresh[key]
            continue
        if key in DEEP_MERGE_FIELDS:
            ex_v = existing.get(key)
            fr_v = fresh.get(key)
            if isinstance(ex_v, dict) and isinstance(fr_v, dict):
                # List-capable catalogue sub-fields (km + every schema
                # list-field: hede/sieg/schou/lange/fr/dav/…) UNION their
                # existing + fresh values (§9a data-accumulation: a single
                # Numista type can cite multiple KM, e.g. mint sub-variants
                # 406.1/406.2 or the same coin across two Krause editions
                # 106/56). Scalar-only sub-fields keep existing-wins. A
                # curator who deliberately pruned a value freezes the whole
                # `catalog` via _curation_holds, which skips this branch
                # entirely (the `key in holds` guard above).
                try:
                    from lib.catalog_codes import schema_list_catalog_fields
                except Exception:  # pragma: no cover
                    from catalog_codes import schema_list_catalog_fields
                _list_cap = schema_list_catalog_fields() | {"km"}
                for sub_k, sub_v in fr_v.items():
                    if sub_k not in ex_v:
                        ex_v[sub_k] = sub_v
                    elif sub_k == "others":
                        # `others` holds every catalogue the schema does not
                        # type («Aagaard# 74.1», «Pn# PnA16»). It must UNION
                        # like the typed list fields — left out of the union it
                        # was existing-wins, so a code the parser newly learns
                        # to read could never reach an entry that already
                        # exists (caught 2026-07-31: the Bruun Pn-register fix
                        # produced `Pn# PnA16` on four lots and not one landed).
                        #
                        # It canNOT go through `_union_cat_values`, though: that
                        # helper collapses a singleton back to a SCALAR, which
                        # is right for `km`/`hede`/`sieg` (schema `str | list`)
                        # and wrong here — the schema types `others` as
                        # `list[str]`, so a one-element result must stay a list.
                        # Routing it through the generic path rewrote 800+ seed
                        # lines into `others: Ernst 1940 3-13` scalars before
                        # this branch existed.
                        ex_v[sub_k] = _union_others(ex_v[sub_k], sub_v)
                    elif sub_k == "km" and _km_bare_superseded(ex_v[sub_k], sub_v):
                        # The parser now names the Krause volume of the very
                        # numbers it used to give bare: the volume-keyed form
                        # replaces them (a union would mix «603» and
                        # {dk: 603} in one list, read as two volumes).
                        ex_v[sub_k] = sub_v
                    elif sub_k in _list_cap:
                        ex_v[sub_k] = _drop_bare_superseded_by_cf(
                            _drop_prefixed_superseded(
                                _drop_bare_superseded_by_letter(
                                    _union_cat_values(ex_v[sub_k], sub_v), sub_v),
                                sub_v))
            elif ex_v is None and fr_v is not None:
                existing[key] = fr_v
            continue
        if key in _LIST_UNION_FIELDS:
            # §9a: union existing + fresh, never replace (see _LIST_UNION_FIELDS).
            existing[key] = _union_source_lists(existing.get(key), fresh[key])
            continue
        if key in _VERIFIABLE_FIELDS:
            # Verified-wins-over-unverified rule (CLAUDE.md §4).
            verified_flag = _VERIFIABLE_FIELDS[key]
            existing_verified = bool(existing.get(verified_flag))
            fresh_verified = bool(fresh.get(verified_flag))
            if (
                key in existing_keys
                and existing_verified
                and not fresh_verified
                and not _same_value_but_uncertainty(existing.get(key), fresh[key])
                and not _fresh_source_hedged(fresh, key)
            ):
                continue
            # A curator suspect/erroneous mark lives inside the value and is
            # never re-emitted by a parser; keep existing when it carries a
            # mark the fresh value lacks, so a plain re-seed cannot strip it.
            if (
                key in existing_keys
                and _carries_curation_mark(existing.get(key))
                and not _carries_curation_mark(fresh.get(key))
            ):
                continue
        # Default: fresh wins.
        existing[key] = fresh[key]

    # Drop existing-only keys that are NEITHER curated NOR in the holds set.
    # Curated absences must persist; un-curated stale keys go away when the
    # parser stops emitting them.
    drop_candidates = existing_keys - fresh_keys
    for key in drop_candidates:
        if key in _PRESERVE_ALWAYS_KEYS:
            continue
        if key in holds:
            continue
        # A curated companion verified-flag whose paired value was replaced is
        # stale even though curated: fresh omitted the flag key, so drop it
        # rather than preserve a flag describing the now-gone old value.
        if key in CURATED_FIELDS and key not in _flag_follows_fresh:
            continue
        if key in _LIST_UNION_FIELDS:
            continue  # §9a accumulation: a union field is never silently dropped
        del existing[key]

    if _held_unc:
        unc = dict(existing.get("uncertainty") or {})
        unc.update(_held_unc)
        existing["uncertainty"] = unc

    # A verified flag attests a VALUE (§4); with no value left it attests
    # nothing. `_flag_follows_fresh` only fires when fresh carries the value
    # field, so a value that disappeared (fresh omits it) left the old `true`
    # behind: 88 KMM seeds lost their «Tysk» mint in 5614fad yet kept
    # `mint_verified: true`, and absorb's OR-merge then re-verified the empty
    # mint on the finals (2026-10-09). Frozen flags/values are left alone.
    # Scoped to `mint`: the same shape on other pairs (392 ucoin seeds with
    # `ruler_verified` and no ruler) has not been examined.
    if ("mint" not in holds and "mint_verified" not in holds
            and existing.get("mint_verified") is True
            and existing.get("mint") in (None, "", [])):
        existing["mint_verified"] = False

    # §9.4 index hygiene on the MERGED catalog (post deep-merge). The
    # deep-merge keeps existing sub-keys verbatim, so a stale scalar
    # `schou: "20-21"` + `others: [schou# N]` shape survives the merge
    # even though the fresh builder now emits clean list-form. Fold the
    # `others: <code># N` overflow into its typed list-field (case-
    # insensitive code) and de-dup list values case-insensitively
    # («55C» / «55c» → one «55C»). Skipped when the curator froze
    # `catalog` via `_curation_holds`.
    if "catalog" not in holds and isinstance(existing.get("catalog"), dict):
        try:
            from lib.catalog_codes import normalise_catalog as _fold_cat
        except Exception:  # pragma: no cover
            from catalog_codes import normalise_catalog as _fold_cat
        _fold_cat(existing["catalog"])

    return existing


# Sources whose seed id names a catalogue PAGE that the parser may later break
# out into sub-letters (danskmoent Hede «c4h117» → «c4h117a/b», Galster
# «c3g-95» → «c3g-95a/b»). Only for these is a bare id «superseded» by fresh
# lettered siblings. Everywhere else a lettered id is a DIFFERENT record: Bruun
# numbers its specimens 15139c … 15139ddd beside a bare 15139ø, and the rule
# silently dropped Part V lot 15186 when the parser lost the «ø» (2026-10-19).
_PAGE_CATALOGUE_ID_RE = re.compile(r"^dk-(?:hede|galster)-")


def _km_numbers(km) -> list[str]:
    """Every number of a km value in any shape: bare, list, register-keyed
    dict, or a list mixing bare numbers and dicts."""
    out: list[str] = []
    for v in (km if isinstance(km, list) else [km]):
        if isinstance(v, dict):
            for x in v.values():
                out.extend(str(y) for y in (x if isinstance(x, list) else [x]) if y not in (None, ""))
        elif v not in (None, ""):
            out.append(str(v))
    return out


def _km_bare_superseded(existing, fresh) -> bool:
    """True when `fresh` is the register-keyed km dict and every number of
    the `existing` km is among its values (lib.km_registers).

    `existing` may be bare (the parser now names the volume of numbers it
    used to give bare) or itself register-keyed (the parser now names a
    DIFFERENT volume for the same numbers — a corrected section reading).
    Either way the fresh volume-keyed form replaces it: a union would keep the
    old volume beside the new one, read as two volumes."""
    if existing is None or fresh in (None, "", []):
        return False

    def _has_volume(km) -> bool:
        return any(isinstance(v, dict) for v in (km if isinstance(km, list) else [km]))

    # Fresh bare over existing bare stays a union (nothing to supersede).
    # Fresh bare over an existing VOLUME-keyed reading of the same numbers
    # means the parser no longer names that volume (a section it now knows
    # it cannot place, e.g. NGC «Denmark HOLSTEIN-GOTTORP-RENDSBORG»): the
    # bare reading replaces it, never `[{dk: 5}, '5']`.
    if not _has_volume(fresh) and not _has_volume(existing):
        return False
    ex = _km_numbers(existing)
    fr = set(_km_numbers(fresh))
    return bool(ex) and all(v in fr for v in ex)


def merge_seed(
    coins_fresh: list, out_path: Path,
    extra_curated: frozenset = frozenset(),
) -> tuple[list, dict[str, int]]:
    """Merge fresh-generated coins against the on-disk seed at `out_path`.

    Returns (merged_coins, stats). Stats keys:
      merged_existing — fresh entries merged into existing curated entries
      added_new       — fresh entries with no existing match
      orphan_curated  — existing entries the parser no longer produces; kept
                        verbatim to avoid silent data loss
    """
    _, existing_by_id = load_existing_seed(out_path)
    fresh_by_id: dict[str, Any] = {c["id"]: c for c in coins_fresh if c.get("id")}

    stats = {"merged_existing": 0, "added_new": 0, "orphan_curated": 0}
    out: list = []

    # 1. For every fresh entry, merge into existing or take fresh.
    for cid, fresh in fresh_by_id.items():
        if cid in existing_by_id:
            merged = merge_one(existing_by_id[cid], fresh, extra_curated)
            out.append(merged)
            stats["merged_existing"] += 1
        else:
            out.append(fresh)
            stats["added_new"] += 1

    # 2. Orphan curated entries (in existing but not fresh) — keep verbatim.
    orphan_ids = set(existing_by_id) - set(fresh_by_id)
    for cid in sorted(orphan_ids):
        out.append(existing_by_id[cid])
        stats["orphan_curated"] += 1

    # 2b. Drop an UNCURATED bare base entry that FRESH sub-entries now supersede:
    #     a fresh id = bare id + an alpha sub-letter suffix (e.g. «…c4h117»
    #     superseded by fresh «…c4h117a»/«…c4h117b» once the parser learns to
    #     break out the sub-variants). Applies to orphan-kept AND freshly-built
    #     bare entries, so the seed never carries both the bare page AND its
    #     sub-letters. The sibling must be FRESH (not a stale orphan), so a bare
    #     whose only sub-letter is itself a stale orphan is left untouched.
    #     Curated bases (real fuss / `_curation_holds`) are always kept.
    #     NB: merge_decisions that reference a dropped bare id are resolved by
    #     the cross-source merger's `_expand_member` (bare → sub-letters), so
    #     dropping the bare here does NOT dangle those references.
    fresh_ids = set(fresh_by_id)

    def _is_curated(c) -> bool:
        if not isinstance(c, dict):
            return True
        if c.get("_curation_holds"):
            return True
        return c.get("fuss") not in (None, "seed_unsorted")

    def _own_cat_has_subletter(c) -> bool:
        """True if the entry's OWN-source catalogue value already carries a
        sub-letter (e.g. galster «66A-B», hede «117A»). Such an entry is
        itself a sub-VARIANT page, not a bare PARENT that fresh sub-letters
        supersede — so it must NOT be dropped. The catalogue field is found
        from the id's source token («dk-galster-f1g-66» → galster «66A-B»;
        «dk-hede-c4h117» → hede «117»). Without this guard the id-string
        pattern alone («66» + fresh «66c») wrongly drops Galster 66A-B as if
        66C superseded it, when 66A-B and 66C are DISTINCT sub-variants of the
        same coin (both worth keeping). Caught 2026-06-10."""
        if not isinstance(c, dict):
            return False
        cat = c.get("catalog") or {}
        for tok in (c.get("id") or "").split("-"):
            if tok in cat:
                vals = cat[tok]
                vals = vals if isinstance(vals, list) else [vals]
                return any(re.search(r"[A-Za-z]", str(v)) for v in vals if v)
        return False

    def _breaks_out(fid: str) -> bool:
        """A fresh sibling supersedes the bare base unless its builder marked
        it a SEPARATE catalogue number that merely shares the digits
        (`_separate_number`): Hede Norge 14A (2 Dukat 1678) is printed on
        its own row beside N14 (3 Dukat) in the c5hede2 index, so it is not a
        letter of N14 — taking it for one dropped N14 from the seed
        (2026-11-17)."""
        f = fresh_by_id.get(fid)
        return not (isinstance(f, dict) and f.get("_separate_number"))

    kept = []
    for c in out:
        cid = c.get("id") if isinstance(c, dict) else None
        superseded = bool(
            cid and _PAGE_CATALOGUE_ID_RE.match(cid)
            and re.search(r"\d$", cid) and not _is_curated(c)
            and not _own_cat_has_subletter(c)
            and any(fid != cid and fid.startswith(cid) and fid[len(cid):].isalpha()
                    and _breaks_out(fid)
                    for fid in fresh_ids)
        )
        if superseded:
            stats["superseded_dropped"] = stats.get("superseded_dropped", 0) + 1
            if cid not in fresh_ids:
                stats["orphan_curated"] -= 1
            continue
        kept.append(c)
    out = kept

    # 3. Apply curator-recorded source-index errata (§CN) LAST — after the
    # merge so the correction wins over the parser value, on every output
    # entry (merged, freshly-added, or orphan-preserved).
    for c in out:
        if isinstance(c, dict):
            apply_source_errata(c)
            apply_mint_mark(c)
            apply_metal_mark(c)
            apply_ruler_mark(c)
            apply_nominal_mark(c)
            apply_catalog_marks(c)

    return out, stats
