# Session handoff

> **Read at session start, alongside `CLAUDE.md` + `docs/TODO.md` + `docs/SOURCES.md` §13-§14 + `docs/PLAYBOOKS.md`. Glance at `docs/DECISIONS.md` and the latest `docs/notes/YYYY-MM-DD.md` for rationale + recent context.**
>
> Short-term state for the next agent (or future-me) to pick up cold:
> *what was I doing, what's next, what's blocking, what's freshly
> committed but not yet pushed*. This is NOT the place for stable
> conventions (those go in `CLAUDE.md`) or long-term audit items with
> design context (those go in `docs/TODO.md`). Keep it lean — when an
> entry stops being relevant to the immediate next steps, prune it.
>
> **Maintenance discipline**: update at task / chapter boundaries, when
> direction shifts, or when you notice the gap between «what I'd want
> next session to know» and «what's recorded». A typical entry survives
> a few sessions before either being completed (delete) or promoted to
> `docs/TODO.md` (with full context).


## 2026-12-17 — Lybsk Møntfod card live in track layout; periods 0 / I source-checked (local, unpushed)

- **Shipped:** two-track Grundwerte card (`6508000`), card + periods 0 / I carried from the draft (`fad0580`), source re-check corrections (`3848c99`), Ribe Witten tooltip + Jesse no. 692 «nach 1396» (`b16397e`). Carry scratch (`tracks_uk.json` + `tr_*.json` + `assemble.py`) lives in the session scratchpad only — the YAML is now the source of truth; edit `fuesse.yml` / `denmark.yml` directly.
- **Open (curator):** the 1410 Witten row (200 / 12 Lot) never reached the card; 7 carried pool keys are cited nowhere (list in `docs/research/luebischer_muenzfuss_plan.md` log 2026-12-17); the Skærv year tooltip (`attributions/danish_realm.yml`) paraphrases Moesgaard without «sandsynligvis»; earlier list still pending — Heljeback self-contradictions (⚠ in dossier), KMM 418676 head form, Moesgaard page → requests register, Koppmann «dictis» image, Stefke / Kilder 711 co-cites.

## 2026-12-14 — requests to institutions in one register (local, unpushed)

- **`docs/requests/README.md`**: 40 items at archives and museums and 19 paper works, gathered from the dossiers; letters drafted for AHL Lübeck
  (Huk 1386–88, mint books, 1370 agreement), Nationalmuseet and ULB Halle. **Waits on the curator:** sending them; then set the status there.

## 2026-12-13 — weighed KMM pieces, Erik VII – Christian I (merged into main `82fc4bc`, unpushed)

- **Done.** The KMM search was enumerated for coins with a weight and a type number; 1874 object pages read. Added:
  14 photographed pieces of Galster 4, 5, 7, 9, 11, 14–16, 23, and before them 16 others (Galster 6, 18, 19, 22, 42,
  85, 93, 105, 143). New on a weight reading: `misprint` (SOURCES §13.32, `reading-marker` skill).
- **Left out on purpose** (curator saw the list): 356132, 371065 (worn flat); 13 without a photo — 130742, 131780,
  158220, 368000, 394509, 395278, 656021, 659590, 660157, 660158, 733116, 872030, 872033; the gold off-strike 264811.
- **Then** the 624 weighed or numbered pages without a matching ruler name were read (almost all foreign): 6 photographed
  pieces added — 91364 (Galster 20), 175324 (16), 176124 and 264817 (13), 177886 (11), 66600 (10). Not added: 91365 (no
  photo), 855410 (looks like the same coin as 66600), 257145 (lion bracteate, type not found in our sources), the Visby
  hvide 139329, 420674, 490772. The six later pieces were added on 2026-12-13: 157965, 157966,
  651644, 853381 in their Hede rows; 104375 and 784784 in `seed_unsorted` (784784: KMM dates it 1546 but numbers it
  Hede 21C, the undated variety; its reverse photo did not load).
- **Known gap:** the builder takes no ruler from a web-only page, so a KMM span equal to the reign is not recognised as
  one; 91364 therefore carries a `year_demote`.
- **Not covered:** Christian I pieces dated by unusual years; «hulpenning» (84 532 hits, cannot be paged).

## 2026-12-09 — museum-digital harvester (branch `claude/awesome-snyder-3343a1`, unpushed)

- **New source** museum-digital (`global.museum-digital.org`, public JSON API, CC BY-NC-SA): `fetch_museum_digital.py`
  → `parse_museum_digital.py` → `maintenance/build_museum_digital_seed.py`; SOURCES §8.5, HARVEST_GUIDE playbook.
  Add an object = id into `OBJECTS` (or `--id`), parse, seed, merge + absorb its entity.
- **First object** 1524787 (HAUM Braunschweig 325/17, Leschhorn 2015 no. 957) merged automatically into the Flensborg
  Jesse 339 witten class `c-9ed6691b`: 1,26 g and 19 mm labelled «HAUM Braunschweig 325/17», «1379 [circa]» as a
  hedged year (the class keeps its curated 1350–1381), «Leschhorn# 957» in `others`. verify_reflow 0 losses.
- **Not ours:** `scripts/cache/museum_digital/haum_lueneburg/` (Lüneburg wittens 6777–6779, another session's extract).

## 2026-12-08 — Jesse 1928 / Hauberg 1886 / Galster 1942 / KMM merges (branch `claude/zen-bose-d4a4e6`, unpushed)

- **Shipped:** `8dad9fa` (curator-approved merges: danish_realm G3/5/8-12/11/16/19/20/21/22/23, Flensborg Jesse
  339/340/371/427, Ribe witten; danish_realm 1248 → 1233, flensborg 20 → 5, ribe 3 → 1) and `575f132` (G18 merge +
  writer fix: sources-imply-mint no longer promotes a mint the builder recorded in `uncertainty.mint`;
  `_fresh_source_hedged` also accepts `inferred`). verify_reflow 0 losses both times.
- **Hauberg interregnum hvid** sits in G22 with `year_demote` + a `year_mark` (erroneous), so G22 stays 1481-1483.
- **Later the same day:** KMM 408018 kept despite the stub rule (`_STUB_KEEP` in build_kmk_seed, joins Jesse 340;
  `1435306`); Lindahl FL 32 added to the Lindahl builder and, with Hauberg s. 163 «Uden Angivelse af Myntsted»,
  merged into Galster 9 (`5501642`); Hauberg Fig. 9 cited s. 162–163 (`b3da267`).
- **FL 32 mint resolved 2026-12-08 (curator): Lund** — flower on Hauberg's Fig. 9 and on the Holgersen specimen, against Hauberg's «∗» legend line / s. 166 and Lindahl's ★; stays in Galster 9. Galster 1966 «Næstved Mønt» is in the cache
  (`danskmoent/galster/nestved.htm`) and does not discuss it. KMM 406991 (also
  Jesse 340, no image) stays dropped by the stub rule (curator 2026-12-08).
- **Not pushed:** branch `claude/zen-bose-d4a4e6` has no upstream; all of the above is local.
- **Worktree note:** `.venv` here is a symlink to the main checkout's (the hook needs PyYAML); `scripts/cache` is not
  initialised in this worktree — read the cache from the main checkout.

## 2026-12-02 — SHM Stockholm: source added, candidates listed

- **Shipped:** SHM as a source (`474eca1`, two Jesse 339 wittens) and the candidate search for Lybsk Møntfod /
  Guldgyldenfod / Nobelfod: 2 632 coins by Galster / Jesse number, 291 to review (5 of them gold). All links in
  `scripts/cache/shm/candidates/`. How to work with the resource: `docs/SHM_HARVEST.md`.
- **Numbers a source leaves open** («Galster 20/23», «5?»): `catalog_marks` kind `unverified` with `as_printed` /
  `options`, shown «(?)», never matched on; the other options go once one is attested, a single doubted number stays
  (`seed_merge.query_settled`). Only SHM writes them; KMM's «eller» lists could follow (changes existing coins).
- **All 2 923 harvested and run through the pipeline:** 2 671 in Lybsk Møntfod, 219 excluded as stubs, 20 in other
  types (13 of them the blaffert Hede 23), 7 on their own in `seed_unsorted`, 6 in `_unclassified`. Merge rules: `docs/SHM_HARVEST.md` «In the pipeline».
- **Open numbers done (curator 2026-12-03):** of 93, 6 merged, 85 excluded, 2 stay. Of the 16 with number and issuer in
  conflict, 10 merged (wrong field marked «(!)»), 6 excluded. Criterion: `docs/SHM_HARVEST.md` «Quality first».
- **The 260 without a number done (curator 2026-12-03):** 139 merged, 116 sorted out, 5 stay. The SHM set is finished.
- **Re-flow note:** after a cross-entity relocation run absorb twice: the carry gap-fills `year_is_reign_span` from the
  relocated final, the second run clears it (Galster 159).
- **Galster 80** (Landskrona 1525): ruler now Søren Norby, issuer still `christian_ii_supporters` (curator 2026-12-03).
- **Hede 23** stays with Christian II (?) / Malmø; the documents of 1544 and 1547 are in the Flensburg tooltip (curator
  2026-12-03). The Veinge hoard (135 coins, closes 1562+) does not decide it: `christian_iii_danish_coinage_1534_1572.md`, ⚠ c3h23.
- **Offered:** harvest the other 85 Veinge coins (Galster 39, 57, 63; Hede 6, 11), outside the three Füße searched so far.

## 2026-12-01 — Slavic weighed silver / grivna research (local, unpushed)

- **New dossier** `docs/research/slavic_grivna_weighed_silver.md` (index row added): West Slavs, Poland / Bohemia,
  Rus', South Slavs (no grivna unit), Hungary (no grivna; *pénz* the Slavic loan), Scandinavian comparison,
  non-Slavic fixed-weight ingots / rods. Built from seven web passes; many figures are (B) relayed or (W)
  Wikipedia-sourced — re-read before any citation. Open: Q1–Q10 in its §10.
- **Sibling** `slawischer_fuss_mecklenburg_witten.md` extended: Schöttgen MS «De re monetali Pomeranorum» =
  ULB Halle Pon. Hist. 4° 24 (III), not digitised; Kalliope DE-611-HS-3299295 (41 Bl.); Schultze MsCat 2
  S. 295 «an Hist 24 Q₃» (Stargard history entered as «Hist 10 Q», ⚠ vs 4° 8). Scan-order cost estimate given
  in chat (≈ 140–245 €, ULB Entgeltverzeichnis 2023); the curator decides whether to write to ULB.
- **Offered, not done:** add the open PDFs to the corpus (Hårdh 2016, Shtalenkow 2019, Leimus 2013/2015,
  Wachowski 2002, Paszkiewicz 2008, Edvinsson 2010, Mäkeler 2005) — wait for the curator's yes.
- `~/Downloads/1688812849.pdf` = MsCat 2 (625 MB), downloaded by the curator.

## 2026-11-26 — source collection, period 1558–1700 (local, unpushed)

- **In the corpus now:** Hirsch, Münz-Archiv Theil 1–9 complete; Corpus Constitutionum Regio-Holsaticarum
  Bd 1–3 + Repertorium (`ccrh-*`, MDZ OCR; PDFs in the research library, backed up) and its Nebenband
  (`corpus-statutorum-provincialium-holsatiae-1750`). State per work: `docs/research/instruments/SOURCE_LOCATIONS.md` §2.
- **MDZ OCR API** (`api.digitale-sammlungen.de/ocr/<bsb>/<n>`) is rate-limited (429, limit 5001); it refills
  within hours, not once a day. 14 CCRH pages are still missing from the text (noted in each record's `ocr`).
- **Corpus Statutorum Slesvicensium** Bd 1, 2, 3/1, 3/2 in the corpus (`css-*`, MDZ OCR; PDFs in the library as
  served, cover sheet = pdf 1, backed up). It holds no coin ordinance (its own Sachregister «Münze» checked) —
  see the row in SOURCE_LOCATIONS §2.
- **Wilcke II (1924) scan** found at Danskernes Historie Online and in the corpus as `wilcke-1924-scan` (printed pages mapped; the danskmoent HTML `wilcke-1924` stays). First use: Ulfeldt's order of 14 Jan 1648 quoted at s. 101 — register row and `1643_muentzordnung_christiania.md` §3 amended; the order was never printed (R. A. copy). Wilcke V (1930) is print-only at DHO — still no scan. §2 rows 1660–1699 re-searched: no new texts; next is §3 (1700–1848).
- **Sammlung der … gemeinschaftlichen Verordnungen (1773)** found at SUB Hamburg; selected pages (724 of 1365
  scans, own tesseract OCR) in the corpus as `sammlung-gemeinschaftlichen-verordnungen-1773`, originals as three
  JPEG bundles in the library. It prints the four edicts for the duchies 1620–1623 and ten more coin acts
  1616–1673. **All fourteen read**: `docs/research/sammlung_1773_muenzsachen.md` (image / OCR level marked per
  statement); register rows amended, five added. Open ⚠: 1619 day (2 / 12 Oct in the print itself), issuer of
  25 Oct 1622, «Reichsthaler in specie» vs Wilcke's Kurantdaler on 12 Aug 1629. The 1620 dossier now carries the Designatio table (≈ 26 ℳ l. the
  pound, computed) and D10: the 25 Oct 1622 mandate is a joint act in the print (images). **Not done:** refs_pool keys, the [ocr] lines read on the images.
  Kancelliets Brevbøger 1648: the king's letter of 3 Jan 1648 on 2 ß / 1 ß is not in the register.
- **Next in the period:** ordinances 1660–1699, Myndt-Ordning 1671 (Norges Bank page), Wilcke II scan;
  the 1620–1623 edicts for the duchies were not seen in CCRH Bd 1 (Repertorium «Münze» read in OCR only).
- `~/Downloads/bsb105092*.pdf` (the unreduced MDZ downloads, 2.5 GB) — delete only on the curator's word.

## 2026-11-25 — research originals moved out of munzfuss-harvest (local main unpushed)

- **Shipped (plan `docs/plans/research_library_split.md`, all 8 steps ✅):** PDFs, ALTO and rigsarkivet
  scans now live in `~/munzfuss-library` (396 records, 17.39 GB), manifest `scripts/cache/_library_manifest.yml`,
  every record backed up as a release asset in the private repo `munzfuss/munzfuss-library` (digests verified).
  Tool `scripts/library/library.py` (add / backup / fetch / verify / status / path); readers via
  `scripts/lib/originals.py`; fetchers register with `library.register()`; harvest `.githooks/pre-commit`
  refuses originals (run `scripts/install_hooks.sh` per clone).
- **munzfuss-harvest history rewritten and force-pushed** (main `723a4936a`, pack 12.63 GiB → 202 MiB; merged
  `feat/v2-pipeline` deleted). Old history: local mirror `~/munzfuss-harvest-archive-2026-11-25.git` (13 GB) —
  delete only on the curator's word. GitHub still reports 13 GB until its own GC (or a Support request).
- **Unpushed:** superproject `main` has the migration commits (code, docs, pointer bumps); the harvest
  submodule's README commit `bd964d9b1` is local too. Push both on «пуш» (submodule first).
- **Open, unrelated to the migration:** `scripts/kb/eval_set_b.yml` case 14 gives GOLD ERROR — its refs_pool key
  `holst-norges-mynter-hamar-ingen-mynt` was removed in 935545d (2026-10-27).

## 2026-11-24 — focused-euclid merged into blissful-kirch; Bruun page test fixed (local, unpushed)

- **Shipped:** 95452de merges claude/focused-euclid-55f15c (f241e8e, the two entries below) into this branch.
  Conflicts only in generated files (class_registry, seed_unified, finals danish_realm / danish_norway); taken
  from this branch, then a full merger + absorb with the merged seeds / decisions / code, so the Hede-base rule
  (D57) and the child's Numista / ucoin / Krause / Rendsborg / Bremen rules all apply. Seed-keyed diff against
  both parents: no seed vanished, no final lost sources; verify_reflow vs HEAD and vs f241e8e clean. The child
  branch and its worktree are deleted.
- **Shipped:** 8c471f4 — the KM 76 suspect-mark reason on the Bruun seed cited Bruun Part II lot 14063 by PDF
  page 219 (printed 193); healed with heal_bruun_printed_pages.py. Full unittest suite now OK (2102).
- **Done (eb3210f, curator «Так, усі три»):** the three shells below folded as `_recorded_removals` kind: shell;
  Hede 124 and Hede 44 now render once. Still open: the Fuß of c-5e81b057 (Hede 124, 9_thaler II by automatic
  placement; Hede gives «Marken fin udbragt til 10,076 daler») and the Hede 44 Note on c-1d4f183a, which gives the
  legend without «SCHLESW.HOLST.» (Hede prints it with). Was: three superseded shells in royal_holstein that absorb
  kept («KEPT because they carry curation», monotonic guard) — each a self-only class whose seed lives in another
  final, so the coin rendered twice. Present on `main` too (not from this merge):
  - c-ff5dd463 Hede 124, 3 Skilling Lybsk 1680, 9_25_thaler I — real class c-5e81b057 «1⁄16 Thaler», 9_thaler II
    (its own note says «у 9¼-Fuß»); both rows render.
  - c-ab298d00 Hede 44, 1/24 Speciedaler 1787–1801, 9_25_thaler II — real class c-1d4f183a, 9_25_thaler III;
    both render on the 9_25_thaler page.
  - c-92d54f70 Numista 41864 Plön Thaler 1761, seed_unsorted (not rendered) — real final km-28-fr-karl-plon-1761
    in norburg_plon_duchy.
  Fix is `_recorded_removals.yml` `kind: shell` per shell, after the curator settles the Fuß / phase of the real
  class and whether the shells' notes move.
- **Shipped (open-items pass, curator 2026-11-24):** c7af495 + ccbca88 — stale «Kopenhagen» (V1 ucoin default,
  kept by self-union) dropped from seven Frederiksborg finals: Hede 24, 27, 28, 29, 121, 122, 123 (recorded
  field removals). 42c5e3e — ½ Krone 1624 (Hede 126 = KM 94, not an over-merge; Hede 128 = KM 95) — ucoin's
  Frederiksborg marked suspect «(*)», class mint København. Decided with no change: kmk-276003 / kmk-276004 stay
  in Hede 79 (weights 1,21 / 1,30 g like their FP 4227 siblings with valid 79A years; only the printed «79A» for
  1618 is off); Bruun IV lot 17215 «Schou-5» stays unmarked (danskmoent's Zinck list also gives 8B Schou 5);
  Hede 5 Dav (EC III 1295) is consistent across all sources.
- **Still open:** Hede 140 kind; the .812 Glückstadt 1/16 fractions in 9_thaler II (incl. Hede 124); KM 55 nominal;
  marker.km_sh wording; Hede 44 Note legend (waits for the curator's Note pass).
- **Push order:** harvest cache commits up to e9912b1bb first, then this branch.

## 2026-11-24 — Rendsborg routing (B) and Numista «Denmark» KMs on S-H entities (A) (same branch, local, unpushed)

- **Shipped:** d2cd5c5 + 617563b (B: NGC / NumisMaster Rendsborg records route to royal_holstein, no final change);
  A: Numista issuer «Denmark» on an S-H-group entity → `{dk: …}`, mint Rendsburg → `{hgr: …}` (68 seeds), with
  three curator-approved group additions it surfaced — KM 701 (Hede 4), KM 651 (Hede 13, the 2026-06-28 «KM 651 =
  S-H volume» reading corrected in the group reason), KM 661 (Hede 36 merge for ucoin 79557). Detail:
  `docs/plans/km_numista_denmark_and_hgr_routing.md` §«A — DONE».
- **Follow-up done the same day:** ucoin `period` → Krause section (86 seeds); Bruun left as printed (Altona lots mix
  volumes); fragments joined — Hede 36 (NGC 1050288, KMM 78473), Hede 29 (Bruun 8045), Hede 5 (NumisMaster 65971 +
  NGC 1050443, NumisMaster's «Copenhagen» marked suspect).
- **Then:** 0419216 Glückstadt 1/8 Speciedaler 1665 (KM 55) — two finals in two Fuße become one, 9_25_thaler I
  scheide (classification decision on Hede 151); merger/absorb keep a KM volume a member names (1197 finals change
  shape only, values identical) — the false «inferred» tooltip is gone from 312 rows; 6 genuinely inferred remain
  (Norway 250 / 243, Rantzau 1 / 2, Schpin 130 — all verified).
- **Also 2026-11-24:** Numista issuer decides over mint for Plön, Gottorp, Bremen, Lauenburg (a coin struck at another
  state's mint belongs to the issuer — curator); Plön Thaler 1761 / Ducat 1760 and Gottorp Thaler 1673 joined their
  finals; Bremen 2 Mark 1904 moved from hanseatic_hamburg to hanseatic_bremen, and the German Empire page now consumes
  hanseatic_bremen 1871-1914 (Bremen has no state page); six Bremen medals excluded as exonumia.
- **Bremen city (2026-11-24):** location `bremen` created, listed `unpublished` in the munzfuss profile (validated,
  not rendered — publish by removing the id); ucoin's 104 city coins moved off the archbishopric page into
  hanseatic_bremen (66 joined Numista classes), KM register de-hb. KM tooltips now say «розділ» / Abschnitt /
  section for Krause Denmark / Norway / Schleswig-Holstein. Separate German-entity Krause registers NOT added:
  no cross-section merges measured, and ucoin's «Duchy of Brunswick-Lüneburg» is ambiguous (Calenberg / Celle).
- **Open:** the merged KM 55 row shows nominal «⅛ Thaler» (Numista) where Hede has «6 Skilling Lybsk», coin «VIII
  EINEN REICHS DALER»; five .812 fractions (1/16 Speciedaler 1658-1680) sit in 9_thaler II by the 2026-05-29
  automatic placement, which that phase's text does not cover; Plön Thaler 1761 (c-92d54f70, KM 28 PLOEN) routed to
  royal_holstein (seed_unsorted); marker.km_sh wording.

## 2026-11-23 — Numista builder fixes + Krause S-H section registers (branch claude/focused-euclid-55f15c on top of blissful-kirch, local, unpushed)

- **Shipped:** a24acea Numista Hede «C4 80.C» → «80C» (+ seed_merge `_drop_prefixed_superseded`) and a single bare KM
  in the issuer's country volume (Norway ↔ Denmark only); 22a7978 data; 29bdc05 catalog hold on Numista 100478
  dropped (builder gives `{nor: 230}`); 71f8930 V1 «KM-DK# 6» off the Rendsburg 12 Skilling final; dd1986b
  per-section KM registers for Krause's S-H sections (hgr, gott, sond, ploen, norb, gluecksb, rantz, schpin beside
  sh / glu; named sections that differ never match, bare meets any section of group «sh»); data commit after it
  (928 seeds, NGC Rendsborg 1051167 / 1051168 / 1050478 into Hede 62 / 60 / 61, km-8-fr-iv-1718 released as an
  empty duplicate, five KMM stub citations off Hede 62).
- **Open (curator):** 39 royal_holstein Numista records under issuer «Denmark» with Denmark-volume KMs (603–757),
  still read as sh; German-entity Krause sections (Brunswick lines, Hesse-Cassel, Oldenburg, Bremen) not split —
  only Numista issuer names seen, verify against NGC first; HGR records still routed danish_realm (NGC) /
  gottorp_duchy (NumisMaster) though the curator's 2026-07-29 ruling makes them royal_holstein; marker.km_sh
  still says «volume Schleswig-Holstein» though sh is now Krause's SCHLESWIG-HOLSTEIN section.
- **Seen, not done:** 14 665 hidden citations of scope-dropped KMM stubs on 433 finals of not-yet-rebuilt Fuße
  (class B1, removed by the per-Fuß rebuild); full Numista re-seed drift (308265 km 287, 40843 sieg 6, 427643
  hede 2, mint_verified flips) unexplained; «KM-FR#68» in Bruun `others` on the Portugaløser Hede 9.

## 2026-11-23 — Hede-base review groups 1-9 done, absorb departed-member purge (branch claude/blissful-kirch-7b7be3, local, unpushed)

- **Shipped:** de27b64 absorb stale purge takes every member of a vanished class (+ volume-keyed catalogue
  decontamination); 460797d kmm-triage reads the KMM cache through `lib.paths` (it read the empty worktree
  submodule). Data, one commit per group of `output/review/hede_base_groups.html` (regenerated by
  `output/review/hb_capture2.py` + `hb_table.py`; now 0 groups): 465f9cc / 7a42cfb F3 Hede 132-140 split by KM;
  1b2a7cd Hede 134 KMM classes; e3cd4b3 Hede 80 (seven classes, KM 29.1 / 39 / A40 / 29.2); 470a0ed Hede 79 (V1 shell
  km-16-1 dropped, `kind: shell`); 4b61b0b KMM KP 1715.52 excluded (images: Cnut Pointed Helmet penny, not Hede 28);
  ac57a98 Hede 28 Balle KMM; b1db582 Bruun IV lot 17204 = 1 Rigsdaler Hede 8A (KM-759 / Hede-9 / Sieg-12 marked (!),
  joins the Hede 8 cross-entity coin), KM 759 into Hede 9 (host c-58c91255 nominal fixed by hand, phase I by
  assignment); 8688df3 Hede 5 Rejsedaler: three finals across danish_realm / danish_norway into danish_realm,
  Numista 100478 km → nor 230 under a catalog hold; b807971 KMM FP 8026.1 (clipped Krone fragment) excluded;
  5c8cd41 Bruun V lot 14097 into Hede 110 (Sieg 56.1 = Sieg 2018 numbering, 63 = older).
- **Hede-base rule ON by default** (14089ae, V2_DECISIONS D57; `HEDE_BASE=0` for a comparison run). Before it:
  3a1c581 named the members only absorb's self-union held (Hede 126 + KM 178, Hede 148 + KMM FP 1466.24/.25) and
  excluded KMM KP 1656.2003. The default-on re-flow joined 254 groups with 0 losses; the review report stays at 0.
- **Harvest cache:** e9912b1bb (368 KMM raadata pages, Hede 134) on top of fcb5adfee, pointer 3867996 — push the
  cache commits before the branch.
- **Seen, not done:** Hede 140 kind (set during the Fuß review); `dk-numista-307035` hede «C4 80.C» (parser);
  `c-209ba326` (Hede 28) stale mint «Kopenhagen» + two stale KMM URLs — 9_thaler self-union until rebuilt;
  Bruun IV lot 17215 Altona Hede 8B with Schou-5 (Hede gives 4); kmk-276003 / 276004 (Hede 79A, 1618, no image)
  are analogues of the excluded FP 4227.14 / .15; Numista builder files Norway-section bare KM in the Danish volume
  (only Hede 5 fixed, by hold); Dav on Hede 5 now «EC III 1295».

## 2026-11-17 — Hede index stubs for page-less rows, N14A split, merger nominal flaw (branch claude/hede-index-only-rows-a7ba47, local, unpushed)

- **Shipped on the branch (not merged into main):** 3e0f6bb Hede index stubs for page-less Norge rows; 61d642f
  parser drops a Hede number only the page title carries (`_drop_spurious_title_numbers`); 5a871c8 CLAUDE.md:
  where errata / marks go and what must run after each; 07262ae Hede 90 = Sieg 17 (copied Sieg 16 / Schou 11-17
  marked (!)), KMM 137639 into Hede 86; 9521bb7 Norway: 2 Speciedaler 1665 cluster (KM 75 = Hede 54, KM 76 = Hede 58,
  Bruun 14063 «KM 76» marked (*)), Hede 26B / 28, 59, N6 = KM 16, N14A (2 Dukat) split from Hede 14 (3 Dukat) and
  from KM 137 by no_merges. Cache submodule commits 301ad1eb2 / e2a6980dd are local only — reconcile with the Bruun
  parser session (branch of `bruun-parser-read-every`) before pushing either.
- **Open — merger nominal flaw (curator: «поки ні», 2026-11-17):** `match_pair` treats a shared Hede base with a
  differing sub-letter (14 / 14A) as type-level catalogue agreement and demotes a nominal conflict (2 vs 3 Dukat)
  to advisory — against §9.4 (a denomination difference overrides a shared base). Until fixed, such pairs need a
  manual no_merges. Fix to propose: only an identical full index may demote a nominal conflict; measure on all
  entities by seed id before committing.
- **Settled 2026-11-17 (aae3462):** Hede 90 joins KM 34 (1 Hvid 1607); Hede 30 / 25 off-strike index stubs excluded;
  Hede Norge 1 (Hede/Aagaard: «formentlig» a gold afslag) stays as the KM 61 1 Dukat 1660 class — the conflict with
  Bruun («the first Norwegian Ducat ever») is for the coin's Note when Notes are reworked.

## 2026-11-17 — Bruun: every printed catalogue reference, country volumes, Aagaard Kristianstad (branch `claude/bruun-all-catalogues-2deacb`, unpushed)

- **Shipped (worktree branch, 47131f7 … 4d2d078):** Bruun lot parser reads every printed reference
  (letter-prefixed Dav / Aagaard / FP, Becker, Bergsøe, Ramus, Stenersen …; second values in
  `refs_more`), re-flow with 8 recorded truncation / stale-value removals; «(!)» on Aagaard 8S-1 of
  `dk-bruun-6873` (Aagaard 2017 gives that 2 Skilling no die); country volumes for KM / Sieg / Fr
  (V2_DECISIONS D55); unread citations kept verbatim in `catalog_unresolved` (D56); Lion Taler 1608
  cross-entity merge (Krause lists it under KM# 4 in both the Norway and the Denmark section);
  Krause year 1670 on the Norwegian 2 Ducat KM A119 marked erroneous (Bruun twice).
- **Corpus:** `aagaard-2017-kristianstad` (Numismatisk Rapport 132, split from spreads; printed = pdf
  over 5–31). Aagaard's 1M-1 / 8S-1 / 2S-1 are DIE numbers, not types.
- **Harvest cache:** commits b8b7e12d2, 047caa6fd, 209de8761, 5ac007336 sit on branch
  `claude/bruun-all-catalogues` of the main checkout's cache repo — not on harvest main / GitHub.
  Merge and push them together with the worktree branch, or the pointers dangle.
- **Open for the curator:** Sieg 3 on `dk-hede-f5h36a–c` (Danish-volume Hede page, Norwegian entity —
  which Sieg volume?); «AH» / «F» in Bruun (Harck? Friedberg?); `dk-bruun-10866` (2 Skilling 1788 on
  8 Skilling) carries the regular issue's numbers per Bruun — risk of a later merge; Hede 80A vs 80B for
  the undated Speciedaler (Bruun «Hede-80B (mistakenly listed as 80A)»); how to file the 150
  `catalog_unresolved` pieces.
- **Unrelated, seen:** ten kmk-* members in `_cross_entity.yml` no longer exist in any seed (merger skips).

## 2026-11-14 / 16 — Sieg editions, crowned-C Blaffert, Erik VII datings, Moesgaard 2008 (local, unpushed)

- **Shipped:** 89e0eb4 / 2b8eeec (SOURCES §13.12: Bruun cites Sieg 2018; per-type re-check — Bruun =
  2001 table + 1 only for 2001 numbers 29–44, middle range irregular, danskmoent Hede pages collide,
  Numista mixes old / 2001 / 2018 numbering); 16cae88 (Hede builder: an undated coin takes the reign of
  the king its page names, «(?)» → hedged ruler; year scope is an overlap test); 883c9f9 (Hede Chr III 23
  crowned-C Blaffert → Christian II (?) 1513–1523, KMM datings demoted + (*) year marks; Kobbersterling
  G 7/10/14/15 attribution: Galster c. 1422 + Hedin / Moesgaard 2005 c. 1420–30/35 in the tooltip);
  81f5336, a203543 (FUSS_REVIEW_FINDINGS rows; Lübischer dossier note); tests for the base-tier rule and the
  Hede mint-list line (this commit).
- **Final ruler is foundation-immutable:** the Blaffert's `ruler` and year in final were set by hand
  (`yaml_io.edit_coin_field`; NB it wrote `year_ranges` flat — fixed by hand). Auto reign-span demote (1c)
  also demotes a Hede seed whose year IS its ruler's reign, so a curator `year_demote` on the other
  members alone is not enough: put `year_mark` on them so the unmarked seed wins the all-muted fallback.
- **Moesgaard 2008 found:** danskmoent artikler/c3jcm.htm (454 challenge, browser only). Its Tabel 1 gives
  striking periods (2 ß 1536 «efterår 1537 (?)-1540», 1 ß 1536 «… -1538/1539», 4 ß 1535 to 1539/40).
  Extract with the tables transcribed sits in the session scratchpad only — not cached (the worktree has no
  submodule and the hook blocks writing the main checkout's cache). Cache it + `_corpus.yml` record from a
  checkout with the submodule.
- **Base-tier review page** rebuilt 2026-11-16 against 330bfd5^ with current seeds
  (`output/review/base_unions_now.py` → `base_review.py`): 107 unions, 31 splits. The old page predated the
  Numista refresh (the Hede 11 «split» in it no longer exists).
- **Open:** N#325285 is retired — Numista redirects it to N#119248, which now carries the merged type
  (1 Rigsdaler Courant 1788 Altona, 23,6 g, KM 260 / 645, Hede 25, Sieg 26); our 119248 cache is the May HTML
  harvest (28,89 g, a Speciedaler weight) and its seed sits alone in danish_norway seed_unsorted. Needs:
  refresh N#119248 into the cache, re-seed Numista, cross-entity merge into the Hede 25 group
  (`_cross_entity.yml`, royal_holstein) — curator call. kmk-367560 (24 Skilling 1750, no index) is a separate
  unified class but the final dk-tid-90640 still composes it; a formal merge would rest on no catalogue key.
  Sieg 2018 Christian VII pages (book, sold out). Galster 155 / 158 mint (Trondhjem vs Oslo).


## 2026-11-13 — Numista refresh, Hede joint mints, base-tier re-flow (local, unpushed)

- **Shipped (3003361, 6aad28c, 330bfd5, 8370134; cache fc4ffc3, cache unpushed too):**
  - 543 stale Danish-crown Numista types re-fetched (`refresh_numista_types.py`, log
    `numista/refresh/2026-11-12/_log.jsonl`); references unioned, weights follow Numista's
    one-decimal figures (rounded / truncated logged). N#148219 drops KM 606 (CONFIRMED_ABSENT).
  - Hede 9, 14, 17–23, 38 single classes in royal_holstein (Hede parser reads the mint-list line).
  - Base-tier rule in the merger (Hede / Galster / scoped KM base = one coin). Curator calls of
    2026-11-13 on the re-flow losses: Hede Norge 68 = KM 32.1/32.2, Hede Norge 8A joins 8B class,
    KMM 635269–635276 → Hede 99, Galster 95a/95b one coin, KMM 279183/4 → Hede 22.
- **Lesson:** repeated merger `--apply` runs pollute `class_registry` (merge/split chains) and
  absorb writes churned ids into `classification_decisions::promoted_near_peers`. Before the final
  re-flow, `git checkout -- data/v2/class_registry data/v2/classification_decisions data/v2/final`
  and run the merger ONCE; that removed 7 of 14 apparent losses.
- **Open:** curator review of `output/review/base_tier_review.html` (base-tier unions/splits now
  committed). The other items moved to the 2026-11-14 / 16 entry above.


## 2026-11-10 — A43 / B43, Hede 112 / 113 split, Dav marks, Bruun off-metal headline (local, unpushed)

- **Shipped (main b02f55e..0bdbd0a, cache 4c782ff9c; main 6 ahead of origin at 0bdbd0a):**
  - NGC «Glückstadt 4 Mark Danske KM A43 / B43» → Hede 153 (A43 = 153B, B43 = 153A), `_cross_entity.yml`
    royal_holstein entry (a1801d1); km-223 lost them.
  - Hede 112 and 113 kept apart (curator: «112 і 113 не склеювати»). KM 272 = Hede 112A (tv / tv, G K at the
    sides), KM 273.1 = 112B — an earlier reason text had it reversed, corrected publicly in 7d88595 (tv =
    counterclockwise, checked on Zinck images). 32 KMM tag records → Hede 113 with pairwise no_merges against
    the KM 272 / 273.1 records. KM 285 (NumisMaster 65293, Numista 180706, ucoin 99165, NGC 1049964) joins
    Hede 113 as 113C (0bdbd0a); its seed_unsorted final with a Numista design note is gone (note never
    rendered). Hede 112C (single source, hede-112a-fr-iii-1666) stays — curator «не виключаємо».
  - Bruun prints its own collection number in the Dav slot on lots 11193 / 11231 / 12046 → catalog_marks
    `dav` erroneous on dk-bruun-6505 / 5371 / 9319; `apply_catalog_marks` now resolves a register alias
    (`dav` mark removes a `davenport` key, 441ff2e + test_catalog_mark_register_alias).
  - Bruun parser: «Off-Metal» in a lot's headline alone excludes it (OFF_METAL_TITLE_RE, f9c11e3; lot 11269);
    Bruun 7376 (gold 2 Skilling 1711, Hede 44A) excluded off_strike (652465d).
  - Stale KMM 149338 citation dropped from km-161-fr-iii-1648 (f6e8218). Tests: Bruun bare-Pn and KMK
    joint-mint tests fixed (b02f55e, b802487).
  - Correction of the 2026-11-09 item 2: the KM A224 ↔ Hede 95 no_merges are NOT inert — a plain exclusion
    removes the whole class its seed lands in, the no_merges keep Hede 95 out of it. Keep them.
- **Measured, not acted on (item «Hede-base rule»):** HEDE_BASE=1 dry-run joins 294 groups / 762 classes with
  15 refusals (type Е gold-from-silver-dies: Hede 98, 99, 100A, 61, 62, 68, 72, 44A, Oldenburg 4B, Holstein
  156; curator no_merges: Norge 8A–D, 9A / 9B, Hede 12A / 12B, F2 7A–G, C5 69A / 69B). Awaits the curator:
  review the 294 groups, and whether to add an «exclude only the conflicting class» mode.
- **Closed:** legacy Bruun fields `bruun_part` / `bruun_lot_no` / `bruun_page` are read by nothing (render and
  builder use only `bruun_collection_id`) — the old item is obsolete; optional cleanup only if the curator asks.
- **Later the same day (81ad322..aff24da):** Hede-base rule skips a class holding ANY excluded seed (was
  `all`, 81ad322; refusals 15 → 11, all metal refusals of already-excluded off-strikes gone). KM 253 records
  (NGC 1056661, NumisMaster 138061) + danskmoent f3hej → Hede 72 gold class (Bruun 6436); the three 5 Dukat
  1665 gold types pinned apart (68A FC H / 72 GK arms / 107A GK crown) with merges + pairwise no_merges; the
  68A foundation catalog reset by hand (90d93a2). Excluded as off-strikes: Hede 61 4 Dukat, 62B, 68A, Oldenburg
  4B (e1a8473); C4 156 gold Portugaløser 1623 excluded as a pattern (aff24da); Hede 72 kept (Fornitz in Zinck
  VIII: Hede «noget misvisende» calls it a guldafslag). Hede builder writes no index for «Hede ej» pages
  (56d68e8); the old `hede: ej` removed from f3hej / c7hej seeds by hand — catalog deep-merge keeps old keys
  across a rebuild (0797d30).
- **Open:** push (cache first, then main); the Hede-base review above (remaining refusals: curator no_merges
  groups + Hede 72 silver / gold, which the metal split handles); notes queue (stale Hede 112C note).
  Branch claude/blissful-kirch-7b7be3 still in use by another session — do not delete; the untracked files in
  `scripts/cache` are that session's.

## 2026-11-09 — KM 222 / A224, Hede letter split, Christian V 1 Dukat sorted (local, unpushed)

- **Shipped (main 4b5cba3..87f8846, cache af24c5141):** KM 222 = Hede 100B (Hede 100 one class); KMM «Hede 95A»
  krone records to Hede 95; KM A224 mule (NumisMaster 65284, NGC 1060171) excluded; Hede parser splits a
  combined block «Hede 12AB, Schou 17-18, 19, Sieg 73,1 og 76» into one seed per letter (8 pages, 13 → 26 seeds;
  Hede 12B has its own seed); F5 4B joins 4A (KM 555); Christian V 1 Dukat 1691-1696: KM 412.X = Hede 26X,
  413 = 28 (by elimination), 414 = 29, 415.X = 31X, 418 = 32 — stale self-union KM / citations removed from
  three finals (incl. a danskmoent c5h94 «1 Krone» link on Hede 31); stale test test_hede_multi_value_pages fixed.
- **Open:**
  1. Push (cache first, then main).
  2. no_merges KM A224 ↔ Hede 95 are inert since the exclusion — remove if the curator agrees.
  3. F2 20 («Hede 20AB, Schou 2 og 1-7» inside the description) not split by the new rule.
  4. NGC «Glückstadt 4 Mark Danske KM A43 / B43» records sit in the Hede 98 and Hede 100 classes — unchecked.
  5. KM 272 class vs Hede 112/113; KM 285 = Hede 113C? (from 2026-11-08).
  6. The notes queue, the 2026-11-07 list below. Branch claude/blissful-kirch-7b7be3 is still in use (curator
     2026-11-09) — do not delete.
- **Basket B closed (fcd2e50..6e2f053):** Frederik IV Hede 11 (KM 481 / 484) and Hede 43 (KM 495 / 504, «follow
  Hede») each one class; Christian IV 8 Skilling sorted into Hede 93 (A+B), Hede 96 (Helsingør; KM 42 = later
  KM 32.4, NumisMaster «Prev. KM#42») and Hede 122 — the 2026-10-17 decision had put ucoin 163034 / Numista
  15669 (Helsingør) into Hede 93A; Hede 93 / 96 finals rebuilt from members. verify_reflow now excuses a reading
  whose `specimen` tag went away when the seed's current final shows the same source + value (202b715, test).
  Hede parser drops «Sieg N/year» die references (f3h131 mule line; Sieg 5 / 1650 / 1655 off Hede 131);
  KMM 693100 «Hede 125» (object page) marked (!) — label and typeNumber «Hede 131», dated 1654.
  Open from it: 33 citations of scope-dropped KMM records (no weight, no image) still ride on the Hede 96 V1
  final `dk-tid-163034` / Hede 93 / Hede 122 rows through the self-union — cleared when 9_thaler is rebuilt.

## 2026-11-08 — Hede 105 / 116 split, Bruun pattern rule narrowed; branch blissful-kirch landed in main (pushed)

- **Shipped and pushed (main e255199, cache 2c7a1b9fb):** Hede 105 / 116 / 113 (KM 275) split with pinned
  KM 272 / 273.1 / 285 merges and pairwise no_merges; Hede 12A / 12B split; Hede 24 / 26 / 102 / 159 decisions;
  exclusions Hede F3 74 (off-strike, only weighed specimen deviates), Hede C4 159, Bruun 6437 / 5328 / 5439;
  absorb clears composed_of of recorded empty duplicates (3917dc4); Bruun parser keeps «Pattern / Trial» lots
  whose nominal and metal are right (lot 11230 back), excludes off-metal / off-nominal ones (e135675, ffbcba3);
  «cf.» catalogue numbers skipped; branch `claude/blissful-kirch-7b7be3` fast-forwarded into main — the
  branch and its worktree are deleted only on the curator's word.
- **Open:**
  1. Three KMM «Hede 95A» records still in the KM 222 class — align by their typeNumber tag.
  2. KM 222 (Dav 3576A, «IIII MARK DANSKE») — possibly a Hede 100 variant.
  3. KM 272 class vs Hede 112 / 113 class; KM 285 = Hede 113C?
  4. Hede parser misreads «Schou 17-18, 19, Sieg 73,1 og 76» → Hede 12B has no seed of its own.
  5. Notes queue (curator pass): stale note on the Hede 12A row, the Hede 105B note dropped by the split.
  6. Basket B: Frederik IV Hede 11 (KM 481 / 484), Hede 43 (KM 495 / 504); Christian IV Hede 93 / 96 / 122;
     Frederik III Hede 125 / 131.

## 2026-11-07 — Hede-base refusals worked type by type (В–Ж); open items (branch claude/blissful-kirch-7b7be3)

- **Shipped (local, unpushed), through 9ce614a:** refusal types В4/В5/Г/Ґ/Д/Ж with per-item curator verdicts
  (exclusions kmk-157225, 354179, 122078, 275995, 131602, 131604, 740770, 122106, 83624; catalog / reading /
  mint marks; `nominal_mark` + `nominal_alts`); Hede-base rule series-aware (`_hede_series`: no / dk /
  wolfenbüttel / lauenborg), skips every excluded seed, reports refusals after curator merges; Hede builder
  takes metal from the reign-index rows (`_overview_metal`), splits letter pages (F6 15 → 15A Altona / 15B
  Kongsberg), guards labelled numbers («134a (tillæg)»), Pedersen column → `catalog_refs.FP`; Bruun company
  prefixes + lot mint mark (2, 14114); new entity bucket `herzogtum_sachsen_lauenburg` (Numista 31393, no page
  of its own, not on the Denmark page); 2 Skilling 1686 merged with NGC / NumisMaster / ucoin readings (*);
  Hede F2 33 copper, NGC / NumisMaster «Silver» (*) (a suspect metal mark drops `metal_verified`); local main
  merged in (1f1ab3f, 0 losses against both parents). SOURCES §14b lists future harvest sources (numisbids,
  Tietjen, CoinVarieties, coinarchives).
- **Push order:** harvest repo first (commits through 567fda0), then the branch. Landing the branch in main is
  the curator's call; session «дрібні правки» waits for it (main's Hede builder misreads two of this branch's
  cache commits until then).
- **Open, worked through in this order (curator 2026-11-07):**
  1. Type И — Bruun 7276 «8 Skilling Lead», a lead strike; §9 exclusion candidate, curator's call.
  2. Re-measure the Hede-base refusals (`HEDE_BASE=1` dry-run) after the overview-metal fix. Expected
     remainder: type Е (gold from silver dies — Portugaløser, «N Ducats», «Gold 16 Skilling», Oldenburg
     15139i: correct refusals) and the no_merges groups (Norge Hede 8/9, F2 7A–G, F3 125/131: correct).
  3. «Exclude only the conflicting class» mode of the rule — not implemented; then switching the rule on after
     the curator accepts its result.
  4. Stale KMM 149338 citation on final km-161-fr-iii-1648 (record dropped by the stub rule).
  5. Hede C4 75 (4 Solidi) sits in the ½ Speciedaler KM 14 class.
  6. Bruun 5851 (KM 115) unverified.
  7. Hede C5 106 class: two member-less citations («Hede 108», Bruun III lot 11249) — go with the kronemønt
     rebuild.
  8. Bruun lot 17092 contradicts itself: «KM-383.1» (narrow crown, 11 mm) and «Sieg-9.2» (wide crown, 13 mm);
     one of the two could be marked (!).
  9. Hede `lauenbor.htm` not cached, the parser makes no L1 stub from the overview row → no Hede seed for the
     Lauenburg ⅔ Thaler.
  10. Bruun builder no longer writes `bruun_part` / `bruun_lot_no` / `bruun_page`; they survive only in old
      seeds and are lost when a seed moves bucket (restored by hand for Bruun 10772).
  11. absorb reports «Curator assignments unmatched: 8» — not investigated.
  12. KMM 167023 Hebrew 4 Skilling class stands apart from Hede 150.
- **Known failing tests (same on main):** `test_kb_search` (6), `test_kmk_place_joint_mints` (2).

## 2026-11-05 — KMM «A eller B» mint places (branch claude/blissful-kirch-7b7be3)

- **Shipped (local, unpushed):** d4dfde0 (builder keeps alternative mints as an unverified list; `seed_merge`
  lets a source-hedged fresh mint beat a stale verified one; SOURCES §13.30; test), c773198 (seeds, no_merges
  Galster 45 / kmk-156725, 31 stale final mints reset). Class membership equals a re-flow of clean HEAD.
- **Shipped (local, unpushed), KMM stubs:** 01e2417 (absorb: a member exclusion never drops a final with live
  members), 8161d51 (cache paths through lib.paths — worktrees see the cache via MUNZFUSS_HARVEST_DIR), 37d0626
  (KMM stub scope rule in build_kmk_seed + `data/v2/_scope_dropped/kmk.yml`; verify_reflow / validate_decisions
  know scope-dropped records), 2b96f63 (full KMM re-seed: 16 024 → 7 358 KMM seeds, 15 043 records dropped; Hede
  Norge 71 group +28, Hede 119B/C merge, two classification keys re-keyed). The reviewed builder drift (stale bare
  Hede bases etc.) landed with it.
- **Shipped 2026-11-06 (local, unpushed):** 911d4a6 (Hede-base rule, opt-in `HEDE_BASE=1`, with source-declared
  nominal equivalences; default OFF), 93641ad (kmk-167058 page-incoherent; the stub rule ignores photographs of
  another object), 20c25e0 (KMM re-seed on every cached object page: 32 763 records scope-dropped, 832 KMM-only
  finals gone), e12f630 (cache pointer 55f974d), d347753 (merge of LOCAL main 5928ad3, pointer now 226dbaec).
  The branch now contains main: «дрібні правки» can fast-forward main to it. Push the harvest repo (4 unpushed
  commits incl. 55f974d / b59e1da) BEFORE the project.
- **How d347753 was re-flowed (reuse for the next merge):** generated layers (final / seed_unified /
  class_registry) restarted from the BRANCH side, not main — the branch's class registry carries the
  `split_into` history the carried classifications need; starting from main's registry declassified kmk-427535,
  kmk-131169 and renamed c-302a2460. Base re-flow = branch tip in a scratch worktree, work re-flow = merged tree;
  finals = branch + coins where the two differ. verify_reflow vs HEAD 0 losses.
- **Note:** the five KMM records main relocated with a `ruler_mark` (572914, 572915, 707672, 132586, 562736) are
  stubs (no weight, no image) and dropped by the stub rule; main's cross-entity entries for them are spent.
- **Closed — kmk-266605** joins Hede 47 (1bd5e1c, curator «Так, зливай» on the merge-candidate table: the only
  square silver coronation coin of 1648 at that weight). Final km-161-fr-iii-1648 still cites KMM 149338, a
  record the stub rule dropped — a stale citation left from before the stub rule, not yet removed.
- **Shipped 2026-11-06 (later):** 5d1aa48 + f710ef9 (Hede-base nominal normalisation, Sechsling = søsling;
  dry-run refusals 112 → 92), c0236b8 (Hede c4h61 read per coin: 1/2/3 Speciedaler, «hhv.» weights; cache
  d4d04d3 in the harvest repo), a5aa0ca (Hede seed `scope_note` no longer carries the absolute
  MUNZFUSS_HARVEST_DIR path; parse_hede tests for an overview before reusing a sidecar, stale c3hede.json
  removed in harvest ab26c98), c6742b9 (cache pointer ab26c98, committed by the curator). Push the
  harvest repo before the project.
- **Next (curator 2026-11-05):** nominal normalisation for the Hede-base rule (toskilling = 2 skilling,
  krone-skilling = kroneskilling, gold krone = krone, «; …» tails, «?», «-lybsk» / norsk / kurant qualifiers,
  penny/penning, «1/2 sk»), measured with an `HEDE_BASE=1` dry-run before switching anything on.
- **Open — HEAD finals are not a fixed point of absorb:** a merger+absorb of clean HEAD changes 14 final files
  (medieval year ranges 1259-1360 emptied → verify_reflow blocks; KMM citation `display: False` flags). c773198 and
  2b96f63 took only the touched coins from the re-flow (structural transplant, never text blocks — YAML anchors).
- **Open — union-find over-merge:** the merger joins classes through a third record even when two members are a
  pairwise `no_match` on distinct catalogue bases (Galster 45 vs 69). Curator chose a no_merges for now.
- **Hede-base rule, still open:** the «exclude only the conflicting class» mode is not implemented (with care:
  unsure records must not migrate); real conflicts (2 vs 1 skilling, portugaløser vs speciedaler, metal) to be
  reviewed one by one. Last dry-run: 248 groups joined, 119 refused. `promoted_near_peers` in
  classification_decisions/danish_realm lists the fragments the rule should rejoin.

## 2026-11-03 — Reign gate, classification carry, weight-gate corrections (D53; branch claude/relaxed-mendeleev-72593f)

- **Shipped on the branch (not merged into main, unpushed):** Hede index stubs dated by Hede's attributed year;
  catalogue scope for records naming no ruler; reign gate on by default (`REIGN_GATE=0` to compare); classification
  carry for split-off classes (`carried_classifications` in classification_decisions); suspect weights out of type
  comparison, Schou/Sieg ranges and same-base sub-variants as agreement; Hede parser accepts a sub-variant line
  missing its «(» (nf5h2 → 2A / 2B); curator decisions 14, 16, 18 + Galster 38 / Numista 108782 (weight marked (!)),
  six KMM undocumented stubs excluded. The cache commit sits on a submodule branch — `git submodule update` after
  merging into main.
- **Open:** four KMM 24 Skilling Frederik V records with only a Schou number (148302, 334107, 334108, 334109) left
  the KM 236 / Hede Norge 2A class — Hede prints «Schou varia» for 2A; the per-year Schou is only in the
  Zincksamlingen list on the page. 22 records stay out of their class on an unmarked 2.5x weight gap (e.g. Bruun 10866
  «KM 255» 3.1 g vs 1.18 g; KMM «Hede 134a» 0.49 / 0.58 g) — per-reading review, not a rule change.
- **Parallel:** session «Прискорити перезбирання V2» (branch claude/reflow-speed-b93d94) made re-flow and builds
  faster byte-identically; after merging both, run absorb once with `CONFIDENT_BLOCKING_VERIFY=1`.

## 2026-10-29 — Uncertainty markers: (?) hedged vs [ ] inferred (D51, plan docs/plans/uncertainty_markers.md)

- **Shipped (local, unpushed):** ef7f9cd / 040c269 (merger year_verified rule: absent flag = attested; KMM never
  settles; Numista/ucoin/KMM/IKMK span not an attestation; `year_conflict`), e5de2e4 / 52ac105 (`Coin.uncertainty`
  in 9 builders + seed writer; 671 seed entries, 1306 finals), 5a4bcec / bca7ea5 / render fix (template «(?)» /
  «[ ]» + tooltips; inferred member years are placeholders, not conflicts), f2fe621 (docs).
- **Open:** 74 year conflicts (one source plain, another hedged) — curator undecided what to do, data kept for
  review; NumisMaster ND marker text (parse_numismaster must record it); `standard` fineness basis not written;
  finals whose year «(?)» is only their stored stale flag go with their Fuß's rebuild (no hand edits).
- **Builder drift, not ours, reported to the curator by the peer session:** a full run of the KMM / Galster /
  Bruun builders changes data nobody re-seeded (KMM `_thin_post_merge` pruning 26 records, Hede sub-letter catalogue
  collapse on 158, two rulers; 3 Galster + 1 Bruun catalogue values). The uncertainty commit inserted ONLY the new
  field into HEAD's seeds; the next builder run will surface that drift again.

## 2026-10-28 — Lübeck / Wendish standard: full chronology 1226–1622 («стопи» session)

- **Danish counterpart** `docs/research/danish_standard_chronology_1396_1541.md` (compilation of the Hans / 1514 /
  1523 / 1524 / 1537 / 1541 dossiers + HR I 5 1406 assay of Danish money, read from the page image): every
  Danish act / rate / assay 1396–1541 with its level in marks per fine mark [C] beside the Lübeck level, a
  denomination × act matrix, discrepancies, open questions. **Awaits the curator:** the END of the Lübeck
  orientation (§5) — working end 1541 (units «i dansk mønt, ikke lybsk», Märcher s. 488); candidates 1513, 1523–24,
  1536, and «after 1541» (the 2 sk d = 1 ß l. rate restated in acts to 1625).
  Open questions pass (same day): 1403 complaint = HR I 5 Nr. 158 § 8 (6 Dec 1403) + Nr. 181 § 2 (2 Mar 1404) —
  Märcher's «spring 1403» is spring 1404; Rigsråd Skilling 1448 = Heljeback 2,08 g / 45,99 % → 15,3; 1406 assay
  recomputed (fineness + 2-Pf rating fit the 0,70 g sterling, the «10 mark 2 ß» count is double — hypothesis only);
  2 : 1 of 1541 vs metal 1,47–1,66 : 1 (Hamburg 1541 / Lübeck 1537, Jesse S. 138). Still open: Kobbersterling
  (Galster 1972b, 48), Christian I Hvid dates, 8-lod Skilling vs 1506, 1524 Mark piece.
- **Dossier index**: `docs/research/README.md` §«Index» now lists every dossier; pointer in CLAUDE.md header;
  `tests/test_research_index.py` fails when a new dossier has no row.

- New dossier `docs/research/luebeck_standard_chronology_1226_1622.md`: every coin formula (N from the X-lot mark),
  fine weight and fine mark in ℳ lüb. 1226–1622; c. 1400 detail in `wendischer_muenzverein_c1400.md`.
- Sources cached + corpus: Hanserecesse I 2, 4–8, II 1–3, III 1, 3, 5 (`hanserecesse-*`), Grautoff 1836 Bd. 3
  (`grautoff-1836-3`, Fraktur — read figures from images; table S. 265–266), Gaedechens 1854 (`gaedechens-1854-…`,
  S. 175–193). Key new facts: 1398 Satzung (Witten 13-lot, 4 ℳ 4 ₰ per mark = the coin Denmark copied c. 1400);
  1381 Lüneburg, Rostock, Stralsund join; 1468 treaties 22 Feb / 22 Jul (vs «15 Jun» in luebischer dossier — open).
- Later the same day: Jesse 1928 integrated; then the last open points closed from originals — HR II 6 (image-only,
  cached `ropp_1890_hanserecesse_2_bd6`): 15 Oct 1467 n. 57 = concluded recess (not a draft), 22 Feb 1468 n. 58 =
  valuation only, 15 Jun 1468 n. 92 = Lübeck–Hamburg «Entwurf» (103½ / 9; 69 / 12), Dreyer's 22 Jul explains Gd;
  1492 Sechsling 190 (recess n. 86 § 8) vs 188 (letter n. 87); 1504 5¼ quentin settled by computation + 1506 text;
  1546 from Evers I S. 369 (Gd's «(240)», «11½» not in Evers); Lüb. UB 5 Nr. 66 (1403) cached + read. Only Langermann
  1753 unread (IA lending-only). Also cached HR III 4 (`hanserecesse-3-4`) — not yet read for Hans' rates.

## 2026-10-26 (main session, evening) — Galster nominal-less KMM merges, gote, year_window

**State.** All local, not pushed. data/v2 window handed back to «дрібні правки»
after `e0f139f` (its danish_norway decisions + final are uncommitted, theirs).

**Done:** rebuilt-Fuß phase table strictly by year (`dfd10c7`); silver+billon
coin: rows without fineness read as billon (`e168fa6`); KMM nominal-less merges
G23 (`327aae1`), G64/G58/G105/G139/G79 (`6e7f0e7`), G105 +3 / G140 (`e0f139f`),
KMM 314762 excluded; G58's 2,25 g marked (*). New merge_decisions key
`year_window` + `Coin.year_note` (tooltip of the year's «(?)», `3e11a5a`);
Galster 1 = 1373–1381 compiled from Ernst 1948 + Horsnæs et al. 2018
(`c959dad`). Galster parser reads no mint from a hedged sentence / specimen
line (`d787c29`; G79 lost its false «Gottorp» and left royal_slesvig).
Merger: a year_mark'd year stays out of the union even when all members are
muted (`3d515dd`). G139/G140 → Lybsk 0 (gote = hvid under Christian I); 135,
136, 137 stay unsorted (Gotlandic reckoning). Erik VII skærv → nominal
«1 Skærv» (classification nominal). Dossier `docs/research/gotland_gote.md`.

**Open:** a coin note on G139/G140 («Gote» = hvid by Danish reckoning) needs a
refs_pool key for *Fra Denar til Daler* s. 398 (no pool entry for the book
yet); Galster 6 «1 Halvpenning» → «1 Skærv»? asked, unanswered; Jesse 1928
has no open copy (archive.org lending only).

## 2026-10-27 (session «дрібні правки») — Lybsk Møntfod scope, Gotland hvide, add-source-work

**State.** All commits local, not pushed (push only on «пуш»). Coordinate every
data/v2 write window with the `main` session (local_018244b6-…) by
SendMessage; it works in parallel on refs_pool, location prose and Galster.

**Done (2026-10-26 … 27):**
- KMM clean-up of `luebischer_muenzfuss` with skill `kmm-triage` (`00ef87b`,
  `c6f91a1`, `4fcd4d0`); registry: an excluded seed never takes a live class
  id (`c275300`, `e12f4e7`).
- Lindahl NNÅ 1955 cached + seeded (`data/v2/seed/lindahl/`); all 19 types in
  Lybsk classes. Matcher: `catalog.others` confirms, `jesse` compared, FL =
  Fritze Lindahl. Metal by the 50 % assay line; Kobbersterling copper.
- Five merges: Bruun 3757 → G 19, Bruun 3763 → G 18, IKMK 18206588 → G 9,
  IKMK 18206590 → G 23, KMM 741278 → G 182 (cross-entity) (`ce4715e`).
- Catalogue column: no «Jesse# N» beside `catalog.jesse` N, FL# folds into
  Fritze Lindahl# (`2882559`, display only). Merger kept only the first value
  of jesse / thomsen / bergsoe / hauberg / aagaard / welter / fiala / behrens /
  gaedechens / kreber — now list-form (`6ebbb07`; 56 finals gained values).
- Metallanalyser: «ks kantskada» and 2017:1 «f» weights → fragment «(f)»;
  fragments no longer struck through (`c0f4c1c`).
- Lybsk scope: Norwegian Hans G 154 / 156 / 161 / 162 → phase I (`2121acd`);
  Erik Valkendorf G 182–184 → NOT Lybsk, next period with Christian II
  (stay `seed_unsorted`); Gotland hvide: LL 5 → G 140, LL 7 / 7a → G 142
  (`3f1f46d`), LL 2–4d → G 139 B–C (`70a1c48`), LL 1 → G 139 A (`6c73a87`);
  pair no_merges keep G 141 apart (the matcher otherwise joins it to LL 5).
  G 140 stays phase 0 (Christian I, late — Galster 1972b, Märcher 2018);
  other datings in its note; the 1520 year-mark tooltip no longer says
  Hauberg = Christian I (`1595706`).
- Hauberg 1891 «Gullands Myntvæsen» cached, corpus id `hauberg-1891`
  (`dbfcebb`); concordance Lagerqvist ↔ Hauberg ↔ Galster in
  `docs/research/gotland_gote.md` §7.1 (`7d005d9`).
- New skill `add-source-work` (PDF → cache → corpus search; `f22795c`).

**Next, in order:**
1. Ask the curator: KMM 150299 (Christian I hvid, Schou 130 = G 139 C) into
   class G 139?
2. Ask the curator (Lybsk scope, still unasked): IKMK Christoph «Schilling»
   and «Johann» Schilling, both København (no Galster København type); KMM
   427531-3 (Hans Skilling, no mint) and KMM 371120 (Hvid «Christian 1 /
   Hans», weight + image).
3. Page text for phase 0 from dossier §3.12 via `cite-source` (1396 levy,
   reckoning, mints, 1402 first mention) — curator said yes.
4. seed_unsorted group B (pre-1373 pennings, ~28) and C (later rulers with
   year ≤ 1513, ~17) — curator to decide.
5. When the post-1514 period is reviewed: Valkendorf G 182–184 go with
   Christian II's Skilling / Hvid (FUSS_REVIEW_FINDINGS §B).

## 2026-10-26 — every Union-era Galster number end to end; `erik_gotland`

- Inventory (cache → seed → final): every cached Galster coin page has a seed
  and every Galster seed reaches final (G257/258 excluded as cast fantasy,
  G134 out by year — open). Numbers absent from danskmoent altogether:
  110-113, 178-191, 208-213, 217-229, 239-245; table-only and not seeded:
  G175 (Oslo 1536, skilling.htm), G204 / G206 (Sweden, bajern.htm);
  252-256 forgeries.
- `3691a60`: `pommgals.htm` harvested (Erik «oversigt efter Galster»); its
  rows give G6 / G8 / G12 (numbers link overviews, no own page), dated from
  erikpomm.htm lines; G11 = `philsosl.htm` (Søsling, u.år 1424). Curator:
  Erik's coins after he ceased to be king stay off the Denmark page → new
  entity `erik_gotland` (`mint_registry.erik_gotland_entity`, Erik VII,
  year_first > 1439), not consumed by denmark.yml; G138 «ERIC GOTOR REX».
- `7b5bc4f`: G1, G3, G6, G15 → luebischer_muenzfuss phase 0 kurant (rule
  2026-10-24). G8 / G11 / G12 / G23 joined other sources' classes already in
  phase 0. Open: Gotland gote G135/136/139/140 and hulpenning G137 left
  unsorted (own system); G15 nominal stays «1 Kobbersterling».

## 2026-10-25 — Lybsk Møntfod data from c. 1370 (Galster 1); `ship/rebuild-3-fuss` merged

- **Merged** `ship/rebuild-3-fuss` into main (fast-forward, 72 commits) on the
  curator's «так»; `verify_reflow` 0 losses after it. `rebuild-from-members`
  merged (`4bd8e78`), its worktree and branch removed (session archived).
  Not pushed.
- **Scope** (curator): every Danish coin on the Lübeck system from the Ribe
  hvid c. 1380 (Galster 1) — Danish only, plus the lands ruled with Denmark
  (Norway, Schleswig, Holstein from 1460; vassals count). Floor 1370.
- **Done**: Galster harvest of the Union kings before Hans (`9e0aecc`, cache
  `07809ff6a`, `8e2b17b9f`), Bruun / IKMK / KMM builder floors 1370
  (`e57462f`), decade-prose fix (`bdb76f7`). New in the seed: 24 Galster +
  6 Bruun + 3 IKMK + 4 KMM records for the Danish pages; 14 union ørtug in
  `sweden` (not rendered). Numista has nothing more (12 types 1396-1448,
  all seeded). Source survey: SOURCES §13.27.
- **Lindblad 2017:3 Gotland**: only the hvid 1450-1520 seeded (12 rows,
  «Lagerqvist# N», no Galster asserted; curator: only what fits Lybsk).
  Gotland Danish 1449-1525; gote / W-brakteat out (Gotlandic reckoning).
- **Curator merge 2026-10-25**: Numista 287318 = Galster 13 (merge_decisions).
- **Curator split 2026-10-25**: Kobbersterling G 7 / 10 / 14 / 15 are four
  types (no_merges ×14); Heljeback Nr 39/43 («7/10/14/15») stand alone in
  seed_unsorted (declassify recorded). G 7 / 14 / 15 are new seed_unsorted
  finals; whether they belong to Lybsk: dossier §3.11 (yes as tiers of the
  set, but copper → `scheide`, not `kurant`; Hauberg «1 Penning» vs Märcher
  «3 Penninge» ⚠). Numista 348708 (Næstved) and 476049 (Odense) stay
  separate phase-0 finals beside G 7 / G 14 — merge tables pending.
- **Open**: (1) KMM union-era harvest — ~15-17k objects via
  `api/Objectbrowse` (comma = AND), mostly unnumbered hoard kobbersterlinge;
  needs a rådata → seed path in `build_kmk_seed.py`; curator to choose
  full / typed-only / later. (2) Galster 134 (Visby gote 1320-1380) stays
  out by year_first < 1370 — ask. (4) New pre-1481 finals are in
  `seed_unsorted`; Bruun G 2 / 18 / 19a and the IKMK records did not join
  their Galster classes (nominal «Witten» vs «Hvid» etc.) — merge tables
  pending. (5) `kind` of Gros G 13 / G 16 and the Kobbersterlinge (kurant →
  scheide?) — dossier §3.11; the Gros comparison with 9 Lübeck Pf of the
  1430s not yet computed. (6) Hauberg 1886
  «3 Lod 10 Gren» printed for both the gros and the crown bracteates — check
  the scan.

## 2026-10-24 — branch `rebuild-from-members`: three Fuß rebuilt; shared cache moved ahead of main

- **2026-10-25: ready for main, not merged, not pushed.** Shipping branch
  `ship/rebuild-3-fuss` = the tip of rebuild-from-members; main is still
  `de956d6` (fast-forward). What goes in and the checks:
  `docs/plans/per_fuss_rebuild.md` § «State 2026-10-25». The merge and the
  push wait for the curator's word.

- **Reviewed and committed** on the branch: Nobelfod, Guldgyldenfod, Lybsk
  møntfod, all in `data/v2/_rebuild_scope.yml`; review log and every curator
  decision in `docs/plans/per_fuss_rebuild.md`. Procedure for the next Fuß
  and for promoting a `seed_unsorted` coin into a reviewed one: the
  `fuss-rebuild-review` skill. main untouched (de956d6); nothing pushed.
- **Shared harvest cache is at b6d04485e, main records 5a978e4.** The curator
  fast-forwarded the cache repo's `main` to the Bruun «Harck» commits
  (2026-10-24; harvest routines are not running). Sessions on main therefore
  see `scripts/cache (new commits)`. Do NOT commit that pointer on main
  without the curator, and do NOT re-run the Bruun parser
  (`bruun_parser/02_parse_lots.py`) or `build_bruun_denmark_seed.py` on main
  before rebuild-from-members is merged: the new lots read «H-N» as Hede and
  add Harck / Delzanno / …, and on main nothing accompanies that — on the
  branch it split the Hede 150 class and needed a merge decision (`2c0f167`).
- **Open on the branch:** Bruun's Swedish catalogues reach `catalog.others`
  with the builder's lower-case field names («delzanno# 2», «lott#»,
  «malmer#»; 52 in Denmark-page finals here, none on main) — fix the label
  in `build_bruun_denmark_seed.py` before shipping; it needs a Bruun re-seed,
  which is now safe here (cache = b6d04485e).

## 2026-10-23 — branch `rebuild-from-members`: a final rebuilt from its members (overnight run)

Worktree `.claude/worktrees/rebuild-from-members` (`scripts/cache`, `.venv` symlinked to the main
checkout). **Nothing of this is on main yet.** Plan with every measurement:
`docs/plans/rebuild_final_from_members.md` (rev. 3 + stage results). Commits on the branch, in order:
plan + rev.-1 measurement (`dd15775`); stage N code `76dfb5e` + data `9b603b5` (Danish kings' names
canonical at the seed writer; 17 442 seed entries; re-flow: finals unchanged but one class — KMM
317652/3/4 «Hans?»→«Hans» joined Galster 31 `c-bbb03d20`, for the curator); stage A `cb36693`
(`absorb --no-self-union`: skeleton on P1 / P2 / P5), `2c5eb84` (key order), `ff62927` (stage C
tools, head class first, final-only-edit guard), then the P8 normalisation on the rebuilt entry +
`build_v1_seed.py` (D1 dry run), and the plan with stage B/C results.

- **Where it stands**: stage B run 4 done — 7 994 finals change under the switch, 0 coins gone/new,
  fixed point as coin sets. Stage C table (plan §«Stage B (run 4) + stage C»): D-promoted 7 709
  (class wins — incl. 1 285 rulers the June passes missed, now canonical), S-moved 1 494, R-orphan
  1 390 (the korshvid under excluded kmk-642893), R foundation ~1 600 (→ V1 seed), R promoted ~300,
  D-foundation 637, S-relabel 128, S-recorded 106, R-twin 96, H 89, H-stale-v1-twin 70, FLAG 38.
- **The working tree holds the run-4 output uncommitted** (`git diff --stat -- data/v2/final`: 28
  files) so the diff can be read at once; `stage_B.sh` in the session scratchpad
  (`/private/tmp/claude-501/-Users-serg-projects-muentzfuesse/4a4f093e-ca40-4eca-95c9-9b8fe5f9361c/scratchpad`)
  reproduces it from HEAD in ~25 min; there also `B_candidates.json`, `B_classified_nh.json`,
  `B_classify_nh.log`, `B_site_diff_*.log`, `v1_seed_dry/` (the V1 seed as it would be written, 676
  entries, 14 entities).
- **Curator decisions needed (plan §Curator decision points)**: D1 — V1 corpus as a seed source
  (`v1-<id>`, recommended; dry run ready) vs carrying everything on foundations; the R groups
  (orphans, twins, promoted R, the 53 nominal forms); H cases (43 head-departed finals →
  `v2-merge-coins`; 3 stale V1 twins); the removal list (S buckets) for stage E; the landing window
  (stage N first, on its own).
- **Not done**: the git-route pass of the classifier (pickaxe per value is hours; `--no-history`
  used); stages D–G; `audit_final_only_edits.py` is written, not wired into the hook; the
  danish_realm entry-order churn of the fold / re-append cycle (pre-existing).

- **2026-10-23, after the curator's word**: D1 deferred (V1 untouched; harvests expected to cover it). Memberless foundations audited against HEAD (`audit_memberless_foundations.py`): 78 of 110 are V1 twins of harvested seeds (duplicate rows), 16 have a same-entity / other-entity catalogue candidate, 16 are V1-only. Decisions (merge / no_merge) are evidence in the classifier now. Plan §«Stage C, second pass».
- **2026-10-23 (afternoon) — `main` vs the rebuild, grouped for the curator walk**: `main` = `de956d6` (no local commits past the branch point); the only delta beyond HEAD is stage N (1 194 ruler forms + one class auto-merged: KMM «Hans?» Hvid into `c-bbb03d20`). `scripts/maintenance/group_rebuild_diff.py --location denmark` sorts every differing value into decision groups A (nothing) / B (garbage on main) / C (keep → surface) / D (V1, deferred) / E (review), each row tagged with its hand-edit commit; report `docs/plans/main_vs_rebuild_groups.md`, summary in the plan §«`main` vs the rebuild». Denmark page: 4 970 values on 2 020 finals — A 1 336 · B 2 601 · C 158 · D 773 · E 102; 42 finals lose `metal` outright (D). Found on the way: the 1 390 «orphan» citations are the KMM undocumented stubs the curator excluded 2026-10-16/20 (B1); the 98 note changes are template-for-template (B9) except 5 curated texts (C5). **Next**: walk the groups with the curator (B → removal list, C → holds / writer rules / merge decisions, D → the `metal`/`mint`-for-foundations decision, E per case). Scratchpad: `M_candidates.json`, `M_classified.json`, `M_groups_denmark.json`.
- **2026-10-23 (evening) — group C walked; four switch defects fixed and the chain re-run**: plan §«Group C — the surface for each value» lists a surface per sub-group and the eight decisions waiting on the curator (nominal holds, dual-denomination forms, KMM typo errata, NGC ruler rule vs holds, note / mintmaster holds, the c7h13a cross-entity twin, Bruun 5814, the Hede builder's `sieg_hede1971`). Fixed (`9e35959`, `812203b`, `da6e9e3`): year family under a hold, head class by label / authority, «(?)» never wins, numeric nominal tail stripped (44 seeds). Run 6 (`stage_switch.sh`): clean; Denmark page vs main 4 954 values — A 1 336 · B 2 590 · C 150 · D 773 · E 105; report regenerated. Working tree holds the run-6 finals uncommitted. Scratchpad: `M6_*`, `edit_survival6.json`.

## 2026-10-22 (late) — teammate commits re-flowed; KMM ff/var held

- **Ernst 4794a6f re-flowed**: `6c906ed` (8 Galster tokens «Ernst 1940# N»). Found + fixed in `ac2968e`: a
  `kind: shell` removal is keyed by head seed and also matched the record's LIVE final (ikmk-18296479 in
  herzogtum_braunschweig_lueneburg was dropped). absorb now applies it only to an id that is no live class;
  verify_reflow excuses it only while the seed lives in another final, and compares `catalog.others` through
  `normalise_catalog`. The drop was also masked by the URL-coverage fold fallback: c-1e3ebd4b / c-294bed2e
  still cite IKMK 18296479 (stale, «Stop stale sources» session told).
- **KMM ff/var Schou cleanup DONE** (curator «так», `1f5abbc`): the 9 seeds set once to the bare number in
  seed/kmk (re-seed unions catalog values, so the old «154v» etc. had stayed beside the bare one); 9
  `kind: field` removals recorded; seed_unified + final carry only bare numbers.
- data/v2 handed to «дрібні правки» for its G155 mint fix.

## 2026-10-22 — full pipeline re-run (all seed builders → merge → absorb → thin → classify → relink → both sites)

- **Shipped, not pushed**: `178636a` (re-seed of all ten sources) + the re-flow commit after it
  (merge_decisions + seed_unified + final danish_realm). Run to the fixed point (two passes, hash
  of final/seed_unified/classification_decisions stable); verify_reflow 0 losses; audit_v2 --quick,
  audit_lost_citations, validate_decisions --check-members clean. Runner used:
  `scripts/run_v2_pipeline.sh --apply --skip-build` in a loop — the seed builders are NOT in it
  (ikmk/kmk need `--write`, ucoin needs `--all`, the rest write by default).
- **What moved**: the kmk §9a seed fold was re-cut — 392 KMM specimens changed representative
  (kmk-130791 → kmk-133858, kmk-395588 → kmk-395587, kmk-132204 → kmk-480560 …), a deferred effect
  of builder/lib changes committed without a re-seed. On `final/` only three Hans Hvid Malmø
  specimens were affected. kmk-317111 → new `seed/kmk/norby_gotland.yml`. Numista Schive indices
  «XV:7» → «XV.7»; ngc gains empty `mint:` keys on 7 entries. The handoff-announced ~26k-line ikmk
  shell drop did NOT happen (ikmk files changed `generated_at` only).
- **Curator surface touched**: Galster 31 merge decision gets member `kmk-132095` (the curator's
  2026-10-20 text names KMM 132095 via its old representative kmk-292019; same specimen, own id now).
  Re-flowing from HEAD final kept the stale `unified-kmk-132095` final (removed by hand in cbb0463)
  from re-appearing; its classification decision still exists and is inert.
- **Done after** (curator «виключати», next commit): kmk-273986, kmk-273987, kmk-273702 excluded at
  seed level as undocumented stubs (no weight/photo; «Sch. 146, cf.» is a cf-form dropped at ingest,
  Schou 111 ⊂ G36's 102-118); re-flow danish_realm, verify_reflow 0 losses / 2 excluded.
- **D49 / TODO §EE — stage 1 SHIPPED 2026-10-22** (plan approved in plan mode after a strict
  review; stages 2–4 each still need their own «так»). Classification decisions are keyed by a
  SEED id: absorb `_resolve_decision_key` / `_index_assignments` (bare Hede code and
  `_thinned_from` specimen resolve; ASSIGN-CONFLICT; `assigned-excluded` counted apart from
  ASSIGN-MISS; `superseded_by` entries are records, not decisions), `validate_decisions
  --check-classification` (hook Check 5 on staged classification_decisions/**), audit_v2 I6/I13,
  `migrate_classification_keys.py`. Migration result: 477 `unified-x` → `x`, 17 legacy `km-`
  finals → top-authority seed, 3 kmk entries moved danish_realm → danish_norway, **6 revived
  decisions HELD** (`superseded_by: <final> (stored classification)`) because their values
  differ from what the final stores — all are NGC «phase repair, not a new classification»
  entries of 2026-08-18 carrying `kind: kurant` onto scheide / tarif coins (dk-tid-70688 4 Sk
  Rigsmont; c4h111 4 Sk 1619; f3h122a 2 Sk 1648-51; c4h108ab ¼ Krone 1618; f6h31 8 Rbs;
  f3h145a Guldkrone where the live 2026-09-10 `tarif` decision stands). **Curator: review the
  six** — drop the held entries or confirm the kind change (then remove `superseded_by`).
  Finals byte-identical to before; 285 decisions applied, 0 ASSIGN-MISS, 118 inert on excluded
  coins. The six held entries were then ALIGNED on the curator's word («лиши kind будь-яким …
  щоб не конфліктували і не зникали», `bf35f26`): kind = the stored value, `superseded_by`
  removed, ngc-1052606 moved to royal_holstein; kind still to be reviewed.
- **D49 stage 2 SHIPPED 2026-10-22** (`4e4a764` addendum + schema, `89ec51a` lib, `128fe04`
  bootstrap + merger, data commit after): `data/v2/class_registry/<entity>.yml` — 15 135
  records (57 686 specimens, 0 hash collisions, 0 shared specimens), one per seed_unified
  class, `c-<8 hex>` id, `label` = `legacy_id` = the unified id. The merger recognises its
  partition through `Registry.inherit` once per run and stamps `class_id` + `label` on every
  unified entry (unified `id` unchanged); second run = zero registry diff; absorb → finals
  byte-identical; verify_reflow 0; tests green. `pewter` is a Coin.metal (`c66ecf1`); audit_v2
  I4 now prints one grouped line per defect (`6956a72`). **Open, curator**: the two remaining
  full-audit I4 lines are NGC junk, `ngc-1046225` «10 Kroner 1900, Margrethe II, aluminium,
  KM Pr1» and `ngc-1051527` «20 Kroner 1900, aluminium, KM Pr2» — exclusion candidates, not
  a metal to add. Stage 3 followed the same day.
- **D49 stage 3 SHIPPED 2026-10-22** («далі роби наступний етап»): unified ids ARE class ids
  (`c-<8 hex>`, `label` = the old `unified-<head>` name, entries ordered by label); promoted
  finals (13 191) carry their head class id with `legacy_id` / `label` / `origin: promoted`;
  curated foundations (687) KEEP their ids (`origin: foundation`; refinement of addendum 3 —
  an id equal to a member class fused the member's readings with the foundation's own on the
  first run); 38 superseded shells kept for curator review keep their `unified-…` ids (no live
  class to name them). absorb: `_is_promoted` (origin), `_seed_of` = head seed via label /
  registry, `_resolve_class` via merged_into, no `unified-` construction; verify_reflow
  translates HEAD into class-id space (`_translate`, test); build / categorize / audit_v2 read
  `label`; trace_coin diff translates pre-migration snapshots. Measured: finals field-identical
  to HEAD except two `dav` list re-orderings (member order now by class id); both sites
  byte-identical; trace_coin diff 0 real losses; verify_reflow 0; audit_v2 full ✓;
  audit_curation_loss and audit_phantom_citations unchanged (metal=9 / 140+26 pre-existing).
  Retired `dedup_final_foundations.py`, `reroute_orphan_unified_into_foundation.py`.
  **Stage 4 SHIPPED 2026-10-22** (curator «Так» on the narrowed scope): rename compensations
  removed (`_hand_over_renamed_classes`, `_inherit_classification`, `prev_classes.json`,
  prefix fallback in `_is_promoted`), `legacy_id` dropped from promoted finals; the
  registry label is the permanent old-name map and verify_reflow still translates through it.
  **Shell review DONE 2026-10-22** (tables: `output/review_shells_2026-10-22.md`, gitignored;
  curator verdicts in chat): 8 Hede-page shells in danish_norway → §9.4 merges of the
  sub-letter seeds (nc5h32, 37, 48, 56, 68, 69, nc6h4, nf5h3) with the classification
  re-stated on the seeds; 5 dk-tid + 13 ikmk shells folded by recorded decision
  (`_recorded_removals.yml`, `kind: shell` — absorb drops a curated shell whose head seed
  carries one); case 24 refused (ikmk-18296479 ≠ Wilhelm zu Harburg: no_merges in
  herzogtum_braunschweig_lueneburg + fold protection for decision members in
  `seed_thin.thin_seed_dir`); the 3 orphan exclusion ids are «spent» (builder filters them).
  **Still `unified-…` in final (12)**: group E — 10 KMM shells whose seed vanished
  (KP 1332.114a–e blik/messing 10/20 Kroner 1890s imitations, BP 888.1–2 papir
  Rigsbankdaler 1819, KP 1699.1 / 1634.2 / 1326.97 empty records) and group F — two curated
  V1 finals `unified-km-26-chr-iv-1641-l2b1`, `unified-km-54-fr-iii-1665` (keep; `origin`
  should read foundation). The curator asked what the question was: for E it is
  «delete these source-less finals?», for F «keep as foundations» — one yes/no each.
  **Curator question raised by the review**: class `unified-ikmk-18286114` (Doppelschilling
  1618-1622) fuses Wilhelm zu Harburg ×5, Christian zu Celle ×3, Friedrich Ulrich and
  August II zu Hitzacker — the same multi-issuer over-merge shape as the recorded Ernst III /
  Julius Ernst split; and the entity of `unified-dk-bruun-5537` (Christian IV Groschen 1627,
  Hede 6) in herzogtum_braunschweig_lueneburg.
  Teammate session «дрібні правки» (2026-10-22): its `_KMM_OWN_RECORD` change was covered
  in this run (kmk-427531/2/3 own classes, kmk-312170 pruned). D49 stage 5 optional. General: `specimens:` (kmm-keyed)
  exclusions and the merge decisions name KMM specimens by the representative of a fold that
  `thin_safe` can re-cut on any re-seed; `_load_excluded_ids` in build_kmk_seed reads `id:` only.

## 2026-10-21 — Galster illustration captions → `weight_range_g`

- **Shipped, not pushed**: new Coin field `weight_range_g` (catalogue TYPE weight: `{min, max, approx, source, url}`, list, union in merger/absorb via `lib/weight_range`), expanded at build time into ordinary readings (see (3) below). Source: drawing captions on danskmoent Galster pages — first pass took only `_gNN` file names (18); curator found G 22 on rigsraad.htm missing, so `fetch_galster.py gifs` now caches all 329 drawings (index `galster/gif/_index.json`) and `galster/gif_captions.yml` holds 102 hand-read captions + 3 Hede (SOURCES §13.26). Builder: weight → 48 seeds without a text weight; diameter → 61 seeds whose class has none (22 caption rows `diameter_use: false`). Re-flow: 0 losses.
- **Open, curator**: (1) DONE — curator confirmed the 6 contested readings (G8, G67, G56, G128, G144, G147) 2026-10-21; (2) DONE — caption diameter → `diameter_mm` reading where the coin had none (curator «так»): 10 seeds; G102/103/114 skipped (`diameter_use: false`, Numista diameter present); (3) DONE — curator: a range counts as two readings (lower + upper bound, tooltip names source + bound), a single figure as one ordinary reading; `lib/weight_range.range_pairs` in compute, caption weights `weight_rough_verified: true` except «ca.».
- **Not mine, left alone**: a full absorb on HEAD drops ~26k lines of ikmk shells from `_unclassified.yml` + 481 from `herzogtum_braunschweig_lueneburg.yml` (ad08eb5 superseded-shell rule not yet re-flowed) — restored, reported to «дрібні правки».

## 2026-10-21 (later) — Hvid line split: groundwork + name search («стопи» session)

- Curator-agreed in the Galster session (`1be791f`, dossier §3.7): the Hvid 1440–1513 is a separate series.
  Groundwork written as dossier `luebischer_muenzfuss.md` §3.8 — inventory (19 classified Hans Hvide on
  `luebischer_muenzfuss`, ≈ 70 Hvide in `seed_unsorted`; «Firehvid» 1512 stays with the Skilling), what each of
  the two cards carries, three open consequences. NOTHING applied.
- Name search done (§0 narrow exception step a): no source names a Hvid standard/system. Period-attested:
  «danske hvide Penge» (1476/79 Märcher s. 410; 1485 Wilcke 7-1 s. 60). Proposal to the curator: that phrase as
  title (recommended) vs synthesised «Hvidfod» / «Hvidmøntfod». Waiting for the choice — no YAML before «так».

## 2026-10-21 — Hans 1481–1513: seven-period scheme accepted, first datings applied («стопи» session)

- **Scheme** (dossier `luebischer_muenzfuss.md` §0.6, accepted): 0 1481–1483 Rigsråd · I 1483–1497 · II 1497–1500 ·
  III 1500–1506 · IV 1506–1510 · V 1510–1512 · VI 1512–Feb 1513. Tables §3.4h (8) rebuilt (Lübeck / Danish, [R]/[C]).
  The CARD (denmark.yml phases, fuesse.yml rows) still has the old structure — rebuild on the curator's word (TODO ED).
- **Data, committed** (final-level `_curation_holds`, year_verified false): Bergen Søsling G149 → 1506–1510
  (`da3dea0`); lower bound 1497 for G33, Numista 152925, KMM 427529/427530/312170, G150 (`aee6619`, `a7085ae`).
  G32/G35 keep KMM's 1512 (curator: not now).
- **New caches**: `rigslovgivning/` (Andersen, Kroman, Holberg), `hanse/schaefer_1887/` (Vogtsbuch, Môtbok text).
- **Glossary rule** Skilling / Schilling two levels (`a3b9e7d`). Eriksson 2017 as a data source → separate session
  (task «Assess Eriksson 2017 assays as a data source»).

## 2026-10-20 (evening) — Lybsk Møntfod: legal ties and dating anchors («стопи» session)

- **Dossier work, not pushed** (`fe5e4f6`…`8b1b578`, `luebischer_muenzfuss.md` §3.4f, §3.4h, new §0.5): Danish coin on
  the Wendish system from 1392 (Margrete), 1481 is only a reign boundary; 1513 håndfæstning has ONE coin clause
  (Gulden only) — question closed; Holstein clause = Kiel 4 Apr 1460 art. 9 to the S-H estates; Christian I's
  Scanian Môtbok [1460-74] art. 79 (tariff in ß lub, Rhenish gulden 20 ß) + art. 81 «*vnse koninglyke munte gaen
  like der veerleye munte*», renewed by Hans 1484 — revised hypothesis for Wilcke's «promise».
- **New cache** `scripts/cache/rigslovgivning/` (Andersen 1989/1991/2015, Kroman 1971, Holberg 1889; in kb).
- **Dating anchors** for undated Hans Skilling/Søsling — dossier §0.5, TODO ED (curator: base for later dating).
- **Card not touched.** Proposals waiting for the curator: uk «спертим» → «орієнтованим»; en «dependent» →
  «aligned with»; whether the card names 1392; Søsling dating.

## 2026-10-20 (late) — per-specimen KMM exclusions; bare citations hidden

- **Mechanism** (`98e6ee8`): `specimens:` block in `data/v2/exclusions/<entity>.yml` ({kmm: <object number>, category, reason, curator, date}) excludes ONE KMM object folded inside a seed; `lib/specimen_exclusions.py`, applied in absorb after the sources union; never strips a specimen with weight/photo, never leaves a coin without a source; verify_reflow excuses it. Seed-level `exclusions:` code does not read the block.
- **Display rule** (`90dc6a3`): a bare KMM citation (no weight, no photo) is hidden when the coin has another resource's source or a KMM citation with weight/photo.
- **Data**: `1d886bb` — 291 specimens + 7 seeds (G22 stubs, Thomsen-only seeds 395808/395945/396022, kmk-480560/480561). Earlier today: `cbb0463` (kmk-292019 → G31, stale final unified-kmk-132095 removed by hand — absorb never drops a final whose class vanished), `91ca8b0` (4 stub exclusions lifted: seeds carry photos), `d256eac` (kmk-130791 → G31, 133736 → G36, kmk-273672 Malmø (*) + unverified).
- **Known absorb behaviour**: a final keeps its old mint list after members leave (G31, G36 fixed by hand + recorded removal). ~895 finals have composed_of resolving to no seed_unified class / seed (most in `_unclassified.yml`) — not investigated; may be id-shape mismatches, not all ghosts.
- **Open**: «Th. NNNN» meaning unverified (one number on 135 KMM objects → lot or type, not a specimen number as claimed earlier); kmk-417196/197/201 stay excluded. KMM photos keep appearing — TODO EC.

## 2026-10-20 — Lybsk Møntfod KMM stubs excluded

- **Shipped, not pushed**: `da7b0f4` — `verify_reflow._member_excluded_kmm` also excuses `category: undocumented_stub` and every KMM object number in the excluded seed's own `sources` (a KMM seed folds several specimens of one find); test `tests/test_verify_reflow_stub_exclusion.py`. `9d1c0a3` — 190 `undocumented_stub` exclusions (danish_realm + danish_norway): kmk-150268; 18 one-record Hans classes whose KMM index is wrong or undecided (G. 115, Galster 3/41, Hede 31, H. 32, Thomsen numbers, G. 151-152, G 15, G 35/hvid, G 23?, 57B, Sch. 82/83/hvid); 169 merged stubs with no weight, no photo and no catalogue value or mint another remaining member carries (their seeds fold 987 specimen citations, all checked); kmk-307583/566203 (mint contradicting G31). kmk-148121 («Schou 60») joined the G29 merge. Kept on checking: kmk-294368 (folds KMM 533323, which has a photo), kmk-318069 (only 1486-1513 date of G31), kmk-497177 (only 1481 date of G22). `203e90d` — G31 final mint cleared to Malmø (absorb keeps an old final's mint list; recorded removal).
- **Rule used (curator 2026-10-20)**: a KMM record without weight and photo is excluded when every index it gives is also given by a source that stays; one stub per otherwise-uncovered Schou number stays. Specimen counts per variety are not needed for now. The scan: `merge-candidate`-style script in the session scratchpad, not committed — re-derive from the rule if repeated for another Fuß.
- **Done** (`3cd4dcb`, `0188216`): the 4 index-less stubs — kmk-273643 carried «Sch, 1» (builder now reads «Sch,» + number) → Schou 1 into G29; kmk-329830/130728/326039 excluded. KMM 347896 (photo: Agnus Dei) → G144 (norby_gotland) with mint_mark erroneous «Landskrona». KMM 588019 («G. 144», Rønneby, 1,72 g, no photo) left as its own class — type undecided. A full KMM re-seed reshuffles §9a thinning across many seeds — avoid for single-record fixes. «B# 51» (KMM web «B 51», 338 records, per-ruler numbering): hypothesis Beskrivelse 1791, unverified. Absorb keeping a final's stale mint list after members leave is a general behaviour — worth a look if exclusions keep producing it.

## 2026-10-20 — Galster harvest gap (pages linked only from overviews)

- **Shipped, not pushed** (main `7b95c00`…`ef2ce70`, submodule several): `fetch_galster.py` matches whole hrefs, walks the /type.htm overviews, and treats a reign-index cell whose link text is a Galster number as that number's coin page (`index_number_links`: husumdal = 114, ronneby = 67, 18pennin = 42). New parsers: `rigsraad.py` (G21/22/81), `hans_index.py` + `galst_table.py` (index rows without a page: G148-162, 230-237, 163), `named_page.py`, `issuer_table.py` (nordby.htm dates G144/145 «U. år (1523)»); two-number Grevens-Fejde page split (c2g82 → 82 = 1534, 83 = 1535). Pre-1481 + fantasy pages dropped at discovery; builder skips «støbt fantasimønt». Bruun builder: «Struck by the Council of State» → ruler Rigsrådet (G81).
- **Data** (`3814f06`): 36 Galster seeds; re-flow 0 losses. New issuer `norby_gotland` (G143-145, Søren Norby's own Visby coins; on the Denmark page); christian_ii_supporters no longer claims Gotland; kmk-317111's 2026-10-18 Norby→Christian II erratum lifted (curator yes). G81 final ruler set to Rigsrådet (foundation-immutable). (§) on G39A-C 2.61 g. f1g-257/258 excluded.
- **Done after** (`4ce21be`): Norby G143 (Bruun 4112/4114) and G144 (Bruun 4125 + KMM 317111) merged into norby_gotland (`_cross_entity.yml`, with `issuing_entity: norby_gotland` — Visby alone gives a dual home); Bruun's «Christian II.» → Søren Norby by `_source_errata`, kept as a suspect `ruler_mark`. G47 seeded (fr/f1g48 sub-section; curator's test «unique trial strike before the gold?» failed: 47 RRR, 49 several varieties, Galster 1936 / Wilcke 1950 p. 216 treat the 1532 silver as regular coinage). Lesson: a cross-entity class first absorbed with a list-form entity keeps it (foundation-immutable) — re-absorb from HEAD's final after fixing.
- **Done after** (`597e9d4`, `dd6917b`, `c65eec4`, `a87c38d`): Numista 476687's 37.751 g on G47 marked (*). New mechanism `catalog_marks` on seeds (schema CatalogMark; kinds suspect / erroneous / unverified) → class `catalog_alts` / `catalog_unverified`; a marked number is taken out of matching (`seed_merge.apply_catalog_marks`), a «(?)» number drops once another member carries it unmarked; Check 10 + verify_reflow know it; reading-marker skill documents it. First use: Numista 476697/476698 (½ Sølvgylden 1532) printed «Galster 48» → 48 (*) + 49 (?), merged into the G49 class; renders «Galster# 49, 48 (*)». Class renamed `unified-dk-numista-476697` (Numista outranks Galster); final nominal set back to «½ Sølvgylden» (foundation-immutable). `c65eec4` fixed a dd6917b Check 10 bug that demanded every unmarked seed catalogue number in final (blocked «дрібні правки»).
- **Done after** (`ff794af`, `5cf0f5e`, `e985526`, `42b25ee`): Hans reigns 1483-1513 in `lib/ruler_reigns` and the Galster «hg» fallback (curator: «Rigsrådet це 1481-1483, Hans 1483-1513»). Merger rule, Hans ONLY (curator «Лише Hans»): a class whose dated members all give Hans's reign shows the table's 1483-1513; members keep their years. 40 finals 1481→1483. Not extended to other reigns: it would move Christian V 1670-1700→1699 and, on danish_norway, Frederik I 1524→1523 and Frederik III 1649→1648 — the table needs a per-realm check first (Norway's accession years). `42b25ee` also carries the re-flow of «дрібні правки»' `90dc6a3` (567 bare KMM citations display: false). kmk-480560/480561 (Galster 31, no ruler in KMM) got ruler Hans (?) via `_curation_holds` and joined the G31 class (`cd55ad2`). Lybsk Møntfod texts name the Rigsråd 1481-1483 before Hans 1483-1513 (`83c3a97`, new key `danskmoent-rigsraad-hvid-1481-1483`). The question «which act first required Danish coin on the Lübeck standard» (answer so far: none for the kingdom before Frederik I's 1523 håndfæstning; 1513 open) is handed to the «стопи» session, which leads it.
- **Open, curator**: (1) done by «дрібні правки» `0188216` (KMM 347896 → G144 with mint_mark). (2) done — KMM 497177's 1481 marked (*) + year_demote; G22 shows 1481-1483 (?). (3) G67 final mint [Malmø, Ronneby] from KMM. (4) done — Bruun re-seeded, 13 Schive values now «XIV.2» form in the seeds (final already had it). (5) done — marked (*).

## 2026-10-19 — Reign-window years, Korshvid rule, Lybsk Møntfod merge candidates

- **Shipped** (`bfa0534`, `6fb5bfb`, not pushed): `lib.ruler_reigns.is_reign_span` — a member whose year is its ruler's reign (±2 y, ≤ 1/10 of the reign) is auto-`_year_demoted` in the merger (step 1c), so a narrower date in the class wins (Galster 43 → 1513, Galster 29 → 1512); absorb's reign flag uses the same test. KMM «korshvid» → Hvid for reigns ending ≤ 1523 (builder rule, printed word in `_nominal_printed`); 6 weightless stubs thinned (recorded). Excluded kmk-139309 (stub) and kmk-734756 (piefort).
- **Resolved 2026-10-20**: the Lybsk Møntfod merge candidates below were decided — merges `14ef43a`, `ace3ecd`, `9e53cec`, `b89257a`; the rest excluded as stubs in `9d1c0a3` (see the 2026-10-20 stub entry).
- **Done 2026-10-20**: Jensen Hikuin 17 s. 82 re-read on the PDF; `luebischer_muenzfuss.md` now reads «fra 1490'erne» with the København/Aalborg clause (under Hans), not with Malmø.

## 2026-10-19 — Knowledge-base search pilot (`scripts/kb/`)

- **Built**: corpus manifest `scripts/cache/_corpus.yml` (33 works, PDF→printed offsets from running heads, refs_pool keys per work); danskmoent `.htm` → `scripts/cache/_derived/danskmoent/**.txt` (1029); FTS5 index + CLI `scripts/kb/kb.py` (`build` / `search` / `offsets` / `refkeys` / `extract-htm`); measurement `scripts/kb/measure.py` + `eval_set.yml`. README: `scripts/kb/README.md`.
- **Measurement**: set A (22 refs_pool passages) grep 12/22 vs kb within the work top 10 21/22; held-out set B (15, written before round 2) grep 9/15 vs kb within the work 15/15, whole corpus top 10 13/15. Round 2 (curator «продовжуй» 2026-10-19): æ/e fold + query compound splitting via fts5vocab — generalised to B without regressions beyond one-two ranks. Round 3 (curator, same day): five rules for A16 (gulden inside compounds, OCR «guiden», Stucken, MLG «kraet»/«golt») — A within the work top 10 22/22, B unchanged. Round 4: whole-corpus misses are other works on the same subject, not one book flooding; per-work cap rejected (hides deep passages), `kind` per work + `--kind` adopted (same-kind top 10: A 19/22, B 15/15). cite-source skill now starts from `kb search`. Tables: `scripts/kb/README.md`.
- **Fixed (curator «пофіксь» 2026-10-19)**: `secher-ccd-5-143-1643-reces-mynten` page hint «s. 160–161» → «s. 244» (Secher's own page, PDF 257; «[s. 161]» in the text is the 1643 print's page break), all four languages + the 1643 dossier. Location also corrected the same day: «II. bog, 17. kap. § 1» → II. bog, 3. kap. («Kiøbstederne anlangende», s. 226), § 17, nr. 1 — Secher's running head «II. 3. 16.» and his own citation form «reces 1643 1. 1. 33».
- **Round 5 (curator «роби по списку» 2026-10-19)**: Bruun Parts I–V (printed page from the running head; PDF page = printed + 24/26/18/16/16) and the 857 Hede pages indexed, kind `catalogue`; Wilcke 1924 windows capped at 1 500 characters (A13 within the kind >50 → 9). Same-kind top 10: A 20/22, B 14/15 (B9 at 11). Embeddings judged not justified (within the work 22/22 and 15/15). rigsarkivet TK 160 checked: chancery handwriting on microfilm — OCR useless, HTR only; not indexed.
- **Archive copies**: `0ec11e4` — the four kildeskriftselskabet Secher mirrors now carry Wayback copies in all 32 secher keys. The Commons PDFs of bind 3, 4, 5 were then saved with Save Page Now (curator's permission 2026-10-19; 20261019124915 / 124928 / 124941, %PDF checked) and linked in their 24 keys — every Secher link now has an archive copy.
- **Page-hint audit (`scripts/kb/audit_pages.py`) — six keys FIXED** (curator «виправляй» 2026-10-19; each page re-read on the PDF image first): `wilcke-1919-metzner-bestalling-850-daler` s. 86 → 78; `wilcke1-guldmoent-skuemoent` s. 73 → 74; `wilcke1-moentordning-1604-nedsaettelse` s. 74 → 75 and «(s. 81)» → 80; `wilcke-rhinsk-gylden-1524-standard` s. 184 → 183, «Kap. 7-2» → Kap. 2, «Verbatim/Ordret» label dropped, translation added; `wilcke-1924-kap2-7-*` «Kap. II.7 (S. 258 ff.)» → Abschn. II B.7 (S. 198–199: the two quotes are the first two paragraphs of B.7, which opens on s. 198). Archive copies added (w1d 20250916064914, w2b7 20260616184647). Dossiers carrying the same pages corrected (1593 Metzner, 1643, 1671, register, dk_dukat_portugaloeser_fod, 1524 survey / specs). Still open for the curator: (a) DONE 2026-10-19 — England ratio corrected 11,90 → 10,90 from the print (fuesse.yml, refs_pool, two dossiers with ⚠ blocks, SOURCES §13.23); `wilcke1-guldmoent-skuemoent` and `-1604-nedsaettelse` now cite the scan; all six w1d keys checked against the print, no other discrepancy; (b)–(e) DONE 2026-10-19: duplicate `wilcke-rhinsk-gylden-1524-standard` removed, its six citations in schleswig_holstein.yml re-pointed to `wilcke-1950-moentordning-1524`; Wilcke I title unified to the print's «Christian IV's Møntpolitik 1588–1625» (the «IV.s» form was danskmoent's, not the slip) and translations added; Wilcke 1924 labels follow the book (II B.3, II A.6 s. 134–151, I no. 3); `wilcke-rhinsk-gylden-1514-standard` → s. 153, «(S. 367)» removed; (f) DONE 2026-10-19 — Bruun cited by lot + printed page: refs_pool (7 keys), seed builder + normalise_bruun_sources via `scripts/lib/bruun_pages.py`, data healed by `heal_bruun_printed_pages.py` (4 972 pages, 68 files; merge+absorb a fixed point; 6 url-less gottorp sources recorded in `_recorded_removals.yml`); `catalog.bruun_page` stays the PDF page (SOURCES §1.3, §13.24).
- **Submodule state**: merged into local `main` (`9b4e1c7`); cache `main` in the curation clone fast-forwarded to `9aa2115` (manifest + derived text, on top of 2477aae). Neither is pushed: push the cache first, then main (PB-10).
- Open follow-ups (curator's call): items (a)–(f) above; kb skills / source-researcher agent.

## 2026-10-19 — New entity `norway` (Kingdom of Norway after 1814)

- `fea1313`: post-1814 Norwegian coins moved from `danish_norway` to the new
  out-of-scope entity `norway` (cutoff 1815; first post-Kiel coin is the 1816
  Skilling). Rule `mint_registry.norway_split_entity`, applied by
  `v2_seed_writer` to every source; details + sources in
  `docs/research/mint_year_transitions.md` §Kongsberg. 203 seeds, 197 finals,
  classifications kept. Pages unchanged (Denmark consumes danish_norway ≤1814).
- Follow-ups done: Numista 421269 (counterfeit) and KMM 148142 (undocumented
  stub) excluded (`60e5ce5`); undated coins of post-1814 kings go to `norway`
  by ruler, Carl XV kmk-673472/3 moved there, lifting their 5793d28
  exclusions with the curator's yes (`df35b04`); Norway reign table → they show
  1859–1872 (?) (`c47b8f5`). Still open: Hamar (Galster, KMM) and KMM spellings
  «Cristiania» / «Christinia» / «Niduras?» are not in the mint registry.
- KMM catch-up done (`adfc364`): seed_thin.prune_stale_thinned drops
  `_thinned_from` links the run re-decided (2 025 multi-representative →
  0). `4f87b92`: absorb's final step drops a KMM citation from a final when
  the specimen belongs to another final (10 073 removed, 1 moved), then
  re-runs once so display picks / §9a ledger match. Duplicate classes merged
  (`acb2c0b`, curator): Hede 124 = KM 158 one class; Hede 122 took the KM 157
  «ELEC REX» sources + KMM Schou 15 (Hede 122B); Galster 31 one class (id
  `unified-dk-numista-108399`).
- Mint-registry cleanup + Hede 11 (`271a536`, curator): misspellings
  normalised, Hamar/Ronneby/Christiansstad/Serridslev/Næstved/Odense added,
  a source's «X?» now = town + `mint_verified: false`, «el.»/«ell.»/«+»
  split, junk out of `mint`. Hede 11 is one cross-entity class (royal_holstein,
  both pages, phase {denmark: I, schleswig_holstein: III}). Follow-up
  `988f7f9`: danish_india (Tranquebar, out of scope), Konsvang = Kongsberg,
  KMM 591617 = Søsling Landskrona, Hede pages without a ruler line parse
  (Christiansstad, Krone 1624), excluded seeds protected from thinning,
  Hede 106 KMM krone pin, NGC catch-up of 22f5b5a, hook names failed checks.
  Then `7cffb25`: Christian II after 1523 = own issuers on the Denmark page
  (christian_ii_supporters — Norby 1524-28 + Count's Feud 1534-36 incl.
  Güstrow; christian_ii_reconquest — Norway 1531-32), danish_west_indies out
  of scope, weightless Hede pages admitted (patterns/jetons/post-1914 undated
  skipped; f2h16, f2h34, f4h56 parsed). `322a493`: IKMK re-seed catch-up
  (ikmk-18262362 → christian_ii_reconquest). kmk-473418/494040/805 are
  private tokens the KMM builder now filters as exonumia; their exclusions
  stay as documentation, nothing to do.

## 2026-10-18 — Merger scoped-index rules; KMM rulers; Schou-only folds undone

- **Merger (e9cf8c6, data e4afc3a):** records sharing a scoped index now merge (Schou/Sieg range containment, index+nominal+ruler without year/metal, billon = silver, 10 % weight with agreeing index, weak PASS-2 vetoes lifted by a unifying type-level member — `_WeakVetoIndex`), but strong contradictions always stand; a Schou number that two types of one nominal list is not evidence (`_SUBVAR_CLAIMS`); Krone ≡ 4 Mark is neutral. Classification follows the seeds into renamed/split classes (`match_uncertainty/<entity>.prev_classes.json` sidecar → absorb `_inherit_classification`). Extra classes per Hede type ~1300 → ~550.
- **Absorb (8a4a0f6, 7b039b5):** curator ruler `_source_errata` beats the frozen foundation ruler; Schou-claims guard built in absorb too (absorb is idempotent again — two runs leave final/ byte-identical); promoted/relocated classes keep their alts; a curator no_merge evicts an already-absorbed member.
- **KMM rulers (bc48e95):** pre-1648 «Frederik 3» = Duke Frederik III of Gottorp («Friedrich III. von Gottorp», 7 → gottorp_duchy) or Prince Frederik as Archbishop of Bremen 1641–43 («Erzbischof Friedrich», Hede BV4/BV6, 19 → erzbisthum_bremen_verden); KMM value shown (!) via ruler_mark, ours (?) via ruler_verified false. Galster 144 Norby → Christian II., Gotland = Visby; Gaute spellings; bare Christian/Frederik by year/index.
- **Schou-only folds (fb09986):** 15 KMM records moved to the type their YEAR names (Hede gives Schou per year), 2 back to seed_unsorted (declassify recorded). Rule for the next session: a KMM record with only Schou is placed by year + Schou, never by Schou alone.
- **Open:** KMM «Frederik» 1645 Skilling/Dütken, 1623 records already moved as assumptions; Hede 95 split across `dk-tid-97152` and `km-194-fr-iii-1654` (pre-existing); remaining undated-coins plan rows 5–9 (`docs/undated_coins_denmark.md`). Nothing pushed.

## 2026-10-18 — Bruun Part V seeded and re-flowed

- `_SEEDED_PARTS = (1..5)`; bruun seed + full merge + absorb (from HEAD final). verify_reflow 0 losses, citations 0 missing, validate OK. Sweden +98 coins, danish_norway/realm/royal_holstein got the Part V specimens.
- Curator decisions applied: 4 lots added to existing `_cross_entity.yml` groups (6301 Guldkrone, 7850 12 Mark, 8095 Frederik d'or, 7892 Rejsedaler); 7892's «Copenhagen Mint» = erroneous `mint_mark` (new mint_mark → mint_alts mechanism); Hede 28B split from Hede 31 (foundation `f3h31` reset + `no_merges`); KM B445 kept off Hede 55 (`no_merges`); Wolfenbüttel 1627 Hede 3 class fixed (merge incl. KMM 290904; KMM 291968 «Sch 10» unbound from Hede 5); Hede Norge 32A/B/C union + KM 51 moved to Hede 32 accepted, stale KM 51 removed from `nf3h33`; Hvid 1575 regroup accepted.
- Later the same day: 21ea38e Hede 55 final reset to KM 454; 9b48792 Wolfenbüttel 1627 Speciedaler — one cross-entity class per Hede number (W3 = 3A+3B incl. KMM 291968 «Sch 10», W5), issuing_entity [danish_realm, herzogtum_braunschweig_lueneburg] (curator: «W3AB одна монета»; danskmoent c4wolfh3 / c4wolfh5); e76ef62 KMM 149615 «København» = erroneous mint_mark, W5 mint Wolfenbüttel.
- Done 2026-10-19 (00f8ce7, 687bd70): W3/W5 = 9_thaler / II / kurant (danskmoent «Marken fin udbragt til 9,000 daler»), now on the Denmark 9-Thaler-Fuß page; KMM 415742/415743 kept apart (no number/mint); merger `_catalogue_section` scopes Hede/Schou of the Wolfenbüttel section and vetoes section-vs-main matches — the 35 Hede Norge 5 excludes are gone. All commits unpushed.
- Also 2026-10-19: 197e058 Bruun parser reads æøå in Bruun numbers (Part V lot 15186 «Bruun-15139ø» had been silently dropped); 50eb692 merge_seed «superseded» rule limited to page catalogues (dk-hede-*, dk-galster-*); 0e0e287 `exclusions/sweden.yml` emptied (curator: post-1523 Swedish issues belong in the Swedish corpus, sweden renders nowhere) — sweden final 207.
- Part V tally: 509 lots → 303 seeds (95 medal section, 82 undated medieval, 25 patterns/medals, 4 out of years); all 303 in final; 61 lots = 60 brand-new classes (sweden 38, danish_realm 11, danish_norway 5, royal_holstein 5, Oldenburg 1, Gottorp 1), all still `seed_unsorted`; 241 = new specimens of known types (166 in classified classes). Next: classify the 60 new classes (Fuß/phase) with the curator.

## 2026-10-16 — Bruun Part V (Copenhagen 27–28 Oct 2026) harvested, parsed, NOT seeded

- PDF `~/munzfuss-library/bruun/part5.pdf` (228 pp., sha256 `21327fc0…a82eb8d`), source URL danskmoent.dk only (Stack's Bowers page still lists I–IV); Wayback copy `https://web.archive.org/web/20261016155119/https://www.danskmoent.dk/pdf/SBG_Oct2026_BruunPartV_WebCat_LR_2.pdf` (curator-approved Save Page Now 2026-10-16, sha256 identical). Lots 14001–14226 DK, 15001–15188 NO/SE/DE, 15189–15283 medals. `lots/part5.json` = 509/509.
- Parser fixes (`02_parse_lots.py`): out-of-order lot starts (+3 in V, **+14 never-seeded lots in II–IV** — these flow into the bruun seed on the next regen by anyone), and §9.2 medal titles → `is_pattern` (91 in V, 0 in I–IV). SOURCES §13.3 has all four entries.
- Seed builder knows Part V but `_SEEDED_PARTS = (1,2,3,4)`; `--dry-run --parts 1,2,3,4,5` → +293 entries (danish_realm +108, danish_norway +109, royal_holstein +29, sweden +37, oldenburg +7, brunswick +2, gottorp +1); ~280 share a Hede/KM/Sieg/Galster/Lange key with an existing final.
- **All three collisions resolved from the printed 1928 catalogue (danskmoent sections, SOURCES §13.3):** 14085 = Bruun-4633; 15162 = 12928 (15163 = 12937 ✓); 15041 = 9765 and Schou 12 (12079 = 9764 ✓). Applied 2026-10-17 (curator yes) as `_BRUUN_LOT_ERRATA` in the builder + suspect «(*)» on 15041's 57.41 g. Parser now also reads comma / mislabelled weights (+21 lots, I–V).
- **2026-10-17 curator calls, implemented:** whole MEDALS section = exonumia (parser `catalogue_section`, 95 lots); 14085 kept, weight 69.63 g suspect «(*)» with Bruun's own «presentation piece» sentence.
- **Unknown-mint drop replaced (curator 2026-10-17):** SWEDEN → `sweden`, unresolved GERMANY → `_unclassified`; +79 Swedish entries (65 of them from Parts I–III, so they enter on the next Bruun regen by anyone), nothing else changed. Part V seeding waits until everything is prepared — nothing known still blocks it.

## 2026-10-16 — 11½-Markfod (Lybsk Møntfod)

- **Read `docs/research/luebischer_muenzfuss.md` §0 first** — synthesis matrix (levels × stages I 1481–c.1500/03, II c.1500/03–c.1511, III 1512–13), attested vs computed vs hypothesis, and the to-do list for the card. Mark lübisch vs Mark dansk: `docs/research/mark_lybsk_mark_dansk.md`. Parallel task offered: KMM 331973 «Penning, Lund».: King Hans' silver card built and populated

- **Card** `fuesse.yml::luebischer_muenzfuss`, name «11½-Markfod», historical_name «Lybsk Møntfod» (curator D20; D14/D19 in `docs/research/luebischer_muenzfuss_plan.md`). Grid 103½ Schilling / rough Cologne mark @ 9 Lot (Jesse: Hamburg–Lübeck treaty 15 June 1468, reaffirmed 1483/1492). Right column = units of account (Mark lübisch = 16 ß = 192 Pf …); description in the new full-width `grundwerte.below` (schema + template + CSS; fuss-description helper reads it). Denmark page: phase I 1481–1513, timeline from 1480.
- **Coins**: Hans / Rigsrådet / Gaute silver from `seed_unsorted` classified, all `kurant` provisionally; KMM «Korshvid» → Hvid, «Firehvid» → Skilling, «Malmø» → Hvid, «Hans?»/«Rigsrådet?» → ruler + (?) (errata); year marks: kmk-643973 1517 (!) → 1513 (?), kmk-714448 1512–1515 (!). Exclusions: 61 undocumented KMM stubs + 2 counterfeits (dossier §6a/§6b). 163 classes remain.
- **Pipeline**: `YearMark.value`; `ruler_verified` reaches final only when curator-held (seed-level flags are matching signals — Hesse-Kassel «Frederick I» would otherwise show 87 false (?)).
- **Open (curator)**: kind per denomination (Hvid scheide?); fractions for Hvid / Søsling; the three-stage Skilling model (dossier §3.4b) → next card update; kmk-326039 «Århus»; Rigsrådet stubs kept. Not pushed.

## 2026-10-15 — Relocating a coin between entities: carry, guard, RELOCATE procedure

- **Absorb carries curation across entities** (`build:` commit after `cdaab86`): a coin moved by `_cross_entity.yml` or by mint routing now keeps its source final's Note / classification / curator sources (gap-fill on the target); the source keeps its copy (warning `KEPT … until the target entity is absorbed`) until the target has it. The summary line prints `ASSIGN-MISS ids:`. Current tree: 3 misses in royal_holstein, 10 in danish_realm, 1 in royal_slesvig (the historical-id MB 57 decision, inert by design) — not yet reviewed.
- **RELOCATE procedure** in `.claude/skills/v2-merge-coins/SKILL.md`; plan with `merge_helper.py relocate <entity> <coin-id> <target>` (read-only: seeds + buckets, siblings, decisions under any id, Emitent badge / pages, ready block).
- Done today with it by hand: MB 57 Goldgulden 1547 royal_holstein → royal_slesvig (`9a915ac`), mint Flensburg (?) (`15e4841`).
- **Gift set 1584 (Hede 7A–7G)** marked gedenk ✦ on Wilcke 1931 (`cdaab86`); exclusion as exonumia still open in `docs/research/f2_guldmoent_1584_gavesaet.md`.
- **Gottorp Goldgulden 1619 (KM 53) / 1627 (KM 79)**: no source names a mint (NGC, Jensen 2002, KMM cache, web); Friedrich III ran Gottorp/Schleswig, Steinbeck, Burg auf Fehmarn — left empty. Would settle: Lange *Sammlung*, or the Osnabrück 1998 auction lot text.

## 2026-10-15 — Hans period: «no Danish ordinance» reworded; Denmark-page gold phases renumbered from I

- **Wording (curator 2026-10-15):** «Hans precedes any Danish gold ordinance» / «без данської ординації» claimed non-existence. Sources: Galster (galkult) «Der er ikke bevaret nogen dansk Møntordning fra Kong Hans» + the 1513 ordinance repeats «ældre, tabte danske Møntordninger»; Wilcke 7-1 p. 128 «I Danmark synes netop ingen Møntordning at være udstedt» (p. 144: «foreligger … ikke nogen Møntordning»). Rule now: say «none survives», present Galster vs Wilcke attributed. New pool keys `wilcke-1950-hans-ingen-moentordning-udstedt` and `galster-moentordning-1513-aeldste` (the latter cited in the Blicher 1513 block — oldest Danish Møntordning, preserved only as a detailed summary; curator moved it there from the Hans period). Details titles of the Hans period: Nobel «за зразком Instructie 1487», Guldgylden «за імперською нормою (Worms 1495)»; card rows drop the clause entirely. Guldgylden period V (Christian IV) «без ординації» left as is (Wilcke 1919: no published ordinance — a different claim).
- **Renumbering (curator 2026-10-15):** on the Denmark page both gold Füße start at I — Nobel 0/I/II → I/II/III; Guldgylden 0, I.a, I.b, II.a, II.b, III, IV, V → I, II.a, II.b, III.a, III.b, IV, V, VI. Changed: denmark.yml phase ids/labels/`soll_*_by_phase`, fuesse.yml card rows + nobel `*_by_phase`/`grid_unit_by_phase`, the `denmark:` key (or scalar phase) of every coin of these two Füße in seed (ngc/numismaster carry phase dicts), seed_unified, final and classification_decisions. The `schleswig_holstein:` keys (SH page I/II) untouched. Old reasons in classification_decisions still cite the old numbers — history, left.
- **Trap for any future renumbering:** phase ids also live in `fuss_periods.<fuss>.spec[].phases` (the formula line under each period header — missing it silently dropped «16½ Nobel / тройська марка») and in instrument `- before:` anchors; neither is validated by the build. Data commit `dbafa9f`. This handoff entry itself was swept into a parallel session's `d84f20b` (shared index), content intact.

## 2026-10-15 — Both merge calls closed; year marks «(*)» shipped

- **Sønderborg Gylden 1619** (`a53d101`): kmk-81763 merged into `unified-ngc-1161408` (rhinsk IV); `_source_errata` on the KMM seed, place «Sønderborg» → mint «Reinfeld» (Jensen 1971 no. 2 under «B. Prægning i Reinfeld 1618–1620» cites the KMM specimen; curator chose the erratum over `mint_verified: false` because the museum does publish the place — the value is attested, only wrong as a mint).
- **Berlin Goldgulden «um 1506»** (`d83b602` + the year-mark commits): ikmk-18239610 merged into the Galster-122 class `unified-dk-bruun-14741` (cross-entity decision; `year_demote` on the IKMK member keeps 1531). Research dossier `docs/research/frederik_i_gottorp_goldgulden_dating.md` (the 1506 rests on Dannenberg 1859 alone; the Schleswig/Gottorp mint dates from c. 1522, the Rhenish gulden from the Møntordning 1524, no ducal gold in Galster/Wilcke; the Chörau hoard closes after 1546; the Norway lion and the ducal title date nothing). Dannenberg's text, Lange 1908, Schou 1926, *Tronraneren* 2021 remain unread — §9 of the dossier.
- **New mechanism — year marks:** `Coin.year_mark {kind, reason}` on the SEED of the source that published the year → merger `_collect_year_alts` → `Coin.year_alts` on unified/final → template shows «1506 (*)» beside the year with the reason in the tooltip. Procedure in `.claude/skills/reading-marker/SKILL.md` § «A mark on the YEAR». Founding case is the Berlin coin; the Note of that coin also carries the short written reasoning (curator asked for both).
- Guldgyldenfod / Nobelfod final check of 2026-10-14 stands (see below); everything from `78acddc` on is **not pushed**.

## 2026-10-14 — Nobelfod / Guldgyldenfod final check: coins placed, texts audited; two merge calls open

- **Coins** (seed-keyed trace over every Denmark-page entity + sweden): all 22 Nobel seeds sit in `nobel_fod`, all Rhenish-gulden seeds (25 danish_realm + 29 in the subject entities) in `rhinsk_gylden_fod`; `pending:` is empty everywhere, `_pending_merge_review` holds no Danish gold, Sweden has no gold gylden/nobel seeds at all. Three records remain outside: `kmk-81763` (sonderburg `seed_unsorted`), `ikmk-18239610` (royal_slesvig `seed_unsorted`), `kmk-137159` (2 Ungarsk gylden, out of these two Füße). `kmk-178069` / `kmk-291022` are curator exclusions (2026-07-19).
- **Open call 1 — Sønderborg Gylden 1619 (`kmk-81763`, KMM GP 888.341, Lange 527, 3,15 g):** same coin as `unified-ngc-1161408` (Lange 527 / KM 10, rhinsk IV) — Jensen 1971 no. 2 cites this very specimen («1) KM, 3.15 gr. (GP 888…)») and places it under «B. Prægning i Reinfeld 1618–1620» (mint built 1618, Tobias Reinhardt; Sønderborg struck only 1604 and from spring 1622). Merge is §9.4-clean (shared Lange base); but KMM `place: Sønderborg` is `mint_verified: true`, so the merge would yield `mint: [Reinfeld, Sønderborg]` — the correct value is Reinfeld alone, which needs a `_source_errata` on the KMM seed (curator's explicit yes required, §4). Proposed to the curator 2026-10-14, awaiting the answer.
- **Open call 2 — Friedrich I Goldgulden «um 1506» (`ikmk-18239610`, Lange 9 A, 3,25 g, FREDERICVS D HOLSACI / MO NO AVREA SLESWICENSIS):** same type as Galster 122 = `unified-dk-bruun-14741` (Lange 9a, 1531 / undated, rhinsk I.a); Galster 122 itself lists «Eksemplar fra Berliner Münzkabinett: u. år, Schou ej». IKMK (Dannenberg 1859) dates it c. 1506 as ducal, Galster/Bruun 1523–1533 as royal. Options put to the curator: (a) merge into the Galster-122 class (years would union to «1506, 1531»), (b) separate row in rhinsk phase 0 with `year_verified: false`.
- **Texts:** `fuss_cite_audit` for both Füße — citation counts identical across da/de/en/uk (card 30/44, details 49/72), surface drift 0. Fixed (`92f10b0`): «fyn nobell guild» gloss in («…») form, «da er Stykket 6 Gylden» followed by its translation, uk «схоже» → «імовірно». Danish `note` leaves added in final for numista-428544, numista-428876, ngc-1156101 (`57a411a`; the last renders only on SH, gottorp is cut at 1656 on Denmark). Remaining audit hits are false positives (Danish quotes in da fields, the 1490/1551 Wilcke «overlap» = two different passages, uncached Dutch/French works) — except **`ngc-mb57-goldgulden-1547` has no archive copy: NGC answers 403 to Save Page Now (tried twice via the browser, 2026-10-14)** — see SOURCES §13.20.
- **Not pushed:** 12 commits (`78acddc` … `57a411a`).

## 2026-10-14 — Grundwerte act hover cards (Nobelfod / Guldgyldenfod)

- «згідно з <act>» in a card row now shows the act's decree row as a hover card (same card markup, citations stripped; a pure «per <other act>» line — the 1524 Kongebrev — is resolved to the 1514 figures). Mechanism: `GrundwerteRow.act` slug on the decree row + `<span class='gw-act' data-act='…'>` around the act name in referencing values (both gold cards, 9 slugs, 60 spans, 4 languages); `Grundwerte._check_acts` validates resolution / uniqueness / no cycle (`tests/test_grundwerte_act_refs.py`); template emits `data-act` on `.gw-row.gw-decree`; CSS `.gw-act` / `.gw-act-pop`; JS IIFE «Act hover cards» in `assets/app.js`. Convention written up in `docs/CONVENTIONS.md` § «Grundwerte act references». Other cards adopt it by adding `act:` + the span. «припис Christian III 1547» (Guldgylden II.b) has no decree row and stays plain.

## 2026-10-14 — Nobelfod / Guldgyldenfod details restructured: one block per act, Nobel period I split

- **Denmark page** (`acc7772` data; `classification` + `final` commit; docs commit): Guldgyldenfod has three instrument blocks before I.a (Blicher 1513 — spec 71⅓ @ 18½ with (?) + note; Møntordning Christian II 1514; Møntordning Frederik I 1524 (Kongebrev)); period I.a is coinage only. Nobelfod: period I = Christian II 1516–1518, new period II = Frederik I 1524–1532; blocks before II: Rigsraadets Brev 25 Feb 1524 (23 kt, no coin attributable — Malmø only, Ribe mint from summer 1524 and Kongebrev only) and Møntordning Frederik I 1524 (Kongebrev, 23½). Coins f1g-68 / f1g-69 / numista-428544 → phase II via `classification_decisions`; absorb + `verify_reflow` 0 losses.
- **Naming decision (curator):** the royal letter IS the 1524 Møntordning in its final redaction (Wilcke prints it as «Kongens Brev» variants of the Rigsraad text; «Kong Frederiks Møntordning» s. 216; Galster «en ny [Møntordning]») → «Møntordning Frederik I 1524 (Kongebrev)» everywhere, incl. the card parameter labels in `fuesse.yml` (both gold cards). The Guldgyldenfod CARD text still says «Kongebrev 1524» in its running prose and «Esslingen … заступила» — curator declined the Esslingen card change; the Kongebrev wording in the card was not in the plan (open).
- **Esslingen 1524** = a parallel lesser gulden, not a change of the Rhenish norm (Wilcke 6 «ikke kunde afskaffes»); `rhinsk_gylden_fod.md` §3.2 corrected. The 1514 instrument dossier §4.5 records why the Frederik I Nobler follow the Kongebrev.
- Four new pool keys: `wilcke-1950-rigsraad-1524-kock-malmoe`, `wilcke-1950-kongens-brev-marginen`, `ernst-1948-ribe-moentsted-sommeren-1524`, `ernst-1948-ribe-nobel-datering-1524`. `wilcke-1950-nobel-finhed` stays in the pool uncited.
- Earlier today (2026-10-13 late): page summary → «Монетні стандарти Королівства Данії 1490–1914 … Christian II Lovkompleks 1514 … кронової реформи Christian IX 1873–1875»; Lovkompleks named in Nobel I / Guldgylden I.a; tooltip fixes (`04c2145` viewport clamp, `d5ab5e7` z-index over century guides).
- **Not pushed:** everything from `bde0352` on (incl. two commits of a parallel session, `37a5e1d`, `f77f569`).

## 2026-10-13 — Denmark timeline axis 1490; Guldgyldenfod circulation layer; dossier §17 / §10

- **Axis 1514 → 1490** (`data/v2/locations/denmark.yml`): title, hero stat and summary read 1490–1914 (curator); Nobelfod bar box 1496–1602. Pre-1514 mint layers and markers (Nobel 1496/1502, Goldgulden 1497, 1505–1510) now render. Ticks 1500…1900.
- **Marker guard** `timeline.clamp_markers_to_mint` (schema + `compute_coin_year_runs(mint_spans=…)` + `tests/test_coin_year_runs_mint_span.py`): markers clamped to the post-sync mint span; ON for Denmark only (the 1513 placeholder of `unified-dk-galster-c2g-44` would otherwise sit before the 8½-Gylden stripe). SH page byte-identical with the flag off; enabling it there would trim placeholder runs 1559–65 (9-Thaler), 1588–1617 (9¼), 1820–39 (11⅓) — curator's call.
- **Guldgyldenfod circulation layer** (~1400–~1650) on Denmark via per-bar `show_layers` + `layer_alpha_multiplier` 4/3 (`6ce26df`, `ad1f139`); `demonetisation` anywhere ~1700 → ~1650 from the tariff-act series, `docs/research/rhinsk_gylden_fod.md` §17 (last named rating: Rigsraad Forordning 21 Mar 1648). Nobelfod: no tariff trace at all, `nobel_fod.md` §10; its `demonetisation` ~1600 stays unsourced — drop or keep hidden, curator's call.
- `docs/SOURCES.md` §3 carries the source table for both searches. Pending questions: Mordhorst 1968 texts of the 1667/1675/1687 valuations; Frederik II valuations 1559–1602.
- **Not pushed:** everything from `bde0352` on.

## 2026-10-13 — Coinage-instruments register 1480–1700: Stages 0–2 done, Stage 3 next

- **Curator request:** one register of every act that regulates coinage (Møntordning, Forordning, Plakat, Reces, Kongebrev, Bestalling, Instruks, Mandat, Reskript …) 1480–1914, first tranche to ~1700, with a gist per act and a full dossier per act. Scope: DK, NO under the crown, SH ducal + royal, HRE anchors. Plan in `~/.claude/plans/expressive-greeting-cray.md` (stages 0–5).
- **Stage 0** (`9be30a1`): `docs/research/instruments/README.md` (nine-section dossier template, `<yyyy>_<slug>.md`), register `ordinances_register.md` gets the target column set (issuer, jurisdiction DK/NO/SH-d/SH-k/HRE, «text seen» act-vs-retelling, dossier link) + §4 «seen, excluded».
- **Stage 1** (`da3b55c` fetchers; cache submodule `9c6088dc9` → pointer bump pending): Secher CCD Bd 1–6 text (`scripts/cache/secher/`, PDFs gitignored, from Wikimedia Commons — kildeskriftselskabet is 50 kB/s), Schou Bd 1 1670–99 ALTO (`scripts/cache/schou/bd1/`, nb.no), Mordhorst digest pages (`scripts/cache/danskmoent/mord/`). SOURCES §10a documents all four act collections. Each Secher volume's Sagregister «Møntvæsenet» (PDF pages in `secher/README.md`) is THE candidate list for 1558–1660.
- **Stage 2:** `scripts/oneoff/scan_instruments.py` + **`docs/research/instruments/_candidates_1480_1700.md`** — ~150 dated acts triaged ✅/❓/✖; every ❓ resolved from the sources (`9182b2f`, `4f54c2b`). Flag: the «separate act of 26 Feb 1524» in `denmark.yml`'s 8-Gylden-fod bar title has no instrument behind it in Wilcke 7-2.
- **Stage 3 chunks A + B done:** register §1a 1480–1559 (28 rows) and §1b 1559–1625 (≈55 rows). Secher's Sagregister «Nr.» is the ACT number, not a page — cite «Secher CCD III nr. 318, s. 272» with the printed page from the running head of the PDF page (first line of each `secher/bd<N>/pages/NNNN.txt`); rows read only from the index say `Secher index (nr.)`. Wilcke I printed = PDF + 1; Wilcke 7-5 = PDF + 306, 7-6 = PDF + 365. Chunk C+D 1625–1700 done too (§1c ≈60 rows; Wilcke II cited by kapitel + printed side-range from the HTML headings; Mordhorst digest for 1661–99; Schou Bd 1 pages NOT yet located — Fraktur OCR, only 12 pages even contain «mynt»; locate 1671/1675/1692 via the IIIF images when writing those dossiers). **Stage 3 complete for the 1480–1700 tranche.**
- **Stage 4, first dossier done:** `docs/research/instruments/1514_moentordning_malmoe.md` (the 1513–1515 Lovkompleks: texts, Wilcke's s. 154 table read from the page image, our recomputation at 233,855 g, Galster's at 230 g, coins in final, 6 open questions). Five refs_pool keys added (`wilcke-1950-haandfaestning-1513`, `-moentordning-1514-skilling`, `-norge-1514`, `-sjaelland-1515`, `-lovkompleks-1514-1515`), not yet cited from any page. **Curator calls arising:** (a) the 8½-Gylden-fod card text gives the 1 Aug 1513 small-coin figures (Skilling 96/M 5¾ lod, Hvid 222/M 4½ lod) as the 1514 ordinance's — 1514 has Skilling 88/M 6 lod, Hvid 220/M 5 lod (dossier §8.1); (b) no 1514–17 Skilling/Hvid is in final under 8½-Gylden-fod A1 — check seeds with `trace_coin.py` (§8.6). Curator 2026-10-13: both deferred to the per-Fuß reviews («по кожній стопі окремо»). **Second dossier done:** `instruments/1524_moentordning_frederik_i.md` (Rigsraad's letter 25 Feb 1524 printed by Wilcke + the Kongebrev; s. 187 table read from the image; five more keys `wilcke-1950-rigsraad-1524-*` / `-kongebrev-1524-*`). Finding: the «separate act of 26 Feb 1524» in `denmark.yml` / `wilcke_1514_1541_specs.md` was a misreading of Wilcke's table (14-penning line is 25/2) — specs file corrected, bar title left per curator. Open for the 8-Gylden-fod review: the Sølvgylden 8/M stands only in the Rigsraad's letter, which Galster calls without practical effect; the executed Kongebrev has Mark pieces instead (dossier §8.2). Cross-links added: CLAUDE.md header, SOURCES §3 (Wilcke VII tables image-only), nobel_fod.md / rhinsk_gylden_fod.md headers, specs file. **Third dossier done:** `instruments/1480_moentordning_arboga.md` (Swedish Riksråd letter, Wilcke 7-1 s. 118–119 printed in full; Ørtug/½ Ørtug/hulpenning grid at the Stockholm mark, Wilcke's s. 124 table read from the image; 3 keys `wilcke-1950-arboga-1480-*` — Wayback copy of Wilcke 7-1.pdf saved 2026-10-13 (20261013153702) on the curator's yes; dating note: «feria quinta nativitatis Marie» 1480 = 14 Sept, Wilcke's 12 Sept was a Tuesday — hypothesis, flagged in §8.1; Hans' Swedish Ørtug/½ Ørtug and Christian I's Ørtug sit in danish_realm `seed_unsorted`, curator scope call). **Fourth dossier done:** `instruments/1497_moentanordning_stockholm.md` (Hans' letter of 4 Dec 1497 printed by Wilcke 7-1 s. 116–117; three keys `wilcke-1950-stockholm-1497-*`). **Finding for the Guldgyldenfod review:** the act says «atten gradh oc en gren» = **18¼ karat**, and Wilcke VII s. 121 n. 1 expressly retracts the 18½ of Wilcke VI / Schive — but `rhinsk_gylden_fod.md` (§§1, 4, 12, rows «72 / 18½»), the key `wilcke6-hans-moentanordning-1497-sverige` and the «1497 anticipates 1559» parallel all carry 18½; register row corrected, the rest left for the per-Fuß review (dossier §8.1). **Fifth dossier done:** `instruments/1547_bestalling_flensborg.md` (Bestalling + Müntzordnung 22 Jan 1547 for Jørgen Kock d. y.: Guldgylden after the Electors', Sølvgylden after the Hanse or 8/M at 14¼ lod, small coin equal to Hamburg/Lübeck/Lüneburg, striking order, marginal ban on debasing Danish coin; the Dec-1544 letter to Lübeck/Hamburg from Nöbbe; T.K. 160 pp. 28–29 scans referenced; Wilcke s. 284 table from the image; 4 keys incl. `noebbe-flensborg-1544-brev-hansestaeder` with the 2025 Wayback copy). Open: «1 M» (Wilcke) vs «ein wergk» (Nöbbe) in the striking-order clause — read scan p. 28 at full resolution. **Sixth dossier done:** `instruments/1572_aabent_brev_moentens_omsaettelse.md` (the act read in Secher I nr. 609 s. 504–505 — every piece re-rated at half its name, old daler = 32 sk. = 2 Mark, export ban; Wilcke: 25 % not 50 %; the 1563 Mark at 650 ‰ × 4 = 25,336 g checked; execution 1571–82 from the accounts; 3 keys `secher-ccd-1-609-1572-*`, `wilcke-1950-1572-nedsaettelse-25-pct`). **No Wayback copy exists for Wilcke 7-6.pdf nor for the Secher Commons PDF — Save Page Now needs the curator's yes** (API rate-limited this session). Finding for the Fuß reviews: the whole Frederik II round-coin series 1559–78 (Hede f2h8–f2h19, c. 90 KMM Mark/Skilling 1560–63) sits in `seed_unsorted`; this act is their tariff instrument from 1572. **Seventh dossier done:** `instruments/1582_befaling_poul_gulden.md` (the king's decision of 12 Jan 1582 as Wilcke 7-6 s. 398–399 renders it, with Gulden's proposal of 2 Jan and Walkendorff's Betænkning of 9 Jan; grid Mark/½ 9 lod 15 gren at the old weight, 2 ß 5 lod 100/M, 1 ß 3 lod 132/M, Hvid 2 lod 12 gren 370/M, «udbragt til» and gain checked against the silver price 34 M 8 ß; execution 1582–84 from the accounts; re-issued 1589 NO, 1594 and 1597 for Metzner; 3 keys). Open: the original is RA. T.K. 160 **no. 8** — in the folio we hold as scans, among the unindexed pp. 41–219 (a scan-reading task); the 1582–85 Frederiksborg small coin sits under `9_thaler` I though its grid is this act's — per-Fuß question. Wayback: curator's yes given 2026-10-13 — Wilcke 7-6 saved (20261013165803), Secher Bd 1 Commons PDF had a snapshot of 11 Jan 2026 (used); **Wilcke 1.pdf: Save Page Now submitted twice, snapshot not yet visible — re-check `archive.org/wayback/available?url=www.danskmoent.dk/pdf2/Wilcke_1.pdf` and add it to the 1582/1602 keys**. **Eighth dossier done:** `instruments/1602_forordninger_moentreform.md` — the five acts 12 May / 25 June / 8 Sept 1602, 20 Nov 1604, 31 Aug 1605 (A read in Secher III nr. 173; B–E from Wilcke I s. 64–76, both schedules s. 65 and s. 69 read from the page images and recomputed; 4 keys). Finding: `daler_klippe_1604.md` §1 credited the 66-ß daler to 25 June — it is the 12 May letter; corrected there. **Ninth dossier done:** `instruments/1618_kronemoent_indfoerelse.md` — the three acts of 5 April (the unpublished Møntordning given as Post's and Schwabe's Bestillinger, full gold + silver + payement grid, Slagskat, 4 000 specie dalers a year, secrecy), 1 May (rigsdaler = 84 ß, Mark pieces stay 20 ß) and 12 July 1618 (the public patent: Krone = 1½ rigsdaler = 126 ß, pegged to the daler's course), all read in Secher III nr. 487/495/500, grid recomputed against Wilcke I s. 152 (image) to ±0,001 g; 6 keys `secher-ccd-3-487-1618-*`, `-495-`, `-500-`, `wilcke-1919-1618-hemmelig-moentordning`. **Reading trap recorded in the dossier §4.3:** pdftotext of the Secher PDFs garbles superscript fractions (Krone count came out «6 237/1400», the print says 6 257/1400) — verify every fraction against the page image (`pdftoppm -f N -l N -r 200`). **Tenth dossier done:** `instruments/1624_moentordning_kobenhavn.md` — Møntordning 14 Feb 1624 (Secher IV nr. 107, s. 144–145: the København grid, fractions verified on the page image; daler counted at 100 ß, Krone 144 ß per Wilcke), Frdg. 22 Jan 1625 (nr. 138: 7/3½ ß → 6/3 ß), the Rigsraad's Betænkning 15 Feb 1625 (Wilcke s. 228–230), Mis. 24 Apr 1625 (nr. 154), Frdg. 4 May 1625 (nr. 158: rigsdaler 96 ß, Krone 128 ß, ½ Krone 64 ß, every newer sort cut); 1622 tariff acts (nr. 20, 33, 36) as antecedents; 8 keys `secher-ccd-4-*` + `wilcke-1919-rigsraad-1625-romerske-fod`. Two source-side slips labelled (orts Krone 24 257/300 in Secher vs /350 = ¼ Krone in Wilcke; «200 sk.» for 100 in §§ 4–5). **URL fix:** the live Wilcke I PDF is `danskmoent.dk/pdf2/Wilcke_1.pdf` (underscore) — the keys written 2026-10-13 with `Wilcke%201.pdf` were 404 and are corrected (20 keys + 3 dossiers); that is also why the earlier Save Page Now found nothing. SPN re-submitted for the live URL (HTTP 302) — **re-check `archive.org/wayback/available?url=www.danskmoent.dk/pdf2/Wilcke_1.pdf` and add the archive link to all `wilcke-1919-*` keys**. **Eleventh dossier done:** `instruments/1643_muentzordnung_christiania.md` — the 25 Feb 1643 act is NORWEGIAN (the Christiania mint's small-coin grid written into Peter Grüner's Bestalling; Secher does not print it), reconstructed from Wilcke II kap. II.3 + II.7: 2 ß 180/M 4½ lod, 1 ß 254/M 2½ lod (= 1624), 8 ß at the 1641 gross / 1624 fine weight, 4 ß added, Forpagtning dues; 8 ß and 4 ß cells INFERRED (12 lod) and marked — Wilcke's tables s. 172–173 are missing from the danskmoent transcription and no PDF of Wilcke II exists online (`pdf2/Wilcke_2.pdf` 404). 6 keys; register rows 1641 (new), 1643 ×2, 1648 (14 Jan). Finding for the per-Fuß review: the whole Christiania small coin 1641–1670 sits in `seed_unsorted`; Hede nc4h14 «8 Skilling 1641–1644» at .875 spans two standards (1643–44 is .750). Wayback API 429 this session — archive links for `wilcke/w2b3.htm`, `w2b7.htm` still to add. **Twelfth dossier done:** `instruments/1671_myndt_ordning.md` — the Myndt-Ordning 22 March 1671 read in Schou I s. 80–82 (located in the Fraktur ALTO by grepping «Myndt», figures verified on the nb.no IIIF page images — `pdftoppm`-equivalent: `…/resolver/URN:…_0131/full/1400,/0/default.jpg`): three mints, 4/2/1 ß + Søsling, Specie 8 3/32 at 14 lod, Krone 10½ at 10¾ lod, ducat 67 at 23 kt 6 gren, Wardein / Commerce-Collegium control; Schou's two misprint notes (7 5/6, 26) recorded; every «kommer» figure recomputed exactly; the Forbud of the same day; Wilcke II kap. I.6 preparation (Timpfe's report). 7 keys (`schou-1795-bd1-*`, `wilcke-1924-kap1-6-*`); two register rows rewritten. Per-Fuß review: the 1671 small coin (10⅔ / 11 / 12 / 13⅓ Rdl.) is its own tier — 86 × 2 Skilling, 44 × 1 Skilling, 78 × 1 Krone, 34 × 4 Mark of 1671–92 sit in `seed_unsorted`; the 10½-Krone-Fuß card cites only the Mordhorst umbrella key and can now cite the act. **Thirteenth dossier done — the planned 1480–1700 list is complete:** `instruments/1692_reskript_ny_moentanordning.md` — the reskript of 31 Dec 1692 is NOT printed (Kammerkollegiet; Schou's chronological text has nothing under that date, only his 1795 footnote «Regl. 31 Dec. 1692»), so the dossier rests on Mordhorst's digest (two quoted phrases, 10 Rdl. 38 ß / 10 Rdl. 64 ß per mark fine), Hede 1957 (13 / 13⅓ lod formula, his 0,02-g reading) and Schou's note; recomputation shows Hede's formula = 10 Rdl. 38,4 ß ✓ and his printed 14,984 g is 0,007 g under his own formula (flag for the Grundwerte card, no change). 6 keys; register row rewritten. Per-Fuß review: Kroner 1693–99 sit under `kronemont` (10½) and `seed_unsorted`, only one under `kronemont_fine`. hedekron.htm is NOT in the cache (fetched to scratchpad only) — a harvest candidate. **Fourteenth dossier done (first from the PLAN queue):** `instruments/1523_valvation_klippinge.md` — the Valvation of 10 Aug 1523 quoted from Wilcke VII s. 174–175 (old coin rated against the Gylden; new ß 24 / 12 — Mark = 12 ß; Klippinge «ugilde» from 1 Sept), the Haandfæstning clause, the September retreats (Klipping = 4 Hvide), Wilcke's s. 192–193 tables read from the images, the Lejrskilling assay row (59/M, 6¼ lod); 9 keys; register rows 1523 ×2; PLAN ticked. Open: is the Lejrskilling the act's «hele ß» (4 Hvide) or a 10-Hvid piece — at 1,547 g fine only the 10-Hvid rating is consistent (§4.3). **Fifteenth dossier done:** `instruments/1524_norske_moentbreve_frederik_i.md` — the seven Norwegian letters 1524–32 (Hamar 1524 = the Danish 96/M-at-5-lod Skilling; Oslo 1525 112/M at 4 lod, 1526 at 3½ lod; Bergen 1527 106/M at 4½ lod — Wilcke's reading vs Holst's 126 — and Hvid 320/M at 3½; 1530 and 1532 by reference to the Danish / Gyldenstierne standard), Wilcke VII s. 196–204 with the s. 198 table read from the image, Holst's table and specimen weights, Kock's letter of 6 May 1530 on the Danish grid; 14 keys; six register rows rewritten; PLAN ticked. Per-Fuß review: no Fuß card covers the Norwegian 4-Hvid tiers; our Bergen pieces 1523–33 all `seed_unsorted`, no Oslo-minted entries by that mint name. **Sixteenth dossier done:** `instruments/1537_reces_moentens_afsaettelse.md` — the 1536–37 row turned out to carry a real parameter act: the «Afsætning» of 21 Oct 1537 (text printed by Wilcke VII s. 251–252 from the R. A. Koncept — all war coin halved, Gylden / Joachimsdaler = 3 Mark, Hvide promised, prices to King Hans' custom), with the Haandfæstning clause of 30 Oct 1536 and the Ordinans cap. 10 of 24 Aug 1537; Wilcke's war-coin fine-weight check recomputed; the Galster («paatænkt», antedated coin until 1540) vs Wilcke (recited as done in Reces 1540 cap. 12) disagreement on execution recorded, not resolved; 8 keys; three register rows; PLAN ticked (tier raised to A). Per-Fuß review: the 1535–36 war coin sits partly under `8_daler_fod` (18 coins) though its standard is Junge's war grid, demonetised by this act. **Seventeenth dossier done:** `instruments/1563_klippinge_syvaarskrigen.md` — the mint order of 13 June 1563 to Fechtel (Mark Klipping 34/M at 7 lod, 2 Mark 17/M, 4 ß 88/M at 4 lod; Wilcke VII s. 312, table s. 315 read from the image and recomputed), the LOST legal-tender Forordning (Secher I s. 246) and its enforcing chain nr. 174–240 (the patent of 27 April 1564 in full: «tre mark for en daler», death; 28 April the gallows), the 1567 fines-in-round-coin act (nr. 359), the Norwegian Paabud (7 May / 28 June 1564 — Wilcke gives both dates), and the Flensborg small coin of Køppelin 1566–67 (table s. 352 from the image) and Wegener 1570 folded in (PLAN rows ◐); 16 keys; register rows 1563, 1564 NO, 1564→1570 rewritten, 1567 row added, §3 Køppelin date corrected (11 Dec 1564, not 15 Sept 1563). **Finding:** `dk-hede-f2h15` (4 Skilling 1563) carries 6,878 g in the Hede seed, but the danskmoent page prints only «Finhed: 0,437» and `why` shows no decision — per-Fuß review item; all silver Klippinge and the round Mark 1563 sit in `seed_unsorted` (KMM ones as `kind: kurant`). **1551 folded** into `1524_norske_moentbreve_frederik_i.md` §6 (Aabent Brev 11 Oct 1551: Norwegian 4-Hvid piece = 4 danske Hvide, 36 = 1 Joachimsdaler; key `wilcke-1950-norge-1551-fire-hvid-paabud`). **Eighteenth dossier done:** `instruments/1593_bestalling_metzner.md` — Bestalling Andreas Metzner 14 Sept 1593 (850 Dlr., the new København Müntzdruckwerk; no grid; text in NFM I p. 13–14 not in cache), the Møntordning for him = the 1582 grid, **dated 1 Aug 1594 by Wilcke II and 1 Aug 1597 by Wilcke VII (two archive references; ⚠ block §4.3 D1)**, Wilcke I s. 60 tables (1596–97 assays, output 1595–97) read from the image; 7 keys. **Correction:** the register's Danish «Møntanordning 20 May 1593 — Mark 7,3 g 14-lot» was Sigismund's SWEDISH ordinance (Wilcke I s. 46, 48) — row removed to §3, the 1582 dossier §6 corrected. **Wayback:** a snapshot of `Wilcke_1.pdf` of 16 Sept 2025 (20250916070455) exists — archive link now on all `wilcke-1919-*` keys (72 lines), so that §3 item is closed. **Nineteenth dossier done:** `instruments/1607_muentzordnung_flemming.md` — Bestalling + «Münzordnung uf Hanses Flemingk» 28 May 1607 (the mint FARMED at Helsingør: 1602 grid by reference, Slagskat ⅝ Dlr. / 14 ß l. / 4 ß l. per Troy mark, 15 %, remedium 2 gren, Wardein Post paid by the farmer, Prøvebøsse after the Dutch 1606 instruction; Løvedaler 1608 and gold on English/Dutch merchants' Forlag), new Bestalling 28 Sept 1609 with the daler licence (target 14 4/18 lod, account 14 lod); Wilcke I s. 84 and s. 96 tables read from the images and recomputed (the Løvedaler «8¾ Dlr. à 66 ß» cell NOT reproducible — ⚠ D5); the daler-course chain folded in from Secher III: Mandat 3 Feb 1609 (68 ß), Frdg. 3 Oct 1609 (foreign small coin — Secher's index says 4 Oct, ⚠ D3), Frdg. 3 April 1610 (74 ß + Designation), Mis. 15 May 1613 (tolls), Frdg. 4 July 1616 (80 ß); 15 keys; register rows 1607, 1608→1609, 1609 (3 Oct), 1610, 1613, 1616 rewritten; PLAN 1607 ☑, the 1609–16 chain ◐. Per-Fuß review: `km-4-chr-iv-1608` Løvedaler (12 lod, 9 per Troy mark) sits under `9_thaler` I; `unified-dk-bruun-5845` 3 Speciedaler carries «Kopenhagen + Hans Flemming» (mint and mintmaster from different members — ⚠ D6); species 1608–21 carry both .875 and .888. **cite_helper note:** the «quote overlaps» flags between `secher-ccd-3-295/318/433/495` are false positives — four different acts in one PDF with the same formulaic clause («udi vore riger Danmark och Norge … skal gieide … skilling danske»), pages 253 / 272 / 484 / 530. **Twentieth dossier done:** `instruments/1610_forordninger_gottorp.md` — Johan Adolf's four Gottorp edicts 1 Feb / 28 Feb / 2 Nov 1610 / 8 May 1611 (TARIFF acts, no grid: Gardelegen valvation adopted — Speciedaler 37⅓ ß l.; +2 Pf. per ß on ducal dues with the 32 ß = 37 ß 4 Pf. table; contract repayment by «bonitas intrinseca»; retreat to 16 ß per Mark), with the Kiel Verordnung 13 June 1605 (Puls's Slesvig coin at 20 / 9 / 4 Pf.), the duke's 33-ß line of Sept–Oct 1609 and the Gardelegen Kreisabschied 25 Nov 1609 (Wilcke I s. 104 table read from the image — the pdftotext layer rendered its halves as thirds); all texts are Wilcke II's / Wilcke I's paraphrase (Slesvig Statsarkiv A XX Fasc. 922 / R. A. Rtk. copies not seen; Lange paper-only); ⚠ D1: E3's «18 ß 6 Pf.» vs recomputed 18 ß 8 Pf.; 9 keys; register rows 1605 (13 June), 1609 (16 Sept / Oct), 1609 (25 Nov, HRE) added, 1610–11 rewritten; PLAN ☑. Per-Fuß: the ducal Steinbeck / Slesvig small coin 1596–1608 (c. 50 objects, Lange 287–312) all `seed_unsorted`; `km-21-ja-1606` names Heinrich Puls on a 1608–09 Thaler though Wilcke has him only from 1622. **New file (curator's request 2026-10-15): `instruments/FUSS_REVIEW_FINDINGS.md`** — all per-Fuß findings of dossiers 1–20 and of the chat (~40 rows, keyed by Fuß / entity: pre-1541, Frederik II, Christian IV, 1648–1700, Norway, gold, duchies, cross-cutting), each with seed ids, the act's grid and the dossier section; PLAN §3 row, CLAUDE.md header, both READMEs point to it; every new dossier adds its rows there in the same commit. **Twenty-first dossier done:** `instruments/1616_contract_schauenburg_altona.md` — the de Valentza contract of 21 Oct 1616 (Schreckenberger 47/M at 9 3/18 lod, c. 5 g / 2,85 g fine; 150 Mark fine a week; 20 ß l. per mark to the mintmaster, 870 Thlr. a year to the count), Dionis's takeover Easter 1617 (8 lod; Fürstengroschen 192/M, the weekly account image-verified: net 1 611 Thlr.), Christian IV's letters 18 Feb 1616, the Köln indemnity 7 May 1618, the Hamburg–Lübeck mandate 12 Dec 1618 (40 ß l.; Schreckenberger banned) — all Wilcke I ← Weinmeister ZfN XXVI (not in hand); 7 keys; register rows 1616 (18 Feb), 1617, 1618 (7 May), 1619 (7 July) added, 1616 (21 Oct) and 1618 (12 Dec — it is the Hamburg–Lübeck mandate, not a royal one) rewritten; PLAN ☑; FUSS_REVIEW_FINDINGS §D +3 rows (Altona Kipper small coin all `seed_unsorted`; mintmaster names; Glückstadt starts 1619). **New queue item found:** Dionis's Glückstadt Denning privilege, Itzehoe 7 July 1619 (14 lod 4 gren; 480 / 232 per mark; 38 / 16 per Sletdaler) — `1619_privilegium_dionis_glueckstadt.md`, PLAN ☐. **Twenty-second dossier done:** `instruments/1619_kroneskilling_instruks.md` — the secret Instruks 4/5 April 1619 (13¾-lot Krone system to the Skilling: ⅛ Dlr. 74¼/M, 4 ß 148½, 2 ß 297, 1 ß 594; copper Hvid 40/M; the daler back to 64 kroneskilling — table s. 164 from the image), the Frdg. 8 April 1619 (Secher III nr. 523 in full: equivalences and copper, no grid), the Frdg. 8 Jan 1619 (nr. 512: foreign 4 ß in three tiers 3⅓ / 3⅙ / 3 ß), the Frdg. 16 Nov 1619 (nr. 541 in full: rigsdaler 96 ß, Krone 144, Mark 20, 4 ß 3½, 2 ß 1¾, import ban, current daler 80 ß) and the lost Møntmesteranordning 20 Nov 1619 reconstructed by Wilcke (table s. 184 from the image: 8 / 4 / 2 Kron ß at 111 213/700 … per 13¾-lot mark, rings 18 / 36 / 72; **1 ß at 5 lod, 447 3/16/M**; Søsling 2 lod; Hvid 1½ lod) — every figure recomputed; 12 keys; register rows 1619 ×4 rewritten, 1618 (12 Dec) § 5 added; **the «Plakat 7 Sept 1619 — 6½ Mark» was SWEDISH (Wilcke I s. 48)** — moved to §3 like the 1593 ordinance; PLAN ☑ (+ the 1618–19 B row ◐); FUSS_REVIEW_FINDINGS §A3 +4 rows (kroneskilling split between `kronemont_chr_iv` and `9_thaler` by name; two 1-ß coins of 1619; `km-81` mixing the 1618 grov 4 ß and the 1619 Kron 4 ß; the copper Hvid 1619). Next in the queue: **1619 Glückstadt Denning privilege** (`1619_privilegium_dionis_glueckstadt.md`) or **1620–23 duchies' edicts** (`1620_moentedikt_hertugdoemmerne.md`). **Twenty-third dossier done:** `instruments/1619_privilegium_dionis_glueckstadt.md` — the Privilegium Itzehoe 7 July 1619 for Albert Dionis (Denning 14 lod 4 gren, 30/lod = 480/M, 0,487 g; «grosse Denninge» «14 per lod, 232/M» ⚠ 224 vs 232; 38 / 16 to the Sletdaler ⚠ not 2 : 1; rent 2 000 + 1 000 Dlr.; one-year term, the Reichsthaler clause and the duchies' promise from Wilcke II's Schleswig text), the Zulass 20 April 1620 (4 Denning 116/M = 2,016 g = Hede 167), the contract 19 April 1620 (10 000 Rthlr., 9 %), the Bestalling prolonged 19 June 1620, the memorial (dated 14 May 1621 on Wilcke I s. 172 — the 1616 dossier's «24 May» was an OCR slip, fixed; Wilcke II n. 73 reads 1620), output 88 450 Dlr. (1620), the Dütken 1623 (160/M, assay 14¼ lod, 11¼ Dlr. per fine mark; Wilcke's «9¼» for the daler not reproduced — 9,0), the Gottorp Indstilling 22 Nov 1624 (stop the 3 ß and Sechsling; king 25 Nov); the s. 215 Denning table and the s. 214 output table read from the images; 35 keys (Wilcke I ×25, Wilcke II ×7, Hede ×3 — w2ref and Hede pages still without Wayback copies); register: 1619 row rewritten, rows 1620 (19/20 April · 19 June), 1620 (14 May memorial), 1624 (22/25 Nov) added; PLAN ☑ + the 1620 row enlarged with the acts the dossier found (Constitution 2 Oct 1619; 6/12/18 Oct 1619; 29 March / 13 April 1622; the register's «33¼ ß l.» and «36 ß l.» to re-read); FUSS_REVIEW_FINDINGS §D +5 rows (the Rytterpenge Hede 167–169 now have their act, all `seed_unsorted`; **`unified-dk-hede-c4h167` ↔ `km-x007-chr-iv-1620` one coin (KM 9)**; `km-82-chr-iv-1640` with Hede 168; Hede's 0,487 g a template reading; the Dütken row). Next in the queue: **1620–23 duchies' edicts** (`1620_moentedikt_hertugdoemmerne.md`; Wilcke I s. 187, 204–205, 211 + Wilcke II kap. I n. 57–59, 67–81 and kap. III). **Twenty-fourth dossier done:** `instruments/1620_moentedikt_hertugdoemmerne.md` — the duchies' Kipper-years chain: Constitution 2 Oct 1619 (⚠ Wilcke II: 6/12/18 Oct), Münz-Edict 20/24 July 1620 (Dobbeltskillinge by weight; Rdl. ≤ 3 ℳ 4 ß l. = 104 ß d. — the register's «33¼ ß l.» was OCR), the Kiel 12 points Nov 1621 (Rdl. 3 ℳ l.; 2 ß of daler silver at 25 ℳ l. = 200/M = 8⅓ Rdl.; no 1 ß), Hamburg 11–14 March 1622 (48 ß l., then 2 ℳ 8 ß — never executed), the unpublished Forordning 29 March 1622, the joint Møntedikt 13 April 1622 (≤ 6 ß l. small coin; 4 / 2 ß of daler silver; foreign small coin incl. Sønderborg's void — Jensen), Mandat 25 Oct 1622 (Rytterpenge from the 54-ß daler — «36 ß l.» was OCR for «3 ℳ 6 ß l.» — to 48), Münz-Edict 28 Feb 1623 (Reichsthaler per Reich / Kreis = the Glückstadt specie 8 per 14 4/18-lot mark; export ban; corn in dalers); **the «Münz-Calada» 14 Dec 1623 is Ferdinand II's imperial patent (Wilcke I s. 30) — moved to register §4**; s. 187, 196, 199, 200, 204, 205, 210 and Gaedechens S. 193 (108⅓/M at 8 lod, Lüneburg 12 June 1622) read from the images; 27 keys (Wilcke I ×15, Wilcke II ×9 incl. the first `w2c1.htm` keys, Jensen ×1, Gaedechens ×2 — first keys for that work); register: rows 1619 (2 Oct), 1621 (Kiel), 1622 (29 March, 13 April) added, 1620 / 1622 (25 Oct) / 1623 (28 Feb) rewritten, §2 Hamburg 1622 + Lüneburg 1622 added; PLAN ☑; FUSS_REVIEW_FINDINGS §D +5 rows (the 1622–25 specie's acts; `c-8613c90d` mintmaster in `mint`; «1/26 Rigsdaler»; the KMM «Glückstadt» Krone rows; the 1619–20 Doppelschillinge). Next in the queue per PLAN §1: **1621, 20 Feb · 1622, 10 May** (`1622_moentordning.md` — Secher IV; Wilcke I s. 199). **Twenty-fifth dossier done:** `instruments/1622_moentordning.md` — the Frdg. om mønten 20 Feb 1621 (Secher III nr. 581 in full: Rdl. 96 ß in the king's coin / **104 ß in Pundpendinge** — the «otte» of § 2 printed afterwards into a blank in print T and blank in A ⚠; Mark 21 ß; 4 / 2 ß of payement 3 / 1½ ß below a Sletdaler, **by weight 13 Sletdaler the pound = 832 ß = 208 × 4 ß = the 1616–18 type at 104 to the 7-lot mark**, Wilcke's 26 × 0,984 = 25,584 g; the current daler dropped, the Sletdaler of 64 ß enters the law), with the Odense experts 20 Aug 1620, the Raad 28 Aug 1620 / 9 Feb 1621 / 8 July 1621 (pound at 12 Dlr.) and the king's 14 July 1621 letters (104 ß d. offered to the Hanse); **the «Møntordning 10 May 1622» was Duke Philip Julius of Pomerania's (Wilcke I s. 199) — moved to register §4** (the fourth misattributed row after the Swedish 1593 / 1619 and the imperial 14 Dec 1623); s. 193–194 read from the images; 13 keys (Secher ×4 — first keys for nr. 581 — Wilcke I ×9); register 1621 row rewritten; PLAN ☑; FUSS_REVIEW_FINDINGS §A3 +2 rows (the NGC 4 ß 1619 at 1,462 g fit no grid; the Mark's 20 → 21 → 20 ß chain and the 80-ß current daler's end). Next in the queue per PLAN §1 (A items): **1627, 22 Dec · 1628, 15 Nov** — Forordning on Bruchsilber; Müntzordnung 1628 (+ Schwabe's Erklæring 13 Nov) (`1628_muentzordnung…`, see the PLAN row). **Twenty-sixth dossier done:** `instruments/1628_muentzordnung.md` — the Bruchsilber Forordning 22 Dec 1627, Schwabe's Erklæring 13 Nov and the Müntzordnung 15 Nov 1628, Grüner's Ansættelsesbrev 29 Sept / Forordning 30 Oct 1628, Schwabe's pension 25 Sept 1628 (none in Secher IV — T. Kanc. Patenten and Sjæll. Reg. 18, known only through Wilcke II afsn. II A.1): the København grid 1625–29 (table s. 55) recomputed — 6 ß 132/M at 12½ lod (⚠ 12 7/18 as a second line), 1,771 g, the fine mark 10,56 Rdl. = «1½ Dlr. over Speciemøntfod»; Rosenobel **24/M 20 kt ⚠ vs 26 in 1611–13** (Schwabe's memory; no output on record); Rhinsk Gylden 3,240 ⚠ (= 3,248); output 6 ß 120 146 Rdl. (Schwabe 63 564 / Grüner 56 582 = Hede ✓), 2 ß Hede's 44 770 vs Wilcke's 21 041 ⚠; 16 keys (first for `w2a1.htm` since the Goldgulden key, first Hede c4h134/139/140); register: 1627 (22 Dec) and 1628 (15 Nov) rewritten, 1627 (30 May Glückstadt Begnadigungsbrief — **the Mark 28/M at 9 lod 8 grän = 8,352 g, found by this dossier; PLAN ☐ added**) and 1628 (25/29 Sept · 30 Oct) added; PLAN ☑; FINDINGS §A3 +5 (the 6 ß's act; NGC 11,711 g on two 6 ß; Hede 134A + 143 in one row; `catalog.hede` 156–170 on the IKMK 2 ß; no Rosenobel 1628–29), §D +1 (**`c-b3e4a39a` 1 Mark Danske 1627–29 8,352 g = the Glückstadt Mark, sitting in `danish_realm`**). Next in the queue per PLAN §1: **1628, 28 April — Bestalling Anders Pedersen, Christiania** (A, NO), then 1629 (8 April · 10 Oct). **Twenty-seventh dossier done:** `instruments/1628_bestalling_anders_pedersen.md` — the Christiania mint's founding Bestalling 28 April 1628 (Norske Registr. 4 f. 445, through Wilcke II afsn. II B.1): «daller af Brandtsølv» 9 to the 15½-lot mark = 25,984 g gross = a Reichsthaler's fine weight, 25,172 g fine (0,81 g short of the Kreis daler); the Kongsberg concession 19 March 1627 (8 Rdl. per mark fine, the tithe) and the Missive 17 Oct 1627; the mint paying Brandsølv as fine until the revision (c. 580 Rdl. repaid); output 42 820 R. (1628) + 3 593 R. (1629 to 21 May); the 1629 reversal — Rantzau 4 May, the Missive 5 May (recall and exchange), the officers' 14 lod 2 gren (8/M; Orts still 36/72 ⚠), Jäger's Bestalling read as 14 lod 4 gren (792 Rdl.), the king's Forordning back to 14 lod 2 gren with 32/64, the REGNA FIRMAT PIETAS type (Hede Norge 5, .882, 29,232 g); 17 keys (first for `w2b1.htm` / `w2b2.htm` — no Wayback — and Hede nc4h1/4/5); register: 1628 row rewritten, 1627 (19 March · 17 Oct, NO) and 1629 (May–Aug, NO) rows added; PLAN ☑; FUSS_REVIEW_FINDINGS §B +2 (the four «fine» specie rows have their act and no card; Hede 5's .882 vs our .875 readings; the 36/72 vs 32/64 Orts). Twenty-eighth dossier done: `docs/research/instruments/1630_moentordning_kobenhavn.md` (Frdg. 8 April 1629, Frdg. om møntvæsenets ny indretning 10 Oct 1629 and Møntordning 21 Jan 1630 — Secher IV nr. 312, 331, 347 in full, page images checked; the Patent 14 April and Mandat 13 July 1630 for the duchies and Grüner's Müntzordnung 26 July 1631 from Wilcke II afsn. II A.2; the grid 8 ß 98 / 4 ß 198 / 2 ß 398 / 1 ß 800⅓ at 14 lod, Søsling 472 at 4, Hvid 366 (363) at 2 — the fine mark 9⅓ – 10 1/6 Rdl., «lige god ungefer»; specie 14 lod 1–2 grain, 8 to the mark less 2 Pf.; the 6 ß → 5⅓ ß; output 1629–34 40 535 R.; 42 keys, pool 635; register rows 1629–31 rewritten + 13 July 1630 added; FINDINGS §A3 +4: the 1630 grid at `9_25_thaler`/I, Hede 143 empty in the cache and the 134A/143 bundle, the 1631 specie fineness, Hede's «5½»). Twenty-ninth dossier done: `docs/research/instruments/1639_guldmoent.md` (the gold chain 1635–50: Åb. brev 27 Aug 1635 — Hungarian ducats 67/M at 23 karat 4 gren — Secher IV nr. 538 regest; Frdg. 8 June 1639 § 1, Åb. brev 10 July 1639, Frdg. 18 May 1640 in full from Secher V nr. 31, 41, 56, page images checked; Åb. brev 10 Aug 1650 — the ducat to 11½ Mark — Secher V nr. 451 regest; Wilcke II afsn. II A.2–4; every valuation in ß and in fine silver, the ratios recomputed — Wilcke's Guldkrone 14,74 is 14,86 on his own inputs; the Goldgylden line of 8 June stands in one print only and is enacted 10 July; 26 keys, pool 661; register rows 1635, 1639 ×2, 1640, 1650 rewritten + 1639 NO row added; FINDINGS §C +2: the ducat's three finenesses (act 23⅓ / Hede 23½ / card 23⅔), the gold Kurs chain for the four gold cards). Next in the queue per PLAN §1: **1640, 17 Sept · 1641, 31 Dec · 1643, 17 Oct** (Bestalling Simon Timpff, Glückstadt, and its renewal; PLAN row 60). **Thirtieth dossier done:** `instruments/1640_bestalling_timpff_glueckstadt.md` — Bestalling Simon Timpff 17 Sept 1640 / oath 1 Dec 1640 / renewal 31 Dec 1641 / dismissal 17 Oct 1643 (Wilcke II afsn. III C.2 paraphrase, system table and Giezbücher; no act in print): Dukat 67/M 23½ kt, Rdl. 8/M 14 lod 4 gren (9 per fine mark), 8 ß l. 48/M and Dütken 131/M at 13 lod (9 11/13 / 10 1/13), Sechsling 332/M at 5 lod (11 1/15); output 63 050 R. 1641–43; the assays (13 lod 3 / 1 / 4 gren) and Hamburg's 7 ß l.; the Schwieger sequel 1644–47 and the 1657/59 Bestalling folded (§6); 13 ⚠ discrepancies (the ducat cell is 1642 only; Wilcke's 25,084; von der Hardt's self-contradiction; Hede = grid). 43 pool keys (`wilcke-1924-kap3-2-*`, `-kap3-3-*`, `danskmoent-hede-c4h163/164/175/176/178/153-*`, `danskmoent-galster-3skilybs-*`; no Wayback — archive.org 429). Register: 1640/41 and 1657/59 rows rewritten, 1643, 1644, 1645 (6 Sept · 29 Nov), 1646/47 rows added; PLAN row 60 ☑, 1657/59 ◐, two ◐ rows added; FINDINGS §D +4 (the Glückstadt 1640–60 coins are 9 / 9 11/13 / 10 1/13 / 11 1/15 per fine mark, not 9¼ — Fuß call; Hede 175 and 176 split over three finals each + c. 50 KMM rows; Hede figures = grid, «(§)» candidates), §C +1 (ducat .986 vs 23½ kt). Next in the queue per PLAN §1: **1627, 30 May (Beutzenburg) — Begnadigungsbrief Albert Dionis, Glückstadt** (the 10-ß Mark 28/M at 9 lod 8 grän; PLAN row 55, A — the earliest open A item), then 1647/48 (tariffs, B) and 1651–54 (Frederik III's ordres, A). **Thirty-first dossier done:** `instruments/1627_begnadigungsbrief_glueckstadt.md` — the Begnadigungsbrief 30 May 1627 (Wilcke II afsn. III C.1: the German Mark clause, the scheme, no act in print): the Glückstadt Mark 20 ß d. = 10 ß l. at 28/M, 9 lod 8 grän (8,352 g · 590,28 ‰ · 4,930 g; 9 15/17 Rdl. the fine mark at 96 ß, 9 37/85 at 100), −4,1 % fine silver against the København Mark 1616–18 (27/M 9½ lod, Wilcke I s. 112), Guldgylden and Lübeck Skillinge «wie zu Copenhagen» (the 1627 2 ß = the 1624 København grid); framed by the duchies' 1626 Mandate (7 / 16 Feb; Rantzau withdrew Dionis's Bestalling 19 Feb), the Mandat 12 Aug 1629 (Kurantdaler 40 ß l.) and the three 1630 Forordninger (14 April · **21 June — new** · 13 July), Dionis's Denkschrift and the sale of the mint house June 1630; every fraction of Wilcke's scheme recomputed; 10 ⚠ (Hede 173 bundles the 1617 København-grid Mark with 1627–29; Wilcke II's «p. 114» = p. 112; Hede 174's .281 / .274; 21 June 1630 unknown to afsn. II A.2 and the 1630 dossier). 30 pool keys (`wilcke-1924-kap3-1-*`, `wilcke-1919-s112/s137/s232-*`, `danskmoent-hede-c4h173/174/156/172-*`; Wilcke I has the Wayback copy, danskmoent pages none — archive.org 429). Register: 1627 row rewritten; 1626 (7 Feb – 8 Oct), 1629 (12 Aug), 1630 (21 June) rows added; PLAN row 55 ☑; FINDINGS §D: the `c-b3e4a39a` row rewritten (now: `c-f5e31581` Hede 173 under `9_thaler` I yields 9 15/17 — Landmünze tier, Fuß call; bundles the 1617 Mark; the NGC + 6 KMM `danish_realm` rows are a cross-entity merge into it) +1 row (`km-19` 2 ß 1627 = the København 1624 Scheidemünze grid). Next in the queue per PLAN §1: **1647, 10 Dec · 1648, 21 March — Frdg. om guld- og sølvmøntens kurs; Frdg. af rigens råd** (`1647_tarif_guld_soelv.md`, Secher V nr. 337, 339; B with its own file), then 1651–54 (Frederik III's ordres, A). **Thirty-second dossier done:** `instruments/1647_tarif_guld_soelv.md` — Frdg. 10 Dec 1647 (Secher V nr. 337, full text, page images: the Rdl. to 6½ Mark = 104 ß «udi mynt», the gold raised — Dukat 2 Rdl. 2 ß, Guldkrone 3 Rdl. 1 Mark, Goldgylden 1 Rdl. 1½ ort) and the Rigsraad's Frdg. 21 March 1648 (nr. 339: Rdl. 96 ß; the Hebræer 2 Mark → 28 ß, 1 Mark → 14, 4 ß → 2 = 7/24, 7/48, 1/48; seventeen gold / silver values) with the Rigsraad's resolution 27 July 1647, Ulfeldt's order 14 Jan 1648 and § 48 of the Haandfæstning; the Hebræer grid (21/M 9½ lod = 6,612 g fine, 120/M 4 lod) recomputed from Wilcke's table and Hede 148–150, Wilcke's 21,489 / 22,670 g and 4/13 / 7/24 verified; 10 ⚠ (Wilcke's Fransk Krone +1½ ort against the act; «half ridder»; the ny Jacobus raised in 1648; **the 1639 dossier's D3 corrected — Wilcke's 14,74 is the double Guldkrone on Hede 25's 5,496 g**). 25 pool keys (`secher-ccd-5-337/339-*`, `wilcke-1924-kap2a3-*`, `-kap2a4-*`, `danskmoent-hede-c4h148/149/150-*`). Register: 1647 (10 Dec) and 1648 (21 March) rows rewritten, 1647 (27 July) added; PLAN row ☑ (B → A); FINDINGS §A3 +2 (the Hebræer 2 Mark / 1 Mark under `9_25_thaler` I kurant at 25,9 % of a specie — Fuß / kind call; the `hede: 19 / 20` KMM rows are Christiania's). Next in the queue per PLAN §1: **1651, 14 Jan · 9 May · 15/24 Oct · 1652 · 1653, 29 Aug · 1654, 16 Feb — Frederik III's ordres** (`1651_ordrer_frederik_iii.md`; Wilcke II kap. I.3–4, II.4–5; Secher VI nr. 42, 45), then 1658 (fri udmøntning, A). **Thirty-third dossier done:** `instruments/1651_ordrer_frederik_iii.md` — the Frederik III ordre series 1649–54: Sehested's 10¾-lot 2 Mark (8 Feb 1649), Grüner's Bestalling (14 Jan 1651), the copper Søsling / Hvid (9 March 1651) and their recall (19 Feb 1652), the ordre 9 May 1651 (specie, Rigsort, the 1618–25 Krone at 13¾ lod revived, small coin stopped), the bans of 15 / 24 Oct 1651, Köhler's Overslag (7 April 1652) and the ordre 13 April 1652 (Sletdaler 10½ at 10¾ lod «som 2 markstykker i Norge» — the norm to 1671), the 1 ß ordre (20 May 1652), the ordre 29 Aug 1653 (Secher VI nr. 130 in full, page image: 2 ß 192 / 4½ lod, 1 ß 256 / 2½ lod, Dukat 67 / 23½ kt, Guldkrone 39 / 22 kt = Hede 25), Herbach's Wardein-Bestalling (16 Feb 1654); every grid recomputed, the accounts 1648–55 tabled; 10 ⚠ (Hede's «9,518» on f3h84 / 86 is Wilcke's own non-recomputing fraction copied; the djvu «1631» for nr. 16 is an OCR slip — image reads 1651; Wilcke's «12 2557/700»). 32 pool keys (`secher-ccd-6-16/42/45/70/130-*`, `wilcke-1924-kap2a4-*` +8, `-kap2a5-*` +11, `-kap2b5-*`, `danskmoent-hede-f3h7/84/89/91/130/131-*`). Register: eight rows rewritten (1651 14 Jan · 9 May · 15/24 Oct; 1652 19 Feb · 13 April · 20 May; 1653 29 Aug; 1654 16 Feb), three added (1649 8 Feb NO; 1651 9 March; 1652 7 April); PLAN row ☑; FINDINGS §A4 +3 (the two Krone grids of 1651–53 on three cards and `kind: tarif` on the Sletdaler; the 1648–55 small coin's act and its unsorted rows; the acts' «Guldkrone» = Hede 25). Next in the queue per PLAN §1: **1657, 2 Aug · 1658, 2 Jan · 6 Feb — the war orders and the fri udmøntning** (`1658_…`, A; Wilcke II afsn. II A.5), then 1673 (Reglement skillemønt, A/B). **Thirty-fourth dossier done:** `instruments/1658_fri_udmoentning.md` — the København war orders: 2 Aug 1657 (2 ß «som befalet 29. August 1653», Sletdaler and 2 Mark «som i Norge», the silver purchase reserved), Frdg. 2 Jan 1658 (ducat 12 Mark = 2 Rdl.; Secher VI nr. 313, page image), Frdg. om fri udmøntning 6 Feb 1658 (Secher VI nr. 319 in full, page image: anyone's gold / silver into ducats, Sletdaler, 2 Mark at the mintmaster's grid, profit theirs — not specie, not 2 ß / 1 ß), the reservation 24 March 1660; no new grid — the 1652–53 one referred to; the accounts 1657–60 (4 / 2 Mark 98 623 R., no profit booked); 8 ⚠ (Paus's «1659» for D; the Antegnelser's no-profit window starts before F; Hede's siege-coin figures = grid; the `guldkrone` note's arithmetic). 16 pool keys (`secher-ccd-6-313/319-*`, `wilcke-1924-kap2a5-*` +8, `-kap2a6-*`, `danskmoent-hede-f3h98/100/94/16/132-*`). Register: 1658 (2 Jan; 6 Feb) rewritten, 1657 (2 Aug) and 1660 (24 March) added; PLAN row ☑; FINDINGS §A4 +1 (the 1659 siege issue on two cards; `kind: tarif`), §C +1 (the 2 Jan 1658 key for the `reichsdukatenfuss` / `guldkrone` texts — Stage 5). **Thirty-fifth dossier done:** `instruments/1673_reglement_skillemoent.md` — the Reglement 1 Dec 1673 for the 2 ß and 1 ß (attested only by Schou's 1795 footnote; not printed; its grid read off Hede 74 / 75 — 180 / 4½ lod = 13⅓ Rdl., 256 / 2½ lod = 17 1/15 Rdl. — as a labelled hypothesis; Christiania's 1673 4½-lot 2 ß vs the 1671 grid kept 1675–83), the duchies' Müntz-Edikt 28 June 1673 (Hamburg Münzkonvent 8 April; Gottorp without the king's approval) and the Verordnung wegen des Müntz-Wesens in Holstein 15 July 1673 (Schou s. 122 line verified on the page image; Danish rigsmønt exempt); 15 keys (`schou-1795-bd1-s122-*`, `mordhorst-c5mord-1673-*`, `mordhorst-c5mord-reskript-1686-udmoentning`, `danskmoent-hede-c5h74/75/84/85/86-*`, `-nc5h48/49/51/52-*`); register rows 1673 (28 June, 15 July, 1 Dec); FINDINGS §A4 +3 (the 1676–81 grid is a third small-coin tier, in `royal_holstein` / `danish_realm` under 9¼; `c-904a5eee` bundles 1722/1727 KMM rows and `c-7345dc86` carries Krause's .875 / 0,292 g — (!) candidates; the 1686 grid = Reskript 17 April 1686), §B +3 (two grids in `c-7a7bf086`; the Numista counterfeit record `c-fc7bd249` under 9¼ kurant; KMM «Kongsberg» 1673–85), §D +1. Nielsen 1907 (*Specier, Kroner, Kurant*) is the unread layer — no digitised copy found. **Thirty-sixth dossier done:** `instruments/1675_reskript_2_krone.md` — the Reskript 11 March 1675 (Hede 1957's one sentence: the 2 Krone's profit to the Kommercekollegium; text not in hand), Hede's analysis of the 2 Krone 1675 recomputed (39,002 g at 12 lod 5 gren = 0,76736 on the 1671 rate — a grov krone at a finer alloy, NOT a Skuemønt: the Denmark page's «Hede-klassifiziert als spezielle Schaumünzen» misreads him), and the tariff chain 1674–89 (23/24 Feb 1674, 8 March 1675, 30 May / 5 June 1676, 10 Feb / 18 Sept 1680, 26 Feb / 30 April 1687, 18 May 1689 — Schou s. 124, 127, 536 read on the page images; Mordhorst); 20 keys (`hede-1957-kronemoenten-2-krone-1675-*`, `-reskript-1675-kommercekollegiet`, `-undtagelser`, `danskmoent-hede-c5h72/73/68-*`, `schou-1795-bd1-s124/s127/s536-*`, `mordhorst-c5mord-1674/1675/1676/1680/1687/1689-*`); register rows 1674–1689 rewritten with keys; FINDINGS §A4 +2 (the 2 Krone's `kind: gedenk` and the card wording; `c-0a481b96` Mark 1676 under 9¼), §D +1 (the ducal Holstein 4 / 2 Mark at ⅞ in 1687). **Thirty-seventh dossier done:** `instruments/1684_1690_reskripter_udmoentning.md` — the four minting reskripter (Mordhorst's digests only): Kongsberg ¾ Kroner ¼ 2 ß at Christiania (19 Jan 1684), København 100 000 rd. Kroner + 10 000 rd. small coin at 11⅔ rd. (17 April 1686 — the grid read off Hede 84–87: 2 ß 192 / 5½ lod = 11,636, 1 ß 210 / 3, ½ ß 350 / 2½, Hvid 420 / 2 = 11⅔ exactly; Hede's «Udmøntet» sums are the order's; ≈ 2 245 kg fine in Kroner, 201 kg in small coin), Kongsberg ½ specie ⅜ Kroner ⅛ 4 / 2 ß (7 July 1686 — the Kongsberg mint's first programme; Barth moved 1686 per Hede Norge 40, Galster 1973 «1685 (1695)» flagged), 100 000 rd. Sletdaler 60 / 30 / 10 (26 Oct 1690); Christiania struck the 1686 grid's 2 ß from 1684 (Hede Norge 59). 12 keys (`mordhorst-c5mord-reskript-1684/1686-7-juli/1690-*`, `danskmoent-hede-c5h82/87/88-*`, `-nc5h37/40/59/67/70-*`, `galster-1973-s48-kongsberg-flyttet`); register row 1684/1686/1690 rewritten; FINDINGS §A4 +2 (the 1686 small coin under 9¼ as a tier of its own; Krone-grid Kroner / Mark / 2 Krone 1684–91 under 9¼), §B +3 (Kongsberg Kroner / Mark 1686–99 under 9¼ with two `kind: scheide`; the Norwegian 2 ß / 1 ß on the 1686 grid; the Christiania Schydtz pieces Tn1 / Tn2). **Thirty-eighth dossier done:** `instruments/1695_reglement_24_8_4_skilling.md` — the Reglement 4 May 1695 (Schou's footnote only; not in his 1695 chronology, not in Mordhorst; text not in hand) and its grid read off the coins: 8 ß 76½ and 24 ß 25½ to the 9-lot mark, 4 ß 85 to the 5-lot mark = 1 088 ß = **11⅓ Rdl. kurant per mark fine** — Hede's «11,333 rigsdaler kurant» on the 8 ß 1694/95–1713 (København 50 000 rd., Glückstadt 760 000 rd., Kongsberg), the 4 ß 1727–30 and the 24 ß 1731–43; **the `11_333_thaler` card's «etabliert 1726» start and «≈ 730–750» fineness do not match the coins** (rate from 1694/95; alloys 9 and 5 lod) — card untouched, waits on the 1726 dossier (§1d). 12 keys (`danskmoent-hede-c5h113/114/127/128-*`, `-f4h42/52/58-*`, `-nf4h6-*`, `-c6h6/7-*`, `danskmoent-galster-24skill-1714-1731`, `galster-1973-s48-rigsort-hovedmoent`); register row 1695 (4 May) added; FINDINGS §A4 +2 (the 11⅓ rate from 1695 with the 1694–1715 8 ß under 9¼; the 1696 Prøvemønt `dk-tid-96999`), §D +1 (Glückstadt's 760 000 rd. of 8 ß 1694–97). **The five §1 folds done (2026-11-05):** 1582 (12 Feb, rosenobel 3¾ daler — Secher II nr. 277) and 1586 (6 June, Norway dues 4 Mk for 3 — Wilcke 7-6 s. 386) into `1582_…` §6; 1605 (17 March, the 1602 tariff re-enacted — Secher III nr. 208) into `1602_…` §6; 1645/46 (Gottorp: no more than 10 Marck in the new Markstykker) into `1620_…` §6; 1660 (18 April Patent, 20 Sept Patent «Absetzung der Cronen» 32 → 28 ß l.) into `1640_…` §1 as P1 / P2; 1693 (25 Feb, Kongsberg specie 6 Mk 8 ß — Schou s. 665 read on the image) into `1692_…` §6; 8 keys (`secher-ccd-2-277-*` — the first Secher II key, `secher-ccd-3-208-*`, `wilcke-1950-kap7-6-frdg-1586-*`, `wilcke-1924-kap3-2-hertug-1645-*`, `wilcke-1924-kap3-3-patent-1660-*` ×2, `schou-1795-bd1-s665-*`, `mordhorst-c5mord-1693-*`); the seven register rows carry their keys. PLAN §1 is now ☑ 40 / ◐ 10 / ✖ 8 / ☐ 0 — every A/B item 1480–1700 has a dossier or a fold. **Thirty-ninth dossier done (2026-11-05):** `instruments/1726_forordning_kurantmoentfod.md` — the Forordninger 15 / 31 July 1726 are REDUCTIONS of the 1711–25 war coin (12 ß → 10, six 2 ß → 10, 16 ß → 15 = 11 1/9 / 11¼ Rdl.; Mordhorst's note attributes the 11⅓ foot of the 8 ß to the «møntanordning af 4. maj 1695»); the foot was KEPT by Resl. 4 Jan 1727 after the Kommission split 11 1/9 vs 11⅓ (Wilcke III s. 50–53); Norwegian 8 ß 7½ lod (Resl. 25 Jan 1727), København 4 ß 85 / 5 lod (Kontrakt 7 Aug 1727), the trial 2 ß 1726 on the 1686 model; the Rentekammer 1731 calls 8 ß 9-lødige at 11⅓ «den forrige og gamle vedtagne Møntfod». **Wilcke III (1927, Kurantmønten 1726–1788) added to the cache** — `scripts/cache/wilcke/kurantmoenten_1726_1788_1927/` (PDF 404 pp. from danskmoent, ABBYY text, printed = pdf + 3 to s. 322, + 2 after; record `wilcke-1927`, README) via the add-source-work skill; 18 keys (`mordhorst-f4mord-1726/1727-*`, `wilcke-1927-s50…s67-*`, `danskmoent-hede-f4h43/44/47-*`, `-nf4h17-*`, `danskmoent-galster-nedsat-1726`, `galster-1973-s37-*`); register §1d opened (1726 ×5, 1727 ×3); PLAN §1d opened (1726 ☑; 1731 Rigsort, 1739 Reglement, the war orders 1711–25 ☐); FINDINGS §A4 +2 (**the `11_333_thaler` card's «eingeführt 1726» / «730–750 ‰» are wrong on the sources — origin 1695, reaffirmed 4 Jan 1727, fineness 9 / 7½ / 5 lod by sort; the war coin 1711–25 under 9¼**), §B +1 (Kongsberg 8 ß 1727–35 unsorted). **Fortieth dossier done (2026-11-05):** `instruments/1731_rigsort.md` — the Rigsort's founding act is **Christian VI's Resolution of 16 April 1731** (Wilcke III s. 70, quoted in full): 100 000 R. Kroner «af 10 3/4 lødig Sølv til 10 R. 40 8/43 ß» (the 1671 grid) and 100 000 R. kurant in 24 ß «af 9-l. Sølv til 11 1/3 R.» (25½ to the mark, 9,171 g — the 1695 / 1727 foot), the king «opfandt 24 ß eller Rigsort» without Plessen's proposal for the profit on it; Kontrakt 19 May 1731 (silver 11 R. 8 ß; 2 % / 500 R. Slagskat); the Rejsedaler 1732 on the 1692 fine-Krone reglement; Resl. 27 June 1732 (reduced 2 ß → 24 ß, monogram type Hede 7); the Rentekammer's Forestilling 24 Feb 1731 in full. 14 keys (`wilcke-1927-s62…s75-*`, `mordhorst-c6mord-1731-placat-cron-lagie`, `danskmoent-hede-c6h4/c6h5-*`, `-nc6h2/3/4-*`); register §1d +7 rows (1731 ×4, 1732 ×2, 1734); PLAN §1d 1731 ☑, 1734–56 ☐; FINDINGS §A4 +2 (**Krone 1731–32 under `kronemont_fine`, the Rejsedaler under 9¼, the Rigsort `kind: scheide`, a 3,48-g «24 ß»**), §B +1 (Kongsberg Rigsort unsorted; Kongsberg Krone 1736 under 11⅓). **41st dossier done (2026-11-05):** `instruments/1734_1756_rigsort_smaamoent.md` — the Rigsort's later life 1734–56 and the small-coin acts: Resl. 29 July / Kontrakt 15 Nov 1734 (København 1 ß 3-lødig, 304 11/16 to the mark, 16 R. 89 ß), Indstilling 29 July / Resl. 19 Aug 1734 (Kongsberg 24 ß on the 1731 grid), **Resl. 1 June 1739** (Kongsberg 2 ß 5½ lod at 11 R. 61 1/11 ß = the 1686 grid, 1 ß 3 lod at 16 R. 89 ß; held 26 Jan 1740) — Schou's «Regl. 1 Jun. 1739» = this Resolution (hypothesis, §8.1), Forordning 23 Nov 1737 (Krone = 68 ß kurant), Resl. 11 Nov 1745 (copper ½ ß 128 to the pound), Resl. 7 March / 2 Oct 1747 (Kroner 13⅓ lod at 10 R. 38⅖ ß; issue rates), Resl. 24 March 1750 (the new mint's 24 ß / 2 ß), 1750–56 orders; Wilcke's tables s. 104–105 read from the image (876 421 R. in 24 ß 1731–56). 40 keys (`wilcke-1927-s76 … s106-*`, `-s254/255/256-*` (PDF only — no danskmoent chapter page for the Norwegian section), `mordhorst-c6mord-1737-forordning-cron-agio-68`, `-1740-forbud-24-skilling-udfoersel`, `-1740-note-rigsort-11-1-3-til-1756`, `danskmoent-hede-c6h8/c6h9/nc6h5/f5h28/29/33/34/35/36/37/40/nf5h2/nf5h3-*`, `galster-1973-s38-*`). Register §1d +12 rows (1734–1756); PLAN: 1734–56 and 1739 ☑, new ☐ 1761 (the 4-lot 2 ß / 1 ß debasement, the last Rigsort coinages 1757, the Kurantdukat). FINDINGS §A4 +5 (**the 1 ß 16,927 and the copper ½ ß under `11_333_thaler` as kurant; Koch's Prøvekrone (pattern) under 11⅓; the Rejsedaler 1749 under 9¼; the København 2 ß 1750–56 in `danish_norway` unsorted; the 1747–48 Kroner under `kronemont_fine` confirmed**), §B +2 (the Kongsberg 2 ß / 1 ß unsorted, one record with two grids; the Kongsberg Rigsort's act). **42nd dossier done (2026-11-19):** `instruments/1757_1763_kurantdukat_smaamoent.md` — the war-time coinage: the last Rigsorter on 11⅓ at a loss (Resl. 22 Feb / 24 May 1757; 822 963 R. 1757–63), the Kurantdukat 75 / 21 K as instrument rows (Resl. of 1757 — date doubtful: 21 June in Wilcke's list, «11 July» in his text, the Placat is of 4 July; standard stays in `courantdukatenfuss.md`), the Bank's mint (Resl. 5 May 1759; 165 910 R. in 1 ß 1761–64 = Hede's «W»), **Resl. 22 June 1761: 2 ß 4-lødig, 203⅛ to the mark, 16 R. 89 ß** (Kongsberg 2 ß and 1 ß both 4-lødige; struck dated 1761 to 1774), the 8 ß 1763 on the 1695 grid. 17 keys (`wilcke-1927-s106/s109/s110/s121 ×3/s122/s124/s152/s165 ×2/s256-*`, `mordhorst-f5mord-1757-*` ×2, `danskmoent-hede-f5h22/f5h38/nf5h4-*`). Register §1d +9 rows (1757–1765); PLAN: 1757–63 ☑, new ☐ 1764–88 «Tilløb til Speciemønt». FINDINGS §A4 +3 (the 2 ß «1761» unsorted in `danish_norway`; the 1 ß final joining royal-mint and Bank issues, `kind`; the 8 ß 1763 right), §B +1, §C +1 (Kurantdukat single phase). NB: the scratchpad was wiped between sessions — `add_keys_*.py` of earlier dossiers and the danskmoent `w3*.htm` downloads are gone; `add_keys_1757.py` carries the helpers inline. **43rd dossier done (2026-11-19):** `instruments/1764_1787_speciemoent_tilloeb.md` — København 1764–87: Resl. 12 Nov 1764 (specie 14 lod / 9¼ from the Kongsberg Brandsølv, quoted), the unstruck Kurant-Rigsdaler of Feb 1765, Resl. London 1 Oct 1768, Schimmelmann 1769 (1 Specie = 1 R. 10 l. ß), **Forordning 2 Jan 1776: 1 Specie = 1 R. 22 ß dansk kurant = 1 R. 11 ß S.-H. kurant** (+0,3 % on the parity of 9¼ and 11⅓), the order of 23 Jan 1775 stopping kurant, the grids from Wilcke's table s. 162 (4 ß 85 / 5 lod = 11⅓; 2 ß 1778: 198 / 5½ lod = 12 R.; copper 1 ß «1771» 20 to the mark), output s. 163 (379 368 Specier; 799 724 R. kurant silver). 23 keys (`wilcke-1927-s122-resl-1764-*`, `-s123/s125/s129/s130/s138/s139/s140/s143 ×2/s146/s149/s151/s154/s162/s163-*`, `mordhorst-c7mord-1773/1775/1776-*` — built with the c7mord archive copy, `danskmoent-hede-f5h27/f5h39/c7h33/c7h37-*`). Register §1d +10 rows (1764–1782); PLAN: 1764–87 ☑, new ☐ the duchies' mints (Altona, Rethwisch) and the Speciesbank 1788. FINDINGS §A4 +4 (**½ Krone 1771 under 11⅓ while the Krone is under `kronemont_fine`; the 32 ß 1775 a trial piece; the 2 ß 1778 on a 12-R. grid**), §D +1 (Hede's joint København / Altona types whole in `royal_holstein`). **44th dossier done (2026-11-19, §2):** `instruments/1535_kursaechsische_muenzordnung.md` — the Saxon «Müntz Ordnung» of 15 April 1535 **read from the manuscript** (T.K. 160 images 8–16, cached scan; crops made with PIL, numerals enlarged): joint order of Johann Friedrich and Duke Georg after the Freiberg agreement of 1534; Guldengroschen 14 lot 8 gren, 8 to the **Erfurt** mark (Wilcke: «M c.»); Zinsgroschen 88; **Dreier 197⅓, not Wilcke's 117** (the document's stated yields 8.15.2 / 8.16.10 / 9.5.3 fl.gr.d recompute only so; Brandsilber at 15¾ lot); Pfennig 37 to the lot. 4 keys (`rigsarkivet-tk160-1535-*` ×3 — first keys on the Rigsarkivet folio; `wilcke-1950-kap4-s260-sachsisk-moentordning-1535`). Register §2 row rewritten; ⚠ correction notes added to `moentordning_1541.md` §6 and `sources/rigsarkivet_tk_160_diverse_moentsager.md`; FINDINGS §E +1. Open: Erfurt mark's weight, the Freiberg date (Luce / Lucie 1534), the untranscribed «Ordenung» articles. **Fold done (2026-11-19):** the Lower-Saxon Kreis resolutions of 1614 (Halberstadt) and 30 Sept 1617 (Braunschweig: 2 ß l. 90 / 7½ lod; Rigsdaler 40 ß l.) → `1619_kroneskilling_instruks.md` §6.1, 3 keys (`wilcke-1919-s39 / s162 / s163-*`), register §2 +2 rows, PLAN ☑. Next: §2 (1495 Worms, 1524 Esslingen, 1551, 1559 Reichsmünzordnungen — Hirsch, *Münz-Archiv* Theil I (to 1559) and II (1560 ff.) are in the cache and the corpus since 2026-11-19 as `hirsch-1756-1` / `hirsch-1756-2`; tesseract-on-Fraktur text — search finds the document, figures and quotes are read from the page image, and rendering a page of these PDFs takes ~20 s) or §1d (Altona / Rethwisch / Speciesbank 1788; the war orders 1711–25) — curator's pick; the `11_333_thaler` card rewording stays a curator call with the keys ready. **45th dossier done (2026-11-19):** `instruments/1524_reichsmuenzordnung_esslingen.md` (9/10) — the Esslingen Reichsmünzordnung of 10 Nov 1524 read whole from Hirsch I S. 240–248 on the page images: Güldener 8/M at 15 lot, Groschen 136/M at 12 lot, klein Gröschlin 366/M at 8 lot, new gulden 89/M at 22 Kt with the Rhenish gulden «nit mer gemüntzt»; § 49 names ducats as foreign gold (FINDINGS §C row on the Reichsdukatenfuß card); 10 keys. **46th dossier done (2026-11-19):** `instruments/1551_reichsmuenzordnung_augsburg.md` (9/10) — the Augsburg Edict of 28 July 1551 with the recess of 14 Feb and the Valvation report, Hirsch I S. 320–365: Guldiner 72 Kr. 7½/M at 14 lot 2 gr; Lower-Saxon Landmünzen (Lübische Schilling 109½/M at 7 lot, 24 = 60 Kr.); Thaler 68 Kr.; Rhenish gulden kept; the Schleswig and Hans gulden and the Hamburg / Lübeck ducats rated by name; 16 keys; three FINDINGS rows (Reichsdukatenfuß card wording, the Schleswig St Andreas gulden untraced, the Lübeck chronology's 1551 Pfennig). «neunthalben» = 8½, «achthalb» = 7½ — mind the old half-counts when reading these texts. **47th dossier done (2026-11-19):** `instruments/1495_wormser_reichsabschied.md` (9/10) — the Rhenish electors' treaty of 15 Nov 1490 (Hirsch VII no. LII; vol. VII brought into the cache and corpus as `hirsch-1761-7`) and the gold clauses of Worms 1495, Lindau 1497, Freiburg 1498, Augsburg 1500, Frankfurt 1509 (Hirsch I): 107 per 1½ mark at 18½ Kt throughout; in Hirsch's extracts the ORDER is Freiburg 1498, Worms is a list of points, and 1500 / 1509 say nothing was carried out; Lübeck is a deposit town of the electors' needle; 10 keys; FINDINGS §C row on the cards' «Wormser Reichsabschied 1495». **48th dossier done (2026-11-19):** `instruments/1559_reichsmuenzordnung_augsburg.md` (8/10) — Ferdinand I's edict of 19 Aug 1559 (Hirsch I S. 383–404) and the Thaler paragraphs of the 1566 recess (Hirsch II S. 25–29): Reichsguldiner 60 Kr. 9½/M at 14 lot 16 gr; Rhenish gulden 72/M at 18½ Kt, 75 Kr.; ducat 67/M at 23 Kt 8 gr, 104 Kr.; the Schleswig and both Hans gulden forbidden after six months; Thaler 1566 8/M at 14 lot 4 gr, 68 Kr.; 14 keys; two FINDINGS rows (§E). §2 is now complete except 1667 Zinna / 1690 Leipzig (sources not yet looked for in the cache). Next: those, or §1d duchies (Altona, Rethwisch, Speciesbank 1788; war orders 1711–25) — curator's pick. Rendering tip for the Hirsch PDFs: pdftoppm ~25 s per page, a PNG still being written fails to open — re-save smaller with PIL once the next page has started. **49th dossier done (2026-11-19):** `instruments/1667_1690_zinna_leipzig.md` — the Zinna recess of 27 Aug 1667 (10½ Thaler from the fine mark, large and small sorts; Reichsthaler untouched) and the Leipzig recess of 16/26 Jan 1690 (12 Thaler in ⅔ and ⅓, interim to Michaelmas) from Hirsch V (1759; added to the corpus as `hirsch-1759-5`, pdf 19–377 = S. 1–359, pdf 378–473 = S. 362–457), with the Saxon mandate of 4 March 1690 and the Lower-Saxon recesses of Hamburg 16 Sept 1691 (back to the Reichsthaler at 60 → 54 → 48 ß l.; Danish Kroner at Lübeck / Bremen / Hamburg to Easter 1693) and 6/16 July 1695 (Reichs-Sorten at 9¼ Thaler from the fine mark; Albertus 9⅗); 15 keys; 8/10 — neither recess prints a fineness or piece count (Zinna «Rotul», Torgau documents S. 291 / 296 unread). FINDINGS §E: both `german_fuesse.yml` cards against the prints, the 1695 attestation of 9¼, Lübeck / Hamburg 1691–93. **PLAN §2 is now complete.** Next: §1d duchies (Altona, Rethwisch, Resl. 8 Nov 1786, Frdg. 29 Feb 1788 — check for an existing S.-H. Courant dossier first) or the war orders 1711–25 — curator's pick. **Queue file:** `docs/research/instruments/PLAN.md` (added 2026-10-13 on the curator's request) — chronological checklist of every instrument, ☑ 13 done, ~30 ☐ A/B items 1523–1695 + 6 Imperial, and a §3 of non-instrument follow-ups; pick the next dossier there and tick it in the same commit. **50th dossier done (2026-11-19):** `instruments/1768_1788_altona_rethwisch_speciesbank.md` — the duchies' mints and the Speciesbank (Rethwisch 1761–62 and 1769–70; the Altona concession of 18 April 1768 laid down and the royal mint of 1771; Poppenbüttel, Resl. 15 March 1786; Resl. 8 Nov 1786; the Verordnungen of 29 Feb 1788: 100 Species = 125 Rthlr. S.-H. Courant, 1/1–1/24 at 9¼ on four alloys, 2 Sechsling at 13 Rthlr. Courant). **Wilcke IV (1929) is now in the cache** (`wilcke-1929`, slaegtsbibliotek.dk PDF; s. 17–160 = pdf + 2; in its print the small 3 of a fraction looks like an 8 — read fractions at 300 dpi or more). 26 keys; 5 FINDINGS rows in §D (the ⅙ / 1/12 / 1/24 under two phases and kinds; the 2 Sechsling and the Albertsdaler under `11_333_thaler`; mint [Kopenhagen, Rethwisch]; Hede's ⅔ fine weight 18,855). The prints of 1776 and 1788 and the 1768 concession's text were not found online. PLAN §1d: only the war orders 1711–25 remain ☐; with Wilcke IV in hand the Speciesbank of 1791, the Forordning of 5 Jan 1813 and the Altona coinage 1813–45 can be planned (register §1d continuation). **51st dossier done (2026-11-19):** `instruments/1710_1725_krigsmoent.md` — the war coin 1710–25 (12 ß 13⅓, 16 ß 12 Rdl., 2 ß and 1 ß on the 1673 grids, Kurantdukat 1714, Glückstadt 1714, Rendsburg 1716), **scored 7,5/10**: the orders' texts are in Axel Nielsen, *Specier, Kroner, Kurant* (1907), not in hand and not found online (1973 reprint exists) — getting a copy would lift it. 12 keys, 4 register rows, 2 FINDINGS rows. **PLAN §1d is now complete** as planned on 2026-11-05; the rest of the 1700–1914 tranche (Speciesbank 1791, Frdg. 5 Jan 1813, Møntlov 1873, the duchies after 1788 — Wilcke IV is in the cache) still needs its register rows before dossiers are planned. **Register 1790–1914 opened (2026-11-23):** `ordinances_register.md` has three new blocks — §1d continued (1790–1812: 14 rows from Mordhorst c7 and Wilcke IV), §1e (1813–1848: 7 rows from Wilcke IV, retelling), §1f (1854, 1873: placeholders, **no act seen**). `PLAN.md` §1e lists six dossiers to write (Speciesbank 1791 and the specie in the kingdoms; the small coin of the collapse 1801–12; **Frdg. 5 Jan 1813**; the Rigsbank small coin 1836–44; Rigsmønt 1854; Møntlov 1873). Missing sources: Mordhorst's Bilag after 1807 (danskmoent's f6 / c8 / f7 pages are stubs), Wilcke V (1845–1914), the prints of 1788 and 1813. Our note `dk_kronefod_1873_research.md` dates the Scandinavian convention «5 May 1873» — unverified. **52nd dossier done (2026-11-23):** `instruments/1813_forordning_pengevaesenet.md` — the Forordning of 5 Jan 1813 (§ 5: 18½ Rigsbankdaler from the mark fine, 6 Mark = 96 ß; 6 R. K. for 1 Rbdlr.), the copper and tokens of 1813–14, the 14-lot alloy (Resl. 31 March 1814), the Forordning of 31 July 1818 — **8/10, one witness**: the act's text was not found online (danmarkshistorien.dk's page is gone), every clause is Wilcke IV's rendering. 11 keys; 2 FINDINGS rows (Rigsbanktegn in the coin table; `denmark.yml`'s «§10»). PLAN §1e: three writable rows left (Speciesbank 1791–96; the small coin 1801–12; 1836–44). **Next:** Stage 5 — cite the new keys from `denmark.yml` / `fuesse.yml` where acts are named without refs (1514 ×3, 1524, 1609, 1658, 1671, 1675, 1692 — see the plan) and the Wayback pass (Wilcke_1.pdf SPN pending; w2a6/w2b3/w2b7.htm, c5mord, hedekron, nb.no pages — API was 429 all session); then the 1700–1914 tranche (1480 → 1497 → 1547 → 1572 → 1582 → 1602/1604 → 1618 → 1624/25 → 1643 → 1671 → 1692).
- **Stage 4, dossier 53 (2026-11-23):** `instruments/1791_1796_speciesbank_specie_i_kongerigerne.md` — the Dansk-Norske Speciesbank (Aabent Brev and Octroy 16 Feb 1791; Frdg. 24 June 1791 § 7 «til 9¼ Rdlr. af Marken fiin»; Octroy § 8: notes redeemable in Kurantbank notes at the course), the Patente of 1793, Resl. 11 July and Pl. 3 Dec 1794 (1 R. Sp. = 1 R. 24 ß dansk Courant, one-sided), Pl. 15 July 1795 (⅔–1/24 and the 1/15, 8-lot), Pl. 27 April 1796 (the ⅕, 11-lot), the acts of 27 May 1796; output Kongsberg 300 885 + København 914 474 + Altona 945 072 whole specie. 8/10; 15 keys (`mordhorst-c7mord-1791-…`, `-1793-…`, `-1795-…`, `-1796-…`, `wilcke-1929-s78-…`, `-s79-…`, `-s87-…`, `-s89-…`, `-s90-…`, `-s132-…`, `-s151-…`, `-s153-…`, `danskmoent-hede-nc7h7-…`); 8 ⚠ (⅕ Sp.: «32» / 7,310 g against 11-lot at 46¼ = 7,355 g, Hede repeats Wilcke; «604» vs «640» shares). No act read in its own print. **Four FINDINGS rows (§D), curator calls:** three Kongsberg specie classes in `seed_unsorted` with acts now known; 1/15 Sp. `kind: scheide` against the act's 9¼; the ⅕ Sp. reading; København / Altona specie of 1795–1801 in `royal_holstein`. Next writable PLAN §1e rows: the small coin 1801–12; 1836–44.
- **Stage 4, dossier 54 (2026-11-23):** `instruments/1801_1812_smaamoent_og_kobber.md` — the small coin of the collapse: 2 ß at 13 rd. (Pl. 4 Feb 1801), 4 ß at 15 rd. (Pl. 25 Sept 1807), ⅙ R. «Frivilligt Offer» (15 → 19 rd.) and silver 1 ß at 19 rd. (24 Dec 1808), Norway's 8 / 4 ß at 19 rd. and copper at 84 / 112 ß the pound, København's copper 2 ß (96 the pound, Pl. 13 July 1810), 3 ß and 1 ß (Pl. 6 April 1812), 12 ß on the 1 ß of 1771 (Pl. 17 Oct 1812); outputs of the three mints. 7,5/10; 13 keys (`mordhorst-c7mord-1801-…`, `-1807-…`, `wilcke-1929-s112-…` … `-s152-…`); 10 ⚠ (Norway's 4 ß 41 800 vs 81 800; «162 2/37»). Acts of 1808–12 only in Wilcke's retelling (Mordhorst ends 4 Dec 1807). **Four FINDINGS rows (§D):** four classes in `seed_unsorted` with acts now known; copper with `kind: kurant`; trial pieces (1 ß 1809, 4 ß 1812) in the data; København copper in `royal_holstein`. Also: the Altona rows of Danish specie are now dated from the joined table (912 231 in 1796, 32 841 in 1802) — dossier 53 Q5 answered there. Remaining writable PLAN §1e row: 1836–44.
- **Stage 4, dossier 55 (2026-11-23):** `instruments/1836_1844_rigsbankskillemoent_og_dobbeltmoent.md` — the Rigsbank Scheidemünze at 21 Rbdlr. (4, 3, 2 Rb. ß; Bekg. 9 Sept 1836), Finansdeputationens Bekg. 18 Dec 1841 (Rbdlr. = 30 Schilling Courant; 32 / 16 / 8 Rb. ß chief coin with 10 / 5 / 2½ Schilling; 4 and 3 Rb. ß at 21; copper 2, 1, ½ and the ⅕ Rb. ß; crown and orb), the Verordnung of 26 June 1844 (§ 1–5 printed in full by Wilcke) and the circular of 22 Aug 1844; plus the Altona acts of 1813–31 (Frederik d'or, Lauenburg ⅔). 8/10; 9 keys (`wilcke-1929-s364-…`, `-s380-…`, `-s390-…` ×2, `-s395-…` ×2, `-s396-…`, `-s397-…`, `-s399-…`); 9 ⚠ (the Altona table books the 1836 small coin under 1826; «16 6/16»; «1,087»). **Four FINDINGS rows (§D):** 16 / 8 Rb. ß kind and phase; copper Rb. ß `kind: kurant`; `fuesse.yml` «Forordning af 18. december 1841 … skilling rigsmønt»; the 21-Rbdlr. foot absent from the card. **PLAN §1e now has no writable row left:** 1854 and 1873 wait for a source (Wilcke V, Lovtidende).
- **Stage 4, dossier 56 (2026-11-24):** `instruments/1873_moentlov_og_moentkonvention.md` — the Møntlov of 23 May 1873 in full text (Algreen-Ussing 1873 S. 293–301), the conventions of Stockholm 18 Dec 1872 (lapsed), København 27 May 1873 and Norway's accession 16 Oct 1875 (Danske Traktater II nr. 54, 57, 71); gold tender from 1 Jan 1874 (Bekg. 16 Dec 1873), the unit from 1 Jan 1875. 8,5/10, 12 keys; § 4.5 the output total 1873–1914 from Statistisk Aarbog 1914, Tabel 84 (cache `927dab948`; the yearly series only in Wilcke V, no free scan). **New in the cache and corpus the same day** (commits `8f9788980`, `6add332d7`, `3bf31a4db` in the submodule): Lovsamling for Island 15 and 21, Danske Traktater II, Departementstidenden 1854, Gesetz- und Ministerialblatt Holstein-Lauenburg 1854, Algreen-Ussing 1873, the danskmoent pages of Wilcke V (s. 15–70 only) and Christensen's registers 1813–1954 — danskmoent answers curl with a browser check; the pages were taken through the built-in browser. Findings: «5 May 1873 (Stockholm)» in the `kronefod` timeline bar has no source; card wording; silver / bronze `kind: kurant`; Krone records in `seed_unsorted`. **Next:** the 1854 «Rigsmønt» dossier — all texts in hand (Lov, both Patents, Bekg. of 10 Feb 1854; Wilcke V w5b–w5c). Open: Wilcke V Andet Afsnit (output 1875–1914).
- **Stage 4, dossier 57 (2026-11-24):** `instruments/1854_rigsmoent_lov_og_patenter.md` — the Lov of 10 February 1854 (Rigsbankmøntfod → Rigsmøntfod, 18½ unchanged), the Patents for Slesvig and Holstein of the same day (Courant small coin no tender from 1 April 1854, taken at 3 Skilling the Schilling; list of lawful coin; Verordnung 26 June 1844 repealed) and the Bekendtgørelser (Dobbeltrigsdaler, ½ Rigsdaler at 37 from the mark fine; types 16 Feb, 25 April, 8 Sept), all read on page images (Departementstidenden 1854, Gesetz- und Ministerialblatt 1854). 8,5/10; 13 refs_pool keys. **For the curator:** our «31. Juli 1854» (18½ card, DK and S-H timelines) is in no source — four rows in FUSS_REVIEW_FINDINGS (the date; `c-58c91255` mixing ½ and 1 Rigsdaler; records to tidy; trial pieces in seed_unsorted). The PLAN §1e queue is now empty except the source tasks (Wilcke V in print, Mordhorst's Bilag, the Lov of 4 June 1856 and its Bekendtgørelser).
- Not done: TODO.md entry «§ordinances register» (TODO.md was dirty from a parallel session when this was written — add it when clean). Secher printed-page ↔ PDF-page offsets per volume still to be fixed when the first rows are written.

## 2026-10-13 — Guldgyldenfod (Denmark) citations: audit + fixes 1–4 done

- New skill **`fuss-cite-audit`** (`ef3e292`): every citation of one Fuß on one page (timeline, card, details, coin Note), languages from the site profile. Run: `fuss_cite_audit.py --fuss rhinsk_gylden_fod --location denmark`.
- Notes rewritten earlier today: 18 Guldgyldenfod coin notes (`ced0fb6`), `mintmasters` schema field (`9fc7e4b`, not rendered), JSJ_HdY.pdf in cache (`a8c438e` submodule → `d7e6de3`).
- Audit fixes (curator «пункти 1–4»): `457fea0` 1rhinsk split · `be8e392` wilcke1-1602 split (3-daler passage is p. 82, not 81) · `36e8199` Wilcke 6 keys one passage each + w6a archive · `d25dab2` Harck / Wilcke 1924 / Wilcke 1950 (1563) · `3a7b660` 17 keys translated; Kongebrev 1524 vs Nobelfod overlap resolved; 8-Gylden-fod now cites the Sølvgylden table row p. 187. Point 2 (f2h7g/f2h7f overlap) was a false positive — overlap check now compares only same-URL keys (`56e16a7`).
- Then (same day): `9e2f4c6` phase III «received», not «loan» (curator) · `0ce59e2` Møntordning 1514 gold/silver lines split (8½-Gylden-fod now cites its own Sølvgylden key), c4h29 total marked computed · `f17013b` archive copies for all Guldgyldenfod web links (Save Page Now today: Wilcke 7-3/7-4/7-5, ReinhJunge.pdf — older snapshots were cut at 1 MB), c3g131 URL fixed (chr/, not galster/chr/), canonical translation labels.
- Audit now: 67 keys, high 4 / medium 1 / low 21 — all remaining are detector false positives, NGC (no archive possible, §13.20) and long quotes accepted as single passages (curator: length is a guideline). **Guldgyldenfod citations: done.** Open aside: 8½-Gylden-fod description cites Skilling 96/M 5¾ Lod and Hvid 222/M 4½ Lod to the 1514 silver key, but p. 153 shows Skilling 6 Lod «22 Kast» — check when that Fuß is next.
- **Not pushed** — cache submodule `a8c438e` first, then main.

## 2026-10-12 — Nobelfod (Denmark page) practically finished: the reference card

- **Curator 2026-10-12:** the Nobelfod section of the Denmark page is practically complete and is now the MODEL for the other Fuß cards — structure (description, Grundwerte, phases with period texts, timeline bar), register, and citation shape. Status note at the top of `docs/research/nobel_fod.md`.
- Bibliography finished today: `c686cdf` (missing translations, archive copies for all web links incl. Wilcke 7-2 saved to Wayback, #6/#14 passage overlap removed, quote trims), `059b33b` (cite what you read: danskmoent reproductions of Ernst cited without print page; «NNÅ 1948, s. 1–38» named). Rules + linter: skill `cite-source` (`68d2601`, `5ba96e2`).
- **Next candidate:** Guldgyldenfod — `cite_helper.py --fuss rhinsk_gylden_fod --location denmark` shows many Danish quotes untranslated (pool and period texts).

## 2026-10-12 — KMM web page under an id can be another object (SOURCES §13.19) — closed

- **Done, local (not pushed):** `c8172b5` (SOURCES §13.19) → `c686bde` (class C: no enrichment when inventory prefix/base differ; ref names both inventories) → `1f02448` (inert 405179 mint erratum dropped) → `4c40573` (`_RAADATA_INCOHERENT_IDS` 167065/167067/167107/167151; superseded bare refs dropped, 46 `_recorded_removals`) → `bfbbeb3` (`_KMM_PUBLISHED_UNDER`: 403404→818690, 404261→830521, 404262→830522 as second source) → this commit (ref note for every suffix-only mismatch too, 174 refs; `audit_kmk_raadata_mismatch.py`).
- **After any KMM re-harvest:** run `scripts/maintenance/audit_kmk_raadata_mismatch.py`; exit 1 = a new B-incoherent record → curator call, then add to `_RAADATA_INCOHERENT_IDS`. Note `merge_seed` unions `sources`, so a CHANGED ref text leaves the old ref beside the new one — clean it up in seeds + finals and record removals (see 4c40573).
- **Later:** the 46 records with no correct page are now cited without a url (wrong-object links removed, 49 recorded removals); Wayback check DONE the same day (TODO §DD → Done): 8 snapshots, all the Hulpenning since 2021 — no correct archived page; the 46 stay link-less.
- 42 class-C objects are not published on samlinger.natmus.dk at all (site search indexes the page inventory, not the API one) — no correct link exists.

## 2026-10-10 — Guldgyldenfod (rhinsk_gylden_fod) Denmark card complete

- Denmark page: description, closing, Grundwerte (Worms 1495 → 0 → Møntordning 1514 → I.a–I.d → II → III → IV), per-phase formula, sub-phases I.a/I.b/I.c/I.d with per-phase fine + rough targets. Full state + rationale: `docs/research/rhinsk_gylden_fod.md` §10, §15–§17.
- Open: Schleswig-Holstein card for this fuss NOT reviewed (old refs, «25 February 1524»); MB 57 parameters unknown; Galster 59 has two finals (bruun-4056/4057), possibly a duplicate.
- Parallel sessions: stranded classification decisions (5 Christian IV Haderslev coins); NGC «Sch#» → Schulten.
- Local commits not pushed since the last «пуш».

## 2026-10-09 — NumisMaster «Sch#» is not Schou

- **Done, local (not pushed):** `2af70f3` (parser key `sch`; builder writes `catalog.others` «Sch# N», also from the legacy `schou` key in unre-parsed caches) + `ad1d9c6` (12 royal_holstein seeds edited in place — `merge_seed` deep-merges catalog, so a re-seed never clears an old `schou`; 12 removals recorded). Galster 122 / 131 finals now show only Schou 1-4 / 1-7.
- «Sch#» = probably Schulten 1974 — NOT confirmed (Krause abbreviation list not reachable online). If confirmed, promote `others: Sch# N` to a `schulten` key. «Sch#1542-43» (MC_167733) breaks the 1337-1362 block — likely a NumisMaster typo, left as printed.
- Curator 2026-10-09: `unified-ngc-167747` (Goldgulden 1547, MB 57, Holstein arms obverse) is NOT Hede 14 (Flensburg 1546, portrait) — no merge.
- **Later the same day (local):** KMM «<cat> <vol|year>, nr. N» parsed to the number after nr. (`db8493a`, data `d3dca62` + correction in `d9e1f8f` — d3dca62's «13 specimens return» was a thinning artefact of stale catalogue keys); Galster 40 (apocryphal, danskmoent) split from Numista 153125 by no_merge (`ff82271`); NumisMaster da notes (`95b40ea`); yaml_io scalars via canonical_lines + residual sees quotes in machine dirs (`167b895`, `98142fc`); mint_verified dropped on empty mint in seed_merge + absorb (`2657257`).
- **Schou numbering:** our danskmoent/Hede caches fit «per ruler + year + nr» (557/566 single-year keys unique; per-ruler 418/702 reused; «hhv.» lists and «u.år» sections). Unconfirmed against Schou 1926 itself. The merger keys schou «<idx>/<ruler>» (merge_seeds_cross_source.py ~829) — false edges possible across years. Open task, not started.
- **OPEN:** Galster 40 exclusion from render (curator not yet decided); same «flag true, value empty» shape on 392 ucoin `ruler_verified` seeds and ~180 finals (diameter/fineness/weight) — unexamined.

## 2026-10-09 (later) — lost classifications: seed-keyed guard, shells settled, renames restored

- **Done, local (not pushed):** `03b64fc` verify_reflow SEED DECLASSIFIED (seed-keyed: a seed classified at HEAD that is seed_unsorted now = loss; excused only by exclusion or `_recorded_removals` `kind: declassify`) + parsed-YAML caches (26 s → 28 s with the new pass); `ca67adb` absorb `_settle_curated_shell` (a superseded curated shell hands fuss/phase/kind/fraction + missing note/holds to its successor; Hede sub-letter successors followed when they landed in ONE class) + cross-entity citation carriers in verify_reflow; `54383ca` 21 shells settled; `7be3d1b` 11 renamed classes restored by assignment (2 Ducats 1697 phase II→III per §8.2).
- **OPEN — curator decisions, evidence in scratchpad lists of this session (regenerate by snapshot diff):** (a) five `dk-tid-*` shells in danish_realm whose successors in royal_holstein carry phase II vs their I (absorb log «KEPT … review»); (b) Hede sub-letters split across classes: Norge nc5h32/37/56/68/69 (absorb log «sub-letters split»); (c) 1 Krone 1659-1660 `unified-kmk-710043` — two former hosts (numista-143625 9_25_thaler vs km-194 kronemont); (d) ~25 fragment classes sharing a catalogue key with a classified host, 8 classes built around new Hede index stubs (eddd3e8), 6 lone KMM specimens sharing a key — merge-candidate tables; (e) second fragments of split renamed classes (kmk-157953, kmk-139642, kmk-351883, kmk-403371, NM 175635).
- 43 classified finals with no seed (23 V1 foundations, 20 KMM standalones whose seed was thinned, several duplicating a classified type) — separate task.

## 2026-10-09 — decisions stranded by entity moves; Christian IV Denning laid out

- **Done, local commits (not pushed):** `2517ba1` `de40892` `c005e67` `9a904b6` `3d07616` `79792a3` `c9f98c4` `d7581b2` `bb14a68` `07925e7`.
- **Two guards.** `audit_v2.py` I13 (in `--quick`, pre-commit Check 4): a per-entity decision (merges / no_merges / year_demote members, assignments, exclusions) filed under an entity that never applies it. A no_merge spanning two entities is inert, not flagged. `verify_reflow.py` DEMOTED IN MOVE (Check 7): a relocated / superseded / cross-entity / folded coin whose old final had a real fuss and whose host is seed_unsorted. The second one fired for real on Hede 12A in `bb14a68` — classification on a final with no assignment behind it is lost on any entity move; carry it over as an assignment.
- **Christian IV Denning** (`d7581b2`): classes A Hede 104, B KM 62, C Hede 169 = KM 6 = Schou 80-84, D KM 5.1-5.5, E KM 7, F KMM Schou 85 — all seed_unsorted (curator: the Denning is its own standard, no fuss yet). Index-poor KMM records (one Schou or Hede key) vs KM-only NGC/NumisMaster records compare catalogue as unknown and fuse on nominal+ruler+reign-span year; blocked pairwise. The mint of Hede 104 stays Glückstadt + Kopenhagen (sources disagree; curator: Glückstadt is not an error).
- **OPEN, separate tasks:** (1) 121 coins that became seed_unsorted WITHOUT changing entity (mostly specimens split off a classified class or renamed classes) and 624 once-classified seed ids that no longer exist — lists from `hist.json` (regenerate: snapshot diff of seed→final placements across git); (2) the matcher weakness itself (catalogue «unknown» between single-key records) is general, not Denning-only; (3) Hede 12A/12B vs 12C (1 Rigsbankskilling 1852/1853) are separate classes although §9.4 sub-letters of base 12 — not decided; (4) derived `fraction` on the restored Frederik II Skilling Lybsk (Hede 30A/30B) reads 1/96, which looks wrong for a Skilling (Søsling is the 1/96 piece) — check `lib/fraction_infer`.

## 2026-10-07 — Nobelfod phases reworked; refs split per passage; archive links by hand

- **Done.** Nobelfod phase 0/I titles and descriptions rewritten at phase level (denmark.yml, 4 languages). The two bundled refs (`galster-unionstidens-nobel`, 12 quotes; `wilcke-1950-nobel-ordinance`, 5) were split into 15 per-passage keys (`galster-nobel-*`, `wilcke-1950-nobel-*` / `-rigsraadets-brev-1524` / `-kongebrev-1524`), each with ONE quote + a de/en/uk translation (da: original only) and every citation repointed (denmark.yml, fuesse.yml). CLAUDE.md §5b now reads «one passage = one key»; §5a: 25 words is a guideline.
- **Archive links, manual for now.** The Galster entries carry a Wayback link (`web.archive.org/web/20250911000833/https://www.danskmoent.dk/galster/galkult.htm`, capture verified to contain the quoted text). Wikipedia practice is url + archive-url + archive-date + url-status.
- **OPEN (curator decision, to do later): a structured `archive: {url, date}` field in `refs_pool.yml`** rendered by `lib/refs_pool.py` (live link primary, «archived <date>» second), instead of hand-written `<a>` in each entry's text. Do it when more than a handful of entries need it (every danskmoent / Wilcke ref is a candidate). Use timestamp-pinned Wayback URLs, never the floating `/web/2/…` form; the availability API rate-limits (429) — a `HEAD https://web.archive.org/web/2/<url>` and reading the `Location` header works.
- **Translations of quoted Danish are ours** (the Wilcke 1524 pair, pp. 182–183, is archaic orthography — «vegne marck» read as «weighed mark»): flagged to the curator for review, not independently verified.
- fuesse.yml `nobel_fod` prose still says «за Galster» in several sentences (curator asked for no author name only in the phase descriptions) — decide whether to normalise.

## 2026-10-06 — the `mint` field cleaned of non-places; edit_coin_field fixed

Closes the 2026-09-20 task. Three sources, each with its own rule, all in code
so a re-seed keeps them, plus the finals' accumulated stale values removed and
recorded in `_recorded_removals.yml`. All commits pushed up to `1131610`; the
eight after it (`1b776d9`…`5181cf8`) are LOCAL.

**What changed**
- KMM illegible/undetermined (`ulæselig`, `ubestemt`, …) → no mint, (?) —
  `9145e18`. `Lybæk` stale on one final — same commit.
- Seed writer: mint vs mintmaster decided by the registry, not by bracket
  position («HCH (…, Zellerfeld)» → Zellerfeld + mm HCH); «;» splits as two
  mints only when the tail is a mint — `2c8cc37`, `4b9cbde`. ucoin page headers
  «Mintage»/«Mark» dropped; «Clausthal-Zellerfeld» kept but unverified (held via
  `_curation_holds`, because the writer's sources-imply-mint rule re-promotes
  it), beside a constituent it yields to it — `2c8cc37`, `e4322c2`, `f7527f2`.
- Registry learned 12 mint towns, all `entity: None` (routing-neutral).
- KMM `_split_place`: «Zellerfeld, Goslar; X» / «København, Altona» / «&» are
  joint mints, «;» introduces the mintmaster (`1b776d9`); København+Frederiksborg
  kept but unverified, Hede names København alone (`eb2d2a4`); 310429
  «skilling» → Malmø per Galster 39 (`8f6351a`); data `5181cf8`.
- Fiala kept verbatim, «var.» included (`72cbefd`, `7aac151`); Duve «14-II»
  etc. no longer cut (`7aac151`).
- Two Löser merges with NO shared catalogue base, curator-approved on a
  merge-candidate-table: `merge_decisions/herzogtum_braunschweig_lueneburg.yml`.

**`yaml_io.edit_coin_field` was unsafe on `final/` — fixed (`91449fd`, `39a0345`).**
In final, `id` is not the first key; `fuss` … `issuing_entity` sit above it.
The old «`id:` to next `id:`» block made an edit of coin X's `ruler` rewrite the
NEXT coin's `ruler` silently. Block is now the list item; a post-write guard
re-parses the block and refuses a miss. History audited 2026-06-03 → today
(128 commits): no wrong-neighbour write found — those fields changed through
classification_decisions/absorb, not this function.

**Open — in order**
1. ~~KMM seed sync~~ — **done 2026-10-06** (`277fbf9`). The builder now applies
   `entity_routing_rules.yml` itself (`a619747`), so a plain KMM re-seed keeps
   the Gottorp/Sonderburg relocations — no separate
   `audit_entity_misclassifications` pass needed any more. Found and fixed on
   the way: «søsling, 1/96 thaler» read «søsling» as the mint (`f88eb09`,
   `f304044`, regression `0362060`); «Trondhjem» unregistered (`cfdde1e`);
   absorb's own sources-imply-mint rule re-promoted held/declined flags on
   every re-flow (`4e03f7a`). Lesson: measure a writer
   change on EVERY source's values, not the one being fixed; and re-flow from
   HEAD finals, not over a previous run's, because nominal is
   foundation-immutable and flags OR-merge with the final's own stored value.
2. ~~`Tysk`~~ — done 2026-10-06: removed from 125 finals and 3 brakteat seeds,
   builder rule `_KMM_COUNTRY_PLACES`. `Ostindisk` (kmk-469060) left as is —
   the curator is not interested in Danish India; it filters out anyway.
3. ~~`trace_coin why` and builder tables~~ — done 2026-10-06: `why` shows the
   KMM/ucoin builder tables and `_recorded_removals.yml` rows.
4. Löser candidates not merged, same shape as the two approved: ucoin 5 Thaler
   1624 KM 353 / 6 Thaler 1624 KM 354 vs IKMK 18232371 (Clausthal), ucoin
   6 Thaler 1620 KM 228 vs IKMK 18232251. Put to the curator via
   `merge-candidate-table` if pursued.
5. Notes, no action: KMM 184211 «Fiala IV, s. 194, cf. 1144» now carries no
   Fiala (cf. dropped, correct). In the Hede f2h12 class the verified Hede
   København wins the merged mint, so Frederiksborg does not show there (§4).

## 2026-09-28 — curation marks made whole; absorb now thins

**Marks.** A reading mark (`erroneous` (!) / `suspect` (*) / `template` (§))
lives on the SEED reading and flows seed → seed_unified → final. The merger
(`b122530`) and the final-layer thinner (`98422f0`) hard-coded only
erroneous/suspect, so every absorb erased the Nobel (§) marks. Both now read
`seed_merge._CURATION_MARK_KEYS`. Guards: pre-commit **Check 10**
`audit_curation_marks.py` (`666a078`, marks reach final + final is thinned) and
`tests/test_curation_marks_survive.py`. Procedure: skill **`reading-marker`**.

**Absorb thins** (`5fec228`): `thin_coin` runs in absorb's write path, so the
«absorb → thin_final_weight_lists» pairing in the 2026-09-13 / 09-12 notes
below is now automatic (`--no-thin` for debugging). The standalone script stays
for audit/repair.

**Tooltips**: marker tooltips open with a bold kind headline from `app.js`
(`da9b0b1`); reasons carry no own headline line (`6cb7be3`). Marker spans are
siblings of the value span, not children (`64bd5da`).

**KMM 439647** → 4 Dukat 1699 Hede 5 via two `_source_errata` (`c62c735`,
curator-approved).

**Departed-seed cleanup** (done same day, curator rule «take only what is
unique to the leaving source»): absorb's stale-purge path now calls
`_surgical_decontaminate`, which also strips catalogue indices. It reproduced
the hand cleanup of the 3 Dukat exactly and found one more live case
(`unified-dk-tid-163623`, KM 26.2 + ucoin source of a seed now in
royal_holstein). Only the purged id's own seed is known to have departed —
other members of a vanished class are not reconstructed.

**Pending abolished by default** (`b227e31`, `6ecfa46`, `33e05e4`): absorb's
default `bulk_promote_pending` is `all`; all 758 pending classes are now
`seed_unsorted` finals (Brunswick +703). Every one had a metal+nominal peer, so
all 758 are listed under `promoted_near_peers` in their classification_decisions
file — the merge-review backlog (likely double rows), NOT yet reviewed. 111
superseded shells dropped; 16 kept for curation (11 `_unclassified` with an own
note, 5 danish_realm `unified-dk-tid-707xx` with fuss 18_5_thaler) — review.
Rendered-page orphan citations (specimen on two rows): 292, not yet cleaned.

**Junge references (done 2026-09-29):** all «Reinhold Junge …» left the
catalogue column and returned as Skema/plate citations in `sources`
(docs/SOURCES.md §3b). Galster 105 «Reinhold Junge 76» is cited as row 16 (danskmoent typo, curator
approved 2026-09-29).

## 2026-09-24 — kronemont_chr_iv sourced to Wilcke I page by page; open items for the curator

Local, NOT pushed: `afc182c` (refs + Denmark prose), `2de0835` (card rows,
two-era accounting fractions), `70b2fd8` (1619 kroneskilling `fraction: 1/48`),
plus the Block 9 schema/grid_stops commit and this handoff. Plan:
`~/.claude/plans/iterative-napping-oasis.md`.

**Two corrections to the plan, found at the source:** the «1⅓ still short:
34,4 g vs 32,5 g» passage is Wilcke I **p. 233** (PDF 232; OCR prints «235»),
not 235; and after 1625 the Ortskrone = **½** sletdaler (32 ß), not 1½ —
OCR «1 f2»; only ½ agrees with «halv Ortskrone = 1 Sletmark = 16 ß».

**Not done, deliberately — curator decisions:**

1. **Phase III `soll_fein_by_phase` (plan Block 8.2) skipped.** The 1665
   Pumphosenkrone (.791 → 14,957 g fine) renders Δ −8 % against 16,250.
   Setting phase III's Soll to the Grove Krone 14,964 would contradict the
   rule this very file states for rhinsk_gylden_fod: «Only a dated ordinance
   may set a phase's own target … so their shortfall stays visible». No
   ordinance is known for 1665; Hede calls them «specielle udgaver». The
   real question is placement (kronemont vs kronemont_chr_iv), not Soll.
2. **`kronemont` `details` + Schleswig-Holstein copy still say «Anfangstarif
   … Aufschlag ca. 11 %» citing `danskmoent-w2ref`** — the same wrong figure
   fixed on kronemont_chr_iv (Wilcke I p. 231: 16 %, 20 % with recoining).
   Other `danskmoent-w2ref` citers (Gresham claims, guldkrone phase) were not
   verified against Wilcke II; the ref entry now at least describes the
   volume it links.
3. **`parse_hede.py::_UNIT_CANONICAL` maps `rd.kr` → `rigsdaler_kurant`.**
   Hede writes «rigsdaler kroner»; not kurant, not post-1726, 10,4 ≠ 11⅓.
   Fix map, add `rigsdaler_krone` (already in the schema docstring and on the
   two krone `hede_yield`s), relabel 28 cache JSONs + 3 seed/unified/final.
   The relabel alone moves nothing (`unit` is not rendered).
4. **`hede_yield` is populated but NOT consumed.** `_build_yield_index`
   ignores the field and still indexes `grid_stops`; the new krone values
   (12.367 / 10.5 / 13, unit rigsdaler_kurant) match no coin. Wiring it in = re-classifying ~22 coins at 10,418
   that sit on `9_25_thaler` (plus 5 at 10,4, 5 in seed_unsorted).
5. `fractions.soll_fein_g` 1/1/2/1/4/1/8 realignment to Wilcke Nr. 105–108
   (16,127 / 7,993 / 3,865 / 1,923 g) — moves Δ on ~15 rows.
6. `½ Guldkrone` `unified-dk-hede-c4h27` (gold) on this silver fuss, Δ −83,5 %.
7. `skilling danske` coins (12/8/4/2 Skilling) keyed as krone fractions;
   `km-68` 2 Kroneskilling keyed 1/48 (Corona-Danica scale) in a table on
   Hede's scale — should be 1/24; 4/8 ks likewise.
8. Phase I `year_to: 1624` vs Wilcke «Sommeren 1625» (p. 231); prose now
   says 1618–1625.
9. hintergrund 10½-Fuß resumption «1644» vs kronemont card 1649/1652.
10. Phase I description still carries KM# numbers in prose (§7a C6).

## 2026-09-22 — thinning stopped forgetting what it drops (both layers); YAML residual A + B paid

Eleven commits local, NOT pushed: `474771f` `32e51b0` `292aae7` `2de946c`
`dc944c0` `e2338b1` `71963bb` `fea6534` `c416c7e` `5e4dfce` `3c6a9af`.

Started as the YAML reformat-debt task and turned into the thinning layers.
Two inert `no_merges` pairs in danish_realm led back to §9a thinning dropping
records that nothing downstream could account for.

**Both thinning layers now record what they removed.**
`lib/seed_thin._record_thinned_from` writes `_thinned_from` on the
representative (the same record `_salvage_unique` targets), and
`thin_final_weight_lists._record_thinned_weights` writes `_weights_thinned` —
the removed readings verbatim, NOT a boolean, so `verify_reflow` can excuse
exactly those values and still block a real loss in the same list. Both keys
are in `_PRESERVE_ALWAYS_KEYS` / re-derived per pass.

**The seed-layer bucket key is now the merger's.** `_subvariant_key` compared
`nominal` and `ruler` RAW while claiming to use the merger's signals, so
«Christian 4» and «Christian IV» were two buckets, each with its own
`max_weightless` quota. Aligned it to `lib.nominal_synonyms.normalise_nominal`
+ `lib.ruler_reigns.normalise_ruler_key`; `mint` stays raw (measured: changes
nothing). The re-flow dropped 294 kmk records — 291 weightless, 3 exact
same-weight twins — with no envelope moving and every id recorded.

**Thinning no longer re-sorts the file.** It sorted output by id, which is not
how the corpus is written (only the two thinned sources were id-sorted at all;
`merge_seed` emits parser order + orphan tail). Dropping 5 records from
gottorp_duchy used to rewrite 6 127 lines; now 99, and sonderburg_duchy is not
touched at all.

**Ruler comparison key moved to `lib/ruler_reigns.normalise_ruler_key`**,
beside `normalise_ruler_name` (display form, untouched). Nominals were already
delegated. Verified identical on all 654 distinct live ruler strings.

**Three method notes, each of which cost time here:**
1. `_expand_member_against` has THREE call sites — the per-entity closure, the
   cross-entity pre-scan, and the completeness guard. Wiring the thinned index
   into one left `validate_decisions` reporting every member resolving while
   the merger silently skipped them. Wire all three or none.
2. The `absorb → thin_final_weight_lists` pairing in the 2026-09-13 note below
   is real and I skipped it: absorb re-populates the full §9a envelope, so a
   run without the thinner reads as 3 rendered coins "losing" weights.
3. A guard extracted to the scratchpad resolves `FINAL_DIR` from `__file__` and
   silently reads an EMPTY directory — it reports «0 changed» and looks like a
   clean baseline. Run a HEAD-version script from inside the repo tree.

**YAML residual**: step A (18 hand-edited files, 1 141 lines) and step B
(`_pending_merge_review.yml`, 4 187) are paid; `.git-blame-ignore-revs` now
exists (enable locally with `git config blame.ignoreRevsFile
.git-blame-ignore-revs`). Site hash was byte-identical across step A.

**Open, measured, not started:**
- **Step D — `data/v2/seed/` 10 061 lines**, 93 % of it `seed/numista` (9 203)
  + `galster` (807); kmk/ikmk are at zero through the same writer, so the
  question is why `build_numista_seed` leaves a trace when they do not.
  `v2_seed_writer.py` ~1838 only writes when something changed, so these never
  self-heal.
- **94 dead members in `_cross_entity.yml`**, absent from HEAD and from the
  current seeds — stale since the 2026-09-12 re-seed. Invisible to the gate:
  `check_member_resolution` skips `_`-prefixed files by design.
- **`_pending_merge_review.yml` is decaying.** Live (284 of its 303 candidates
  are still `seed_unsorted`) but keyed on `unified-*` ids, so in
  `confident_duplicate` only 9 of 122 PEER ids still resolve. Re-key on seed
  ids (§9b) when picking up the review.

## 2026-09-13 — foreign-crown scope cleanup (Sweden + Tier-2) and the Gottorp/Sonderburg re-route

Applied the curator rule «a polity's coins appear on a location page only for
the years the Danish king held that polity's crown» (personal union counts;
tracked by the issuing CROWN = ruler, not the physical mint city).

Shipped:
- `163ac3a` / `823c123` / `c78ef4a` — excluded post-1523 Swedish issues from
  danish_realm (12: Christian III 1535 ×3 struck by Gustav Vasa, Erik XIV,
  Johan III ×4, Ulrika Eleonora, Fredrik I, Karl XIV Johan, Gustav Vasa
  1524-1527) + Tier-2 foreign crowns (5: Æthelred II England, Stralsund civic,
  Rostock civic, August III/Poland-Gdansk, Johann Albrecht I/Mecklenburg). All
  via `data/v2/exclusions/danish_realm.yml`. Rationale in `docs/SOURCES.md`
  §13.16 (incl. the KMM-`nation`-is-collection-not-issuer finding: the
  discriminator is `authority` + the «imitation» marker — `kmk-312155`
  «Æthelred, imitation» is a Danish coin and STAYS).
- `83883c7` — year-aware Stockholm/Vesterås mint routing (post-1523 → sweden
  OOS entity), so a future re-harvest cannot re-introduce them.
- `288303e` **fix:** `audit_entity_misclassifications._relocate_misclassifications`
  now writes seeds with the canonical ruamel serializer (`_canonical_seed_yaml`,
  width 200) + reads round-trip, not PyYAML `safe_dump(width=120)`. The old
  path re-flowed every long string → a 56-coin move produced a 570 000-line
  diff (real change ~1.5k). Pinned by `tests/test_relocate_serializer_canonical.py`.
  The relocation's CUR-vs-EXP asymmetry (CUR = direct dump, never merge_seed,
  or removed coins resurrect as orphan_curated; EXP = merge_seed) is documented
  in the tool + `scripts/maintenance/README.md`.
- `66f1eb5` **data(v2):** routed 151 KMM Holstein-Gottorp + Sonderburg ducal
  coins out of danish_realm (56) + royal_holstein (95) into gottorp_duchy /
  sonderburg_duchy via two `entity_routing_rules.yml` rules (gottorp_ducal_lineage,
  sonderburg_ducal_lineage) + `audit_entity_misclassifications --apply --source kmk`.
  gottorp/sonderburg set `bulk_promote_pending: all` so the relocated
  seed_unsorted coins promote. verify_reflow: 0 losses (every removal a
  recognised relocation); converged on pass 3 of merge→absorb→thin.

**Method note that cost a full revert the first time:** the pipeline is
TWO-PASS and the thinning phase is SEPARATE. A relocation is
`audit_entity_misclassifications --apply` → `merge_seeds_cross_source --apply`
→ `absorb_seeds_into_final_v2 --apply` → **`thin_final_weight_lists --apply`**,
repeated until `git status` is clean (finals converge on ~pass 3). Skip the
thinner and danish_realm final carries the full un-thinned §9a envelope
(+4733 display:false weights) as churn unrelated to the change; measure a
re-flow ONLY with `verify_reflow.py` (§9b).

**Next (separate passes, NOT started — investigated 2026-09-13, see below):**
Tier-2 residual review (Rostock 1557 «Christian III» Hede 10), the mint-field
data-quality debt (spurious «Hamborg»/«Mecklenburg» on genuine Danish-king
coins), and the exonumia tokens sitting in the `ruler` field of danish_realm.

## 2026-09-12 — §9a thinning moved off the seed layer; five defects found flushing a full re-flow

Full pipeline flush (seeds → merge → absorb → thin → classify → relink); commits
`113be4a` … `0534a1a`, rationale in their bodies.

**The layer split now in force** (`f98808d`):
- **seed layer** — `lib.seed_thin.thin_safe` (kmk + ikmk builders): only removals
  that cannot move a weight — same-weight twins in a bucket collapse to one,
  weightless records capped at three per bucket, curated records never. Exists for
  volume (merger ~20 min instead of hours).
- **merged layer** — `thin_final_weight_lists.py`, pipeline phase `2b/5` after
  absorb: the real §9a envelope (min / middle / max per resource), skips coins with
  disagreeing fineness, never drops `erroneous`/`suspect`, never touches `sources[]`.
- Residual caveat (in `thin_safe`'s docstring): same-weight twins landing in
  DIFFERENT merger classes lose a reading in one of them.

**Other fixes**: `3c48efd` held `issuing_entity` survives a re-seed that moves the
coin; `0863e94` thinning never drops curated records; `adc89d2` wear alone no
longer splits one type (identical non-empty catalogue bypasses the 5 % gate only).
Curator calls: nine weights flagged (`kmk-275886` erroneous, eight suspect);
87 KMM specimens joined c5h74 / f6h15 / f6h14; three «Hede 13 ell. 39» pieces excluded.

**The pipeline needs TWO passes to reach its fixed point.** absorb enriches the
existing final foundation (D3), so pass 1's output is pass 2's input: pass 1→2
changed `final/` in 4 files, pass 2→3 nothing. A diff after one run is not
breakage; **re-run until `git status` is clean before committing `final/`.**

**Open, deliberately untouched:**
- 9 coins disagree silver ↔ billon between `final` and the recomputation
  (`audit_curation_loss`, `metal=9`). Pre-dates this session.
- `kmk-693172` — a `danish_realm` `no_merges` member resolving to no seed; blocks
  pre-commit Check 5 (pre-existing). Re-pointing it is a `v2-merge-coins` call.

## 2026-09-10 (cont.) — reflow-home-drift fixed systemically (§CV + rebucket) + Option Z

Resolves the previous entry's **DEFERRED 2**. Root cause of the ~13-coin
relocation on a full re-flow: a seed entry's physical `data/v2/seed/<src>/<entity>.yml`
bucket had drifted from `_home_entity(issuing_entity)` (issuing_entity edited in
place without a builder re-run, or the `139df3f` royal_slesvig split moved
Husum/Haderslev), and the merger buckets by the seed FILE → wrong seed_unified/final
→ audit_v2 I1 hard-block. HEAD finals had been hand-relocated once; the re-flow
reverted them.

Shipped (3 commits):
- `3b34adf` **fix:** §CV — `_home_entity` (`scripts/lib/v2_seed_writer.py`) now homes a
  joint `issuing_entity` by CONSUMES-MAP SUPERSET (the member whose consuming-page
  set ⊇ every other's), replacing the hardcoded-`royal_holstein` overlap. Fixes the
  cross-entity Christian IV Portugaløser/Ungersk-Gylden joints (c4h5a/c4h8a → royal_slesvig)
  with zero royal_holstein regressions. `audit_v2` imports `_home_entity`, so audit ↔
  seed-writer stay in lockstep. New memoised `_consumes_page_map()`.
- `434b2aa` **build:** `scripts/maintenance/rebucket_seeds.py` (standalone, all-source
  generalisation of `write_v2_seed`'s purge+regroup — moves a drifted entry verbatim to
  its `_home_entity` bucket, aliases resolved, `_curation_holds` preserved, never re-derives
  issuing_entity) + **pre-commit Check 8** (`rebucket_seeds.py --check` HARD-BLOCK on staged
  `data/v2/seed/**`) so the drift can never reach a re-flow again.
- `fd231b5` **data:** re-home 13 drifted seeds + Option Z + full re-flow (27 files).

**Option Z (dk-bruun-14770, Christian III «1 Goldgulden» 1536):** mint resolved to
**Roskilde only** → scalar `issuing_entity: danish_realm` (was the 2026-08-26 joint
`[danish_realm, royal_slesvig]`, which §CV would have homed to royal_slesvig against the
curator's «homes here»). Two specialist sources fix the mint and reject the other readings:
danskmoent (Galster-131) «Roskilde, af Galster fejlagtigt henført til Gottorp» (Gottorp is
Galster's OWN error, carried by KMM kmk-81473); Bruun lot 14258 «despite the reverse legend
MON NOVA AVREA SLESVICENSIS … probably minted in Roskilde» (the Schleswig reading, carried by
Numista N#379084). Demoted kmk-81473 + dk-numista-379084 `mint_verified→false`; final
`issuing_entity` hand-frozen scalar (it's `_FOUNDATION_IMMUTABLE`) and mint cleared to Roskilde
(the absorb `_collect_mints` union-ratchet otherwise re-keeps a stale reading).

Validation: `audit_v2` I1 **14→0**; `verify_reflow` **0 losses** vs HEAD; `audit_lost_citations`
**0**. Full pre-commit hook passed on the data commit.

**OPEN — latent regression spun off (task `task_1ef16042`, analysis).** kmk-81473's
`mint_verified` had been silently flipped false→true by a regen, contradicting its own
2026-08-20 `_curation_holds`. Restored to false in `fd231b5`, but the ROOT (why the hold on a
`*_verified` boolean flag did not survive the kmk re-seed / merge) is unfixed and likely affects
every curated `*_verified` hold. New session to analyse `build_kmk_seed.py::CURATED_FIELDS` +
`seed_merge.py::merge_seed` hold-application; READ-ONLY until curator approves a fix.

## 2026-09-10 — Guldkrone pass; two items deferred for a next-pass ANALYSIS

Shipped this session (5 commits): NGC KM-40 Guldkrone stub
merge (`3e2d805`), NumisMaster/NGC single-krone template weights flagged
`erroneous` (`39e2d62` + `cdb4807`), all 9 Guldkrone coins reclassified
`kind kurant→tarif` (`4c65280`), and `c4h28` (Christian IV «2 Guldkrone» Hede 28)
`fraction 2→1` (`6995600`). Root story: Hede 1957 fn (1) — Christian IV's
«2 Guldkrone» is physically Frederik III's «1 Guldkrone» (~6 g), so the ~6 g
piece is fraction 1; NumisMaster/NGC carry a single-krone «type weight» (2.973 g,
and 3 g ucoin / 5.996 g on the 2-Guldkrone) glued onto every «Krone» KM.

**DEFERRED 1 — stale fuss fraction-«2» comment (needs analysis first).**
`data/shared/fuesse.yml::guldkrone.fractions."2"` carries a comment framing
«2 Guldkrone (Christian IV Hede 25/28 series 1619-1648 … Δ exposes ~50 %
Krone-unit-redefinition-seigniorage)». That model is NOT what the data does:
km-74 (Hede 25) and now c4h28 (Hede 28) are both fraction **1** (the 6 g piece),
and fraction 2 (soll 11.99 g) is used only by the GENUINE ~12 g double-doubles
(f3h45 real 11.18 g, f4h30 1701). Rewrite the comment to describe the real 12 g
Frederik III «2 Guldkrone», dropping the «-50 % Hede 25/28» framing — but
verify the f3h45 / f4h30 metric and the Hede-1957 naming first (§0b) before
touching the prose. Curator wants analysis, not a blind edit.

**DEFERRED 2** — resolved in the entry above (§CV + rebucket + Option Z).

## 2026-09-04 (3) — two markers on a source's reading: «(*)» suspect, «(!)» erroneous

**Shipped.** Curator direction, 2026-09-04, in three corrections that shaped it:

1. «ми не можемо просто видалити дані яке дає джерело, якщо вони некоректні —
   ми лише можемо позначити їх як некоректні, але не видаляти»
2. «"підозріле" це не зовсім коректний відтінок, тут ми точно знаємо що помилка»
   → the strong mark is **erroneous**, not «suspect»
3. «до рендера і до дельти мають доходити і підозрілі, і помилкові» → both are
   **presentational**; neither is withheld from the arithmetic

So there are now four states on a measurement, and the line between the two new
ones is exactly what can be shown:

    verified: false   we could not confirm a value                  → «(?)»
    suspect           the reading does not fit, we can't show why   → «(*)»
    erroneous         the reading has been shown to be wrong        → «(!)»
    display: false    a redundant duplicate                         → nothing

Both reasons are `I18nText` triples — the reader sees them in the tooltip, so
they are reader-facing prose (§0z): no project paths, no §-references. The
internal argument stays in `_curation_holds`.

**Neither marker touches the arithmetic.** `normalise_field` returns marked
readings like any other; they become the primary reading, the Feingewicht, the
Δ. Withholding would change the numbers on our own authority and, where the
marked value is the coin's only reading, erase the Δ over a judgement the
reader never got to see. `compute.marker_reasons` is the parallel channel the
template matches group-by-group to hang the mark beside the figure — both the
plain and the multi-specimen sub-row paths (14 sites).

**The one place a marker DOES act is merge matching, and only `erroneous`**
(`merge_seeds_cross_source._accepted`, applied in `_fineness_repr`,
`_weight_repr` and the metal normalisation). Curator: «якісь правила мерджів
можуть зважати на ці мітки, якщо вони не дають здійснити коректний мердж». It
is §4's «an unverified value cannot DISPROVE a merge», one step stronger — and
it is load-bearing: with the blanket 3,5 g / .986 still counted, a real KMM
specimen of the 1624 Sonderburg type would not merge into its own type
(sonderburg 61 → 60 unified). `suspect` deliberately does NOT filter there: a
reading we have not disproved is still evidence.

`audit_v2` I11 blocks a blank reason and a `<field>_verified: true` on a coin
whose every reading of that field is erroneous. 15 tests in
`tests/test_erroneous_readings.py`.

**Applied to two real cases**, one of each kind:

- **erroneous** — the five ducal Goldgulden. NGC/NumisMaster's 3,5 g / .986 is
  back on all five after having been deleted earlier in the session; that
  deletion was the mistake this mechanism exists to prevent.
- **suspect** — `kmk-156725`, the Nationalmuseet's Nobel of Frederik I at
  17,4 g. Grounds: every other Nobel in the corpus runs 13,58-15,11 g, the
  Møntordning af Sommeren 1514 implies 14,616 g, and the 17,4 g is the outlier
  inside its OWN coin's weight list (`unified-dk-galster-f1g-69`, beside
  14,375 g). A heavy specimen, a mis-keyed digit and a different attribution
  all remain open — hence a doubt, not a demonstration.

### Fixed in passing

Re-flowing `danish_realm` resurrected the phase id `I-1602` on six coins: the
2026-09-04 renumbering renamed it to `II` in the FINALS but not in
`classification_decisions/danish_realm.yml`, which is authoritative, so absorb
put it straight back and the render dropped all six. Renamed at the decision
surface. **The lesson generalises: a phase/fuss rename must be applied to the
decision surface first, or the next absorb undoes it.**

### Next

1. **Sweep for the rest of the erroneous class.** §13.15's diagnostic finds
   them; start with the 43 Ducats at exactly 3,5 g / .986 in the same NGC cache.
2. **`verify_reflow` identifies a measurement entry by its `source` STRING**
   (`IDENTITY_KEYS`), so relabelling a source reads as a loss and hard-blocks
   the commit though every value is present. Bypassed twice with the curator's
   agreement. The fix is to treat a shrink as a relabel when the numeric value
   set has not shrunk — which is what the tool's own docstring says it means.
3. **The fuss move to `rhinsk_gylden_fod` is still open** and still needs the
   periodisation decision: declared only on the Denmark page (I 1496-1547 ·
   II 1563-1584 · III 1625-1632), so 1619 / 1624 / 1664 have no window, and it
   is not declared on the schleswig_holstein page at all.

## 2026-09-04 (2) — the «Goldgulden» five: settled, and a new source worth harvesting

**Nothing committed for the coins yet** — the documentation below is committed;
the data repair is the next step and is described at the end.

### What was settled

Five ducal Schleswig-Holstein coins sat on `reichsdukatenfuss` at 3,5 g / .986:
Gottorp KM 53 (1619), KM 79 (1627), KM 108 (1664); Sonderburg KM 10 (1619),
KM 24 (1624). Their only sources were NGC and NumisMaster — **one lineage**, not
two («powered by NumisMaster»).

**They are Rhenish Goldgulden, not ducats.** Weighed specimens run **3,08-3,22 g
(mean 3,160 → 74,0 per rough Cologne mark)** against the ducat grid's 3,4904.
Full evidence and the general diagnostic are written up as
**`docs/SOURCES.md` §13.15** — read that before touching any catalogue-sourced
metrology, because the failure mode generalises: *a catalogue with no parameter
for a denomination may fill the field from the neighbouring denomination, and
nothing in the record says so.*

The single strongest argument needs no weighing: Numista's own currency header
for the Danish duchies reads «1 Ducat = 2 Thaler · 1 Goldgulden = 1.5 Thaler».
At 3,5 g × .986 the two would be worth the same and that line would be nonsense.

Per-coin state:

| coin | Lange | evidence | verdict |
|---|---|---|---|
| Sonderburg KM 24 · 1624 | **557** | 4 weighed: 3,22 (Künker 176/5749 → Oslo 42/414) · 3,19 (coll. K = Lange's own) · 3,16 (KM, double-struck) · 3,08 (Berlin) | settled |
| Sonderburg KM 10 · 1619 | **527** | 1 weighed: **3,15 g**, KM GP 888 ex Mayntzhusen | settled |
| Gottorp KM 53 · 1619 | — | Jensen 2002 p. 39: «en unik guldgylden fra hertug Frederik 3. 1619», bought Osnabrück (Künker) spring 1998 for Den kgl. Mønt- og Medaillesamling; unique | settled as Goldgulden, **no weight** |
| Gottorp KM 79 · 1627 · KM 108 · 1664 | — | tariff incompatibility only | strong indirect, **no weight, no Lange** |

### A new source worth treating like the Bruun PDFs

**Jørgen Steen Jensen, *Hertug Hans den Yngre*, København 1971** — free, full,
at <https://www.danskmoent.dk/pdf2/JSJ_HdY.pdf> (18,7 MB, 91 pp.). Catalogued as
**`docs/SOURCES.md` §3a**, together with his 2002 *Sønderjyllands mønthistorie*
and the collection sigla needed to read either.

Measured contents, from a local text extraction (150 k chars, extracts cleanly
with `pypdf`):

- **~36 numbered type entries** covering Hans den Yngre **and his five sons** —
  the Sønderborg, Nordborg, Glücksborg and Plön lines.
- **119 weighed specimens**, each with a collection siglum. This is per-specimen
  metrology of exactly the kind §9a wants and that no online catalogue has for
  these houses.
- **A Lange number on essentially every entry** — the cheapest route we have to
  Lange, which is otherwise paper-only at ~1 795 € (§5).
- Legends transcribed for obverse and reverse, variant letters (a/b/…),
  mint, mintmaster, and notes on later debased re-strikes.
- A **Stempelkatalog** of surviving dies at the Royal Coin Cabinet, and
  **fundlister** (9 hoard lists) with deposition dates.

**What it is worth against our corpus, measured 2026-09-04:** we hold **67 coins
of 1560-1700 in `sonderburg_duchy` (47), `norburg_plon_duchy` (18) and
`glucksburg_duchy` (2)`. Of those, **29 have no weight at all**, and only **34 of
67 carry a Lange number**. Jensen 1971 can plausibly close most of both gaps in
one pass — and, unlike a catalogue default, every figure it supplies is a
weighing of a named specimen in a named cabinet.

**Suggested shape if this becomes a harvest** (it is a book, not a website, so
it does not fit the 4-phase pipeline as-is — closest precedent is the Bruun PDF
route, `docs/SOURCES.md` §1.3):

1. Park the PDF next to the Bruun ones under `scripts/cache/` and write a
   parser for the catalogue block: entry number → nominal, year, legends,
   Lange number, then the specimen list (siglum + mass + provenance).
2. Match to our finals on `(issuing_entity, nominal, year)` plus the Lange
   number where we already have one — Lange is the load-bearing key here, in the
   §9.4 sense.
3. Merge per §9a: every specimen contributes its own `weight_rough_g` entry
   with a `source` naming the cabinet, and its own `sources[]` citation. Do NOT
   collapse to one representative weight — the 3,08-3,22 spread on Lange 557 is
   exactly the variance signal §9a exists to preserve.
4. Watch the §9a **intra-sub-variant thinning** rule if a single cabinet
   contributes ≥5 specimens of one sub-variant.

**Access caveat** (also in §3a): danskmoent's host challenges `curl`; `WebFetch`
refuses >10 MB; Chrome's PDF viewer gives no text. Download in a browser, then
`pypdf` locally.

### Also recovered: the KMM search route

`samlinger.natmus.dk/objectbrowse?keyword=A,B` — **comma ANDs, a space returns
zero** even for combinations that exist. Result links are `/kmm/object/<id>`.
This partially reopens what `docs/TODO.md` §DB recorded as lost enumeration;
written up in **`docs/SOURCES.md` §13.14**. Used it to establish that the unique
Gottorp 1619 guldgylden is *not published online at all* (the museum's Gottorp
gold is 12 objects, all already in our cache) rather than merely missing locally.

### Also corrected

`docs/SOURCES.md` §5 named Lange as «Aage Lange, *Sønderjyske og
slesvig-holstenske Mønter 1522-1864*». No such work exists in any search; every
citation traced resolves to **Christian Lange (1845-1914), *Chr. Lange's
Sammlung schleswig-holsteinischer Münzen und Medaillen*, I-II, Berlin
1908-1912**. Row rewritten with the volume split — **Band II** is the one this
project needs — and with the availability findings (no free full text anywhere;
Google Books Band II is searchable snippet-only, and «Sonderburg Goldgulden»
hits pp. 2, 10, **322**).

### One retraction

Mid-investigation I offered «an orb on the reverse marks a Goldgulden, arms mark
a ducat» as a discriminator. **Withdrawn.** danskmoent describes the reverse of
Lange 527 (Sonderburg 1619) as *våbenskjold* — arms — while NGC calls it «Orb in
inner circle». The design is not a reliable discriminator; weight is.

### Next step — the data repair, NOT yet done

1. **Metrology.** Replace the 3,5 g / .986 template on the two Sonderburg coins
   with the weighed specimens (§9a list form, one entry per specimen, each
   citing its cabinet). The NGC/NumisMaster `weight_rough_verified: true` and
   `fineness_verified: true` were set by the seed builder on a default and must
   go to `false` where no real figure exists — **no source gives a fineness for
   any of the five originals**; Jensen gives one only for the debased ~1633
   re-strike (521-569 ‰, and that is a forgery figure, not the standard).
2. **Catalog.** Add `lange: '527'` / `'557'`, plus the Sieg / Sømod / Storgaard
   numbers from danskmoent's concordance tables.
3. **The fuss move** — the part needing a curator decision. Moving them to
   `rhinsk_gylden_fod` is not free: that fuss is declared **only on the Denmark
   page** (phases I 1496-1547 · II 1563-1584 · III 1625-1632), so 1619/1624/1664
   have no window there either, and it is **not declared on the
   schleswig_holstein page at all** — moving them as-is would drop all five from
   that page. Needs: declare the fuss on the SH page with its own phases, decide
   the Danish windows, then move with dict-form phases per the 2026-09-04 (1)
   entry.
4. Gottorp KM 79 and KM 108 stay unresolved for want of a weight; Lange Band II
   or a future auction appearance is what would settle them.

## 2026-09-04 — Dukatfod: phases renumbered, the 1602 Δ target, one deferred question

**Two commits, local, not pushed** — `77af47d` (mechanism) + `fa19df4` (data).
Preceded by `f58576d` yesterday, which gave the Danish Dukatfod card its
per-phase Grundwerte rows and the honest statement of the Hede-vs-Krause split on
the fineness.

**Denmark's reichsdukatenfuss phases are now I · II · III · IV** (1531-1601 /
1602-1611 / 1623-1726 / 1726-1802). `I-1602` is gone. If you have a stale phase
list anywhere, that is why.

**A phase id is per-page, and this fuss is where that bites.** Denmark and
Schleswig-Holstein now BOTH declare I·II·III·IV for it and mean different years
(SH: 1600-1726 / 1726-1771 / 1771-1813 / 1813-1871). Consequences worth knowing
before touching anything here:

  * A scalar `phase` on a coin in an entity both pages consume (royal_holstein,
    royal_slesvig, the four duchies) is right on at most one page. 26 coins now
    carry the dict form; `resolve_phase_for_location` raises a hard ValueError if
    a dict lacks the page's key, and it runs BEFORE the `consumes_entities` year
    cap — so both keys are mandatory even where a cap means one page never shows
    the coin.
  * `soll_fein_by_phase` on the SHARED fuss reaches every page. Denmark's 1602
    target therefore lives in `denmark.yml::fuss_periods.reichsdukatenfuss.
    fractions` (the new `FussPeriod.fractions` override, merged per fraction key
    by `categorize._merge_fractions`). Putting it on the shared table made the
    two Plön ducats of 1760 measure against the Danish 1602 ordinance.

**The rule that governs any further Δ re-targeting** (curator, 2026-09-03):
an ordinance that changes the parameters sets the expected value, and its phase
legitimately gets its own target; where no ordinance exists and the fine content
simply fell, that must SHOW as a deviation and the phase gets no target. Case by
case — no blanket per-phase table. Under it exactly one Danish phase qualifies
(II, the Forordning af 8. september 1602). Phases III and IV run at .979 with no
located instrument and keep the imperial target on purpose.

**`lib.yaml_io.edit_coin_field` is unsafe for any field ABOVE `id:`.** It bounds
a coin block from its `id:` line to the next coin's, but `data/v2/final/*.yml`
order fields `fuss, phase, kind, nominal, ruler, issuing_entity, fraction, id, …`
— so editing `phase` or `fraction` through it targets the FOLLOWING coin. The
`expect_contains` guard caught it here; without that guard it would have written
silently. Not fixed — worth fixing at the helper (bound on the `  - ` dash), and
worth checking whether any past one-off used it on such a field.

### Deferred, needs research before anything is touched

**Five «1 Goldgulden» records sit on `reichsdukatenfuss`**: `unified-ngc-1156100`
(Gottorp 1619), `-1157533` (1627), `-1156101` (1664), `unified-ngc-1161408`
(Sonderburg 1619), `-1206707` (1624). Every OTHER Goldgulden in the corpus sits
on `rhinsk_gylden_fod` — including Christian IV's own of 1625-1632, Hede-attested
at .76, contemporaneous with three of these. All five are NGC/NumisMaster-only
and carry exactly 3,5 g + .986, which is that catalogue's blanket default rather
than a weighing (its `actual_weight_fein` is just 3,5 × .986 ÷ 31,1). Same class
as Numista N#355730, corrected 2026-07-10.

**Hypothesis, not a finding.** It needs Lange, or the Krause German-States entry
text, before anyone moves them. And the move is not free:
`rhinsk_gylden_fod` phases are declared ONLY on the Denmark page (I 1496-1547,
II 1563-1584, III 1625-1632), so 1619 / 1624 / 1664 have no window there either,
and the fuss is not declared on the Schleswig-Holstein page at all — moving them
as they stand would drop them from that page entirely. So the task is: settle the
attribution first, then decide the periodisation on both pages, then move.

### Noticed while measuring, out of scope

The Denmark page silently DROPS 1896 coins whose phase id it does not declare —
overwhelmingly `unified-kmk-*` with no year information. The build prints a
five-line summary and exits 0. Unrelated to the above; worth its own look.

## 2026-09-03 — TODO §W closed: prose linter realigned, 530 errors → 0, hook promoted

**Pushed.** §W is done; `docs/TODO.md` §W carries the full account. What
the next session most needs to know:

**CLAUDE.md §2 was rewritten** (three tiers, curator direction 2026-09-02).
Tier 1 — a quote, title, URL or named instrument carries the SOURCE's
form AND its own LANGUAGE, untouchable. Tier 2 — standard names identical
across DE/EN/UK. Tier 3 — period register in our own DE prose is a
RECOMMENDATION, warning-only, and can never block a commit. If you find
yourself about to «fix» a `Münz-` spelling, check which tier it is first.

**`audit_prose` now HARD-BLOCKS on errors** in the pre-commit hook
(warnings never will — that is a rule, not a backlog). Baseline is 0
errors / 154 warnings. If a new error-tier hit looks wrong, tighten the
rule in `scripts/audit_prose.py`; there is no per-line suppression, on
purpose, and `tests/test_prose_tier1_source_form.py` pins the boundaries.

**Two things that look like defects and are NOT** — both measured, both
recorded in the linter docstring so they are not re-litigated:
  * monolingual curator fields (`_curation_holds`, decision `reason`,
    `scope_note`, `match_uncertainty::why`, `events.<key>.note`) are
    role-1 BY DESIGN. The tell: a {de,en,uk} triple was built to be read
    by someone; a plain string was not. 4984 of 5039 `§`+digit marks
    live there and are correct.
  * `seed_unsorted` appears 118× in the rendered site — all markup
    (`id="fuss-seed_unsorted"` anchors, class attributes, one comment).

**New tool:** `scripts/maintenance/rewrite_verification_notes.py` —
idempotent, dry-run by default, line-based (no YAML round-trip, so it is
immune to the reformat trap `lib/yaml_io` documents). It healed 32 196
strings across seed / seed_unified / final without a re-flow. Extend its
family list rather than writing a new script for the next boilerplate.

**Method note worth keeping.** Every gate this session was
`--validate-only`, which does NOT render. The first full build at the end
found three Danish instruments that step 7 had missed in
`refs_pool.yml` — grepping the RENDER caught what grepping the source
did not, because step 7 was scoped to `locations/*` + `fuesse.yml`.
Build and grep `site/` before declaring a prose sweep finished.

**Open, needing a curator call:** 13 fields carry genuine unsourced
hypotheses in rendered prose («vermutlich Schreibfehler», «probably
struck by Schwabe» from similarity, «wahrscheinlich verwechselt
Bobzin»). Each needs a §0b-1 verification step, or a decision: label as
hypothesis, or move from `note` (rendered) to `verification_note` (not
rendered). Listed in the §W step-5 commit body (`9f5a69d`).

## 2026-08-29 — §DB re-probed and measured; the re-harvest is NOT worth building

**Blocker re-verified.** `api.natmus.dk/search/public/raw` now fails at TLS
(cert `CN=api.natmus.dk` expired 24 Aug 2026); ignoring the cert it answers
HTTP 403 «Web App - Unavailable». Permanently gone, not an outage. The web
route `samlinger.natmus.dk/KMM/object/<id>` is HTTP 200, server-rendered,
carries the rådata JSON. Recorded in `docs/SOURCES.md` §13.14.

**Measurement (the point of the session).** The 14 911 index-less ES objects do
NOT convert: a stratified sample of 404 of the 11 033 uncached ones gains an
index 3.2 % of the time, and only **2 of the 404 are in the kmk seed at all** —
the population is ~99.5 % material the seed builder already filters out. The
real target is the **4 107 catalogue-less seed coins**, of which **84 would gain
a real index from rådata already on disk** (52 hede, 21 bergsoe, 6 schou,
5 lange, 3 galster, 4 others). The remainder are KMM recording no index
(«Hede» with no number ×244, «Ubestemmelig», «FALSK»), not a parser gap.

**Awaiting the curator.** Whether to run the local no-network re-seed for those
84 now — it is a whole-corpus re-flow (§9b snapshot/diff + `verify_reflow.py`
0 losses) for an 84-coin gain — or let it ride along with the next re-flow.
Nothing has been flowed into the seeds.

**Shipped:** `741c5a1` explicit cf-reference guard in
`build_kmk_seed._raadata_catalog` + `tests/test_kmk_raadata_cf_refs.py`
(behaviour unchanged, previously safe only by regex accident); `ad10ff9` docs;
`3f237b4` cache pointer (519 new rådata sidecars). 3 commits local, not pushed.

## 2026-08-25 — V1 atavisms DONE, and two parser defects they uncovered

Five commits: `bf66e64` `45112a5` (bruun parser + its 15 coins), `6893067`
(129 twins), `3a3e253` `dc6500c` `3c3dc79` (ngc parser, ucoin routing, the
last 8 twins), `ea21a9e` (SOURCES §13.13). 100 commits ahead of origin,
nothing pushed.

### The V1-atavism task is closed

All 137 V1-legacy ucoin twins are gone. The premise held: a ucoin `tid=`
identifies one type and should yield one seed, and 137 of them yielded two
— a modern `*-tid-*` and a V1-era `km-…`. The twin carried no scalar field
the modern seed lacked and cited only that same ucoin URL.

Audited across ALL nine sources on four independent signals — id convention,
one-record-many-seeds, one id in several entity files, cross-source citation.
**The residue was confined entirely to ucoin**, and signals A and B named the
same 137 seeds from two directions. bruun / hede / galster / numista / ngc /
ikmk / kmk are 100 % uniform. numismaster's two id prefixes are its per-country
builder output, not a defect. ucoin's `tid-tid-*` shape (1863) is cosmetically
odd but every one is backed by a cache record.

### The thing that was misdiagnosed twice — read this before trusting a twin story

`6893067`'s message says the twin carried a mint from V1 curation. **That is
wrong.** Both twins have `mint: None`. What the twin carried was
`issuing_entity: royal_holstein`, which the V1 curator read from ucoin's own
`period` label. Corrected in `3c3dc79`; noted here because the wrong version
is in the git log and will be read again.

`period` on ucoin is two different fields wearing one name: usually a currency
era («Rigsdaler (1625-1699)»), but for part of the catalogue a TERRITORIAL
series («Glückstadt (1617-1773)», «Holstein-Gottorp-Rendsburg», «Duchy of
Schleswig-Holstein»). The builder routed the German series and had no entry for
the two Danish-filed ones, so 53 coins sat in `danish_realm` while every
mint-aware source put them in `royal_holstein` — 436 kmk, 63 hede, 62 numista,
46 bruun, 15 numismaster, 3 ikmk, and the mint registry itself. `dc6500c` fixes
it. Both consuming pages keep the coins.

### The cascade that was a symptom, not a cost

Removing the last 8 twins first LOOKED expensive: it turned four per-entity
merge groups into cross-entity ones, which imports the completeness invariant
and demanded §9.4 calls on 20-plus further coins — including bare KM numbers
colliding across the Denmark and Schleswig-Holstein volumes, exactly the trap
§9.4 warns about. That whole cascade was an artefact of removing the twin
BEFORE teaching the builder to derive what it held. With `dc6500c` in place the
groups stay inside one entity and the gate never fires. **If a fix starts
cascading into curator decisions far from the task, suspect the direction.**

### Two parser defects found underneath

- **bruun §9.1 over-fired on the next lot's headline.** A lot block runs to the
  next lot-number line, so it swallows the catalogue's section headline for the
  FOLLOWING lot — «Extremely Rare and Historically Interesting Pattern» — which
  precedes the lot it describes and can only land on the previous one. 15
  NGC-graded circulation coins were excluded by a word appearing nowhere in
  their own description. The price estimate closes the description; the §9.1 and
  §9.2 tests now run against that slice. Recovered 7117 (the Hede-39 specimen
  CLAUDE.md §0b-1 is written about) and 7928 (the sole Bruun citation behind
  c7h13).
- **ngc could not read a date written against the mintmaster initials.** NGC
  writes the cell as «1711IW» / «1671GK», so the trailing `\b` never matched: 40
  records lost a legible date, and the same string was read as damage (12 flagged
  partially illegible). NGC marks damage with `z` alone. This surfaced because
  three NGC records had been drawing their years from the ucoin member of their
  class and went yearless when it moved entity.

### NGC Denmark — there is NO harvest gap, and the metric that says otherwise is wrong

Recorded in `docs/SOURCES.md` §13.13(a2)/(a3). Short version: `DENMARK` has
exactly two sub-regions, `GLÜCKSTADT` (97 types) and `HOLSTEIN-GOTTORP-RENDSBORG`
(4); `NORWAY` has none; all 101 cuids are already in the `denmark` tree from the
All Regions walk. The two sub-region directories hold only a `_listing_raw.json`
that was never ingested, which is why `fetch_ngc.py status` shows `0 / 0` for
them — that is an un-ingested listing, not a shortfall.

**Do not audit NGC completeness against duid counts.** «Listing says N duids,
parsed record has M rows, so N−M are missing» reported 756 missing in-scope rows
across 311 types. All fictional. Verified live: cuid 1051684 is listed with 3
duids and its page renders ONE row, identically at duid 1239857 and 1239858 —
the duid in the URL selects nothing. Audit on cuids covered.

### Still open

- **53 new Hede types** await classification; `c5h30` and `f3h25` are off-strikes
  → §9.3 exclusions.
- The rest (pending promotion, Hede 74 vs 123, four detached specimens, `_catalog`
  ranges) is listed once, under 2026-08-25 (later).

## 2026-08-25 (later) — Schleswig gets its own entity, and Denmark's reach follows vassalage

Five commits: `62c036b` (research), `139df3f` (the split), `e7747eb` (vassal
bounds), `826bd25` (ruler houses + a correction), `ef9c1e3` (Gottorp's card).

### What was actually wrong, and it was not what the brief said

The brief «OPEN, BIG — an entity for the Duchy of Schleswig» rests on the
premise that filing pre-1544 coins under `gottorp_duchy` is an unnoticed
contradiction. `trace_coin why` says otherwise: a curator call of 2026-07-16
put a 1531 ducal Goldgulden there deliberately, on the legend «FRIDERICVS D
HOLSACI / MO NOV AVREA SLESVICENSIS», date in plain view. So the routing is
decided and stands; what was inconsistent was the entity's own DESCRIPTION.
The full research is in `docs/research/duchy_of_schleswig_entity.md`.

The second premise had also expired: the Danish-spelling KMM records are no
longer misrouted anywhere. All 52 sit in `danish_realm` with the right entity
and simply lose their region, because `Slesvig` is not an alias in the registry.

And `place: Slesvig` in KMM is not one attribution: **46 of the 54 records sit
on a single register page, protocol III p. 129**, spanning 1523-1563 and three
rulers. Frederik I's twelve are supported (Wilcke 7-2 p. 186-187, the mint moved
Husum → Slesvig at his 1523 accession); Frederik II's twenty-eight are
contradicted — danskmoent puts his mints at Bremerholm and Frederiksborg, Wilcke
puts the duchy mint at Flensborg 1566-1571, and Gottorf had been Adolf's since
19 August 1544. **Do not promote that group into a territorial entity.**

### royal_slesvig

`royal_holstein` stood for the king's share of BOTH duchies. Schleswig was a
crown fief outside the Empire; Holstein an imperial fief from 1474 that joined
the German Confederation in 1815 — the 1806 incorporation patent was «faktisch
wirkungslos». The new entity takes the king's Schleswig mints — Flensburg,
Husum, Haderslev. Rendsburg looks like a border case and is not: a noble
arbitration of twelve knights ruled the town to Holstein in 1250.

**The trap this hid.** `CROWN_MINT_REALM` and `HOLSTEIN_CROWN_MINTS` are both
DERIVED from the registry, and the second was keyed on `royal_holstein` alone.
Splitting would have silently dropped the three Schleswig mints out of the
build-time widening gate and stopped their coins reaching the SH page at all.
Renamed `DUCHY_CROWN_MINTS`, keyed on both duchy realms, old name aliased.

### Denmark's consume list now states a rule

Curator direction: a region belongs on the page for the years it belonged to
the Danish king, directly or through a vassal — and **a vassal at war with his
suzerain does not belong**.

| entity | to | why | coins beyond |
|---|---|---|---|
| `royal_slesvig` | 1864 | crown fief throughout | 0 |
| `royal_holstein` | 1864 | held by the king in person as duke | 0 |
| `gottorp_duchy` | **1656** | Friedrich III took the field with Sweden in 1657; Roskilde 24 Feb 1658 ended the fealty | 141 |
| `sonderburg_duchy` | **1667** | «Nach einem Konkurs 1667 ging der Sonderburger Anteil … an den dänischen König» | 0 |
| `norburg_plon_duchy` | **1761** | Norburg failed 1669, lands to Plön 1679; Plön «erlosch 1761» | 0 |
| `glucksburg_duchy` | **1779** | elder Glücksburg line «erlosch 1779» | 0 |
| `danish_norway` | 1814 | Kiel | 192 |

Denmark went from 14 Gottorp coins to 258, plus Sonderburg 56, Norburg-Plön 45,
royal_slesvig 38, Glücksburg 7.

### A measurement I got wrong — the fourth of this session

I reported four coins wrongly on the Denmark page: undated Gottorp pieces of
Christian Albrecht and Karl Friedrich, whose reigns lie wholly after 1658,
slipping past the consume-window because `build.py` tests it only when
`year_first` is not None. The bypass in the code is real. **The consequence was
not.** An undated coin never reaches ANY page — it is dropped earlier and
structurally for having no year, which this very file already records. Measured
before and after: 0 either way, byte-identical pages. Corrected in `826bd25`;
`e7747eb`'s message still carries the wrong claim.

Same shape as the NGC duid gap and the «11 284 blocked buckets»: a conclusion
drawn from code without checking the end of the chain. **Check the render.**

Kept anyway, because the homonymy under it was genuine: `reign_window("Frederik
3")` answered the Danish king 1648-1670 to anyone, including a Gottorp coin
whose Friedrich III ruled 1616-1659. `HOUSE_REIGNS` is now keyed by issuing
entity, with the Gottorp line from Adolf I 1544 to Paul 1773.

### TWO BACKLOGS, and they are not the same queue

Asked whether the unclassified Hede types are among the `pending`. **They are
not**, and the distinction matters for planning:

- **`pending` — 1627.** Unified classes with NO final entry. They do not render.
- **`fuss: seed_unsorted` — 13 273 of 14 993 finals (88 %).** These ARE in final
  and DO render; they just carry no Münzfuß. By phase: kmk 7842, ikmk 2495,
  numista 995, ucoin 716, ngc 424, hede 193.

Every one of the 1189 Hede seeds with a unified class is in final. The Hede
slice of the unsorted backlog is 212 coins, not the 53 figure I had been
carrying — 53 was the count of stubs the parser fix ADDED, some already
classified.

### Still open

- **`pending` promotion** — 1627. Reasoning for the order at «NEXT UP» above.
- **`fuss: seed_unsorted`** — 13 273. The far larger backlog, and untouched.
- **Hede 74 vs 123** — curator call; the duplicated `numista: 22576` should
  leave one side.
- **Four specimens** from the 3a/3b splits need a German-lands `issuing_entity`.
- **`_catalog` ranges** — only kmk was fixed.
- `c5h30` and `f3h25` are off-strikes → §9.3 exclusions.

## 2026-08-21 — mint source-fidelity pass, and what it left open

Eight parser/registry defects that all had the same shape: no error, no empty
field, just a confident value narrower than what the source said. Fixed in
`aa771d5`, `38369e6`, `f53986f`, `8e875c2` + the `_recorded_removals.yml` work.
Full re-flow done (re-parse NGC + Galster → re-seed 7 sources → merge → absorb),
`verify_reflow` clean, 45 tests in `tests/test_mint_source_fidelity.py`.

### OPEN — audit every `v1-*` / V1-carryover seed for atavistic indices

**The task:** find seeds whose catalogue indices NO current source attests —
values carried over from the V1 bootstrap and since orphaned. They look
authoritative, they key the cross-source merger, and nothing regenerates or
removes them.

**The case that surfaced it.** `km-358-h123-chr-v-1681` is a SEED whose id is a
V1 FINAL id, sitting in `data/v2/seed/ucoin/`, whose source URL is ucoin
`tid=96983` — the very same ucoin record that already produced `dk-tid-96983`.
So one ucoin entry became two seeds. The V1 copy additionally carries
`hede: 123` + `sieg: 129`, which ucoin does not publish at all (its page is
titled «Denmark 2 skilling, 1676-1681», no catalogue numbers): those came from
V1 hand-curation and are attached to the wrong coin — Hede 123 is the
Glückstadt 1681 type, ucoin's entry is the København 1676-1681 one (Hede 74A/B).
The two indices then split the coin into two finals across two entities and made
`Glückstadt` look attested on the København coin.

**Suggested shape of the audit:** for every seed whose id does NOT match its
builder's own id convention (`km-*`, `unified-*`, any V1 final-shaped id) — and
especially those in `data/v2/seed/ucoin/` — compare each catalogue index it
carries against what its cited source actually publishes in the cache. An index
no source gives is an atavism: either re-attach it to the coin it belongs to, or
drop it. Cross-check for duplicate seeds sharing one source URL (the ucoin
`tid=` collision above is unlikely to be the only one).

### OPEN — 108 Hede types with no record at all

`parse_hede._extract_index_stubs` and its caller both gate on
`^n?[cf]\d+hede$`, so every index page with a volume suffix is skipped:
`c4hede2` (15 rows), `c5hede1` (41), `f3hede1` (44), `f3hede2` (8), plus
`c4hede3` / `c5hede2` / `f3hede3` / `c8hede8c` (0 each). Those rows are Hede
types whose danskmoent index line carries no deep-page link, so the stub is the
only record they would ever get — and none exists. `c5h123` (2 Skilling,
Glückstadt, 1681, Sieg 129) is one of them, and KMM 736272 is sitting there
attesting exactly it with nowhere to merge.

Curator direction: fix the regex, then MEASURE how many of the 108 merge into
existing index-less museum records before deciding what to keep (§9 pass needed
— some are off-strikes, e.g. `c5h30` «Kobberafslag af påtænkt dukat», `f3h25`
«Sølvafslag af ukendt 1/2 Dukat»).

### OPEN — curator calls still outstanding

* **Hede 74 vs Hede 123** (2 Skilling Christian V): merge or keep apart. KM 358
  and Numista 22576 unify them; Hede, Sieg AND KMM separate them by mint
  (København vs Glückstadt). My read is «two types, Krause lumped» → `no_merges`
  + strip the duplicated `numista: 22576` from one side.
* **`Slesvig` as a mint alias.** `classify_mint_to_entity('Slesvig')` is None
  while `Schleswig` → gottorp_duchy, so the Danish spelling dies in
  `_split_place`'s nation-guard. KMM has 48 × «Danmark - Slesvig» (reads as a
  town) against 254 compound forms (read as the region). Aliasing it moves those
  48 into gottorp_duchy — measure before doing it.
* **City in `mintmaster`, 164 kmk seeds.** `_enrich_from_raadata` splits the
  rådata locality on `" - "` but not on `", "`, so «Tysk, Hamburg» reaches
  `_split_place` whole and comes back as mint «Tysk» + mintmaster «Hamburg».
  Fix: split on the comma too when the head is a territory (nation-classifier
  test), not a mint.

### OPEN — `_catalog` keeps only the FIRST number of a range

`build_kmk_seed._catalog` reads an index with `re.match(r"\d+[A-Za-z]?", rest)`,
so a printed range loses its tail: KMM's «Sch 20-22» becomes `schou: 20`. Found
while fixing the edition-year bug (2026-08-21) and deliberately NOT widened
there — the generic pattern feeds every catalogue, so broadening it changes many
values at once and needs its own measurement. The edition-year path DOES read
ranges (`Lange 1908, no. 306-312` → `lange: 306-312`), which is why that case is
already correct.

## NEXT UP — decided order, and why (2026-08-21, curator-agreed)

**Do NOT bulk-promote the 1628 pending coins yet.** The order is:

1. **V1-atavism audit** ← start here
2. ~~Duchy-of-Schleswig entity~~ — done 2026-08-25 (`royal_slesvig`)
3. one re-flow
4. THEN re-count what is still pending and promote the remainder

### What `pending` actually is (it was misread all session)

`pending` is not a data state and not a place a coin lives. It is a list of ids
in `data/v2/classification_decisions/<entity>.yml`. The coin itself sits in
`seed_unified` with all its data; it is simply ABSENT from `final`, so it never
reaches a page. That is different from `fuss: seed_unsorted`, which is a coin
that IS in final and DOES render, just without a Fuß.

1628 entries across 16 entities, every one `status: no_match_in_final`. The
Danish entities are clean (`danish_realm` 0 pending / 91 assignments,
`danish_norway` 0 / 45, `royal_holstein` 0 / 19); the backlog is the German
lands — herzogtum_braunschweig_lueneburg 816, `_unclassified` 219,
schauenburg_pinneberg 153, landgrafschaft_hessen_kassel 142, hanseatic_lubeck
104, gottorp_duchy 81. Curator's verdict: this is debt, and it should end as
`seed_unsorted` in final.

### Why the promotion waits

- **1553 of the 1628 carry a catalogue index.** They are mergeable under §9.4,
  not orphans. Merging them into an existing coin costs nothing; promoting them
  first and de-duplicating later costs an exclusion pass against gates that are
  built to refuse exactly that.
- **The three open items each SHRINK the number, and shrink it the right way** —
  by attaching a coin to one that already exists rather than adding a row. The
  V1 atavisms are the clearest case: a bogus index is what SPLITS a coin from
  its type. `km-358-h123` was split from Hede 74 by a `hede: 123` carried over
  from V1 that ucoin never published.
- **`bulk_promote_pending` already defaults to `no_basic_peer_only`**, so
  everything with no peer at all is promoted automatically. The 1628 are the
  residue where the matcher DID see peers and could not decide — promoting them
  wholesale means overriding that doubt by fiat.
- Only **75** of the 1628 have no catalogue index at all. Those are the safe
  slice if a small first batch is ever wanted.

### THE V1-ATAVISM TASK — start here

**Goal (curator's framing):** find catalogue indices that NO current source
attests, and drop them. They are leftovers of over-merges, splits and the V1
bootstrap; they look authoritative, they key the cross-source merger, and
nothing regenerates or removes them.

**What is already measured** (2026-08-21, upper bounds — the harmful share is
NOT yet counted):
- **216 seeds whose id does not match their own builder's convention**, ALL of
  them in `data/v2/seed/ucoin/`, all shaped like a V1 final id
  (`km-1-fr-iv-1702`, `km-x011-fr-iv-1719-half`). Every other source — bruun,
  hede, galster, numista, ngc, ikmk, kmk, numismaster — holds the convention at
  100%.
- **395 source URLs cited by ≥2 DIFFERENT seeds.** The pattern is visible by
  eye: `tid=90498 → ['sh-tid-90498', 'km-116-chr-v-1787']`, i.e. the modern
  ucoin builder AND a V1 twin on the same ucoin `tid=`.

**The worked example that proves the mechanism.**
`km-358-h123-chr-v-1681` is a SEED whose id is a V1 FINAL id, living in
`data/v2/seed/ucoin/`, whose source URL is ucoin `tid=96983` — the very record
that already produced `dk-tid-96983`. It additionally carries `hede: 123` and
`sieg: 129`, which ucoin does not publish at all (its page is «Denmark 2
skilling, 1676-1681», no catalogue numbers). Those two indices came from V1
hand-curation and are attached to the WRONG coin: Hede 123 is the Glückstadt
1681 type, while ucoin's entry is the København 1676-1681 one (Hede 74A/74B).
The result was one coin split across two finals in two entities, with
`Glückstadt` looking attested on the København coin.

**Method.** For every seed, for every catalogue index it carries, check whether
the cached record of its OWN cited source actually prints that index. An index
no source gives is an atavism: re-attach it to the coin it belongs to, or drop
it. Do this across ALL sources, not only ucoin — the ucoin V1 twins are the
visible cluster, not necessarily the whole set. Also list seeds that share one
source URL: one source record should not produce two seeds.

**Caution.** Removing an index changes merge keys, so it will move coins between
classes and possibly between entities. Snapshot with `trace_coin.py snapshot`
first, and expect `verify_reflow` to need `_recorded_removals.yml` entries for
the indices deliberately dropped (`kind: field`).

### Also still open

- **Hede 74 vs 123** — merge or keep apart. My read: two types, Krause lumped
  them under KM 358; Hede (74A/B vs 123), Sieg (7/8 vs 129) and KMM all separate
  them by mint. Needs the curator's call, and the duplicated `numista: 22576`
  should leave one of the two sides.
- **53 new Hede types** await classification; `c5h30` and `f3h25` are
  off-strikes and belong in §9.3 exclusions.
- **Four specimens detached by the 3a/3b splits** need an `issuing_entity` for
  the German states before their citations travel back to them.
- **`_catalog` ranges for the other builders** — only kmk was fixed.

---

## 2026-08-18 (night) — «I» renamed, and it did not mean what I assumed

**Commit** `716d7a9`.

The `seed_unsorted` bucket id `I` is a Roman numeral — the shape every real
Müntzfuß uses for its first phase. Harmless while a coin sits in seed_unsorted;
not harmless the moment someone gives such a coin a real fuss and leaves the
phase, because it then lands in phase I of that fuss looking entirely correct.
I9 cannot catch it (seed_unsorted is exempt, and fuss + phase I is a valid pair),
and it is undetectable after the fact — hence renaming the id rather than adding
a check.

**The correction, and it is the point of this entry.** `I` does NOT mean the same
thing on every page. I established it was the V1-bootstrap catch-all from
Denmark's title plus the id prefixes (`hb-`, `lu-`, `hs-` are LOCATIONS, not
sources, and none of those ids exists in `data/v2/seed/`), renamed all 247 coins,
and only then read `holstein_schauenburg`'s bucket titles: **«Ernst III
(1601–1622)» and «Just Herman und Otto V (1622–1640)» — curated ruler
periodisations**, with the 105 coins correctly placed, `km-135-just-herman-1624`
included. A blanket rename would have collapsed two real periods into one
meaningless bucket. Reverted and re-scoped.

**Renamed:** `denmark`, `hamburg`, `lubeck`, `lubeck_bishopric` (the four pages
whose `I` is demonstrably a bulk catch-all) + the 142 coins they carry — 80
`hb-tid` in hanseatic_hamburg, 62 `lu-tid` in hanseatic_lubeck. Titles now say
V1 bootstrap; Denmark's claimed «ucoin» for a bucket holding nothing.

**Deliberately left alone:** holstein_schauenburg's `I`/`II` (curated), and
erzbisthum_bremen_verden's single `bruun-L12177` coin — its page declares neither
id, so nothing establishes what its `I` meant. One-coin loose end.

`v1_bootstrap` is deliberately NOT in absorb's `_SEED_TAG_PHASES`: `I` was not
either, so these entries count as curated for the stale-final drop and stay
protected. Adding the new id would have silently removed that protection.

Verified: 142 changed, 0 losses, invariants clean, four test suites pass, every
rendered page count unchanged.

**The bucket-declaration decision is still the curator's and is now fully
unblocked.** Measured on current data, dated coins only (the undated guard drops
the rest): Denmark +6092 (kmk 5777, ngc 297, ikmk 18), all ten pages +7688.
Density of the Denmark intake: nominal 100 %, catalogue index 59 %, mint 47 %,
metal 16 %, weight 12 % — most rows would be very sparse. Filter tiers if wanted:
dated+catalogue +3669 Denmark / +4456 all; dated+catalogue+metal +762 / +1180;
dated+catalogue+weight +638 / +960. Note the gap is NOT only kmk/ikmk/ngc —
`schleswig_holstein`, `german_empire`, `bremen_verden` are also missing buckets
their own consumed entities use, and `german_empire` (142) and
`schleswig_holstein` (87) need the holstein_schauenburg-style `I`, which the
derived-bucket approach will NOT generate, since no seed source is named `I`.

## 2026-08-18 (evening) — the kmk seed was never stale; its default flag was wrong

**Commits** `44a2ec8`, `2aa8275`.

**My earlier report was wrong, twice.** I told the curator the committed kmk seed
had drifted from its own builder — 109 vanished, 21 new, 58 re-routed on an
unchanged cache. The seed had not drifted. I was running the builder with the
wrong flags.

**What it actually was.** `build_kmk_seed.py` fills year, mint and catalogue for
part of its corpus from the web-rådata cache, and that enrichment was OPT-IN
(`--raadata`). The committed seed was built WITH it; my re-runs were not. Since
`seed_merge.merge_one` DELIBERATELY drops an un-curated field the fresh entry no
longer carries — «stale keys go away when the parser stops emitting them» — the
default run read as the parser having stopped emitting year/mint/catalogue and
deleted them. Clean specimen: `scripts/cache/kmk/81500.json` (ES) has neither
1690 nor Lange 763; `scripts/cache/kmk/web/81500.json` has both.

**How bad it was at the end of the chain**, which is the only place it shows:
232 losses — 125 finals gone, 25 stripped of `year_first`/`year_last`/
`year_label`, 7 catalogue shrinks. And it composed badly with `4c8bb50`: a final
that loses its year is then correctly dropped by the new undated guard, so the
two changes together would have removed 25 dated coins from the pages, each step
looking harmless alone.

**The fix is the default, not the merge.** The drop-what-fresh-omits rule is what
lets a parser fix retire a stale value — changing it would be wrong. What was
wrong is that the builder's default did not reproduce the artefact that is
committed. Enrichment is now ON; `--no-raadata` opts out; `--raadata` stays as a
no-op. Six tests in `test_seed_reseed_idempotent.py`, three of them pinning
merge_one's behaviour AS DELIBERATE plus the counterweight that curated fields
and `_curation_holds` survive omission.

**The clean re-seed then landed** (`2aa8275`): byte-idempotent apart from 274
`mint_verified` flags correctly flipping true; 9 coins changed, 11 gains, 0
losses, 0 stale finals, 0 missing citations over 15049 finals, render identical
on all thirteen pages.

**The generalisable lesson, and the audit that closes it.** Any builder whose
DEFAULT flags do not reproduce how its committed seed was built will silently
delete the difference on the next re-run, and the damage only becomes visible
after merge+absorb. **All eight remaining builders were audited 2026-08-18 —
none has the kmk shape.** Each was run with defaults from a clean tree, measured
seed-keyed against HEAD, and reverted: `bruun`, `galster`, `hede`,
`numismaster`, `numista`, `ucoin` byte-identical (hede only its `generated_at`);
`ikmk` 0 losses with 35 coins correctly re-routed out of `_unclassified` by
mint-registry gains since its 2026-06-24 seed; `ngc` 0 losses of the kmk kind.
Hypotheses tested and disproven: `hede --year-from/--year-to` defaults (1514 /
1914) DO match the committed window; `ikmk --no-thin` — default thinning matches
the committed artefact (no weight-list churn); `ucoin`'s `_collect_v1_ucoin_entries`
reads `data/locations/` which no longer holds coin yamls post-V1-teardown, yet
the seed is unchanged, so nothing depended on it. `ngc --scope` / `ucoin --entity`
scoping is safe as predicted — an untouched entity file is simply not rewritten,
and 135 ucoin entries the cache no longer covers survive as `orphan_curated`.

**One unrelated finding, for the curator — NOT the flag class.** A default
`build_ngc_seed.py` run deletes one hand-curated line on `ngc-167742`
(`royal_holstein`): `year_verified: false` with the comment «ND: date_line
«(1523-33)» is an attribution window … Held from widening the merge via
`_cross_entity` year_demote». `year_verified` is not in `seed_merge.CURATED_FIELDS`
and the entry carries no `_curation_holds`, so merge_one drops it exactly as
designed. `trace_coin why` records no decision behind it. The fix is a
`_curation_holds: {year_verified: "..."}` on that entry (or adding the field to
the builder's `extra_curated`) — left untouched, curator's call.

**Still open, and now unblocked:** the curator decision on declaring
`kmk`/`ikmk`/`ngc` buckets in the `seed_unsorted` phase lists. It was gated on
this repair. Completing Denmark's three brings **6280** coins onto the page
(1826 → ~7939), almost all un-triaged KMM museum specimens; ten of eleven pages
have the same gap. The derived-bucket implementation was written and reverted —
it is reproducible in about half an hour, and can be filtered (dated only,
catalogued only, per-entity) if the raw number is too blunt.

## 2026-08-18 (later) — pre-1544 Gottorp reaches the Denmark page

**Commits** `4c8bb50`, `48b4e17`, on top of the morning's three.

The two `rhinsk_gylden_fod` coins that I9-info surfaced — Frederik I Goldgulden
1531 and Christian III Ducat 1534, both Gottorp mint — now render on Denmark.

**The history, since it decided the shape of the fix.** The Gottorf ducal line
begins 19 August 1544 (Rendsburg Landtag, Adolf I); before that Gottorf is
Frederik's seat from the 1490 partition, and after his 1523 accession he governs
from it as King of Denmark, with the ducal-zone mint moved Husum → Slesvig/
Gottorp at that same accession (Wilcke 7-2 p. 186-187, via
`sh_ducal_zone_husum_1514.md` §3). So pre-1544 Gottorp coins are older than the
duchy. From 1544 the Gottorp dukes are sovereign co-rulers; Roskilde 1658 and
Copenhagen 1660 release them from Danish feudal bonds and they become Sweden's
ally against Denmark — which is why the Denmark page takes `gottorp_duchy` with
`year_to: 1543` and not wholesale (35 coins in, 314 out).

**What was deliberately NOT done: the entity was left alone.** I started by
re-routing pre-1544 Gottorp to `royal_holstein` in the mint registry, and had to
revert the lot — `trace_coin why` shows a curator cross-entity call of
2026-07-16 that already weighed this and chose `gottorp_duchy` on the ducal
legend «FRIDERICVS D HOLSACI / MO NOV AVREA SLESVICENSIS», which outranks Bruun's
«DENMARK» heading under §5. The consume-cap gets the same visible result without
touching that call. **Run `why` before the registry, not after.**

**Three findings from the reverted attempt. Two are now closed (see the
year-aware entry below); the third is still open.**

- `build_kmk_seed.py --write` today produces 109 vanished, 21 new and 58
  re-routed seeds (Norway→Denmark at 1642-1765) with no input change — the
  committed kmk seed is stale against its own builder. Reverted, untouched.

**The open decision — the seed_unsorted bucket lists are stale on ten of eleven
pages.** `denmark` lacks `kmk`/`ikmk`/`ngc`, `lubeck` lacks four, and so on: a
coin seeded from a source the page never listed is dropped by the pre-filter.
I built a derived-bucket fix (same medicine as the absorb tag set) and reverted
it — completing Denmark's three buckets alone puts **6280** coins on the page
(1826 → ~7939), almost all of them un-triaged KMM museum specimens. That is a
curator call about what the page is for, not a mechanical repair. The undated
guard in `4c8bb50` is the part of that work that stands on its own.

**Also fixed on the way:** ~1536 undated stubs were one bucket away from
rendering as blank-year rows, and `compute_coin_year_runs` had no None guard, so
the build died with a TypeError instead. Guard now at the shared choke point;
brunswick_lueneburg 1521 → 1491, no other page moved.

## 2026-08-18 — the stranded phase, and why the validator could not see it

**Commits — everything from 2026-08-07 onward is still local;
this session adds `20ccfd1`, `012e74a`, `a6a1c3e`.

**Task A is done, and it was 108 coins, not 17.** The handoff's figure was stale.
108 finals across 7 entities and 13 fuesse carried a real Müntzfuß beside
`phase: 'ngc'` and rendered on no page at all. A further 421 sit at
`seed_unsorted/ngc`, which is the normal un-triaged state and untouched.

**The cause was a promotion that moved the fuss and not the phase.** None of the
108 had a classification decision; `trace_coin why` prints nothing for any of
them. The fuss reached them through `curator_migrations` in absorb — when the
merger re-homed a seed onto a new NGC host and the stale V1 foundation was
purged, its curator classification migrates to the host. The applier
(`absorb_seeds_into_final_v2.py` ~2450) overwrote `fuss` from the
`seed_unsorted` placeholder, but the phase-placeholder list it consulted was a
hand-written literal that nobody extended when NGC landed on 2026-08-10. The
same concept already existed as `_SEED_TAG_PHASES` a thousand lines above, also
hand-written, also missing `ngc`. **Two independently maintained literals of one
set** — that is the mechanism, not the omission. Both are now one set derived
from the directory names under `data/v2/seed/`.

**The deeper half: the validator was structurally unable to fire.**
`schema.validate_cross_refs` (~1118) does carry «a coin's phase must be declared
by its fuss». It never sees these coins. `build._assemble_v2_location`'s per-coin
pre-filter DROPS a coin whose phase its fuss does not declare (~991) *before* the
`Location` object is built, so the validator only ever validates survivors. Two
implementations of one rule, filter first — which is exactly why
`--validate-only` exited 0 on data that renders 108 coins nowhere. The rule is
now stated on the DATA as `audit_v2` **I9**, where nothing can filter it away,
with two deliberate exemptions: `seed_unsorted`, and the fusses in
`build._DERIVE_PHASE_FROM_YEAR` (imported, not copied — a duplicated literal is
the very mechanism I9 exists to catch). Ten tests in
`scripts/maintenance/test_phase_declared.py`, including a live assertion over the
repository.

**One curator call inside the repair.** `unified-ngc-1175224` (4 Schilling Johann
1618-1622, KM 13 / Lange 539, sonderburg) sits before every Sonderburg 9¼ window,
which opens 1622. Decided: phase I, `year_first` left at 1618.

**New, and NOT taken on — I9-info has two cases.** `unified-dk-bruun-14741` and
`unified-dk-bruun-14783` carry `fuss: rhinsk_gylden_fod` in `gottorp_duchy`, for
which **no consuming page declares any phase at all**. They are invisible for the
same net reason as the 108, but the repair is a location-yaml periodisation
decision — add the fuss to Gottorp's phase list, or move the coins — not a
coin's phase. Left as a curator-review surface, reported informational so it does
not block commits.

**Overlap with Follow-up E, noted and not touched.** Both defects live in the same
render path and both are «classified data that never reaches the page», but they
are opposite ends of it: I9 is a coin the pre-filter drops, Follow-up E is a coin
the seed-render pass surfaces despite an exclusion. Nothing in this session's
change touches `data/v2/exclusions/`, and the seed-render pass is still
un-consulted by the build.

## 2026-08-17 — the Danish ducat card raised, and two defects deferred

Ducat card 5.9 → raised; phases re-cut to follow the coins (`4a2c834` `ff9d217`
`280674c` `18d27c9`). Off-strike exclusions and the parser-retraction gate
(`2496f8d` `18812cf` `d392810` `7f59831`) closed. Task A (`phase: 'ngc'`) was done
2026-08-18. A deliberate asymmetry to leave alone: the ducat phases end 1802, the
timeline status layer runs to 1813 (phases follow coins, status follows law).

**Still open:**
- **Task B — richer `pdate_label`**: give minting / standard / circulation years
  separately, matching the timeline bar's three layers.
- **Follow-up E — an exclusion does not reach the render if the coin is still in
  the seed layer.** `scripts/build.py` never reads `data/v2/exclusions/`; absorb
  removes the coin from `final`, but the seed-render pass in `_assemble_v2_location`
  surfaces it again. Confirmed: `dk-numista-387448` (KM PnC20) and
  `dk-numista-387243` (KM PnD20), excluded 2026-07-12, still render. Scope NOT
  measured — grepping HTML for seed ids is the wrong instrument; reproduce the
  seed-render pass's selection. Shared render path → own session.
- **Follow-up D** — for the 32 KMM stubs with no index and ~20 with bare `schou`:
  does a Hede/KM number exist in any source we have not read, or is the ceiling a
  new harvest? Check before planning.
- **Follow-up C** — `unified-dk-hede-nf3h62` (1 Speciedaler 1667-1669, mother of the
  excluded 1668 off-strike) is still `seed_unsorted`; sibling `nf3h57` is `9_25_thaler/I`.
- `ngc-1098157` (PnA19, 10 Ducat, no year, only a Pn number) — needs its own call;
  carries a stale `fineness_verified: true` with no fineness.
- **Re-run needed**: a merge-candidate scan must not gate on nominal fraction
  («1 Kurantdukat» = «12 Mark», «1 Speciedaler» = «2 Rigsbankdaler»). The
  «119 of 125 unsorted Danish gold without candidate» count used such a filter and
  is unproven.
- Card ceiling: C1 «why» — no source gives a motive for adopting the standard.

## 2026-08-16 — the ducat gets three dossiers, and its 67 turns out to be Venetian

**Commits — everything from 2026-08-07 onward is still local.

**The question that ran the session:** where does the imperial ducat standard —
67 pieces per rough Cologne mark at 23⅔ Karat — come from? Answered as far as the
sources reach, and the answer is now in `docs/research/ducat_origins.md`.

**What was established.** The family's ancestor is the Florentine fiorino d'oro of
1252, which the Bundesbank catalogue calls «the progenitor» and from which Venice
(1284), Hungary (1325), Bohemia, Portugal (1457), Spain (1497) and the Rhenish
gulden all descend — which is why every one of them computes to ≈66 per rough
Cologne mark. The ducat's **67 is Venetian**: Bobzin has Venice cutting its ducat
from 3,54 to **3,49 g in 1526**, and 233,856 / 3,49 = 67,007. The **fineness is
Rhenish**: Jesse has the electors striking Florene «23⅔karätig» before 1365,
after which their gulden fell to 18½ by 1490. The margin sits in the fineness,
not the count. And as a **legal** figure 67 / 23⅔ begins in 1559 and not before —
Esslingen 1524 sets only the mark, Augsburg 1551 has no ducat, and the pre-1559
German ducats scatter from 65,7 to 68,5.

**Two readings were tried, demoted, and kept for the trail** (§6c Troyes-mark,
§6e mint-margin). §6e's arithmetic still holds and still excludes Rhenish gulden
as source metal; it is simply no longer needed to explain the number.

**Three dossiers now exist and cross-link:** `ducat_origins.md` (shared),
`dk_dukat_portugaloeser_fod.md` (Denmark), `de_reichsdukatenfuss.md` (the
imperial ordinance line). Each carries its own open-questions list with what
would settle each item.

**Data changes that shipped:** Grevens-Fejde re-dating (Galster 88/89/90 →
1534-1536, root-fixed in the seed builder with tests); the 1604 Klippen fraction
release; the Denmark ducat timeline given Denmark-scope events (mint 1531-1802,
status 1531-1813, circulation 1531-1873 faded from 1833); both ducat descriptions
rewritten with the Portugaløser included; six new `refs_pool` keys;
coingallery.de registered in `SOURCES.md` §6.6.

### Open, and each has a named next step

* **`fuesse.yml::reichsdukatenfuss.events` anchors are stale.** Both
  `first_adoption.anywhere` and `first_mint.anywhere` are 1513 and both notes
  cite Galster c2g-89/90 — re-dated this session to 1534-1536. The earliest
  Danish piece is Galster 46 of **1531**; the event's own scope label covers the
  Reich, where the earliest attested strike is **Hamburg 1497**. **Curator
  decision, deliberately not made:** these events drive the rendered timeline on
  every page. Full statement in `de_reichsdukatenfuss.md` §7.1.
* **Hamburg 1497's fineness is unpublished** — the single most valuable missing
  datum on the German side (`de_reichsdukatenfuss.md` §7.2).
* **The 1559 drafting record** would settle whether Ferdinand I set 67 against
  the Hungarian standard he had held since 1526 (`ducat_origins.md` §7.13).
* **Pohl, *Ungarische Goldgulden des Mittelalters (1325-1540)*** would settle the
  Hungarian specimen-level questions; **van Gelder & Hoc** the Low Countries
  census; **Jensen/Skjoldager (2021)** the authorising act for the Danish 1531.
* **Bobzin's «3,49 g» — fine or gross?** Decides whether the Reich's margin is
  1,40 % or the whole 23⅔-against-pure difference (`ducat_origins.md` §7.14).

### Two project-level lessons recorded outside the dossiers

* **`hintergrund` beats `description`** in the location template's fuss title
  block — so editing a location's `description` override changes nothing on that
  page. Now in `docs/CONVENTIONS.md`; found the hard way when a rewritten Danish
  card produced no visible change and the previous text turned out never to have
  rendered either. **Verify prose edits on the built page, not in the YAML.**
* **New skill `research-dossier`** — writes and scores `docs/research/*.md`
  against a 6-criterion rubric. Registered in `CLAUDE.md` §Skills.

---

## 2026-08-15 — the 1604 gold Klippen get their own standard, and Denmark's ducat phase splits at 1602

**Commits — `9f0b338` (dossier) + the fuss / denmark / data /
handoff commits of this session, on top of everything from 2026-08-08.

**What triggered it.** A question about the `tarif-1604` phase turned into a
placement problem: those four Klippen (3 · 4 · 6 · 8 Daler, Hede 10-13) sat under
`reichsdukatenfuss`, which the ordinance that created them rules out.

**The primary source finally arrived.** Wilcke I is online at danskmoent.dk, and
**p. 69** carries the schedule of the ordinance of 8 September 1602 under a
column headed «**Lovbestemt Værdi**». The May dossier
(`docs/research/daler_klippe_1604.md`) had asked for exactly those pages; it is
now extended with the ordinance table, the **20 November 1604 revision** (4 Daler
re-cut to 24½ per mark at 20⅓ karat, «fine Mark til 115½ Dlr», 8,087 g — our
recomputation gives 8,0871), the boundaries (February 1609 left the gold alone;
the next event is the **Guldridder 1611-13**, absent from our data), and a batch
of 552 four-daler pieces found overweight and re-melted into 588.

**What settled the placement.** Against the ordinance's own Ungersk Gylden the
Portugaløser is 9,996 ducats and the Gylden 0,999 — round numbers. The Klippen
give 2,393 / 3,586 / 4,877, no relation at all. They count in the SILVER daler:
at Wilcke's 12,80:1 the 4 Daler is 4,000 silver daler and the 6 Daler 5,995. And
they divide the FINE mark — on the rough mark the denominations give 96 / 106½ /
106 and no common footing.

**New fuss `115_5_daler_fod`** — «115½-Dalerfod», historical_name
«Gulddalerfod», `grid_unit_convention: fein`. The figure is Wilcke's own (curator
choice: name the standard as legislated). Our coins were struck to the 1602
formula and read ~2 % heavy against it — ordinary specimen deviation, visible as
Δ. Two schema notes worth remembering: `fineness_standard` carries the
ordinance's FLOOR (20 karat) because its only consumer splits «reduced» tariff
coins and none of this series is reduced against its own ordinance; the variable
karat lives in `fineness_period` as free text.

**Denmark's ducat phase I split at 1602.** It claimed «Probe bleibt durchweg
.986» while every Christian IV Ungersk Gylden from 1603 is .972 — the ordinance
set it at 23⅓ karat, four grains under imperial, same rough weight. Phase I now
ends 1601; new phase `I-1602` runs 1602-1611 (end evidenced: 1609 left the gold
alone, 1611 brings the Guldridder). The phase is deliberately NOT uniform in
fineness — the Portugaløser sits at 23½ in the same schedule, because the
ordinance sets a karat per denomination.

**Phase II carried the same false claim and needed a different fix.** The data
shows a split, not one value: Copenhagen runs .979/.980 across 227 readings while
.986 survives in 8 — all Glückstadt and Tönning, i.e. the duchies inside the
Empire. Title, description and the Danish card's Grundwerte now say that. The
GLOBAL `fuesse.yml::reichsdukatenfuss` was deliberately left alone: it describes
the imperial standard correctly, and Gottorp / Rantzau / Lübeck still hold it.

**Verification**: re-flow 6662 → 6662, 10 changed, 0 losses; 852 tests; build
clean; all three refs cited from prose (24 / 18 / 12 times).

### Closed same day
* **The three Klippen without a `fraction` were held that way on purpose.**
  `dk-tid-163409` / `dk-tid-163410` / `km-27-chr-iv-1604` each carried
  `_curation_holds: {fraction: "removed — the Daler face is NOT a clean Münzfuß
  multiple (4 Daler != 4 Dukat) … Pending curator decision"}`, added by `0f040f2`
  when the coins still sat under `reichsdukatenfuss`. The inference pass skips
  any entry holding `fraction` (`absorb_seeds_into_final_v2.py:2558`), so it
  behaved exactly as designed — there was never a control-flow defect, and the
  monotonic-guard hypothesis recorded here earlier was wrong. Under
  `115_5_daler_fod` the Daler IS the fuss unit, which is the decision the hold's
  own text was waiting for; the curator released it 2026-08-15 and absorb set
  '4' / '6' / '8'.

  The visible effect is the Δ column, not the row order: the three now compute
  against the ordinance soll at −0,04 % / −0,07 % / −0,06 % (worst alternative
  reading −1,77 %). Order was already 3 · 4 · 6 · 8 via the nominal-quantity
  fallback and did not move.

  Third time in a week that a value disagreeing with expectation turned out to
  be a curator decision rather than a defect — §0b-1 exists for exactly this, and
  `trace_coin.py why` would have answered it in one command.

### Open, deliberately
* **`implied_fuss` ignores `grid_unit_convention`** (noticed 2026-08-15 while
  clearing the holds above; NOT introduced by that change). `compute.py:1054`
  and `:1109` both compute `fuss.grid_unit_g / (metal_g / k)`, and for a gold
  fuss `metal_g` is the ROUGH weight (`:1049`). On a fuss declaring
  `grid_unit_convention: fein` that yields coins-per-ROUGH-mark while the card
  states the fine-mark figure — for `115_5_daler_fod` about 96 against a
  declared 115½. It does not surface today because the line only renders at
  |Δ| > 2 % (`:1184`) and no reading of the four Klippen reaches that. The other
  exposed fuss is `vereinsgoldmuenze`. The fix is to divide by the coin's
  fineness before the ratio when the convention is `fein`; it needs a check of
  every `fein` fuss first, since silver fusses reach the same line through
  `weight_fein_g` and are already correct.
* **3 Daler**: mint accounts say «half a 6 Daler Klippe» (6,588 g at .924), the
  unique specimen weighs 7,42 g. It is in the fuss without a `fineness`.
* **Haderslev 1591-93**: hede .986 vs three sources .972. Ernst, NNUM 1953 s. 198
  would settle it. Wilcke separately calls a later improvement of the Gylden
  toward imperial «muligt» — possibility, not fact.
* **Guldridder 1611-13 / 1627 / 1629** — missing from the data entirely.
* **Bruun's «6 Daler = 3½ Ungersk Gylden»** (1 Gylden = 1,714 Dlr) contradicts
  the ordinance's 1⅝ (1,625) by 5,5 %. Recorded in the dossier, not adjudicated.

## 2026-08-10 — Queen Sophie's 1584 gift set: split apart, and its seventh piece finally harvested

**Commits — `6b9ab63` (the split), `c6bf7c0` (the Engelot),
submodule `692f78054`. `8e0f0ad` + `36aca53` ahead of them belong to ANOTHER
session; leave them alone.

**Hede 7 and Sieg 29 are SET numbers, not type numbers.** The reign index
f2hede.htm prints ONE row — «7A-G | 29» — covering seven different
denominations. Any two of the seven can auto-glue on those false shared bases,
and blocking one pair just moves the fusion onto the next: blocking 7E-7F sent
it straight to 7F-7G. `merge_decisions/danish_realm.yml` now carries the full
21-pair clique. If an eighth record of this set ever appears, extend the clique
before flowing it, not after.

**Engelot 7D was never harvested because of its URL.** danskmoent hosts it at
the site root as `/engelot.htm`; `fetch_hede`'s cNhM / fNhM pattern never
matched, and the galster parser that caught the page by accident filed it as a
reign-overview and skipped it. `fetch_hede` now detects irregular coin links
(pure-anchor-list cell + conforming sibling + denomination-shaped anchor text —
isolates exactly this one page across all 21 overviews) but harvests only what
`IRREGULAR_COIN_PAGES` maps to an explicit Hede-shaped cache name, warning about
anything unmapped. Cached as `f2h7d.htm`, seeded as `dk-hede-f2h7d`.

**OPEN — the Engelot's Müntzfuß.** It sits in `seed_unsorted`, gold, 5.06 g, no
fineness written. Wilcke 1950 tabulates «Angel (Engelot)» under Engelsk Moent at
5.084 g rough / 5.057 g fine, which the specimen sits just under — but those
digits are OCR-degraded in the cached scan, so nothing was written on their
basis. To close it: a clean scan of that table, or Wilcke 1931 «Frederik II.s
Guldmoent 1584», Daler Mark og Kroner s. 85-90, which danskmoent cites directly
for this set. The project has no Angel/Engelot Fuss card; the sibling
English-model cards (`nobel_fod`, `rosenobel_fod`, `sovereign_fod`) are the
shape one would take.

**f2_guldkrone_fod is no longer a two-year Fuss.** The set's Guldkrone (7F, 3.38
g) went in as a new Phase II (1584) on gross weight alone per §8a step 4 — the
source publishes no fineness and none was written. Window is now 1563-1584 and
the documented-window hiatus to Christian IV reads 34 years, not 55, in all
three languages.

**Two traps that cost time here, both worth remembering.**
(a) `cmd 2>&1 | tail -2 && next` does NOT stop on failure — `tail` exits 0. A
`trace_coin snapshot` that correctly REFUSED a half-applied tree was read as
having aborted the chain, and a second merger was launched on top of the first;
two `merge_seeds_cross_source --apply` ran concurrently over the same
`seed_unified/` before being killed. Check the rc, not the pipe.
(b) A re-flow can silently drop curation. `verify_reflow` caught `f2h7g` losing
its curated nominal, its canonical .770 fineness with the §4 note, and its
`_curation_holds` — the entry had briefly been absorbed into a sibling and came
back rebuilt from the unified. Restored verbatim from HEAD. Run verify_reflow
before believing a re-flow was clean.

**Why the seed diffs look enormous for one coin.** Purely positional. The
builder is deterministic (consecutive runs differ only in `generated_at`), key
order is stable, and `royal_holstein` came out semantically identical — 0 added,
0 removed, 0 changed — while showing 568 changed lines. Same class as the
seed_unified churn in `8e0f0ad`: there, 116 of 371 gottorp classes were RENAMED
because a unified class is named after its top-authority member (§9b) and the
list is id-sorted, so each rename moves a ~40-line block. Not a formatting
regression; the line counts just overstate the semantic change by roughly ten
times.

## 2026-08-07 — the Christiania 3-Dukat re-grouping, and three heals for one accumulation defect

**Commits — `153fc9d`, `0ff9a23`, `0bb97f9`, `d157b27`,
`217895f`, `cdd1bcc`, `dacf5fc`, `aec0e73`, `04234cc` (+ submodule `1727099ba`).

### What the session was actually about
Group B of the `8_dukat` triage. It turned into a pipeline session because the
coins kept exposing mechanism.

**The Christiania 3-Dukat family had a systematic off-by-one KM-to-Hede
mapping** (`d157b27`). NumisMaster and ucoin publish a Krause number and nothing
else; the danskmoent Hede pages publish hede+schou and no Krause; every coin in
the family is «3 Dukat, Christian V, Christiania, 1673». Register intersection
empty → the matcher decided on metal+nominal+ruler+year → each KM landed one
class early. Curator read the reverse designs (lion vs elephant, rider vs bust)
and settled it: KM 124=Hede Norge 5, 125=10, 126=12, Hede 14 has no KM.

Two implementation lessons in that commit worth not re-learning:
* blocking only the OBSERVED wrong edge is useless — freed from nc5h10,
  MC_110811 auto-matched nc5h12 instead and force_union merged both classes.
  The matcher has no signal to prefer any particular wrong partner, so the
  constraint must be TOTAL (97 pairwise no_merges).
* a re-grouping that REMOVES a value needs a manual final reset: absorb unions
  catalog+sources and never subtracts.

### The recurring defect: deep-merge accumulates, the gate sees a shrink
Hit **three times in one day** — KM in the finals, the sibling-Schou heal, the
off-strike-aside heal. Each time a correct, verified cleanup was blocked by
`verify_reflow` with no way to tell it from real loss, and the only exit was
`--no-verify`.

Resolved structurally in `04234cc`: `heal_hede_retracted_refs.py` writes
`data/v2/_retracted_refs.yml`; `verify_reflow` reads it exactly as it already
reads `exclusions/`. **If you fix a parser and the seeds do not change, this is
why** — `catalog` is in DEEP_MERGE_FIELDS and list-capable, so a re-seed unions.
A heal is mandatory, and the ledger is what keeps the gate honest afterwards.

### Open, with the evidence already gathered
* **`c5h39` / `c5h40` — CLOSED 2026-08-08. Not a defect. Do not «fix» it.**
  This entry was on the open list twice with two different wrong diagnoses,
  both of mine, both from comparing the seed against danskmoent and the parser
  cache without reading the `_source_errata` sitting ten lines below in the very
  same seed entry.

  What is actually going on: danskmoent prints «1 Dukat = Hede 40 / 2 Dukat =
  Hede 39». Bruun's physical specimens print the opposite — lot 13186 (NGC
  MS-63, 3.45 g) reads «Fr-161; KM-A433; Hede-39; Sieg-106; Schou-4», lot 17098
  (MS-62, 6.94 g) gives Hede 40 / Sieg 107 / Schou 3. The curator called it for
  Bruun on 2026-07-16, and that call is implemented in two places:
  `_KNOWN_HEDE_TYPOS` in `parse_hede.py` swaps the tags, and each seed entry
  carries two `_source_errata` (sieg, schou) quoting the lot.

  So «Schou 4», the value earlier notes called a phantom appearing nowhere on
  the page, is Bruun's own reading of the coin in hand. The Sieg values look
  crossed against the cache precisely because danskmoent's per-block refs follow
  danskmoent's inverted denominations, which the erratum supersedes.

  **A guard now exists so this class of mistake is one command away from being
  caught:** `trace_coin.py why <seed-id> [--field N]` prints every curator layer
  touching a coin — errata, holds, the parser's page-keyed override tables,
  exclusions / merge / classification decisions, the retraction ledger, and the
  page's own verbatim text. CLAUDE.md §0b-1 makes it mandatory before calling
  any value wrong; PB-13 is the procedure. Prose alone was not going to fix
  this — §0b already said «verify from the real data» and the mistake happened
  twice anyway, because the source and the cache were BOTH read and the layer
  between them was the answer.

  Two attempts to «repair» this working construction were made and reverted;
  don't repeat them. Teaching DIRECT_HEDE_HEADER_RE to accept a header whose
  Hede number is followed by refs is INERT — a full re-parse changed no key.
  Emptying `_INVERTED_TAG_PAGES` is strictly WORSE: it lets danskmoent's
  nominal and refs re-attach after the swap, so the 2-Dukat takes the 1-Dukat's
  Schou 3 / Sieg 107. That suppression is part of the fix, not a leftover, and
  its «needs a proper fix» comment is stale.
* **Galster scope, re-measured.** A parallel agent reported «716 of 842 seeds
  never overlap»; that counted seeds LACKING the field and missed the
  ruler-derived fallback. Real figures: 798 scoped, 44 bare, of which 14 Galster
  values sit in both buckets. Causes are source-side ruler spellings
  (natmus.dk's own `authority`: «Cristian 3», «Chrsitian 2», «Chrsitan 2» —
  fixed by an explicit alias table, NOT by editing the stored value, which
  would be a §CN erratum), plus ordinal-less «Christian»/«Frederik» and 36
  non-regnal authorities (Rigsrådet, Interregnum, Søren Nordby, the Norwegian
  archbishops) whose Galster volume is historical knowledge — a curator call
  (§8a), left bare on purpose.
* **§9.4 surface measured** with `MERGE_EVIDENCE_GATE=r1`: 227 confident
  verdicts demoted, 221 merges that would not happen, concentrated in
  danish_realm (182). That is the review queue, NOT the error count — many are
  legitimate (the whole nc5h* family needed 143 forced merges for exactly this
  reason). **Re-measured after the parser work: 227 again, Δ 0**, and a
  before/after of the plain run shows the parser fixes changed NOT ONE merge
  verdict (unified, confident and lowconf all identical). I had predicted the
  number would RISE because false Schou edges were masking real disjointness;
  that was wrong. The borrowed Schou numbers were wrong DATA and a latent
  hazard, but they were never load-bearing for a merge — the classes were held
  apart by the Hede conflict regardless. Worth remembering before framing the
  next «false unifying edge» as active damage: measure whether it fired.
* **Triage** `8_dukat`: A closed, B down to B3 Portugaløser (3 + a separate
  `3_portugaloser` category of 5 — one family, review together) and B5 (1, no
  nominal). Then C (10), D1 (13), D2 (19), E (3).
* **Deferred on dead resources**: `denmark-numismaster-110817` (KM A140, sole
  source, numismaster.com answers 000), A3's `denmark-numismaster-65781` and
  `kmk-439652` (no images). The tracker `output/scratch/dukat_triage_progress.md`
  (gitignored) carries the per-coin analysis.
* **Also noted, not chased**: `kmk-83604` was an authority-only stub excluded in
  July that had since been absorbed into a documented 6-source class on no
  catalogue edge at all — the §9.4 over-merge signature. The dead exclusion was
  removed; whether that absorption is legitimate is untouched.

## 2026-08-01 — three catalogue-index losses in the Bruun chain, and what they hid

**Four commits (10 ahead overall): `138c8ca` code, `bdba13c`
seeds, `dfb6145` the Pn change + the Rigsbanktegn fold, plus two submodule
commits (`7bbe58fc8`, `fe61eee4c`).

Started from a curator question — Bruun lot 1070 prints `KM-PnA16` and our seed
had no km at all. Three independent losses on the path from PDF to seed:

1. The KM ref regex allowed ONE prefix letter, so the two-letter Krause
   registers (`Tn` tokens, `PM` plate money) were dropped — 15 lots.
2. The Pn regex demanded a digit straight after «Pn», so the series-letter forms
   (`PnA16`, `PnH16`, `PnJ16`, `PnG16`, …) matched neither pattern. That marker
   is the §9 item-5 gate for the off-nominal test.
3. **`catalog.others` was existing-wins on merge**, so neither parser fix could
   land. This was the one that mattered: teaching the parser a new catalogue is
   useless if the merge drops the addition on every regen. It was also
   swallowing a Hauberg ref in galster, unrelated to Pn.

**What that uncovered.** Six Rigsbanktegn 1813-1815 had been rendering as TWO
coins each for as long as the data has existed — the Bruun half holding Hede /
Sieg / Schou, the commercial half holding the Krause `Tn` number and every
weight. Complementary registers, and no audit could see it because they were
formally distinct classes. `Tn` was the only shared key, and the regex ate it.
Folded (pairs recorded in `dedup_final_foundations.py`), keeping the
Bruun-anchored entry — right on `nominal` and on `kind` (§6: a copper token is
scheide, the other half said kurant).

Separately, `PATTERN_RE` carried `Pn\d+`, which CLAUDE.md §9 item 1 explicitly
forbids as a skip criterion. Five full-weight gold coins were suppressed by it
and nothing else — four Portugaløser/halves 1653-1655 and a 10 Ducats 1699. They
are now in seed_unsorted. **Consequence for the 8_dukat triage: that set is
built from what reaches the seed, so it was incomplete — group B in particular
should grow when the set is regenerated.**

**OPEN — spawned as `task_28d22baa`.** The re-merge expelled 15 KMM specimens
from those classes into singletons. They differ from the retained KMM records
only in having no `metal` value — missing data, which under §4 must not disprove
a merge. Nothing ships worse (their museum URLs were already on the finals and
stayed; the field-by-field final diff against HEAD shows 7 entries changed, 6
duplicates gone, 0 new, zero URLs lost), but the matcher's membership graph is
wrong and needs the systemic fix.

## 2026-07-31 — A3 dukats: one closed, three blocked on the curator

**Two commits: `a18432d` (main) + `285c481f1` (submodule).

**A3 of the `8_dukat` triage** (`output/scratch/dukat_triage_progress.md`,
gitignored — the full per-record analysis lives there, don't re-derive it).
The plan said "one absorb, mechanical". None of the four was mechanical.

  * **`dk-bruun-7396` — CLOSED**, excluded as a Guldafslag (§9.3). Bruun lot
    1133: "a gold planchet struck to a Double Ducat weight standard with the
    dies customarily used for a 16 Skilling", Fr/KM-Unlisted; danskmoent f4h47
    Zincksamlingen lists it as "1713, Guldafslag, Schou 1a". Silver mother
    `hede-47-fr-iv-1713` kept.
  * **`denmark-numismaster-65781` (KM 387) — DEFERRED**, no image obtainable.
    numismaster.com/MC_65781 does not load and ucoin tid=97535 carries no
    photos. Two over-merges sit in that node, in opposite directions; the
    analysis is complete and one photo of KM 387 settles it.
  * **`kmk-439652` — DEFERRED**, no image obtainable.
    samlinger.natmus.dk/KMM/object/439652 currently serves no images (the
    record lists three .tif assets but the page won't show them). Its
    typeNumber contradicts the object; resolving it needs a `_source_errata`,
    which needs more than a motif string.
  * **`dk-hede-f5h9` — CLOSED** (`6a5aa40`). Curator confirmed visually that
    Hede 9 = KM 564; 3 of the 12 `no_merges` in the 1747 cluster were revoked
    and the four seeds merged. The class now carries both indexing traditions
    (km 564 / fr 266 alongside hede 9 / schou 10 / sieg 30), four weight and
    fineness readings, and a verified Kopenhagen mint the KM sources lacked.
    Left seed_unsorted for reichsdukatenfuss/III. The other nine no_merges
    stand, with a comment marking the revocation so a later pass does not
    restore them for symmetry.

**The mechanism worth remembering — a parser filter does NOT remove a coin.**
I added `(?:gold|silver) planchet` to `02_parse_lots.py::PATTERN_RE` and
re-ran the whole pipeline: **zero changes**. The builder stops emitting the
lot, but `merge_seed` keeps entries the parser no longer produces
(`orphan_curated`) precisely so data is never silently lost — the seed entry
just migrates to the file's orphan tail. What actually drops a coin from the
render is `data/v2/exclusions/<entity>.yml`. Both are wanted: the filter stops
a re-harvest re-introducing it, the exclusion removes it. `dk-bruun-7235`
(the medal excluded 2026-07-27) is the same shape and was already handled this
way.

**Process failure to not repeat: check `no_merges` BEFORE presenting a merge
table.** I ran `merge-candidate-table` on all four records, showed the curator
a clean verdict for `dk-hede-f5h9`, got approval, wrote the `merges` entry —
and the merger refused it against nine standing `no_merges` from `de3b86d`
(2026-05-31). The approval was given without that fact on the table, so it was
void; the entry was reverted. The candidate-scan step must query `no_merges`
for every proposed pair.

**Three of the twelve `no_merges` in that cluster were revoked** — the curator
looked at the images and confirmed. Nine were correct and stay. The evidence
that carried it is a two-system type match, not the elimination argument first
offered. danskmoent (Hede) and NumisMaster (Krause) described these coins
independently, and the three pairs line up on BOTH sides of each coin with no
cross-matching: Hede 9 "portraet" (bust) / "vaabenskjold" vs KM 564 "Bust
right" / "Crowned oval arms"; Hede 11AB "portraet, HEL FIGUR" / "vaabenskjold"
vs KM 565 "robed King STANDING" / "Crowned draped oval arms"; Hede 13 "portraet,
HEL FIGUR" / "Christiansborg fort" vs KM 566 "robed King STANDING" / "Fortress
of Christiansborg". Hede 9 is the only one with a bust; Hede 13 the only one
with the fortress. One node is nailed by a source rather than inferred —
Numista N#147904 (KM 566) cites "Hede 13" in its own references.

The `de3b86d` verdict quoted in the file is only "KM 564 i Hede 11AB tse rizni
monety". Its own comment lists "(4) Hede 9 / Sieg 30" with no KM at all — the
question "which KM does Hede 9 carry" was never asked. The same comment claims
"Hede 11AB … Fr 266", but Fr 266 sits on KM 564 (N#342563) while f5h11ab has
Fr 271 (N#322683) — that half of the comment is wrong.

**Also surfaced, unrelated to A3 but in the same node**: `km-455-chr-v-1699` is
a second final carrying Hede 57 / Schou 27 / Sieg 115 with an empty
`composed_of` — two classes on one Hede type.

## 2026-07-30 — the last two cross-entity tails closed + trace_coin hardened

**Four commits (25 ahead of origin overall): `64aeece` five
cross-entity decisions, `0e0ab79` Rendsburg research note, `3f19069` merge +
absorb, `0b4259b` trace_coin.py adoption/reclassification split + `check-phases`.

**Both tails the previous entry left open are CLOSED.**

  • **⅕ Rigsbankskilling 1842, Altona** — was FOUR classes (KM 723, KM 724, a
    lone ucoin KM 724 stranded in danish_realm, and the Hede record alone) → one
    class of 7 sources carrying both Krause numbers. Key is Hede 13, whose index
    entry describes exactly this pair: 13A (Sieg 1) Rigsbankskilling, 13B (Sieg
    2) R.B.S. The letters differ by REVERSE LEGEND, which Numista confirms
    independently (N#19000 spells it out, N#41421 abbreviates). Copper, 1.462 g
    on both. The earlier reading that took the stub's «FF / K» for a mint split
    does NOT survive checking — both Krause numbers read Altona and FF / K are
    mintmaster marks. Recorded in the decision so it is not re-derived.
  • **Rendsburg 1716-1720, Frederik IV** — four coins (12 Skilling KM 6, 1
    Skilling KM 5, 1 Dukat KM 8, ½ Dukat KM 7), each split because NumisMaster
    files them under the Krause SECTION HEADING «HOLSTEIN-GOTTORP-RENDSBORG» and
    the builder read that country field as an issuer. All four have `ruler: None`
    — it was never a statement about the issuer. `royal_holstein` is correct, and
    `docs/research/mint_year_transitions.md` now says why instead of asking:
    danskmoent files them in the Frederik IV volume (Hede 60-63, mintmaster
    Bastian Hille at Rendsborg); the 12-skilling pieces were cut to 10 skilling
    by the Danish ordinance of 15 July 1726, a royal act over royal money; and
    Rendsburg was the crown's second-largest fortress, while Denmark had stripped
    Gottorp of its Schleswig share in 1713. No year-override for Rendsburg.
    `gottorp_duchy`'s pending list shrinks by exactly these four.

136 forced merges (was 131). Verified seed-keyed with `trace_coin.py diff`: zero
seeds vanished, zero finals lost, zero source drops. Seven phase changes, all
I → II and all corrections — six are the ⅕ Rigsbankskilling records joining the
Hede 13 class (Phase I of 18_5_thaler runs to 31 Dec 1841, Phase II opens with
the ordinance of 18 Dec 1841, so the three classes carrying I had it wrong).

**trace_coin.py — two corrections from real use, both worth knowing.**
  1. A seed has no classification of its own; it reads its final's fuss/phase.
     So «this seed's fuss changed» meant two things in one bucket. Now split by
     whether the final id stayed: RECLASSIFIED IN PLACE (same final, own value
     changed — still a loss, still exits 1) vs ADOPTED THE HOST CLASS (moved to
     a different final and took its value — merge mechanics, reported for review,
     not counted as a loss). Also fixed a real defect found while editing: fuss
     and phase were compared on separate if/elif branches, so a phase-only change
     could be missed entirely.
  2. New `check-phases` mode, in the curator's framing: coins and ordinances
     dictate the years of a phase, not the reverse. It never suggests trimming a
     coin's years (§4) — it reports PERIODISATION MAY NEED WIDENING and PHASE
     ASSIGNMENT IN QUESTION, and always exits 0. Its first cut produced 648
     findings against 22 real ones because it judged every coin against every
     location defining the fuss; scoping to pages whose `consumes_entities`
     actually cover the coin brings it to 20 + 18. Same class of error as keying
     a diff on unstable ids: comparing against the wrong reference and believing
     the number.

**OPEN — next session:**
  • `check-phases` has 20 + 18 unreviewed findings. They are questions for the
    curator, not defects — work through them with the widening/assignment split
    in mind.
  • `km-735-2-chr-viii-1847` (1842-1848) and `km-721-3-chr-viii-1842`
    (1841-1842) now sit in 18_5_thaler **II** in `royal_holstein`. II follows
    the same 18 Dec 1841 reasoning as the ⅕ Rigsbankskilling above, but
    km-721-3's `year_first` is 1841 — inside Phase I by §8.2's first-year rule.
    Still a curator call.
  • Bruun builder defaults `kind: kurant` — it stamps kurant on a .250-fine
    4-Skilling Scheidemünze. Harmless post-merge (foundation wins) but wrong at
    the seed layer.
  • Next triage group is **A3** of `output/scratch/dukat_triage_progress.md`
    (gitignored): late era 1687-1747, four records — `numismaster-65781`,
    `kmk-439652`, `bruun-7396`, `hede-f5h9`.

## 2026-07-27 — A1 Christiania dukats closed + D48 (`merges` names the whole class)

**Four commits: `8f1e1b7` (approved merges + orphan heal),
`2281ba0` (merge applied, zero member losses), `40fc74c` (D48 rule),
`8a1b0d7` (promotion).

**A1 group is DONE** — 8 promoted to `reichsdukatenfuss`/II, 1 dropped
(`7235`, medal). The last two arrived merged, not raw: `unified-dk-hede-nc5h6`
(½ Dukat, Hede Norge 6 + Schou 40) and `unified-dk-hede-nc5h7` (1 Dukat,
Hede Norge 7 + Schou 34).

**D48 — the rule worth remembering.** A `merges` entry must name the WHOLE
intended class, never the minimal pair. `force_union`
(`merge_seeds_cross_source.py` ~line 2369) clears AUTO no_merges only between
the classes it EXPLICITLY joins; a transitively auto-joined member gets no such
clearance. So `[dk-hede-nc5h6, dk-bruun-10509]` EXPELLED `dk-tid-145745` from
the very group it was meant to enrich. Naming all four fixed it in one pass —
no code change, no matcher gate. Encoded in the `v2-merge-coins` skill (Step 2
+ Hard rules) so it is read at authoring time.

**Mirror half**: for the inverse (a zero-overlap record ATTRACTED into the
wrong class) the surface is `no_merges`. Used here to keep the km-118 records
with Hede 3 and to protect the 2026-07-25 KM 119 split from `dk-hede-nc5h8`.
Once both fronts were closed, `nc5h8` auto-joined its real partner
`dk-bruun-10498` unaided on `hede 8` + `schou 15`, and now carries the correct
**km 120** instead of 119 — a neighbouring type fixed as a side effect.

**The seven Hede Norge seeds of `6db6856` are now merged** — the deliberate
`seed/` vs `seed_unified/` divergence noted in `8f1e1b7` is RESOLVED, do not
act on that warning any more. Landing state: nc5h1 → km 111/hede 1;
nc5h2 → km 112/hede 2; nc5h6 → km 103; nc5h7 → hede 7 (no KM published);
nc5h8 → km 120; nc5h64 single; nc5h66 absorbed into
`unified-dk-numista-101800` (4 Mark Kongsberg, which already carried hede 66 +
schou 6). Verified: 0 of 2169 prior classes split or lost a member.

**Attribution caveat to carry forward (nc5h7).** The DANISH Hede 7
(`danskmoent.dk/chr/c5h7.htm`) is also a 1 Dukat u.år of Christian V with
metrics identical to the digit — 3,490 g / 0,979 / 3,418 g. Weight and fineness
CANNOT discriminate; only mint (Christiania vs København) and Schou (34 vs 23)
do, and Numista publishes no Schou. Anyone re-reading that entry must not
mistake the metric agreement for evidence.

**Still open**: `task_0d84767d` (require a shared catalogue register in the
matcher). D48 removes the day-to-day blockage but not the cause —
`00318b8` measured 14116 of 134306 confident verdicts (10.5 %) resting on an
empty register intersection, and its `r1c+r2n` gate still costs 429 collateral
member-losses on `danish_realm`, so it is not shippable yet.

**Pre-existing noise to expect in absorb runs on this entity**: 27
stale-foundation purges + 27 monotonic-guard re-promotions are a backlog from
the parallel re-seed commits, NOT from your change. Control-run against HEAD's
`seed_unified` before attributing them to yourself.

## 2026-07-25 — Hede: Danish vs Norwegian series (matcher gate + «Hede Norge» label)

**Three commits: `cf86573` (matcher series gate + 7 tests),
`9890dd6` (parser cf-guard + 8 tests + cache re-parse), plus the render commit.

**The finding.** Hede numbers the Danish and Norwegian volumes as two
INDEPENDENT series (Hede 39 = 2 Dukat gold; Hede Norge 39 = 1 Speciedaler
silver). `_catalog_refs` scopes the Hede key by RULER, which both share, so
«hede/frederik iii = 39» collides by construction — 76 such pairs across the
seeds. Per-entity processing normally keeps them apart; the cross-entity pull
in `_cross_entity.yml` is the hole (it puts `dk-hede-f3h39` into the Norwegian
run). That pair was saved only by metal + nominal, not by the index.

**Measured before choosing** (sandbox outside the repo, no-op control = 0 diff):
- Adding the country to the KEY — REJECTED. 1614 of 1873 Hede records in
  `danish_norway` cite a BARE number (Bruun / KMK / Numista / IKMK publish no
  volume); 435 currently-merged pairs have the volume on one side only. Any
  rule demanding it on both detaches those from their only Hede attestation.
- VETO when both sides know their series — ADOPTED. Full merger re-run:
  9651 pairs before and after, **0 broken, 0 new**.

**Series is derived from `hede_volume`, never from the entity.** A Norwegian
coin can carry a Danish Hede number: Bruun lot 17085 prints a Christiania
2 Ducat as «Hede-39 (Denmark)», and `dk-hede-f5h36a/b/c` (Kongsberg, Danish
volume `f5h`) live in `danish_norway`. Entity-derived would mislabel both.

**Render.** Denmark's page consumes all three Danish-realm entities, so the
series meet in one catalogue column. Norwegian indices now render «Hede Norge#»
in two tiers: ATTESTED (189 tokens, `hede_volume` present) and INFERRED
(117 tokens, volume-less citation → series read off `issuing_entity`, tooltip
says so). Tooltips are i18n keys resolved in the template — `compute_location`
runs once per location for three languages.

**The inferred tier was then VERIFIED (curator asked, 2026-07-26).** Each of the
411 volume-less records was tested by looking its number up in BOTH the Danish
and the Norwegian volume of the same ruler and comparing nominal + metal + mint:

    114  Norwegian series confirmed (page match)
    122  no page data, but mint is Christiania / Kongsberg
    172  undecidable (no page data, mint not decisive)
      1  ambiguous
      0  DANISH series  ← no counter-example

A first pass WITHOUT mint reported «6 Danish», and every one dissolved: Bruun
prints them under a NORWAY header with a bare «Hede-35 / 56 / 8 / 60» (its
convention: silence = series matches the lot country), the Norwegian pages for
those numbers are absent from the harvest entirely, and the Danish «match» was
a nominal+metal coincidence with a different mint (c5h8 = 2 Dukat Kopenhagen vs
Bruun-10498 = 2 Ducat Christiania). Do not re-chase those six. Note also that
`startswith('dk-hede-nc5h8')` matches `nc5h80/81` — that false-positive cost a
detour; anchor the suffix when probing seed ids.

So the label is right wherever the data can adjudicate. The residual 172 rest on
`issuing_entity` alone — which is exactly what their tooltip says.

**This raises Finding B's priority, and the missing pages DO NOT EXIST.**
Verified twice over, so don't re-harvest hoping for more: of the Norwegian
numbers listed in an overview but absent from our cache, **0 of 53 are linked**
in the overview markup (all plain text), and a live sample returns 404
(`nf3h1`, `nf3h5`, `nc5h3`, `nc5h8`, `nc4h6`, `nf4h12`) against 200 for the
controls `nc5h6` / `nf3h30`. Split: `nf3h` 27, `nc5h` 19, `nc4h` 4, `nf4h` 2,
`nf6h` 1.

The overview ROW is their only carrier — and it is complete: nominal, material,
year and mint are populated on all 53 (notes on 44). Minus three `Afslag` /
`guldafslag` rows excluded per §9 item 3 (`nf3h1`, `nc5h9`, `nc5h22`), that is
**50 coins reachable no other way**. Guards the ingest still needs: the §9.3
exclusion above, and never materialising a «Som N…» note as a value (19 rows
carry one).

**Adjacent-session audit** (asked for explicitly). `b8aab75`'s Norwegian-infix
fix is sound and needs no revert; its tests still pass. Two follow-ups:
- FIXED here: the refs regex harvested cf-class cross-references onto the
  citing page («samme stempler som Hede 104», «Bagsiden minder om Danmark Hede
  82»). 9 pages lose a foreign number; seeds were already immune (the builder
  picks the page-canonical number), so this is defence in depth.
- DIAGNOSED, not fixed — STALE SEED ORPHANS, not a live parser defect. (An
  earlier reading in this file claimed `unknown_324` was unique data needing
  relabelling. That was WRONG — it was inferred from the overview row without
  checking whether the correctly-labelled entry already existed. It does.)

  The current parser is CLEAN: `scripts/cache/hede/nf3h2.json` has
  `specs.by_hede = {2, 3}` and `nf5h3.json` has `{3A, 3B}` — `b8aab75` already
  fixed this, and the pages label every block explicitly in print. A
  FROM-SCRATCH seed build produces **zero** `unknown_` ids and yields
  `dk-hede-nf3h3`, `dk-hede-nf5h3a/3b` properly.

  The seed entries survive only because the curation-preserving merge never
  DELETES an entry the parser stopped producing. They duplicate the correct
  ones field-for-field:
  * `nf3hunknown_324` ≡ `nf3h3` (2 Dukat, gold, 6.981 g, 0.979)
  * `nf5hunknown_387` ≡ `nf5h3b` (2 Skilling, billon, 1.151 g, 0.250)

  **A full orphan audit (live seed ids minus from-scratch ids) found exactly
  three, all `fuss: seed_unsorted`, none curated, so deleting loses nothing:**
  1. `dk-hede-nf3hunknown_324` — already merged into `unified-dk-hede-nf3h3`,
     so it only pollutes the rendered index: «Hede Norge# 3, unknown_324».
  2. `dk-hede-nf5hunknown_387` — did NOT merge; it stands as its own unified
     AND final entry, i.e. a **duplicate coin row** on the rendered page.
  3. `dk-hede-c8h11a` (royal_holstein) — superseded by the `c8h11aa`/`c8h11ab`
     split; merged into `unified-dk-hede-c8h11a` alongside its own children.

  Remedy: drop the three seed entries, re-run merger + absorb. Awaiting curator
  go-ahead (it removes a rendered row). The general lesson is worth keeping:
  **a parser fix leaves orphan seed entries behind**, so the live-vs-scratch id
  diff is worth running after any parser change.
- FIXED here (`a8f5a2a`): the 5 `royal_holstein` `mint_verified` false→true
  flips were NOT an unregenerated change — they were a live bug. The
  sources-imply-mint rule is written TWICE in `v2_seed_writer.py` (in-memory
  write path + on-disk normalisation pass) and `d934e4e` added the list-form
  exclusion to the first copy only. So `mint: [Altona, Kopenhagen]` entries got
  auto-promoted to verified on any regen — value unchanged, only the CLAIM
  (§4), and the regen was non-idempotent, meaning any unrelated builder run
  silently restated five curator flags. Post-fix a full Hede regen is
  byte-identical across all three entity files.

## 2026-07-22 — §DB first recovery pass: KMK web-rådata catalogue harvest (dukat group)

**The web page is server-rendered — bare `curl` works** (earlier
«JS-SPA, needs Apify» assumption was wrong). Catalogue sits in
`<div id="description">` on `samlinger.natmus.dk/KMM/object/<id>`, e.g.
`to mark  |  Bech nr. 876; B 783.a; Sch 3a`.

**Shipped**: `scripts/fetch_kmk_web.py` — Phase-1 fetch
(→ `scripts/cache/kmk/web/<id>.html`, skip-if-cached, polite) + shared
`extract_description()` parser. First reusable step of the §DB migration.

**First recovery pass (68 dukat-group KMK coins)**: 25 gained a catalogue
index, 43 are genuinely nominal-only stubs (web has no catalogue either).
Mapping applied: `Sch N`→`schou`; `Bech#`/`B#`/`LEB#`/`Schubart#`/`Auk.Kat.#`
→ `others[]` verbatim (NOT mapped to named fields — still need a source check
per §0). Written into BOTH kmk seed AND finals (union, ruamel_seed round-trip,
pure +104-line catalog-only diff, no churn). Web pages committed to the
submodule as provenance (`7c649b3`).

**§DB step 2 shipped same day (commits `5fee913` + `0c80d46`)**: the object
page embeds the FULL rådata JSON (`beskrivelser`/`maalinger`/`haendelser`/
`materialer`) — `fetch_kmk_web.parse_raadata()` extracts it, and
`build_kmk_seed.py --raadata` natively fills ES gaps (weight ← maalinger,
year ← haendelser, mint ← lokalitet «Nation - City», catalogue ← beskrivelser
UNIONed with typeNumber). Full re-seed + merger + absorb applied for 5
entities. Side-effects verified clean: (a) 15 coins RELOCATED by the mint
registry (13 × Wolfenbüttel-1627 → braunschweig, Reinfeld → sonderburg,
86269 → danish_norway) — moves, not losses; (b) −14/+2 §9a thinning
rep-swaps, no unique catalogue ref lost (galster 36/42 buckets checked);
(c) sovereign_fod curation intact. **The 3 relocated Wolfenbüttel gold
dukats (unified-kmk-290901 [+47350], 290902, 290909) sit in braunschweig
classification_decisions `pending:` awaiting curator review** (no
bulk_promote there — correct no-promotion-without-curator discipline).
NOTE: they left the Denmark gold-triage table scope (danish entities only).

**§DB Phase 1+2 COMPLETE (2026-07-22 session 2, commits `d3bc950` `6eeaf28`
`e157d43`)**: bulk-fetched rådata JSON sidecars for ALL 13,991 seed objects
(variant «б», 0 errors, 56 MB submodule) + full-corpus re-seed `--raadata` +
merger + absorb for all 11 kmk entities. Gains: seed catalog +386/+234-upgraded
(incl. `klassifikationer` Typenummer → canonical hede/galster/schou — a
bonus discovery), mint +329, year +49, weight +44; finals +214 with catalogue.
Guard-surfaced fixes en route: kmk-160386 (raadata «H. 16B») accreted into the
existing f7h16 cross-entity group; unified-dk-bruun-8034 metal billon→copper
(Bruun «red copper surfaces» + KMM `kobber` — old billon was a wrong verified
inference); 3 stale 2026-06-08 no_merges guards removed (Wolfenbüttel
relocation encodes the split structurally). **Still open in §DB**: only scope
re-discovery (enumerate KMM ids beyond the 43k cache via the SPA search
backend; small marginal gain — deprioritised).
**User question pending**: what are `B` / `Bech` / `LEB` catalogues?
(identify → promote `others[]` labels to schema fields). Also minor: stale
sovereign assignments in danish_realm classification_decisions reference old
merge-head ids (426815/137087/426842/137089 → now unified-dk-hede-c4h20/c4h22)
— harmless («unmatched: 4» in absorb), could be cleaned to old-head-free form.

**43 nominal-only stubs** (no catalogue on web, most no year/weight) remain in
the dukat group's `seed_unsorted`: the `kmk-783xx`/`kmk-277197..200`/etc.
cluster. Those that ALSO lack a year are exclusion (undocumented_stub)
candidates — a separate curator call, not done in this pass.

## 2026-07-14 — galster Gej fix · Norway harvest-gap audit · rhinsk phase renumber · c3h14 Goldgulden split · c3g131 schou 1-7 · c3h14 nominal → Goldgulden

Shipped and closed (details in the commit bodies and `docs/SOURCES.md §13.11`):
absorb year-hold fix on the pure-absorbed fast path (`e5d18a2`), galster re-flow
(`9a9b8c6`), `generated_at` churn fix (`80b671d`) + serialization fixed point
(`b46deed`), Christian III Goldgulden split into two coins (`82e2d5e`, `990f750`),
c3g131 Schou 1-7 (`ee7d177`), galster canonical-index-paren parser fix (`d3cb920`
`8d77786`, 34 pages recovered, 0 regressions), «Gej» guard (`ffa32bf`),
rhinsk_gylden_fod phases renumbered I/II/III (`4afaafd`).

**Still open:**
- **Galster multi-variant Schou UNION** (f1g66 / f1g73 / f1g63) — Schou split
  across per-variant parens; the parser keeps only the summary / first paren, never
  the union. See `docs/SOURCES.md §13.11`.
- Per-source SEED builders (`v2_seed_writer`, `build_ucoin_seed`, …) still stamp a
  UTC timestamp on every re-seed — a smaller churn source, left untouched.
- **🔵 Norway Numista pre-1513 harvest gap.** Every Numista Norway harvest used the
  1514 floor: 105 NIDs `oos_excluded` in NO p2, all uncached, listing page 1 never
  audited for Norway. Denmark got a `p0_pre_lovkompleks` bucket (20 NIDs, closed);
  Norway none. N#444264 (Hans Bergen Goldgulden) was added post-snapshot, so the
  body still grows. **Offered, awaiting curator go-ahead:** a
  `norway/p0_pre_lovkompleks` bucket — listing page 1 (public page, no API budget)
  + the 1481-1513 subset of the 105.

## 2026-07-13 — gold seed_unsorted triage (Portugaløser + tarif-Daler)

**Task shape.** Working through the ~212 gold `fuss: seed_unsorted` coins
(danish_realm / danish_norway / royal_holstein, metal != silver), group by group,
classifying / merging / excluding each. Curator-driven, case-by-case.

**⚠ Scratchpad loss.** The session working file
`…/scratchpad/seed_unsorted_gold.md` (the 212-coin list with per-coin resolution
map) was cleaned mid-session — scratchpad is session-scoped, do NOT rely on it.
Regenerate if continuing: filter seed_unified for `fuss == seed_unsorted` +
`metal != silver` across the three danish entities, group by nominal family.
Resolved work is safely in git; open items are captured below.

**Group progress (11 groups):**
- ✅ `1_rosenobel` (2/2 excluded) · `2_nobel` (2/2 merged) · `3_portugaloser`
  (19/22 done, 3 deferred) · `5_gold_daler_tarif` (5/5: 4 merged + 1 excluded) ·
  `0_offstrike_EXCLUDE` (8 excluded — 5 gold + 3 copper/tin/unspec off-strikes)
- ⬜ PENDING: `4_kurantdukat` (22) · `6_guldkrone` (7)
  · `7_goldgulden_gylden` (12) · `8_dukat` (73) · `9_dor_pistolen` (11) ·
  `Z_other_review` (51)

**OPEN items awaiting the curator (all need a verdict — do NOT auto-resolve):**
- **`kmk-136897`** (3_portugaloser Case 5) — KMM «½ portugaløser» but own tag
  «Sch 2» + 1593. Analysis: it's ¼ **Hede 7B** (Schou 2 + 1593 = ¼; ½ would be
  Schou 1). Merge target if confirmed → `dk-bruun-4601`. **BLOCKED**: source
  images down on samlinger.natmus.dk; leave in seed until they return + curator
  eyeballs ½ (17.5 g) vs ¼ (8.7 g).
- **`kmk-122106`** (3_portugaloser Case 6) — KMM «portugaløser» but own tag
  «H 49»; Hede 49 (c4h) = **Speciedaler 1603** (danskmoent c4h49). Suspected KMM
  label error → it's the Speciedaler. Merge target if confirmed →
  `unified-dk-hede-c4h49`. **BLOCKED**: images down; leave in seed.
- **`kmk-298423`** (3_portugaloser Case 8) — undocumented «4 Portugaløser» Johan
  Adolf (Gottorp), unique nominal, no wt/image/mint/catalogue. Either an
  exceptional specimen or a KMM error. Leave in seed; revisit with more data.

**Mechanics used (reusable for the remaining groups).** Same-entity §9a specimen
merges via `merge_decisions/<entity>.yml`; cross-entity relocations (Haderslev =
royal Schleswig → `royal_holstein`, renders both pages) via
`_cross_entity.yml`; off-strikes via `exclusions/<entity>.yml`; classifications
via `classification_decisions/<entity>.yml`. Flow = merger `--apply` (no
`--entity` when cross-entity active) → absorb affected entities → revert the
date-only seed_unified noise (`git diff --numstat | awk '$1==2&&$2==2' | xargs
git checkout --`) → `audit_lost_citations` → commit by pathspec. The §9.4
graph-gate warns «no shared base» on catalogue-divergence + Schou-range +
physical-uniqueness cases (all false alarms) — document the override in the
merge reason.

## 2026-07-09 (later) — Phase-filter fix SHIPPED + reign-span model + coin cleanup

**Phase-filter fix (Part A deferred #1) — DONE, but NOT via the
`_DERIVE_PHASE_FROM_YEAR` generalisation the Part A note guessed.** Final curator
model: **(Change 1)** NO year-filter of coin membership — deleted build.py #6
«year-range sanity» drop + the schema.py chronology validator; a coin lives in its
STORED phase regardless of year. **(Change 2)** `_expand_outer_phase_span` (build.py)
shifts only the TWO OUTER anchors of a fuss (earliest phase year_from/from_label,
latest phase year_to/to_label) outward to cover coins; interior boundaries untouched;
labels auto-generated from coin years. Three guards: `year_verified:false` excluded ·
1914 hard cap (`_MISSION_YEAR_MAX`) · dated-anchor pin (a from/to_label already naming
an explicit year — «30. Mai 1566» — is never overwritten). Self-surfacing: every shift
LOGS its driver coin (⇄ lines). The 4 Haderslev now render on SH.

**Reign-span model — NEW field `Coin.year_is_reign_span`.** A year that IS a ruler's
reign window (placeholder, exact mint year unknown, «1588-1648» Chr.IV) is DISTINCT
from an imprecise estimate («1496-1497»). BOTH are `year_verified:false` (both show
«(?)», both excluded from expansion); the new flag distinguishes them in DATA only (no
render/expansion change). Set by the absorb reign-span override (`_enrich_final_entry`)
when resolved year_ranges == the ruler's reign (`lib.ruler_reigns`) — 159 coins across
danish_realm/royal_holstein/danish_norway/gottorp_duchy. **LIMITATION:**
`normalise_ruler_name` returns None for all NON-Danish rulers, so German dukes/counts
(Ernst III von Gottorp etc.) never get the auto reign-flag — not yet addressed.

**Coin cleanup (drivers the mechanism surfaced):** `f3h91` die-error 1633 (a
NumisMaster-documented «error date for 1653») dropped via _curation_holds; `bruun-14906`
over-merge split (Ernst III Sterbetaler Weinm-153 vs Biblischer Taler Weinm-152, zero
shared index → no_merges); `kmk-158132` over-merge split (4 outliers off the Hede-144
/1629 core via no_merges) + **foundation-reset** (renamed the curated final's id onto
the core `unified-dk-hede-c4h144a` so the 1643 Schou-58 specimen promotes as its own
seed_unsorted final; the foundation-reset trap — a curated final's stored composed_of
re-grabs a split member on the next absorb).

**Whack-a-mole CONVERGED — remaining drivers are legitimate, not errors.** The mechanism
now surfaces `km-44-fr-iii-1655 → 1616` on SH 9_25 — but that is **Frederik III von
GOTTORP** (Duke, reigned 1616-1659; NOT the Danish king), and NumisMaster MC_167284
attests a real 1616 KM-44 «Reuterpfennig». So the 1616 shift is LEGITIMATE, no fix. Twice
this session I mis-read «Frederik III» as the Danish king (§0b) — on this project a bare
«Frederik III» / «Ernst III» is often a Holstein duke/count, NOT the Danish king. OPEN
nuance (not blocking): is a 1616 Gottorp Scheidemünze correctly in 9¼-Thaler-Fuß (label
1622)? — a classification question.

**Change 3 (timeline) — DONE.** The timeline mint-event auto-sync (`📐` log,
`timeline.derive_mint_overrides`) coin-expanded the mint stripe from ALL coins,
ignoring year_verified — so it showed 9_25 mint from 1588 (a reign-span Chr.IV
Skilling) while the phase header, correctly, starts 1622. Added the SAME year_verified
guard Change 2 uses (skip `year_verified: false`); the 1914 cap was already there. The
timeline mint stripe now matches the phase outer-span (9_25 1588→1622, 9_thaler
1559→1566, reichsdukatenfuss[holstein] →1591 Haderslev, 11_333 1700→1725).

**Coin-cleanup tail (all drivers the mechanism surfaced) — FULLY CONVERGED.** The last
SH 9¼-Thaler drivers: km-44 (Gottorp reign-window 1616 → reign-flag), 96114 (stale
source-less 1618 → 1622), bruun-14906/N#278300 (2nd over-merge — Sterbetaler vs
portrait Thaler — split), 120994 (NumisMaster «ND(1618-22)» parser bug → range-start
read as a mint year; corrected to 1622 per Numista N#151529). Only remaining SH shift
= reichsdukatenfuss→1591 (Haderslev, curator-confirmed OK).

**Systemic FOLLOW-UPS (recorded, not done):**
1. **NumisMaster «ND(YYYY-YY)» parser — CODE FIXED, re-flow DEFERRED.** The parser bug
   (reads the range START as a mint year: «ND(1618-22)» → 1618, because the structured
   Date field collapses it AND parse_year_range drops the 2-digit end) is FIXED:
   `parse_numismaster.extract_nd_range()` reads the ND(…) marker + `_complete_abbrev_year()`
   completes the end (raising on a century-boundary rather than guessing), seed builder
   sets `year_verified: false` for `undated` coins. 13 unit tests
   (`tests/test_numismaster_nd_range.py`). Cache re-parsed → 45 ND records fixed
   (submodule commit `8f9b0adaf`; 23 with corrected years incl. MC_101370's 14-year error).
   **NOT re-flowed into seeds/finals** — the numismaster seeds are stale (2026-06-16), so
   a re-seed bundles the 45-coin fix with ~3 weeks of builder drift (scope_note, nominal,
   catalog). (The main-vs-pre1541 two-builder overlap that made this worse was RESOLVED
   2026-07-10 — the pre1541 builder is retired; only one numismaster builder writes
   royal_holstein now.) A surgical ruamel patch reformats the whole file (serialization ≠
   v2_seed_writer). NEXT: a COORDINATED numismaster re-seed (review the full drift +
   reconcile the two builders) materialises the fix into seeds/finals. The one ND coin that
   drove a fuss span (120994) is already fixed by hand.
2. `normalise_ruler_name` returns None for all NON-Danish rulers → German dukes/counts
   never get the auto reign-flag (km-44 marked by hand + kept via _FOUNDATION_IMMUTABLE_FIELDS).
3. N#278300 (Ernst III portrait Thaler) promoted to seed_unsorted after the split — needs
   classification.

## 2026-07-09 — Part A (Bruun mint meta-priority) COMPLETE + crown-map from registry + 2 deferred design decisions

**Bruun mint meta-priority (Part A) — SHIPPED end-to-end.** Parser now extracts
the mint from the cataloguer's meta-line («… Næstved Mint. …») over the
whole-body MINT_RE search (which grabbed unrelated prose mints). Recovered **203
in-scope mints** (mint=None → correct); dual-mint capture («Altona /
Poppenbüttel», «Malmö or Copenhagen») + `/`-split in `classify_mint_to_entity`.
Registry +5 mints (steinbeck→gottorp, jever→oldenburg, reinfeld→sonderburg,
osnabrueck→osnabrueck, aalborg→danish_realm) + gimsøy alias. Full re-flow
(re-parse → re-seed → merge → absorb): **16 mint-driven re-homings** (14
royal_holstein + 2 bremen_verden) + 1 rescue (Karl XI 1686 Stade Taler). 0
duplicate finals, audit_lost_citations 0.

**Crown-map now sourced from the registry** (`mint_registry._CROWN_OWNED` →
`CROWN_MINT_REALM`/`HOLSTEIN_CROWN_MINTS`, build.py imports them). Added the 6
missing royal-Holstein crown mints (Haderslev/Flensburg/Rendsburg/Rethwisch/
Husum/Poppenbüttel) so danish_realm crown coins there widen onto the SH page.
Fixed the wrong Rethwisch registry comment (Plön until 1761, Copenhagen branch
1769-70, NOT «royal Holstein after 1640»).

**Re-homing PRINCIPLE established: auto-re-home only UNCURATED (seed_unsorted)
lots.** Re-homing a coin already curated in another entity strands its curated
final (absorb keeps it + emits a fresh uncurated one → duplicate + lost
citation). `build_bruun_denmark_seed._ENTITY_PIN` pins the 9 curated Bruun coins
that would have wrongly re-homed (Haderslev Portugaløser 4595/4597/4598/4601;
Rethwisch Speciedaler 7748/7749/7753/7754/10781) back to danish_realm; their
mint still surfaces them on SH via the crown-map render-widening.

**TWO DEFERRED design decisions (both awaiting curator):**
1. **Phase-filter «coins define phase years» — ✅ DONE (see 2026-07-09 (later) entry above; the final model differs from this note's guess).** Curator ruling
   2026-07-09: coins define phase year-boundaries; only the page research-window
   (consumes_window) + location status-changes clip — NOT the phase windows.
   Current `_assemble_v2_location` phase pre-filter DROPS 128 in-scope coins whose
   year falls outside a phase window (condition #6 `year_first outside phase`;
   the 9006 «phase not defined» drops are legit seed_unsorted). Fix = generalise
   `_DERIVE_PHASE_FROM_YEAR` (currently 18_5_thaler only) to all fusses +
   clamp-to-nearest (expand, don't drop). 4 open sub-decisions (in chat
   2026-07-09): clamp-to-nearest confirm · phase DISPLAY-range expand? ·
   status-change exception marker (flag vs consumes-window) · rollout scope.
   This is what still blocks the Haderslev 1591-93 coins from SH (their
   reichsdukatenfuss is phase-blocked by SH Phase-I=1600).
2. **Strict mint→entity for the 9 pinned coins?** They're pinned to danish_realm
   respecting existing curation; to instead honour strict mint→entity, migrate
   each coin's fuss/phase to the mint entity via a classification_decision and
   drop it from `_ENTITY_PIN`.

## 2026-06-29 (night) — two skills + gottorp over-merge fixed + audit-expansion fix

> **TWO project skills created (first `.claude/skills/`; `.gitignore` un-ignores it).**
> They are the executable form of the merge/audit procedures — USE THEM going forward:
> - **`v2-merge-coins`** (`b95cd4d`, corrected `1de7a4c`) — merge/split coins safely.
>   `merge_helper.py {resolve,graph,audit,scan}`. Two guards: §9.4 over-merge gate
>   (`graph` → «NO shared base index → STOP») + seed-id resolution (`resolve`). Both
>   would have prevented this session's two errors. Executable PB-1.
> - **`v2-audit`** (`1de7a4c`) — read-only pipeline health review; orchestrates
>   member-resolution + over-merge `scan` + audit_v2 + lost-citation + audit_health.
> - CLAUDE.md «## Skills» section + pre-commit description updated (this docs commit).
>
> **gottorp John-Adolphus Thaler over-merge — MY error, caught by user, fixed (`03acfd5`).**
> I force-merged 5 seeds into one (`85ac423`) on the «KM 33 + KM 35 one coin» premise;
> the user spotted it was really THREE coins (KM 35/Lange 271/Dav 3690 · KM 33/Dav 3688 ·
> KM 41/Lange 274b/Dav 3692 — separated by Krause AND Davenport). Reverted: `no_merge
> [99444, kmk-348805]`; coin 1 = `km-35-ja-1611` (9_thaler/I, foundation reset to
> coin-1-only — it had been poisoned to km=[35,33] and was re-grabbing coin 2);
> coin 2 + coin 3 land in pending (no regression — were pending pre-merge too). **Lesson
> (now the skill's reason-for-being): an auto/force merge on ruler+nominal+year with NO
> shared catalogue index is the recurring trap.** coin 3 (`kmk-348805`+`99448` = KM41 ≡
> Lange 274b, curator «хай буде 3») is now RECORDED as an explicit force-`merges`
> (`ef2fc0e`); `merge_helper.py scan` skips any entry fully covered by a force-merge
> group, so a curator-vetted no-shared-base identity no longer re-flags (gottorp 4→3).
>
> **The «5 remaining orphans» were a FALSE POSITIVE — averted re-pointing them (`1de7a4c`,
> `22d7ffc`).** My orphan audit checked exact `member in seed_ids`, so it flagged bare
> Hede codes (`dk-hede-c4h112`×4, `dk-hede-f5h12`). But the MERGER deliberately expands
> them (`_expand_member`: dk-hede-c4h112 → c4h112a/c4h112b, grouped so no_merge never
> blocks the within-coin pair). Re-pointing them to a flat sub-variant list would have
> BROKEN c4h112a-c4h112b. Fix: validate_decisions `--check-members`, merge_helper `audit`,
> and audit_v2 I6 now all mirror `_expand_member_against`. **NEVER re-point a bare Hede code.**
>
> **Orphan backlog: 7 → 0 for merge-decisions.** `km-305-2-fr-iii-1669` + `km-596-fr-v-1763`
> (folded V1 final-ids whose Bruun seeds were already members — verified data preserved in
> f3h121a/f5h38a) DROPPED (`f8272ce`, no-op: merger was already skipping them). The other 5
> were the false positive (now resolve). Pre-commit member-resolution guard PROMOTED to
> HARD BLOCK (`22d7ffc`).
>
> **audit_v2 I6: 10 → 0.** Fixed false positives (bare-Hede merge members + km-645 which
> resolves via FINAL-id, now accepted — `22d7ffc`), then HEALED the 2 genuine stale
> classification refs (`80818c3`, NO re-absorb — they resolve on the file edit alone, the
> coins already carry the correct classification, so a re-absorb would only add drift risk):
> - `km-635-1-chr-vii-1778` (royal_holstein) — RE-POINTED coin_id → `unified-dk-hede-c7h28`
>   (the real coin, already 11_333/I/scheide as a foundation; no-op assignment made
>   functional); the 3 sibling «see km-635» reason refs updated to «see unified-dk-hede-c7h28».
> - `unified-dk-bruun-7893` (danish_realm) — DROPPED (coin cross-entity-moved to
>   royal_holstein c7h25 = km-645, already kurant 11_333/I).
> **audit_v2 I4: 51 → 5 (two schema fixes).** (1) `55a04a3` — the 43 naked KMM museum
> specimens (seed_unsorted, no year, no KM) no longer fail: `year_label` / `year_first`
> optional for `fuss == seed_unsorted` (new `_check_year_required` keeps them mandatory for
> every classified/rendered coin). (2) `f720155` — the 3 cross-volume dict-form `km` coins
> (`c5h125a` / `f3h153a` / `km-696-1`) now validate: `catalog.km` dict value is
> `str | list[str]` (was `str`), modelling `{sh:['108','110'], dk:['77','77.1']}`. Both with
> regression tests. The **5 remaining (3 distinct) are SEPARATE pre-existing issues**: 2
> out-of-scope metal-enum values (`unified-dk-numista-422716` / `-342834`) + 1 `phase.str`
> (`galster c3g-131`). audit_v2 --quick (pre-commit) skips I4 regardless.
>
> **Earlier this session (pre-night):**
> - «oldest gold coin of Scandinavia» claim DROPPED for the Hans Rhinsk Gylden (`579aff6`)
>   — Numista N#426966 (Erik of Pomerania gold, ~1396-1439) predates it; Hede didn't know.
> - rhinsk_gylden_fod `pdate_label` collapsed to «~1497 → 1632 · 135 Jahre» (`21dcaa7`).
> - **Full V2 re-flow catch-up (`1132f83`)** — `7680446` (Aagaard) had scrubbed 3 Danish
>   finals via a targeted pass, NOT a full re-absorb, leaving them stale; a merger+absorber
>   re-run synced danish_realm/royal_holstein/_unclassified/gottorp final (0 citation loss,
>   audit_v2 unchanged). **Lesson: a targeted final scrub leaves final stale vs seed_unified —
>   re-absorb after.**
>
> **STILL DEFERRED (older):** f7h7 (Prøvemønt tangle), c9h18 ~29 KMM museum rows.

## 2026-06-28 — B1 over-union cleanup (group D / Pattern B), 8 of 8 COMPLETE

> **Context.** The over-union (Pattern B / group D) audit found 25 danskmoent-page
> collision groups where distinct coins carry each other's Hede sub-letters in
> `catalog.hede`. Sub-categories: B1 distinct-KM (8), B4 same-KM/diff-Sieg (9),
> B2 specimen-fold (4), B3 cross-entity (3), B5 (1). Working through B1 (8) one by
> one on user verdict. Pattern: most are NOT merges — they're genuinely distinct
> types whose catalog.hede over-unioned; a few ARE one Hede type Krause split by KM.
>
> **DONE (committed):**
> - **c4h105** (`dce7296`) — Hede 105 = one «2 Krone» Chr IV; merged KM 60 (105A mit
>   Stern) + KM 61 (105B ohne Stern) into one entity, KM [60,61].
> - **c4h92** (`7a7534a`) — TWO types, not over-union: Hede 92/KM 33 (portrait, Sieg
>   72) vs Hede 77/KM 12 (oval shield, Sieg 71). dk-tid-163044 (KM 12a) was wrongly
>   Hede 92A → re-identified as Hede **77C**, re-homed. merge [dk-bruun-4705,
>   dk-hede-c4h92b, dk-hede-c4h92a] + 5 no_merges (Hede-92A out of KM-12). NB the
>   KM-12 coin now belongs to the **c4h77/Hede-77 family** — a SEPARATE deferred
>   cleanup (Numista 55303 = KM 12/Hede 77,77A 1602-1604 + floating natmus 77A/B/C).
> - **c5h67** (`5dfee7e`) — Hede 67 «1 Krone» Chr V, KM 330(67A)+370(67B) → one row.
> - **c5h31** (`5dfee7e`) — Hede 31 «1 Dukat» Chr V, KM 412+415.1+415.3 → one row.
>
> **Also DONE (committed):**
> - **c5h125** (`7f0bb41`) — «4 Marck Danske» Chr V Glückstadt, six clusters all Hede
>   125 → one entity. Dual-volume KM kept distinct via dict-form km_register
>   `{dk:[77,77.1,77.2,83], sh:[108,110,114]}` (KM-DK# on denmark, KM-SH# on SH; note
>   documents both). Folded km-108/110/114 finals.
>
> **DONE (committed):** c9h1 (`6058712`) — split «2 Christian d'Or» by reign: Chr VIII/KM 722/Hede c8h1 (1841-1847) vs Chr IX/KM 773/Hede c9h1 (1866-1870); ruler fixed (source error danskmoent c9h1.htm desc says Chr 8). NB Chr IX inherits phase I — review.
>
> **REMAINING B1 (2 — complex splits), user-confirmed, plans ready:**
> - **c7h13** «1 Speciedaler» Chr VII 1795-1801 (royal_holstein) — Hede 13 = KM 651 +
>   KM 654 (merge). BUT **Numista 131730 = KM 640 is a DIFFERENT coin (over-merge)**
>   inside the c7h13a cluster — split it OUT to its own row. Split-mixed-cluster shape
>   (no_merge + force-merge, c4h92 pattern).
> - **c9h1** «2 Christian d'Or» (danish_realm) — TWO coins; the Hede-1 clash is because
>   **Hede index restarts per ruler**: Hede 1 = KM 773 (Christian **IX**, 1866-1870)
>   AND Hede 1 = KM 722 (Christian **VIII**, 1841-1847). dk-tid-130240 is over-merged
>   ACROSS both reigns (KM 722 + years 1841-1847 AND 1866-1867). Split into Chr VIII/
>   KM 722 + Chr IX/KM 773 — fix indices AND years AND rulers. **Source error
>   (user-flagged, record in SOURCES §13):** danskmoent c9h1.htm link correctly says
>   Christian 9 but the description text erroneously says Christian 8 — don't let it
>   mis-set the ruler.
> - **c4h119 — DONE** (`38c0275`): split KM 66/Hede 118 (1619) vs KM 67/Hede 119
>   (1619-1623); no_merge+force split the mixed cluster, 6 year_demote stripped the
>   museum reign-span years. [orig plan:] «1 Skilling» Chr IV (danish_realm) — NOT a simple over-union: KM 66 /
>   Hede 118 (1619, oval... portrait) renders as TWO duplicate rows
>   (`unified-dk-hede-c4h118` clean + `unified-dk-hede-c4h119a` messy). Plan
>   (user-confirmed): (1) merge messy c4h119a into clean c4h118 → KM [66,66.1,66.2],
>   Hede [118A,118B], Sieg 31, Schou 142-143, year **1619** (strip the museum
>   reign-span 1588-1648 that came from 5 natmus specimens dated to the whole Chr IV
>   reign); (2) c4h119b (KM 67/Hede 119) keeps 119A-D, fix year_last 1629→**1623**
>   (1629 came from natmus kmk-344187's over-broad date); restore Hede 119A (seed
>   dk-hede-c4h119a) to c4h119b. Same split-mixed-cluster shape as c4h92 (no_merge
>   + force-merge to route the Hede-119 seeds off the KM-66 cluster). The 12 KMM
>   Hede-119 floaters in c4h119a are weightless (no measurement-data loss).
>
> **Reusable pattern for these (proven c4h59/c4h105/c4h92/c5h67/c5h31):** merge_decision
> at seed_unified (durable) → `merge_seeds_cross_source --apply --entity X` → verify
> seed_unified split → `process_entity` convergent check → dedup fold helper on finals
> + set composed_of to convergent (NO pin) → fix notes/years → validate + audit_v2
> (must stay 0) → build location → commit (hook ~3 min). For mixed-cluster splits use
> the COMPLETE block-set no_merge (block the moved seed from ALL catalog-less members
> of the wrong cluster — c4h116 lesson).

## 2026-06-26 — thin-line metal consensus + Pattern-A dedup + 2-Dukat-1747 regroup

> **Thin-line metal consensus (`f41217d` code+tests, `078f66a` 19 data flips).**
> `_collect_metal` now resolves {silver,billon}/{bronze,copper} via per-resource-
> collapsed authority-weighted vote + fineness tiebreak (Hede billon boundary ~0.30,
> NOT textbook 0.50). One-time 19-flip correction applied. Tests: `tests/
> test_thin_line_metal_consensus.py` + updated `test_metal_conflict_guard.py`.
>
> **Pattern-A duplicate final-foundation fold (`69255e4`).** New `scripts/maintenance/
> dedup_final_foundations.py` folds confirmed true-dup foundations (V1/curated entry
> + its unified twin coexisting because absorb does NO final-vs-final dedup). 4 folded
> via §9a (c4h105 km-61-1⊕hede-105a, f5h11 f5h12⊕f5h12ab, c7h13 c7h13a⊕km-651-1,
> c9h13 c9h13a⊕km-798-1) — all identical-KM confirmed. Durable: twin pinned in
> keeper.composed_of, revalidate keeps same-nominal members.
> **SURFACED then ALL RESOLVED 2026-06-26/27 — block closed** (was left mislabelled
> «not actioned»; corrected 2026-07-02 after it kept re-surfacing as a false open item):
> - **c4h115** (km-81 / bruun-5181) — ✅ folded `26d2a45` (curator «one coin»):
>   bruun-5181 → km-81 via merge_decision [dk-bruun-5181, dk-hede-c4h115a]; the divergent
>   1.462g / 0.437 NumisMaster reading kept §9a list-form + deviation note; standalone deleted.
> - **f3h62** (bruun-6403 KM-240 / f3h62ab KM-241) — ✅ §CN errata `62e800a`
>   (curator-approved km 240→241 on bruun-6403; the canonical KM-240 slip = 1 Speciedaler
>   Hede 61, a genuine separate coin still at km-240); bruun-6403 folded into f3h62ab.
> - KM-differ candidates — ✅ all closed 2026-06-27: **c4h116** `adeb443`, **c5h57**
>   `48f49ee`, **c9h16** `21fbdcd` (§CN errata), **f6h27** `1287d4c`, **c4h59** `f2a9291`.
>
> **2-Dukat Frederik V 1747 family regroup (`87ba864` data, `a0a5ea5` graph).**
> Investigated via catalog_graph.py component 10 + danskmoent/Numista. The 3 genuine
> Hede types (10/12/14) each Bruun-anchored to one KM (568.2/569/570); KM 567/568.1
> carried no Hede so the matcher scattered them. Design-match + Friedberg bridge:
> **KM 567 = Hede 10A** (bust/brystbillede), **KM 568.1 = Hede 10B** (head/hoved).
> merge_decisions force them into Hede 10 + merge f5h14↔bruun-7612 (KM570) + keep
> kmk-332101 (Schou 3) in Hede 12. Merger re-applied (seed_unified family-scoped);
> final hand-reconciled to match seed_unified (avoids the entity-wide absorb re-flow
> +18 stale-purge drift) — future absorb idempotent on the 3 entries. **Structural
> fact (worth a SOURCES.md §13 note, NOT yet added):** no single-record KM↔Hede
> cross-ref exists for Danish gold — Danish catalogues (danskmoent/Hede/Schou/Sieg)
> carry no KM, Krause/NumisMaster/Numista carry no Hede; the only bridge is Friedberg
> or design-description match. Don't waste a session hunting a direct cross-ref.

## 2026-06-24 (later) — §9a salvage + galster-key fix + full re-flow shipped

> **§9a thinning now SALVAGES dropped specimens' distinguishing data** (`c199b93`
> code+test). Before: thinning a ≥5 bucket to min/middle/max dropped every other
> specimen wholesale, losing any distinct catalogue index (the `others`
> sub-catalogue: schrötter#/olding#/dorfmann#/galster sub-variants) or fineness/
> diameter the reps lacked. Now `_salvage_unique(reps, dropped)` (`lib/seed_thin.py`)
> unions distinct catalogue indices onto reps[0] + fills fineness/diameter only when
> reps lack it; redundant weight + per-specimen sources still shed. Wired into both
> `thin_coins` + `thin_kmk_seed.thin`. 7 unit tests (`tests/test_seed_thin.py`).
>
> **galster-key fix (`66649db` code, `381f35a` seeds; kmk 13819→14003).** The salvage
> exposed a latent bug: the thinning bucket key (`_subvariant_key` in both thinners)
> OMITTED `galster` (a type-identity register, like km/hede/sieg/schou; thin_kmk_seed
> also lacked `lange`). So distinct Galster types (57 Kbh-Søsling vs 63 Malmö-Søsling
> vs 104 ChrIII-4Sk) shared one bucket → collapsed → salvage unioned their galster
> onto one rep → f1g-57 bloated to [5,57,57A,57B,63,104,567B] → 7 transitive
> over-merges. Added galster (+lange) to both keys → over-merge resolved (f1g-57 →
> [57,57A,57B]), +184 distinct Galster types recovered. Verified vs danskmoent:
> f1g57 = «Søsling 1524 København, Galster split into 57A/57B groups».
> Plus two KMM `typeNumber` data fixes in `build_kmk_seed._catalog` (curator-approved):
> galster sub-variant case-norm (57b→57B; scoped to galster — Hede/Lange/Schou case
> convention NOT uniformly uppercase) + builder-level source errata for 3 malformed
> strings (309770 «Galster 5 + B», 311330/311331 «G. 567B» → 57B; f1g5/f1g567 both
> danskmoent-404). Errata in the BUILDER not data-`_source_errata` because these thin
> into the 57B bucket and an entry-level carrier wouldn't survive the next rebuild.
>
> **TOOLING LESSON (merge carry-forward):** when a builder's catalog OUTPUT changes
> (errata/case-norm/key change), a routine `--write` (merge) deep-merges the stale
> on-disk catalog value with the fresh one → list-form bloat (e.g. galster ['5','57B']).
> For a non-curated source (KMK/IKMK) flush with `--write --no-merge` once; then
> routine `--write` is idempotent again. Verified: post-flush `--write` holds 14003,
> 0 bloat.
>
> **denmark UK preamble** (`9df01d6`): «sjælland-ський åbent Brev» (Cyrillic-suffix
> hybrid, §2 trap) → «зеландський відкритий лист» (descriptive, parallel to «норвезький
> ордонанс»). DE/EN keep the Danish proper name. Only the preamble; the 5 other UK
> occurrences already used clean «Sjælland åbent Brev».
>
> **FULL RE-FLOW DONE (`9e8b6f7`)** — merger+absorb all 22 entities, propagating the
> thinning + galster fix to `final/`. Merger 24266 seeds → 15433 unified (8763
> confident folds, 963 conflicts logged to match_uncertainty, no coin loss). Absorb
> final 15152; **522 stale non-curated `seed_unsorted` stubs dropped** (their backing
> specimens were §9a-thinned — EMPIRICALLY verified 0 curated entries in the drop set
> via `_is_vanished_stale_final`'s `not _final_is_curated` guard; curated finals that
> lost backing are RETAINED). Build clean; audit §9a = 0 remaining ≥5 buckets / 0
> same-weight dups. The big line-diff (−82k) is the thinning finally reaching final/.
>
> **Minor open (out of scope, flagged not fixed):** `unified-dk-galster-hg-238` (Hans)
> carries «Lagerqvist 9a-f» in its `catalog.galster` field — a Lagerqvist ref misfiled
> into the galster register. Not touched.
>
> **Pre-existing backlog (NOT from this session):** audit_health shows 588 prose-lint
> errors (§W cleanup) + 1 i18n error — coin-data re-flow doesn't touch prose surfaces.

## 2026-06-14 — KM render-leak fix + two pipeline fixes staged for the coordinated apply

This session, in order of the user's reports:

1. **KM str-repr corruption — FIXED + applied (commit 38f4f67).** 6 V2 final
   entries carried a `catalog.km` list whose first element was a Python
   str-repr of the real KMRef-list (`"['63', {'value':'103','register':'DK'}]"`),
   a leftover from the 2026-05-31 «44-false-positive» `str(km_list)` bug
   (the write path is long fixed; only the baked data remained). Repaired via
   `scripts/maintenance/fix_corrupted_km_repr.py` (faithful explode+dedup, no
   register re-adjudication). Trigger coin c5h121 now renders «KM-DK# 103 ‖
   KM-SH# 63». seed_unified was already clean; only final changed. Verified:
   0 leaks across schleswig_holstein + denmark, 3 langs.

2. **2 Frederik D'or Hede 1B+1C merge — DECLARED, NOT applied (commit 17b4e69).**
   User: «це одна монета». Diagnosed (empirically via `match_pair`): the
   auto-matcher's §9a `_has_type_strong_agreement` gate uses RAW catalog
   overlap, so sub-variants (Hede 1B vs 1C, KM 750.2 vs 750.3) don't overlap →
   pair drops to low_confidence → never unites. Mint was NOT the blocker
   (both carry Altona). Same cross-letter class as Ungersk Gylden 8A/8B.
   Fix = per-entity `merge_decisions/royal_holstein.yml::merges` (9 source
   seeds). Dry-run preview confirms one unified entry, no catalog conflicts.
   Takes effect on the next merger+absorb apply.

3. **Numista «Royal Danish» mint — registry fix DORMANT, NOT propagated (commit c9d9f8d).**
   «Royal Danish» = «Royal Danish Mint» (Den Kongelige Mønt) = Kopenhagen,
   verified via Numista cache (`mints[].name`, `mint_text`). The seed writer's
   « Mint»-strip reduced the API name to «Royal Danish», absent from the
   registry → surfaced as a bogus mint on 418 V2 entries (all sourced from
   numista). Fixed at the single source of truth: added «royal danish» +
   «royal danish mint» to the kopenhagen alias set in `mint_registry.py`.
   Dormant for render (build reads final mint as-is). User chose to defer
   propagation to the coordinated apply. **At apply:** the 24 numista seeds
   carrying `['Altona','Royal Danish']` become `['Altona','Kopenhagen']` →
   `classify_mint_to_entity` returns `[danish_realm, royal_holstein]` (multi)
   instead of scalar `royal_holstein`. **KEEP this — do NOT drop Copenhagen.**
   §0b CORRECTION (2026-06-15): an earlier caveat here hypothesised the
   Copenhagen was a «spurious Numista guess» to authority-drop. That was a
   hypothesis-as-conclusion and was REFUTED on verification: for 19 of the 24,
   Copenhagen is independently confirmed by Bruun and/or NumisMaster (and Hede
   for KM 631) — they split the KM sub-variants by mint (.1=Kopenhagen,
   .2=Altona, etc.). These are GENUINE multi-mint Altona+Copenhagen types, so
   the `[danish_realm, royal_holstein]` joint classification is CORRECT (they
   render natively on both pages). The other 5 (KM 600/651/767/763/958) have no
   independent corroboration but no refutation either → keep per §0b. NOTE: KM
   631 is therefore a genuine joint coin — the «single royal_holstein, denmark
   consumes it» modeling chosen on 2026-06-14 was under the wrong premise;
   joint `[danish_realm, royal_holstein]` is the accurate model (pending user
   confirmation).

**→ The «coordinated full apply» now bundles 3 things** (all gated on the
curation-loss audit, TODO #6 / parked task #4-#8): (a) Ungersk Gylden
cross-entity merge (commit 431a18b, `_cross_entity.yml`); (b) Frederik D'or
merge (17b4e69); (c) Royal Danish seed-rebuild (re-run `build_numista_seed.py`
from cache — NO live API — then merger+absorb). Sequence: curation audit →
re-run numista seed-builder → full merger `--apply` (no `--entity`, so the
cross-entity source-side excludes apply) → absorb dry-run gate → absorb
`--apply` → build `--include-v1` → verify. The merger/absorb REBUILD fresh
from members, so stale «Royal Danish» is replaced (not appended) once the
seed source is fixed — addresses the «additive-only» concern.

## Denmark gold-gylden Rhinsk/Ungersk reclassification — SHIPPED 2026-06-12

Discriminator between `rhinsk_gylden_fod` (Rhenish gylden, .75 / 18 Karat /
72 per Cölln. mark — **academic source: Wilcke 1950 w7-2 p.184 «Rinske
Gylden (18 Karat, 72 Stkr.)»**, ref `wilcke-rhinsk-gylden-1524-standard`) and
`reichsdukatenfuss` (Ungersk/Dukat, .986) is FINENESS, not weight. Numista's
generic "Goldgulden" label hides this → systematic misrouting. danskmoent/
Galster classify each coin (Galster 27 = Rhinsk; Galster 46 / c2g-89 =
Ungersk). Fixed so far:
- Frederik I 1527 (Galster 59) → rhinsk_gylden_fod (commit eefddf5).
- Hans ~1497 N#355730 (Galster 27, danskmoent hg27 «den ældste i
  Skandinavien») → rhinsk_gylden_fod; now the EARLIEST Danish Rhinsk Gylden
  (commit 682e5e5). reichsdukatenfuss de-facto anchor corrected 1481→1513
  (Christian II Ungersk Galster c2g-89, already on the fuss) — the old prose
  wrongly used the Hans Rhinsk coin as the .986 anchor.

**OPEN follow-up (flagged, not done): ~58 seed_unsorted gold gylden/dukat
coins** on danish_realm carry the same Numista-"Goldgulden" ambiguity (e.g.
f2h7e Ungersk / f2h7g Rhinsk 1584, kmk-137161/2 Ungersk 1592, kmk-575432
Frederik I 1531 Ungersk). A Rhinsk-vs-Ungersk classify sweep by
danskmoent/Galster fineness is the next batch task. Mechanism reminder: a
coin only renders on its bar if `phase` is defined for that fuss AND
year_first is within the phase year-envelope (±1) — extend the phase/bar
year_from when a coin predates it (build.py:1005-1023). Duplicates across
sources merge via `promoted_to` + `composed_of` (Pass 1 skips promoted).

## Fuss cross-reference system — SHIPPED 2026-06-11

Prose references a Müntzfuß by stable id now — `[fuss:KEY]` — not a
hand-written `<code>Name</code>` span. Post-render resolver
`scripts/lib/fuss_refs.py::process_html(html, lang, name_map)` (mirrors
`refs_pool`, called at both build.py post-render sites) substitutes the
EFFECTIVE name (per-location `fuss_periods[KEY].name` override layered
over global `fuesse[KEY].name`) and links to `#fuss-KEY` when that card
is on the page (plain `<code>` otherwise; unknown key → visible §0
placeholder). build_landing gained a `fuesse` param for the global-name
map. Migration `scripts/maintenance/migrate_fuss_xrefs.py` (idempotent)
converted 168 refs across fuesse.yml + V1/V2 location yamls. Tests
`tests/test_fuss_refs.py` 7/7. Payoff proven in render: same
`[fuss:reichsdukatenfuss]` → «Rigsdukatfod» (linked) on Denmark,
«Reichsdukatenfuß» (plain) on Hamburg. Cross-PAGE linking deferred (would
need a key→owning-location map). Full spec + as-built:
`docs/fuss_cross_refs_design.md`. **Next:** if a new fuss is referenced
in prose, just write `[fuss:newkey]` — no name, no `<code>`. Optional
follow-up noted in design doc: an `audit_prose.py` rule flagging NEW
hand-written `<code>fuss-name</code>` spans to stop the convention
eroding.

Also this session (2026-06-11), earlier commits 4a86665 / 8428c9f /
627c4a8: Nobel/Rosenobel prose polish — UK «сучасн-»→«тогочасн-» where
period-relative; rosenobel «contemporary→earlier nobel_fod» factual fix;
«Reichsdukat»→«Dukat» (Danish coin name) in the Nobelfod description.

## composed_of re-validate + full re-merge (2026-06-09) — SHIPPED

The absorb stage is additive + STICKY: once a unified entry lands in a
foundation's `composed_of`, no later run re-checked whether it still
belonged. Earlier mis-groupings (and V1-bootstrap composed_of carried
forward) persisted forever — KM 42 «8 Skilling» (`dk-tid-163034`) had
dragged in «1 Denning» (0.44 g) + «4 Skilling lybsk» (1.822 g) + two
«6 Skilling», polluting the 8-Skilling weight envelope.

**(A) `_revalidate_composed_of` — `51a609c` (absorb code + danish_realm final).**
New absorb-stage pass (default on; `--no-revalidate` to skip). Evicts a
composed_of member iff its normalised nominal GENUINELY differs from the
foundation's AND the two share NO agreeing type-level catalogue — the SAME
nominal discriminator shipped in `match_pair`, applied to existing
membership. **Uses the merge module's synonym-aware `_normalise_nominal`
(imported as `_mg_normalise_nominal`), NOT v2_seed_writer's bare one** —
else synonym pairs («1 Ducat» vs «1 Dukat») false-evict (caught in dry-run:
18→12 once the normaliser was fixed). The weight-tier disambiguator is
DELIBERATELY NOT used (same-nominal weight divergence = specimen variance,
not a different coin; verified 24/38 weight-tier drops were same-nominal).
Evicted members are surgically decontaminated off the host
(`_surgical_decontaminate`: only their EXCLUSIVE weight/source values
removed — orphan + remaining-member data preserved per §9a; twin-
independent, no clean-snapshot needed), dropped from composed_of, and
force-promoted standalone (reuses the over-merge-purge `forced_evict_promote`
path) so they re-home; the discriminator then blocks re-absorption.
danish_realm: 12 evictions / 8 hosts → 10 re-homed standalone + 2 matched
into correct existing finals; **0 coins lost**.

**(B) Nominal folds — `1d08444` (`lib/nominal_synonyms.py`).** Two residual-
edge folds for the discriminator (issuer-PREFIX «Oldenburg. Taler» was
already handled by `_strip_region_prefixes`): worth-equivalence tail strip
(`= …` → "", handles «1 Thaler = 1/14 Cölln. Mark» + the trailing weight-
standard gloss) + `_strip_mint_suffix` (drops trailing «. <Mint>[ og <Mint>]»
when the segment is mint-only — «4 Skilling Rigsmønt. København og Altona»
→ «4 skilling rigsmont»; conservative, leaves «100 Rd. Conr.» / «Cölln. Mark»).

**(C) Full re-merge + re-absorb — `2fcde35` (22 seed_unified + 5 final + 19 cd).**
Materialises the discriminator + both folds across ALL 22 entities (prior
ship covered only 4). 26651 seeds → 17337 unified (9314 merges). **Seed
conservation verified — ZERO seeds lost everywhere**; only `_unclassified`
grew (+322 newly-harvested seeds entering the merge → classification
backlog, NOT a loss). danish_norway/royal_holstein/bremen_verden finals
net −6/−1/−1 from legitimate cross-source de-dup (all underlying seeds
confirmed still reaching a final). KM 42 stays clean (idempotent).

**Deferred / open after this task:**
- **`_unclassified` +322 classification backlog** — newly-harvested seeds
  now in `seed_unified/_unclassified.yml` awaiting entity routing.
- **General re-validate re-homing across transitive over-merges** — the
  current pass evicts identity-mismatches one-level; a transitivity-aware
  variant (re-home dropped members that themselves anchor a sub-cluster)
  was scoped but deferred as regression-prone — own focused session.
- «= X» / «Rd. Conr.» nominals beyond the folds above are curator-territory
  (genuinely ambiguous worth-equivalences) — left as-is.

## Catalog-index normalization + KMM thinning (2026-06-08) — SHIPPED

Shipped (details in commit bodies): catalog-index normalization + restart-scope
registry (`17c7e91` `75734e6`), natmus erratum Hede 141→134 (`18a5fbe`), KMM
citation thinning (`7d37a92` `758cfba`), verified-mint divergence disqualifier
(`775660e` `e8f6215`), nominal discriminator (`fb7bc80` `a6e7f8b`), mixed-number
fraction fix (`6238372`), Numista re-parse, Davenport volume-fold (`bc1f9d7`),
Numista multi-KM accumulation (`29b5de2`), catalog-index range-collapse (`94d6213`),
Rhinsk Gylden metal gate (`896ffef`), weight thinning in absorb (`fb91804`, since
superseded by the 2026-09-12 layer split).

**OPEN / next (all user-directed this session — designs captured, NOT yet built):**
- 🟡 **re-validate-composed_of absorb pass (HIGHEST leverage — now doubly motivated).** The
  absorb NEVER re-validates existing composed_of members (only adds), so historical bad
  merges are STICKY — they survive every re-run + every new discriminator. This is why
  c4h55's foundation mint stayed polluted, and why KM-42 (`dk-tid-163034`, 8 Skilling
  Christian IV) STILL carries 2 wrong-type specimens despite weight-tier-1 already
  rejecting them: **KMM 137199 «Denning» 0.44 g «Sch 83»** (Russian-kopeck imitation) +
  **KMM 591520 «4 Skilling Lybsk Rytterpenning» 1.822 g «Sch 42»** — both merged via a
  bare-Schou collision with the Hede-93 Schou cross-refs. NOW the weight-thinning surfaces
  the 0.44 Denning as the displayed min, so this pass is the clean-up. The fix: an absorb
  pass that re-runs `match_pair(member, foundation)` over every existing composed_of member
  and DROPS those now `no_match`. Self-heals the whole sticky class (KM-42 anomalies via
  weight-tier-1, Wolfenbüttel residue via mint discriminator). Uses only SAFE existing
  discriminators — no synonym risk. MUST dry-run with a printed drop-list for review.
- 🟢 **Residual discriminator edge false-splits (curator-mergeable, low priority).** After
  shipping (below), ~2 edge categories still split as FALSE on danish_realm: a trailing
  «. <mint>» annotation («4 Skilling Rigsmønt. København og Altona» vs «4 Skilling Rigsmønt»)
  and «= X» equivalence nominals («12 Rigsdaler courant = 2 Rigsdaler» vs «2 Rigsdaler»). Too
  niche/risky for a broad fold; if they surface as real duplicates, merge via
  `merge_decisions/`. The forgery splits («1 Skilling samtidig forfalskning» vs «1 Skilling»)
  are arguably LEGIT (distinct items) — leave.
- 🟡 **Classify the 13 new Hesse-Kassel Numista coins** (`data/v2/classification_decisions/
  landgrafschaft_hessen_kassel.yml` pending list). They entered as `seed_unsorted` in the
  full re-parse below — assign fuss/phase (or fix matcher rules) per PB Phase-4. The 322
  new `_unclassified` Numista types are NOT rendered and need no action unless a future
  classification pass routes them.
- 🟢 **Rhinsk Gylden seed_unsorted tail (follow-up to the c3h14/c3h15 fix above).** gold
  Rhinsk Gylden `galster-hg-27` and `galster-hg-gej` sat in `seed_unsorted`
  (`f2h7g` is classified since, `rhinsk_gylden_fod` II). They belong in `rhinsk_gylden_fod` too — classify them (the metal-gate
  fix means a re-run of auto_classify won't mis-route them to silver). «1 Denning» (c4h169)
  = Russian-kopeck-imitation trade coin (1619 Glückstadt) — stays soll-less, NOT Rhinsk.
- 🟢 **Foundation-mint pollution (systemic note).** c4h55's foundation had accumulated a
  wrong mint (Wolfenbüttel) from historical bad merges; the absorb matches against the
  STORED foundation mint (re-derives only in enrich, AFTER matching), so the pollution
  survived re-runs until cleaned by hand. Other foundations may carry similar pollution —
  a «re-validate existing composed_of members against the current matcher» absorb pass
  would self-heal both this and the sticky-member problem.
- 🟢 `mb` index (24 % xEntity, 0 % xRuler) left bare — verify restart axis + scope if
  per-region.

## Soll/Δ-gap sweep (2026-06-07) — 8 coins fixed, 16 surfaced

User flagged on the rendered Denmark page: rows with weight+fineness (so a
Feingewicht is computed) but blank Soll/Δ. Root cause: the build's `_compute_coin`
needs `coin.fraction` to be a key in `fuss.fractions`; many coins had
`fraction: None` (or a fraction the fuss didn't define). **Audit any time with
`scripts/maintenance/audit_hede_seed_loss.py`-style logic OR the inline check
(weight+fineness present, fuss≠seed_unsorted, fraction not in fuss.fractions).**

**FIXED (commits b79ae73, b59267b):** Nobel 2/3 (added nobel_fod fractions «2»/«3»
= 2x/3x the per-Nobel Soll, §0 computation attribution) + 7 coins where the fuss
already defined the key, fraction just None → set deterministic Δ-verified value:
rhinsk_gylden_fod «1»; 8_daler_fod 1 Gulden «1» / 8 Skilling «1/6» (1 Daler=48 Sk);
18_5_thaler 8 Rigsbankskilling «1/12» (8/96) / 16 Rbsk «1/6» (16/96). All Δ within
tolerance.

**SURFACED — 16 coins still soll-gap, need curator decision (NOT auto-set):**
  - `reichsdukatenfuss` «4 Speciedaler» (unified-dk-numista-117501) — LIKELY
    MIS-CLASSIFIED: silver .875 4-Speciedaler (fein 100.71 ≈ 4× 9¼-Speciedaler)
    sitting under a GOLD Dukat fuss. Re-classify to 9_25_thaler «4» (or 9_thaler)?
  - `11_333_thaler` «3 Krone» (numismaster-65368) — gold .993, fein 44.97; ratio
    under this fuss unclear (possible gold-under-silver-fuss mismatch).
  - Scheidemünze / billon sub-denoms where a full-Kurant Soll would be misleading
    (the −% IS the seigniorage per §6 — curator call whether to show it):
    `8_daler_fod` 1 Hvid / 1 Penning / 2 Skilling ×5; `9_thaler` 1 Denning;
    `9_25_thaler` 3 Skilling Lybsk ×5 (Lybsk-skilling ratio needed);
    `8_daler_lybsk_fod` 2 Rhinsk Gylden.
  - Note: fraction auto-derivation (`absorb`/`lib.fraction_infer`) only runs on
    newly-absorbed entries + can't resolve sub-unit ratios (8 Rbsk→1/12) — a
    general «derive fraction over ALL final entries + sub-unit ratio table» pass
    is the proper long-term fix.

## Harvest coverage state — ucoin + Numista (2026-05-20)

> **For the next harvest session**: detailed snapshot of where every
> ucoin period and Numista bucket stands. Full per-NID gap manifests
> live in `scripts/cache/{ucoin,numista}/_BR_audit-2_2026-05-20.json`
> + `_BO6_audit_2026-05-20.json`. Don't re-enumerate — use the gap
> lists directly. Period IDs map to `?country=X&period=N` URLs on
> ucoin.net catalog. **31 local commits ready to push** at session-
> handover snapshot (`af737ee` → `dad58eb`).

### ucoin — 15 of 15 periods verified (BR audit-2 complete)

✅ **Verified clean (10 periods, exact page-by-page match):**

| Period | Era | Cached / Total |
|---|---|---:|
| DK p2940 Speciedaler 1582-1624 | Christian IV pre-Kipper | 83 / 83 |
| DK p2939 Glückstadt 1617-1773 | DK-rule Glückstadt mint | 50 / 50 |
| DK p2995 HG-Rendsburg 1716-1720 | Holstein-Gottorp under F4 | 4 / 4 |
| DK p374 Christian IX 1873-1906 | Krone-era memorials | 9 / 9 |
| DK p373 Frederik VIII 1906-1912 | Krone-era full reign | 7 / 7 |
| DK p646 Rigsdaler rigsmønt 1854-1873 | F7 → C9 | 13 / 13 |
| NO p2399 Speciedaler 1648-1699 | F3 + Christian V | 153 / 153 |
| NO p2400 Speciedaler 1699-1745 | F4 + C6 | 23 / 23 |
| NO p1041 Rigsdaler 1746-1812 | F5 → F6 | 32 / 32 |
| NO p883 Rigsbankdaler 1813-1815 | NO under DK 1813-1814 only | 2 / 2 |
| SH-cluster `?country=schleswig_holstein` | Speciesbank-era SH 1787-1839 | 15 / 15 |

🔵 **In-scope subset clear (1 period):**

| Period | In-scope cached | Out-of-scope uncached |
|---|---:|---:|
| DK p220 Christian X 1912-1947 | 7 (1912-1914 window, all major denoms) | 23 (post-1914 OOS — Margrethe II era; no fetch needed) |

⚠️ **Real gap periods (4) — 150 TIDs total**:

| Period | Era | Cached / Total | Gap | Priority |
|---|---|---:|---:|:---:|
| DK p1147 Rigsdaler 1625-1699 | C4 late + F3 + Christian V | 201 / 211 | **10** | A — near-closure |
| DK p846 Rigsdaler 1750-1812 | F5 → C7 → F6 early | 20 / 54 | **34** | B — ongoing |
| **DK p1115 Rigsdaler 1699-1749** | **F4 → Christian VI** | **0 / 59** | **59** | **C — FULL UNTOUCHED** |
| **DK p647 Rigsbankdaler 1813-1854** | **Helstaten F6 → C8** | **1 / 48** | **47** | **D — NEAR-FULL UNTOUCHED** |

**ucoin gap details**:
- p1147: 4 known on page 1 (`96989`, `96438`, `96455`, `96986` — Skilling/Hvid Scheide); 6 more need page-2-5 re-enum to identify
- p846: 34 TIDs listed in audit-2 manifest (8/24/4/2-Skilling + 1-Mark + 8-Skilling Bornholm Speciesbank + 1/6-Rigsdaler family)
- p1115: 59 TIDs listed in audit-2 manifest (Frederik IV + Christian VI Reichsdukatenfuß-era — Speciedaler + Krone + Dukat + Skilling)
- p647: 47 TIDs listed in audit-2 manifest (Frederik VI Rigsbankdaler post-1813 reform + Christian VIII 1839-1848)
- All four gap manifests in `scripts/cache/ucoin/_BR_audit-2_2026-05-20.json` under `NEW_GAPS_DISCOVERED`

### Numista — 8 of 8 buckets enumerated (BO.6 v3 complete)

✅ **Verified clean (5 buckets, 671 NIDs):**

| Bucket | In-scope / Cached | Status |
|---|---:|---|
| DK p2 (1617-1671) | 200 / 200 | ✅ CLOSED (prior BO.5) |
| DK p3 (1671-1791) | 200 / 200 | ✅ CLOSED (prior BO.5) |
| DK p4 (1791-1914) | 124 / 104 (+20 Margrethe II false-pos OOS) | ✅ effectively CLOSED |
| SH cluster (5 issuers) | 67 / 67 | ✅ CLOSED batches A+B |
| DK p1 (1513-1617) | 139 / 125 | 🔵 14 left (last leg — batch K closes it) |

⏳ **Untouched (3 buckets, 471 NIDs — all NO):**

| Bucket | Era | Gap | Pages | URL filter |
|---|---|---:|---:|---|
| NO p2 (1513-1657) | C2 Oslo → F3 early | 193 | 1 | `?e=norvege&st=1-2-3-47-154-5-54&cat=y&p=2&q=200&s=c&o=y` |
| NO p3 (1657-1697) | F3 mid → C5 Kongsberg | 200 | 1 | `&p=3` |
| NO p4 (1697-1814) | C5 late → F6 1813 | 77 | 1 | `&p=4` (78 in-scope, only N#487340 cached) |

**Numista gap details**:
- DK p1: 14 NIDs listed in `_BO6_gaps_manifest_2026-05-19.json::denmark_gaps_by_page.p1.gap` (filter to uncached — 14 of 93 original)
- NO p2-p4 in-scope NID lists in `_BO6_audit_2026-05-20.json::in_scope_buckets.norway`
- Real Phase 2 Numista gap = **14 (DK p1) + 470 (NO p2-4) = 484 NIDs**

### Headline numbers post-audit-2

| Resource | Cache total | In-scope cached | Real gap | % done |
|---|---:|---:|---:|---:|
| **ucoin** | 660 TIDs (incl. 4 batch 25 + audit verification) | 656 / 807 | **150** | **81%** |
| **Numista** | 1058 NIDs | 697 / 1181 | **484** | **59%** |

### Recommended next-session work order

0. **Numista `year_list` backfill** (HIGH — added 2026-05-22 per user N#420401 audit; **WIRED into the routine 2026-06-05**) — 122 cache entries with multi-year ranges and NO `year_list` field. Each needs a Numista-page recheck to distinguish dash-form continuous range from comma-form discrete years. Queue in `docs/handoff_numista_year_list_reharvest.yml` (sorted by year gap descending). **Why it sat at 0/122 for two weeks despite «HIGH»:** the routine batches off HARVEST_ROUTINE.md + `_harvest_handoff.json::priority_override`, NOT this handoff prose (HARVEST_ROUTINE.md §0 «this file's logic supersedes the handoff for routine batching»); priority_override was never set; and the §2.1 picker only fetches *uncached* NIDs, so a re-read of already-cached NIDs was structurally unreachable. **Fix:** added as **§2.2 Priority 0 (STANDING)** — every cron run drains 5 from the queue (re-read + §2.3-B `year_list` encoding) before any BO.7 enumeration, until empty (~24 runs). After the queue closes, re-build the affected Numista seeds + re-merge so the discrete `year_list` reaches the rendered table. Removes the §4 «source years are immutable» violation that turned N#420401's «1496, 1502» into a continuous 1496-1502 range.
1. **ucoin p1147 closure** — 10 TIDs (4 known + re-enum p2-5 for remaining 6). Closes the DK Rigsdaler 1625-1699 bucket entirely.
2. **ucoin p846 closure** — 34 TIDs of Frederik V → Christian VII Skilling/Mark Convention era. Mostly 8-Skilling + 1/6-Rigsdaler variants.
3. **Numista DK p1 closure** — 14 NIDs to close pre-1617 DK Reichsdukatenfuß gold + post-1572 First Speciedaler.
4. **ucoin p1115 OPEN** — 59 NEW TIDs (FULL bucket; Frederik IV + Christian VI Reichsdukatenfuß-era).
5. **ucoin p647 OPEN** — 47 NEW TIDs (Frederik VI Helstaten + Christian VIII 1839-1848).
6. **Numista NO p2-p4** — 470 NIDs across 3 pages (largest single remaining bucket).

### Audit cache files (canonical references)

- `scripts/cache/ucoin/_BR_audit-2_2026-05-20.json` — full per-period enumeration verification, ALL gap TID lists
- `scripts/cache/numista/_BO6_audit_2026-05-20.json` — full per-bucket enumeration with in-scope NID lists for DK p1-p4 + NO p2-p4 + SH cluster
- `scripts/cache/numista/_BO6_gaps_manifest_2026-05-19.json` — original BO.6 v2 explicit gap lists (still valid for SH-cluster + DK p1)

### Technical lessons captured this session (in SOURCES.md §13)

- §13.2 ucoin: listing-page slug-collapse trap (`?text-content-filter` solution), `\t`-separated DOM table layout, comma decimal separator, `a.href` vs `a.getAttribute('href')` Cloudflare query-string blackout, `window.<global>` doesn't survive navigation
- §13.1 Numista: per-NID DOM = HTML `<table>` rows + `<th>`/`<td>` extraction beats innerText regex; listing-page year-regex false-positives (DK p4 = 20 Margrethe II false-pos caught)
- PB-10 (PLAYBOOKS): detached-HEAD recovery + parallel-session rebase collision recovery

### Source-quirks pinpointed this session

- ucoin systematic ruler-misattribution: 4 instances flagged in `_audit_context` for seed corrections (KM-260 «Christian IV» 1665 → actually F3; KM-308 1669 «C5» → actually F3; KM-324 ND-1670 «F3» → actually C5; KM-631 1778-1785 «C9» → actually C7; KM-598 1764 «C9» → actually F5)
- DK p846 «sidecar 86» was inflated — actual listing total = 54 (SH-Holstein cross-leak in §M-era sidecar)
- DK p4 «20-NID gap» = all Margrethe II post-1972 false-positives (year-regex matched historic refs in modern descriptions) — effectively CLOSED

---

## Pending verifications awaiting user input

1. **ucoin Composition harvest** (3 productive sessions 2026-05-13;
   paused on Cloudflare). Three sessions cumulative: 121 new sidecar
   entries (98 → 219), 178 metal-field updates. Rate-limit threshold
   characterised: ~50 cumulative requests per session-cookie at any
   pacing 2.5-20 s. Session 4 attempt hit **Cloudflare bot-
   protection challenge** (HTTP 403 + «Just a moment…») which cookie-
   clear cannot bypass. Resume conditions: wait ~24h for Cloudflare
   cooldown, or pass the challenge manually via normal browser
   navigation, or switch IP. ~490 uncached ucoin URLs remain. See
   TODO §M for full details.

2. **Seed audit snapshot** (post-case-9 cleanup) — 605 total Denmark
   Hede-seed entries; 195 auto-suppressed, 9 metal-mismatch guard, 6
   weight-mismatch guard, 1 year-mismatch guard, 394 wholly uncurated.
   Of the 16 guard-survivors, 3 appear to be **false-positive weight-
   guards triggered by outlier values in curated `weight_rough_g[]`
   lists** (km-25 [.49], km-128 [8.428], hede-47 [6.93]); 1 metal-
   mismatch (c5h128 → km-79 SH) may be a billon/silver labelling drift
   that should have caught the fineness-similarity escape hatch but
   didn't. Worth a focused turn before continuing per-case dedup.
   Audit script: `scripts/oneoff/audit_seed_survivors.py` (gitignored).

2. **Case 8 retrospective rigor check** (in flight) — user pushed back
   that case 8 (Hede 59 → KM-100 / KM-135) skipped the per-case «за /
   проти» discipline. I provided all KM-100 source links; awaiting
   user's verdict on whether the «Numista 109973 Bust type I =
   Hede 59A + 59B» mapping is acceptable on year-span-match alone,
   or needs direct obverse-design verification. Same question stands
   for KM-135 (Hede 59C 1646 — no Numista entry, sourced only from
   curator's prior «KM-DK# 135» note).

   ⇒ If user accepts: continue to case 9.
   ⇒ If not: revisit case 8, possibly partial rollback + verification.

2. **«Curated (legacy scalar)» legacy cleanup verification** — just
   purged 45 placeholder entries from `fineness` lists in denmark.yml
   per the new verified-wins-over-unverified rule. Build clean, render
   correct (sample-checked hede-44). User asked for verification
   before any push. ⇒ Awaiting «OK to push» or further checks.

## Helper queries (audit reproducibility)

```bash
# Current dedup-audit candidate file (stale after auto-suppress work
# — regenerable on demand from a sweep script if needed):
#   /tmp/dup_pairs_denmark.txt
# Generated against denmark.yml + seed in a previous session;
# entirely-pending NO-KM cases extracted via the same script.

# Quick «what's the next NO-KM case» check:
python3 -c "
import yaml, re, json
from pathlib import Path
loc = yaml.safe_load(Path('data/locations/denmark.yml').read_text())
seed = yaml.safe_load(Path('data/seed/hede/denmark.yml').read_text())
seed_by_id = {c['id']: c for c in seed.get('coins', [])}
# … (see audit script in chat history)
"
```

The full enumeration script is reproduced in the chat from this
session — search for «E1 NO-KM entirely-pending cases» if context
is preserved, or regenerate by walking the `dup_pairs_denmark.txt`
buckets.

## Quirks / known traps

* **ruamel.yaml round-trip on `denmark.yml`**: re-dumping the whole
  file via `yaml.dump(doc, file)` flattens the coin list indent from
  `  - id:` to `- id:` (loses 2-space). Use line-level surgery
  (regex / sed-style) for in-place edits instead. Caught and reverted
  during the 45-entry cleanup this session.
* **`scripts/cache/numista/*.json`**: cached entries reachable via
  pypdf-style local search; live API calls subject to user's
  per-session budget (per CLAUDE.md «Numista API budget» rule,
  May 2026 quota). The «cache → check first, ask before live
  fetch» pattern is enforced.
* **Push permission is per-turn**: «push» as a verb in any earlier
  turn does NOT carry to future turns. Always wait for an explicit
  per-turn push request.
