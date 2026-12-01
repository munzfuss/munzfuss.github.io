#!/usr/bin/env python3
"""SHM object records → typed sidecars (Phase 2, SYNTHESIS).

Reads ``scripts/cache/shm/raw/<uuid>.json`` (``scripts/fetch_shm.py``) and
writes one sidecar per object, ``scripts/cache/shm/<object number>.json``,
plus ``_parsed_index.json``. The sidecar keeps every field the record gives,
in the record's own words, next to the values read from them:

* ``nominal_raw``   «1 witten» (``nominalValues``)
* ``materials``     «Silver»
* ``weight_g``      from «Vikt 1.38 g»; ``diameter_mm`` from «Diameter … mm»
                    when the record gives one; ``dimensions_raw`` as printed
* ``dates_raw``     «1359 – 1378» → ``year_first`` / ``year_last``
* ``places``        production places in order («Tyskland», «Flensburg»)
* ``literature``    each «Litteratur» line as printed, and parsed into title,
                    year, author and locator («Jesse 339» → register «Jesse»,
                    number «339»)
* ``accession``     förvärvsnummer, ``sub_number`` from «Undernummer: 53»
* ``find_place``    the fieldCollectionPlaces text
* ``images``        image URLs with credits and licence

No interpretation happens here: which register a locator belongs to and
which entity the coin goes to is the seed builder's question
(``scripts/maintenance/build_shm_seed.py``).

Usage::

    python scripts/parse_shm.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.paths import SHM_CACHE  # noqa: E402

RAW = SHM_CACHE / "raw"
INDEX = SHM_CACHE / "_parsed_index.json"

_NUM = r"(\d+(?:[.,]\d+)?)"
_WEIGHT_RE = re.compile(rf"^Vikt\s+{_NUM}\s*g$", re.I)
_DIAM_RE = re.compile(rf"^Diameter\s+{_NUM}\s*mm$", re.I)
_DATES_RE = re.compile(r"^(\d{3,4})(?:\s*[–-]\s*(\d{3,4}))?$")
_SUBNUM_RE = re.compile(r"^Undernummer:\s*(\S+)$", re.I)
# «Der wendische Münzverein, 1928, Jesse 339 (Jesse, Wilhelm)»
_LIT_RE = re.compile(r"^(?P<title>.+?),\s*(?P<year>\d{4}),\s*(?P<locator>.+?)"
                     r"(?:\s*\((?P<author>[^()]+)\))?$")
_LOCATOR_RE = re.compile(r"^(?P<register>[^\d]+?)\s+(?P<number>\d+\S*)$")


def _num(s: str) -> float:
    return float(s.replace(",", "."))


def _value(fields: dict, key: str):
    return (fields.get(key) or {}).get("value")


def _terms(v) -> list[str]:
    return [t.get("value") for t in (v or []) if isinstance(t, dict) and t.get("value")]


def parse_literature(line: str) -> dict:
    out = {"as_printed": line}
    m = _LIT_RE.match(line.strip())
    if not m:
        return out
    out.update(title=m["title"], year=int(m["year"]), locator=m["locator"],
               author=m["author"])
    lm = _LOCATOR_RE.match(m["locator"])
    if lm:
        out.update(register=lm["register"].strip(), number=lm["number"])
    return out


def parse_record(rec: dict) -> dict:
    f = rec.get("fields") or {}
    dims = _value(f, "dimensions") or []
    weight = diameter = None
    for d in dims:
        if (m := _WEIGHT_RE.match(d.strip())):
            weight = _num(m[1])
        elif (m := _DIAM_RE.match(d.strip())):
            diameter = _num(m[1])
    dates = (_value(f, "productionDates") or {}).get("dates") or []
    y0 = y1 = None
    if len(dates) == 1 and (m := _DATES_RE.match(dates[0].strip())):
        y0 = int(m[1])
        y1 = int(m[2]) if m[2] else y0
    sub = None
    for a in _value(f, "alternativeNumbers") or []:
        if (m := _SUBNUM_RE.match(a.strip())):
            sub = m[1]
    acc = _value(f, "relatedAccession") or {}
    images = [{"url": im.get("url"), "credits": im.get("displayCredits"),
               "license": (im.get("license") or {}).get("code")}
              for im in ([rec.get("featuredImage")] + (rec.get("images") or []))
              if isinstance(im, dict) and im.get("url")]
    return {
        "uuid": rec["id"],
        "object_number": _value(f, "objectNumber"),
        "url": _value(f, "uri") or f"https://samlingar.shm.se/object/{rec['id']}",
        "museum": _value(f, "managingInstitution"),
        "object_names": _terms(_value(f, "objectNames")),
        "categories": _terms(_value(f, "objectCategories")),
        "nominal_raw": _value(f, "nominalValues") or [],
        "materials": _terms(_value(f, "materials")),
        "dimensions_raw": dims,
        "weight_g": weight,
        "diameter_mm": diameter,
        "parts": _value(f, "numberOfParts"),
        "dates_raw": dates,
        "dates_notes": (_value(f, "productionDates") or {}).get("notes"),
        "year_first": y0,
        "year_last": y1,
        "periods": _terms(_value(f, "productionPeriods")),
        "places": _terms(_value(f, "productionPlaces")),
        "literature": [parse_literature(x) for x in _value(f, "documentation") or []],
        "accession": acc.get("value"),
        "accession_url": acc.get("url"),
        "sub_number": sub,
        "find_place": _terms(_value(f, "fieldCollectionPlaces")),
        "images": images,
    }


def main() -> int:
    index = {}
    for p in sorted(RAW.glob("*.json")):
        rec = json.loads(p.read_text(encoding="utf-8"))
        side = parse_record(rec)
        num = side["object_number"]
        if not num:
            print(f"  SKIP {p.name}: no object number", file=sys.stderr)
            continue
        (SHM_CACHE / f"{num}.json").write_text(
            json.dumps(side, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        index[num] = {"uuid": side["uuid"], "nominal_raw": side["nominal_raw"],
                      "places": side["places"], "dates_raw": side["dates_raw"],
                      "weight_g": side["weight_g"]}
        print(f"  {num}  {side['nominal_raw']}  {side['places']}  "
              f"{side['dates_raw']}  {side['weight_g']} g")
    INDEX.write_text(json.dumps(index, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                     encoding="utf-8")
    print(f"{len(index)} sidecars")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
