#!/usr/bin/env python3
"""build_galster_denmark_seed.py — V2-native Galster seed builder.

Walks parsed Galster page sidecars at `scripts/cache/danskmoent/galster/*.json`
and writes entity-keyed V2 seed yamls directly to
`data/v2/seed/galster/<entity>.yml`.

§AZ Tier 2 (per `docs/research/denmark_pre_1541_source_survey.md`). The
parsed Galster JSON sidecars carry per-page data (ruler, denomination,
year, mint, catalog refs, Bruttovægt + Finhed + Finvægt where attested,
inscription, Litteratur). The 1514-1541 sub-window is the project's
pre-Hede gap (Hede 1971 starts Christian III 1541).

V2-native (per CLAUDE.md «V2 entity-keyed pipeline» — V1 frozen):
output goes directly to `data/v2/seed/galster/<entity>.yml`, NOT through
the V1→V2 `seed_v2_regroup.py` indirection. Each coin's `issuing_entity`
(scalar or list-form) determines its home file via `lib.v2_seed_writer`.

Scope filter: 1514 ≤ year ≤ 1541. Norway sub-pages (norge_*.json) and
Schleswig-Holstein lots are INCLUDED (per §BI «realm» scope).

Run:
    .venv/bin/python scripts/maintenance/build_galster_denmark_seed.py
"""
from __future__ import annotations

import argparse
import functools
import json
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))
from lib.catalog_codes import catalog_from_ref_dict  # noqa: E402
from lib.paths import GALSTER_CACHE  # noqa: E402
from lib.v2_entity_classify import classify_mint_to_entity  # noqa: E402
from lib.v2_seed_writer import write_v2_seed  # noqa: E402
from lib import uncertainty as unc  # noqa: E402

_OVERVIEW_MANIFEST = GALSTER_CACHE / "_overview_cross_refs.json"
_DANSKMOENT_BASE = "https://www.danskmoent.dk"


# Denomination overview pages of danskmoent (curator 2026-11-02): a hollow
# penny («Hulpenning» names the form, not the value) takes its nominal from
# the page that lists it. A type only on «1 Penning» (1penning.htm) is
# «1 Penning»; a type on both «1 Penning» and «Blaffert» (blaflybs.htm, the
# 2-penning hollow coin) keeps «1 Hulpenning» with «(?)», each page's line
# recorded as an alternative. Entries are matched by the coin page they link
# (cache name) or, for an unlinked line, by «Galster N» under the ruler's
# section heading.
_DENOM_PAGES = {"1 Penning": "1penning.htm", "1 Blaffert": "blaflybs.htm"}
_SECTION_VOLUME = {"erikpomm.htm": "epomg", "bajern.htm": "bajg", "hans.htm": "hg",
                   "f1.htm": "f1g", "c1.htm": "c1g", "c2.htm": "c2g", "c3.htm": "c3g"}


def _denomination_listings() -> dict[str, list[tuple[str, str]]]:
    """{value: [(key, line)]}; key is a cache file name or «vol:N»."""
    import html as _html
    out: dict[str, list[tuple[str, str]]] = {}
    for value, page in _DENOM_PAGES.items():
        path = GALSTER_CACHE / page
        if not path.exists():
            continue
        raw = path.read_bytes().decode("cp1252", "replace")
        rows: list[tuple[str, str]] = []
        vol = None
        # one line of the listing per <li> (the ruler heading sits between lists)
        for chunk in re.split(r"(?i)<br\s*/?>|</?p[^>]*>|<li[^>]*>|</?ul[^>]*>", raw):
            sec = re.search(r'(?i)href="?([^" >]+)"?[^>]*>[^<]*\(1[0-9]{3}-1[0-9]{3}\)', chunk)
            if sec and sec.group(1) in _SECTION_VOLUME:
                vol = _SECTION_VOLUME[sec.group(1)]
                continue
            line = re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", chunk))).strip()
            if not line:
                continue
            for href in re.findall(r'(?i)href="?([^" >]+\.htm)', chunk):
                if href not in _SECTION_VOLUME and ("/" in href or href.startswith(("epomg", "gotlg", "bajg"))):
                    rows.append((href.replace("/", "_"), line))
            for n in re.findall(r"Galster (\d+)", line):
                if vol:
                    rows.append((f"{vol}:{n}", line))
        out[value] = rows
    return out


_DENOM_LISTINGS: dict[str, list[tuple[str, str]]] | None = None


def _hollow_penny_nominal(data: dict, nominal: str | None):
    """(nominal, alternatives) for a Galster hollow penny; alternatives is
    [(value, page, line)] when the overview pages disagree."""
    global _DENOM_LISTINGS
    if not (isinstance(nominal, str) and re.search(r"(?i)\bhulpenning", nominal)):
        return nominal, None
    if _DENOM_LISTINGS is None:
        _DENOM_LISTINGS = _denomination_listings()
    keys = {str(data.get("source_file") or ""),
            f"{data.get('ruler_volume')}:{data.get('galster_number')}"}
    hits = [(value, _DENOM_PAGES[value], line)
            for value, rows in _DENOM_LISTINGS.items()
            for key, line in rows if key in keys]
    seen, uniq = set(), []
    for h in hits:
        if h[0] not in seen:
            seen.add(h[0]); uniq.append(h)
    if len(uniq) == 1:
        return uniq[0][0], None
    if len(uniq) > 1:
        return "1 Hulpenning", uniq
    return nominal, None


def _load_overview_cross_refs() -> tuple[dict[str, list[str]], dict[str, str]]:
    """Load `_overview_cross_refs.json` produced by `fetch_galster.py overviews`.

    Returns:
      (cross_refs, overview_titles) where
        cross_refs[coin_path] = [overview_path, ...]
        overview_titles[overview_path] = "1 Nobel" (etc.)

    Both maps are empty if the manifest doesn't exist (older clones
    that haven't run the overviews phase). Builder propagation is
    a no-op in that case.
    """
    if not _OVERVIEW_MANIFEST.exists():
        return {}, {}
    try:
        data = json.loads(_OVERVIEW_MANIFEST.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}, {}
    cross_refs = data.get("cross_refs") or {}
    overviews = data.get("overviews") or []
    titles = {ov.get("path"): ov.get("title", "")
              for ov in overviews if ov.get("path")}
    return cross_refs, titles


YEAR_FROM = 1370
YEAR_TO = 1541
# Lower bound 1370 (curator 2026-10-25): the Lybsk Møntfod reaches back to
# Galster 1, the Ribe hvid of c. 1380 («Fra 1370/80-erne kendes en hvid med
# omskriften MONETA RIPENS (Ribes mønt, Galster 1)», danskmoent ribe.htm).
# The pages of Margrethe I, Erik af Pommern, Christoffer af Bayern and
# Christian I enter with it. Earlier note, kept for the record:
# Lower bound 1481 matches Bruun builder + project Phase-pre-I scope
# anchor (Hans's reign start = 1481). Galster catalogue covers Hans
# 1481-1513 + Christian II 1513-1523 + Frederik I 1523-1533, so the
# previous 1514 floor was over-restrictive and rejected ~9 Hans
# coins (Galster 1-24, Nobel 1496-1502 + Goldgulden 1481-1513
# + Sølvgylden + Hvid varieties). Surface harvest gap: the Hans
# Galster index `/hgalst.htm` is not yet in `fetch_galster.py::INDEX_PAGES`
# so even with this lower YEAR_FROM, Hans pages remain uncached;
# tracked as a separate harvest task.

# Reign-end anchor per ruler — used as fallback year_first/year_last
# for undated («u.år») Galster entries. Keys match `ruler_volume`
# from the per-coin JSON (`hg` Hans / `c2g` Christian II / `f1g`
# Frederik I) or fallback by ruler-name. Per CLAUDE.md §3a:
# undated entries get bare year-range as year_label + set
# `year_verified: false` so the renderer emits `(?)`.
_RULER_REIGN = {
    # The Union kings before Hans (danskmoent m1.htm, erikpomm.htm,
    # bajern.htm: «Margrethe 1. (1375-1412)», «Erik af Pommern (1396-1439)»,
    # «Christoffer af Bajern (1440-1448)»).
    "m1g": (1375, 1412),
    "epomg": (1396, 1439),
    "bajg": (1440, 1448),
    "hg":  (1483, 1513),   # Hans (the Rigsråd 1481-1483 before him; curator 2026-10-20)
    "c2g": (1513, 1523),   # Christian II
    "f1g": (1523, 1533),   # Frederik I
    "c3g": (1534, 1559),   # Christian III (pre-1541 portion only — YEAR_TO=1541 cuts later)
    # Christian I (1448-1481): his undated Gotland gote (gotlg139, gotlg140)
    # sit in the «hg» filename series; dated to his own reign they fall
    # before YEAR_FROM and are not seeded.
    "c1g": (1448, 1481),
    # Søren Norby, «Christian 2.s lensmand (1517-25) på Gotland» (gotlg144,
    # gotlg145): the window the pages give for his undated Visby coins.
    "norby": (1517, 1525),
}
_RULER_NAME_VOLUME = {"Margrethe I": "m1g", "Erik VII": "epomg",
                      "Christoffer III": "bajg",
                      "Hans": "hg", "Christian II": "c2g",
                      "Frederik I": "f1g", "Christian III": "c3g",
                      "Christian I": "c1g", "Søren Norby": "norby"}

# The `c2g` volume holds two unrelated groups under one ruler name. Christian
# II's own coins are of his reign; the Grevens-Fejde issues are struck in his
# NAME by his partisans — Christoffer af Oldenborg in København, Jørgen Kock in
# Malmø, Albrecht 7. of Mecklenburg in Güstrow and København — during the
# Count's Feud, while Christian II himself sat imprisoned at Sønderborg
# («Christian 2. sad stadig som fange paa Sønderborg slot», danskmoent
# /fejde.htm). Anchoring an undated Feud coin to his regnal window puts it a
# decade before it was struck, so these get the Feud window instead. The dated
# Feud pages already carry their own years (1534-1536) and never reach here;
# only the undated ones (Galster 88, 89, 90) do.
_GREVENS_FEJDE_WINDOW = (1534, 1536)

# A coin page whose printed year the sources show to be impossible (curator
# 2026-10-26 marked it «(*)», suspect; 2026-11-02 made it «(!)», erroneous).
# The printed year stays as a year_mark; the seed carries the window the
# curator set from the other datings. Erik VII's Næstved hvid, Galster 2 and 3:
# epomg2.htm / epomg3.htm print «Hvid, ca. 1424, Næstved», while erikpomm.htm
# and hvid.htm date both «ca. 1400» (Galster 1972) and Bruun Part III «1400».
# Stefke 1995 (artikler/stefke.htm) has the Næstved mint only «1403-1412/13
# und 1422/23» (1422/23 = copper sterlings); Märcher 2018 (Denar til daler,
# p. 368) has the hvide «kun i Næstved» and Næstved starting «ca. 1403», and
# p. 380 the Næstved mint closing as Lund opened «omkring 1412-1413».
# Windows 1397-1403 (Galster 3, crozier) and 1403-1405 (Galster 2, cross),
# curator 2026-11-28, as data/v2/attributions/danish_realm.yml.
_NAESTVED_HVID_REASON = {
    "de": "Das Jahr widerspricht der Tätigkeit der Münzstätte.\nDie Münzseite bei [b]danskmoent.dk[/b] gibt [i]«ca. 1424»[/i], die Übersichten derselben Website [i]«ca. 1400»[/i], ebenso der Katalog [b]Bruun[/b].\n[b]Stefke 1995[/b]: die Münzstätte Næstved bestand nur [i]«1403-1412/13 und 1422/23»[/i]; 1422/23 wurden dort nur Kupfersterlinge geprägt.\n[b]Märcher 2018 (Denar til daler, Kap. 6, S. 368)[/b]: Hvide wurden [i]«kun i Næstved»[/i] (dt.: «nur in Næstved») geprägt; nach [b]S. 380[/b] wurde die Münzstätte Næstved geschlossen, als um 1412–1413 die Münzstätte Lund eröffnet wurde.",
    "en": "The year contradicts the period in which the mint worked.\nThe coin page at [b]danskmoent.dk[/b] gives [i]«ca. 1424»[/i], the overviews of the same website [i]«ca. 1400»[/i], as does the [b]Bruun[/b] catalogue.\n[b]Stefke 1995[/b]: the Næstved mint existed only [i]«1403-1412/13 und 1422/23»[/i] (transl.: «1403–1412/13 and 1422/23»); in 1422/23 only copper sterlings were struck there.\n[b]Märcher 2018 (Denar til daler, ch. 6, p. 368)[/b]: hvide were struck [i]«kun i Næstved»[/i] (transl.: «only in Næstved»); according to [b]p. 380[/b] the Næstved mint was closed when the Lund mint opened around 1412–1413.",
    "uk": "Рік суперечить часу роботи монетного двору.\nСторінка монети на [b]danskmoent.dk[/b] подає [i]«ca. 1424»[/i], огляди того самого сайту — [i]«ca. 1400»[/i], так само каталог [b]Bruun[/b].\n[b]Stefke 1995[/b]: монетний двір у Næstved існував лише [i]«1403-1412/13 und 1422/23»[/i] (перекл.: «1403–1412/13 і 1422/23»); у 1422/23 там карбували тільки мідні стерлінги.\n[b]Märcher 2018 (Denar til daler, розд. 6, с. 368)[/b]: гвіди карбували [i]«kun i Næstved»[/i] (перекл.: «лише в Næstved»); за [b]с. 380[/b], двір у Næstved закрили, коли близько 1412–1413 відкрився двір у Lund.",
    "da": "Året strider mod den tid, møntstedet var i drift.\nMøntsiden på [b]danskmoent.dk[/b] angiver [i]«ca. 1424»[/i], samme websteds oversigter [i]«ca. 1400»[/i], ligesom [b]Bruun[/b]-kataloget.\n[b]Stefke 1995[/b]: Næstved mønt fandtes kun [i]«1403-1412/13 und 1422/23»[/i] (overs.: «1403–1412/13 og 1422/23»); i 1422/23 blev der kun slået kobbersterlinge dér.\n[b]Märcher 2018 (Denar til daler, kap. 6, s. 368)[/b]: hvide blev slået [i]«kun i Næstved»[/i]; efter [b]s. 380[/b] blev møntstedet i Næstved lukket, da møntstedet i Lund åbnede omkring 1412–1413.",
}
# A coin whose page names another issuer than the section it is listed in:
# chr/c2g80.htm stands under «Christian 2.s tilhængere» but reads «bagside
# Søren Norbys våben. Slået af Søren Norby». Applied after the catalogue rows
# are folded, because those match on the section's ruler (curator 2026-12-03).
_PAGE_RULERS = {"dk-galster-c2g-80": "Søren Norby"}

_PAGE_YEAR_MARKS = {
    "epomg2.htm": {"years": (1403, 1405), "printed": "1424", "kind": "erroneous", "reason": _NAESTVED_HVID_REASON},
    "epomg3.htm": {"years": (1397, 1403), "printed": "1424", "kind": "erroneous", "reason": _NAESTVED_HVID_REASON},
}


def parse_year_range(year_label: str | None) -> tuple[int | None, int | None]:
    """Extract (year_first, year_last) from a Galster page year_label.

    Examples:
      «1531» → (1531, 1531)
      «1516, 1518» → (1516, 1518)
      «1535-1540» → (1535, 1540)
      «u.år» → (None, None) — caller anchors to reign window
    """
    if not year_label:
        return None, None
    years = [int(m) for m in re.findall(r"\b(1[3-6]\d{2})\b", year_label)]
    if not years:
        return None, None
    return min(years), max(years)


def parse_year_ranges(year_label: str | None) -> list[list[int]]:
    """Parse a Galster page year_label into DISCRETE [start, end] ranges.

    Each comma/semicolon-separated token is a single year «1516» → [1516,
    1516] or a dash range «1535-1540» → [1535, 1540]. A discrete-year list
    is kept as SEPARATE ranges so «1516, 1518» → [[1516, 1516], [1518,
    1518]] — NOT [[1516, 1518]], which would falsely assert a 1517
    striking. Per CLAUDE.md «source years immutable — never collapse a
    discrete list into a continuous span». Reuses parse_year_range's year
    token regex, so min/max stay consistent with year_first/year_last.

    Returns [] when no year token is present (caller falls back to the
    reign-window single span).
    """
    if not year_label:
        return []
    ranges: list[list[int]] = []
    for token in re.split(r"[,;]", year_label):
        yrs = [int(m) for m in re.findall(r"\b(1[3-6]\d{2})\b", token)]
        if not yrs:
            continue
        ranges.append([min(yrs), max(yrs)])
    return ranges


# One Galster number, two issues in different metals (curator 2026-12-13):
# Galster 5, «Finhed: 0,000-0,212» — the billon hollow penny and the later
# copper one. The 0 goes to an entry of its own; the page's weights are the
# type's and stay with the billon one.
_COPPER_ISSUE = {"dk-galster-epomg-5"}


def _split_copper(entry: dict) -> dict:
    import copy
    zero = [f for f in entry["fineness"] if f["value"] == 0]
    if len(zero) != 1:
        raise SystemExit(f"{entry['id']}: expected one zero fineness, got {zero}")
    copper = copy.deepcopy(entry)
    copper["id"] += "-kobber"
    copper["metal"], copper["metal_verified"] = "copper", True
    copper["fineness"] = zero
    entry["fineness"] = [f for f in entry["fineness"] if f["value"] != 0]
    for k in ("weight_rough_g", "weight_range_g"):
        copper.pop(k, None)
    copper["weight_rough_verified"] = False
    copper["uncertainty"].pop("metal", None)
    return copper


def detect_metal(denom: str | None) -> str:
    if not denom:
        return "silver"
    d = denom.lower()
    # «Kobbersterling» (epomg7/10/14/15): the name says copper, and
    # pommgals.htm prints «Kobber» for those four rows.
    if "kobber" in d:
        return "copper"
    if any(t in d for t in ["nobel", "goldgulden", "ungersk gylden", "rhinsk gylden", "ducat", "guldreal", "krone", "goldreal"]):
        return "gold"
    if any(t in d for t in ["hvid", "penning", "blaffert"]):
        return "billon"
    if any(t in d for t in ["sølvgylden", "solvgylden", "joachimstaler", "joachimsdaler"]):
        return "silver"
    if "skilling" in d or "søsling" in d or "sosling" in d:
        return "billon"
    if "mark" in d:
        return "silver"
    return "silver"


def detect_issuing_entity(sub_realm: str | None, mint: str | None,
                          year: int | None = None):
    """Returns V2 issuing_entity (scalar or list-form for joint mints).

    Uses the centralised `classify_mint_to_entity` (lib/v2_entity_classify.py)
    so the mapping table is single-source-of-truth across all V2 builders.
    Falls back by `sub_realm` when the mint is missing or unclassified —
    keeps Norway-realm coins under `danish_norway` even when the page
    doesn't name a specific Norge mint.

    `year` is passed through to the era-aware registry, so a mint whose
    entity changed over time (Altona pre-1640 -> Schauenburg-Pinneberg,
    post-1640 -> Royal Holstein) resolves to its era rather than
    silently taking the default one."""
    if mint:
        result = classify_mint_to_entity(mint, year=year)
        if result:
            return result
    if sub_realm == "norway":
        return "danish_norway"
    # The Swedish (and Finnish) union pages — spomg, sbajg, fbajg, sc1g.
    if sub_realm in ("sweden", "finland"):
        return "sweden"
    return "danish_realm"


# The Galster scope the other sources of the period already carry for these
# rulers (build_metallanalyser_seed._VOLUME, Heljeback 2016:1), so one Galster
# number from both sources compares in one scope. Christian I's «c1g» is the
# merger's own ruler-derived scope.
_GALSTER_SCOPE = {"m1g": "galster1972-margrethe1",
                  "epomg": "galster1972-erik7",
                  "bajg": "galster1972-christoffer3"}


def coin_id(galster_number: str | None, ruler_volume: str | None, source_file: str) -> str:
    """Stable ID: dk-galster-<ruler_volume>-<number>.

    A multi-coin page without a ruler volume (rigsraad.htm: Galster 21, 22,
    81) → dk-galster-<page>-<number>. Falls back to
    dk-galster-<source_filename> if metadata is missing.
    """
    stem = source_file.replace('.htm', '').replace('.json', '')
    if galster_number and ruler_volume:
        return f"dk-galster-{ruler_volume}-{galster_number.lower()}"
    if galster_number and stem == "rigsraad":
        return f"dk-galster-{stem}-{galster_number.lower()}"
    return f"dk-galster-{stem}"


# «Reinhold Junge …» on a Galster page cites Galster's edition of the
# mintmaster's accounts (Reynold Junges Møntmesterregnskaber 1534-1540, Kbh.
# 1934) — and BOTH notations are figure references to its plates, not catalogue
# indices: «Reinhold Junge 14» = figure 14, «s. XX,18» = plate XX figure 18
# (verified against the plates 2026-09-29; docs/SOURCES.md §3b). The rare
# «side XXIII; antedateret» is a text page. None belongs in the catalogue
# column (curator direction 2026-09-29), so every «Reinhold Junge#» entry is
# dropped from catalog.others; the parser cache keeps them.


# Galster 1934 «Skema» (p. XXI): the weight table of the surviving coins. Its
# row numbers ARE the figure numbers of plates XVIII-XX, and they are what the
# danskmoent Galster pages cite as «Reinhold Junge N» / «s. XX,18». Transcribed
# from the page scan (scripts/cache/danskmoent/galster_junge_1934/, PDF p. 24),
# 2026-09-29; «—» in the printed table (ditto) resolved to the value above.
# Columns: year, nominal, place, Schou, heaviest g, lightest g, average g,
# specimens weighed in MK. «ℳ» = mark, «ß» = skilling, «□» = klipping, «l.» =
# lybsk.
JUNGE_PDF_URL = "https://www.danskmoent.dk/pdf2/ReinhJunge.pdf"
JUNGE_WORK = ("Georg Galster (udg.), Reynold Junges Møntmesterregnskaber "
              "1534–1540 (København 1934)")
_JUNGE_SKEMA = {
    1: ("1534", "Guldgylden", "Slesvig", "U. A. 1—2", "3.23", None, None, "1"),
    2: ("1534", "2 ß l.", "Slesvig", "1—7", "3.90", "3.40", "3.70", "6"),
    3: ("1534", "½ ß l.", "Slesvig", "8—9", "1.11", "0.95", "1.03", "0"),
    4: ("1534", "2 ℳ □", "(—)", "1", "14.80", None, None, "1"),
    5: ("1535", "2 ℳ □", "(Aarhus)", "17", "14.42", None, None, "1"),
    6: ("1535", "ℳ □", "(Aarhus)", "48—50", "10.62", "9.45", "10.20", "3"),
    7: ("1535", "8 ß □", "Aarhus", "239", "3.32", None, None, "1"),
    8: ("1535", "4 ß □", "Aarhus", "240", "1.51", None, None, "1"),
    9: ("1535", "4 ß", "Aarhus", "65—68", "3.82", "3.40", "3.61", "2"),
    10: ("1535", "4 ß", "Aarhus", "69—99", "3.35", "2.27", "2.77", "15"),
    11: ("1535", "2 ℳ", "(Roskilde)", "1—16", "13.51", "11.40", "12.44", "7"),
    12: ("1535", "ℳ", "(Roskilde)", "18—45", "8.10", "5.72", "6.71", "15"),
    13: ("1535", "4 ß", "Roskilde", "146—238", "3.35", "2.21", "2.66", "45"),
    14: ("1535", "4 ß", "København", "100—135", "3.23", "2.25", "2.64", "22"),
    15: ("1536", "2 ß", "Roskilde", "78", None, None, None, "0"),
    16: ("1536", "2 ß", "København", "18—73", "2.21", "1.21", "1.62", "38"),
    17: ("1536", "ß", "København", "79—112", "1.30", "0.73", "1.00", "25"),
    18: ("1536", "Guldgylden", "Slesvig", "1—7", "3.22", "3.15", "3.18", "6"),
    19: ("1536", "2 ß l.", "Slesvig", "8—12", "3.90", "3.40", "3.70", "6"),
    20: ("1537", "Daler", "(København)", "2—13", "29.00", "28.06", "28.69", "8"),
    21: ("1537", "½ Daler", "(København)", "14—17", "14.45", None, None, "1"),
    22: ("1537", "2 ß", "Slesvig", "1—25", "4.20", "2.95", "3.74", "17"),
}
# Text-page citations: the danskmoent form → (page label, verbatim sentence).
_JUNGE_TEXT = {
    "side XXIII; antedateret": (
        "S. XXIII–XXIV",
        "man har fortsat Udmøntningen som før, men antedateret Mønterne med "
        "Aarstallene 1535 og 1536 … De Toskillinger 1536, der foreligger fra "
        "Aarhus, er sandsynligvis antedaterede."),
    "side XXIV; antedateret": (
        "S. XXIV",
        "Der kendes nu af Ribemønt kun 4 ß 1535 og 2 og 1 ß 1536, der "
        "utvivlsomt er antedaterede."),
}


# danskmoent source typos in the Junge reference, corrected with the curator's
# in-chat approval (2026-09-29). Galster 105 (2 Skilling 1536 København) prints
# «Reinhold Junge 76»; the edition has no row or figure 76 (printed p. 76 is a
# building-cost account), and Skema row 16 is «2 ß, København, 1536, Schou
# 18—73» — the very Schou range the danskmoent page gives Galster 105.
_JUNGE_SOURCE_TYPOS = {"76": "16"}


def _junge_plate(n: int) -> str | None:
    if n == 15:
        return None          # the one row Galster does not illustrate (p. XXI)
    return "XVIII" if n <= 10 else "XIX" if n <= 17 else "XX"


def _junge_row_ref(n: int, figs: str) -> str:
    y, nom, place, schou, hi, lo, avg, mk = _JUNGE_SKEMA[n]
    w = f"tungeste Ex. {hi} g" if hi else ""
    if lo:
        w += f", letteste Ex. {lo} g, gennemsnit {avg} g"
    data = "; ".join(x for x in (f"{y}, {nom}, {place}", f"Schou {schou}", w,
                                 f"Af Exx. i MK {mk}") if x)
    plate = _junge_plate(n)
    tail = (f"; Tavle {plate}, fig. {figs}" if plate else
            " — «De paagældende Mønter er gengivne her med Undtagelse af 2 ß "
            "fra Roskilde 1536, der kun kendes i et enkelt Eksemplar i Ermitagen»")
    return f"{JUNGE_WORK}, S. XXI, Skema nr. {n} ({data}){tail}"


def _junge_sources(junge_value) -> list[dict]:
    """Figure / page citations for one danskmoent «Reinhold Junge …» value.
    An unrecognised value yields nothing — never a guessed citation."""
    if not junge_value:
        return []
    v = str(junge_value).strip()
    v = _JUNGE_SOURCE_TYPOS.get(v, v)
    refs: list[str] = []
    if v in _JUNGE_TEXT:
        page, quote = _JUNGE_TEXT[v]
        refs.append(f"{JUNGE_WORK}, {page} — «{quote}»")
    else:
        m = re.fullmatch(r"(\d+)([a-z]*)", v)
        if m and int(m.group(1)) in _JUNGE_SKEMA:
            n = int(m.group(1))
            figs = ", ".join(f"{n}{c}" for c in m.group(2)) or str(n)
            refs.append(_junge_row_ref(n, figs))
        else:
            for pm in re.finditer(r"s\.\s*([XVI]+)[,.]\s*(\d+)", v):
                n = int(pm.group(2))
                if n in _JUNGE_SKEMA and _junge_plate(n) == pm.group(1):
                    refs.append(_junge_row_ref(n, str(n)))
    return [{"type": "literature", "url": JUNGE_PDF_URL, "ref": r} for r in refs]


def _drop_junge_page_refs(catalog: dict) -> None:
    others = catalog.get("others")
    if not isinstance(others, list):
        return
    keep = [o for o in others
            if not (isinstance(o, str) and o.startswith("Reinhold Junge#"))]
    if keep:
        catalog["others"] = keep
    else:
        catalog.pop("others", None)


def _add_subgroup_letters(catalog: dict, data: dict) -> None:
    """Lettered variants of a type page that the parser does not split out
    (curator 2026-10-30; regression-checked on every Galster page):

    * a sub-group that cites «Galster N<letter>» itself («B) HAENIENSIS
      (Galster 55B, …)») contributes exactly that letter — the parser keeps
      only the first sub-group's refs, so 55B was lost;
    * sub-groups that cite no Galster number at all («A) Indskrift REX
      DAC'», «B) Indskrift REX D'S'N» on bajg19.htm) contribute their own
      letter — but only when the page writes «Galster N<letter>» somewhere
      («Galster 19A:» under its drawing), which shows the sub-groups ARE
      Galster's lettered variants;
    * sub-groups citing the bare «Galster N» (nc2g174) add nothing, and the
      sub-group letter is never taken where the page cites Galster letters
      per group (f1g57: groups A-C are Galster 57B, 57B, 57A — no «57C»).
    The letters must run once from A; an overview page that repeats A), B)
    for several types is left alone."""
    num = str(data.get("galster_number") or "").strip()
    if not re.fullmatch(r"\d+", num):
        return
    src = GALSTER_CACHE / str(data.get("source_file") or "")
    if not src.is_file():
        return
    text = re.sub(r"<[^>]+>", " ", src.read_text(encoding="latin-1", errors="replace"))
    text = text.replace("&nbsp;", " ")
    groups = re.findall(r"(?:^|\n|•)\s*([A-H])\)\s([^\n]*)", text)
    letters = [g[0] for g in groups]
    if len(letters) < 2 or letters != [chr(ord("A") + i) for i in range(len(letters))]:
        return
    cited = [re.findall(rf"\bGalster\s+{num}\s?([A-Ha-h]?)\b", line) for _l, line in groups]
    if any(c for c in cited):
        if not all(c and all(x for x in c) for c in cited if c):
            return                      # a sub-group cites the bare number
        add = sorted({x.upper() for c in cited for x in c})
    else:
        if not re.search(rf"\bGalster\s+{num}\s?[A-Ha-h]\b", text):
            return
        add = letters
    cur = catalog.get("galster")
    vals = [str(x).strip() for x in (cur if isinstance(cur, list) else [cur]) if x]
    if num not in vals:
        return
    for L in add:
        if f"{num}{L}".lower() not in {v.lower() for v in vals}:
            vals.append(f"{num}{L}")
    catalog["galster"] = vals[0] if len(vals) == 1 else vals


def _add_titled_type_number(catalog: dict, data: dict) -> None:
    """Keep the page's own type number beside the sub-group letter it cites.

    A danskmoent Galster page describes one type: its title prints «Frederik
    1., Galster 57» and its sub-groups cite «Galster 57A» / «57B». The parser
    takes the first sub-group's refs, so `catalog_refs` gives «57B» alone and
    the type number fell out once `seed_merge._drop_bare_superseded_by_letter`
    read the bare «57» as a stale reading of the same statement (curator
    2026-10-29: a base the source itself prints must not vanish). Added only
    when the page title prints «Galster N»: `hg27` («gh27») prints 27A / 27B
    and no bare 27, so nothing is added there."""
    num = str(data.get("galster_number") or "").strip()
    if not re.fullmatch(r"\d+", num):
        return
    title = (data.get("raw_text_excerpt") or "").split("\n", 1)[0]
    if not re.search(rf"\bGalster\s+{num}\b(?![A-Za-z])", title):
        return
    cur = catalog.get("galster")
    vals = [str(x).strip() for x in (cur if isinstance(cur, list) else [cur]) if x]
    if num in vals or not any(re.fullmatch(rf"{num}[A-Za-z]+", v) for v in vals):
        return
    catalog["galster"] = [num] + vals


def _is_real_galster_index(num: str | None) -> bool:
    """A real Galster catalogue number contains a digit («27», «27A»).

    A non-numbered placeholder derived from a page filename — «Gej» from
    `norge/hansGej.htm` (a special non-numbered Hans Bergen Goldgulden, see
    galster_parsers/standard.py) — is NOT a catalogue index. Such a token stays
    only in the `coin_id` (an internal identifier); it must be kept OUT of the
    coin's `catalog.galster` field and out of the human-facing source-ref label.
    """
    # «67suaar31» (fr/f1g67suaar31.htm) is a filename too: the page is the
    # undated Ronneby søsling that Galster left WITHOUT a number of its own
    # («Schou u. år 31», a variant split off Galster 67). A real index is a
    # number with at most a short letter suffix («57A», «66A-B», «119BCD»).
    return bool(num) and bool(re.fullmatch(r"\d+[A-Za-z]{0,3}(-[A-Za-z])?", num.strip()))


_GALSTER_MINTS_RE = re.compile(
    r",\s*("
    # Danish mints (incl. mojibake variants K�benhavn / Malm� /
    # Gl�ckstadt / Helsing�r / �rhus from iso-8859 → utf-8 conversion)
    r"Ålborg|Aalborg|Malmø|Malmoe|Malmö|Malm[?�]|"
    r"Ronneby|Hamar|Bergen|Oslo|Christiania|"
    r"København|Kjøbenhavn|K[?�]benhavn|Kj[?�]benhavn|Copenhagen|"
    r"Roskilde|Aarhus|Århus|[?�]rhus|Ribe|Lund|Visby|"
    r"Husum|Gottorp|Glückstadt|Gluckstadt|Gl[?�]ckstadt|"
    r"Trondheim|Nidaros|Stockholm|Vasteras|"
    r"Lübeck|L[?�]beck|Hamburg|Schwerin|Rendsburg|"
    r"Helsingør|Helsingor|Helsing[?�]r"
    r")(\s*\(\?\))?\s*$",
    re.IGNORECASE,
)
# Coin-shape descriptors that occasionally bleed into the denomination
# field from Galster page titles. «klipping» / «klippe» = clipped /
# emergency-issue square-cut coin shape, not a denomination. Stripped
# from nominal; preserved in note via `shape_hint` (curator may move
# to `shape` field).
_SHAPE_DESCRIPTORS_RE = re.compile(
    r"[,\s]+\(?(klipping|klippe|firkant)\)?\s*$",
    re.IGNORECASE,
)


_GALSTER_MINT_PREFIX_RE = re.compile(
    r"^("
    # Same set as _GALSTER_MINTS_RE for reversed «<Mint>, <denom>» order
    r"Ålborg|Aalborg|Malmø|Malmoe|Malmö|Malm[?�]|"
    r"Ronneby|Hamar|Bergen|Oslo|Christiania|"
    r"København|Kjøbenhavn|K[?�]benhavn|Kj[?�]benhavn|Copenhagen|"
    r"Roskilde|Aarhus|Århus|[?�]rhus|Ribe|Lund|Visby|"
    r"Husum|Gottorp|Glückstadt|Gluckstadt|Gl[?�]ckstadt|"
    r"Trondheim|Nidaros|Stockholm|Vasteras|"
    r"Lübeck|L[?�]beck|Hamburg|Schwerin|Rendsburg|"
    r"Helsingør|Helsingor|Helsing[?�]r"
    r")\s*,\s*",
    re.IGNORECASE,
)


def _split_nominal_mint(nominal: str | None, source_mint: str | None
                        ) -> tuple[str | None, str | None, str | None]:
    """Detect mint embedded in the nominal field and split it out.

    Two patterns recognised:
      A. Trailing form  «<denom>, <mint>[ (?)]»  (most common)
      B. Leading form   «<mint>, <denom>»          (rarer; Galster
         occasionally orders mint first when the mint is the page's
         primary identifier)

    Returns (clean_nominal, mint, shape_hint). When the nominal carries
    a mint, the in-nominal mint is treated as the page-title-attested
    authority and overrides source_mint (which is parser-heuristic-
    derived and sometimes wrong). Also strips coin-shape descriptors
    («klipping») from nominal.
    """
    if not nominal:
        return (nominal, source_mint, None)
    s = str(nominal).strip()
    # Collapse double-comma artefacts: «1 Hvid, , Ålborg» → «1 Hvid, Ålborg»
    s = re.sub(r",\s*,\s*", ", ", s)
    extracted_mint = None
    # A. Trailing form
    m = _GALSTER_MINTS_RE.search(s)
    if m:
        extracted_mint = m.group(1)
        s = _GALSTER_MINTS_RE.sub("", s).rstrip(" ,")
    # B. Leading form (only when trailing pattern didn't fire)
    if not extracted_mint:
        m_lead = _GALSTER_MINT_PREFIX_RE.match(s)
        if m_lead:
            extracted_mint = m_lead.group(1)
            s = _GALSTER_MINT_PREFIX_RE.sub("", s).strip()
        else:
            # «Hamar/Oslo, 2 mark klipping» (norge/nc2g173): a two-mint
            # alternative ahead of the denomination. The page body names the
            # same pair («Hamar eller Oslo»), which stays as the mint.
            m_alt = re.match(r"^([^,/]+)/([^,/]+?)\s*,\s*", s)
            if (m_alt and _GALSTER_MINT_PREFIX_RE.match(m_alt.group(1) + ",")
                    and _GALSTER_MINT_PREFIX_RE.match(m_alt.group(2) + ",")):
                s = s[m_alt.end():].strip()
    shape_hint = None
    sm = _SHAPE_DESCRIPTORS_RE.search(s)
    if sm:
        shape_hint = sm.group(1).lower()
        s = _SHAPE_DESCRIPTORS_RE.sub("", s).rstrip(" ,")
    # Prefer the title-attested mint over the parser-heuristic source_mint
    mint_value = extracted_mint or source_mint
    return (s or None, mint_value, shape_hint)


# Module-level overview-cross-refs cache, loaded once per build.
# Maps coin_path (e.g. "/fr/f1g68.htm") → [overview_path, …]
# and overview_path → overview title for ref-text emission.
_OVERVIEW_CROSS_REFS, _OVERVIEW_TITLES = _load_overview_cross_refs()


def _build_sources(data: dict) -> list[dict]:
    """Construct the per-coin `sources[]` list.

    Emits ONLY the primary Galster page citation — the specific per-coin
    danskmoent.dk page (e.g. /fr/hg24.htm), which is where the coin's data
    actually came from.

    The former behaviour ALSO appended the denomination-OVERVIEW page
    (/1nobel.htm, /guldgyld.htm, /2skill.htm, …) as a secondary
    «(Wertstufen-Übersicht)» citation. Removed (curator decision 2026-06-03):
    a denomination-overview is a table-of-contents of ALL coins of that
    denomination, not a per-coin source — it does not attest THIS coin's
    specific data. Per §5a sources must be specific + per-claim; the specific
    page is the source, the overview is navigation. (The overview-cross-ref
    manifest is still loaded for any future use, but is no longer emitted as a
    coin source.)
    """
    # Galster number: filename-derived on per-coin pages (chr_/fr_/hansg…),
    # but single-coin overview pages (2nobel.htm) carry it only in the
    # parsed catalog_refs — fall back to that. The ruler_volume parenthetical
    # is filename-derived too and absent on those pages; omit it cleanly
    # rather than print «(?)».
    galster_num = (
        data.get("galster_number")
        or (data.get("catalog_refs") or {}).get("galster")
        or "?"
    )
    volume = data.get("ruler_volume")
    volume_part = f" ({volume})" if volume else ""
    # A non-numbered placeholder («Gej» from norge/hansGej.htm) is not a Galster
    # catalogue number — cite the danskmoent page plainly rather than «Galster Gej».
    if _is_real_galster_index(galster_num):
        ref = f"Galster {galster_num}{volume_part} — danskmoent.dk {data.get('source_file', '?')}"
    else:
        ref = f"danskmoent.dk {data.get('source_file', '?')}"
    return [
        {
            "type": "literature",
            "url": data.get("source_url_hint"),
            "ref": ref,
        }
    ] + _junge_sources((data.get("catalog_refs") or {}).get("Reinhold Junge"))


# Foreign-catalogue NAMES that danskmoent lists as cross-references on a Galster
# coin page (Hildebrand/Lagerqvist/Rasmusson = Swedish/Scanian medieval-coin
# catalogues; Hauberg = Danish medieval; Ernst = Axel Ernst's Norwegian-coin
# studies, e.g. «Ernst 1940 21»). The page parser sometimes captures these INTO a
# Danish register (galster/sieg/schive — e.g. galster ['233','Hildebrand 715',
# 'Lagerqvist 4'] or schive ['Ernst 1940 21','XIV.32-33']). They are NOT
# Galster/Sieg/Schive numbers — reroute to `others`. Tight NAME whitelist: a real
# Danish index never starts with a catalogue name.
_FOREIGN_CATALOGUE_RE = re.compile(
    r"^(hildebrand|lagerqvist|rasmusson|hauberg|ernst)\b", re.I)

# Danish PROSE / negative markers danskmoent appends inside a catalogue cell —
# never a real index: «mangler [hos X]» / abbreviated «mgl. [hos X]» (absent
# from catalogue X), «adskillige katalognumre» (several numbers), «se side N»
# (see page N), «unik» (unique — a rarity note). Dropped, not routed.
_PROSE_NOISE_RE = re.compile(
    r"\b(mangler|mgl\.?|adskillige|katalognumre|se\s+side|unik)\b", re.I)
# «hhv. X og mangler» = "respectively X (year 1) and missing (year 2)" — a
# two-year Galster row where only the first year is catalogued. Keep X.
_HHV_RE = re.compile(r"^hhv\.\s*(.+?)\s+og\s+mangler", re.I)


def _clean_catalogue_refs(catalog: dict) -> None:
    """Clean danskmoent catalogue cells in the Danish registers, in place
    (idempotent). The cache packs cross-refs, prose and rarity notes into one
    cell, comma- or «;»-joined; a real Galster/Sieg/Schive/Schou/J-S index never
    contains a comma, a semicolon, or a Danish word. So split first, then:
      * «hhv. X og mangler» → X (keep the catalogued variant);
      * foreign cross-refs (Hildebrand/Lagerqvist/Rasmusson/Hauberg/Ernst) → `others`;
      * Danish prose / negative markers («mangler hos», «adskillige katalognumre,
        se side …», «; unik») → dropped;
      * a register left with no real index is removed."""
    for reg in ("galster", "sieg", "schive", "schou", "jensen_skjoldager"):
        val = catalog.get(reg)
        if val is None:
            continue
        vals = val if isinstance(val, list) else [val]
        parts: list[str] = []
        for v in vals:
            # A foreign reference's own «hhv.» list runs on past the comma:
            # «147, Hauberg hhv. 132-140, 141-144 og 145» (gotlg147) — the
            # parts after «Hauberg …» are Hauberg's, not Galster's. Each part
            # carries a flag: does it continue the preceding foreign ref?
            in_foreign = False
            for p in re.split(r"[,;]", str(v)):
                p = p.strip()
                if not p:
                    continue
                if _FOREIGN_CATALOGUE_RE.match(p):
                    in_foreign = p.lower().split()[1:2] == ["hhv."]
                    parts.append(p)
                    continue
                if in_foreign:
                    parts[-1] = f"{parts[-1]}, {p}"
                    continue
                m = _HHV_RE.match(p)
                if m:
                    p = m.group(1).strip()
                parts.append(p)
        kept: list[str] = []
        moved: list[str] = []
        for p in parts:
            if _FOREIGN_CATALOGUE_RE.match(p):
                moved.append(p)
            elif _PROSE_NOISE_RE.search(p):
                continue                      # drop prose / negative marker
            else:
                kept.append(p)
        if moved:
            others = catalog.setdefault("others", [])
            for m in moved:
                if m not in others:
                    others.append(m)
        if kept:
            catalog[reg] = kept[0] if len(kept) == 1 else kept
        else:
            catalog.pop(reg, None)
    # One spelling per foreign reference. The generic mapper writes a page's own
    # «Hauberg» cell as «Hauberg# 103-108» (the `others` convention), while a
    # «Hauberg 103-108» lifted out of a Danish register above came in bare — the
    # same reference twice (gotlg142, curator 2026-10-20).
    others = catalog.get("others")
    if isinstance(others, list):
        canon: list = []
        for o in others:
            if isinstance(o, str):
                m = _FOREIGN_CATALOGUE_RE.match(o)
                if m and not o[m.end():].startswith("#"):
                    o = f"{o[:m.end()]}#{o[m.end():]}"
            if o not in canon:
                canon.append(o)
        catalog["others"] = canon


@functools.lru_cache(maxsize=1)
def _issuer_year_hints() -> dict[str, tuple[str, str]]:
    """{coin page filename: (year, issuer page url)} from issuer pages whose
    coin table dates a coin its own page leaves undated (nordby.htm «U. år
    (1523)» for Galster 145; galster_parsers.issuer_table)."""
    out: dict[str, tuple[str, str]] = {}
    for jp in sorted(GALSTER_CACHE.glob("*.json")):
        if jp.name.startswith("_"):
            continue
        try:
            d = json.loads(jp.read_text())
        except (OSError, json.JSONDecodeError):
            continue
        if d.get("page_shape") != "issuer_table":
            continue
        for coin_file, year in (d.get("year_hints") or {}).items():
            out.setdefault(coin_file, (year, d.get("source_url_hint")))
    return out


# The page's own dating phrase, read verbatim from the cached page text so the
# tooltip can quote it (Coin.uncertainty, curator 2026-10-29). First match wins.
_PRINTED_DATING = [
    # «u. år (1523?)», «u. år (1531-32)?» — the query inside or after the parenthesis
    ("query", re.compile(r"[Uu]\.\s*år\.?\s*\(\s*1[3-6]\d{2}(?:\s*[-–]\s*\d{2,4})?"
                         r"\s*(?:\?\s*\)|\)\s*\?)")),
    ("attributed", re.compile(r"[Uu]\.\s*år\.?\s*\(\s*(?:ca\.?\s*)?1[3-6]\d{2}"
                              r"(?:\s*[-–]\s*\d{2,4})?\s*\)")),
    ("century", re.compile(r"\b1[3-6]00-tallet\b")),
    ("decade", re.compile(r"(?:i\s+)?\b1[3-6]\d0erne\b")),
    ("circa", re.compile(r"\bca\.?\s*1[3-6]\d{2}(?:\s*[-–]\s*\d{2,4})?")),
]
_PRINTED_UNDATED = re.compile(r"\b[Uu]\.\s*år\b")
# A dating the page gives in its prose for an undated coin, with its own
# reservation: «blev formentlig slået omkring 1497» (fr_hg27, quoting Zinck I
# s. 9). Read as the year, unverified, the phrase kept verbatim (2026-10-29).
_PROSE_DATING = re.compile(r"(?:formentlig\s+)?slået\s+omkring\s+(1[3-6]\d{2})")


def _printed_dating(data: dict, only: tuple[str, ...] | None = None,
                    years: tuple[int | None, ...] = ()) -> tuple[str | None, str | None]:
    """(how, verbatim phrase) of the page's dating, or (None, None). With
    `years`, only a phrase that prints the first of them counts — a page names
    other datings too (a predecessor's, a hoard's), and quoting one of those
    beside this coin's value would misattribute it."""
    text = data.get("raw_text_excerpt") or ""
    want = str(years[0]) if years and years[0] is not None else None
    for how, rx in _PRINTED_DATING:
        if only and how not in only:
            continue
        for m in rx.finditer(text):
            first = re.search(r"1[3-6]\d{2}", m.group(0))
            if want is None or (first and (
                    first.group(0) == want
                    or (how in ("century", "decade") and first.group(0)[:3] == want[:3]))):
                return how, m.group(0)
    return None, None


def build_entry(data: dict) -> dict | None:
    year_first, year_last = parse_year_range(data.get("year_label"))
    year_verified = True
    issuer_source = None
    year_unc: list[tuple[str, str | None, str]] = []   # (how, as_printed, source)
    plain_dating = False
    if year_first is None or year_last is None:
        # Undated «u.år» entry — anchor to the ruler reign window per
        # CLAUDE.md §3a (renderer adds `(?)` via year_verified=false), EXCEPT
        # for the Grevens-Fejde pages, which are struck in a ruler's name
        # outside his reign and take the Feud window instead.
        hint = parse_year_range(data.get("year_hint"))
        prose = _PROSE_DATING.search(data.get("raw_text_excerpt") or "")
        if hint[0] is None and prose:
            hint = (int(prose.group(1)), int(prose.group(1)))
            year_unc.append(("circa", prose.group(0), "galster"))
        issuer = _issuer_year_hints().get(data.get("source_file") or "")
        if hint[0] is None and issuer:
            hint = parse_year_range(issuer[0])
            issuer_source = issuer[1]
        if hint[0] is not None:
            # The page's own tentative dating of an undated coin: «U.år
            # (1523?)» (gotlg144), a Rigsrådet group header «1481-83» over a
            # «Hvid U.år» (rigsraad.htm). Written as the year, unverified.
            reign = hint
            if year_unc:
                pass                      # the prose dating, recorded above
            elif issuer_source:
                year_unc.append(("other_page", issuer[0], "galster"))
            else:
                how, printed = _printed_dating(
                    data, ("query", "attributed", "century", "decade", "circa"),
                    years=hint)
                as_printed = printed or data.get("year_hint")
                if (how or "attributed") == "attributed" and unc.plain_dating(as_printed):
                    # «u.år (1534)», a «1481-83» group header: the page dates
                    # the undated coin without a reservation — a known year,
                    # no «(?)» (curator 2026-11-19).
                    plain_dating = True
                else:
                    year_unc.append((how or "attributed", as_printed, "galster"))
        elif data.get("page_shape") == "grevenfejde":
            reign = _GREVENS_FEJDE_WINDOW
            m = _PRINTED_UNDATED.search(data.get("raw_text_excerpt") or "")
            year_unc.append(("feud_window", m.group(0) if m else None, "galster"))
        else:
            # Root-level single-coin pages (halvrhin.htm, 2nobel.htm) carry
            # no volume prefix in the filename → fall back to the ruler name.
            # The ruler named on the page wins over the filename volume: the
            # Gotland pages (gotlg146.htm) sit in Hans's «hg» series but some
            # are struck by Frederik I («Frederik 1., Hvid u. år, Visby»).
            # Root-level pages (halvrhin.htm) carry no volume at all.
            # Christian I and Søren Norby are in the name table so that their
            # Gotland pages (Hans's «hg» file series) are not dated to Hans.
            reign = (_RULER_REIGN.get(_RULER_NAME_VOLUME.get(
                         (data.get("ruler") or "").strip(), ""))
                     or _RULER_REIGN.get(data.get("ruler_volume") or ""))
        if reign is None:
            return None
        year_first, year_last = reign
        year_verified = plain_dating
        if not year_unc and not plain_dating:
            m = _PRINTED_UNDATED.search(data.get("raw_text_excerpt") or "")
            year_unc.append(("reign", m.group(0) if m else data.get("year_label"),
                             "galster"))
    if not (YEAR_FROM <= year_first <= YEAR_TO):
        return None

    # GENERIC catalogue mapping (§CJ): Galster's catalog_refs keys are already
    # schema-field names (galster/schou/schive/sieg/jensen_skjoldager); the
    # generic mapper passes those through typed and routes any future
    # non-schema key to `others` rather than copying it verbatim (which would
    # fail validation).
    catalog: dict = catalog_from_ref_dict(data.get("catalog_refs") or {})
    _drop_junge_page_refs(catalog)
    if (data.get("galster_number") and "galster" not in catalog
            and _is_real_galster_index(data.get("galster_number"))):
        catalog["galster"] = data["galster_number"]
    # galster_volume is a companion to a REAL galster number (it disambiguates
    # which Galster volume the number belongs to). Without a real galster index
    # it is orphaned metadata — skip it for the non-numbered «Gej» placeholder.
    if data.get("ruler_volume") and _is_real_galster_index(catalog.get("galster")):
        catalog["galster_volume"] = _GALSTER_SCOPE.get(data["ruler_volume"],
                                                       data["ruler_volume"])
    _clean_catalogue_refs(catalog)
    # «135, Hauberg 33-46» is a real Galster index only once the cleaning
    # above has moved Hauberg to `others`.
    # Limited to the pages added with the 1370 bound (the Union kings before
    # Hans, Gotland 134-140), so no earlier entry changes merge scope.
    _early = (data.get("ruler_volume") in ("m1g", "epomg", "bajg", "c1g")
              or (str(data.get("galster_number") or "").isdigit()
                  and 134 <= int(data["galster_number"]) <= 140))
    if (_early and data.get("ruler_volume") and "galster_volume" not in catalog
            and _is_real_galster_index(catalog.get("galster"))):
        catalog["galster_volume"] = _GALSTER_SCOPE.get(data["ruler_volume"],
                                                       data["ruler_volume"])
    # _clean_catalogue_refs drops non-index tokens from the galster cell (the
    # «Gej» filename placeholder is not a real Galster number → removed). A
    # galster_volume left with no surviving galster index is orphaned — drop it
    # so the non-numbered hansGej.htm page keeps no galster catalogue at all.
    if "galster" not in catalog:
        catalog.pop("galster_volume", None)
    _add_titled_type_number(catalog, data)
    _add_subgroup_letters(catalog, data)

    specs = data.get("specs") or {}
    sub_realm = data.get("sub_realm")
    metal = detect_metal(data.get("denomination"))

    cid = coin_id(data.get("galster_number"), data.get("ruler_volume"), data.get("source_file", ""))

    # Split mint from denomination string («14 Penning, Ålborg» →
    # nominal=«14 Penning», mint=«Ålborg»). Also strips coin-shape
    # descriptors like «klipping» that leak from page titles.
    nominal_clean, mint_value, shape_hint = _split_nominal_mint(
        data.get("denomination"), data.get("mint"))
    nominal_clean, nominal_alts = _hollow_penny_nominal(data, nominal_clean)
    # «Næstved og Lund» (epomg5): struck at both mints — a two-mint list.
    if isinstance(mint_value, str) and re.search(r"\s+og\s+", mint_value):
        mint_value = [m.strip() for m in re.split(r"\s+og\s+", mint_value)]

    # Render year_label per CLAUDE.md §3a: bare decimal years/range,
    # no «u.år» prefix. For undated entries we use the reign-window
    # range as year_label and set year_verified=false (renderer
    # emits `(?)`).
    if not year_verified or plain_dating:
        if year_first == year_last:
            year_label_out = str(year_first)
        else:
            year_label_out = f"{year_first}-{year_last}"
    else:
        year_label_out = data.get("year_label")

    # year_ranges: parse the source year_label into DISCRETE ranges so a
    # comma-list «1516, 1518» yields [[1516,1516],[1518,1518]] (not a
    # continuous [[1516,1518]] that would falsely assert a 1517 striking,
    # CLAUDE.md «source years immutable»). The cross-source merger's
    # span-comparison then keeps the discrete form over a looser Numista
    # min/max range. Undated (reign-window) entries have no per-year source
    # detail → single span.
    if year_verified and not plain_dating:
        yr_ranges = parse_year_ranges(data.get("year_label")) or [[year_first, year_last]]
    else:
        yr_ranges = [[year_first, year_last]]
    # «ca. 1380» (m1g1): the year the page gives, flagged as its approximation.
    if data.get("year_approx"):
        year_verified = False
        year_unc.append(("circa", _printed_dating(data, ("circa",),
                                                  years=(year_first,))[1], "galster"))

    page_mark = _PAGE_YEAR_MARKS.get(data.get("source_file"))
    if page_mark:
        year_first, year_last = page_mark["years"]
        year_label_out = f"{year_first}-{year_last}"
        yr_ranges = [[year_first, year_last]]
        year_verified = False
        year_unc = [("curator_window", None, "galster")]

    entry: dict = {
        "id": cid,
        "fuss": "seed_unsorted",
        "phase": "galster",
        "kind": "kurant",
        "nominal": nominal_clean,
        "year_label": year_label_out,
        "year_first": year_first,
        "year_last": year_last,
        "year_ranges": yr_ranges,
        "year_verified": year_verified,
        "ruler": data.get("ruler"),
        "mint": mint_value,
        "catalog": catalog,
        "metal": metal,
        # Read from the denomination name, not printed as a metal by the page
        # (the schema default would show the guess as attested, §4).
        "metal_verified": False,
        "fineness": specs.get("finhed"),
        "weight_rough_g": specs.get("bruttovaegt_g"),
        "issuing_entity": detect_issuing_entity(
            sub_realm, mint_value[0] if isinstance(mint_value, list) else mint_value,
            year_first),
        "verified": False,
        "fineness_verified": bool(specs.get("finhed")),
        # «Bruttovægt: ca. 28,5g» (fr/f1g48, Galster 47): the source's own
        # approximation — kept, shown unverified.
        "weight_rough_verified": bool(specs.get("bruttovaegt_g"))
                                 and not specs.get("bruttovaegt_approx"),
        "mint_verified": bool(mint_value) and not (
            isinstance(mint_value, str)
            and re.search(r"\s*(?:\beller\b|\boder\b|\bor\b|/)\s*",
                          mint_value, re.IGNORECASE)
        ),
        "sources": _build_sources(data) + ([{
            "type": "literature",
            "url": issuer_source,
            "ref": "danskmoent.dk " + issuer_source.rsplit("/", 1)[-1],
        }] if issuer_source else []),
    }

    # Per-year spec columns (norge/nc2g172, Galster 172: 1531 6,72 g / 0,875;
    # 1532 6,45 g / 0,970-0,980). One labelled reading per figure; the label
    # names the year column so each year's weight pairs with its own
    # fineness (a printed range → both bounds, as Lindahl 1955 is stored).
    per_year = specs.get("per_year") or []
    if per_year:
        gnum = data.get("galster_number")
        w_list, f_list = [], []
        for row in per_year:
            label = f"danskmoent.dk (Galster {gnum}), {row['year']}"
            w_list += [{"value": v, "source": label} for v in row.get("bruttovaegt_g") or []]
            f_list += [{"value": v, "source": label} for v in row.get("finhed") or []]
        if w_list:
            entry["weight_rough_g"] = w_list
            entry["weight_rough_verified"] = True
        if f_list:
            entry["fineness"] = f_list
            entry["fineness_verified"] = True

    # Spec lines printed as a range / a «ca.» figure / an assay instead of one
    # figure (lib/galster_parsers/common.parse_extra_specs; curator
    # 2026-11-05). Labelled «danskmoent.dk (Galster N)» like Galster 172.
    #   weight range  → `weight_range_g` (a type range: the build expands it
    #                   into a lower- and an upper-bound reading);
    #   fineness range → both bounds as readings, as Lindahl 1955 is stored
    #                   («0,000-0,212» keeps its printed 0: the merger drops a
    #                   non-positive reading, the seed records the print);
    #   «Lødighed (prøve af Schou 60) 0,140» → the fineness, only when the
    #                   page gives no «Finhed» (curator: an assay of one
    #                   sub-type stands in only where nothing else does);
    #   the Assens-find table (hansg31) → each group's fineness, labelled by
    #                   its Schou number, and each group's average weight
    #                   under the same label, «(~)» (curator 2026-12-13);
    #   average weight → a weight reading marked «(~)» (below).
    gnum = data.get("galster_number")
    label = f"danskmoent.dk (Galster {gnum})"
    if specs.get("bruttovaegt_range_g"):
        lo, hi = specs["bruttovaegt_range_g"]
        entry["weight_range_g"] = [{"min": lo, "max": hi, "approx": False,
                                    "source": label,
                                    "url": data.get("source_url_hint")}]
        entry["weight_rough_verified"] = True
    if specs.get("bruttovaegt_approx") and isinstance(entry.get("weight_rough_g"), (int, float)):
        # «ca.» on the page: a printed figure, marked approximate «(~)»
        # instead of hedged «(?)» (curator 2026-11-28).
        from lib.weight_range import approx_reason
        entry["weight_rough_g"] = [{"value": float(entry["weight_rough_g"]),
                                    "source": label,
                                    "approximate": approx_reason(label)}]
        entry["weight_rough_verified"] = True
    if specs.get("bruttovaegt_avg_g") and not entry.get("weight_rough_g"):
        # The page's average weight of the type («gennemsnitligt 0,70g»): a
        # weight reading marked approximate «(~)», the one the source's
        # finenesses pair with; the range bounds then take none (curator
        # 2026-11-28).
        from lib.weight_range import average_reason
        avg = float(specs["bruttovaegt_avg_g"])
        entry["weight_rough_g"] = [{"value": avg, "source": label,
                                    "approximate": average_reason(
                                        label, _avg_printed(data, avg), avg)}]
        entry["weight_rough_verified"] = True
    if specs.get("finhed_range"):
        entry["fineness"] = [{"value": v, "source": label}
                             for v in specs["finhed_range"]]
        entry["fineness_verified"] = True
    elif specs.get("loedighed") and entry.get("fineness") is None:
        entry["fineness"] = specs["loedighed"]
        entry["fineness_verified"] = True
    if specs.get("schou_find_table") and entry.get("fineness") is None:
        f_list = [{"value": v, "source": f"{label}, Schou {row['schou']}"}
                  for row in specs["schou_find_table"] for v in row.get("finhed") or []]
        if f_list:
            entry["fineness"] = f_list
            entry["fineness_verified"] = True
    if specs.get("schou_find_table") and not entry.get("weight_rough_g"):
        from lib.weight_range import find_average_reason
        w_list = [{"value": float(row["avg_g"]), "source": f"{label}, Schou {row['schou']}",
                   "approximate": find_average_reason(
                       label, "Assens", f"Schou {row['schou']}", row["count"],
                       "Vægt, gennemsnit", float(row["avg_g"]))}
                  for row in specs["schou_find_table"] if row.get("avg_g")]
        if w_list:
            entry["weight_rough_g"] = w_list
            entry["weight_rough_verified"] = True

    if page_mark:
        entry["year_mark"] = {"kind": page_mark["kind"], "value": page_mark["printed"],
                              "reason": dict(page_mark["reason"])}

    # Inscription as literary attachment
    if data.get("inscription"):
        entry["inscription"] = data["inscription"]
    if sub_realm:
        entry["sub_realm"] = sub_realm
    if specs.get("mintage"):
        entry["mintage"] = specs["mintage"]
    # Note: `additional_litteratur` + `finvaegt_g` are deliberately
    # NOT emitted into the seed — they are dead-end metadata fields
    # never read downstream (cache JSON retains the litteratur block;
    # finvægt is bruttovægt × finhed and gets re-derived where needed)
    # and the Coin pydantic model rejects them (`_StrictBase` extra=forbid).
    # Schema-rejection was previously masked because most galster seed
    # entries were absorbed into unified foundation entries (build.py
    # `absorbed_seed_ids`); new sub-variant entries surface the issue.

    if nominal_alts:
        entry["nominal_verified"] = False
        for value, page, line in nominal_alts:
            unc.add(entry, "nominal", "alternatives", f"danskmoent.dk {page}",
                    as_printed=line, value=value)
    if entry.get("metal") and entry.get("metal_verified") is False:
        # Read from the denomination name, not printed as a metal.
        unc.add(entry, "metal", "from_name", "galster",
                as_printed=data.get("denomination"), value=entry["metal"])
    if not year_verified:
        for how, printed, src in year_unc:
            unc.add(entry, "year", how, src, as_printed=printed,
                    value=unc.year_value(year_first, year_last))
    return entry


_INDEX_PAGES = ("/hans.htm", "/c2galst.htm", "/f1galst.htm")


def _from_index_row(entry: dict) -> bool:
    url = ((entry.get("sources") or [{}])[0].get("url") or "")
    return url.endswith(_INDEX_PAGES)


def collect_entries() -> list[dict]:
    entries: list[dict] = []
    skipped_shape = 0
    for json_path in sorted(GALSTER_CACHE.glob("*.json")):
        if json_path.name.startswith("_"):
            continue
        try:
            data = json.loads(json_path.read_text())
        except json.JSONDecodeError as e:
            print(f"  [{json_path.name}] JSON parse error: {e}", file=sys.stderr)
            continue
        # Skip non-coin pages flagged by the per-shape parser
        # (`scripts/lib/galster_parsers/{reign_index,article}.py`).
        # These carry `skip: True` + `skip_reason` and are not coin
        # data — they exist as JSON sidecars purely for cache audit.
        if data.get("skip"):
            skipped_shape += 1
            continue
        # Additional safety filter: filenames prefixed with `ernst_` /
        # `artikler_` are danskmoent.dk narrative ARTICLE pages, not
        # coin-catalog pages. The cache parser sometimes mis-classifies
        # these as `page_shape: standard` when the article happens to
        # parse cleanly (e.g. ernst_f1g50ern reads as a single-coin
        # description). They describe specific specimens of coins that
        # are already represented in their canonical Galster pages
        # (f1g-50 covers ernst_f1g50ern; f1g-71 + f1g-74 cover
        # ernst_14p1524's two coins). Filtering them at the builder
        # level prevents phantom unified entries.
        source_file = data.get("source_file") or json_path.name
        if source_file.startswith(("ernst_", "artikler_")):
            skipped_shape += 1
            continue
        # §9.2: a cast fantasy piece that never existed as a coin — «1
        # Sølvgylden - støbt fantasimønt … Disse mønter, der aldrig har
        # eksisteret, men er senere fantasifostre» (fr/f1g257, fr/f1g258;
        # curator 2026-10-20). The entries already in the seed are removed by
        # data/v2/exclusions/, this only stops a re-harvest emitting them.
        if re.search(r"støbt\s+fantasimønt", (data.get("raw_text_excerpt") or "")[:400],
                     re.IGNORECASE):
            skipped_shape += 1
            continue
        # Sub-variant pages (chr_c3g92 → 92/92A/92B; chr_c3g95 → 95A/95B;
        # parser-emitted `variants: [...]`): emit one entry per variant.
        # Each variant overlays its galster suffix + per-row specs onto
        # the page-level data; catalog_refs gets variant-specific
        # schou/sieg when the variant carries them.
        variants = data.get("variants") or []
        if variants:
            for var in variants:
                var_data = dict(data)
                if var.get("galster"):
                    var_data["galster_number"] = var["galster"]
                var_data["specs"] = {
                    **(data.get("specs") or {}),
                    **{k: v for k, v in {
                        "bruttovaegt_g": var.get("bruttovaegt_g"),
                        "finhed": var.get("finhed"),
                        "finvaegt_g": var.get("finvaegt_g"),
                    }.items() if v is not None},
                }
                # Variant-specific schou / sieg refs override the
                # page-level catalog_refs (which mix all variants).
                var_data["catalog_refs"] = dict(data.get("catalog_refs") or {})
                # Shape D (c2g39): each letter variant carries its own years,
                # and its own Galster number (the page paren names only the
                # first bullet's «39A»).
                if var.get("year_label"):
                    var_data["year_label"] = var["year_label"]
                    if var.get("galster"):
                        var_data["catalog_refs"]["galster"] = var["galster"]
                if var.get("schou"):
                    var_data["catalog_refs"]["schou"] = var["schou"]
                if var.get("sieg"):
                    var_data["catalog_refs"]["sieg"] = var["sieg"]
                entry = build_entry(var_data)
                if entry:
                    if var.get("note"):
                        # «Kendes ikke mere» style annotation from the
                        # variant table — folded into the schema-allowed
                        # `note` field as DE/EN/UK prose (single-language
                        # caveat; downstream curator can refine).
                        caveat = var["note"]
                        entry["note"] = {
                            "de": f"Galster-Variantentabelle: {caveat}",
                            "en": f"Galster variant table: {caveat}",
                            "uk": f"Galster-таблиця варіантів: {caveat}",
                        }
                    entries.append(entry)
            continue
        # Multi-coin page (rigsraad.htm): one entry per coin record.
        if data.get("coins") is not None:
            for coin in data["coins"]:
                entry = build_entry(coin)
                if entry:
                    entries.append(entry)
            continue
        entry = build_entry(data)
        if entry:
            entries.append(entry)
            if entry["id"] in _COPPER_ISSUE:
                entries.append(_split_copper(entry))
        # A second Galster number on the same page (chr/c2g82.htm also
        # carries Galster 83, one bullet each — parse_galster).
        for extra in data.get("extra_coins") or []:
            entry = build_entry(extra)
            if entry:
                entries.append(entry)
    if skipped_shape:
        print(f"  Skipped {skipped_shape} non-coin page(s) (article / reign_index)")
    # An index row (hans.htm / c2galst.htm) only stands in for a coin that has
    # no page. When a page for the same number exists — c2galst.htm lists 173
    # without a link, norge/nc2g173.htm describes it — the page wins.
    page_ids = {e["id"] for e in entries
                if not _from_index_row(e) and not _is_catalogue_row(e)}
    kept = [e for e in entries
            if not (_from_index_row(e) and e["id"] in page_ids)]
    return _fold_catalogue_rows(kept)


# Index tables read only for their catalogue columns (galst_table._ALL_ROWS):
# a row of hansgals.htm adds the Schou / Sømod / Schive / Ernst / Hildebrand /
# Rasmusson / Hauberg numbers it prints to the entry the coin already has (its
# own page, or its hans.htm row) and cites the table as a source. It fills a
# register the entry lacks and adds cross-references to `others`; it never
# replaces a value the entry has. A row with no other entry stands as a coin.
_CATALOGUE_ROW_PAGES = ("/hansgals.htm",)


def _is_catalogue_row(entry: dict) -> bool:
    url = ((entry.get("sources") or [{}])[0].get("url") or "")
    return url.endswith(_CATALOGUE_ROW_PAGES)


def _fold_catalogue_rows(entries: list[dict]) -> list[dict]:
    base = {e["id"]: e for e in entries if not _is_catalogue_row(e)}
    # A page named for its denomination (2nobel.htm, halvrhin.htm) carries the
    # Galster number only in its catalogue: find it by number within the
    # ruler, not by id.
    by_number: dict[tuple, dict] = {}
    for e in base.values():
        g = (e.get("catalog") or {}).get("galster")
        for n in (g if isinstance(g, list) else [g]):
            if n:
                by_number.setdefault((e.get("ruler"), str(n).lower()), e)
    out = [e for e in entries if not _is_catalogue_row(e)]
    for row in (e for e in entries if _is_catalogue_row(e)):
        target = base.get(row["id"]) or by_number.get(
            (row.get("ruler"), str((row.get("catalog") or {}).get("galster")).lower()))
        if target is None:
            out.append(row)
            base[row["id"]] = row
            continue
        cat = target.setdefault("catalog", {})
        for reg, val in (row.get("catalog") or {}).items():
            if reg == "others":
                others = cat.setdefault("others", [])
                # «Ernst# 1940.1» (hans.htm) and «Ernst# 1940 1» are one reference.
                def _k(o):
                    return re.sub(r"[#.\s]+", " ", str(o)).strip()
                seen = {_k(o) for o in others}
                for o in val:
                    if _k(o) not in seen:
                        others.append(o)
            elif cat.get(reg) in (None, "", []):
                cat[reg] = val
        for src in row.get("sources") or []:
            if src not in (target.get("sources") or []):
                target.setdefault("sources", []).append(src)
    return out


_CAPTIONS_FILE = GALSTER_CACHE / "gif_captions.yml"

# Caption metal → seed metals it may describe. «Ag» covers billon: the
# captions print Ag for every silver-alloy coin, the seeds split silver/billon.
_CAPTION_METAL = {"Ag": {"silver", "billon"}, "Au": {"gold"},
                  "Ae/Ag": {"billon", "copper", "silver"}}


def _load_caption_ranges() -> dict[str, list[dict]]:
    """Galster number → hand-transcribed drawing captions naming it
    (galster/gif_captions.yml; SOURCES.md §13.26). One drawing may carry
    several coins, and one number may sit under two captions (G 69 Nobel
    Au + ½ Sølvgylden Ag) — so a list per number."""
    if not _CAPTIONS_FILE.exists():
        return {}
    import yaml
    rows = (yaml.safe_load(_CAPTIONS_FILE.read_text(encoding="utf-8")) or {}).get("captions") or []
    out: dict[str, list[dict]] = {}
    for r in rows:
        nums = r["galster"] if isinstance(r["galster"], list) else [r["galster"]]
        for n in nums:
            out.setdefault(str(n), []).append(r)
    return out


def _captions_for(entry: dict, captions: dict[str, list[dict]]) -> list[dict]:
    """Captions that describe this seed: same Galster number (a seed with a
    bare number also takes a caption of one of its sub-letters, «126» ←
    «126A»), and a caption metal compatible with the seed's metal."""
    g = (entry.get("catalog") or {}).get("galster")
    # a list when the page's type number stands beside its sub-group letter
    # (`_add_titled_type_number`: ['57', '57B'])
    vals = [str(x) for x in (g if isinstance(g, list) else [g])
            if isinstance(x, (str, int))]
    rows: list[dict] = []
    for v in vals:
        rows.extend(r for r in captions.get(v, []) if r not in rows)
    if not rows:
        for v in (v for v in vals if v.isdigit()):
            for k, cs in captions.items():
                if k[:-1] == v and k[-1:].isalpha():
                    rows.extend(r for r in cs if r not in rows)
    metal = entry.get("metal")
    return [r for r in rows
            if metal is None or metal in _CAPTION_METAL.get(r.get("metal"), {metal})]


def _caption_source(cap: dict) -> str:
    return f"danskmoent.dk {cap['page']}"



def _avg_printed(data: dict, avg: float) -> str:
    """The page's own words for the average weight («gennemsnitligt 0,70g»,
    «gennemsnit: 2,11g»), read from the cached page; a reconstruction when
    the page cannot be read."""
    import html as _html
    from lib.galster_parsers.common import _WEIGHT_AVG_RE
    src = data.get("source_file")
    if src:
        p = Path(__file__).resolve().parents[1] / "cache" / "danskmoent" / "galster" / src
        if p.exists():
            raw = p.read_bytes().decode("latin-1")
            text = _html.unescape(re.sub(r"<[^>]+>", " ", raw))
            m = _WEIGHT_AVG_RE.search(text)
            if m:
                return re.sub(r"[ \t]+", " ", m.group(0))
    return f"gennemsnit {avg:.2f} g".replace(".", ",")

def _cite_caption_page(entry: dict, cap: dict) -> None:
    """A caption reading taken from ANOTHER page than the coin's own puts that
    page into `sources` (curator 2026-11-28). A denomination overview stays out
    of `sources` as long as it is only navigation (curator 2026-06-03, see
    `_build_sources`); once one of its drawing captions gives this coin's
    weight or diameter, it is the source of that value and is cited (Galster 6:
    pommgals.htm row + halvpenn.htm caption «ca. 0,14 gr, 12 mm»)."""
    page = cap["page"].lstrip("/")
    srcs = entry.setdefault("sources", [])
    for s in srcs:
        url = s.get("url") or ""
        if url.split("danskmoent.dk/", 1)[-1].lstrip("/").lower() == page.lower():
            return
    srcs.append({"type": "literature",
                 "url": f"https://www.danskmoent.dk/{page}",
                 "ref": f"danskmoent.dk {page}"})


def _held_fields() -> dict[str, set[str]]:
    """Fields each existing Galster seed entry freezes in `_curation_holds`.
    merge_seed restores those values AFTER this builder runs, so a caption
    filler that only looks at the fresh entry would add a second copy of a
    weight the curator already entered (dk-galster-halvrhin, 2026-10-30)."""
    import yaml
    out: dict[str, set[str]] = {}
    for p in sorted((PROJECT_ROOT / "data/v2/seed/galster").glob("*.yml")):
        for c in (yaml.safe_load(p.read_text()) or {}).get("coins") or []:
            holds = c.get("_curation_holds")
            if holds:
                out[c["id"]] = set(holds)
    return out


def apply_caption_ranges(entries: list[dict], captions: dict[str, list[dict]],
                         held: dict[str, set[str]] | None = None) -> int:
    """Fill `weight_range_g` from drawing captions, ONLY when the page text
    gives no single weight (curator 2026-10-21) and the curator has not
    entered one (a held `weight_rough_g`). A weight RANGE the text prints
    stays, and a caption with the same figures is dropped as its duplicate
    (curator 2026-11-05). Stored as a type range, not as
    `weight_rough_g` specimens; the build expands it into a lower- and an
    upper-bound reading (lib/weight_range.range_pairs)."""
    held = held or {}
    n = 0
    for e in entries:
        w = e.get("weight_rough_g")
        # The averages of a find's groups («…, Schou 125», hansg31) are not the
        # type's single weight: the caption stays beside them.
        if w is not None and not (isinstance(w, list) and all(
                ", Schou " in (r.get("source") or "") for r in w)):
            continue
        if "weight_rough_g" in held.get(e.get("id"), ()):
            continue
        # A range the page TEXT prints (parse_extra_specs) stays first; a
        # caption repeating the same figures adds nothing, a caption with
        # other figures is a separate print and is kept beside it (curator
        # 2026-11-05: G52 «ca. 7,0» beside «6,75-7,19»).
        text_ranges = list(e.get("weight_range_g") or [])
        text_figs = {(r["min"], r.get("max")) for r in text_ranges}
        out, seen = [], set()
        for cap in _captions_for(e, captions):
            if not cap.get("weight_min"):
                continue
            key = (cap["weight_min"], cap.get("weight_max"), bool(cap.get("approx")))
            if key in seen:          # the same caption printed in two drawings
                continue
            if (cap["weight_min"], cap.get("weight_max")) in text_figs:
                continue
            seen.add(key)
            out.append({
                "min": cap["weight_min"],
                "max": cap.get("weight_max"),
                "approx": bool(cap.get("approx")),
                "source": _caption_source(cap),
                "url": f"https://www.danskmoent.dk/{cap['image']}",
            })
        if not out:
            continue
        e["weight_range_g"] = text_ranges + out
        for cap in _captions_for(e, captions):
            if any(r["url"] == f"https://www.danskmoent.dk/{cap['image']}" for r in out):
                _cite_caption_page(e, cap)
        # The caption is a source printing the weight: attested. A «ca.»
        # figure is marked approximate «(~)» at render (weight_range.
        # range_marks), not hedged «(?)» (curator 2026-11-28).
        e["weight_rough_verified"] = True
        n += 1
    return n


def apply_caption_diameters(entries: list[dict], captions: dict[str, list[dict]]) -> int:
    """Caption diameter → one `diameter_mm` reading, only where the seed has
    none and the caption row is not `diameter_use: false` (the coin already
    has a diameter from another source; curator 2026-10-21)."""
    n = 0
    for e in entries:
        if e.get("diameter_mm") is not None:
            continue
        for cap in _captions_for(e, captions):
            if cap.get("diameter_mm") and cap.get("diameter_use") is not False:
                e["diameter_mm"] = [{"value": float(cap["diameter_mm"]),
                                     "source": _caption_source(cap)}]
                _cite_caption_page(e, cap)
                n += 1
                break
    return n


_COIN_PAGE_RE = re.compile(r"/((?:chr|fr)/[cf]\d+g[0-9a-z]+)\.htm$", re.I)


def apply_page_specimen_tables(entries: list[dict],
                               held: dict[str, set[str]] | None = None) -> int:
    """Add the specimen weights printed in an image on the coin's OWN
    Galster page (`fr/f1g128.htm` → cache `fr_f1g128.htm`;
    lib.danskmoent_specimen_tables, curator 2026-11-04). Denomination
    overview pages (blaflybs.htm, 1penlybs.htm …) show several coins and
    are not a coin's own page, so they are never read here. Skipped when
    the curator holds `weight_rough_g`."""
    from lib.danskmoent_specimen_tables import readings_for_page
    held = held or {}

    def _pages(e):
        out = []
        for s in e.get("sources") or []:
            m = _COIN_PAGE_RE.search(s.get("url") or "")
            if m:
                out.append(m.group(1).replace("/", "_").lower())
        return out

    per_page: dict[str, int] = {}
    for e in entries:
        for pg in _pages(e):
            per_page[pg] = per_page.get(pg, 0) + 1
    n = 0
    for e in entries:
        if "weight_rough_g" in held.get(e.get("id"), ()):
            continue
        g = (e.get("catalog") or {}).get("galster")
        keys = {f"galster {v}".lower() for v in (g if isinstance(g, list) else [g]) if v}
        readings = []
        for pg in _pages(e):
            readings += readings_for_page(GALSTER_CACHE / f"{pg}.htm", keys, per_page[pg])
        if not readings:
            continue
        existing = e.get("weight_rough_g")
        lst = list(existing) if isinstance(existing, list) else (
            [{"value": float(existing), "source": e["sources"][0]["ref"]}]
            if isinstance(existing, (int, float)) else [])
        e["weight_rough_g"] = lst + readings
        e["weight_rough_verified"] = True
        n += 1
    return n


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    print(f"Collecting Galster pre-1541 entries from {GALSTER_CACHE}...")
    entries = collect_entries()
    for e in entries:
        e["ruler"] = _PAGE_RULERS.get(e["id"], e.get("ruler"))
    captions = _load_caption_ranges()
    n_cap = apply_caption_ranges(entries, captions, _held_fields())
    print(f"  Illustration-caption weight ranges applied: {n_cap}")
    n_dia = apply_caption_diameters(entries, captions)
    print(f"  Illustration-caption diameters applied: {n_dia}")
    n_tab = apply_page_specimen_tables(entries, _held_fields())
    print(f"  Specimen tables (images on the coin's own page): {n_tab}")
    entries.sort(key=lambda e: (e.get("year_first", 9999), e.get("id", "")))

    from collections import Counter
    by_ruler = Counter(e.get("ruler") or "?" for e in entries)
    by_mint = Counter(" + ".join(e["mint"]) if isinstance(e.get("mint"), list)
                      else (e.get("mint") or "?") for e in entries)
    by_realm = Counter(str(e.get("issuing_entity")) for e in entries)
    by_metal = Counter(e.get("metal") for e in entries)
    print(f"\nTotal entries: {len(entries)}")
    print(f"By ruler:  {dict(by_ruler.most_common())}")
    print(f"By mint:   {dict(by_mint.most_common(15))}")
    print(f"By realm:  {dict(by_realm.most_common())}")
    print(f"By metal:  {dict(by_metal.most_common())}")

    scope_note = (
        "§AZ Tier 2 — danskmoent.dk Galster-page harvest. Covers Christian "
        "II + Frederik I + Christian III pre-1541 (Hede 1971 doesn't "
        "catalogue these). Parallel source to v2/seed/bruun/ (Tier 1) "
        "and v2/seed/hede/ (existing main). §BF promotion uses all three."
    )
    write_v2_seed(
        entries,
        source_name="galster",
        source_label=(
            "danskmoent.dk Galster-page series (Christian II + Frederik I "
            "indexes + Christian III pre-1541)"
        ),
        scope_note=scope_note,
        dry_run=args.dry_run,
        extra_top_level={
            "scope_year_from": YEAR_FROM,
            "scope_year_to": YEAR_TO,
        },
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
