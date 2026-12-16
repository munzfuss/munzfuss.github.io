# docs/research/

Topical research notes — depth-first investigations on specific
coins, periods, or analytical questions that span multiple sessions
and don't fit the other doc slots.

## What lives here

Each file is a **standalone research dossier** on one subject. Captures:

- All evidence assembled (verbatim quotes, source URLs, cache
  references, our internal data inventory).
- Computed metrics (Δ-from-Soll, tariff vs metal calculations, etc.).
- Pattern comparisons with adjacent issues.
- Classification analysis with alternative proposals.
- Open decisions / pending verdicts.

### The one file that is NOT a dossier

**[`ordinances_register.md`](ordinances_register.md)** — a register, not an
investigation: every coinage ordinance, edict, recess and treaty the project
cites, Danish-Norwegian in §1 and Imperial in §2, each with what it sets, its
`refs_pool` key where one exists, and where to read it. §3 lists the ~70
instruments our own text already discusses but nobody has written up yet, with
the file that discusses each.

**Look there before searching the web for an ordinance** — and search the
harvested texts with `scripts/kb/kb.py search` (recipe: `scripts/kb/README.md`). It also carries the
two rules that cost this project real rework: an instrument states a TARGET
while an assay states an OUTCOME, and karat is the primary value with the
permille only its conversion.

The per-Fuß findings of the dossiers are collected in **[`instruments/FUSS_REVIEW_FINDINGS.md`](instruments/FUSS_REVIEW_FINDINGS.md)** (read before sorting `seed_unsorted`).
The register's rows point at **[`instruments/`](instruments/README.md)** — one
dossier per act (`<yyyy>_<slug>.md`, fixed nine-section template in that
folder's README). `moentordning_1541.md` predates the folder and stays here.

**What only an institution can give** (archive files, manuscripts, museum weights and assays, paper works with no online copy) is collected in
[`../requests/README.md`](../requests/README.md), with the letters; a dossier whose open question ends there adds its row in the same commit.

## Index — every dossier in this folder

**Start here for the silver standard before 1622:** the two chronologies give the formula series year by year and
point to the detailed dossiers. Read them before opening a period dossier or searching the web.
Every new dossier gets a row here in the same commit (`tests/test_research_index.py` fails otherwise).

### Chronologies (entry points)

| File | Covers |
|---|---|
| [`luebeck_standard_chronology_1226_1622.md`](luebeck_standard_chronology_1226_1622.md) | Lübeck / Wendish coin formulas 1226–1622, denomination × act table, levels per fine mark; §2e: Hohlpfennig / Scherf norms 1255–1512 with begin and end, tested on the assayed pennies, and the year windows where a lost norm could stand |
| [`luebeck_coins_1225_1572.md`](luebeck_coins_1225_1572.md) | (in Ukrainian) one table per Lübeck / Wendish denomination, 1225–1572: pieces per mark, fineness, rough / fine weight, fine silver per ₰, fine mark, town, source; silver prices; summary and where a gap means «unchanged» or «unknown» |
| [`luebeck_gold_rates_1343_1553.md`](luebeck_gold_rates_1343_1553.md) | (in Ukrainian) Rhenish and Lübeck Gulden, Nobel and lesser Gulden in Lübeck ß, 1343–1553 (Jesse Tab. VII), their silver and the gold : silver ratio recomputed on the standards in force |
| [`luebeck_coins_1346_1403.md`](luebeck_coins_1346_1403.md) | (in Ukrainian) superseded earlier version (1340–1424) of `luebeck_coins_1225_1572.md`, kept for the trail |
| [`danish_standard_chronology_1396_1541.md`](danish_standard_chronology_1396_1541.md) | Danish coin formulas under the Lübeck orientation 1396–1541: acts, assays, rates, the three kinds of tie, end-point candidates (§5, curator decision pending); §2i fineness spread within a type; §2j Erik VII's sterling — Lübeck system, not English (with the 1406 «V̶ = 4½» emendation) |

### Danish and Lübeck silver before 1541

| File | Covers |
|---|---|
| [`wendischer_muenzverein_c1400.md`](wendischer_muenzverein_c1400.md) | the Wendish system c. 1365–1424 that Denmark took up |
| [`slawischer_fuss_mecklenburg_witten.md`](slawischer_fuss_mecklenburg_witten.md) | Jesse's «slawischer Fuß»: Mecklenburg Slavic penny (2 : 1 to Lübeck from 1329) and the light Rostock / Werle Witten c. 1365–1410 (0,73–0,92 g, ½ a Lübeck Witten); 1389 «Wentlandesch ghelt» = 2 Pf; modern «rostock-sundisch» reading |
| [`slavic_grivna_weighed_silver.md`](slavic_grivna_weighed_silver.md) | Slavic money of the grivna type c. 850–1400: weighed silver, grivna / grzywna / hřivna = marca, Rus' ingots (Kyiv ≈160 g, Novgorod ≈197–204 g), 1229 grivna of silver = 4 grivnas of kunas, «denarii slavicales» marks (1256–1300, 16 : 12 Lübeck), cloth and fur money; South Slavs and Hungary: no grivna unit found; Scandinavian comparison; Schöttgen ch. 1 as starting point |
| [`fine_silver_definition_c1000_1857.md`](fine_silver_definition_c1000_1857.md) | what counted as «pure» silver c. 1000–1857 (Lübeck, Denmark, Danish-German area): names of marks and silvers (weighed, lötig / lødig, Usual-, work, Brand-, fine), year table with ‰ and sources; «fine» = 16-Lot reckoning unit while real refined silver was 15–15¾ Lot (18th c. up to 15 L 16 Gr); thousandths of pure silver from 1847 (DK) / 1857 (Zollverein); §9: «lødige mark» in the recesses 1340–1490 — count per weighed mark, coin Lot counted on bought 15–15,36-lot silver as 16, tested on find weights, cost budgets and assays |
| [`flensborg_dreiling_427_standards_grid.md`](flensborg_dreiling_427_standards_grid.md) | hypothetical standards of the Flensborg Dreiling Jesse 427 from a probability grid: scales for time, S (curator's and reconciled with the 1379–1403 evidence), value against 3 Hohlpfennig / 3 Viertelwitten / ¾ Witten, weight groups; result 230 / 13 → 230 / 12 (recess 1392) → ≈ 240 / 11½ at S ≈ 15,0, with years; script `scripts/maintenance/dreiling_427_grid.py` |
| [`mark_lybsk_mark_dansk.md`](mark_lybsk_mark_dansk.md) | Mark lübisch vs Mark dansk c. 1300–1514, the ratio and why two |
| [`gotland_gote.md`](gotland_gote.md) | the gote and Gotlandic reckoning c. 1340–1450; Danish reckoning c. 1450–1490; «gullandsk mønt» again c. 1500/1510–1565 |
| [`luebischer_muenzfuss.md`](luebischer_muenzfuss.md) | the Lübeck standard and King Hans' silver 1481–1513 (accepted periodisation §0.6, assays §3) |
| [`luebeck_system_denmark_schleswig_1340_1390.md`](luebeck_system_denmark_schleswig_1340_1390.md) | how far the Lübeck system had spread in the Danish kingdom and in Schleswig 1340–1390, decade by decade (Hauberg's document count, hoards, deeds); Holstein as comparison |
| [`luebischer_muenzfuss_plan.md`](luebischer_muenzfuss_plan.md) | work plan for the lübischer Münzfuß card |
| [`hans_silver_1481_1513.md`](hans_silver_1481_1513.md) | Hans' silver and billon: standard, sources, data |
| [`hans_rates_1481_1513.md`](hans_rates_1481_1513.md) | Gulden / Lübeck money / Hvid / Skilling rates 1481–1513 and the silver they imply |
| [`denomination_ratio_chains_1403_1625.md`](denomination_ratio_chains_1403_1625.md) | the chain smallest → largest denomination as the acts SET it, 1403–1625; non-integer links and change points; which denominations were in one system |
| [`danish_small_coin_lines_1497_1660.md`](danish_small_coin_lines_1497_1660.md) | Hvid / Skilling / Mark / Gylden-Daler formula lines 1497–1660, continuity after 1541, the Danish : Lübeck tie, end-point candidates for the Lybsk Møntfod |
| [`danish_denomination_grids_1403_1914.md`](danish_denomination_grids_1403_1914.md) | which Danish denominations formed one grid and which stood in separate grids, 1403–1914; transitions; set ratios and g-per-Skilling computations; the Danish : Lübeck tie (factor 2 from 1602) |
| [`luxdorph_1765_mynteudregning.md`](luxdorph_1765_mynteudregning.md) | Luxdorph 1765: the 14th-c. and Erik VII coin reckoning, the 1403 Hanseatic recess and the 1424 agreement (Queen Philippa) as printed, the 1764 assays of 12th–13th-c. coins; compared with our dossiers |
| [`luxdorph_1760_mynte_anordninger.md`](luxdorph_1760_mynte_anordninger.md) | Luxdorph 1760: the three tables of the ordinances of Christian II, Frederik I (incl. Norway 1524–27) and Christian III to 1540, transcribed from the page images and compared with our dossiers (88 Fireskillinger 1524, 960 Smaa-Penninge, Bergen 126) |
| [`christian_ii_partisans_coinage_1525_1536.md`](christian_ii_partisans_coinage_1525_1536.md) | coins in Christian II's name: Norby Landskrona 1525, Norway 1531–32, the Count's Feud 1534–36 (Kunzel; reckoning; placement) |
| [`erik7_penning_g5_weight_fineness.md`](erik7_penning_g5_weight_fineness.md) | Erik VII's crown hollow penny (Galster 5): Heljeback's 12 billon assays with diameter / area from his photographs, silver per piece, yardsticks of c. 1405–1420, surface enrichment, SHM weights; the two-point description proposed for the card |
| [`eriksson_2017_assays.md`](eriksson_2017_assays.md) | XRF assays 1448–1523 (Eriksson; Heljeback 1400–1448 noted) matched to our data |
| [`sh_ducal_zone_husum_1514.md`](sh_ducal_zone_husum_1514.md) | Schleswig-Holstein ducal silver 1474–1547 |
| [`wilcke_1514_1541_specs.md`](wilcke_1514_1541_specs.md) | Wilcke 1950's ordinance specifications 1514–1541 |
| [`moentordning_1541.md`](moentordning_1541.md) | the Møntordning of 20 Sept 1541 |
| [`christian_iii_danish_coinage_1534_1572.md`](christian_iii_danish_coinage_1534_1572.md) | Christian III and early Frederik II coinage 1534–1572 |
| [`denmark_pre_1541_source_survey.md`](denmark_pre_1541_source_survey.md) | sources for pre-1541 Denmark other than Hede |
| [`pre_1541_silver_seed_inventory.md`](pre_1541_silver_seed_inventory.md) | pre-1541 silver in our seeds (2026-05-21 snapshot) |
| [`cologne_mark_weight_16c.md`](cologne_mark_weight_16c.md) | the Cologne mark in 16th-c. Denmark: 230 g vs 233,855 g |

### Gold standards

| File | Covers |
|---|---|
| [`nobel_fod.md`](nobel_fod.md) | Danish gold Nobel 1496–1532 |
| [`burgundian_gold_real_1487.md`](burgundian_gold_real_1487.md) | the Burgundian gold real of 1487, model of the Nobel |
| [`rhinsk_gylden_fod.md`](rhinsk_gylden_fod.md) | the Rhenish gold-gulden standard, German and Danish tracks |
| [`frederik_i_gottorp_goldgulden_dating.md`](frederik_i_gottorp_goldgulden_dating.md) | dating of Frederik I's Gottorp Goldgulden (Galster 122) |
| [`ducat_origins.md`](ducat_origins.md) | where the northern ducat standard comes from |
| [`de_reichsdukatenfuss.md`](de_reichsdukatenfuss.md) | the imperial ducat standard 1340–1876 |
| [`dk_dukat_portugaloeser_fod.md`](dk_dukat_portugaloeser_fod.md) | Ungersk Gylden, Dukat, Portugaløser |
| [`danish_royal_gold_1560_1648.md`](danish_royal_gold_1560_1648.md) | Danish royal gold 1560–1648 |
| [`f2_guldmoent_1584_gavesaet.md`](f2_guldmoent_1584_gavesaet.md) | Frederik II's 1584 gold set |
| [`daler_klippe_1604.md`](daler_klippe_1604.md) | Christian IV's Daler-Klippe gold 1604–1605 |
| [`courantdukatenfuss.md`](courantdukatenfuss.md) | Courantdukatenfuß |
| [`pistolen_fuss.md`](pistolen_fuss.md) | Pistolen-Fuß |
| [`vereinsgoldmuenze.md`](vereinsgoldmuenze.md) | Vereinsgoldmünze (Krone) |

### Later silver and the Krone

| File | Covers |
|---|---|
| [`9_thalerfuss.md`](9_thalerfuss.md) | 9-Thalerfuß / Reichsmüntzfuß |
| [`breddaler_christian_iv_hede_63_64.md`](breddaler_christian_iv_hede_63_64.md) | Christian IV Breddaler Hede 63 / 64: letter ↔ value ↔ KM / Dav / Schou concordance, prognoses, Bruun KM errors |
| [`krone_muentzfuesse.md`](krone_muentzfuesse.md) | Krone-Müntzfüße 1618–1771 |
| [`dk_kronefod_1873_research.md`](dk_kronefod_1873_research.md) | Danish Kronefod 1873–1914 |
| [`dk_kronefod_unity_analysis.md`](dk_kronefod_unity_analysis.md) | Kronefod — one standard or two |
| [`denmark_fuesse_year_boundaries.md`](denmark_fuesse_year_boundaries.md) | year boundaries of the Denmark-track Füße 1497–1873 |

### Locations, entities, method

| File | Covers |
|---|---|
| [`altona.md`](altona.md) | Altona — Münz- und Bankwesen |
| [`hamburg.md`](hamburg.md) | Hamburg — Münz- und Bankwesen |
| [`duchy_of_schleswig_entity.md`](duchy_of_schleswig_entity.md) | the Duchy of Schleswig as a V2 entity |
| [`schleswig_flensborg_status_1350_1460.md`](schleswig_flensborg_status_1350_1460.md) | who held Schleswig and the town of Flensborg 1350-1460, under which title (Flensborg coins on the Denmark page) |
| [`denomination_lineages.md`](denomination_lineages.md) | denomination lineages above the Füße |
| [`hierarchical_metal_tiers.md`](hierarchical_metal_tiers.md) | metal tiers within one Fuß (convention) |
| [`mint_year_transitions.md`](mint_year_transitions.md) | mint year-aware classification dates |
| [`numismaster_dk_sh_1514_1914_harvest_surface.md`](numismaster_dk_sh_1514_1914_harvest_surface.md) | NumisMaster harvest surface DK / SH |
| [`ordinances_register.md`](ordinances_register.md) | register of every coinage act (not a dossier, see above) |
| [`sammlung_1773_muenzsachen.md`](sammlung_1773_muenzsachen.md) | the fourteen coin acts of the duchies 1616–1673 as printed in the Sammlung der gemeinschaftlichen Verordnungen (1773): what each sets, the 1620 weight table, differences against the register |

## How it differs from other doc surfaces

| Surface | Purpose | Mutability |
|---|---|---|
| `docs/research/<topic>.md` | **Depth-first dossier on one subject** | Append-only as research advances; closed when the subject is fully resolved into data + TODO Done entries |
| `docs/notes/YYYY-MM-DD.md` | Day-level session journal | Immutable per-day |
| `docs/SOURCES.md` §13 | Short per-source quirks log | Append-only entries |
| `docs/DECISIONS.md` | ADR-style rationale for non-obvious choices | Append-only |
| `docs/TODO.md` | Open work items + Done log | Items move Open → Done |

Research notes are **substrate** — the place where evidence is
collected before it gets distilled into a TODO decision, an ADR, a
SOURCES quirk, or rendered coin-table prose. Once a research subject
is fully resolved (decision made, coins reclassified, references
filed), the dossier stays as the audit trail of what was considered
and why.

## When to create a new dossier

Spawn one when:

- A pending decision (typically a 🟡 TODO entry) accumulates evidence
  that doesn't fit in a single TODO entry body without bloating it.
- Multiple external sources need to be assembled, cross-quoted, and
  weighed before the decision can land.
- The analytical reasoning chain runs more than a few paragraphs and
  is worth preserving as the canonical answer to «why did we decide
  X for this subject?».

If the subject is a one-line decision with one source → ADR in
`DECISIONS.md` is enough. If it's a source quirk → `SOURCES.md §13`.
If it's a single-line audit task → keep in TODO. Research dossiers
are for the cases where the evidence + analysis is itself a
deliverable.

## File naming

`<topic_slug>.md` — descriptive snake_case identifier. Examples:

- `daler_klippe_1604.md` — Christian IV's 1604 gold tariff Klippen
- `kronemont_1618_tariff.md` (hypothetical) — Krone-Mønt tariff history
- `glueckstadt_9_fuss_continuation.md` (hypothetical) — Glückstadt's
  retention of the 9-Fuß standard after 1622

No date in the filename — research notes are subject-keyed, not
date-keyed (unlike `docs/notes/YYYY-MM-DD.md`).

## Closure / lifecycle

When the subject is fully resolved:

- The dossier stays — it remains the audit trail.
- Add a closing section at the end documenting how the question was
  resolved (which Fuß category was chosen, which TODO entry closed
  the work, etc.) with the closing commit SHA.
- Cross-references from the relevant TODO Done entry / ADR back to
  the dossier so future readers can find the full reasoning.

The dossier does NOT get moved to `docs/archive/` — it stays at
`docs/research/` indefinitely as live reference for «what did we
already research on this topic».
