# Harvest coverage — polities × sources

> **GENERATED — do not hand-edit.** Regenerate with `python scripts/audit_harvest_coverage.py` after any harvest.
> Last generated: 2026-12-09

Tracks **which polity has been harvested from which source**, so a location nobody has touched yet is visible instead of being silently forgotten.

**A number is a presence-and-volume signal, NOT a completeness claim.** It counts what we currently hold for that pair. A non-zero cell does *not* mean the source was exhausted for that polity — verifying that needs a per-source enumeration walk and is deliberately out of scope here. Read a cell as «we have pulled some of this»; read a blank as «we have pulled none of this».

## 1. Seeded — `data/v2/seed/<source>/<entity>.yml`

Entity-keyed, so the polity attribution is the pipeline's own.

| polity | bruun | galster | galster_1942 | hauberg | hede | ikmk | jesse | kmk | lindahl | metallanalyser | museum_digital | ngc | numisbids | numismaster | numista | shm | tietjen | ucoin | years |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `royal_holstein` | 163 |  |  |  | 170 | 5 |  | 207 |  |  |  | 156 |  | 180 | 153 |  |  | 87 | 1460–1863 |
| `royal_slesvig` | 12 | 19 |  |  | 30 | 1 |  | 15 |  |  |  | 2 |  | 12 | 19 | 13 |  |  | 1506–1593 |
| `gottorp_duchy` | 53 |  |  |  |  | 24 |  | 56 |  |  |  | 171 | 1 | 164 | 86 |  |  |  | 1546–1753 |
| `danish_realm` | 720 | 107 |  | 19 | 806 | 30 | 13 | 4196 | 19 | 33 |  | 932 |  | 805 | 501 | 2818 |  | 478 | 1100–1931 |
| `danish_norway` | 385 | 26 |  |  | 322 | 21 |  | 869 |  |  |  | 307 |  | 291 | 359 | 66 |  | 210 | 1100–1830 |
| `schauenburg_pinneberg` | 17 |  |  |  |  | 87 |  |  |  |  |  | 167 |  | 149 | 84 |  |  |  | 1538–1640 |
| `sonderburg_duchy` | 7 |  |  |  |  | 37 |  | 22 |  |  |  | 25 |  | 25 | 11 |  |  |  | 1564–1629 |
| `norburg_plon_duchy` | 4 |  |  |  |  |  |  | 1 |  |  |  | 22 |  | 22 | 4 |  |  |  | 1625–1761 |
| `glucksburg_duchy` | 3 |  |  |  |  |  |  |  |  |  |  | 3 |  | 3 |  |  |  |  | 1632–1762 |
| `rantzau_county` | 6 |  |  |  |  |  |  |  |  |  |  | 5 |  |  |  |  |  |  | 1655–1689 |
| `hanseatic_hamburg` |  |  |  |  |  | 14 |  | 32 |  |  |  |  |  |  | 25 |  |  | 80 | 1553–1909 |
| `hanseatic_lubeck` | 2 |  |  |  |  | 24 |  | 39 |  |  |  | 227 |  |  | 114 |  | 1 | 79 | 1490–1914 |
| `hanseatic_bremen` |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 105 |  |  | 104 | 1543–1911 |
| `fuerstbisthum_luebeck` | 5 |  |  |  |  |  |  |  |  |  |  |  |  |  | 17 |  |  |  | 1593–1776 |
| `erzbisthum_bremen_verden` | 6 |  |  |  |  | 104 |  | 2 |  |  |  |  |  |  | 34 |  |  | 29 | 1497–1698 |
| `landgrafschaft_hessen_kassel` | 3 |  |  |  |  | 9 |  |  |  |  |  |  |  |  | 272 |  |  | 412 | 1502–1866 |
| `hochstift_osnabrueck` | 1 |  |  |  |  | 3 |  |  |  |  |  |  |  |  | 60 |  |  | 174 | 1515–1805 |
| `german_empire` |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 27 | 1873–1914 |
| `grafschaft_oldenburg` | 18 |  |  |  |  | 1 |  |  |  |  |  |  |  |  | 99 |  |  | 35 | 1538–1901 |
| `herzogtum_braunschweig_lueneburg` | 3 |  |  |  |  | 1341 |  | 213 |  |  |  |  |  |  | 332 |  |  | 1070 | 1530–1875 |
| `herzogtum_sachsen_lauenburg` | 1 |  |  |  | 1 | 47 |  |  |  |  |  |  |  |  | 17 |  |  | 12 | 1610–1830 |
| `grafschaft_schaumburg` |  |  |  |  |  | 14 |  |  |  |  |  | 3 |  | 18 | 2 |  |  |  | 1567–1639 |
| `sweden` | 222 | 29 |  |  |  | 9 |  |  |  |  |  |  |  |  |  |  |  |  | 1396–1912 |
| `norway` | 20 |  |  |  |  |  |  | 3 |  |  |  |  |  |  |  |  |  |  | 1823–1890 |
| `danish_india` | 1 |  |  |  |  |  |  | 3 |  |  |  |  |  |  |  |  |  |  | 1731–1808 |
| `christian_ii_supporters` | 3 | 11 |  |  |  |  |  | 10 |  |  |  |  |  |  |  | 1 |  |  | 1525–1536 |
| `christian_ii_reconquest` | 1 | 3 |  |  |  | 1 |  | 1 |  |  |  |  |  |  | 6 |  |  |  | 1531–1532 |
| `norby_gotland` |  | 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 1523–1525 |
| `erik_gotland` |  | 1 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 1448–1448 |
| `gotland` | 4 | 9 |  |  | 1 |  |  | 2 |  | 18 |  |  |  |  |  | 14 |  |  | 1380–1565 |
| `flensborg_medieval` |  |  | 4 | 4 |  |  | 5 | 4 | 4 |  | 1 |  |  |  | 2 | 5 |  |  | 1330–1425 |
| `ribe_medieval` |  | 1 | 1 | 1 |  |  | 1 | 1 | 1 |  |  |  |  |  |  |  |  |  | 1350–1396 |

**Not in any seed (5):** `gesamtstaat`, `provisional_govt`, `prussian_province`, `romania`, `danish_west_indies`

## 2. Harvested but NOT yet seeded

*None — every harvested source currently has a seed builder, so all coverage above is entity-keyed by the pipeline itself.* This section reappears the moment a source is harvested ahead of its builder.

## 3. Known gaps — deferred on purpose, not forgotten

An undocumented gap is indistinguishable from a deliberate choice, which is why these are written down rather than left to be rediscovered.

| source | polity | gap |
|---|---|---|
| ngc | `grafschaft_schaumburg` | NGC regions SCHAUMBURG-LIPPE + SCHAUMBURG-HESSEN never walked (post-1640 partition lines). Deferred 2026-08-10. |
| ngc | `hanseatic_lubeck` | NGC region LUBECK (no umlaut, 179 date-rows) never walked — it is a SEPARATE region from LÜBECK, see SOURCES.md §13.13(a). |
| ngc | *(several)* | Only Lübeck, Denmark and the Schleswig-Holstein polities walked. Hamburg (1112 rows), Bremen (607), Oldenburg (240), Lauenburg (17), Brunswick-Lüneburg cluster, Hesse-Cassel and Osnabrück all untouched. |

---

Per-source access notes, quirks and known issues: `docs/SOURCES.md`. How to add a new harvester: `docs/HARVEST_GUIDE.md`.
