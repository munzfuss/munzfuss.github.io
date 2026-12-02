#!/usr/bin/env python3
"""SHM (Statens historiska museer, Stockholm) coin records — Phase 3 SEED.

From the sidecars ``scripts/cache/shm/<object number>.json``
(``scripts/parse_shm.py``) one seed entry per museum object, id
``shm-<object number>``, a cabinet coin «302226_KMK» as ``shm-302226-kmk``.
The harvest is a chosen list (``scripts/fetch_shm.py``: ``OBJECTS`` or a
candidates file), so every sidecar enters the seed.

Fields as the record gives them:

* nominal  — «1 witten» → «1 Witten» (the denomination word capitalised; the
  writer adds the missing «1» of a bare «hvid»); the Swedish names in the
  project's form (``_DENOMINATIONS``: «rhensk gyllen» → «Rhinsk Gylden»)
* metal    — ``materials`` (Silver / Guld / Koppar / Billon)
* weight   — «Vikt 1.38 g», a reading labelled ``shm``; diameter likewise
  when the record gives one. A record of several pieces (``parts``) gives none:
  the figure would be theirs together
* years    — ``productionDates`` as printed («1359 – 1378»); the museum's
  «(Cirka)» is its own reservation → ``year_verified: false`` + `circa`
* ruler    — the issuer (``creators``, «Myntherre») in the project's form
  (``_RULERS``); two issuers («Kristofer av Bayern», «Kristian I» on a coin
  «Galster 20/23») are alternatives → no ruler, both in ``uncertainty``. A
  «Myntmästare» goes to ``mintmaster``. With the ruler the merger derives the
  Galster scope itself, so ``galster_volume`` is not written
* mint     — the towns among the production places, countries and regions
  left out. Several towns on one coin («Lund», «Næstved») are alternatives:
  list form, ``mint_verified: false``
* catalogue — the «Litteratur» locators: a known register into its typed
  field («Jesse 339» → ``jesse: '339'``, «Galster 23c» → ``galster: 23C``),
  any other as «Name# N» in ``others``. A locator that names several numbers
  or doubts its one («20/23», «5?») is no index of this coin — written, it
  would merge the coin into whichever type came first. Each number becomes an
  «unverified» `catalog_marks` entry with the museum's text: shown «(?)», never
  matched on; the citation keeps the text too («cites «Galster 20/23»»)
* image    — the citation says whether the record has a photograph
  (``sources[].image``)
* entity   — from the mint and the first year (``classify_mint_to_entity``:
  Flensburg before 1448 → ``flensborg_medieval``), without a town from the
  country; with neither, the writer's ``_unclassified`` file

The dating carries no stated basis in the record; it is written as printed
(a dating the literature has given up: ``_OLD_DATINGS``), like every museum year, and the class's year is settled by the merge (and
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
from lib.seed_merge import query_settled  # noqa: E402
from lib import uncertainty as unc  # noqa: E402
from lib.mint_registry import (classify_nation_to_entity,  # noqa: E402
                               display_for_alias)
from lib.v2_entity_classify import classify_mint_to_entity  # noqa: E402
from lib.v2_seed_writer import write_v2_seed  # noqa: E402

SOURCE = "shm"

_METALS = {"silver": "silver", "guld": "gold", "koppar": "copper",
           "billon": "billon", "mässing": "brass"}

# «Litteratur» locator register → CatalogRefs field
_TYPED = {"jesse": "jesse", "hauberg": "hauberg", "galster": "galster",
          "schou": "schou", "hede": "hede", "lange": "lange",
          "behrens": "behrens", "gaedechens": "gaedechens", "thomsen": "thomsen",
          "bergsøe": "bergsoe", "aagaard": "aagaard", "kreber": "kreber"}

# «Litteratur» register → the name our `others` use for the same work
_OTHERS = {"ll": "Lagerqvist"}          # «LL 7b», Lagerqvist 1970

_NOMINAL_RE = re.compile(r"^(\d[\d/ ]*)\s+(.+)$")

# Swedish denomination names → the form of our other sources
_DENOMINATIONS = {
    "rhensk gyllen": "Rhinsk Gylden", "kopparsterling": "Kobbersterling",
    "silvergyllen": "Sølvgylden", "örtug": "Ørtug",
}
# whole values whose word and number do not simply stand side by side
_NOMINALS = {"9 penning (gros)": "1 Gros",              # the record's own gloss
             "fyraskilling skilling": "4 Skilling",
             "1/2 skilling": "1 Søsling"}                # as build_metallanalyser_seed

# Erik VII's coins: SHM names one and the same type now by its name, now by its
# worth («sterling» and «3 penning» both on Galster 4, «9 penning (gros)» and
# «9 penning» both on Galster 16).
_ERIK_VII_WORTH = {"3 Penning": "1 Sterling", "9 Penning": "1 Gros"}

# SHM's issuers → our spelling; None = no issuer named
_RULERS = {
    "Erik av Pommern": "Erik VII", "Kristofer av Bayern": "Christoffer III",
    "Kristian I": "Christian I", "Hans (Johan II)": "Hans",
    "Kristian II av Danmark": "Christian II", "Fredrik I av Danmark": "Frederik I",
    "Christian III av Danmark": "Christian III", "Fredrik II av Danmark": "Frederik II",
    "Kristian IV av Danmark": "Christian IV", "Riksrådet i Danmark": "Rigsrådet",
    "Ivarsson, Gaute": "Gaute Ivarsson", "Norby, Sören Severin": "Søren Norby",
    "Okänd": None, "Interregnum": None,
}

# Production places that are no town. «Gotland» is not here: the registry has
# it as the Visby mint.
_REGIONS = {"danmark", "norge", "sverige", "tyskland", "skåne", "mecklenburg",
            "holstein", "england", "svensk besittning", "europa"}
# SHM's town names the registry has in another form
_TOWNS = {"köpenhamn": "Kopenhagen", "lund (skåne)": "Lund"}


def _nominal(raw: list[str]) -> str | None:
    if len(raw) != 1:
        return None
    s = raw[0].strip()
    if s in _NOMINALS:
        return _NOMINALS[s]
    m = _NOMINAL_RE.match(s)
    count, word = (m[1] + " ", m[2]) if m else ("", s)
    word = _DENOMINATIONS.get(word.lower(), word[:1].upper() + word[1:])
    return (count + word) or None


def _metal(materials: list[str]) -> str | None:
    found = {_METALS.get(m.strip().lower()) for m in materials}
    found.discard(None)
    return found.pop() if len(found) == 1 else None


def _mints(places: list[str]) -> list[str]:
    """The towns among the production places, in the record's order; one the
    registry does not know («Rostock») as printed."""
    out: list[str] = []
    for p in places:
        if p.lower() in _REGIONS:
            continue
        town = _TOWNS.get(p.lower()) or display_for_alias(p) or p
        if town not in out:
            out.append(town)
    return out


def _people(creators: list[dict]) -> tuple[list[str], list[str]]:
    """(issuers as SHM prints them, mintmasters «Dines Blicher»)."""
    issuers, masters = [], []
    for c in creators:
        if c["role"] == "Myntmästare":
            last, _, first = c["name"].partition(", ")
            masters.append(f"{first} {last}".strip())
        elif c["role"] in (None, "Myntherre"):
            issuers.append(c["name"])
        else:
            print(f"  role {c['role']!r} of {c['name']!r} not used", file=sys.stderr)
    return issuers, masters


def _catalog(literature: list[dict]) -> dict:
    cat: dict = {}
    others: list[str] = []
    for lit in literature:
        reg, num = lit.get("register"), lit.get("number")
        if not reg or not num:
            continue
        field = _TYPED.get(reg.lower())
        if field == "galster":          # «23c» — the letters as our finals have them
            num = num.upper()
        if field:
            prev = cat.get(field)
            cat[field] = num if prev is None else sorted({*([prev] if isinstance(prev, str) else prev), num})
        else:
            others.append(f"{_OTHERS.get(reg.lower(), reg)}# {num}")
    if others:
        cat["others"] = others
    return cat


# A dating SHM prints that the literature has given up: (Galster number, dating
# as printed) → the reason. The seed then carries no year (the class's comes
# from the other sources) and shows the printed one as `year_mark` «(!)».
# Galster 22, the Council's hvid of Malmø: 119 of SHM's 128 have «1448», the
# dating before Østergaard 1995, 8 have «1481 – 1483» (curator 2026-12-02).
# Galster 21, the skilling, IS of 1448 (Stefke 1995): not listed here.
_OLD_DATINGS = {
    ("22", "1448"): {
        "de": "Ältere Datierung.\n[b]danskmoent.dk[/b]: [i]«Denne hvid henførtes længe til interregnet 1448, men synes nu præget af rigsrådet i perioden 1481-1483 inden kong Hans.»[/i] (dt.: «Dieser Hvid wurde lange dem Interregnum 1448 zugewiesen, scheint nun aber vom Reichsrat in der Zeit 1481–1483 vor König Hans geprägt.»)\n[b]Stefke 1995[/b]: [i]«Det danske rigsråd har i 1448 kun ladet præge skillinge og 1481-83 kun hvide»[/i] (dt.: «Der dänische Reichsrat hat 1448 nur Skillinge und 1481–83 nur Hvide prägen lassen»).",
        "en": "Older dating.\n[b]danskmoent.dk[/b]: [i]«Denne hvid henførtes længe til interregnet 1448, men synes nu præget af rigsrådet i perioden 1481-1483 inden kong Hans.»[/i] (transl.: «This hvid was long assigned to the interregnum of 1448, but now appears to have been struck by the Council of the Realm in the period 1481–1483, before King Hans.»)\n[b]Stefke 1995[/b]: [i]«Det danske rigsråd har i 1448 kun ladet præge skillinge og 1481-83 kun hvide»[/i] (transl.: «The Danish Council of the Realm had only skillings struck in 1448 and only hvide in 1481–83»).",
        "uk": "Старе датування.\n[b]danskmoent.dk[/b]: [i]«Denne hvid henførtes længe til interregnet 1448, men synes nu præget af rigsrådet i perioden 1481-1483 inden kong Hans.»[/i] (перекл.: «Цей гвід довго відносили до міжкоролів’я 1448 року, але тепер видається, що його карбувала державна рада в період 1481–1483 років, до короля Ганса.»)\n[b]Stefke 1995[/b]: [i]«Det danske rigsråd har i 1448 kun ladet præge skillinge og 1481-83 kun hvide»[/i] (перекл.: «Данська державна рада в 1448 році карбувала лише скілінги, а в 1481–83 роках — лише гвіди»).",
        "da": "Ældre datering.\n[b]danskmoent.dk[/b]: [i]«Denne hvid henførtes længe til interregnet 1448, men synes nu præget af rigsrådet i perioden 1481-1483 inden kong Hans.»[/i]\n[b]Stefke 1995[/b]: [i]«Det danske rigsråd har i 1448 kun ladet præge skillinge og 1481-83 kun hvide»[/i].",
    },
}

# «20/23», «155, 157-160», «5?», «20/23?», «19B? treklöver …» (what follows the
# numbers is the cataloguer's remark)
_OPEN_PART = r"(\d+[A-Za-z]?)(?:\s*-\s*(\d+))?\s*\??"
_OPEN_RE = re.compile(rf"{_OPEN_PART}(?:\s*[/,]\s*{_OPEN_PART})*")


def _open_numbers(text: str) -> list[str]:
    """The single numbers an open locator offers, ranges written out."""
    m = _OPEN_RE.match(text)
    out: list[str] = []
    for a, b in re.findall(_OPEN_PART, m[0] if m else ""):
        out += ([str(n) for n in range(int(a), int(b) + 1)]
                if b and a.isdigit() else [a.upper()])
    return list(dict.fromkeys(out))


def _open_marks(literature: list[dict], cat: dict) -> list[dict]:
    """«Galster 20/23» → one «unverified» mark per number, each naming both;
    «Galster 5?» → one mark without alternatives (schema CatalogMark). Only for
    a register with its own field; a number the record also cites without
    doubt is left to that citation."""
    marks = []
    for lit in literature:
        field = _TYPED.get((lit.get("register") or "").lower())
        if not field or not lit.get("open_number"):
            continue
        nums = _open_numbers(lit["open_number"])
        have = cat.get(field)
        if query_settled({"options": nums}, have if isinstance(have, list) else [have or ""]):
            continue
        for n in nums:
            mk = {"register": field, "value": n, "kind": "unverified",
                  "as_printed": lit["locator"].strip()}
            if len(nums) > 1:
                mk["options"] = list(nums)
            marks.append(mk)
    return marks


def _ref(side: dict) -> str:
    bits = [f"acc. {side['accession']}"] if side.get("accession") else []
    if side.get("sub_number") not in (None, "?"):
        bits.append(f"sub-no. {side['sub_number']}")
    bits += [f"cites «{lit['register']} {lit['open_number']}»"
             for lit in side.get("literature") or [] if lit.get("open_number")]
    return f"SHM {side['object_number']}" + (f" ({', '.join(bits)})" if bits else "")


def entry_for(side: dict) -> dict:
    places = side.get("places") or []
    y0, y1 = side.get("year_first"), side.get("year_last")
    towns = _mints(places)
    entity = classify_mint_to_entity(towns, year=y0) if towns else None
    via = "mint" if entity else None
    if entity is None and not towns:
        # from the last, the closest («Danmark», «Norge» — as «Danmark»,
        # «Norge», «Bergen»: Norway under the Danish crown)
        entity = next((x for p in reversed(places)
                       if (x := classify_nation_to_entity(p, year=y0))), None)
        via = "nation" if entity else None
    issuers, masters = _people(side.get("creators") or [])
    for name in issuers:
        if name not in _RULERS:
            print(f"  SHM {side['object_number']}: issuer {name!r} not in _RULERS, "
                  "kept as printed", file=sys.stderr)
    rulers = [r for r in (_RULERS.get(n, n) for n in issuers) if r]
    nominal = _nominal(side.get("nominal_raw") or [])
    if rulers == ["Erik VII"]:
        nominal = _ERIK_VII_WORTH.get(nominal, nominal)
    metal = _metal(side.get("materials") or [])
    w, d = side.get("weight_g"), side.get("diameter_mm")
    if str(side.get("parts") or "1") != "1":      # «1» — a string in the API
        print(f"  SHM {side['object_number']}: {side['parts']} pieces, "
              "measurements left out", file=sys.stderr)
        w = d = None
    e = {
        "id": f"{SOURCE}-{side['object_number'].lower().replace('_', '-')}",
        "fuss": "seed_unsorted",
        "phase": SOURCE,
        "kind": "kurant",
        "nominal": nominal,
        "ruler": rulers[0] if len(rulers) == 1 else None,
        "mint": towns[0] if len(towns) == 1 else (towns or None),
        "mint_verified": len(towns) == 1,
        "catalog": _catalog(side.get("literature") or []),
        "metal": metal,
        "metal_verified": metal is not None,
        "weight_rough_g": [{"value": w, "source": SOURCE}] if w is not None else None,
        "weight_rough_verified": w is not None,
        "diameter_mm": [{"value": d, "source": SOURCE}] if d is not None else None,
        "diameter_mm_verified": d is not None,
        "issuing_entity": entity,
        "verified": False,
        "sources": [{"type": "museum", "url": side["url"], "ref": _ref(side),
                     "image": bool(side.get("images"))}],
    }
    marks = _open_marks(side.get("literature") or [], e["catalog"])
    if marks:
        e["catalog_marks"] = marks
    if via == "nation":
        e["entity_classified_via"] = via
    if masters:
        e["mintmaster"] = ", ".join(masters)
    old = None
    if y0 and len(side.get("dates_raw") or []) == 1:
        old = _OLD_DATINGS.get((e["catalog"].get("galster"), str(y0) if y0 == y1 else f"{y0}-{y1}"))
    if old:
        e["year_mark"] = {"kind": "erroneous", "value": side["dates_raw"][0],
                          "reason": dict(old)}
    elif y0:
        e.update(year_first=y0, year_last=y1,
                 year_label=f"{y0}" if y0 == y1 else f"{y0}-{y1}",
                 year_ranges=[[y0, y1]])
        if side.get("year_circa"):
            e["year_verified"] = False
            unc.add(e, "year", "circa", SOURCE, as_printed=side["dates_raw"][0],
                    value=unc.year_value(y0, y1))
    if len(rulers) > 1:
        unc.add(e, "ruler", "alternatives", SOURCE, as_printed="; ".join(issuers),
                value=", ".join(rulers))
    if len(towns) > 1:
        unc.add(e, "mint", "alternatives", SOURCE, as_printed=", ".join(places),
                value=", ".join(towns))
    return e


def collect() -> list[dict]:
    coins = []
    for p in sorted(SHM_CACHE.glob("*.json")):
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
        print(f"  {c['id']:<16} {str(c['nominal']):<12} {str(c['mint']):<12} "
              f"{c.get('year_label')}  {c['issuing_entity']}  {c['catalog']}")
    stats = write_v2_seed(
        coins, SOURCE,
        "SHM — Statens historiska museer, Stockholm (samlingar.shm.se), coins of "
        "Ekonomiska museet – Kungliga myntkabinettet: chosen object records "
        "(scripts/fetch_shm.py), one entry per object.",
        source_label=SOURCE,
        dry_run=args.dry_run,
    )
    for ent, s in sorted(stats["per_entity"].items()):
        print(f"  {ent:<20} {s}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
