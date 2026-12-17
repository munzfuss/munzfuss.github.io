"""
Schema definitions for YAML data validation.

All types are Pydantic models. Validation errors at build-time catch:
- Missing required fields
- Invalid fuss/phase references
- Chronology mismatches
- Duplicate coin IDs
"""
from __future__ import annotations

import re
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


# Guard: every model below uses `extra='forbid'` (via _StrictBase) so that
# stray YAML keys — typos in field names, orphaned fields after a botched
# text-substitution edit, or fields the schema doesn't actually accept —
# raise a hard ValidationError at build time rather than being silently
# ignored. Combined with the AST-level duplicate-key check in
# `lib.yaml_check`, this makes the whole data layer fail-fast on shape
# mistakes, not just on type mistakes.
class _StrictBase(BaseModel):
    model_config = ConfigDict(extra="forbid")


# =============================================================================
# Shared types
# =============================================================================

class I18nText(_StrictBase):
    """A translatable string. DE is mandatory; the others fall back.

    German is the authoring language, which is why it alone is required and
    why it is the last resort of every fallback chain. Danish is rendered
    only by the danskmoent site (`config/sites/danskmoent.yml`), so most
    strings in the corpus carry no `da` and resolve through en → de. That is
    silent by design: a missing translation has never raised here, and the
    Danish prose is being written surface by surface.
    """
    de: str
    en: str | None = None
    uk: str | None = None
    da: str | None = None

    def resolve(self, lang: str, fallback: list[str] = None) -> str:
        """Resolve to target language with fallback chain."""
        fallback = fallback or ["en", "de"]
        order = [lang] + [f for f in fallback if f != lang]
        for l in order:
            val = getattr(self, l, None)
            if val:
                return val
        return self.de  # last resort


class I18nTextOptional(_StrictBase):
    """Like I18nText but DE is optional (used for weight_rough_label etc.)."""
    de: str | None = None
    en: str | None = None
    uk: str | None = None
    da: str | None = None

    def resolve(self, lang: str, fallback: list[str] = None) -> str | None:
        fallback = fallback or ["en", "de"]
        order = [lang] + [f for f in fallback if f != lang]
        for l in order:
            val = getattr(self, l, None)
            if val:
                return val
        return None


class YearMark(_StrictBase):
    """A curation mark on a seed's own year, ruler, mint, nominal or metal
    (see Coin.year_mark, Coin.ruler_mark, Coin.mint_mark, Coin.nominal_mark,
    Coin.metal_mark). «variant» (metal only): a second metal the sources
    attest for the same coin — shown beside the class's metal, not as an
    error (curator 2026-11-07, the brass Sechsling 1850, ucoin 187884).
    «hedged»: the source gives the value with its own reservation («Søsling(?)»);
    shown beside the class's value with «(?)», read as «the source gives it
    uncertainly», and kept out of the class's value like «erroneous»
    (curator 2026-11-09, Galster 174)."""
    kind: Literal["suspect", "erroneous", "approximate", "variant", "hedged"]
    # Reader-facing reason, translated like any other tooltip text (§0z).
    reason: I18nText
    # The year the source printed, when a curator `_source_errata` has replaced
    # the seed's own year (the alt must still show what the source said, not the
    # corrected value). Absent → the seed's `year_label` is the source's year.
    value: str | None = None


class YearAlt(_StrictBase):
    """One member source's marked year (or ruler, or mint) that is shown
    beside, not inside, the displayed value (see Coin.year_alts,
    Coin.ruler_alts, Coin.mint_alts)."""
    value: str = Field(..., min_length=1)
    source: str = Field(..., min_length=1)
    kind: Literal["suspect", "erroneous", "approximate", "variant", "hedged"]
    reason: I18nText


class UncertainReading(_StrictBase):
    """How and by whom one field's value is uncertain (see Coin.uncertainty).

    `kind` hedged: the source gives the value and marks it uncertain itself
    («ca. 1380», «ND (ca. 1496-97)», «U.år (1523?)», «Christian 1?»). A plain
    dating of an undated coin («ND (1607-11)», «U.år (1611)») is a known year
    and records nothing (curator 2026-11-19, `uncertainty.plain_dating`). `kind`
    inferred: the source gives no value and the pipeline supplies one (the
    reign of an undated coin, the standard's fineness, a curator window).
    `as_printed` is the source's own text, verbatim; `value` is what the field
    carries because of it. `seed` is set by the merger when it unions the
    members' entries."""
    kind: Literal["hedged", "inferred"]
    how: Literal[
        # hedged — the source's own qualifier
        "circa", "attributed", "query", "decade", "century", "illegible",
        "after", "window", "doubt", "possibly", "alternatives",
        # a year a source gives that does not count as attested: a span from a
        # catalogue that never flags undated coins, a museum's dating
        "span", "museum",
        # the source lists undated pieces beside the dated years («1566,
        # U.år», Hede): the dated years stand, the undated pieces have none
        "undated",
        # inferred — the pipeline's basis
        "reign", "other_page", "feud_window", "text_year", "standard",
        "standard_weight", "reign_holstein",
        "default", "compiled", "curator_window", "from_name", "uncited",
        # a value this source does not give, taken from another source that
        # names the same catalogue number («Hede 63D» → Bruun's «2 Speciedaler»)
        "other_source",
        # a value read off the catalogue page's list of values for its
        # lettered numbers, the letter's own value printed nowhere (Hede 63F /
        # 64A / 64D: the page lists the values, the other letters are paired
        # by other sources, the remaining letter takes the remaining value)
        "page_values",
        # a source's assay of the coin TYPE, applied to this coin
        "type_assay",
        # a metal the source does not give, taken from classes of the same
        # denomination, ruler and period whose metal sources attest (KMM
        # records with an empty `materials`; curator 2026-11-08)
        "analogy"]
    source: str = Field(..., min_length=1)
    as_printed: str | None = None
    # A translation of `as_printed` in the reader's language (attributions
    # quoting a work in Danish).
    translation: I18nText | None = None
    value: str | None = None
    seed: str | None = None


class YearReading(_StrictBase):
    """One member source's year in a `YearConflict`."""
    seed: str = Field(..., min_length=1)
    source: str = Field(..., min_length=1)
    years: str | None = None


class YearConflict(_StrictBase):
    """A class where one source prints the year plainly and another prints it
    uncertainly (see Coin.year_conflict)."""
    confident: list[YearReading]
    uncertain: list[YearReading]


class CatalogMark(_StrictBase):
    """A curation mark on one catalogue number a source printed (see
    Coin.catalog_marks). `register` is the CatalogRefs field («galster»,
    «schou», …), `value` the number as printed.

    - «suspect» / «erroneous»: the number is shown, muted with «(*)» / «(!)»,
      beside the class's own numbers, and takes part in nothing else —
      `seed_merge.apply_catalog_marks` takes it out of the seed's catalog, so
      it neither justifies nor refutes a merge.
    - «unverified»: the number is this coin's best attribution but no source
      prints it for this coin; it is shown with «(?)» until another member of
      the class carries the same number unmarked. It too stays out of
      matching (the merge comes from a curator decision, not from the guess).
      The same kind carries a number the source itself prints with a
      reservation (`as_printed`, curator 2026-12-02): «Galster 23?» is one
      number in doubt and stays shown whatever the class turns out to be;
      «Galster 20/23» gives one mark per number, each listing all of them in
      `options` — once another member attests one of the options, the source's
      question is answered and the other options are no longer shown.
    """
    register: str = Field(..., min_length=1)
    value: str = Field(..., min_length=1)
    kind: Literal["suspect", "erroneous", "unverified"]
    # Reader-facing reason (§0z); required for suspect / erroneous.
    reason: I18nText | None = None
    # «unverified» only: the source's own text, and the numbers it leaves open.
    as_printed: str | None = None
    options: list[str] | None = None


class CatalogAlt(_StrictBase):
    """One member source's marked catalogue number, shown beside the class's
    own numbers (see Coin.catalog_alts)."""
    register: str = Field(..., min_length=1)
    value: str = Field(..., min_length=1)
    source: str = Field(..., min_length=1)
    kind: Literal["suspect", "erroneous"]
    reason: I18nText


class CatalogUnverified(_StrictBase):
    """A catalogue number of the class that only an «unverified» mark
    supplies — rendered with «(?)» (see Coin.catalog_unverified).
    `as_printed` / `options` as on CatalogMark."""
    register: str = Field(..., min_length=1)
    value: str = Field(..., min_length=1)
    source: str = Field(..., min_length=1)
    as_printed: str | None = None
    options: list[str] | None = None


class Misprint(_StrictBase):
    """The figure a source prints for a specimen where a better record of the
    SAME specimen gives another one — KMM 264809: the web page «1,92 g», the
    museum's own coin ticket on its photo «1,29». It hangs on the right
    reading (`FieldValue.misprint`), so the cell shows both on one line,
    «1,29 ~~1,92~~ (!)», and only the right one is computed (curator
    2026-12-13). Without a better record of the specimen the mark is
    `FieldValue.erroneous`, on a reading of its own."""
    value: float = Field(..., gt=0)
    # Reader-facing, shown in the «(!)» tooltip (§0z).
    reason: I18nText


class FieldValue(_StrictBase):
    """A single measurement reading attributed to one source. Used as
    elements in list-form measurement fields (weight_rough_g,
    fineness, diameter_mm) when one or more sources document the
    field. The source label is short — full URL/citation context
    lives in the coin's `sources` block.

    A coin field can be either a bare number (single value, source
    implicit in the coin's catalog refs) OR a list of FieldValue
    entries (one per source, all values preserved with attribution).
    For derived calculations (Feingewicht = weight × fineness),
    values are paired by matching `source` label — so each source's
    coherent reading produces its own derived value, never mixing
    weight from one source with fineness from another.
    """
    # ge=0, not gt=0: a fineness range may start at 0 (copper to billon,
    # «Finhed: 0,000-0,212»; curator 2026-11-05). Weight and diameter
    # readings stay strictly positive — Coin._validate_positive_readings.
    value: float = Field(..., ge=0)
    source: str = Field(..., min_length=1)
    # The seed id of the specimen the reading belongs to, set by the merger
    # ONLY when two members of one class publish under the same `source`
    # label (two Numista types, two Hede sub-variants). The label then no
    # longer says which weight belongs to which fineness; this does. The
    # render pairs a weight with a fineness of the same label AND specimen
    # (compute._compute_coin; curator 2026-11-05). Never shown to the reader.
    specimen: str | None = None
    # display:false hides this reading from the rendered weight/fineness
    # column (and its derived Feingewicht) while keeping the data — the
    # §9a weight-specimen thinning (min/middle/max of an over-collected
    # single-resource museum bucket) sets it on the dropped intermediates.
    # Default True so existing entries render unchanged.
    display: bool = True
    # `erroneous` records that a NAMED source publishes this reading, that we
    # have examined it against independent evidence, and that it has been
    # ESTABLISHED not to be a measurement of this coin. It is not a suspicion:
    # the founding case is not «this number looks off» but «this number is the
    # volume's blanket default, printed verbatim on 43 other coins, while four
    # weighed specimens of this type run 3,08-3,22 g». Where the evidence only
    # raises a doubt, the honest field is `verified: false`, not this one.
    #
    # The string is the reason, and it is required — a bare flag would be an
    # unexplained charge against a source.
    #
    # It is the third state, and it is neither of the other two:
    #
    #   verified:false  we could not confirm the value        → renders «(?)»
    #   erroneous       a source prints it, it is wrong       → renders «(!)»
    #   display:false   a redundant duplicate, hide it        → renders nothing
    #
    # Why it must exist: a source's reading may NOT simply be deleted when we
    # find it wrong (curator direction 2026-09-04). Deleting it loses the fact
    # that a widely-used catalogue prints that number, and the next harvest
    # re-proposes it with no memory of why it went. So the value and its
    # citation stay in the data and stay visible to the reader — while being
    # excluded from `normalise_field`, and therefore from the primary reading,
    # the derived Feingewicht, Δ, the implied Fuß and the specimen sub-rows.
    # The Münzfuß is classified on the readings that are NOT erroneous.
    #
    # The bar for setting it is §0b's, at its strict end: an independent
    # attestation that disagrees, examined, plus this written reason. The
    # founding case is the Krause Schleswig-Holstein volume's blanket
    # 3,5 g / .986 (docs/SOURCES.md §13.15).
    #
    # The reason is prose the READER sees in the marker's tooltip, so it is
    # translated like any other reader-facing text (§0z): no project paths, no
    # §-references, no «our data» — those belong in `_curation_holds`, which
    # only we read.
    erroneous: I18nText | None = None
    # `suspect` is the weaker sibling of `erroneous`, and the line between them
    # is exactly what we can prove:
    #
    #   suspect     the reading does not fit, and we cannot show why  → «(*)»
    #   erroneous   the reading has been shown to be wrong            → «(!)»
    #
    # So a suspect value is NOT withheld from the arithmetic. Excluding a
    # reading we have not disproved would assert a confidence we do not have —
    # and if it is the coin's only weight, dropping it would erase the Δ over a
    # doubt. It computes as normal and carries a marker, so the reader knows
    # the figure beneath the Δ is contested. Whenever the doubt hardens into a
    # demonstration, the entry moves to `erroneous` and leaves the arithmetic.
    #
    # Founding case: the Nationalmuseet's Nobel of Frederik I (Schou 1) at
    # 17,4 g, against the 14,616 g the Møntordning af Sommeren 1514 sets for a
    # Nobel at 16 to the Cöllnische Marck. Nineteen per cent over is far outside
    # specimen variance — but a heavy specimen, a mis-keyed digit and a
    # mis-identified nominal all remain open, and none of them has been shown.
    #
    # Like `erroneous`, the reason is required and is reader-facing prose (§0z).
    suspect: I18nText | None = None
    # `template` marks a reading a named source publishes that is the
    # standard's TARGET value (pieces per mark x fineness of the ordinance),
    # whether the source presents it as the standard or beside the type as if
    # it were a specimen figure (curator 2026-10-29: the mark says «the source
    # prints the target value», with no stress on «as if measured»). A target
    # WE assign because no source gives one is not this mark — it is an
    # inferred Coin.uncertainty entry (`standard`, «[ ]»). Nothing about it is wrong or doubtful —
    # it is simply not evidence of what a coin weighs. It computes like any
    # other reading (Δ ≈ 0 by construction, which is why the reader must be
    # told), is NOT struck through, and renders «(§)».
    #
    # Founding case (2026-09-28): the Nobel «14,375 g / .979» on danskmoent
    # f1g45/f1g69 and Numista 428544 = Galster's conversion of the 1514/1524
    # Møntordning on a 230 g Cologne mark (docs/research/nobel_fod.md §4.3).
    #
    # Precedence within one display group: erroneous > suspect > fragment >
    # template. Like the others, the reason is required reader-facing prose (§0z).
    template: I18nText | None = None
    # `fragment` marks the weight of a piece the source says is a FRAGMENT
    # (an appendix's «f fragment»): a true weighing, but of part of a coin, so
    # it is no evidence of the standard. Struck through and rendered «(f)» —
    # its own sign, so it is never read as the «(*)» of a doubtful figure
    # (curator 2026-10-26). Like `suspect`, it stays in the arithmetic.
    fragment: I18nText | None = None
    # `approximate` marks a reading the source gives as an approximation
    # («ca.», «omkring», «~») or one known only roughly. Nothing is wrong or
    # doubtful about it: it is NOT struck through, it computes like any other
    # reading and renders «(~)» (curator 2026-11-06, added for future use; no
    # coin carries it yet). Lowest precedence: erroneous > suspect > fragment >
    # template > approximate. The reason is reader-facing prose (§0z).
    approximate: I18nText | None = None
    # `extreme` says the source names this reading as the heaviest («max»)
    # or the lightest («min») piece of the type it weighed («tungeste Ex.
    # 1,18 g»). Rendered as a triangle beside the value, ▲ / ▼, the same
    # sign a weight-range bound carries; the meaning goes in the triangle's
    # tooltip, not in the source label (curator 2026-12-09).
    extreme: Literal["max", "min"] | None = None
    # The wrong figure printed for this same specimen — see Misprint. Never a
    # reading: no Feingewicht, no Δ, no part in thinning or matching.
    misprint: Misprint | None = None


class FinenessTrace(_StrictBase):
    """A source that assayed the coin and found silver only in traces, with
    no figure («Finhed: spor af sølv», Lindahl 1955 p. 80). The fineness
    column keeps «?», its tooltip saying the source gives the fineness only
    as traces of silver and naming it, and nothing is computed from it
    (curator 2026-10-31). List-form on the coin so several sources
    accumulate."""
    source: str = Field(..., min_length=1)
    # The source's own words, verbatim.
    as_printed: str = Field(..., min_length=1)


class WeightRange(_StrictBase):
    """A catalogue's weight figure for a TYPE — a range («0,65–0,80 gr»)
    or a single figure — as distinct from a weighed specimen.

    Kept as its own field so the provenance is not lost; the build expands
    it into ordinary weight readings (lib/weight_range.range_pairs, curator
    2026-10-21): a range → a lower- and an upper-bound reading, each in the
    normal mechanism (Feingewicht, Δ, sub-rows), the tooltip naming the
    source and the bound; a single figure → one reading. First source: the
    danskmoent.dk Galster illustration captions (docs/SOURCES.md §13.26).
    List-form on the coin so several catalogues' ranges accumulate.
    """
    min: float = Field(..., gt=0)
    # None = the catalogue gives one figure, not a range.
    max: float | None = Field(None, gt=0)
    # «ca.» printed before the figure.
    approx: bool = False
    source: str = Field(..., min_length=1)
    url: str | None = None

    @model_validator(mode="after")
    def _ordered(self):
        if self.max is not None and self.max < self.min:
            raise ValueError(f"weight range max {self.max} < min {self.min}")
        return self


class HedeMuentzfussYield(_StrictBase):
    """Hede 1971 per-page «Marken fin udbragt til N <UNIT>» quote — the
    explicit Müntzfuß ratio Hede attested for this coin.

    Hede pages publish this quantity in the spec block right after
    Finvægt (e.g. «Bruttovægt 28,893 g · Finhed 0,875 · Finvægt 25,281 g
    · Marken fin udbragt til 9,250 speciedaler»). The (value, unit) pair
    identifies the Müntzfuß directly — 9.25 speciedaler ≡ 9¼-Speciedaler-
    Fuß, 11.333 rigsdaler_kurant ≡ 11⅓-Kurantmøntfod, 18.5 rigsbankdaler
    ≡ 18½-Rigsbankdaler-Fuß. The §8a auto-classifier consumes this field
    as the primary classification signal; absence falls back to fineness/
    weight-Δ math against fuss Soll values.

    Populated by `build_hede_denmark_seed.py` from the parser's
    `marken_fin_udbragt_til` spec key; empty when Hede didn't publish
    the ratio for that page.
    """
    value: float = Field(..., gt=0,
        description="The N in «udbragt til N» (parsed from Danish decimal notation).")
    unit: str = Field(..., min_length=1,
        description=(
            "Canonical denominator unit: 'speciedaler' / 'rigsdaler' / "
            "'rigsdaler_kurant' / 'rigsdaler_krone' / 'rigsbankdaler' / 'piastre'."
        ))
    basis: str | None = Field(None,
        description="'fin' (fine Mark) or 'rauh' (gross Mark). Hede uses 'fin' on virtually all pages.")
    unit_raw: str | None = Field(None,
        description=(
            "Verbatim unit token from the page (e.g. 'daler', 'dlr', 'rd.kr', "
            "'speciedalere') when it differs from the canonical form. Kept "
            "for audit / debugging — downstream consumers use `unit`."
        ))


# =============================================================================
# Shared: fuesse.yml
# =============================================================================

class Fraction(_StrictBase):
    """A single denominational fraction of a fuss."""
    soll_fein_g: float
    soll_rau_g: float | None = None  # only for gold fuesse (optional)
    # Optional per-phase override of the delta target (soll_fein_g). Used
    # when a fuss's DE-JURE fineness varies by phase (e.g. rhinsk_gylden_fod:
    # Phase 0 .750, Phase I .77, Phase II .76) so each phase's coins are
    # measured against their OWN standard fine weight, not a single fuss-wide
    # value. Keyed by phase id (must match coin.phase + Location.phases[fuss]
    # .id — a cross-check validator enforces this). Absent → all phases use
    # the scalar soll_fein_g. A `null` value means the phase's fineness is
    # not known (e.g. nobel_fod Phase 0, struck before any Danish ordinance):
    # no fine target → no Δ for that phase's coins.
    soll_fein_by_phase: dict[str, float | None] | None = None
    # Per-phase override of soll_rau_g, for a fuss whose phases were struck
    # to different piece-counts or mark units (nobel_fod Phase 0: 16½ per
    # troy mark; Phases I+: 16 per Cologne mark). Absent phase → scalar.
    soll_rau_by_phase: dict[str, float] | None = None


# `<span class='gw-act' data-act='slug'>` inside a Grundwerte row value — an
# in-card reference to a decree row (`GrundwerteRow.act`).
ACT_REF_RE = re.compile(r"""data-act=['"]([a-z0-9-]+)['"]""")


class GrundwerteRow(_StrictBase):
    """A key-value row inside the Grundwerte card. Values may contain safe HTML."""
    key: I18nText
    value: I18nText
    # `decree` marks a row that states the parameters of a legal instrument
    # (ordinance, imperial resolution) rather than those of a phase; the
    # renderer gives it a faint background so the two kinds read apart.
    kind: Literal["decree"] | None = None
    # Slug a `decree` row answers to (`moentordning-christian-ii-1514`).
    # Other rows of the SAME card refer to the act from inside their value
    # HTML as `<span class='gw-act' data-act='<slug>'>Møntordning …</span>`;
    # the page script then shows the decree row as a hover card. Every
    # reference must resolve within the card (see `Grundwerte._check_acts`).
    act: str | None = Field(default=None, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class GrundwerteRowPatch(_StrictBase):
    """A per-location edit of ONE shared Grundwerte row (see `Grundwerte.rows_patch`)."""
    key: I18nTextOptional | None = None
    value: I18nTextOptional | None = None


class GwTrackPart(_StrictBase):
    """One piece of a track cell — exactly one of `head`, `rows`, `text`, `box`.

    `head` is a track heading (span or section title), `rows` card rows as in
    `Grundwerte.rows`, `text` prose paragraphs (safe HTML), `box` a framed
    block like the right column of the plain card (`box_label` on top)."""
    head: I18nText | None = None
    rows: list[GrundwerteRow] | None = None
    text: I18nText | None = None
    box_label: I18nTextOptional | None = None
    box: I18nText | None = None

    @model_validator(mode="after")
    def _one(self) -> "GwTrackPart":
        n = sum(x is not None for x in (self.head, self.rows, self.text, self.box))
        if n != 1:
            raise ValueError("grundwerte.tracks part: exactly one of head / rows / text / box")
        if self.box_label is not None and self.box is None:
            raise ValueError("grundwerte.tracks part: box_label without box")
        return self


class GwTrackCell(_StrictBase):
    """One column of a paired track block. `align: true` stretches the cell's
    single row to the height of its partner (rows paired by denomination)."""
    parts: list[GwTrackPart] = Field(default_factory=list)
    align: bool = False


class GwTrackDetails(_StrictBase):
    """A collapsible section of the track card: a bar with `summary` (safe
    HTML) and the «Details» pill; `state_key` keeps its open state per reader."""
    summary: I18nText
    state_key: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    blocks: list["GwTrackBlock"]


class GwTrackBlock(_StrictBase):
    """A block of the two-track card — exactly one of:
    `common` (full width; `period: true` draws it as a period heading block),
    `left` + `right` (a pair of cells, Lübeck beside Denmark),
    `details` (collapsible section of further blocks), `divider`."""
    common: list[GwTrackPart] | None = None
    period: bool = False
    left: GwTrackCell | None = None
    right: GwTrackCell | None = None
    details: GwTrackDetails | None = None
    divider: bool = False

    @model_validator(mode="after")
    def _one(self) -> "GwTrackBlock":
        kinds = [self.common is not None, self.left is not None or self.right is not None,
                 self.details is not None, self.divider]
        if sum(kinds) != 1:
            raise ValueError("grundwerte.tracks block: exactly one of common / left+right / details / divider")
        if (self.left is None) != (self.right is None):
            raise ValueError("grundwerte.tracks block: left and right go together")
        if self.period and self.common is None:
            raise ValueError("grundwerte.tracks block: period only on a common block")
        return self

    def iter_rows(self):
        for p in self.common or []:
            yield from p.rows or []
        for c in (self.left, self.right):
            for p in (c.parts if c else []):
                yield from p.rows or []
        if self.details:
            for b in self.details.blocks:
                yield from b.iter_rows()


class GwTracks(_StrictBase):
    """Two-track layout of the card (Lybsk Møntfod on the Denmark page,
    curator 2026-12-17): the Lübeck norms on the left, the Danish coinage on
    the right, period by period. When set, it replaces the plain body (`rows`
    and the right-column blocks); `below` still follows it."""
    labels: list[I18nText] = Field(min_length=2, max_length=2)
    blocks: list[GwTrackBlock]

    def iter_rows(self):
        for b in self.blocks:
            yield from b.iter_rows()


GwTrackDetails.model_rebuild()


class Grundwerte(_StrictBase):
    """Base-value card shown under each Müntzfuß header."""
    heading: I18nText | None = None
    subheading: I18nTextOptional | None = None
    badge: I18nTextOptional | None = None            # small tag in header (e.g. "Müntzfuß · Silber")
    rows: list[GrundwerteRow] = Field(default_factory=list)
    # Per-location edit of INDIVIDUAL shared rows, keyed by the shared row's
    # GERMAN key text (`rows[].key.de`). Unlike `rows`, which replaces the
    # whole list, a patch changes only the languages it names and leaves the
    # rest of the row — and every other row — alone.
    #
    # Needed because a page can disagree with the shared card about one line.
    # The Danish site says «coinage standard» where the German pages keep
    # «Müntzfuß», and restating a five-row card in three languages to change
    # one of them would duplicate ~27 KB of prose across the two files and
    # leave two copies to drift.
    #
    # The German text is the identity because it is the authoring language and
    # is mandatory on every `I18nText`; all 107 rows in `fuesse.yml` carry a
    # distinct one. A patch that matches no row, or more than one, is an ERROR
    # rather than a silent no-op — a shared card that was reworded must not
    # quietly stop being patched.
    #
    # Applied AFTER `rows`, so the two compose: replace the list, then edit it.
    rows_patch: dict[str, GrundwerteRowPatch] | None = None
    rechnungsfraktionen_label: I18nTextOptional | None = None
    rechnungsfraktionen: I18nText | None = None      # rich block, safe HTML
    aside_label: I18nTextOptional | None = None       # optional 2nd right-column block
    aside: I18nText | None = None                     # rich block (right column, below
                                                      # rechnungsfraktionen) — e.g. a
                                                      # «Verhältnis zu anderen Füßen» note
    aside2_label: I18nTextOptional | None = None      # optional 3rd right-column block,
    aside2: I18nText | None = None                    # rendered below `aside` (e.g. a
                                                      # «Tarif …» block moved off the rows)
    # Full-width prose UNDER both columns (rows on the left, the right-column
    # blocks). Used when the right column holds the units of account and the
    # system-level description of the standard needs its own row (Lybsk Møntfod,
    # curator 2026-10-15). Safe HTML, cites like the rest of the card.
    below_label: I18nTextOptional | None = None
    below: I18nText | None = None
    # Two-track layout; replaces the plain body when set (see GwTracks).
    tracks: GwTracks | None = None

    def all_rows(self) -> list[GrundwerteRow]:
        """Rows of the plain body followed by the rows inside `tracks`."""
        return list(self.rows) + (list(self.tracks.iter_rows()) if self.tracks else [])

    @model_validator(mode="after")
    def _check_acts(self) -> "Grundwerte":
        """Act references inside row values resolve to a decree row of this card.

        `act` sits only on `kind: decree` rows and is unique per card; every
        `data-act='…'` in any language of any row names one of them; and the
        decree→decree references (a Kongebrev whose parameters are «per the
        1514 Møntordning») form no cycle, so a hover card that follows the
        chain always reaches figures."""
        acts: dict[str, int] = {}
        for i, row in enumerate(self.all_rows()):
            if row.act is None:
                continue
            if row.kind != "decree":
                raise ValueError(f"grundwerte row {i}: `act` is allowed on kind: decree rows only")
            if row.act in acts:
                raise ValueError(f"grundwerte: act slug {row.act!r} used by rows {acts[row.act]} and {i}")
            acts[row.act] = i
        edges: dict[str, set[str]] = {}
        for i, row in enumerate(self.all_rows()):
            for lang, html in (row.value.model_dump() if hasattr(row.value, "model_dump") else dict(row.value)).items():
                if not html:
                    continue
                for slug in ACT_REF_RE.findall(html):
                    if slug not in acts:
                        raise ValueError(f"grundwerte row {i} ({lang}): data-act={slug!r} names no decree row of this card")
                    if row.act is not None:
                        edges.setdefault(row.act, set()).add(slug)
        # cycle check over decree→decree references
        state: dict[str, int] = {}
        def visit(n: str, path: list[str]) -> None:
            if state.get(n) == 2:
                return
            if state.get(n) == 1:
                raise ValueError(f"grundwerte: act references form a cycle: {' -> '.join(path + [n])}")
            state[n] = 1
            for m in edges.get(n, ()):
                visit(m, path + [n])
            state[n] = 2
        for n in list(edges):
            visit(n, [])
        return self


class FussEvent(_StrictBase):
    """One historical event year recorded for two scopes.

    Each event has a single canonical year per scope:
      - `anywhere` : the year *anywhere* the standard was active.
        Always present for an event that happened at all.
      - `holstein` : the year specifically within Schleswig-Holstein.
        `null` (or omitted) means the event did not apply in H —
        e.g. `first_mint.holstein = null` for a Copenhagen-only
        kronemont, or for a standard adopted in H but never minted there.

    `approx_anywhere` / `approx_holstein` flag uncertain dates (rendered
    elsewhere as `~YYYY`; the int is still stored verbatim).

    `firm_anywhere` / `firm_holstein` — read ONLY on `first_adoption` — mark
    whether the standard's founding year for that scope is a FIRM anchor (a
    dated ordinance/Møntordning, or a curator-certain de-facto start) versus
    an UNCERTAIN de-facto estimate. This drives the founding-era mint/phase
    START rule (`timeline.founding_mint_start`): when the earliest coin under
    the fuss carries a reign-window placeholder year (`year_is_reign_span`)
    that predates the earliest *dated* coin, a `firm` founding HARD-clips the
    mint stripe / phase start to the founding year (no fade), while a NON-firm
    (uncertain) founding starts the stripe from the reign coin's own year WITH
    the uncertainty fade. Deliberately a SEPARATE field from `approx_*` (curator
    direction 2026-07-10) so editing the display-approximation flag never
    silently changes the span rule. Default `True` (firm) — the field only
    matters for the handful of founding-era fusses whose earliest coin is a
    reign-window placeholder; set it `False` on a `first_adoption` scope whose
    founding is a genuinely uncertain de-facto estimate (e.g. the Danish
    Reichsdukatenfuß anywhere-scope, a Hans-era de-facto Goldgulden start).

    `note` is a brief plain-text explanation — typically *why* the year
    is approximate, or which forordning / Reichsabschied marks the date.
    """
    anywhere: int | None = None
    holstein: int | None = None
    approx_anywhere: bool = False
    approx_holstein: bool = False
    firm_anywhere: bool = True
    firm_holstein: bool = True
    note: str | None = None


class FussEvents(_StrictBase):
    """Five canonical historical events plus optional «sole» bookmarks.

    These atomic events are the source of truth. The three nested
    period types (visible as ▓ ⊂ ▒ ⊂ ░ in the timeline schematic)
    are derived from them:

      mint         = [first_mint, last_mint]                   (▓)
      status       = [std_start or first_adoption, std_end]    (▒)
      circulation  = [first_adoption, demonetisation]          (░)
      sole         = [sole_start, sole_end]                    (✦)
                     OPTIONAL — only set when the standard had a
                     distinct period of being the SOLE legal tender,
                     different from its broader status period. E.g.
                     Reichsgoldmuenzfuß had legal-tender status
                     1871-1914, but only became sole legal tender 1907
                     (after Vereinsthaler demon) → 1914 (war suspension).

    Storing events (not periods) avoids duplication: when first_mint
    coincides with first_adoption (the standard was minted from year
    one), the year appears once. Containment ▓ ⊂ ▒ ⊂ ░ usually holds
    historically, but rare cases break it (e.g. 9-Thaler-Fuß H:
    std_end 1622 < last_mint 1625 — Friedrich III. switched standards
    while transition strikes continued). Storing atomic events keeps
    such facts faithful; the visualization layer is free to expand
    boundaries for display.
    """
    first_adoption: FussEvent | None = None
    first_mint: FussEvent | None = None
    last_mint: FussEvent | None = None
    std_start: FussEvent | None = None
    """Start of the standard's legal force, when later than `first_adoption`
    (which then marks the start of use / circulation). Drives only the
    status layer; per scope it falls back to `first_adoption`."""
    std_end: FussEvent | None = None
    demonetisation: FussEvent | None = None
    sole_start: FussEvent | None = None
    sole_end: FussEvent | None = None
    anywhere_label: I18nText | None = None
    """Short translatable label for the `anywhere` scope, used in
    layer tooltips. Concretely identifies *where* "anywhere" means
    for THIS stope — e.g. «Священна Римська імперія», «Данія-Норвегія»,
    «Дансько-холштинський Гезамтштат», «Wiener Münzvertrag-Raum». The
    `holstein` scope uses the global UI string `tl.scope.holstein`."""


class Fuss(_StrictBase):
    """A global Münzfuß mathematical definition."""
    id: str = ""  # filled in by loader
    name: I18nText
    historical_name: str | None = None
    # ↑ Period-correct or near-period name (Reichsmüntzfuß, Speciesfuß,
    # Kurantmøntfod, Rigsbankfod, Vereinsmüntzfuß, Kronemøntfod, …).
    # Single string in original orthography (German with ß/ä; Danish with ø);
    # not localised — these are proper-noun monetary terms shared across all
    # rendered languages. Rendered in `.phistorical` above `.psub` in the
    # phase-header.
    metal: Literal["silver", "gold"]
    grid_unit_g: float = Field(..., description="E.g., 233.856 for Cöllnische Marck")
    grid_unit_by_phase: dict[str, float] | None = Field(
        None,
        description=(
            "Per-phase override of `grid_unit_g` for the N/Marck columns and "
            "the implied-fuss computation, keyed by phase id. For a fuss whose "
            "earliest phase followed a different mark (nobel_fod Phase 0: "
            "troy mark 244.75 g (1487 Netherlands ordinance), before the "
            "Cologne-mark Møntordning "
            "of 1514). Absent phase → `grid_unit_g`."
        ),
    )
    grid_unit_name: str | None = Field(
        None,
        description=(
            "Human-readable name of the mass unit measured by "
            "`grid_unit_g`. The canonical period-correct form, e.g. "
            "«Cöllnische Marck» (233.856 g; default for pre-imperial "
            "Danish + Reichsthaler-family stops), «Zollpfund» (500 g; "
            "Vereinsmüntzfuß 1857 + Reichsgoldmüntzfuß 1871), «Pfund "
            "metrisch» (500 g; Wiener Münzvertrag gold), «Kilogramm» "
            "(1000 g; Skandinavisk Møntunion 1873). Together with "
            "`grid_stops` and `grid_unit_convention` this fields gives "
            "the complete period-formula «N Stück per <unit> [rauh|fein] "
            "@ <fineness_period>»."
        ),
    )
    grid_stops: float = Field(..., description="E.g., 9.25 for 9¼-Fuß")
    grid_unit_convention: Literal["rauh", "fein"] | None = Field(
        None,
        description=(
            "Period convention anchor for `grid_unit_g` + `grid_stops`. "
            "`rauh` (alloyed metal mass) — pre-Reichsabschied 1566 stops "
            "express N pieces per ROUGH Cölln. Marck @ Lod-fineness "
            "(e.g. C-III Royal Dalerfod «8 Daler aus der Marck rauh @ "
            "14½ Lod»; same convention applies to 8_5_gylden_fod, "
            "8_gylden_fod, christian_iii_*, rhinsk_gylden_fod, "
            "f2_guldkrone_fod, nobel_fod, rosenobel_fod, kronemont*, "
            "guldkrone, reichsdukatenfuss, pistolenfuss, "
            "courantdukatenfuss). `fein` (pure metal mass) — post-1566 "
            "imperial-aligned stops express N pieces per FINE Cölln. "
            "Marck or Pfund (e.g. 9-Thaler-Fuß «9 Reichsthaler aus der "
            "Marck fein», 9_25_thaler, 11_333_thaler, 18_5_thaler, "
            "30_thaler, vereinsgoldmuenze, reichsgoldmuenzfuss, "
            "kronefod). Optional for backward compatibility; new stops "
            "must declare. The unit itself (Marck / Pfund / kg) is "
            "captured by `grid_unit_name` + `grid_unit_g`."
        ),
    )
    hede_yield: HedeMuentzfussYield | None = Field(
        None,
        description=(
            "Hede's «marken fin udbragt til N <unit>» for the standard as a "
            "whole — the daler value one FINE mark yields. Equal to "
            "`grid_stops` only when the fuss's unit coin IS the accounting "
            "daler (9¼, 18½, 11⅓); for the krone standards the two differ "
            "(pieces per rough mark vs daler per fine mark), so the value "
            "is kept here instead of being inferred from `grid_stops`."
        ),
    )
    fineness_standard: float = Field(..., ge=0.0, le=1.0)
    fineness_period: str | None = Field(
        None,
        description=(
            "Period-form fineness expression in the source-attested "
            "unit (Karat/Grän for gold, Lod/Loth for silver, ‰ for "
            "post-1857 metric-era stops). Examples: «23 Karat 8 Grän» "
            "(reichsdukatenfuss .986), «14½ Lod» (christian_iii_"
            "dalerfod .906), «14²⁄₉ Loth» (9_thaler .8889), «21¾ Karat» "
            "(pistolenfuss .903), «900‰» (kronefod metric-era). "
            "Complements the decimal `fineness_standard` (machine-"
            "readable) and `fineness_display` (full formatted string "
            "for rendering). This is the bare period locator — the "
            "audit-/query-facing value for «what unit did the source "
            "use» without parsing display prose."
        ),
    )
    fineness_display: str | None = None
    description: I18nText | None = None
    description_in_card: bool = Field(
        False,
        description=(
            "True once the fuss's system-level description has moved out of "
            "`description` into the card text (`grundwerte.rechnungsfraktionen`). "
            "Read by the `fuss-description` skill helper so it knows which field "
            "carries the prose; the renderer does not use it."
        ),
    )
    grundwerte: Grundwerte | None = None
    fractions: dict[str, Fraction]
    events: FussEvents | None = None
    # Named coinage norms of this Fuß (pieces per mark + fineness in Lot, the
    # acts' count) — the targets a coin's `standards` point at. Used where one
    # fraction target per phase cannot carry the coins: Lybsk Møntfod period 0,
    # whose coins rest on different (attested or hypothetical) Lübeck norms
    # (curator 2026-12-10; docs/research/flensborg_dreiling_427_standards_grid.md).
    norms: "dict[str, Norm] | None" = None


class Norm(_StrictBase):
    """One coinage norm: N pieces from the weighed mark at L Lot (16 = the
    silver counted as pure). `status` says whether an act states it or it is a
    hypothesis inferred from the coins; `act` names the instrument."""
    pieces: float
    lot: float
    lot_label: str | None = None          # «13⁹⁄₁₉» where the float is not readable
    status: Literal["act", "hypothesis"]
    act: "I18nText | None" = None         # e.g. «рецес 10 березня 1392»
    note: "I18nText | None" = None        # tooltip of the standard cell


class StandardRef(_StrictBase):
    """A coin's standard: a norm of its Fuß and the real fineness S (Lot) of the
    silver its mint counted as 16. S None = not known (no assay to derive it)."""
    norm: str
    s: float | None = None


# =============================================================================
# Location YAML: phases + coins
# =============================================================================

class Phase(_StrictBase):
    id: str
    year_from: int
    year_to: int
    from_label: str
    to_label: str
    title: I18nText
    description: I18nText | None = None     # short .phd tagline under the .ph header
    context: I18nText | None = None         # <details>Kontext und Details</details> rich-HTML block
    mt_caption: I18nText | None = None      # caption rendered above the first coin table
    # Class ids (`c-…`) of coins whose rows open this phase's table, in the order
    # given; every other row follows in the normal order (categorize._row_order).
    lead_coins: list[str] | None = None

    @model_validator(mode="after")
    def check_year_order(self):
        if self.year_to < self.year_from:
            raise ValueError(f"phase {self.id}: year_to ({self.year_to}) < year_from ({self.year_from})")
        return self


class FussSpec(_StrictBase):
    """The one-line parameter formula under a fuss title — «67 Dukat /
    Cöllnische Marck rauh / 23 Karat 8 Grän».

    Per-location (it sits on FussPeriod), because the curator asked for it on
    the Danish page only. Every slot is the SOURCE's figure, not a
    re-derivation: `count` is a display string so a printed fraction such as
    Hede's «12 257/700» survives verbatim. Unit words (the mark, rauh/fein,
    Karat/Lod/…) are localised by the renderer; `coin` never is (§2 tier 2).
    """
    count: str                      # «16», «8½», «12 ²⁵⁷⁄₇₀₀», «37,2» (comma; en swaps to a point)
    coin: str                       # «Nobel», «Speciedaler» — untranslated
    unit: Literal["cologne_mark", "troy_mark", "troy_pound", "kilogram"] = "cologne_mark"
    basis: Literal["rauh", "fein"]
    fineness: list[str]             # values; several = successive standards, in order
    fineness_unit: str | None = None  # Karat / Lod / Loth / ‰; None when a value carries its own units («23 Karat 8 Grän»)
    fineness_join: Literal["chrono", "per_denomination"] = "chrono"
    # chrono → «23½ → 23 → 23½ Karat»; per_denomination → «20 · 22⅙ · 22½ Karat»
    unverified: bool = False        # a slot the source does not attest → trailing (?)
    # Optional lead-in naming the phase(s) this line covers («Phase 0»), used
    # when `FussPeriod.spec` is a list — one formula per distinct standard.
    label: I18nText | None = None
    # Phase ids this formula describes. A phase listed here shows the formula
    # under its own header inside the details; a spec without `phases` is shown
    # only under the fuss title.
    phases: list[str] | None = None
    # Per-slot (?) when only the fineness is unattested (the count + mark are
    # sourced). `unverified` marks the whole line.
    fineness_unverified: bool = False
    # Tooltip on that (?) — why the fineness is not attested and where the
    # figure shown comes from. Without it the marker carries no tooltip.
    fineness_note: I18nText | None = None


class FussInstrument(_StrictBase):
    """A legal instrument (ordinance, imperial resolution) shown inside the
    details of a fuss, as its own block placed before the phase `before`."""
    before: str
    title: I18nText
    spec: FussSpec | None = None
    text: I18nText | None = None


class FussPeriod(_StrictBase):
    """Per-location framing of a single Müntzfuß: validity range + background + closing summary.

    Also acts as the per-location override layer for select shared/fuesse.yml
    fields (per the per-location-override design 2026-05-22). When any of
    `name`, `historical_name`, `description`, or `grundwerte` is set in
    a location's `fuss_periods.<fuss>` block, the build resolver overlays
    it on the shared Fuß definition for THIS page. Sub-keys of `grundwerte`
    (heading/subheading/badge/rechnungsfraktionen_label/rechnungsfraktionen)
    are independently overridable; the `rows` list, when provided, FULLY
    REPLACES the shared list (no list-level deep-merge).

    Use case: the same physical Fuß (e.g. Reichsdukatenfuß = Hungarian-
    Venetian Dukat tradition) gets distinct narratives on the Danish vs
    German page — on denmark.yml it surfaces as «Rigsdukatfod 1481-1876
    Hungarian-Goldgulden tradition»; on lubeck/SH pages it stays the
    canonical imperial «Reichsdukatenfuß 1559+». Same Fuß ID, same
    coins, different framing.
    """
    pdate_label: I18nText | None = None      # .pdate — e.g. "Geltungsbereich in Holstein: ca. 1625 → 24. Aug. 1866 · ca. 240 Jahre"
    hintergrund: I18nText | None = None      # .psub — short summary (1–3 sentences) shown in the fuss title block
    details: I18nText | None = None          # .fuss-hintergrund — long-form historical context, rendered inside the «Деталі» toggle
    closing: I18nText | None = None          # .terr summary block rendered after the last phase
    closing_label: I18nTextOptional | None = None  # small uppercase .tlb inside .terr

    # ---- Per-location override layer (opt-in; absent → fall back to shared/fuesse.yml) ----
    name: I18nText | None = None                   # override Fuss.name on this page
    historical_name: str | None = None             # override Fuss.historical_name
    description: I18nText | None = None            # override Fuss.description (long intro)
    grundwerte: Grundwerte | None = None           # override Fuss.grundwerte (deep-merge on top-level sub-keys; lists replace)
    # Per-page Δ target. Merged per fraction key onto Fuss.fractions, so a page
    # overrides only the fractions it names and inherits the rest.
    #
    # Needed because `soll_fein_by_phase` is keyed by PHASE ID while phase ids
    # are per-page: `reichsdukatenfuss` runs I·II·III·IV on both denmark
    # (1531-1601 / 1602-1611 / 1623-1726 / 1726-1802) and schleswig_holstein
    # (1600-1726 / 1726-1771 / 1771-1813 / 1813-1871), so the SAME id denotes
    # different periods. Denmark's phase II is the Forordning af 8. september
    # 1602 and carries that ordinance's lower fine weight; Schleswig-Holstein's
    # phase II is the 1726 Courant union and must keep the imperial value. On
    # the shared table one of the two is always wrong (it briefly was, for the
    # two Plön ducats of 1760).
    #
    # Use it ONLY for a genuine per-page divergence. A value that is right
    # everywhere belongs on the shared fuss, where every page picks it up.
    fractions: dict[str, Fraction] | None = None
    # .pspec — parameter line(s) under the title (see FussSpec). A list gives
    # one line per successive standard, earliest first (nobel_fod: troy-mark
    # Phase 0 above the Cologne-mark Møntordning line).
    spec: FussSpec | list[FussSpec] | None = None
    instruments: list[FussInstrument] | None = None   # legal instruments shown as blocks inside the details


class KMRef(_StrictBase):
    """A Krause-Mishler reference with an optional register tag.

    Krause publishes regional volumes with independent numbering
    (Denmark vs Schleswig-Holstein vs Norway vs German States…) —
    KM-25 in the Denmark volume is unrelated to KM-25 in the SH
    volume. When ONE coin appears in MULTIPLE Krause volumes under
    DIFFERENT numbers (e.g. a Glückstadt issue catalogued both as
    DK-KM-25 and SH-KM-87), every list entry needs its own register
    tag so the renderer can disambiguate.

    The `register` value is short region code: `DK` (Denmark), `SH`
    (Schleswig-Holstein), `NO` (Norway), `DE-*` (German states by
    sub-region). `None` means «inherit the page's default register»
    (see Location.km_register). The compute layer's rendering rule:

      * Single list entry with implicit register (= None or equals
        page's default) → bare «KM#» prefix.
      * Single list entry with non-default register → «KM-<reg>#»
        prefix + tooltip.
      * Multiple list entries → every token «KM-<reg>#» + tooltip
        (so the reader can read off which catalog volume each
        number lives in).
    """
    value: str
    register: str | None = None
    # True when no source named the volume and it was read off the issuing
    # entity (lib.km_registers); the tooltip then says so.
    register_inferred: bool = False


class CatalogRefs(_StrictBase):
    # `km` accepts four shapes:
    #   * scalar string (e.g. `'73'`) — single KM in the page's default
    #     register
    #   * dict `{<register>: <km> | [<km>, …]}` (V2, per V2_PIPELINE.md §4) —
    #     explicit per-register namespacing for a coin catalogued in multiple
    #     Krause volumes; each register's value is a single KM OR a list of KMs
    #     (a coin may carry several KM numbers within one volume — e.g.
    #     `{sh: ['108','110','114'], dk: ['77','77.1','77.2','83']}`). Build
    #     assembly's `resolve_km_for_location()` picks the entry whose register
    #     matches the current display location. Keys match
    #     `data/locations/<loc>.yml::km_register` casing (`'dk'`, `'sh'`, …) —
    #     lookup is case-insensitive.
    #   * list of strings — multi-KM (same coin in multiple Krause
    #     volumes), all rendered with page's default register
    #   * list of KMRef objects — multi-KM with per-entry register tags
    # See KMRef docstring for the cross-register rendering rules; see
    # V2_PIPELINE.md §4 for the dict-form rationale.
    km: str | dict[str, str | list[str]] | list[str | KMRef] | None = None
    lange: str | list[str] | None = None
    # `hede` (and parallel `sieg` / `schou`) accept a list form when the
    # coin is a Krause-KM-canonical entry that spans multiple Hede sub-
    # letters (mint-master / die-cutter variants Krause folds into one
    # type). Example: KM-81 = Hede 115A / 115B / 115C / 115D. The list
    # entries are positionally aligned with `sieg` / `schou` when those
    # are also lists, so a renderer can pair them per-sub-letter when
    # showing the breakdown. Scalar form remains the default for
    # single-sub-letter coins.
    hede: str | list[str] | None = None
    # Ruler-volume code per danskmoent.dk URL convention. Hede 1971
    # publishes a separate catalogue volume per Danish king, so
    # «Hede 28» is ambiguous across rulers (Christian IV's c4h28
    # is a different coin from Christian VII's c7h28). Storing the
    # volume code explicitly lets the matcher and any future
    # cross-source tooling disambiguate without re-deriving from
    # `coin.ruler`. Codes follow the danskmoent.dk URL pattern:
    # c{N}h for Christian {N}, f{N}h for Frederik {N}, etc. Keep
    # `hede` as the bare number+suffix; the full reference is
    # f"{hede_volume}{hede}" when both are set.
    hede_volume: str | None = None
    sieg: str | list[str] | None = None
    # Sieg catalog number as printed in Holger Hede's "Danmarks og Norges
    # Mønter" 1964/1971 (via danskmoent.dk's Hede pages). The Sieg-
    # Møntkatalog is an annual catalogue (43rd ed in 2016 per Numista's
    # SIEG literature record) with renumbering between editions, so the
    # number printed in Hede 1971 (= the Sieg edition contemporaneous
    # with that monograph, c. 1960s-1970s) systematically differs from
    # the number printed in modern auction catalogues like Stack's
    # Bowers Bruun PDF 2024-2026. Typical offset ≈ +16 across the
    # Christian IV silver section (c4h*); other ranges vary. We keep
    # `sieg` as the modern reference for cross-checking against current
    # auction citations, and `sieg_hede1971` records the older number
    # so a researcher cross-checking against Hede 1971 / danskmoent.dk
    # finds the entry. The renderer only surfaces `(Hede-1971: X)` when
    # the two values differ.
    sieg_hede1971: str | None = None
    schou: str | list[str] | None = None
    # Schou catalog number as printed in Hede 1971 / danskmoent.dk
    # when it differs from the modern Schou citation (analogous to
    # `sieg_hede1971`). H. H. Schou's «Beskrivelse af de paa Den
    # Kongelige Mønt- og Medaillesamling forefundne mønter» (1926-1929)
    # is itself stable — but Hede 1971 sometimes prints a Schou range
    # like «3,31» where modern citations give the per-coin Schou number
    # (e.g. «3» for one sub-variant); this field preserves the Hede
    # 1971 reading.
    # Per CLAUDE.md «Data-accumulation principle»: every catalog ref
    # below accepts `str | list[str]`. When the cross-source merger
    # encounters two members with different values for the same ref
    # (e.g. two distinct Numista N#s describing the same physical
    # coin), it emits list-form to preserve both. Render layer picks
    # one for display; data layer keeps everything. Same goes for
    # legacy V1-singleton refs — list-form is opt-in via merger.
    schou_hede1971: str | None = None
    # Sieg and Friedberg number the Danish and the Norwegian volumes
    # separately, like Krause. A bare `sieg` / `fr` is in the volume of the
    # record's own entity (Norwegian for danish_norway, Danish otherwise); a
    # number a source names as being in the OTHER volume goes here — Bruun
    # lot 13202, a Norwegian 3 Krone: «Sieg-21 (Denmark); Sieg-13 (Norway)»
    # → sieg 13, sieg_denmark 21. The merger scopes each by its volume so
    # numbers of different volumes are never compared (curator 2026-11-17).
    sieg_denmark: str | list[str] | None = None
    sieg_norway: str | list[str] | None = None
    fr: str | list[str] | None = None
    fr_denmark: str | list[str] | None = None
    fr_norway: str | list[str] | None = None
    dav: str | list[str] | None = None
    # Galster — primary Danish-medieval catalogue (Georg Galster's series of
    # «Mønter fra ...» publications). `galster_volume` parallels
    # `hede_volume` — the per-ruler / per-series volume code where bare
    # `galster` numbers would otherwise collide across publications.
    galster: str | list[str] | None = None
    galster_volume: str | list[str] | None = None
    # Jensen-Skjoldager catalogue — Norwegian medieval (pre-1481) supplemental
    # to Galster, used in galster + bruun seeds for Norwegian-tier coinage.
    jensen_skjoldager: str | list[str] | None = None
    # Schive — Norwegian C. I. Schive «Norges Mynter til Henrik III».
    schive: str | list[str] | None = None
    # Skaare — Kolbjørn Skaare, «Coins and Coinage in Viking-Age Norway»
    # (1976) / «Norges mynthistorie» (1995).
    skaare: str | list[str] | None = None
    # Friedberg — Robert Friedberg «Gold Coins of the World». Global gold
    # reference; cited for Danish-Norwegian gold issues.
    friedberg: str | list[str] | None = None
    # Davenport (long-form variant emitted by some seed parsers;
    # `dav` short alias used by the V1 main builder).
    davenport: str | list[str] | None = None
    # Madai-Bach pre-Krause numbering for Schleswig-Holstein duchy coins
    # (used by NumisMaster on entries pre-1604 where KM# was never assigned;
    # appears as «MB# 27» on the source page's catalog-number field).
    mb: str | list[str] | None = None
    # NMD — Norwegian medieval-era catalogue cited alongside Sieg/Galster
    # in the Bruun PDFs (esp. pre-1541 Norway lots). Cited as «NMD-1»,
    # «NMD-2», etc.
    nmd: str | list[str] | None = None
    # FP — Frank Pedersen, «Christian den VII's mønter 1766-1808/1812»
    # (Copenhagen 2017), per the Bruun catalogues' bibliography. Christian
    # VII-specific Danish + Norwegian catalogue cited alongside Hede/Sieg/Schou on
    # 1766-1808 lots in the Bruun PDFs. Cited as «FP-9.3», «FP-44.6»,
    # «FP-36», etc. Both base-numbers and sub-variant decimals appear.
    fp: str | list[str] | None = None
    # ── Additional regional catalogues surfaced by KMM / Nationalmuseet
    #    (the museum `typeNumber` field; see docs/KMK_HARVEST.md). All cited
    #    in-scope; abbreviation in parens is the KMM `typeNumber` prefix. ──
    # Thomsen («Th.») — C. J. Thomsen's collection catalogue, Danish.
    thomsen: str | list[str] | None = None
    # Bergsøe («Bgs.») — Danish (Vilhelm Bergsøe), medals + coins.
    bergsoe: str | list[str] | None = None
    # Hauberg («Hbg.») — P. Hauberg's medieval catalogues (1885 «… 1241-1377»,
    # numbered per ruler and mint; 1900 «… indtil 1146»; 1906 «… 1146-1241»).
    # KMM's «Hbg. N» does not say which; see luebischer_muenzfuss.md §6d.
    hauberg: str | list[str] | None = None
    # Aagaard («Aagaard 1996 …») — Danish modern typology reference.
    aagaard: str | list[str] | None = None
    # Welter — Gerhard Welter, «Die Münzen der Welfen» (Brunswick-Lüneburg).
    welter: str | list[str] | None = None
    # Fiala — Eduard Fiala, Brunswick-Lüneburg coinage.
    fiala: str | list[str] | None = None
    # Behrens — Hermann Behrens, «Münzen und Medaillen der Stadt Hamburg»
    # / «… der Stadt und des Bisthums Lübeck» (Hanseatic).
    behrens: str | list[str] | None = None
    # Gaedechens — O. C. Gaedechens, Hamburg coins + medals.
    gaedechens: str | list[str] | None = None
    # Jesse — Wilhelm Jesse, «Der wendische Münzverein» (Hamburg / Lübeck /
    # Mecklenburg Hanseatic monetary union).
    jesse: str | list[str] | None = None
    # Kreber — Hamburg medal / coin catalogue.
    kreber: str | list[str] | None = None
    # Bruun citation. collection-id IS list-form: same physical coin
    # type can appear in MULTIPLE Bruun lots (different specimens) with
    # their own collection ids — the merger preserves every distinct id.
    # The former specimen anchor (bruun_part / bruun_lot_no / bruun_page)
    # was retired 2026-11-10: nothing rendered it, every lot is cited in
    # `sources[]`, and the stored anchor rode onto other coins through the
    # self-union. A part / lot / page is read from the citation.
    bruun_collection_id: str | list[str] | None = None
    bruun_lot: str | list[str] | None = None
    # Numista N#: list-form when two N#s describe the same physical
    # coin (rare but happens — sub-variants Numista chose to split that
    # other sources merge).
    numista: str | list[str] | None = None
    others: list[str] = Field(default_factory=list)


class Source(_StrictBase):
    type: Literal["numista", "ucoin", "auction", "museum", "literature", "web", "other"] = "other"
    url: str | None = None
    ref: str | None = None
    note: str | None = None
    image: bool | None = None
    """Whether the cited record shows a photograph of the coin (curator
    2026-12-02, written by the SHM builder); None = not recorded. Not rendered;
    absorb prefers a photographed specimen among equals."""
    display: bool = True
    """When False the citation is SUPPRESSED from the rendered table but kept in
    the data (data-accumulation principle — nothing is lost). Set by the
    specimen-thinning pass for weightless museum over-collections: when a coin
    has no weight and ≥5 KMM specimen citations, only ~3 representatives stay
    visible (imaged-first), the rest are display:false. The renderer skips
    display:false sources; the YAML retains every link + datum under the hood."""


class MintmasterEntry(_StrictBase):
    """One source-attributed mintmaster reading for a coin (curator 2026-10-13).

    Structured successor-in-waiting to the scalar `Coin.mintmaster` string,
    prepared for a future «Monetmeister» table column and NOT rendered yet.
    The scalar stays the pipeline's field (merger gap-fill, absorb
    foundation-immutable, verify_reflow scalar check); this list is
    curator-filled per coin and carries what the scalar cannot: the source of
    each attribution, the years a master served when a type spans several,
    and an either/or attribution («Herman van Nassau or Hans Sever») as two
    entries with `certain: false` instead of one prose string.
    """
    name: str = Field(..., min_length=1)
    years: str | None = None
    source: str = Field(..., min_length=1)
    certain: bool = Field(
        True,
        description=(
            "False when the source gives this master as one of alternatives "
            "or with its own hedge; the attribution is the source's, not ours."
        ),
    )


class FussRef(_StrictBase):
    """One line in the Fuß-column for a coin (primary / secondary / tertiary).
    Used for dual- or triple-denominated coins where the same silver content
    simultaneously expresses a fraction of several Müntzfüße."""
    rank: Literal["primary", "secondary", "tertiary", "plain"] = "plain"
    label: I18nText


class Coin(_StrictBase):
    id: str
    fuss: str = Field(..., description="FK to shared/fuesse.yml")
    phase: str | dict[str, str] = Field(
        ...,
        description=(
            "FK to location.phases[fuss]. Scalar string for the 90% case "
            "(coin sits in the same phase on every display page it surfaces "
            "on). Dict `{loc_id: phase_id}` (V2, per V2_PIPELINE.md §5) when "
            "the same coin lives in different local periodisations across "
            "the display pages of multi-consumer entity files. The build "
            "assembly's `resolve_phase_for_location()` picks the matching "
            "key at render time."
        ),
    )
    kind: Literal["kurant", "scheide", "tarif", "tarif_subunit", "gedenk"]
    nominal: str = Field(..., description="Literal inscription or closest transcription")
    # The source doubts the denomination («1 Hvid?»): the nominal is shown
    # with «(?)» (curator 2026-10-26, lib.nominal_synonyms.split_nominal).
    nominal_verified: bool = True
    # A penning equivalent the cataloguer wrote into the nominal («(= 3
    # Pennings)»); not on the coin (§1), so the note shows it instead.
    nominal_equiv: str | None = None
    # The nominal-column analogue of ruler_mark / ruler_alts. A curation mark
    # on the nominal a source PRINTED, written on that source's seed. An
    # «erroneous» mark is presentational: `seed_merge.apply_nominal_mark`
    # moves the printed nominal into `nominal_mark.value` and clears it on the
    # seed, so it takes part in no matching and never becomes the class's
    # nominal; the page shows it, muted with «(!)», beside the real nominal
    # via `nominal_alts`. Founding case (curator 2026-11-06): danskmoent's
    # page for Hede 59 (Christian V) heads «1 Dukat»; its image caption, the
    # Hede overview row and Hede's own article name the coin a 2 Dukat.
    nominal_mark: "YearMark | None" = None
    nominal_alts: "list[YearAlt] | None" = None
    # year_label / year_first are REQUIRED for classified coins, but OPTIONAL for
    # `fuss == seed_unsorted` — undated KMM museum specimens (no year, no KM) are
    # legitimately yearless and never render; enforced by `_check_year_required`.
    year_label: str | None = None
    year_first: int | None = None
    year_last: int | None = None
    year_verified: bool = Field(
        True,
        description=(
            "True when the coin's year is attested by the coin's own "
            "inscription (the inscription IS the source per CLAUDE.md §5 "
            "tier 1) OR by a catalogue's exact dating. False when the "
            "year is an attribution-only estimate (typical for undated "
            "Klippen / counterstrikes / no-date issues where Bruun / "
            "Hede gives «ca. NNNN» or «ND»). Render layer surfaces a "
            "(?) marker next to the year column when False — analogous "
            "to the `*_verified` flags for metal / fineness / weight / "
            "diameter / mint. The `year_label` field itself stays plain "
            "decimal per §3a; the uncertainty is expressed via this "
            "flag, NOT by inlining «(?)» / «ca.» / «ND» into the label."
        ),
    )
    year_is_reign_span: bool = Field(
        False,
        description=(
            "Distinguishes the TWO reasons a year can be unverified "
            "(year_verified=False), which the (?) marker alone conflates "
            "(curator direction 2026-07-09). False (default) — the year is "
            "an approximate-but-narrow estimate (e.g. «1496-1497» for a Hans "
            "Rhinsk Gylden: the true year is close but not pinned). True — the "
            "year range is the RULER'S REIGN window, used only because no "
            "narrower window is recorded (e.g. «1588-1648» = Christian IV's "
            "whole reign, the cataloguer tagged the piece with the reign, not "
            "a mint year). Purely a DATA distinction: the render layer treats "
            "both the same (both are year_verified=False → both show the (?) "
            "marker), and both are excluded from phase outer-span expansion. "
            "The flag exists so audits / queries / future curation can tell an "
            "imprecise-year coin from a reign-placeholder coin. Set "
            "automatically by the absorb reign-span override when the resolved "
            "year range == the ruler's reign (lib.ruler_reigns)."
        ),
    )
    year_ranges: list[list[int]] | None = Field(
        None,
        description=(
            "Optional list of explicit `[first, last]` minted-year sub-ranges "
            "for coins NOT struck continuously across [year_first, year_last]. "
            "Use when Numista (or any source) shows actual struck years are "
            "sparse — e.g. KM#75 N#313684 spans 1625-1657 in the summary but "
            "was actually struck only 1625-1626, 1635-1636, 1656-1657. When "
            "set, the per-year mintage marker on the timeline iterates "
            "year_ranges (NOT [year_first, year_last]) so the visualization "
            "and tooltip counts reflect real minting activity."
        ),
    )
    # A curation mark on the coin's OWN year, written on the seed of the source
    # that published it (never on seed_unified / final — both are regenerated).
    # The year-column analogue of FieldValue.suspect / .erroneous: the source's
    # year stays in the seed, and when the merger holds it out of the displayed
    # year (a `year_demote`), the merged entry lists it in `year_alts` beside
    # the year with the marker and the reason in the tooltip. Founding case:
    # the Münzkabinett Berlin's «um 1506» (Dannenberg 1859) on the Frederik I
    # Gottorp Goldgulden, Galster 122 (docs/research/frederik_i_gottorp_goldgulden_dating.md).
    year_mark: "YearMark | None" = None
    # Alternative years a member source publishes that do NOT drive the
    # displayed year — each with its source, its mark kind and the reader-facing
    # reason. Emitted by the cross-source merger from the members' `year_mark`,
    # unioned by absorb; never hand-written on final.
    year_alts: "list[YearAlt] | None" = None
    # Reader-facing explanation of an estimated year, shown as the tooltip of
    # the year's «(?)» in place of the generic one. Set by the merger from a
    # curator `year_window` (merge_decisions), when the shown year compiles
    # several sources' datings; carried to final by absorb.
    year_note: I18nText | None = None
    # The tooltip of the «[ ]» of a compiled hedged range: only the datings the
    # range is taken from (attribution `basis_note`, curator 2026-11-30).
    year_basis_note: I18nText | None = None
    # The first year is approximate («~1365–1381»): set by the merger from an
    # attribution's `approx_first: true`, carried to final by absorb, rendered
    # as «~» before the label. year_label itself stays plain decimal (§3a)
    # (curator 2026-12-11, Flensborg Witten / Viertelwitten).
    year_first_approx: bool = False
    # A bound the works give as one of two years («1379/81» — the recess of
    # 1379 or of 1381): the other year, shown as «1379/81» in place of the
    # bound; year_first / year_last keep the outer year (curator 2026-12-11).
    year_first_or: int | None = None
    year_last_or: int | None = None
    # The norms the coin can be regarded as struck to, with S (attribution
    # `field: standard`, applied by the merger, carried to final by absorb).
    # When present, the coin's table row measures Δ against these norms per
    # weight reading (compute._apply_standards).
    standards: "list[StandardRef] | None" = None
    standards_note: I18nText | None = None
    # One source prints the year plainly, another uncertainly (Bruun «ND (ca.
    # …)», NGC «(ca1611)»): the year stays unverified and both sides are kept
    # for review — the plain one is not necessarily right (curator
    # 2026-10-29). A KMM year is listed but never settles it. Set by the
    # merger, carried to final by absorb from the live members; not rendered.
    year_conflict: "YearConflict | None" = None
    # Per field («year», «ruler», «mint», «metal», «fineness», «weight»,
    # «diameter»): every source that gives the value uncertainly, or the basis
    # on which the pipeline inferred it — kept whole, one entry per source,
    # never collapsed (curator 2026-10-29). Written by the seed builder where it
    # sets `<field>_verified: False`; unioned by the merger; carried to final
    # by absorb from the live members only. Drives «(?)» (hedged) vs «[ … ]»
    # (inferred) and the tooltip (docs/plans/uncertainty_markers.md).
    uncertainty: "dict[Literal['year', 'ruler', 'mint', 'metal', 'fineness', 'weight', 'diameter', 'nominal'], list[UncertainReading]] | None" = None
    # A source's own statement that the object is (or may be) a forgery,
    # kept VERBATIM («falsk?», «H. 99 B, samtidig forfalskning?», «Falsk som
    # H. 52»). Recorded so the information is not lost; nothing reads it yet
    # — no render, no classification, no exclusion (curator 2026-10-17: what
    # to do with forgeries is decided later). Emitted by the KMM seed builder.
    forgery_flag: str | None = None
    ruler: str | None = None
    ruler_verified: bool = Field(
        True,
        description=(
            "Whether the ruler attribution comes from a source-attested "
            "reading (coin inscription, Hede page header, Numista entry "
            "with explicit ruler field). False when the attribution is "
            "suspect — typical trigger 2026-05-22: ucoin source data "
            "occasionally tags a coin with a king whose reign doesn't "
            "cover the coin's minting year (e.g. ucoin tid=79557 «4 "
            "Skilling 1807 — Frederick VI» but Christian VII reigned "
            "until 13 March 1808). The ucoin builder's reign-window "
            "check flips this False, then the cross-source merger's "
            "verified-wins rule (§4) lets NumisMaster / Bruun / Hede "
            "attestations override the suspect ucoin reading."
        ),
    )
    # The ruler-column analogue of year_mark / year_alts: a curation mark on
    # the ruler a source published, written on that source's seed. When a
    # curator `_source_errata` replaces the seed's ruler, `value` keeps what the
    # source printed; the merger turns the mark into `ruler_alts`, shown beside
    # the displayed ruler with «(*)» / «(!)» and the reason in the tooltip.
    # Founding case: KMM 331973 «Hans» on a Hauberg-numbered Lund penning
    # (docs/research/luebischer_muenzfuss.md §6d).
    ruler_mark: "YearMark | None" = None
    ruler_alts: "list[YearAlt] | None" = None
    mint: str | list[str] | None = Field(
        None,
        description=(
            "Mint city/cities where the coin was struck. A bare string for "
            "single-mint coins (the common case); a list of strings when the "
            "same type was struck IN PARALLEL at multiple mints (e.g. "
            "['Altona', 'Kopenhagen', 'Kongsberg'] for Christian VII's 1 Skilling "
            "1771). Mintmaster initials NEVER live in this field — they go in "
            "the dedicated `mintmaster` field (per user policy 2026-05-18 / "
            "V2_DECISIONS D32). The render layer joins list entries with «, » "
            "for the mint column."
        ),
    )
    mint_verified: bool = True
    # The mint-column analogue of ruler_mark / ruler_alts. A curation mark on
    # the mint a source PRINTED, written on that source's seed. An «erroneous»
    # mark is purely presentational: `seed_merge.apply_mint_mark` moves the
    # printed mint into `mint_mark.value` and clears `mint`, so the value takes
    # part in nothing — not the class's mints, not matching, not entity
    # routing — and is only shown, muted with «(!)», beside the real mint via
    # `mint_alts` (curator 2026-10-18). A «suspect» mark keeps the mint in
    # play. Founding case: Bruun Part V lot 14206 prints «Copenhagen Mint» for
    # the Altona Rejsedaler 1788 (Hede 25).
    mint_mark: "YearMark | None" = None
    mint_alts: "list[YearAlt] | None" = None
    # The metal-column analogue (curator 2026-11-07). An «erroneous» mark on the
    # metal a source printed: `seed_merge.apply_metal_mark` moves the value into
    # `metal_mark.value` and clears `metal`, so it takes part in nothing (not
    # the class's metal, not the verified-vs-verified metal check) and is only
    # shown, muted with «(!)», beside the real metal via `metal_alts`. Founding
    # case: KMM 152038 records a Christian VIII 4 Rigsbankskilling (Hede 8A,
    # billon .250) as «kobber».
    metal_mark: "YearMark | None" = None
    metal_alts: "list[YearAlt] | None" = None
    # Curation marks on catalogue numbers (schema CatalogMark), written on the
    # SEED of the source that printed the number; the merger turns them into
    # `catalog_alts` (marked numbers shown beside the class's numbers) and
    # `catalog_unverified` (a class number only a «(?)» mark supplies).
    # Founding case (curator 2026-10-20): Numista 476697 / 476698 print
    # «Galster 48» for the ½ Sølvgylden 1532, which is Galster 49.
    catalog_marks: "list[CatalogMark] | None" = None
    catalog_alts: "list[CatalogAlt] | None" = None
    catalog_unverified: "list[CatalogUnverified] | None" = None
    # Catalogue citations a source prints that the parser could not file in
    # a field, kept verbatim so no printed index is lost before it is decided
    # how to file it (curator 2026-11-17): «Fr-1509 and 1931» (no section for
    # the second number), «Dav-LS530, 3537», «KM-X,M1», «KM-51 (Erfurt)» (a
    # Krause volume the schema does not model). Not rendered, not matched;
    # written on the source's seed.
    catalog_unresolved: list[str] | None = None
    mintmaster: str | None = None
    mintmasters: list[MintmasterEntry] | None = Field(
        None,
        description=(
            "Source-attributed mintmasters, one entry per attribution — "
            "preparation for a future table column, not rendered (see "
            "MintmasterEntry). Until then a mintmaster the reader should see "
            "is written in `note`."
        ),
    )
    catalog: CatalogRefs = Field(default_factory=CatalogRefs)
    # `silver_billon`: the assayed specimens of one coin fall on both sides
    # of the 50 % Ag line (curator 2026-10-26, Metallanalyser av mynt).
    # `copper_lead`: one type struck in copper and in lead (the Christiansstad
    # siege klippinge, Hede C5 132-135: «Kobber; Hede 133A … Bly; Hede 133B»),
    # one record carrying both metals (curator 2026-11-07).
    # `copper_nickel`: Hede's «Kobbernikkel» (25 Øre 1913-1919), rendered as
    # a copper-tier coin (curator 2026-11-07).
    # `nickel`: pure nickel (IKMK «Nickel», Hamburg 25 Pfennig 1909), a base
    # metal like the copper tier (curator 2026-11-08).
    metal: Literal["silver", "gold", "billon", "silver_billon", "copper", "copper_nickel", "nickel", "lead", "copper_lead", "bronze", "brass", "pewter"] | None = None
    # D49 class identity. `class_id` is the registry's opaque immutable id of
    # the class (data/v2/class_registry/<entity>.yml); `label` is the mutable
    # human-readable name (the `unified-<top-authority member>` string) the
    # render reads where it used to parse `id`; `legacy_id` is the id a final
    # carried before the stage-3 migration; `origin` says whether a final is
    # a curated V1 foundation or a pipeline-promoted class (absorb's marker,
    # replacing the `unified-` prefix test).
    class_id: str | None = None
    label: str | None = None
    legacy_id: str | None = None
    origin: Literal["foundation", "promoted"] | None = None
    metal_verified: bool = Field(
        True,
        description=(
            "True when the metal designation comes from a sourced field "
            "(Numista composition, ucoin Composition, Hede / Lange / Sieg "
            "per-coin record). False when inferred from project tier "
            "convention (per CLAUDE.md §6: Krone-fod øre tier, sub-Skilling "
            "Scheide → billon, etc.) without source verification. Render "
            "layer surfaces a (?) marker next to the metal label when False."
        ),
    )
    fineness: float | list[FieldValue] | None = Field(
        None,
        description=(
            "Either a bare number (single source, source implicit in "
            "catalog refs) OR a list of FieldValue entries — one per "
            "source — when multiple sources document the value with "
            "explicit attribution required."
        ),
    )
    fineness_verified: bool = True
    weight_rough_g: float | list[FieldValue] | None = Field(
        None,
        description="Same form as fineness — scalar or list of FieldValue.",
    )
    weight_rough_label: I18nTextOptional | None = None
    weight_rough_verified: bool = True
    # A catalogue's TYPE weight (range or single figure) — see WeightRange;
    # expanded into lower/upper-bound readings at build time.
    weight_range_g: list[WeightRange] | None = None
    # Silver found only in traces, no figure — see FinenessTrace.
    fineness_trace: list[FinenessTrace] | None = None
    diameter_mm: float | list[FieldValue] | None = Field(
        None,
        description="Same form as fineness — scalar or list of FieldValue.",
    )
    diameter_mm_verified: bool = True

    hede_muentzfuss_yield: HedeMuentzfussYield | None = Field(
        None,
        description=(
            "Hede 1971 per-page «Marken fin udbragt til N speciedaler/"
            "rd.kr/...» quote — the explicit Müntzfuß ratio attested by "
            "Hede for this coin. Authoritative classification signal: "
            "the (value, unit) pair maps to a project Müntzfuß "
            "directly (9.25 speciedaler → 9¼-Speciedaler-Fuß, 11.333 "
            "rigsdaler_kurant → 11⅓-Kurantmøntfod, 18.5 rigsbankdaler "
            "→ 18½-Rigsbankdaler-Fuß, etc.). Populated by "
            "build_hede_denmark_seed.py from `marken_fin_udbragt_til` "
            "in the parsed Hede sidecar; absent when the Hede page "
            "didn't quote the ratio."
        ),
    )

    @field_validator("phase", mode="before")
    @classmethod
    def _coerce_phase_to_str(cls, v):
        """A bare YAML integer phase (`phase: 0`) parses as a Python int and
        fails the `str` type — the c3g-131 class (caught 2026-06-30). Coerce
        int → str so `0` becomes '0'; also coerce int values inside the
        per-location dict form `{loc_id: phase}`. `bool` (an int subclass) is
        deliberately left to fail — `phase: true` is not a valid phase."""
        if isinstance(v, int) and not isinstance(v, bool):
            return str(v)
        if isinstance(v, dict):
            return {k: (str(val) if isinstance(val, int) and not isinstance(val, bool) else val)
                    for k, val in v.items()}
        return v

    @field_validator("weight_rough_g", "diameter_mm", mode="before")
    @classmethod
    def _validate_positive_readings(cls, v):
        # A weight or a diameter of 0 is never a reading (FieldValue allows
        # 0 only for a fineness range bound).
        if isinstance(v, list):
            for entry in v:
                val = entry.get("value") if isinstance(entry, dict) else getattr(entry, "value", None)
                if val is not None and not val > 0:
                    raise ValueError(f"reading must be > 0, got {val}")
        return v

    @field_validator("fineness", mode="before")
    @classmethod
    def _validate_fineness_range(cls, v):
        # Bare-number form: must be in [0, 1]
        if isinstance(v, (int, float)):
            if not (0.0 <= v <= 1.0):
                raise ValueError(f"fineness must be in [0, 1], got {v}")
        elif isinstance(v, list):
            for entry in v:
                val = entry.get("value") if isinstance(entry, dict) else getattr(entry, "value", None)
                if val is not None and not (0.0 <= val <= 1.0):
                    raise ValueError(f"fineness FieldValue.value must be in [0, 1], got {val}")
        return v
    fraction: str | None = Field(None, description="E.g., '1/12' — lookup key in fuss.fractions")
    issuing_entity: str | list[str] | None = Field(
        None,
        description=(
            "FK to data/i18n/issuing_entities.yml — political entity that "
            "struck the coin. Scalar form is the 90% case. List form (V2, "
            "per V2_PIPELINE.md §3.10) for joint-jurisdiction coins (e.g. "
            "Altona+Kopenhagen mint → `[danish_realm, royal_holstein]`). "
            "Each list element must be a known entity tag; list non-empty, "
            "no duplicates. Per the home-file rule, the coin is stored in "
            "the entity file matching the alphabetically-first element."
        ),
    )
    entity_classified_via: Literal["mint", "nation", "issuer", "ruler", "manual"] | None = Field(
        None,
        description=(
            "Provenance of the `issuing_entity` value — HOW it was derived, "
            "not whether it is correct (entity is ALWAYS inferred; no source "
            "states the political tag). Records the reliability tier of the "
            "inference so curators can prioritise review of coarse routings: "
            "`mint` = classified from a specific mint city (precise); "
            "`nation`/`issuer` = classified from a realm / jurisdiction string "
            "(coarse — e.g. KMM `nation` fallback when no mint, or Numista "
            "issuer text); `ruler` = from authority name; `manual` = curator-"
            "assigned. None = unset (legacy / pre-classifier entries). "
            "Project-internal scaffolding — never rendered (CLAUDE.md §0z)."
        ),
    )
    fuss_refs: list[FussRef] = Field(default_factory=list,
        description="Multi-rank Fuß labels (for dual- or triple-denominated coins)")
    inscription_obv: str | None = None
    inscription_rev: str | None = None
    note: I18nText | None = None
    sources: list[Source] = Field(default_factory=list)
    verified: bool = True
    verification_note: I18nText | None = None
    # ---- V2 fields (per V2_PIPELINE.md §3) -------------------------------
    # composed_of / promoted_to encode the bidirectional seed↔curated link
    # set up in Phase 6. `composed_of` is the authoritative side (curator
    # writes it); `promoted_to` is derived by `relink_promoted_v2.py`.
    composed_of: list[str] | None = Field(
        None,
        description=(
            "V2 bidirectional link (curated side): list of seed ids that "
            "this curated coin rolled up. Build assembly drops seed entries "
            "whose `promoted_to` is set so they don't render duplicate."
        ),
    )
    promoted_to: str | None = Field(
        None,
        description=(
            "V2 bidirectional link (seed side): pointer back to the curated "
            "coin id that subsumes this seed entry. Derived by "
            "`relink_promoted_v2.py` from curated `composed_of` lists."
        ),
    )

    # `_entity_routing_hint` is audit metadata from
    # `scripts/lib/entity_routing.py`, written to the YAML when any rule
    # in `data/v2/entity_routing_rules.yml` matched this coin's
    # patterns. Persists across regen / absorb so curators debugging a
    # non-obvious placement can see the rule's verdict.
    #
    # Shape: {rule_id, matched_on, would_route_to, active,
    # agrees_with_active?, reasoning}. `active=true` → rule changed
    # entity; `active=false` + `agrees_with_active=false` → mint and
    # rule disagree (curator-review case). Not rendered on pages.
    #
    # Not modelled as a Pydantic field because of pydantic v2's
    # leading-underscore prohibition. Stripped from the dict by the
    # build assembly + the seed writer before Coin instantiation, same
    # mechanism as the V1→V2 migration breadcrumbs below.
    # ---- V2 migration bookkeeping (temporary; cleaned at Phase 9 flip) ----
    # The migration script adds three extra keys per V2 coin yaml:
    #   - `v1_home_location` — source `data/locations/<loc>.yml` stem
    #   - `_migration_note` — human-readable «how was this derived» note
    #   - `_migration_dup_origin_id` — id collision back-reference
    # These are NOT modelled on Coin; they're stripped from the dict by
    # the Phase 4 build assembly (`_assemble_v2_location` /
    # `_strip_v2_breadcrumbs`) before instantiating the Coin. Keeping them
    # outside the schema avoids polluting the model with throwaway fields
    # AND avoids pydantic v2's private-attribute trap on underscore names.
    # Cleaned at Phase 9 promotion.
    # ----------------------------------------------------------------------

    @field_validator("issuing_entity")
    @classmethod
    def _validate_issuing_entity_list(cls, v):
        if not isinstance(v, list):
            return v
        if not v:
            raise ValueError("issuing_entity list must be non-empty")
        if len(set(v)) != len(v):
            raise ValueError(f"issuing_entity list has duplicates: {v}")
        return v

    @model_validator(mode="after")
    def _check_year_ranges(self):
        """If `year_ranges` is set: validate well-formed [first, last] pairs
        and confirm that `year_first` / `year_last` envelope the union."""
        if self.year_ranges is None:
            return self
        if not self.year_ranges:
            raise ValueError(f"coin {self.id}: year_ranges must be non-empty if set")
        for r in self.year_ranges:
            if len(r) != 2 or not all(isinstance(x, int) for x in r):
                raise ValueError(f"coin {self.id}: each year_ranges item must be [first:int, last:int]")
            if r[1] < r[0]:
                raise ValueError(f"coin {self.id}: year_ranges item {r}: last < first")
        rmin = min(r[0] for r in self.year_ranges)
        rmax = max(r[1] for r in self.year_ranges)
        if self.year_first != rmin:
            raise ValueError(
                f"coin {self.id}: year_first ({self.year_first}) must equal "
                f"min(year_ranges) ({rmin})"
            )
        if self.year_last is None or self.year_last != rmax:
            raise ValueError(
                f"coin {self.id}: year_last ({self.year_last}) must equal "
                f"max(year_ranges) ({rmax})"
            )
        return self

    @model_validator(mode="after")
    def _check_year_required(self):
        """`year_label` + `year_first` are mandatory for CLASSIFIED coins (every
        coin that renders), but optional for `fuss == seed_unsorted` — an
        unclassified KMM museum specimen may legitimately carry no year and no
        catalogue number (undated, never rendered). This keeps the contract
        strict where it matters and stops naked museum records from failing
        schema validation (audit_v2 I4)."""
        if self.fuss != "seed_unsorted":
            missing = [f for f in ("year_label", "year_first")
                       if getattr(self, f) is None]
            if missing:
                raise ValueError(
                    f"coin {self.id}: {', '.join(missing)} required for a "
                    f"classified coin (fuss={self.fuss!r})"
                )
        return self


class HiddenLayer(_StrictBase):
    """One (scope, kind) pair to suppress on a single TimelineBar.
    Used in `TimelineBar.hide_layers` for granular per-page visibility
    filtering — see the docstring there for context and use cases."""
    scope: Literal["anywhere", "holstein"]
    kind: Literal["mint", "status", "circulation", "sole"]


class TimelineBar(_StrictBase):
    id: str
    label: I18nText
    small: I18nTextOptional | None = None
    year_from: int
    year_to: int
    bar_label: I18nTextOptional | None = None
    bar_title: I18nTextOptional | None = None
    nominal_modern: I18nTextOptional | None = None
    """Modern normalised form of the largest accounting unit (the
    «nominal» part of the label). Period orthography may be used in
    `label` (e.g. «Golt Krone», «Rosen Nowel») while the
    normalised modern form (e.g. «Guldkrone», «Rosenobel») stays
    machine-searchable here. Purely data — the renderer does not
    consume this field today; future audit / search tooling can.
    Add this for ANY bar whose `label` uses period orthography in
    the nominal suffix; optional for bars whose `label` already
    uses the canonical modern form."""
    color_class: str = "si"   # CSS modifier: si, sh, rb, kr, krm, vt, rm, g
    order: float | None = None
    """Optional sort key for the timeline-bar order. When set, bars are
    sorted by `order` ascending (stable sort — bars with equal `order`
    keep their YAML insertion order); when unset, the bar falls back to
    its YAML position. Use to inject a new bar into a specific position
    without physically moving YAML blocks: assign an `order` between two
    existing bars' position-indexes (or fractional, e.g. 1.5 to land
    between positions 1 and 2)."""
    indented: bool = False    # render label with left padding (sub-entry)
    dashed: bool = False      # render bar with dashed border (derived standard)
    compact: bool = False     # render track half-height (non-Fuß, e.g. Theilung)
    overlay: bool = False     # render INTO the previous bar's track (not a new row);
                              # the bar lays over its parent as a thinner stripe and
                              # its label folds in as a sub-line under the parent's label.
    events: FussEvents | None = None    # 5 canonical events × 2 scopes (anywhere / holstein);
                                        # used for stopes that appear on the timeline but
                                        # are NOT defined in shared/fuesse.yml as a Fuß
                                        # (e.g. Reichsgoldmünzfuß is a contextual entry only)
    truncate_anywhere_after: int | None = None
    """Cap the `anywhere` scope's `last` year for this bar at this value;
    drop the layer entirely when its `first` year is already past the cutoff.
    Use case: on the Holstein page, Danish-Helstaten stopes (kronemont,
    9¼-Fuß, 18½-Fuß etc.) continued in Copenhagen after the Prussian
    annexation 24 Aug. 1866, but that continuation is no longer relevant
    to a Holstein-page timeline; setting `truncate_anywhere_after: 1866`
    on those bars sharply cuts every anywhere-scope layer at 1866 (status,
    circulation, mint, sole) without touching the holstein-scope layers
    (which already terminate at 1866 in their `events`)."""
    truncate_anywhere_after_by_kind: dict[str, int] | None = None
    """Per-kind override of `truncate_anywhere_after`. When set, the dict
    maps layer kind (`mint` / `status` / `circulation` / `sole`) to its
    own cutoff year for the anywhere scope; any kind not in the dict
    falls back to `truncate_anywhere_after`. Use case: the 9-Thaler-Fuß
    bar on the Holstein page wants to cut mint+status at 1667 (Saxon-
    Pivot, Reich-wide mass-minting end) but extend circulation to ~1700
    (Hauptumlaufmünze functional end per Wikipedia DE «Speciestaler»);
    a single `truncate_anywhere_after` cannot express that asymmetry."""
    fade_anywhere_after_by_kind: dict[str, int] | None = None
    """Like `truncate_anywhere_after_by_kind`, but the cap renders as a FADE-out
    (`last_approx = True`) instead of the sharp cutoff `truncate` applies. Per-kind
    anywhere-scope map {kind: year}: cap that kind's `last` at the year with an
    uncertainty fade (drop the layer if its `first` is already past it). Use case:
    a standard whose OFFICIAL foot ended on a firm date (sharp `truncate` on
    `status`) but whose coins drifted OUT of circulation over an approximate later
    year — the Danish gold-ducat lines on the Denmark page: status hard-clipped at
    1813 (Rigsbankdaler adoption), circulation faded at ~1833 (domestic disappearance
    per danskmoent.dk). Holstein-scope layers untouched."""
    truncate_anywhere_before: int | None = None
    """Mirror of `truncate_anywhere_after` for the LEFT edge: raise the
    `anywhere` scope's `first` year for this bar up to this value; drop the
    layer entirely when its `last` year is already before the cutoff. Use
    case: a context bar for a standard that circulated long BEFORE this
    page's axis (e.g. the Reichsdukat, circulation 1513—1876, shown on the
    German-Empire 1871—1914 timeline) — set `truncate_anywhere_before: 1871`
    so the circulation tooltip reads «1871—1876» instead of the pre-axis
    «1513—1876». Holstein-scope layers are untouched."""
    anywhere_label: I18nText | None = None
    """Per-bar override of the `anywhere`-scope tooltip label. Normally the
    label comes from the Fuß's `events.anywhere_label` (a GLOBAL value shared
    across every page). Set this to re-word the circulation-scope label for
    THIS bar only — e.g. a pan-imperial standard whose global label names
    «Heiliges Römisches Reich + Königreich Dänemark und Norwegen» reads as
    out-of-place on the German-Empire page, so the German-Empire bar overrides
    it to a Germany-only phrasing. The underlying events are untouched."""
    hide_anywhere: bool = False
    """When `true`, suppress all anywhere-scope layers (mint, status,
    circulation, sole) for this bar — render only the holstein-scope
    layers. The underlying events in `data/shared/fuesse.yml` are
    preserved; this is a per-page visibility flag. Use case: on the
    Holstein page the 9-Thaler-Fuß bar's anywhere-extent (1566—1875,
    Hamburg/Lübeck Bank-Mark continuation) is Reich-/Hanseatic-broad
    context that distracts from the Holstein-narrative the bar is meant
    to convey; hiding the anywhere layers keeps only the Holstein-
    territorial story (1566—1625 mint, 1566—~1700 circulation)."""
    hide_layers: list["HiddenLayer"] = Field(default_factory=list)
    """Per-bar visibility filter — suppress specific (scope, kind) layers
    while keeping the rest of the bar visible. Finer-grained than
    `hide_anywhere` (which kills every anywhere-scope layer at once).
    Use case: on the Holstein page the Krone bars (kronemont,
    kronemont_chr_iv, kronemont_fine) carry an anywhere-circulation
    layer (Helstaten-wide circulation until Statsbankerot 1813) that is
    Danish-Norwegian-broad and not relevant to the Holstein narrative;
    setting `hide_layers: [{scope: anywhere, kind: circulation}]` on
    those bars suppresses just that one layer while leaving the
    anywhere-mint and anywhere-status layers intact."""
    show_layers: list["HiddenLayer"] = Field(default_factory=list)
    """Per-bar EXEMPTION from the page-wide `Timeline.hide_kinds`: the listed
    (scope, kind) layers are rendered on this bar even though the page hides
    that kind everywhere else. Use case: the Denmark page hides every
    `circulation` layer (`hide_kinds: [circulation]`), but the Guldgyldenfod
    bar shows its circulation layer (~1400—~1650, the tariff-act series of
    `docs/research/rhinsk_gylden_fod.md` §17) because for that standard the
    circulation and the minting timelines diverge by a century. An explicit
    `hide_layers` entry for the same pair still wins."""
    layer_alpha_multiplier: float | None = None
    """Override `--layer-alpha-multiplier` for EVERY layer of THIS bar
    (default: inherit the page value — 2 on a `denmark_only` page, 1
    elsewhere). Use case: a bar that renders three kinds on a page whose other
    bars render two — `4/3` on a denmark_only page makes its three stacked
    layers sum to the same ~0.67 saturation the two-layer bars reach, instead
    of the full 1.0. `mint_alpha_multiplier` still overrides the mint layer."""
    mint_alpha_multiplier: float | None = None
    """Override `--layer-alpha-multiplier` for THIS bar's `mint` layer
    only (default: inherit the page value — 2 on a `denmark_only` page,
    1 elsewhere). Emphasises the «карбування» (mint) stripe, e.g. when
    the status / circulation layers are hidden via `hide_layers` and the
    lone mint stripe would otherwise render at the faint stacking alpha.
    `6` = 3× the denmark-only baseline (2 × 0.1667 ≈ 0.33 → ≈ 1.0)."""


class Timeline(_StrictBase):
    title: I18nText
    year_from: int
    year_to: int
    axis_step: int = 50
    bars: list[TimelineBar] = Field(default_factory=list)
    scope_mode: Literal["dual", "denmark_only", "anywhere_only"] = "dual"
    """`dual` (default): emit both `anywhere` and `holstein` scope layers per
    bar — this is the Holstein-page model where the Reich/Helstaten span
    is the broader context and the Holstein-territorial span is the focused
    sub-track. `denmark_only` / `anywhere_only`: emit only `anywhere` scope
    layers; suppress every holstein-scope layer entirely. The two are
    behaviourally identical — `denmark_only` is the Denmark-page name (anywhere
    = the Royal Danish view), `anywhere_only` the generic name for any
    single-jurisdiction page whose «anywhere» scope IS the whole subject (e.g.
    the German Empire page, where there is no Holstein sub-track)."""

    clamp_markers_to_mint: bool = False
    """When `true`, the per-year coin markers of every bar are clamped to the
    fuss's effective mint span (`first_mint`..`last_mint` for the page's sync
    scope, after `derive_mint_overrides`). Stops a reign-window placeholder
    coin («1513-1523», «1588-1648») from painting markers outside the mint
    stripe. Denmark enables it (axis opened at 1490 on 2026-10-13 exposed a
    lone 1513 marker before the 8½-Gylden-Fod stripe); the SH page keeps the
    default so its rendering is unchanged — enabling it there would trim the
    placeholder-driven runs 1559-1565 (9-Thaler), 1588-1617 (9¼-Thaler) and
    1820-1839 (11⅓-Thaler)."""
    bar_sort: Literal["order", "first_mint"] = "order"
    """`order` (default): bars in `order` / YAML order (`_sort_bars_by_order`).
    `first_mint`: the build re-sorts the bars by the first year of each bar's
    rendered «Prägung» layer, ascending, regardless of metal (a bar with no
    mint layer falls back to its earliest layer, then to `year_from`; ties
    keep the `order` sequence). The Müntzfuß blocks on the page follow the
    same sequence (categorize orders them by bar position). Denmark uses it
    (curator direction 2026-10-15)."""
    hide_kinds: list[Literal["mint", "status", "circulation", "sole"]] = Field(default_factory=list)
    """Page-wide visibility switch: suppress every layer of these kinds on all
    bars (both scopes), e.g. `[circulation]` hides the «в обігу» stripes. The
    events and per-bar `hide_layers` stay untouched; remove the key to show
    the layers again."""

    @model_validator(mode="after")
    def _apply_hide_kinds(self):
        for bar in self.bars:
            have = {(h.scope, h.kind) for h in bar.hide_layers}
            shown = {(h.scope, h.kind) for h in bar.show_layers}
            for kind in self.hide_kinds:
                for scope in ("anywhere", "holstein"):
                    if (scope, kind) not in have and (scope, kind) not in shown:
                        bar.hide_layers.append(HiddenLayer(scope=scope, kind=kind))
        return self

    @model_validator(mode="after")
    def _sort_bars_by_order(self):
        """Sort `bars` by their optional `order` field, stable.
        Bars with no explicit `order` fall back to their YAML position;
        bars with the same effective order preserve insertion order."""
        indexed = list(enumerate(self.bars))
        indexed.sort(key=lambda ib: (ib[1].order if ib[1].order is not None else ib[0], ib[0]))
        self.bars = [b for _, b in indexed]
        return self


class Location(_StrictBase):
    model_config = {"extra": "allow"}  # permit sidecar fields like _references_data

    id: str
    name: I18nText
    summary: I18nText
    fuss_order: list[str]
    # Default Krause-Mishler register for this location. Determines
    # which KM references render BARE («KM#») vs PREFIXED («KM-DK#»,
    # «KM-SH#»). When a coin's `catalog.km` is a scalar string OR a
    # single-entry KMRef whose `register` equals this value (or is
    # None), it renders bare. Cross-register or multi-KM entries
    # always render with explicit prefix + tooltip. Typical values:
    # 'DK' for denmark.yml, 'SH' for schleswig_holstein.yml. Leave
    # unset for locations where the distinction doesn't apply yet.
    km_register: str | None = None
    timeline: Timeline | None = None
    fuss_periods: dict[str, FussPeriod] = Field(default_factory=dict)  # fuss_id → per-location framing
    phases: dict[str, list[Phase]] = Field(default_factory=dict)  # fuss_id → [Phase]
    coins: list[Coin] = Field(default_factory=list)
    methodology_heading: I18nTextOptional | None = None
    methodology: I18nText | None = None

    @field_validator("coins")
    @classmethod
    def check_unique_ids(cls, v):
        ids = [c.id for c in v]
        duplicates = {x for x in ids if ids.count(x) > 1}
        if duplicates:
            raise ValueError(f"duplicate coin IDs: {duplicates}")
        return v

    def validate_cross_refs(self, fuesse: dict[str, Fuss]) -> list[str]:
        """Returns list of error messages (empty = OK). Called after schema validation."""
        errors = []
        
        # Check every coin's fuss exists
        for coin in self.coins:
            if coin.fuss not in fuesse:
                errors.append(f"coin {coin.id}: fuss '{coin.fuss}' not in shared/fuesse.yml")
                continue
            
            # Check fraction exists if given. Skip the check on the
            # `seed_unsorted` catch-all bucket — it carries coins
            # awaiting Müntzfuß classification, and a stub merged
            # with a source that DOES know its fraction (Bruun: «2 Dukat»
            # → fraction='2') is legitimate carry-over. The fraction
            # will get validated against the real fuss at Phase-4
            # auto-classifier or curator promotion time.
            if coin.fraction and coin.fuss != "seed_unsorted":
                if coin.fraction not in fuesse[coin.fuss].fractions:
                    errors.append(
                        f"coin {coin.id}: fraction '{coin.fraction}' not in "
                        f"fuss '{coin.fuss}'.fractions (available: "
                        f"{list(fuesse[coin.fuss].fractions)})"
                    )
            
            # Check phase exists
            if coin.fuss not in self.phases:
                errors.append(f"coin {coin.id}: no phases defined for fuss '{coin.fuss}'")
                continue
            
            phase_map = {p.id: p for p in self.phases[coin.fuss]}
            if coin.phase not in phase_map:
                errors.append(
                    f"coin {coin.id}: phase '{coin.phase}' not defined for fuss "
                    f"'{coin.fuss}' (available: {list(phase_map)})"
                )
                continue

            # Phase-ID coupling for `soll_fein_by_phase` is NOT checked here.
            # `Fuss.fractions` is a SHARED structure and one phase id can be
            # declared by one page and not another (Denmark declares 'I-1602'
            # for reichsdukatenfuss; schleswig_holstein and lubeck, which render
            # the same fuss, do not). A per-Location check therefore reports a
            # false error on every page that simply doesn't use the key, while
            # compute.py falls back to the scalar soll_fein_g there — the
            # correct behaviour. The real question — «is this key declared by
            # ANY page that renders the fuss?» — needs a cross-location view a
            # single Location cannot have, so it lives in
            # scripts/audit_v2.py::check_i10_soll_phase_keys.

            # Chronology is NOT validated against the phase year-window. A coin
            # lives in its stored phase regardless of that phase's declared year
            # range — membership is never gated by year (curator direction
            # 2026-07-09: «потрапляння монети в стопу не повинно фільтруватись
            # роком»). A gross year/phase mismatch is surfaced as an advisory
            # warning at assembly time (build._assemble_v2_location → year_warn),
            # not a validation error. phase.year_from / year_to survive only as
            # the data bounds the display-side outer-span expansion reads (Change 2).

        return errors
