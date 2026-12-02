#!/usr/bin/env python3
"""List harvest CANDIDATES in SHM (samlingar.shm.se) for chosen Müntzfüße.

Phase 0 of the SHM harvest: it works on search rows (uuid, museum number,
dating, places, issuer, accession, title) and opens a record only to read a
catalogue number the search cannot match. How the API behaves
— encoding, filters, paging, rate limit — is written up in
``docs/SHM_HARVEST.md``; read it before changing a query here.

Three passes, all through ``/api/v1/search``:

1. POOL — every coin whose issuer is in ``PERSONS`` (no year filter: it would
   drop the undated ones) plus every coin with a PRODUCTION place in
   ``PLACES`` that is undated or dated within ``YEARS``. The ``location``
   filter also matches find places, so a row is kept only when its own
   ``productionPlaces`` names the place.
2. CATALOGUE NUMBER — search rows carry no literature, but a quoted phrase
   search does reach it: ``"Galster 99"`` returns the records citing that
   number. One query per Galster number, one per Jesse number of our finals;
   a lettered or double number («20B», «20/23») is read from the record.
3. DENOMINATION — one query per ``nominalValueUnit``.

A candidate belongs to a Fuß when a number it cites is the number of a final of
that Fuß (``data/v2/final``): ``tier: number``. A record that cites no number
but fits by issuer, denomination, place and dating is opened and kept with its
weight and literature as ``tier: review`` (``to_review``); the Fuß is then a
question for the coin itself, not answered here.

Writes ``scripts/cache/shm/candidates/<name>.json`` (the candidates) and
``<name>_pool.json`` (everything the search returned, so that a wider scope can
be cut from it with ``--from-pool`` and no new search). A full search takes
about 40 minutes.

Usage::

    python scripts/search_shm.py [--name lybsk_guldgylden_nobel] [--from-pool]
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.paths import SHM_CACHE  # noqa: E402
from lib.yaml_cache import load_path  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
API = "https://samlingar.shm.se/api/v1/"
USER_AGENT = "Mozilla/5.0 (research; numismatic register)"
SLEEP_SECS = 2.5
ROWS = 500                      # the API's own ceiling
BASE = {"type": "object", "objectName": "Mynt"}

FUESSE = ("luebischer_muenzfuss", "rhinsk_gylden_fod", "nobel_fod")
YEARS = (1350, 1571)

# SHM's own spelling of the issuers (facet «person»); case-sensitive, exact.
PERSONS = (
    "Erik av Pommern", "Kristofer av Bayern", "Kristian I", "Hans (Johan II)",
    "Kristian II av Danmark", "Fredrik I av Danmark", "Christian III av Danmark",
    "Fredrik II av Danmark", "Riksrådet i Danmark", "Interregnum",
    "Norby, Sören Severin", "Ivarsson, Gaute", "Erik Valkendorf",
    "Kock d.ä., Jörgen", "Gulden, Poul", "Olof Håkansson av Danmark och Norge",
    "Albrekt VII av Mecklenburg",
)
PLACES = (
    "Danmark", "Norge", "Flensburg", "Husum", "Gottorp", "Schleswig", "Slesvig",
    "Holstein", "Schleswig-Holstein", "Ribe", "Næstved", "Lund", "Malmö",
    "Köpenhamn", "Roskilde", "Aalborg", "Aarhus", "Århus", "Odense", "Randers",
    "Gurre", "Landskrona", "Bergen", "Nidaros", "Trondheim", "Oslo", "Hamar",
)
# Gold of our gulden line struck after YEARS (Christian IV, the dukes).
GOLD_PERSONS = ("Kristian IV av Danmark", "Fredrik III av Holstein-Gottorp",
                "Christian Albert av Schleswig-Holstein-Gottorp",
                "Johan den yngre")
GOLD_UNITS = ("nobel", "rhensk gyllen", "gyllen", "gulden")
UNITS = (
    "hvid", "skilling", "Søsling", "sechsling", "sterling", "kopparsterling",
    "penning", "penningar", "pfennig", "witten", "mark", "Klipping", "Schilling",
    "schilling", "Blaffert", "Dreiling", "örtug", "silvergyllen", "nobel",
    "rhensk gyllen", "gyllen", "gulden", "okänd",
)


GALSTER_TITLE = "Unionstidens udmøntninger"


def call(endpoint: str, **params) -> dict:
    # %20, never «+»: the API does not decode a plus and then answers 0 hits.
    url = API + endpoint + "?" + urllib.parse.urlencode(
        params, doseq=True, quote_via=urllib.parse.quote)
    for attempt in range(6):
        time.sleep(SLEEP_SECS)
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT,
                                                   "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise
            print(f"  HTTP {e.code}, waiting", file=sys.stderr)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            print(f"  {e}, waiting", file=sys.stderr)
        time.sleep(20 * (attempt + 1))
    raise RuntimeError(f"no answer: {url}")


def search(**params) -> list[dict]:
    """All rows of a query; raises when the pages do not add up to the total."""
    rows: list[dict] = []
    while True:
        d = call("search", **BASE, **params, rows=ROWS, offset=len(rows))
        rows += d["items"]
        if len(rows) >= d["totalResults"] or not d["items"]:
            break
    if len(rows) != d["totalResults"]:
        raise RuntimeError(f"{params}: {len(rows)} rows of {d['totalResults']}")
    return rows


def record(row: dict) -> dict:
    f = {k: (v or {}).get("value") for k, v in row["fields"].items()}

    def val(key):
        v = f.get(key)
        return None if v in (None, "", "—") else v
    return {
        "uuid": row["id"],
        "object_number": val("objectNumber"),
        "url": f"https://samlingar.shm.se/object/{row['id']}",
        "title": row.get("title"),
        "dates": val("productionDates"),
        "places": val("productionPlaces"),
        "creators": val("creators"),
        "accession": val("relatedAccession"),
        "museum": val("managingInstitution"),
        "image": bool(row.get("image")),
        "units": [], "galster": [], "jesse": [], "found_by": [],
    }


def years_of(dates: str | None) -> tuple[int, int] | None:
    ys = [int(y) for y in re.findall(r"\b(\d{3,4})\b", dates or "")]
    return (min(ys), max(ys)) if ys else None


def bases(value) -> set[str]:
    """Number bases of a catalogue value: ['92A', '20/23'] → {'92', '20', '23'}."""
    vals = value if isinstance(value, list) else [value]
    return {n for v in vals if v is not None for n in re.findall(r"\d+", str(v))}


def galster_number(line: str) -> str | None:
    """The Galster number of a literature line. SHM also prints «G:31» and
    «Glaster 31»; «Jfr. Galster 37B» is a comparison, not the coin's number;
    «…, 1972 (Galster, Georg)» names the work without a number."""
    if GALSTER_TITLE not in line:
        return None
    m = re.search(r"(?<!Jfr\. )(?:Galster |Glaster |G:\s?)(\d[^(]*)", line)
    return m[1].strip() if m else None


def cited(text: str) -> str:
    """The number the record claims, without a «jfr» (cf.) comparison: «42/ jfr.
    Ahlström 1976: s. 32» → «42»; a line that is all comparison → «»."""
    return re.split(r"/?\s*jfr", text, flags=re.I)[0].strip()


def to_review(e: dict) -> bool:
    """A record of the pool that cites no number but whose issuer, denomination,
    place and dating fit the three Füße (the finals as of 2026-12-02)."""
    who, places = e["creators"] or "", e["places"] or ""
    units, y = set(e["units"]), years_of(e["dates"])
    if "örtug" in units or re.search("Stockholm|Västerås|Åbo|Söderköping", places):
        return False
    danish = not places or re.search(
        "Danmark|Norge|Malmö|Næstved|Lund|Gurre|Flensburg|Bergen|Nidaros", places)
    if units & {"nobel", "rhensk gyllen", "gyllen", "gulden"}:
        return True
    if re.search(r"Hans \(Johan II\)|Ivarsson, Gaute|Riksrådet i Danmark", who):
        return True
    if re.search("Erik av Pommern|Kristofer av Bayern|Kristian I ", who):
        return bool(danish) and "Sverige" not in places
    if "Kristian II av Danmark" in who:       # skilling 1514-1523 and klippings: no
        return "hvid" in units or bool(y and 1525 <= y[0] <= 1536) or "Norge" in places
    if "Fredrik I av Danmark" in who:
        return True
    if "Christian III av Danmark" in who:
        return "Flensburg" in places or bool(y and y[0] >= 1534 and y[1] <= 1537)
    if "Norby" in who:
        return "Landskrona" in places
    if "Flensburg" in places:
        return True
    return bool(danish and places and units & {"hvid", "sterling"}
                and (y is None or y[1] >= 1390))


def scope() -> tuple[dict, dict]:
    """({Galster base: fuss}, {Jesse number: fuss}) of the finals in FUESSE."""
    gal: dict[str, str] = {}
    jes: dict[str, str] = {}
    for p in sorted((ROOT / "data/v2/final").glob("*.yml")):
        for c in (load_path(p) or {}).get("coins") or []:
            if c.get("fuss") not in FUESSE:
                continue
            cat = c.get("catalog") or {}
            for target, reg in ((gal, "galster"), (jes, "jesse")):
                for n in bases(cat.get(reg)):
                    if target.setdefault(n, c["fuss"]) != c["fuss"]:
                        raise RuntimeError(f"{reg} {n} in two Füße")
    return gal, jes


def collect(jes: dict, pool_file: Path) -> dict[str, dict]:
    """The three search passes; saves and returns the pool."""
    pool: dict[str, dict] = {}

    def add(rows, tag):
        for r in rows:
            e = pool.setdefault(r["id"].lower(), record(r))
            if tag not in e["found_by"]:
                e["found_by"].append(tag)

    for p in PERSONS:
        rows = search(person=p)
        add(rows, f"person:{p}")
        print(f"person {p}: {len(rows)}", flush=True)
    for pl in PLACES:
        rows = search(location=pl)
        keep = []
        for r in rows:
            e = record(r)
            places = [x.strip() for x in (e["places"] or "").split(",")]
            y = years_of(e["dates"])
            if pl in places and (y is None or (y[0] <= YEARS[1] and y[1] >= YEARS[0])):
                keep.append(r)
        add(keep, f"place:{pl}")
        print(f"place {pl}: {len(rows)} found, {len(keep)} struck there in {YEARS}", flush=True)
    for p in GOLD_PERSONS:
        for u in GOLD_UNITS:
            add(search(person=p, nominalValueUnit=u), f"gold:{p}/{u}")

    # Which number each record cites. A phrase matches whole tokens only:
    # «Galster 20» does not return «Galster 20B» or «Galster 20/23».
    def tag_number(reg: str, number: str):
        rows = search(query=f'"{reg.capitalize()} {number}"')
        for r in rows:
            e = pool.setdefault(r["id"].lower(), record(r))
            if number not in e[reg]:
                e[reg].append(number)
        if rows:
            print(f"{reg} {number}: {len(rows)}", flush=True)
    for n in range(1, 182):
        tag_number("galster", str(n))
    for n in sorted(jes, key=int):
        tag_number("jesse", n)

    for u in UNITS:
        n = 0
        for r in search(nominalValueUnit=u):
            if (e := pool.get(r["id"].lower())):
                e["units"].append(u)
                n += 1
        print(f"unit {u}: {n}", flush=True)

    # The records that cite Galster with a number the phrases missed: read the
    # number in the record itself.
    rest = []
    for r in search(query=f'"{GALSTER_TITLE}"'):
        e = pool.setdefault(r["id"].lower(), record(r))
        if not e["galster"]:
            rest.append(e)
    print(f"Galster cited, number not matched by a phrase: {len(rest)}", flush=True)
    for e in rest:
        f = call(f"object/{e['uuid']}").get("fields") or {}
        lit = (f.get("documentation") or {}).get("value") or []
        e["literature"] = lit
        for line in lit:
            if (n := galster_number(line)):
                e["galster"].append(n)

    pool_file.parent.mkdir(parents=True, exist_ok=True)
    dump(pool_file, {"searched": time.strftime("%Y-%m-%d"), "years": YEARS}, pool.values())
    return pool


def dump(path: Path, head: dict, records) -> None:
    recs = sorted(records, key=lambda e: (e["object_number"] or "", e["uuid"]))
    path.write_text(json.dumps({**head, "count": len(recs), "records": recs},
                               ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def classify(pool: dict[str, dict], gal: dict, jes: dict) -> None:
    """Set ``fuss`` and ``tier`` («number» | «review» | None) on every record."""
    def by_number(e):
        fs = {gal[b] for b in bases([cited(g) for g in e["galster"]]) if b in gal}
        return fs | {jes[b] for b in bases(e["jesse"]) if b in jes}

    todo = [e for e in pool.values()
            if not e["galster"] and not e["jesse"] and to_review(e)]
    print(f"to review, opening each record: {len(todo)}", flush=True)
    for e in todo:
        if "dimensions" not in e:
            f = call(f"object/{e['uuid']}").get("fields") or {}
            e["literature"] = (f.get("documentation") or {}).get("value") or []
            e["nominal"] = (f.get("nominalValues") or {}).get("value")
            e["dimensions"] = (f.get("dimensions") or {}).get("value")
        for line in e["literature"]:
            if (n := galster_number(line)):
                e["galster"].append(n)
            if (m := re.search(r"(?<!\w)Jesse (\d+\w*)", line)):
                e["jesse"].append(m[1])
    review = {e["uuid"] for e in todo}
    for e in pool.values():
        fs = by_number(e)
        e["fuss"] = sorted(fs) or None
        e["tier"] = "number" if fs else (
            "review" if e["uuid"] in review and not e["jesse"]
            and not e["galster"] else None)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--name", default="lybsk_guldgylden_nobel")
    ap.add_argument("--from-pool", action="store_true",
                    help="reuse the saved pool (no search), only classify again")
    args = ap.parse_args()
    folder = SHM_CACHE / "candidates"
    pool_file = folder / f"{args.name}_pool.json"
    gal, jes = scope()
    if args.from_pool:
        pool = {e["uuid"].lower(): e for e in
                json.loads(pool_file.read_text(encoding="utf-8"))["records"]}
    else:
        pool = collect(jes, pool_file)
    classify(pool, gal, jes)
    searched = json.loads(pool_file.read_text(encoding="utf-8"))["searched"]
    dump(pool_file, {"searched": searched, "years": YEARS}, pool.values())
    found = [e for e in pool.values() if e["tier"]]
    dump(folder / f"{args.name}.json",
         {"searched": searched, "fuesse": FUESSE}, found)
    print(collections.Counter((e["tier"], str(e["fuss"])) for e in found))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
