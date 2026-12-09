#!/usr/bin/env python3
"""Künker auction archive — Phase 1 HARVEST.

Saves the lot page `https://www.kuenker.de/de/archiv/stueck/<id>` verbatim to
`scripts/cache/kuenker/raw/<id>.html`. `<id>` is the ARCHIVE number; the page it
redirects to carries a different, product number in its slug URL
(archiv/stueck/56117 → …/144181) — never key a lot by the slug number. The archive answers a plain request
with a browser User-Agent (no challenge, 2026-12-09). One request at a time,
2 s apart; non-commercial scholarly use with attribution (docs/SOURCES.md 7.2).

The harvest list is `LOTS` (archive id → why); `--id` adds one-off ids.

Usage::

    python scripts/fetch_kuenker.py [--refresh] [--id N ...]
"""
from __future__ import annotations

import argparse
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.paths import KUENKER_CACHE  # noqa: E402

RAW = KUENKER_CACHE / "raw"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"

# archive id → why it is harvested
LOTS = {
    56117: "Flensburg Dreiling (Jesse 427 var.), Auktion 249 lot 1048 — curator 2026-12-09",
}


def fetch(lot_id: int, refresh: bool) -> bool:
    out = RAW / f"{lot_id}.html"
    if out.exists() and not refresh:
        return False
    url = f"https://www.kuenker.de/de/archiv/stueck/{lot_id}"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read()
    if b"product-detail-description" not in body:
        raise SystemExit(f"{lot_id}: page has no lot description — not saved")
    RAW.mkdir(parents=True, exist_ok=True)
    out.write_bytes(body)
    return True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--id", nargs="*", type=int, default=[])
    args = ap.parse_args()
    ids = list(LOTS) + [i for i in args.id if i not in LOTS]
    for n, i in enumerate(ids):
        got = fetch(i, args.refresh)
        print(f"  {i}: {'fetched' if got else 'cached'}")
        if got and n < len(ids) - 1:
            time.sleep(2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
