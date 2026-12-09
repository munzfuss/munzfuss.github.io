#!/usr/bin/env python3
"""museum-digital object records → typed sidecars (Phase 2, SYNTHESIS).

Reads ``scripts/cache/museum_digital/objects/<id>.json``
(``scripts/fetch_museum_digital.py``) and writes one sidecar per object,
``scripts/cache/museum_digital/<id>.json``, plus ``_parsed_index.json``. The
sidecar keeps the record's own words next to the values read from them:

* ``institution`` / ``institution_id``, ``inventory_number``, ``collection``
* ``object_name`` «Flensburg: Stadt», ``object_type`` «Münze», ``description``
* ``material_raw`` «Silber; geprägt» → ``materials`` [«Silber»], ``technique``
* ``weight_g`` / ``diameter_mm`` from ``measurements`` (``…_exact`` the
  record's ``exactness`` flag); ``dimensions_raw`` as printed
* ``inscription_raw`` and ``inscription`` {obverse, reverse} («Vorderseite:» /
  «Rückseite:» lines)
* ``events`` — each event with type, place, time and the record's three
  certainty flags (``event_time_certain`` «n» is printed on the object page as
  «1379 [circa]»: ``time_as_printed``)
* ``production`` — the «Created» (Hergestellt) event, the one that dates and
  places the coin: ``year_first`` / ``year_last``, ``year_certain``,
  ``place``, ``place_certain``
* ``literature`` — each line as printed (``literature_title`` etc.), split into
  ``register`` (the author's surname) and ``number`` («Jesse, Münzverein 339»
  → Jesse / 339; «W. Leschhorn, Mittelalterliche Münzen (2015) Nr. 957
  (dieses Exemplar)» → Leschhorn / 957, ``this_specimen``). A line whose
  number is not one plain number gets ``open_number`` instead
* ``tags`` (keyword, relation type), ``series``, ``links``
* ``images`` with creator and rights; ``has_image``; ``licence`` of the record
* ``url`` — the object page

No interpretation happens here: which catalogue field a register goes to,
which denomination a keyword names and which entity the coin belongs to is the
seed builder's question (``scripts/maintenance/build_museum_digital_seed.py``).

Usage::

    python scripts/parse_museum_digital.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.paths import MUSEUM_DIGITAL_CACHE  # noqa: E402

RAW = MUSEUM_DIGITAL_CACHE / "objects"
INDEX = MUSEUM_DIGITAL_CACHE / "_parsed_index.json"
OBJECT_URL = "https://global.museum-digital.org/object/{id}"

# The object page's word for an uncertain time (German interface; the English
# one prints «[About]»)
_UNCERTAIN_TIME = "circa"

_SIDE_RE = re.compile(r"^\s*(Vorderseite|Rückseite|Avers|Revers)\s*:\s*(.*)$", re.I)
_SIDE = {"vorderseite": "obverse", "avers": "obverse",
         "rückseite": "reverse", "revers": "reverse"}
_YEAR_RE = re.compile(r"^-?\d{1,4}$")
# a remark in parentheses at the end that is no year: «(dieses Exemplar)»
_REMARK_RE = re.compile(r"\s*\((?!\d{4}\))([^()]*)\)\s*$")
_THIS_SPECIMEN_RE = re.compile(r"diese[sm]? (Exemplar|Stück)", re.I)
# leading initials «W.», «W. H.»
_INITIALS_RE = re.compile(r"^(?:[A-ZÄÖÜ]\.\s*)+")
# the first word of the line is the author / register
_REGISTER_RE = re.compile(r"^([A-ZÄÖÜ][\wäöüßÄÖÜ\-]+)")
# the locator at the end: «339», «6a», «Nr. 957», «Nr 12b»
_NUMBER_RE = re.compile(r"(?:\bNr\.?\s*|\bno\.?\s*|\s|^)(\d+[A-Za-z]?)\s*$", re.I)
_OPEN_RE = re.compile(r"(?:\bNr\.?\s*|\s)(\d[\d\s,/\-–?a-zA-Z.]*)\s*$")


def parse_literature(lit: dict) -> dict:
    title = (lit.get("literature_title") or "").strip()
    out = {"as_printed": title,
           "author": lit.get("literature_author") or None,
           "year": lit.get("literature_year") or None,
           "short_title": lit.get("literature_short_title") or None,
           "url": lit.get("literature_url") or None,
           "note": lit.get("literature_note") or None,
           "literature_id": lit.get("literature_id")}
    s = title.rstrip(" .")
    remarks = []
    while (m := _REMARK_RE.search(s)):
        remarks.insert(0, m.group(1).strip())
        s = s[:m.start()].rstrip(" .")
    if remarks:
        out["remarks"] = remarks
    out["this_specimen"] = any(_THIS_SPECIMEN_RE.search(r) for r in remarks)
    head = _INITIALS_RE.sub("", s)
    m = _REGISTER_RE.match(head)
    if m:
        out["register"] = m.group(1)
    s_wo_year = re.sub(r"\(\d{4}\)", "", s).rstrip()
    if (nm := _NUMBER_RE.search(s_wo_year)) and out.get("register"):
        out["number"] = nm.group(1)
    elif (om := _OPEN_RE.search(s_wo_year)) and out.get("register"):
        out["open_number"] = om.group(1).strip()
    return out


def _measure(rec: dict, key: str) -> tuple[int | float | None, bool | None]:
    m = (rec.get("measurements") or {}).get(key) or {}
    v = m.get("value")
    if not isinstance(v, (int, float)):
        return None, None
    unit = (m.get("unit") or "").lower()
    if key == "weight" and unit not in ("g", ""):
        print(f"  {rec.get('object_id')}: weight unit {unit!r} not read", file=sys.stderr)
        return None, None
    if key == "diameter" and unit not in ("mm", ""):
        print(f"  {rec.get('object_id')}: diameter unit {unit!r} not read", file=sys.stderr)
        return None, None
    return v, m.get("exactness")      # the record's literal number (§3)


def _inscription(text: str | None) -> dict:
    out = {}
    for line in (text or "").splitlines():
        if (m := _SIDE_RE.match(line)):
            out[_SIDE[m.group(1).lower()]] = m.group(2).strip()
    return out


def _event(ev: dict) -> dict:
    t = ev.get("time") or {}
    p = ev.get("place") or {}
    name = t.get("time_name")
    certain = ev.get("event_time_certain") != "n"
    out = {
        "type": ev.get("event_type_name") or ev.get("event_type"),
        "time_name": name,
        "time_start": t.get("time_start"),
        "time_end": t.get("time_end"),
        "time_certain": certain,
        "time_as_printed": (f"{name} [{_UNCERTAIN_TIME}]" if name and not certain else name),
        "place": p.get("place_name"),
        "place_tgn": p.get("place_tgn"),
        "place_certain": ev.get("event_place_certain") != "n",
        "people_id": ev.get("people_id") or None,
        "people_certain": ev.get("event_people_certain") != "n",
        "note": ev.get("event_note") or None,
    }
    return out


def parse_record(rec: dict) -> dict:
    oid = str(rec["object_id"])
    inst = rec.get("object_institution") or {}
    material_raw = rec.get("object_material_technique") or ""
    parts = [x.strip() for x in material_raw.split(";") if x.strip()]
    weight, w_exact = _measure(rec, "weight")
    diameter, d_exact = _measure(rec, "diameter")
    events = [_event(e) for e in rec.get("object_events") or []]
    created = [e for e in events if e["type"] == "Created"]
    prod = created[0] if len(created) == 1 else None
    if len(created) > 1:
        print(f"  {oid}: {len(created)} «Created» events, none read", file=sys.stderr)
    y0 = y1 = None
    if prod:
        a, b = prod["time_start"], prod["time_end"]
        if a and _YEAR_RE.match(str(a)) and b and _YEAR_RE.match(str(b)):
            y0, y1 = int(a), int(b)
        elif prod["time_name"]:
            print(f"  {oid}: dating {prod['time_name']!r} not read", file=sys.stderr)
    images = [{"url": im.get("filename_loc"), "name": im.get("name"),
               "description": im.get("beschreibung"), "creator": im.get("creator"),
               "rights": im.get("rights")}
              for im in rec.get("object_images") or [] if im.get("filename_loc")]
    return {
        "object_id": oid,
        "url": OBJECT_URL.format(id=oid),
        "institution": inst.get("institution_name"),
        "institution_id": inst.get("institution_id"),
        "inventory_number": rec.get("object_inventory_number"),
        "collection": [c.get("collection_name") for c in rec.get("object_collection") or []],
        "object_type": rec.get("object_type"),
        "object_name": rec.get("object_name"),
        "description": rec.get("object_description"),
        "material_raw": material_raw,
        "materials": parts[:1],
        "technique": parts[1:],
        "dimensions_raw": rec.get("object_dimensions"),
        "weight_g": weight,
        "weight_exact": w_exact,
        "diameter_mm": diameter,
        "diameter_exact": d_exact,
        "inscription_raw": rec.get("inscription"),
        "inscription": _inscription(rec.get("inscription")),
        "events": events,
        "production": {
            "year_first": y0, "year_last": y1,
            "year_certain": prod["time_certain"] if prod else None,
            "time_as_printed": prod["time_as_printed"] if prod else None,
            "place": prod["place"] if prod else None,
            "place_certain": prod["place_certain"] if prod else None,
        },
        "related_places": [(e.get("place") or {}).get("place_name")
                           for e in rec.get("object_relation_places") or []],
        "literature": [parse_literature(x) for x in rec.get("object_literature") or []],
        "tags": [{"name": t.get("tag_name"), "relation": t.get("relation_type")}
                 for t in rec.get("object_tags") or []],
        "series": [s.get("series_name") for s in rec.get("object_series") or []],
        "comparable_objects": rec.get("comparable_objects"),
        "links": [{"url": ln.get("link_text"), "label": ln.get("link_display")}
                  for ln in rec.get("object_links") or []],
        "licence": (rec.get("licence") or {}).get("metadata_rights_status"),
        "has_image": bool(images),
        "images": images,
        "last_updated": rec.get("object_last_updated"),
    }


def main() -> int:
    index = {}
    for p in sorted(RAW.glob("*.json")):
        side = parse_record(json.loads(p.read_text(encoding="utf-8")))
        oid = side["object_id"]
        (MUSEUM_DIGITAL_CACHE / f"{oid}.json").write_text(
            json.dumps(side, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        index[oid] = {"institution": side["institution"],
                      "inventory_number": side["inventory_number"],
                      "object_name": side["object_name"],
                      "year": side["production"]["time_as_printed"],
                      "weight_g": side["weight_g"], "has_image": side["has_image"],
                      "literature": [x["as_printed"] for x in side["literature"]]}
        print(f"  {oid}  {side['institution']} {side['inventory_number']}  "
              f"{side['object_name']}  {side['production']['time_as_printed']}  "
              f"{side['weight_g']} g  "
              f"{[(x.get('register'), x.get('number') or x.get('open_number')) for x in side['literature']]}")
    INDEX.write_text(json.dumps(index, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                     encoding="utf-8")
    print(f"{len(index)} sidecars")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
