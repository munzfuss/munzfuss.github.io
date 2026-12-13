# SHM Stockholm harvest — how `samlingar.shm.se` works

> **Audience: AI (future-me).** Read this before any request to SHM. Everything
> below was tried on the live API on 2026-12-02 unless another date is given.
> Summary and source policy: `docs/SOURCES.md` §8.4. Companions:
> `KMK_HARVEST.md` (Copenhagen), `IKMK_HARVEST.md` (Berlin).

## State

| Step | Script | State |
|---|---|---|
| Find candidates | `scripts/search_shm.py` | done for Lybsk Møntfod, Guldgyldenfod, Nobelfod (2026-12-02) |
| Fetch records | `scripts/fetch_shm.py` (`OBJECTS`, `--uuid`, `--candidates`) | all 2 923 candidates (2026-12-02) |
| Parse | `scripts/parse_shm.py` | 2 923 sidecars |
| Seed | `scripts/maintenance/build_shm_seed.py` | 2 923 seeds; where they landed: «In the pipeline» below |

The museum holds 157 571 objects named «Mynt». The coins are those of
Ekonomiska museet – Kungliga myntkabinettet.

## Two kinds of record — tell them apart first

| | object number | literature | size | typical content |
|---|---|---|---|---|
| **Find coins** | bare number, `3395589` | usually a locator: «…1972, Galster 23 (Galster, Georg)», «Jesse 339», «Hede 6B» | weight | hoards and excavations; hundreds of one type |
| **Cabinet series** | `302226_KMK` | none seen | weight, often diameter | one or a few per type, **the gold is here** |

A search by catalogue number therefore finds only the find coins. The cabinet
series has to be reached by issuer and denomination, and each coin identified
from its image. Rare other suffixes: `_HST`, `_SKO`.

## API

Open, no key. The portal page itself carries no data.

| What | URL |
|---|---|
| one record | `https://samlingar.shm.se/api/v1/object/<uuid>` |
| search | `https://samlingar.shm.se/api/v1/search?type=object&…` → `totalResults`, `items` |
| filter values with counts | `https://samlingar.shm.se/api/v1/facet?type=object&…&facet=<name>[&facetQuery=<part of the name>]` |
| the same search for a human | `https://samlingar.shm.se/sok?type=object&…` (same parameters) |

### Traps (each one gave a wrong count before it was understood)

1. **A space is `%20`, never `+`.** With `+` a filter silently answers 0 hits and
   a two-word query returns something else (`mynt+Danmark` 156 991, `mynt%20Danmark`
   9 295). In Python: `urlencode(…, quote_via=urllib.parse.quote)`.
2. **Page size is `rows`, at most 500** (`rows=2000` still gives 500); the default
   is 50. `limit`, `size`, `count`, `perPage` are ignored. `offset` pages without a
   10 000 ceiling (read to 157 550); `page` is ignored.
3. **Filter values are exact and case-sensitive**: `hvid`, not `Hvid`; `Søsling`, but
   `sechsling`; both `Schilling` and `schilling` exist. Take the spelling from `facet`.
4. **Two values of one filter mean AND**, not OR: run one query per value.
5. **`fromYear` / `toYear` select by overlap and drop every undated record.** The cabinet
   series is largely undated: Hans has 1 295 coins, 1 165 of them within 1481–1513.
6. **`location` matches the find place too.** Norge finds 1 594 coins, of which 351 are
   struck there within 1350–1571. Filter the rows by their own `productionPlaces`.
   The places are nested by modern geography only in part: a Malmö coin
   has «Danmark, Malmö», some have only «Malmö» or «Sverige, Visby».
7. **429.** One process with a 2.5 s pause ran through hundreds of requests with one
   429; two processes at once get it quickly. Wait 20 s and more, then repeat. Never run two
   SHM scripts in parallel.
8. **Some uuids are upper-case** (`F6EABA85-…`, mostly `_KMK`), and the API answers in its own case
   whatever was asked. Compare lower-cased.
9. A facet returns at most 100 values; narrow it with `facetQuery`.
10. The portal's CSV export has no dating or place columns; do not use it.

### Filters that matter for coins

`objectName=Mynt` · `person` (issuer, mint-master, but also finders and excavators) ·
`nominalValueUnit` · `location` · `material` · `fromYear` / `toYear` · `accessionNumber`
(a whole hoard: 6550 → 400 coins) · `hasImage=1` · `query`.

Issuers as SHM spells them: `Erik av Pommern`, `Kristofer av Bayern`, `Kristian I`,
`Hans (Johan II)`, `Kristian II av Danmark`, `Fredrik I av Danmark`, `Christian III av Danmark`,
`Fredrik II av Danmark`, `Kristian IV av Danmark`, `Fredrik III av Danmark`, `Riksrådet i Danmark`,
`Norby, Sören Severin`, `Ivarsson, Gaute`. Dukes: `Fredrik III av Holstein-Gottorp`,
`Christian Albert av Schleswig-Holstein-Gottorp`, `Johan den yngre`.
Christian II's partisans and the city coinages have no common name: use place and year.

### `query` — how to find a catalogue number

Search rows carry no literature, weight or denomination, but `query` searches the
record's literature:

- `query="Galster 99"` **with the quotation marks** → the records citing that number (7).
  Without them the words are only AND-ed («99» may stand anywhere; 13).
- The phrase matches whole tokens: `"Galster 20"` misses «Galster 20B» and «Galster 20/23».
  Of 3 188 records citing the work, 233 were missed by the plain numbers 1–181 for this reason.
- All records citing Galster: `query="Unionstidens udmøntninger"`.
- Variants in the records: `G:31`, `Glaster 31`, `Galster 5?`, `Galster 31/34/36`,
  `Galster 42/ jfr. Ahlström…`, **`Jfr. Galster 37B` (a comparison, not the coin's number)**, and
  the work named with no number at all (the coin is not determined).

### Record fields

`objectNumber`, `nominalValues` («1 witten», also bare «hvid»), `materials`, `dimensions`
(«Vikt 1.38 g», «Diameter 26 mm»; klippings «Bredd 17 mm», «Höjd 14 mm»), `productionDates`
(«1359 – 1378», «1448 (Cirka) – 1481 (Cirka)», often none), `productionPlaces`, `creators`,
`documentation` (literature), `relatedAccession`, `alternativeNumbers`, `fieldCollectionPlaces`
(find place), `uri`, images. There is no fineness and no legend.
The images seen are CC BY 4.0, credited to the photographer.

**Datings carry no stated basis** (checked on ~530 witten records 2026-11-30,
`docs/research/luebischer_muenzfuss.md` §3.13b): usually the reign, or the literature's frame.
The museum attests the object: weight, find, literature locator.

## Candidates for our three Füße (2026-12-02)

Files in the cache submodule, **every record with its link**:

- `scripts/cache/shm/candidates/lybsk_guldgylden_nobel.json` — 2 923 candidates
- `…/lybsk_guldgylden_nobel_pool.json` — all 7 067 coins the search returned. A wider or different scope
  is cut from it with `search_shm.py --from-pool`, without a new search (a full search takes about 40 minutes).

### `tier: number` — 2 632, the Galster / Jesse number is that of a Lybsk Møntfod final

2 601 of them have an image. By Galster number (`20/23` = the museum leaves it open):

4: 576 · 31: 553 · 23: 306 · 34: 271 · 36: 243 · 5: 156 · 22: 128 · 16: 48 · 13: 43 · 20/23: 35 · 9: 33 ·
20: 32 · 8: 28 · 31/34/36: 24 · 105: 22 · 32: 12 · 10: 11 · 7/10/14/15: 10 · 153: 10 · 7: 8 · 99: 7 · 155: 6 ·
106: 6 · 8/12: 5 · 30: 5 · 7/10: 5 · 43: 4 · 19, 159, 149, 161, 95, 2: 3 each · 13/16, 18, 10/14, 157: 2 each ·
17, 6, 10/15, 155/157/160, 94, 15, 20/23/31, 177, 12, 20/21/23, 35, 150, 152, 30/33, 158, 156: 1 each ·
Jesse 339: 2 (harvested), Jesse 340a: 1.

45 of the 103 Galster numbers of our finals occur. One accession, 10252, supplies 1 258 of the coins.
Expect §9a thinning (lightest, middle, heaviest per sub-variant): about 26 groups have five or more.

### `tier: review` — 291, no number, but issuer, denomination, place and dating fit

Each was opened; weight and literature are in the file. The Fuß is NOT decided.

| Group | n | Note |
|---|---:|---|
| Hans, silver | 155 | 134 cabinet coins: skilling, hvid, søsling, of Malmø, København, Aalborg, Bergen, Nidaros, Visby |
| no issuer, «hvid» | 68 | mostly «Danmark, 1400 – 1500», Galster named without a number: undetermined, low value |
| Erik VII | 21 | |
| Christian I | 15 | |
| Christian III, Flensburg | 13 | all «Hede 23» = the Blaffert `dk-hede-c3h23`, which we keep in `seed_unsorted` |
| **gold** | 5 | below |
| Gaute Ivarsson | 5 | Nidaros |
| Christian II | 4 | 2 hvid Malmø 1513, 2 skilling Oslo |
| Flensburg / Rostock | 2 | witten fragments, «Valdemar III» |
| Landskrona 1525, Roskilde 1535, Christoffer III | 1 each | |

The gold, all cabinet coins without literature. No other gold of the gulden or nobel line was found for our issuers,
the dukes and Christian IV included:

| Object | Denomination as given | Weight | Date | Link |
|---|---|---:|---|---|
| 302226_KMK | Hans, nobel | none | 1502 | <https://samlingar.shm.se/object/F6EABA85-31C5-448E-A1E3-E6F35E6F1852> |
| 302237_KMK | Hans, rhensk gyllen | 3.26 g | none | <https://samlingar.shm.se/object/BD46A0F1-0B54-4620-ADB6-E57C9211E03B> |
| 302238_KMK | Hans, rhensk gyllen | 3.1 g, 22 mm | none | <https://samlingar.shm.se/object/8129ECFC-6ED1-425B-9049-9AB7EB064D8C> |
| 302380_KMK | Christian II, 1 nobel, Malmø | 13 g | 1516 | <https://samlingar.shm.se/object/8BBDC668-8130-4B2A-96DB-5E6FCEC19837> |
| 302381_KMK | Christian II, 1 nobel, Malmø | 16.06 g | 1516 | <https://samlingar.shm.se/object/D7088445-51CE-436A-82F2-F5E4CEC6F1AF> |

The two nobles of 1516 differ by 3 g; look at the images before either weight is used.

### What the search left out on purpose

Swedish örtug of the union kings; Christian II's skilling 1514–1523 and klippings (Galster 38–42; Galster 42 alone
418 coins); Norby's Visby coinage (about 270); gote and hvid of Visby; Christian III from 1541;
pennies before 1396; Frederik I (21 coins, Galster 55–66). They are in the pool file. Not searched at all: Lübeck, Hamburg, Wismar, Lüneburg and
the other wittens of the Wendish towns.

## From the candidates list to the seed

The nine gaps listed here on 2026-12-02 are closed (checked on 94 varied records of the list, read into a temporary
folder, not seeded). What the scripts now do, and why:

```
.venv/bin/python scripts/fetch_shm.py --candidates lybsk_guldgylden_nobel --tier review    # one process only, background
.venv/bin/python scripts/fetch_shm.py --candidates lybsk_guldgylden_nobel --limit 300      # portions; repeat to go on
.venv/bin/python scripts/parse_shm.py && .venv/bin/python scripts/maintenance/build_shm_seed.py --dry-run
```

| In the record | In the seed |
|---|---|
| «1448 (Cirka) – 1481 (Cirka)» | years 1448–1481, `year_verified: false`, `uncertainty.year` circa with the museum's text; «1481 (Cika) – 1513 (Cirka)» likewise; «1440 (?) – 1448 (?)» as `query` |
| «1448 (januari) – 1448 (september)» | year 1448; any other bracket is reported and not read |
| «G:31», «Glaster 31», «Galster 23c» | `galster: 31`, `31`, `23C`; «23c-d» / «23c/d» → the base `23` |
| «Jfr. Galster 37B» | nothing: a comparison is no reference |
| «20/23», «31/34/36», «5?», «155, 157-160» | **no index to match on**: each number is a `catalog_marks` entry, kind `unverified`, with the museum's text (`as_printed`) and, for several, all of them (`options`). The page shows «20 (?), 23 (?)», tooltip «SHM Stockholm: Galster 20/23». Once another source attests one of the options, the rest are no longer shown; a single doubted number («5?») that disagrees with the class stays shown (curator 2026-12-02). The citation keeps `cites «Galster 20/23»`. Such a coin stays in `seed_unsorted` until a decision places it. KMM's «eller» lists are not yet on this mechanism |
| `creators` with role «Myntherre» or none | `ruler` in our spelling (`_RULERS`); two issuers → no ruler, both in `uncertainty.ruler`. «Okänd» → none |
| role «Myntmästare» | `mintmaster` |
| several towns («Lund», «Næstved») | list, `mint_verified: false`, `uncertainty.mint` alternatives — SHM lists the possible mints of one coin |
| country without a town | entity from the closest country, no mint; no place at all → `_unclassified.yml` |
| «rhensk gyllen», «kopparsterling», «1/2 skilling» | Rhinsk Gylden, Kobbersterling, Søsling |
| Erik VII «3 penning», «9 penning» | Sterling, Gros: SHM uses both names on Galster 4 and Galster 16 |
| object number «302226_KMK» | id `shm-302226-kmk`, sidecar `302226_KMK.json` |
| `numberOfParts` above 1 | no weight and no diameter |
| `featuredImage` / `images` | `has_image` in the sidecar and `_parsed_index.json`; `image: true / false` on the citation, kept through merge and absorb, not rendered (curator 2026-12-02) |

**Hundreds of citations on one coin** (Galster 4: 576): absorb (`_suppress_shm_overcollection`) shows one SHM citation per
SHM weight shown after the §9a thinning, a photographed specimen first; the rest get `display: false` and stay in the data.

`galster_volume` is not written: the merger derives the scope from the ruler, as for KMM, Bruun and Numista.
The town spellings «Köpenhamn» and «Lund (Skåne)» are in the SHM builder, not in the shared mint registry: no other
source writes them.

Left to the merge, coin by coin:

- an undated coin with a Jesse number is routed as of 1400, so the Flensburg witten «Jesse 340a» (SHM 3222383) goes to
  `flensborg_medieval` with the rest of the type;
- SHM names Søren Norby as issuer of the Landskrona skilling 1525 (106014_KMK); our finals have Christian II
  (`christian_ii_supporters`);
- «Valdemar III av Danmark» (Rostock / Flensburg witten, 1330–1375) is kept as printed and reported by the builder;
- **Galster 22** (Rigsråd hvid, Malmø) — settled (curator 2026-12-02): 119 of SHM's 128 have «1448», the dating before
  Østergaard 1995; 8 have 1481–83, one none. The coin stays 1481–1483; the builder writes «1448» as `year_mark` «(!)» with
  the reason and no year of its own (`_OLD_DATINGS`). The skilling Galster 21 IS of 1448 (Stefke 1995). Size tells them
  apart: 16,5 mm against 25 mm.
- **The scale on SHM's photographs is in millimetres** (measured on two hvide: 16,0 and 15,8 mm). A diameter read from it
  is our measurement, not the museum's: none is written without the curator's word.
- Hans' hvid at Visby goes to `gotland` by its mint; Galster 141 sits in `danish_realm` by decision.

## In the pipeline — how SHM records are merged (2026-12-02)

The museum attests the piece, its weight, its number and its find. Everything else fills gaps.

| Rule | Where |
|---|---|
| SHM's dating and mint, and its doubt between two issuers, are left out of a class where another source gives them (a marked mint or year stays, shown as marked); the seeds stay whole | merger `_shm_yields` |
| an SHM record and any other record never match without a catalogue register in common, in the merger and in absorb | merger `match_pair`, `_shm_without_number` |
| a class of SHM records only, with one ruler-scoped Galster base, joins the class that has it, unless metal or denomination contradict | merger step 4d |
| its «Silver», written on every alloy, does not confirm a billon the other sources infer | merger `_shm_yields` |
| surplus citations are hidden, one per weight shown | absorb `_suppress_shm_overcollection` |
| Hede 23 (13 records) joins the type; Flensburg and «1534 – 1559» suspect «(*)», as on the KMM records of the type (curator 2026-12-03) | builder `_SUSPECT_MINTS`, `_OLD_DATINGS` |
| Galster 4 of 1.43 g (3415368): suspect «(*)» (curator 2026-12-03) | builder `_SUSPECT_WEIGHTS` |
| a record with neither image nor catalogue number: `undocumented_stub` in `data/v2/exclusions/`, a weight does not save it (curator 2026-12-03; 18 records) | `coin-exclusion` skill |
| a doubtful piece, poorly preserved, of a type other specimens document: `undocumented_stub`, see «Quality first» below (curator 2026-12-03; 201 records) | `coin-exclusion` skill |
| hvid above 5 g (3420546: 368 g, 3335685: 85 g, 3421290: 7 g): erroneous «(!)» | builder `_wrong_weight` |
| «Silver» on a kopparsterling: unverified; «Koppar» on SHM 302225 (Galster 142, assayed pieces are billon): no metal, `_DOUBTED_METAL`. SHM 3259348 (Galster 5) keeps its «Koppar»: the copper issue of the type (2026-12-13) | builder |

Result for the 2 923:

- 2 671 in Lybsk Møntfod; 1 in Galster 27 (rhinsk gylden); 13 in the blaffert Hede 23 and 6 in other `seed_unsorted`
  types (Hede 11, Galster 139, 142, 146, 164); 219 excluded as stubs;
- 7 stay on their own in `seed_unsorted`: 302366, 3442171, 3444401, 3222383, 3419597 without a number, 3408418 «30/33»
  and 3229801 «155, 157-160» with an open one (thinly documented types, legends partly legible);
- 6 worn pieces sit in `_unclassified` and are not rendered;
- the 260 without a number were read on their photos (2026-12-03): 139 merged, 116 sorted out (110 exclusions, the 6 of
  `_unclassified`), 5 stay. Wrong museum fields are marked «(!)» on the seed: «Aalborg» on 3441016 / 3441017 (legend
  MON MAL MOI ENS, Galster 31); issuer, denomination and dating of 3488351, a skilling 1554 for Gotland (Hede 11,
  struck in København, its first weight), which the museum calls a witten of Christian I;
- the 93 with an open number were read on their photos (2026-12-03): 4 joined Galster 20, 2 the copper sterling 7/10/14/15,
  85 were excluded, 2 stay;
- the 16 whose number contradicted the issuer were read on their photos by curator decision (2026-12-03): 9 joined
  Galster 23, one Galster 31, 6 worn Hammarby hvide were excluded. The wrong field is marked on the SHM seed (`catalog_marks` / `ruler_mark`, erroneous).
  Pattern to expect again: the museum's denomination, issuer and dating agree with the coin, one number or name is a slip.

### Quality first (curator 2026-12-03)

The aim is good specimens, not a home for every record. For an SHM record whose type the museum leaves open or does not
give, look at the photos and ask in this order:

1. Do other specimens document the candidate types? Count the sources and the SHM photos of each class.
2. Is this piece well enough preserved to read what separates the candidates (the king's name, the mint, the letter)?

| Type documented | Piece | Result |
|---|---|---|
| yes | readable, well preserved | merge, by curator decision |
| yes | doubtful or worn | `undocumented_stub`, even when one number is more probable |
| thinly or not at all | something legible | stays in `seed_unsorted` |
| thinly or not at all | nothing legible | `undocumented_stub` |

Never force a doubtful piece into a group. Telling the pairs apart: Galster 20 has an O as the sixth letter of the name
(CRISTOFER), 23 has none; 31 / 34 / 36 differ only by the mint name on the reverse (MAL|MOI|ENS = 31).

Iterating on the builder: delete the uncommitted SHM seeds first. A re-seed keeps old `*_verified: true` flags.

## Searching for another Fuß

1. Adapt `FUESSE`, `YEARS`, `PERSONS`, `PLACES`, `UNITS` and the rules of `to_review` in `scripts/search_shm.py`;
   take SHM's spellings from `facet`. For Hede, Schou or Jesse the number passes work the same way, but **Hede numbers
   restart with each king**: combine the phrase with `person`.
2. Run in the background: `.venv/bin/python scripts/search_shm.py --name <name>`.
3. Commit the files in the submodule, then the pointer (PLAYBOOKS PB-10), and add the counts here.
