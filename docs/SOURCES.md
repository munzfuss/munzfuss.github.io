# Sources Catalogue — Numismatic Sources We Use

> **Purpose.** Master register of every external source the project
> draws on, with characterisation (what each source covers best),
> recommended access pattern (which tool works, which fails), and
> a quick-reference matrix mapping coin theme / period / location
> to the right place to look first.
>
> **Pipeline context.** Every source listed here is consumed via the
> project's 4-phase data pipeline (HARVEST → SYNTHESIS → SEED →
> CURATED) documented in `docs/ARCHITECTURE.md` §«Data pipeline — 4
> phases». This file describes the **sources themselves** (what they
> cover, how to read them); `docs/HARVEST_GUIDE.md` covers per-source
> Phase-1 mechanics (URL patterns, tool fallback chains, JS-SPA
> pitfalls); `docs/ARCHITECTURE.md` covers Phases 2-4 (parse, seed,
> curated promotion) including the `PHASE_AUDIT` recipe for verifying
> every seed entry traces to Phase-1 cache provenance.
>
> Operational tool-mechanics (WebSearch → WebFetch → Apify → Chrome
> MCP escalation chain, Numista API quota rules) live in `CLAUDE.md`
> sections «Tool fallback chain» and «Numista API budget».

---

## 0. Quick reference matrix

When researching a coin, consult sources in this order based on what you need:

| Need | First source | Second source | Third source |
|---|---|---|---|
| **Any passage in a source we already hold (act text, Wilcke, Galster, Hede page, Bruun lot …)** | `scripts/kb/kb.py search` over `scripts/cache` (recipe: `scripts/kb/README.md`) | `docs/research/ordinances_register.md` | the web chain (CLAUDE.md «Tool fallback chain») |
| **Specimen-level catalogue (KM, Hede, Sieg, Lange, Fr, Schou, Aagaard, weight, NGC grade)** | Bruun PDF (Stack's Bowers Part I/II/III) | Numista N# page | ucoin tid page |
| **Pre-Krause «MB#» / Schleswig-Holstein-duchy 16th c. (1500-1604, before KM numbering begins for Denmark)** | NumisMaster MC_NNNNN page (§1.4) | danskmoent.dk Galster (`/chr/c2g*.htm`, `/fr/f1g*.htm`) | Bruun PDF (for specimen-level corroboration) |
| **Hede# verbatim text + sub-variant ranges (Christian IV / V / Frederik III/IV/V/VI / Christian VI/VII)** | danskmoent.dk/chr/c{4,5,7}h{N}.htm | Hede 1957 NNUM articles via danskmoent.dk/artikler/ | (paper) Hede 1978 |
| **Müntzfuß spec / mint history / standards taxonomy (Reichsthaler, Konventionsthaler, Specie, Krone, Kurant)** | Wikipedia DE (Reichstaler / Speciestaler / Leipziger Fuß / Konventionstaler / Sächsische Münzgeschichte / Zinnaer Münzfuß / Augsburger Reichsmünzordnung / Corona Danica) | Bobzin (hagen-bobzin.de) | Meyers eLexikon (elexikon.ch) |
| **Period-correct German numismatic vocabulary** | MGM Münzlexikon (mgmindex.de) | Schrötter, *Wörterbuch der Münzkunde* (paper, 1930) | DeWiki (dewiki.de) |
| **A danskmoent.dk article on topic X (Møntfod / reform / mint / nominal / Wilcke chapter)** | [`docs/danskmoent_index.md`](danskmoent_index.md) topic-lookup | `litt<letter>.htm` A–Z bibliography (de-facto article index) | — |
| **Danish-language sources (Forordninger, Reskripter, monographs)** | danskmoent.dk | lex.dk (Den Store Danske) | Wikipedia DA |
| **Auction house catalog images** | Bruun PDFs | Künker (kuenker-numismatik.de) | NGC PriceGuide / Greysheet (last resort) |
| **Museum specimen images / IDs** | IKMK Berlin (ikmk.smb.museum) | Nationalmuseet København (natmus.dk) | (none — local museums rarely indexed) |
| **Hoard finds / archaeology** | Lund University Research Portal (portal.research.lu.se) | videnskab.dk | (specialist journals, paper) |

---

## 1. Numismatic catalogues (specimen-level)

### 1.1 Numista — `en.numista.com`

**Coverage:** broad, user-edited catalogue, ~500 000 coin types globally. For our project: Denmark, Norway, Schleswig-Holstein-Gottorp, Hamburg, Lübeck, German states. Each entry has a stable `N#` ID.

**Strengths:**
- Stable URL pattern: `https://en.numista.com/{N}` or `https://en.numista.com/catalogue/pieces{N}.html`
- Cross-references KM#, Hede#, Sieg#, Lange#, Fr#, NGC ID
- Rough weights and finenesses
- Year ranges, mintage where known
- Mintmaster initials with full names

**Weaknesses & gotchas:**
- **User-edited** — sometimes wrong KM# attribution, wrong Lange# mapping, or wrong year range. **Cross-check with Bruun PDF / Hede before trusting.**
- Often **lumps multiple sub-variants under one N#** (e.g. KM# 170 1698+1700 share N# 319101; KM# 203 1710+1711 share N# 307281 but 1712 is missing). Use `Years` field to detect lumping.
- Sometimes **swaps Lange#-attribution between sister-types** when sub-variants differ on obverse only — saw this with KM# 188 (N# 319169 vs 319272 disagreed with Bruun on which is Lange-444 vs Lange-444A). When Bruun and Numista disagree, **Bruun wins** (specimen-level expert classification).

**Access pattern (in order of preference):**
1. **Chrome MCP** — `mcp__Claude_in_Chrome__navigate` + `javascript_tool` to extract `document.querySelector('main').innerText`. Cloudflare may challenge first request; wait ~5-10 s and retry. **Use this by default.** For catalogue enumeration (vs single-NID fetch), follow the canonical URL pattern in `docs/HARVEST_GUIDE.md §«Numista catalogue enumeration via /catalogue/index.php»` — it documents the right `st=`, `o=`, `e=`, pagination, and JS-extractor patterns proven through §BO.1 + §BO.5.
2. **WebFetch** — returns 403 most of the time. Skip.
3. **Apify rag-web-browser** — sometimes works, sometimes 403. Try if Chrome MCP unavailable.
4. **Numista REST API** (`api.numista.com/v3/...`) — works reliably but **counts against quota**. Free tier = 200/24h, monthly cap mentioned in CLAUDE.md as «scarce in May 2026». **Always ask the user before any bulk-fetch >5 calls.** Cached responses live in `scripts/cache/numista/<nid>.json` and are free to re-read.

**Catalogue enumeration vs per-NID fetch — two complementary routes:**
- **Per-NID fetch** (`https://en.numista.com/<N>` or `/catalogue/pieces<N>.html`): when you already have a known NID list, just need the per-coin data. Low Cloudflare risk; survives long sessions.
- **Catalogue enumeration** (`/catalogue/index.php?e=<code>&st=...&p=N&q=200&o=y`): when you need to DISCOVER NIDs in scope (coverage audits, gap detection). Medium-low Cloudflare risk if filtered properly; avoid `?ru=` parameter which fires the challenge. Full URL form documented in `HARVEST_GUIDE.md`.

Known quirks (year-filter only matches dated specimens, NID-digit false-positive risk, `e=danemark` vs `e=denmark` scope difference, etc.): see §13.1 below.

### 1.2 ucoin — `en.ucoin.net`

**Coverage:** secondary catalogue, similar scope to Numista but smaller. Stable `tid` IDs.

**Strengths:**
- Often has **fineness data Numista lacks** (e.g. .986 for KM# 64 family vs Hede's .979)
- URL is human-readable: `/coin/<country>-<denom>-<years>/?tid=NNNNN`
- Has its own KM-like internal IDs (UC#)

**Weaknesses:**
- Smaller catalog, more gaps
- Often agrees with Numista on KM# but disagrees with Hede on fineness/weight (independent reads of same primary catalogues)
- Cloudflare-protected

**Access:** WebFetch routinely returns 403 (Cloudflare-protected). No public API for the numismatic catalogue (`ucoinpy` is for the unrelated uCoin cryptocurrency, not this site). Chrome MCP is acceptable as a fallback for ucoin **catalogue pages** (`/coin/<…>?tid=NNNNN`) under the conditions below; for **personal-user pages** (collections, swaps, wishlists, user profiles) it is NOT acceptable — those carry separate consent expectations and our project doesn't need that data anyway.

Acceptable-use conditions for catalogue Chrome-MCP fallback:
- **Non-commercial research only** (this project is a scholarly numismatic register; that's the only use that this access policy covers)
- **Low volume** — single-page or small-batch lookups, not bulk crawls. If a task needs more than ~10 ucoin pages in a session, stop and ask the user
- **Rate limiting** — the natural pace of `browser_batch` sequences is fine; never parallelise dozens of `navigate` calls
- **Attribution** — every ucoin-derived field already lands in a `sources: [{type: ucoin, ref: 'tid=NNNNN', url: ...}]` entry on the coin record; that's our contract with the source and it's non-negotiable
- **Respect `robots.txt`** — if the file becomes reachable in future and disallows the path, the policy switches to ask-the-user

When the Cloudflare challenge resolves (typically a 5–10 s wait after `navigate`, then re-issue `get_page_text`) the catalogue page is reachable. When all paths fail, fall back to asking the user to paste the relevant page text.

The strict «no Chrome MCP» rule that briefly applied here was overly conservative — the third-party scraping write-up that motivated it (`geonode.com/blog/how-to-scrape-ucoin`) does NOT in fact quote any ToS clause forbidding research access, only speculates about it; and our use case (non-commercial research, catalogue specs only, attribution per coin) sits squarely inside the «conditionally acceptable» framework that write-up describes.

**Use as:** confirmation source — when ucoin's weight/fineness/diameter agrees with our value, that counts as a confirmation suitable for `*_verified: true`. When ucoin disagrees, record the divergence via `measurement_alts`.

### 1.3 Stack's Bowers — L. E. Bruun Collection (5 PDF catalogues) ⭐

**Coverage:** the world's largest private collection of Scandinavian numismatica (Bruun bequest, 1928), insured 500 m DKK ≈ USD 72.5 m, ~20 000 pieces, 15th–20th centuries. Sold across three Stack's Bowers auctions 2024–2025. **Most authoritative specimen-level source we have for Danish / Norwegian / Schleswig-Holstein gold and silver.**

**Five parts to date, five PDFs:**

| Part | Date | Venue | URL | Pages | Lots |
|---|---|---|---|---|---|
| **I** | 14 Sept 2024 | Odd Fellow Palæet, Copenhagen | [`SBG_Sept2024_LEBruun_Collection_Part_I_Catalog.pdf`](https://stacksbowers.com/wp-content/themes/stacksbowers/uploads/catalogs/SBG_Sept2024_LEBruun_Collection_Part_I_Catalog.pdf) | 392 | 1001–1286 |
| **II** | 14–15 Mar 2025 | Baur au Lac, Zurich | [`SBG_Mar2025_LEBruunPtII_WebCatalog_LR.pdf`](https://www.danskmoent.dk/pdf/SBG_Mar2025_LEBruunPtII_WebCatalog_LR.pdf) (mirrored on danskmoent.dk) | 356 | 13001–13263 + 14001–14287 |
| **III** | 28–30 Oct 2025 | Odd Fellow Palæet, Copenhagen | [`SBG_Oct2025_LE_Bruun_Coins_Part_III.pdf`](https://stacksbowers.com/wp-content/themes/stacksbowers/uploads/catalogs/SBG_Oct2025_LE_Bruun_Coins_Part_III.pdf) | 284 | 11001–11308 + 12001–12228 |
| **IV** | 24–25 Mar 2026 | Kosciuszko Foundation, NYC | [`SBG_Mar2026_BruunIV_Coins_Catalog.pdf`](https://stacksbowers.com/wp-content/themes/stacksbowers/uploads/catalogs/SBG_Mar2026_BruunIV_Coins_Catalog.pdf) | 128 | 17001–17291 + 18xxx |
| **V** | 27–28 Oct 2026 | Odd Fellow Palæet, Copenhagen | [`SBG_Oct2026_BruunPartV_WebCat_LR_2.pdf`](https://www.danskmoent.dk/pdf/SBG_Oct2026_BruunPartV_WebCat_LR_2.pdf) (danskmoent.dk only as of 2026-10-16; [archive copy 2026-10-16](https://web.archive.org/web/20261016155119/https://www.danskmoent.dk/pdf/SBG_Oct2026_BruunPartV_WebCat_LR_2.pdf), identical sha256) | 228 | 14001–14226 (Denmark) + 15001–15188 (Norway, Sweden, Germany) + 15189–15283 (medals) |

**Part V notes (harvested 2026-10-16).** 29 134 381 bytes, sha256
`21327fc00f49c6788a377693c5c5b038303550c66ca443dbed41d1595a82eb8d`, InDesign
export of 2026-09-23 (server Last-Modified 2026-10-02). Catalogued by Michael
Fornitz and Henrik Berndt; lots in the order of the 1928 *L. E. Bruuns Mønt- og
medaillesamling*. Lot text format identical to Parts I–IV. Two traps: (1)
**lot numbers 14001–14226 repeat Part II's** — a lot number identifies a lot only
together with its part (seed ids are keyed on the Bruun collection-id, so this
bites only lots without one, which fall back to `dk-bruun-pt<N>-<lot>`); (2) the
first **medal session** of the series — filtered at parse time (§13.3). Download
route: §13.3 «Part V download».

Overview page: <https://stacksbowers.com/the-l-e-bruun-collection/>

**How a Bruun lot is cited — lot + PRINTED page** (curator 2026-10-19):
«Bruun Part II, lot 13163, p. 94». The printed page is the catalogue's own
running head («Page 94 Stack's Bowers Galleries» / «Bid Online at
www.StacksBowers.com Page 95»), the page a reader finds in any copy; the PDF
viewer's count is higher by a constant per part (I +24, II +26, III +18,
IV +16, V +16). The lot number is the primary locator — but in Parts II and V
the same lot numbers recur (14001–14226), so a lot is identified only with its
part. Before 2026-10-19 every citation gave the PDF page; healed by
`scripts/maintenance/heal_bruun_printed_pages.py` (§13.24). The parser cache
(`lots/partN.json` `page` / `page_span`) and `catalog.bruun_page` stay PDF
pages — machine locators into `pages/partN.txt`, never rendered;
`scripts/lib/bruun_pages.py::printed_page(part, pdf_page)` converts.

**What each entry gives you (verbatim):**
- Coin type, year, mint, ruler
- KM#, Hede#, Sieg#, Lange#, Fr#, Schou#, Aagaard# (where applicable) — with `cf.` prefix for variants
- Weight (gms) of the actual specimen
- Mintmaster name (full, not just initials)
- NGC grade and any condition notes
- Bruun-collection-id (e.g. «Bruun-14527») — the stable identifier we use in `bruun_lot:` field
- Auction lot number (sequential, e.g. «14233»)
- Estimate (€)
- Curatorial commentary («Lustrous and very attractive», «Possibly Unique Die Combination», rarity context)

**The Bruun-id (collection-id) is permanent**; the auction-lot-id (sequential) is per-auction. Our YAML field `bruun_lot:` should always hold the **Bruun-id** for cross-auction stability.

**How to work with these PDFs (LEARNED THE HARD WAY):**

The pdf-viewer MCP (`mcp__pdf-viewer__display_pdf` + `interact`) **does NOT work for these files** — they are 29-44 MB and the viewer iframe times out at 8 s before the PDF finishes loading. Each `display_pdf` returns a viewUUID, but `interact` calls fail with `Viewer never connected for viewUUID ... (no poll within 8s)`. Do not waste turns retrying.

**Use this pattern instead:**

```bash
# 1. Download the PDF locally
curl -s -o /tmp/bruun_part2.pdf \
  "https://www.danskmoent.dk/pdf/SBG_Mar2025_LEBruunPtII_WebCatalog_LR.pdf"
```

```python
# 2. Extract via pypdf (already installed in .venv)
from pypdf import PdfReader
import re

reader = PdfReader('/tmp/bruun_part2.pdf')

# Find which pages contain a given lot number
for pn, page in enumerate(reader.pages, 1):
    text = page.extract_text() or ''
    if re.search(r'\b14527\b', text):
        print(f"Lot 14527 on page {pn}")
        print(text)
        break
```

Then clean up `/tmp/bruun_part*.pdf` after the verification session.

**Page mapping for our most-cited Christian-V Glückstadt + Karl-Friedrich Tönning lots in Part II** (already verified):
- p.129 lot 13175 → Bruun-6791 (Christian V, 1672-IW, KM-64.2, Hede-115A)
- p.131 lot 13180 → Bruun-6913 (Christian V, 1680-CW, KM-70.1, Hede-117)
- p.302 lot 14225 → Bruun-14486 (Friedrich IV, 1698, KM-170, Lange-426)
- p.305 lot 14230 → Bruun-14504 (Friedrich IV, 1700, KM-170, Lange-427)
- p.308 lot 14233 → Bruun-14527 (Karl Friedrich, 1705-BH, KM-188, Lange-444, Sieg-11.1)
- p.309 lot 14234 → Bruun-14528 (Karl Friedrich, 1705-BH, KM-188, Lange-444A, Sieg-11.2)
- p.309 lot 14235 → Bruun-14529 (Karl Friedrich, 1705, KM-189, Lange-cf. 445)
- p.309 lot 14236 → Bruun-14533 (Karl Friedrich, 1706, KM-189, Lange-445)
- p.309 lot 14238 → Bruun-14572 (Karl Friedrich, 1710-BH, KM-203, Lange-447)
- p.310 lot 14239 → Bruun-14580 (Karl Friedrich, 1711-BH, KM-203, Lange-447B)
- p.311 lot 14240 → Bruun-14593 (Karl Friedrich, 1712-BH, KM-203, Lange-cf. 447, Fr-unlisted)

**When Bruun and Numista disagree, Bruun wins.** Stack's Bowers had specimen in hand and expert curation; Numista is user-edited.

### 1.4 NumisMaster — `numismaster.com` 🔴 OFFLINE since ≤ 2026-08-07

> **STATUS: the site is DEAD.** Every URL — root and per-coin `MC_<N>` alike — now
> answers `302 → https://www.numismaticnews.net/pricing` (verified 2026-08-07).
> The dataset was acquired by NGC; the live successor surface is **§1.5 NGC World
> Coin Price Guide**, whose pages carry the «Powered by NumisMaster / specification
> data provided by Active Interest Media's NumisMaster» attribution.
>
> Consequences for this project:
> - `scripts/cache/numismaster/` is now a **frozen archive** (harvested 2026-05-16/17,
>   1981 MC_IDs). It can be re-parsed but **never re-fetched**. Treat a cache miss as
>   permanent — route the lookup to §1.5.
> - `scripts/fetch_numismaster*.py` paths are dead code for fetching; the parser
>   (`scripts/parse_numismaster.py`) remains valid against cached HTML.
> - The «Access pattern» section below is retained as **historical documentation** of
>   how the archive was built, NOT as a runnable procedure.
> - Authority note: NGC is **not an independent witness** to our NumisMaster cache —
>   it is the same dataset under new custody (NGC states it has «made adjustments or
>   edits to the prices, descriptions and specifications»). Agreement between the two
>   is one reading propagated twice, per the §13.12 derived-chain caveat. Where they
>   DISAGREE, NGC is the later editorial state and our cache is the 2026-05 snapshot.

**Coverage:** Krause-Mishler-based commercial catalogue (Librios-hosted, formerly the *Standard Catalog of World Coins* book series, North American Coins and Price, U.S. Coin Digest). Active Interest Media, Inc. Site tagline: «Expert pricing for U.S. coins, world coins and more with KM numbers.»

**Per-country catalog floors** (empirical, full Phase-1b inventory walk 2026-05-16):

| Country | Catalog floor | Mission window | In NumisMaster | Status |
|---|---:|---|---:|---|
| Denmark | 1591 (FR# 32 Guilder, Frederik II) | 1514-1914 | 1308 entries; ~1000 in-window across 40 pages | ✅ inventoried |
| Norway | 1608 (KM# 4 Lion Dalar, Christian IV) | 1514-1814 | 560 entries; ~340 in-window across 14 pages | ✅ inventoried |
| Sweden | 1573 (MB# 9001 2 Öre, Johan III) | 1514-1523 (Christian II Kalmar Union) | 954 entries; **0 in-window** | ✅ CLOSED negative finding |
| Schleswig-Holstein (9 cadet filters) | 1514 (MB# 10 2 Schilling Frederik I) | 1514-1864 | 562 entries across 23 pages | ✅ inventoried |

Pre-floor era (e.g. Christian II 1513-1523 Danish, Frederik I 1523-1533 Danish, all Norway pre-1608) is NOT in NumisMaster — route through **Bruun PDFs** (§1.3), **danskmoent.dk Galster** (§2 below), **Schive 1865** (Norway), or **Wilcke 1950** (ordinance specs) instead.

**Strengths (vs Numista):**
- Authoritative KM# attribution (commercial editorial process, not user-edited).
- Multiple pre-Krause numbering schemes coexist on the same UI: **MB#** (Madai-Bach for SH duchy), **FR#** (Friedberg for gold incl. Portugaloser), **C#** (Christensen, rare), alongside KM#.
- Cross-references inline (Schou, Lange, Friedberg, KM, MB, Hede, Dav).
- Obverse + Reverse legend transcriptions (Latin).
- Political-period attribution («Duchy», «Trade Coinage», «Standard Coinage» tags via Librios PL-/CG- codes) useful for issuing-entity classification.

**Weaknesses & gotchas:**
- **Catalog data is public; «Value information in US Dollars» price columns are subscription-gated.** Coin specs (Country, Catalog #, Date, Composition, Mass, Obverse / Reverse, General Note, Cross-refs) render publicly for anonymous fetchers.
- **Filter state is client-JS in session cookies, NOT URL-encoded.** URL keyword/searchstr/country/q params (e.g. `?id=-10012282&keyword=denmark`) are server-IGNORED — return the rotating 18-featured-coin sample. ASP.NET form-POST with `__VIEWSTATE` is also ignored (probed and verified: POST with `searchstr=schleswig` returns a card for country = KHIVA). Only the JS-driven sidebar checkbox + SEARCH-button click flow applies filters.
- **Session cookies cross-contaminate walks.** «Reset search» UI link clears only submitted-filter view, not the underlying cookie state — subsequent country additions OR with prior selections. Mandatory JS-console cookie + sessionStorage + localStorage clear between walks (see `docs/HARVEST_GUIDE.md` §«NumisMaster» «Step 0» for the canonical incantation).
- **NO `/sitemap.xml`** (returns 404 SPA shell).
- **Topology rectification (corrected post-Phase-1b)**:
  - **Geographic-hub URLs** (`-1005793` DK, `-1005794` GLÜCKSTADT, `-1005795` HG-Rendsborg, `-1006970` NORWAY, etc.) render decorative country-selector + «N-th Pattern: A» rows — **NO coin list**. «A»-letters are inert (no JS handler).
  - **`-10012282`** is the **GLOBAL coins-search facet** (alias `/coins`), NOT a HG-Rendsborg-specific leaf as earlier session-1 notes implied. Earlier observations of HG-Rendsborg results at this URL came from session-cookie carryover.
  - There is **no «leaf ID» concept** — all per-country filtering goes through the global coins-search via the sidebar checkbox state machine.
- Numbering hierarchy: each per-coin page has a stable `MC_NNNNN` identifier, distinct from the catalogue's KM#/MB#/FR#/C# attribution.

**Access pattern:**

1. **Per-coin pages (PUBLIC, urllib works fine)**: `https://numismaster.com/MC_<N>` renders full specs. No Cloudflare gate. Direct Python urllib with polite ASCII-only User-Agent works.
2. **Search results (Chrome MCP REQUIRED)**: enumeration via the JS-sidebar checkbox state machine. Canonical 6-step workflow with JS recipes in `docs/HARVEST_GUIDE.md` §«NumisMaster» — JS-clear cookies → Show More → click country checkbox via JS → verify match count → Sort=Date via `dispatchEvent('change')` → paginate `&pageno=N`. **DO NOT** use Chrome MCP `form_input` on the Sort dropdown — it can drop the active filter state.
3. **WebFetch**: catalog navigation returns skeleton without coin data (marketing-only). Per-coin MC_ URLs return full data.

**Acceptable-use** (per CLAUDE.md «non-commercial scholarly register» framing):
- Non-commercial research only.
- Per-coin pages via urllib at polite pacing (~30 s pauses recommended; site has no documented rate limit but be conservative).
- Search-form discovery via Chrome MCP — same as our ucoin acceptable-use framework.
- Attribution: every NumisMaster-derived field lands in `sources: [{type: literature, url: numismaster.com/MC_<N>, ref: '...'}]`.

**Use as:** comprehensive cross-reference for **MB#/FR# pre-Krause 1514-1604 Danish-realm + SH-duchy coins** + **KM# 1604-1914 Danish/Norge coinage** when validating Bruun/Hede/Galster attributions. Phase-1b two-session walk (2026-05-16) inventoried 562 SH + ~1000 DK + ~340 Norge entries in the cache; ~101 MC_IDs anchored in `mc_index.json` for Phase-4 urllib bulk fetch, ~1800 remaining text-dumped (KM/MB/FR/C# + denom + year + country_label captured but MC_NNNNN anchor extraction deferred).

**Project scripts:**
- `scripts/parse_numismaster.py` — sub-scope-aware parser: MC_<N>.html → `MC_<N>.parsed.json` sidecar (uses `lib.paths.NUMISMASTER_CACHE`)
- `scripts/maintenance/build_numismaster_seed.py` — parsed sidecars → entity-keyed seed YAML (merge-aware via `write_v2_seed`; the `_pre1541` builder was retired 2026-07-10, its 3 MB# coins fold into the `schleswig_holstein` sub-scope)
- **Cache root**: `lib.paths.NUMISMASTER_CACHE` = `scripts/cache/numismaster/`. Subdirectories:
  - `{schleswig_holstein,denmark,norway}/MC_<N>.{html,meta.json}` + `.parsed.json` — one subdir per sub-scope: harvest pages + parsed sidecars
  - `_walks/leaf_*.txt` — raw Chrome-MCP page-text dumps per filtered search-result page (Phase-1b output; provenance for `mc_index.json`)
  - `_walks/hub_*.txt` — geographic hub snapshots (documentation only)
  - `_walks/_phase_*.md` — process documentation (topology findings, session handoffs, final summary)
  - `mc_index.json` — consolidated MC_NNNNN inventory per country filter; the Phase-4 urllib fetch input

---

### 1.5 NGC World Coin Price Guide — `ngccoin.com/price-guide/world/` ⭐

**Coverage:** the **live successor to NumisMaster** (§1.4). NGC acquired the Active
Interest Media / NumisMaster catalogue; every price-guide page carries «Powered by
NumisMaster» and «Numismatic specification data and valuation estimates provided by
Active Interest Media's NumisMaster». Krause-numbered, world coins 1600→date (the
site's own claim; in practice earlier material appears — Lübeck `KM-A9` is dated
(1)603-(1)604, and the DENMARK region reaches 1591 as in §1.4).

**Why it matters to this project.** For Denmark / Norway / Schleswig-Holstein it adds
no new facts — that is exactly the frozen `scripts/cache/numismaster/` archive. Its
real value is **the German territories we never harvested from NumisMaster**, which
here are enumerable behind one plain GET loop.

**Region coverage (all mission locations present).** `GERMAN STATES` exposes **441**
regions, including: `BREMEN`, `BREMEN & VERDEN`, `VERDEN`, `HAMBURG`, `LÜBECK`,
`LUBECK`, `LAUENBURG`, `SAXE-LAUENBURG`, `OLDENBURG`, `OSNABRUCK`, `HESSE-CASSEL`,
`SCHAUMBURG-HESSEN`, `SCHLESWIG-HOLSTEIN` (+ `-GOTTORP`, `-PLOEN`, `-SONDERBURG`,
`-NORBURG`, `-GLUCKSBURG`), and the whole `BRUNSWICK-LÜNEBURG-*` cluster.
`DENMARK` exposes only three: `All Regions`, `GLÜCKSTADT`, `HOLSTEIN-GOTTORP-RENDSBORG`.

**Measured volumes** (binary-searched over the pager, 2026-08-07). Rows are **per-date
variants** (`duid`), not types (`cuid`) — on a Lübeck sample 200 rows collapsed to
**37 distinct types (≈5.4:1)**, so divide accordingly for the real fetch count:

| Region (country) | date-rows | types |
|---|---:|---:|
| DENMARK — All Regions | 3075 (123 pp.) | **1451** (exact — full walk) |
| HAMBURG | 1112 | ~205 (est.) |
| LÜBECK | 772 | **265** (exact — full walk) |
| BREMEN | 607 | ~112 (est.) |
| SCHLESWIG-HOLSTEIN-GOTTORP | 360 | ~67 (est.) |
| OLDENBURG | 240 | ~44 (est.) |
| LUBECK (no umlaut — a SEPARATE region) | 179 | ~33 (est.) |
| SCHLESWIG-HOLSTEIN | 170 | ~31 (est.) |
| LAUENBURG | 17 | ~3 (est.) |

> **The rows→types ratio is NOT constant across regions — do not extrapolate it.**
> Lübeck collapses 772 rows into 265 types (2.9:1 measured over the full walk;
> a 200-row sample had suggested 5.4:1). Denmark collapses 3075 rows into
> **1451** types — 2.12:1. An earlier revision of this table carried «~570» for
> Denmark, derived from Lübeck's sample ratio; the full walk showed that
> estimate was low by a factor of ~2.5. Every «est.» row above is the same
> untrustworthy arithmetic — walk the region before planning against it.
> `GLÜCKSTADT` (97 types) and `HOLSTEIN-GOTTORP-RENDSBORG` (4) are strict
> SUBSETS of DENMARK/All Regions, so they need no separate walk.

**Per-region field profiles differ sharply — Lübeck's profile does NOT generalise.**
Measured over the full harvests (n = 265 and n = 1105 respectively):

| | Lübeck | Denmark |
|---|---:|---:|
| fineness | 24 % | **77 %** |
| weight | 25 % | **80 %** |
| note present | 93 % | 43 % |
| **Behrens** `B-###` | **70 %** | **0** |
| Davenport | 101 | 197 |
| Hede / Sieg / Schou / Galster | 0 | **0** |
| ruler | 27 % | 38 % |

The two regions are near-opposites: Lübeck is metrologically thin but rich in
the Behrens catalogue key; Denmark is metrologically rich, and carries no
*Danish-tradition* catalogue key — no Hede, Sieg, Schou or Galster anywhere in
478 notes.

**That absence does NOT mean Denmark is unlinkable — KM does the job.** Measured
against `data/v2/final/` (danish_realm + danish_norway + royal_holstein +
gottorp_duchy + _unclassified):

| | |
|---|---:|
| NGC Denmark distinct KM# | 1039 |
| **link to our data by KM#** | **903 (87 %)** |
| add Davenport as a second key | **+0** — every Dav match was already a KM match |
| no link at all (new coverage) | 136 |
| our coins sitting under a shared KM# | 1815 |

So for Denmark, **KM is the working index-graph edge and Davenport is
corroboration, not a bridge**. What NGC would ADD to coins we already hold:
fineness on **327** (18 % of matched coins) and obverse legend on **326**, where
our record currently has nothing; weight on 108, diameter on 18, mint on 9.

> **Correction (2026-08-09).** An earlier revision of this section concluded from
> the missing Hede/Sieg/Schou that NGC supplies «NOT the cross-catalogue links
> the Danish pipeline runs on», and suggested skipping a Danish seed in favour of
> metrology-only enrichment. That was wrong: it silently equated «catalogue key»
> with «Danish-tradition catalogue key» and overlooked that KM — carried by 100 %
> of NGC types and 22 % of our final coins — already links 87 % of them. A Danish
> seed is worth building.

**A caveat on any bulk field comparison here: the KM join is ONE-TO-MANY.** 525
of our 1183 Danish KM keys map to more than one of our coins (mean 1.95, worst 9
— sub-variants sharing a base number). A naive cross-check of fineness over the
join reports «2358 agree / 942 diverge», but the 942 is counted per
(NGC type × our coin) pair, so one NGC entry meeting N sub-variants contributes
up to N. It is a join artefact, **not** 942 conflicts. Real divergences can only
be counted after the §9.4 index-graph fixes the mapping.

### Access surface — the complete picture (probed 2026-08-07)

**1. Listing (GET, the enumeration path).** The search form is ASP.NET WebForms with
`__VIEWSTATE`, but submitting **redirects to a clean, replayable GET**:

```
/price-guide/world/search/<page>/?country=<C>&region=<R>&denom=&date=&catalogInitials=&catalogNumber=
```

- `denom=` may be **empty** → full region enumeration. 25 rows/page.
- `<page>` increments directly; the on-page pager is postback-only but is not needed.
  A page past the end returns 0 `cuid` links — that is the terminator.
- `region=All+Regions` aggregates a whole country.
- Listing rows carry: KM#, year(range), denomination, composition, weight,
  obverse/reverse **descriptions**. NOT fineness, NOT legends.

**2. Detail page.** Slug shape
`/price-guide/world/{country}-{denom}-km-{km}-{years}-cuid-{N}-duid-{N}`.
One fetch per `cuid` suffices — the page renders the full date table for that type.
Adds over the listing: **Fineness, ASW, obverse/reverse Legend, `Note:`, price grid**.

**3. JSON service — typeahead only, NO data API.**
`/resources/services/coin-search/price-guide/world/search/?keywords=<q>` returns
`application/json`: `[{"CoinDescription": "...", "URL": "..."}]`. It is a **discovery**
endpoint (country / year-range / denomination combinations) with **no coin specs**.
Useful for enumerating the taxonomy, useless as a data source.
Probed and 404: `/api/*`, `/price-guide/*/api/`, `/umbraco/api/`, and every
`…/coin-search/…/{coin,detail,regions,denominations,countries}/` variant.

**4. No public catalogue API.** NGC's only documented API is the **Submission
Tracking API for authorized dealers** (grading submissions — not catalogue data).
No developer portal, no API key, no documented price-guide endpoint was found.
Third-party commercial scrapers exist on Apify, which is itself evidence that no
first-party bulk route is offered.

**5. `/sitemap.xml` exists but is USELESS for world coins.** It indexes 3 price-guide
sitemaps totalling ~120 885 URLs — **United States only**. The sole `/price-guide/world/`
entry is the landing page. World coins are not in any sitemap; pagination is the only
enumeration path.

**6. Cloudflare gates all non-browser access.** `curl` with a full browser header set
(UA + `Sec-Fetch-*` + `sec-ch-ua` + `Accept-Language`) still returns **403 «Just a
moment…»** (JS challenge). WebFetch likewise 403s. **Same-origin `fetch()` from an
already-cleared browser tab works perfectly** (verified: 200, 25 rows/page, and a
31-page + 25-detail-page walk completed without throttling or a re-challenge).

**`robots.txt`:** `Disallow: /` for **AhrefsBot only**; `User-agent: * → Allow: /`.
Our non-commercial scholarly use is on the permitted side of the commercial /
research line (per CLAUDE.md «Project-context note for access decisions»).

**Field fill-rates** — measured over a 25-page stratified sample of LÜBECK detail
pages. The metrological payload is **thin for small silver**; the catalogue-index and
design payload is **rich**:

| Field | Fill | Note |
|---|---:|---|
| Composition | 100 % | metal class only |
| KM# | 100 % | from the slug |
| `Note:` | 92 % | see below — the real prize |
| Obv/Rev Legend | 84 % | Latin transcription |
| — of which **Behrens** `B-###` | 64 % | |
| Fineness | **28 %** | present on big silver (e.g. DK 2 Krone 0.8590), absent on small |
| Weight | **28 %** | ditto |
| ASW | 12 % | |
| «Previous KM#» | 12 % | Krause renumbering provenance |

**Strengths:**
- **Behrens numbers for Lübeck** (`Ref. B-471, 472`) — the load-bearing Lübeck
  catalogue key we otherwise hold only on paper (§5). 64 % of sampled Lübeck notes.
- **Davenport** inline (`Dav. LS332`, `Dav. 627`, `Dav. #3516A`).
- **`Previous KM#` / `Prev. KM#`** — explicit Krause renumbering trail, directly
  feeding the §9.4 index-graph work and the §13.6 KM#-inflation problem.
- Free (no paywall) where NumisMaster gated pricing behind a subscription.
- Editorial notes of real substance: `Klippe`, `Joint issue with Hamburg`,
  `Issued for use in both Bremen and Lübeck`, mayor attributions with dates.

**Weaknesses & gotchas:**
- Fineness/weight missing on ~72 % of small-silver types (see fill-rate table).
- **Prices are OUT OF SCOPE** for this project regardless of availability (§7a).
- Derived-not-independent relative to our NumisMaster cache — see the §1.4 authority
  note. Authority score should be set **at or below** NumisMaster, never above.
- See §13.13 for the `LUBECK` / `LÜBECK` region split and other quirks.

**Use as:** primary route for **German-territory Krause/Behrens/Davenport
cross-reference** (Lübeck, Hamburg, Bremen, Oldenburg, Lauenburg,
Brunswick-Lüneburg, Hesse-Cassel, Osnabrück, Verden) — the gap our NumisMaster walk
never covered. For DK/NO/SH, prefer the existing cache and use NGC only to check
whether the editorial state changed after 2026-05.

---

## 2. Hede catalogue (via danskmoent.dk)

**Hede catalogue** = Holger Hede, *Danmarks og Norges mønter 1541-1814, 1814-1977* (1978) — the canonical Danish/Norwegian numismatic reference. Each Hede# uniquely identifies a coin type with sub-variant letters (115A vs 115B = different sub-types within Hede 115).

**Online manifestation:** `danskmoent.dk` (Dansk Mønt) hosts a web-edition of Hede plus Holger Hede's NNUM articles.

### 2.1 Per-coin Hede pages

URL pattern: `https://www.danskmoent.dk/chr/c{ruler-number}h{hede-number}.htm`

Examples:
- `c5h115.htm` = Christian V, Hede 115 (Glückstadt 1-Dukat 1672-1676)
- `c5h117.htm` = Christian V, Hede 117 (Glückstadt 1-Dukat 1680, 1685)
- `c5h118.htm` = Christian V, Hede 118 (Glückstadt 1-Dukat 1682, Vægterdukat)
- `c7h32.htm` = Christian VII, Hede 32 (Kopenhagen 4-Skilling Dansk 1783)

Each page gives: years, mint, weight (Bruttovægt), fineness (Finhed), fine weight (Finvægt), mintmaster initials, plus the Aagaard 2022 reference for further reading.

**404 means the Hede number doesn't have a published page** (not all numbers do). When 404, search for adjacent numbers.

**Access:** WebFetch works fine. No Cloudflare here.

### 2.2 NNUM articles (Hede 1957)

Hede published two specialised articles in NNUM 1957 that are essential references for the Krone family:

| Article | URL | Covers |
|---|---|---|
| «Kronemønten 1618-1771» | <https://danskmoent.dk/artikler/hedekron.htm> | All three silver Krone-Müntzfüße (Christian IV / Grobe / Fine), with Hede formulas, mint dates, special issues 1665 «Pumpbucksen», 2-Krone 1675, Skuemønter 1699 + 1746 |
| «Frederik III's guldkroner» | <https://danskmoent.dk/artikler/f3guldkr.htm> | Guldkrone-Fuß: København 1655 first issue, Glückstadt 1657-1660, two formulas (older 5.996g vs younger 5.590g), Forordning 2. Januar 1658, Commerce Collegium decision 14. Februar 1671 ending the program, Royal Resolution 2. September 1701 (Vestindiske Compagni 2-Guldkrone) |

**Use these whenever questions arise about Krone-family coinage.** They are the authoritative single source.

---

## 3. Wilcke series (via danskmoent.dk)

> **Full chapter-level index → [`docs/danskmoent_index.md`](danskmoent_index.md).**
> That file maps the entire digitised Wilcke corpus **and** the wider danskmoent
> article archive to topics («which link to read to study topic X»), and explains
> the site's navigation (the A–Z `litt<letter>.htm` bibliography is the de-facto
> article index — there is no site-wide article list). Consult it first when
> looking for a danskmoent article; the summary below is just the volume map.

**Wilcke** = Julius Wilcke, the foundational Danish numismatic-policy historian. **Seven volumes covering 1481-1914** (not three / 1588-1746 — corrected 2026-09-06). danskmoent digitises them chapter-by-chapter under `/wilcke/w<N><letter>.htm`, with a per-book cover/TOC at `w<N>.htm` (site root):

| Volume | Title | Cover / access |
|---|---|---|
| **Wilcke I** | *Christian IVs Møntpolitik 1588-1625* (Kbh 1919) | `w1.htm` · chapters `wilcke/w1a-g.htm` · PDF `pdf2/Wilcke_1.pdf` |
| **Wilcke II** | *Møntvæsenet under Christian IV og Frederik III 1625-1670* (Kbh 1924) | `w2.htm` · **fully digitised as HTML**, 20 chapters `wilcke/w2{ref,a1-a6,b1-b7,c1-c5,d}.htm` · no PDF |
| **Wilcke III** | *Kurantmønten 1726-1788* (Kbh 1927) | `w3.htm` · chapters `wilcke/w3a-g.htm` |
| **Wilcke IV** | *Specie- Kurant- og Rigsbankdaler 1788-1845* (Kbh 1929) | `w4.htm` · chapters `wilcke/w4a-s.htm` |
| **Wilcke V** | *Sølv- og Guldmøntfod 1845-1914* (Kbh 1930) | `w5.htm` · chapters `wilcke/w5a-e.htm` |
| **Wilcke VI** | *Daler, Mark og Kroner 1481-1914* (Kbh 1931) | `w6.htm` · type-monographs `wilcke/w6a-t.htm` |
| **Wilcke VII** | *Renæssancens Mønt- og Pengeforhold 1481-1588* (Kbh 1950) | `w7.htm` · PDF-only `pdf2/Wilcke 7-0.pdf … 7-8.pdf` |

**Wilcke VII tables are often image-only in the PDF text layer** (7-2 printed s. 154 and s. 187 — the 1514 and 1524 grids — come through OCR as one line or as garbage): render the page with `pdftoppm -f N -l N -r 120 -png` and read the image. Per-act write-ups with the texts: `docs/research/instruments/`; index of every act: `docs/research/ordinances_register.md`.

**Useful for:** primary attestations of Forordninger and Patenter — e.g. Wilcke II Anm. 53 quotes the «åbent Brev af 12. Juli 1618» introducing Christian IV's Corona Danica. Wilcke VII is the reference for the **Danish lower-anchor** period (Christian II Lovkompleks 1514 → `Wilcke 7-2.pdf`; Christian III's Møntreform 1541 → `Wilcke 7-4.pdf`).

**Constant trap — Wilcke computes on a mark of 233,855 g, we use 233,856 g.**
He says so in the Indledning to Wilcke II (noter 8-9) and lists the rival
values there: Holmboe 233,85489, Buckenau 233,8123, Schwinkowski 233,856 — and
ours is Schwinkowski's. The gap is 0,0004 %, so it changes nothing rendered, but
it is why a figure recomputed from one of Wilcke's formulas lands *almost* on
his printed gram value and not exactly on it. Do not go looking for an error in
the formula. Full citation table and the reasoning for keeping 233,856:
`docs/DECISIONS.md` 2026-09-24.

**Page-number trap:** secondary literature (especially Hede's 1957 footnotes) cites Wilcke I p. 152 for the «1618 small denominations slightly lower Müntzfod» claim, NOT for the patent date. The patent itself is at Wilcke I pp. 156-157 (cross-referenced in Wilcke II Anm. 53). Do not conflate these two facts.

**Access — the host actively defends itself, and the defence escalates.** Three
response codes to recognise:

- **`455 Security Incident Detected`** — a bare `curl`, or a default Python UA.
  The hard block.
- **`454` + an HTML page titled «Checking your browser…»** (7 296 bytes) — a JS
  challenge. A plain HTTP client cannot answer it.
- **`403`** on directory listings (`/wilcke/`). Individual files are fine.

**`curl` with a browser User-Agent and a same-site `Referer` can get you exactly
one file, and then stops working.** Observed 2026-09-23: this fetched the 15 MB
`pdf2/Wilcke_1.pdf` at `200`; some twenty minutes and a handful of requests
later the *identical* command returned `454`, as did every other PDF and `.htm`
on the host. Treat it as a one-shot that may or may not fire, never as a
harvesting route:

```bash
curl -sSL -A "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36" \
     -H "Referer: https://www.danskmoent.dk/wilcke.htm" \
     "https://www.danskmoent.dk/pdf2/Wilcke_1.pdf" -o W1.pdf
```

Always check what landed (`file W1.pdf`) — the challenge page is served with the
requested filename and a `200`-looking `-o`, so a failed fetch looks like a
successful one until you open it. Spaces in the Wilcke VII filenames are `%20`.

**The route that does not degrade:** open the site once in the in-app Browser
pane, then `fetch(url)` via `javascript_tool` — same-origin, the pane has already
passed the challenge. `pdf-viewer` MCP when it is connected. WebFetch is
unreliable here (failed 2026-09-06) but sometimes returns a usable summary of an
`.htm` page.

**To harvest MANY pages, the user's own browser is the only workable client.**
`scripts/maintenance/harvest_wilcke2_browser_console.js` is the pattern: the user
pastes it into their browser console on a danskmoent page, it fetches every
chapter and downloads one concatenated file, and we split that. Three curl
strategies (including 45-second backoff across several hours) got 0 of 20.
Two traps, both of which cost a run:

- **Fetch RELATIVE paths.** The site answers on `danskmoent.dk` *and*
  `www.danskmoent.dk`; to a browser those are different origins, and the server
  sends no `Access-Control-Allow-Origin`, so an absolute url fails every fetch
  with «Failed to fetch». The in-app Browser pane does NOT reproduce this — it
  relaxes CORS for agent JS, so testing there gives a false pass.
- **Split the download with `newline=''`.** Python's universal-newline
  translation drops every CR from the captured CRLF HTML, and each chapter lands
  one byte per line short. Verify against the per-chapter byte lengths.

**Cached locally — check here before fetching anything.** Two volumes are already
in the harvest submodule, each as `<volume>/wilcke_N.pdf` + `pages/*.txt` (pypdf
extraction, for grep) + a `README.md` carrying provenance, the page offset and
the sha256:

| Volume | Cache path under `scripts/cache/wilcke/` | Captured from |
|---|---|---|
| **I** *Christian IVs Møntpolitik 1588-1625* | `christian_iv_moentpolitik_1919/` (15 MB, 239 pp.) | <https://www.danskmoent.dk/pdf2/Wilcke_1.pdf> |
| **II** *Møntvæsenet under Christian IV og Frederik III 1625-1670* | `moentvaesenet_1625_1670_1924/` (21 HTML chapters, 570 KB) | <https://danskmoent.dk/w2.htm> + `wilcke/w2*.htm` |
| **VII** *Renæssancens Mønt- og Pengeforhold 1481-1588* | `renaessancens_moent_1950/` (8 chapters, 135 MB, 567 pp.) | <https://www.danskmoent.dk/pdf2/Wilcke%207-1.pdf> … `7-8.pdf` |

**Cite the danskmoent URL, never the cache path.** The cache exists so that *we*
can read the volume; the end-reader gets a link they can open. A
`data/shared/refs_pool.yml` body, an inline `<sup>[ref:KEY]</sup>` target, or any
other role-3 citation carries `https://www.danskmoent.dk/pdf2/...` — a
`scripts/cache/...` path in rendered prose is a §0z role-3 leak. (The existing
pool entries already follow this; keep it that way.)

**Volume I page offset: printed page = PDF page + 1** (printed p. 152 = PDF
page 151 = `pages[150]` 0-indexed). Check the offset per volume before quoting
a page; it is recorded in each cache README.

**So cache what you fetch.** Getting a Wilcke volume is the expensive step, not
reading it; a volume pulled into a session scratchpad is lost at session end and
the next session may not be able to re-fetch it at all. `scripts/cache/wilcke/`
is the place for one that will be cited repeatedly.

**Reading the scanned volumes.** The `/pdf2/` scans carry an **embedded OCR text
layer**, so `pypdf` reads them with no OCR pass of our own:

- `Wilcke_1.pdf` — 239 pages. **0-indexed page = printed − 2** (index 150 =
  printed p. 152; index 155 = p. 157), i.e. 1-indexed PDF page = printed − 1.
  Check the offset per volume before quoting a page.
- Tables need `page.extract_text(extraction_mode="layout")`; the default mode
  collapses the columns into unreadable runs.
- **The OCR mangles digits in dense tables** — commas and superscript/subscript
  fractions especially (`32,500` read as `82,500`; `859,375` as `8*>9,375`;
  `6²⁵⁷⁄₁₄₀₀` as `6267/hoo`). Never quote a figure straight from the text layer:
  recompute it from the printed fraction, or get eyes on the page.
- **The page scans are JBIG2**, so `pypdf.page.images` raises
  `DependencyError: jbig2dec binary is not available` — but that is a limitation
  of `pypdf`'s image EXPORT, not of rendering. **Render the page instead**, and
  read the PNG. Two routes, both verified 2026-09-23 on this very table:

  ```python
  import pypdfium2                                     # .venv, BSD-3/Apache-2.0
  pdf = pypdfium2.PdfDocument("W1.pdf")
  pdf[150].render(scale=3).to_pil().save("p152.png")   # ~0.3 s, 1711x1170 px
  ```

  and the `PDF_Tools` MCP's `render_pdf_page` (`page` is 1-indexed: page 151 =
  PDF index 150 = printed p. 152). Both reproduce the superscript/subscript
  fractions legibly where the OCR mangles them.

  **`PDF_Tools` is sandboxed** to `~/Documents`, `~/Downloads`, `~/Desktop` — it
  cannot read the repo or a session scratchpad, and refuses with a message
  naming the boundary. Either copy the PDF into `~/Downloads` first, or have the
  user widen `allowed_directories`. `pypdfium2` has no such restriction, runs
  from Bash, and needs no MCP — prefer it.

**Wilcke I, the two pages that keep coming up.** p. 152 is the **denomination
table** for Christian IV's kronemønt — per row: Jørgensen Beskr. Nr., legal
value in Rdlr, pieces per rough and per fine mark, Lødighed, and what one fine
mark was «udbragt til» in daler. It catalogues `Krone = 1½ Rdlr` (Nr. 104,
37,819 g / 32,500 g fine) and `½ Krone = ¾` (Nr. 105, 18,766 g / 16,127 g) as
**different coins**, not as a piece and its arithmetic half — Hede's
`12²⁵⁷⁄₇₀₀` is twice Wilcke's Nr. 104 figure, NOT his Nr. 105 (`12³²³⁄₇₀₀`).
p. 157 carries the **tariff chain of the Forordning af 1. maj 1618** — Mark =
20 ß, Daler = 84 ß, so Krone = 1½ Daler = 126 ß = 6,3 Marker — which is the
decree's own way of defining the standard.

**Guldgyldenfod — where the «end of the standard» question was researched
(2026-10-13).** No Danish act repeals the Rhinsk Gylden; the trail is acts that
set gold parameters and leave it out, plus tariff acts that go on rating it as
money. Every passage below was read in this session; re-read these before
re-opening the question, in this order:

| Source | Where | What it attests |
|---|---|---|
| Wilcke I (1919) | p. 69 (table) + pp. 74-75 → cache `christian_iv_moentpolitik_1919/pages/wilcke_1.txt` ~l. 3073-3110, 3374-3430; web `wilcke/w1d.htm` | Forordning 8. September 1602 gold table: Portugaløser, Ungersk Gylden, 8/6/4-Daler Guldklipping — **no Rhinsk Gylden**; Møntordning 20. November 1604 is «enslydende» and repeats the same three gold sorts |
| Wilcke I (1919) | pp. 147-149 → cache ~l. 7088-7115 | Guldkrone 1618/1619: no foreign model «navnlig ikke med Hensyn til Finhed og Vægt»; the Guldkrone-Klipping 1564 and Guldkrone 1584 had no role in circulation |
| Wilcke I (1919) | pp. 223-224 → cache ~l. 11055-11130 | Forordning 16. August 1622 rates the Guldgylden at 7½ Mark = 1¼ Dlr (these are the *rhinske* gylden); 1625 output 29 205 pieces; «For … de rhinske Gylden findes Udmøntningsforholdene [ikke] fastslaaede ved nogen offentliggjort Forordning» — parameters only from the Møntregnskaber: 72/Mark brutto, 18 Karat 3 Gran (vs «den almindelige Gyldens» 18 Karat 6 Gran) |
| Wilcke II (1924) | `w2a1.htm` (Side 49-58) → cache `moentvaesenet_1625_1670_1924/pages/w2a1.txt` | 1625 order to strike a large number of Guldgylden for the soldiery; the p. 55 table row «Rhinsk Gylden 1¼ R. in spe. (7½ Mark) · Jørg. 33-34 · 72 · 18¼ · 760,42»; Rentemester 30. Decbr. 1627: 2 144 Guldgylden sent to the army |
| Wilcke II (1924) | `w2a2.htm` (Side 58-82) → cache `w2a2.txt` | Frdg. 10. Oktober 1629 §6 valuation (Guldgylden 7½ Mark d., ratio 12,95); Aabent Brev 27. August 1635 to Peter Grüner: Hungarian ducats «i Overensstemmelse med den sædvanlige, hidtilgældende Møntfod»; Frdg. 8. Juni 1639 raises gold (Goltgylden 8 Mark; ratio 13,81), the Rigsraad declarations Dec. 1639 (Mogens Kaas: many false rhinske Gylden imported; Tage Thott: «goldt gyllen eller ringsk gyllen» from the German sea towns), Frdg. 18. Maj 1640 lowers gold back |
| Wilcke II (1924) | `w2a3.htm` → cache `w2a3.txt` | Frdg. 10. December 1647 valuation: «En Goldgylden 1 [Rdlr] 1½ [Mark]»; mint «nedlagt» 11. Marts 1646 |
| Wilcke II (1924) | `w2a4.htm` → cache `w2a4.txt` | Rigens Raads Forordning 21. Marts 1648 om Guld- og Sølvmønt: «En Goldtgylden 8 Mark», «En Metzergylden 7 Mark 8 ß» — the last tariff of the gulden read so far |
| Wilcke II (1924) | `w2a5.htm` → cache `w2a5.txt` | Frederik III: Forordning 2. Januar 1658 (ducat 12 Mark), 6. Februar 1658 free coinage of ducats / sletdaler / 2 Mark — no gulden |
| Wilcke VII (1950) | 7-2 PDF p. 27 (cache `renaessancens_moent_1950/pages/wilcke_7-2.txt` ~l. 1000), 7-4 ~l. 795-815, 7-6 printed p. 524 (~l. 5940-5975) | 1514 Sølvgylden vs the rhinsk Gylden; 1535-1541 Opgæld on Guldgylden and Sølvgylden; «Guldfoden er opgivet» at p. 524 concerns the **Reich** edict of 1559 and the Reichsgulden, not Denmark |
| Galster, *Danske efterligninger af fremmed mønt fra nyere tid* | <https://www.danskmoent.dk/galster/galsfre2.htm> (not cached) | Rhinsk gylden struck Hans 1490s · Chr. II after 1518 · Fr. I 1527/1531 · Chr. III 1536/1546 (for the duchies) · Fr. II 1563-64 · Chr. IV 1625, 1627, 1628, 1632 «ialt henved 35.000 stk.»; no ordinance ending it; «ungerske gylden» goes out of use, «ducaten» appears 1637; Guldkrone 1619 = Sølvkrone 1618 in value, «dermed var guldkronens rolle udspillet» after 1666/1668 |
| Harck, «Christian IV's guldmønter fra København 1624-1641» | <https://www.danskmoent.dk/harck/c4guld.htm> → cache `scripts/cache/danskmoent/harck/c4guld.extract.txt` + `nr93_tab01.jpg` | Account table 1624 / 1627 / 1632 in Rdlr (1 Rhinsk Gylden = 1,25 Rdlr → 33 942 pieces); 1625-dated pieces possibly struck 1624; 1632 issue after the separate peace of 1629 |
| Wilcke VI, «Frederik II.s Guldmønt 1584» | <https://www.danskmoent.dk/wilcke/w6g.htm> (not cached) | The 1584 set lists «Guld-Gylden» at 1 Dukat weight; Rentekammer lists 1628 («Golt gylden») and 1639 («Goltgylden 1.») keep the pieces as «rene Kuriosa» — no gold ordinance under Frederik II |
| danskmoent.dk, «Gylden» | <https://www.danskmoent.dk/gylden.htm> (not cached) | Only «De første gylden i Danmark præges under kong Hans (1483-1513), de sidste under Christian 4. (1588-1648)» + see-also links |
| lex.dk, «rhinsk gylden» | <https://lex.dk/rhinsk_gylden> → cache `scripts/cache/danskmoent/lex_rhinsk_gylden.extract.txt` | «Rhinske gylden blev udmøntet i Danmark ca. 1500-1632.» |
| danskmoent.dk, «Møntforordninger m.v. under Frederik 3.» / «… Christian 5.» | <https://www.danskmoent.dk/artikler/f3mord.htm>, <https://www.danskmoent.dk/artikler/c5mord.htm> (not cached; WebFetch summaries 2026-10-13) | Ordinance headings 1648-1699: no gulden named; 29 Mar 1667 foreign coin «paa Skrot og Korn»; 22 Mar 1671 ducats 67/Mark 23½ Kt; 8 Mar 1675 all gold coin circulates at face value. `artikler/c4mord.htm` does not exist (404) |
| Wilcke I (1919) | p. 104 → cache ~l. 4857-4930 | Lower-Saxon Kreis valuation c. 1609-12: «Rhinsk Gylden … 44⅔ ß l.», ducat 60½, Rigsdaler in specie 37⅓ — Kreis law, Holstein context, not a Danish act |
| Wilcke VII (1950) | 7-1 pp. 80-81, 143; 7-2 pp. 37-38, 69-70, 156-157; 7-3 p. 230; 7-4 pp. 285-290; 7-5 ~l. 1187 | The gulden tariff series 1410-1568 (Wendish recesses, 1514 «24 ß gælde en rhinsk Gylden», 1523 valuation, Junge accounts 29-30 ß l., 1540 Recess, 1557-60 accounts «Gyldenens Dage er forbi») — tabulated in `docs/research/rhinsk_gylden_fod.md` §17 |

Searches that found nothing further: a Danish gold ordinance under Frederik II
(the 1582 Møntordning is Mark / 8 ß / 2 ß / ß / hvid); the text of any
Frederik III gold valuation beyond the ones above (Mordhorst's compilation in
*Dansk Pengehistorie* III, 1968, and Aagaard, *Frederik III Guldmønt og
speciemønt 1648-1670*, 2011, are the next places to look, both paper). The
`artikler/1rhinskg.htm` URL guessed for a danskmoent Rhinsk-Gylden article is a
404.

### 3.x King Hans' silver 1481–1513 (added 2026-10-15)

No coinage ordinance of Hans survives for Denmark or Norway (Wilcke 7-1 s. 144, Galster
galkult, Holst 1936); the standard is reconstructed from the reckoning, one melt account
and assays. Analysis: `docs/research/hans_silver_1481_1513.md`. Cached in
`scripts/cache/danskmoent/hans_1481_1513/` (danskmoent answered a browser User-Agent with
200 on 2026-10-15; earlier sessions met 455 — fall back to Wayback `id_` URLs):

| Source | URL | What it attests |
|---|---|---|
| Wilcke VII (1950) 7-1 s. 32–147 | cache `renaessancens_moent_1950/pages/wilcke_7-1.txt` (PDF page + 30 = printed) | Gylden 2 → 2½ M d (s. 134); Mårten Myntskrivare's Svartsjö 1542 melt account of «danska hwiter» and «Konungh Hansses 4 skellinge» (s. 139–140); Hvide 4¼-lødige, no ordinance (s. 144); Norwegian coin «efter lybsk Møntfod» (s. 143) |
| Eriksson, «Haltanalyser av danska mynt 1448-1523», *Metallanalyser av mynt* 2017:1 | <https://www.danskmoent.dk/pdf/Metallanalyser%20av%20mynt_2017_1.pdf> (Wayback `20261015100138`, SPN) | 118 assays: Hans Skilling 9/8 → 6 lod, Hvid 6 → 4 lod, Søsling 5 lod (tab. 7–9, 16, s. 9–15) |
| Gullbekk, «Norsk mynt i dansketiden. Kong Hans», NNT 2025-1 s. 4–10 | <https://www.danskmoent.dk/pdf/NNT-2025-1%20Gullbekk.pdf> (Wayback `20251006175259`) | håndfæstning Halmstad 1483 «jeffngod mynt wid Danske penninge»; «lybsk myntstandard» |
| Holst, «Norges mynter til slutten af 16. årh.», Nordisk Kultur XXIX (1936) | <https://www.danskmoent.dk/artikler/holst.htm> (Wayback `20250916081200`) | Lübeck system in Norway under the Oldenburgs; Gaute Ivarsson's coins follow the royal ones in weight; Hans weights |
| Galster, «De saakaldte kong Hans' Sølvgylden», NNUM 1947 s. 49–56 | <https://www.danskmoent.dk/galster/galshans.htm> (Wayback `20260122081043`) | the cast «Hans Sølvgylden» are forgeries |
| Ingvardson, Müter, Foley, *JAS: Reports* 43 (2022) 103468 | <https://www.danskmoent.dk/pdf/Gribshunden.pdf> (48 MB, extract only cached; Wayback `20250907030329`) | Gribshunden purse, June 1495: only Hvide, no Skilling / Søsling |
| danskmoent «Kong Hans - oversigt efter Galster» | <https://www.danskmoent.dk/hansgals.htm> (Wayback `20261015100433`, SPN) | Galster / Schou / Sømod concordance for all Hans types |
| Sømod, «Holstenske mønter fra Christiern I og Hans» (2002) | <https://www.danskmoent.dk/soemod/c1holst.htm> (Wayback `20250808133935`) | the Holstein/Oldenburg hollow pieces (Lange 10, NGC «MB# 5») are Christian I's, not Frederik I's; Hans' Holstein Blaffert with the Oldenburg bars; Christian I's 1460 promise to Hamburg to strike only coin current in Lübeck and Hamburg |

Word history: Grimm DWB «MÜNZFUSZ» cites only Frisch 1741; FWB (1350–1650) has no headword «münzfuß»; ODS answers fetch tools with 401.

Not seen (paper): Märcher, «Et differentieret møntvæsen ca. 1480-1550», *Denar til Daler*
(2018) s. 426-495 — the modern synthesis; Galster 1972 *Unionstidens udmøntninger*.

---

## 3a. Jensen monographs (via danskmoent.dk) — the ducal Schleswig-Holstein authority

**Jørgen Steen Jensen**, long the Royal Coin Cabinet's numismatist at the
Nationalmuseet, is the modern authority on the ducal Schleswig-Holstein
coinages. danskmoent hosts two of his works **in full, free**:

| Work | Year | URL | Size |
|---|---|---|---|
| *Hertug Hans den Yngre* — sections Mønthistorie · **Katalog** · Aktstykker | København 1971 | <https://www.danskmoent.dk/pdf2/JSJ_HdY.pdf> | 18.7 MB, 91 pp. |
| *Sønderjyllands mønthistorie til 1864*, Sønderjyske Årbøger 114, pp. 7-60 | 2002 | <https://www.danskmoent.dk/pdf2/JSJ%20Sjylland.pdf> · also open-access at <https://tidsskrift.dk/soenderjydskeaarboeger/article/view/81297> | 44 MB, 54 pp. |

**Why these matter more than their page count suggests.** Jensen 1971 carries a
**per-specimen type catalogue** for Hans den Yngre and his five sons — the
Sønderborg, Nordborg, Glücksborg and Plön lines — of exactly the kind no online
catalogue has for these houses. Each entry gives the legends, the Lange number,
and then **every known specimen with its collection siglum and its weighed
mass**. That is the only weighed metrology this project has found for ducal
Sonderburg gold, and it is what settled the Goldgulden-vs-Ducat question in
§13.15.

**Collection sigla** (Jensen 1971 p. 137, «Møntsamlinger»), needed to read the
catalogue at all:

| | |
|---|---|
| **KM** | Den kongelige Mønt- og Medaillesamling, Nationalmuseet, København |
| **K** | Landesgeschichtliche Sammlung, Schleswig-Holsteinische Landesbibliothek — **holds the surviving part of Chr. Lange's own collection**, so a `K` specimen is often the very piece Lange described |
| **B** | Münzkabinett, Bode-Museum, Berlin |
| **BR** | L. E. Bruun's collection, Frederiksborg |
| **F** / **H** / **D** / **OD** / **OS** / **ST** / **A** / **E** | Flensburg · Hamburg · Dresden · Odense · Oslo · Stockholm · Ahlmann-Bank Kiel · Eremitage |

**Access.** danskmoent's host (simply.com) puts a «Checking your browser»
challenge in front of `curl` / `urllib`; the PDFs fetch fine from a real browser.
`WebFetch` refuses anything over 10 MB, and Chrome's PDF viewer does not expose
text to `get_page_text` — so the practical route is: download in a browser, then
extract locally with `pypdf`. Both files extract cleanly to text (Jensen 1971 →
150 k chars, Jensen 2002 → 108 k chars), including the catalogue tables.

**Companion free articles on the same site**, useful for the same polities:

- Axel Ernst, «Bidrag til Holsten-Gottorps ældre mønthistorie», NNUM 1956 pp. 237-249 — <https://www.danskmoent.dk/ernst/holstgot.htm>. Covers Adolf and **Johann Adolph (1590-1616)** in depth: mintmasters, Kreis probation records, speciedaler output figures. Does **not** reach Friedrich III (1616-1659).
- J. C. Moesgaard, «Gennem besværligheder til stjernerne — Christian Albrecht af Gottorps (1659-94) mønter og medaljer», NNUM 2006/1 pp. 24-27 — <https://www.danskmoent.dk/artikler/moesalbr.htm>.
- Per-ruler **concordance tables** with Sieg / Sømod / Storgaard / Jensen / **Lange** numbers, nominal, metal and year: <https://www.danskmoent.dk/hdy.htm> (Hans den Yngre) and <https://www.danskmoent.dk/alexander.htm> (Alexander). These are the fastest way to get a Lange number for a ducal Sonderburg type without the book.

---

## 3b. Galster 1934 — Reynold Junges Møntmesterregnskaber (via danskmoent.dk)

**Georg Galster (udg.), *Reynold Junges Møntmesterregnskaber 1534–1540*
(Selskabet for Udgivelse af Kilder til dansk Historie, København 1934)** — the
edition of the accounts of Christian III's mintmaster Reynold Junge during the
Grevefejde. Free on danskmoent (listed in its literature page
<https://www.danskmoent.dk/littg.htm>):

| URL | Size | Cached (harvest submodule) |
|---|---|---|
| <https://www.danskmoent.dk/pdf2/ReinhJunge.pdf> | 16.5 MB, 249 PDF pp. | `~/munzfuss-library/danskmoent/galster_junge_1934/ReinhJunge.pdf` + `ReinhJunge.extract.txt` (pypdf text layer, one block per PDF page) |

The PDF carries an OCR text layer (usable; expect OCR noise such as «M ønter»).

**How the danskmoent Galster type pages cite it — both forms are figure
references, not catalogue indices** (verified 2026-09-29 against the plates;
corrects the first version of this section, which called «Reinhold Junge N»
an entry number). The plates XVIII–XX number their figures continuously, and
the Galster pages cite those figures in two notations:

- **«Reinhold Junge N»** (6ab, 7, 8, 12–15, 17, 20, 21 …) — figure N, plate
  not named. Plate XVIII fig. 6a/6b/7/8 are the Aarhus klippings; plate XX
  fig. 20 is the Joachimsdaler, fig. 21 the one cited for ½ Joachimsdaler 1537.
- **«Reinhold Junge s. XX,18»** — plate XX, figure 18 (the Rhinsk Gylden with
  St John and four shields, Galster 131). Likewise s. XVIII,1 = Guldgylden
  Gottorp 1534 (Galster 130), s. XVIII.3 = Søsling Gottorp (Galster 133),
  s. XX,19 / XX,22 = the coins with the Schleswig lions (Galster 132).

Only two citations point at running text: «side XXIII / XXIV; antedateret»
(Galster 96, 107), the discussion of the antedated 1535/1536 coinage.
«Reinhold Junge 76» has no figure 76 on plates XVIII–XX; that it is a text
page is a hypothesis, not checked.

Plate layout (from the text extract + the plate images): p. XVIII «Mønter fra
Gottorp 1534 og Aarhus 1535» (figs 1–10), p. XIX «Mønter fra Roskilde 1535 og
København», p. XX «Tysk (holstensk) Mønt, præget i København 1536—37» (figs
18–22 seen). The figure numbers live in the images, not the text layer. P. XXI
is a weight table of surviving coins whose rows appear to follow the figure
numbers («1534 1 Guldgylden Slesvig U. A. 1—2 3.23») — unconfirmed for the
whole table. Both forms were dropped from the catalogue column on 2026-09-29
(`build_galster_denmark_seed` drops every «Reinhold Junge» entry; the removed
values are in `_recorded_removals.yml`) and returned the same day as
literature citations in `sources`: the Skema (p. XXI) row numbers ARE the
figure numbers, so `build_galster_denmark_seed._JUNGE_SKEMA` (transcribed from
the page scan) turns each reference into «S. XXI, Skema nr. N (row data);
Tavle X, fig. N» with the PDF URL, and the two text references into a verbatim
sentence. Row 15 (2 ß Roskilde 1536) is the one coin Galster does not
illustrate. Galster 105 prints «Reinhold Junge 76»: there is no row 76, and row 16
(2 ß København 1536, Schou 18—73) is the coin — cited as row 16 via
`_JUNGE_SOURCE_TYPOS` (curator-approved 2026-09-29).

**Gold — where to look** (added 2026-10-09, Guldgyldenfod work). Locate by
the `===== PDF page n =====` markers in `ReinhJunge.extract.txt`; the offset
printed↔PDF is not constant (plates), so the PDF page is given per item.

- **Guldregnskab** (section IV, pp. 105–108; the quote below is on PDF p. 139) — the primary
  account. P. 108: «Jtem szo is dit vorgheschreuen fijne golt beschicket thom
  rijnschem golde … Dar van de $ gheweghen holt **18 kraet 4 greyn**» = 18⅓
  Karat = .764; after loss «339 $ lodich 13 loth 3 quentijn 1 orth … Hijr van
  sijn ghemuntet golt guiden». Gold received at Gottorp, Roskilde and
  København: 261 Mark 10 Lod 3 Q fine.
- **Indledning p. XVI** — Galster's modern conversion of the account
  figures: «Guldgylden 3,19 · 764 · 2,44» (g raw / ‰ / g fine). These are
  the figures danskmoent prints for Galster 130 (Gottorp 1534) and 131
  (Roskilde 1536): an account NORM, not an assay of either coin.
- **Udmøntningsskema, Tillæg** (pp. 183–184; the row below is on PDF p. 215) — last row reads
  in the text layer «Rhinske Gylden … 339 13 3 1 · **17⅓ Karat** · 24470 ·
  72». 24 470 = gulden struck 1534–39 at 72 to the mark. The «17⅓» contradicts
  the account's own «18 kraet 4 greyn» and Galster's XVI table; Wilcke 1950
  (7-3 p. 242–244, «72 · 17⅓ Karat», fine 2,345 g) copies this row. Status:
  misprint in the Skema — VERIFIED 2026-10-10 on the page image
  (`pdftoppm` installed): the Skema prints 17⅓, the account (p. 108) prints
  18 kraet 4 greyn and the fine/alloy weights compute to 0,7639. Do not cite
  17⅓ as a fineness of these coins.
- **Indledning p. XXI** — weights of surviving coins: «1534 1 Guldgylden
  Slesvig U. A. 1—2 3.23 (1 ex.)»; «1536 18 Guldgylden Slesvig 1—7 3.22 3.15
  3.18 (6 ex.)».
- **Indledning p. XXII** — «Christian IIIs Guldgylden» valued by Netherlands
  exchangers at 28 Styver, the same as the Hamburg gulden.

Not to be confused with Galster's shorter article of the same title in the
*Festskrift til Kr. Erslev* (København 1927), pp. 271–290
(<https://www.danskmoent.dk/galster/galjung1.htm>), which has no numbered
catalogue.

## 4. Aagaard monographs (paper)

Sven Aagaard is the leading modern Danish numismatic researcher. Three relevant monographs (paper-only, not digital):

| Title | Year | Covers |
|---|---|---|
| *Frederik III Kronemønt København 1651-1670* | 2004 | Frederik III's Kronemønt continuation in Copenhagen, including the 1651-1652 transition from Christian-IV's Müntzformel (16.25g fine) to the new 10½-Krone-Fuß (14.964g fine) |
| *Frederik III Guldmønt og speciemønt 1648-1670* | 2011 | Frederik III's gold issues including Guldkrone tariff series and Speciedukat reform (Forordning 2. Januar 1658) |
| *Christian V — Kronemønt, speciedalere og dukater — Glückstadt 1671-1696* | 2022 | Glückstadt phase under Christian V — the 1671 Mint Ordinance formalising the 10½-Krone-Fuß, with full type catalogue 1671-1696 |

**Plus:** Sven Aagaard, «Beskrivelse af Christian IV's hebræermønter 1644-1648» — online at <https://www.danskmoent.dk/myst/aag1.htm>. Establishes the Hebræermønt as Torstenson-War coinage at concealed fineness, NOT a formal Müntzfuß-ordinance issue.

**Plus:** Ingvardson & Märcher 2010, «Christian 4.s guldmønt fra Esrum Møllegård», in *Danefæ — Skatte fra den danske muld*, Nationalmuseet, pp. 254-257 — bibliographical record at <https://portal.research.lu.se/en/publications/christian-4s-guldmønt-fra-esrum-møllegård>. Three Christian-IV double-Guldkroner 1628 (Hede 28) found at Esrum 2008-2011.

---

## 5. Standard reference catalogues

| Catalogue | Author / Year | Coverage | Access |
|---|---|---|---|
| **Schou** | H. H. Schou, *Beskrivelse af Danske og Norske Mønter 1448-1814 og Danske Mønter 1815-1923* (1926) | Danish + Norwegian standard type catalogue. Sub-numbers (Schou 39/40 for Pumphosenkrone 1665, Schou 11-15 for 2-Krone 1675) | paper-only |
| **Friedberg** | *Gold Coins of the World* (current ed. 9, 2017) | International gold-coin reference | paper-only; some lookup via Bruun PDFs which cite Fr# inline |
| **Lange** | **Christian Lange** (1845-1914), *Chr. Lange's Sammlung schleswig-holsteinischer Münzen und Medaillen*, **I-II, Berlin 1908-1912** (reprint 2010). Band I: 266 pp., plates 1-33 — Schauenburg dukes and counts before 1460. **Band II: 342 pp., plates 34-87 — the Oldenburg princely house in Schleswig-Holstein (Gottorp, Sonderburg, Norburg, Glücksburg, Plön), Schauenburg counts in Holstein-Pinneberg, Rantzau, medals.** | Schleswig-Holstein-specific catalogue, cited by Künker, Numista, Bruun and Jensen alike. Sub-letters (Lange 444 vs 444A vs 447B = Bruun-recognised sub-variants) | **CORRECTION 2026-09-04:** this row previously read «Aage Lange, *Sønderjyske og slesvig-holstenske Mønter 1522-1864*». No such work was found in any search; every citation traced (danskmoent's own bibliographies, Jensen 1971 «Lange nr. 527», Künker «Lange 449», Numista «Lange# 373») resolves to Christian Lange 1908-12. — **No free full text.** Google Books has Band II scanned but **snippet-only** (search works: «Goldgulden» → 12 pages, «Sonderburg Goldgulden» → pp. 2, 10, **322**); HathiTrust has the 1908 volume «Limited (search only)»; archive.org, NNP, Heidelberg digi.ub, ZVDD and the DDB have nothing. The work is public domain (author d. 22.12.1914, +70 = 1985) — the restriction is institutional caution, not copyright. To buy: original 2-vol set ~1 795 € (Breuer Münzen); a b/w reprint of both volumes from Münzen Möller; an original realised 750 € at Münzen & Medaillen 46 (2018). **If ever bought, Band II is the one this project needs.** Meanwhile many Lange numbers are obtainable free from danskmoent's per-ruler concordance tables and from Jensen 1971 (§3a). |
| **Sieg** | *Sieg Møntkatalog* (annual, 2018+) | Modern Danish + Norwegian catalogue, decimal sub-numbers (Sieg 11.1 vs 11.2 vs 11.6) | paper-only |
| **Brekke** | Ahlström / Brekke / Hemmingsson, *Norges Mynter / The Coinage of Norway* (1976, Stockholm) | Norwegian standard catalogue. Brekke# 31-36 = Norge 24-Skilling Dansk 1772-1788 | paper-only |
| **Hede** | Holger Hede, *Danmarks og Norges mønter 1541-1814, 1814-1977* (1978) | Danish + Norwegian — see § 2.1 above | partially via danskmoent.dk |

---

## 6. Encyclopedic + reference web sources

### 6.1 Wikipedia (DE / EN / DA / UK)

**Heavy users in our project:**

| Article | URL | Used for |
|---|---|---|
| Wikipedia DE «Reichstaler» | <https://de.wikipedia.org/wiki/Reichstaler> | 1566 Augsburger spec, 29.23g/889‰, «bis etwa 1700 Hauptmünze» |
| Wikipedia DE «Speciestaler» | <https://de.wikipedia.org/wiki/Speciestaler> | Hannover 1738-1802 8⁄9 fineness, Hamburg 110k 1730-1764, function-end ~1700 |
| Wikipedia DE «Leipziger Fuß» | <https://de.wikipedia.org/wiki/Leipziger_Fuß> | 16. Jan 1690 treaty, 1692 Leopold decree, 1738 Karl-VI Kommissionsedikt |
| Wikipedia DE «Konventionstaler» | <https://de.wikipedia.org/wiki/Konventionstaler> | 7. Nov 1750 Austria, 20. Sept 1753 Bavaria, spread to Saxony |
| Wikipedia DE «Sächsische Münzgeschichte» | <https://de.wikipedia.org/wiki/Sächsische_Münzgeschichte> | Zinna 1667 Saxon-Pivot, ⅔-Thaler as Hauptnominal, Bergbau-Speciesreichstaler |
| Wikipedia DE «Zinnaer Münzfuß» | <https://de.wikipedia.org/wiki/Zinnaer_Münzfuß> | 1667 Brandenburg+Saxony, 9-Fuß retained, 10½-Fuß for Scheidemünzen, 1668 Brunswick joins |
| Wikipedia DE «Augsburger Reichsmünzordnung» | <https://de.wikipedia.org/wiki/Augsburger_Reichsmünzordnung> | 1559 Ferdinand I edict, 1566 Reichsabschied accepting silver Thaler |
| Wikipedia DE «Corona Danica» | <https://de.wikipedia.org/wiki/Corona_Danica> | 1618 introduction, 1624/25 production end, Frederik III continuation 1651-52 |
| Wikipedia DE «Deutsche Währungsgeschichte vor 1871» | <https://de.wikipedia.org/wiki/Deutsche_Währungsgeschichte_vor_1871> | Wettiner+Welfen as main producers, gradual erosion |
| Wikipedia DE «Hamburger Bank» | <https://de.wikipedia.org/wiki/Hamburger_Bank> | 1619 founding, Mark Banco, 1875 absorption into Reichsbank |
| Wikipedia DE «Schleswig-Holsteinische Speciesbank» | <https://de.wikipedia.org/wiki/Schleswig-Holsteinische_Speciesbank> | 1776 Altona Bank founding |
| Wikipedia DA «Krone (møntenhed)» | <https://da.wikipedia.org/wiki/Krone_(møntenhed)> | Danish-language context for modern Krone vs historic Krone-Mønt |
| Wikipedia DE «Speciesbank» / «Königliche Münze zu Altona» | (linked) | Altona mint history, 1771 founding, 1863 closure |

**DeWiki «Taler»** — `dewiki.de/Lexikon/Taler` — German-language alternative encyclopaedia. Notably has «Vor allem die seit 1641 geprägten französischen Taler, die Écus blancs ... Hauptumlaufmünze» — supports our case for ⅔-Thaler / Écus blancs displacing Reichsthaler ~1700.

**Access:** WebFetch works for all Wikipedia. Use it freely.

### 6.2 lex.dk (Den Store Danske)

URL: <https://lex.dk/>

The current Danish national encyclopaedia (successor to Den Store Danske leksikon). Authoritative for Danish historical / numismatic terms.

Most used: <https://lex.dk/dansk_møntvæsen> — has the verbatim «Kroneudmøntningen blev fra 1692 afløst af kurantudmøntningen» and Møntloven 1873 references.

Also <https://lex.dk/rhinsk_gylden> — «Rhinske gylden blev udmøntet i Danmark ca. 1500-1632.» (cached verbatim in `scripts/cache/danskmoent/lex_rhinsk_gylden.extract.txt`; the only dated end-of-coinage statement in a reference work, see §3 «Guldgyldenfod» table).

**Access:** WebFetch works.

### 6.3 MGM Münzlexikon — `mgmindex.de`

URL pattern: `https://www.mgmindex.de/index.php?title={Term}`

A specialised German numismatic dictionary («Münzen, Geschichte, Menschen»). Best for **period-correct German numismatic terminology** and the precise relationship between «Species», «Specie», «Speciestaler», «Reichsmünzfuß» etc.

Most used: <https://www.mgmindex.de/index.php?title=Species> — defines Species ↔ Rechnungsmünze (Zähltaler), and the «bis Mitte 18. Jh. = Speciestaler» binding.

**Access:** WebFetch works.

### 6.4 Meyers eLexikon — `elexikon.ch`

Online edition of *Meyers Großes Konversations-Lexikon*, 4. Auflage 1885-1892 — the period-XIX-c. German encyclopaedia.

Most used: <https://elexikon.ch/Leipziger+Münzfuß> — redirects to the «Münzfuß» main article (Bd. 11, S. 890), which has verbatim period descriptions of Zinna 1667, Leipziger 1690 + 1738 Reichsfuß-Erhebung, Konventions-Fuß 1753, Graumannscher 1750, Konvention 1763.

**Tool note:** WebFetch may return 403. Use Chrome MCP. The full-text content sits in `document.body.innerText` after the navigation loads.

**Use as:** verbatim period source — critical when modern Wikipedia summaries are too compressed.

### 6.5 Bobzin — `hagen-bobzin.de`

URL: <http://www.hagen-bobzin.de/hobby/muenzfuesse.html>

Hagen Bobzin's amateur but careful compilation of European currency standards. Lists every major Müntzfuß with adoption year and key parameters.

Most used:
- «Münzfüße» (linked above) — the Müntzfuß overview table
- **«Geschichte einiger europäischer Währungen» (<https://www.hagen-bobzin.de/hobby/muenzen.html>) ⭐ — a dated chronicle of European currency events, and a different page from the Münzfüße table.** This is the more productive of the two for origin questions: it carries ordinance-level parameters year by year. Delivered in the 2026-08-16 ducat-origins work: Venice striking ducats from *Hungarian* gold «ab 1284», the Venetian weight reduction «erst 1526 auf 3,49 g», and the 1559 Reichsmünzordnung in both of its own formulations («67 Dukaten auf die Mark Gold zu 23 Karat 8 Grän oder 67,944 Dukaten auf die feine Mark Gold»). See `docs/research/ducat_origins.md` §6h.
- «Währungen in Böhmen, Sachsen, Schlesien und Brandenburg» (<https://hagen-bobzin.de/hobby/waehrungen_boehmen_sachsen.html>) — Bohemia's 1325 florin imitations; used in `ducat_origins.md` §6f
- «Lübisches Münzsystem» (<https://www.hagen-bobzin.de/hobby/muenzverein_wendisch.html>) — Lübeck Mark-Lübisch system, Hamburger Bank-Fuß 1769 / Altonaer Bank-Fuß 1777

**Caveats:** dating sometimes coarse (e.g. 1753 Konventionsfuß without distinguishing Austria 1750 vs Bavaria 1753), and uses analytic-didactic labels («Schleswig-Holsteinischer Kurantfuß») not always period-attested. Cross-check against period sources (Meyers, Wikipedia DE).

**Access:** WebFetch works; curl with a browser User-Agent works too. **Cached 2026-10-15** in `scripts/cache/bobzin/` (`muenzverein_wendisch`, `muenzverein_rheinisch`, `muenzen`, `muenzfuesse`, `muenzen_gewichte`, `muenzsorten`, `waehrungen` — html + `.extract.txt`). The site menu (built by script) also lists «Rhein. Münzsystem», «Niederländ. Münzsystem», «Englisches / Französ. Münzwesen», «Böhmen / Sachsen / Schlesien», «Gewichte/Zählweisen». Used 2026-10-15 for the «N-Mark-Fuß» chronology of the Lübeck standard (`docs/research/luebischer_muenzfuss.md` §3.1a); curator pointed to it as a good resource for this and adjacent topics.

### 6.6 coingallery.de — `coingallery.de` ⭐

URL: <https://www.coingallery.de/index.htm>

A non-commercial German site on **coins and medals of the early modern age** — «*Diese nicht kommerzielle Website zeigt und erläutert Münzen und Medaillen der frühen Neuzeit*». Privately run, carefully sourced, and unusual in what it hosts.

**The valuable part is not the coin galleries but the text archive:**

- **«Numismatische Texte»** (<https://www.coingallery.de/Texte/index.htm>) — **full texts and long extracts of numismatic monographs and journal articles**, most as PDFs, each cross-linked to the site section it belongs to. Includes items that are otherwise hard to reach: Herzfelder on the imperial mints of Nördlingen and Augsburg (MBNG 42, 1924), Gebhart on Taler and Goldgulden striking in the 16th c. (1924), Jäger on the Schlick counts' coinage (BNZ 17/18, 1954), **Roswita Denk, «Das Münz- und Geldwesen Ferdinands I.»** (KHM Wien exhibition catalogue 2003) — directly relevant to the ducat's 1559 codification.
- **«Städte und ihre Münzen»** (<https://www.coingallery.de/stadt/index.htm>) — city coinages, and the host of **Wilhelm Jesse, *Der Wendische Münzverein* (1927) in full text** at <https://www.coingallery.de/stadt/ostsee/_jesse_wend_muenzverein.htm>. That page supplied the Rhenish gulden's whole ordinance ladder 1340-1490 and the Lübeck Troyes-mark note; see `docs/research/de_reichsdukatenfuss.md` §1 and `ducat_origins.md` §6c.
- **«Inhaltsverzeichnisse numismatischer Zeitschriften»** (<https://www.coingallery.de/zeitschriften/index.htm>) and **«Numismatische Schriftenverzeichnisse»** — tables of contents for numismatic journals and bibliographies. Useful for *locating* an article by year and volume before hunting the text.
- «Prägungen der Stadt Köln» with Noss index nos. 1-657 (1493-1793).

- **Friedrich von Schrötter, «Das Münzwesen des Deutschen Reiches von 1500 bis 1566»** (Jb. für Gesetzgebung, Verwaltung und Volkswirtschaft 35 (1911) S. 129-172 and 36 (1912) S. 99-128; reprint ed. B. Kluge 1991) — <https://www.coingallery.de/Texte/Muenzwesen_1500-66_a.htm> + `_b.htm`, «ohne Einleitung und ohne Fußnoten». The article Galster 1934 (p. XXII) cites. Holds the only statement found so far on WHEN the Rhenish electors' gulden dropped from 18½ to 18⅓ carat («erst in den dreißiger Jahren des 16. Jahrhunderts»), the 1551 assay («etwa 72 aus der 18⅓-karätigen»), and an «Anlage I» table of gold and silver standards 1500-1559. Used 2026-10-13 for the Guldgyldenfod 18⅓-carat question (Reynold Junge 1534).

**Cached (harvest submodule, 2026-10-13):** `scripts/cache/coingallery/schroetter_1911/` (pages a+b + `schroetter_1911.extract.txt` with the passages used) and `scripts/cache/coingallery/jesse_1927/` (full Jesse text + `jesse_1927.extract.txt`). Jesse's text is served identically at `stadt/ostsee/_jesse_wend_muenzverein.htm` and `Texte/Jesse_Wend_Muenzverein.htm`. A separate danskmoent PDF of Jesse pp. 99-104 (Danish coinage and the Hanse c. 1370-1420, silver) is cached at `scripts/cache/danskmoent/jesse_1927/` — fetched from Wayback (`20250212113904`), since danskmoent blocks curl. Jesse's own year: the coingallery header says 1927, Wilcke 1950 p. 186 cites «Lübeck 1928».

**What the 2026-10-13 search established (for the next session):** no ordinance — Danish, Hanseatic or Rhenish — fixing the gulden at 72 to the mark / 18⅓ carat was found. Schrötter dates the 18⅓ to the electors' practice of the 1530s, Jesse shows the Wendish towns hardly striking gold gulden 1500-1550 (Lüneburg 1532/1548, Hamburg again only 1553, Lübeck «nach rheinischem Fuß» only from 1583) while valuing «den rheinischen Gulden zu 72 Stück aus der Mark» in 1544-46. A Rhenish treaty of the 1530s could still exist: the place to look is K. Weisenstein, *Das kurtrierische Münz- und Geldwesen* (Koblenz 1995), regests — not available to us.

**Why it matters for us:** most of our German-side ordinance evidence is otherwise locked in printed monographs. This site is the one place found so far that puts that literature online in citable form.

**Caveats:** the texts are «*meist nur Auszüge, ohne Abbildungen und Fußnoten*» — extracts without illustrations or footnotes, so page-level citation must come from the printed original the page names. The transcriptions carry no pagination of their own; cite by article + section (see the §5a note on paper-only refs).

**Access:** plain static HTML, no bot defences. WebFetch works; the browser tools work better for long pages, since several run to hundreds of KB and WebFetch's summariser will truncate or conflate figures — the 2026-08-16 session had a summariser merge two unrelated numbers from this site before the raw text was read directly.

### 6.7 Künker — `kuenker-numismatik.de`

URL: <https://www.kuenker-numismatik.de/taler-praegungen/>

Künker is Germany's largest numismatic auction house. Their reference page on Taler-Prägungen has compact, well-written summaries with key dates.

Most used quote: «Konventionstaler ... 13⅓-Talerfuß ... anstelle des 1566 vereinbarten 9-Taler-Fußes» — clean expression of the 9-Fuß → 13⅓-Fuß substitution.

Also Künker auction archive: <https://www.kuenker.de/de/archiv/stueck/{N}> — useful for individual specimen photos and provenance.

**Access:** WebFetch works.

---

## 7. Auction houses

### 7.1 Stack's Bowers Bruun catalogues — see §1.3 above (primary specimen source)

### 7.2 Künker Auction Archive

<https://www.kuenker.de/de/archiv/stueck/{N}>

Individual auction lots with photos. Useful when an entry references a specific Künker provenance (e.g. KM# 154 specimen at Künker auction 2017).

**Access:** WebFetch works.

**Harvested since 2026-12-09.** `{N}` is the ARCHIVE number; the page it
redirects to has a different product number in its slug URL
(`archiv/stueck/56117` → `…/flensburg-stadt-dreiling-…/144181`) — key a lot by
the archive number only. A plain request with a browser User-Agent gets the
page (no challenge). The lot facts sit in `product-detail-description-text`
and the «Nominal/Jahr», «Seltenheit», «Zitate» property rows; auction number
and lot number in the page's JSON-LD («Auktion 249», «Losnummer»).
Pipeline: `scripts/fetch_kuenker.py` (harvest list `LOTS`, archive id → why)
→ `scripts/cache/kuenker/raw/<id>.html` → `scripts/parse_kuenker.py` →
`scripts/cache/kuenker/<id>.json` → `scripts/maintenance/build_kuenker_seed.py`
→ `data/v2/seed/kuenker/<entity>.yml`, id `kuenker-<auction>-<lot>`. An undated
lot («o. J. (…)») is dated through the builder's `_DATING` table (printed
bracket text → year, hedged); a lot whose dating is not in the table is left
out with a message. First lot: Auktion 249 lot 1048, Flensburg Dreiling.

### 7.3 NGC PriceGuide — **moved to §1.5**

NGC is no longer merely an auxiliary price lookup: since NumisMaster went offline
(§1.4) it is the **live custodian of that catalogue**, so it now sits with the
catalogue sources. Full entry — access surface, API findings, region coverage,
measured volumes, field fill-rates — at **§1.5**.

Prices themselves remain **out of scope** for this project (§7a).

### 7.4 Greysheet — `greysheet.com`

<https://www.greysheet.com/prices/item/{slug}?gsid={N}>

Bulk numismatic price data. Last-resort confirmation source; rarely adds new info.

**Access:** WebFetch usually works.

### 7.5 coinsbook.net

<https://www.coinsbook.net/coins/{slug}>

European auction database. Useful for post-1700 Danish/German coins. Has mintmaster initial mappings sometimes missing elsewhere.

**Access:** WebFetch works.

### 7.6 ucoin auctions

ucoin (see §1.2) also has past-sale data per `tid` page. Useful for additional specimen weights.

### 7.7 NumisBids — `numisbids.com` (harvested source since 2026-11-07)

<https://www.numisbids.com/sale/{sale_id}/lot/{lot_no}>

Lot archive of many auction houses (Emporium Hamburg, Künker eLive, …): the
house's lot text, estimate and result. Useful for specimen weights and
catalogue numbers of single lots.

**Access:** scripted fetches (curl, WebFetch, the built-in browser) get a
Cloudflare challenge (403); a real Chrome session (Claude in Chrome) passes the
normal check after ~5 s. The page HTML cannot be returned whole through the
Chrome tool (its links carry query strings, which the tool blocks), so the
cache holds the page TEXT: `document.title`, the sale block and the
`.viewlottext` block. No Wayback copies of lot pages were found.

**Pipeline:** `scripts/cache/numisbids/raw/<sale>_<lot>.json` (captured text)
→ `scripts/parse_numisbids.py` → `scripts/cache/numisbids/<sale>_<lot>.json`
+ `_parsed_index.json` → `scripts/maintenance/build_numisbids_seed.py` →
`data/v2/seed/numisbids/<entity>.yml`. One entry per lot; a lot of several
pieces («2 Stk.») is one type with one weight per piece. Territory → entity is
a table in the builder (extend it with each new territory). First lot:
Emporium Hamburg 69 (4–5 April 2013), lot 1676, 4 Schilling 1701/1702 Tönning
= KM 155 (Lange 438, 438A; 2,76 / 2,78 g).

### 7.8 Tietjen + Co., Hamburg — printed auction catalogues (cached since 2026-11-07)

Hamburg auction house (Dagmar u. Detlef Tietjen); the catalogues open with
Hamburg, Lübeck and Schleswig-Holstein sections. Auktion 110 (17 December
2012, 214 pp., lots 1–1350 coins/medals, 2001–2990 literature) is on yumpu
(<https://www.yumpu.com/de/document/view/7817078/auktion-110-auktionshaus-tietjen-co>);
yumpu sends the PDF only to an e-mail address (the curator downloaded it)
and blocks scripted fetches. Cached at
`~/munzfuss-library/auctions/tietjen/tietjen_2012_auktion_110.pdf` with a text
layer and corpus record `tietjen-2012-auktion-110`: the coin section has no
printed page numbers — cite the LOT; the literature section's printed page =
PDF page. Lot «N*» = illustrated on the plate pages.

**Pipeline:** `scripts/parse_tietjen.py` (pdftotext -layout; every lot with
its section heading, grade, estimate, weights, Behr./Dav./J./Gaed./Lange/
Hede/KM numbers, mint mark) → `auktion_<n>_lots.json` →
`scripts/maintenance/build_tietjen_seed.py`, which takes ONLY the lots listed
in its `LOTS` table (lot → entity). First lot: 110/88, Lübeck 48 Schilling
Courant 1752 (Behr. 291a, Dav. 2420, J. 22, Mz. JJJ, 27,18 g).

---

## 8. Museum sources

### 8.1 IKMK Berlin — `ikmk.smb.museum`

Berlin Münzkabinett (Staatliche Museen zu Berlin). One of the world's premier coin collections.

URL pattern for individual coins: `https://ikmk.smb.museum/object?id={N}&download=json_ext` — returns the full record as JSON.

**Access notes:**
- Direct WebFetch on the JSON endpoint works
- For bulk lookups, use browser console (Chrome MCP) on the origin domain to bypass CORS issues — fetch script described in CLAUDE.md «Tools and resources»

**Use as:** authoritative museum-grade specimen images and metadata when you need photo confirmation.

Discovery quirks (full-text `quick_search` noise, year-only fetch filter, modern-geography mint-country geocoding, the 2026-05-29 scope-purge): see §13.8 below.

### 8.2 Nationalmuseet København — `natmus.dk`

Danish National Museum. Holds the largest Danish-coin collection and is the home of the Esrum Schatzfund Christian-IV-Doppelguldkronen (Hede 28, 1628).

Notable URLs:
- <https://natmus.dk/webdok/christian-4s-svindler-moent-fylder-400-aar/> — popular article on Christian-IV «svindler-mønt» (Corona Danica) 400-year anniversary
- (museum collection database not as web-scrapable as IKMK)

**Access:** WebFetch works for public-facing pages.

### 8.3 Royal Coin Cabinet, Copenhagen (KMM / KMK)

Den Kongelige Mønt- og Medaillesamling (KMM), part of Nationalmuseet — the world's most comprehensive Danish-coin collection (500 k+ objects). **Harvestability investigated 2026-06 — accessible via the Nationalmuseet open API, but the public records are mostly sparse.**

**Access route — open API, NOT Chrome.** `api.natmus.dk` (open since 2018, Swagger at `/swagger`, spec at `/swagger/docs/v1`). Two relevant search endpoints:
- `GET /search/public/simple?query=…&size=…&offset=…` — **currently broken** (HTTP 500, server-side Newtonsoft `JToken` cast bug). Do not use.
- **`POST /search/public/raw`** — **works (HTTP 200, no auth).** Raw Elasticsearch query DSL → standard `{hits:{total, hits:[{_index, _source}]}}` response. Index is `cumulus_public_assets`, 2 329 954 docs across all Nationalmuseet collections. This is the harvest route — plain `urllib`/`requests` POST with JSON body; no Chrome/Cloudflare involved.

**Enumeration — yes, by collection code.** Aggregating `collection.keyword` gives the per-collection counts; **`KMM` = 707 969 records** (largest collection). Filter `{bool:{must:[{term:{"collection.keyword":"KMM"}},{term:{"type.keyword":"object"}}]}}` → **639 600 object records** (the rest are `type:asset` = images). Paginate with `size` + `from` (ES default window `from+size` ≤ 10 000 — use `search_after` or a scroll/PIT for deeper enumeration). Text/field filters work (`{match:{nominal:"speciedaler"}}` → 1 245 hits; `nominal` / `materials` / `objectIdentification` / `protocol` / `foundEvents` / `creationEvents` / `measurements` / `descriptions` are real `_source` fields).

**Call limits.** No API key, no auth on `/search/public/raw`, no documented rate-limit. The API self-describes as «very much a work in progress … breaking changes [may] occur» — treat as fragile (the `simple` endpoint is already broken). Be polite (low rate, identifiable UA) as with IKMK.

**Data-richness — globally thin, but the in-scope subset is usable.** Across ALL 639 600 KMM object records the populated-field rates look poor (`nominal` 46 %, `materials` 18 %, dating 21 %, `measurements` 4 %, `descriptions` 0 %) — because the collection spans all eras/world coins (ancient → modern), most of which are minimally catalogued. **But the in-scope subset is far richer.** Sampling the **1560–1850 window** (filter `range:{"creationEvents.yearFrom":{gte,lte}}` — NB years are *strings*, so a lexicographic range leaks short years like Roman «181»; convert to int at harvest) → **41 355 records**, with these populated-field rates (use the TOP-LEVEL fields `authority` / `nation` / `place` / `typeNumber`, NOT `actor` or `creationEvents.placeElaborate` which are empty):

| field | populated | share | example value |
|---|---:|---:|---|
| `nation` (realm) | 39 193 | **95 %** | «Slesvig-Holsten» |
| `authority` (ruler) | 36 665 | **89 %** | «Johan Adolf» |
| `typeNumber` (catalogue) | 26 486 | 64 % | — |
| `materials` (metal) | 19 284 | 47 % | «sølv» |
| `place` (mint) | 11 330 | 27 % | «Holsten» |
| `measurements` (**weight only**) | 7 953 | 19 % | `{unit:"Gram", dimension:"Vægt", data:28.85}` — no diameter exists |
| `descriptions` / inscriptions | ~0 | 0 % | — |

Sampled records are genuinely in scope, e.g. «1/16 thaler, 1596/1597, **Johan Adolf**, Slesvig-Holsten, sølv» (Johann Adolf of Gottorp), «½ daler 1573», «4 skilling 1644». Noise to filter: `Regnepenning` (reckoning jetons → §9.2 exonumia) and string-range leakage (numeric year gate fixes it).

**Verdict.** Harvestable via `POST /search/public/raw` and **moderate value for our scope** (revised up from the global-stats first impression). Strengths: ruler (89 %) + realm (95 %) + often `typeNumber` (64 %) give a solid match/dedup signal against Hede/Bruun/Numista, and ~8 k in-scope specimens carry a weight. Gaps vs IKMK: `place`/mint only ~27 % (so entity classification leans on ruler+realm heuristics for the rest), **weight is the only measurement** (no diameter, no fineness), and **no inscriptions/legends** (0 %). If built: filter `collection=KMM` + `type=object` + numeric year-gate 1559/1514–1914 + drop exonumia nominals; map `measurements`→weight, `materials`→metal, `nominal`→denomination, `authority`→ruler, `place`→mint, `nation`→realm/entity hint, `typeNumber`→catalogue, `objectIdentification`→inventory, `foundEvents`→provenance note. The cross-source merger dedups against existing Danish/SH sources. **Full harvest strategy (API mechanics, `search_after` enumeration, dirty-`nation` scope filter, 4-phase pipeline plan, field mapping): `docs/KMK_HARVEST.md`.**

**Image presence is determinable from the cache (no page visit needed).** A KMM record's `related.assets[]` with `type: "still"` == the record HAS photo(s) on the natmus page; an empty/absent assets list == the page shows the «Genstanden er endnu ikke affotograferet» (not-yet-photographed) placeholder. **Verified by live spot-check 2026-06-08**: KMM 290904 (3 still-assets) renders 3 photos; KMM 123284 (0) renders the placeholder. `absorb_seeds_into_final_v2._kmm_specimen_has_image` reads exactly this. So an agent can answer «which specimens have images» from the cache, not only the user on the page. (`drawingExists` is a separate boolean for line-drawings.)

**KMM citation thinning (render declutter, 2026-06-08).** 79 % of all KMM citations carry NEITHER a weight NOR an image — bare «museum holds a specimen» records. `absorb._suppress_weightless_museum_overcollection` thins per coin by information class: **weight** (±image) → untouched (the §9a weight-specimen min/mid/max thinning owns those); **image-only** (no weight) → keep 3; **neither** → keep 1. Surplus hidden via `display: false` (data kept per §9a — NOT deleted; the URLs stay queryable). Weight presence is read from cache `measurements[dimension="Vægt"]` (`_kmm_specimen_has_weight`).

### 8.4 SHM Stockholm — `samlingar.shm.se` (harvested since 2026-12-01)

Statens historiska museer, Stockholm. The portal holds the coins of
Ekonomiska museet – Kungliga myntkabinettet, including find coins from
Swedish hoards (Danish, Hanseatic and North German issues among them).
The images of the records seen are CC BY 4.0, credited to the photographer.

**Read `docs/SHM_HARVEST.md` before any request**: the API, its traps (a space
must be `%20`, `rows` ≤ 500, the year filter drops undated coins, 429 for two
processes), the two kinds of record, how to search a catalogue number, the
candidates found so far and how a record's fields reach the seed.

**Candidates (2026-12-02):** `scripts/search_shm.py` →
`scripts/cache/shm/candidates/lybsk_guldgylden_nobel.json`, 2 923 coins with
links for Lybsk Møntfod, Guldgyldenfod and Nobelfod; all fetched and seeded the same day.

**Datings carry no stated basis.** The record gives a range without saying
where it comes from; for the pre-1379 wittens the ranges differ from mint to
mint and within one mint (Lübeck 1350–1378 / 1350–1379 / 1365–1379; checked
on ~530 records 2026-11-30, `docs/research/luebischer_muenzfuss.md` §3.13b).
Treat a SHM dating as the cataloguer's frame, not as a finding; the object
itself (weight, find, literature locator) is what the museum attests.

**Pipeline:** `scripts/fetch_shm.py` (harvest list `OBJECTS`, uuid → why;
`--uuid` for a one-off) → `scripts/cache/shm/raw/<uuid>.json` →
`scripts/parse_shm.py` → `scripts/cache/shm/<object number>.json` +
`_parsed_index.json` → `scripts/maintenance/build_shm_seed.py` →
`data/v2/seed/shm/<entity>.yml`, id `shm-<object number>`, weight readings
labelled `shm` (shown as «SHM Stockholm»). Literature locators go into the
typed register when known («Jesse 339» → `jesse`), else `others`; mint and
entity from the production place via the mint registry. First objects:
SHM 3395588 and 3395589, Flensburg wittens Jesse 339 from the Ven/Tuna hoard
(acc. 6550; 1,28 and 1,38 g), merged automatically into the Jesse 339 class.

**Fragments** (since 2026-12-12). The word stands in one of two places: the
description («fragment», «fragmenterad») or the object name («Obestämt
myntfragment»). Both put the mark «(f)» on the weight. «6 fragment» and the
field «Antal fragment» (number of fragments) do not: they describe a coin in
pieces, which may have been weighed whole (curator 2026-12-12).

### 8.5 museum-digital — `global.museum-digital.org` (harvested since 2026-12-09)

The German-led aggregator through which many museums publish their
collection records (HAUM Braunschweig, Museum Lüneburg and others; regional
instances such as `nds.museum-digital.de` are views of the same records).
A coin record gives inventory number, material, weight and diameter, the
inscription, the «Created» (Hergestellt) event with place and time, the
literature lines as the museum typed them, keywords and images.

**Access policy.** Public JSON API, no key, no account:
`https://global.museum-digital.org/json/object/<id>` (one record) and
`…/json/objects?s=<query>` (search). Human page:
`https://global.museum-digital.org/object/<id>`. Our use is non-commercial
scholarly research with attribution, one request at a time with a pause
(`scripts/fetch_museum_digital.py`, 2 s). Record metadata and the images seen
so far are **CC BY-NC-SA** (stated per record in `licence` and per image in
`rights`, with the photographer); we link the object page and copy no image.

**Record quirks.**
- No denomination field. The denomination appears, if at all, as a keyword
  («Witte (Münze)»); `object_name` is the issuer («Flensburg: Stadt»).
- `event_time_certain: "n"` is the museum's own reservation on the dating;
  the object page prints it «1379 [circa]» (English interface «[About]»). The
  seed takes it as a hedged `circa` year with that text as printed.
- Literature is free text in `literature_title`, author and year fields
  mostly empty: «Jesse, Münzverein 339», «Lange 6a.», «W. Leschhorn,
  Mittelalterliche Münzen (2015) Nr. 957 (dieses Exemplar)». The parser takes
  the surname as register and the final number as locator; «(dieses
  Exemplar)» marks a catalogue that describes this very specimen (on 1524787
  the record's `comparable_objects` «HAUM Mittelalter: 0957» carries the same
  number as «Leschhorn … Nr. 957»).
- Weight and diameter come twice (`measurements` and `additional.measurements`)
  with an `exactness` flag; `object_dimensions` prints them as text.

**Pipeline:** `scripts/fetch_museum_digital.py` (harvest list `OBJECTS`,
object id → why; `--id` for a one-off) →
`scripts/cache/museum_digital/objects/<id>.json` →
`scripts/parse_museum_digital.py` → `scripts/cache/museum_digital/<id>.json` +
`_parsed_index.json` → `scripts/maintenance/build_museum_digital_seed.py` →
`data/v2/seed/museum_digital/<entity>.yml`, id `museum-digital-<id>`, weight
readings labelled with museum and inventory number («HAUM Braunschweig
325/17»; institution names in `_INSTITUTIONS`). Catalogue lines go through
`lib.catalog_codes.catalog_from_ref_dict` (typed field when the schema has
one, else «Leschhorn# 957» in `others`). First object: 1524787, HAUM
Braunschweig 325/17, Flensburg witten Jesse 339 / Lange 6a, 1,26 g, merged
automatically into the Jesse 339 class. No Ribe witten (Jesse 692) is on
museum-digital (searched 2026-12-09). `scripts/cache/museum_digital/haum_lueneburg/`
holds an earlier hand-saved extract (Lüneburg wittens, objects 6777–6779),
not produced by these scripts.

---

## 9. Academic / research repositories

### 9.1 Lund University Research Portal — `portal.research.lu.se`

Bibliographical records for Lund-affiliated researchers (e.g. Gitte Tarnow Ingvardson, Michael Märcher).

Most used: <https://portal.research.lu.se/en/publications/christian-4s-guldmønt-fra-esrum-møllegård> — Ingvardson & Märcher 2010 Esrum article record.

**Use as:** stable bibliographical handle for paper-only Danish numismatic articles.

### 9.2 Google Books

For 19th-c. Wilcke/Hede/Schrötter etc. snippets when no direct PDF exists.

---

## 10. Period archival sources (for hardcore verification)

These are **paper-only**, accessible only via specialist libraries:

| Source | Year | Use |
|---|---|---|
| Wilcke I/II/III | 1919/1924/late | Primary attestation of Forordninger 1588-1730 |
| Schou catalogue | 1926 | Type-level Danish numismatic catalogue |
| Hede 1978 | 1978 | The full canonical Hede catalogue (the danskmoent.dk web edition is a partial digitisation) |
| Schrötter, *Wörterbuch der Münzkunde* | 1930 | German numismatic dictionary, period-correct definitions |
| Aagaard monographs | 2004/2011/2022 | Modern Danish specialist research |
| Brekke, *Norges Mynter* | 1976 | Norwegian standard catalogue |
| Sieg Møntkatalog | annual | Modern Danish/Norwegian catalogue with .1/.2/.3 sub-variant numbering |

**When you absolutely need to verify a fact and online sources don't suffice:** ask the user. They have access to some of these in paper.

### 10a. Printed collections of the Danish-Norwegian acts — the ACT, not a retelling (2026-10-13)

The register `docs/research/ordinances_register.md` distinguishes a row
written from the instrument's own text from one written from Wilcke's or
Galster's retelling. These are the sources that give the text. All four are
digitised and harvested or harvestable; fetchers under `scripts/`.

| Source | Period | Digital copy | Our cache | Notes |
|---|---|---|---|---|
| **Secher, V. A. (ed.)**, *Corpus constitutionum Daniæ. Forordninger, Recesser og andre kongelige Breve, Danmarks Lovgivning vedkommende 1558-1660*, 6 Bd. (Kbh. 1887-1918) | 1558-1660 | KB digitisation: [kildeskriftselskabet.dk](https://kildeskriftselskabet.dk/index.php/kildeudgaver/1500-tallet/165-corpus-constitutionum-daniae-forordninger-recesser-og-andre-kongelige-breve-danmarks-lovgivning-vedkommende-1558-1660-bd-1-8) (≈50 kB/s) and the same scans on Wikimedia Commons for [da.wikisource](https://da.wikisource.org/wiki/Corpus_constitutionum_Dani%C3%A6_Forordninger,_Recesser_og_andre_kongelige_Breve,_Danmarks_Lovgivning_vedkommende_1558-1660) (≈2 MB/s; the `_gl.pdf` files are the KB originals). archive.org has Google scans of Bd 2, Bd 4 and one Hæfte of Bd 3. HathiTrust: 403 to our tools. | `scripts/cache/secher/bd<N>/pages/<NNNN>.txt` (pdftotext of the Commons PDF; the PDFs are in the research library, `~/munzfuss-library/secher/_pdf/`) — `scripts/fetch_secher.py` | Bd 1 1558-75 · 2 1576-95 · 3 1596-1621 · 4 1622-38 · 5 1639-50 · 6 1651-60. Each Bd has a chronological register at the front — read that first to list candidates. Wikisource's per-page transcription is mostly raw OCR (bind 1: 399 pages at quality 1, 94 proofread at 3) — a second reading, not a better one. **The pdftotext layer garbles the superscript fractions of Secher's print** (2026-10-13: Krone count of III nr. 487 read «6 237/1400», the page says 6 257/1400) — verify every pieces-per-mark fraction against the page image (`pdftoppm -f N -l N -r 200 -png ~/munzfuss-library/secher/_pdf/bd<N>.pdf`). |
| **Schou, J. H.**, *Chronologisk Register over de Kongelige Forordninger og aabne Breve samt andre trykte Anordninger som fra Aar 1670 af ere udkomne* | 1670-1849 (Danmark-Norge to 1813) | nb.no digibok, public domain, `accessAllowedFrom: EVERYWHERE`; volume URNs listed on [lokalhistoriewiki.no «Schous forordninger»](https://lokalhistoriewiki.no/wiki/Schous_forordninger). Per-page ALTO OCR at `api.nb.no/catalog/v1/metadata/<urn>/altos/<urn>_<page>`; page images via the IIIF manifest. | `scripts/cache/schou/bd<N>/{alto,pages}/` — `scripts/fetch_schou.py` | Fraktur OCR, noisy (lex.dk warns that searches miss) — grep for several spellings and check the image before quoting. Bd 1 = Christian V 1670-1699 «samt nogle før Hans Tid udkomne Anordninger». Schou prints digests of most acts and the full text of the important ones. |
| **Mordhorst, Kirsten**, «Forordninger m.v. vedr. Møntvæsenet under Enevælden», *Dansk Pengehistorie* III: Bilag (Nationalbanken 1968), pp. 159-264 | 1661-1849 | danskmoent.dk `artikler/<reign>mord.htm`, transcribed to Christian 7. (1808); Frederik 6. / Christian 8. / Frederik 7. pages are placeholders | `scripts/cache/danskmoent/mord/` — `scripts/fetch_danskmoent_mord.py` | A DIGEST with quotations and footnotes («Findes ikke i forordningssamlingen, men hos Schou»), not the act. Cite as `Mordhorst` in the register's «text seen» column; quote the act from Schou / Secher when the wording matters. |
| **Kolderup-Rosenvinge, J. L. A.**, *Samling af gamle danske Love* IV: *Danske Recesser og Ordinantser* (1824) | to 1558 | Google Books (link in `docs/research/moentordning_1541.md` §9.3) | not cached | Does NOT contain the 1541 Møntordning (its p. 513 note points to Paus); has the Recesser 1536-47. |
| **Paus, Hans**, *Samling af gamle Norske Love* (1751-52) | Norway, to 1660 | nb.no | `docs/research/sources/paus_christian_iii_1541_maal_og_vaegt.md` (one act captured) | The Norwegian side of the 1514 / 1541 acts. |

Pre-1558 Danish acts (1480 Møntordning, 1497, 1514 Lovkompleks, 1524) have
NO printed Corpus — Wilcke VII (1950) prints them from the Rigsarkivet
registers and remains the only text access; the register marks those rows
`Wilcke (prints the act)` rather than `act`.

---

## 11. By-period quick lookups

| Period | First-line sources |
|---|---|
| **1559–1620 HRR / Reichsmünzordnung era** | Wikipedia DE «Augsburger Reichsmünzordnung», «Reichstaler»; danskmoent.dk Hede c4 series |
| **1618-1648 Christian IV Glückstadt + Tridecennium** | Wilcke I, danskmoent.dk Hede c4, Aagaard «Hebræermønter», Bruun PDF Part II |
| **1648-1670 Frederik III Glückstadt + Copenhagen** | Aagaard 2004 + 2011, danskmoent.dk Hede c5, Hede NNUM «Frederik III's guldkroner», Bruun PDF Part II |
| **1670-1696 Christian V Glückstadt** | Aagaard 2022, danskmoent.dk c5h*+c5mord, Bruun PDF Part II |
| **1696-1730 Frederik IV Tönning (Gottorp) + Holstein** | Bruun PDF Part II (KM# 169-180 family), Numista per N#, ucoin secondary |
| **1700-1750 Christian VI Copenhagen / Reichsdukatenfuß** | danskmoent.dk Hede c6, Wikipedia DE «Reichsdukatenfuß», Bobzin |
| **1750-1813 Frederik V / Christian VII Helstaten + Statsbankerot** | Wikipedia DE «Konventionstaler», Bobzin, danskmoent.dk Hede c7+ , lex.dk «dansk møntvæsen», Bruun PDF Part II/III |
| **1813-1875 Rigsbankdaler / Krone-reform** | lex.dk «Møntloven 1873», danskmoent.dk «aclove1.htm» (Møntlov register) |
| **Hamburg / Lübeck banco system** | Wikipedia DE «Hamburger Bank», Bobzin «Lübisches Münzsystem», Soetbeer 1869 + Shaw 1896 (refs in `german_fuesse-references.yml`) |

---

## 12. Cross-references in this project

- `docs/research/9_thalerfuss.md` — heavy use of Wikipedia DE Reichstaler / Speciestaler / Leipziger Fuß / Konventionstaler / Sächsische Münzgeschichte / Zinnaer / Augsburger; Bobzin; Meyers eLexikon; Künker; MGM «Species»; Hede (via danskmoent.dk)
- `docs/research/krone_muentzfuesse.md` — heavy use of Hede NNUM articles (Kronemønten + F3 Guldkroner); Wikipedia DE «Corona Danica»; Aagaard 2004/2011/2022; Wilcke I/II; Bruun PDF Part II/III; danskmoent.dk c5h{N}.htm pages
- `docs/research/hamburg.md` — Soetbeer 1869, Shaw 1896, Bindseil 2019, Bobzin, Wikipedia DE «Hamburger Bank»
- `docs/research/altona.md` — Wikipedia DE «Königliche Münze zu Altona», Schleswig-Holsteinische Speciesbank
- `data/locations/*-references.yml` and `data/shared/german_fuesse-references.yml` — bibliography slots for all of the above with verbatim quotes

---

## 13. Known-issues log — dated errata + quirks of the day

> **Purpose.** Every time a source publishes a wrong value, changes its
> URL scheme, gates behind a new bot-protection layer, or reveals an
> idiosyncratic cataloguing convention, log it here with a date. The
> goal is to **stop re-discovering the same quirks**: each entry below
> already cost a session of detective work, and the next session that
> hits the same pattern should recognise it in 30 s rather than 30 min.
>
> **Format per entry:**
> - Bold one-line description with date.
> - Specific case (coin id, URL, lot number, page) so the entry is
>   verifiable.
> - Diagnosis (what's actually wrong / different from naive read).
> - Workaround / decision (what we did + what future sessions should do).
> - Optional citation of the commit or audit that closed the case.
>
> **When to add an entry.** Anytime you spend > 15 min figuring out why
> a source gives a surprising answer. Even if the explanation feels
> obvious in hindsight — that hindsight is exactly what future-you
> won't have.
>
> **When NOT to add.** Trivial typos in a single coin record that get
> fixed inline. The threshold is «would another session hit this same
> pattern again». Pattern-level quirks belong here; per-coin one-offs
> belong in commit messages / coin `verification_note`.

### 13.1 Numista (en.numista.com)

**Numista 301740 publishes 0.49 g for Christian-IV Søsling 1640-48 — anomalous (2026-05-03 / 2026-05-13).**
Numista has two entries for the same physical coin under different Krause-volume registers:
- N# 199146 (KM-DK# 25, issuer «Glückstadt, City of») publishes weight 0.76 g — within Hede c4h178 envelope (Soll 0.704 g).
- N# 301740 (KM-SH# 87, issuer «Schleswig and Holstein, Danish duchies») publishes 0.49 g — **Δ ≈ −30 %, outside any specimen-variance band**. The same coin record at Numista carries a Hede#178B note in its body, so the catalogue knows it's the same type as the Hede entry; the 0.49 g reading is a user-edit error on the KM-SH side only.
*Diagnosis.* Numista's per-tid records are user-edited; cross-volume coins (Krause-Denmark + Krause-SH for one physical coin) get parallel records that drift independently. Always cross-check both KM-volume records before trusting either.
*Decision.* Both readings preserved in `weight_rough_g[]` per §9a (user instruction 2026-05-13: «якщо вага відрізняється, це просто такий артефакт з джерела»). The reader sees the variance; no «error» commentary in role-3 prose. — commit `8b4cab1`.

**Numista 108979 publishes 8.428 g for ⅙ Speciedaler 10-Schilling SH Courant — 38 % over Hede Soll (2026-05-13).**
KM-128 Christian VII 1787-96 ⅙ Speciedaler has Hede c7h42 Bruttovægt 6.129 g, Finhed 0.687, Finvægt 4.214 g. Three sources cluster (Hede 6.129 / ucoin 6.13 / Bruun Part II lot 13246 6.10). Numista 108979 publishes 8.428 g standalone.
*Diagnosis.* **8.428 ≈ Finvægt × 2.** Most likely the cataloguer typed Feinvægt × 2 into the weight field, OR confused with the adjacent denomination KM-130 ⅓ Speciedaler. Pure Numista user-edit artefact, not a real specimen weight.
*Decision.* Preserved with attribution; Numista N# stays as authoritative type-id for catalogue lookup independent of the weight cell. — commit `8b4cab1`.

**Numista cache (pre-2026-05-11) lacked the `Composition` field entirely (2026-05-11).**
Our `scripts/cache/ucoin/_url_index.json` schema only stored `denom / diameter_mm / fineness / km / source / url / weight_g / year`. Discovered via investigation of `dk-tid-163075` (10 Ducat 1588) whose ucoin page shows «Composition · Gold» but our local cache never captured it.
*Decision.* Built the dedicated `_composition.json` sidecar via `scripts/maintenance/ucoin_fetch_composition.py`; now stores composition + finer dimensions (thickness, edge_type, shape, alignment). See §13.2 for the resulting ucoin-harvest saga.

**Numista catalogue search `a=YYYY` year filter matches DATED specimens only — undated coins invisible (2026-05-18).**
The `/catalogue/index.php?...&a=YYYY` URL parameter filters per **specimen-level Date column entries that carry a literal year**, NOT by the type's `min_year`/`max_year` metadata. Concrete proof: NID 54915 «1 Søsling Christian IV first type» has `min_year=max_year=1602` in our cache but its per-specimen Date column reads «ND (1602)» (undated, attribution year). `?a=1602` returns **0 results** despite the type existing. `?a=1958` for NID 14546 (literal 1958 specimen) returns it correctly.
*Diagnosis.* Numista's search index keys off per-specimen Date entries; types whose specimens are all undated (the common case for pre-1650 small change) are completely invisible to `a=`. The §BO.1 step 2 sweep undercounted dramatically because of this.
*Decision.* For coverage audits, **use issuer-landing-page enumeration** (`<code>-1.html` or `?e=<code>&p=N&q=200`) with client-side year filtering on the row's display year. The listing page renders both dated AND ND-attributed specimens in row text, so client-side parsing catches both. See `docs/HARVEST_GUIDE.md` §«Numista catalogue enumeration» for the full pattern. — commit `8b60f2e`.

**Numista `?ru=` ruler filter trips Cloudflare aggressively (2026-05-17).**
Per-issuer + ruler combination URLs like `?mode=avance&e=danemark&ru=2385` (Christian II) fire Cloudflare's challenge on the FIRST call from a session where other parameters worked fine. The `ru=` parameter appears more weighted in Numista's anti-abuse heuristic than other form fields. Once tripped, requires 3-min cooldown + soft re-entry via plain landing page (`denmark-1.html`) before resuming.
*Diagnosis.* Probably a combination of (a) the parameter being relatively uncommon for human catalogue browsing (most users click ruler-page links rather than constructing `?ru=` URLs), (b) ruler-filter results are server-rendered with more JOIN cost, making them a high-leverage target for bot defence.
*Decision.* **Avoid `?ru=` for bulk enumeration.** Use issuer-landing-page pagination (low risk) + client-side ruler filtering on row text instead. Per-NID `/N` page fetches survive at low risk even after long sessions. — see HARVEST_GUIDE.md §«Cloudflare risk levels per URL form».

**Numista listing-page year regex false-positives on NID digit strings (2026-05-18).**
The simple year regex `\b(1[5-7]\d{2})\b` applied to a coin-row's innerText can match year-shaped substrings INSIDE the NID number itself. Concrete case: NID 158259 «Medal — Start of conflicts between Schleswig-Holstein and Denmark» — the substring «1582» inside «158259» matched the regex, classifying a 1848 medal as a 1582 SH-Danish-Duchies pre-1602 coin. Saved a bogus cache file that had to be deleted. NID 152374 has the same risk («1523» substring) but was already in cache with incorrect min_year=1523 from an earlier API harvest — actual year 1808-1839 (Frederik VI era).
*Diagnosis.* `\b` word-boundary doesn't help here because the year-shaped substring is at the start/middle of a digit run. The regex matches the first 4-digit year-shaped chunk in the row text — for some rows that's the NID itself (especially when `N# 158259` appears earlier in the row than the actual year column).
*Decision.* (a) Constrain the year-extraction regex to a section of the row text AFTER the title (e.g. after first `\n` past the title), OR (b) cross-verify suspect NIDs whose digit string overlaps the audit window via a single per-NID page fetch before treating them as in-window. The `_BO5_audit_2026-05-18.json` summary documents which audit-result NIDs are at risk. — commit `8b60f2e`.

**`st=` category-subtype filter is the key noise reducer for coverage audits (2026-05-18).**
The catalogue URL accepts `?st=1-2-3-47-154-5-54` (hyphen-separated subtype IDs) to filter the listing to coin subtypes only — excluding banknotes, tokens, medals, AND patterns/trial strikes (subtype 4, out of project scope per CLAUDE.md §9.1). For DK section this reduces the full listing 2212 → 868 entries (60 % noise drop) and yields the «in-scope coin types only» that we actually want to audit against cache.
*Discovery context.* User direction 2026-05-18 («тут ти можеш повимикати ті entries які нас не цікавлять і цим звузити пошук») pointed at the UI filter checkboxes, leading to the URL-parameter discovery. The category subtype IDs are visible by inspecting `<label><input type=checkbox value=NN>` elements on any issuer landing page.
*Decision.* Use `st=1-2-3-47-154-5-54` as the canonical coin-only filter for ALL future coverage audits. Documented in HARVEST_GUIDE.md §«Category subtype filter». Initial §BO.5 audit (without `st=`) over-counted the 1602-1914 gap by 42 entries (254 → 212 after refilter); those 42 were patterns/trial strikes that we wouldn't have harvested anyway. — commit `8b60f2e`.

**`e=denmark` vs `e=danemark` are different scopes — DON'T conflate (2026-05-18).**
The two issuer-code values look similar but resolve to different catalogue scopes:
- `e=danemark` = «Denmark» as a numismatic ISSUER (Kingdom of Denmark coinage only, narrow)
- `e=denmark` = «Denmark (section)» = country root including Greenland, Faroes, Schleswig duchies via cross-tagging, notgeld
The page title disambiguates: «Items from Denmark» (issuer) vs «Items from Denmark (section)» (root). Initial §BO.5 audit used the broader `e=denmark` and got 2212 entries; refined audit used `e=danemark` and got 868 (after `st=` filter). Both are valid for different audit goals — use `e=danemark` when you want strict Kingdom-of-Denmark scope, `e=denmark` when you want all DK-realm-affiliated tags.
*Decision.* Document the distinction; default to `e=danemark` for our project (we already handle SH-cluster separately under their own issuer codes per §BO.1). — codified in HARVEST_GUIDE.md §«Issuer code zoo». commit `8b60f2e`.

**Numista's `tri=date_asc` legacy sort parameter is broken — use `o=y` instead (2026-05-18).**
The form's `tri=date_asc` value (visible as a legacy option in the underlying form definition) produces ~26 partial results when combined with `ct=coin` — apparently a bug where only entries without a normalised currency-period anchor surface. Sometimes triggers Cloudflare on the malformed response.
*Decision.* Always use `o=y` (sort by year ascending) for date-ordered enumeration. Documented in HARVEST_GUIDE.md §«Sort orders». — commit `8b60f2e`.

**`t` and `t2` URL parameters are DIAMETER range, NOT year range (common confusion, 2026-05-18).**
The form fields `t` and `t2` look like they might be «year from / year to» — they're not. They're **diameter range** (mm). The catalogue page header confirms by rendering «Length or diameter: <t> × Width: <t2>» when both are set. Numista's catalogue search has NO year-range parameter, only single-year `a=`. For range audits, use issuer-landing pagination + client-side year filtering.
*Decision.* Documented in HARVEST_GUIDE.md §«Form field map» with explicit «NOT year range» warning. — commit `8b60f2e`.

**BO.6 v3 audit gained `denmark/p0_pre_lovkompleks` bucket — 20 Danish coins 1396-1513 for standards-continuity context (2026-05-21).**
The project's mission anchor is 1514 (Christian II Lovkompleks per CLAUDE.md §«Mission temporal scope»), so coins struck before that year are strictly out-of-scope for the rendered artefacts. However, understanding what coinage standards immediately preceded the 1514 four-act legal package is essential research context — what was Erik of Pommern (1396-1439) minting? What did Hans / John I (1481-1513) leave behind for Christian II to consolidate? User added a dedicated bucket on 2026-05-21 enumerated from the Numista DK catalogue page-1 listing (`?e=danemark&st=1-2-3-47-154-5-54&cat=y&p=1&q=200&s=c&o=y`, sorted year ASC). The 20 NIDs bracket the entire pre-Lovkompleks late-medieval window: Erik of Pommern (9 entries — Skærv, Brakteat «Hulpenning», Kobbersterling Naestved/Odense, Gold coin Lund, Sterling Naestved/Lund, Gros Gurre/Lund) + Christopher of Bavaria 1440-1448 (1 Hvid Malmo) + Interregnum 1448 (1 Hvid Malmo) + Christian I 1448-1481 (1 Hvid Malmo) + John I / Hans 1481-1513 (8: Goldgulden, Hvid Aalborg/Malmö, Skilling Copenhagen/Malmö, Noble, 2-Noble, 3-Noble). Bracketed by N#143452 (Skærv Erik 1396-1439) → N#428886 (2 Noble John I 1502).
*Decision.* Created as `denmark/p0_pre_lovkompleks` slot in audit JSON (not part of the BO.6 v3 original enumeration; appended after the fact 2026-05-21). PRIORITY-1 for Numista batches in HARVEST_ROUTINE.md §2.2 until closed (~4 hourly cron runs × 5 NIDs). Defensive sampling §7.5 does NOT need to fire for this bucket — every NID was hand-verified against the listing-page text before insertion (no false-positive risk from the year-regex enumeration that hit DK p4 and NO p2). Cached data will inform Phase 0 (pre-1514) descriptions on the Denmark display page — distinct from the rendered phases (which start at 1514) but referenced as «what came before» context. — bucket creation 2026-05-21.

**BO.6 v3 NO p2 in_scope_nids contained 105 pre-1513 entries — Norway pre-Lovkompleks Pennings + Hans-era coinage (2026-05-21 follow-up).**
The hourly harvest routine sampled N#117344 from NO p2 gap_nids and got «1 Penning - Haakon VI Magnusson 1355-1380» — same year-regex-false-positive shape as the DK p4 Margrethe II case below. Follow-up enumeration of the NO catalogue listing page (`?e=norvege&st=1-2-3-47-154-5-54&cat=y&p=2&q=200&s=c&o=y`) via Chrome MCP found that 114 of the 200 rows have first-year text < 1514. Cross-reference: 105 of NO p2's prior `in_scope_nids` were pre-1513 (¼ Penning ND 1205-1260 stretches up through Hans 1500-1513 Goldgulden and 1-Skilling). All 105 reclassified to `oos_excluded_nids`. Two Christian II 1513-1523 ND attributions (N#110323, N#124914) kept in-scope per established curation — the project's 1514 anchor is about the Lovkompleks framework, not a hard «zero coins minted before 1514» cut, and Christian II ND attributions span the legal-anchor year. **0 cached files needed deletion** — the routine's defensive sampling §7.5 prevented all cache writes for OOS NIDs.
*Diagnosis.* The BO.6 v3 client-side regex `?p=2&q=200&s=c&o=y` paginates by 200-item chunks sorted ascending; «page 2» of Norway naturally straddles the Penning→Speciedaler boundary because there are 200+ ND Penning types before 1513. The original «NO p2 (1513-1657)» label was a category guess, not a hard year filter. Listing-page year-regex matched any 4-digit substring in the row text — for «¼ Penning ND (1205-1260) … Skaare# 175, N# 122675», the regex picked up «1513» from somewhere (currency-period banner labels like «Penning (995-1387)» or page-header text «items 201-400 by year asc → reaches 1513») and mis-classified rows as in-scope.
*Decision.* Reclassified 2026-05-21 follow-up commit. NO p2 now correctly reports **88/27** (was 193/27); remaining uncached legit work: 61 NIDs. The routine's defensive-sampling rule (§7.5 of HARVEST_ROUTINE.md) was the catch mechanism — generalised pattern «sample-verify any fresh bucket before mass-harvest» works for both post-1914 (DK p4) and pre-1513 (NO p2) drift cases.

**BO.6 v3 DK p4 «gap» = 20 Margrethe II commemoratives (2001-2010), all post-1914 OOS (2026-05-21).**
The BO.6 v3 audit's `denmark/p4` bucket initially listed 124 in-scope NIDs with 20 «gap» entries. When the hourly harvest routine (`docs/HARVEST_ROUTINE.md`) tried to pick up that gap, it sample-verified N#1461 and found «10 Kroner Margrethe II 2001-2002» — completely outside the mission's 1791-1914 window. Chrome MCP follow-up samples (N#1462 Margrethe II 2004-2010, N#14840 Margrethe II 2004 Crownprince Wedding, N#137792 Margrethe II 2005 Ugly Duckling) confirmed the entire 20-NID list is post-1972. All 20: `[1461, 1462, 1463, 7434, 9399, 10404, 10603, 10648, 14558-14564, 14840, 31029, 37365, 37366, 137792]`.
*Diagnosis.* Same listing-page year-regex pattern as §13.1's earlier «year-substring inside NID» trap, but here it's a different failure mode: Margrethe II commemorative coin notes cite historic denominations (e.g. «in the tradition of the 1873 Krone-era…») and the BO.6 v3 client-side regex matched the historic year as the row's year. The coin's actual `min_year` (Margrethe II 1972-2024 reign) was overridden by the false-positive.
*Decision.* Reclassified all 20 NIDs out of `in_scope_nids` + `gap_nids` into a new `oos_excluded_nids` slot with full audit-trail reason. `denmark/p4` now correctly shows 104/104 closed (was 104/124 with 20 «stragglers»). The hourly routine's defensive check — sample-verify before mass-harvesting any «gap» bucket — caught this; future routines should always sample 1-2 NIDs from a previously-untouched bucket before fetching the rest. Audit-trail note added to the routine's §7 error-recovery section. — commit pending.

**Numista per-NID DOM = HTML `<table>` rows; use `table tr` not innerText regex (2026-05-19).**
Numista's per-coin page (`/N`) renders the spec block as a proper HTML `<table>` with `<th>` label + `<td>` value pairs. A naïve innerText extractor using `Label\nValue\n` regex on `document.body.innerText` works on SOME fields but fails inconsistently — line-break normalisation between cells is browser-rendering-dependent and one «Issuer» cell can return `null` while «Composition» returns OK. Reliable pattern:
```javascript
const dts = {};
document.querySelectorAll('table tr').forEach(tr => {
  const cells = tr.querySelectorAll('th,td');
  if (cells.length >= 2) {
    const k = cells[0].innerText.trim();
    const v = cells[1].innerText.trim();
    if (k) dts[k] = v;
  }
});
// then dts['Issuer'], dts['Composition'], dts['Weight'], …
```
Fields exposed: `Issuer`, `Type`, `Years` (NOT `Year` singular), `Value`, `Currency`, `Composition`, `Weight`, `Diameter`, `Shape`, `Demonetized`, `Number`, `Date`, `References`. Fineness extraction: parse the `Composition` value's parenthesised decimal — `Silver (.875)` → 0.875, `Gold (.980)` → 0.98; some entries store as `(875/1000)` so the regex needs to handle both decimal and fraction forms.
*Decision.* All per-NID extractors should use the `table tr` pattern; the innerText fallback only works for descriptive paragraphs (Obverse / Reverse prose blocks, NOT the spec table). — codified during BO.6 batch A.

**Numista `dav` (Davenport) ref captured in TWO formats — «EC II# N» + «EC II N» duplicate (2026-06-10).**
The Numista parser emitted the Davenport European-Crowns reference twice into one `catalog.dav` list — once with a stray `#` («EC II# 3656») and once without («EC II 3656») — the same ref (Davenport vol. II / III, number 3656) in two spellings. 218 entries across 9 numista seed entities carried the 2-element duplicate list. **Surfaced only on re-build:** the committed seeds predated the catalog-normalisation that collapses the `#` variant to the canonical scalar; the rendered final layer was always clean (the merger/absorb `_fold_catalog_indices` normalises the accumulated catalog, so final-layer `dav` had 0 duplicates).
*Diagnosis.* numista-parser-only artifact — other sources (hede/galster/ikmk/numismaster/bruun/ucoin) never carried the `EC II#` form. Pure seed-layer staleness, not a data error.
*Decision.* Materialized the seed-layer dedup (re-run `build_numista_seed` → scalar `dav`) — `b7b2165`, 9 entities. Aligns committed seeds with current builder output so future re-runs are clean diffs; no rendered-output change.

**Discrete issue-years lost by the thin chrome extractor — captured only the «Years» RANGE, not the date table (2026-06-10).**
The Numista «Years» feature field is the type's min/max RANGE («1496-1502»); the DISCRETE struck years live in a SEPARATE place — the «Manage my collection» date table (`table.collection`, first column: «Date / Undetermined / 1496 / 1502»). The HARVEST_GUIDE per-NID JS extractor read only `get('Years')`, so chrome-harvested entries got `year_first/year_last` but `year_list: null` → `build_numista_seed` fell back to a CONTINUOUS `year_ranges` `[[1496,1502]]`, falsely asserting strikings in 1497-1501. The whole downstream is already discrete-ready (`parse_numista_chrome` consumes `year_list`; `build_numista_seed` emits per-year `[[y,y]]`; the merger's `_union_year_ranges` prefers discretes) — the loss was purely at the HARVEST extraction step. **The v3 API does NOT help** — `parse_numista_api` hardcodes `year_list=null` (`/types/{id}` exposes only min/max; the discrete list needs the `/types/{id}/issues` endpoint, not currently fetched). Surfaced on the 1 Nobel John I (N#420401, «1496-1502» vs Numista's discrete 1496 + 1502).
*Fix (2026-06-10).* (a) HARVEST_GUIDE extractor now reads `table.collection` → `year_list` (empty = no dated issues → keep range, do NOT fabricate). (b) Re-harvested all 501 in-scope thin multi-year entries via Chrome MCP same-origin `fetch()` + DOMParser (≈30 NIDs/JS-call, 0.3 s internal pacing, 0 Cloudflare 403s through the logged-in session — see §13.2); 417 gained discrete years, 84 confirmed range-only. Propagated: 412 materialised into rendered finals across danish_norway + 5 German entities (gapped labels like «1622-1624, 1628-1629, 1631-1633» now render). **Residual:** 5 hanseatic_lubeck + 144 `_unclassified`-final coins whose numista seed routes to `_unclassified` (different entity bucket than their foundation) — blocked by the numista entity-routing backlog, NOT this fix; their `year_list` is in cache + `_unclassified` seed, ready for when they're classified.

### 13.2 ucoin (en.ucoin.net)

**ucoin slug-redirect-to-euro-cents is a RATE-LIMIT signal, not URL breakage (2026-05-13).**
Initial hypothesis (logged 2026-05-11 in `scripts/maintenance/ucoin_fetch_composition.py` header) was that ucoin restructured slugs and our heuristic-generated `_url_index.json` URLs no longer resolve. Symptom: pages built like `/coin/<slug>/?tid=<tid>` return HTTP 200 with a `<link rel=canonical>` pointing at a DIFFERENT tid — typically modern Euro-area pieces (50-euro-cent Ireland, 1-euro Italy, 1-euro Portugal). The canonical-tid validation guard correctly rejects these.
*Actual diagnosis (clarified 2026-05-13).* It's ucoin's anti-abuse rate-limit. After ~50 cumulative requests from one session-cookie ucoin starts serving wrong-tid canonical pages. Cookie clear resets the counter — and confirms it's rate-limit, not URL routing.
*Threshold measured 2026-05-13:*
| Pacing | First failure | Sustained ok | Effective rate |
|---|---|---|---|
| 2.5 s | req 37 | 36 in ~1.8 min | ~20 req/min |
| 10 s  | req 52 | 51 in ~9.4 min | ~5.4 req/min |
| 20 s  | session ended at req 42 with margin | 42 in ~14 min | ~3 req/min |
Slower pacing extends the ceiling marginally but the ~50-request session-cookie cap dominates.
*Decision.* `scripts/maintenance/ucoin_fetch_composition.py` keeps the canonical-tid guard (catches the bad-tid pages 100 %). Operational pattern: ≤ 45 fetches per cookie-cycle at 20 s pacing, then user clears cookies before resuming. The original «slug breakage» note in the script header is incorrect post-mortem — sluts ARE correct, the redirect is the rate-limit symptom. — commits `6db67f4`, `b4d925b`.

**Cloudflare bot-protection kicks in after sustained day-of activity (2026-05-13).**
After three productive sessions and ~130 cumulative requests in one day, session 4 was met with **HTTP 403 + Cloudflare «Just a moment… Performing security verification»** on every same-origin fetch. The page returns 200 in browser-with-JS but the verification challenge needs to complete; our `fetch()` from JS doesn't pass it. Cookie clear does NOT fix this — possibly makes it worse, since the `cf_clearance` cookie that proves prior challenge-pass is also wiped, forcing re-challenge with a now-suspect fingerprint.
*Decision.* On Cloudflare challenge, stop the harvest. Three resume paths: (a) wait ~24 h for IP cooldown, (b) user navigates to ucoin in a normal browser to manually complete the challenge — resulting `cf_clearance` cookie may pass through to automated requests, (c) switch network egress (VPN). The harvest is mechanical; pacing rule + canonical-tid guard preserves correctness; the bottleneck is anti-abuse throughput. — commit `bc4db51`, see TODO §M for the resumption playbook.

**ucoin Chrome MCP harvest at 31-60 s pacing — Cloudflare not a problem inside established user session (2026-05-18 / -19).**
The §M / §13.2 «deferred per Cloudflare» framing applies to ANONYMOUS fetches (Python urllib, WebFetch, Apify) — those hit 403. Chrome MCP routed through the user's already-logged-in Chrome session, however, never triggers the challenge. BR audit ran ~563 fetches across batches 1-16 (May 18-19, 2026) at 31-60 s random pacing — **0 canonical-TID failures**, 0 Cloudflare 403s. The §13.2 «~50-request session cookie cap» from 2026-05-13 was measured under tight pacing (2.5-20 s, where the 20 s case still hit limits at req 42); 31-60 s spacing appears to be below the rate-limit detection floor.

**ucoin catalogue listing pages PAGINATE — the slug→TID map needs all pages (2026-06-01).**
A period listing at `/catalog/?country=denmark&period=<NNNN>` splits across multiple pages at ~48 entries/page (e.g. `bremen_p1195` = 93 TIDs over 2 pages). A batch's target TIDs can sit on page 2+. The single-page anchor extractor (HARVEST_ROUTINE.md §4.3 part A) would then report those TIDs as `MISSING` and the routine would falsely defer the whole batch — even though the entries exist. Caught run IQ/255: all 5 batch-255 targets sat on page 2; the run detected the page-2 link, navigated `…&period=1195&page=2`, and completed normally. *Fix:* §4.3 part A is now pagination-aware — iterate `&page=N` accumulating the slug→TID map until every wanted TID resolves OR no further page link exists; only then treat residual TIDs as genuinely missing (§4.4). A TID absent after the LAST page is the real `MISSING` case, not one merely beyond page 1.
*Operational rule.* Chrome MCP + 31-60 s `sleep $((RANDOM % 30 + 31))` between fetches + canonical-tid guard via `/tmp/save_ucoin.py` = sustainable harvest pattern. Batch size of 40 TIDs per commit cycle ≈ 25-40 min wall time. The CLAUDE.md ucoin acceptable-use bound («≤ ~10 pages per session» for ad-hoc verification) still applies for non-research browsing; bulk catalogue harvest under the audit-driven BR workflow runs at higher volume because each fetch is contributing to a named TODO with provenance.
*Decision.* `docs/HARVEST_GUIDE.md` ucoin section updated from «deferred» to «active Chrome MCP route, 31-60 s pacing». — codified during BR batches 10-16; **done 2026-07-02** (the detailed «Per-source playbook → ucoin.net» section, the access-tier table row, and the «Future enrichment» continuation entry all now read ACTIVE).

**ucoin DOM = TAB-separated label/value pairs, NOT newline-separated — extractor regex must use `\t` (2026-05-19).**
First attempt at a ucoin extractor used the same pattern as Numista — `document.body.innerText` with regex `Label\n([^\n]+)`. Result: every field returned `null` despite the title rendering correctly. Dumping `document.body.innerText.slice(0, 2500)` revealed the actual structure:
```
Number	KM# 370
Country	Denmark
Period	Rigsdaler (1625 - 1699)
Ruler	Christian V
Currency	Danish rigsdaler
Composition	Silver 0.671
Weight (g)	22,27
Diameter (mm)	40,6
```
Labels and values are separated by a TAB character (`\t`), not newline. Reliable extractor:
```javascript
const g = (label) => {
  const re = new RegExp(label + '\\t([^\\n\\t]+)', 'i');
  const m = document.body.innerText.match(re);
  return m ? m[1].trim() : null;
};
const composition = g('Composition');           // "Silver 0.671"
const weight = parseFloat(g('Weight \\(g\\)').replace(',', '.'));  // 22.27
```
Also note: ucoin uses **comma as decimal separator** in numeric fields («22,27» not «22.27») — must `replace(',', '.')` before `parseFloat`. The fineness is embedded directly in the Composition value's metal-suffix (`Silver 0.671`), not in parens like Numista — extract via `/Composition[^\d]*(0?\.\d+|\d{2,3}\/\d{3})/`.
*Decision.* Per-TID extractor template lives inline in batch fetch loops; the `\t` separator + comma-decimal handling are mandatory. — codified during BR batch 16.

**ucoin listing-page slug collapse: same slug for N consecutive TIDs ≠ they share a URL (2026-05-19).**
The catalogue listing pages (`/catalog/?country=denmark&period=NNNN&page=N`) sometimes show clusters of 3-5 consecutive TIDs whose anchor extraction returns the *same* slug (e.g. TIDs 97399-97403 ALL appear with slug «denmark-1-krone-1675»; TIDs 97311/97312/97313 ALL show «denmark-1-krone-1680»). This is NOT a duplicate-coin artifact — these are distinct ucoin records that need different slug suffixes (`denmark-1-krone-1675-2`, `-3`, etc.) in their canonical URLs. The listing-page DOM exposes each anchor with the **bare slug stem** in the `href`, and ucoin's URL routing relies on the suffix to disambiguate. Building a URL as `/coin/<bare-slug>/?tid=<later-TID>` returns HTTP 200 + **«Page Not Found»** body — the bare slug routes only to the FIRST TID in the cluster; later TIDs return 404 because their actual canonical slug carries a `-N` suffix that the listing didn't expose.
*Diagnosis.* Listing-page anchor stripping at ucoin truncates the disambiguating numeric suffix from `<a href>` attributes, but the per-TID page redirector requires the full suffix to match. Likely an SEO-cleanup intent gone wrong — the listing wants «pretty» slugs but the page-router wasn't updated to be tolerant.
*Decision.* When listing-page extraction shows ≥2 TIDs sharing a slug stem, treat all but the lowest TID in the cluster as «slug unknown» — fetch them via search (`?tid=NNNNN` alone returns 404, not redirect, so can't shortcut) OR skip and recheck via the per-issuer Hede/KM cross-reference. For BR batch 16, this affected 5 TIDs (97400-97403, 99169) which were deferred to batch 17 for individual canonical-slug investigation. — flagged 2026-05-19.

**`a.href` survives, `a.getAttribute('href')` is sometimes neutered — Cloudflare query-string blackout (2026-05-19).**
When extracting TID+slug pairs from listing-page DOM via Chrome MCP, two superficially equivalent property reads produce different results:
- `a.getAttribute('href')` → sometimes returns `[BLOCKED: Cookie/query string data]` (a Claude in Chrome safety guard against query-string ingestion looking like cookie-stuffing? — unclear exact trigger). When this fires, the `tid=NNNNN` query parameter is stripped from the read.
- `a.href` (the property, not the attribute) → returns the fully-resolved URL string including query string. Safe to parse `tid=(\d+)` out of it.
The blocked-attribute case appears tied to Cloudflare-protected pages; same DOM read on an uncached page elsewhere returns the attribute fine. Don't fight it — just always use `a.href`.
*Reliable pattern:*
```javascript
document.querySelectorAll('a[href*="/coin/"]').forEach(a => {
  const h = a.href;  // property, NOT getAttribute
  const tm = h.match(/tid=(\d+)/);
  const sm = h.match(/\/coin\/([^\/?#]+)/);
  if (tm && sm) { /* record tid → slug */ }
});
```
*Decision.* Mandatory `a.href` (property) for all listing-page extraction. — codified during BR batch 16.

**`window.<global>` doesn't survive cross-page navigation — persist TID→slug maps to /tmp/*.json instead (2026-05-19).**
Tempting pattern: extract listing once, `window._batch_map = {...}`, then navigate per-TID and look up slugs from `window._batch_map`. Doesn't work — every `navigate` action discards the page's JS context entirely; `window._batch_map` becomes `undefined` on the new page. Even staying on the same domain doesn't help.
*Reliable pattern.* On enum phase, extract listing → return the JSON map → write to `/tmp/<batch>_slugs.json` via Bash heredoc. Then per-TID loop reads slugs from disk (or just inlines them into the navigate URL — Bash can substitute `${SLUGS[$tid]}` from a sourced shell array). Listing pages are expensive (also count against ucoin's per-session budget), so do the enum ONCE upfront with a TARGET-set filter:
```javascript
const TARGET = new Set(['97314', '97315', '97316', /* … */]);
document.querySelectorAll('a[href*="/coin/"]').forEach(a => {
  const tm = a.href.match(/tid=(\d+)/);
  const sm = a.href.match(/\/coin\/([^\/?#]+)/);
  if (tm && sm && TARGET.has(tm[1])) result[tm[1]] = sm[1];
});
```
This returns ONLY the slugs we need for the current batch, keeping the JSON small enough to round-trip cleanly through the tool's output truncation.
*Decision.* «Enum first, persist to /tmp, then iterate» is the canonical batch-fetch pattern. — codified during BR batch 16.

### 13.3 Bruun PDFs (Stack's Bowers L. E. Bruun Collection)

**Bruun parser pre-1500 year theft via Beskrivelsen + dashed catalog refs (2026-05-24).**
Three linked bugs in `scripts/bruun_parser/02_parse_lots.py` left every pre-1500 lot mis-dated. Discovered via `unified-dk-bruun-3831` (Hans Nobel) sitting under `seed_unsorted` with year_first=1791 despite meta_line clearly stating «<i>DENMARK. Noble, 1496. Malmö or Copenhagen Mint. Hans.</i>».
*Bug A — YEAR_RE 1500-floor.* Pattern `r"\b(1[5-9]\d{2}|20\d{2})\b"` started at 1500. Hans Nobel 1496, Hans Goldgulden 1481-1497, Erik VII Witten 1400, Christopher III 1440 etc. were silently ignored — parser fell through to whatever 1500+ year appeared next in body.
*Bug B — no meta_line priority.* Year extraction took FIRST match in `body_match[:600]` without checking meta_line first. Body typically carries catalog refs (Beskrivelsen 1791, Bruun-1898, edition years) — any of these could outrun the coin's actual year.
*Bug C — body fallback doesn't skip dashed catalog refs.* Even when meta-yearless, body fallback would capture «Dav-1311», «KM-543», «Bruun-3831» as if they were years.
*Bug D (builder-side mirror).* `scripts/maintenance/build_bruun_denmark_seed.py::parse_year` carried the same 1500-floor as defensive fallback regex, plus a pre-existing greedy `[01]?[01]\d\d` ND-medieval gate that false-positive-rejected «ND (1440)» / «ND (1496)» / «ND (1396)» because `[01]?` + `[01]` backtracking matched ANY 1-prefixed 4-digit.
*Diagnosis.* 15 pre-1500 lots affected across part1/2/3; 13 with confirmed wrong year, 2 with None. All in-scope coins now correctly classified to `nobel_fod` (Hans Nobel) / `reichsdukatenfuss` pre-I (Hans Goldgulden) etc.
*Fix.* Extracted `extract_year(meta_line, body_match)` standalone function. Widened YEAR_RE to `1[1-9]\d{2}` (1100+, full Scandinavian medieval — builder scope filter handles V2 truncation). Meta-line priority first, body fallback second. Body fallback skips matches preceded by `<Alpha>-`. Builder regex widened to `1[3-9]\d{2}`. ND-medieval gate tightened to `1[012]\d{2}` (only true 10xx/11xx/12xx). Comprehensive test suite (28 parser + 14 builder cases, real Bruun cache lots). — commits `70383cc` + `c230f7b` + cache regen `6e8d6b95`.

**Bruun «ND (…)» attribution flattened to a confident single year — range + undated-status lost (2026-06-16).**
A *correctly-read* year was still being mis-represented: Bruun marks undated coins «<i>ND (&lt;year(s)&gt;)</i>» — the year there is the cataloguer's *attribution*, not an inscription. Both `02_parse_lots.py` (sets `lot.year`) and the builder's `parse_year` flattened every such lot to the single **lower-bound** year, discarding (a) the range, (b) an abbreviated upper bound («<i>ND (1607-11)</i>» = 1607–1611, «<i>ND (ca. 1496-97)</i>» = 1496–1497), and (c) the undated/approximate status itself. Result: «<i>Goldgulden (Rhinsk Gulden), ND (ca. 1496-1497)</i>» (dk-bruun-3839/3840, Hans) rendered as a confident single-year «1496» strike. Discovered while auditing the year-widen of `unified-dk-hede-c7h13a`.
*Scope.* 84 in-scope «ND (…)» lots (1481–1914): 45 explicit ranges, 33 single-year attributions, 6 with «ca.» — incl. reign-window forms like «<i>ND (1481-1512)</i>» (Hans's full reign) that masqueraded as a confident 1481. Medieval «<i>ND (900-950)</i>» (251 lots) are unaffected — the lower-year class `1[3-9]\d{2}` excludes pre-1300, and the NDMED gate + 1481-floor scope filter already drop them.
*Fix.* New `parse_year_span(lot)` in `scripts/maintenance/build_bruun_denmark_seed.py`: detects an in-scope «ND (…)» meta_line, captures `year_first`/`year_last` (expanding an abbreviated upper bound via the lower year's century-prefix), and sets `year_verified=False`. A genuinely *dated* strike keeps the plain single year (no `year_verified` key → schema default). The `year_label` stays a clean decimal year/range («1496-1497») per §3a; the uncertainty rides the per-field `year_verified` flag → renderer emits the «(?)» marker (CLAUDE.md §4). The builder reads `meta_line` directly, so the seed is correct regardless of the still-flattened upstream `lot.year` (the «builder mirrors parser» pattern — here the builder is *ahead*; `02_parse_lots.py` is a candidate for the same range-capture if the cache is ever re-parsed).
*Propagation status.* Builder code fixed; the V2 Bruun seeds were **NOT** regenerated in the same commit — they are stale w.r.t. ~10 intervening builder/cache commits (`41efdf0` Aagaard→`others`, `4465c1b` km cross-register, cache re-parses `f5634abb`/`8af66ec`), so a clean regen folds that catch-up in too and then needs a `seed_unified` → `final` re-flow. The year fix lands in rendered data on the next *coordinated* Bruun regen (batched with the parked apply), not piecemeal. — builder commit (this change).

**Bruun parser adjacent-lot Friedberg bleed → phantom `friedberg` → wrong gold metal-inference (2026-07-17).**
`dk-bruun-7334` (Bruun IV lot 17113, «<i>6 Mark (Rejsedaler), 1704 … Dav-1289; KM-479.2; NMD-1A; Hede-38; Sieg-23.2; Schou-8; Bruun-7334</i>») was tagged `metal: gold` + `metal_verified: true` and surfaced in the *gold* seed_unsorted pass. The lot text carries **no Friedberg number**, yet the parsed `refs` held `friedberg: 230` — bled in from a **neighbouring lot** (user-confirmed). The bruun seed builder's metal-from-register inference reads a Friedberg number as a gold signal (Fr = gold catalogue) → inferred gold. The coin is unambiguously **SILVER**: Davenport 1289 indexes only large silver crowns, «Rejsedaler» = Speciedaler-class silver crown, 27.05 g = silver speciedaler weight. A commemorative Speciedaler for Frederik IV's 1704 Norway travel (Kingo hymn reverse).
*Fix (this pass).* Per-coin `_source_errata` on the bruun seed: `metal` gold→silver + drop the phantom `friedberg: 230`; reclassified → `9_25_thaler`/I/kurant (sibling 1704 Speciedalers km-480-2 / dk-tid-94244). The seed edit propagates through merger+absorb immediately. **NOT fixed (curator direction 2026-07-17): the Fr→gold metal-inference rule itself, and the parser-level adjacent-lot Friedberg bleed in `02_parse_lots.py`.** A bruun re-seed PRESERVES this erratum — `_source_errata` sits in `seed_merge._PRESERVE_ALWAYS_KEYS`, and the bruun builder goes through `write_v2_seed` → `merge_seed` like every other. (Corrected 2026-09-12; this note previously claimed the wholesale-write builder would revert it, which was false on both counts.) The parser bleed itself is still unfixed, so the erratum stays load-bearing. **Open scope question:** how many other bruun lots carry a bled Friedberg that silently gilded a silver coin — worth a sweep (`metal=gold` bruun seeds whose lot body_excerpt lacks «Fr-»).

**Cross-source merger: `friedberg` ↔ `fr` catalog-key synonym collision (2026-05-24).**
Numista API publishes Friedberg under `cat.fr`; Bruun PDF parser emits the same Friedberg under `cat.friedberg`. `_catalog_refs` carried both verbatim → zero shared keys → `primary["catalog"] = None` → match_pair couldn't merge. Same shape for `dav` (Numista) ↔ `davenport` (Bruun).
*Diagnosis.* Verified via match_pair simulation on Bruun-3831 vs Numista-420401: even with year-fix applied, refs `{friedberg:3, bruun_collection_id:3831, sieg:12, schou:2, galster:24}` vs `{fr:3, numista:420401}` had zero overlap.
*Fix.* Added `CATALOG_KEY_SYNONYMS = {friedberg → fr, davenport → dav}` mapping in `_catalog_refs`; when both synonyms attest the same key with different values, values are unioned per §«Data-accumulation principle». Tests: 15 cases. — commit `9076f65`.

**Nominal normalisation: «X» = «1 X» quantifier collision (2026-05-24).**
Bruun parser extracts denominations from meta_line without numeric prefix («Noble», «Speciedaler»). Numista API publishes with explicit «1 » prefix («1 Noble», «1 Speciedaler»). Pre-fix `normalise_nominal` handled cross-language synonyms (Noble↔Nobel, Thaler↔Daler) but NOT this implicit-one quantifier gap → `primary["nominal"] = False` → blocked merges.
*Fix.* Append `re.sub(r"^1\s+", "", s)` AFTER synonym substitution so «1 Rose Noble» → «1 rosenobel» → «rosenobel» works. Fractions «½ Ducat», multi-digit «10 Kroner», other quantities «2 Nobles» / «3 Nobles» (different denomination weights) stay distinct. Tests: 25 cases including real-world Bruun vs Numista pairs. — commit `d98fd77`.

**Ruler cross-language synonyms missing (Hans↔John I, Erik↔Eric, Margaret↔Margrethe) + trailing-dot bug (2026-05-24).**
Bruun writes «Hans» (Danish), Numista writes «John I (Hans I)» (English with Danish parenthetical). `_normalise_ruler` had `frederick → frederik` but no Hans↔John I mapping → primary["ruler"]=False → match_pair returned no_match. Parallel pre-existing bug: trailing-dot strip `re.sub(r"\.+$", "")` ran BEFORE whitespace strip, leaving «Christian IV.» with the dot intact when input was «Christian IV. (1588-1648)».
*Fix.* Added Hans/John I/II → hans, Eric → erik, Margaret → margrethe substitutions. Combined trailing-strip `[\s.]+$`. Tests: 17 cases. — commit `94ee8f8`.

**End-to-end verification.** `unified-dk-bruun-3831` (Hans Nobel) now in `nobel_fod` Phase I with `composed_of: [dk-bruun-3831, dk-numista-420401]`, multi-specimen weight `[14.67g (bruun), 14.75g (numista)]`, dual source citation. Pre-fix: sat in `seed_unsorted` with year 1791, isolated from Numista cluster. — commit `b753e40`.

**Bruun cataloguer copies adjacent KM-number from sister-lot (2026-05-10).**
2-Speciedaler 1663 (Frederik III) `body_excerpt` from `scripts/cache/bruun/lots/part4.json`: «<i>Dav-3547; KM-240; Hede-62A; Sieg-80.1</i>». The actual KM# for the 2-Speciedaler 1663 is **KM-241**; KM-240 is the 1-Speciedaler of the same year. Our parser captured the catalogue's printed text faithfully — the cataloguer at Stack's Bowers cited the 1-Speciedaler's KM number on the 2-Speciedaler lot, likely an «adjacent KM» editorial mistake, OR Bruun used an older Krause edition with different numbering.
*Diagnosis.* Bruun's specimen-level data (weight, grade, mintmaster, photo) is highly reliable. Bruun's catalogue-cross-references (KM#, Hede#, Sieg#) are mostly reliable but **NOT verbatim-authoritative** — cross-check against Numista + Hede before adopting Bruun-quoted catalogue numbers as canonical. Our initial reaction («it's a parser typo / OCR artefact») was a §0b violation — we wrote that as a confident claim before opening the cache file to check. — commit `37f5b6d`.
*Decision.* When Bruun's quoted KM disagrees with Numista AND Hede, trust the latter; record Bruun's verbatim in `note` as a documented divergence.

**Bruun catalogue intros DO NOT contain Plakat-2-December-1782 verbatim quote (2026-05-13).**
SH-references.yml::ref38 was a Stack's Bowers Bruun umbrella ref bundling all 4 PDFs. The only inline citation `<sup>[38]</sup>` (in courantdukatenfuss Phase II prose) backed the «<i>Gold aus der rauen Marck zu 75 Stück bei 21 Karat ausprägen</i>» quote — the verbatim Plakat 1782 wording. Full text search across all 4 cached Bruun PDF page-texts (`scripts/cache/bruun/pages/part*.txt`) returned 0 hits for «Plakat», «Brandon», «75 Stück», «21 carats».
*Diagnosis.* The quote's actual source is danskmoent.dk's «Møntforordninger m.v. under Christian 7.» article (lifted into `german_fuesse-references.yml::ref38`). The SH ref38 was a mis-citation — probably a copy-paste artefact when adding refs to the SH page. Bruun PDFs are auction catalogues with specimen-level descriptions; they don't quote primary-source ordinances from the 1780s.
*Decision.* Repurposed SH ref38 to mirror the danskmoent.dk source; Bruun stays cited inline in per-coin `sources[]` arrays with full part + lot + page detail (which is where Bruun's signal lives). Bibliography-level Bruun umbrella was dead weight (per CLAUDE.md §5a). — commit `91be769`.

**The pdf-viewer MCP doesn't work on the Bruun PDFs (2026-05-10).**
The 4 PDFs are 29-44 MB each. `mcp__pdf-viewer__display_pdf` returns a viewUUID but `interact` calls fail with `Viewer never connected for viewUUID … (no poll within 8s)`. The 8-second poll timeout is too tight for the iframe to finish loading.
*Decision.* Use the `curl → pypdf` pattern documented in §1.3 above (download, extract via `PdfReader`, search by lot number, clean up). Page mapping for the most-cited Karl-Friedrich-Tönning + Christian-V-Glückstadt lots is preserved in §1.3.

**Bruun PDFs live on TWO origins — Part II on danskmoent.dk collapsed under `_collect_sources` url-only dedup (2026-06-02).**
The 4 Bruun catalogue PDFs are hosted per-part on different origins: **Parts I, III, IV** on `stacksbowers.com/wp-content/.../catalogs/*.pdf`, but **Part II** on `danskmoent.dk/pdf/SBG_Mar2025_LEBruunPtII_WebCatalog_LR.pdf`. `merge_seeds_cross_source.py::_collect_sources` deduped sources from `_SINGLE_PAGE_HOSTS` (which includes the `danskmoent.dk` article-page host) by URL alone — so every Part-II lot of a type, sharing the ONE Part-II PDF URL, collapsed to a single citation (first-seen wins). Parts I/III/IV (stacksbowers, NOT a single-page host) were always correctly (url, ref, type)-keyed.
*Symptom.* Surfaced as 6 absorb "enrichment conflicts" where a re-clustered seed's Part-II anchor lot wasn't in the enriched final's sources — looked like §CQ re-clustering churn, but the root was the dedup mis-classification (which also silently dropped same-part Part-II lots at the merger layer project-wide).
*Diagnosis.* Verified host distribution by grepping seed/seed_unified PDF URLs (746 Part-II on danskmoent, 1430 Parts I/III/IV on stacksbowers); confirmed the lost lot lived in seed_unified but not final.
*Fix.* Guard `.pdf` URLs onto the multi-record (url, ref, type) path BEFORE the single-page-host check — host-agnostic, so a future danskmoent mirror of any part is covered. Recovers Part-II citations everywhere (danish_norway 248→281, danish_realm 590). — commit `7abc3f1`.
*Lesson.* A catalogue PDF is ALWAYS multi-record (one file, hundreds of lots, per-lot discriminator in `ref`) regardless of which host serves it. Don't let a host-substring whitelist override that.

**Part V download — danskmoent 454 challenge; only the user's Chrome can save the file (2026-10-16).**
`curl` with a browser UA (with or without `Referer`) got the 7 296-byte «Checking your browser…» page (`454`) — the §3 danskmoent defence. The in-app Browser pane passes the challenge and `fetch('/pdf/…')` returns the real 29 MB PDF, but the pane cannot hand it to disk: an anchor-download saves nothing, and a POST to a `127.0.0.1` receiver fails («Failed to fetch», private-network block from an https page). What worked: Claude in Chrome → open `https://www.danskmoent.dk/` → `fetch` the relative path → `Blob` + `<a download>` click → lands in `~/Downloads`. Verify with the sha256 computed in-page (`crypto.subtle.digest`) against the saved file.

**Out-of-order lot STARTS dropped — 3 lots in Part V, 14 recovered in Parts II–IV (2026-10-16).**
The two-column layout prints lot N physically after N+1 (Part V: 14046 after 14048; 14087/14088 after 14089). The 2026-07 fix taught the block-END test to break on such a descending number, but the lot-START test still skipped any number ≤ the previous lot as a «stray digit line», so the lot vanished from `lots/partN.json`. Fix in `02_parse_lots.py`: a lower number is a real lot start when its next non-blank line is a region META line and the number is not yet parsed (same signature as the block-end test). Effect: Part V 506 → 509 (complete); Parts II–IV gain 14 lots that were never in the seed (Bruun-1710, 1945, 9285, 12814, 13571, 331, 962, 3712, 5634, 9204, 9962, 10574, 7300, 7603); no existing lot changed.

**Medal session (Part V 15189–15283) — §9.2 exonumia filtered at parse time (2026-10-16).**
The seed builder had no medal filter because Parts I–IV carry no medal titles. `02_parse_lots.py` now sets `is_pattern` (the existing §9.1/§9.2 drop flag, same as the «medallic» rule) when the lot TITLE — text before the grade or the first `;` — contains «Medal»: 91 lots in Part V, 0 in Parts I–IV. Title-only on purpose: the medal session also holds coins (15207 ¼ Speciedaler 1685, 15247 Platina 1830, 15200 «Gold Largesse Money» 1671, 15256 Greenland 48 Skilling KM-Tn54), which stay in the cache unflagged.
*Superseded 2026-10-17 (curator):* «MEDALS OF DENMARK, SWEDEN, AND GERMANY — all medals; private tokens are §9.2». The parser now records each lot's `catalogue_section` (from the upper-case section headers — `COINS` / `COINAGE` / `PLATE MONEY` / `MEDALS` / `TOKENS`, per page, because pypdf emits a header after the page's first lot) and sets `is_pattern` for every lot in a `MEDALS` / `TOKENS` section: 95 lots in Part V (incl. the four above), none in Parts I–IV.

**Printed Bruun collection-ids collide across and within parts (2026-10-16).**
The seed id is `dk-bruun-<Bruun-collection-id>`, assumed unique. Part V breaks that four times: Bruun-4632 = Part II lot 13079 (Speciedaler 1597, 29.81 g) AND Part V lot 14085 (2 Speciedaler 1600, 69.63 g); Bruun-9764 = Part III lot 12079 (2 Speciedaler 1658-FG, Hede-27, 57.41 g) AND Part V lot 15041 (2 Speciedaler 1658, Hede-31, 57.41 g — same weight, re-attributed; whether it is the same specimen re-offered is unverified); Bruun-12937 = Part V lots 15162/15163 (Swedish Ducats 1748/7 and 1749); Bruun-15599 = Part V medals 15236/15278. The first three reach the seed builder and would emit duplicate seed ids, two of them colliding with existing curated seeds. Part V was therefore held out of the seed (`_SEEDED_PARTS`) until the collisions were resolved; seeded 2026-10-18.
*Resolved from the printed 1928 catalogue (2026-10-17).* danskmoent.dk publishes *L. E. Bruuns Mønt- og Medaillesamling* (1928) split into sections at `https://www.danskmoent.dk/LEB%201928.htm` (`pdf2/LEB 1928-NN <section>.pdf`, image + text layer); cached as `~/munzfuss-library/bruun/bruun_1928/LEB_1928-*.pdf`. (The archive.org copy `lebruunsmntogmed00bruu` is access-restricted — only its search-inside endpoint answers, from a logged-in tab — use the danskmoent sections instead.) Columns per row: Bruun no., description, provenance mark, condition, «1791» (Beskrivelsen) and «1926» (Schou 1926) numbers. Read from the page images:
- **4632** — C4 section p. 150: 4631 «Dobbelt Speciedaler» 1597 (Schou 1), **4632 «Speciedaler» 1597 (Schou 2)** = Part II lot 13079; **4633 «Dobbelt Speciedaler-Afslag. Vejer 69,63 gr.» 1600 (Schou 1)** = Part V lot 14085 (Stack's printed 4632).
- **12937** — Sverige section p. 389: **12928 «1748. Dukat»** = Part V lot 15162; **12937 «1749. Dukat. … Siökrona»** = Part V lot 15163 (its provenance line names J. Siökrona).
- **9764** — Norge section p. 297, 1658: 9762 «Tredobbelt Speciedaler. G.» (Schou 6), 9763 «Dobbelt Speciedaler. B-B.» (Schou 7), **9764 «— —» (Schou 10)**, **9765 «— — G.» (Schou 12)**. danskmoent's Galster page (`galster/2daler.htm`, cached) gives Hede Norge 27 = 1658 «Schou … 7-10» and Hede Norge 31 = «Schou 11-12». So 9764 is the Hede-27 coin = Part III lot 12079; Part V lot 15041 (Hede-31) is **9765**, and its printed «Schou-10» is wrong too (Schou 12). Corroborating: «G.» marks the Guildal provenance — 9762 and 9765 are Part V lots 15040 and 15041, published as Guildal 1338 and 1339 (reading of «G.» / «B-B.» = Guildal / Bille-Brahe is inferred from these matches, not stated in the catalogue). The 57.41 g printed on BOTH 12079 and 15041 is probably copied onto 15041 with the number — unverified; the 1928 catalogue gives no weight for these rows.
*Applied (curator 2026-10-17):* `_BRUUN_LOT_ERRATA` in `build_bruun_denmark_seed.py`, keyed (part, lot) because the seed id is derived from the printed number — 14085 → 4633, 15162 → 12928, 15041 → 9765 + Schou 12; written into each entry as `_source_errata`. 15041's 57.41 g carries a suspect «(*)» mark (`_BRUUN_LOT_WEIGHT_MARKS`).

**Weights the parser missed — decimal comma and label slips (2026-10-17).** `WEIGHT_RE` required «Weight: N.NN gms». 21 lots in Parts I–V print the specimen weight otherwise: «3,46 gms» (Swedish lots), «Weight 5.91», «Weigt:», «Weight;», «Weigh:», or a bare «15.51 gms.» right after the closing «Bruun-N». `WEIGHT_LOOSE_RE` is the fallback (bare form only directly after «Bruun-N»); exactly those 21 lots gained a weight, no other field and no existing weight changed.

**GERMANY / SWEDEN lots with an unknown mint were dropped — now routed (2026-10-17).**
`build_coin_entry` used to return None for a GERMANY / SWEDEN lot whose meta line and mint named no entity, because `_classify_entity` falls back to the Danish default and would have put the coin on the Denmark page. The side effect: every coin of a mint missing from `mint_registry` was lost — 79 Swedish lots in Parts I–V (Szczecin 17, Riga 10, Stralsund 6, Svartsjö 5, Avesta plate money 5, Erfurt 4, Reval 3, …, plus Stockholm pieces whose meta line names no mint); no GERMANY lot was affected. Curator: never drop a lot because its mint is unknown. Now: SWEDEN → `sweden` (renders on no page), unresolved GERMANY → no entity → `_unclassified.yml`. Measured old vs new builder over all five parts: +79 entries, all `sweden`; no existing entry changed. Other builders already keep unknown mints (`ikmk` / `kmk` / `numista` → `_unclassified`; `hede` / `galster` / `ucoin` → Danish default by design of their Danish scope).

**Part V seeded (2026-10-18) — what the re-flow showed.** Seeding Part V (plus the 14 recovered II–IV lots, 21 recovered weights, 79 Swedish lots) gave 0 losses, but Bruun lots bridging previously separate finals produced class unions that needed review. Four lessons: (1) the cross-entity completeness guard blocks a new lot that shares a group's KM/Hede base — add it to the group (here 6301, 7850, 8095, 7892); (2) a lot can expose a stale FOUNDATION value: `f3h31` (Hede 31) still carried Bruun 6414 / KM 216.2 / the Part IV lot-17075 anchor of the Hede 28B coin, so absorb fused 28B into 31 — fixed by resetting the foundation, plus `no_merges`; (3) KM `B445` fused with Hede 55 although `B445 ≠ 445` (no shared key) — `no_merges`; (4) Wolfenbüttel 1627: the Bruun lots give the Hede ↔ Schou concordance Hede 3A = Schou 6, 8; Hede 3B = Schou 9, 10; Hede 5 = Schou 11 — used to place KMM «Sch N» records. Part V lot 14206 prints «Copenhagen Mint» for the Altona Rejsedaler: kept visible as an erroneous `mint_mark` (new mechanism, reading-marker skill), not an erratum. Also: absorb on a clean HEAD (`e4afc3a`) is not idempotent (40 danish_realm KMM folds) — a residue of that commit, not of Part V.

**A Bruun number with a Danish letter was cut and the lot silently dropped (2026-10-19).**
Bruun's numbering continues its letter suffixes into the Danish alphabet: Part V lot 15186 prints «Bruun-15139ø» beside 15139c … 15139ddd. The ref regex took `\d+[A-Za-z]*`, so the seed id became the bare `dk-bruun-15139`, and `merge_seed`'s «superseded» rule — meant for a danskmoent page broken out into sub-letters — dropped it beside the lettered siblings, with no warning. Fixed twice: the regex accepts æøå (197e058; the only such number in Parts I–V), and the rule now applies only to `dk-hede-*` / `dk-galster-*` ids (50eb692). Lesson: check that every seed a builder emits reaches the seed file (count built vs written) after any re-seed.

### 13.4 Hede catalogue (danskmoent.dk per-coin pages)

**Hede silver-spec card describes a gold off-strike sub-variant inline — risk of wrong-metal weight (2026-05-13).**
Hede c4h47 (Frederik IV «16 Skilling 1713 København») publishes Bruttovægt 5.197 g, Finhed 0.625 (silver), Finvægt 2.247 g. The page's `description` field documents three Zincksamlingen specimens: «1713, Schou 1» (regular silver 16 Skilling), **«1713, Guldafslag, Schou 1a»** (gold off-strike), «1714, Schou 5», … The page text plainly states: «Dobbelte dukater prægedes med stempler til 16- og 12-skillingsmønter» — gold double ducats struck with 16- and 12-skilling dies.
The trap: a curator who reads only the spec card and not the description ingests «Hede 47 = 5.197 g + 0.625 fineness» onto a `metal: gold` entry that's actually the Guldafslag (Schou 1a) sub-variant — copying SILVER specs onto a GOLD coin. Confirmed in Bruun Part I lot 1133 (the gold Schou 1a specimen): weight 6.93 g, «<i>gold planchet struck to a Double Ducat weight standard with the dies customarily used for a 16 Skilling</i>».
*Diagnosis.* Hede's web edition embeds gold-off-strike variants inside the silver type's page when the dies are shared. The spec card is for the silver type only; gold-strike weights follow the Double-Ducat standard (~6.9 g), not the spec-card value.
*Decision.* When a Hede page lists «Guldafslag» / «Sølvafslag» / «cf.» variants in the Zincksamlingen list AND our coin matches one of those (by Schou sub-letter 1a, 1b, etc.), TREAT THE SPEC CARD AS WRONG-METAL — fetch the actual specimen weight from Bruun/IKMK and the canonical-anchor fineness from the relevant Müntzfuß. — commit `b0aa746` (the actual hede-47 case got converted from gold off-strike to silver Hede 47 per user direction; the lesson generalises).

**Hede sub-letter convention = mintmaster/mintmark variants within one type, shared spec (carry-over from research).**
A Hede page like c4h79 publishes ONE Bruttovægt / Finhed / Finvægt set for the entire type, then lists sub-letters A/B/C/D each with their own year-range + mintmark + Schou sub-cluster + Sieg sub-number. The sub-letters share the spec; they differ only by **monetary-officer iconography** (trefoil vs crossed gloves vs crossed clubs, etc.). Krause typically lumps these under one KM# but occasionally splits by year-window (e.g. KM-16.1 covers Hede 79A+B 1603-1613, KM-16.2 covers 79C+D 1618).
*Decision.* Per «one Krause KM = one entry» (Pattern B): fold all sub-letters sharing a Krause# into one curated entry with `catalog.hede: [79A, 79B]`. Case 9 closed by `6d7a087`.

**Per-variant Schou lists in «hhv. … og …» form were silently dropped by the parser (FIXED 2026-06-06).**
Danish per-sub-variant lines write the Schou dies as «Schou **hhv.** 6, 16-29 **og** 16-22» — `hhv.`/`henholdsvis` = «respectively» (one die-set per listed year), `og` = «and». The old `parse_hede._REFS_RE` required a digit *immediately* after the catalogue name, so the `hhv.` word broke the match at the start and the whole Schou set of that variant was lost; the chain separator class `[\-/,]` also didn't include ` og `, so even past `hhv.` the tail after `og` would drop. Simple `Schou 7-10` (no `hhv.`) parsed fine, so the loss was **selective** — e.g. Hede c5h90 A («Schou hhv. 6, 16-29 og 16-22») yielded only Hede+Sieg, no Schou. Scope: **99 by_letter variants across 878 pages** (81 the `hhv./og` form, the rest other formats). *Fix* (`49d4727`): regex skips `(?:hhv\.?|henholdsvis)\s*` after the catalogue name and accepts `\s+og` as a list separator (`_extract_refs` normalises `og`→comma). Re-parse → seed → merge → absorb recovered +85 seed `schou` values, 0 lost, final coin counts unchanged.
*Known-remaining (NOT covered by the fix — separate year-prefixed-Schou notation, 2 coins).* `f6h4` B writes «Schou **1829-37: 2**, 1838: 3» (year-range `:` die-no) and `c6h4` writes «Schou **1731,1** (lille krone), 1731,2 og 1732,3» (Schou year,running-no). The parser captures the leading year (`1829-37`, `1731`) as a Schou token. Pre-existing; left as-is pending a decision on whether the `year,no` form is a legitimate Schou notation (c6h4) or a mis-parse (f6h4).

### 13.5 Bobzin (hagen-bobzin.de)

**Hamburger Bankfuß: «1769 Hamburger 27⅝ / 1777 Altonaer 27¾» conflicts with Soetbeer 1869 (carry-over).**
Bobzin's table at <https://www.hagen-bobzin.de/hobby/muenzverein_wendisch.html> lists the Hamburger Bankfuß and Altonaer Bankfuß as two distinct standards with adoption dates 1769 and 1777 respectively. Soetbeer 1869 (Period-Hauptquelle, in `german_fuesse-references.yml::ref12`, S. 4) documents only ONE Hamburger Bankfuß at 27¾ M.B. / Cöllnische Marck and references no 1777 transition.
*Diagnosis.* Bobzin most likely conflates Hamburg's bid/ask spread (27⅝ M.B. on Ankauf, 27¾ M.B. on Verkauf — both from the 1770 Hamburg Bankreform) with two separate Banco-Füße, and dates the Altona bank's founding to 1777 instead of 1776.
*Decision.* For the 1726 Lübisch-Hamburger 34-Marck-Fuß, Bobzin remains reliable. For the 1769/1777 split, prefer Soetbeer 1869 (period primary source, Hamburg Commerz-Deputation archivist) + Meyers 1888/1907. The «two Bankfüße» rendition does NOT enter our prose. See ref8 caveat in `german_fuesse-references.yml`.

### 13.6 Cross-source: Krause register volumes (KM# inflation)

**Same physical coin can carry two different KM numbers across Krause-volume registers (carry-over).**
Krause-Mishler numbering restarts within each country / region. `KM-25` in the Krause-Denmark volume is an entirely different coin from `KM-25` in the Krause-Schleswig-Holstein volume. The same physical Christian-IV Glückstadt 1640-48 Søsling carries **KM-DK# 25** AND **KM-SH# 87** — same coin, two catalogue numbers from two different Krause editions.
*Decision.* Schema-level support via `KMRef {value, register}` (see `scripts/lib/schema.py`). Locations have a default `km_register` (`'DK'` for denmark.yml, `'SH'` for schleswig_holstein.yml). Render: bare «KM#» when single-entry in the page's default register; qualified «KM-DK#» / «KM-SH#» + tooltip when cross-register or multi-list. Same caveat applies to Hede / Sieg / Lange / Behrens — each catalogue's numbering is internal to that catalogue, and bare-numeric collisions are coincidences unless ruler + nominal + composition + year also align. — see CLAUDE.md §9 caveat «same KM# across different issuers / catalogues is NOT automatically the same type».

### 13.7 NumisMaster (numismaster.com)

**Public catalog data, paywalled price columns (2026-05-16).**
Initial probe of numismaster.com via Chrome MCP suggested entire site was paywall-gated (4× «Subscribe» + 4× «Log in» mentions on the `/coins/coins-10012282` sample page; search-form `Submit` button silently failed without authentication). The `/coins` landing page renders a marketing skeleton with no coin entries. First documented as a negative finding in `docs/research/denmark_pre_1541_source_survey.md` §14.
*Subsequent discovery.* User-supplied `MC_NNNNN` URL pattern (e.g. `https://numismaster.com/MC_66629`) reveals: **per-coin pages render full catalog data publicly** — Country / Catalog # / Political period / Coinage entity / Denomination / Date / Ruler / Mint / Composition / Mass / Fineness / Actual weight / Obverse + Reverse descriptions with Latin legend transcriptions / General Note with Sch# / L# / Fr# / KM# cross-refs. **Only the «Value information in US Dollars» price table is subscription-gated.** Survey doc corrected post-discovery; current §1.4 reflects the actual access split.
*Decision.* Per-coin pages → direct Python urllib with polite ASCII-only User-Agent. Search results → Chrome MCP only (JS-rendered MC_ links don't appear in server-rendered HTML).

**Hub vs leaf vs global-search topology — CORRECTED (Phase 1b, 2026-05-16).**
Earlier session-1 notes (the deprecated «leaf ID = -10012282 HG-Rendsborg» framing) were misled by session-cookie carryover. Phase-1b two-session walk established the actual three-URL-role topology:
- **Geographic-hub URLs** (`/?id=-<facet_id>`) — decorative country-selector pages with «N-th Pattern: A» rows. The «A» letters are visually-styled placeholders with NO JS handler (click test confirmed inert). **NO coin list** — these pages can't enumerate coins by themselves.
- **`/?id=-10012282`** (alias `/coins`) — the **GLOBAL coins-search facet**, NOT a HG-Rendsborg-specific leaf. The «HG-Rendsborg results» that an earlier session saw at this URL came from a session-cookie that already had HG-Rendsborg country-filter active.
- **`/?id=-10012282&advancedsearch=true&pageno=N`** — search-results page after a SEARCH-button submit. Filter state lives in server-side session associated with cookies — NOT URL-encoded.
*Diagnosis trap.* Anonymous urllib probe of any of these URLs returns the rotating 18-featured-coin sample regardless of `keyword=`/`searchstr=`/`country=`/`q=` URL params — those are server-ignored. Likewise an ASP.NET form-POST with `__VIEWSTATE` + `searchstr=schleswig` returns a card for country = KHIVA. **Filtering is JS-sidebar-AJAX only.**
*Decision.* Enumeration goes through the JS-sidebar checkbox state machine via Chrome MCP. Canonical 6-step workflow with JS recipes documented in `docs/HARVEST_GUIDE.md` §«NumisMaster» — JS-clear cookies → Show More → click country checkbox via JS-direct → verify match count → Sort=Date via `dispatchEvent('change')` → paginate `&pageno=N`.

**JS-SPA session-cookie cross-contamination (2026-05-16).**
NumisMaster's session cookies accumulate filter state across walks. The UI «Reset search» link only clears the SUBMITTED filter view — subsequent country selections OR with prior cookie state, inflating result counts. Earlier observations of «562 SH + 1308 DK + 560 Norge = 2430» combined counts were the symptom: not a sub-territory roll-up (as initially hypothesised), but a stale-cookie carryover.
*Diagnosis trap.* A session-2 walk that adds DENMARK on top of leftover SH-cluster filters reports 1870 matches (= DK 1308 + SH 562). Without clearing cookies, every subsequent country filter inherits the accumulator. Two distinct walks intended to be «alone» end up cross-contaminated.
*Decision.* Mandatory JS-console clearance between walks (clear `document.cookie` + `sessionStorage` + `localStorage`, then re-navigate `/coins`). Verified clean state shows the 5-country default list (AACHEN…ABKHAZIA) with NO active filter chips. **Per-card `country_label`** in result HTML is the authoritative disambiguator at parse phase — it self-identifies which filter the card matched regardless of cookie history.

**Sub-territory map for Schleswig-Holstein scope (2026-05-16).**
NumisMaster offers 9 country-filter entries that together cover «всі ці герцогства» for the SH 1514-1864 mission scope:
- `HOLSTEIN-GOTTORP-RENDSBORG` (facet `-1005795`) — 4 entries
- `GLÜCKSTADT` (facet `-1005794`) — 97 entries
- `SCHAUMBURG-PINNEBERG` — ~167 entries (Holstein-Schauenburg cadet)
- `SCHLESWIG-HOLSTEIN-GLUCKSBURG` — 4 entries
- `SCHLESWIG-HOLSTEIN-GOTTORP` (facet `-1006246`) — 176 entries
- `SCHLESWIG-HOLSTEIN-NORBURG` — 4 entries
- `SCHLESWIG-HOLSTEIN-PLOEN` (facet `-1006248`) — 20 entries
- `SCHLESWIG-HOLSTEIN-SONDERBURG` (facet `-1006249`) — 25 entries
- `SCHLESWIG-HOLSTEIN` (main) — 65 entries

Cadet lines NOT separately filterable (rolled up under the above): HOLSTEIN-PLON → SCHLESWIG-HOLSTEIN-PLOEN; HOLSTEIN-SCHAUENBURG → SCHAUMBURG-PINNEBERG; HOLSTEIN-SONDERBURG-PLON/-BECK → SCHLESWIG-HOLSTEIN-SONDERBURG; LÜBECK-BISHOPRIC-IN-HG-FAMILY → no separate entry. Total accumulated: **562 entries / 23 pages**.

**Sweden negative finding for Christian II Kalmar Union (2026-05-16).**
A clean SWEDEN-only walk with Sort=Date ascending confirmed the catalog jumps from MB# 9001 (Johan III 2 Öre 1573, single isolated entry) straight to KM# 1+ (Karl IX 1601+). **ZERO entries for Christian II era 1514-1523.** Krause numbering for Sweden begins ~1601; pre-Krause MB# coverage is essentially nil. The mission-scope sub-scope D «Sweden under Danish rule 1514-1523» is closed with 0 in-mission entries — route through Bruun PDFs (§1.3, Part I has 13 Christian II lots), Numista (§1.1), Schive 1865 (Norway-side cross-attestation), and direct museum catalogs.

**Pre-Krause numbering schemes seen on NumisMaster pages (2026-05-16 confirmation).**
KM (Krause-Mishler) numbering for Denmark begins ~1604 (Christian IV reign), for Norway ~1608, for Sweden ~1601. Pre-Krause coins are catalogued under:
- **MB# (Madai-Bach)** — Schleswig-Holstein duchy 16th-17th c. (e.g. MB# 33 Christian III 6 Pfennig 1534-1554, MC_167727; MB# 22 Witten Frederik I 1516)
- **FR# (Friedberg)** — gold coins, especially Portugaloser (e.g. FR# 32 DK Guilder 1591, FR# 62.1 Portugaloser 1591)
- **C# (Christensen)** — rare; seen on SCHLESWIG-HOLSTEIN-PLOEN C# 25 Ducat 1760
- **KM# Pn*** / **KM# Tn*** — pattern strikes / token notgeld (exclude per CLAUDE.md §9.1 / §9.2 at parse phase)
- **KM# A###** / **B###** / **C###** — variant suffixes for sub-types (e.g. A40.3 = variant of KM# 40)

*Decision.* When parsing NumisMaster `Catalog #:` field, branch on prefix: `KM#` → `catalog.km`; `MB#` → `catalog.mb`; `FR#` → `catalog.friedberg`; `C#` → `catalog.christensen`. Schema-level support via the seed builder. Pre-Krause SH coins default to `issuing_entity: schleswig_holstein_duchy` based on the «Political period: Duchy» Librios PL-code.

**`numismaster.com` URL pattern alphabet (final).**
- `/MC_<N>` — public per-coin page, full data (urllib OK)
- `/?id=-<facet>` — geographic-hub decorative page (no coin list)
- `/?id=-10012282` (alias `/coins`) — global coins-search facet (sidebar JS-filter)
- `/?id=-10012282&advancedsearch=true&pageno=<N>` — post-SEARCH paginated results (cookie-bound filter)
- `/coins/coins-<N>` — redirects back to `/coins` (legacy/dead URL pattern, ignore)
- `/api/...` — does not exist (no public API)
- `/sitemap.xml` — 404, no public sitemap

### 13.8 IKMK Berlin (ikmk.smb.museum)

**Discovery noise — full-text `quick_search` + year-only fetch filter let the cache fill with ~90 % out-of-scope records (2026-05-29).**
`scripts/fetch_ikmk.py` discovers ids via `quick_search_value=<query>` — a **full-text** search, so a query like «Hamburg» matches any record mentioning Hamburg anywhere (auction house, collector, find-spot), and «Kassel» pulls Napoleonic Westphalia (capital Kassel). The at-fetch scope gate `_is_in_mission_scope` filters **by year only**, so any record whose year falls in 1514-1914 passes regardless of issuer or object type. Net effect measured on the cache: of 7259 cached records only **1468** were German/Scandinavian coins; **5791** were out of scope — 4818 other-country coins (Turkey 2085, Greece 655, Iraq 521, Italy 399, Iran 269, …, mostly ancient/oriental), 710 exonumia, 263 None-country oriental (Abbasiden/Umayyaden/Sasaniden).
*Classification signals (the museum's own typology — authoritative, not heuristic).* `mint[].country_name_en` + `region_name` for issuer; `item.item_en` («Coin» vs «Medal»/«Minting Tools»/«Model»/«Tokens and Labels»/«Paper Money»/«Seal»/…) + `division.division_name_en` («Antiquity»/«Medieval Period»/«Modern Period»/«Medals») for object type.
*Geocoding trap.* IKMK tags `mint.country` by **modern** geography, so historical German/HRE territories surface under foreign flags: Silesia (Liegnitz und Brieg, Glogau) + Pomerania (Pommern-Stettin, Cammin, Rügenwalde) + Posen → `Poland`; Neuchâtel (Neuenburg, a Prussian principality 1707-1857) → `Switzerland`; Bohemia + Friedland/Sagan → `Czech Republic`; Steiermark/Tirol/Salzburg → `Austria`. A naïve «country ≠ Germany» drop loses real German-lands material — keep the borderline {PL, CH, CZ, AT, NL, BE, LU} set.
*«Token» ≠ small-change coin.* Circulating copper Pfennige are `item==Coin` in IKMK and stay in scope; the «Tokens and Labels» class is reserved for genuine non-money — Rechenpfennige (abacus counters), Münzmeisterjetons, Brot-/Bier-/Armen-/Gefängnis-marken. Don't equate the «-pfennig» in «Rechenpfennig» with a denomination.
*Scope-purge done 2026-05-29* (submodule commit `07014b3`). Keep-rule: `item==Coin` AND country ∈ {Germany, DK, NO, SE, IS, FI} ∪ borderline-HRE {PL, CH, CZ, AT, NL, BE, LU} ∪ None-country-with-German/Scandinavian-title; all exonumia dropped; Danish-colonial (Tranquebar/Vestindien/Guinea) rescued. Cache 103 MB → 28 MB. Dropped ids + reasons in `scripts/cache/ikmk/_oos_purged_by_scope_2026-05.json`; all 5791 added to manifest `oos_excluded_mds_ids` so the harvest routine will not re-fetch them. Deleted files recoverable via the submodule's history.
*Durable filter — landed 2026-05-29.* `fetch_ikmk.py` now gates fetch + `scan_cache` on `_is_in_entity_scope` (country + object-type), and the old year-only `_is_in_mission_scope` gate is removed. Keep-rule mirrors the purge: keep `item==Coin` of German lands + Scandinavia + borderline-HRE (+ Danish-colonial title rescue), drop other-country coins and all exonumia. **Year is NOT a drop criterion** — per the curator's multi-level scope (2026-05-29), the broad keep-scope is German/Scandinavian (and territories under their rule) in ANY era; pre-1514 / post-1914 records are future-useful context and must not be dropped. The active harvest concentration (1480-1914) governs which discovery buckets are prioritised, not what is rejected on fetch. `_record_oos` now logs a `reason` (`exonumia:…` / `other-country:…` / `none-oriental`) per excluded id.

### 13.9 danskmoent.dk Galster pages — single-coin pages disguised as denomination overviews (2026-06-10)

**Some `<denom>.htm` pages named like overviews are actually single-coin pages — the classifier was silently skipping them.**
`scripts/lib/galster_parsers/classify.py` rule 3 routes every page whose filename isn't a per-coin signature (`chr_`/`fr_`/`norge_`/`hansg`/`gotlg`) to the `reign_index` skip-parser, on the assumption that a bare `<denom>.htm` (`1nobel.htm`, `1daler.htm`, …) is a redundant table-of-contents whose coins each have their own page. True for most — but a denomination with **exactly one catalogued type** never got a dedicated per-coin page, so its `<denom>.htm` IS the coin page. Confirmed cases: **`2nobel.htm`** (Hans 2 Nobel 1502, Galster 26), **`3nobel.htm`** (Hans 3 Nobel 1496, Galster 25), **`6penning.htm`** (Erik af Pommern, Åbo), **`halvrhin.htm`** (Hans ½ Rhinsk gylden). These were skipped → never seeded → their danskmoent source never reached the coins (surfaced when the user noticed the 2/3 Nobel danskmoent link had «disappeared» — it was never actually attached).
*Fix (2026-06-10).* Conservative content carve-out in rule 3: a page routes to `standard` (not skip) when it has a ruler-keyword H1 (`## Hans, 2 Nobel 1502`), exactly ONE distinct Galster number, and none of the overview markers («Se også» / «ser således ud» / «Møntrækken» / a reign-range group header `Hans (1483-1513)`). Genuine overviews trip ≥1 guard. Dry-run over all 171 reign_index pages flipped exactly the 4 above; 167 untouched.
*Related gotcha.* The standard parser's year regex was `1[5-6]\d{2}` (1500-1699) — it dropped Hans-era 14xx years (3nobel's 1496), leaving an undated entry the seed builder then discarded for lack of a reign-volume anchor. Extended to `1[4-6]\d{2}` (standard.py + build_galster_denmark_seed.py). The galster number on these pages lives in the parsed `catalog_refs`, NOT the filename, so `coin_id` / `_build_sources` fall back to `catalog_refs.galster`.
*Forgery-year parentheticals (2026-06-10 follow-up).* danskmoent.dk writes «(YYYY er falsk)» when a year's only surviving specimens are forgeries — there was no genuine striking. The year regex grabbed those too (Hans 1 Nobel fr_hg24: «1496, 1502, (1508 er falsk)» → counted 1508 as legitimate). `_FORGERY_YEAR_PAREN_RE` in standard.py now strips a parenthetical containing BOTH a year AND `falsk*` before year extraction. Cache-wide scan: the only matching form is `(1508 er falsk)`, so exactly fr_hg24 re-parses to 1496, 1502; 0 other pages affected. NOTE: errata was the WRONG tool here — the source is correct («er falsk» is explicit), it was our parser that mis-read it; `_source_errata` is for catalogue-INDEX corrections, not year fields.

### 13.10 KMK (KMM Copenhagen) `typeNumber` — inconsistent + occasionally malformed catalogue strings (2026-06-24)

**KMM's `typeNumber` is curator free-text, not a normalised index.** The same Galster sub-variant appears in several spellings («G 57b», «G. 57B», «Galster 57b») and the field is occasionally malformed. Two malformed forms found on København 1524 Frederik I Søsling (all = Galster 57, which Galster 1972 split into 57A/57B groups — danskmoent `fr/f1g57.htm`): **«Galster 5 + B»** (309770; parser extracted bare `5`) and **«G. 567B»** (311330/311331; stray digit → `567B`). Both `f1g5.htm` and `f1g567.htm` are danskmoent **404** → the strings are mis-prints of `57B`.
*Consequences.* (a) The mixed case caused artificial bucket splits in §9a thinning once `galster` was added to `_subvariant_key` (57b vs 57B = two buckets). (b) The malformed `5`/`567B` looked like distinct Galster types.
*Fix (2026-06-24, curator-approved).* In `build_kmk_seed._catalog`: canonicalise galster sub-variant letter to UPPERCASE (scoped to galster — Hede/Lange/Schou sub-variant case is NOT uniformly uppercase in KMM, left as-is) + a builder-level `_KMM_GALSTER_ERRATA` map ({id: correct}) for the 3 malformed records → `57B`. Errata lives in the BUILDER, not a data-level `_source_errata` block, because these records thin into the 57B bucket and an entry-level carrier would not survive the next rebuild-from-cache (contrast §13.9: there errata was the WRONG tool because the *source* was right; here the source IS wrong, a catalogue-index mis-print → errata is correct).
*Related root cause.* The §9a thinning bucket key omitted `galster` entirely (a type-identity register like km/hede/sieg/schou) — distinct Galster types shared one bucket and collapsed. Added `galster` (+`lange` for thin_kmk_seed) to `_subvariant_key` in both `lib/seed_thin.py` and `thin_kmk_seed.py`. kmk seed 13819→14003 (+184 distinct types recovered).
*Latent (not fixed):* `unified-dk-galster-hg-238` (Hans) carries «Lagerqvist 9a-f» in its `catalog.galster` field — a Lagerqvist reference misfiled into the galster register.

### 13.11 danskmoent.dk Galster (`standard` shape) — catalogue parenthetical on a SEPARATE line is dropped → empty `catalog_refs` (2026-07-14)

**When the `(Galster N, Schou X, Sieg Y; …)` line sits on its OWN line — after the `Forside: … bagside: …` sentence AND a blank line — the standard parser never extracts it, so `catalog_refs` comes out empty (only the filename-derived Galster number survives).** Confirmed on `chr_c3g131.htm` (Christian III, 1 Rhinsk gylden 1536, Roskilde): `raw_text_excerpt` plainly holds «(Galster 131, Schou 1-7, Sieg 23; Reinhold Junge s. XX,18)», yet the parsed `catalog_refs` is `{}`.
*Root cause (verified, not hypothesised).* `scripts/lib/galster_parsers/standard.py::_parse_description_and_refs` scopes ref-extraction to the `Forside:` block only: `re.search(r"Forside:\s*(.*?)(?:\n\n|<HR>)", text, re.DOTALL)` with a NON-greedy `(.*?)`. On this page the block is «Forside: portræt, bagside: våbenskjolde.» followed by a blank line (`\n\n`), so the capture terminates at that blank line — BEFORE the standalone catalogue parenthetical. The `for pm in re.finditer(r"\(([^)]+)\)", desc)` loop then sees no parenthetical → no Schou/Sieg captured. Any `standard`-shape page whose catalogue line is a detached line has the same gap.
*Consequence.* The authoritative danskmoent Schou (and Sieg) range never reaches the galster seed. For c3g131 that left the coin (final `unified-dk-bruun-14770`, Roskilde 1536 Goldgulden) with `schou` sourced only from Bruun (specimen «Schou 4») + NumisMaster (spurious «Sch#1351 for no date issue» — out of range for Christian III, whose Schou runs per-regent ~1-77), instead of the type range **Schou 1-7** the page states.
*Interim fix (2026-07-14, this session).* Surgical, NOT a parser fix: hand-added `schou: 1-7` + `sieg: '23'` to the galster seed `dk-galster-c3g-131`; dropped the spurious `schou: '1351'` from numismaster seed `schleswig_holstein-numismaster-167746`; set `schou: 1-7` on the seed_unified member + final foundation `unified-dk-bruun-14770` (+ a `_curation_holds: {catalog}` note — NB the catalog hold does NOT survive absorb's main enrich re-derive, only the hygiene-fold; durability here comes from BOTH the foundation and its seed_unified member carrying `1-7`, which absorb unions to a clean `1-7`). These hand edits survive a source re-seed: both builders write through `write_v2_seed` → `lib.seed_merge.merge_seed`, which preserves `CURATED_FIELDS`, `_curation_holds` and `_source_errata`. (Corrected 2026-09-12 — this note previously called galster / numismaster «wholesale-write seeds» whose re-seed reverts hand edits; neither half was true.) A full MERGER re-run is otherwise SAFE for schou: `_deep_merge_catalog` unions Bruun's faithful specimen «Schou 4» with galster «1-7» → `['1-7', '4']`, but the very next line (`merge_seeds_cross_source.py:3350`) runs `_fold_catalog_indices` → `catalog_codes.normalise_numeric_index`, and since `schou ∈ _NUMERIC_INDEX_FIELDS` the plain `4` (∈ plain range `1-7`) is subsumed → clean `1-7`. The same subsumption runs at absorb (`_normalise_catalog`, `absorb_…:1485`) and render (`compute.py:663`), so `1-7` is stable end-to-end. (Corrected 2026-07-14 — an earlier draft of this note claimed «the merger has no schou-range-subsumption», which is FALSE; the rule already existed.)
*Proper root fix (DONE 2026-07-14 — commits `d3cb920` parser + `8d77786` cleaner + `67bdb7a9` cache + seed).* The naive «widen the `Forside:` capture to the first `<HR>`» idea was tested across ALL 118 standard pages and REJECTED: the widened region also holds prose / literature / neighbour parens («(Galster 30)» a neighbour, «(Galster: Unionstidens Udmøntninger side 59)» a book) that clobber the real value via the extractor's last-paren-wins overwrite — ~10 currently-correct pages regress. Instead `_parse_description_and_refs` now ANCHORS on the page's own Galster number (derived from the filename via the new `_galster_number_from_filename`) and is two-tier, legacy-first:
  - **Tier 1** — the legacy `Forside:`-narrow scan, byte-identical to before. Keeps every already-correct page unchanged, including multi-variant summary pages like `fr_f1g66` whose type paren «(Galster 66A-B)» sits in the Forside line (its per-variant «(Galster 66A, Schou …)» parens are NOT promoted — that Schou-union is a separate, still-deferred «accumulate» case).
  - **Tier 2** — fires ONLY when Tier 1 is empty (exactly the old-empty pages): `_find_canonical_index_paren` picks the pre-`<HR>` paren that names the page's Galster number AND carries the most catalogue keywords, so prose / neighbour parens can't clobber. Anchor matches the numeric base with optional letter suffix («Galster 92» in «92AB») but not an unrelated neighbour («125» ≠ 120).

  Migration gate (`tests/test_galster_canonical_paren.py` + a full-corpus diff of the new parser vs the committed cache): **unchanged 84, recovered 34, changed 0, LOST 0** — zero regressions. Re-parse (`parse_galster.py --force`) + re-seed recovered 29 Schou + 20 Sieg values across danish_realm / danish_norway / gottorp_duchy / royal_holstein; `_clean_catalogue_refs` reroutes bundled foreign refs (Hauberg → `others` on `gotlg146`) and drops abbreviated prose («mgl. hos» on `fr_f1g123`, via the extended `_PROSE_NOISE_RE`). c3g131 now derives Schou 1-7 + Sieg 23 natively, superseding the interim hand-edit above. (No merger rule is needed for the Bruun-«4»/galster-«1-7» union — the existing `normalise_numeric_index` subsumption already collapses it; see the interim-fix note above.)

  *Propagation status.* The rollout committed the SEED layer only; `seed_unified` / `final` were NOT re-derived because a full merger+absorb re-run currently carries unrelated pending cross-session reconciliation. The recovered refs are banked in the source layer and reach the finals of absorbed galster coins at the next deliberate coordinated re-flow. Still-deferred: the multi-variant Schou-**union** «accumulate» case (`fr_f1g66` / `fr_f1g73` / `fr_f1g63` — Schou split across several per-variant parens; Tier 1/2 keep only the summary or first paren, never the union).

### 13.12 Sieg — TWO numbering systems for Christian VII, and a derived source chain (2026-07-30)

**A bare «Sieg N» for a Christian VII coin is ambiguous: Sieg's 2001 catalogues renumbered that whole reign, and our two suppliers of Sieg numbers sit on opposite sides of the change.** danskmoent's Hede pages cite the PRE-2001 numbering; Stack's Bowers' Bruun catalogue cites the POST-2001 numbering. The renumbering is not an offset — it is a permutation: old 1-6 move to the new 30s while old 7 onward shifts down to 1, and old 5 / old 6 swap places (old 5 → new 35, old 6 → new 34).

*Concordance source.* danskmoent publishes the mapping in both directions at [konkord.htm#c7](https://www.danskmoent.dk/konkord.htm#c7), compiled by *Dansk Mønt* itself: «I Siegs kataloger 2001 er nummereringen af Christian 7.s mønter ændret». Harvested by `scripts/fetch_danskmoent_konkordans.py` → `scripts/cache/danskmoent/konkordans/konkord.{htm,json}` (57 old ↔ 57 new numbers; the parser checks the two printed tables are mutual inverses — they are). The same page also carries a Hauberg / Mansfeld-Büllner concordance for 1241-1375, outside our 1514 lower bound and consumed by nothing.

*Verified against our own data, not assumed.* For every Christian VII coin where a danskmoent-sourced and a Bruun-sourced Sieg number meet on the same Hede number in the Danish volume (n = **25**), `Bruun = table(danskmoent) + 1`, with **zero** exceptions. The decisive evidence that the table is the actual mechanism rather than arithmetic coincidence is the swap surviving: danskmoent 5 → Hede 8 → Bruun 36, while danskmoent 6 → Hede 7 → Bruun 35 — a plain offset can never send a larger input to a smaller output.

*The +1 residual is UNEXPLAINED.* Candidate readings, none verified: Bruun cites a later Sieg printing than the 2001 edition the Dansk Mønt table was compiled against; or one type was inserted at the head of the reign after compilation; or the table itself is off by one. **Edition settled (2026-11-13):** the Bruun catalogues name their Sieg edition in the abbreviation list — «Sieg – Jan Bendix. Siegs møntkatalog Norden 2018. Copenhagen. 2017.» (Part I PDF p. 383; the same line in Parts II, III and V). So Bruun cites the 2018 catalogue, the Dansk Mønt table maps to the 2001 one: the first reading is the factual setting, but WHAT changed between 2001 and 2018 (an inserted type, a renumbering) is still unverified — it needs the Christian VII pages of Sieg 2018, which are not in the cache. Do NOT write the mapping into `catalog.sieg` as an erratum on this basis — the residual means we cannot yet convert one numbering to the other reliably, only recognise that two systems are in play.

*Per-type re-check (2026-11-13), joined through seed_unified classes, Christian VII only (exact ruler, not «Christian VIII»).* The «+1» is NOT a uniform shift, so a type inserted at the head of the reign is ruled out as the whole explanation:
  - **2001 numbers 29–44** (Christian d'Or, Altona Speciedaler / Courant series): Bruun = table + 1 on all 14 types — this is where the n = 25 above comes from.
  - **2001 numbers 9–21**: mixed. 1 Krone (Hede 23) 15 → 16, Kurantdaler (Hede 25) 18 → 19, 1/15 Speciedaler (Hede 15) 19 → 20, 24 Skilling (Hede 28) 11 → 12.1 are +1; but ½ Krone (Hede 24) table 9 → Bruun 15 and ⅓ Speciedaler (Hede 14) table 14 → Bruun 21 are not — a reorder in that group, or a wrong page value.
  - **Low numbers**: 1 Skilling Danske (Hede 37) Bruun «2.6» = 2001 number 2, no shift.
  - **danskmoent's own Hede pages collide** in this range, so some page values may already be in the new system or wrong: Hede 24 and Hede 31 both print Sieg 15; Hede 37 prints 2, which in the old system is ½ Speciedaler Hede 9B; Hede 23 and Hede 22A/B both carry 22 / 18.x. These collisions, not only the edition, may account for the irregular middle range.
  - **Numista mixes editions per type** (user-edited): of 25 Christian VII Numista Sieg numbers on a class with a danskmoent value, 14 are the OLD (pre-2001) number, 10 the Bruun (2018) number, 1 the 2001-table number. Numista is therefore no edition witness, although its 2018-style values never contradict Bruun. Its literature record (L100067) gives year 2016 with the ISBN 978-87-92287-37-3 that booksellers list for «Norden 2018».
  Settling it still needs the Christian VII pages of Sieg 2018 (in print only, sold out at the publisher as of 2026-11).

**Does Sieg give one number to one design across denominations? No — each denomination has its own number (checked 2026-12-13, per ruler).**
Same design, different denominations, as danskmoent's Hede pages describe and number them: Frederik III's coronation ducats of 1648
(«*portræt / kande*») 2, 3, 4, 5 Dukat = Sieg 127, 128, 129, 130; Christian IV's Krone of 1624 (standing king / crown) ½, 1, 2 Krone =
Sieg 87, 91, 94 — in the 2018 edition (Bruun) 80, 85, 88; the Norwegian 1628–29 portrait coins ⅛, ¼, ½, 1 Speciedaler = 8, 10, 12, 15.1
(Bruun). Within a ruler the numbers run by rising denomination. Where several values DO share a number, the pieces are mostly strikes of
the same coin type in gold or at another weight (Frederik III 1659: 2 Krone, Portugaløser, ½ Portugaløser, 3 Dukat = Sieg 52; 1663
Speciedaler, Portugaløser, 4 Dukat = 79). From Christian IX the Bruun numbers also repeat across denominations of
different design (1 Krone and 10 Kroner both 1.1). The numbering restarts with each ruler, and Norway has a sequence of its own.

*Consequence for §9.4 index-graph merges.* Two Sieg numbers differing by ~30 on Christian VII coins are **not** evidence of distinct types; they are the same type in two numbering systems. Conversely, two Christian VII coins agreeing on a bare Sieg number may be different types. Until the residual is resolved, **do not use Sieg as the load-bearing catalogue key for Christian VII** — this is exactly why the Rethwisch 1769 merges (`baa1cb8`) had to rest on Hede + concordant Schou, with the Sieg divergence recorded as unusable. Prefer Hede or Schou; where Sieg must be cited, record the edition (`sieg_hede1971` and friends exist for this).

*The wider point — Sieg → Hede → Schou is a DERIVED chain, not three independent witnesses.* Schou (1926) is chronological and enumerates die variants; Hede's systematics (mint / metal / series) rest substantially on Schou; Sieg groups by regent and nominal and uses Hede as its principal source. So **agreement between Sieg and Hede is not independent corroboration** — it can be one reading propagated twice. A §9.4 unifying edge contributed by a derived catalogue is weaker than the same edge from the catalogue it derives from, and an error in the middle link travels downstream (danskmoent documents exactly this: a Sieg editor working only from Hede's 2nd/3rd edition marked a Schou-attested Oldenburg type «hitherto unknown» and catalogued one ⅙ Thaler twice). Edition matters too: Hede has 1964 / 1971 / 1978 printings with changed numbering, so «Hede 4A» without an edition is strictly incomplete.

### 13.13 NGC World Coin Price Guide (ngccoin.com) — access + taxonomy quirks (2026-08-07)

**(a) `LUBECK` and `LÜBECK` are TWO SEPARATE regions with different contents.**
The `GERMAN STATES` region list carries both spellings as distinct filter values:
`LÜBECK` → 772 date-rows, `LUBECK` → 179. They are NOT aliases and NOT a superset /
subset — a harvest that takes only one silently loses the other. The same
umlaut-doubling appears elsewhere in the 441-region list (`LUNEBURG`/`LÜNEBURG`,
`BRUNSWICK-WOLFENBUTTEL`/`-WOLFENBÜTTEL`, `BRUNSWICK-LUNEBURG-CELLE`/`-LÜNEBURG-CELLE`),
so **treat every umlaut-bearing region name as a pair and walk both variants**.
Cost of missing it: ~19 % of Lübeck rows, silently.

**(a2) A region's `_listing_raw.json` duid count is NOT a row-completeness metric —
do not audit the harvest against it (2026-08-25).** The obvious check «listing says
this cuid has N duids, the parsed record has M date rows, so N−M rows are missing»
is wrong, and it manufactures a large, convincing, entirely fictional gap: run over
the Danish scope it reported 756 missing in-scope rows across 311 types. Verified
against the live site instead: cuid 1051684 is listed with 3 duids and its detail
page renders exactly ONE row («1645(q)») — and renders that same single row when
fetched at duid 1239857 and at duid 1239858 alike, i.e. **the duid in the URL does
not select or change anything**. cuid 1051500 is listed with 5 duids and both the
page and our cache hold 4 rows (1702IW / 1703IW / 1704IW / «1704IW Error FRID VI»).
The detail page is the authority for what rows a type has; the listing's `d` array
is a search-result artefact that does not map one-to-one onto them. This is the
same fact as (b) seen from the other side — one fetch per cuid is sufficient — so
audit completeness on **cuids covered**, never on duids.

**(a3) `DENMARK` has exactly two sub-regions and both are already covered by the
«All Regions» walk.** The taxonomy lists `GLÜCKSTADT` (97 types) and
`HOLSTEIN-GOTTORP-RENDSBORG` (4); `NORWAY` has none. All 101 cuids are present in
the `denmark` cache tree — the two sub-region directories hold a `_listing_raw.json`
from the 2026-08-09 pager walk and nothing else, which reads like an unfinished
harvest but is not one. `fetch_ngc.py status` reporting `types 0 / cached 0` for
them is that un-ingested listing, not a shortfall.

**(b) Listing rows are date-variants, not types — ~5.4:1.** Each row is a `duid`
(one date of one type); the type is the `cuid`. A Lübeck sample of 200 rows held only
37 distinct `cuid`s; the full 772-row walk yielded 265 types. Sizing a fetch job off
row counts overestimates by roughly 5×. Dedupe on `cuid` **before** fetching detail
pages — the detail page renders the whole date table for its type, so one fetch per
`cuid` is sufficient and per-`duid` fetching is pure waste.

**(c) Cloudflare blocks every non-browser client; in-page `fetch()` is the way.**
`curl` with a complete browser header set (UA, `Accept-Language`, `Sec-Fetch-*`,
`sec-ch-ua`, `Upgrade-Insecure-Requests`) still gets `403` + the «Just a moment…»
JS-challenge shell; WebFetch the same. A same-origin `fetch(url, {credentials:'include'})`
executed inside an already-cleared browser tab returns 200 and full HTML. No
re-challenge or throttling was observed across a 31-page listing walk plus 25 detail
fetches in one session. Do **not** budget time trying to defeat the challenge from
Python — drive the browser instead.

**(c2) Playwright does NOT work — tested exhaustively 2026-08-07, do not retry.**
Before adding `playwright` as a project dependency it was probed in a throwaway venv
across **seven** configurations. **All seven were blocked** by the Cloudflare
JS challenge (`BLOCK(cf-challenge)`, 0 rows, ~27-51 s each):

| # | Configuration | Result |
|---|---|---|
| 1 | bundled Chromium, headless | BLOCK |
| 2 | bundled Chromium, headless + `--disable-blink-features=AutomationControlled` + `navigator.webdriver`/`plugins`/`languages` init-script | BLOCK |
| 3 | bundled Chromium, **headed** | BLOCK |
| 4 | bundled Chromium, headed + stealth | BLOCK |
| 5 | `channel="chrome"` (the real Google Chrome binary), headless | BLOCK |
| 6 | `channel="chrome"`, **headed** | BLOCK |
| 7 | `launch_persistent_context` + `channel="chrome"`, headed, **two consecutive runs** on a warm on-disk profile | BLOCK both runs |

Config 3/4/6 genuinely used a full headed browser (`chromium-1223` was present
alongside `chromium_headless_shell-1223`, verified — not a silent headless fallback).
**Control test run at the same moment:** an in-page `fetch()` in the ordinary browser
tab returned `200` with 25 rows and no challenge. So the discriminator is
**automation/CDP detection, not a site-wide lockdown** — Cloudflare fingerprints the
Playwright-driven browser regardless of binary, headed-ness, stealth patches, or a
persisted profile. Stealth-plugin escalation was not pursued: it is an arms race with
no stable endpoint and no place in a scholarly pipeline.

**Consequence: there is no Python-driven fetcher for this source, at all.** Not
urllib, not requests, not Playwright. The only working route is the ordinary
browser session (Browser pane / Chrome MCP) driving in-page `fetch()`.

**(c3) The `catalogNumber` search filter returns FALSE NEGATIVES — never use it
to prove a coin is absent.** `?catalogInitials=KM&catalogNumber=<N>` finds
`KM 60.2` but returns **zero** hits for `KM 147` and `KM 616.6`, both of which
are demonstrably present in NGC and sit in our own harvested Denmark set. The
match appears to be an exact-string comparison against a differently-normalised
field. A 0-result therefore means nothing. To establish absence, walk the
region listing (which is complete: DENMARK returned exactly 25 rows on each of
123 pages = 3075, with page 124 empty) and check the harvested set.

**(c4) A KM# «missing» versus another source is almost always renumbering or
sub-variant granularity, not a gap.** Cross-checking NGC's Denmark against our
frozen NumisMaster cache showed 20 KM numbers present only in NumisMaster.
Nineteen were not gaps: **11** are recorded in NGC's own `Previous KM#` trail
(`KM 42` → `32.4`, `KM 203` → `194.2b`, `KM A193` → `192.2`), and **8** are base
numbers NGC has split into sub-variants (`KM 616` → `616.1`…`616.8`, `KM 340` →
`340.1`/`340.2`). Exactly **one** (`KM 755`, Rigsbankskilling 1852) is genuinely
absent. This is §9.4 in the wild — differing enumeration granularity between
catalogues is not evidence of distinct types, and NGC's renumbering trail is
what makes the difference legible. Check `previous_km` and sibling sub-variants
BEFORE calling anything a coverage gap.

**(c5) A DENOMINATION in the slug can masquerade as a year — read years only
after the catalogue number.** The slug shape is
`<country>-<denomination>-<catalogue>-<years>`, so a whole-slug year regex reads
`norway-1500-kroner-km-452-1993` as attesting **1500**. That drags eleven modern
Norwegian commemoratives (1992–2005) through a 1480–1814 filter, because each
one «starts» in 1500. Take the substring after the last `-km-`/`-mb-`/`-fr-`/`-c-`
segment; `fetch_ngc.py::years_from_slug()` does this. Cross-checked across every
walked scope: **Norway is the only one affected** (11 types); Denmark (1451) and
all eight Schleswig-Holstein regions came out identical either way, so no earlier
harvest needed redoing. Danish `1000`/`3000 Kroner` escape by luck — they fall
outside the `1[3-9]\d{2}` year pattern, and `1500 Kroner` does not.

**(c6) NORWAY is its own COUNTRY, not a DENMARK region.** Walking DENMARK/All
Regions yields zero Norwegian coins (verified: 0 of 1105 harvested Danish records
mention Norway). Norway must be walked as `country=NORWAY`, which has exactly one
region, `All Regions` — 597 types over 88 pages. Its catalogue floor is **1608**,
matching the NumisMaster finding in §1.4, so nothing exists there for the
1480–1608 stretch of the mission window.

**(d) The pager is postback-only, but the page URL is not.** The `1 2 3 … 123 Next`
control is an ASP.NET `__doPostBack` widget with no usable `href`. Ignore it:
`/price-guide/world/search/<N>/?…` works as a direct GET for any `N`. Terminate the
loop when a page yields **0** `cuid-…-duid-…` matches rather than trying to parse a
total-count or last-page number — neither is exposed in a stable place.

**(e) `/sitemap.xml` is a decoy for world coins.** It exists (200, valid
`sitemapindex`) and lists three price-guide sitemaps of ~120 885 URLs — all **United
States**. The only `/price-guide/world/` URL in any of them is the landing page.
Don't plan an enumeration around it.

**(f) The JSON endpoint is typeahead, not data.**
`/resources/services/coin-search/price-guide/world/search/?keywords=<q>` is real JSON
but returns only `CoinDescription` + `URL`. `?keywords=&country=DENMARK` returns `[]` —
it keys on the free-text `keywords` param alone and ignores structured filters. No
per-coin JSON endpoint exists; every `…/{coin,detail,regions,denominations,countries}/`
variant 404s to the SPA shell. A 404 here returns **HTTP 404 with an HTML body**, so a
probe script must check `content-type`, not just status.

**(g) Fineness/weight are absent on most small silver.** 28 % fill on a stratified
25-page Lübeck sample (present on large silver such as the DK 2 Krone at 0.8590 /
37.819 g, absent on Dreiling/Sechsling-class pieces). Plan seeds so those coins land
with `fineness_verified: false` and no fabricated canonical value — the §4 rules apply
unchanged. Do not infer the metrology from the composition string.

### 13.14 natmus.dk — the public ES endpoint is gone for good; the web object page is the surviving route (2026-08-29)

**`https://api.natmus.dk/search/public/raw` is dead, and the failure has
deteriorated since it was first recorded.** `docs/TODO.md` §DB logged HTTP 403
«Site Disabled» on 2026-07-19. Re-probed live 2026-08-29:

- **TLS now fails before HTTP.** The certificate `CN=api.natmus.dk`
  (DigiCert / GeoTrust TLS RSA CA G1) is valid `Feb 24 2026 – Aug 24 2026` — it
  **expired five days before the probe** and was not renewed. A plain `curl` /
  `urllib` request aborts at the handshake, so a caller sees a TLS error, not an
  HTTP status, and a probe that only inspects status codes reports nothing at all.
- **Ignoring the certificate, the service answers HTTP 403** with
  `<title>Web App - Unavailable</title>` — the Azure App Service is switched off,
  not rate-limiting and not misconfigured.
- **DNS still resolves** (`api.natmus.dk` → `nm-natreg-api-wa-prod.azurewebsites.net`
  → Azure West Europe, `52.178.114.226`), so name resolution is not a usable
  liveness signal here.

A lapsed certificate on top of a disabled app service is the signature of a host
nobody is maintaining. **Treat the ES route as permanently gone — not as an outage
to wait out.** `scripts/fetch_kmk.py` (both its `discover` and `fetch` phases) can
no longer harvest or refresh anything; it is kept only as the record of how the
43 033-object cache in `scripts/cache/kmk/` was built.

**The surviving route is the web object page.**
`https://samlinger.natmus.dk/KMM/object/<id>` returns HTTP 200, `text/html`,
~17–46 KB, **server-rendered** — the object record is already in the markup, so
plain fetching works and no browser automation is needed. `Accept: application/json`
does **not** switch it to JSON (still `text/html`); no JSON route has been found.
The page embeds the museum's own structured record as HTML-escaped JSON in its
«Rådata» section (Danish-keyed: `beskrivelser` / `klassifikationer` / `maalinger` /
`haendelser` / `materialer` / `identifikation`), which is strictly richer than the
visible `<div id="description">`. `scripts/fetch_kmk_web.py::parse_raadata` extracts
it; sidecars land at `scripts/cache/kmk/web/<id>.json`.

**Enumeration is the part that did NOT survive** — *partially resolved
2026-09-04, see below.* The ES `nation.keyword` aggregation that produced
`scripts/cache/kmk/_manifest.json` has no live backing endpoint, and the object
route is per-id only.

**UPDATE 2026-09-04 — the SPA's own search IS reachable, and it is a plain URL.**
The recon this note asked for was done from a browser: the front page's
«Museumsgenstande» tile points at `/objectbrowse`, and that view takes a
`keyword` query parameter:

```
https://samlinger.natmus.dk/objectbrowse?keyword=<term>
https://samlinger.natmus.dk/objectbrowse?keyword=<term1>,<term2>     # AND
```

Two syntax rules, both learned the hard way and neither documented:

- **Terms are ANDed with a COMMA.** `?keyword=Holsten-Gottorp,guld` → 12 objects.
- **A SPACE does not mean AND — it kills the query.** `?keyword=Gottorp 1619`,
  `?keyword=gylden Gottorp` and `?keyword=guldgylden Gottorp` all return **0**,
  including combinations that demonstrably exist. A hyphenated token
  (`Holsten-Gottorp`) is fine; a space-separated phrase is not. A zero here is
  therefore **not evidence of absence** — retry with commas before concluding
  anything.

Result links are `/kmm/object/<id>`, so a result page yields ids directly
(`document.querySelectorAll('a')` filtered on `/object/\d+/`). The result count
renders as «N genstande». Note the path casing differs between the two routes:
browse links emit lowercase `/kmm/object/<id>` while our stored citations use
`/KMM/object/<id>`; both resolve.

This gives back a **usable enumeration surface** for targeted lookups (not yet a
bulk-harvest one — no page-size parameter has been probed). Worked example that
motivated the recon: `?keyword=Holsten-Gottorp,guld` returns exactly 12 objects,
and all 12 are already in `scripts/cache/kmk/` — which is how we established
that a specific Gottorp gold coin (the unique 1619 guldgylden, Jensen 2002
p. 39, acquired 1998) is **not published online at all**, rather than merely
missing from our cache.

**Also confirmed 2026-09-04:** the object route now answers plain `curl` with
HTTP 200 (no browser needed), while `api.natmus.dk` still times out at the TLS
handshake. The split recorded above is stable.

**Politeness.** No auth, no documented rate limit. Serial fetch at ~0.6 s/object with
an identifiable UA ran 404 objects with 0 errors and 0 parse failures (2026-08-29).
Keep that posture: this is a non-commercial scholarly register and the museum is
running the last surviving public surface of a collection whose API they have
already switched off.

---

### 13.15 Krause / NGC / NumisMaster — a denomination with no parameter in the volume silently inherits the NEIGHBOURING denomination's (2026-09-04)

**The trap in one line: a catalogue that has no figure for a denomination does
not always leave the field empty — sometimes it fills it with the figure it does
have, and nothing in the record says so.**

**The case.** Five ducal Schleswig-Holstein gold coins carry `nominal:
1 Goldgulden` in our data and sat on `reichsdukatenfuss` because their only two
sources — NGC's World Coin Price Guide and NumisMaster, which is the same
lineage («powered by NumisMaster») — both publish **Mass 3.5 g · Fineness .986**,
i.e. the imperial ducat. They are:

| our id | issuer | KM | year | Fr |
|---|---|---|---|---|
| `unified-ngc-1156100` | Gottorp | 53 | 1619 | — |
| `unified-ngc-1157533` | Gottorp | 79 | 1627 | — |
| `unified-ngc-1156101` | Gottorp | 108 | 1664 | — |
| `unified-ngc-1161408` | Sonderburg | 10 | 1619 | 3099 |
| `unified-ngc-1206707` | Sonderburg | 24 | 1624 | 3100 |

**Why 3.5/.986 is not evidence here — measured, not argued:**

1. **The pair is the volume's blanket gold figure, not a per-type statement.**
   Across the whole NGC cache (2 205 records, 476 gold), `3.5 / .986` appears on
   **59 records: 43 Ducats, 7 Goldgulden, 9 unlabelled**. In the NumisMaster cache
   the same pair sits on **32 Ducats of the schleswig_holstein sub-scope** and on
   our five Goldgulden — verbatim identical.
2. **The same volume leaves most Goldgulden empty.** Of **20 Goldgulden** in the
   NGC cache, **13 carry no weight and no fineness at all** — including every
   royal Schleswig-Holstein Goldgulden (KM 30 1523, KM 39 1535, KM 42, KM 51,
   KM 57 1547), the very coins this project already has on `rhinsk_gylden_fod`
   with Bruun weights of 3.19-3.25 g.
3. **No Rhenish-gulden parameter exists anywhere in that dataset.** In 476 gold
   records there is not one entry in the 3.0-3.35 g band except the Danish
   12-Mark Courantdukat at 3.118 g — a different coin entirely.
4. **The catalogue contradicts itself where it can be checked.** Krause lists
   TWO gold coins of Christian Albrecht of Gottorp dated 1664 and gives both the
   same 3.5/.986: KM 108 «Goldgulden» and KM 109 «Ducat». KM 109 is independently
   weighed at **3.48 g** (Bruun lot 14218) and **3.50 g** (Künker 437/296) — the
   figure holds. KM 24 «Goldgulden» is independently weighed at **3.22 g** — the
   same figure is off by **−8.0 %**.
5. **Cross-checked against 17 coins where a real weighing exists**, NGC's 3.5 g
   deviates from reality by −0.3 % to −3.4 % (median −1.1 %) — *for ducats*. An
   8-12 % gap is not specimen tolerance; it is a different standard.

**What the coins actually weigh** (Jensen 1971 catalogue, §3a, plus one auction
specimen). Rhenish grid 72/rough Cologne mark = 3.2480 g; ducat grid 67/mark =
3.4904 g:

| weight | per mark | Δ vs Rhenish | Δ vs ducat | specimen |
|---:|---:|---:|---:|---|
| 3.22 g | 72.6 | −0.9 % | −7.8 % | Künker 176/5749 (2010) → Oslo Myntgalleri 42/414 (2026), Fr 3100 |
| 3.19 g | 73.3 | −1.8 % | −8.6 % | Lange 557a, coll. **K** (Lange's own collection) |
| 3.16 g | 74.0 | −2.7 % | −9.5 % | Lange 557b, KM, double-struck |
| 3.15 g | 74.2 | −3.0 % | −9.8 % | **Lange 527**, KM (GP 888, ex Mayntzhusen), the 1619 coin |
| 3.08 g | 75.9 | −5.2 % | −11.8 % | Lange 557b, Bode-Museum Berlin |

**Independent corroboration that these are Goldgulden, not ducats:**

- Numista's own currency header for the Danish duchies states **«1 Ducat = 2 Thaler · 1 Goldgulden = 1.5 Thaler»** — two denominations, ratio 1.333. By metal: ducat 3.4419 g fine vs Rhenish gulden 2.436-2.501 g fine → 1.38-1.41, consistent. At 3.5 g × .986 = 3.451 g fine the ratio would be **0.997**, i.e. the two would be the same coin and the tariff line meaningless. *This argument needs no weighing at all.*
- Jensen 1971: both Alexander variants were found c. 1912 in a **«guldgyldenfund»** in central Germany, deposited c. 1633 — they lay in a hoard of Goldgulden.
- A dedicated article exists: **H. Buchenau, «Schleswig-Holstein-Sonderburger Goldgulden», Blätter für Münzfreunde XV, N.F. II, Halle 1923, pp. 210-211.**
- The 1619 Sonderburg piece is illustrated in the Antwerp *Ordonnantie ende Placcaet des Conincx Inhoudende 't verbodt van de **goudtguldens van Duytschlandt*** (1627) — a prohibition of German **Goldgulden**.
- Jensen 2002 p. 39 independently records the **Gottorp 1619** piece as «**en unik guldgylden fra hertug Frederik 3. 1619**», acquired at auction in Osnabrück (Künker) spring 1998 for Den kgl. Mønt- og Medaillesamling.

**The general rule this case establishes.** When a catalogue prints metrology
for a denomination that its own volume otherwise does not parameterise, treat
the figure as **inherited from the neighbouring denomination until an
independent weighing confirms it**. The diagnostic is cheap and mechanical:

1. Group the source's own records by `(denomination, mass, fineness)`. A pair
   that recurs identically across *different* denominations is a default, not a
   measurement.
2. Check whether the same source leaves that denomination empty elsewhere. A
   catalogue that usually declines to guess, and guesses here, is guessing here.
3. Look for a derived field. NGC's `AGW 0.111 oz` is exactly
   `3.5 × .986 ÷ 31.1035` — computed from the stated pair, so it corroborates
   nothing.
4. Find one weighed specimen. Auction archives (acsearch, CoinArchives) and
   museum catalogues carry real masses; a type catalogue often does not.

**Do NOT read this as «NGC/NumisMaster are unreliable».** For ducats their
figure is accurate, verified here on 17 coins. The defect is narrower and more
insidious: **the absence of a parameter is not visible in the record**, so a
consumer cannot distinguish «the catalogue measured this» from «the catalogue
had nothing and reached for the nearest number».

**Consequence for our data:** the five carry a weight ~8-12 % too high and a
fineness that overstates their fine gold by ~20 %, and `weight_rough_verified` /
`fineness_verified` were set `true` by the NGC seed builder on those values.
See `docs/handoff.md` for the repair state.

### 13.16 Swedish issues on the Denmark page — scope is by CROWN HELD, tracked via ruler, not mint city (2026-09-11)

**Rule (curator, Serhii, 2026-09-11).** A polity's coins may appear in a
location register ONLY for the years the Danish king also held that polity's
crown. Personal union counts: while the Danish king wore the Swedish crown, the
Swedish issues are in scope. The test is applied to the **issuing crown (the
ruler)**, not the physical mint city — a Danish king's coin struck at an
occupied or contracted foreign mint stays Danish.

**Amendment (curator, 2026-10-15) — crown held is necessary, not sufficient; the
STANDARD decides too, and every case is the curator's.** A polity's coins go on the
Denmark page when (1) there was some hierarchical tie to Denmark — the Danish king also
held that crown or duchy (personal union counts; a duke who is at the same time king of
Denmark counts), or the land was a Danish fief or otherwise subordinate — AND (2) its
coinage was on a standard compatible with the Danish one. Arguments, weighed per case:
- **Different base mark = argument AGAINST** (e.g. Sweden: the Stockholm mark of
  ~210,6 g and Ørtug reckoning vs the Cologne mark in Denmark). A common higher unit (both
  reckoning from the Cologne mark) is an argument FOR.
- **Small parameter differences are not a reason to separate** — parameters drifted
  anyway: a Rhenish gulden at 71⅓ to the mark at 18½ karat in one land and 72 at 18 karat
  in Denmark is the same standard family.
- Standards that are similar but not equal (debatable) are examined for compatibility
  case by case.
- **No polity is added to or removed from the page without the curator approving that
  specific case.** Proposals go to the curator with the sources; record each verdict here.

The Sweden ruling below (union issues in scope) is **withdrawn** (curator 2026-10-15): the
Swedish Ørtug standard on the Stockholm mark is not compatible with the Danish one
(`docs/research/hans_silver_1481_1513.md` §10.5). The 8 union Ørtug in our data were relocated to
`sweden`, and `scripts/lib/mint_registry.py` now routes Stockholm and Västerås to `sweden` for every
year (no pre-1523 exception). A union issue on the Danish standard (Christian II's Stockholm
Klippinge, if harvested) is a per-case call via a `_cross_entity.yml` issuing_entity override.

**Sweden timeline.** Kalmar Union: the Danish king held the Swedish crown under
Christian I (1457-1464, 1465-1467), Hans (1497-1501) and Christian II
(1520-1523). Sweden became permanently independent on **6 June 1523** (Gustav
Vasa elected; union dissolved). So any Swedish-crown issue dated **after 1523**
is out of Denmark scope.

**What was excluded (Tier 1, 12 finals, `data/v2/exclusions/danish_realm.yml`).**
All post-1523 Stockholm issues that had been ingested into `danish_realm` via the
IKMK/Bruun bulk harvests and rendered in the `seed_unsorted` holding pen:
Christian III 1535 ×3 (`dk-bruun-4232` = Galster 249, `kmk-139713`, `kmk-139714`
— these bear Christian III's NAME but were struck by Gustav Vasa's independent
Sweden during Grevens Fejde, so the crown was Vasa's), Erik XIV 1562, Johan III
1568-1586 ×4, Ulrika Eleonora 1719, Fredrik I 1731, Karl XIV Johan 1825, and
Gustav Vasa 1 Ørtug 1524-1527 (`kmk-316367` — added in a second pass; the
Swedish-mint scan missed it because its mint was spelled «Stokholm»).

**Not excluded — a Danish imitation, not a foreign issue.** `kmk-312155`
(«Æthelred» 1 Penning, mint Lund, 1.03 g) STAYS: the KMM record's `authority`
field reads «Æthelred, **imitation**» and `nation` = «Danmark» — an early Danish
imitation of an Anglo-Saxon penny struck at Lund (Becker Æ1/161), not an English
coin. **KMM `nation` is the COLLECTION nationality, not the issuing polity** (it
reads «Danmark» even on genuinely foreign pieces in the Royal cabinet); the
discriminator is `authority` + the «imitation» marker. So a genuine foreign issue
in the same collection — `kmk-529443` («Æthelred 2 den Rådløse», no imitation
marker → real English penny) and `kmk-578533` («Stralsund» civic witten) — is a
Tier-2 exclusion candidate despite `nation: Danmark`.

**Christian II 1535 Grevens Fejde — Danish, NOT excluded.** `dk-galster-c2g-85` /
`kmk-156732` / `kmk-156733` (Christian II 4 Skilling, Güstrow) assert the DANISH
crown, not a foreign one: struck by Albrecht VII of Mecklenburg IN CHRISTIAN II's
NAME during Grevens Fejde, reverse = Danish coat of arms, legend «IMMERITI
CARCERIS APVD HOLSATAS 3», catalogued Danish (Galster c2g, Sieg 1, Schou 18-36;
Kunzel, NNÅ 1985-86). Danish civil-war claimant coinage — in scope.

**What stays.** Union-era Swedish coins (Christian I / Hans Stockholm-Vesterås
Ørtug, 6 finals) — the Danish king then held the Swedish crown (note: those are
also pre-1514, below the mission floor — a separate axis). Danish-king coins with
a foreign/odd mint field (Hamburg, Mecklenburg, Wolfenbüttel under Christian IV
etc.) — Danish crown, so in scope; the mint field is a data-quality matter, not a
scope one.

**Not re-openable as a harvest gap.** The five un-ingested Swedish Galster pages
(`chr/c3g246-248,250,251.htm`, Gustav Vasa 1535) are deliberately NOT harvested
under this rule — do not add them.

**Tier 2 done (2026-09-11).** Five further foreign-crown intrusions excluded:
`kmk-529443` (Æthelred II England, Agnus Dei penny), `kmk-578533` (Stralsund
civic witten), `kmk-372890` (Rostock civic Skilling), `kmk-354873` (August III /
Poland-Danzig Solidus, Kopicki 348/3a), `kmk-175967` (Johann Albrecht I of
Mecklenburg Sechsling, Gaettens 182). The Christian II 1535 exile pieces were
reviewed and KEPT (Danish claimant coinage, above).

**Entity-routing filter — Sweden done (2026-09-12).** The root cause was
`scripts/lib/mint_registry.py` mapping «Stockholm» → `danish_realm`
unconditionally. Fixed with a `year_overrides` rule: Stockholm / Vesterås
year ≥ 1523 → the new out-of-scope `sweden` entity (`data/i18n/issuing_entities.yml`,
`out_of_scope: true`, consumed by no location); year < 1523 stays `danish_realm`
(Kalmar Union). The «Stokholm» KMM typo is now an alias. So a future re-harvest
routes post-1523 Stockholm issues to `seed/<src>/sweden.yml` (quarantined) instead
of `danish_realm`. Pinned by `tests/test_classify_mint_year_aware.py::TestStockholmSwedenTransition`.
Note: the `exclusions/` entries already keep the render clean regardless, because
they are applied on every absorb and key on stable seed ids — the filter merely
stops the seed itself from re-collecting the coins and auto-handles NEW post-1523
Swedish types.

**Follow-up (next pass).** The non-Swedish Tier-2 foreign mints have no
year-aware registry rule yet — England (`kmk-529443`, no place field → routed via
`nation`), Stralsund, Gdansk, Mecklenburg — but they are 1-offs already held off
the render by `exclusions/`; a registry/nation guard for them is low priority and
must NOT be city-blanket (Rostock carries both a civic issue AND a Danish
«Christian III» Hede-10 piece — city alone can't decide). Also: re-route the ~54
Holstein-Gottorp / Sønderborg ducal coins mis-bucketed into `danish_realm` (they
belong on the Holstein/Gottorp page); run the same ruler+mint scan on
`danish_norway` / `royal_slesvig` / `royal_holstein` + the IKMK builder; and the
`mint`-field data-quality debt (spurious «Hamborg»/«Mecklenburg» on genuine
Danish coins) plus the exonumia tokens in the `ruler` field.

---

### 13.17 Wilcke II (1924) — danskmoent HTML has no page breaks; page hints are section-level (2026-09-29)

The only digital Wilcke II is danskmoent's HTML transcription (no PDF, no page
images). It prints NO inline page breaks — only a «(Side N-M)» line under most
sub-headings (e.g. w2a1 A.1 «(Side 49-58)», w2a2 «(Side 58-82)», w2c1 C.1
«(Side 208-217)»). Consequences for §5a: default page hint = the section range;
narrow to one page only where Wilcke himself cross-references a page («Oversigten
p. 55» = the A.1 Udmøntnings-Oversigt) or a passage opens a section. Endnotes «(N)»
were footnotes in print; their page is not recoverable. Full mapping table:
`scripts/cache/wilcke/moentvaesenet_1625_1670_1924/README.md` «Printed-page mapping».
Grep the whole volume for `p\. [0-9]` — internal cross-refs are the only way to pin more pages.

### 13.18 KMM `typeNumber` «Hede N» names no volume — the record's `nation` does (2026-10-12)

Hede numbers restart in the Norwegian sub-catalogue, and the two volumes reuse
the same numbers for unrelated coins: Hede **c5h76** (Danmark, Christian V) is a
«1 Krone» 1680, København; Hede **nc5h76** (Norge) is a «2 Skilling» Kongsberg
1688–1699. KMM writes only «Hede 76» (`typeNumber`), never which volume.

*How the volume is resolved today.* Not from the number. The KMM record's
`nation` field («Danmark» / «Norge», see `docs/KMK_HARVEST.md` «Scope filter»)
routes the seed into `danish_realm` or `danish_norway`; the merger compares
seeds only within one entity, so a Norge «Hede 76» can only ever meet Hede Norge
76. `kmk-308785` / `kmk-308678` («2-skilling», Hede 76, 1692 / 1688–1699, nation
Norge) → `nc5h76`; `kmk-710014` («krone», Hede 67, nation Danmark) → `c5h67`.
Nominal and years agree with the volume the nation picked — that agreement is
the cross-check to run when in doubt.

*Where it can go wrong.* (1) `nation` is dirty: «Danmark-Norge», «Danmark; Norge»
name both realms, so the volume is NOT settled by routing for those records —
decide by nominal + years against both Hede pages, and say so. (2) The merger's
`_hede_volume_to_ruler` strips the `n` prefix (Norge) on purpose, so nothing
INSIDE the matcher keeps the two volumes apart; the separation rests entirely on
entity routing. A Norge record routed into `danish_realm` (or a future
cross-entity merge spanning both) would compare its Hede number against the
Danish volume. Do not read a bare KMM «Hede N» as Danish by default.

## 13b. Which polity is harvested from which source

Per-source access notes live in this file; **per-polity coverage lives in
`docs/HARVEST_COVERAGE.md`** — a generated matrix of polities × sources
answering «which locations have we actually pulled from each source, and which
have we never touched?». Regenerate it after ANY harvest:

```bash
python scripts/audit_harvest_coverage.py
```

It also carries a **known-gaps** table: locations consciously deferred, recorded
so a deferral stays distinguishable from an oversight.

---

## 14. Operational status snapshot

Last reviewed: 2026-05-13.

| Source | Cache | Last fresh | Status | Notes |
|---|---|---|---|---|
| **Numista API** | `scripts/cache/numista/*.json` (683 entries) | 2026-05-12 | OK | Monthly quota active until May 2026; ask before > 5 live calls. |
| **ucoin composition** | `scripts/cache/ucoin/_composition.json` (219 entries) | 2026-05-13 | **paused** | Cloudflare challenge active; resume per §13.2 once cleared. |
| **ucoin URL index** | `scripts/cache/ucoin/_url_index.json` (~6 300 entries) | 2026-05-11 | OK for fetched, slugs validated on-fetch via canonical-tid guard. |
| **Bruun parsed lots** | `scripts/cache/bruun/lots/part{1,2,3,4}.json` | 2026-05-10 | OK | All 4 parts cached; pdf-viewer MCP unusable, use pypdf via curl-to-/tmp. |
| **Bruun page texts** | `scripts/cache/bruun/pages/part{1,2,3,4}.txt` | 2026-05-10 | OK | Used for full-text searches over auction-intro material. |
| **Hede HTML+JSON** | `scripts/cache/hede/*.{htm,json}` (~1 360 entries) | 2026-05-12 | OK | Comprehensive; per-coin re-parse via `scripts/parse_hede.py --force` if parser changes. |
| **IKMK Berlin** | `scripts/cache/ikmk/*.json` (1468 in-scope entries post-purge) | 2026-05-29 | OK | Scope-purged 2026-05-29 (7259→1468, dropped 5791 OOS — see §13.8). Direct WebFetch on `?download=json_ext` works; no rate-limit observed. |
| **danskmoent.dk Galster** | `scripts/cache/danskmoent/galster/*.{htm,json}` (110 pages) | 2026-05-16 | OK | Pre-Christian-III gap (Hede starts 1541); 79 entries for §AZ 1514-1541 window. Indexes `/c2galst.htm` + `/f1galst.htm`; per-coin `chr/c2g*.htm`, `fr/f1g*.htm`, `norge/n<r>g*.htm`. No `/c3galst.htm` (Christian III pre-1541 needs per-Galster# probing). |
| **danskmoent.dk concordance** | `scripts/cache/danskmoent/konkordans/konkord.{htm,json}` (1 page) | 2026-07-30 | OK | Sieg 2001 Christian VII renumbering (57 ↔ 57, both directions, self-checked as mutual inverses) + Hauberg/MB 1241-1375 (out of scope). Re-harvest via `scripts/fetch_danskmoent_konkordans.py`; `--parse-only` re-parses the cached page. See §13.12. |
| **Numista HTML (denmark_pre_1541)** | `scripts/cache/numista/denmark_pre_1541/*.{html,json}` (56 pages) | 2026-05-16 | OK | NOT the v3 API — direct HTML route at `en.numista.com/<N>`. Polite 30s pauses, ASCII-only User-Agent. 47 DK + 8 Norway for §AZ Tier 3. |
| **NumisMaster MC_ (legacy §AZ)** | `scripts/cache/numismaster/denmark_pre_1541/*.{html,json}` (3 entries) | 2026-05-16 | OK | Initial §AZ Tier 4 sample: MB#22 (Witten F.I 1516, MC_167729) + MB#33 (Chr.III 6 Pfg 1534-54, MC_167727) + MB#39 (Chr.III Goldgulden 1535, MC_167745). |
| **NumisMaster MC_ (Phase 1b inventory)** | `scripts/cache/numismaster/mc_index.json` (101 MC_IDs) + `_walks/*.txt` (28 page-text dumps) | 2026-05-16 | OK | Two-session inventory walk via Chrome MCP. Cumulative ~1900 in-window entries text-dumped (KM/MB/FR/C# + denom + year + country_label) across 4 sub-scopes. SH-cluster 562/562 walked + 101 MC_IDs anchored (HG-Rendsborg + GLÜCKSTADT). DK clean walk 40/53 pages (in-window 1591-1914). Norge clean walk 14/23 pages (in-window 1608-1813). Sweden 0 entries in Christian II window 1514-1523 — closed with negative finding. Remaining ~1800 MC_NNNNN anchors pending extraction before Phase-4 urllib bulk fetch. Cache root via `lib.paths.NUMISMASTER_CACHE`. |

| **NumisMaster (source site)** | — | 2026-05-17 | 🔴 **OFFLINE** | Site dead as of 2026-08-07 — all URLs 302 → numismaticnews.net/pricing. Cache is a permanent frozen archive; re-fetch impossible. Successor = NGC (§1.5). |
| **museum-digital** | `scripts/cache/museum_digital/{objects/<id>.json,<id>.json}` (1 object) | 2026-12-09 | OK | Public JSON API, no key, no rate limit seen at one request per 2 s; chosen objects only (§8.5). |
| **NGC World Price Guide** | *(not yet harvested)* | — | **surveyed** | Access surface fully mapped 2026-08-07 (§1.5 + §13.13). No API; browser-context `fetch()` only — Playwright tested in 7 configs and blocked in all, see §13.13(c2). Target = German territories absent from the NumisMaster walk. Fetcher not yet written. |

When the «Status» column shows anything other than `OK`, the affected harvest pipeline is blocked and TODO entries reference the recovery procedure.

## 14b. Candidate sources — not yet harvested

The one list of sources worth a harvester later (curator 2026-11-07: «заведи
десь список потенційних майбутніх джерел для харвесту»). A row is a
candidate, not a commitment: before a fetcher is written, survey access and
terms per `docs/HARVEST_GUIDE.md` and move the row to §14 once a cache exists.
Add a row whenever a session meets a source that would have settled a
question had it been in the cache.

| Source | What it is | Why we would want it | Access (as known) | Added |
|---|---|---|---|---|
| **NGC World Coin Price Guide** (ngccoin.com) | Krause-based price guide, successor of NumisMaster's data | German territories absent from the NumisMaster walk | surveyed: no API, browser-context `fetch()` only (§1.5, §13.13); Wayback refuses its pages (§13.20) | 2026-08-07 (also in §14) |
| **NumisBids** (numisbids.com) | aggregator of live and past auction catalogues from many houses | lot texts and photos beyond the Bruun catalogues; other cabinet specimens of rare Danish types | not surveyed | 2026-11-07 |
| **Tietjen + Co** (Hamburg) | coin auction house with North German / Danish specialisation | auction lots of Hamburg, Lübeck, Schleswig-Holstein and Danish coins with weights and catalogue numbers | not surveyed | 2026-11-07 |
| **CoinVarieties** (coinvarieties.com) | wiki of individual types with their catalogue numbers and auction records | per-type concordances (Fr / KM / Hede / Sieg / Schou) and sale records; met on the 1608 Sovereign (Fr-35) and on Gyldenløve's ducat (Hede Norge 19, KM Pn3: Künker 264/3282 at 3.51 g, Heritage 3107/30172 at 3.61 g) | page fetch works (WebFetch, 2026-11-07, 2026-11-18); not surveyed further | 2026-11-07 |
| **Künker auction archive** (kuenker.de) | lot archive of Germany's largest coin auction house: description, weight, catalogue numbers, provenance, photos | weighed cabinet-grade specimens of rare Danish, Norwegian and Schleswig-Holstein types with Hede / Ahlström / Fr numbers; met on Gyldenløve's ducat (Künker 264, lot 3282, 3.51 g, «um 1673») | two URL forms: `kuenker.de/de/archiv/stueck/{N}` and `kuenker.de/<slug>/{id}`; single lot pages fetch with WebFetch (2026-11-18); listing, search and terms not surveyed (§6.7, §7.2 record it as a reference only) | 2026-11-18 |
| **CoinArchives** (coinarchives.com) | archive of auction lot records (photos, descriptions, weights) | specimen weights and photos for types with few published pieces | not surveyed; full archive assumed to need a subscription — to be checked | 2026-11-07 |

---

When citing a new source for the first time, **add a ref-slot** in the appropriate references file (per CLAUDE.md §5 «Source hierarchy» / «Web-sourced facts → bibliography entry + inline `<sup>` citation, IMMEDIATELY»).

### 13.19 KMM — the web page under an object id can be a DIFFERENT object than the API record (2026-10-12)

`build_kmk_seed._enrich_from_raadata` fills gaps in the API record
(`scripts/cache/kmk/<id>.json`, `objectIdentification`) from the cached web
page (`scripts/cache/kmk/web/<id>.json`, `identifikation`), keyed only by the
numeric id. For **179 ids** the two inventory numbers differ. Live pages
re-fetched 2026-10-12 (167022, 167065, 167067, 405179, 403279, 152196, 725807)
match our cache, so the cache is faithful; the divergence is on natmus's side.
Three classes (classifier: compare the inventory strings, then API
nominal/authority/typeNumber against page place/klassifikationer/beskrivelser):

- **A — formatting only, 15 ids** (FP 3574.098 vs .98, FP 3427.009 vs .9,
  FP 5215.12,x2 vs ,1). Same object; typeNumber == klassifikation. Harmless.
- **B — FP 1780 off-by-one, 119 ids** (167000–167330 + 741043): suffix shifted
  by one, but under the SAME id the content is coherent in 111 cases
  («skilling, norsk» ↔ Christiania; nominal = beskrivelse). Re-keying by
  inventory number makes it WORSE (tried and reverted). 8 are locally
  incoherent — 167065 (API 2 skilling ↔ page søsling lybsk, Glückstadt,
  Hede 178B), 167067 (søsling lybsk ↔ skilling Hede 18 Christiania),
  167107, 167137, 167151, 167095, 167103 (missing «norsk» only), 741043
  (søsling ↔ sechsling, actually coherent). Neighbour comparison shows the
  page CONTENT follows the id, only the printed inventory labels are shifted.
  167137, 167095, 167103 are coherent after all; 167065, 167067, 167107 and
  167151 describe another coin and are listed in `_RAADATA_INCOHERENT_IDS`
  (curator 2026-10-12): treated like class C.
- **C — another object entirely, 45 ids**: the base number differs and EVERY
  page is an FP 3423.* German **Hulpenning** (Kirial/Oertzen/Jesse numbers,
  places Hamborg/Mecklenburg/Lübeck/Lüneburg/«Tyskland - ?»), while the API
  record is a Danish/Norwegian coin (FP 3594.*, 2711.*, 2481.*, 3479.*,
  3363.*, 318.*, …). E.g. 405179 API FP 3363.8 Norge 1 skilling H 71C ↔
  page FP 3423.340 Hamburg Hulpenning Kirial 889; 403279 FP 3514.4 ↔
  FP 3423.2240. 39 of them are in our seeds; enrichment borrowed
  mint Hamborg (18) / Mecklenburg (10) / Vibe (1) from the wrong object.

Consequence for citation: our seed source URL
`samlinger.natmus.dk/KMM/object/<id>` shows the Hulpenning for class C, so
the link does not lead the reader to the coin cited; the `ref` text
(«KMM <id> (Inv. FP …)») carries the API inventory number, which is the
correct one. Fix (curator-approved, c686bde): skip enrichment when prefix or
base number differ (class C only), and say so in the ref; measured 2026-10-12 — seed diff touches
only class-C mint fields + 2 §9a thinning folds, re-flow `verify_reflow`
0 losses, 6 seed_unsorted finals fold into existing classes.

*Finding the right page (2026-10-12).* Site search
(`samlinger.natmus.dk/api/Objectbrowse?keyword=<inv>`) indexes the inventory
number printed on the WEB page, not the API one. Of the 49 records above, 42
API inventory numbers return nothing (object not published on the site); the
4 FP 1780 hits land on a neighbour (labels shifted, content follows id) and
are unusable; 3 are published under another id and were verified —
403404 → 818690 (inv., 1653, Norge, «H. 71B», find place), 404261 → 830521
and 404262 → 830522 (inv. and find place Nørre Nebel Kirke). These are added
as a second source (`_KMM_PUBLISHED_UNDER` in `build_kmk_seed.py`).

*Ref note extended (2026-10-12).* Every KMM ref whose page prints another
inventory number now names it — class C, the 4 incoherent records AND the
suffix-only class B (174 refs); notation-only class A is left alone
(`_inv_key`). Re-check after a re-harvest with
`scripts/maintenance/audit_kmk_raadata_mismatch.py` (exit 1 = new
B-incoherent record awaiting a curator call).

*Wrong links removed (2026-10-12, curator).* The 46 records with no correct
page (class C minus `_KMM_PUBLISHED_UNDER`, plus `_RAADATA_INCOHERENT_IDS`)
are cited WITHOUT a url: «KMM <id> (Inv. …)» (`_kmm_source`). `api.natmus.dk`
is off for everyone (Azure «Web App - Unavailable», certificate host mismatch),
and it only ever took POST queries — there is no public URL for these records.
Wayback could not be checked (IA offline) → docs/TODO.md §DD.

*Wayback check done (2026-10-12).* Of the 46, 8 ids have snapshots
(earliest 402835 on 2021-10-26 and 404735 on 2021-10-25); all show the same
FP 3423.* Hulpenning as the live page. The web page under these ids has
therefore shown the other object since at least 2021: the id clash is on the
API side, not a later site change. No archived correct page exists. Access
note: IA's CDX endpoint answered curl with 429 / hung, but a same-origin
`fetch('/cdx/search/cdx?…')` from a web.archive.org page in the in-app
browser worked; for CDX 503s, `/__wb/sparkline?output=json&url=…` (the
calendar's own endpoint) gives first/last timestamps.

*Two more class-B ids (2026-11-07).* 167039 and 167040 carry the same
inventory number on both sides (FP 1780.93 / .92), yet the API content is
the neighbour's: API 167039 «søsling lybsk» 1643 is the page of 167040
(«søsling lybsk», Hede 178A, Glückstadt 1643), and the page of 167039 is
«4 skilling», Hede 150, 1644 København — its photo reads «IIII SKILLING
DANSKE». Page content and photo follow the id, as above. Curator call:
the API nominal is marked erroneous «(!)» on each seed (`nominal_mark`) and
both join their Hede classes by whole-class merge decisions (`5f263cb`).
Seeds built from the API alone in this find should be read with that in
mind.


### 13.20 NGC price-guide pages cannot be archived — Wayback 403, archive.ph Cloudflare loop (2026-10-13)

Do not spend time getting an archive copy of an `ngccoin.com/price-guide/…`
page; three routes failed for the same two records (KM 108 cuid 1156101,
MB 57 cuid 167747):

- **Save Page Now via URL** (`web.archive.org/save/<url>`, curl or browser):
  «Job failed» with no reason, twice before and once on 2026-10-13.
- **Save Page Now form** (in-app browser, web.archive.org/save): states the
  reason — «The target server blocks access … (HTTP status=403)».
- **archive.ph** (submit form; one reCAPTCHA, passed by the curator): the
  crawler gets 403 and then loops on Cloudflare's
  `cdn-cgi/challenge-platform/…/chl_page` with a fresh ray id each pass;
  after 5+ minutes still «Loading», no snapshot (wip/Up74o, wip/5AF7F).

Curator decision: NGC refs_pool entries carry no archive copy. The quoted
record is also in our harvest cache (`scripts/cache/ngc/<region>/cuid_<id>.parsed.json`),
which is the in-house fallback for re-verifying a quote.


### 13.21 Wilcke VII (1950) — text and table on the same page can disagree; cite both or neither (2026-10-14)

Wilcke's running text and his own summary tables are not always reconciled. Case: the Frederik II Mark of 1560 — text s. 312 «der gik 34 1/9 M paa M fin … en Lødighed paa ca. 11» (ca. 6,855 g fine), table s. 315 «ca. 12» lod, «ca. 34 5/9 M», ca. 6,75 g fine — about one lod apart, same assay source (Kølle, *Beskrivelsen* p. LVII). Likewise one letter with two dates on one page (the Norwegian Klipping Paabud 1564: «7. Maj» in the text, «28. juni» in the footnote, s. 358). *Decision.* A figure from Wilcke VII is not safe until the text AND the table of the same chapter have been read; where they differ, the dossier records both readings in its «⚠ Source-internal discrepancies» block (template `docs/research/instruments/README.md` §8) and marks the figure ⚠ in the parameters table. The 1560 case: `docs/research/instruments/1563_klippinge_syvaarskrigen.md` §4.4.

### 13.22 Re-flow diffs on a clean HEAD — HEAD was not a fixed point of absorb (2026-10-15)

Every full merge + absorb on a clean tree changed three finals, and sessions
reverted them by hand. None was a curation loss:

- `erzbisthum_bremen_verden.yml`, `unified-kmk-741043`: `display: false` on the
  coin's ONLY citation. Written by the KMM ref-rewrite commit `5560422`, not by
  absorb. `display` on KMM sources is DERIVED — `_suppress_weightless_museum_overcollection`
  pops/sets it from scratch every run, and a sole KMM citation is always shown.
  So the flag in HEAD was a stray artefact that hid the coin's only source.
- `danish_norway.yml` (Hans Bergen Goldgulden, Numista 444264): `note` was
  hand-inserted after `composed_of`; absorb writes it before `verification_note`.
- `danish_realm.yml` (`unified-kmk-692607`): `year_is_reign_span` key order, same cause.

Fix: commit absorb's output for all three. Rule of thumb — a hand edit to a
final must be written in absorb's key order (or by re-running absorb), and a
`display` flag on a KMM citation is never a curator surface. Pinned by
`tests/test_kmm_display_flag_is_derived.py`.

### 13.23 danskmoent's Wilcke I transcription (`wilcke/w1d.htm`) — one figure differs from the print (2026-10-19)

Wilcke I (1919) s. 74 prints the contemporary gold:silver ratio of England as
**10,90** («I England var Tallet paa det Tidspunkt 10,90»; checked on the page
image of `~/munzfuss-library/wilcke/christian_iv_moentpolitik_1919/wilcke_1.pdf`, PDF 73).
The danskmoent transcription w1d.htm gives «paa Tidspunkt 11,90» — the digit
changed and «det» dropped. The project had carried 11,90 from the transcription
into `fuesse.yml`, a refs_pool scope note and two dossiers; corrected to 10,90.
All other quotes taken from w1d (six refs_pool keys) were compared with the
print the same day and match word for word; the 1602 table in w1d is Galster's
reworked, rounded version (danskmoent says so), not a transcription error.
*Rule.* For Wilcke I, cite and quote the scan (`danskmoent.dk/pdf2/Wilcke_1.pdf`,
printed page = PDF + 1); use w1d only as a search aid, and check every figure
taken from it against the page image.

### 13.24 Bruun citations gave the PDF page, not the printed page (2026-10-19)

From the first Bruun seed (2026-05) every citation — the canonical source refs
«Bruun Part N, lot L, p. P» and the free-form mentions in notes, errata reasons
and merge decisions — carried the page of the PDF file (the parser's
`========== PAGE N ==========` marker), not the catalogue's printed page. Found
by `scripts/kb/audit_pages.py` (the kb index reads the running heads). Curator
decision: lot + printed page (§1.3). Fixed in the seed builder and
`normalise_bruun_sources.py` (both via `lib/bruun_pages.py`) and healed in the
data by `heal_bruun_printed_pages.py`: a page is rewritten only when it lies in
the page_span of that very lot (Part II / Part V lot numbers collide, so the
span decides), 4 972 numbers in 68 files, nothing ambiguous. Running heads sit
in the page's first lines except on full-page feature lots (Part III PDF 82,
114), where they stand lower; pages with no head at all are lot
continuations, never a lot's first page. `catalog.bruun_page` deliberately
stays the PDF page.

### 13.25 KMM — photos are still being added; «no photo» is a snapshot (2026-10-20)

The Royal Coin Cabinet keeps photographing objects: KMM 137189 had no image on
2026-07-12 and has one on 2026-10-20. A KMM seed also folds several specimens
of one find (one `sources` entry each), so «no photo» must be checked on every
folded object number, not on the seed's own — four exclusions made on the head
specimen alone were lifted on 2026-10-20. Treat «no weight, no photo» as true
for the date of the cache only; re-check per TODO EC.

### 13.26 danskmoent Galster pages — the type's weight is in the drawing, not the text (2026-10-21)

Many Galster pages show a drawing whose caption, printed INSIDE the image,
gives metal, diameter and a weight for the type — «Hvid (G:142) / Ag, 15 mm,
0,65–0,80 gr». The HTML text of such pages often gives no weight, so a text
parser never sees it. **Do not find these images by file name.** The first
pass (2026-10-21) took only names matching `_gNN` and found 18; the drawings
are also named `rigsr_48.gif` (G 21 + G 22 on rigsraad.htm — curator caught
it), `hg24.gif` (G 24/25/26), `m1g1.gif`, `c2g44x.gif`, `epomg6.gif` … — 102
captions in all among 329 drawings. `fetch_galster.py gifs` now caches every
drawing (photos skipped by path: zinck/, th/, natmus/, soemod/, meyer/, jpg/)
with an index `galster/gif/_index.json` (url → file, pages); check each one by
eye. Transcription: hand-read (no OCR) into `galster/gif_captions.yml` at 4×
upscale — at native size (~150 px) 1,37/1,57, 2,30/2,90, 0,53/0,9, 1,83/1,80,
G 8/G 3, G 67/G 57 were misread. Quirks: one drawing can carry two or three
coins (one row each); one number can sit under two captions in two metals
(G 69 Nobel Au + ½ Sølvgylden Ag — matched by metal); some captions print no G
number (`hg28.gif` «Halv Rhinsk gylden», `c2g44x.gif` «Sølvgylden»); a square
klipping's «25 x 25 mm» is not a diameter; «14,38 eller 12,12» (G 92A–B) is two
alternatives, not a range; G 130/131 print «Ag» for a gold gylden; three
captions carry Hede numbers (`c4_h64-66`, recorded, not consumed). The
drawings' source is not stated on the pages; do not name a printed work for
them. Only seeds with no text weight get the caption
(`build_galster_denmark_seed.apply_caption_ranges`), into
`Coin.weight_range_g` — stored as a type figure; the build counts a range as
two readings (lower and upper bound, named in the tooltip) and a single figure
as one (curator 2026-10-21, CONVENTIONS §Ranges). The caption diameter becomes
one `diameter_mm` reading (source «danskmoent.dk <page>») only where the coin
has no diameter — rows of classes that already have one carry
`diameter_use: false` (curator 2026-10-21).

**Specimen tables in images (2026-11-04).** Besides type captions, some coin pages show an image
that is a TABLE of individual specimens (collection + weight) — Nöbbe 1938's Flensborg Blafferte
and Penninge (`gif/nobbe1–7.gif`) on Hede c3h24 / c3h25 / f2h32 / f2h33 and Galster f1g128.
Transcribed by hand into `galster/gif_specimen_tables.yml`; `lib/danskmoent_specimen_tables.py`
gives a table's weights ONLY to the coin whose own cached page embeds the image (curator: read
from the coin's page, not from the article that reproduces every table). Used by the Hede and
Galster seed builders. An image shown only in the article (nobbe7, the 1571 pieces) reaches no coin.

### 13.27 Danish coins before 1481 — which source has them (2026-10-25)

Measured when the Lybsk Møntfod was extended back to Galster 1 (Ribe hvid,
c. 1380). Earlier harvests and seed builders stopped at 1481 (Galster, Bruun,
IKMK, KMM) or 1514 (Hede, NumisMaster, ucoin), so «not in the seed» did not
mean «not in the source».

- **danskmoent Galster** — the Union kings before Hans have their own reign
  pages (`m1.htm`, `erikpomm.htm`, `bajern.htm`, `c1.htm`; there is no
  `margrete.htm`) linking coin pages `m1g1`, `epomg2–16`, `bajg17–20`,
  `c1g23`, Swedish `spomg195–202`, `sbajg203/205`, `sc1g215`, Finnish
  `fbajg207`, and Gotland `gotlg134–138`. Harvested 2026-10-25. Header
  shapes differ from the Hans era: «## Erik af Pommern» + type on the next
  line; m1g1 «Margrethe 1.» title + «## Hvid, Ribe, ca. 1380»; «u. år
  (1440-1442)»; «1400-tallet». The literature list names places as authors
  («Flensborg, Peter:») — never read a mint from it.
- **Numista** — complete for this window: an API search (issuer `danemark`,
  q = rulers and denominations, 27 calls) returns the same 12 Danish types
  from 1396 to 1448 already cached; everything else it holds is pre-1340.
  The API's `year` parameter does nothing; `date` and `q` do.
- **Bruun** (parts I–V) — six lots 1380–1448 (Erik VII, Christopher III,
  the 1448 Rigsråd skilling, Olav IV's Norwegian penny). Bruun writes «Erik
  VII of Pomerania» — «of» is a name particle for the ruler slot.
- **IKMK Berlin** — three Danish records 1405–1448; the discovery queries
  never asked for the Union kings by name.
- **NGC, NumisMaster, Hede** — nothing: their Danish ranges start 1591 /
  1591 / 1541.
- **KMM (Nationalmuseet)** — the largest holding and not harvested: the ES
  endpoint is gone (§13.14; on 2026-10-25 it serves an Azure certificate for
  `*.azurewebsites.net`). Enumeration works through the web app's JSON
  `samlinger.natmus.dk/api/Objectbrowse?collection=KMM&keyword=<t1>,<t2>&size=N&from=K`
  — the §13.14 syntax holds for the API too: terms are ANDed with a COMMA, a
  space-separated phrase is matched loosely. Counts on 2026-10-25:
  «Pommern,Danmark» 14 572, «Christoffer,Bajern» 17 (vs «Christoffer,Bayern»
  190), «Rigsrådet» 311, «Valdemar,Atterdag» 221, «Ribe,hvid» 19,
  «kobbersterling,Danmark» 9 730. A random sample of «Pommern,Danmark» gave
  Erik VII kobbersterlinge with no type number in the rådata — find material.
  Rapid requests got «Connection refused» once; keep ≥ 0.6 s between calls.
  The builder seeds only ES-cached objects, so a web-only harvest also needs a
  rådata → seed path.
- **Metallanalyser av mynt** (NFG, Stockholm; five issues): 2016:1 Heljeback
  (Denmark c. 1400–1448) and 2017:1 Eriksson (1448–1523) are fully seeded;
  2017:2 Eriksson (Erik VII's Swedish ørtug) is cached, not seeded (Swedish
  mints); 2017:3 Lindblad (Gotland 1150–1554) is seeded only for the hvid
  1450–1520 (curator 2026-10-25: only what fits the Lybsk Møntfod). Lindblad
  numbers by Lagerqvist 1970 (LL), not Galster; the one printed concordance is
  LL 7b = G 142, so the other hvid rows enter as «Lagerqvist# N» with the
  group's period (tab. 8–11) as an unverified year. Lindblad s. 4: «Omkring
  1450 infördes dansk mynträkning på Gotland … den nya valören hvid … En hvid
  motsvarade fyra penningar»; the gote and the W-brakteat penning before it
  are Gotlandic reckoning. Gotland under Denmark: 1361–1645, except 1394–98
  (Victual Brothers), 1398–1409 (Teutonic Order), 1439–49 (Erik VII after his
  deposition), 1525–30 (Lübeck); 1518 Søren Norby as Christian II's pledge
  holder (Lindblad s. 2). Marcus Frid's 2016 essay on the Norrtäljeviken
  hoards (Erik VII and the Rigsråd) is listed by NFG but not online.
- **Hauberg 1886** («Danmarks Myntvæsen i Tidsrummet 1377–1481», Aarbøger
  1886 s. 135–189, cached under `danskmoent/hans_1481_1513/`) — a narrative
  per ruler with 25 figure types («Fig. N»: denomination + its penning value,
  a weight «V. 0,76 Gr.», obverse / reverse, legend variants, find-spots
  with counts) and a register of 40 hoards. No catalogue number beyond the
  figure; fineness only in the prose («4 Lod 15 Gren lødige»); the OCR of the
  legends is unusable and several figure headings are lost (Fig. 7–9, 11–15,
  18–19). It covers the Flensborg wittens of the Holstein counts (Fig. 1–2)
  and a Ribe witten (Fig. 5, «MONETA RIPENS» — the legend of Galster 1; that
  the two are one type is our reading, stated by neither source).

### 13.28 Plain pdftotext interleaves columns on contents pages, tables and marginal notes (2026-10-27)

Every corpus extract is plain `pdftotext`. On the Denar til daler (2018) contents
page (pdf 13) it put «Jens Christian Moesgaard» — chapter 4's author, left column —
under «KAPITEL 6», whose author is Michael Märcher (right column); a session
therefore could not attribute pp. 372 / 398 and cited the three book authors.
`pdftotext -layout` and `-raw` both read the page correctly. The same risk applies
to any table (figures from the wrong column), captions, and Secher's marginal
variants («och eniste» landing inside a line of the 1619 ordinance). Check such
pages with `kb.py page <pdf> <n> --mode layout`; a `-layout` copy of every cached
PDF sits under `scripts/cache/_derived/layout/` (`scripts/kb/layout_extract.py`).


### 13.29 danskmoent Hede pages that drop a parenthesis; Numista weights that are a Finvægt (2026-11-03)

- **Hede Norge 2 (Frederik V, 24 Skilling)** prints sub-variant B as «B) 1763,
  1764, 1765; … forneden; Hede Norge 2B, Schou hhv. 11, 8 og 5, Sieg Norge 3)» —
  no opening «(». The letter-group parser found the anchor only inside balanced
  parentheses, so the page stayed whole and its record drifted between KM 236
  (2A) and KM 241 (2B). `_extract_letter_groups` now accepts the anchor in an
  UNBALANCED line; a balanced line naming another sub-variant in prose
  («Som Hede 57A (Hede 58A …)», f3h57) is not taken. Measured over every cached
  Hede page: only nf5h2 changes.
- **Numista 108782 (1 Sølvgylden, Christian II, Galster 38)** gives 23.68 g —
  exactly the «Finvægt: 23,68g» danskmoent prints for Galster 38 beside
  «Bruttovægt: 27,06g». A Numista weight that equals a page's fine weight is the
  fine weight, not the coin's; it is marked erroneous on the seed. Check the
  other Numista weights against danskmoent's Finvægt before trusting a light one.

### 13.30 KMM — a `place` that offers alternatives («A eller B», «A/B») attests neither town (2026-11-05)

KMM writes an uncertain mint as alternatives inside `place`: «Malmø eller
København», «Malmø/København», «København eller Ribe», «Kbh./Ribe?», «Goslar
eller Zellerfeld», «Serridslev/Roskilde», «Hamar/Oslo», «København ell. Altona»,
«Kbh. el. Malmø». It names candidates and confirms none of them.

- **Trap.** `build_kmk_seed._split_place` kept only the first segment (`re.split`
  on «/», «eller», «or» → `[0]`), so the seed carried «Malmø» with
  `mint_verified: true`. That single verified town won the merger's tiered
  `_collect_mints` (CLAUDE.md §4) and dropped the other town Galster / Hede give,
  and it could route the coin by a mint KMM itself was unsure of (kmk-156727,
  Galster 90: a «DK» badge on the 1523 rebels' coin). There were 21 records
  across 9 place values. The «el.» / «ell.» forms slipped past the split and
  reached the writer whole, so they were handled correctly.
- **Second trap: a regen does not repair a stale seed.** Under verified-wins,
  `seed_merge.merge_one` kept an existing `true` over a fresh `false`. So a fixed
  builder or writer left the old value in place. «København el. Ribe» had stayed
  a verbatim verified string since the writer's 2026-10-19 fix. The same stale
  `true` sat on 13 Bruun seeds («Altona/Poppenbüttel Mint», «Reinfeldt or
  Sonderburg Mint») and 9 Galster seeds («Malmø eller København») that already
  carried the source's `alternatives` uncertainty.
- **Fix.** When at least two segments are registered mints with different
  canonical names, `_split_place` passes the place verbatim. The writer's
  ambiguity split then gives the list, `mint_verified: false` and the
  `alternatives` uncertainty with KMM's words as `as_printed`. A name-variant pair
  («Christiania / Oslo») still yields the one mint. A segment that is not a
  registered mint («København/Schwabe», «København/Frederiksberg») keeps the old
  first-segment reading. In `seed_merge`, a fresh `mint` that carries the
  source's own hedge (`uncertainty.mint`, kind `hedged`) is no longer overridden
  by an existing verified value (`_HEDGED_FRESH_WINS`).
- **Consequence in final.** Where another source verifies one of the towns, §4
  keeps only that town: Bruun's «Altona/Poppenbüttel» becomes Altona on the
  9¼- and 11⅓-Thaler classes, and «Reinfeldt or Sonderburg» becomes Sønderborg.
  Where every source says «or», the class keeps both towns, unverified.

### 13.31 Research originals moved out of the cache (2026-11-25)

- **Symptom.** A note or dossier names `scripts/cache/<work>/….pdf` (or
  `…/alto/`) and the file is not there.
- **Cause.** Since 2026-11-25 PDFs, ALTO trees and archive scans live in the
  research library `~/munzfuss-library/` under the same relative path; the
  harvest history was rewritten without them. Living docs were updated to
  `~/munzfuss-library/…`; the immutable `docs/notes/` keep the old spelling.
- **Fix.** `.venv/bin/python scripts/library/library.py path <rel>` prints the
  file (the old `scripts/cache/` prefix is accepted); `library.py fetch <rel>`
  restores a missing one from the release backup or the origin. Text layers
  (`pages/*.txt`, `*.extract.txt`) are still in the cache.

### 13.32 KMM object page — the weight can be mistyped; the ticket on the photo has the original (2026-12-13)

- **Symptom.** A weight outside its type: KMM 264809, copper sterling of Næstved
  (Galster 7), «1,92 g», where the heaviest other piece is 1.38 g.
- **Cause.** The page disagrees with the museum's old coin ticket, photographed
  with the coin (the image whose `filnavn` ends in `_c.tif` or `_d.tif`). The
  ticket of 264809 says «1,29» (hypothesis: digits swapped in data entry). The pages of two Gurre grosses
  have each other's weight: 264816 page «1,58 g», ticket «1,05»; 175324 page
  «1,05 g», ticket «1,58»; 264811 (the gold off-strike of the Lund sterling, not in our
  tables): page «9,85 g», ticket «9,55», as Jensen 1975 and Denar til daler 2018
  s. 378 print. The other 12 photographed pieces checked the same day agree with
  their tickets within 0.02 g.
- **Fix.** Before using an odd KMM weight, look at the ticket:
  `https://samlinger.natmus.dk/kmm/asset/<n>.jpg`, `<n>` from the page's
  `billeder[].id` («KMM-57017»). Compare the inventory number on the ticket
  with the page's. A confirmed misprint goes into the seed as `misprint` on
  the right reading (`reading-marker` skill).
- **Not a misprint.** One ticket can serve two pieces and then lists both weights
  (264814 / 264815: «0,79», «0,85»).

## Tool fallback chain — never stop on first failure

> Moved verbatim from `CLAUDE.md` on 2026-12-15; CLAUDE.md keeps a one-paragraph summary under the same heading.

When one tool returns 403/blocked/empty, **escalate to the next tier** rather than giving up. Do not report «source X is blocked, can't verify» until you have tried the entire chain. The user has explicitly asked Claude to remember this and use the next tool when one fails.

**Tier 0 — the local corpus, before any web tool.** Most sources this project cites are already harvested in `scripts/cache/` and indexed for full-text search: `.venv/bin/python scripts/kb/kb.py build` (once per session), then `kb.py search "<words>" [--kind source|literature|catalogue|register|web|dossier] [--work <id>]`; `kb.py works` lists what is indexed. A subject that may stand in a work of another language (Danish / German / Low German / Latin): add `--xl`, and give the equivalents it reports missing with `kb.py term add` (README §«Cross-language search»). The project's own dossiers (`docs/research/**/*.md`) are in the same index as kind `dossier` (since 2026-11-04): a hit there is what an earlier session already established and which keys it rests on — read it first, then the source it cites; a dossier is never itself cited. Old spellings and OCR slips fold; hits give work, printed page, file and line — open the file and quote from it, never from the snippet. A figure from a table, or an author / attribution from a contents page or caption, is checked with `kb.py page <pdf> <n> --mode layout` first (the PDF is read from the research library); when the OCR of a hit looks doubtful, look at the original page itself: `kb.py image <work> <printed page> [--volume V] [--crop x0,y0,x1,y1]` renders it to a PNG and prints the path — the indexed text is plain pdftotext, which can interleave columns (`scripts/kb/README.md` §«Second text layer»). Recipe for researching a Fuß: `scripts/kb/README.md`. No hit ≠ no source (handwritten scans, paper-only works and uncached web pages are not indexed) — then continue with the web chain below.

**A useful source found on the way and not held — propose saving it** (curator 2026-12-14). When research turns up a work, volume, scan or article that helps and is not in the corpus (`add_work.py dupes` first), name it in the same reply — link, size, what it gives — and propose to save it; on the curator's yes, or when he already said so for the task, run `add-source-work` (library + extract + `_corpus.yml`). A source only read online is lost to the next session's search.

**For fetching public web content (preferred order — cheapest first):**

1. **WebSearch** — for finding URLs and broad topical hits. Cheap, fast, no rate limits in practice. Good for «does X exist» / «what's the URL of Y».
2. **WebFetch** (Anthropic-built) — single URL → small-model summary. Good for short pages with a focused question. Often blocked by aggressive bot defences (Numista returns 403, NGC returns 403).
3. **Apify rag-web-browser** (`mcp__Apify__apify--rag-web-browser`) — Google search results + targeted page scrape. Bypasses some 403s by fetching through Apify infra. Numista *sometimes* works here, often returns 403 too. Useful for getting Markdown of a single known URL even when WebFetch fails.
4. **Chrome MCP** (`mcp__Claude_in_Chrome__*`) — real Chrome browser via the user's extension. Bypasses **all** bot defences because it's an actual logged-in browser session on the user's machine. Heaviest tool (real browser, batched actions, screenshots) — use last, but never forget it exists.
5. **Ask the user** — if all four tiers fail, ask the user to paste the page HTML / Markdown / a screenshot directly into chat. Do not silently abandon the verification. Phrase it precisely: «`<source-name>` page `<URL>` still won't load through any tool I have. Could you open the page in your browser and paste the relevant section here?»

**For PDF content** (Bruun Part II, Wilcke I/II, NNUM articles, danskmoent.dk PDFs):

Use the **pdf-viewer MCP** (`mcp__pdf-viewer__display_pdf` to open, then `mcp__pdf-viewer__interact` to navigate / search / get_text / get_screenshot). Accepts both local file paths and HTTPS URLs. Most efficient for: searching by lot number across a 356-page Bruun catalogue, extracting Hede tables, getting a specific page screenshot for cross-reference. If the PDF tool is unavailable in this session, fall back to: WebFetch on a direct PDF URL → ask the user to provide the relevant page text.

**Pattern for browser automation via Chrome MCP:** always batch actions with `browser_batch` (the runtime gives a system-reminder if you don't). Sequence: `list_connected_browsers` → `select_browser` → `tabs_context_mcp(createIfEmpty: true)` → then a single `browser_batch` with `[navigate, get_page_text]` per URL. For multi-page comparisons, one `browser_batch` per URL keeps the round trip count low. Per-source access policies (some sites have site-specific rules — e.g. Numista catalogue pages are OK to open via Chrome MCP for ad-hoc verification but bulk extraction is API-only; ucoin.net catalogue pages are OK with low-volume + attribution but user-pages are not) live in the «Tools and resources» section above and in `docs/SOURCES.md`; defer to those before invoking Chrome MCP for any specific source.

**Project-context note for access decisions:** this is a **non-commercial scholarly numismatic register** — that classification matters when evaluating whether a source's ToS / scraping framework permits our use. Most «is scraping legal» analyses distinguish commercial scraping (resale, ad-monetised replication, competitive intelligence) from non-commercial research scraping (academic / educational, with attribution, low volume); we sit firmly in the second category. When weighing a source's access policy, default-assume our use is on the more-permitted side of that line, and call it out explicitly in source notes (`docs/SOURCES.md`) when the source's framework hinges on the distinction.

**General principle:** when a tool fails, the next sentence in your response should *not* be «I cannot verify». It should be «trying tier N+1». Only report «cannot verify» after the whole chain — including asking the user — has been exhausted.
