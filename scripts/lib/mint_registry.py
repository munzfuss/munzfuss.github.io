"""Unified mint-canonicalisation registry — single source of truth.

Catalogues spell the same mint many different ways: «Glückstadt» (German
period spelling), «Gluckstadt» (English-language auction catalogues like
Bruun PDF — no umlaut), «Glikstadt» (legacy V1 seeds, some Hede pages),
plus mojibake variants from iso-8859 → utf-8 round-tripping. This module
holds ONE registry that drives BOTH:

  * Mint-string canonicalisation (output spelling) — used by
    `scripts/lib/v2_seed_writer.py::_canonicalise_mint`. Maps any alias
    to the project-canonical display form per CLAUDE.md i18n policy
    (German period spelling: Kopenhagen / Christiania / Glückstadt /
    Altona / Lübeck etc.).

  * Mint → political entity lookup — used by
    `scripts/lib/v2_entity_classify.py::classify_mint_to_entity`. Maps
    any alias to the issuing-entity tag (must exist in
    `data/i18n/issuing_entities.yml`).

Before this module existed (split between `_MINT_CANONICAL` in
v2_seed_writer + `_MINT_ALIASES` in v2_entity_classify), the two tables
could disagree on which alias forms were recognised. Concretely the
ASCII alias `gluckstadt` was in `_MINT_CANONICAL` (so the output got
proper «Glückstadt») but NOT in `_MINT_ALIASES` (so entity lookup
returned None, falling through to a default like `danish_realm`). A
Bruun-parsed Christian IV Glückstadt 1640 Ducat ended up with
`mint: Glückstadt` + `issuing_entity: danish_realm` — internally
inconsistent, broke cross-source merging with the matching ucoin entry
in `royal_holstein.yml`. (2026-05-26 audit found 87 such cases in
project-wide scan of 4812 seed entries.)

Year-aware classification (e.g. Altona pre-1640 = Schauenburg vs
post-1640 = Royal Holstein) is NOT modelled here — this registry gives
the LATE / project-default mapping. Source-specific builders that have
year-aware logic (NumisMaster classifies by issuer-name, not mint) may
override the mint-based default with their own classifier; this is by
design.

Adding a new mint — 5 steps:
  1. Pick a canonical key (ASCII, hyphen-free, lower-case).
  2. Set `aliases` including BOTH ASCII and Unicode spellings every
     parser might produce + period name + modern name + mojibake
     variant. ALL must be lower-case.
  3. Set `display` to the project-canonical form per CLAUDE.md i18n.
  4. Set `entity` to the mint-driven primary entity (None for foreign
     / out-of-scope mints — caller routes to `_unclassified`).
  5. Add a one-line comment with the historical period the entity tag
     reflects (when ambiguity exists).
"""
from __future__ import annotations

import re

# First year whose Norwegian coins belong to the Kingdom of Norway rather
# than to Norway under the Danish crown (`danish_norway`). Kiel 14 Jan 1814
# ends the Danish crown in Norway; no Norwegian coin is dated 1814 or 1815,
# the first is the 1816 Skilling (curator 2026-10-19: cutoff 1815).
NORWAY_FROM_YEAR = 1815


# Per-canonical-key registry entry.
#   - aliases: set of LOWERCASE alternate spellings the parsers actually
#              produce. Verified against the seed inventory + cache JSON.
#   - display: project-canonical display form (CLAUDE.md §2a German
#              period spelling for German lands; Danish/Latin period
#              form for Danish-Norwegian lands when distinct).
#   - entity: political-entity tag (must exist in issuing_entities.yml).
#              `None` means «foreign / out-of-scope» — caller routes to
#              `_unclassified`.
_MINT_REGISTRY: dict[str, dict] = {
    # ──────────────────────────── Danish realm ─────────────────────────
    "kopenhagen": {
        # Copenhagen aka København aka Kjøbenhavn (pre-1948 Danish)
        # aka Hafnia (Latin — Christian IV legends). Includes the U+FFFD
        # mojibake form «k�benhavn» (iso-8859 → utf-8 round-trip, distinct
        # from the «?»-mojibake «k?benhavn»), the «Kbh.» abbreviation, and
        # the OCR/typo variants surveyed in the seed inventory (all map to
        # the one canonical «Kopenhagen»). Also «Royal Danish Mint» (Den
        # Kongelige Mønt) — Numista's mint name for the Copenhagen royal
        # mint; the API field reads «Royal Danish Mint», which the seed
        # writer's « Mint»-strip reduces to «Royal Danish» before this
        # lookup, so both forms are listed (mint_text on the page:
        # «Royal Danish Mint (Den Kongelige Mønt), Copenhagen, Denmark»).
        "aliases": {
            "kopenhagen", "copenhagen", "københavn", "kobenhavn",
            "kjøbenhavn", "kjobenhavn", "k?benhavn", "k�benhavn",
            "hafnia", "kbh", "kbh.",
            # Latin city name on the coin: Galster 57B «HAFNENS» (danskmoent
            # fr_f1g57: «med tysk (57A) og latinsk (57B) bynavn»); KMM writes
            # it as the place (2026-10-19).
            "hafnens", "hafnensis",
            "royal danish", "royal danish mint",
            # OCR/typo variants (low-count, from seed survey 2026-06-09)
            "københavb", "københanv", "københavhn", "københavnh",
            "københavbn", "købehavn", "københavn.",
        },
        "display": "Kopenhagen",
        "entity": "danish_realm",
    },
    "frederiksborg": {
        "aliases": {"frederiksborg"},
        "display": "Frederiksborg",
        "entity": "danish_realm",
    },
    "roskilde": {
        "aliases": {"roskilde"},
        "display": "Roskilde",
        "entity": "danish_realm",
    },
    "ribe": {
        "aliases": {"ribe"},
        "display": "Ribe",
        "entity": "danish_realm",
        "year_overrides": [
            # The town's own witten of the 1370s («CIVITAS REGNI – MONETA
            # RIPENS», a «byudmøntning», Märcher 2018 s. 371) names no king
            # (curator 2026-11-03). year < 1397 → ribe_medieval; the crown's
            # Ribe coinage resumes after Margrethe's 1396 reform.
            {"year_to": 1397, "entity": "ribe_medieval"},
        ],
    },
    "aarhus": {
        "aliases": {"aarhus", "århus", "?rhus"},
        "display": "Århus",
        "entity": "danish_realm",
    },
    "malmoe": {
        # Danish until Treaty of Roskilde 1658, then Swedish.
        # Project anchors as Danish-era (medieval coinage subject).
        # «mamø» — KMM 131360 (curator 2026-10-19).
        "aliases": {"malmö", "malmø", "malmo", "malmoe", "malm?", "mamø"},
        "display": "Malmø",
        "entity": "danish_realm",
    },
    "helsingor": {
        # Elsinore (English), Elseneur (French — old auction catalogues).
        "aliases": {
            "helsingør", "helsingor", "helsingoer", "helsing?r",
            "elsinore", "elseneur",
        },
        "display": "Helsingør",
        "entity": "danish_realm",
    },
    "visby": {
        # Medieval Danish Gotland (then Swedish 1645+). KMM records name the
        # island («Gotland») for the Visby mint (curator 2026-10-18).
        # «gulland» — KMM 139301, Danish name of Gotland (2026-10-19).
        "aliases": {"visby", "gotland", "gulland"},
        "display": "Visby",
        # Gotlandic coin («gullandsk mønt»), its own reckoning — not on the
        # Denmark page (curator 2026-11-02; docs/research/gotland_gote.md
        # §7a-7b). The one Danish coin with mint Visby, Galster 141 (Hans'
        # korshvid of the Danish type), is pulled back to danish_realm in
        # merge_decisions/_cross_entity.yml.
        "entity": "gotland",
    },
    "landskrona": {
        # Danish until 1658, then Swedish.
        # «landskrone» — Galster f1g-65 (2026-10-19).
        "aliases": {"landskrona", "landskrone"},
        "display": "Landskrona",
        "entity": "danish_realm",
    },
    "stockholm": {
        # Swedish mint, Stockholm mark — always `sweden` (out of scope, renders
        # on no page). The Kalmar-Union kings (Christian I 1457-1467, Hans
        # 1497-1501) struck Ørtug here on the Swedish standard, which is not
        # compatible with the Danish one (curator 2026-10-15; docs/SOURCES.md
        # §13.16 amendment; docs/research/hans_silver_1481_1513.md §10.5). The
        # former «pre-1523 → danish_realm» rule (2026-09-11) is withdrawn. A
        # union issue on the DANISH standard (e.g. Christian II's Stockholm
        # Klippinge, if harvested) is a per-case curator call, routed by a
        # `_cross_entity.yml` issuing_entity override. «stokholm» is a KMM typo.
        "aliases": {"stockholm", "stokholm"},
        "display": "Stockholm",
        "entity": "sweden",
    },
    "avesta": {
        # Avesta — Swedish copper mint (plate money); same rule as Stockholm.
        # Bruun Part III lot 12202 «… Avesta Mint» (2026-11-07: the Bruun seed
        # builder now takes the printed mint, so an unregistered Avesta would
        # have fallen back to danish_realm).
        "aliases": {"avesta"},
        "display": "Avesta",
        "entity": "sweden",
    },
    "sala": {
        # Sala — Swedish silver-mine mint; same rule as Stockholm. Bruun Part
        # III lot 12165 «Stockholm & Sala Mint».
        "aliases": {"sala"},
        "display": "Sala",
        "entity": "sweden",
    },
    "vesteras": {
        # Västerås — Swedish mint; same rule as Stockholm.
        "aliases": {"vesteras", "västerås", "vasteras"},
        "display": "Vesterås",
        "entity": "sweden",
    },
    "aabo": {
        # Åbo (Turku), Finland under the Swedish crown — Swedish standard, same
        # rule as Stockholm (Erik VII Galster 200-202, Christoffer III 207).
        "aliases": {"åbo", "aabo", "abo", "turku"},
        "display": "Åbo",
        "entity": "sweden",
    },
    "lund": {
        "aliases": {"lund"},
        "display": "Lund",
        "entity": "danish_realm",
    },
    "tranquebar": {
        # Danish India (Tranquebar / Trankebar). Out of the project's scope —
        # entity `danish_india` renders on no page (curator 2026-10-19).
        "aliases": {"tranquebar", "trankebar", "trankebar tranquebar"},
        "display": "Tranquebar",
        "entity": "danish_india",
    },
    "ronneby": {
        # Danish until 1658. Frederik I's Søsling 1525-1526 (Galster f1g-67,
        # KMM ×11); KMM also writes «Rønneby» and «Romeby» (2026-10-19).
        "aliases": {"ronneby", "rønneby", "romeby"},
        "display": "Ronneby",
        "entity": "danish_realm",
    },
    "christiansstad": {
        # Christianstad in Skåne — Christian V's mint during the Scanian War
        # (Hede c5h135 «Christiansstad»); the name was lost by the Hede seed
        # until 2026-10-19.
        "aliases": {"christiansstad", "christianstad", "kristianstad"},
        "display": "Christiansstad",
        "entity": "danish_realm",
    },
    "serridslev": {
        # Frederik I's field mint of 1523 — KMM 46705 «Lejrskilling» (2026-10-19).
        "aliases": {"serridslev"},
        "display": "Serridslev",
        "entity": "danish_realm",
    },
    "naestved": {
        # Medieval Danish mint (Erik VII; Numista 348708, KMM «Næstved?»).
        "aliases": {"næstved", "naestved"},
        "display": "Næstved",
        "entity": "danish_realm",
    },
    "randers": {
        # Medieval Danish mint (Erik VII's Kobbersterling, Galster 15).
        "aliases": {"randers"},
        "display": "Randers",
        "entity": "danish_realm",
    },
    "gurre": {
        # Erik VII's mint at Gurre castle (Gros, Galster 16; Hauberg 1886
        # s. 178: «Gurre Slot, hvortil Myntstedet i Sjælland blev henflyttet»).
        "aliases": {"gurre"},
        "display": "Gurre",
        "entity": "danish_realm",
    },
    "odense": {
        # Medieval Danish mint (Erik VII; Numista 476049, KMM 589138).
        "aliases": {"odense"},
        "display": "Odense",
        "entity": "danish_realm",
    },
    "aalborg": {
        # Aalborg / Ålborg — Danish royal mint. In-scope Hans / Christian II
        # coinage 1481-1525 (22 KMM / Numista types) classifies danish_realm
        # via nation; the mint entry keeps mint-driven classification aligned.
        # «alborg» — KMM ×3 (2026-10-19).
        "aliases": {"aalborg", "ålborg", "?lborg", "alborg"},
        "display": "Aalborg",
        "entity": "danish_realm",
    },

    # ────────────────────────── Royal Holstein ─────────────────────────
    "altona": {
        # Pre-1640 Altona under Holstein-Pinneberg (House of Schaumburg
        # rule, Adolf XIII / Ernst III / Otto V). Otto V died childless
        # 1640 — House of Schaumburg extinct; Holstein-Pinneberg merged
        # with the Duchy of Holstein under Christian IV's Royal-Danish
        # administration (Holstein-Glückstadt portion). Per Wikipedia
        # EN «Altona, Hamburg»: «In 1640, Altona was part of Holstein-
        # Glückstadt.» Cross-check Wikipedia EN «House of Schauenburg»:
        # «After the death in 1640 of Count Otto V without children,
        # the House of Schaumburg became extinct. The County of Holstein-
        # Pinneberg was merged with the Duchy of Holstein.»
        # See `docs/research/mint_year_transitions.md` for full sources.
        # «altoona» — NGC's own misspelling on cuid 1065412 (Frederik VI
        # Rigsdaler Species 1826, KM PnFA53). Altona was the royal Holstein
        # mint in 1826; there is no European mint named Altoona.
        "aliases": {"altona", "altoona"},
        "display": "Altona",
        "entity": "royal_holstein",  # default = post-1640
        "year_overrides": [
            # Exclusive cutoff per 2026-05-26 user direction:
            # year < 1640 → Schauenburg-Pinneberg; year ≥ 1640 →
            # default Royal Holstein.
            {"year_to": 1640, "entity": "schauenburg_pinneberg"},
        ],
    },
    "glueckstadt": {
        # Christian IV founded the Glückstadt mint 1640. ASCII form
        # «gluckstadt» comes from Bruun PDF; «glikstadt» from some
        # legacy V1 seeds. WAS the bug source — ASCII form previously
        # missing from this alias set caused 18+ Bruun-Glückstadt
        # entries to misclassify as `danish_realm`.
        "aliases": {
            "glückstadt", "glueckstadt", "gluckstadt", "glikstadt",
            "gl?ckstadt",
            # KMM's ES surface drops the final «t» on 15 records (e.g.
            # kmk-266489, Christian IV «2 skilling lybsk» 1619-1622). Its OWN
            # web rådata for the same object writes «Danmark - Glückstadt».
            "glückstad", "glueckstad", "gluckstad",
        },
        "display": "Glückstadt",
        "entity": "royal_holstein",
    },
    "poppenbuettel": {
        # «poppelbüttel» — NGC, cuid 1050293: «1786 date struck at
        # Poppelbüttel, others struck at Altona» (KM 640.1, Christian VII
        # Speciedaler). Hede c7h42 records the same mint pair for the reign,
        # spelled «Altona og Poppenbüttel», and notes that the 1788 issue was
        # struck at Poppenbüttel under D. C. L.
        "aliases": {"poppenbüttel", "poppenbuettel", "poppenbuttel",
                    "poppelbüttel", "poppelbuettel"},
        "display": "Poppenbüttel",
        "entity": "royal_holstein",
    },
    "husum": {
        # Royal Schleswig portion (Danish king's direct rule).
        "aliases": {"husum"},
        "display": "Husum",
        "entity": "royal_slesvig",
    },
    "haderslev": {
        # Hadersleben (German) — pre-1660 split crown; project follows
        # V1 author's tagging convention (royal_holstein default).
        "aliases": {"haderslev", "hadersleben"},
        "display": "Haderslev",
        "entity": "royal_slesvig",
    },
    "flensburg": {
        # Flensborg (Danish) — Royal-Danish-Schleswig pre-1864.
        # «fensborg» — KMM 156108, a dropped «l» (2026-10-19).
        "aliases": {"flensburg", "flensborg", "fensborg"},
        "display": "Flensburg",
        "entity": "royal_slesvig",
        "year_overrides": [
            # The town's own 14th-century coinage («moneta holsacie», under
            # the Sønderjylland dukes and the Holstein counts) is not the
            # king's share of Schleswig (curator 2026-11-02). year < 1448 →
            # flensborg_medieval; the Hede Blaffert from 1448 stays royal.
            {"year_to": 1448, "entity": "flensborg_medieval"},
        ],
    },
    "rendsburg": {
        # Rendsborg (Danish).
        # «rensborg» / «rensburg» — KMM ×3, a dropped «d» (2026-10-19).
        "aliases": {"rendsburg", "rendsborg", "rensborg", "rensburg"},
        "display": "Rendsburg",
        "entity": "royal_holstein",
    },
    "rethwisch": {
        # Rethwisch was a Holstein-Plön mint until the Plön line died out in
        # 1761, when castle + mint passed to the Danish crown by treaty; it then
        # ran as a BRANCH of the Copenhagen mint 1769-70 (Christian VII
        # Speciedaler). So the flat `royal_holstein` default reflects only the
        # POST-1761 crown coinage; the 1761 Plön issue (Friedrich Karl) seeds by
        # ITS issuer → norburg_plon_duchy (NGC / NumisMaster by their Plön
        # section; Numista by `build_numista_seed._ISSUER_OVER_MINT` since
        # 2026-11-24 — before that N#41864 landed in royal_holstein by this
        # mint).
        # (Corrected 2026-07-08 — was wrongly «royal Holstein after 1640».)
        # Source: de.wikipedia.org/wiki/Münze_zu_Rethwisch.
        # Spelling variants across sources, all for the SAME 1769 Christian
        # VII Speciedaler series: Hede's own pages write «Rethwitsch» (c7h6,
        # c7h7, c7h9, c7h10 — «1 Speciedaler, Rethwitsch», 1768/1769, with the
        # literature entry «Chr. VII's Rethwisch specier»); NGC prints
        # «Retwisch» (cuid 1050695, KM 607, 1769) and «Petwisch» (cuid
        # 1060178, KM 606, ½ Speciedaler 1769). «rethwitsch» was already
        # handled inside build_hede_denmark_seed.py's own name table; here it
        # applies to every source rather than to the Hede builder alone.
        "aliases": {"rethwisch", "rethwitsch", "retwisch", "petwisch"},
        "display": "Rethwisch",
        "entity": "royal_holstein",
    },

    # ───────────────────────── Gottorp duchy ───────────────────────────
    "schleswig": {
        # Schleswig city was primarily Gottorp through the period — but the
        # Gottorp duchy did not exist until the Rendsburg partition of
        # 19 August 1544 (Adolf I's share). Pre-1544 issues struck here are
        # the undivided king-duke SCHLESWIG line (Frederik I, Christian III),
        # Schleswig being a Danish-crown fief → royal_slesvig. This SUPERSEDES
        # the 2026-07-16 cross-entity legend call that kept the pre-1544
        # Goldgulden in gottorp_duchy (curator direction 2026-08-26, option A).
        "aliases": {"schleswig"},
        "display": "Schleswig",
        "entity": "gottorp_duchy",  # default = post-1544 sovereign duchy
        "year_overrides": [
            # Exclusive cutoff per 2026-05-26 convention: year < 1544 →
            # royal_slesvig (undivided Schleswig line); year ≥ 1544 →
            # default gottorp_duchy.
            {"year_to": 1544, "entity": "royal_slesvig"},
        ],
    },
    "gottorp": {
        # Same pre-1544 rule as Schleswig-town: the Gottorp mint's pre-partition
        # coinage is the king-duke Schleswig line, not the (not-yet-existing)
        # sovereign Gottorp duchy.
        "aliases": {"gottorp"},
        "display": "Gottorp",
        "entity": "gottorp_duchy",  # default = post-1544 sovereign duchy
        "year_overrides": [
            {"year_to": 1544, "entity": "royal_slesvig"},
        ],
    },
    "toenning": {
        "aliases": {"tönning", "toenning", "tonning", "t?nning"},
        "display": "Tönning",
        "entity": "gottorp_duchy",
    },
    "kiel": {
        "aliases": {"kiel"},
        "display": "Kiel",
        "entity": "gottorp_duchy",
    },
    "steinbeck": {
        # Steinbeck (Steinbek nr. Reinbek) — Johann Adolf von Holstein-Gottorp's
        # ducal mint (Reichstaler 1606-07, MP/IG). Territory = Gottorp. Johann
        # Adolf was ALSO administrator of the Bishopric of Lübeck (1586-1607),
        # so his 1606 «Lübeck (Bishopric)» issue struck here seeds to
        # fuerstbisthum_luebeck by its ISSUER annotation — the mint entity is a
        # Gottorp-territory fallback, not the issuer of every Steinbeck coin.
        "aliases": {"steinbeck", "steinbek"},
        "display": "Steinbeck",
        "entity": "gottorp_duchy",
    },

    # ───────────────────────── Danish-Norway ───────────────────────────
    "christiania": {
        # Christiania pre-1924, Oslo post-1925. Project window ends 1914
        # so canonical = Christiania.
        # «cristiania» (Bruun 9541), «christinia» (KMM 334207), «christania»
        # (KMM 705760) — misspellings (curator 2026-10-19).
        "aliases": {"christiania", "kristiania", "oslo",
                    "cristiania", "christinia", "christania"},
        "display": "Christiania",
        "entity": "danish_norway",
    },
    "kongsberg": {
        # Norge silver mint. «Konsberg» = legacy spelling.
        # «kongberg» — NGC, cuid 1068824: «Struck at Copenhagen, Altona and
        # Kongberg». «kongsborg» — KMM, 126 records (e.g. kmk-351768, Frederik
        # V 24 Skilling 1747-48); KMM writes «Danmark - Kongsberg» correctly on
        # 443 others, so the country label is its own convention for the realm
        # and the odd spelling is the same mint. Hede's Frederik V index
        # confirms the type: «N2AB | 24 Skilling | Sølv | 1746-1765 |
        # Kongsberg», while the Danish 24 Skilling (Hede 34/35, København)
        # starts only in 1750.
        # «konsvang» — KMM 349806, «2 skilling», Frederik 5, 1764, «H: 3B» =
        # Hede Norge Frederik V 3, «2 Skilling, Kongsberg» (curator 2026-10-19).
        "aliases": {"kongsberg", "konsberg", "kongberg", "kongsborg", "konsvang"},
        "display": "Kongsberg",
        "entity": "danish_norway",
        # Norway left the Danish crown by the Treaty of Kiel (14 January
        # 1814); its first coins after that are dated 1816 (1 Skilling
        # Carl XIII, KM 284, Kongsberg). Kongsberg was the only mint
        # operating in Norway after 1814, so from 1815 its coins belong to
        # the Kingdom of Norway (curator 2026-10-19). The Danish-king guard
        # lives in `norway_split_entity`, applied by the seed writer.
        "year_overrides": [
            {"year_from": NORWAY_FROM_YEAR, "entity": "norway"},
        ],
    },
    "bergen": {
        "aliases": {"bergen"},
        "display": "Bergen",
        "entity": "danish_norway",
    },
    "gimsoe": {
        # Gimsø / Gimsøy — the Christian III Norwegian mint (1545-46). Bruun
        # writes «Gimsøy Mint»; the trailing «-y» form was missing here.
        "aliases": {"gimsø", "gimsoe", "gimsøy", "gims?"},
        "display": "Gimsø",
        "entity": "danish_norway",
    },
    "nidaros": {
        # Trondheim (modern) — period name «Nidaros» preserved in
        # Bruun + Galster catalogues for medieval coinage.
        # «Trondhjem» is the Danish spelling KMM uses («Trondhjem (Nidaros)»);
        # without it the writer read the bracket as the town (2026-10-06).
        # «niduras» — KMM 317773 «Niduras?» (2026-10-19).
        "aliases": {"nidaros", "trondheim", "trondhjem", "niduras"},
        "display": "Nidaros",
        "entity": "danish_norway",
    },
    "hamar": {
        # Christian II's Norwegian coinage 1531-1532 (Galster c2g-172 «1 Mark»,
        # «Hamar»; KMM 684215 Klipping søsling 1531-1532). Curator 2026-10-19.
        "aliases": {"hamar"},
        "display": "Hamar",
        "entity": "danish_norway",
    },

    # ────────── Grafschaft Schaumburg (Niedersachsen / Lower Saxon side) ──
    # The Schauenburg dynasty's ancestral Lower-Saxon county (Landkreis
    # Schaumburg) struck in the Niedersächsisch 36-Mariengroschen tradition;
    # its mints route to grafschaft_schaumburg. The Holstein side (Altona,
    # Pinneberg) routes to schauenburg_pinneberg. (Refactor 2026-06-10:
    # the holstein_schauenburg_county umbrella was split into these two.)
    "oldendorf": {
        "aliases": {"oldendorf"},
        "display": "Oldendorf",
        "entity": "grafschaft_schaumburg",
    },
    "rinteln": {
        "aliases": {"rinteln"},
        "display": "Rinteln",
        "entity": "grafschaft_schaumburg",
    },
    "stadthagen": {
        "aliases": {"stadthagen"},
        "display": "Stadthagen",
        "entity": "grafschaft_schaumburg",
    },
    "bueckeburg": {
        "aliases": {"bückeburg", "bueckeburg", "buckeburg", "b?ckeburg"},
        "display": "Bückeburg",
        "entity": "grafschaft_schaumburg",
    },

    # ───────────────────────── Hanseatic ───────────────────────────────
    "hamburg": {
        # NOTE: a BARE «Hamburg» does not survive `_canonicalise_mint` — the
        # seed writer lists it in `_MINT_COUNTRY_PREFIXES`, so the region half
        # of ucoin's «Hamburg, Altona» is stripped. KMM's Danish exonym
        # «Hamborg» (19 records, e.g. kmk-405179, a Hulpenning whose own
        # description names the nettle-leaf arms, labelled «Tyskland -
        # Hamborg») is deliberately NOT aliased here: it would resolve to a
        # mint while the German spelling of the same city resolves to nothing.
        # Whether a bare Hamburg should be a mint is a curator question, not a
        # spelling one — see the 2026-08-21 mint-fidelity pass.
        "aliases": {"hamburg"},
        "display": "Hamburg",
        "entity": "hanseatic_hamburg",
    },
    "lubeck": {
        "aliases": {"lübeck", "luebeck", "lubeck", "l?beck"},
        "display": "Lübeck",
        "entity": "hanseatic_lubeck",
    },

    # ───────────────────── Fürstbistum Lübeck ──────────────────────────
    "eutin": {
        "aliases": {"eutin"},
        "display": "Eutin",
        "entity": "fuerstbisthum_luebeck",
    },
    "kaltenhof": {
        "aliases": {"kaltenhof"},
        "display": "Kaltenhof",
        "entity": "fuerstbisthum_luebeck",
    },

    # ─────────────────── Erzbistum Bremen-Verden ───────────────────────
    "bremervoerde": {
        "aliases": {"bremervörde", "bremervoerde", "bremervorde", "bremerv?rde"},
        "display": "Bremervörde",
        "entity": "erzbisthum_bremen_verden",
    },
    "stade": {
        "aliases": {"stade"},
        "display": "Stade",
        "entity": "erzbisthum_bremen_verden",
    },

    # ─────────────── Landgrafschaft Hessen-Kassel ──────────────────────
    "kassel": {
        "aliases": {"kassel", "cassel"},
        "display": "Kassel",
        "entity": "landgrafschaft_hessen_kassel",
    },

    # ────────────── Herzogtum Braunschweig-Lüneburg ────────────────────
    # Wolfenbüttel = the ducal residence/mint; a Christian IV «Gutergros»
    # 1627 struck there (his Thirty Years' War Lower Saxon Circle command)
    # is catalogued by KMM under authority «Danmark» → routed to danish_realm
    # by the nation fallback without this mint rule (kmk-291032).
    "wolfenbüttel": {
        "aliases": {"wolfenbüttel", "wolfenbuttel", "wolffenbüttel", "wolfenb?ttel"},
        "display": "Wolfenbüttel",
        "entity": "herzogtum_braunschweig_lueneburg",
    },

    # ─────────────────────── Rantzau county ────────────────────────────
    "barmstedt": {
        "aliases": {"barmstedt"},
        "display": "Barmstedt",
        "entity": "rantzau_county",
    },
    "rantzau": {
        "aliases": {"rantzau"},
        "display": "Rantzau",
        "entity": "rantzau_county",
    },

    # ──────────────────── Sønderborg / Nørborg-Plön ────────────────────
    "sonderburg": {
        "aliases": {
            "sønderborg", "sonderburg", "soenderborg", "sønderburg",
            "s?nderborg", "s?nderburg",
        },
        "display": "Sønderborg",
        "entity": "sonderburg_duchy",
    },
    "nordborg": {
        # Nordborg / Nørborg on Als — seat of the Sonderburg-Norburg line,
        # whose possessions passed to Plön. Registered under the same entity as
        # Plön: the KMM specimens name «August af Slesvig-Holsten-Sønderborg-
        # Nordborg» and Frederik Karl, both of that line. Without this entry the
        # place fell through to the royal_holstein bucket.
        "aliases": {"nordborg", "norborg", "nørborg", "norburg", "n?rborg"},
        "display": "Nordborg",
        "entity": "norburg_plon_duchy",
    },
    "reinfeld": {
        # Reinfeld — Johann d.J. von Schleswig-Holstein-Sonderburg's mint
        # (Taler 1622). Reinfeld Abbey lay in the Sonderburg possessions.
        "aliases": {"reinfeld"},
        "display": "Reinfeld",
        "entity": "sonderburg_duchy",
    },
    "ploen": {
        # «Plöen» is the Nationalmuseet's own spelling (KMM `place`), and its
        # absence here sent four Plön coins into the royal_holstein bucket.
        "aliases": {"plön", "plöen", "ploen", "plon", "pl?n"},
        "display": "Plön",
        "entity": "norburg_plon_duchy",
    },

    # ─────────────────────── Grafschaft Oldenburg ──────────────────────
    "jever": {
        # Jever — Anton Günther von Oldenburg held the Lordship of Jever and
        # struck his Taler/Ducat coinage there (1614-1667).
        "aliases": {"jever"},
        "display": "Jever",
        "entity": "grafschaft_oldenburg",
    },

    # ─────────────────────── Hochstift Osnabrück ───────────────────────
    "osnabrueck": {
        # Osnabrück — the Prince-Bishopric's mint (Franz Wilhelm von
        # Wartenberg, Taler Klippe 1633).
        "aliases": {"osnabrück", "osnabrueck", "osnabruck", "osnabr?ck"},
        "display": "Osnabrück",
        "entity": "hochstift_osnabrueck",
    },

    # ──────────── Recognised mints, no routing (curator 2026-10-05) ─────
    # Each of these is a real mint town, attested as a mint by a source
    # independent of ucoin (IKMK / KMM / Numista counts in the comment, or the
    # named source). They are registered so the seed writer RECOGNISES them —
    # it can then tell «HCH (Heinrich Christoph Hille, Zellerfeld)» (mintmaster,
    # then the mint in brackets) from «Altona (FF)» (mint, then mintmaster) —
    # and spells each one way across sources («Cologne» → «Köln»).
    #
    # `entity: None` is deliberate and makes the addition routing-neutral:
    # `classify_mint_to_entity` skips a None-entity mint exactly as it skips an
    # unknown one, so no coin changes entity because of this block. Several of
    # these struck for more than one issuer (Berlin, Hannover, Köln, Münster,
    # Koblenz), so a mint-driven entity would be wrong for some of their coins.
    #
    # NOT registered, on purpose: «Clausthal-Zellerfeld» — the town formed by
    # merging the two in 1924, so as a mint name it is an anachronism covering
    # two mints that worked side by side for different Welf lines; and
    # «Eversburg», which no source attests as a mint. Both still pass through
    # the writer verbatim — unregistered is not dropped.
    "zellerfeld": {
        # IKMK 41, KMM 54, Numista 4.
        "aliases": {"zellerfeld"},
        "display": "Zellerfeld",
        "entity": None,
    },
    "clausthal": {
        # IKMK 28, Numista 10, KMM 7.
        "aliases": {"clausthal"},
        "display": "Clausthal",
        "entity": None,
    },
    "braunschweig": {
        # IKMK 36.
        "aliases": {"braunschweig", "brunswick"},
        "display": "Braunschweig",
        "entity": None,
    },
    "goslar": {
        # KMM 13, IKMK 11, Numista 5.
        "aliases": {"goslar"},
        "display": "Goslar",
        "entity": None,
    },
    "hannover": {
        # IKMK 13, Numista 10.
        "aliases": {"hannover", "hanover"},
        "display": "Hannover",
        "entity": None,
    },
    "berlin": {
        # IKMK 209, Numista 7.
        "aliases": {"berlin"},
        "display": "Berlin",
        "entity": None,
    },
    "bremen": {
        # IKMK 33, Numista 8.
        "aliases": {"bremen"},
        "display": "Bremen",
        "entity": None,
    },
    "celle": {
        # IKMK 5, Numista 2.
        "aliases": {"celle", "zelle"},
        "display": "Celle",
        "entity": None,
    },
    "halberstadt": {
        # IKMK 7.
        "aliases": {"halberstadt"},
        "display": "Halberstadt",
        "entity": None,
    },
    "muenster": {
        # IKMK 5.
        "aliases": {"münster", "muenster", "munster"},
        "display": "Münster",
        "entity": None,
    },
    "koeln": {
        # IKMK 2; Künker lot «Reichstaler 1631, Köln» (Franz Wilhelm von
        # Wartenberg, Osnabrück).
        "aliases": {"köln", "koeln", "koln", "cologne", "cöln"},
        "display": "Köln",
        "entity": None,
    },
    "melle": {
        # Only ucoin in the corpus; Olding (Osnabrück specialist) lists
        # «4 Pfennig 1657 Melle», Franz Wilhelm von Wartenberg.
        "aliases": {"melle"},
        "display": "Melle",
        "entity": None,
    },
    "koblenz": {
        # Only ucoin in the corpus; principal mint of the Electors of Trier
        # from the 15th century (Landeszentrale RLP, «Münzreiches
        # Rheinland-Pfalz», 2012). Karl Joseph of Lorraine was both Bishop
        # of Osnabrück and Elector of Trier.
        "aliases": {"koblenz", "coblenz"},
        "display": "Koblenz",
        "entity": None,
    },

    # ──────────────── Out-of-scope (foreign mints) ─────────────────────
    "mannheim": {
        "aliases": {"mannheim"},
        "display": "Mannheim",
        "entity": None,
    },
}


# ────────────────────────── Derived lookup maps ────────────────────────
# Built once at module import time so consumers do a single dict.get()
# rather than walking the registry each call.

# alias (lower-case) → canonical key
ALIAS_TO_CANON: dict[str, str] = {}
for _canon, _spec in _MINT_REGISTRY.items():
    ALIAS_TO_CANON[_canon] = _canon  # canonical key matches itself
    for _alias in _spec["aliases"]:
        ALIAS_TO_CANON[_alias.lower()] = _canon
    # Display form (lower-case) also routes back to its canon — covers
    # the case where the canonical display string itself is fed in as
    # input (e.g. ucoin re-emits «Glückstadt» which already-canonical).
    ALIAS_TO_CANON[_spec["display"].lower()] = _canon

# canonical key → display string (project-canonical YAML form)
CANON_TO_DISPLAY: dict[str, str] = {
    canon: spec["display"] for canon, spec in _MINT_REGISTRY.items()
}

# canonical key → political entity tag (or None for out-of-scope)
CANON_TO_ENTITY: dict[str, str | None] = {
    canon: spec["entity"] for canon, spec in _MINT_REGISTRY.items()
}

# canonical key → list of year-overrides, each a dict
#   {"year_from": int | None, "year_to": int | None, "entity": str}.
# year_from inclusive, year_to EXCLUSIVE (locked 2026-05-26).
# Missing bound = open-ended on that side. Walk in order;
# first match wins. Mints without overrides have an empty list.
CANON_TO_YEAR_OVERRIDES: dict[str, list[dict]] = {
    canon: (spec.get("year_overrides") or [])
    for canon, spec in _MINT_REGISTRY.items()
}


# ─────────────────────── Crown-owned mints (render layer) ──────────────
# Single source of truth for build.py `_derive_issuing_entity` — the render-
# time realm widening of Danish-crown coinage. A mint is «crown-owned» when the
# Danish crown owned it and struck REALM coinage there: Kopenhagen (Denmark),
# Kongsberg (Norway), and the royal-Holstein mints (Altona / Glückstadt from
# 1617/1640; Husum / Haderslev / Flensburg / Rendsburg royal-Schleswig;
# Poppenbüttel by Altona; Rethwisch a Copenhagen branch 1769-70). This is a
# DIFFERENT concept from a mint's territory `entity` (used at SEED time to
# classify a coin BY its mint) — hence an explicit crown set rather than
# «every royal_holstein mint». build.py scopes the widening to
# `issuing_entity == danish_realm`, so commission strikes of OTHER issuers
# (Plön / Lübeck-bishopric / Lauenburg) struck at a crown mint are NOT widened
# — they keep their commissioning entity. Derived maps below key on the
# project-canonical DISPLAY form (mint fields are canonicalised to it).
_CROWN_OWNED: frozenset[str] = frozenset({
    "kopenhagen", "kongsberg",
    "altona", "glueckstadt", "poppenbuettel", "husum",
    "haderslev", "flensburg", "rendsburg", "rethwisch",
})

# display form → realm entity (for a crown coin struck there)
CROWN_MINT_REALM: dict[str, str] = {
    _MINT_REGISTRY[c]["display"]: _MINT_REGISTRY[c]["entity"] for c in _CROWN_OWNED
}
# The duchy subset — the gate: widening only fires when a crown coin is struck
# at one of these, i.e. at a crown mint lying in the duchies rather than in the
# kingdom proper. Both duchies count. It was named HOLSTEIN_CROWN_MINTS and
# keyed on `royal_holstein` alone while that entity stood for the king's share
# of BOTH duchies; splitting `royal_slesvig` out of it would silently have
# dropped Flensburg, Husum and Haderslev from the gate and stopped their coins
# widening onto the Schleswig-Holstein page.
_DUCHY_REALMS: frozenset[str] = frozenset({"royal_holstein", "royal_slesvig"})
DUCHY_CROWN_MINTS: frozenset[str] = frozenset(
    _MINT_REGISTRY[c]["display"] for c in _CROWN_OWNED
    if _MINT_REGISTRY[c]["entity"] in _DUCHY_REALMS
)
# Back-compat alias for the former name.
HOLSTEIN_CROWN_MINTS = DUCHY_CROWN_MINTS


def entity_for_canon_year(canon: str, year: int | None) -> str | None:
    """Resolve canonical mint key + optional year → entity tag.

    When `year is None` OR the mint has no year_overrides OR no override
    matches the given year, return the registry's default entity for
    that canon. Otherwise return the matching override's entity.

    Match rule per override:
      year_from inclusive, year_to EXCLUSIVE.
      year_from=None → -∞ (open lower bound).
      year_to=None   → +∞ (open upper bound).
    """
    if canon not in CANON_TO_ENTITY:
        return None
    default = CANON_TO_ENTITY[canon]
    if year is None:
        return default
    overrides = CANON_TO_YEAR_OVERRIDES.get(canon) or []
    for ov in overrides:
        yf = ov.get("year_from")
        yt = ov.get("year_to")
        if yf is not None and year < yf:
            continue
        if yt is not None and year >= yt:
            continue
        return ov["entity"]
    return default


def strip_mint_suffix(raw: str) -> str:
    """Drop a trailing «Mint» / «mint» descriptor from a mint string.

    Auction meta lines (Bruun catalogue) name the mint as «Christiania
    mint» / «Copenhagen Mint» — capitalisation varies. The word is a
    descriptor, not part of the town name, so it must not survive into
    the `mint` field: leaving it produces two distinct values for one
    town («Christiania» vs «Christiania mint»), which both blocks
    legitimate merges in the cross-source comparator and renders to the
    reader as a two-mint coin.

    Only a trailing standalone word is removed, and never when it is the
    whole string — so a hypothetical mint whose name genuinely ends in
    another word («Kongsberg», «Christiania») is untouched. Case-
    insensitive by design: the earlier case-sensitive form of this rule
    (in `merge_seeds_cross_source._normalise_mints`) missed the
    lowercase «mint» spelling entirely.
    """
    if not isinstance(raw, str):
        return raw
    stripped = re.sub(r"\s+[Mm]int\s*$", "", raw).strip()
    # Never annihilate the value: a bare «Mint» carries no town, but
    # returning "" would silently drop the field. Keep the original.
    return stripped if stripped else raw.strip()


def canon_for_alias(raw: str) -> str | None:
    """Look up the canonical key for an alias. Case-insensitive.
    Returns None when the alias is not registered."""
    if not isinstance(raw, str):
        return None
    return ALIAS_TO_CANON.get(raw.strip().lower())


def display_for_alias(raw: str) -> str | None:
    """Convenience: alias → canonical display form. None when unknown."""
    canon = canon_for_alias(raw)
    return CANON_TO_DISPLAY.get(canon) if canon else None


def entity_for_alias(raw: str) -> str | None:
    """Convenience: alias → political entity tag. None when unknown OR
    when the registered entity is None (out-of-scope mint)."""
    canon = canon_for_alias(raw)
    return CANON_TO_ENTITY.get(canon) if canon else None


# ───────────────────────── Issuer-text → entity registry ───────────────
#
# Parallel to the mint→entity map above. Used by parsers whose primary
# source labels coins by ISSUER STRING rather than mint (Numista does
# this — `issuer.name` / `issuer_text` / `country` field carries the
# emitting jurisdiction, mint is often not catalogued).
#
# Two real-world Numista cache shapes feed this table:
#   * API v3 (`fetch_numista_api.py`):   `issuer: {code, name}`
#   * chrome v1 (older HARVEST_ROUTINE): `issuer_text: <name>`
#   * chrome v2 (newer HARVEST_ROUTINE): `country: <name>`
# Same noun used three ways — registry is keyed by the lowercase string
# (whichever route surfaces it) plus any obvious variants Numista emits.
#
# Coverage (locked 2026-05-27 after full enumeration of 1717 cache files):
#   - All ~22 issuer strings present in cache map to one of 11 V2 entities
#   - One OOS issuer (`Mauritius`) maps to None (out-of-scope by project scope)
#   - One ambiguous issuer (`Schleswig and Holstein, Danish duchies of`)
#     spans 1514-1851 across multiple V2 entities (gottorp_duchy in early
#     period, royal_holstein in king-as-duke period, provisional_govt
#     for 1850-1851 rebels). Returns None here so mint-driven classifier
#     gets first crack via `classify_mint_to_entity`; only when mint is
#     also absent does the caller fall back to `_unclassified`.
#
# When Numista publishes a NEW issuer string the cache will surface a
# `None` from `classify_issuer_to_entity()`. The seed builder logs that
# as an unclassified entry; curator adds the new mapping here.
_ISSUER_REGISTRY: dict[str, str | None] = {
    # ───────────────────────── Denmark / Norway ────────────────────────
    "denmark": "danish_realm",
    "norway": "danish_norway",
    # The town's own 14th-century coinage; Numista's only Flensburg issuer
    # (curator 2026-11-02).
    "city of flensburg (german states)": "flensborg_medieval",

    # API v3 code prefixes (issuer.code values verbatim, lower-case)
    "danemark": "danish_realm",
    "norvege": "danish_norway",

    # ────────────── Schleswig-Holstein duchies ────────────────────────
    "schleswig-holstein-gottorp, duchy of": "gottorp_duchy",
    "duchy of schleswig-holstein-gottorp (german states)": "gottorp_duchy",
    "schleswig_holstein_gottorp_duchy": "gottorp_duchy",  # API code

    "holstein-schaumburg-pinneberg, county of": "schauenburg_pinneberg",
    "county of holstein-schaumburg-pinneberg (german states)": "schauenburg_pinneberg",
    "holstein_schauenburg_county": "schauenburg_pinneberg",  # API code

    "schleswig-holstein-norburg-plön, duchy of": "norburg_plon_duchy",
    "schleswig-holstein-norburg-plon, duchy of": "norburg_plon_duchy",
    "schleswig_holstein_norbourg_plon_duchy": "norburg_plon_duchy",  # API code

    "schleswig-holstein-sonderburg, duchy of": "sonderburg_duchy",
    "schleswig_holstein_sonderburg_duchy": "sonderburg_duchy",  # API code

    # ──────────── Royal Holstein / Glückstadt mint ──────────────────────
    "glückstadt, city of": "royal_holstein",
    "gluckstadt, city of": "royal_holstein",
    "city of glückstadt (denmark)": "royal_holstein",
    "city of gluckstadt (denmark)": "royal_holstein",
    "gluckstadt_city": "royal_holstein",  # API code

    # ───────────────── Fürstbistum Lübeck ───────────────────────────────
    "bishopric of lübeck (german states)": "fuerstbisthum_luebeck",
    "bishopric of lubeck (german states)": "fuerstbisthum_luebeck",

    # ──────────────── Brunswick-Lüneburg cluster ────────────────────────
    "duchy of brunswick (german states)": "herzogtum_braunschweig_lueneburg",
    "duchy of brunswick": "herzogtum_braunschweig_lueneburg",
    "brunswick-lüneburg-celle (german states)": "herzogtum_braunschweig_lueneburg",
    "brunswick-lüneburg-celle": "herzogtum_braunschweig_lueneburg",
    "brunswick-luneburg-celle (german states)": "herzogtum_braunschweig_lueneburg",
    "brunswick-luneburg-celle": "herzogtum_braunschweig_lueneburg",
    "principality of brunswick-grubenhagen (german states)": "herzogtum_braunschweig_lueneburg",
    "principality of brunswick-calenberg (german states)": "herzogtum_braunschweig_lueneburg",

    # ──────────────────────── Oldenburg ─────────────────────────────────
    "county of oldenburg (german states)": "grafschaft_oldenburg",
    "county of oldenburg": "grafschaft_oldenburg",
    # Numista API v3 `issuer.name` form (type 314949, 2026-11-21).
    "oldenburg, county of": "grafschaft_oldenburg",
    "grand duchy of oldenburg (german states)": "grafschaft_oldenburg",

    # ───────────────────── Osnabrück / Bremen-Verden ───────────────────
    "bishopric of osnabrück (german states)": "hochstift_osnabrueck",
    "bishopric of osnabruck (german states)": "hochstift_osnabrueck",
    "archbishopric of bremen (german states)": "erzbisthum_bremen_verden",
    "duchy under swedish possession of bremen-verden (german states)": "erzbisthum_bremen_verden",
    "bremen-verden (swedish)": "erzbisthum_bremen_verden",

    # ─────────── Hanseatic cities, Hesse-Cassel, Calenberg ──────────────
    # Chrome-harvested Numista `country` strings that had no entry, so 618
    # Numista seeds sat in _unclassified (2026-11-07). «City of Bremen» is the
    # town, not the archbishopric (bremen_verden page: «Nicht zu verwechseln
    # mit der Freien Hansestadt Bremen») — its own entity, curator 2026-11-07.
    # The Electorate of Hesse (1803-1866) continues Hesse-Cassel.
    "free hanseatic city of lübeck (german states)": "hanseatic_lubeck",
    "free hanseatic city of lübeck": "hanseatic_lubeck",
    "free hanseatic city of lubeck": "hanseatic_lubeck",
    "lübeck (german states)": "hanseatic_lubeck",
    "german states (lübeck)": "hanseatic_lubeck",
    "lübeck": "hanseatic_lubeck",
    "free hanseatic city of hamburg (german states)": "hanseatic_hamburg",
    "free hanseatic city of hamburg": "hanseatic_hamburg",
    "city of bremen (german states)": "hanseatic_bremen",
    "city of bremen": "hanseatic_bremen",
    "bremen (german states)": "hanseatic_bremen",
    "bremen (city)": "hanseatic_bremen",
    "bremen (free imperial city)": "hanseatic_bremen",
    "germany (bremen)": "hanseatic_bremen",
    "bremen": "hanseatic_bremen",
    "landgraviate of hesse-cassel": "landgrafschaft_hessen_kassel",
    "landgraviate of hesse-cassel (hesse-cassel)": "landgrafschaft_hessen_kassel",
    "landgraviate of hesse-cassel (province of schaumburg-hessen)": "landgrafschaft_hessen_kassel",
    "landgraviate of hesse-cassel (province of upper hesse)": "landgrafschaft_hessen_kassel",
    "electorate of hesse (hesse-cassel)": "landgrafschaft_hessen_kassel",
    "electorate of hesse (province of upper hesse, hesse-cassel)": "landgrafschaft_hessen_kassel",
    "electorate of hesse (province of schaumburg-hessen, hesse-cassel)": "landgrafschaft_hessen_kassel",
    "hesse-cassel": "landgrafschaft_hessen_kassel",
    "brunswick-lüneburg-calenberg (german states)": "herzogtum_braunschweig_lueneburg",
    "brunswick-lüneburg-calenberg": "herzogtum_braunschweig_lueneburg",
    "brunswick-luneburg-calenberg": "herzogtum_braunschweig_lueneburg",

    # ──────────────────── Saxe-Lauenburg ────────────────────────────────
    "duchy of saxe-lauenburg (german states)": "herzogtum_sachsen_lauenburg",

    # ──────────── Danish-ruled Schleswig-Holstein duchies ──────────────
    # Numista's «Schleswig and Holstein, Danish duchies of» (+ German-
    # states-suffix + API-code variants) is the coinage struck by the
    # Danish KING in his capacity as Duke of (his portion of) Schleswig-
    # Holstein — the royal Holstein portion. This is DISTINCT from:
    #   * «Schleswig-Holstein-Gottorp, Duchy of» → gottorp_duchy (the
    #     independent Gottorp dukes' own sovereign coinage, 1544-1773)
    #   * «Holstein-Schaumburg-Pinneberg, County of» → schauenburg
    #     (the Schauenburg comital dynasty)
    # Numista distinguishes all three issuer strings, so this one is
    # unambiguously the royal/Danish line.
    #
    # Maps flat to royal_holstein — NOT year-varying. Control-based
    # classification per the project entity scheme (issuing_entities.yml):
    # Schleswig-Holstein territory under Danish control = royal_holstein,
    # across the whole period. The three historical eras all collapse to
    # royal_holstein in this scheme:
    #   * pre-1544 (joint, senior-duke = royal line): royal_holstein
    #   * 1544-1773 (King's portion alongside sovereign Gottorp): royal_holstein
    #   * post-1773 (Gottorp ceded to DK → unified SH duchy, Altona-struck):
    #     royal_holstein (the deprecated `gesamtstaat` term retired; coins
    #     classify by territorial control, and unified SH = royal Holstein)
    #
    # Twin-evidence (2026-05-27, §CB): every «Danish duchies» coin with a
    # findable same-type V2 twin lands in royal_holstein —
    #   km-82-chr-iv-1640 (2 Schilling Reuterpfennig 1640),
    #   hede-c7h45 (2 Sechsling 1787), hede-c5h121+sieg-137 (4 Marck /
    #   1 Krone 1671), numismaster mb-48 (1 Thaler Christian III 1545),
    #   numismaster mb-62 (1 Pfennig Schüsselpfennig Friedrich II 1559).
    "schleswig and holstein, danish duchies of": "royal_holstein",
    "danish duchies of schleswig and holstein (german states)": "royal_holstein",
    "schleswig_holstein_danish_duchies": "royal_holstein",  # API code

    # ────────────────────── Out-of-scope ────────────────────────────────
    # Project scope is German lands + Danish-Norwegian realm 1514-1914.
    # Mauritius / other tropical / colonial issues are explicitly OOS.
    "mauritius": None,
    "maurice": None,  # API code
}


def classify_issuer_to_entity(issuer: str | None) -> str | None:
    """Map a Numista `issuer` / `issuer_text` / `country` string to a V2
    political entity tag.

    Returns:
      * scalar entity tag when the issuer is registered and not OOS
      * None when:
          - issuer is None / empty
          - issuer is registered as None (ambiguous OR OOS — caller
            distinguishes via `issuer in _ISSUER_REGISTRY`)
          - issuer is unknown (not in registry)

    Case-insensitive. Strips surrounding whitespace.

    The newer chrome_mcp_html shape uses `country` instead of `issuer_text`
    but the strings themselves are identical (e.g. `Norway`, `Denmark`,
    `Duchy of Brunswick (German States)`) — callers can pass either route.
    """
    if not issuer or not isinstance(issuer, str):
        return None
    return _ISSUER_REGISTRY.get(issuer.strip().lower())


def is_known_issuer(issuer: str | None) -> bool:
    """True if the issuer string is in our registry (regardless of whether
    it maps to a real entity or to None/OOS). Distinguishes «known
    ambiguous / OOS» from «unrecognised — needs curator review»."""
    if not issuer or not isinstance(issuer, str):
        return False
    return issuer.strip().lower() in _ISSUER_REGISTRY


# ───────────────────── KMM `nation` → entity classifier ────────────────
#
# The Royal Coin Cabinet Copenhagen (KMM, harvested via api.natmus.dk —
# see docs/KMK_HARVEST.md) labels every coin with a DANISH-LANGUAGE
# `nation` realm string, and only ~27 % carry a `place` (mint). For the
# ~73 % without a mint, `nation` is the fallback entity signal. KMM's
# nation strings are dirty (case / whitespace / a «Tysk, » prefix /
# «?» uncertainty marks / spelling variants): «Danmark» / « Danmark» /
# «danmark» / «Danmark?» / «Tysk, Hamburg» / «Slesvig-Holsten» /
# «Holsten-Gottorp». So we normalise then match ORDERED substring rules
# (specific entities before the Danmark/Norge realm fallback).
#
# This is the nation-string analogue of `classify_issuer_to_entity`
# (which handles Numista's English jurisdiction strings). Builders that
# use it MUST record the lower-confidence provenance — the
# `entity_classified_via` field on Coin — because nation routing is
# coarser than mint routing (e.g. bare «Slesvig-Holsten» could be royal
# OR Gottorp; we default to royal_holstein per the issuer-registry
# convention «Danish duchies of Schleswig and Holstein → royal_holstein»,
# and a mint reading, when present, overrides it).
import re as _re  # noqa: E402

_NATION_RULES: list[tuple] = [
    # ── Schleswig-Holstein sub-duchies (specific BEFORE the bare
    #    Slesvig/Holsten → royal_holstein catch) ──
    (_re.compile(r"gottorp"), "gottorp_duchy"),
    (_re.compile(r"s[øo]nderb[ou]rg"), "sonderburg_duchy"),
    (_re.compile(r"gl[üu]cksb[ou]rg"), "glucksburg_duchy"),
    (_re.compile(r"\bpl[öo]n\b|ploen"), "norburg_plon_duchy"),
    (_re.compile(r"rantzau"), "rantzau_county"),
    # ── Schleswig / Holstein under the Danish crown (king-as-duke
    #    default; flat to royal_holstein per the issuer-registry
    #    convention). Gottorp/Sønderborg/Plön/Glücksborg already won above. ──
    (_re.compile(r"slesvig|holsten|holstein"), "royal_holstein"),
    # ── Hanseatic + German territories ──
    (_re.compile(r"hamburg"), "hanseatic_hamburg"),
    (_re.compile(r"l[üu]neburg|lueneburg|brunswick|braunschweig"),
     "herzogtum_braunschweig_lueneburg"),
    (_re.compile(r"l[üu]beck|luebeck"), "hanseatic_lubeck"),
    (_re.compile(r"bremen|verden"), "erzbisthum_bremen_verden"),
    (_re.compile(r"oldenburg"), "grafschaft_oldenburg"),
    (_re.compile(r"lauenburg"), "herzogtum_sachsen_lauenburg"),
    (_re.compile(r"osnabr[üu]ck|osnabruck"), "hochstift_osnabrueck"),
    (_re.compile(r"hessen|hesse|kassel|cassel"),
     "landgrafschaft_hessen_kassel"),
    # Schauenburg issuer-name fallback → Holstein-Pinneberg by default;
    # the schauenburg_niedersaechsisch_denoms routing rule re-routes the
    # Niedersächsisch (Mariengroschen / Oldendorf-mint) pieces to
    # grafschaft_schaumburg (the holstein_schauenburg_county umbrella was
    # split into these two, 2026-06-10).
    (_re.compile(r"scha[ou]?[ue]nburg|schaumburg"),
     "schauenburg_pinneberg"),
    # ── Danish-Norwegian realm fallback. Danmark BEFORE Norge so
    #    «Danmark-Norge» / «Danmark; Norge» (dual monarchy) anchor to the
    #    realm, while bare «Norge» routes to danish_norway. ──
    (_re.compile(r"danmark"), "danish_realm"),
    (_re.compile(r"\bnorge\b|\bnorway\b"), "danish_norway"),
]


def _normalise_nation(nation: str) -> str:
    """Lower-case, strip, drop a leading «Tysk, » / «Tysk » prefix, and
    strip trailing «?» / «(?)» uncertainty marks. Returns «» on junk."""
    s = nation.strip().lower()
    s = _re.sub(r"^tysk[,\s]+", "", s)        # «Tysk, Hamburg» → «hamburg»
    s = _re.sub(r"\(\?\)|\?+\s*$", "", s).strip()  # «danmark?» → «danmark»
    return s


def classify_nation_to_entity(nation: str | None,
                              year: int | None = None) -> str | None:
    """Map a KMM `nation` realm string → V2 political entity tag, or None.

    Ordered substring match against `_NATION_RULES` after normalising the
    dirty nation string. `year` is accepted for signature parity with
    `classify_mint_to_entity`; its one use is «Norge» from
    `NORWAY_FROM_YEAR` on → `norway` (Kingdom of Norway). Returns None
    for unknown / OOS / generic («Tyskland», «Tysk», ancient/world
    realms) → caller routes to `_unclassified`.

    COARSER than mint classification — callers should prefer
    `classify_mint_to_entity(place)` first and only fall back to this when
    no mint is present, recording `entity_classified_via="nation"`.
    """
    if not nation or not isinstance(nation, str):
        return None
    norm = _normalise_nation(nation)
    if not norm:
        return None
    for rx, entity in _NATION_RULES:
        if rx.search(norm):
            if (entity == "danish_norway" and isinstance(year, int)
                    and year >= NORWAY_FROM_YEAR):
                return "norway"
            return entity
    return None


_DANISH_KING_RE = re.compile(
    r"\b(?:fr[ea]de?ri[ck]+|christian|kristian|chr\.)", re.IGNORECASE)


# Kings of Norway after 1814 — never a ruler of Norway under the Danish crown.
# Numerals are explicit: Håkon V / VI and Karl Knutsson are medieval.
_NORWAY_KING_RE = re.compile(
    r"\b(?:carl|karl)\s*(?:xiii|xiv|xv|13|14|15)\b|\b(?:carl|karl)\s+johan"
    r"|\bos[ck]ar\b|\bh[aå]a?kon\s*(?:vii|7)\b", re.IGNORECASE)


def norway_split_entity(entity, year_first: int | None,
                        year_last: int | None = None,
                        ruler: str | None = None):
    """Split Norwegian coins between `danish_norway` and `norway` by date.

    A coin routed to either Norwegian entity goes to `norway` when it was
    struck from `NORWAY_FROM_YEAR` on, else to `danish_norway`. «Struck from
    1815» is `year_first >= 1815`, or a range that opens in 1814 and runs on
    past it: no Norwegian coin is dated 1814, so such a range is an anchor
    date of a later piece (KMM 471237, the 2 Krone «1814-1914» jubilee coin).

    A coin whose ruler is a Danish king (Frederik / Christian) stays in
    `danish_norway` whatever its date: Norway had no Danish king after 1814,
    so such a record is a dating or attribution problem for the curator, not
    a coin of the Kingdom of Norway (e.g. KMM 148142, «1 Rigsbankdaler,
    Frederik 6, 1834, Kongsberg»).

    An undated coin goes by its ruler: a king of Norway after 1814 (Carl
    XIII-XV / Carl Johan, Oscar I-II, Håkon VII) sends it to `norway`
    (KMM 673472/673473 «Carl 15.», Species, curator 2026-10-19); any other
    undated coin is returned unchanged. So is any other entity or a
    list-form entity.
    """
    if entity not in ("danish_norway", "norway"):
        return entity
    if not isinstance(year_first, int):
        if (entity == "danish_norway" and isinstance(ruler, str)
                and _NORWAY_KING_RE.search(ruler)):
            return "norway"
        return entity
    post = year_first >= NORWAY_FROM_YEAR or (
        year_first == NORWAY_FROM_YEAR - 1
        and isinstance(year_last, int) and year_last >= NORWAY_FROM_YEAR)
    danish_king = bool(ruler and isinstance(ruler, str)
                       and _DANISH_KING_RE.search(ruler))
    return "norway" if post and not danish_king else "danish_norway"


_CHRISTIAN_II_RE = re.compile(r"\bchristian\s*(?:ii|2)\b", re.IGNORECASE)


def christian_ii_entity(entity, year_first, year_last=None, ruler=None):
    """Coinage in the name of Christian II after his deposition (1523) has
    its own issuers (curator 2026-10-19):

      * 1524-1528 and 1534-1536 → `christian_ii_supporters` (Galster
        «Christian 2.s tilhængere»: Søren Norby; «… under Grevens Fejde»);
      * 1531-1532 → `christian_ii_reconquest` (Galster «Christian 2.s
        generobringsforsøg i Norge i 1531-32»).

    Applies only to a Danish / Norwegian routing (scalar or a list of those
    two) whose whole date span lies inside one window; anything else —
    including a range running past 1536 — is returned unchanged.
    """
    ents = entity if isinstance(entity, list) else [entity]
    if not ents or not set(ents) <= {"danish_realm", "danish_norway"}:
        return entity
    if not (isinstance(ruler, str) and _CHRISTIAN_II_RE.search(ruler)):
        return entity
    if not isinstance(year_first, int):
        return entity
    yl = year_last if isinstance(year_last, int) else year_first
    if 1531 <= year_first and yl <= 1532:
        return "christian_ii_reconquest"
    if (1524 <= year_first and yl <= 1528) or (1534 <= year_first and yl <= 1536):
        return "christian_ii_supporters"
    return entity


_NORBY_RE = re.compile(r"\bs[øo]e?ren\s+nord?by\b", re.IGNORECASE)


def norby_gotland_entity(entity, mint=None, ruler=None):
    """Søren Norby's coins at Visby go to `norby_gotland` (curator 2026-10-20),
    his Landskrona skilling of 1525 to `christian_ii_supporters` (2026-12-03).

    Christian II's fief-holder on Gotland 1517-1525 struck at Visby «med eget
    navn og våbenskjold» (danskmoent nordby.htm), not in the king's name. The
    Landskrona skilling (Galster 80) bears his name and arms too, so its ruler
    is Norby; but it was struck in Scania in the rising for Christian II, so
    its issuer is the king's supporters. Only a Danish routing with ruler Søren
    Norby AND one of these two mints moves; his Ronneby søslinge (in Frederik
    I's name) and anything else are returned unchanged. A Visby coin arrives
    here already routed to `gotland` (mint registry), so that routing is
    accepted too.
    """
    if entity not in ("danish_realm", "gotland"):
        return entity
    if not (isinstance(ruler, str) and _NORBY_RE.search(ruler)):
        return entity
    mints = {m.strip().lower() for m in (mint if isinstance(mint, list) else [mint])
             if isinstance(m, str)}
    if "visby" in mints:
        return "norby_gotland"
    if entity == "danish_realm" and mints & {"landskrona", "landskrone"}:
        return "christian_ii_supporters"
    return entity


_ERIK_VII_RE = re.compile(r"^\s*eri[ck]\s+(?:vii|7)\b", re.IGNORECASE)
# Erik af Pommern, King of Denmark 1396-1439 (danskmoent erikpomm.htm); after
# his deposition he held Gotland until 1449.
_ERIK_VII_REIGN_END = 1439


def erik_gotland_entity(entity, ruler=None, year_first=None):
    """Coins of Erik VII struck after he had ceased to be King of Denmark go to
    `erik_gotland`, which the Denmark page does not consume (curator
    2026-10-26: «монети еріка коли він вже не був королем не повинні бути на
    сторінці данії»). Galster 138, the Visby gote «ERIC GOTOR REX», c. 1448
    (danskmoent gotlg138.htm). A coin of his Danish reign, or one whose first
    year is unknown, is returned unchanged. The Visby gote arrives already
    routed to `gotland` (mint registry), so that routing is accepted too.
    """
    if entity not in ("danish_realm", "gotland"):
        return entity
    if not (isinstance(ruler, str) and _ERIK_VII_RE.search(ruler)):
        return entity
    if not isinstance(year_first, int) or year_first <= _ERIK_VII_REIGN_END:
        return entity
    return "erik_gotland"


def is_known_nation(nation: str | None) -> bool:
    """True if the nation string resolves to an in-scope entity."""
    return classify_nation_to_entity(nation) is not None
