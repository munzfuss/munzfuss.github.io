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
* ``dates_raw``     «1359 – 1378» → ``year_first`` / ``year_last``; «1448
                    (Cirka) – 1481 (Cirka)» likewise, with ``year_circa``;
                    «1440 (?) – 1448 (?)» with ``year_query``
* ``creators``      the persons with the record's own role («Hans (Johan II)»,
                    «Myntherre»; a second issuer often has no role)
* ``places``        production places in order («Tyskland», «Flensburg»)
* ``literature``    each «Litteratur» line as printed, and parsed into title,
                    year, author and locator («Jesse 339» → register «Jesse»,
                    number «339»). A locator that does not settle one number
                    («20/23», «5?», «155, 157-160») has ``open_number`` instead
                    of ``number``; «23c-d» gives the base number «23»; a «Jfr.»
                    (cf.) reference gives neither
* ``descriptions``  the free description, when the record has one
* ``fragment_raw``  the words with which the record calls the object a fragment:
                    «fragment» or «fragmenterad» in the description, or the
                    object name «Obestämt myntfragment»; absent otherwise. NOT
                    read as one: «6 fragment» and the field «Antal fragment» —
                    a coin in pieces, whose weight may be that of the whole
                    (curator 2026-12-12)
* ``accession``     förvärvsnummer, ``sub_number`` from «Undernummer: 53»
* ``find_place``    the fieldCollectionPlaces text
* ``images``        image URLs with credits and licence; ``has_image`` says whether
                    there is one (also in ``_parsed_index.json``)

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
from search_shm import cited  # noqa: E402

RAW = SHM_CACHE / "raw"
INDEX = SHM_CACHE / "_parsed_index.json"

_NUM = r"(\d+(?:[.,]\d+)?)"
_WEIGHT_RE = re.compile(rf"^Vikt\s+{_NUM}\s*g$", re.I)
_DIAM_RE = re.compile(rf"^Diameter\s+{_NUM}\s*mm$", re.I)
# a year may carry «(Cirka)» (130 times «Cika»), «(?)» or a month: «1448
# (januari) – 1448 (september)»
_QUAL = (r"(?:\s*\((cirka|cika|\?|januari|februari|mars|april|maj|juni|juli|augusti|"
         r"september|oktober|november|december)\))?")
_DATES_RE = re.compile(rf"^(\d{{3,4}}){_QUAL}(?:\s*[–-]\s*(\d{{3,4}}){_QUAL})?$", re.I)
_SUBNUM_RE = re.compile(r"^Undernummer:\s*(\S+)$", re.I)
# «fragment», «Fragment. Krona inom strålring», «fragmenterad, fragment»,
# «fragmenterad»; not «6 fragment». The noun is preferred where both stand.
_FRAGMENT_RES = (re.compile(r"(?<!\d )\bfragment\b", re.I),
                 re.compile(r"\bfragmenterad\b", re.I))
# «Der wendische Münzverein, 1928, Jesse 339 (Jesse, Wilhelm)»
_LIT_RE = re.compile(r"^(?P<title>.+?),\s*(?P<year>\d{4}),\s*(?P<locator>.+?)"
                     r"(?:\s*\((?P<author>[^()]+)\))?$")
_LOCATOR_RE = re.compile(r"^(?P<register>[^\d]+?)[\s:]+(?P<number>\d.*)$")
# SHM's other spellings of a register: «G:31», «Glaster 31» (both Galster 1972)
_REGISTER = {"g": "Galster", "glaster": "Galster"}
# «23c» — one number; «23a-d», «23c/d» — one number, its letter left open
_ONE_NUMBER_RE = re.compile(r"^\d+[A-Za-z]?$")
_OPEN_LETTER_RE = re.compile(r"^(\d+)[A-Za-z]\s*[-/]\s*[A-Za-z]$")


def _num(s: str) -> float:
    return float(s.replace(",", "."))


def _value(fields: dict, key: str):
    return (fields.get(key) or {}).get("value")


def _terms(v) -> list[str]:
    return [t.get("value") for t in (v or []) if isinstance(t, dict) and t.get("value")]


def fragment_raw(descriptions: list[str], object_names: list[str]) -> str | None:
    """The record's own words for «this object is a fragment», else None."""
    for rx in _FRAGMENT_RES:
        for d in descriptions:
            if (m := rx.search(d)):
                return m[0]
    return next((n for n in object_names if n.lower().endswith("myntfragment")), None)


def parse_literature(line: str) -> dict:
    out = {"as_printed": line}
    m = _LIT_RE.match(line.strip())
    if not m:
        return out
    out.update(title=m["title"], year=int(m["year"]), locator=m["locator"],
               author=m["author"])
    lm = _LOCATOR_RE.match(cited(m["locator"]))
    if lm:
        reg, num = lm["register"].strip(), lm["number"].strip()
        out["register"] = _REGISTER.get(reg.lower(), reg)
        if _ONE_NUMBER_RE.match(num):
            out["number"] = num
        elif (om := _OPEN_LETTER_RE.match(num)):
            out["number"] = om[1]
        else:
            out["open_number"] = num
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
    circa = query = False
    if len(dates) == 1 and (m := _DATES_RE.match(dates[0].strip())):
        y0 = int(m[1])
        y1 = int(m[3]) if m[3] else y0
        quals = {(m[2] or "").lower(), (m[4] or "").lower()}
        circa, query = bool(quals & {"cirka", "cika"}), "?" in quals
    elif dates:
        print(f"  SHM {_value(f, 'objectNumber')}: dating not read: {dates}", file=sys.stderr)
    sub = None
    for a in _value(f, "alternativeNumbers") or []:
        if (m := _SUBNUM_RE.match(a.strip())):
            sub = m[1]
    acc = _value(f, "relatedAccession") or {}
    images = [{"url": im.get("url"), "credits": im.get("displayCredits"),
               "license": (im.get("license") or {}).get("code")}
              for im in ([rec.get("featuredImage")] + (rec.get("images") or []))
              if isinstance(im, dict) and im.get("url")]
    descriptions = [d.strip() for d in rec.get("descriptions") or [] if d and d.strip()]
    names = _terms(_value(f, "objectNames"))
    frag = fragment_raw(descriptions, names)
    return {
        "uuid": rec["id"],
        "object_number": _value(f, "objectNumber"),
        "url": _value(f, "uri") or f"https://samlingar.shm.se/object/{rec['id']}",
        "museum": _value(f, "managingInstitution"),
        "object_names": names,
        **({"descriptions": descriptions} if descriptions else {}),
        **({"fragment_raw": frag} if frag else {}),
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
        "year_circa": circa,
        "year_query": query,
        "creators": [{"name": c["value"], "role": c.get("category")}
                     for c in _value(f, "creators") or [] if c.get("value")],
        "periods": _terms(_value(f, "productionPeriods")),
        "places": _terms(_value(f, "productionPlaces")),
        "literature": [parse_literature(x) for x in _value(f, "documentation") or []],
        "accession": acc.get("value"),
        "accession_url": acc.get("url"),
        "sub_number": sub,
        "find_place": _terms(_value(f, "fieldCollectionPlaces")),
        "has_image": bool(images),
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
                      "weight_g": side["weight_g"], "has_image": side["has_image"],
                      **({"fragment": True} if side.get("fragment_raw") else {})}
        print(f"  {num}  {side['nominal_raw']}  {side['places']}  "
              f"{side['dates_raw']}  {side['weight_g']} g")
    INDEX.write_text(json.dumps(index, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                     encoding="utf-8")
    print(f"{len(index)} sidecars")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
