#!/usr/bin/env python3
"""Harvest coin records from SHM (Statens historiska museer, Stockholm).

Phase 1 (HARVEST). SHM's collection portal `samlingar.shm.se` holds the coins
of Ekonomiska museet – Kungliga myntkabinettet (Stockholm), find coins from
Swedish hoards among them. The portal page renders in the browser; its data
come from an open JSON API with no key:

* object  — ``https://samlingar.shm.se/api/v1/object/<uuid>`` → one record
  (``fields.objectNumber``, ``nominalValues``, ``materials``, ``dimensions``
  «Vikt 1.38 g», ``productionDates``, ``productionPlaces``, ``documentation``
  = literature, ``relatedAccession``, ``fieldCollectionPlaces`` = find place,
  ``uri``, images with their CC licence).
* search  — ``…/api/v1/search?query=<q>&type=object&offset=<n>`` (50 per page;
  ``offset`` pages, ``page`` is ignored); used by ``scripts/search_shm.py``.

The harvest is the list ``OBJECTS`` below (object uuid → why it is here), a
one-off ``--uuid <uuid|object URL>``, or ``--candidates <name>``: the records of
``scripts/cache/shm/candidates/<name>.json`` (``scripts/search_shm.py``),
narrowed by ``--tier`` / ``--fuss`` and cut into portions by ``--limit`` (only
records not yet cached count, so the same command run again goes on). Each
record is written whole to ``scripts/cache/shm/raw/<uuid>.json``; a cached
record is skipped unless ``--refresh``. Requests are serial with a pause: the
API answers HTTP 429 to two processes at once (seen 2026-12-02), and the
request is repeated after a wait. How the API behaves: ``docs/SHM_HARVEST.md``;
finding candidates: ``scripts/search_shm.py``.

Next phase: ``scripts/parse_shm.py``.

Usage::

    python scripts/fetch_shm.py [--refresh] [--uuid <uuid|url> …]
    python scripts/fetch_shm.py --candidates lybsk_guldgylden_nobel \
        [--tier number|review] [--fuss <id>] [--limit 300]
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
from lib.paths import SHM_CACHE  # noqa: E402

API = "https://samlingar.shm.se/api/v1/object/{uuid}"
USER_AGENT = "Mozilla/5.0 (research; numismatic register)"
SLEEP_SECS = 2.5
RAW = SHM_CACHE / "raw"

# uuid → why it is harvested (curator 2026-12-01: these two first; more
# candidates from SHM later).
OBJECTS: dict[str, str] = {
    "0f02365d-9491-4bd1-8e0e-d72526ddbd42":
        "Flensburg witten, Jesse 339 — SHM 3395588, Ven/Tuna hoard (acc. 6550)",
    "805fbf9e-71a8-4fe3-af4e-941c840b47bf":
        "Flensburg witten, Jesse 339 — SHM 3395589, Ven/Tuna hoard (acc. 6550)",
}

_UUID_RE = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.I)


def uuid_of(arg: str) -> str:
    """The object uuid of a bare uuid or a portal / API URL."""
    m = _UUID_RE.search(arg)
    if not m:
        raise ValueError(f"no SHM object uuid in {arg!r}")
    return m.group(0).lower()


def fetch(uuid: str) -> dict:
    req = urllib.request.Request(API.format(uuid=uuid),
                                 headers={"User-Agent": USER_AGENT,
                                          "Accept": "application/json"})
    for wait in (20, 40, 60, None):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code != 429 or wait is None:
                raise
            time.sleep(wait)
    raise AssertionError("unreachable")


def candidates(name: str, tier: str | None = None,
               fuss: str | None = None) -> list[str]:
    """The uuids of a candidates file, in its own order (by museum number)."""
    doc = json.loads((SHM_CACHE / "candidates" / f"{name}.json").read_text(encoding="utf-8"))
    return [uuid_of(e["uuid"]) for e in doc["records"]
            if (tier is None or e["tier"] == tier)
            and (fuss is None or fuss in (e["fuss"] or []))]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--refresh", action="store_true",
                    help="re-fetch records already in the cache")
    ap.add_argument("--uuid", nargs="*", default=[],
                    help="extra object uuid(s) or portal URL(s) beyond OBJECTS")
    ap.add_argument("--candidates", metavar="NAME",
                    help="also the records of candidates/<NAME>.json")
    ap.add_argument("--tier", choices=("number", "review"),
                    help="with --candidates: only this tier")
    ap.add_argument("--fuss", help="with --candidates: only records of this Fuß")
    ap.add_argument("--limit", type=int,
                    help="fetch at most this many records not yet cached")
    args = ap.parse_args()
    if (args.tier or args.fuss) and not args.candidates:
        ap.error("--tier / --fuss need --candidates")
    RAW.mkdir(parents=True, exist_ok=True)
    wanted = list(OBJECTS) + [uuid_of(a) for a in args.uuid]
    if args.candidates:
        wanted += candidates(args.candidates, args.tier, args.fuss)
        # hundreds of records: a line per cached one would bury the rest
        have = {u for u in wanted if (RAW / f"{u}.json").exists()}
        if not args.refresh:
            print(f"{len(have)} of {len(set(wanted))} already cached")
            wanted = [u for u in wanted if u not in have]
    new = failed = 0
    for i, uuid in enumerate(dict.fromkeys(wanted)):
        if args.limit is not None and new + failed >= args.limit:
            break
        out = RAW / f"{uuid}.json"
        if out.exists() and not args.refresh:
            print(f"  cached   {uuid}")
            continue
        if i:
            time.sleep(SLEEP_SECS)
        try:
            rec = fetch(uuid)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            print(f"  FAILED   {uuid}: {e}", file=sys.stderr)
            failed += 1
            continue
        if (rec.get("id") or "").lower() != uuid:   # some ids are upper-case
            print(f"  FAILED   {uuid}: API returned id {rec.get('id')!r}", file=sys.stderr)
            failed += 1
            continue
        out.write_text(json.dumps(rec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        num = ((rec.get("fields") or {}).get("objectNumber") or {}).get("value")
        print(f"  fetched  {uuid}  (SHM {num})")
        new += 1
    print(f"{new} fetched, {failed} failed, {len(wanted)} listed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
