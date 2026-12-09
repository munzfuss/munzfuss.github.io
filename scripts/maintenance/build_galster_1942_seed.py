#!/usr/bin/env python3
"""Galster, «Møntfundet fra Aarhus 1908 og samtidige danske Møntfund»
(Nordisk Numismatisk Årsskrift 1942, s. 99-138) — Phase 3 SEED.

The Aarhus (Lilletorv) hoard of 4 December 1908, 5759 coins. danskmoent.dk
reproduces the Danish part of Galster's catalogue only (Ribe, Flensborg,
nr 1-5) plus the dating discussion; the Holstein and German coins of the hoard
and the survey of the other 26 finds are left out there (corpus record
`galster-1942-aarhus`). One entry per coin type: the number of specimens in
the hoard (written into the source ref — the schema has no count field), the
weight range and/or the average Galster prints, the Jesse number, and his
dating in parentheses after the denomination.

Read from danskmoent's reproduction, which carries no print pagination — the
reproduction is the cited source (cite what you read, curator 2026-10-12),
the locator is Galster's hoard number («nr 2»).

Source id `galster_1942`, coin ids `galster1942-aarhus-<key>`: the existing
`galster` source (danskmoent Galster type pages) owns both the `galster`
source dir and the `galster-` / `dk-galster-` id prefixes, which the merger
maps to the source label «galster» (merge_seeds_cross_source.py
_source_label_for_id) — an id starting `galster-` would be mislabelled.

Flensborg coins go to `flensborg_medieval`, the Ribe witten to
`ribe_medieval`, as in build_lindahl_1955_seed.py. No legends are written
(the Lindahl and Galster seeds carry none). Years are Galster's
(«før 1379/81», «efter 1392», Ribe «før 1381»), all `year_verified: false`
with his words as `as_printed` («før …» as `attributed`: the uncertainty vocabulary has no «before» kind; «efter …» as `after`). The year spans follow the Lindahl seed for
the same types where Galster gives only one bound.

Galster's opening remark (reproduction): «De i den følgende Beskrivelse af
Mønterne anførte Dateringer slutter sig nøje til Hanserecesserne efter Jesses
Bestemmelser, uanset at de i nogle Tilfælde maa drages i Tvivl» — the
datings in the headings are Jesse's recess datings as Galster takes them.

Usage::

    python scripts/maintenance/build_galster_1942_seed.py [--dry-run]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lib.v2_seed_writer import write_v2_seed  # noqa: E402
from lib import uncertainty as unc  # noqa: E402
from lib.weight_range import average_reason  # noqa: E402

SOURCE = "galster_1942"
ID_PREFIX = "galster1942-aarhus"
URL = "https://www.danskmoent.dk/galster/gals1908.htm"
CITE = "Galster 1942 (NNÅ 1942)"

# key, nominal, mint, (year_first, year_last), hoard nr, Jesse, specimens,
# weight range (min, max) or None, averages [(value, printed)] , single
# weights [(value, printed)], dating (how, as printed)
TYPES = [
    ("ribe-witten", "1 Witten", "Ribe", (1373, 1381), 1, "692", 13,
     (1.13, 1.30), [(1.21, "gn. 1,21 g")], [],
     ("attributed", "før 1381")),
    ("flensborg-witten-leoparder", "1 Witten", "Flensborg", (1350, 1381), 2, "339", 57,
     (1.09, 1.33), [(1.29, "gn. 1,29 g")], [],
     ("attributed", "før 1379/81")),
    ("flensborg-viertelwitten", "1 Viertelwitten", "Flensborg", (1350, 1381), 3, "340", 3,
     (0.28, 0.41), [], [],
     ("attributed", "før 1379/81")),
    ("flensborg-witten-naeldeblad", "1 Witten", "Flensborg", (1379, 1379), 4, "371", 2,
     None, [], [],
     ("after", "efter 1379/81")),
    # One entry, as Lindahl's seed models Jesse 427: Galster's two weight
    # groups are two average readings, each quoting the group it belongs to;
    # «tungeste Ex. 1,18 g» (of the second group) a single weighing.
    ("flensborg-dreling", "1 Dreling", "Flensborg", (1392, 1392), 5, "427", 116,
     None,
     [(1.01, "Variant uden … 32 Ex., vejer gn. 1,01 g"),
      (0.92, "de øvrige vejer gn. 0,92 g")],
     [(1.18, "tungeste Ex. 1,18 g")],
     ("after", "efter 1392")),
]


def _label(nr: int) -> str:
    return f"{CITE}, nr {nr}"


def collect() -> list[dict]:
    coins = []
    for (key, nominal, mint, (y0, y1), nr, jesse, n_ex, rng, avgs, singles,
         (how, printed)) in TYPES:
        label = _label(nr)
        readings = [{"value": v, "source": label,
                     "approximate": average_reason(label, p, v)} for v, p in avgs]
        readings += [{"value": v, "source": label,
                      **({"extreme": "max"} if p.startswith("tungeste") else {})}
                     for v, p in singles]
        entry = {
            "id": f"{ID_PREFIX}-{key}",
            "fuss": "seed_unsorted",
            "phase": SOURCE,
            "kind": "kurant",
            "nominal": nominal,
            "year_label": f"{y0}" if y0 == y1 else f"{y0}-{y1}",
            "year_first": y0,
            "year_last": y1,
            "year_ranges": [[y0, y1]],
            "year_verified": False,
            "ruler": None,
            "mint": mint,
            "mint_verified": True,
            "catalog": {"jesse": jesse},
            "metal": None,
            "metal_verified": False,
            "fineness": None,
            "fineness_verified": False,
            "weight_rough_g": readings or None,
            "weight_rough_verified": bool(readings or rng),
            "issuing_entity": ("ribe_medieval" if key.startswith("ribe-")
                               else "flensborg_medieval"),
            "verified": False,
            "sources": [{"type": "literature", "url": URL,
                         "ref": f"{label}; {n_ex} Ex. (Aarhus 1908)"}],
        }
        if rng:
            entry["weight_range_g"] = [{"min": rng[0], "max": rng[1], "source": label}]
        if nominal.endswith(" Witten"):
            # Silver read from the denomination name, as the Lindahl seed does
            # for the unassayed Flensborg Witten (curator 2026-11-03); Galster
            # publishes no assays.
            entry["metal"] = "silver"
            unc.add(entry, "metal", "from_name", SOURCE, as_printed=nominal,
                    value="silver")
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
        print(f"  {c['id']:<48} {c['nominal']:<16} {str(c['mint']):<12} {c['year_label']}")
    stats = write_v2_seed(
        coins, SOURCE,
        "Galster, Georg: Møntfundet fra Aarhus 1908 og samtidige danske Møntfund, "
        "Nordisk Numismatisk Årsskrift 1942, s. 99-138 — the Danish part of the "
        "hoard catalogue (Ribe, Flensborg, nr 1-5) as reproduced on "
        "danskmoent.dk galster/gals1908.htm: specimens, weights, Jesse numbers.",
        source_label=SOURCE,
        dry_run=args.dry_run,
    )
    for ent, s in sorted(stats["per_entity"].items()):
        print(f"  {ent:<20} {s}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
