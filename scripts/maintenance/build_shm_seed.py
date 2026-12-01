#!/usr/bin/env python3
"""SHM (Statens historiska museer, Stockholm) coin records — Phase 3 SEED.

From the sidecars ``scripts/cache/shm/<object number>.json``
(``scripts/parse_shm.py``) one seed entry per museum object, id
``shm-<object number>``. The harvest is a hand-picked list
(``scripts/fetch_shm.py::OBJECTS``), so every sidecar enters the seed.

Fields as the record gives them:

* nominal  — «1 witten» → «1 Witten» (the denomination word capitalised;
  the writer's nominal normalisation runs on top)
* metal    — ``materials`` (Silver / Guld / Koppar / Billon)
* weight   — «Vikt 1.38 g», a reading labelled ``shm``; diameter likewise
  when the record gives one
* years    — ``productionDates`` as printed («1359 – 1378»)
* mint     — the production place the mint registry knows («Flensburg»;
  the country «Tyskland» before it is not a mint)
* catalogue — the «Litteratur» locators: a known register into its typed
  field («Jesse 339» → ``jesse: '339'``), any other as «Name# N» in
  ``others``
* entity   — from the mint and the first year (``entity_for_canon_year``:
  Flensburg before 1448 → ``flensborg_medieval``)

The dating carries no stated basis in the record; it is written as printed,
like every museum year, and the class's year is settled by the merge (and
by a curated attribution where one exists).

First objects (curator 2026-12-01): SHM 3395588 and 3395589, two Flensburg
wittens Jesse 339 from the Ven/Tuna hoard (acc. 6550).

Usage::

    python scripts/maintenance/build_shm_seed.py [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lib.paths import SHM_CACHE  # noqa: E402
from lib.mint_registry import (canon_for_alias, display_for_alias,  # noqa: E402
                               entity_for_alias, entity_for_canon_year)
from lib.v2_seed_writer import write_v2_seed  # noqa: E402

SOURCE = "shm"

_METALS = {"silver": "silver", "guld": "gold", "koppar": "copper",
           "billon": "billon", "mässing": "brass"}

# «Litteratur» locator register → CatalogRefs field
_TYPED = {"jesse": "jesse", "hauberg": "hauberg", "galster": "galster",
          "schou": "schou", "hede": "hede", "lange": "lange",
          "behrens": "behrens", "gaedechens": "gaedechens", "thomsen": "thomsen",
          "bergsøe": "bergsoe", "aagaard": "aagaard", "kreber": "kreber"}

_NOMINAL_RE = re.compile(r"^(\S+)\s+(.+)$")


def _nominal(raw: list[str]) -> str | None:
    if len(raw) != 1:
        return None
    m = _NOMINAL_RE.match(raw[0].strip())
    if not m:
        return raw[0].strip() or None
    return f"{m[1]} {m[2][:1].upper()}{m[2][1:]}"


def _metal(materials: list[str]) -> str | None:
    found = {_METALS.get(m.strip().lower()) for m in materials}
    found.discard(None)
    return found.pop() if len(found) == 1 else None


def _mint(places: list[str]) -> tuple[str | None, str | None]:
    """(canon, display) of the last production place the registry knows."""
    for p in reversed(places):
        canon = canon_for_alias(p)
        if canon:
            return canon, display_for_alias(p)
    return None, None


def _catalog(literature: list[dict]) -> dict:
    cat: dict = {}
    others: list[str] = []
    for lit in literature:
        reg, num = lit.get("register"), lit.get("number")
        if not reg or not num:
            continue
        field = _TYPED.get(reg.lower())
        if field:
            prev = cat.get(field)
            cat[field] = num if prev is None else sorted({*([prev] if isinstance(prev, str) else prev), num})
        else:
            others.append(f"{reg}# {num}")
    if others:
        cat["others"] = others
    return cat


def _ref(side: dict) -> str:
    bits = [f"acc. {side['accession']}"] if side.get("accession") else []
    if side.get("sub_number"):
        bits.append(f"sub-no. {side['sub_number']}")
    return f"SHM {side['object_number']}" + (f" ({', '.join(bits)})" if bits else "")


def entry_for(side: dict) -> dict | None:
    canon, display = _mint(side.get("places") or [])
    y0, y1 = side.get("year_first"), side.get("year_last")
    entity = None
    if canon:
        entity = (entity_for_canon_year(canon, y0) if y0 else None) or entity_for_alias(canon)
    if not entity:
        print(f"  SKIP SHM {side['object_number']}: no entity for places "
              f"{side.get('places')}", file=sys.stderr)
        return None
    metal = _metal(side.get("materials") or [])
    w, d = side.get("weight_g"), side.get("diameter_mm")
    e = {
        "id": f"{SOURCE}-{side['object_number']}",
        "fuss": "seed_unsorted",
        "phase": SOURCE,
        "kind": "kurant",
        "nominal": _nominal(side.get("nominal_raw") or []),
        "ruler": None,
        "mint": display,
        "mint_verified": bool(display),
        "catalog": _catalog(side.get("literature") or []),
        "metal": metal,
        "metal_verified": metal is not None,
        "weight_rough_g": [{"value": w, "source": SOURCE}] if w is not None else None,
        "weight_rough_verified": w is not None,
        "diameter_mm": [{"value": d, "source": SOURCE}] if d is not None else None,
        "diameter_mm_verified": d is not None,
        "issuing_entity": entity,
        "verified": False,
        "sources": [{"type": "museum", "url": side["url"], "ref": _ref(side)}],
    }
    if y0:
        e.update(year_first=y0, year_last=y1,
                 year_label=f"{y0}" if y0 == y1 else f"{y0}-{y1}",
                 year_ranges=[[y0, y1]])
    return e


def collect() -> list[dict]:
    coins = []
    for p in sorted(SHM_CACHE.glob("*.json")):
        if p.name.startswith("_"):
            continue
        e = entry_for(json.loads(p.read_text(encoding="utf-8")))
        if e:
            coins.append(e)
    return coins


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    coins = collect()
    for c in coins:
        print(f"  {c['id']:<16} {str(c['nominal']):<12} {str(c['mint']):<12} "
              f"{c.get('year_label')}  {c['issuing_entity']}  {c['catalog']}")
    stats = write_v2_seed(
        coins, SOURCE,
        "SHM — Statens historiska museer, Stockholm (samlingar.shm.se), coins of "
        "Ekonomiska museet – Kungliga myntkabinettet: hand-picked object records "
        "(scripts/fetch_shm.py OBJECTS), one entry per object.",
        source_label=SOURCE,
        dry_run=args.dry_run,
    )
    for ent, s in sorted(stats["per_entity"].items()):
        print(f"  {ent:<20} {s}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
