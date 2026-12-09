#!/usr/bin/env python3
"""Harvest object records from museum-digital (global.museum-digital.org).

Phase 1 (HARVEST). museum-digital is the German-led aggregator of museum
collection records (HAUM Braunschweig, Lüneburg and many others publish their
coin cabinets through it). Every object has an open JSON record, no key:

* object  — ``https://global.museum-digital.org/json/object/<id>`` → one record
  (``object_inventory_number``, ``object_name``, ``object_material_technique``,
  ``measurements``, ``inscription``, ``object_events`` with place / time and
  their certainty flags, ``object_literature``, ``object_tags``,
  ``object_images`` with rights, ``object_institution``).
* search  — ``https://global.museum-digital.org/json/objects?s=<query>``.
* human page — ``https://global.museum-digital.org/object/<id>``.

The harvest is the list ``OBJECTS`` below (object id → why it is here), or a
one-off ``--id <id|object URL>``. Each record is written whole to
``scripts/cache/museum_digital/objects/<id>.json``; a cached record is skipped
unless ``--refresh``. Requests are serial with a pause.

Not this script's: ``scripts/cache/museum_digital/haum_lueneburg/`` (HTML and
an extract of objects 6777–6779, saved by hand by another session).

Next phase: ``scripts/parse_museum_digital.py``.

Usage::

    python scripts/fetch_museum_digital.py [--refresh] [--id <id|url> …]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.paths import MUSEUM_DIGITAL_CACHE  # noqa: E402

API = "https://global.museum-digital.org/json/object/{id}"
USER_AGENT = "Mozilla/5.0 (research; numismatic register)"
SLEEP_SECS = 2.0
RAW = MUSEUM_DIGITAL_CACHE / "objects"

# object id → why it is harvested
OBJECTS: dict[str, str] = {
    "1524787": "Flensburg witten, Jesse 339 / Lange 6a — HAUM Braunschweig "
               "325/17 (Leschhorn 2015 no. 957); found 2026-12-09 for the "
               "Flensborg/Ribe witten standard (luebischer_muenzfuss.md §3.13)",
}

_ID_RE = re.compile(r"(?:object/|^)(\d+)\b")


def id_of(arg: str) -> str:
    """The object id of a bare id or an object / JSON URL."""
    m = _ID_RE.search(arg.strip())
    if not m:
        raise ValueError(f"no museum-digital object id in {arg!r}")
    return m.group(1)


def fetch(oid: str) -> dict:
    req = urllib.request.Request(API.format(id=oid),
                                 headers={"User-Agent": USER_AGENT,
                                          "Accept": "application/json"})
    for wait in (20, 40, None):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503) or wait is None:
                raise
            time.sleep(wait)
    raise AssertionError("unreachable")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--refresh", action="store_true",
                    help="re-fetch records already in the cache")
    ap.add_argument("--id", nargs="*", default=[],
                    help="extra object id(s) or object URL(s) beyond OBJECTS")
    args = ap.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    wanted = list(dict.fromkeys(list(OBJECTS) + [id_of(a) for a in args.id]))
    new = failed = 0
    for i, oid in enumerate(wanted):
        out = RAW / f"{oid}.json"
        if out.exists() and not args.refresh:
            print(f"  cached   {oid}")
            continue
        if i:
            time.sleep(SLEEP_SECS)
        try:
            rec = fetch(oid)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            print(f"  FAILED   {oid}: {e}", file=sys.stderr)
            failed += 1
            continue
        if str(rec.get("object_id")) != oid:
            print(f"  FAILED   {oid}: API returned object_id "
                  f"{rec.get('object_id')!r}", file=sys.stderr)
            failed += 1
            continue
        out.write_text(json.dumps(rec, ensure_ascii=False, indent=1) + "\n",
                       encoding="utf-8")
        inst = (rec.get("object_institution") or {}).get("institution_name")
        print(f"  fetched  {oid}  ({inst}, inv. {rec.get('object_inventory_number')})")
        new += 1
    print(f"{new} fetched, {failed} failed, {len(wanted)} listed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
