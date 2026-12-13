#!/usr/bin/env python3
"""Hauberg, «Danmarks Myntvæsen i Tidsrummet 1377-1481» (Aarbøger for nordisk
Oldkyndighed og Historie 1886, s. 135-189) — Phase 3 SEED.

One entry per figure of Hauberg's catalogue (Fig. 1-25): Flensborg (Fig. 1-4,
`flensborg_medieval`), Ribe (Fig. 5, `ribe_medieval`), Erik af Pommern
(Fig. 6-19), Christopher af Bayern (Fig. 20-22), the interregnum of 1448
(Fig. 23-24) and Christiern I (Fig. 25), all three `danish_realm`. A figure
that covers several mints (Fig. 7-9 sterlings, Fig. 11-15 copper, Fig. 18-19
gros) is split per mint, each with its own legend list.

Per entry: the weight Hauberg prints after «V.» (a single value or a range),
the fineness he states in Lod / Gren of 288 Gren to the mark (the Mynt-
Guardein Groth assays of the Lund and Næstved sterlings, s. 165; the
crown bracteate and the gros «3 Lod 10 Gren», s. 167 / 178; Christopher's
Korshvid «6-lødig», s. 183; the interregnum Hvid «4 Lod 7 Gren», s. 185;
Christiern I's Hvid «4 Lod 15 Gren», s. 187), Hauberg's dating, and his
term for the denomination in the citation label together with the number
of legend variants he lists. Not taken over: the 1424 convention's
prescribed standards for the Søsling (11¼-lødig, 168 to the mark) and the
hollow penny (7¼-lødig, 696) — an ordinance's target, not a coin's
fineness; Holmboe's estimates (footnotes, s. 181 / 185); the find lists;
the gold piédfort of the Lund sterling (s. 166, §9.3 off-strike).

Hauberg prints no catalogue numbers (Thomsen is cited only as a find
publication), so no `catalog` is written: his figure numbers would collide
with the «Hauberg#» register of the Galster seeds (Hauberg 1906). The
nominal follows the Lindahl / Jesse seeds where the denomination is the
same coin; Hauberg's own term stays in the label. Fig. 3 keeps his
«Topenning» (Galster 1942 disputes it) — not silently corrected.

Text checked against the page images (kb.py image hauberg-1886 <page>);
the journal copy is cited (printed page = PDF page + 134).

Usage::

    python scripts/maintenance/build_hauberg_1886_seed.py [--dry-run]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lib.v2_seed_writer import write_v2_seed  # noqa: E402
from lib import uncertainty as unc  # noqa: E402

SOURCE = "hauberg"
URL = "https://archive.org/details/y1886a87aarbger00norduoft"
CITE = "Hauberg 1886 (Aarbøger 1886)"


def _lod(lod: float, gren: float = 0) -> float:
    """Lod / Gren to a fraction: 16 Lod × 18 Gren = 288 Gren to the mark."""
    return round((lod * 18 + gren) / 288, 5)


# key, fig, Hauberg's term, nominal, ruler, mint, mint printed on the coin?,
# (year_first, year_last), page (catalogue entry), weight: float | (min, max),
# legends, fineness [(value, page, as_printed)], metal or None
TYPES = [
    ("flensborg-firepenning-neldeblad", "1", "Firepenning (Wittenpenning)",
     "1 Witten", None, "Flensburg", True, (1379, 1379), 153, 1.27, 1, [], None),
    ("flensborg-firepenning", "2", "Firepenning", "1 Witten", None,
     "Flensburg", True, (1388, 1395), 154, 1.25, 7, [], None),
    ("flensborg-topenning", "3", "Topenning", "1 Topenning", None,
     "Flensburg", True, (1388, 1395), 154, 0.38, 3, [], None),
    ("flensborg-trepenning", "4", "Trepenning", "1 Dreling", None,
     "Flensburg", True, (1403, 1403), 155, 0.84, 4, [], None),
    ("ribe-firepenning", "5", "Firepenning (Wittenpenning)", "1 Witten",
     None, "Ribe", True, (1380, 1390), 156, 1.23, 5, [], None),
    ("naestved-firepenning", "6", "Firepenning", "1 Witten", "Erik VII",
     "Næstved", True, (1400, 1402), 158, 1.15, 1, [], None),
    ("lund-sterling", "7", "Sterling eller Engelsk. Trepenning", "1 Sterling",
     "Erik VII", "Lund", True, (1405, 1405), 162, (0.75, 1.0), 10,
     [(_lod(8, 13), 165, "8 Lod 13 Gren")], "silver"),
    ("naestved-sterling", "8", "Sterling eller Engelsk. Trepenning",
     "1 Sterling", "Erik VII", "Næstved", True, (1405, 1405), 162,
     (0.75, 1.0), 12, [(_lod(9, 12.5), 165, "9 Lod 12½ Gren")], "silver"),
    ("sterling-uden-myntsted", "9", "Sterling eller Engelsk. Trepenning",
     "1 Sterling", "Erik VII", None, False, (1405, 1405), 163, (0.75, 1.0),
     1, [], None),
    ("brakteat-krone", "10", "Penning (Brakteat med Krone)", "1 Hulpenning",
     "Erik VII", None, False, (1405, 1424), 166, (0.25, 0.30), None,
     [(_lod(3, 10), 167, "3 Lod 10 Gren")], "billon"),
    ("lund-kobber", "11-15", "Penning af Kobber", "1 Kobbersterling",
     "Erik VII", "Lund", True, (1422, 1422), 168, (1.10, 1.35), 7, [],
     "copper"),
    ("naestved-kobber", "11-15", "Penning af Kobber", "1 Kobbersterling",
     "Erik VII", "Næstved", True, (1422, 1422), 168, (1.10, 1.35), 8, [],
     "copper"),
    ("odense-kobber", "11-15", "Penning af Kobber", "1 Kobbersterling",
     "Erik VII", "Odense", True, (1422, 1422), 168, (1.10, 1.35), 4, [],
     "copper"),
    ("randers-kobber", "11-15", "Penning af Kobber", "1 Kobbersterling",
     "Erik VII", "Randers", True, (1422, 1422), 168, (1.10, 1.35), 1, [],
     "copper"),
    ("lund-soesling", "16", "Halvskilling eller Søsling. Sexpenning",
     "1 Søsling", "Erik VII", "Lund", True, (1424, 1424), 173, 1.20, 4, [],
     None),
    ("brakteat-lebard", "17", "Brakteat. Penning", "1 Hulpenning",
     "Erik VII", None, False, (1424, 1424), 173, (0.30, 0.38), None, [],
     None),
    ("lund-gros", "18-19", "Gros. Nipenning", "1 Gros", "Erik VII", "Lund",
     True, (1439, 1439), 176, (1.50, 1.60), 9,
     [(_lod(3, 10), 178, "3 Lod 10 Gren")], "billon"),
    ("gurre-gros", "18-19", "Gros. Nipenning", "1 Gros", "Erik VII", "Gurre",
     True, (1439, 1439), 177, (1.50, 1.60), 26,
     [(_lod(3, 10), 178, "3 Lod 10 Gren")], "billon"),
    ("malmoe-sterling", "20", "Sterling. Trepenning", "1 Sterling",
     "Christoffer III", "Malmø", True, (1439, 1448), 179, 0.75, 3, [], None),
    ("skilling-christopher", "21", "Skilling. Tolvpenning", "1 Skilling",
     "Christoffer III", "Malmø", False, (1439, 1448), 180, 2.40, 13, [],
     None),
    ("malmoe-korshvid", "22", "Korshvid. Firepenning", "1 Hvid",
     "Christoffer III", "Malmø", True, (1439, 1448), 182, 0.97, 23,
     [(_lod(6), 183, "6-lødig")], "billon"),
    ("interregnum-skilling", "23", "Skilling", "1 Skilling", None, None,
     False, (1448, 1448), 184, 2.65, 4, [], None),
    ("interregnum-malmoe-hvid", "24", "Hvid", "1 Hvid", None, "Malmø", True,
     (1448, 1448), 184, 0.85, 4, [(_lod(4, 7), 185, "4 Lod 7 Gren")],
     "billon"),
    ("christian-malmoe-hvid", "25", "Hvid", "1 Hvid", "Christian I", "Malmø",
     True, (1448, 1481), 185, (0.85, 1.05), 45,
     [(_lod(4, 15), 187, "4 Lod 15 Gren")], "billon"),
]

# Hauberg's own dating, verbatim from the page (how, as_printed); the reigns
# where he names no year (s. 183: «Det er ikke muligt at angive noget bestemt
# Aar»).
_DATING_PRINTED = {
    "flensborg-firepenning-neldeblad": (
        "after", "den er sikkert udmyntet i en nær Tid derefter [1379]"),
    "flensborg-firepenning": ("possibly", "Formentlig i Tiden 1388-1395"),
    "flensborg-topenning": ("possibly", "Formentlig i Tiden 1388-1395"),
    "flensborg-trepenning": (
        "circa", "utvivlsomt maa være samtidig med eller kun lidt yngre end "
                 "disse [Dreilinge, 6te Februar 1403]"),
    "ribe-firepenning": (
        "possibly", "maa Udmyntningen sandsynligvis have fundet Sted i Tiden "
                    "1380—1390"),
    "naestved-firepenning": ("circa", "nærmest fra Tiden 1400 — 1402"),
    "lund-sterling": ("after", "vistnok fra Aar 1405"),
    "naestved-sterling": ("after", "vistnok fra Aar 1405"),
    "sterling-uden-myntsted": ("after", "vistnok fra Aar 1405"),
    "brakteat-krone": (
        "window", "Sterlingene og Krone-Brakteaterne have været samtidige; "
                  "gangbar Mynt endnu paa den Tid [1424]"),
    "lund-kobber": ("after", "Vistnok fra Aaret 1422"),
    "naestved-kobber": ("after", "Vistnok fra Aaret 1422"),
    "odense-kobber": ("after", "Vistnok fra Aaret 1422"),
    "randers-kobber": ("after", "Vistnok fra Aaret 1422"),
    "lund-soesling": ("after", "afsluttede den 8de October 1424 en "
                               "Overenskomst"),
    "brakteat-lebard": ("after", "afsluttede den 8de October 1424 en "
                                 "Overenskomst"),
    "lund-gros": ("text_year", "Der siges udtrykkelig i Klagen over ham Aar "
                               "1439, at de »nu« ere gjængse i Riget"),
    "gurre-gros": ("text_year", "Der siges udtrykkelig i Klagen over ham Aar "
                                "1439, at de »nu« ere gjængse i Riget"),
    "malmoe-sterling": ("reign", None),
    "skilling-christopher": ("reign", None),
    "malmoe-korshvid": ("reign", None),
    "interregnum-skilling": (
        "attributed", "Interregnum. 6. Januar til 28. September 1448."),
    "interregnum-malmoe-hvid": (
        "attributed", "Interregnum. 6. Januar til 28. September 1448."),
    "christian-malmoe-hvid": ("reign", None),
}

# The skilling names no mint; Hauberg (s. 179) makes Malmø the realm's only
# mint under Christopher.
_MINT_FROM_TEXT = {
    "skilling-christopher": "Malmø var herefter i en lang Aarrække Rigets "
                            "eneste Myntsted",
}

# An assay Hauberg states only of the better pieces, not of the type: «(~)»
# with his words (s. 167; curator 2026-12-13).
_FIN_APPROX = {
    "brakteat-krone": {
        "de": f"[b]{CITE}, s. 167[/b] gibt den Wert für die besseren Stücke, nicht für den ganzen Typ: [i]«Krone-Brakteater af forholdsvis god Gehalt ere kun 3 Lod 10 Gren lødige»[/i] (dt.: «Kronenbrakteaten von verhältnismäßig gutem Gehalt sind nur 3 Lot 10 Grän fein»); einige sind [i]«endog af næsten rent Kobber»[/i] (dt.: «sogar aus fast reinem Kupfer»).",
        "en": f"[b]{CITE}, s. 167[/b] gives the value for the better pieces, not for the whole type: [i]«Krone-Brakteater af forholdsvis god Gehalt ere kun 3 Lod 10 Gren lødige»[/i] (transl.: «crown bracteates of relatively good alloy are only 3 Lod 10 Gren fine»); some are [i]«endog af næsten rent Kobber»[/i] (transl.: «even of almost pure copper»).",
        "uk": f"[b]{CITE}, s. 167[/b] подає значення для кращих монет, а не для всього типу: [i]«Krone-Brakteater af forholdsvis god Gehalt ere kun 3 Lod 10 Gren lødige»[/i] (перекл.: «брактеати з короною порівняно доброї проби мають лише 3 лоти 10 гренів»); деякі [i]«endog af næsten rent Kobber»[/i] (перекл.: «навіть з майже чистої міді»).",
        "da": f"[b]{CITE}, s. 167[/b] angiver værdien for de bedre stykker, ikke for hele typen: [i]«Krone-Brakteater af forholdsvis god Gehalt ere kun 3 Lod 10 Gren lødige»[/i]; nogle er [i]«endog af næsten rent Kobber»[/i].",
    },
}

_COPPER_PRINTED = "Penning af Kobber"


# Types whose figure and weight stand on the page before the catalogue
# entry: Fig. 9 and «V. 0,75—1 Gr.» on s. 162, the legend line «Uden
# Angivelse af Myntsted» on s. 163 (curator 2026-12-08).
_FIG_PAGE = {"sterling-uden-myntsted": 162}


def _label(page: int, fig: str, term: str, legends: int | None,
           fig_page: int | None = None) -> str:
    leg = f", {legends} Omskrifter" if legends else ""
    pages = f"{fig_page}–{page}" if fig_page and fig_page != page else f"{page}"
    return f"{CITE}, s. {pages}, Fig. {fig} («{term}»){leg}"


def collect() -> list[dict]:
    coins = []
    for (key, fig, term, nominal, ruler, mint, mint_on_coin, (y0, y1), page,
         weight, legends, fins, metal) in TYPES:
        fig_page = _FIG_PAGE.get(key)
        label = _label(page, fig, term, legends, fig_page)
        wlabel = f"{CITE}, s. {fig_page or page}"
        entry = {
            "id": f"{SOURCE}-1886-{key}",
            "fuss": "seed_unsorted",
            "phase": SOURCE,
            "kind": "kurant",
            "nominal": nominal,
            "year_label": f"{y0}" if y0 == y1 else f"{y0}-{y1}",
            "year_first": y0,
            "year_last": y1,
            "year_ranges": [[y0, y1]],
            "year_verified": False,
            "ruler": ruler,
            "mint": mint,
            "mint_verified": bool(mint and mint_on_coin),
            "metal": metal,
            "metal_verified": metal is not None,
            "fineness": [{"value": v, "source": f"{CITE}, s. {p}",
                          **({"approximate": dict(_FIN_APPROX[key])}
                             if key in _FIN_APPROX else {})}
                         for v, p, _ in fins] or None,
            "fineness_verified": bool(fins),
            "weight_rough_g": (None if isinstance(weight, tuple)
                               else [{"value": weight, "source": wlabel}]),
            "weight_rough_verified": weight is not None,
            "issuing_entity": ("flensborg_medieval" if key.startswith("flensborg-")
                               else "ribe_medieval" if key.startswith("ribe-")
                               else "danish_realm"),
            "verified": False,
            "sources": [{"type": "literature", "url": URL, "ref": label}],
        }
        if isinstance(weight, tuple):
            entry["weight_range_g"] = [{"min": weight[0], "max": weight[1],
                                        "source": wlabel}]
        if mint and not mint_on_coin:
            unc.add(entry, "mint", "other_page", SOURCE,
                    as_printed=_MINT_FROM_TEXT[key], value=mint)
        how, printed = _DATING_PRINTED[key]
        unc.add(entry, "year", how, SOURCE, as_printed=printed,
                value=unc.year_value(y0, y1))
        coins.append(entry)
    return coins


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    coins = collect()
    for c in coins:
        print(f"  {c['id']:<44} {c['nominal']:<16} {str(c['mint']):<10} {c['year_label']}")
    stats = write_v2_seed(
        coins, SOURCE,
        "Hauberg, P.: Danmarks Myntvæsen i Tidsrummet 1377-1481, Aarbøger for "
        "nordisk Oldkyndighed og Historie 1886, s. 135-189 — weights, legend "
        "counts, finenesses and datings per figure (archive.org "
        "y1886a87aarbger00norduoft).",
        source_label=SOURCE,
        dry_run=args.dry_run,
    )
    for ent, s in sorted(stats["per_entity"].items()):
        print(f"  {ent:<20} {s}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
