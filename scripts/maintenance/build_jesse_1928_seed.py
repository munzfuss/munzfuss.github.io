#!/usr/bin/env python3
"""Jesse, «Der wendische Münzverein» (Lübeck 1928), catalogue — Phase 3 SEED.

The «Münzbeschreibung» (S. 222–268) for the coins of our entities from the
Witten period on: the Flensburg town coins (Nr. 339, 340a, 340b, 371, 427 →
`flensborg_medieval`, as the Lindahl seed routes them), the Ribe Witten Jesse
gives to Margarete (Nr. 692 → `ribe_medieval`, the mint's own entity, as
Lindahl and Galster 1942 route the same coin), and the Danish crown coins of
Erik VII, Christoph III and Christian I (Nr. 484, 485, 693–699, 703–706 →
`danish_realm`).

Not seeded: the pre-Witten Danish coins (Nr. 687–691), the Holstein towns
(Nr. 341–345: Kiel, Rendsburg, Itzehoe, Oldesloe), Swedish coins (Nr. 700–702),
Wisby (Nr. 707–710) and Christian II's Kupferklippe (Nr. 711, no weight).

**Every weight carries the basis Jesse prints for it** in its source label
(«Jesse 1928, S. 267 (Aarb. 1886 S. 158, 6)»): most Danish weights are taken
from Hauberg's catalogue (Aarbøger for nordisk Oldkyndighed 1886, Jesse's
«Aarb. 1886» and the following «Ebd.»), so they are Hauberg's figures cited by
Jesse, not Jesse's own weighings; Lange, Lelkendorf, Kl. Woltditz, Elmenhorst
and Slg. Nöbbe likewise. Where Jesse prints two bases with two weights
(Nr. 484, 692), each is its own reading.

**Nominals** use the project's spelling of the same coin in the Lindahl /
Galster seeds (Witten, Viertelwitten, Dreling, Søsling, Hulpenning,
Kobbersterling, Gros, Skilling, Hvid), so the merger can match; Jesse's own
word for each is kept in the table comment. Where Jesse names a DIFFERENT
denomination than Lindahl for the same Jesse number, Jesse's is written
(Nr. 693 «Sechsling», Lindahl «Witten»; Nr. 485 «Hohlpfennig», Lindahl
«Lebard»).

**Years** are Jesse's dating, all `year_verified: false`:
- the section heading where the entry gives none (Nr. 339/340: «4. Die
  Wittenprägung vor Begründung des Münzvereins», upper bound 1379 = the
  Münzverein; lower bound 1359, the first mention of Flensburg money in Jesse's
  text S. 86 «Flensburger Geld wurde schon 1359 in Lübeck … einer Prüfung
  unterzogen» — the page the entry itself cites, «S. 79 u. 86»);
- Nr. 371 «5. Die Wittenprägung nach den Rezessen von 1379 und 1381»; Nr. 427
  «Sechslinge vom Beginn des 15. Jahrhunderts»; Nr. 484/485 «13. Prägungen
  nach den Verträgen von 1424/25»;
- the entry's own text where it dates (Nr. 692 «nach 1396», Nr. 696 «vor
  1424»), else the ruler's reign as Jesse prints it.

Page = printed page (pdf − 10), each entry read on the page image
(`kb.py image jesse-1928 <page>`): the text layer interleaves the columns and
detaches weights from their numbers (S. 267: the OCR puts 1,15 g after Nr. 694
and calls Nr. 693 a Witten; the image has 693 «Sechsling v. Nestved», 1,15 g).

The catalogue is not online (coingallery.de reproduces the text part only);
the copy is the curator's PDF (corpus `jesse-1928`), so the sources carry no
URL.

Usage::

    python scripts/maintenance/build_jesse_1928_seed.py [--dry-run]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lib.v2_seed_writer import write_v2_seed  # noqa: E402
from lib import uncertainty as unc  # noqa: E402

SOURCE = "jesse"
CITE = "Jesse 1928"

# key, Jesse no, nominal (Jesse's word), ruler, mint, mint certain?,
# (year_first, year_last), (how, as_printed), page,
# weights: list of (value | (min, max), basis), catalogue {register: value},
# others (bare refs), entity
TYPES = [
    ("flensborg-witten", "339", "1 Witten", None, "Flensborg", True,
     (1359, 1379), ("window", "4. Die Wittenprägung vor Begründung des Münzvereins"), 240,
     [((1.19, 1.25), "Lange 6a, Aarbøger 1886 S. 154, 2")], {"lange": "6a"}, [],
     "flensborg_medieval"),
    # «Viertel Witten. — 2 springende Löwen l.»
    ("flensborg-viertelwitten-340a", "340a", "1 Viertelwitten", None, "Flensborg", True,
     (1359, 1379), ("window", "4. Die Wittenprägung vor Begründung des Münzvereins"), 240,
     [(0.42, "Lange 6c")], {"lange": "6c"}, [], "flensborg_medieval"),
    # «Desgl. — 2 stehende Löwen.»
    ("flensborg-viertelwitten-340b", "340b", "1 Viertelwitten", None, "Flensborg", True,
     (1359, 1379), ("window", "4. Die Wittenprägung vor Begründung des Münzvereins"), 240,
     [(0.39, "Lange, Nachtrag S. 269, 6d")], {"lange": "6d"}, [], "flensborg_medieval"),
    ("flensborg-witten-naeldeblad", "371", "1 Witten", None, "Flensborg", True,
     (1379, 1379), ("after", "5. Die Wittenprägung nach den Rezessen von 1379 und 1381"), 242,
     [(1.27, "Aarb. 1886 S. 153, 1; Slg. Nöbbe")], {}, [], "flensborg_medieval"),
    # «Flensburg, Dreiling.» «0,95 u. 0,84 g»
    ("flensborg-dreling", "427", "1 Dreling", None, "Flensborg", True,
     (1400, 1400), ("circa", "Sechslinge vom Beginn des 15. Jahrhunderts"), 246,
     [(0.95, "Lange 6b, Aarb. 1886 S. 155, 4"), (0.84, "Lange 6b, Aarb. 1886 S. 155, 4")],
     {"lange": "6b"}, [], "flensborg_medieval"),
    # «Margarete v. Dänemark nach 1396, Witten von Ribe.»
    ("ribe-witten", "692", "1 Witten", "Margrethe I", "Ribe", True,
     (1396, 1396), ("after", "nach 1396"), 267,
     [(1.3, "Lelkendorf 13"), (1.23, "Aarb. 1886 S. 156, 5")], {}, [],
     "ribe_medieval"),
    # «Dänemark, Erich v. Pommern 1396—1439, Sechsling v. Nestved.»
    ("naestved-soesling", "693", "1 Søsling", "Erik VII", "Næstved", True,
     (1396, 1439), ("reign", "1396—1439"), 267,
     [(1.15, "Aarb. 1886 S. 158, 6; Kopenhagen")], {}, [], "danish_realm"),
    # «Desgl., Witten (hvid) von Nestved.»
    ("naestved-witten", "694", "1 Witten", "Erik VII", "Næstved", True,
     (1396, 1439), ("reign", "1396—1439"), 267,
     [((0.75, 1.0), "Aarb. 1886 S. 160, 8")], {}, [], "danish_realm"),
    # «Desgl., Sterling (Engelsk) von Lund.»
    ("lund-sterling", "695", "1 Sterling", "Erik VII", "Lund", True,
     (1396, 1439), ("reign", "1396—1439"), 267,
     [((0.75, 1.0), "Aarb. 1886 S. 160, 7")], {"thomsen": "11079"}, [], "danish_realm"),
    # «Desgl., Hohlpfennig vor 1424.»
    ("hulpenning", "696", "1 Hulpenning", "Erik VII", None, False,
     (1396, 1424), ("window", "vor 1424"), 267,
     [((0.25, 0.30), "Aarb. 1886 S. 166, 10")], {"thomsen": ["11095", "11097"]}, [],
     "danish_realm"),
    # «Desgl., Kupferner Sterling von Lund.»
    ("lund-kobbersterling", "697", "1 Kobbersterling", "Erik VII", "Lund", True,
     (1396, 1439), ("reign", "1396—1439"), 267,
     [((1.10, 1.35), "Aarb. 1886 S. 168, 11 u. 14")], {"thomsen": "11083"}, [],
     "danish_realm"),
    # «Desgl., ebenso von Nestved.»
    ("naestved-kobbersterling", "698", "1 Kobbersterling", "Erik VII", "Næstved", True,
     (1396, 1439), ("reign", "1396—1439"), 267,
     [((1.10, 1.35), "Aarb. 1886 S. 168, 11 u. 14")], {"thomsen": "11088"}, [],
     "danish_realm"),
    # «Desgl., Groschen von Gurre.»
    ("gurre-gros", "699", "1 Gros", "Erik VII", "Gurre", True,
     (1396, 1439), ("reign", "1396—1439"), 267,
     [((1.5, 1.6), "Aarb. 1886 S. 176, 18 u. 19")], {}, [], "danish_realm"),
    # «Dänemark, Erich v. Pommern, Sechsling von Lund.»
    ("lund-soesling", "484", "1 Søsling", "Erik VII", "Lund", True,
     (1424, 1424), ("after", "13. Prägungen nach den Verträgen von 1424/25"), 250,
     [(1.2, "Aarb. 1886 S. 173, 16"), (1.33, "Kl. Woltd. 134"), (1.34, "Elmenhorst 174")],
     {}, ["Hildebrand 669"], "danish_realm"),
    # «Desgl. Hohlpfennig. — Leopard l. im Strahlenrand.» — «Desgl.» = the
    # Lund Sechsling above; the mint itself is not named.
    ("hulpenning-leopard", "485", "1 Hulpenning", "Erik VII", "Lund", False,
     (1424, 1424), ("after", "13. Prägungen nach den Verträgen von 1424/25"), 250,
     [((0.3, 0.38), "Aarb. 17")], {}, ["Hildebrand 670"], "danish_realm"),
    # «Dänemark, Christoph v. Baiern 1440—48, Witten von Malmö.»
    ("malmoe-hvid-christoffer", "703", "1 Hvid", "Christoffer III", "Malmø", True,
     (1440, 1448), ("reign", "1440—48"), 268,
     [(0.97, "Aarb. 1886 S. 182, 22")], {"thomsen": "11106"}, [], "danish_realm"),
    # «Desgl., Sterling von Malmö.»
    ("malmoe-sterling", "704", "1 Sterling", "Christoffer III", "Malmø", True,
     (1440, 1448), ("reign", "1440—48"), 268,
     [(0.75, "Aarb. 1886 S. 179, 20")], {"thomsen": "11101"}, [], "danish_realm"),
    # «Desgl., Schilling zu 12 Pfennig.» — no mint named.
    ("skilling-christoffer", "705", "1 Skilling", "Christoffer III", None, False,
     (1440, 1448), ("reign", "1440—48"), 268,
     [(2.4, "Aarb. 1886 S. 180f, 21")], {"thomsen": "11102"}, [], "danish_realm"),
    # «Desgl., Christian I. 1448—81, Witten von Malmö.»
    ("malmoe-hvid-christian", "706", "1 Hvid", "Christian I", "Malmø", True,
     (1448, 1481), ("reign", "1448—81"), 268,
     [((0.85, 1.05), "Aarb. 1886 S. 185, 25")], {"thomsen": "11137"}, [], "danish_realm"),
]


def _label(page: int, basis: str | None = None) -> str:
    base = f"{CITE}, S. {page}"
    return f"{base} ({basis})" if basis else base


def collect() -> list[dict]:
    coins = []
    for (key, jno, nominal, ruler, mint, mint_sure, (y0, y1), (how, printed),
         page, weights, cat, others, entity) in TYPES:
        singles = [{"value": w, "source": _label(page, b)}
                   for w, b in weights if not isinstance(w, tuple)]
        ranges = [{"min": w[0], "max": w[1], "source": _label(page, b)}
                  for w, b in weights if isinstance(w, tuple)]
        catalog = {"jesse": jno, **cat}
        if others:
            catalog["others"] = list(others)
        entry = {
            "id": f"{SOURCE}-1928-{key}",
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
            "mint_verified": mint_sure,
            "catalog": catalog,
            "weight_rough_g": singles or None,
            "weight_rough_verified": bool(singles or ranges),
            "issuing_entity": entity,
            "verified": False,
            "sources": [{"type": "literature", "url": None,
                         "ref": f"{CITE}, S. {page}, Nr. {jno}"}],
        }
        if ranges:
            entry["weight_range_g"] = ranges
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
        print(f"  {c['id']:<44} {c['nominal']:<18} {str(c['mint']):<12} {c['year_label']}")
    stats = write_v2_seed(
        coins, SOURCE,
        "Jesse, Wilhelm: Der wendische Münzverein (Lübeck 1928), Münzbeschreibung "
        "S. 222-268 — weights with the basis Jesse cites (curator's PDF, corpus jesse-1928).",
        source_label=SOURCE,
        dry_run=args.dry_run,
    )
    for ent, s in sorted(stats["per_entity"].items()):
        print(f"  {ent:<20} {s}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
