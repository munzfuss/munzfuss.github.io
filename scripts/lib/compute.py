"""
Layer A → B: compute derived fields for each coin.

Pure functions over the input data. No template concerns.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from .schema import Coin, Fuss, Location, FieldValue
from .catalog_codes import normalise_numeric_index, _NUMERIC_INDEX_FIELDS

import functools


@functools.lru_cache(maxsize=1)
def _fin_authority_map() -> dict[str, int]:
    """Load the fineness-source authority ranking from
    `data/shared/source_authority.yml` (curator-editable). Higher = more
    authoritative; used ONLY to pick which fineness a weight-only source
    borrows (never rewrites a source's own reading).

    Missing / unreadable / empty file → {} so every source scores 0 (tie) and
    the old first-listed fallback behaviour is reproduced exactly (no regression
    for callers without the data file, e.g. isolated unit tests)."""
    import pathlib, yaml
    try:
        p = pathlib.Path(__file__).resolve().parents[2] / "data/shared/source_authority.yml"
        raw = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        return {str(k).lower(): int(v)
                for k, v in (raw.get("fineness_authority") or {}).items()}
    except Exception:
        return {}


from .weight_range import range_pairs, range_marks, UI_KEY_MARK  # noqa: E402


# One source can give several readings of one field (Galster 1942 nr 5: two
# variant averages and the heaviest piece), and those readings can carry
# different curation marks. Marks are looked up by source label, so such
# readings get a distinct internal label: the source, READING_SEP and the
# occurrence number. Pairing (`_toks`) and every tooltip
# (render.resolve_tips) strip the suffix, so the reader sees the bare source.
READING_SEP = "\x1d"
_MARK_KINDS = ("erroneous", "suspect", "fragment", "template", "approximate")


def _reading_labels(readings) -> list[str | None]:
    """Source label per reading; a repeated source whose readings differ in
    their marks gets «<source>\x1d<n>» from its second reading on."""
    srcs = [getattr(fv, "source", None) for fv in readings]
    def mark_of(fv):
        return tuple((k, repr(getattr(fv, k, None))) for k in _MARK_KINDS
                     if getattr(fv, k, None) is not None)
    split = set()
    for s in set(srcs):
        if s and srcs.count(s) > 1:
            if len({mark_of(fv) for fv, x in zip(readings, srcs) if x == s}) > 1:
                split.add(s)
    seen: dict[str, int] = {}
    out = []
    for s in srcs:
        if s in split:
            seen[s] = seen.get(s, 0) + 1
            out.append(s if seen[s] == 1 else f"{s}{READING_SEP}{seen[s]}")
        else:
            out.append(s)
    return out


def strip_reading_label(s):
    """The source label without its per-reading suffix (see READING_SEP)."""
    return s.split(READING_SEP, 1)[0] if isinstance(s, str) else s


def normalise_field(v) -> list[tuple[float, str | None]]:
    """Normalise a measurement field (scalar | list[FieldValue] | None)
    into a uniform list of (value, source) pairs. Scalar form means
    a single reading with no explicit source label; list form carries
    one entry per source.

    Returns: [] for None, [(value, None)] for scalar, [(v.value, v.source), ...] for list.
    """
    if v is None:
        return []
    if isinstance(v, (int, float)):
        return [(float(v), None)]
    if isinstance(v, list):
        # Skip readings flagged display:false (§9a weight-specimen
        # thinning hides over-collected single-resource intermediates;
        # the data stays in YAML but is excluded from the rendered
        # column AND from the derived Feingewicht).
        #
        # `suspect` and `erroneous` do NOT skip. Both are presentational: a
        # marked reading computes exactly like any other and reaches the Δ,
        # carrying a marker so the reader can see what the figure rests on
        # (curator direction 2026-09-04). Withholding it would quietly change
        # the arithmetic on our own authority; marking it says what we know and
        # leaves the number on the page to be judged.
        shown = [fv for fv in v if getattr(fv, "display", True) is not False]
        return [(fv.value, lab) for fv, lab in zip(shown, _reading_labels(shown))]
    # FieldValue object (shouldn't happen at this layer but defensive)
    if hasattr(v, "value"):
        if getattr(v, "display", True) is False:
            return []
        return [(v.value, getattr(v, "source", None))]
    return []


def normalise_specimens(v) -> list[str | None]:
    """`FieldValue.specimen` of each reading `normalise_field` returns, in the
    same order (None where the reading names no specimen)."""
    if isinstance(v, list):
        return [getattr(fv, "specimen", None)
                for fv in v if getattr(fv, "display", True) is not False]
    if hasattr(v, "value") and getattr(v, "display", True) is not False:
        return [getattr(v, "specimen", None)]
    return [None] * len(normalise_field(v))


def marker_reasons(v) -> dict[str, tuple[str, object]]:
    """Per-source markers for a measurement field: `{source: (kind, reason)}`,
    where kind is «erroneous», «suspect» or «template».

    Both mark a reading a NAMED source publishes, and they differ only in what
    can be shown:

        suspect     the reading does not fit, and we cannot show why  → «(*)»
        erroneous   the reading has been shown to be wrong            → «(!)»
        template    the reading is the standard's computed target,
                    not a measurement of a coin                       → «(§)»

    Neither removes the value from anything. The reading computes as normal and
    reaches the Δ; the marker rides alongside it in the rendered cell with the
    reason in its tooltip. A source's value is never deleted because we judge
    it wrong, and never silently dropped from the arithmetic either — it is
    labelled, and the reader decides what the Δ beneath it is worth.

    `erroneous` wins when an entry somehow carries both: the stronger claim is
    the one already proven.
    """
    out: dict[str, tuple[str, object]] = {}
    if not isinstance(v, list):
        return out
    shown = [fv for fv in v if getattr(fv, "display", True) is not False]
    for fv, src in zip(shown, _reading_labels(shown)):
        if not src:
            continue
        for kind in _MARK_KINDS:
            why = getattr(fv, kind, None)
            if why is not None:
                out[src] = (kind, why)
                break
    return out


def weight_misprints(readings) -> dict[str, object]:
    """{label: Misprint} for the weight readings of a specimen whose source
    misprints its weight (`FieldValue.misprint`), keyed by the labels
    `normalise_field` gives them. Shown beside the reading, never computed."""
    if not isinstance(readings, list):
        return {}
    shown = [fv for fv in readings if getattr(fv, "display", True) is not False]
    return {lab: fv.misprint for fv, lab in zip(shown, _reading_labels(shown))
            if lab and getattr(fv, "misprint", None)}


def weight_extremes(readings, ranges) -> dict[str, str]:
    """{label: kind} for the weight readings a source names as the heaviest /
    lightest of the type (`FieldValue.extreme` → «max» / «min») and for the
    two bounds of each weight range (→ «range_max» / «range_min»), keyed by the
    same labels `normalise_field` and `range_pairs` give them."""
    from .weight_range import ui_key
    out: dict[str, str] = {}
    if isinstance(readings, list):
        shown = [fv for fv in readings if getattr(fv, "display", True) is not False]
        for fv, lab in zip(shown, _reading_labels(shown)):
            ext = getattr(fv, "extreme", None)
            if lab and ext:
                out[lab] = ext
    lo, hi = ui_key("weight_range.lower"), ui_key("weight_range.upper")
    for _v, lab in range_pairs(ranges):
        if lab.endswith(f"({lo})"):
            out[lab] = "range_min"
        elif lab.endswith(f"({hi})"):
            out[lab] = "range_max"
    return out


# A label that cites another work's page for the figure it gives: the figure is
# that work's reading («Jesse 1928, S. 267 (Aarb. 1886 S. 166, 10)» = Hauberg).
_QUOTED_WORKS = (("Aarb. 1886 S.", "Hauberg 1886 (Aarbøger 1886)"),)
# «…, s. 165», «…, s. 84 (after Rasmusson)» — the page closing a label.
_PAGE_TAIL_RE = re.compile(r",\s+[sSp]\.\s*\d[^,]*$")


def _work_of(token: str) -> str | None:
    """The work a paged source label names, without the page; None without one."""
    return _PAGE_TAIL_RE.sub("", token) if _PAGE_TAIL_RE.search(token) else None


def whole_first(field):
    """The weight readings with those of fragments («(f)») moved to the end.
    The first reading stands for the coin where a fineness comes without a
    weight of its own; a fragment's weight must not (Galster 9: Hauberg's
    assay beside SHM's 0,174 g; 2026-12-12)."""
    if not isinstance(field, list):
        return field
    return sorted(field, key=lambda fv: getattr(fv, "fragment", None) is not None)


def primary_value(field) -> float | None:
    """The first value in a measurement field. For scalar form it's the
    only value; for list form it's the first list entry (treated as the
    primary reading). None if the field is empty/None."""
    pairs = normalise_field(field)
    return pairs[0][0] if pairs else None


@dataclass
class DisplayGroup:
    """A renderable group of source readings that all round to the same
    display value. Used to collapse `[(14.447, "Hede"), (14.45, "ucoin")]`
    (which both display as "14,45" at 2 decimals) into ONE rendered
    span with a combined tooltip — and, when this is the ONLY group
    in a field, drop the alt-source styling entirely (single-value
    consensus, just plain text).

    `delta_pct` is populated only for derived-value groups (delta,
    implied_fuss) and carries the percent-deviation context that the
    template needs for colour-class selection (Δ badges) and for the
    > 2 % gate that filters informative implied-Fuß lines.
    """
    value: float                # canonical numeric value (first member)
    sources: list[str]          # ordered, deduped source labels
    is_unanimous: bool = False  # True when this is the SOLE group in its field
    delta_pct: float | None = None  # context for derived-value groups
    display_decimals: int | None = None  # decimals to render this group's value
                                          # at — set when the source reading
                                          # carries more precision than the field
                                          # default (e.g. 3.249 g at weight
                                          # precision 2) or when distinct groups
                                          # would otherwise collapse to identical
                                          # text (None → use template-default
                                          # precision)
    anchor_key: str | None = None  # GROUNDWORK (not yet rendered): a stable
                                   # per-specimen join key = the WEIGHT source(s)
                                   # this reading is anchored to. For the weight
                                   # column it is the weight source itself; for
                                   # the DERIVED columns (weight_fein, delta) it
                                   # is the SAME weight source the value was
                                   # computed from — NOT the combined
                                   # «weight×fineness» derived_source label — so
                                   # a future renderer can align weight ↔ chiста
                                   # ↔ Δ into correlated sub-rows by matching
                                   # anchor_key instead of relying on list
                                   # position. «|»-joined + sorted when a group
                                   # merges several deduped readings.


def _natural_decimals(value: float, lo: int, hi: int) -> int:
    """Smallest decimals `d` in [lo, hi] for which `round(value, d) == value`
    (within float tolerance); `hi` if none qualifies.

    Lets a source reading display at its OWN precision instead of being
    rounded down to the field default — e.g. a Hede weight of 3.249 g returns
    3 (so it renders «3.249», not «3.25»), while 3.16 g returns 2. §3 «store /
    show the source's literal value, never round»."""
    for d in range(lo, hi + 1):
        if abs(round(value, d) - value) < 1e-9:
            return d
    return hi


def make_display_groups(
    pairs: list[tuple[float, str | None]],
    precision: int,
) -> list[DisplayGroup]:
    """Group (value, source) pairs by their semantically-distinct value.

    Two-level grouping precision: source values are grouped at the
    FINER precision `precision + 2` so cross-source attestations that
    differ at the source-publish level (e.g. Hede 2,386 g vs
    NumisMaster 2,39 g — both round to 2.39 at 2 decimals but are
    distinct readings) get separate groups. The `precision` argument
    drives downstream DISPLAY rounding; grouping is finer so
    distinguishable readings aren't collapsed into one tooltip.

    When all pairs collapse to the same finer-precision key, the
    single returned group has `is_unanimous=True` and the renderer
    can drop tooltip+styling (consensus = plain text).

    Each DisplayGroup carries the canonical raw value (first member);
    the template applies its own `decimals=<precision>` formatting.
    When two groups display the same rounded value (e.g. 2.39 and
    2.39 — both ≤2-decimal projections of 2.386 and 2.390), the
    template's adaptive-decimals helper can still distinguish via
    tooltip + alt-source styling.
    """
    if not pairs:
        return []
    # Finer-precision key so distinguishable source readings don't
    # collapse: weight (precision=2) → grouped at 4 decimals;
    # fineness (precision=3) → grouped at 5; diameter (precision=1)
    # → grouped at 3.
    group_precision = precision + 2
    # Members carry (value, source, anchor). `pairs` may be 2-tuples
    # (value, source) — then the anchor defaults to the reading's own
    # source — or 3-tuples (value, source, anchor) where the caller
    # supplies a distinct join anchor (the DERIVED columns pass the
    # WEIGHT source here so weight ↔ derived columns share one key).
    groups: dict[float, list[tuple[float, str | None, str | None]]] = {}
    order: list[float] = []
    for p in pairs:
        v, src = p[0], p[1]
        anchor = p[2] if len(p) > 2 else src
        if v is None:
            continue
        key = round(v, group_precision)
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append((v, src, anchor))

    is_unanimous = len(order) == 1
    out: list[DisplayGroup] = []
    for key in order:
        members = groups[key]
        canonical = members[0][0]
        srcs: list[str] = []
        anchors: list[str] = []
        for _, src, anch in members:
            if src:
                for tok in src.split("\n"):
                    tok = tok.strip()
                    if tok and tok not in srcs:
                        srcs.append(tok)
            if anch:
                for tok in anch.split("\n"):
                    tok = tok.strip()
                    if tok and tok not in anchors:
                        anchors.append(tok)
        out.append(DisplayGroup(value=canonical, sources=srcs,
                                is_unanimous=is_unanimous,
                                anchor_key=("|".join(sorted(anchors)) or None)))

    # Display-decimals (§3 — never round a source reading below its own
    # precision). Show every value at the MAX natural precision across the
    # groups: `fmt_num` strips trailing zeros per value, so a uniform
    # `decimals = needed` renders each source value exactly (3.16 → «3.16»,
    # 3.249 → «3.249») without padding noise, and floors at the field
    # default `precision`. This also subsumes the old anti-collapse rule:
    # two readings that round to identical text at `precision` (e.g. 2.386
    # and 2.390 both → «2.39» at decimals=2) must differ in a sub-`precision`
    # digit, so at least one has a higher natural precision → `needed` rises
    # and the groups stay visually distinct. Applies to the unanimous case
    # too (a lone 3.249 reading no longer rounds to 3.25).
    needed = max((_natural_decimals(g.value, precision, group_precision)
                  for g in out), default=precision)
    if needed > precision:
        for g in out:
            g.display_decimals = needed
    return out


def _seg_rle(rows: list[dict], field: str, ndigits: int, base_dec: int = 0,
             src_field: str = "sources", group_field: str | None = None,
             fin_anchor: bool = False) -> list[dict]:
    """Run-length-encode `rows` by the rounded value of `field`.

    Consecutive rows whose `field` value rounds equal collapse into ONE
    segment `{value, span, sources, delta_pct, decimals}` — the segment then
    renders as a single cell that visually spans `span` sub-rows. Sources are
    unioned across the merged rows (read from `src_field` — повна uses the raw
    WEIGHT source, while the DERIVED columns чиста/Δ read a «weight × fineness»
    derived-source label so their tooltip shows what each value was computed
    from); delta_pct is carried from the first contributing row (used only by
    the Δ column for its colour class); `decimals` is each value's own natural
    precision floored at `base_dec` (§3 — never round below the source's).

    `group_field` (optional) confines merges to WITHIN a group: two consecutive
    rows merge only when both their `field` value AND their `group_field` value
    are equal. повна / чиста / Δ pass group_field="fineness" so a value is NEVER
    merged across a проба boundary — two specimens that happen to share a weight
    but sit under different fineness readings (e.g. 3.49 g at .986 and 3.49 g at
    .972) each keep their own sub-row instead of collapsing into one span.
    """
    segs: list[dict] = []
    for i, r in enumerate(rows):
        v = r.get(field)
        key = round(v, ndigits) if v is not None else None
        gkey = None
        if group_field is not None:
            gv = r.get(group_field)
            gkey = round(gv, 5) if gv is not None else None
            # a whole coin's value is not merged with a fragment's equal one:
            # the «(f)» would cover both
            if key is not None:
                gkey = (gkey, bool(r.get("frag")))
        if segs and segs[-1]["_key"] == key and segs[-1]["_gkey"] == gkey:
            segs[-1]["span"] += 1
            for s in r.get(src_field) or []:
                if s and s not in segs[-1]["sources"]:
                    segs[-1]["sources"].append(s)
            for s in (r.get("sources") or []) + ((r.get("fin_anchor") or []) if fin_anchor else []):
                if s and s not in segs[-1]["anchor"]:
                    segs[-1]["anchor"].append(s)
            if segs[-1].get("delta_pct") is None and r.get("delta_pct") is not None:
                segs[-1]["delta_pct"] = r.get("delta_pct")
        else:
            dec = _natural_decimals(v, base_dec, base_dec + 3) if v is not None else base_dec
            segs.append({"_key": key, "_gkey": gkey, "value": v, "span": 1, "r0": i,
                         # a copper sub-row (fineness < COPPER_MAX_FINENESS):
                         # its cells are shaded and its derived values blank
                         "cu": r.get("metal_code") == 2,
                         "sources": [s for s in (r.get(src_field) or []) if s],
                         # `anchor` is always the raw WEIGHT source, even on the
                         # derived columns whose `sources` is a «computed from …»
                         # label. It is the join key a marker travels along: a
                         # fine weight and a Δ derived from a marked reading
                         # carry the mark, exactly as «(?)» propagates, while a
                         # sub-row computed from an unmarked specimen stays clean.
                         "anchor": [s for s in (r.get("sources") or [])
                                    + ((r.get("fin_anchor") or []) if fin_anchor else []) if s],
                         "delta_pct": r.get("delta_pct"), "decimals": dec})
    return segs


def _assays_lend_no_fineness(raw, fineness_pairs) -> bool:
    """True when ONE source gives all of the coin's fineness readings and they
    differ (a printed range, or several assays of the type). Which of them
    belongs to a weight from another source is not known, so such a weight
    borrows none of them (curator 2026-11-28: the skærv Galster 6, Galster
    1966's assays 334 / 413 against the Lindahl and Numista weights; the
    Flensburg Dreiling, Lindahl's «675/1000—759/1000» against the Numista
    weight). A weight of that same source still pairs with its readings.
    The `raw` argument is kept for the call sites."""
    pairs = [(round(v, 5), s) for v, s in fineness_pairs if v is not None]
    return len({v for v, _ in pairs}) >= 2 and len({s for _, s in pairs}) == 1


def _build_measurement_rows(cc, fineness_pairs, grid_unit_g=None, frac_k=1.0) -> None:
    """Populate cc.msr_* — per-specimen measurement sub-rows + per-column
    run-length segments. Only meaningful (and rendered) when msr_n > 1.

    Diameter is deliberately NOT a sub-row axis: specimen-to-specimen
    diameter spread is wear / handling noise, not a standard difference, so
    it neither splits sub-rows nor renders as a merged sub-column. It keeps
    its own deduped column via `diameter_groups`.

    The проба (fineness) column IS aligned with the sub-rows: each row's
    fineness is derived from its own fein / rough and SNAPPED to the nearest
    canonical reading in fineness_pairs, so the проба value on a row matches the
    fineness that produced that row's чиста. A coin with two fineness readings
    (e.g. .750 hede on three specimens, .764 galster on one) shows .750 spanning
    the first three sub-rows and .764 on the fourth — exactly aligned with чиста.
    Per-value source attribution comes from fineness_groups (the fineness field's
    OWN sources), NEVER the per-specimen weight sources."""
    pf = fineness_pairs[0][0] if fineness_pairs else None
    # More than two distinct readings → a weight-only row shows no проба
    # (same rule as the fallback in compute_coin).
    if len({round(v, 5) for v, _ in fineness_pairs if v is not None}) > 2:
        pf = None
    if _assays_lend_no_fineness(cc.raw, fineness_pairs):
        pf = None
    # Canonical fineness readings (deduped values) to snap each row's derived
    # fineness onto — keeps the displayed value clean (.750, not .74999 float
    # noise) and maps it to the right catalogue reading.
    _fin_vals = sorted({round(v, 5) for v, _ in fineness_pairs if v is not None})

    def _rowfin(rough, fine, fallback):
        if rough and fine and rough > 0 and _fin_vals:
            raw = fine / rough
            return min(_fin_vals, key=lambda fv: abs(fv - raw))
        return fallback

    # Per-row source attribution differs by column: повна (rough) → the raw
    # WEIGHT source; чиста / Δ → the «weight × fineness» DERIVED-source label
    # (so their tooltip shows what the value was computed from, not just the
    # weight source). проба sources are overridden below from fineness_groups.
    rows: list[dict] = [{
        "rough": cc.primary_weight_rough_g, "fine": cc.weight_fein_g,
        "delta": cc.delta_g, "delta_pct": cc.delta_pct,
        "fineness": _rowfin(cc.primary_weight_rough_g, cc.weight_fein_g, pf),
        "sources": [cc.primary_weight_source] if cc.primary_weight_source else [],
        "fine_src": [cc.primary_derived_source] if cc.primary_derived_source else [],
        "delta_src": ([cc.primary_weight_source] if cc.primary_weight_source else [])
                     if cc.delta_basis == "rauh" else
                     ([cc.primary_derived_source] if cc.primary_derived_source else []),
        "fin_anchor": ([f"fin:{cc.primary_fin_used_source}"]
                       if cc.primary_fin_used_source else []),
    }]
    for ca in cc.alts:
        r_rough = ca.weight_rough_g if ca.weight_rough_g is not None else cc.primary_weight_rough_g
        rows.append({
            "rough": r_rough, "fine": ca.weight_fein_g,
            "delta": ca.delta_g, "delta_pct": ca.delta_pct,
            "fineness": _rowfin(r_rough, ca.weight_fein_g,
                                ca.fineness if ca.fineness is not None else pf),
            "sources": [ca.source] if ca.source else [],
            "fine_src": [ca.derived_source] if ca.derived_source else [],
            "delta_src": ([ca.source] if ca.source else [])
                         if cc.delta_basis == "rauh" else
                         ([ca.derived_source] if ca.derived_source else []),
            "fin_anchor": [f"fin:{ca.fin_source}"] if ca.fin_source else [],
        })
    # Dedup TRUE duplicates (identical across all four fields) — union every
    # per-column source list so a merged sub-row keeps all its provenance.
    # A fragment's sub-row stays apart from an unmarked one of equal weight.
    deduped: list[dict] = []
    for r in rows:
        r["frag"] = any((cc.weight_marks.get(s) or ("",))[0] == "fragment"
                        for s in r["sources"])
        k = (*(round(r[f], 5) if r[f] is not None else None
               for f in ("rough", "fine", "delta", "fineness")), r["frag"])
        for d in deduped:
            if d["_k"] == k:
                for sf in ("sources", "fine_src", "delta_src", "fin_anchor"):
                    for s in r.get(sf) or []:
                        if s not in d[sf]:
                            d[sf].append(s)
                break
        else:
            r["_k"] = k
            deduped.append(r)
    # Sort by fineness FIRST, then weight — проба is the primary grouping axis
    # (curator: «сортування проб пріоритетніше за сортування ваг»). Rows sharing
    # a fineness stay CONTIGUOUS so the проба run-length merges into ONE spanning
    # cell even when that fineness sits on a lighter specimen than another
    # reading — e.g. c3h2: .986 on both 6.981 and 6.98, .968 on a 6.981 that
    # would otherwise split the two .986 rows apart. Higher fineness first;
    # heaviest weight first within a fineness group.
    # A sub-row without a fineness reads as billon on a silver-standard type,
    # so it closes the billon block and copper sub-rows follow it (curator
    # 2026-11-03); elsewhere it still sorts last.
    _nofin = COPPER_MAX_FINENESS if cc.raw.metal in ("silver", "billon", "silver_billon") else 0.0
    deduped.sort(key=lambda r: (-(r["fineness"] if r["fineness"] is not None else _nofin),
                                -(r["rough"] or 0.0), r["frag"]))
    cc.msr_n = len(deduped)
    # N/Marck per specimen (fraction-normalised): grid_unit_g / (weight / k),
    # one from the rough weight, one from the fine. Same source/anchor keys as
    # the weight columns so their run-length segments merge identically and the
    # markers propagate unchanged.
    if grid_unit_g:
        for r in deduped:
            _rw, _fw = r.get("rough"), r.get("fine")
            r["n_rough"] = (grid_unit_g / (_rw / frac_k)
                            if _rw and _rw > 0 else None)
            r["n_fine"] = (grid_unit_g / (_fw / frac_k)
                           if _fw and _fw > 0 else None)
    # Each sub-row names its own metal when the readings of a silver-standard
    # type fall into more than one class (curator 2026-10-26, copper added
    # 2026-11-03): 1 = silver (≥ .500), 0 = billon, 2 = copper (< .010 —
    # Heljeback 2016 records a silver content below 1 % as «0 lod» and calls
    # such pieces «mer eller mindre ren koppar»), None without a fineness.
    cc.msr_metal_segs = []
    build_metal_segs = False
    if cc.raw.metal in ("silver", "billon", "silver_billon"):
        for r in deduped:
            f = r.get("fineness")
            r["metal_code"] = (None if f is None else 1 if f >= 0.5
                               else 2 if f < COPPER_MAX_FINENESS else 0)
        codes = {r["metal_code"] for r in deduped} - {None}
        if len(codes) > 1 or cc.raw.metal == "silver_billon":
            # Rows without a fineness on a type that shows several metals
            # read as billon (curator 2026-10-26).
            if len(codes) > 1:
                for r in deduped:
                    if r["metal_code"] is None:
                        r["metal_code"] = 0
            build_metal_segs = True
        # Copper sub-rows: no silver target, so the fine weight, Δ and pieces
        # per fine mark are not shown (Heljeback 2016 on the copper sterlings:
        # weight and fine weight «saknar … betydelse»).
        for r in deduped:
            if r.get("metal_code") == 2:
                r["fine"] = r["delta"] = r["delta_pct"] = r["n_fine"] = None
    # повна / чиста / Δ merge only WITHIN a проба group (group_field="fineness")
    # — a weight shared by two specimens under different fineness readings is
    # NOT collapsed into one span. проба itself IS the grouping axis (no
    # group_field) and keeps its spanning merge.
    cc.msr_weight_segs   = _seg_rle(deduped, "rough", 4, base_dec=2, group_field="fineness")
    cc.msr_fein_segs     = _seg_rle(deduped, "fine", 7, base_dec=5, src_field="fine_src", group_field="fineness", fin_anchor=True)
    cc.msr_delta_segs    = _seg_rle(deduped, "delta", 7, base_dec=5, src_field="delta_src", group_field="fineness",
                                    fin_anchor=cc.delta_basis != "rauh")
    cc.msr_fineness_segs = _seg_rle(deduped, "fineness", 5, base_dec=3)
    if build_metal_segs:
        cc.msr_metal_segs = _seg_rle(deduped, "metal_code", 0)
    # N/Marck sub-columns mirror the weight columns' source attribution:
    # повна reads the raw WEIGHT source (default src_field), чиста reads the
    # «weight × fineness» derived-source label (src_field="fine_src").
    cc.msr_stop_rough_segs = _seg_rle(deduped, "n_rough", 2, base_dec=2,
                                      group_field="fineness")
    cc.msr_stop_fine_segs = _seg_rle(deduped, "n_fine", 2, base_dec=2,
                                     src_field="fine_src", group_field="fineness", fin_anchor=True)
    # проба source attribution: the fineness's OWN sources (fineness_groups),
    # keyed by value — NEVER the per-specimen weight sources. A single reading
    # (curator-inferred or single-sourced) still carries its source so the
    # tooltip shows provenance; the template colours it normal vs orange by the
    # NUMBER of distinct fineness segments (1 → normal .fin-src, ≥2 → .fin-alt).
    fin_src = {round(g.value, 5): list(g.sources) for g in cc.fineness_groups}
    for seg in cc.msr_fineness_segs:
        v = seg.get("value")
        seg["sources"] = fin_src.get(round(v, 5), []) if v is not None else []
    # Shortened list: each segment also carries how many KEPT sub-rows it
    # covers (`span_s`; 0 → hidden while shortened). Segments are contiguous
    # row ranges, so the kept rows of one segment still share its value.
    keep = _msr_short_rows(deduped, cc.weight_marks)
    cc.msr_short_n = len(keep) if keep else 0
    if keep:
        # A citation that belongs only to hidden specimens is hidden with them:
        # its ref opens with the reading's source label («…, Nr 78») followed
        # by a non-alphanumeric character, so «Nr 7» never claims «Nr 78».
        shown = {lb for i in keep for lb in deduped[i].get("sources") or []}
        cut = {lb for i, r in enumerate(deduped) if i not in keep
               for lb in r.get("sources") or []} - shown

        def _owned(ref: str, labels: set) -> bool:
            return any(ref == lb or (ref.startswith(lb) and not ref[len(lb)].isalnum())
                       for lb in labels)

        cc.msr_cut_refs = {src.ref for src in (cc.raw.sources or [])
                           if src.ref and _owned(src.ref, cut)
                           and not _owned(src.ref, shown)}
        for segs in (cc.msr_weight_segs, cc.msr_fein_segs, cc.msr_delta_segs,
                     cc.msr_fineness_segs, cc.msr_stop_rough_segs,
                     cc.msr_stop_fine_segs, cc.msr_metal_segs):
            for seg in segs:
                seg["span_s"] = sum(1 for i in range(seg["r0"], seg["r0"] + seg["span"])
                                    if i in keep)


def _fineness_txt(lot: float) -> str:
    """Lot as a decimal fineness of the acts' count (16 Lot = 1), written
    from the point: at least three decimals, the exact value when it ends
    within five (.5625, .750, .71875), five when it does not (13 9/19 Lot →
    .84211) — the card's convention (CLAUDE.md §3, curator 2026-11-30)."""
    v = lot / 16
    s = f"{v:.5f}"
    if abs(round(v, 5) - v) < 1e-12:
        s = s.rstrip("0")
        if len(s.split(".")[1]) < 3:
            s = f"{v:.3f}"
    return s[1:] if s.startswith("0") else s


def _apply_standards(cc, coin, fuss, weight_pairs, fineness_pairs, grid_unit_g) -> None:
    """Measure every weight reading against the coin's standards (curator
    2026-12-10; docs/research/flensborg_dreiling_427_standards_grid.md).

    A standard = norm (N pieces per weighed mark, L Lot in the acts' count) +
    S, the real fineness in Lot of the silver the mint counted as 16. Its
    targets: rough = mark / N; real fineness = L × S / 256; fine = rough ×
    real fineness (unknown when S is). Each weight stands under the standard(s)
    whose rough target is nearest — standards sharing one rough target take
    the same weights, so a weight can stand under several. Per row: fine by
    the type's chemical assay(s) (a range for two: the assay belongs to the
    type, not to a known piece), fine by the standard's real fineness
    (derived, shown in «[ ]»), Δ = that − the fine target (equal to the Δ of
    the rough weight), or on the rough weight when S is unknown. Pieces per
    fine mark come from the chemical assay."""
    mark = grid_unit_g or 233.856
    std = []
    for i, ref in enumerate(coin.standards):
        n = fuss.norms.get(ref.norm)
        if n is None:
            raise ValueError(f"{coin.id}: standard norm {ref.norm!r} not in fuss {fuss.name!r} norms")
        sr = mark / n.pieces
        pt = n.lot * ref.s / 256 if ref.s is not None else None
        std.append({"i": i, "norm": ref.norm, "pieces": n.pieces, "lot": n.lot,
                    "lot_label": n.lot_label, "status": n.status, "act": n.act,
                    "s": ref.s, "pt": pt, "sr": sr,
                    "sf": sr * pt if pt is not None else None,
                    "sf_nominal": sr * n.lot / 16,
                    "fin_txt": _fineness_txt(n.lot)})
    assays = sorted({round(v, 5) for v, _ in fineness_pairs if v is not None}, reverse=True)
    fsrc = {round(g.value, 5): list(g.sources) for g in cc.fineness_groups}
    cc.std_assays = [{"value": a, "sources": fsrc.get(a, [])} for a in assays]
    f_label = next((s for _, s in fineness_pairs if s), None)
    # One sub-row per weight value; the sources that give the same weight
    # share it (as the measurement rows do).
    merged: dict[float, list[str]] = {}
    for w, lb in weight_pairs:
        if w:
            labs = merged.setdefault(round(w, 5), [])
            if lb and lb not in labs:
                labs.append(lb)
    readings = sorted(merged.items(), key=lambda x: -x[0])
    rows, groups = [], []
    for s in std:
        mine = []
        for w, labs in readings:
            best = min(abs(w - x["sr"]) for x in std)
            if abs(abs(w - s["sr"]) - best) < 1e-9:
                mine.append((w, labs))
        groups.append({**s, "span": len(mine)})
        for w, labs in mine:
            lb = labs[0] if labs else None
            chem = [w * a for a in assays]
            fine_std = w * s["pt"] if s["pt"] is not None else None
            if s["sf"] is not None:
                d = fine_std - s["sf"]
                dp = d / s["sf"] * 100
                basis = "fein"
            else:
                d = w - s["sr"]
                dp = d / s["sr"] * 100
                basis = "rauh"
            rows.append({
                "grp": s["i"], "rough": w, "sources": list(labs),
                "anchor": list(labs),
                "chem_lo": min(chem) if chem else None,
                "chem_hi": max(chem) if chem else None,
                "chem_src": ([DERIVED_SEP.join(("marker.derived_split", x, f_label)) for x in labs]
                             if f_label else []),
                "fine_std": fine_std, "delta": d, "delta_pct": dp, "basis": basis,
                "n_rough": mark / w,
                "n_fine_lo": mark / max(chem) if chem else None,
                "n_fine_hi": mark / min(chem) if chem else None,
            })
    cc.std_mode = True
    cc.std_rows = rows
    cc.std_groups = groups
    cc.msr_n = len(rows)
    cc.msr_short_n = 0


# A reading below this fineness is copper, not billon: Heljeback 2016
# (Metallanalyser av mynt 2016:1) records a silver content under 1 % as
# «0 lod» (curator 2026-11-03).
COPPER_MAX_FINENESS = 0.01

# A coin whose specimens show this many distinct finenesses or more opens with
# a shortened list (curator 2026-10-26); «show all» expands it in place.
MSR_SHORT_MIN_FINENESSES = 6


def _msr_short_rows(rows: list[dict], weight_marks: dict) -> set[int] | None:
    """Indices of the sub-rows the shortened list keeps: the two highest and
    the two lowest finenesses, the two heaviest and the two lightest weights
    (a weight marked «(*)» or «(!)» — a fragment, a shown error — does not
    count as lightest). One specimen may answer several of these. None when
    the coin has fewer than MSR_SHORT_MIN_FINENESSES finenesses or the
    selection is every row anyway."""
    fins = {round(r["fineness"], 5) for r in rows if r.get("fineness") is not None}
    if len(fins) < MSR_SHORT_MIN_FINENESSES:
        return None
    marked = {src for src, (kind, _) in (weight_marks or {}).items()
              if kind in ("suspect", "erroneous", "fragment")}
    idx = range(len(rows))
    by_fin = sorted((i for i in idx if rows[i].get("fineness") is not None),
                    key=lambda i: rows[i]["fineness"])
    by_w = sorted((i for i in idx if rows[i].get("rough") is not None),
                  key=lambda i: rows[i]["rough"])
    light = [i for i in by_w if not set(rows[i].get("sources") or []) & marked]
    keep = set(by_fin[:2] + by_fin[-2:] + by_w[-2:] + light[:2])
    return keep if len(keep) < len(rows) else None


@dataclass
class ComputedAlt:
    """Per-source alternative measurement set with derived values
    computed coherently from THAT source's reading. Inputs come from a
    matching list-form entry on the coin; missing fields fall
    back to the primary so derived calculations always have a complete
    (weight, fineness) pair from the same logical reading.

    Display fields (`weight_rough_g`, `fineness`, `diameter_mm`) only
    carry a value when the alt explicitly differs from primary — so
    the template can decide whether to render an alt annotation in
    each cell."""
    source: str = ""
    # Display values — non-None only when alt explicitly overrides primary
    weight_rough_g: float | None = None
    fineness: float | None = None
    diameter_mm: float | None = None
    # Derived (always computed when inputs allow)
    weight_fein_g: float | None = None
    delta_g: float | None = None
    delta_pct: float | None = None
    within_remedium: bool | None = None
    implied_fuss: float | None = None
    # Tooltip label naming BOTH sources used for the derived Feingewicht
    # (weight source + the fineness source actually used, own or fallback).
    derived_source: str | None = None
    # The fineness reading the derived values were computed with (its source
    # label), so a mark on that reading reaches them as one on the weight does.
    fin_source: str | None = None


@dataclass
class ComputedCoin:
    """A coin with its computed numerical fields added."""
    raw: Coin                              # original input
    fuss: Fuss                           # resolved fuss reference
    # Primary measurement readings — first entry of each list-form field
    # (or the bare scalar). Always available as a float for templates that
    # don't know about list-form. Source is None when scalar form is used.
    primary_weight_rough_g: float | None = None
    primary_weight_source: str | None = None
    primary_fineness: float | None = None
    primary_fineness_source: str | None = None
    # The fineness reading the PRIMARY derived values used (see ComputedAlt.fin_source).
    primary_fin_used_source: str | None = None
    primary_diameter_mm: float | None = None
    primary_diameter_source: str | None = None
    # Source label for derived weight_fein_g / delta. When the same source
    # supplied both primary weight and primary fineness, it's that source's
    # name. When they differ, it's a combined "weight from X, fineness from
    # Y" label so the rendered tooltip still shows full provenance.
    primary_derived_source: str | None = None
    weight_fein_g: float | None = None     # primary rough × primary fineness
    soll_fein_g: float | None = None       # from fuss.fractions[fraction]
    soll_rau_g: float | None = None        # for gold
    delta_g: float | None = None           # actual − target
    # "fein" (default): Δ = fine weight − fine target. "rauh": the phase's
    # fineness is unknown (soll_fein_by_phase null) → Δ on the rough weight.
    delta_basis: str = "fein"
    delta_unverified: bool = False    # drives the (?) on the Δ cell
    delta_pct: float | None = None         # delta / target × 100
    within_remedium: bool | None = None    # |delta_pct| ≤ 1.0
    implied_fuss: float | None = None     # actual Münzfuß back-computed from metal content
    has_manual_implied: bool = False      # true if fuss_refs already documents an "Ist-Wert" note
    # Catalog refs grouped by prefix; each group is (label, [values], tooltip).
    # Rendered in template, one group per line: "KM# 77, 77.1, 77.2".
    # `tooltip` is set on register-qualified KM prefixes («KM-DK#»,
    # «KM-SH#») to explain which Krause register volume the number
    # belongs to. None for bare prefixes.
    catalog_groups: list[tuple[str, list[str], str | None]] = field(default_factory=list)
    # Marks on single catalogue numbers, keyed «<prefix>|<value>» →
    # (kind, reason): «suspect» / «erroneous» for a member source's marked
    # number shown beside the class's own (Coin.catalog_alts, reason = I18nText),
    # «unverified» for a class number only a «(?)» mark supplies
    # (Coin.catalog_unverified; reason = [(source, its own text), …], None →
    # the generic «(?)» tooltip).
    catalog_marks: dict[str, tuple[str, object]] = field(default_factory=dict)
    # True if any input (weight_rough or fineness) is unverified, in which case
    # ALL derived values (weight_fein, delta, implied_fuss) inherit the (?)
    # marker — they sit on a non-primary base.
    derived_unverified: bool = False
    # Per-source alternative measurements with derived values computed
    # for each (Feingewicht, delta) — preserves provenance when sources
    # disagree on weight/fineness/diameter. Populated from non-primary
    # entries in list-form measurement fields.
    alts: list[ComputedAlt] = field(default_factory=list)
    # Display-level grouping of all readings (primary + alts) by rounded
    # value. Each group → one rendered span: when sources agree on value,
    # they collapse into one entry with combined tooltip; when ALL
    # sources agree (single group), template renders plain text without
    # alt-source styling. See make_display_groups() above.
    weight_groups: list[DisplayGroup] = field(default_factory=list)
    fineness_groups: list[DisplayGroup] = field(default_factory=list)
    diameter_groups: list[DisplayGroup] = field(default_factory=list)
    # Per-source markers for the three measurement columns: {source: (kind,
    # reason)}, kind «erroneous» (shown to be wrong) or «suspect» (does not
    # fit, and we cannot show why). Purely presentational — the readings they
    # mark are in the groups above and in every derived value like any other.
    # The template matches a group's sources against these to hang «(!)» or
    # «(*)» beside the figure, with the reason in the tooltip.
    weight_marks: dict[str, tuple[str, object]] = field(default_factory=dict)
    fineness_marks: dict[str, tuple[str, object]] = field(default_factory=dict)
    diameter_marks: dict[str, tuple[str, object]] = field(default_factory=dict)
    # Weight readings that are the heaviest / lightest the source gives for
    # the type: {label: "max" | "min" | "range_max" | "range_min"} — a
    # FieldValue.extreme, or a bound of a weight_range_g. Rendered ▲ / ▼.
    weight_extremes: dict[str, str] = field(default_factory=dict)
    # {label: Misprint} — the wrong figure a source prints for the same
    # specimen, shown beside the right one with «(!)».
    weight_misprints: dict[str, object] = field(default_factory=dict)
    weight_fein_groups: list[DisplayGroup] = field(default_factory=list)
    # Per-source Δ values, collapsed by rounded delta_g. Each group carries
    # delta_pct on it (computed from the canonical value ÷ soll_fein) so
    # the template can pick the colour class without re-deriving.
    delta_groups: list[DisplayGroup] = field(default_factory=list)
    # Per-source implied Fuß values, filtered to entries where |delta_pct|
    # > 2 (small deviations make the implied Fuß ≈ declared Fuß and add no
    # information). Group key = rounded implied_fuss; sources combined.
    # Empty when no source's reading meaningfully deviates from the standard.
    implied_fuss_groups: list[DisplayGroup] = field(default_factory=list)
    # --- Measurement sub-rows (rendered only when msr_n > 1) ---
    # One row per distinct specimen/reading (primary + alts, deduped by the
    # full rough/fein/delta/fineness/diameter tuple). Each per-column list is
    # run-length-encoded, so consecutive rows with an equal value merge into
    # ONE segment that visually spans `span` sub-rows (the «sub-column» look —
    # e.g. one проба value for three weight rows). Rows are sorted to cluster
    # equal fineness so the vertical merges come out contiguous. Each segment
    # dict: {value, span, sources, delta_pct, decimals}. Diameter is NOT a
    # sub-row axis (see _build_measurement_rows) — it keeps diameter_groups.
    msr_n: int = 0
    msr_short_n: int = 0          # rows of the shortened list; 0 = no shortening
    # Standards mode (Coin.standards, curator 2026-12-10): the row measures each
    # weight reading against the norm(s) the type can be regarded as struck to,
    # with the real fineness S of the mint's «pure» silver. Rendered by its own
    # template branch (Lybsk Møntfod period 0 only, by data).
    std_mode: bool = False
    std_rows: list[dict] = field(default_factory=list)
    std_groups: list[dict] = field(default_factory=list)
    std_assays: list[dict] = field(default_factory=list)
    msr_cut_refs: set = field(default_factory=set)   # citations hidden with them
    msr_weight_segs: list[dict] = field(default_factory=list)
    msr_fein_segs: list[dict] = field(default_factory=list)
    msr_delta_segs: list[dict] = field(default_factory=list)
    msr_fineness_segs: list[dict] = field(default_factory=list)
    msr_metal_segs: list[dict] = field(default_factory=list)   # silver_billon only
    # N pieces per Cöllnische Marck (fraction-normalised), one from the rough
    # (rauh) weight, one from the fine (fein) weight — the actual coins-per-mark
    # implied by each specimen. Per-specimen run-length segments mirror
    # msr_weight_segs / msr_fein_segs exactly (same grouping, sources, anchor,
    # marks) so markers propagate for free; the single-reading path uses the
    # *_groups lists below.
    msr_stop_rough_segs: list[dict] = field(default_factory=list)
    msr_stop_fine_segs: list[dict] = field(default_factory=list)
    stop_rough_groups: list[DisplayGroup] = field(default_factory=list)
    stop_fine_groups: list[DisplayGroup] = field(default_factory=list)

    def __getattr__(self, name):
        """Proxy to raw for convenience."""
        return getattr(self.raw, name)


# ---------------------------------------------------------------------
# Catalog grouping — collects named fields + parses cat.others into a
# stable, prefix-grouped, deduplicated list. Used by the renderer to lay
# out the «Каталог» column with one prefix per row.
# ---------------------------------------------------------------------

_OTHERS_PREFIX_ALIASES = {"FL": "Fritze Lindahl"}

import re  # noqa: E402

# Display label for each named catalog field. Ordering doesn't matter
# for output (the render order is driven by `_PREFIX_PRIORITY` below).
# The field must exist on the `CatalogRefs` schema in
# `scripts/lib/schema.py` — adding an entry here without the schema
# field is a no-op (the lookup returns None).
_NAMED_FIELDS: list[tuple[str, str]] = [
    ("km", "KM"),
    ("hede", "Hede"),
    ("sieg", "Sieg"),
    # Sieg / Friedberg number in the other country volume (schema
    # sieg_denmark … fr_norway): labelled the way the source names the volume
    # («Sieg-13 (Norway)», Bruun lot 13202).
    ("sieg_denmark", "Sieg (Denmark)"),
    ("sieg_norway", "Sieg (Norway)"),
    ("schou", "Schou"),
    ("lange", "Lange"),
    ("fr", "Fr"),
    ("fr_denmark", "Fr (Denmark)"),
    ("fr_norway", "Fr (Norway)"),
    ("dav", "Dav"),
    # Bruun catalogue references — both schema field names map to the same
    # «Bruun#» display prefix:
    #   * `bruun_collection_id` — canonical V2 schema field (populated by
    #     `build_bruun_denmark_seed.py`); the Niels Lassen Bruun 1928
    #     «Beskrivelse over Danske og Norske Mønter» collection number.
    #     One-per-Krause-sub-variant for typical Christian-IV..Christian-X
    #     coinage; list-form when CLAUDE.md §9a multi-specimen merges
    #     several Bruun cabinet entries into a single coin row.
    #   * `bruun_lot` — legacy V1 ucoin-builder field name carrying the
    #     same Bruun-XXXX collection number under a different key. Values
    #     are aliases when both are set; the cat-group dedupe collapses
    #     them automatically (`add()` skips duplicates within a prefix).
    # `_PREFIX_PRIORITY["Bruun"] = 80` slots both after FP (65) and Dav
    # (70), matching the order Bruun PDFs print: «… Fr, KM, Hede, Sieg,
    # Schou, FP, Bruun-XXXX».
    ("bruun_collection_id", "Bruun"),
    ("bruun_lot", "Bruun"),
    # Galster — Danish-Norwegian numismatic catalogue (Georg Galster
    # series via danskmoent.dk). Routinely populated on coins seeded
    # from `scripts/cache/danskmoent/galster/` via the V1+V2 galster
    # builders. Was missing from this list pre-2026-05-22 — coins
    # whose only catalog ref was Galster (e.g. Christian II Nobel
    # 1516/1518 via c2g37, Hans/Frederik I Galster series) had an
    # empty catalog column despite the source URL being a Galster
    # page. `_PREFIX_PRIORITY` already had a slot for it (270),
    # confirming this is a missing-field bug rather than a missing-
    # priority bug. 120 final entries carry catalog.galster; 54 of
    # those have NO other rendered catalog field.
    ("galster", "Galster"),
    # FP — Frank Pedersen, «Christian den VII's mønter 1766-1808/1812»
    # (Copenhagen 2017; Bruun bibliography). Routinely cited
    # alongside Hede/Sieg/Schou in the Bruun PDFs on Christian VII issues.
    # `_PREFIX_PRIORITY` slot 65 places it between Fr (60) and Dav (70) —
    # both are gold-trade-coin / world-crowns adjacencies that pair well
    # with FP's Danish gold + speciedaler Christian-VII focus.
    ("fp", "FP"),
    # MB — Madai / Bach «Vollständiges Thaler-Cabinet» (18th-c. German-states
    # + Schleswig-Holstein thaler/gold catalogue), surfaced by NumisMaster as
    # its «MB#» catalog-number field. Was missing from this list although
    # `_PREFIX_PRIORITY["MB"] = 100` already reserved a slot AND the schema has
    # a `mb` field — the same missing-field (not missing-priority) bug the
    # galster note above describes: coins whose source index was MB# (e.g. the
    # Christian III Goldgulden 1547, MB# 57 / Schou 1352, numismaster MC_167747)
    # rendered an empty catalog cell. Adding the mapping surfaces every
    # catalog.mb value.
    ("mb", "MB"),
    # Regional / specialist catalogues that have a schema slot but had no
    # render mapping — the same missing-field bug as galster / mb above.
    # Measured 2026-10-16 across data/v2/final: behrens 216, skaare 205,
    # nmd 159, welter 153, bergsoe 64, fiala 29, jensen_skjoldager 26,
    # jesse 11, gaedechens 9, thomsen 7, hauberg 7, aagaard (KMM) — 47 coins
    # on the Denmark page had an EMPTY catalogue cell because their only
    # index sat in one of these. Labels follow the source's own print form
    # (Bruun: «NMD-53», «JS-…», «Skaare-…», «Schive-X:14»). The three
    # `schive: rn` values (a mis-parse of the mintmaster name «Hans Schivern
    # Knoph») were removed 2026-10-17 before `schive` was added here.
    ("nmd", "NMD"),
    ("schive", "Schive"),
    ("skaare", "Skaare"),
    ("jensen_skjoldager", "Jensen/Skjoldager"),
    ("bergsoe", "Bergsøe"),
    ("thomsen", "Thomsen"),
    ("hauberg", "Hauberg"),
    ("aagaard", "Aagaard"),
    ("behrens", "Behrens"),
    ("welter", "Welter"),
    ("fiala", "Fiala"),
    ("gaedechens", "Gaedechens"),
    ("jesse", "Jesse"),
    ("kreber", "Kreber"),
]

# Register tooltip text per Krause register code. Used by
# _compute_catalog_groups when emitting register-prefixed KM tokens.
# Mirrors the Numista «issuer» semantics for the major Scandinavian
# / German-states Krause volumes our project touches.
# Tooltip KEYS (ui.yml) for a register-qualified «KM-<reg>#»: which Krause
# volume, and — `_inferred` — that the source gave a bare number whose volume
# was read off the issuing entity.
_KM_REGISTER_TOOLTIP: dict[str, str] = {
    "DK": "marker.km_dk", "SH": "marker.km_sh", "NO": "marker.km_no",
    "GLÜ": "marker.km_glu", "HGR": "marker.km_hgr", "GOTT": "marker.km_gott",
    "SOND": "marker.km_sond", "PLÖN": "marker.km_ploen", "NORB": "marker.km_norb",
    "GLÜCKSB": "marker.km_gluecksb", "RANTZ": "marker.km_rantz",
    "SCHPIN": "marker.km_schpin",
}
_KM_REGISTER_TOOLTIP_INFERRED: dict[str, str] = {
    "DK": "marker.km_dk_inferred", "SH": "marker.km_sh_inferred",
    "NO": "marker.km_no_inferred", "GOTT": "marker.km_gott_inferred",
    "SOND": "marker.km_sond_inferred", "GLÜCKSB": "marker.km_gluecksb_inferred",
    "RANTZ": "marker.km_rantz_inferred", "SCHPIN": "marker.km_schpin_inferred",
}


# Tooltip KEYS (resolved per language in the template via `ui_get`) for the
# «Hede Norge#» prefix. `compute_location` runs once per location and the page
# renders in three languages, so a literal string here would freeze one of
# them — hence a key, unlike the older literal `_KM_REGISTER_TOOLTIP`.
#
# Two tiers, because the evidence differs. ATTESTED: the record carries
# `hede_volume` (`nc5h`, `nf3h`) from danskmoent itself. INFERRED: the Hede
# number is cited by KMK / Numista / Bruun, none of which publishes the volume
# code, so the series is read off the issuing authority. The distinction
# matters on screen: the Denmark page renders the Danish, Norwegian and
# royal-Holstein entities side by side, so leaving an inferred Norwegian index
# as a bare «Hede#» among Danish neighbours would read as a Danish number —
# wrong for two thirds of the Norwegian rows. Labelling them while marking the
# inference keeps the reader oriented without asserting a source that does not
# exist (§0 / §4).
# Separator between a tooltip KEY and its arguments (see `_derived_label`).
# A unit separator rather than a printable character: source labels are free
# text and must never be able to look like a delimiter.
DERIVED_SEP = "\x1f"

# Tooltip KEYS naming the catalogue behind a «Label#» in the Catalogue column
# (curator 2026-10-27: «додати на каталоги тултіп з поясненням який
# каталог»). Only labels that name ONE work: «Jesse#» in `others` is left out
# — IKMK uses it for the Braunschweig catalogue, older seeds for the Wendische
# Münzverein. Titles from the IKMK literature fields (§2 tier 1, untranslated).
CATALOG_TOOLTIP = {
    "Hede": "marker.cat_hede",
    "Schou": "marker.cat_schou",
    "Galster": "marker.cat_galster",
    "Jesse": "marker.cat_jesse",            # the typed register = Wendische Münzverein
    "Skaare": "marker.cat_skaare",            # Numista / Bruun seeds
    "BM": "marker.cat_bm",
    "Weinmeister": "marker.cat_weinmeister",
    "Bahrfeldt Stade": "marker.cat_bahrfeldt_stade",
    "Jungk": "marker.cat_jungk",
    "Grote Verden": "marker.cat_grote_verden",
    "Behrens": "marker.cat_behrens",
    "Sieg (Denmark)": "marker.cat_sieg_denmark",
    "Sieg (Norway)": "marker.cat_sieg_norway",
    "Fr (Denmark)": "marker.cat_fr_denmark",
    "Fr (Norway)": "marker.cat_fr_norway",
}
_PLAIN_TOOLTIP = {k: v for k, v in CATALOG_TOOLTIP.items() if k != "Jesse"}

_HEDE_NORGE_TOOLTIP_ATTESTED = "marker.hede_norge_attested"
_HEDE_NORGE_TOOLTIP_INFERRED = "marker.hede_norge_inferred"


def _entity_is_norwegian(coin) -> bool:
    """Whether the coin was issued under the Norwegian crown.

    Used ONLY to infer the Hede series for records that cite a bare Hede
    number with no volume — never to override an attested `hede_volume`.
    A coin can carry both entities (joint issues), in which case the
    Norwegian reading applies if it is among them.
    """
    ent = getattr(coin, "issuing_entity", None)
    if ent is None:
        return False
    return "danish_norway" in (ent if isinstance(ent, list) else [ent])


def _is_norwegian_hede(cat) -> bool:
    """Whether a coin's Hede index belongs to the NORWEGIAN volume series.

    Keyed on `catalog.hede_volume` (`nc5h`, `nf3h`, … carry the «n» prefix),
    never on the coin's issuing entity: a Norwegian coin can legitimately
    carry a DANISH Hede number. Bruun prints exactly that on lot 17085 — a
    Christiania 2 Ducat catalogued «Hede-39 (Denmark)». Deriving the series
    from the page or the entity would mislabel such a coin.

    An absent `hede_volume` returns False, i.e. the plain «Hede#» label. That
    is the honest reading: the sources that publish no volume (Bruun, KMK,
    Numista, IKMK) cite a bare number, so the series is inherited from
    context rather than attested. Mirrors `_hede_series` in
    `scripts/maintenance/merge_seeds_cross_source.py`.
    """
    vol = getattr(cat, "hede_volume", None)
    return bool(vol) and str(vol).strip().lower().startswith("n")


# Render priority: lower = earlier. Unknown prefixes get a mid-rank.
# Seed-side catalogue registers that the class renders under another name
# (Bruun's `davenport` lands in the class's `dav`, merge_seeds_cross_source
# OUTPUT_CATALOG_KEY_SYNONYMS); a catalogue mark keyed by the seed register
# is matched against the class register.
_REGISTER_ALIAS: dict[str, str] = {"davenport": "dav", "friedberg": "fr"}

_PREFIX_PRIORITY: dict[str, int] = {
    # `KM#` (no suffix) defaults to the territorial Krause-Mishler register
    # for the location being documented (Schleswig-Holstein for our base).
    # `KM-DK#` / `KM-SH#` / etc. are per-volume Krause-Mishler registers —
    # same publisher, different territorial scope. Several Glückstadt
    # issues appear in BOTH registers under different numbers (e.g. our
    # km-25 = DK-KM# 25 = SH-KM# 87), so the suffix is needed for
    # unambiguous citation. See KMRef in schema.py for the per-entry
    # register tagging.
    "KM": 10, "KM-DK": 11, "KM-SH": 12, "KM-NO": 13,
    # `Hede Norge#` is the NORWEGIAN Hede volume — a series numbered
    # independently of the Danish one (Hede 39 = 2 Dukat gold; Hede Norge 39
    # = 1 Speciedaler silver). Sorted immediately after `Hede`.
    # Galster before Sieg, Schou before Schive and NMD, Schive before NMD
    # (curator 2026-10-20).
    "Hede": 20, "Hede Norge": 21, "Galster": 25, "Sieg": 30,
    "Sieg (Denmark)": 31, "Sieg (Norway)": 31, "Lange": 50,
    "Fr": 60, "Fr (Denmark)": 60, "Fr (Norway)": 60, "Schou": 61, "FP": 65,
    "Dav": 70,
    "Dav EC II": 71, "Dav EC III": 72, "Dav EC IV": 73, "Dav ECT": 74,
    "Dav Lg": 75, "Dav SG": 76, "Dav GT I": 77, "Dav CCT": 78,
    "Dav.": 75,
    "MB": 100, "Weinm": 110, "AKS": 120, "C": 130,
    "Schön": 140, "Schön DM": 141, "Kahnt/Schön": 142,
    "Behr": 150, "Behr.": 150, "Brockmann": 160,
    "Bahrf": 170, "Bobzin": 180, "Hofmann": 190,
    "Jaeg": 200, "Jaeg 6 NWD": 201,
    "Aagaard": 210, "Aagaard-1": 211, "Aagaard-2": 212, "Aagaard-5": 213,
    "Saur": 220, "Diakov": 230, "Uzd": 240, "Bit": 250,
    "Brekke": 260, "Hauberg": 280,
    # Named fields added 2026-10-16 (see _NAMED_FIELDS).
    "Schive": 62, "NMD": 63, "Skaare": 64, "Jensen/Skjoldager": 52, "Bergsøe": 53, "Thomsen": 54,
    "Behrens": 150, "Welter": 155, "Fiala": 156, "Gaedechens": 157,
    "Jesse": 158, "Kreber": 159,
    "Fb": 290, "J": 300,
    "Bruun": 9000,  # the Bruun collection number sits directly above Numista's
    "N": 9999,  # Numista's own ID — always last
}

_SCHIVE_SECTION_RE = re.compile(r"^([IVXL]+)[.:]\s*(.+)$")

_REF_PATTERN = re.compile(r"^([A-Za-zÄÖÜäöüß][A-Za-zÄÖÜäöüß0-9./\- ]*?)#\s*(.+)$")


def _parse_ref(s: str) -> tuple[str | None, str]:
    """'KM# 77.1' → ('KM', '77.1'); 'foo bar' → (None, 'foo bar')."""
    m = _REF_PATTERN.match(s.strip())
    if not m:
        return None, s.strip()
    return m.group(1).strip(), m.group(2).strip()


def _apply_catalog_value_marks(
    coin: Coin, groups: list[tuple[str, list[str], str | None]],
) -> dict[str, tuple[str, object]]:
    """Hang the coin's catalogue-number marks on the rendered groups.

    A marked alternative (Coin.catalog_alts) is appended to its register's
    group — a new group, placed by prefix priority, when the class has no
    number in that register — and keyed for the template, which shows it
    muted with «(*)» / «(!)». A «(?)» number (Coin.catalog_unverified) is
    already in the group; it only gets the key. Mutates `groups` in place."""
    marks: dict[str, tuple[str, object]] = {}
    labels = dict(_NAMED_FIELDS)

    def group_for(register: str) -> tuple[str, list[str]]:
        label = labels.get(register, register.capitalize())
        for prefix, vals, _tip in groups:
            if prefix == label:
                return label, vals
        vals: list[str] = []
        prio = _PREFIX_PRIORITY.get(label, 500)
        at = len(groups)
        for i, (prefix, _v, _t) in enumerate(groups):
            if _PREFIX_PRIORITY.get(prefix, 500) > prio:
                at = i
                break
        groups.insert(at, (label, vals, None))
        return label, vals

    alts = list(coin.catalog_alts or [])
    unver = list(coin.catalog_unverified or [])
    # A coin rendered straight from its seed carries the marks themselves.
    if not alts and not unver:
        for mk in coin.catalog_marks or []:
            if mk.kind == "unverified":
                unver.append(mk)
            elif mk.reason is not None:
                alts.append(mk)
    named = {f for f, _l in _NAMED_FIELDS}
    unver_keys = {(u.register, str(u.value)) for u in unver}

    def plain_group() -> list[str]:
        for prefix, vals, _tip in groups:
            if prefix == "":
                return vals
        vals: list[str] = []
        groups.append(("", vals, None))
        return vals

    def _norm(v) -> str:
        # «EC II 3557» (Davenport European Crowns vol. II) and a bare «3557»
        # are one Davenport number; case is not significant (48c = 48C).
        return re.sub(r"^EC\s+[IVX]+\s+", "", str(v).strip(), flags=re.I).upper()

    def target_group(register: str) -> tuple[str, list[str]]:
        # A KM number renders under «KM» or a register-qualified «KM-DK» /
        # «KM-SH» …; a marked KM joins the class's existing KM group.
        if register == "km":
            for prefix, vals, _tip in groups:
                if prefix == "KM" or prefix.startswith("KM-"):
                    return prefix, vals
        return group_for(register)

    for a in alts:
        a_reg = _REGISTER_ALIAS.get(a.register, a.register)
        if a_reg not in named:
            # A register held in `others` («Ernst 1940») renders as a plain
            # «others» line, so its marked number does too: its own line
            # «Ernst 1940# 3-13», keyed «|<line>» for the template.
            line = f"{a.register}# {a.value}"
            vals = plain_group()
            if line not in vals:
                vals.append(line)
            marks[f"|{line}"] = (a.kind, a.reason)
            continue
        attested = (a.register, a.value) not in unver_keys and any(
            _norm(a.value) in {_norm(x) for x in vals}
            for prefix, vals, _tip in groups
            if prefix == labels.get(a_reg, "")
            or (a_reg == "km" and (prefix == "KM" or prefix.startswith("KM-"))))
        if attested:
            # Another member of the class carries the same number unmarked:
            # the attested number wins and the mark is not shown (it stays in
            # the data). Curator 2026-11-19 — a class that merges two
            # varieties holds each one's KM, and a member that printed the
            # other variety's number must not mute the correct one.
            continue
        label, vals = target_group(a_reg)
        if a.value not in vals:
            vals.append(a.value)
        marks[f"{label}|{a.value}"] = (a.kind, a.reason)
    for u in unver:
        label, vals = group_for(u.register)
        if u.value not in vals:
            vals.append(u.value)
        # What each source prints («Galster 20/23»), for the tooltip; nothing
        # for a curator's attribution → the generic «(?)» tooltip.
        key = f"{label}|{u.value}"
        kind, said = marks.setdefault(key, ("unverified", None))
        printed = getattr(u, "as_printed", None)
        if kind == "unverified" and printed:
            item = (getattr(u, "source", None) or str(coin.id).split("-")[0], printed)
            if item not in (said or []):
                marks[key] = (kind, [*(said or []), item])
    return marks


_GALSTER_LETTER_RE = re.compile(r"^(\d+)\s*([A-Za-z])$")
_GALSTER_LETTER_RANGE_RE = re.compile(
    r"^(\d+)\s*([A-Za-z])\s*-\s*(?:\1\s*)?([A-Za-z])$")


def _galster_display_tokens(value):
    """Display form of Galster numbers (curator 2026-10-26). The sub-letter is
    a capital written straight after the number, a sub-letter range «23A-D»
    — the form danskmoent.dk prints («Galster 23A-D», «124A-C», «66A-B»,
    «118A»); Eriksson 2017's «23 a-d» / «23a» and KMM's «G. 23a» are the same
    indices. A token a letter range covers is not shown: the bare type
    number and each letter inside it («23», «23A» … «23D» under «23A-D»).
    Display only — the data keeps every value with its source."""
    raw = value if isinstance(value, list) else [value]
    toks: list[str] = []
    for t in raw:
        t = str(t).strip()
        m = _GALSTER_LETTER_RANGE_RE.match(t)
        if m:
            t = f"{m.group(1)}{m.group(2).upper()}-{m.group(3).upper()}"
        else:
            m = _GALSTER_LETTER_RE.match(t)
            if m:
                t = f"{m.group(1)}{m.group(2).upper()}"
        if t and t not in toks:
            toks.append(t)
    spans = {}
    for t in toks:
        m = _GALSTER_LETTER_RANGE_RE.match(t)
        if m:
            spans.setdefault(m.group(1), []).append((m.group(2), m.group(3)))

    def covered(t: str) -> bool:
        if _GALSTER_LETTER_RANGE_RE.match(t):
            return False
        if t in spans:
            return True
        m = _GALSTER_LETTER_RE.match(t)
        return bool(m) and any(lo <= m.group(2) <= hi
                               for lo, hi in spans.get(m.group(1), []))

    kept = [t for t in toks if not covered(t)]
    return kept[0] if len(kept) == 1 else kept


_LETTER_TOKEN_RE = re.compile(r"^(\d+)([A-Za-z])$")


def _collapse_letter_runs(tokens: list[str], keep: set[str] = frozenset()) -> list[str]:
    """Collapse ≥3 sub-letters of one number that follow each other in the
    alphabet into a letter range: «4a, 4b, 4c, 4d» → «4a-d», «124A, 124B,
    124C» → «124A-C» (curator 2026-10-30; the same threshold as number runs).
    Letters of one case only; a token in `keep` (a marked number) never joins
    a run. Display only — the data keeps every value."""
    by_base: dict[tuple[str, bool], list[str]] = {}
    for t in tokens:
        m = _LETTER_TOKEN_RE.match(t)
        if m and t not in keep:
            by_base.setdefault((m.group(1), m.group(2).isupper()), []).append(m.group(2))
    drop: set[str] = set()
    ranges: list[str] = []
    for (num, _up), letters in by_base.items():
        ls = sorted(set(letters))
        i = 0
        while i < len(ls):
            j = i
            while j + 1 < len(ls) and ord(ls[j + 1]) == ord(ls[j]) + 1:
                j += 1
            if j - i + 1 >= 3:
                ranges.append(f"{num}{ls[i]}-{ls[j]}")
                drop.update(f"{num}{c}" for c in ls[i:j + 1])
            i = j + 1
    return [t for t in tokens if t not in drop] + ranges


def _compute_catalog_groups(
    coin: Coin, location_km_register: str | None = None,
) -> list[tuple[str, list[str], str | None]]:
    """Build a list of (prefix, [values], tooltip) groups in render priority order.

    - Named fields (cat.km, cat.lange, ...) become groups by canonical label.
    - `catalog.km` carries optional register tags (per-list-entry KMRef or
      scalar default). When a KM entry's register equals
      `location_km_register` (or is unset and that's the default), it emits
      under the bare «KM» prefix. When the register differs, it emits under
      a register-qualified prefix («KM-DK», «KM-SH») with a tooltip. A
      multi-entry KM list always uses qualified prefixes to keep the
      individual numbers unambiguous.
    - cat.others entries: 'PREFIX# value' lands in a group keyed by PREFIX.
    - cat.numista becomes the trailing 'N#' group.
    - Within each group, values are deduped (preserving order).
    - Unparseable entries (no '#') become a trailing anonymous group.
    """
    cat = coin.catalog
    groups: dict[str, list[str]] = {}
    group_tooltip: dict[str, str | None] = {}
    order: list[str] = []  # first-seen order for tie-breaking

    def add(prefix: str, value: str, tooltip: str | None = None):
        if not value:
            return
        if prefix not in groups:
            groups[prefix] = []
            order.append(prefix)
            group_tooltip[prefix] = tooltip
        if value not in groups[prefix]:
            groups[prefix].append(value)

    # KM field: register-aware. Bare «KM» prefix when entry's register
    # matches the page's default (or is unset); register-qualified
    # «KM-<REG>» with tooltip when it doesn't. Multi-entry lists always
    # render qualified so every number is unambiguous.
    km_raw = getattr(cat, "km", None)
    if km_raw is not None:
        # Normalise to list of (value, register-or-None) tuples
        from .schema import KMRef  # avoid circular at module load
        if isinstance(km_raw, list):
            km_items: list[tuple[str, str | None]] = []
            km_inferred: set[str] = set()
            for item in km_raw:
                if isinstance(item, KMRef):
                    km_items.append((item.value, item.register))
                    if item.register_inferred and item.register:
                        km_inferred.add(item.register)
                else:
                    km_items.append((str(item), None))
        else:
            km_inferred = set()
            # Scalar: split on composite "77.1 / 77.2" / "77.1, 77.2"
            km_items = [
                (p.strip(), None)
                for p in re.split(r"\s*[,/]\s*", str(km_raw))
                if p.strip()
            ]
        # Multi-entry list → all qualified; single-entry uses register
        # only if it differs from page default.
        force_qualified = len(km_items) > 1
        for value, register in km_items:
            effective_register = register or location_km_register
            qualify = force_qualified or (
                register is not None
                and location_km_register is not None
                and register != location_km_register
            )
            if qualify and effective_register:
                prefix = f"KM-{effective_register}"
                tooltip = (_KM_REGISTER_TOOLTIP_INFERRED if effective_register in km_inferred
                           else _KM_REGISTER_TOOLTIP).get(effective_register)
                add(prefix, value, tooltip)
            else:
                add("KM", value)

    # Named fields (km handled above with register logic)
    for field_name, label in _NAMED_FIELDS:
        if field_name == "km":
            continue
        # Hede numbers the Danish and the Norwegian volumes as two
        # INDEPENDENT series — «Hede 39» is a 2 Dukat in gold, «Hede Norge 39»
        # a 1 Speciedaler in silver. danskmoent.dk disambiguates them in print
        # exactly this way, so the reader meets the same form they will find
        # in the source. `hede_volume` carries the discriminating «n» prefix
        # (`nc5h`, `nf3h`); when it is absent the record cites a bare Hede
        # number (Bruun / KMK / Numista / IKMK publish no volume) and keeps
        # the unqualified «Hede#» label — inherited, not asserted.
        hede_tooltip = None
        if field_name == "hede":
            if _is_norwegian_hede(cat):
                label = "Hede Norge"
                hede_tooltip = _HEDE_NORGE_TOOLTIP_ATTESTED
            elif not getattr(cat, "hede_volume", None) and _entity_is_norwegian(coin):
                label = "Hede Norge"
                hede_tooltip = _HEDE_NORGE_TOOLTIP_INFERRED
        v = getattr(cat, field_name, None)
        # Render-time numeric-index normalisation: flatten comma/slash-joined
        # multi-source values, dedup, range-subsume, numeric sort. Idempotent,
        # so already-normalised final entries are unaffected; this catches
        # seed-pass coins rendered straight from data/v2/seed/ (which the
        # data-level migration never touched) — same rule as the merger/absorb
        # normalise_catalog, applied at the single render chokepoint.
        if v is not None and field_name in _NUMERIC_INDEX_FIELDS:
            v = normalise_numeric_index(v)
        if v is not None and field_name == "galster":
            v = _galster_display_tokens(v)
        if v:
            # Companion *_hede1971 field: if set AND differs from the
            # primary value, append "(Hede-1971: X)" to the rendered
            # token so the reader sees both the modern Sieg/Schou ref
            # and the older one printed in Hede 1971 (via danskmoent.dk).
            alt_attr = f"{field_name}_hede1971"
            alt = getattr(cat, alt_attr, None)
            # Schema allows scalar OR list form for hede/sieg/schou
            # (list = multi-sub-letter Krause-canonical entries; see
            # CatalogRefs.hede docstring). For list form, iterate items
            # directly. For scalar form, fall back to the legacy
            # composite-string split ("77.1, 77.2" / "77.1 / 77.2")
            # which serves entries that pack multiple Sieg or Dav refs
            # into one string field. Schou values can contain internal
            # commas (Hede prints "Schou 136-165, 59-61" for one sub-
            # letter), so the comma-split is only safe on scalar legacy
            # strings — list form is the structured replacement when
            # multiple sub-letters need to be represented.
            if isinstance(v, list):
                parts = [str(p).strip() for p in v if p]
            elif field_name == "jensen_skjoldager":
                # «T-21/25» is one die coupling, not two numbers.
                parts = [p.strip() for p in str(v).split(",") if p.strip()]
            else:
                parts = [
                    p.strip()
                    for p in re.split(r"\s*[,/]\s*", str(v))
                    if p.strip()
                ]
            for part in parts:
                if not part:
                    continue
                # Schive numbers coins within a Roman-numbered section: the
                # section goes into the label, the number after «#» —
                # «Schive XIV# 2» (curator 2026-10-20). Data keeps «XIV.2».
                if field_name == "schive":
                    sm = _SCHIVE_SECTION_RE.match(part)
                    if sm:
                        add(f"Schive {sm.group(1)}", sm.group(2))
                        continue
                # Append the Hede-1971 annotation on the FIRST sub-part only
                # (avoids polluting every comma-split fragment with the same
                # annotation). The annotation suppresses itself if alt ==
                # primary (i.e. both editions agree on the number).
                if alt and str(alt).strip() and str(alt).strip() != part:
                    rendered = f"{part} (Hede-1971: {str(alt).strip()})"
                    add(label, rendered, hede_tooltip)
                    alt = None  # consumed; subsequent parts plain
                else:
                    add(label, part, hede_tooltip)

    # Others list — parse each. `others` holds references to catalogues our
    # schema does not type (Storgaard, JSJ1971, Sømod, Welter, B …); they
    # render in the secondary «others» style, as one plain line per prefix
    # («Storgaard# 5»), so the reader can tell them from the typed indices
    # (curator direction 2026-09-29 — Sømod already looked like this, but only
    # because its «ø» defeated the prefix pattern). Kept as ordinary groups:
    # Krause Pn (relabelled KM below), Davenport sub-catalogues (the Dav dedup
    # further down relies on them), and Aagaard (catvals formats it).
    plain_lines: list[str] = []
    other_groups: dict[str, list[str]] = {}
    for raw in cat.others or []:
        prefix, value = _parse_ref(raw)
        if prefix is not None:
            # Bruun prints Lindahl's legend numbers as «FL», the Galster and
            # Lindahl seeds as «Fritze Lindahl» — one register, one line.
            prefix = _OTHERS_PREFIX_ALIASES.get(prefix, prefix)
            # The same number already given in its typed register («Jesse#
            # 692» beside catalog.jesse 692) is not repeated.
            typed = getattr(cat, prefix.casefold(), None)
            if typed is not None and value in (
                    typed if isinstance(typed, list) else [typed]):
                continue
        if prefix is None:
            plain_lines.append(value)
        elif not (prefix == "Pn" or prefix.startswith("Dav")
                  or prefix == "Aagaard"):
            vals = other_groups.setdefault(prefix, [])
            if value not in vals:
                vals.append(value)
        else:
            # Krause pattern/presentation numbers are stored under a synthetic
            # «Pn» ref-type so they stay OUT of the KM merge-key space (the
            # Bruun parser routes «KM-Pn10» there on purpose — §9.4: a Pn base
            # like «Pn10» recurs across reigns and Krause volumes and would
            # forge false KM-base merge edges). For DISPLAY they ARE Krause
            # numbers — the source prints «KM-Pn10» — so relabel the group to
            # «KM» at render time to restore the canonical form. The upstream
            # merge key is untouched; this is the CLAUDE.md display-layer-filters
            # rule (data keeps the collision-safe form, the page shows the
            # source form). The value keeps its «Pn» stem → «KM# Pn10».
            if prefix == "Pn":
                prefix = "KM"
            add(prefix, value)

    # Numista — always last. Schema allows scalar `str` or list[str]
    # form (per CLAUDE.md §9a multi-source attestation: same physical
    # coin can have multiple Numista N#s when curators register different
    # sub-variants under separate N#s). Iterate list-form so each N#
    # gets its own value entry in the «N#» group.
    if cat.numista:
        if isinstance(cat.numista, list):
            for n in cat.numista:
                if n:
                    add("N", str(n))
        else:
            add("N", str(cat.numista))

    def sort_key(prefix: str) -> tuple[int, int]:
        prio = _PREFIX_PRIORITY.get(
            "Schive" if prefix.startswith("Schive ") else prefix, 500)
        return (prio, order.index(prefix))

    # Drop generic "Dav" group if any specific "Dav <subprefix>" carries the
    # same values — the named field is just a less-precise duplicate of the
    # API-derived sub-catalog (e.g. cat.dav="3679 / 3679A" + others has
    # "Dav EC II# 3679" and "Dav EC II# 3679A" → keep only the EC II group).
    if "Dav" in groups:
        dav_vals = set(groups["Dav"])
        for p in list(groups.keys()):
            if p.startswith("Dav ") and dav_vals.issubset(set(groups[p])):
                del groups["Dav"]
                if "Dav" in order:
                    order.remove("Dav")
                break

    # Within each group, sort values naturally so parent types precede their
    # sub-variants (KM# 77 before 77.1, 77.2). Treat each value as a
    # tuple of numeric/string segments split by '.'/'/' so '77' sorts before '77.1'.
    def value_key(v: str):
        out = []
        for tok in re.split(r"[./\-]", v):
            t = tok.strip()
            # A leading integer with an optional letter sub-variant suffix
            # («1a», «93A», «2») sorts by that integer FIRST, then the suffix —
            # so «1a» precedes «2» (not after every plain int, the bug that
            # rendered «Schou# 2, 7, 1a» instead of «1a, 2, 7»). Pure non-numeric
            # tokens (volume codes «EC II», «Tn6») rank last, as before.
            m = re.match(r"^(\d+)([A-Za-z]*)$", t)
            if m:
                out.append((0, int(m.group(1)), m.group(2).lower()))
            else:
                try:
                    out.append((0, int(t), ""))
                except (ValueError, TypeError):
                    out.append((1, 0, t.lower()))
        return out

    # A number carrying a mark («(?)», «(*)», «(!)») keeps its own token: the
    # template hangs the mark on that exact value.
    marked_vals = {str(m.value) for m in [*(coin.catalog_marks or []),
                                          *(coin.catalog_alts or []),
                                          *(coin.catalog_unverified or [])]
                   if getattr(m, "value", None) is not None}

    def collapse_runs(values: list[str]) -> list[str]:
        """Sort an index-value list and collapse runs of ≥3 consecutive
        bare integers into 'min-max' ranges. Every value is first expanded
        to its integer members — so existing ranges ('23-24') and
        overlapping/adjacent inputs ('25-26', '26') merge correctly
        ('23-26') instead of rendering as a messy unsorted overlap. Runs
        of 1-2 consecutive integers stay individual numbers (the ≥3
        threshold). Non-integer tokens (sub-variant letters '93A', dotted
        '77.1', register-qualified values) never collapse — they sort
        naturally via value_key and parent types still precede their
        sub-variants."""
        ints: set[int] = set()
        complex_toks: list[str] = []
        for raw in values:
            v = str(raw).strip()
            if not v:
                continue
            m = re.fullmatch(r"(\d+)\s*[-–]\s*(\d+)", v)
            if m and int(m.group(1)) <= int(m.group(2)):
                ints.update(range(int(m.group(1)), int(m.group(2)) + 1))
            elif re.fullmatch(r"\d+", v):
                ints.add(int(v))
            else:
                complex_toks.append(v)
        tokens: list[str] = []
        si = sorted(ints)
        i = 0
        while i < len(si):
            j = i
            while j + 1 < len(si) and si[j + 1] == si[j] + 1:
                j += 1
            run = si[i:j + 1]
            if len(run) >= 3:
                tokens.append(f"{run[0]}-{run[-1]}")
            else:
                tokens.extend(str(n) for n in run)
            i = j + 1
        tokens.extend(_collapse_letter_runs(complex_toks, marked_vals))
        return sorted(dict.fromkeys(tokens), key=value_key)

    for p in groups:
        groups[p] = collapse_runs(groups[p])

    sorted_prefixes = sorted(groups.keys(), key=sort_key)
    out: list[tuple[str, list[str], str | None]] = [
        (p, groups[p], group_tooltip.get(p) or CATALOG_TOOLTIP.get(p))
        for p in sorted_prefixes
    ]

    for p, vals in other_groups.items():
        plain_lines.append(f"{p}# {', '.join(collapse_runs(vals))}")
    if plain_lines:
        # the plain group carries one tooltip key per line (or None)
        out.append(("", plain_lines,
                    [_PLAIN_TOOLTIP.get(ln.split("#", 1)[0]) if "#" in ln else None
                     for ln in plain_lines]))

    return out


def _compute_coin(coin: Coin, fuss: Fuss, location_km_register: str | None = None) -> ComputedCoin:
    cc = ComputedCoin(raw=coin, fuss=fuss)

    # Catalog groups for the «Каталог» column
    cc.catalog_groups = _compute_catalog_groups(coin, location_km_register)
    cc.catalog_marks = _apply_catalog_value_marks(coin, cc.catalog_groups)

    # Normalise measurement fields to (value, source) lists. Scalar form
    # → single (value, None) reading; list form → one entry per source.
    # A catalogue's type range counts as two readings, lower + upper bound
    # (curator 2026-10-21); a single figure as one (lib/weight_range).
    w_field        = whole_first(coin.weight_rough_g)
    weight_pairs   = normalise_field(w_field)
    n_specimen_w   = len(weight_pairs)   # indices from here on are range bounds
    weight_pairs  += range_pairs(coin.weight_range_g)
    fineness_pairs = normalise_field(coin.fineness)
    # The specimen each reading belongs to (FieldValue.specimen — set by the
    # merger only where two members share a source label); a range bound
    # names none.
    weight_specs   = normalise_specimens(w_field)
    weight_specs  += [None] * (len(weight_pairs) - len(weight_specs))
    fineness_specs = normalise_specimens(coin.fineness)
    diameter_pairs = normalise_field(coin.diameter_mm)

    # Per-source markers — the readings themselves compute as normal.
    cc.weight_marks   = marker_reasons(w_field)
    # A «ca.» type range: «(~)» on its readings (curator 2026-11-28).
    cc.weight_marks.update({k: v for k, v in range_marks(coin.weight_range_g).items()
                            if k not in cc.weight_marks})
    cc.fineness_marks = marker_reasons(coin.fineness)
    # A derived value is anchored to its weight source AND to «fin:<source>» of
    # the fineness it used, so both readings' marks reach it (see `_anch`).
    cc.weight_marks.update({f"fin:{k}": v for k, v in cc.fineness_marks.items()})
    cc.diameter_marks = marker_reasons(coin.diameter_mm)
    cc.weight_extremes = weight_extremes(w_field, coin.weight_range_g)
    cc.weight_misprints = weight_misprints(w_field)

    # Primary values (first list entry) drive the table's main display
    # and the "primary" Feingewicht/delta computation.
    primary_w = weight_pairs[0][0]   if weight_pairs   else None
    primary_f = fineness_pairs[0][0] if fineness_pairs else None
    primary_d = diameter_pairs[0][0] if diameter_pairs else None

    # Expose primary readings on ComputedCoin for template access.
    cc.primary_weight_rough_g  = primary_w
    cc.primary_weight_source   = weight_pairs[0][1]   if weight_pairs   else None
    cc.primary_fineness        = primary_f
    cc.primary_fineness_source = fineness_pairs[0][1] if fineness_pairs else None
    cc.primary_diameter_mm     = primary_d
    cc.primary_diameter_source = diameter_pairs[0][1] if diameter_pairs else None

    # --- Source-coherent (weight, fineness) pairing -------------------
    # A source publishing BOTH a weight and a fineness is one coherent
    # reading: its weight pairs with ITS OWN fineness, never another
    # source's (FieldValue docstring: "never mixing weight from one
    # source with fineness from another"). A weight source with NO
    # fineness of its own falls back to the first-listed fineness as a
    # representative (Phase-2 will make this year-aware / all-variants).
    # This removes the spurious cross-source Feingewicht that the naive
    # weight[0]×fineness[0] primary produced when weight[0]'s source had
    # its own fineness (e.g. galster-weight wrongly × hede-fineness).
    # A weight-range bound is labelled «<source> (\x1elower\x1e…)»
    # (lib/weight_range.range_pairs); it is the same source's reading, so
    # its token is the bare source label (curator 2026-11-05: Lindahl's and
    # Galster's 0,21-0,37 g pair with their own 0-0,212 fineness, not with
    # another source's specimen).
    def _toks(src):
        return {strip_reading_label(t).split(" (" + UI_KEY_MARK, 1)[0].strip()
                for t in (src or "").split("\n") if t.strip()}

    # A weight and a fineness are ONE source's coherent reading when their
    # labels share a token AND they name the same specimen (or either names
    # none). The specimen is what keeps two Numista types, which both read
    # «numista», from being crossed (curator 2026-11-05, Galster 172).
    def _same_spec(a, b):
        return a is None or b is None or a == b

    def _fin_idx_for(w_src, w_spec=None) -> list[int]:
        """Indices of every fineness reading coherent with this weight."""
        wt = _toks(w_src)
        if not wt:
            return []
        return [j for j, (fv, fsrc) in enumerate(fineness_pairs)
                if fsrc and wt & _toks(fsrc) and _same_spec(w_spec, fineness_specs[j])]

    # A range bound whose source ALSO gives a weight reading of its own (its
    # average of the type, «gennemsnitligt 0,70g» / «gn. 0,70 g») takes no
    # fineness: the source's finenesses pair with that reading, the bounds
    # stay as weights only (curator 2026-11-28, Galster 4).
    _spec_toks = set().union(*(_toks(weight_pairs[i][1]) for i in range(n_specimen_w))) \
        if n_specimen_w else set()
    # A single fineness value (however many sources give it) applies to every
    # weight, range bounds included (curator 2026-11-30: Flensborg Witten,
    # Lindahl .779 against his «gn. 1,29 g» and 0,98-1,33 g). The rule above
    # holds only when there is more than one fineness value.
    _one_fin = len({round(v, 5) for v, _ in fineness_pairs if v is not None}) == 1
    _bare = set() if _one_fin else {
        i for i in range(n_specimen_w, len(weight_pairs))
        if _toks(weight_pairs[i][1]) & _spec_toks}

    def _w_idx_for(f_src, f_spec=None) -> list[int]:
        ft = _toks(f_src)
        if not ft:
            return []
        return [i for i, (wv, wsrc) in enumerate(weight_pairs)
                if i not in _bare
                and wsrc and ft & _toks(wsrc) and _same_spec(f_spec, weight_specs[i])]

    # One WORK may print a type's weight on one page and its assay on another
    # (Hauberg 1886: «V. 0,75—1 Gr.» s. 162, «8 Lod 13 Gren» s. 165), so the
    # full labels differ. An assay whose label has no weight pairs with the
    # weight of its work — only when the work gives ONE weight of the coin (a
    # figure, a range, or an average beside its range); with several the assay
    # cannot be told to belong to all (curator 2026-12-13). A label citing that
    # work for the same figure shares the pairing.
    def _work_pairs() -> dict[int, list[int]]:
        out: dict[int, list[int]] = {}
        works = [{w for t in _toks(s) if (w := _work_of(t))} for _, s in weight_pairs]
        for j, (_fv, f_src) in enumerate(fineness_pairs):
            if _w_idx_for(f_src, fineness_specs[j]):
                continue
            fw = {w for t in _toks(f_src) if (w := _work_of(t))}
            own = [i for i in range(len(weight_pairs)) if i not in _bare and fw & works[i]]
            given = ({weight_pairs[i][0] for i in own if i < n_specimen_w}
                     | {("range", t) for i in own if i >= n_specimen_w
                        for t in _toks(weight_pairs[i][1])})
            if len(given) != 1:
                continue
            values = {weight_pairs[i][0] for i in own}
            quoting = [i for i, (v, s) in enumerate(weight_pairs)
                       if i not in own and v in values
                       and any(mark in (s or "") and work in fw
                               for mark, work in _QUOTED_WORKS)]
            for i in own + quoting:
                out.setdefault(i, []).append(j)
        return out
    _by_work = _work_pairs()

    def _fineness_for(w_src, w_spec=None):
        js = _fin_idx_for(w_src, w_spec)
        return fineness_pairs[js[0]] if js else (None, None)

    def _weight_for(f_src, f_spec=None):
        iss = _w_idx_for(f_src, f_spec)
        return weight_pairs[iss[0]] if iss else (None, None)

    def _extra_fins(i_w) -> list[int]:
        """A weight that is the ONLY weight of its source/specimen pairs with
        EVERY fineness of it — a printed fineness range gives a fine weight at
        both bounds (curator 2026-11-05: Galster 172's 1532 column 6,45 g ×
        0,970-0,980). Returns the indices beyond the first. With several
        weights in one group the first fineness alone stays, as before."""
        if i_w in _bare:
            return []
        w_src, w_spec = weight_pairs[i_w][1], weight_specs[i_w]
        js = _fin_idx_for(w_src, w_spec)
        if not js:
            return _by_work.get(i_w, [])[1:]
        if len(js) < 2:
            return []
        # A bound of a printed weight RANGE is a statement about the type,
        # like the source's fineness range: each bound pairs with every
        # fineness of the source, so the fine weight spans both ranges.
        if i_w >= n_specimen_w:
            return js[1:]
        if any(_w_idx_for(fineness_pairs[j][1], fineness_specs[j]) != [i_w] for j in js):
            return []
        return js[1:]

    def _fin_authority(src):
        """Authority score of a fineness reading's source (higher = better).
        Exact-token match first, then substring (so «Møntordning 1514 (23½
        Karat)» still resolves via «møntordning»). Unlisted → 0."""
        amap = _fin_authority_map()
        if not amap:
            return 0
        best = 0
        for t in _toks(src):
            tl = t.lower()
            if tl in amap:
                score = amap[tl]
            else:
                score = max((v for k, v in amap.items() if k in tl), default=0)
            if score > best:
                best = score
        return best

    # Fallback fineness for a weight-only source (one that published a weight
    # but no fineness of its own): borrow the HIGHEST-authority reading, not the
    # arbitrary first-listed one — so a weight-only specimen never latches onto a
    # lower-authority (possibly erroneous) fineness. max() keeps list order on
    # ties, so an empty authority map reproduces the old first-listed behaviour.
    # With more than two distinct fineness readings no single one represents
    # the type, so a weight-only specimen borrows none: its fine weight and Δ
    # stay empty instead of guessing (curator 2026-10-22). Two or fewer keep
    # the borrow.
    _fin_distinct = {round(v, 5) for v, _ in fineness_pairs if v is not None}
    if (fineness_pairs and len(_fin_distinct) <= 2
            and not _assays_lend_no_fineness(cc.raw, fineness_pairs)):
        _fb = max(fineness_pairs, key=lambda p: _fin_authority(p[1]))
        fallback_f, fallback_f_src = _fb[0], _fb[1]
    else:
        fallback_f, fallback_f_src = None, None
    _own_pf, _own_pf_src = (_fineness_for(cc.primary_weight_source, weight_specs[0])
                            if weight_pairs else (None, None))
    if _own_pf is None and 0 in _by_work:
        _own_pf, _own_pf_src = fineness_pairs[_by_work[0][0]]
    if _own_pf is not None:
        primary_f_used, primary_f_used_src = _own_pf, _own_pf_src
    else:
        primary_f_used, primary_f_used_src = fallback_f, fallback_f_src

    # Source label for a derived Feingewicht/delta. These are COMPUTED
    # values (weight × fineness), NOT cited from a source — the label says so
    # and names BOTH inputs' sources. When one source supplied both
    # (own-pair) it collapses to a single «weight × fineness from: X»; when
    # the weight source published no fineness of its own, the fallback
    # fineness source is STILL named so the reader can trace which fineness
    # the multiplication actually used (e.g. weight from bruun, fineness from
    # hede).
    #
    # A KEY plus its arguments, not a sentence. `compute_location` runs ONCE
    # per location while the page renders in every language the site
    # publishes, so a literal here freezes one of them for all — which is
    # exactly what happened: this label was Ukrainian, and shipped that way
    # on every German and English page. Same reason `_HEDE_NORGE_TOOLTIP_*`
    # above are keys. Resolved per language by `tips()` (lib/render.py).
    def _derived_label(w_src, f_src):
        if w_src and f_src:
            if _toks(w_src) & _toks(f_src):
                return DERIVED_SEP.join(("marker.derived_both", w_src))
            return DERIVED_SEP.join(("marker.derived_split", w_src, f_src))
        if w_src:
            return DERIVED_SEP.join(("marker.derived_weight", w_src))
        if f_src:
            return DERIVED_SEP.join(("marker.derived_fineness", f_src))
        return None

    cc.primary_derived_source = _derived_label(cc.primary_weight_source,
                                               primary_f_used_src)
    cc.primary_fin_used_source = cc_primary_fin_src = primary_f_used_src

    # Propagate the unverified marker: any derived metric is only as solid as
    # its inputs. If the rough weight or fineness is unverified, mark all
    # downstream computations the same way.
    cc.derived_unverified = (not coin.weight_rough_verified) or (not coin.fineness_verified)

    # weight_fein from primary rough × its source-coherent fineness
    if primary_w is not None and primary_f_used is not None:
        cc.weight_fein_g = round(primary_w * primary_f_used, 5)

    # soll values from fuss fractions — per-phase override of the delta
    # target when the fuss's de-jure fineness varies by phase
    # (rhinsk_gylden_fod), else the single fuss-wide soll_fein_g.
    if coin.fraction and coin.fraction in fuss.fractions:
        frac = fuss.fractions[coin.fraction]
        if frac.soll_fein_by_phase and coin.phase in frac.soll_fein_by_phase:
            cc.soll_fein_g = frac.soll_fein_by_phase[coin.phase]
            # An explicit null = the phase's fineness is unknown: there is no
            # fine target, so Δ is measured on the rough weight instead.
            if cc.soll_fein_g is None:
                cc.delta_basis = "rauh"
        else:
            cc.soll_fein_g = frac.soll_fein_g
        if frac.soll_rau_by_phase and coin.phase in frac.soll_rau_by_phase:
            cc.soll_rau_g = frac.soll_rau_by_phase[coin.phase]
        else:
            cc.soll_rau_g = frac.soll_rau_g

    # Fraction multiplier for the N/Marck columns — how many base units this
    # coin represents (2 Nobel → 2, ½ Speciedaler → 0.5). Absent/unparseable
    # fraction falls back to 1.0 (raw per-piece count) so the columns always
    # render a number. grid_unit_g is the Marck mass (233.856 g gold/silver,
    # 500 g Zollpfund, 1000 g kg — per fuss).
    frac_k = 1.0
    if coin.fraction:
        try:
            _n, _, _d = coin.fraction.partition("/")
            _kv = float(_n) / float(_d) if _d else float(_n)
            if _kv > 0:
                frac_k = _kv
        except (ValueError, ZeroDivisionError):
            frac_k = 1.0
    grid_unit_g = fuss.grid_unit_g
    if fuss.grid_unit_by_phase and coin.phase in fuss.grid_unit_by_phase:
        grid_unit_g = fuss.grid_unit_by_phase[coin.phase]

    # delta — on the fine weight, or on the rough weight when the phase's
    # fineness is unknown (delta_basis == "rauh")
    # A rough-basis Δ uses no fineness, so only the weight's verification
    # status can make it uncertain.
    cc.delta_unverified = ((not coin.weight_rough_verified) if cc.delta_basis == "rauh"
                           else cc.derived_unverified)
    if cc.delta_basis == "rauh":
        if primary_w is not None and cc.soll_rau_g:
            cc.delta_g = round(primary_w - cc.soll_rau_g, 5)
            cc.delta_pct = round(cc.delta_g / cc.soll_rau_g * 100, 3)
            cc.within_remedium = abs(cc.delta_pct) <= 1.0
    elif cc.weight_fein_g is not None and cc.soll_fein_g is not None:
        cc.delta_g = round(cc.weight_fein_g - cc.soll_fein_g, 5)
        cc.delta_pct = round(cc.delta_g / cc.soll_fein_g * 100, 3)
        cc.within_remedium = abs(cc.delta_pct) <= 1.0

    # implied fuss: back-compute the standard from the coin's actual silver/gold.
    if coin.fraction:
        try:
            num, _, den = coin.fraction.partition("/")
            k = float(num) / float(den) if den else float(num)
        except (ValueError, ZeroDivisionError):
            k = None
        metal_g = None
        if fuss.metal == "silver" and cc.weight_fein_g:
            metal_g = cc.weight_fein_g
        elif fuss.metal == "gold" and primary_w:
            metal_g = primary_w
        if k and metal_g and k > 0 and metal_g > 0:
            full_unit = metal_g / k
            if full_unit > 0:
                cc.implied_fuss = round(grid_unit_g / full_unit, 2)

    # Detect whether fuss_refs already documents an implied Fuß — if so,
    # templates should skip the auto-computed line to avoid duplication.
    MARKERS = ("Ist-Wert", "Ist ≈", "actual value", "фактичне значення", "Факт ")
    for ref in coin.fuss_refs or []:
        lbl = ref.label
        texts = []
        for lang in ("de", "en", "uk"):
            v = getattr(lbl, lang, None)
            if v: texts.append(str(v))
        joined = " ".join(texts)
        if any(m in joined for m in MARKERS):
            cc.has_manual_implied = True
            break

    # Per-source alt computations, built source-coherently. Each
    # NON-primary weight reading pairs with the fineness FROM ITS OWN
    # SOURCE (own-pair) — or the representative fallback fineness when
    # its source published none (Phase-2 will make the weight-only case
    # year-aware / all-variants). A source that published ONLY a fineness
    # (no weight of its own) pairs with the primary weight; a diameter-
    # only source carries its diameter alone. `seen_f_srcs` guards a
    # source with both weight and fineness from surfacing twice — once as
    # its own-pair, once as a phantom fineness-only alt. Combined labels
    # ("hede\nnumista") still match via token overlap in the helpers.
    def _diameter_for(src):
        st = _toks(src)
        if st:
            for dv, dsrc in diameter_pairs[1:]:
                if dsrc and st & _toks(dsrc):
                    return dv
        return None

    def _fill_alt_derived(ca, w, f):
        if w is not None and f is not None:
            ca.weight_fein_g = round(w * f, 5)
        if cc.delta_basis == "rauh":
            if w is not None and cc.soll_rau_g:
                ca.delta_g = round(w - cc.soll_rau_g, 5)
                ca.delta_pct = round(ca.delta_g / cc.soll_rau_g * 100, 3)
                ca.within_remedium = abs(ca.delta_pct) <= 1.0
        elif ca.weight_fein_g is not None and cc.soll_fein_g is not None:
            ca.delta_g = round(ca.weight_fein_g - cc.soll_fein_g, 5)
            ca.delta_pct = round(ca.delta_g / cc.soll_fein_g * 100, 3)
            ca.within_remedium = abs(ca.delta_pct) <= 1.0
        if coin.fraction:
            try:
                num, _, den = coin.fraction.partition("/")
                k = float(num) / float(den) if den else float(num)
            except (ValueError, ZeroDivisionError):
                k = None
            metal_g = None
            if fuss.metal == "silver" and ca.weight_fein_g:
                metal_g = ca.weight_fein_g
            elif fuss.metal == "gold" and w:
                metal_g = w
            if k and metal_g and k > 0 and metal_g > 0:
                full_unit = metal_g / k
                if full_unit > 0:
                    ca.implied_fuss = round(grid_unit_g / full_unit, 2)

    seen_f_srcs: set[str] = set()
    if primary_f_used_src:
        seen_f_srcs.add(primary_f_used_src)
    seen_alt_srcs: set[str] = set()

    def _extra_fin_alts(i_w):
        """One alt per further fineness of a single-weight group (B1)."""
        w, w_src = weight_pairs[i_w]
        for j in _extra_fins(i_w):
            fv, f_src = fineness_pairs[j]
            ca = ComputedAlt(source=w_src or "")
            ca.weight_rough_g = w
            ca.fineness = fv
            ca.diameter_mm = _diameter_for(w_src)
            _fill_alt_derived(ca, w, fv)
            ca.derived_source = _derived_label(w_src, f_src)
            ca.fin_source = f_src
            cc.alts.append(ca)

    if weight_pairs and _own_pf is not None:
        _extra_fin_alts(0)

    # (a) non-primary weight readings — own-source fineness or fallback
    for i_w, (w, w_src) in enumerate(weight_pairs[1:], start=1):
        ca = ComputedAlt(source=w_src or "")
        ca.weight_rough_g = w
        own_f, own_f_src = ((None, None) if i_w in _bare
                            else _fineness_for(w_src, weight_specs[i_w]))
        if own_f is None and i_w in _by_work:
            own_f, own_f_src = fineness_pairs[_by_work[i_w][0]]
            # The weight of the very piece another source assayed (Galster 17,
            # a unicum) stays with that assay too.
            if fallback_f is not None and any(
                    v == w and _toks(s) & _toks(fallback_f_src)
                    for v, s in weight_pairs):
                cb = ComputedAlt(source=w_src or "")
                cb.weight_rough_g = w
                _fill_alt_derived(cb, w, fallback_f)
                cb.derived_source = _derived_label(w_src, fallback_f_src)
                cb.fin_source = fallback_f_src
                cc.alts.append(cb)
        if i_w in _bare:
            f_used, f_used_src = None, None
        elif own_f is not None:
            ca.fineness = own_f
            f_used, f_used_src = own_f, own_f_src
            if own_f_src:
                seen_f_srcs.add(own_f_src)
        else:
            f_used, f_used_src = fallback_f, fallback_f_src
        ca.diameter_mm = _diameter_for(w_src)
        _fill_alt_derived(ca, w, f_used)
        ca.derived_source = _derived_label(w_src, f_used_src)
        ca.fin_source = f_used_src
        cc.alts.append(ca)
        if own_f is not None:
            _extra_fin_alts(i_w)
        if w_src:
            seen_alt_srcs.add(w_src)

    # (b) fineness-only sources — published a fineness but NO weight of
    #     their own, and not already consumed by an own-pair above →
    #     pair with the primary weight (a genuine cross-source reading).
    for j_f, (fv, f_src) in enumerate(fineness_pairs):
        if not f_src or f_src in seen_f_srcs:
            continue
        if _weight_for(f_src, fineness_specs[j_f])[0] is not None:
            continue
        if any(j_f in js for js in _by_work.values()):
            continue
        ca = ComputedAlt(source=f_src)
        ca.fineness = fv
        ca.diameter_mm = _diameter_for(f_src)
        _fill_alt_derived(ca, primary_w, fv)
        ca.derived_source = _derived_label(cc.primary_weight_source, f_src)
        ca.fin_source = f_src
        cc.alts.append(ca)
        seen_alt_srcs.add(f_src)

    # (c) diameter-only sources — carry the diameter for debug/audit
    #     parity; they contribute no Feingewicht (skipped in fein_pairs).
    for dv, d_src in diameter_pairs[1:]:
        if not d_src or d_src in seen_alt_srcs:
            continue
        if _weight_for(d_src)[0] is not None or _fineness_for(d_src)[0] is not None:
            continue
        ca = ComputedAlt(source=d_src)
        ca.diameter_mm = dv
        cc.alts.append(ca)
        seen_alt_srcs.add(d_src)

    # ---- Display-level grouping by rounded value ----
    # For each measurement field, build "groups" the renderer iterates.
    # Each group ≈ one rendered span. When all readings for a field
    # round to the same value → single group with is_unanimous=True →
    # plain text (no tooltip, no alt-source styling).
    cc.weight_groups   = make_display_groups(weight_pairs,   precision=2)
    cc.fineness_groups = make_display_groups(fineness_pairs, precision=3)
    cc.diameter_groups = make_display_groups(diameter_pairs, precision=1)

    # Derived Feingewicht groups: build (value, source) pairs from
    # primary + per-source alts, then group at 5-decimal precision.
    # (value, derived_source_label, anchor_weight_source) — the 3rd element is
    # the WEIGHT source the derived value is anchored to (== the join key that
    # matches the weight column's own source), NOT the combined derived label.
    fein_pairs: list[tuple[float, str | None, str | None]] = []
    delta_pairs: list[tuple[float, str | None, str | None]] = []
    impl_pairs: list[tuple[float, str | None, float]] = []  # (value, src, delta_pct)
    # A derived value's anchor names its WEIGHT source and, as «fin:<source>»,
    # the fineness reading it used: a mark on either input reaches it
    # (curator 2026-10-29: a weight with no fineness of its own times a (§)
    # fineness gives (§) derived values). `weight_marks` carries both kinds.
    def _anch(w_src, f_src):
        a = w_src or ""
        return (a + ("\n" if a else "") + f"fin:{f_src}") if f_src else (a or None)
    if cc.weight_fein_g is not None:
        fein_pairs.append((cc.weight_fein_g, cc.primary_derived_source,
                           _anch(cc.primary_weight_source, cc_primary_fin_src)))
    _d_fin = cc.delta_basis != "rauh"     # a rough-basis Δ uses no fineness
    if cc.delta_g is not None:
        delta_pairs.append((cc.delta_g, cc.primary_derived_source,
                            _anch(cc.primary_weight_source, cc_primary_fin_src if _d_fin else None)))
    if (cc.implied_fuss is not None and cc.delta_pct is not None
            and abs(cc.delta_pct) > 2):
        impl_pairs.append((cc.implied_fuss, cc.primary_derived_source, cc.delta_pct))
    for ca in cc.alts:
        if not (ca.weight_rough_g or ca.fineness):
            continue
        # The alt's derived-source label was built at computation time
        # and names BOTH inputs' sources — the weight source AND the
        # fineness source actually used (own-pair collapses to one; a
        # weight-only source names its fallback fineness source too, so
        # «weight from bruun × fineness from hede» is fully traceable).
        alt_label = ca.derived_source
        if not alt_label:
            continue
        # Anchor = the WEIGHT source behind this derived value: a weight-alt
        # (own reading, ca.weight_rough_g set) anchors to its own source; a
        # fineness-only alt derives from the PRIMARY weight, so it anchors to
        # the primary weight source.
        alt_anchor = _anch(ca.source if ca.weight_rough_g is not None else cc.primary_weight_source,
                           ca.fin_source)
        if ca.weight_fein_g is not None:
            fein_pairs.append((ca.weight_fein_g, alt_label, alt_anchor))
        if ca.delta_g is not None:
            delta_pairs.append((ca.delta_g, alt_label, alt_anchor if _d_fin else
                                (ca.source if ca.weight_rough_g is not None else cc.primary_weight_source)))
        if (ca.implied_fuss is not None and ca.delta_pct is not None
                and abs(ca.delta_pct) > 2):
            impl_pairs.append((ca.implied_fuss, alt_label, ca.delta_pct))

    cc.weight_fein_groups = make_display_groups(fein_pairs, precision=5)
    cc.delta_groups = make_display_groups(delta_pairs, precision=5)
    # Annotate delta groups with delta_pct (from canonical value ÷ soll_fein)
    # so the template colour-classes the Δ badge without recomputing.
    _delta_ref = cc.soll_rau_g if cc.delta_basis == "rauh" else cc.soll_fein_g
    if _delta_ref:
        for g in cc.delta_groups:
            g.delta_pct = round(g.value / _delta_ref * 100, 3)

    # Render order: when a row carries multiple readings, sort the three
    # parallel columns (weight, weight_fein, delta) descending by value
    # so the heaviest specimen sits on top. Δ inherits the same order
    # since it is monotonic in fein-weight, which is monotonic in
    # gross-weight when fineness is constant — the typical case. When
    # fineness varies across alts the orders may differ; tooltips still
    # carry the per-source provenance, so visual parallelism remains
    # informative even when rows don't line up exactly.
    cc.weight_groups.sort(key=lambda g: g.value, reverse=True)
    cc.weight_fein_groups.sort(key=lambda g: g.value, reverse=True)
    cc.delta_groups.sort(key=lambda g: g.value, reverse=True)

    # Single-reading N/Marck groups: a 1:1 transform value → grid_unit_g /
    # (value / k) of the rough / fine weight groups. Sources, is_unanimous and
    # anchor_key are carried over unchanged so the template's marker helpers
    # produce the same «(?)»/«(!)» as on the weight columns; rendered at 2
    # decimals. (The msr_n > 1 path is handled in _build_measurement_rows.)
    def _stop_group(g):
        return DisplayGroup(
            value=round(grid_unit_g / (g.value / frac_k), 2),
            sources=g.sources, is_unanimous=g.is_unanimous,
            anchor_key=g.anchor_key, display_decimals=2)
    cc.stop_rough_groups = [_stop_group(g) for g in cc.weight_groups
                            if g.value]
    cc.stop_fine_groups = [_stop_group(g) for g in cc.weight_fein_groups
                           if g.value]

    # Per-specimen measurement sub-rows (rendered by the template only when
    # msr_n > 1; single-reading coins keep the compact *_groups rendering).
    _build_measurement_rows(cc, fineness_pairs, grid_unit_g, frac_k)
    if coin.standards and fuss.norms:
        _apply_standards(cc, coin, fuss, weight_pairs, fineness_pairs, grid_unit_g)

    # implied_fuss_groups: only entries where the corresponding source's
    # |delta_pct| > 2 — small deviations make implied ≈ declared and add no
    # information. Pre-filtered above; here we only need to group by the
    # rounded implied_fuss value.
    cc.implied_fuss_groups = make_display_groups(
        [(v, s) for v, s, _ in impl_pairs], precision=2
    )
    # Carry the maximum |delta_pct| from each group's contributing readings
    # so the template can keep the existing > 2 threshold semantics if it
    # ever needs to apply per-group filtering downstream.
    if impl_pairs:
        # Build group_key → max_abs_delta_pct
        max_dp: dict[float, float] = {}
        for v, _, dp in impl_pairs:
            key = round(v, 2)
            cur = max_dp.get(key, 0.0)
            if abs(dp) > cur:
                max_dp[key] = abs(dp)
        for g in cc.implied_fuss_groups:
            g.delta_pct = max_dp.get(round(g.value, 2))

    return cc


def compute_location(
    location: Location,
    fuesse: dict[str, Fuss],
) -> list[ComputedCoin]:
    """Compute derived fields for all coins in a location.

    Per-location Fuß overrides (Variant A, 2026-05-22): when the location's
    `fuss_periods.<fuss>` block carries name / historical_name / description /
    grundwerte fields, we apply those overrides BEFORE binding the Fuss to
    the per-coin ComputedCoin — so the coin-row Fuß-name column shows the
    overridden form (Rigsdukatfod on the Denmark page) instead of the global
    form (Reichsdukatenfuß). Without this resolution, only the FussGroup
    section heading saw the override; per-coin fuss.name calls still
    rendered the global label.
    """
    # Local import to avoid circular dependency (categorize imports compute).
    from .categorize import _resolve_fuss_with_overrides
    fuess_by_id_resolved: dict[str, Fuss] = {}
    location_overrides = location.fuss_periods or {}
    for fid, base in fuesse.items():
        fuess_by_id_resolved[fid] = _resolve_fuss_with_overrides(
            base, location_overrides.get(fid)
        )
    computed = []
    for coin in location.coins:
        if coin.fuss not in fuess_by_id_resolved:
            # Should have been caught in validation, but guard anyway
            continue
        computed.append(_compute_coin(
            coin, fuess_by_id_resolved[coin.fuss],
            location_km_register=location.km_register,
        ))
    return computed
