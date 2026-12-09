#!/usr/bin/env python3
"""museum-digital object records — Phase 3 SEED.

From the sidecars ``scripts/cache/museum_digital/<object id>.json``
(``scripts/parse_museum_digital.py``) one seed entry per museum object, id
``museum-digital-<object id>``. The harvest is a chosen list
(``scripts/fetch_museum_digital.py``: ``OBJECTS`` or ``--id``), so every
sidecar enters the seed.

Fields as the record gives them:

* nominal  — museum-digital has no denomination field; the record's keyword
  («Witte (Münze)», ``_DENOMINATION_TAGS``) names it. A record without such a
  keyword gets no nominal: the merge decides by the catalogue numbers
* metal    — the material before «;» in ``object_material_technique``
  («Silber; geprägt»)
* weight / diameter — ``measurements``; the reading is labelled with the
  holding museum and its inventory number («HAUM Braunschweig 325/17»), the
  museum as the reader knows it (``_INSTITUTIONS``)
* years    — the «Created» (Hergestellt) event's time. The record's
  ``event_time_certain`` «n», which the object page prints as «1379 [circa]»,
  is the museum's own reservation → ``year_verified: false`` + uncertainty
  ``circa`` with that text as printed
* mint     — the «Created» event's place, when it is a town the mint registry
  knows; a place the record marks uncertain → ``mint_verified: false``
* catalogue — the literature lines «Jesse, Münzverein 339», «Lange 6a.»,
  «W. Leschhorn, Mittelalterliche Münzen (2015) Nr. 957 (dieses Exemplar)»,
  split by the parser into register and number and mapped through
  ``lib.catalog_codes.catalog_from_ref_dict`` (typed field when the schema has
  one — ``jesse``, ``lange`` — else «Leschhorn# 957» in ``others``). A line
  whose number is not one plain number is left out of the catalogue and named
  in the source citation
* ruler    — not given by the records harvested so far (a town's coin); left
  empty
* fineness — never: museum-digital records carry no assay
* entity   — from the mint and the year (``classify_mint_to_entity``); with
  neither, the writer's ``_unclassified`` file

First object (2026-12-09): 1524787, HAUM Braunschweig 325/17, Flensburg witten
Jesse 339 / Lange 6a, Leschhorn 2015 no. 957 (this specimen).

Usage::

    python scripts/maintenance/build_museum_digital_seed.py [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lib.paths import MUSEUM_DIGITAL_CACHE  # noqa: E402
from lib import uncertainty as unc  # noqa: E402
from lib.catalog_codes import catalog_from_ref_dict  # noqa: E402
from lib.mint_registry import display_for_alias  # noqa: E402
from lib.v2_entity_classify import classify_mint_to_entity  # noqa: E402
from lib.v2_seed_writer import write_v2_seed  # noqa: E402

SOURCE = "museum_digital"
ID_PREFIX = "museum-digital"

_METALS = {"silber": "silver", "gold": "gold", "kupfer": "copper",
           "billon": "billon", "messing": "brass", "bronze": "bronze"}

# museum-digital institution id → the museum as the reader knows it (the
# weight label and the citation). Unlisted: the record's own name.
_INSTITUTIONS = {946: "HAUM Braunschweig"}

# museum-digital keyword → denomination in the form of our other sources
_DENOMINATION_TAGS = {"witte (münze)": "1 Witten"}


def _institution(side: dict) -> str:
    return _INSTITUTIONS.get(side.get("institution_id")) or side.get("institution") or "museum-digital"


def _nominal(tags: list[dict]) -> str | None:
    found = {_DENOMINATION_TAGS[t["name"].lower()] for t in tags
             if (t.get("name") or "").lower() in _DENOMINATION_TAGS}
    return found.pop() if len(found) == 1 else None


def _metal(materials: list[str]) -> str | None:
    found = {_METALS.get(m.strip().lower()) for m in materials}
    found.discard(None)
    return found.pop() if len(found) == 1 else None


def _catalog(literature: list[dict]) -> dict:
    refs: dict[str, list[str]] = {}
    for lit in literature:
        if lit.get("register") and lit.get("number"):
            refs.setdefault(lit["register"], []).append(lit["number"])
    return catalog_from_ref_dict(refs, printed_label=True)


def _ref(side: dict) -> str:
    bits = [f"museum-digital {side['object_id']}"]
    for lit in side.get("literature") or []:
        if lit.get("this_specimen") and lit.get("number"):
            bits.append(f"{lit['register']} no. {lit['number']}, this specimen")
        elif lit.get("open_number"):
            bits.append(f"cites «{lit['as_printed']}»")
    return f"{_institution(side)} {side['inventory_number']} ({'; '.join(bits)})"


def entry_for(side: dict) -> dict:
    prod = side.get("production") or {}
    y0, y1 = prod.get("year_first"), prod.get("year_last")
    place = prod.get("place")
    town = display_for_alias(place) if place else None
    entity = classify_mint_to_entity([town], year=y0) if town else None
    nominal = _nominal(side.get("tags") or [])
    metal = _metal(side.get("materials") or [])
    w, d = side.get("weight_g"), side.get("diameter_mm")
    label = f"{_institution(side)} {side['inventory_number']}"
    e = {
        "id": f"{ID_PREFIX}-{side['object_id']}",
        "fuss": "seed_unsorted",
        "phase": SOURCE,
        "kind": "kurant",
        "nominal": nominal,
        "ruler": None,
        "mint": town,
        "mint_verified": bool(town) and bool(prod.get("place_certain")),
        "catalog": _catalog(side.get("literature") or []),
        "metal": metal,
        "metal_verified": metal is not None,
        "weight_rough_g": [{"value": w, "source": label}] if w is not None else None,
        "weight_rough_verified": w is not None,
        "diameter_mm": [{"value": d, "source": label}] if d is not None else None,
        "diameter_mm_verified": d is not None,
        "issuing_entity": entity,
        "verified": False,
        "sources": [{"type": "museum", "url": side["url"], "ref": _ref(side),
                     "image": bool(side.get("has_image"))}],
    }
    if town and not prod.get("place_certain"):
        unc.add(e, "mint", "doubt", _institution(side), as_printed=place, value=town)
    if y0 is not None:
        e.update(year_first=y0, year_last=y1,
                 year_label=f"{y0}" if y0 == y1 else f"{y0}-{y1}",
                 year_ranges=[[y0, y1]])
        if prod.get("year_certain") is False:
            e["year_verified"] = False
            unc.add(e, "year", "circa", _institution(side),
                    as_printed=prod.get("time_as_printed"),
                    value=unc.year_value(y0, y1))
    return e


def collect() -> list[dict]:
    coins = []
    for p in sorted(MUSEUM_DIGITAL_CACHE.glob("*.json")):
        if p.name.startswith("_"):
            continue
        coins.append(entry_for(json.loads(p.read_text(encoding="utf-8"))))
    return coins


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    coins = collect()
    for c in coins:
        print(f"  {c['id']:<24} {str(c['nominal']):<10} {str(c['mint']):<10} "
              f"{c.get('year_label')}  {c['issuing_entity']}  {c['catalog']}")
    stats = write_v2_seed(
        coins, SOURCE,
        "museum-digital (global.museum-digital.org), museum object records "
        "published through the aggregator: chosen objects "
        "(scripts/fetch_museum_digital.py), one entry per object.",
        source_label=SOURCE,
        dry_run=args.dry_run,
    )
    for ent, s in sorted(stats["per_entity"].items()):
        print(f"  {ent:<20} {s}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
