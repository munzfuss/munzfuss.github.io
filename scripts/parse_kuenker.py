#!/usr/bin/env python3
"""Künker auction archive — Phase 2 SYNTHESIS.

Reads `scripts/cache/kuenker/raw/<id>.html` and writes one typed sidecar per
lot, `scripts/cache/kuenker/<id>.json`, plus `_parsed_index.json`. Every field
the lot page gives is kept as printed; the seed builder decides what to use.

Page shape (Auktion 249, 2014)::

    Auktion 249 · Los 1048 … Versteigert 01.07.2014
    DEUTSCHE MÜNZEN UND MEDAILLEN · FLENSBURG          ← section · territory
    <h1> STADT | Dreiling o. J. (Anfang 15. Jahrhundert).
    description: «STADT Dreiling o. J. (…). 0,98 g. Mit … Jesse 427 var.; Lange 6 b var. …»
    properties: Nominal/Jahr, Seltenheit, Zitate

Usage::

    python scripts/parse_kuenker.py
"""
from __future__ import annotations

import html as H
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.paths import KUENKER_CACHE  # noqa: E402

RAW = KUENKER_CACHE / "raw"


def _txt(s: str | None) -> str | None:
    if s is None:
        return None
    s = H.unescape(re.sub(r"<[^>]+>", " ", s))
    return re.sub(r"\s+", " ", s).strip() or None


def _prop(page: str, name: str) -> str | None:
    m = re.search(rf"{re.escape(name)}</th>\s*<td[^>]*>([\s\S]*?)</td>", page)
    return _txt(m.group(1)) if m else None


def _refs(cit: str | None) -> dict:
    out: dict = {}
    for part in (cit or "").split(";"):
        m = re.match(r"\s*([A-ZÄÖÜ][\wäöü.\-]*)\s+(\d+(?:\s?[a-uw-zA-Z](?![a-z]))?)\s*(var\b\.?)?", part)
        if m:
            out.setdefault(m.group(1), []).append(
                {"number": m.group(2).replace(" ", ""), "variant": bool(m.group(3))})
    return out


def parse(lot_id: int, page: str) -> dict:
    a = re.search(r'"value": "Auktion (\d+)"[\s\S]{0,200}?"name": "Losnummer",\s*"value": "(\d+)"', page)
    date = re.search(r"Versteigert[\s\S]{0,400}?(\d\d\.\d\d\.\d{4})", page) \
        or re.search(r"(\d\d\.\d\d\.\d{4})", page)
    # «<b>Auktion 249</b> · <span>Los 1048</span>» precedes the section · territory crumb
    crumbs = [c for c in re.finditer(r"<b>([^<]+)</b>\s*<b>·</b>\s*<span>([^<]+)</span>", page)
              if not c.group(1).strip().startswith(("Auktion", "eLive"))]
    crumb = crumbs[0] if crumbs else None
    h1 = re.search(r'<h1 class="product-detail-name">([\s\S]*?)</h1>', page)
    secs = re.findall(r'class="section-\d">([^<]*)<', h1.group(1)) if h1 else []
    desc = re.search(r'class="product-detail-description-text"[^>]*>([\s\S]*?)</div>', page)
    desc_t = _txt(desc.group(1)) if desc else None
    weights = [float(w.replace(",", ".")) for w in re.findall(r"(\d+,\d+) g\b", desc_t or "")]
    nom_year = _prop(page, "Nominal/Jahr") or (secs[1].strip() if len(secs) > 1 else None)
    denom = re.match(r"(.+?)\s+(?:o\. ?J\.|\d{4})", nom_year or "")
    undated = bool(re.search(r"\bo\. ?J\.", nom_year or ""))
    dating = re.search(r"\(([^)]*)\)", nom_year or "")
    years = [int(y) for y in re.findall(r"\b(1[3-9]\d\d)\b", nom_year or "")] if not undated else []
    cit = _prop(page, "Zitate")
    return {
        "id": str(lot_id),
        "url": f"https://www.kuenker.de/de/archiv/stueck/{lot_id}",
        "page_url": (re.search(r'<link rel="canonical" href="([^"]+)"', page) or [None, None])[1],
        "auction_house": "Künker",
        "auction_no": a.group(1) if a else None,
        "lot_no": int(a.group(2)) if a else None,
        "auction_date": date.group(1) if date else None,
        "section": _txt(crumb.group(1)) if crumb else None,
        "territory": _txt(crumb.group(2)) if crumb else None,
        "issuer": secs[0].strip() if secs else None,
        "nominal_year_printed": nom_year,
        "denomination": denom.group(1).strip() if denom else None,
        "undated": undated,
        "dating_printed": dating.group(1).strip() if dating else None,
        "years": years,
        "weights_g": weights,
        "citations_printed": cit,
        "refs": _refs(cit),
        "rarity_printed": _prop(page, "Seltenheit"),
        "description": desc_t,
        "images": list(dict.fromkeys(re.findall(r'"(https://kuenker\.s3[^"]+\.jpg)"', page)))[:4],
    }


def main() -> int:
    index = {}
    for p in sorted(RAW.glob("*.html")):
        rec = parse(int(p.stem), p.read_text("utf-8"))
        (KUENKER_CACHE / f"{p.stem}.json").write_text(
            json.dumps(rec, ensure_ascii=False, indent=2) + "\n", "utf-8")
        index[p.stem] = {k: rec[k] for k in ("auction_no", "lot_no", "territory", "denomination", "weights_g")}
        print(f"  {p.stem}: {rec['territory']} · {rec['denomination']} · {rec['weights_g']} · {rec['refs']}")
    (KUENKER_CACHE / "_parsed_index.json").write_text(
        json.dumps(index, ensure_ascii=False, indent=2) + "\n", "utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
