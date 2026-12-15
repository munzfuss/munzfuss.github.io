# Architecture

## Pipeline

```
  ┌──────────────┐      ┌──────────────┐      ┌────────────────┐      ┌──────────┐
  │   A: source  │ ───▶ │  B: computed │ ───▶ │ C: categorized │ ───▶ │   HTML   │
  │    (YAML)    │      │  (in-memory) │      │   (in-memory)  │      │  (site/) │
  └──────────────┘      └──────────────┘      └────────────────┘      └──────────┘
       edited              compute.py           categorize.py        location.html.j2
      by hand                                                            (Jinja2)
```

### Layer A — Source data

Hand-edited YAML. The only layer humans modify.

- `data/shared/fuesse.yml` — global Münzfuß definitions (currently 12 fuesse, including the placeholder `seed_unsorted`)
- `data/shared/mints.yml` — mint metadata (nomisma.org references where available)
- `data/locations/<location>.yml` — per-location phases + coins
- `data/locations/<location>-references.yml` — bibliography sidecar (refs cited inline as `<sup>[N]</sup>`)
- `data/i18n/ui.yml` — UI strings (column headers, badges, buttons)
- `data/i18n/issuing_entities.yml` — political-entity metadata (royal_holstein, gottorp_duchy, danish_realm, hanseatic_hamburg, hanseatic_lubeck, …)
- `config/theme.yml` — colors, typography

### Layer B — Computed

For each coin, derive fields from raw input using `fuesse.yml` lookups:

| Field | Formula |
|---|---|
| `weight_fein` | `weight_rough × fineness` |
| `soll_fein` | lookup in `fuesse[coin.fuss].fractions[coin.fraction]` |
| `delta_g` | `weight_fein − soll_fein` |
| `delta_pct` | `delta_g / soll_fein × 100` |
| `within_remedium` | `abs(delta_pct) ≤ 1.0` (boolean) |
| `implied_fuss` | for silver kurant: `233.856 / weight_fein`; for gold: `233.856 / weight_rough` |
| `catalog_groups` | grouped catalog refs (KM#, Hede#, Sieg#, Schou#, etc.) parsed from `coin.catalog` for rendering |

Scheidemünzen have `weight_fein` and `soll_fein` but `within_remedium` is computed differently (typically negative — that's the design). `implied_fuss` is conceptually invalid for Scheide and rendered as `—`.

When a measurement field is given as a list of `{value, source}` entries (instead of a scalar), the computer normalises it with `normalise_field` and renders alt-source tooltips per reading.

Coins assigned to `fuss: seed_unsorted` (the bulk-import placeholder) skip soll/delta computation — `seed_unsorted` has empty `fractions`, so no lookup runs and the delta column is blank.

Optional debug dump: `output/debug/<location>.computed.json`.

### Layer C — Categorized

Group computed coins:

```
location
  └─ fuss_order[]                  # rendered in this order
      └─ fuss
          └─ phases[]
              └─ phase (id, title, year_from..year_to, description, optional context)
                  ├─ kurant_coins[]   (sorted by year_first)
                  ├─ scheide_coins[]
                  └─ tarif_coins[]    (rare, only Kronemønt-like)
```

Each level carries resolved i18n text (the target language is selected before rendering).

### Layer HTML — Rendered

Jinja2 templates consume the categorized tree. One render per (location, language).

- `templates/landing.html.j2` — root index, lists locations as cards
- `templates/location.html.j2` — single location page (phases, coin tables, references, methodology)
- `templates/partials/` — reserved for future reusable blocks; currently empty (location.html.j2 inlines everything)

The landing index hides any location that has at least one coin under `fuss: seed_unsorted` — that location's per-language pages still build and are reachable by direct URL, the card just doesn't render. As soon as the location's last seed entry is reclassified into a real Müntzfuß, the next build re-includes the card automatically.

## Schema (Pydantic 2 models, `scripts/lib/schema.py`)

The actual schema is the source of truth — this is a summary. Key types:

```python
class I18nText(BaseModel):
    de: str
    en: str | None = None
    uk: str | None = None
    # Fallback order: target → en → de. `de` is mandatory; EN/UK fall back.

class Fraction(BaseModel):
    name: str | None = None    # "1/1", "2/3", "1/12"
    soll_rau_g: float | None   # gold: required; silver: optional
    soll_fein_g: float

class Fuss(BaseModel):
    name: I18nText
    historical_name: str | None = None
    metal: Literal["silver", "gold"]
    grid_unit_g: float          # 233.856 for Cöllnische Marck
    grid_stops: float           # 9.25, 67, etc.
    fineness_standard: float    # 0.875, 0.98611...
    fineness_display: str | None = None
    description: I18nText | None = None
    grundwerte: Grundwerte | None = None  # rendered "base values" block
    fractions: dict[str, Fraction]
    events: FussEvents | None = None       # first_adoption, first_mint, last_mint, std_end, demonetisation
    # `id` is set on load from the dict key.

class Phase(BaseModel):
    id: str                     # "A", "B", …
    year_from: int
    year_to: int
    from_label: str             # "ca. 1625" — free-form display
    to_label: str               # "15. Juli 1726"
    title: I18nText
    description: I18nText | None = None
    context: I18nText | None = None  # longer `<details>` block
    mt_caption: I18nText | None = None  # caption for the per-phase table

class CatalogRefs(BaseModel):
    km: str | None = None
    lange: str | None = None
    hede: str | None = None
    sieg: str | None = None
    schou: str | None = None
    fr: str | None = None
    dav: str | None = None
    bruun_lot: str | None = None
    numista: str | None = None    # N#XXXXXX
    others: list[str] = []        # «KM-DK# 56», «Aagaard-1.1», «Lange# 80 A», …

class CoinSource(BaseModel):
    type: Literal["numista", "ucoin", "auction", "museum", "literature", "web"]
    url: str | None = None
    ref: str | None = None
    note: str | None = None

class Coin(BaseModel):
    id: str                       # "km-146-chr-albrecht-1689" / "km-x031-chr-iv-1618-eighth"
    fuss: str                    # FK to fuesse
    phase: str                    # FK to phases (within this location's fuesse)
    kind: Literal["kurant", "scheide", "tarif", "tarif_subunit", "gedenk"]
    nominal: str                  # exactly as on the coin
    year_label: str               # "1689", "1787–1808", "1771 (frozen)"
    year_first: int
    year_last: int | None = None
    year_ranges: list[tuple[int, int]] | None = None  # explicit non-contiguous spans
    ruler: str | None = None      # standard spelling
    mint: str | None = None
    mint_verified: bool = True
    mintmaster: str | None = None
    catalog: CatalogRefs
    metal: Literal["silver", "gold", "billon", "copper"]
    fineness: float | list[FieldValue] | None = None  # scalar OR per-source list
    fineness_verified: bool = True
    weight_rough_g: float | list[FieldValue] | None = None
    weight_rough_label: I18nText | None = None        # for ranges like "2,54–2,60 g"
    weight_range_g: list[WeightRange] | None = None   # catalogue TYPE weight (range / single); build expands to lower/upper-bound readings
    weight_rough_verified: bool = True
    diameter_mm: float | list[FieldValue] | None = None
    diameter_mm_verified: bool = True
    fraction: str | None = None   # "1/12", "1/1" — for soll lookup
    issuing_entity: str | None = None  # FK to issuing_entities.yml
    fuss_refs: list[str] | None = None  # cross-reference Münzfüße that also covered this coin
    inscription_obv: str | None = None
    inscription_rev: str | None = None
    note: I18nText | None = None
    sources: list[CoinSource]
    verified: bool = True
    verification_note: I18nText | None = None

class Location(BaseModel):
    id: str
    name: I18nText
    summary: I18nText
    fuss_order: list[str]                       # render order of fuesse
    timeline: Timeline | None = None            # per-location timeline schematic
    fuss_periods: dict[str, FussPeriod]         # per-fuss framing within this location
    phases: dict[str, list[Phase]]              # per-fuss list of phases (in order)
    coins: list[Coin]
    methodology_heading: I18nText | None = None
    methodology: I18nText | None = None
```

For the FieldValue / Timeline / Grundwerte / FussEvents / FussPeriod sub-types and the cross-reference validators, read `scripts/lib/schema.py` directly — it is short and self-documenting.

## Build script (`scripts/build.py`)

Top-level entry point. Pseudocode of what `main()` does (real names, not aliased):

```python
def main():
    args = parse_args()
    site = load_site(args.site)                 # config/sites/<id>.yml, default munzfuss
    apply_site(site)                            # rebinds SITE_DIR + SITE_ORIGIN
    site_scope = set(site.resolve_locations(available_location_ids()))

    fuesse = load_fuesse()
    ui = load_ui()
    issuing_entities = load_issuing_entities()
    theme = load_theme()
    locations = load_v2_locations(filter_id=args.location,   # data/v2/locations/*.yml
                                  scope=site_scope)

    if not cross_ref_check(locations, fuesse):  # phase ↔ fuss validation
        sys.exit(1)
    if args.validate_only:
        return

    languages = [args.lang] if args.lang else site.languages

    for loc in locations:                       # or a ProcessPoolExecutor fan-out
        build_location(loc, fuesse, theme, ui, languages, env,
                       debug=args.debug, repo_url=args.repo_url,
                       issuing_entities=issuing_entities, base_url=base_url,
                       mount=site.mount, root_lang=site.root_lang,
                       has_landing=site.landing)

    if locations and not args.location and site.landing:
        build_landing(locations, ui, theme, languages, env,
                      repo_url=args.repo_url, base_url=base_url,
                      root_lang=site.root_lang)
        # build_landing internally filters out locations that still
        # carry coins under fuss=seed_unsorted (placeholder bucket).
        # It is skipped on ANY --location build: the landing lists every
        # location, so rebuilding it from a subset would drop the rest.

    generate_assets(theme)
    copy_static_root(site.static_path)
    if locations and not args.location and languages == site.languages:
        generate_seo_files(languages, base_url, root_lang=site.root_lang)
        # A partial --location / --lang run would emit a truncated sitemap.
```

Per-location rendering inside `build_location` calls `compute_location()` (A → B), then `categorize()` (B → C), then renders `location.html.j2` once per language.

### Site profiles (`config/sites/<id>.yml`)

One repository, one set of data and templates, several published sites. A
profile says which locations a site contains, where it mounts them, under which
origin, in which languages, and into which output tree. **munzfuss is itself a
profile** — not a default with exceptions bolted on — so `--site` never has a
privileged value; it merely defaults to `munzfuss`.

```bash
python scripts/build.py                        # --site munzfuss → site/
python scripts/build.py --site danskmoent      # → site-danskmoent/
```

| field | meaning |
|---|---|
| `origin` | absolute origin for canonical / hreflang / sitemap |
| `out_dir` | output tree, relative to the repo root (gitignored via `site-*/`) |
| `locations` **xor** `all_except` | the site's scope; `all_except: []` means «every location» |
| `languages` | languages to render — required, never inherited |
| `root_lang` | the default language, also written to `<out>/index.html` |
| `landing` | whether the landing grid is rendered at all |
| `mount` | `tree` → `/<loc>/<lang>/` · `root` → `/<lang>/`, the page IS the site root |
| `static_dir` | directory copied verbatim to the site root (verification token, CNAME) |

Loader + validation: `scripts/lib/sites.py`. Three things it refuses rather than
building something plausible: a location id the tree does not have, a profile
resolving to zero locations, and a `--location` outside the selected site's
scope — each of which would otherwise publish a silently wrong or empty site
and exit 0.

**Why a profile and not a second repository.** `schleswig_holstein` carries dual
Danish-German jurisdiction, and the Danish entities (`royal_slesvig`,
`royal_holstein`, `gottorp_duchy`) render on both sides, so splitting the data
would duplicate either a location yaml or half of `data/v2/final/`.

**URLs are computed, never spelled in a template.** `page_urls()` / `lang_url()`
in `scripts/lib/sites.py` are the single source for canonical, `x-default` and
the hreflang cluster; both templates render precomputed values. When the shapes
lived inline in the templates, `en` ended up hard-coded in six places and a
root-mounted page advertised `/denmark/en/` on a site that has no `/denmark/`.
`x-default` needs no rule of its own — it is the root language's URL.

**Per-site output globals.** `apply_site()` rebinds `SITE_DIR` and `SITE_ORIGIN`
once; every output writer reads them rather than taking a path parameter. `_render_location_worker` calls it again
from the site id it is handed, because `ProcessPoolExecutor` on macOS spawns a
fresh interpreter that re-imports the module and inherits nothing — a worker
that skipped it would write correct pages under the wrong root, silently.

## Data pipeline — 4 phases (HARVEST → SYNTHESIS → SEED → CURATED)

> **Canonical mental model for ALL external-source data flowing into the project.**
> Every byte of coin data that lands on a rendered location page has passed through these 4 phases in order. Skipping a phase or hand-writing data into a later phase without provenance from the earlier phase is forbidden — that bypass is what the «no synthesis without cache» rule (CLAUDE.md §0) is guarding against.
>
> Every transition between phases is **script-driven**. Manual data entry is reserved for project-internal annotation (fuss assignment, hintergrund prose) at Phase 4 ONLY. The pipeline is a **narrowing funnel**: widest at Phase 1, progressively filtered to project scope at each subsequent phase.

```
  Phase 1 HARVEST         Phase 2 SYNTHESIS         Phase 3 SEED           Phase 4 CURATED
  ════════════════        ═════════════════         ═════════════          ═════════════════
  fetch raw bytes    ──▶  parse + structure    ──▶  filter + reshape  ──▶  promote into Fuß
  from web/PDF/API        per-source schema         to Coin schema         + merge/enrich
                                                    + project scope        existing entries

  WIDEST data ────────────────────────────────────────────────────────▶ NARROWEST data
  (everything the     (typed, structured,           (scope-filtered,       (curated, fuss-
   source exposes)     all entries, all years)       Coin-schema YAML       assigned, sourced,
                                                     visible on web as      *_verified per
                                                     seed_unsorted)         CLAUDE.md §5)

  Output:                Output:                    Output:                Output:
  scripts/cache/         scripts/cache/             data/seed/             data/locations/
   <src>/<basename>.htm   <src>/<basename>.json      <src>/<loc>.yml        <loc>.yml
   <src>/<basename>.pdf   <src>/_parsed_index.json   data/seed/             data/locations/
   <src>/_manifest.json   data/seed/<src>/           <src>/<loc>_<scope>.yml <loc>-references.yml
                          (file per src+scope)

  Driver script:         Driver script:             Driver script:         Driver action:
  scripts/fetch_*.py     scripts/parse_*.py         scripts/maintenance/   manual edit + commit
                                                    build_<src>_<loc>_     (or batch-promotion
                                                    seed.py                 script)
```

### Phase 1 — HARVEST (raw fetch)

**Goal:** capture the **widest possible** raw data from the resource into a local cache that lives in the `munzfuss-harvest` submodule (mounted at `scripts/cache/`). Once a byte is in the cache, the project can iterate on parse/seed/curated logic indefinitely without re-hitting the network.

**Driver:** `scripts/fetch_<source>.py` (per resource). Idempotent — skips already-cached files. Writes a `_manifest.json` listing all discovered URLs/paths for reproducibility.

**Output:** raw artifacts in `scripts/cache/<source>/`:
- HTML pages: `<basename>.htm` / `.html` (one file per per-coin page, one file per overview page)
- PDFs: `<basename>.pdf` (e.g. Bruun auction catalogues)
- JSON from APIs: `<basename>.json` (e.g. IKMK Berlin object endpoints)
- For SPA / JS-rendered sources where Chrome MCP is required to render filtered views: `_walks/<filter>_pN.txt` raw page-text dumps preserve the SPA result for downstream parsing
- A `_manifest.json` listing every URL fetched + timestamp for re-run reproducibility

**Critical rule — preserve everything.** The cache stores «what the source actually said», not «what we think is in-scope». Year filters, denomination filters, ruler filters apply at LATER phases. Caching widely now means scope changes (e.g. extending mission anchor from 1559 to 1514) can re-filter without re-harvesting.

Detailed per-source playbook (URL patterns, tool fallback chains, known pitfalls per source): **`docs/HARVEST_GUIDE.md`**.

### Phase 2 — SYNTHESIS (parse + structure)

**Goal:** convert the raw cache into typed, structured records the project's tooling can query. **One file per resource entry, mirroring the cache layout** — every `<basename>.htm` gets a sibling `<basename>.json` sidecar. The output preserves ALL entries from the source — no year/mint/scope filters applied yet. Often the synthesis contains entries broader than the project's stated scope (e.g. post-1914 DK coins in Hede parsed JSON), on purpose.

**Driver:** `scripts/parse_<source>.py` (per resource). Reads `scripts/cache/<source>/*.htm` → emits `scripts/cache/<source>/<basename>.json` + aggregate `_parsed_index.json` mapping `<basename>` → canonical entry metadata.

**Output:**
- Per-entry typed sidecars in `scripts/cache/<source>/<basename>.json`: ruler, mint, year, nominal, specs (Bruttovægt / Finhed / Finvægt), catalog refs (Hede, Schou, Sieg, KM, MB, Fr, …), per-specimen details, literature citations
- Aggregate index `_parsed_index.json` resolving cross-references (e.g. a Hede page covering «Hede 61/62AB/63/64» expands into 4 per-Hede-number index entries even though the source has only one .htm file)

**Example:** `scripts/parse_hede.py` parses 689 Hede HTML pages into 671 typed JSON sidecars + 927 `_parsed_index.json` entries (the index expands multi-Hede pages into per-number records). Coverage: 97% years, 100% ruler + catalog refs, 74% specs.

**Critical rule — synthesis is broader than project scope.** A synthesis output that contains 1500-2025 entries when project scope is 1514-1914 is correct, not bloated. Filters apply at Phase 3.

### Phase 3 — SEED (filter + reshape to Coin schema)

**Goal:** filter the typed synthesis to a particular location's project scope and reshape each accepted entry into the project's `Coin` schema (Pydantic models at `scripts/lib/schema.py`). This is where year-range cutoffs, mint-set filters, canonical-resolution dedup, and multi-nominal split rules apply. The output IS the canonical intermediate the build trusts; the build script just appends it to the location's coins[] without further filtering.

**Driver:** `scripts/maintenance/build_<source>_<location>_seed.py` (per source × location). Reads `scripts/cache/<source>/*.json` → writes `data/seed/<source>/<location>.yml` (or `<location>_<scope>.yml` for scope-narrowed sub-windows).

**Output:** `data/seed/<source>/<location>.yml` — one YAML file per (source, location) tuple. Format:

```yaml
status: seed
source: <human-readable source name>
generated_at: <ISO-8601 timestamp>
scope_year_from: <YYYY>      # project filter applied here
scope_year_to: <YYYY>
scope_note: §<TODO-id> — <one-line description of the scope decisions>
coins:
  - id: <loc>-<src>-<canonical-cache-key>
    fuss: seed_unsorted         # phase-3 placeholder, awaits phase 4
    phase: <source>             # rendered as «Bulk-Seed · <Source>» sub-section
    ... # full Coin-schema record
```

The `fuss: seed_unsorted` + `phase: <source>` combination is the **phase-3 marker**. The build's `_merge_seeds_into_raw` automatically appends every `data/seed/*/<location>.yml` to the matching location's coins[] before schema validation, with the seed-unsorted Fuß rendering as a separate clearly-marked sub-section («Bulk-Seed · Hede 1971», «Bulk-Seed · Bruun», …) per Müntzfuß category on the rendered page.

**Filename convention:**
- `<location>.yml` — full project scope (e.g. `data/seed/hede/denmark.yml` covers Hede 1541-1914 mission window)
- `<location>_<scope>.yml` — narrower sub-window or per-task scope (e.g. `data/seed/bruun/denmark_pre_1541.yml` covers only 1514-1541 §AZ-anchor window)

**Critical rule — every seed entry MUST trace to a cache file.** The Phase-2 cache is the authoritative source. If a seed YAML has a coin with no corresponding `scripts/cache/<src>/<basename>.json` provenance, it's a §0 «no invention» violation. The cache-backing audit in any session can verify 100% provenance — see PHASE_AUDIT below.

**Example filters** (from `scripts/maintenance/build_hede_denmark_seed.py`):
- **Mint**: Danish royal mints only (København / Frederiksborg / Helsingør / Kbh+Altona). Glückstadt / Altona / Flensborg / Haderslev belong to a separate `schleswig_holstein.yml` seed
- **Canonical resolution**: cross-reference sub-Hedes (f3h68's mention of Hede 61/62AB/63) emit ONLY from the canonical owner (f3h62); footnote pages (c4h111note) emit nothing on top of c4h111
- **Year scope**: `--year-to <YEAR>` cap (default 1914, mission upper bound per CLAUDE.md); stored in seed file's `scope_year_to: <YEAR>` so future readers don't need to re-run

### Phase 4 — CURATED (promote into a Müntzfuß + merge with existing)

**Goal:** move researched seed entries OUT of the `fuss: seed_unsorted` bucket INTO the correct Müntzfuß with proper Phase periodisation, assign curated narrative (`hintergrund` / `description` / `closing` prose), validate cross-references, and resolve duplicates against existing curated entries.

**Driver:** typically a manual edit + commit on `data/locations/<loc>.yml`, OR a batch-promotion script (e.g. `scripts/oneoff/<promotion_task>.py`) for cluster moves. The action is the same either way:

1. Cut (or copy) the YAML block from `data/seed/<src>/<loc>.yml`
2. Paste into `data/locations/<loc>.yml` under the chosen `coins:` of the target `phases.<fuss>` entry
3. Replace `fuss: seed_unsorted` + `phase: <source>` with the real `fuss: <muentzfuss_id>` + `phase: <I|II|A|B|…>`
4. Cross-check the source page linked in `sources[].url`; flip `*_verified: true` field-by-field per CLAUDE.md §5 (mint_verified, fineness_verified, weight_rough_verified, etc.)
5. Merge with existing curated entries per CLAUDE.md §9a (multi-specimen merge — preserve all per-specimen weights/grades/citations in list form) and §9.4 (duplicate detection by catalog index — same KM# / Hede# / Sieg# is a dup; different index = different type)
6. Re-run `python scripts/build.py --validate-only` to catch chronology / cross-ref drift

**Critical rule — Phase 4 enriches, never invents.** All curated YAML edits must trace either:
- to the seed entry's provenance chain (cache → synthesis → seed), OR
- to a fresh web-research citation added to `data/locations/<loc>-references.yml` with inline `<sup>[N]</sup>` in the prose (per CLAUDE.md §5)

Direct typing of coin specs into `data/locations/*.yml` without one of those two provenance trails is forbidden. Audit: `scripts/audit_prose.py` + `scripts/audit_health.py` flag entries lacking source attribution.

### Manual-override preservation (mandatory across ALL phases)

> **Rule.** Manual overrides of individual fields on existing entries are PERMITTED at every phase. When a curator edits a value in a generated file (e.g. corrects a `fineness`, fixes a `year_first`, switches an `issuing_entity`), **the generator MUST preserve that edit across subsequent regenerations**. The script never blindly overwrites curated data.

This invariant applies to ALL phase-transition scripts:
- **Phase 2 → 3 seed builders** (`scripts/maintenance/build_<src>_<loc>_seed.py`)
- **Phase 4 batch promotion scripts** (`scripts/oneoff/*.py` that touch `data/locations/*.yml`)
- **Audit / cleanup scripts** that modify YAML in place (e.g. `scripts/maintenance/thin_intra_subvariant_specimens.py`, `scripts/maintenance/split_multisource_weight_entries.py`)

The reason: curation is expensive (multi-session research, source-verification rounds, peer-reviewed prose). A naive rewrite that obliterates curated values forces re-doing weeks of work — exactly the failure mode this rule guards against.

**Reference implementation: `scripts/maintenance/build_hede_denmark_seed.py`** (4-mechanism merge). Any new seed builder must implement at minimum the first three:

1. **`CURATED_FIELDS`** — field-allowlist whose EXISTING value is ALWAYS preserved when present. Reference set: `{fuss, phase, fraction, issuing_entity, kind, note, mint_verified, verified}`. These encode human classification decisions the parser cannot reconstruct (which Münzfuß, which Phase, which kind=kurant/scheide/tarif/gedenk, etc.). Default placeholder values (`fuss: seed_unsorted` / `phase: <source>`) flow through normally; non-default values are sticky.

2. **`DEEP_MERGE_FIELDS`** — dict-valued fields where existing keys survive AND fresh keys are added. Reference set: `{catalog}`. Lets curation add Bruun / KM / Dav cross-refs on top of parser-derived Hede / Schou / Sieg defaults, without losing either side.

3. **`_VERIFIABLE_FIELDS`** — verified-wins-over-unverified rule per CLAUDE.md §4. Pairs measurement fields with their `*_verified` flags: `{fineness: fineness_verified, weight_rough_g: weight_rough_verified, diameter_mm: diameter_mm_verified, mint: mint_verified}`. When merging, an EXISTING source-attested value (`*_verified: true`) beats a FRESH `(?)`-marked (unverified, parser-inferred) value. The unverified reading must NOT overwrite a curated, source-cited one — guards against parser regressions clobbering hard-won citations.

4. **`_curation_holds: [<field-name>, ...]`** — per-entry escape hatch, optional. Private meta-field on a coin entry listing additional field names whose existing value should be preserved across regen even though they're not in `CURATED_FIELDS`. Use for one-off cases where curation customised a field outside the standard allowlist (e.g. cleaned up a `nominal`, switched to a multi-source `weight_rough_g[]` list shape). Stripped from rendered output; survives across regen because the merge writes it back.

**Orphan handling:** ids present in the existing seed but absent from fresh regen are KEPT verbatim and flagged as «orphan curated» in the run summary. The generator NEVER auto-deletes a curated entry — parser instability could otherwise silently drop shipped data. The curator decides manually whether each orphan stays or goes.

**Builder coverage — every seed builder is merge-aware (verified 2026-09-12).**
There are no wholesale-write builders left. The merge does NOT live in the
builders: the shared writer `lib/v2_seed_writer.write_v2_seed` routes every
per-entity write through `lib.seed_merge.merge_seed`
(`v2_seed_writer.py:1790` for the entity files, `:1830` for
`_unclassified.yml`), so all nine builders — `hede`, `bruun`, `galster`,
`ikmk`, `kmk`, `ngc`, `numismaster`, `numista`, `ucoin` — inherit the
4-mechanism merge plus orphan preservation by calling it.

`build_hede_denmark_seed.py` additionally carries its own `_merge_seed`, for
Hede-specific handling on top of the shared pass; that is the only builder
that needs one.

**Do not measure this by grepping the builders.** A builder that never
mentions `merge_seed` or `CURATED_FIELDS` is still merge-aware — the call is
one level down, in the writer. The per-builder grep is a false negative and
has already produced a wrong «wholesale-write» verdict once; check for a
`write_v2_seed(` call instead.

**For Phase-4 batch promotion scripts** (`scripts/oneoff/*.py`): when modifying existing entries in `data/locations/<loc>.yml`, use ruamel.yaml's round-trip mode (`YAML(typ='rt')`) to preserve comments + key order + ONLY touch the fields the script's intent dictates. Never serialise-and-rewrite the whole entry — that pattern is what destroys manual customisations.

### Rendering separation

Seed coins land in the location's `seed_unsorted` fuss bucket but a **separate phase per source** keeps them visually distinct in the rendered HTML: ucoin seeds → `phase: A`, Hede seeds → `phase: hede`. The location's `phases.seed_unsorted` list defines one Phase entry per source with its own title (`Bulk-Seed · ucoin` / `Bulk-Seed · Hede 1971 (danskmoent.dk)`) so each pile renders in its own sub-section without intermixing rows.

The landing page hides any location with at least one `fuss: seed_unsorted` coin (per «Layer C — Categorized» rules above). The card re-appears automatically once the last seed-bucket coin is promoted into a real Müntzfuß.

### PHASE_AUDIT — verifying cache-backing for any seed

Before declaring a seed file «done», every coin entry MUST have a discoverable Phase-2 cache provenance. Audit recipe (Python, runs in seconds against the submodule):

```python
import re, json
from pathlib import Path

# Example for hede/denmark.yml
ids = re.findall(r'^  - id:\s*(dk-hede-\S+)', Path("data/seed/hede/denmark.yml").read_text(), flags=re.M)
idx = json.loads(Path("scripts/cache/hede/_parsed_index.json").read_text())
orphans = []
for cid in ids:
    bn = cid.removeprefix("dk-hede-")
    parent = re.sub(r'[a-z]$', '', bn)   # strip sub-letter suffix (f2h8a → f2h8)
    if bn in idx or parent in idx: continue
    if (Path("scripts/cache/hede") / f"{bn}.htm").exists(): continue
    orphans.append(cid)
print(f"{len(ids) - len(orphans)} / {len(ids)} cache-backed")
```

A non-zero `orphans` count = a coin in seed without cache provenance = §0 violation. Verified on 2026-05-16: all 853 entries across `denmark`/{hede,bruun,galster,numismaster,numista} seeds = 100% cache-backed. False-positives come from regex edge cases (PDF-extracted line-break-hyphenated tokens, sub-letter splits, subdir-prefixed filenames) and are NOT actual gaps.

### Promotion path (Phase 3 → Phase 4) detailed

Seeds are append-only intake; promotions move coins **out** of the seed bucket into proper periodisation. The seed file shrinks as entries get classified, but never grows by hand-editing — only by re-running the Phase-3 generator.

Per CLAUDE.md §9 — when promoting, apply these placement rules:
- **Correct Fuß** by actual Münzfuß (not where it «seems to fit»)
- **Correct chronological Phase** within that Fuß (year_first determines phase)
- **Correct kind** (kurant / scheide / tarif / gedenk)
- Run §8a Müntzfuß-disambiguation pipeline when sources don't directly attest the placement
- §9a multi-specimen merge when promoting a coin that already has a curated entry

### Per-source documentation

Each source's pipeline specifics live in `docs/HARVEST_GUIDE.md` §«Per-source playbook». Additional per-source docs:
- Hede 1971 (danskmoent.dk): `data/seed/hede/README.md` (filtering decisions + coverage stats + promotion-path checklist)
- Bruun (Stack's Bowers Part I-IV): `data/seed/bruun/README.md` (per-territory promotion log)
- NumisMaster (Librios): `docs/HARVEST_GUIDE.md` §«NumisMaster» (canonical 6-step Chrome MCP workflow + JS recipes; Phase 1b 2026-05-16 inventory state)
- ucoin (legacy bulk imports): `docs/IKMK_HARVEST.md` + `scripts/audit_ucoin_categories.py` docstring
- Galster (danskmoent.dk): `docs/HARVEST_GUIDE.md` §«danskmoent.dk Galster page series»

## V2 entity-keyed pipeline (in-flight refactor)

> **Canonical decisions journal: [`V2_DECISIONS.md`](V2_DECISIONS.md).** Every architectural decision (38 + 4 deferred) listed with rationale + code locations. Read that file first to understand WHY the pipeline is shaped this way; the section below describes WHAT it is.
>
> **Canonical statement of the V2 data pipeline.** 4 fully-automated
> phases produce `data/v2/final/<entity>.yml` from harvested raw data.
> Display pages declare `consumes_entities: [...]` and the build
> assembly produces per-location output at render time. Detailed plan
> + decisions: `docs/V2_PIPELINE.md`.

### Pipeline at a glance

```
Phase 1 HARVEST                fetch_<src>.py        → scripts/cache/<src>/*.{htm,pdf,json}
       ↓
Phase 2 SYNTHESIS              parse_<src>.py        → scripts/cache/<src>/*.json
       ↓
Phase 3.1 per-source SEED      build_<src>_seed.py   → data/v2/seed/<src>/<entity>.yml
       ↓
Phase 3.2 cross-source MERGE   merge_seeds_cross_    → data/v2/seed_unified/<entity>.yml
                               source.py               + data/v2/match_uncertainty/  (gitignored)
       ↓
Phase 4 absorb into FINAL      absorb_seeds_into_    → data/v2/final/<entity>.yml
                               final_v2.py             + data/v2/classification_decisions/
       ↓
Phase 4b BIDIRECTIONAL LINK    relink_promoted_v2.py → data/v2/seed/<src>/<entity>.yml
                                                       (promoted_to set per seed entry)
       ↓
Render                         build.py              → site/v2/<loc>/<lang>/index.html
```

Bootstrap (one-shot, 2026-05-18, V1 frozen post-bootstrap):

```
data/locations/<loc>.yml  ──[bootstrap_v2_final_from_v1.py]──▶  data/v2/final/<entity>.yml
data/locations/<loc>.yml  ──[init_v2_locations.py]──────────▶  data/v2/locations/<loc>.yml
                                                                 (display-meta + consumes_entities)
```

Every script is idempotent + merge-aware per D25; every transition preserves data per D17 «Data-accumulation principle». Audit (`scripts/audit_v2.py`) hard-blocks pre-commit on V2 path touches per D26.

### Layers — what each one is for, and where a change belongs

> **Read this before writing any transformation or curator decision.** The
> question «at which layer do I do this?» has cost whole sessions (2026-10-26:
> a curator nominal was put first in a seed, then in `merge_decisions`, before
> it landed in `classification_decisions`, D50). The rule of thumb: **a layer
> may only decide what its own question is about.** If the change answers
> another layer's question, it goes there — even when the code you have open
> would make it easy here.

| Layer | Question it answers | Writes | May do | Must NOT do |
|---|---|---|---|---|
| **1 HARVEST** `fetch_<src>.py` | What does the source publish? | `scripts/cache/<src>/` raw | fetch everything reachable; no year / scope floor (the cache is wider than the project on purpose) | filter by project scope, edit content |
| **2 SYNTHESIS** `parse_<src>.py`, `lib/galster_parsers/` | What does the page / record SAY, in fields? | `scripts/cache/<src>/*.json` | read the printed text faithfully into typed fields (ruler, denomination, years, mint, catalogue refs, specs); source-page typo maps (`_KNOWN_HEDE_TYPOS`) on the curator's word | interpret, normalise across sources, decide a type, read data from unrelated text (a mint from the literature list) |
| **3.1 SEED** `build_<src>_seed.py` → `lib/v2_seed_writer.write_v2_seed` | Which records of this source are in project scope, and as what Coin record? | `data/v2/seed/<src>/<entity>.yml` | project scope (years, §9 patterns / off-strikes / exonumia), entity routing (`lib/mint_registry`, `entity_routing_rules.yml`), schema mapping and display-neutral normalisation of the source's own value, builder errata tables keyed by record id, `_source_errata` (§4, curator only), reading marks «(!)/(*)/(§)» on the publishing source's reading (the preferred answer to a wrong printed value — over `_source_errata`), §9a thinning of one source's specimens, `_curation_holds` to keep a curated field of THIS record across a re-seed (§«Manual-override preservation») | decide that records of DIFFERENT sources are one coin; decide how a CLASS is presented — fuss / phase / kind / reader-facing nominal (layer 4; a seed edit for that hides what the source printed, §0b-1) |
| **3.2 MERGE** `merge_seeds_cross_source.py` | Which seeds are the same physical coin? | `data/v2/seed_unified/<entity>.yml`, `class_registry/` | class partition (matcher, §9.4 index graph), cross-source accumulation (§9a lists, year union, sources union, verified-wins §4), reign-span demotion of years, Galster / KM scopes; curator: `merge_decisions/<entity>.yml` `merges` / `no_merges` / `year_demote`, `_cross_entity.yml` (classes spanning buckets, issuing-entity override) | choose fuss / phase / kind or a reader-facing nominal; remove a coin from the page |
| **4 ABSORB** `absorb_seeds_into_final_v2.py` (+ thin, classify, relink) | Where does this coin stand on the pages, and how is it presented? | `data/v2/final/<entity>.yml` | foundation enrichment, rebuild from members for Fuß in `_rebuild_scope.yml`; curator: `classification_decisions/<entity>.yml` assignments (`fuss`, `phase`, `kind`, `nominal` — D50), keyed by any member seed (D49 stage 1); `exclusions/<entity>.yml` (§9, PB-12; `scope: member` for one record of a class) | change class membership (that is 3.2), edit a final by hand |
| **RENDER** `scripts/build.py` | What does this page show? | `site*/` | `data/v2/locations/<loc>.yml` (`consumes_entities`, phases, prose), display formatting (`normalise_nominal_display`, decimal separator, «(?)» from `*_verified`) | change data; anything that must survive into other pages or sites |

**Choosing the layer — a change of …**

| … this kind | goes to | example |
|---|---|---|
| what a source page says (a field misread) | 2 SYNTHESIS — fix the parser | «i 1430erne» read as the year 1430 (`bdb76f7`) |
| which records of one source are in scope | 3.1 SEED — the builder | the 1370 floor for the Union kings (`9e0aecc`, `e57462f`) |
| a value the source printed that is wrong | 3.1 SEED — **mark it «(!)» first** (reading mark, `catalog_marks`, `mint_mark`; `reading-marker` skill): the printed value stays visible as the source's error. `_source_errata` (replacing the value) only when a mark cannot carry it — both curator only (§4) | — |
| same coin / not the same coin | 3.2 MERGE — `merge_decisions` | Numista 287318 = Galster 13; G 7 / 10 / 14 / 15 apart |
| a coin's issuing entity when its seeds disagree | 3.2 MERGE — `_cross_entity.yml` | c3h15 royal Schleswig issue |
| which year a class shows when members disagree | 3.2 MERGE — the year rules / `year_demote` | «1422 (?)» over the reign 1397–1439 |
| a class's value that rests on scholarly works, not on its specimen sources (a dating, later a mint / ruler / fineness) | `attributions/<entity>.yml` (D52) — the type named by its catalogue number(s), the works with quote and page; applied by 3.2 for fields the merger builds (year; `standard` — the norms + S a type is measured against, D58), by 4 for foundation-immutable ones (ruler, nominal — not yet implemented) | Hans' gulden 1497 (Zinck, Märcher 2018, Galster 1936); Galster 1 1373–1381 |
| fuss, phase, kind, reader-facing nominal of a class | 4 ABSORB — `classification_decisions` | Kobbersterling «1 Sterling» (D50) |
| a coin that must not render | 4 ABSORB — `exclusions/` (+ the builder filter so a re-harvest does not bring it back, PB-12) | — |
| a coin's Note (the Note column) | 4 ABSORB — `notes/<entity>.yml`, keyed by seed id (D54; `coin-note` skill). Not the seed's `note`, not the final | period-0 Flensborg / Ribe Notes |
| which entities / phases a page shows | RENDER — `data/v2/locations/` | — |

Two consequences that are easy to miss:

- **Foundation-immutable fields** (`fuss, phase, kind, fraction, nominal, ruler, mintmaster, issuing_entity`) are not overwritten by absorb on an existing final. A value set at 3.2 therefore reaches only finals rebuilt from members (`_rebuild_scope.yml`); a curator decision on one of these fields belongs to 4 (`classification_decisions`), which absorb applies to every final.
- **Ledgers are not transformations.** `_recorded_removals.yml`, `_retracted_refs.yml` and `_source_sanity_retractions.yml` record agreed losses for `verify_reflow` / `trace_coin`; they excuse a change, they do not make one.
>
> **V1 is reframed as a verification anchor**, not a bootstrap input.
> V1 curated (`data/locations/`) is frozen after the 2026-05-18 bootstrap.
> V2 reprocesses ALL data — existing + newly-harvested — through the
> 4-phase pipeline. The first full-cycle run is expected to map ~1:1
> onto V1 curated (it's the same source data, just through a new path);
> any divergence is signal for either a V1 bug, a V2 rule gap, or a
> legitimate ambiguity needing a recorded decision. Promotion gate
> (Phase 9) requires the V1↔V2 diff to be zero or fully explained.
>
> **Curator never edits coin fields by hand.** Curator input is
> restricted to: (a) which political entities the project supports,
> (b) Phase 3 merge confirmations for cases the cross-source-merge
> script can't auto-decide, (c) Phase 4 classification confirmations
> for cases the auto-classifier can't determine. In every case the
> preferred path is updating script rules so the case becomes
> auto-handled; explicit decision files are the escape hatch.

### V2 pipeline shape — strict one-way, script-driven, idempotent

```
  Phase 1                  Phase 2                  Phase 3                  Phase 4                  Render
  HARVEST                  SYNTHESIS                SEED + cross-source       FINAL (fuss-distrib.)    per-location assembly
  ══════════               ══════════════           ══════════════════        ══════════════════       ══════════════════
  raw fetch            ──▶ typed parse          ──▶ per-resource seeds    ──▶ §8a auto-classify    ──▶ build assembly
  per resource             per resource             + cross-source merge       + decision files         from N entity files
                                                    → unified per entity

  Output:                  Output:                  Output:                   Output:                  Output:
  scripts/cache/           scripts/cache/           data/v2/seed/             data/v2/final/           site/v2/<loc>/<lang>/
   <src>/<basename>.htm     <src>/<basename>.json    <src>/<entity>.yml         <entity>.yml             index.html
   <src>/<basename>.pdf     <src>/_parsed_index     data/v2/seed_unified/    (curator-readable,        + data/v2/locations/
                                                    <entity>.yml             never hand-edited)        <loc>.yml display-meta

  Driver:                  Driver:                  Drivers:                  Drivers:                 Driver:
  fetch_<src>.py           parse_<src>.py           build_<src>_seed_v2.py    absorb_seeds_into_       scripts/build.py
                                                    + merge_seeds_cross_       final_v2.py             (consumes_entities
                                                     source.py                + auto_classify_seed_     assembly + §3.10
                                                    (curator input via         unsorted.py             inverse-index)
                                                     merge_decisions/         (curator input via
                                                     <entity>.yml)             classification_
                                                                               decisions/<entity>.yml)

  All Phase 3.2+4 phases chained via scripts/run_v2_pipeline.sh
```

Where the curator can intervene (decision files, NEVER field-edits): see
§«Layers — what each one is for, and where a change belongs» above — the
«Choosing the layer» table is the authoritative list.

### Idempotency invariant

**Every V2 phase-transition script is idempotent + merge-aware.** Running any of them twice in a row produces zero file changes (verified by `git diff data/v2/`).

Shared mechanism: `lib/seed_merge.merge_seed()` (see §«Manual-override preservation» above). For every fresh-derived coin entry, the merger:

1. Looks up the coin's id in the existing on-disk yaml
2. If found: applies the 4-mechanism merge (CURATED_FIELDS, DEEP_MERGE_FIELDS, _VERIFIABLE_FIELDS, `_curation_holds`)
3. If new: adds fresh
4. Orphan curated entries (in existing but no longer in fresh) are kept verbatim — no silent data loss

`composed_of` + `promoted_to` are members of CURATED_FIELDS so the bidirectional link survives every regen.

### Phase 3 — SEED + cross-source merge

**3a. Per-resource seed building.** Each (source, entity) pair gets a builder writing `data/v2/seed/<source>/<entity>.yml`. The builder:

- Filters by **project scope** (year range, drops patterns / off-strikes per CLAUDE.md §9)
- Classifies by **political entity** via `scripts/lib/v2_entity_classify.py` (mint → entity table)
- Filters by **active entity set** (`data/i18n/issuing_entities.yml`)
- Applies field sanitisation + type coercion (drops non-schema fields with diagnostic; `bruun_part: 3 → 'III'`; null-nominal → '(?)' placeholder; etc.)
- Writes all entries with `fuss: seed_unsorted` — Phase 4 assigns fuss

**Native per-source builders drive Phase 3.1:** each `scripts/maintenance/build_<src>_seed.py` reads the parser cache, classifies every coin by political entity, and writes `data/v2/seed/<src>/<entity>.yml` directly via `lib.v2_seed_writer.write_v2_seed`. (The earlier `seed_v2_regroup.py` post-processor — which regrouped V1's location-keyed seed yamls — was removed 2026-06-24 once the native builders reached parity and V1 was retired.)

**3b. Cross-source merge to unified seed.** `scripts/maintenance/merge_seeds_cross_source.py` reads all `data/v2/seed/<source>/<entity>.yml` files for one entity and produces `data/v2/seed_unified/<entity>.yml` — one entry per physical coin, enriched from every source that catalogued it:

- **Confident auto-merge**: same `catalog.km` + same `catalog.hede` + same `ruler` + overlapping `year_first` → collapse to one entry. Multi-source `weight_rough_g[]` / `fineness[]` / `diameter_mm[]` lists preserve every reading per CLAUDE.md §9a multi-specimen rule. `sources[]` is the union.
- **Low-confidence pair**: surfaces for curator decision via `data/v2/merge_decisions/<entity>.yml`. Curator writes `merge: [seed_a, seed_b]` (confirm) or `no_merge: [seed_a, seed_b]` (explicit reject so the script doesn't keep asking). Or updates auto-merge rules to generalise the case.
- Records `composed_of: [seed_ids]` on every unified entry — full provenance.

### Phase 4 — Classification to Müntzfuß (final)

Phase 4 is implemented as a two-stage process:

1. **Absorb into V2 final foundation** — `scripts/maintenance/absorb_seeds_into_final_v2.py` reads `data/v2/seed_unified/<entity>.yml` + the V1-bootstrap `data/v2/final/<entity>.yml` foundation. For each unified entry: find matching final entry via §5.2 hierarchy → ENRICH the final entry (union year_ranges, multi-source measurement lists, sources). Genuinely-new coins surface in `data/v2/classification_decisions/<entity>.yml` for curator review. Existing final entries are mutated in place additively (D3 «foundation frozen except for additive enrichment»).

2. **Classify seed_unsorted into real Müntzfuß** — `scripts/maintenance/auto_classify_seed_unsorted.py` mutates `data/v2/final/<entity>.yml` in place. For each entry with `fuss: seed_unsorted`, applies the §8a Müntzfuß-disambiguation pipeline (Hede yield → era-anchor (post-1873 kronefod / post-1813 18_5_thaler) → fineness/weight-Δ math). Low-confidence cases surface for curator decision via `classification_decisions/<entity>.yml`. §6 kind (kurant/scheide/tarif/gedenk) auto-determined from nominal + metal + fuss-Soll comparison.

Both scripts chain via `scripts/run_v2_pipeline.sh --apply` (see «Script inventory + when to re-run each» below). `data/v2/final/<entity>.yml` is **never hand-edited** — all of its content is derived from upstream phases + decision files. Per-coin metadata (fineness, sources, etc.) flows from Phases 1-3; fuss/phase classification flows from this Phase 4.

### Render — assembly per display location

`scripts/build.py` reads `data/v2/locations/<loc>.yml` (display-meta + `consumes_entities: [...]`) and assembles in-memory `raw['coins']` from `data/v2/final/<entity>.yml` files. Two-pass walk per V2_PIPELINE.md §3.10:

- **Pass 1**: direct entity-membership (coins that live in a consumed entity file)
- **Pass 2**: inverse-index for multi-entity coins (whose list-form `issuing_entity` intersects with `consumes_entities` even when the home file isn't directly consumed)
- Per-coin pre-filter drops coins whose `fuss` / `phase` / `year_first` doesn't fit this page's phase definitions

Output: `site/v2/<location>/<lang>/index.html`. Same Jinja template as V1.

### V1 as verification anchor

V1 (`data/locations/<loc>.yml`, `data/seed/<source>/<location>.yml`) is **frozen** after the 2026-05-18 bootstrap. It evolves only when new harvest yields new typed data automatically flowing through Phase 2 → 3 → 4. V2's job is to **reproduce V1's classifications** via the automated pipeline using the same source data.

**First full-cycle run.** When Phases 3.2 (cross-source merger) + 4 (auto-classifier) are fully implemented, the pipeline reprocesses ALL existing data. Expected result: ~1:1 mapping onto V1 curated. Differences = either V2 finds something V1 missed (legit new from pre-1541 sources etc.), V1 was wrong, V2's rules are wrong, or legitimate ambiguity needing a decision-file entry.

A diff script (`scripts/maintenance/diff_v1_v2_final.py`, to-be-built) compares V1 curated against V2 final and lists every divergence for review. **Promotion gate (Phase 9): «diff is zero or fully explained».**

### Script inventory + when to re-run each

After **new harvest data** (`scripts/cache/<src>/` updated):
1. `scripts/parse_<src>.py` — re-typify the new cache entries (V1 + V2 share parser cache)
2. `scripts/maintenance/build_<src>_<loc>_seed.py` (V1 builder) + V2 equivalent — refresh per-resource seeds; merge-aware
3. **`scripts/run_v2_pipeline.sh --apply`** — chains all V2 phases in canonical order:
   - Phase 3.2: `merge_seeds_cross_source.py --apply` (cross-source merge → seed_unified)
   - Phase 4 absorb: `absorb_seeds_into_final_v2.py --apply` (unified → final foundation)
   - Phase 4 classify: `auto_classify_seed_unsorted.py --apply` (resolve seed_unsorted → real fuss+phase)
   - Phase 6 relink: `relink_promoted_v2.py --apply` (bidirectional seed↔curated links)
   - Build: `scripts/build.py` (renders V2 default at `/` + V1 fallback at `/v1/`)

Pass `--skip-build` to run the data phases without rendering. Run without `--apply` for a dry-run preview of all phases (no mutations, no build).

After **curator decision file edits** (`data/v2/merge_decisions/` or `classification_decisions/`):
1. Re-run from the corresponding phase script
2. `python scripts/build.py`

After **V1 phase definition / `phases:` block changes** (rare):
1. `scripts/maintenance/init_v2_locations.py --apply` — re-derives V2 display-meta; preserves manual `consumes_entities` overrides
2. `python scripts/build.py`

### Merge audit trail — bidirectional link

> **Every Phase 3 cross-source merge IS recorded in the data, not just in commit messages.**

The `composed_of` ↔ `promoted_to` link encodes every merge that has happened:

- **Final / seed_unified side**: every entry has `composed_of: [per_resource_seed_id, …]` listing the per-source seed entries the merger absorbed.
- **Per-resource seed side**: `promoted_to: <unified_or_final_id>` points back. Build assembly drops seeds with `promoted_to != None` from rendering (otherwise they'd render duplicate alongside the canonical host).
- **Derivation**: `scripts/maintenance/relink_promoted_v2.py` walks all composed_of lists and sets the back-pointers. Idempotent. Catches stale links automatically.

**Data-loss invariant** — when a unified or final entry claims to absorb a seed, the host entry must carry the seed's data. `relink_promoted_v2.py --audit` flags every potential loss:

- Weight readings present in seed but not in host `weight_rough_g[]`
- Fineness values present in seed but not in host
- Source URLs present in seed but not in host `sources[]`

Phase 3.2 / Phase 4 scripts MUST produce hosts that pass this audit (no silent data loss). When a host fails the audit, either the script has a bug or the curator's merge decision was overly aggressive — either way the audit surfaces the regression on the next CI / pre-commit run.

### Pipeline state (V1 removed 2026-06-24)

The full automated pipeline is live: native per-source builders →
`data/v2/seed/<src>/<entity>.yml`; `merge_seeds_cross_source.py` →
`data/v2/seed_unified/<entity>.yml` (Phase 3.2); `absorb_seeds_into_final_v2.py`
→ `data/v2/final/<entity>.yml` (Phase 4). The merge / idempotency / link-audit
mechanics live in `lib/seed_merge.py` + `merge_seeds_cross_source.py`.

The legacy V1 path was removed once V2 reached parity (the rendered site is
byte-identical without it):
- `bootstrap_v2_final_from_v1.py` — RETIRED (one-time V1→V2 bootstrap that
  produced the first `data/v2/final/` files; reads V1 by design, kept for its
  §3.1 decision-tree reference)
- `seed_v2_regroup.py` — removed (native builders replaced it)
- `data/locations/<loc>.yml` coin yamls + the `data/seed/` seed-merge layer +
  `_merge_seeds_into_raw` + the `--include-v1` / `--v1-only` build flags — removed
- `data/locations/<loc>-references.yml` bibliography sidecars — KEPT (shared with V2)

V2 data still lives under `data/v2/` (the `data/v2/* → data/*` rename was not done).

### Reference docs

- `docs/V2_PIPELINE.md` — full plan with phase-by-phase execution, resolved decisions, promotion-gate criteria
- `scripts/lib/seed_merge.py` — 4-mechanism merge module (CURATED_FIELDS / DEEP_MERGE_FIELDS / _VERIFIABLE_FIELDS / _curation_holds); `composed_of` + `promoted_to` are in CURATED_FIELDS so the bidirectional link survives every regen
- `scripts/lib/v2_resolver.py` — per-location dict-form resolvers (`phase`, `catalog.km`) + V2 migration breadcrumb strip-set
- `scripts/lib/v2_entity_classify.py` — mint → entity classification table
- `scripts/maintenance/relink_promoted_v2.py` — bidirectional link materialiser + data-loss audit
- `data/v2/README.md` — directory layout + key conventions recap

## Data validation (build-time checks)

Run via `python scripts/build.py --validate-only`.

- Pydantic schema validation per location file (types, required fields, literals)
- Every `coin.fuss` must exist in `fuesse.yml`
- Every `coin.phase` must exist in that location's `phases[coin.fuss]`
- `coin.fraction` (if given) must exist in `fuss.fractions`
- Unique `coin.id` within a location
- `I18nText.de` always non-empty (DE is the canonical source)
- Issuing-entity FKs resolve against `data/i18n/issuing_entities.yml`
- Duplicate-key check in source YAML (catches typos that would silently overwrite)

## ucoin-categorisation pipeline (`scripts/audit_ucoin_categories.py`)

Out-of-band tool — not part of the build. Reads the cached ucoin URL index (`scripts/cache/ucoin/_url_index.json`) plus all location YAMLs, and bins each entry into:

```
Active triage (Holstein candidates from new harvests):
  B_HOLSTEIN_NEW · C_HOLSTEIN_KM_VARIANT · D_DENMARK_HOLSTEIN_MINT
  · E_DENMARK_AMBIGUOUS · J_HOLSTEIN_TO_ADD

Future-location seed (ungrouped — currently all 0 since the seed
buckets were bulk-imported into denmark/hamburg/lubeck.yml):
  H_DENMARK_SEED · X_HAMBURG_SEED · X_LUBECK_SEED

Silently dropped (audit trail in commit history):
  processed_in_base   — already attached to a base coin via tid bridge
  data_quality_skip   — the single MANUAL_OVERRIDES entry for tid 163671
```

Decision precedence:

1. Direct ucoin-tid bridge — if any location's `coin.sources[].url` contains `tid=NNNN`, silently drop (already in base).
2. MANUAL_OVERRIDES — defensive guards for entries with corrupt source data.
3. Hanseatic source filter — split by city (Hamburg / Lübeck).
4. Strict KM+denom+year+fineness match against base — silent drop (already in base).
5. KM-overlap fallback — B/C/D/E for Holstein candidates; H_DENMARK_SEED for everything else.

After every bulk-import or manual coin addition, re-run the categoriser; the dropped count grows and the active buckets re-stabilise.

## Harvest cache (submodule)

`scripts/cache/` is a **git submodule** pointing at a separate **private** repo (`munzfuss/munzfuss-harvest`). The submodule carries the regenerable artefacts of network fetches and PDF parses (Hede HTML+JSON, IKMK JSON, Numista JSON, Bruun parsed lots, ucoin URL index) and the corpus text layers. The main repo stays slim; the build pipeline doesn't read this cache — only fetchers / parsers / audits / maintenance scripts do.

### Research library — originals outside git (since 2026-11-25)

PDFs, ALTO XML and archive scans are ORIGINALS: never edited, large, and either
re-downloadable or irreplaceable. They are not in any git repo.

| Copy | Where |
|---|---|
| Primary | `LIBRARY_ROOT` = `~/munzfuss-library/` (override `MUNZFUSS_LIBRARY_DIR` in `local.env`), same relative path as the text beside it in the cache (`schou/bd1/alto/`, `bruun/part1.pdf`) — shared by every worktree and session |
| Backup | release assets in the private repo `munzfuss/munzfuss-library`: one release per top-level directory, asset = the path below it with `/` → `--`; an ALTO tree is one `.tar.gz` |
| Third | the origin URL, where `source_url` is recorded (byte-identical; not every original has one, and that is not an error) |

`scripts/cache/_library_manifest.yml` holds sha256, size, `source_url` /
`work_url` / `work`, and the backup location of each record.
`scripts/library/library.py` — `add`, `backup`, `fetch` (local → release →
origin, sha256-checked), `verify`, `status`, `path`. Code reads an original
through `scripts/lib/originals.py` (`original()`, `iter_originals()`; library
first, `MissingOriginal` names the restore command); fetchers register what
they write with `library.register()`. The harvest repo's `.githooks/pre-commit`
(enabled by `scripts/install_hooks.sh`) refuses PDF, ALTO, rigsarkivet scans and
files over 20 MB. Plan, checks and the history rewrite:
`docs/plans/research_library_split.md`.

### First clone on a new machine

```bash
git clone --recursive https://github.com/munzfuss/munzfuss.github.io.git
```

Already cloned without `--recursive`? Initialise the submodule after the fact:

```bash
git submodule update --init
```

The submodule URL is HTTPS to a private repo, so the first clone will prompt for GitHub credentials (or use SSH if you've set up SSH agent).

### Build doesn't need the submodule

`python scripts/build.py` (validation, render, full build) does NOT read `scripts/cache/`. The build pipeline works on a clone WITHOUT the submodule initialised — `scripts/cache/` is just an empty directory. The CI deploy workflow (`.github/workflows/deploy.yml`) uses `actions/checkout@v4` with the default `submodules: false`, so Pages deploys are unaffected by the harvest split.

Only these workflows need the submodule:

- Re-parsing Hede (`scripts/parse_hede.py`)
- Re-fetching from any source (`scripts/fetch_*.py`)
- Running audits (`scripts/audit_*.py`)
- Most `scripts/maintenance/*` lifecycle scripts

### Committing harvest changes — see PB-10

When a session changes cache contents (typical trigger: `parse_hede.py --force` after a parser fix updates 100+ Hede JSON files), follow the two-step submodule-first-then-pointer-bump dance documented in **`docs/PLAYBOOKS.md` PB-10 «Committing harvest cache changes»**.

### Knowledge-base search over the cache (pilot, 2026-10-19)

`scripts/cache/_corpus.yml` is the corpus manifest: one record per work with a
text layer (Secher, Schou, Wilcke I/II/1950, Mordhorst, the danskmoent PDFs and
pages, Munro, Bobzin, Bruun I–V, the Hede pages, …) — bibliography, languages, text-layer files and their
page layout, the PDF→printed page mapping with the evidence it rests on, an OCR
note and the `refs_pool.yml` keys citing the work. `scripts/cache/_derived/` holds
text derived from cached HTML (danskmoent, Hede). `scripts/kb/kb.py` builds a SQLite
FTS5 (BM25) index from them (`scripts/kb/_index/`, gitignored, ~8 s) and
`kb.py search` returns ranked passages with printed page, path and line —
retrieval for the `cite-source` workflow, never synthesis. Details, the
normalisation rules, the grep-vs-kb measurement and the page-hint audit
(`scripts/kb/audit_pages.py`): **`scripts/kb/README.md`**.

## GitHub Actions (deploy)

```yaml
name: Build and deploy
on:
  push:
    branches: [main]
permissions:
  contents: read
  pages: write
  id-token: write
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: {python-version: '3.12'}
      - run: pip install -r requirements.txt
      - run: python scripts/build.py
      - uses: actions/upload-pages-artifact@v3
        with: {path: site/}
  deploy:
    needs: build
    runs-on: ubuntu-latest
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    steps:
      - uses: actions/deploy-pages@v4
        id: deployment
```

## Scaling to new locations

Adding `data/locations/bremen.yml` is additive — nothing in existing code changes. The build script iterates `data/locations/*.yml` automatically (skipping `*-references.yml` sidecars). Landing page is regenerated with the new card (provided the new location has no coins under `seed_unsorted`).

If the new location uses a Münzfuß not yet defined, add the mathematical definition to `data/shared/fuesse.yml` once; subsequent locations can reference it. E.g., Bremen's reconstructed 13⅓ silver-Münzfuß at 71/72 fineness becomes a global entry (see `docs/DECISIONS.md`).

If the new location involves a new political entity, add it to `data/i18n/issuing_entities.yml` (see how `hanseatic_hamburg` / `hanseatic_lubeck` were added).

## Language fallback

Primary language = DE (source research language). Fallback chain: `target → en → de`. Missing EN/UK translations fall through to DE silently in production.

## Non-goals (scope boundaries)

- Not a search engine. No client-side search over coins.
- Not a database. YAML is the storage layer. Don't shoehorn in SQLite or JSON-APIs.
- Not a CMS. Edits are code commits.
- Not multi-user. Single researcher + Claude Code sessions.
- No JavaScript-heavy interactions. Language switch is a link; sort/filter (if added) must degrade gracefully.

## Project audit tooling

> Moved verbatim from `CLAUDE.md` on 2026-12-15; CLAUDE.md keeps a one-paragraph summary under the same heading.

Four scripts cover the project's mechanical-quality checks. Use them at session start (`audit_health.py`), at session end (`audit_prose.py` / `audit_i18n.py`), and continuously via the pre-commit hook.

- **`scripts/audit_health.py`** — one-shot project-health dashboard with 9 sections (build / data completeness / per-location coin count / Hede seed state / cache freshness / prose lint / cross-lang i18n / TODOs / git). Run `.venv/bin/python scripts/audit_health.py --fast` for a ~5 s «morning briefing» before starting multi-step work; drop `--fast` for the full build-validation pass. `--json` for machine-readable; `--section A,B,C` to slice.
- **`scripts/audit_prose.py`** — single-language linter for CLAUDE.md §0a / §0z / §2a / §2 / §0b violations across `data/**/*.yml` rendered-prose surfaces. `--rule '§N'` / `--language X` / `--location <NAME>` / `--staged` filters; `--json` output.
- **`scripts/audit_i18n.py`** — cross-language consistency detector for DE/EN/UK triples. Catches missing translations, citation-count mismatches, catalog-ref divergences, length-ratio extremes, and the Müntzfuß-name-translation trap.
- **`scripts/maintenance/trace_coin.py`** — seed-keyed coin locator + re-flow diff + curation-provenance. `trace <seed-id…>` for «where is this coin now»; `snapshot` / `diff` around a merge+absorb re-flow to separate real losses from id churn (see §9b — the ONLY sanctioned way to measure a re-flow); **`why <seed-id> [--field N]`** for «which curator decision made this value what it is» — mandatory before calling any value wrong, per §0b-1.
- **`.githooks/pre-commit`** — seven checks, run only when the commit touches the relevant files: (1) `build.py --validate-only` HARD BLOCK; (2) `audit_prose.py --staged` HARD BLOCK on ERRORS, advisory on warnings (promoted 2026-09-03 once §W took the corpus to 0 errors — the error tier is §0z/§0a role-3 leaks and §2a fabricated non-words, none of which has a legitimate use; the WARNING tier will NOT be promoted, because all of §2 lives there and §2 tier 3 is house style, which by its own wording is never grounds to refuse a commit); (3) `audit_i18n.py` advisory; (4) `audit_v2.py --quick` (I1/I2/I3/I5/I8) HARD BLOCK on staged `data/v2/**`; (5) `validate_decisions.py` structural + `--check-members` (member-resolution) HARD BLOCK on staged `merge_decisions/**`; (6) `audit_lost_citations.py` HARD BLOCK on staged `final/**`; (7) `verify_reflow.py` HARD BLOCK on losses against HEAD on staged `final/**`. **Install once per clone via `./scripts/install_hooks.sh`** — sets `git config core.hooksPath .githooks`. Bypass per-commit with `git commit --no-verify`. See `.githooks/README.md` for what blocks and why.
