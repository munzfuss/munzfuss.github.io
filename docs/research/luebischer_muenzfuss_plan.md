# Work plan — «lübischer Münzfuß» card with King Hans' silver (Denmark page)

> **Goal.** A finished Fuß card for the silver and billon of King Hans (1481–1513) — card,
> left block, «details» (instruments, phase description, closing), timeline bar, coin table
> with sourced notes — at the level of `nobel_fod` / `rhinsk_gylden_fod` (curator-approved
> models, 2026-10-12 / 2026-10-13), in de / en / uk / da.
>
> **Fuß dossier:** `luebischer_muenzfuss.md` (the standard, parameters, instruments, inclusion verdicts). **Evidence survey:** `hans_silver_1481_1513.md`. **This file is the working
> checklist**: tick a step in the same commit that completes it; add, split or reorder steps
> as the work shows what is needed; record every curator decision here with its date.
>
> Status: ☑ done · ◐ in progress · ☐ to do · ⏸ waiting for the curator · ✖ dropped (say why).

## 0. Curator decisions (2026-10-15)

| # | Question (dossier §8) | Decision |
|---|---|---|
| D1 | Separate Fuß? | **A — global card «lübischer Münzfuß»**, Denmark-page phases local |
| D2 | Phases | **one phase** for Hans for now; a split may emerge later |
| D3 | Other issuers in Hans' years | **include only if their territory belonged to Denmark directly or as a vassal**; issuers not dependent on Denmark do not go on the Denmark page |
| D4 | ~120 KMM specimens without Schou | **do not merge for now** |
| D5 | Counterfeits / piefort in KMM | **provisionally keep**; review each case for a final verdict |
| D6 | Mission lower bound | **yes** — Hans' silver (from 1481) enters the Danish scope |
| D7 | Name (2026-10-15, 2nd round) | munzfuss site: «Lübischer Müntzfuß» **if** that was the period German spelling; Danish page (all languages): «Lybsk Møntfod» **if** it matches Danish usage of the 15th–16th c.; otherwise the form of that time. Finding (dossier §10.3): no «-Fuß / -fod» compound is attested for the 15th–16th c. — ⏸ curator to choose |
| D8 | KMM specimens without Schou (2026-10-15) | **all go on the page** as their own rows for now; merging later |
| D9 | Sweden (2026-10-15, revised same day) | different base mark and standard → treat Swedish union coinage **separately, on another page**; own entity file; not on the Denmark page unless a per-case verdict says otherwise |
| D10 | Holstein / Duke Frederik (2026-10-15) | coins of a duke who is at the same time king of Denmark go on the page; any hierarchical tie + a common (compatible) standard → include; each case examined |
| D12 | Inclusion rule (2026-10-15) | written into SOURCES §13.16 (amendment) + CLAUDE.md §9 pointer: tie to Denmark AND compatible standard; different base mark argues against; small drift does not; every case curator-approved |
| D13 | NGC pfennige (2026-10-15) | **re-attribute**: MB#5 → Christian I. 1460–1481, MB#8 → Frederik I. 1523–1533 — done (seed errata + final) |
| D15 | Norway (2026-10-15, 3rd round) | **include from 1483**, the small differences (weight base, lighter Hvide) set aside for now; may be revisited |
| D16 | Sweden test (2026-10-15) | compatible = the local count per local mark makes the coin equal (≈) to a Danish one counted on the Cologne mark; incompatible → off the page. Applied: Ørtug of Hans and Christian I incompatible → relocated to `sweden` (dossier §10.5) |
| D17 | Hans' Holstein Blaffert (2026-10-15) | **yes**, on the page (king = duke; Lübeck–Hamburg standard) — once found in the data |
| D18 | MB#8 (2026-10-15) | **yes** — relocate `royal_holstein` → `danish_realm` |
| D14 | Name (2026-10-15) | variant **a**: «Lübischer Müntzfuß» (munzfuss), «Lybsk Møntfod» (Danish page, all languages) as scholarly names, like Nobelfod |
| D19 | Name collision with the 1726 34-Mark-Fuß (2026-10-15) | **D14 stands** — Hans' standard is «Lybsk Møntfod» (Danish page); the collision is set aside until the 1726 card (`11_333_thaler`) is reworked — both are Lübeck standards, at different times, so it may not be critical |
| D20 | Card name (2026-10-15) | **«11½-Markfod»** main name (all languages, global), **«Lybsk Møntfod»** as `historical_name`; supersedes the name strings of D14 (curator's own term, after Bobzin's «N-Mark-Fuß» measure; 11½ = Schilling 103½ / 9-lot mark) |
| D21 | Card name (2026-10-19) | **«Lybsk Møntfod»** is the only name (all languages); «11½-Markfod» dropped everywhere and no `historical_name`; supersedes D20 |
| D11 | Save Page Now | **yes** (2026-10-15) — standing for this work |

## 1. Research completion

| ✓ | Step | Output |
|---|---|---|
| ☑ | 1.1 Inventory, sources, recomputation, options | `hans_silver_1481_1513.md` (commit `1a06455`); sources cached `scripts/cache/danskmoent/hans_1481_1513/` (`a803eda37`) |
| ☑ | 1.2 Record D1–D6 in the dossier §8 | dossier |
| ☑ | 1.3a Norway: on the Danish standard from 1483 — dossier §10.4; D15 include from 1483 |
| ◐ | 1.3 **Territorial status table for D3** (facts in dossier §10.1; per-land placement still ⏸), each with a source: Denmark proper + Skåne; Gotland / Visby (Danish crown); Norway (union kingdom, håndfæstning 1483 — consumed by the page via `danish_norway`); archbishopric of Nidaros (Gaute Ivarsson, Erik Valkendorf); Sweden 1497–1501 (union kingdom — **not** dependent on Denmark → proposal: Hans' Ørtug off the page, relocate to `sweden`); Schleswig (Danish fief) vs Holstein (imperial fief) for Duke Frederik's Hohlpfennige — which duchy and mint the pieces belong to | dossier §, then ⏸ curator confirms each row |
| ☐ | 1.4 Lübeck standards from Jesse in full: Rezesse 1424 (with Denmark), 1468, 1492 (31 articles), 1501/1504/1506 — exact figures, page / passage locators; the 19,392 g question | dossier §5; `instruments/` dossiers if tier A (see 1.6) |
| ☐ | 1.5 Remaining sources: Galster 1972 *Unionstidens udmøntninger* (paper — gap or library), Märcher 2018 (paper — gap), Ernst 1940 (danskmoent `ernst/hanshvid.htm`, cached), Hauberg 1891 Gotland, Risvaag / Lohne 2010 (Nidaros mint), Wilcke 7-1 s. 32–147 read end to end for anything missed, Eriksen 1949 (`artikler/skilltal.htm`) | dossier; cache + SOURCES for each new one |
| ☐ | 1.6 Instruments: håndfæstning 1483 (register row ☑), Wendish Rezesse 1468 / 1492 / 1506, Danish-Hanseatic treaty 1424 — decide which get an `instruments/` dossier; add them to `instruments/PLAN.md` | `instruments/`, register |
| ☐ | 1.7 Score the dossier (`research-dossier`) → ≥ 8 | score block in this file |

## 2. Scope

| ✓ | Step | Output |
|---|---|---|
| ☐ | 2.1 CLAUDE.md «Mission temporal scope»: Danish lower bound for silver = 1481 (Hans), with the reason (D6) | CLAUDE.md |
| ☐ | 2.2 Check what else keys on the 1514 bound (timeline axis start, `year_from` filters, audits) | note here |

## 3. The Fuß definition — `data/shared/fuesse.yml`

| ✓ | Step | Output |
|---|---|---|
| ☑ | 3.1 (name settled: D14 + D19) Key and display string (D7 → D14: «Lübischer Müntzfuß» / «Lybsk Møntfod»; dossier §10.3). Key `luebischer_muenzfuss`. Two display strings → the name may need to differ by **site profile** (munzfuss vs danskmoent) — check whether the build supports a per-site name; if not, add it | curator picks the strings; build support |
| ☑ | 3.2 Grid: what defines the standard on the card — the Schilling 103½ to the 9-lot Cologne mark (Rezess 1468 = 1492) as `grid_stops` / `fineness_standard 0.5625`, or the Mark lübsch as unit; computed fine weights (§5 of the dossier) | fuesse.yml |
| ☑ | 3.3 `events`: `first_adoption` / `std_start` / `std_end` / `first_mint` / `last_mint` / `demonetisation` per scope (anywhere vs Denmark); the end for Denmark = håndfæstning 22 July 1513 (+ Blicher grid), marked indirect if so | fuesse.yml + schema check |
| ☑ | 3.4 `grundwerte.rows`: decree rows (Rezess 1468/1492; håndfæstning 1483; håndfæstning 1513 as the end) and the period row «Period I (1481–1513) · King Hans» with short parameters | fuesse.yml |
| ☑ | 3.5 Card text `rechnungsfraktionen` (`description_in_card: true`): founding, role (Skilling = Lübeck Schilling; Hvid as small coin «densche drelinge»; Gylden 2 → 2½ M d), cessation (1513/1514), cross-refs `[fuss:rhinsk_gylden_fod]`, `[fuss:nobel_fod]`, `[fuss:8_5_gylden_fod]` | fuesse.yml, 4 languages |
| ◐ | 3.6 `fractions` (Mark = 16 ß = 192 Pf; Hvid 4 Pf; Søsling 6 Pf; Skilling 12 Pf) | fuesse.yml |

## 4. The Denmark page — `data/v2/locations/denmark.yml`

| ✓ | Step | Output |
|---|---|---|
| ☑ | 4.1 `fuss_order` position (before `8_5_gylden_fod`) and timeline bar (year span, layers, bar_title) | denmark.yml |
| ◐ | 4.2 `fuss_periods`: `spec`, `instruments`, `pdate_label`, `closing_label`, `closing` | denmark.yml |
| ☑ | 4.3 `phases[luebischer_muenzfuss]`: one phase I (1481–1513) — title + description (Rigsrådet 1481–83 prelude, Hvid-only start (Gribshunden 1495), Skilling / Søsling later, debasement to 1512, Gylden 2 → 2½ M d, mints in Denmark, Norway, Gotland, archbishops per D3) | denmark.yml |
| ☐ | 4.4 Cross-references from neighbours: Nobelfod / Guldgyldenfod period I (silver coinage of the same king), `8_5_gylden_fod` (successor) | 4 languages |

## 5. Citations — `data/shared/refs_pool.yml` (skill `cite-source`)

| ✓ | Step | Output |
|---|---|---|
| ◐ | 5.1 One key per passage for every claim in 3.4–4.4 (Wilcke 7-1 s. 134, 139–140, 143, 144; 7-2 s. 149, 152, 155; Galster galkult; Galster 1947; Eriksson 2017 tab. 7/9/16; Gullbekk s. 3–4, 8; Holst; Jesse 1424/1492/1501/1506; Ingvardson 2022); reuse existing keys (`galster-nobel-hans-ingen-moentordning`, `wilcke-1950-haandfaestning-1513`, …) | refs_pool |
| ◐ | 5.2 Archive copies (D11 yes). Done 2026-10-15: Eriksson 2017 → `20261015100138`, hansgals → `20261015100433` (SPN); existing: Gullbekk `20251006175259`, Gribshunden `20250907030329`, galshans `20260122081043`, holst `20250916081200`, Sømod c1holst `20250808133935`. Remaining: the rest as keys are written | refs_pool |
| ☐ | 5.3 Translations after every quote in de/en/uk; da original for Danish | refs_pool + prose |

## 6. Coins

| ✓ | Step | Output |
|---|---|---|
| ☐ | 6.1 Classify the type-attributable records (Galster 29–36, 141–142, 148–162 per D3, Rigsrådet G 22, archbishops) into `luebischer_muenzfuss` / phase I, with `kind` (Skilling, Søsling: kurant? Hvid: scheide? — decide from the sources and note the reason) | `classification_decisions/{danish_realm,danish_norway}.yml` → absorb |
| ☐ | 6.2 The ~120 KMM specimens without a type key: classify them all into the card as single rows (D8); no merge (D4) | classification_decisions |
| ☐ | 6.3 Per-case review of counterfeits / piefort (D5): `kmk-278927`, `kmk-318049`, `kmk-734756`, + any found — table with source text, for the curator's verdict each | this file / dossier |
| ☐ | 6.4 Data anomalies: `kmk-643973` (Hans 1517 in KMM source), `unified-dk-bruun-3837` year range 1512–1515, Norwegian-Schou records in `danish_realm`, KMM «galster» values 3/15/23/41/57B/115 — trace (`trace_coin why`), then report | dossier §4.3 |
| ◐ | 6.5a **Sweden (D9, D16):** 8 records relocated to `sweden` (`_cross_entity.yml`), entity description rewritten. Earlier text:  proposal per case — Hans' Ørtug (Galster 230–238), Christian I and Christian II Swedish pieces out of `danish_realm` into a Swedish union entity that the Denmark page does not consume. Old text:  a union-era Swedish entity on the `danish_norway` model (proposal: «Kingdom of Sweden under the union king», Christian I 1457–64, Hans 1497–1501, Christian II 1520–23) in `issuing_entities.yml`; the existing `sweden` entity is post-1523 and `out_of_scope` and its description says union issues stay in `danish_realm` — rewrite it; add the new entity to Denmark's `consumes_entities` with a year window; relocate Hans' Ørtug (Galster 230–238) and any Christian I / II Swedish pieces — via `v2-merge-coins` RELOCATE | entities, denmark.yml, merge_decisions |
| ⏸ | 6.5b Norwegian-Schou records sitting in `danish_realm` → `danish_norway` | merge_decisions |
| ☑ | 6.5c The two NGC pfennige (D13 done; MB#8 relocated to `danish_realm`, D18) in `royal_holstein` (dossier §10.2): MB#5 → Christian I per Sømod (disputed), MB#8 → King Frederik I (Galster 79); neither is Hans-era. Curator: re-attribute ruler / years, or leave | final via curation surface |
| ☐ | 6.5d (D17 yes) Hans' own Holstein Blaffert (Oldenburg bars; Sømod D103, Jesse 299) — search our data and sources; card row only if the curator places Holstein coin of the king on the Denmark page for this period | — |
| ☐ | 6.6 Coin notes: sourced note per type row (as on the Guldgyldenfod rows) — nominal literal per §1, assay / account figures with citation, no specimen trivia | final via notes surface |

## 7. Verification and quality gates

| ✓ | Step | Output |
|---|---|---|
| ☐ | 7.1 `build.py --validate-only`; full build; `--site danskmoent`; read the rendered section in all four languages | — |
| ☐ | 7.2 `fuss-description` SCORE → ≥ 8 (target as Nobelfod / Guldgyldenfod) | score block here |
| ☐ | 7.3 `fuss-cite-audit --fuss luebischer_muenzfuss --location denmark` → no real high findings | report here |
| ☐ | 7.4 `audit_i18n.py`, `audit_prose.py`; city names by ruling power (Malmø, København, Aalborg, Visby, Bergen, Oslo, Nidaros) in the texts written | — |
| ☐ | 7.5 Timeline: the bar shows status / mint layers like the gold bars; tooltips | screenshot for the curator |

## 8. Close-out

| ✓ | Step | Output |
|---|---|---|
| ☐ | 8.1 `instruments/FUSS_REVIEW_FINDINGS.md` — entries opened / closed by this work | — |
| ☐ | 8.2 `docs/handoff.md` | — |
| ☐ | 8.3 Christian I / Christoffer / Erik of Pomerania silver under the same card (Hvid since c. 1440). Curator direction 2026-10-24: the Hvid line follows its own standard from the start of the Lübeck system in Denmark, c. 1400 (found in another session), so the Fuß is not cut at 1481; the Skilling and Søsling of 1468–1513 belong to the Lübeck 11½- and 13-mark systems and did not affect the Hvid — they are to become separate Fuß later (not in this session). Candidates: `output/lybsk_candidates.md` group C (regenerate; gitignored). | denmark.yml phases, fuesse.yml card, classification_decisions |

| ⏸ | 8.4 (curator 2026-11-24, deferred until the card's denominations section exists) One sentence there on Hvid = Witten (4 Pf) in period 0: Flensborg rows carry the German names (Witten / Dreiling / Penning — Holstein counts' coinage «efter hanseatisk Mønster», Nöbbe 1930 s. 2), the Ribe row the Danish «Hvid» (town coin of the kingdom; Galster 1, Märcher «Ribe-hvid»). Märcher 2018 s. 371 draws the same line in one sentence: «Denne produktion af hvide var nok foranlediget af Flensburgs udmøntninger af witten». Nominals stay as they are (curator agreed); no unification. Cite via `cite-source` (new key for the Märcher s. 371 passage) | fuesse.yml card (denominations), refs_pool |

## 9. Period 0 revision — the Witten start after Jensen 1973 / Galster 1972a (curator 2026-12-11)

Basis: `luebischer_muenzfuss.md` §3.13a addendum 2026-12-11. Work in the draft first
(scratchpad `make2.py` → `site-danskmoent/uk/_draft_C.html`, uk), then to the card in four languages.

Order (dependencies): 9.1 → 9.2 → 9.4 with 9.5 → 9.3 → 9.6. 9.1 sets the floor for 9.4 (no Flensborg Witten before the
Lübeck Witten) and the source window for 9.2 (≥ 1365). 9.4 and 9.5 bound each other (Ribe «inspired by the Flensborg
witten», Jensen p. 170, Märcher s. 371; both set the period-0 header and section spans). 9.3 needs 9.4: what the
1359/1360 Flensborg pennies were, and whether 1360 still falls inside period 0. The «1340–1364 · Witten» row label
is settled in 9.4.

| ✓ | Step | Output |
|---|---|---|
| ✓ | 9.1 (а, agreed) Lübeck row + Lübeck background: Witten in written sources from 1365, in hoards after 1364, mass coinage 1366–67 (Jensen 1973 p. 165); with the sentence «Jesse put the first mention at 1347; Jensen and Berghaus hold these letters misread» (Galster 1972a). New draft keys `jensen-1973-witten-1365`, `galster-1972a-witten-fejlfortolkning` | draft |
| ✓ | 9.2 (б, agreed) «1 Witten = 4 Pfennig»: a source older than 1392 if one exists (mint book 1365–76, recesses 1379 / 1381 / 1387, Kilder II 1365–1391), else 1392 § 7 «*des penninges van veer penninghen*» | draft key |
| ◐ | 9.3 (в, agreed to fix) the 1360 «rate» row (draft AND production card, four languages): what Lüb. UB IV CXVII (Kilder II nr. 448) actually is — one sum in Lübeck and Flensborg silver pennies; decide whether it belongs under «Курс і обіг» at all, and what replaces it | draft, then `fuesse.yml` |
| ✓ | 9.4 (г, to change after a full review) period-0 start «1350» and the Flensborg Witten / Viertelwitten labels: every argument for each dating — Lindahl 1955 (1359 note), Jesse 1928, Nöbbe 1930, Hauberg 1884/1886, Galster 1936, Galster 1967 *Flensborg mønt* (not held), Jensen 1973, Galster 1972a, Märcher 2018, Berghaus 1973 and Kirial NNÅ 1970 (not held), the hoards (Lelkendorf, Eltang c. 1370, Slagelse after 1372, Aarhus), our own fit of the Flensborg assays to the Lübeck norms of 1365–1376 (§3.13 / S analysis) — as a table, then the curator's choice. Coin year_labels (Lindahl) are a separate decision. Both coins in one step, by the same table (curator 2026-12-11): Witten Jesse 339 = Lange 6a, Viertelwitten Jesse 340 / 340a / 340b = Lange 6c / 6d; Lindahl dates both «ca. 1350» on the same two notes (n. 1 Wittenborg 1359; n. 3 cross form as Lübeck before 1379, citing Galster 1942 NNÅ s. 101, which itself gives only «før 1379/81»), so his argument is weighed and countered explicitly. Curator: a Viertelwitten cannot predate the Witten — to be checked against the Lübeck pennies (1353 notice doubted by Jesse; «luttike plate penninghe» 1373, 1375) | analysis in the dossier, then draft |
| ✓ | 9.5 (д) Ribe dating: Lindahl 1373/77–96, Jensen / Ernst 1373–1377, Märcher c. 1376–1381, Galster 1936 after 1375 — choose the label or show all | draft |
| ⏸ | 9.6 Carry-over (deferred by the curator 2026-12-11 until periods I and possibly II are revised): the period-0 draft into `fuesse.yml` (de/en/da translations), all draft keys into `refs_pool.yml` via `cite-source`; build danskmoent and read the section | card |

## 10. Period I revision — Erik VII, 1397–1424 (curator 2026-12-11)

Basis: `danish_standard_chronology_1396_1541.md` §2k (events, Lübeck norms, recomputation, our coins, 2026-12-10),
§2j (Sterling), §2l, §2m (Kobbersterling, Gros); `luebeck_standard_chronology_1226_1622.md` §2. Draft first
(`make2.py` → `_draft_C.html`, uk), the card later with 9.6. Period II starts with the recess of 8 Oct 1424.

| ✓ | Step | Output |
|---|---|---|
| ✓ | 10.1 Period text checked claim by claim (2026-12-11); curator-approved fixes in the draft: Lund Sterling «з бл. 1412/13 до 1420» (Märcher s. 380, as the row's dating); Margrete «фактичною правителькою» (the danskmoent quote says no more); the 9-lot / 4-Pf step «за Galster»; the Danish deeds 1407 / 1423 (Sterling = 3 Pf) beside the Hanseatic 2 Pf | draft |
| ✓ | 10.2 (2026-12-11; Sechsling 1423 left out — no Danish counterpart in period I; bar now «1398–1422») Details, left (Lübeck): norms 1398, 6 Feb 1403, 31 Mar 1406, Dec 1410 (draft), 29 Sep 1411, 5 Aug 1422, 16 Jul 1423 — Witten / Hohlpfennig / Scherf rows in the period-0 form, each with its passage | draft |
| ✓ | 10.3 (2026-12-11, curator: without hypothetical standards for now — done in the draft; standards later) Details, right (Denmark): Hvid (Galster 3, 2), Skærv (6), Sterling Næstved (4), Sterling Lund (9), Kobbersterling (7/10/14/15), Penning (5) — measured weight / assay with source, then the dated outside evidence (1406 10 lot / 2 Pf, 1410 9¾ lot / 11 ß, 9 lot / 4 Pf before 1424, deeds 1407 / 1410 / 1423) and a hypothetical standard where the figures allow, as in period 0 **Standards done 2026-12-13 (curator approved four, rest without):** Hvid crozier 193 / 13 lot, Hvid cross 192 / 12½, Sterling Næstved 296 / 14 (before 1406) and 296 / 10, Sterling Lund 296 / 13 and 296 / 9; Penning (billon) three: 11 / c. 768, 8 / 768, 3 / 576; Skærv 7 / c. 1536 (curator 2026-12-13); copper coins carry none — dossier §2k (8). Finenesses of period I are written in lot with thousandths in brackets. Keys to write at the carry-over: `hauberg-1899-firepenninge-wittenpfennige-vaerdi` (s. 226), `hauberg-1899-flensborg-fund-6294-gram` (s. 206), `hauberg-1899-flensborg-fund-7818-danske` (s. 212), `hauberg-1899-flensborg-fund-tabel` (s. 227), `shm-hvid-galster-2-1-16-g` (SHM 3416325), `hanserecesse-1-5-1406-densche-geldt-10-lot` (S. 230–231), `schive-1865-1406-4-1-2-mark` (s. 119 n. 7), `hauberg-1886-1406-4-1-2-mark` (s. 163 n. 2), `jesse-1928-1406-4-1-2-mark` (S. 100, n. 387), `shm-penning-galster-5-vikt`, `shm-sterling-galster-4-vikt`, `heljeback-2016-sterling-14-lod-start` (s. 8), `heljeback-2016-sterling-tabell-5` (s. 8), `heljeback-2016-sterling-lund-hoega-vaerden` (s. 8), `hauberg-1886-brakteat-3-lod-10-gren` (s. 167), `hanserecesse-1-7-1424-krone-twe-vor-enen` (S. 499, § 4) | draft |
| ✓ | 10.3a (2026-12-13, curator) Period I details are ONE section, «1398–1422» / «1397–1424 · Næstved, Lund, Odense, Randers», paired by denomination: Witten – Hvid, Dreiling – Sterling (+ copper Sterling), Hohlpfennig – Penning, Scherf – Skærv; Hohlpfennig 1398 / 1403 / 1406 in one block; the 1406–1423 evidence inside the Sterling row; the mints named at each coin. New on the Lübeck side: the Dreiling trial of 1395–1414 (HR I 8 Nr. 1114). Keys to write at the carry-over: `hanserecesse-1-8-1114-lubesche-drelinge`, `hauberg-1886-sterling-nordtydske-dreilinge` (s. 163), `hanserecesse-1-7-1422-witten-by-dem-werde` (S. 333–334), `jesse-1928-1422-rezess-nicht-ausgefuehrt` (S. 99) | draft |
| ✓ | 10.4 (2026-12-11: one coin at a time, curator; Galster 3 done: 1397–1403 kept, year tooltip extended, `53199ef` — `danish_standard_chronology_1396_1541.md` §2n; Galster 2 done 2026-12-12: 1403–1405 kept, both tooltips extended with Hauberg 1899 — §2n.2; Skærv, Galster 6 done 2026-12-12: 1397–1405 kept, tooltip extended — §2n.3; Sterling Næstved, Galster 4 done 2026-12-13: 1403–1413 kept, attribution with tooltip added — §2n.4; Sterling Lund, Galster 9 done 2026-12-13: 1412–1420 kept, tooltip extended — §2n.5; Penning, Galster 5 done 2026-12-13: split by metal, billon 1403–1420, copper 1420–1424, tooltips for both — §2n.6; Copper sterling, Galster 7 / 10 / 14 / 15 done 2026-12-13: 1420–1424, 1426–1430/35 in one row of period I, tooltip rewritten — §2n.7; draft texts of periods I and II follow that dating since 2026-12-13, four new pool keys to write at the carry-over: `moesgaard-2005-kobbersterling-1420-1430-35`, `moesgaard-2005-fuldgod-moent-genoptaget`, `maercher-2018-kobbersterling-genoptaget`, `hanserecesse-1-7-1423-copperpennyng`) Coin datings: the seven period-I rows (Galster 2–7, 9, 10, 14, 15) — basis of each label checked as in 9.4 / 9.5 | attributions |
| ☑ | 10.4a **Remind the curator** (asked 2026-12-13): Heljeback's Hamneda pieces counted twice as SHM records — photographs compared 2026-12-13, all pairs found; curator 2026-12-13: closed, no weights removed; SHM 3490157 moved from the leopard penny to Galster 5 | `instruments/FUSS_REVIEW_FINDINGS.md`, row «Heljeback's pieces from Hamneda» |
| ☑ | 10.5 Gotland: Erik VII's Visby coins (Galster 136, 137) — moot, row written without regard to the decision of 2026-11-02: Visby coins on the Gotlandic reckoning are the entity `gotland`, which the Denmark page does not consume (`gotland_gote.md` §7, §7a; `denmark.yml` `consumes_entities`). Closed 2026-12-13, nothing to change in the data | — |
| ☑ 2026-12-13 | 10.6 Open questions from §2k (6), answered in §2k (7): 9 lot goes with the Lund mint, from the end of 1412 (Stefke), not after 1416; the 4-Pf proclamation stays undated, before 8 Oct 1424; crown hollow penny ½ Pf only in the 1424 recess; Kobbersterling at the silver sterling's value (1439 § 17); «10 lot» read as fine, not proved. Unread: Galster 1972 s. 19–20 (paper only). Draft wording (Lund / 9 lot, 4 Pf before Oct 1424, copper at full value) approved by the curator 2026-12-13; the draft itself is not final, so no carry-over yet (10.7) | dossier, draft |
| ✓ 2026-12-14 | 10.6a Left column: «Чисте» срібло (S) from assays (curator: «додай») — rows Witten 1365–1374 (858 ‰ → 14,64–15,41) and 1379/81 (798 ‰ → 15,16); comments with the Lüneburg table (c. 1440) and book (1445) at 1379/81, Dreiling 1392, Witten 1403; 12 / 12½ → 15,36 at 1403 (page image checked); Ribe comment: its Lüneburg model has the fineness of the 1379 star Witten. No Sechsling for the Dreiling; Hohlpfennig / Scherf have no row (`fine_silver_definition_c1000_1857.md` §9.6a). Draft keys: `jesse-1928-witten-probe-858` (S. 80), `-witten-1379-probe-798` (S. 88), `-1381-valvationsbuch-12-drittel` (S. 89), `-dreiling-valvationsbuch-11` (S. 92), `-witten-1403-1406-typ` (S. 94), `-valvationsrolle-um-1440` (S. 158), `nsa-1882-valuationstabelle-{witten-lueneburg,witten-stern}` (S. 2), `-witten-1406` (S. 3), `-dreiling` (S. 4) | draft |
| ✓ 2026-12-14 | 10.6b Hypothesis comments on lost Hohlpfennig / Scherf norms (curator: «додай гіпотези в коментарі чернетки картки»; figures and limits: `luebeck_standard_chronology_1226_1622.md` §2e). One, opening «Гіпотеза:»: Hohlpfennig 1422 (8¼–8½ Lot 1411–22, or the upper remedy, or debasement). **Revised 2026-12-15 (curator):** the 1411–22 window dropped (hollow pennies banned 1411, nothing struck is attested, J 175 is dated only «1st half 15th c.»); the comment now reads the .500 assay as the 1422 norm at its upper remedy (8¼ Lot, S 15,52), 9 Lot needing S 14,22. **Return to it in period II (1424–1513), curator 2026-12-14:** Scherf 6¼ Lot / 1392 after 1424, 6 / 1488 after 1432 (J 177, .360, 0,154 g; §2e) — taken out of the block 1398–1422; key `jesse-1928-scherf-hamburg-360` (S. 232). Left out: 14½–14¾ Lot between 1325 and 1346 (curator 2026-12-14: the block «XIII ст. – ~1350» stays as it was); 10½–11 Lot 1367–73 or 1375–80 (curator 2026-12-14: outside the block ~1350–1365; kept in §2e (2)–(4)); 12–12½ Lot c. 1367–73 (weak, low end of a Lüneburg range) and 5¼–5½ Lot 1502–15 (belongs to a later period). Draft keys to write at the carry-over: `jesse-1928-hohlpfennig-hamburg-500` (S. 232), `hanserecesse-1-7-1422-qwintin-under-edder-boven` (HR I 7 Nr. 527 § 2, S. 334) | draft |
| ✓ 2026-12-14 | 10.6c Left column: every year of a sub-block's frame is covered (curator: where the norms leave a gap, say whether the previous standard was in force or the parameters are unknown). Attested continuation is written «діяла попередня норма»; an inferred one «можна вважати, що діяла»; otherwise «параметри невідомі» / «норми немає» with the reason. Unknown: ¼ Witten 1365–72, Witten 1391–92, Dreiling 1379–88; none: Witten 1392–98, Hohlpfennig 1411–22; not struck: Witten 1411–22. New in the prose block ~1350–1365: Hohlpfennig 576 / 13¼. Its end 1365 rests on no later norm being attested; the 1365 «wie bisher» is left to the dossier (curator 2026-12-14). The block «XIII ст. – ~1350» carries no norms (curator 2026-12-14). No ¼ Witten row in the block 1379–1400 (norm 516 / 9 of 1379 / 1381): no Danish-side coin of that denomination stands opposite in those years (curator 2026-12-14). Draft keys to write at the carry-over: `jesse-1928-hohlpfennig-1350-576-13-viertel` (S. 74), `grautoff-1836-pfennig-1364-408` (S. 126), `jesse-1928-pfennig-1364-unwahrscheinlich` (S. 74), `-viertelwitten-1373-1375-praegung` (S. 166), `-1365-1377-keine-bindende-bestimmungen` (S. 87), `-1384-erneuerung-nicht-bekannt` (S. 89), `-1391-ende-erste-periode` (S. 90), `-1392-witten-verrufen` and `-ternarii-1382` (S. 91), `-1411-witten-nicht-neu-gepraegt` and `-1411-scherfe-nach-altem-fuss` (S. 97), `hanserecesse-1-8-1389-lubeker-penningh` (Nr. 936 § 1, S. 608). **Revised 2026-12-15 (curator):** a left sub-block stays within the years of the Danish-side coin opposite it — Witten 1379–1400 ends with the Mölln recess 1387 (the 1389, 1391–92, 1392–98 and 1398 entries dropped, Flensborg Witten 371 is 1379/81–1387; the acts stay in `luebeck_coins_1225_1572.md` §3 rows 1389–1398, notes 11–14); Dreiling «1379–1388» → «1382–1388»; ¼ Witten «1365–1372» dropped (Flensborg Viertelwitten from ~1373). Keys no longer used by the draft: `-1391-ende-erste-periode`, `-1392-witten-verrufen`, `hanserecesse-1-8-1389-lubeker-penningh`, `-viertelwitten-1373-1375-praegung`. Same rule in period I (curator 2026-12-15): Witten ends with the recess of 6 Feb 1403 (entries 1406–1411 and 1411–1422 «not struck» dropped; Hvid ends 1405), Scherf ends with 1398 / 1403 (entry 1403–1422 dropped; Skærv ends 1405); keys no longer used: `jesse-1928-1411-witten-nicht-neu-gepraegt`, `jesse-1928-1411-scherfe-nach-altem-fuss`. Penning (billon): the three hypothetical standards kept after review (curator 2026-12-15) — Heljeback reads the XRF spread as debasement in time, synchronous with the Sterling's stepwise fall; the range note now quotes him; new draft key `heljeback-2016-penningar-11-10-till-4-3-lod` (s. 14: «*De med sterlingarna samtida penningarna fick under samma tid sin halt sänkt från 11/10 lod (ca 65%) ned till 4/3 lod (ca 20%)*»). Sterling: `heljeback-2016-sterling-14-lod-start` (s. 8) now also quotes «*ner till ca 9 lod vid slutet av perioden*». Penning counts (curator 2026-12-15): top «672, 696 або 720», then «696 або 720» (672 holds more silver than the Lübeck penny; «якщо припустити»), middle «720 або 768», each with its reasons and no rough / fine weight; the 1424 penny no longer cited for the middle step (later act, a new start); bottom 576 unchanged (dossier `danish_standard_chronology_1396_1541.md` §2k, «Counts revised»). Keys no longer used: `shm-penning-galster-5-vikt`, `shm-sterling-galster-4-vikt`. Sterling (curator 2026-12-15): finenesses of Næstved and Lund shortened to one range each, sources in the comment; the separate list «Проба і вартість за постановами міст і данськими грамотами» dropped — 1407 deed into the 14-lot step, 1406 / 1410 (11 ß = 64 sterling, ≈ 2 Pf) / 1411 / 1418 ratings into the 10-lot step (+8 % to two Lübeck pennies), the 1439 quote into the 9-lot step; 1423 deed and the 4-Pf proclamation stay in the period text. Copper Sterling fineness from Heljeback tab. 7 (0,52–0,42 % Ag, seven pieces), Lindahl's «*spor af sølv*» moved to the comment; new draft key `heljeback-2016-kobbersterling-tabell-7` (s. 9). Sterling standards (curator 2026-12-15): Lund top 13 → 13¼ lot (S 15,65), «≈ 11½–12½ лота», .520 = 9 lot at S 14,79 or 8½ at 15,66, Næstved 14 lot with the 14½ / 15 exclusion; SHM diameters in dossier §2k; two Hvid-size SHM records marked (*) (`991e42e`); 10-lot count comment gains the SHM weight distribution (572 pieces one population, mean 0,72 g, −9 % to 296; heaviest to 1,06 g within scatter) — key `shm-sterling-galster-4-vikt` used again. Galster's finenesses (danskmoent «*Finhed: 0,606-0,857*» G 4, «*0,50-0,560*» G 9) added to the Sterling comments; Lund range now .500–.810; new draft keys `danskmoent-epomg4-finhed`, `danskmoent-epomg9-finhed`. Lund upper step 13¼ → «на початку, за звітом 1410 р.» 9¾ lot (curator 2026-12-15), comment on the high XRF readings; new draft keys `stefke-1995-boesarp-keinen-lunder`, `stefke-1995-lund-muentemeystere-1413`, `heljeback-2016-kaellkritik-ytan`, `maercher-2018-lund-ret-tvivlsomt`; key `heljeback-2016-sterling-lund-hoega-vaerden` no longer used. Counts (curator 2026-12-15): 296 kept everywhere; Næstved 10-lot comment gains the recess's own check (64 sterlings = 11¾ ß vs «*nicht beter den 12 schillinge*»), Lund 9-lot comment the open weight question (Stefke) with SHM / Heljeback / Flensborg figures; third Lund explanation removed; new draft keys `hanserecesse-1-5-1406-lubesche-mark-12-schillinge`, `stefke-1995-rauhgewichte-ungeklaert`, `shm-sterling-galster-9-vikt`. Final pass of the Sterling block (curator 2026-12-15): Lund high readings «≈ 10¾–13⅓ lot» (was 13); copper Sterling weight now cited (`lindahl-1955-param-kobbersterling`, same passage); 1407 deed sentence moved next to the 3-Penning reckoning; «шилінгам»; Lund explanations each with its counter-argument; extended count comment moved to the 9¾ standard; Nr 17 .603 placed (9¾ at S 15,82 or 10 at 15,42). Sterling block final in the draft. Copper Penning «три монети» dropped. Dreiling (curator 2026-12-15): period I rows «1398–1411» + «1395–1414» merged into one «1398–1422» row (1392 norm assumed, parameters), the Lüneburg assay as its confirming sub-note — «1395–1414» is the span of the Lüneburg letter book (HR I 8 nr 1114: «*Briefbuch von 1395 — 1414 fol. 102b*»), the record itself is undated; period 0 gap «1398–1400 · строк рецесу минув» removed (as with Witten, period I starts at the Münzsatzung 1398). Hohlpfennig / Penning period I pass (curator 2026-12-15): low-standard count formula «233,856 / 0,385 − 5,2 %» removed (gave 607, not 576); «3 марки 10 шилінгів»; Lübeck 1406–1411 gap hedged («можна вважати»); top-standard assumption «приблизно стільки срібла» (was «не більше», which contradicted 696 at +1 %); Penning fineness comment by source (Lindahl 0–.212 with copper; Galster page the same; Heljeback 12 billon .182–.676; Hauberg .222); new draft key `danskmoent-epomg5-finhed` | draft |
| ✓ 2026-12-14 | 10.6d Comments after the source check (curator: «так»): S from the old Lüneburg assays taken out of Witten 1379/81, Dreiling 1392, Witten 1403 (the Lot figures stay; an old assay gives no S, `fine_silver_definition_c1000_1857.md` §9.6a); Flensborg Dreiling: 12½ / 11 Lot if S ≈ 15,5–15,7 (`flensborg_dreiling_427_standards_grid.md` §5.6); Witten 1375–1376: 13 9/19 Lot if the 3 Lot copper were added to the mark of silver (`luebischer_muenzfuss.md` §3.13 «The money test»; settled by Jesse, Berl. Mbl. 1927 S. 4–9). No comment on a separate norm of 1377–1379 | draft |
| ✓ 2026-12-14 | 10.6e Hohlpfennig ~1350–1365 (576 / 13¼): the comment now says that Stefke holds the figure unreliable (curator: «додай якщо з посиланням на джерело»). Draft keys to write at the carry-over, both Stefke 1983, ZVLGA 63 (corpus `zvlga-63-1983`, page images read; link vlga.de/file/zvlga_63_1983.pdf + archive copy): `stefke-1983-pfennig-1350-muenzchronistik` (S. 60–61 n. 132: «*Die Zahlen zum Münzfuß der „lübischen“ Pfennige von 1350 … stammen … aus jener „Münzchronistik“ des 16. Jh.*»), `stefke-1983-silbergeld-1350-besser` (S. 61 n. 132: «*Tatsächlich dürfte das „lübische“ Silbergeld um 1350 noch erheblich „besser“ gewesen sein*») | draft |
| ✓ 2026-12-14 | 10.6f Viertelwitten Flensborg ~1373–1379/81 (data, tooltip, draft); Dreiling 1379–1388 block reworded: first secure mention 1382, Stefke 1381/82, Jesse's 1374 rests on an undated letter (curator: «так»). Draft keys to write at the carry-over: `koppmann-1869-ternarii-dicti-drelinghe-1382` (Kämmereirechnungen der Stadt Hamburg I, 1869, S. 330: «*in albis et in ternariis dictis drelinghe et minutis ac concavis denariis et in quadrantibus*»), `jensen-1981-stefke-dreiling-1381-82` (NNÅ 1981 S. 202: «*dreiling at Lübeck 1381/82 (and nowhere else before 1392)*»), `luebeck-ub-4-723-dreipfennig-ohne-jahr` (Lüb. UB IV, 1873, S. 811 Nr. 723: «*O. J. (1374—1379.)*») | draft |
| ✓ 2026-12-14 | 10.6g Huck 1388 (Dreiling 12 lot): comment names only the contract of 22 July — date and fineness from Buchenau, who gives no source; no printed text found; possibly in the Lübeck archive (curator: no mention of the printed contract of 29 March). Draft key to write at the carry-over: `ahl-asa-interna-22834-huk-1386-1388` (Archiv der Hansestadt Lübeck, 01.1-01 (5) ASA Interna, Nr. 22834, old shelfmark Münzwesen 26/5: «*Abrechnungen mit dem Münzmeister Peter Huk*», 1386–1388; finding aid stadtarchiv-luebeck.findbuch.net) | draft |
| ☐ | 10.7 Carry-over into `fuesse.yml` / `refs_pool.yml` together with 9.6 | card |

## Log

- 2026-12-11 — final check of period 0 (draft, coins, tooltips). Curator-approved draft changes for 9.6: Flensborg pennies «не пізніше 1358/59 р.» (the Wittenborg entry is undated, «[1358-59]» per Dipl. Dan.; it gives a terminus ante quem, not a start); Dreiling «з 1380-х рр.», not «від ~1365»; period 0 and its first blocks start «~1350»; Ribe sentence on the unstarred Lüneburg Witten cited to Ernst (new key); «marca puri argenti» translated; Märcher Flensborg cite moved to the clause it backs; «за Jensen» / «можна вважати» hedges. Open for the curator's Note pass: Notes of Jesse 339 / 340 say the cross form matches Lübeck coins «before and after» 1379, Lindahl n. 3 assigns «før» to 339/340 and «efter» to the following type (371).

- 2026-12-11 — Flensborg lordship 1340–1375 re-checked: nothing new for 1354–1360; Galster's 1373 and Jensen's 1375 not in conflict (king 1373–1375, counts from 1375); Waitz 1851 does not confirm the king's hold 1373–1375 (⚠ in both dossiers); the dating ~1365–1379/81 is not narrowed.

- 2026-12-11 — 9.5 done: Ribe Hvid 1373–1380 → 1373/77–1381 (Lindahl's start form; end 1381 Ernst / Märcher / Galster 1942; 1379/81 rejected); tooltip adds Galster 1972a, Märcher's start ~1377 and 1380s–90s alternative, Uecker 2023; draft labels updated; dossier §3.13b.

- 2026-12-11 — 9.2 done: «1 Witten = 4 Pfennig» first stated in the recess of 9 Feb 1379 (HR I 2 Nr. 172 § 1), cited by the existing pool key `hanserecesse-1-2-1379-witten` (draft unit row re-pointed from Jesse «1347»); 1375 mint book implicit; dossier §3.13a.

- 2026-12-11 — 9.1 and 9.4 done in the draft (block 1350–1365 Lübeck / Flensborg, sections 1365–1379 / ~1365–1379/81 and 1379–1400 / 1379/81–1400, 1353 Grautoff row dropped); coins 339 / 340 shown ~1365–1379/81, 371 1379/81–1387 (`73bb1e3`); 9.3 done in the draft (1360 sum → block 1350–1365, period text takes the 1369 ban), production in 9.6; 9.6 deferred until periods I / II; dossier §3.13a: Galster 1936 scheme, Kilder II 481/483/488. Next: 9.2, 9.5, Flensborg lordship 1340–1375 (re-check).

- 2026-12-11 — 9.4 coins: Jesse 339 / 340 → ~1365–1381 (`e43f972`); period 0 and the Fuß stay ~1350; next: draft block 1350–1365 (Flensborg pennies 1359/60; Lübeck side to propose), sections «1350–1379» → ~1365.

- 2026-12-11 — §9 added: period-0 revision after Jensen 1973 / Galster 1972a (curator: а and б agreed, в to fix, г to review in depth).

- 2026-11-24 — 8.4 added: Hvid vs Witten naming in period 0 kept as is; explanatory sentence deferred to the denominations section.

- 2026-10-15 — Card built (3.1–3.5, 4.1, 4.3): `fuesse.yml::luebischer_muenzfuss` (name «Lübischer Müntzfuß», grid 103½ Schilling / rough Cologne mark @ 9 Lot = Jesse's 15 June 1468 treaty, reaffirmed 1483/1492; rows 1468 · Haandfæstning 1483 · Period I · Haandfæstning 1513; card text; fractions 2 / 1 / ½ Schilling only — Hvid has no Lübeck counterpart in 1468, open; events 1481–1513, std_end approx); denmark.yml: name override «Lybsk Møntfod», spec, pdate_label, phase I, timeline bar (order 7.5, timeline from 1480). Six new pool keys (Jesse ×2, Wilcke 7-1 s. 134/143, Eriksson s. 5 ×2). Not yet: instruments blocks, closing, coins (6.x), neighbour cross-refs (4.4).

- 2026-10-15 — D19: collision deferred, D14 stands; 1726 sense traced to MKL 1888 (dossier); 15th-c. sense = Grautoff 1836 / Jesse / Wilcke 7-1 s. 143.

- 2026-10-15 — Bobzin: «lübischer Münzfuß» also names the 1726 34-Mark-Fuß (our `11_333_thaler`) — D14 name collision put to the curator (step 3.1 ⏸).

- 2026-10-15 — Bobzin (hagen-bobzin.de) cached; Fuß dossier §3.1a: «N-Mark-Fuß» measure, proposal for step 3.2 = 11½ Mark lübisch per fine mark (1468/1492).

- 2026-10-15 — Fuß dossier `luebischer_muenzfuss.md` created.

- 2026-10-15 — relocation applied (`_cross_entity.yml`, `issuing_entity: sweden` override needed: the Stockholm mint maps to `danish_realm` before 1523); single-member RELOCATE enabled in the merger (`5da257c`). Found while re-flowing, NOT ours, left at HEAD: `unified-kmk-692607` (Christian 3 Sechsling) — the committed KMM seed would widen 1546 → 1534–1559 on the next re-flow (seeds committed without merge+absorb); `erzbisthum_bremen_verden` final has a hand-set `display: false` on a source that absorb drops. Both for the curator / the KMM session.

- 2026-10-15 — D15–D18: Norway from 1483; Sweden incompatible → 8 Ørtug relocated to `sweden`; MB#8 → `danish_realm`.

- 2026-10-15 — D9 revised, D12–D14; inclusion rule in SOURCES §13.16 + CLAUDE.md §9; NGC pfennige re-attributed; Norway §10.4.

- 2026-10-15 — D7–D11; dossier §10 (status of the lands, the NGC pfennige, period name); Sømod 2002 cached; two SPN captures.

- 2026-10-15 — plan created after D1–D6.
