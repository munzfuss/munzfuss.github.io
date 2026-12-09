#!/usr/bin/env python3
"""Künker auction archive — Phase 3 SEED.

One seed entry per lot from `scripts/cache/kuenker/<id>.json`
(`scripts/parse_kuenker.py`). Fields as printed: denomination, years, weight,
catalogue numbers (Jesse, Lange, …). An undated lot («o. J.») takes its year
from the dating Künker prints in brackets, through `_DATING` (printed text →
year range + how), as a hedged year with that text as printed; a dating not
in the table leaves the lot out until it is added. Metal and fineness are not
printed and stay empty. Entity from `_ENTITY` (lot territory + issuer, with
the period the entity covers).

A catalogue number printed with «var.» is kept as the number; «var.» stays in
the citation, which repeats the lot's «Zitate» line.

First lot: Auktion 249, lot 1048, Flensburg Stadt Dreiling (curator 2026-12-09).

Usage::

    python scripts/maintenance/build_kuenker_seed.py [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lib.paths import KUENKER_CACHE  # noqa: E402
from lib.v2_seed_writer import write_v2_seed  # noqa: E402
from lib import uncertainty as unc  # noqa: E402

SOURCE = "kuenker"

# printed bracket dating of an undated lot → ((first, last), how)
_DATING = {
    # same reading as the Jesse seed's «vom Beginn des 15. Jahrhunderts»
    "Anfang 15. Jahrhundert": ((1400, 1400), "circa"),
}

# (territory, issuer) → (entity, mint, last year the entity covers)
_ENTITY = {
    ("FLENSBURG", "STADT"): ("flensborg_medieval", "Flensburg", 1460),
}

_CATALOG_KEY = {"Jesse": "jesse", "Lange": "lange", "Hede": "hede", "KM": "km",
                "Schou": "schou", "Sieg": "sieg", "Dav": "dav"}


def build_entry(rec: dict) -> dict | None:
    if not rec.get("denomination"):
        return None
    if rec.get("undated"):
        d = _DATING.get(rec.get("dating_printed") or "")
        if not d:
            print(f"  skip {rec['id']}: dating {rec.get('dating_printed')!r} not in _DATING")
            return None
        (y0, y1), how = d
    elif rec.get("years"):
        y0, y1, how = min(rec["years"]), max(rec["years"]), None
    else:
        return None
    ent = _ENTITY.get(((rec.get("territory") or "").upper(), (rec.get("issuer") or "").upper()))
    if not ent or y0 > ent[2]:
        print(f"  skip {rec['id']}: no entity for {rec.get('territory')} / {rec.get('issuer')} {y0}")
        return None
    entity, mint, _ = ent
    catalog: dict = {}
    for cat, nums in (rec.get("refs") or {}).items():
        key = _CATALOG_KEY.get(cat)
        vals = [n["number"] for n in nums]
        if key and vals:
            catalog[key] = vals[0] if len(vals) == 1 else vals
    label = f"Künker {rec['auction_no']}, lot {rec['lot_no']}"
    ref = f"{label} ({rec.get('auction_date')}); {rec.get('citations_printed') or ''}".rstrip("; ")
    nominal = rec["denomination"]
    if not nominal[:1].isdigit():
        nominal = f"1 {nominal}"
    entry = {
        "id": f"{SOURCE}-{rec['auction_no']}-{rec['lot_no']}",
        "fuss": "seed_unsorted",
        "phase": SOURCE,
        "kind": "kurant",
        "nominal": nominal,
        "year_label": f"{y0}" if y0 == y1 else f"{y0}-{y1}",
        "year_first": y0,
        "year_last": y1,
        "year_ranges": [[y0, y1]],
        "year_verified": how is None,
        "ruler": None,
        "mint": mint,
        "mint_verified": True,
        "catalog": catalog,
        "weight_rough_g": [{"value": w, "source": label} for w in rec.get("weights_g") or []] or None,
        "weight_rough_verified": bool(rec.get("weights_g")),
        "issuing_entity": entity,
        "verified": False,
        "sources": [{"type": "auction", "url": rec["url"], "ref": ref}],
    }
    if how:
        unc.add(entry, "year", how, SOURCE, as_printed=rec["dating_printed"],
                value=unc.year_value(y0, y1))
    return entry


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    coins = []
    for p in sorted(KUENKER_CACHE.glob("[0-9]*.json")):
        e = build_entry(json.loads(p.read_text("utf-8")))
        if e:
            coins.append(e)
            print(f"  {e['id']:<20} {e['nominal']:<12} {e['year_label']:<10} "
                  f"{e['issuing_entity']} {e['catalog']}")
    stats = write_v2_seed(
        coins, SOURCE,
        "Künker auction archive (kuenker.de/de/archiv/stueck/<id>), one entry per "
        "lot: denomination, dating, weight and catalogue numbers as the lot prints them.",
        source_label="Künker",
        dry_run=args.dry_run,
    )
    for ent, s in sorted(stats["per_entity"].items()):
        print(f"  {ent:<20} {s}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
