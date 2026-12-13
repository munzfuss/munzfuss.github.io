#!/usr/bin/env python3
"""Build the V2 entity-keyed KMK seed from the harvest cache.

Phase 3 (SEED) for KMM Copenhagen — the 8th harvested source. Consumes the
nation-scoped whole-record cache (`scripts/cache/kmk/<id>.json`, the museum
`_source` JSON) and writes `data/v2/seed/kmk/<entity>.yml` — Coin-schema
stubs (`fuss=seed_unsorted`) that flow through the existing cross-source
merger + Phase-4 classifier like every other source.

No separate `parse_kmk.py`: the cache IS typed JSON, so this builder reads it
directly. Field mapping follows `docs/KMK_HARVEST.md`.

Entity routing — mint city (`place`) → `classify_mint_to_entity` (precise);
when no mint, the Danish-language realm (`nation`) → `classify_nation_to_entity`
(coarse fallback, ~73% of records). Provenance recorded in
`entity_classified_via` ("mint" | "nation"). Records that resolve to no entity
route to `data/v2/seed/kmk/_unclassified.yml` for curator review.

§9 exclusions — `workDescription` of `Medalje` (medal) / `Regnepenning`
(reckoning jeton) are dropped (§9.2 exonumia). Era gate (mission lower bound
1481 / upper 1914) drops clearly out-of-scope records; undated kept.

Verified flags — KMM is a museum catalogue (§5 tier 2): when it populates a
field that field IS source-attested → `metal_verified` / `weight_rough_verified`
/ `mint_verified` true when present. KMM records NO diameter and NO fineness
(qualitative `materials` only) → both left absent.

Idempotent + merge-aware (`write_v2_seed` → `merge_seed`).

Usage:
    python scripts/maintenance/build_kmk_seed.py                 # dry-run report
    python scripts/maintenance/build_kmk_seed.py --write
    python scripts/maintenance/build_kmk_seed.py --write --limit 200
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib.paths import KMK_CACHE, PROJECT_ROOT  # noqa: E402
from lib import uncertainty as unc  # noqa: E402
from lib.v2_entity_classify import classify_mint_to_entity  # noqa: E402
from lib.entity_routing import route_entity_with_rules  # noqa: E402
from lib.mint_registry import (  # noqa: E402
    canon_for_alias, classify_nation_to_entity, display_for_alias,
)
from lib.v2_seed_writer import write_v2_seed  # noqa: E402
from lib.ruler_reigns import reign_window  # noqa: E402
from lib.note_extract import source_note  # noqa: E402
from fetch_kmk_web import load_raadata  # noqa: E402  (§DB web-rådata enrichment)

# Non-coin / exonumia object types (§9.2 medals · jetons · tokens; §9.3
# off-strikes; plus banknotes · dies · tools · misc). KMM's `workDescription`
# is a controlled vocab — a genuine coin LEADS with «Mønt» («Mønt», «Mønt,
# medalje», «Møntimitation», «Mønt, falsk» stay). Anything that leads with one
# of these object types — or contains «afslag» (off-strike) anywhere, incl.
# «Mønt, afslag» — is excluded from the coin table. (Verified 2026-06-09: ~637
# such records were rendering as phantom coin rows, ~332 of them nominal-less
# «(?)» rows — the KMM source has no denomination for non-coins.)
_EXONUMIA_WORKDESC_LEAD = (
    "medalje", "medaljør", "medaille", "jeton", "regnepenning", "andet",
    "seddel", "polet", "stempel", "plakette", "emblem", "relief",
)


# KMM `nominal` values that name an object type, not a denomination. Such a
# record can still carry workDescription «Mønt» (KMM 28296: a silver «LYKKE»
# amulet of Queen Alexandrine, 1912-1947, nominal «amulet») — §9.2 exonumia.
_EXONUMIA_NOMINALS = frozenset({"amulet"})


def _is_exonumia_nominal(nom: str | None) -> bool:
    return (nom or "").strip().lower() in _EXONUMIA_NOMINALS


def _is_exonumia_workdesc(wd: str | None) -> bool:
    w = (wd or "").strip().lower()
    if not w:
        return False
    if "afslag" in w:          # off-strike (§9.3) — also «Mønt, afslag»
        return True
    return any(w.startswith(lead) for lead in _EXONUMIA_WORKDESC_LEAD)

# Catalogue-author prefix in `typeNumber` → CatalogRefs key. KMM writes these
# heavily ABBREVIATED («H. 71» = Hede, «G. 23b» = Galster, «Sch 54» = Schou),
# often in a multi-field colon form («H: 134B; Sch: -», the «-» = not listed),
# and only sometimes spelled out. The prefix matcher therefore accepts both
# the abbreviation and the full name. Single-letter abbreviations are mapped
# only where unambiguous in the Danish-cabinet convention (H=Hede, G=Galster,
# L=Lange); ambiguous «S»/«B» are NOT mapped (Sieg/Schou, Behrens/Bergsøe).
# «Hbg» (Hauberg, medieval) + Welter/Behrens/Jesse/Fiala/Th(omsen) have no
# CatalogRefs slot → intentionally unmapped.
# A leading 4-digit number in a KMM `typeNumber` remainder is the catalogue's
# EDITION YEAR, not its index: «Hede 1978 nr. 119B» is Hede number 119B in the
# 1978 printing, «Lange 1908» is the 1908 edition with no number given at all.
# The bare `\d+` grab took the year, so 15 seeds carried `hede: '1978'` — a
# number that matches nothing, on the very field the cross-source merger keys
# on. One of them (kmk-174308, «Hede 1978 nr. 119B», Helsingør) therefore never
# merged into the Hede-119 coin that was standing right next to it, and its
# mint looked like an attestation with no member behind it.
#
# Recover the real index when the source gives one after «nr.» / «no.» / «#»;
# when it does not, emit NOTHING for that catalogue rather than the year — an
# absent index is honest, a year masquerading as one is not (§0).
_CAT_EDITION_YEAR_RE = re.compile(r"^(19|20)\d{2}\b")
# The index may be a range («no. 306-312») and may sit behind a comma, which the
# `[;,]` segment split would otherwise tear off into a fragment whose prefix is
# «no» — an unknown catalogue, silently dropped. `_join_edition_year_index`
# below rejoins that shape BEFORE the split; this pattern then reads it.
_CAT_INDEX_AFTER_YEAR_RE = re.compile(
    r"^(?:19|20)\d{2}\s*,?\s*(?:nr\.?|no\.?|#)\s*(\d+[A-Za-z]?(?:\s*-\s*\d+[A-Za-z]?)?)",
    re.IGNORECASE)
# «Lange 1908, no. 306-312» → «Lange 306-312» — applied to the WHOLE typeNumber
# before it is split on `[;,]`, because the split happens first and would put
# the year and the index in different segments. KMM prints 17 records in the
# «<catalogue> <edition-year>[,] no./nr. <index>» shape.
_CAT_YEAR_COMMA_INDEX_RE = re.compile(
    r"((?:19|20)\d{2})\s*,\s*(?=(?:nr\.?|no\.?|#)\s*\d)", re.IGNORECASE)


# «Lange 1, nr. 358E» / «Lange I, nr. 340» (VOLUME before the number) and
# «Schou 1524, nr. 126» (the coin's YEAR — Schou's own layout files types under
# their year) put a qualifier between catalogue and index that is neither an
# edition year (19xx/20xx, handled above) nor the index. The bare `\d+` grab
# took the qualifier: 60 Gottorp seeds carried `lange: '1'`, kmk-355601
# `schou: '1524'` (2026-10-09). When «nr.»/«no.» follows, the number after it
# is the index; drop the qualifier. Only for prefixes we map (Fiala is lifted
# earlier and keeps its own «<vol> nr. <n>» form).
_CAT_QUALIFIED_INDEX_RE = re.compile(
    r"\b([A-Za-zÆØÅæøå]+)\.?\s+(?:\d{1,4}|[IVX]{1,4})\s*,?\s*(?:nr\.?|no\.?)\s*(?=\d)",
    re.IGNORECASE)


def _drop_index_qualifier(m: re.Match) -> str:
    prefix = m.group(1)
    if any(rx.match(prefix) for rx, _ in _CAT_PREFIX):
        return f"{prefix} "
    return m.group(0)


def _join_edition_year_index(type_number: str) -> str:
    """Drop the comma in «<cat> <year>, no. <index>» so the segment split keeps
    the catalogue, its edition year and its index together — the year path
    below then reads the index, ranges included. Then drop a volume / coin-year
    qualifier before «nr.» (see `_CAT_QUALIFIED_INDEX_RE`)."""
    s = _CAT_YEAR_COMMA_INDEX_RE.sub(r"\1 ", type_number)
    return _CAT_QUALIFIED_INDEX_RE.sub(_drop_index_qualifier, s)


def _index_after_edition_year(rest: str) -> str | None:
    """«1978 nr. 119B» → «119B»; «1908» → None (no index printed)."""
    m = _CAT_INDEX_AFTER_YEAR_RE.match(rest)
    return m.group(1) if m else None


_CAT_PREFIX = [
    (re.compile(r"^(?:hede|he|h)$", re.I), "hede"),
    # KMM's own misspellings of «Schou» (2026-10-16 survey of the Denmark-page
    # entities: Shou ×2, Schouo ×2, Schoju ×2, Scho, Sshou, Sckou, Scou, Sachou,
    # Schoou, Scvhou, Skou — 15 records whose Schou number was dropped). The
    # number printed after them is the source's; only the name is misspelt.
    (re.compile(r"^(?:schou|sch|shou|schouo|scho|schoju|sshou|sckou|scou|sachou|schoou|scvhou|skou)$", re.I), "schou"),
    (re.compile(r"^(?:galster|gal|g)$", re.I), "galster"),
    (re.compile(r"^(?:lange|l)$", re.I), "lange"),
    (re.compile(r"^(?:davenport|dav)$", re.I), "dav"),
    (re.compile(r"^sieg$", re.I), "sieg"),
    (re.compile(r"^(?:friedberg|fr)$", re.I), "fr"),
    (re.compile(r"^mb$", re.I), "mb"),
    # Regional catalogues surfaced by KMM (abbrev → schema key).
    (re.compile(r"^(?:thomsen|th)$", re.I), "thomsen"),
    (re.compile(r"^(?:bergsøe|bergsoe|bgs)$", re.I), "bergsoe"),
    (re.compile(r"^(?:hauberg|hbg)$", re.I), "hauberg"),
    (re.compile(r"^aagaard$", re.I), "aagaard"),
    (re.compile(r"^welter$", re.I), "welter"),
    (re.compile(r"^fiala$", re.I), "fiala"),
    (re.compile(r"^behrens$", re.I), "behrens"),
    (re.compile(r"^gaedechens$", re.I), "gaedechens"),
    (re.compile(r"^jesse$", re.I), "jesse"),
    (re.compile(r"^kreber$", re.I), "kreber"),
]


def _int(s):
    """First integer in a string/number, else None. KMM years are strings."""
    if isinstance(s, int):
        return s
    if not isinstance(s, str):
        return None
    m = re.search(r"-?\d+", s)
    return int(m.group(0)) if m else None


def _metal(src):
    """First `materials[].material` string → Coin.metal enum (dirty-string
    normaliser per docs/KMK_HARVEST.md). Compound silver-copper → billon."""
    mats = src.get("materials") or []
    raw = ""
    if mats and isinstance(mats[0], dict):
        raw = (mats[0].get("material") or "")
    s = raw.strip().lower().replace("(?)", "").replace("?", "").strip()
    if not s:
        return None
    if ("sølv" in s and "kobber" in s) or "kobberholdigt" in s or "billon" in s:
        return "billon"
    tok = re.split(r"[\s,/–-]+", s)[0]
    return {
        "sølv": "silver", "guld": "gold", "kobber": "copper",
        "bronze": "bronze", "bly": "lead", "ar": "silver", "æ": "bronze",
    }.get(tok)


def _ruler(src):
    a = (src.get("authority") or "").strip()
    if not a:
        return None
    # Strip a trailing "(1648-1670)" / ", konge …" tail if present.
    return re.split(r"\s*[(,]", a)[0].strip() or None


# KMM `place` values that name a CURRENCY, not a mint. «Lybæk» is the Danish
# form of Lübeck, and on the three records that carry it the coin is a
# «… skilling lybsk» — a piece reckoned in Lübeck money, which says nothing
# about where it was struck. The corpus settles it: 263 coins carry «lybsk» in
# the nominal across seven entities and NOT ONE of them was minted at Lübeck,
# and these three records give `nation` as Slesvig-Holsten with Gottorp and
# Holstein rulers. Passing the value through put them in the wrong entity.
# Scoped deliberately to the observed value: a genuine Lübeck mint reaches us
# as «Lübeck» through the registry's own alias set.
_NON_MINT_PLACES = {
    "lybæk",
    # Not places of minting (curator 2026-10-19): «undetermined», a hoard, a
    # region, a mark or a note about the mintmaster, a Rigsbank token, the
    # colonies as regions.
    "ubestemmelig", "ubestemt", "ubestemmeligt", "store-magleby-skatten",
    "sjælland", "nørrejylland", "møntmestermærke", "ulæselig møntmestermærke",
    "møntmester ulæseligt", "rigsbanktegn", "ostindien", "ostindisk",
    "vestindien", "vest-indien", "england",
}
# A mintmaster written in KMM's `place` field (2026-10-19): «Møntmester:
# Gotfr. Krüger» (prefix) and «Samuel Timpf?» (a name alone).
_KMM_PLACE_IS_MINTMASTER = {"samuel timpf?"}
_MINTMASTER_PREFIX_RE = re.compile(r"^\s*møntmester\s*:\s*", re.IGNORECASE)


# KMM's East-India places (Danish India, Tranquebar): not a mint name, but the
# issuer is the colony — out of the project's scope (curator 2026-10-19).
_KMM_COLONY_PLACES = {"ostindien": "danish_india", "ostindisk": "danish_india",
                      "vestindien": "danish_west_indies",
                      "vest-indien": "danish_west_indies"}

# A KMM `nominal` that is not what KMM meant, corrected from a catalogue.
# {id: (printed nominal, corrected nominal, citation)}. Curator 2026-10-19.
#   591617 — KMM prints the mint «landskrone» in `nominal` (place empty;
#   Frederik 1, 1524, «schou 106», 1.5 g). Galster 66C «Frederik 1., Søsling,
#   Landskrone … 1524 (Schou 100-112)»; Schou 106 is in that range.
_KMM_NOMINAL_ERRATA = {
    591617: ("landskrone", "Søsling", {
        "type": "literature",
        "url": "https://www.danskmoent.dk/fr/f1g66c.htm",
        "ref": "Galster 66C (danskmoent.dk): «Frederik 1., Søsling, Landskrone … 1524 (Schou 100-112)»",
    }),
}

# «Korshvid» is a name of the Hvid, not another denomination: Wilcke 1950 7-2
# s. 149 — the coin of 2, later 2½ M d. per Gylden «var Korshviden» — and
# Jensen, Hikuin 17 s. 82, gives the classic Korshvid's four main types from
# Christopher of Bavaria, the Rigsråd 1448, Christian I and Hans. KMM uses
# both words for the same coin, which split one type into two classes. Renamed
# to Hvid for rulers whose reign ends by 1523 (Christian II included); later
# «Korshvid» records (Frederik I, Christian III, Christian IV) are left as
# printed — Jensen has the type running on «i en meget ændret skikkelse».
# Curator 2026-10-15 (seven records, by erratum), generalised 2026-10-19.
_KORSHVID_LAST_REIGN_END = 1523


def _is_korshvid_hvid(nominal, ruler) -> bool:
    if not isinstance(nominal, str):
        return False
    if re.sub(r"^1\s+", "", nominal.strip()).casefold() != "korshvid":
        return False
    w = reign_window(ruler)
    return w is not None and w[1] <= _KORSHVID_LAST_REIGN_END


# «Firehvid» is the Skilling of four Hvid: Wilcke 1950 7-1 s. 144 «Hans' 4
# Hvid-Skillinger»; Galster names the Frederik I Norwegian type «1 skilling
# (Firehvid)» (nf1g166, nf1g169) and Galster 1973 s. 46 «skillinge
# (firehvide)». KMM prints the bare word for Hans' Skilling, which split one
# type into two classes. Curator 2026-10-15 (seven records, by erratum),
# generalised 2026-10-21 after two siblings of those seven were missed.
def _is_firehvid_skilling(nominal) -> bool:
    return (isinstance(nominal, str)
            and re.sub(r"^1\s+", "", nominal.strip()).casefold() == "firehvid")


# A KMM `place` value that is not what KMM meant, corrected from a catalogue.
# {id: (printed place, corrected mint, citation for the coin's `sources`)}.
# Curator-approved 2026-10-06 (Serhii), per the §4 errata rule.
#   310429 — KMM prints the denomination «skilling» in `place`, the only such
#   record in 43 033. The coin is Galster 39 (Christian II, 1 Skilling
#   1514-1515), which Galster places at Malmø («Malmø. Forside: stående konge
#   med rigsæble …», 39A-39C); KMM's own two other Galster 39 specimens
#   (298199, 726209) read «Malmø».
_KMM_PLACE_ERRATA = {
    310429: ("skilling", "Malmø", {
        "type": "literature",
        "url": "https://www.danskmoent.dk/skilling.htm",
        "ref": "Galster 39 (danskmoent.dk, Skilling overview): «Malmø. Forside: stående konge med rigsæble»",
    }),
}

# Object-page localities that no source gives as the coin's mint, so the
# rådata fallback must not turn them into `place` (curator 2026-11-08: «джерела
# не дають це як мінт»). The ES record has no `place`; only the web page names
# a locality.
#   168042, 168043 — «Tysk, Gottorp» (Karl Friedrich 1723; Christian Albrecht
#   1 Sechsling 1681-82, Lange 408): the duchy's name; Bruun and Numista give
#   Schleswig / Tönning for these types, none gives a Gottorp mint.
#   83151 — «Slesvig-Holsten - Glückstadt» on Hans Adolf's (Plön) 2/3 Thaler
#   1690, Lange 759-762: no catalogue (Numista 278267/278268, NumisMaster
#   MC_73972-73979) gives a mint for these types; KMM 290997 of the same issue
#   reads «Pløn».
_KMM_LOCALITY_NOT_MINT = {168042, 168043, 83151}

# A KMM `place` naming two mints that the catalogue for the same type does not
# both confirm. «København & Frederiksborg» / «København, Frederiksborg» sits on
# Frederik II's Hede 9, 11, 12 and 14, and Hede's header for all four names
# København alone. The museum's attestation is kept, both mints, but marked
# unverified so the disagreement shows as (?) (curator 2026-10-06).
# «Gurre og Lund» on every gros of Erik VII (KMM 264816, 175324; 176124, 264817):
# Galster, Lindahl, Jesse and Hauberg give one mint per type, Gurre for Galster 16,
# Lund for Galster 13.
_KMM_DISPUTED_JOINT_MINTS = {frozenset({"kopenhagen", "frederiksborg"}),
                             frozenset({"gurre", "lund"})}


def _is_disputed_joint(mint) -> bool:
    """`mint` is a list, or still one string «Gurre og Lund» that only the
    seed writer splits."""
    parts = mint if isinstance(mint, list) else re.split(r"\s+og\s+", mint or "")
    return frozenset(canon_for_alias(m) for m in parts) in _KMM_DISPUTED_JOINT_MINTS


# A KMM `place` that is a whole COUNTRY, not a mint: «Tysk» («German») on the
# three Margrethe brakteats kmk-695069/70/74, which reach the builder through
# the rådata locality. Matched only as the WHOLE value — «Tysk, Hamburg» is a
# territory + town that `_raadata_place` already reduces to the town (curator
# 2026-10-06).
_KMM_COUNTRY_PLACES = {"tysk"}


def _place_mints(text: str) -> list[str] | None:
    """«Zellerfeld, Goslar» / «København & Frederiksborg» → both mints, when
    EVERY part is a registered mint; None otherwise."""
    parts = [p.strip() for p in re.split(r"\s*[,&]\s*", text) if p.strip()]
    if len(parts) < 2 or not all(display_for_alias(p) for p in parts):
        return None
    return [display_for_alias(p) for p in parts]


# A KMM `place` that offers ALTERNATIVE mints — «Malmø eller København»,
# «Malmø/København», «Kbh. el. Malmø», «Goslar eller Zellerfeld». It attests
# neither town. The builder used to keep only the first segment, so the seed
# carried «Malmø» with `mint_verified: true`; that single verified town won the
# merger's tiered `_collect_mints` (CLAUDE.md §4) over the other town Galster /
# Hede give, and routed the coin by a mint KMM itself was unsure of (kmk-156727,
# 2026-11-05). Now, when at least two segments are registered mints with
# DIFFERENT canonical names, the place goes to the seed writer verbatim; its
# ambiguity split makes the list, sets `mint_verified: false` and records
# KMM's words as the `alternatives` uncertainty (`as_printed`). A name-variant
# pair («Christiania / Oslo» — one mint, two names) still yields the one mint.
# A segment that is not a registered mint («København/Schwabe»,
# «København/Frederiksberg») keeps the old first-segment reading.
_ALT_PLACE_RE = re.compile(r"\s*/\s*|\s+(?:eller|or)\s+|\s+ell?\.\s+", re.IGNORECASE)


def _alt_place_mints(head: str) -> list[str] | None:
    """Canonical mint of each alternative in `head`, or None when `head` is
    not an alternative between registered mints."""
    parts = [p.strip() for p in _ALT_PLACE_RE.split(head) if p.strip()]
    if len(parts) < 2:
        return None
    canon = [display_for_alias(re.sub(r"\s*\(?\s*\?\s*\)?\s*$", "", p).strip())
             for p in parts]
    if None in canon:
        return None
    return canon


def _split_place(src):
    """`place` → (mint_city_or_None, mintmaster_or_None).

    KMM `place` is `City[, mintmaster]` (e.g. "Lund, Bosi") OR a bare region
    ("Holsten", "Danmark"). A region is NOT a mint — detected by the nation
    classifier recognising it — so it yields mint=None (routing falls back to
    `nation`). A known mint city is canonicalised; an unknown city is kept
    verbatim.
    """
    place = (src.get("place") or "").strip()
    if not place:
        return None, None
    errata = _KMM_PLACE_ERRATA.get(src.get("id"))
    if errata and place == errata[0]:
        return errata[1], None
    if place.casefold() in _KMM_COUNTRY_PLACES:
        return None, None
    if _MINTMASTER_PREFIX_RE.match(place):
        return None, _MINTMASTER_PREFIX_RE.sub("", place).strip() or None
    if place.strip().casefold() in _KMM_PLACE_IS_MINTMASTER:
        return None, place.strip()
    # Two mints, not «city, mintmaster»: the comma (or «&») joins a second
    # REGISTERED mint, and a mintmaster, if any, follows «;». KMM writes
    # «Zellerfeld, Goslar; Henning Schlüter» — both towns were his mints — and
    # «København, Altona» on Frederik VII issues Hede gives as «København og
    # Altona». Read as «city, mintmaster» the second town landed in
    # `mintmaster` (15 records, 2026-10-06). A genuine «København, Schwabe»
    # is untouched: «Schwabe» is not a mint.
    mint_part, _, mm_part = place.partition(";")
    joint = _place_mints(mint_part)
    if joint:
        mm = mm_part.strip().strip(" )(") or None
        return joint, mm
    head, _, tail = place.partition(",")
    head, tail = head.strip(), tail.strip()
    mintmaster = tail or None
    _alts = _alt_place_mints(head)
    if _alts is not None and len(set(_alts)) > 1:
        return head, mintmaster
    # A place may be a name-variant pair («Christiania / Oslo» = one mint, two
    # names) or an «A eller B» alternative — take the first mint-name segment so
    # both the mint field and the entity routing use a single canonical city.
    first = re.split(r"\s*/\s*|\s+(?:eller|or)\s+", head, flags=re.IGNORECASE)[0].strip()
    if not first:
        return None, mintmaster
    if first.casefold() in _NON_MINT_PLACES:
        return None, mintmaster
    # «?» is KMM's «place unknown», not a mint (10 records, 2026-10-12). It
    # used to pass through as a verified mint and sat beside «Christiania» on
    # the merged Hede Norge 71 coin.
    if re.fullmatch(r"[?\s.]+", first):
        return None, mintmaster
    # Region (not a mint city) → drop from mint field; routing falls to nation.
    if classify_mint_to_entity(first) is None and classify_nation_to_entity(first):
        return None, mintmaster
    canon = display_for_alias(first)
    return (canon or first or None), mintmaster


# KMM data-quality: 25 cache records carry a creationEvent whose
# `yearFrom` is LATER than `yearTo` (raw inversion). Two sub-patterns,
# cleanly separated by the implied span:
#   - ordering slip — both years plausible, just swapped (span ≤ ~10y:
#     «1692/1682» → 1682-1692). Recover by swapping.
#   - typo / impossible value — one year is garbage (span ≥ ~27y:
#     Hans hvid «1581/1513» = 68y, since Hans †1513; truncated
#     «1518/152» = 1366y). Swapping keeps the bad value, so DROP the
#     event's year instead of propagating it (the specimen still merges
#     and contributes weight/source per §9a; an undated specimen no
#     longer widens a foundation's reign window — e.g. galster-hg-31).
# Threshold 20 sits in the empty gap between the two clusters (max
# ordering-slip span 10, min typo span 27).
_INVERTED_EVENT_SWAP_MAX_SPAN = 20

# KMM data-quality #2: a creationEvent year is occasionally a typo with an
# extra (or missing) digit — «1613»→«16113», «1689»→«16890», «1813»→«11813»,
# «1708»→«17089». The bad value is an impossible year; left in place it
# widens the coin's span to e.g. 1613-16113, which the timeline clamps to
# its right edge (1914), painting a spurious minting period across centuries
# (caught 2026-06-12 on Denmark 9-/9¼-/18½-Thaler bars). Any endpoint
# outside this window is treated as a typo and DROPPED (the plausible
# endpoint still anchors the coin). The broad century estimates KMM uses for
# undated coins — «1500-1750», «1600-1799», «1536-1869» — sit inside the
# window AND always carry an empty/absent `authority`, so they are NOT
# affected; they remain legitimate wide datings.
_MIN_PLAUSIBLE_YEAR = 900
_MAX_PLAUSIBLE_YEAR = 2025

# Per-record year errata — KMM yearTo typos the magnitude guard CANNOT catch
# because the bad value is itself a plausible 4-digit year (digit transposition
# rather than an extra digit). Keyed by KMM object id (str); value is the
# curator-confirmed (year_first, year_last). Each entry requires explicit user
# confirmation of the true year before being added (see CLAUDE.md §4 spirit).
_KMM_YEAR_ERRATA = {
    # «1593-1953»: yearTo 1953 is a transposed-digit typo of 1593 (Johan Adolph
    # of Gottorp, reign 1590-1616 — 1953 is impossible). KMM marks a single-year
    # type as yearFrom==yearTo, so the true value is a single year 1593.
    # Curator-confirmed 2026-06-12.
    "687807": (1593, 1593),
    # «1784-1874»: yearTo 1874 is a transposed-digit typo of 1784 (Christian VII,
    # reign 1766-1808 — 1874 is impossible). The Hede sibling (c7h33c) attests
    # 1784-1785; drop the typo → yearFrom 1784. Curator-confirmed 2026-06-12.
    "122089": (1784, 1784),
    # «1619»: yearFrom==yearTo==1619 is a KMM transcription error. This specimen
    # is typeNumber «H114A» = Hede 114A (8 Kroneskilling, KM 82), and Hede 114A is
    # dated 1620-1621 (danskmoent.dk/chr/c4h114.htm) — 1619 is impossible for the
    # type. The 1619 8-Skilling is the visually-near Hede 110A (KM 71), a DIFFERENT
    # coin. Curator read the specimen's reverse legend «16Z0» = 1620 → true year
    # 1620. Curator-confirmed 2026-06-29 (Serhii).
    "714958": (1620, 1620),
}


def _year(src):
    """creationEvents[].yearFrom/yearTo (strings) → (yf, yl, year_verified).

    When a malformed event's year is dropped and NO usable year remains,
    fall back to the named ruler's reign window (year_verified=False)
    rather than leaving the coin year-less: the merger needs a year as a
    fallback signal to attach a museum specimen to its type (two same-Hede
    specimens lacking any other fallback else fail to merge — caught
    2026-06-11 on Christian-IV Hede-67 2-Skilling specimens). The reign
    window is plausible-but-estimated, so it does not propagate the
    garbage value while still letting §9a multi-specimen merges fire."""
    erratum = _KMM_YEAR_ERRATA.get(str(src.get("id")))
    if erratum is not None:
        return erratum[0], erratum[1], True   # curator-confirmed correction
    evs = src.get("creationEvents") or []
    yfs, yls = [], []
    malformed = False
    for e in evs:
        if not isinstance(e, dict):
            continue
        a, b = _int(e.get("yearFrom")), _int(e.get("yearTo"))
        # Magnitude sanity: an endpoint outside [_MIN, _MAX] is a digit-typo
        # («1613»→«16113»). Drop it so it cannot widen the coin's span to an
        # impossible year; the plausible endpoint still anchors the coin.
        if a is not None and not (_MIN_PLAUSIBLE_YEAR <= a <= _MAX_PLAUSIBLE_YEAR):
            a, malformed = None, True
        if b is not None and not (_MIN_PLAUSIBLE_YEAR <= b <= _MAX_PLAUSIBLE_YEAR):
            b, malformed = None, True
        # Per-event raw inversion (yearFrom > yearTo) is a KMM data error.
        if a is not None and b is not None and a > b:
            if a - b <= _INVERTED_EVENT_SWAP_MAX_SPAN:
                a, b = b, a            # ordering slip → swap
            else:
                malformed = True
                continue               # typo / impossible value → drop event
        if a is not None:
            yfs.append(a)
        if b is not None:
            yls.append(b)
    yf = min(yfs) if yfs else None
    yl = max(yls) if yls else (yf if yf is not None else None)
    if yf is not None and yl is not None and yl < yf:
        yf, yl = yl, yf
    if yf is None and malformed:
        reign = reign_window(src.get("authority"))
        if reign:
            return reign[0], reign[1], False   # reign-window estimate
    return yf, yl, True


def _weight(src):
    """First measurement with dimension Vægt (Gram) → float. KMM has only
    weight (no diameter)."""
    for m in (src.get("measurements") or []):
        if isinstance(m, dict) and m.get("dimension") == "Vægt":
            d = m.get("data")
            if isinstance(d, (int, float)):
                return float(d)
            return _int(d)
    return None


# Catalogues whose ref is NOT a bare leading number — store the full text
# after the prefix («Aagaard 1996 T 43b» → «1996 T 43b», not the year «1996»;
# «Fiala 4 nr. 325» → «4 nr. 325», not the volume «4»).
_CAT_FULL_REMAINDER = {"aagaard", "fiala"}

# typeNumber catalogues without a CatalogRefs slot that KMM cites with a
# number — kept verbatim as `others` labels (lower-cased prefix → label).
# Counted 2026-10-16 on the Denmark-page entities: JSJ 13 (+47 in the web
# beskrivelser), Sømod 42 («Sømod Br3828»), single Ahlström / Brekke /
# Storgaard / Jungk / Bjørnstad / Gaettens references.
_OTHERS_VERBATIM = {
    "jsj": "JSJ", "sømod": "Sømod", "ahlström": "Ahlström",
    "ahlströhm": "Ahlström", "ahlstrøm": "Ahlström", "brekke": "Brekke",
    "storgaard": "Storgaard", "jungk": "Jungk", "bjørnstad": "Bjørnstad",
    "gaettens": "Gaettens",
}

# Fiala is the one catalogue KMM writes with commas INSIDE its own reference:
# «Fiala IV, s. 194, 1144» is volume IV, page 194, number 1144. The generic
# split below cuts on `[;,]`, so all it ever saw was «Fiala IV» — and 22 seeds
# carried the bare volume, 18 of them sharing `fiala: IV` across different
# talers (a false edge for any §9.4 index graph). Catalogues are separated by
# «;» («Fiala IV, s. 181, 1001; Dav 6307»), so the Fiala reference runs to the
# next «;», and is lifted out before the split. Stored verbatim, «var.» and
# page-only forms included («VI, 65 var.», «IV, s. 179»): the source's own
# string is what we can attest (§0).
#
# A comparison reference is not this coin's index (CLAUDE.md anti-pattern 5):
# «Fiala IV, s. 194, cf. 1144», and its Danish form «Fiala VI, jfr. 164/76»
# (jfr. = sammenlign). The whole reference is dropped, as `_raadata_catalog`
# drops a cf-tainted segment — the page beside a cf. index locates the OTHER
# coin, so nothing in it is safely this one's.
_FIALA_REF_RE = re.compile(r"\bFiala\b[\s:.]*([^;]+)", re.I)
_COMPARE_REF_RE = re.compile(r"\b(?:cfr?|jfr)\.", re.I)


def _lift_fiala(type_number: str) -> tuple[str, str | None]:
    """→ (typeNumber with the Fiala reference removed, Fiala value or None)."""
    m = _FIALA_REF_RE.search(type_number)
    if not m:
        return type_number, None
    rest = type_number[:m.start()] + type_number[m.end():]
    # Only whitespace is trimmed: «65 var.» keeps its full stop, as printed.
    val = m.group(1).strip()
    if _COMPARE_REF_RE.search(val):
        val = None
    return rest, (val or None)

# §CN-equivalent source-index errata for KMM `typeNumber` Galster mis-prints,
# applied HERE in the builder (not via the data-level `_source_errata` block):
# all three records fold into the Galster-57 bucket and get thinned away, so a
# data-level errata carrier would not survive the next rebuild — the builder map
# re-applies from the immutable cache on every build. All three are København
# 1524 Frederik I Søsling = the Galster-57 type, which Galster (1972) split into
# the 57A/57B groups (danskmoent.dk/fr/f1g57.htm). f1g5 and f1g567 do NOT exist
# in the catalogue (both HTTP 404) → the printed strings are malformed «57B».
# Curator-approved 2026-06-24 (Serhii). {id: (printed typeNumber, correct)}.
_KMM_GALSTER_ERRATA = {
    309770: ("Galster 5 + B", "57B"),
    311330: ("G. 567B", "57B"),
    311331: ("G. 567B", "57B"),
}


# KMM writes Lange 1908/12 — a two-volume work — with the VOLUME before the
# number: «Lange 1, 503-04», «Lange 2, 542c», «Lange I, 324». The form with
# «nr.» («Lange 1, nr. 359») was already read right by `_join_edition_year_
# index`; without «nr.» the split below cut on «,» and kept the volume as the
# index, so 88 records carried `lange: '1'` / `'2'` (and 2 «Lange I» none at
# all) and fused across types on it — Lange 2 540 / 541 / 542 / 542c in one
# final class. Every number printed after the volume in the cache is ≥ 321
# (2026-10-17 survey), so a volume can never be mistaken for a genuine «Lange
# 1, 2» pair. Same shape as the Fiala volume lift above. Curator-approved
# 2026-10-17.
_LANGE_VOLUME_RE = re.compile(r"\b(Lange)\s+(?:1|2|I|II)\s*,\s*(?:nr\.?\s*)?(?=\d)", re.I)


def _drop_lange_volume(type_number: str) -> str:
    return _LANGE_VOLUME_RE.sub(r"\1 ", type_number)


# A typeNumber that offers alternatives — «H. 86, 101, 102 eller 137?», «H.
# 101, 102 ell. 137», «H. 134A (eller 134B, 174)» — is a cataloguer's
# uncertain identification. Its comma-separated numbers are candidates, not
# indices of this coin, so none of them is continued onto the catalogue.
_UNCERTAIN_LIST_RE = re.compile(r"\beller\b|\bell\.|\?")

# A sub-variant letter printed after a space, as the whole rest of a segment.
_SPACED_LETTER_RE = re.compile(r"\s+([A-Za-z])\s*\.?\s*")

# The index at the head of a catalogue segment: a number, an optional
# sub-variant letter, an optional range.
_INDEX_RE = re.compile(r"\d+[A-Za-z]?(?:\s*-\s*\d+[A-Za-z]?)?")
# Schou only: KMM writes «sch 141ff» (141 «og følgende», and following) and
# «Sch 154var» (a variant of 154) without a space, and read as a sub-variant
# letter they made the phantom Schou numbers 141f / 154v. The letter is not
# read when «ff» or «var» starts at it — the same number as the spaced «Sch 141
# ff.» / «Sch 154 var.». Curator (Serhii) 2026-10-22, scoped to Schou.
_SCHOU_INDEX_RE = re.compile(
    r"\d+(?:(?!ff|var)[A-Za-z])?(?:\s*-\s*\d+(?:(?!ff|var)[A-Za-z])?)?")
# A bare number or printed range — what a continuation segment must be in
# full. «2var.», «4 mark!», «var. 1», «tvl. 21.» are not.
_BARE_INDEX_RE = re.compile(r"\d+[A-Za-z]?(?:\s*-\s*\d+[A-Za-z]?)?")


def _continued_index(seg: str, sep, cont_key, uncertain: bool):
    """→ the index a bare segment adds to the PREVIOUS segment's catalogue,
    or None when the segment is not such a continuation.

    KMM lists several numbers of one catalogue after a single prefix: «Lange
    541, 542», «Schou 85, 88-89, 93», «Hede 104, 167-169», «MB 285, 287;
    319-320». The split on [;,] used to drop every segment after the first,
    because it carries no prefix — 281 segments on 275 records (2026-10-17).

    «;» normally separates catalogues (12 236 prefixed segments after it in
    the cache, 4 bare), so a bare number after «;» is the rare case. Of those
    four, two are «Sch;82» (re-joined above), one is «4 mark!» (not a number),
    and one is «MB 285, 287; 319-320» (KMM 138263): a string naming no other
    catalogue, whose numbers sit inside MB's own Erik Menved / Lund block (MB
    283–326, danskmoent.dk/mb/em_lund.htm). Continuing it as MB reads the
    source as printed; the rule is the same for both separators.
    """
    if cont_key is None or sep not in (",", ";") or uncertain:
        return None
    if not _BARE_INDEX_RE.fullmatch(seg):
        return None
    return re.sub(r"\s*-\s*", "-", seg)


def _append_index(out: dict, key: str, value: str) -> None:
    cur = out.get(key)
    if isinstance(cur, list):
        if value not in cur:
            cur.append(value)
    elif cur is None:
        out[key] = value
    elif cur != value:
        out[key] = [cur, value]


_ABBREV_RANGE_RE = re.compile(r"(\d+)-(\d+)")


def _expand_abbrev_range(val: str) -> str:
    """«171-86» → «171-186», «503-04» → «503-504»: a range whose second number
    is written without the leading digits it shares with the first.

    Deliberately narrow — a short second number is not always an elision
    («46-9» need not mean 46-49). Expanded only when ALL hold:
      - the value is exactly «<number>-<number>» from a recognised catalogue
        register (this runs only on the _catalog index path);
      - the second number has at least TWO digits and fewer than the first
        (one-digit tails like «46-9», «49-2» stay as printed);
      - the expanded number is larger than the first.
    Every KMM case 2026-10-19 has a two-digit tail: Skou 171-86, Lange 503-04,
    306-10, H. 132-34, MB 541-46, Gaedechens 1035-36."""
    m = _ABBREV_RANGE_RE.fullmatch(val)
    if not m:
        return val
    a, b = m.groups()
    if len(b) < 2 or len(b) >= len(a):
        return val
    full = a[: len(a) - len(b)] + b
    return f"{a}-{full}" if int(full) > int(a) else val


def _catalog(src):
    """Parse `typeNumber` → {catalog_key: ref}. Handles multi-field colon/comma
    form («H: 134B; Sch: -», «Hbg. 4, MB 558») + abbreviations. First per key,
    except bare numbers continuing the previous catalogue («Lange 541, 542»
    → both; see _continued_index)."""
    tn = src.get("typeNumber")
    if not isinstance(tn, str) or not tn.strip():
        # §DB: no ES typeNumber — use the web-rådata catalogue that
        # _enrich_from_raadata stashed (Sch → schou, Bech/B/LEB/… → others[]).
        return _merge_raadata_catalog({}, src)
    out: dict = {}
    tn, fiala = _lift_fiala(tn)
    if fiala:
        out["fiala"] = fiala
    # «H:99C; Sch;82» — KMM put the field separator between the catalogue and
    # its number, so the split below tore «Sch» from «82» (2 records). Rejoin a
    # catalogue abbreviation followed by «;» and a digit. Same for «,»: «Sch, 1»
    # (kmk-273643) and «Sch, 146, cf.» (kmk-273986) lost their Schou number
    # (curator 2026-10-20).
    tn = re.sub(r"\b(Sch|Schou)\s*[;,]\s*(?=\d)", r"\1 ", tn)
    tn = _drop_lange_volume(tn)
    others: list[str] = []
    last_key = None
    # The register the PREVIOUS segment wrote a number to — the catalogue a
    # bare number after it continues (see _continued_index). Reset by every
    # segment that wrote nothing, so a number after «Lange conf.», «Jvf.
    # Lange I» or «Sch,» never attaches to an earlier catalogue.
    cont_key = None
    uncertain = bool(_UNCERTAIN_LIST_RE.search(tn))
    parts = re.split(r"([;,])", _join_edition_year_index(tn))
    for i in range(0, len(parts), 2):
        seg = parts[i].strip()
        sep = parts[i - 1] if i else None
        cont = _continued_index(seg, sep, cont_key, uncertain)
        if cont is not None:
            _append_index(out, cont_key, cont)
            continue
        cont_key = None
        if re.fullmatch(r"cfr?\.?", seg, re.I):
            # Curator 2026-10-17: keep the reference WITH its «cf.» — the
            # merger's D31 filter keeps a cf-form out of the catalogue column,
            # the seed keeps the source's statement.
            cur = out.get(last_key) if last_key else None
            if isinstance(cur, list):
                # «Schou 59, 61, cf.» — the «cf.» follows the number it
                # qualifies, which is the list's last.
                if not str(cur[-1]).startswith("cf."):
                    cur[-1] = f"cf. {cur[-1]}"
            elif cur and not str(cur).startswith("cf."):
                out[last_key] = f"cf. {cur}"
            continue
        m = re.match(r"^([A-Za-zÆØÅæøå]+)[\s:.]*(.+)$", seg)
        if not m:
            continue
        prefix, rest = m.group(1), m.group(2).strip()
        key = next((k for rx, k in _CAT_PREFIX if rx.match(prefix)), None)
        if key is None:
            # Catalogues with no schema slot, kept VERBATIM in `others`
            # (label = the source's own abbreviation, never mapped to a named
            # field — what «JSJ» or «Sømod Br» denotes is not verified, §0).
            lab = _OTHERS_VERBATIM.get(prefix.lower())
            nm = re.match(r"([A-Za-z]{0,3}\d+[A-Za-z]?(?:\s*-\s*\d+[A-Za-z]?)?\??)", rest)
            if lab and nm and not _CF_REF_RE.search(seg):
                others.append(f"{lab}# {re.sub(r'\s*-\s*', '-', nm.group(1))}")
            continue
        if key in out:
            continue
        if key in _CAT_FULL_REMAINDER:
            val = rest.rstrip(" .-")
        elif _CAT_EDITION_YEAR_RE.match(rest):
            # Edition year, not an index — recover the number after «nr.» if the
            # source printed one, otherwise emit nothing for this catalogue.
            val = _index_after_edition_year(rest)
        else:
            # A printed RANGE is one reference, not a first number with noise:
            # «Sch 1-5», «Schou 31-47», «MB 569-570». Keeping only the head lost
            # the span on 74 segments — 30 of them Schou, the register the
            # cross-source merger keys on. Ranges are already the storage
            # convention elsewhere in the pipeline: the hede seeds hold 841
            # schou ranges and 11 sieg ranges, galster 81 and 1, and the schema
            # takes them as plain strings.
            #
            # The abbreviated form KMM sometimes prints («Skou 171-86» for
            # 171-186, «Lange 306-10» for 306-310) is the elided notation of
            # the same range, and is expanded (_expand_abbrev_range). Stored
            # verbatim it sat next to the full form from another source as a
            # second, different-looking index of one coin — Galster 153 carried
            # schou [171-186, 171-86]. Curator 2026-10-19, superseding the
            # verbatim rule of eddd3e8.
            nm = (_SCHOU_INDEX_RE if key == "schou" else _INDEX_RE).match(rest)
            val = (_expand_abbrev_range(re.sub(r"\s*-\s*", "-", nm.group(0)))
                   if nm else None)
            # «H 3 B», «H. 80 A», «Galster 57 B», «Lange 504 A»: KMM often
            # prints the sub-variant letter after a space, and the match above
            # stopped at the digits — the letter of ~250 records was lost
            # (2026-10-17). A letter that is the WHOLE remainder is part of
            # the index. Anything longer — «151 A el. B», «119 B-C», «119 B?»,
            # «80 e/g», «80 C og F» — offers alternatives or a span of
            # sub-variants; only the base number is certain there, so it
            # stays the base.
            if val and val[-1].isdigit() and "-" not in val:
                lm = _SPACED_LETTER_RE.fullmatch(rest[nm.end():])
                if lm:
                    val += lm.group(1)
        if val:
            out[key] = val
            last_key = key
            if key not in _CAT_FULL_REMAINDER:
                cont_key = key
    # Galster sub-variant letters are uppercase in Galster's catalogue (the
    # dk-galster source uses 57A/57B/39A/23B); KMM's typeNumber is inconsistent
    # (57b/23a/39b). Canonicalise the suffix to uppercase so the same Galster
    # sub-variant from KMM and the Galster source share a thinning bucket key +
    # merge cleanly. Scoped to galster only — Hede/Lange/Schou sub-variant case
    # convention is not uniformly uppercase, so those are left untouched.
    if others:
        out["others"] = others
    web_tn = src.get("_raadata_typenumber")
    if web_tn:
        _union_web_typenumber(out, _catalog({"typeNumber": web_tn}),
                              skip_galster=src.get("id") in _KMM_GALSTER_ERRATA)
    errata = _KMM_GALSTER_ERRATA.get(src.get("id"))
    if errata:
        out["galster"] = errata[1]
    elif out.get("galster"):
        g = out["galster"]
        out["galster"] = [x.upper() for x in g] if isinstance(g, list) else g.upper()
    # §DB: union any web-rådata refs the ES typeNumber didn't carry.
    return _merge_raadata_catalog(out, src)


def _union_web_typenumber(out: dict, web: dict, skip_galster: bool = False) -> None:
    """UNION the catalogue parsed from the object page's Typenummer into the
    one parsed from the ES typeNumber. A register only the web gives is added;
    a register both give with different values keeps BOTH (list, ES first) —
    the disagreement stays visible, neither side is preferred (data-
    accumulation principle). Case-insensitive comparison of indices."""
    def as_list(v):
        return list(v) if isinstance(v, list) else ([v] if v not in (None, "") else [])
    for key, val in web.items():
        if key == "galster" and skip_galster:
            continue
        cur = as_list(out.get(key))
        seen = {str(x).lower() for x in cur}
        for v in as_list(val):
            if str(v).lower() not in seen:
                cur.append(v)
                seen.add(str(v).lower())
        if not cur:
            continue
        if key != "others":
            # «Hede 71» beside «Hede 71A» is one reading at two granularities
            # (CLAUDE.md §9.4: the sub-letter is a variant of the base) — keep
            # the more specific one; only genuinely different numbers stay a list.
            specific = {re.match(r"^(\d+)[A-Za-z]$", str(x)).group(1)
                        for x in cur if re.match(r"^\d+[A-Za-z]$", str(x))}
            cur = [x for x in cur if str(x) not in specific]
        out[key] = cur if (key == "others" or len(cur) > 1) else cur[0]


def _merge_raadata_catalog(out: dict, src: dict) -> dict:
    """UNION the stashed `_raadata_catalog` into `out`: `schou` fills only if
    absent (ES wins on the same key); `others` labels are appended dedup'd."""
    rc = src.get("_raadata_catalog") or {}
    if rc.get("schou") and not out.get("schou"):
        out["schou"] = rc["schou"]
    if rc.get("others"):
        cur = out.get("others")
        lst = list(cur) if isinstance(cur, list) else ([cur] if cur else [])
        for o in rc["others"]:
            if o not in lst:
                lst.append(o)
        out["others"] = lst
    return out


def _inventory(src):
    inv = (src.get("objectIdentification") or "").strip()
    if inv:
        return inv
    pre = src.get("numberPrefix") or ""
    num = src.get("numberData")
    suf = src.get("numberSuffix") or ""
    joined = f"{pre} {num}{('.' + str(suf)) if suf else ''}".strip()
    return joined or None


# Confirmed-noise museum tray specimens — KMM records with NO catalogue
# index, NO denomination/material, a wrong/box-level ruler, and an artificial
# broad creationEvent span (the whole denomination era, e.g. 1874-1945) that
# does NOT represent a datable type. The real per-ruler Øre types these would
# duplicate are already fully catalogued in the data (c9h18a/c9h19a/f8h7/… with
# KM#). They carry no signal and only paint misleading wide mint-runs. Dropped
# on curator confirmation 2026-06-12 (Frederik-VII-misattributed Øre orphans).
_KMM_DROP_IDS = {
    368856, 368870, 368884,   # 25 Øre «1904-1944», ruler «Frederik 7»
    368904, 368950, 368995,   # 2 Øre  «1874-1945», ruler «Frederik 7»
    368996, 369067, 369138,   # 1 Øre  «1882-1944», ruler «Frederik 7»
    175835,                   # §9.3 Sølvafslag: «1 Rigsbankskilling» 1813 in
                              # «sølv» — silver off-strike of the COPPER coin
                              # (Hede f6h17, KM 680). KMM tags it a coin «sølv»,
                              # not «afslag», so the type-filter misses it.
                              # Curator verdict 2026-06-22 (Serhii): treat as
                              # Sølvafslag → skip from table.
    157444,                   # Kiel Witten, Jesse 341 (web page only, undated):
                              # Kiel was a town of the Holstein counts, an
                              # imperial fief, before 1460 — no tie to Denmark.
                              # Kept in the cache for comparison only (curator
                              # 2026-12-08).
}


# ── §DB: web-rådata enrichment ───────────────────────────────────────────────
# The ES harvest endpoint (api.natmus.dk) is 403-dead AND a large subset of the
# ES `_source` cache carries `typeNumber: None` + no measurements/creationEvents.
# The natmus.dk WEB object page (fetched via scripts/fetch_kmk_web.py into
# scripts/cache/kmk/web/<id>.json — the verbatim sidecar the loader prefers,
# with 68 legacy <id>.html pages it falls back to parsing) server-renders a full
# rådata JSON that DOES carry the catalogue (`beskrivelser`), weight
# (`maalinger`), and year/mint (`haendelser`). When a page is cached for an
# object, we fill ONLY the ES gaps from it (never override a present ES value)
# so the seed is reproducible from cache. See TODO §DB.
#
# «The recovered values survive a wholesale re-seed» — TRUE, but only because
# the enrichment now runs by default. While it was opt-in they did not survive
# one: merge_one drops an un-curated field the fresh entry omits, so a default
# re-seed deleted every recovered year, mint and catalogue. See the flag block
# below and scripts/maintenance/test_seed_reseed_idempotent.py.

_CF_REF_RE = re.compile(r"\bcfr?\.", re.I)
_FORGERY_RE = re.compile(r"fals|forfalsk", re.I)
# A trailing segment that is ONLY «cf.» / «cfr.» qualifies the index before
# it: «Sch. 44, cf.» = «cf. Schou 44», a similar coin, not this one's index.


def _raadata_catalog(beskrivelser) -> dict:
    """Parse a rådata `beskrivelser` list → {schou, others[]}. `Sch N` → schou
    (safe); `Bech`/`B`/`LEB`/`Schubart`/`Auk. Kat.` → verbatim `others[]` labels
    (the exact catalogues these denote are unconfirmed per §0 — kept
    non-committal, NOT mapped to named schema fields)."""
    out: dict = {}
    others: list[str] = []
    for line in (beskrivelser or []):
        for seg in re.split(r"[;|]", str(line)):
            seg = seg.strip().strip(".")
            if not seg:
                continue
            # CLAUDE.md anti-pattern 5: a «cf.» / «cfr.» reference points at a
            # DIFFERENT, merely-similar coin — it is never this object's own
            # catalogue index and must never reach a `catalog` field. KMM's
            # Bech-protocol records carry them routinely («Protokolnr. 60;
            # B 188c, cfr. B 188b»). Drop the whole segment: once a segment is
            # cf-tainted, no index inside it is safely attributable — the
            # comma-joined form above mixes an own-index and a cf-index in one
            # segment, and splitting them apart is guesswork (§0b).
            if _CF_REF_RE.search(seg):
                continue
            m = re.match(r"Sch\.?\s+(\w+)$", seg)
            if m:
                out.setdefault("schou", m.group(1))
                continue
            m = re.match(r"Schubart\s+(\w+)", seg)
            if m:
                others.append(f"Schubart# {m.group(1)}")
                continue
            m = re.match(r"Bech\s*(?:nr\.?)?\s*(\w+)", seg, re.I)
            if m:
                others.append(f"Bech# {m.group(1)}")
                continue
            m = re.match(r"JSJ\s+(\d+\w*)", seg, re.I)
            if m:
                others.append(f"JSJ# {m.group(1)}")
                continue
            m = re.match(r"LEB\s+(\w+)", seg)
            if m:
                others.append(f"LEB# {m.group(1)}")
                continue
            # «Auk. Kat. no. 4003» and «auk. Kat. Nr. 1573». Only «no.» was
            # known until 2026-10-17, so 25 records stored the word «Nr» as
            # the number — one shared junk value, a false edge between them.
            m = re.match(r"Auk\.?\s*Kat\.?\s*(?:no|nr)?\.?\s*(\d\w*)", seg, re.I)
            if m:
                others.append(f"Auk.Kat.# {m.group(1)}")
                continue
            m = re.match(r"B\s+(\d+\w*(?:\.\w+)?)$", seg)
            if m:
                others.append(f"B# {m.group(1)}")
                continue
            # else: nominal word / descriptive prose → ignore
    if others:
        out["others"] = others
    return out


# §DB: web-rådata enrichment is ON by default; `--no-raadata` opts out.
#
# It used to be opt-in, on the reasoning that a plain re-seed should be a pure
# function of the ES cache. That reasoning was sound and the consequence was
# not: the COMMITTED seed was built WITH the enrichment, so a default re-run
# reproduced something else entirely. Year, mint and catalogue for the enriched
# objects live only in the rådata cache, and `seed_merge.merge_one` DELIBERATELY
# drops an un-curated field that the fresh entry no longer carries («stale keys
# go away when the parser stops emitting them»). A default `--write` therefore
# read as the parser having stopped emitting those fields, and deleted them.
#
# Measured 2026-08-18 on an unchanged cache: a default re-run produced 109
# vanished and 21 new seed entries and, at the end of the chain, 232 losses —
# 125 finals gone and 25 stripped of year_first/year_last/year_label outright.
# With the enrichment on, the same re-run is byte-idempotent apart from 274
# `mint_verified` flags correctly flipping to true: 0 vanished, 0 new, 0 losses.
# That diagnosis cost most of a session and was twice reported to the curator as
# «the committed kmk seed is stale», which it never was.
#
# So the default now reproduces the artefact that is actually committed. Purity
# is still available explicitly, and `--raadata` is still accepted as a no-op so
# existing invocations and notes keep working.
#
# NOTE (2026-07-22, §0b correction): an earlier
# hypothesis that the §9a thinning post-pass would wrongly collapse rådata-
# enriched sparse coins was WRONG — verified: each affected coin keeps a unique
# sub-variant key (bucket=1, untouched by thinning). The 15-coin «disappearance»
# in the first enriched re-seed was entity RELOCATION (ES place Wolfenbüttel/
# Reinfeld routing via the mint registry to braunschweig/sonderburg after the
# 2026-07-19 Wolfenbüttel registry addition), not data loss.
_USE_RAADATA = True


def _raadata_place(loc: str) -> str:
    """The rådata locality string → just the place.

    KMM writes «territory + place» with TWO separators for the same meaning:
    «Danmark - København» (4494 records) and «Tysk, Hamburg» (274). The same
    territory appears under both — «Tysk, Brunswick-Lüneburg» is the head of 99
    dash-forms AND a comma-form 17 times — so the inconsistency is the source's,
    not a second meaning.

    Only the dash was handled, so a comma-form reached `_split_place` whole. And
    `_split_place` reads a comma as «city, mintmaster», which is right for the
    ES `place` field it was written for («Ronneby, lensmand Søren Norby»,
    «København, Schwabe») and wrong here: it put the TERRITORY in `mint` and the
    CITY in `mintmaster` on 161 seeds — «Tysk, Hamburg» became mint «Tysk» +
    mintmaster «Hamburg», the inverse of CLAUDE.md §6's rule about the two
    fields. Fixed here rather than in `_split_place`, which handles its own
    field correctly and would lose five real mintmasters if changed.

    The comma is split only when the head is a TERRITORY the nation classifier
    recognises, or the literal «Tysk», so a genuine «city, mintmaster» string
    reaching this path by any route is left alone.
    """
    if " - " in loc:
        loc = loc.split(" - ", 1)[1].strip()
    if "," in loc:
        head, _, tail = loc.partition(",")
        head, tail = head.strip(), tail.strip()
        if tail and (head.lower() == "tysk" or classify_nation_to_entity(head)):
            return tail
    return loc


# FP 1780 records whose web page, although it carries the same inventory base
# number (the off-by-one class), describes a different coin than the API
# record: 167065 (API 2 skilling ↔ page søsling lybsk, Glückstadt, Hede 178B),
# 167067 (søsling lybsk ↔ skilling Christiania Hede 18), 167107 (2 skilling
# norsk ↔ skilling Hede 18), 167151 (skilling norsk 1643 ↔ 2 skilling
# København Hede 122A 1648). Curator-approved 2026-10-12, SOURCES §13.19.
# 167058 (API FP 1780.148 «4 skilling, hebræisk» ↔ page FP 1780.147 «2
# skilling», Hede 151A) added by the curator 2026-11-06 — the seed had taken
# the nominal from the one and the Hede number from the other.
_RAADATA_INCOHERENT_IDS = frozenset({"167058", "167065", "167067", "167107", "167151"})

# Class-C records (SOURCES §13.19) whose own inventory number IS published on
# samlinger.natmus.dk, under another object id (found via api/Objectbrowse,
# 2026-10-12). Verified: same inventory number and find place on both sides;
# 818690 also year 1653, Norge, «H. 71B», skilling. Emitted as an extra source.
_KMM_PUBLISHED_UNDER = {"403404": "818690", "404261": "830521", "404262": "830522"}

_INV_RE = re.compile(r"^\s*([A-Za-z]+)\s+(\d+)")


def _raadata_other_object(src: dict, rd: dict) -> bool:
    """True when the cached web page under this numeric id describes a
    DIFFERENT museum object than the API record: the inventory numbers differ
    in prefix or in base number (e.g. id 405179: API «FP 3363.8», a Norwegian
    skilling; page «FP 3423.340», a Hamburg Hulpenning). A difference in the
    suffix only (leading zeros, «,x2» vs «,1», the FP 1780 off-by-one) is NOT
    treated as another object — see docs/SOURCES.md §13 (KMM id/inventory
    mismatch)."""
    if str(src.get("id")) in _RAADATA_INCOHERENT_IDS:
        return True
    a = _INV_RE.match(src.get("objectIdentification") or "")
    w = _INV_RE.match(rd.get("identifikation") or "")
    if not a or not w:
        return False
    return (a.group(1).upper(), a.group(2)) != (w.group(1).upper(), w.group(2))


# A rådata `beskrivelser` line that is ONLY a denomination («4 skilling
# rigsmønt», «½ specie», «søsling lybsk», «gylden»). `beskrivelser` is a
# free-form list — motif lines («Kronet DOC», «Højere port kronet af "O"…»)
# and catalogue lines sit in it too — so the whole line must match; a line that
# merely contains a denomination word is not taken. Used only when the ES
# record has no `nominal` (KMM 78541: ES nominal empty, web page «4 skilling
# rigsmønt»).
_RAADATA_NOMINAL_RE = re.compile(
    r"^(?:\d+|½|¼|⅛|\d+/\d+)?[ -]?"
    r"(?:skilling|sechsling/søsling|søsling|dobbelt[ -]?hvid|hvid|penning|"
    r"gylden|dukat|speciedaler|specie|"
    r"sterling|rigsdaler|daler|mark|øre|kroner?|(?:viertel ?)?witten|hulpenning)"
    r"(?:[ -](?:rigsmønt|lybsk|danske?|kurant|courant|banco|rigsbank))?$",
    re.IGNORECASE,
)


def _raadata_nominal(beskrivelser) -> str | None:
    # A trailing quoted gloss is not part of the denomination («1/2 penning;
    # "skærv"», KMM 418676).
    lines = [re.sub(r'\s*;\s*"[^"]*"$', "", line.strip())
             for line in beskrivelser or [] if isinstance(line, str)]
    hits = [ln for ln in lines if _RAADATA_NOMINAL_RE.match(ln)]
    # A bare «krone» is also a motif line (the crown on the coin); another
    # denomination line of the same record outranks it.
    hits.sort(key=lambda ln: ln.lower() == "krone")
    if hits:
        return hits[0]
    # «motif / denomination» — one line naming both («kors, løve i hver
    # vinkel / witten», KMM 168622): the last part alone is the denomination.
    for line in beskrivelser or []:
        if isinstance(line, str) and " / " in line:
            tail = line.rsplit(" / ", 1)[1].strip()
            if _RAADATA_NOMINAL_RE.match(tail):
                return tail
    return None


def _enrich_from_raadata(src: dict) -> dict:
    """Return a copy of `src` with ES-cache gaps filled from the web-rådata
    JSON (when a web page is cached for this object). Fills: measurements
    (weight), creationEvents (year), place (mint), and stashes the parsed
    beskrivelser catalogue under `_raadata_catalog` for `_catalog` to merge.
    Present ES values are never overridden. Gated by _USE_RAADATA
    (on by default; `--no-raadata` turns it off)."""
    if not _USE_RAADATA:
        return src
    rd = load_raadata(src.get("id"))
    if not rd:
        return src
    if _raadata_other_object(src, rd):
        # Enrich nothing, but keep the page's inventory number so the source
        # ref can tell the reader the object page shows another object.
        return {**src, "_raadata_other_inv": rd.get("identifikation").strip()}
    src = dict(src)
    src["_raadata_inv"] = (rd.get("identifikation") or "").strip()
    # weight — maalinger [{vaerdi, enhed:"g"}] → measurements [{dimension:Vægt}]
    if not src.get("measurements"):
        mm = [
            {"dimension": "Vægt", "data": m["vaerdi"]}
            for m in (rd.get("maalinger") or [])
            if m.get("enhed") == "g" and isinstance(m.get("vaerdi"), (int, float))
        ]
        if mm:
            src["measurements"] = mm
    # year / place — haendelser «Fremstilling» → creationEvents + place
    fremst = [h for h in (rd.get("haendelser") or []) if h.get("titel") == "Fremstilling"]
    if fremst:
        h0 = fremst[0]
        # A page may carry only `sluttid` (337 objects on the Denmark-page
        # entities, 2026-10-16) — that single year is the coin's own date:
        # checked against Hede's year list for every one of them that has a
        # Hede number and a parsed Hede page, 108 of 108 fall inside it (88
        # Danish volume, 20 Norwegian). Requiring `starttid` dropped them all.
        es_has_year = any(
            isinstance(e, dict) and (e.get("yearFrom") or e.get("yearTo"))
            for e in (src.get("creationEvents") or []))
        y_from = h0.get("starttid") or h0.get("sluttid")
        if not es_has_year and y_from and h0.get("starttid") and not h0.get("sluttid"):
            # Only a lower bound («1350 –», KMM 168622): the coin is dated
            # FROM that year, not to it — kept as the source's own hedge
            # (curator 2026-12-08), not shown as an exact year.
            src["_raadata_open_end"] = str(h0["starttid"]).strip()
        if not es_has_year and y_from:
            years = {"yearFrom": y_from,
                     "yearTo": h0.get("sluttid") or h0.get("starttid")}
            evs = [e for e in (src.get("creationEvents") or []) if isinstance(e, dict)]
            # Keep a year-less ES event's other content; only add the years.
            src["creationEvents"] = ([{**evs[0], **years}, *evs[1:]] if evs
                                     else [years])
        if not (src.get("place") or "").strip():
            loc = ((h0.get("lokalitet") or {}).get("angivelser") or "").strip()
            city = _raadata_place(loc)
            if city and src.get("id") not in _KMM_LOCALITY_NOT_MINT:
                src["place"] = city
    # typeNumber — rådata `klassifikationer` [{term, system:"Typenummer"}] is
    # the web-side equivalent of the ES `typeNumber` our cache lost for ~15k
    # objects (e.g. term «Ahlström 24»). Fill the gap so the existing _catalog
    # prefix parser handles it exactly like an ES-attested typeNumber.
    if not isinstance(src.get("typeNumber"), str) or not src["typeNumber"].strip():
        terms = [k.get("term") for k in (rd.get("klassifikationer") or [])
                 if isinstance(k, dict) and k.get("system") == "Typenummer"
                 and isinstance(k.get("term"), str) and k["term"].strip()]
        if terms:
            src["typeNumber"] = "; ".join(terms)
    else:
        # The ES typeNumber is present, but the object page may carry a newer
        # classification the ES snapshot lacks: kmk-417187 ES «4ᵦ men som B. 33»
        # vs web «Galster 85;Schou 28(?)», kmk-662149 «G. 88(?)» vs «Galster
        # 88;Schou 9» — 78 objects whose web term adds a register the ES one
        # does not give (2026-11-06). Stash it; _catalog UNIONs it, keeping both
        # values where the two disagree (curator 2026-11-06: take them too).
        terms = [k.get("term") for k in (rd.get("klassifikationer") or [])
                 if isinstance(k, dict) and k.get("system") == "Typenummer"
                 and isinstance(k.get("term"), str) and k["term"].strip()]
        web_tn = "; ".join(terms)
        if web_tn and web_tn.strip() != src["typeNumber"].strip():
            src["_raadata_typenumber"] = web_tn
    # nominal — ES `nominal` empty, the web page's description line names it.
    if not (src.get("nominal") or "").strip():
        nom = _raadata_nominal(rd.get("beskrivelser"))
        if nom:
            src["nominal"] = nom
    # catalogue — always stash for _catalog to UNION (the ES typeNumber and the
    # web beskrivelser can each carry refs the other lacks: e.g. ES «Sch 3» +
    # web «B 960» → schou 3 AND others [B# 960]).
    rc = _raadata_catalog(rd.get("beskrivelser"))
    if rc:
        src["_raadata_catalog"] = rc
    return src


def _inv_key(inv: str) -> str:
    """Inventory number with pure notation variants removed: a repeated base
    («FP 5149 5149.200» = «FP 5149.200») and leading zeros in the suffix
    («FP 3574.098» = «FP 3574.98»)."""
    inv = re.sub(r"^(\S+)\s+(\d+)\s+\2(?=\.)", r"\1 \2", inv.strip())
    return re.sub(r"(?<=[.,])0+(?=\d)", "", inv)


def _kmm_ref(rid, src: dict) -> str:
    """«KMM <id> (Inv. …)»; when the web object page under this id is another
    object (docs/SOURCES.md §13.19, class C) both inventory numbers are given."""
    inv = _inventory(src)
    other = src.get("_raadata_other_inv")
    web = src.get("_raadata_inv")
    if not other and inv and web and _inv_key(web) != _inv_key(inv):
        # Same object, but the page prints another inventory number (the
        # FP 1780 off-by-one, the FP 5215 «,x2»/«,1» form — SOURCES §13.19).
        other = web
    if inv and other:
        return (f"KMM {rid} (Inv. {inv}; die Webseite unter dieser "
                f"Objektnummer zeigt Inv. {other})")
    return f"KMM {rid}" + (f" (Inv. {inv})" if inv else "")


def _kmm_source(rid, src: dict) -> dict:
    """The record's own museum citation. When the object page under this id
    shows ANOTHER object (class C / `_RAADATA_INCOHERENT_IDS`, SOURCES
    §13.19) no link is emitted — it would lead the reader to the wrong coin,
    and the API record has no public URL (api.natmus.dk is switched off).
    The museum inventory number still identifies the object. Curator
    2026-10-12; re-check Wayback snapshots (docs/TODO.md) when IA is back."""
    if src.get("_raadata_other_inv"):
        inv = _inventory(src)
        return {"type": "museum",
                "ref": f"KMM {rid}" + (f" (Inv. {inv})" if inv else "")}
    return {"type": "museum",
            "url": f"https://samlinger.natmus.dk/KMM/object/{rid}",
            "ref": _kmm_ref(rid, src)}


# Lower bound 1370 (curator 2026-10-25): the Lybsk Møntfod reaches back to
# Galster 1, the Ribe hvid of c. 1380. A record dated before 1481 enters only
# when it belongs to the Danish realm or a land ruled with it — Norway, the
# duchy of Schleswig (a Danish fief), Holstein from 1460 (Christian I) — not
# the German or Swedish coins of those years.
# Lowered to 1350 (curator 2026-12-08): the Flensborg Viertelwitten Jesse 340
# (KMM 408018, «1350-1370») and the Ribe Witten «fra 1350» belong to period 0.
# The town entities `flensborg_medieval` / `ribe_medieval` (Danish towns —
# Ribe in the kingdom, Flensborg in the duchy of Schleswig) are in the early
# scope with the realm; without them every dated KMM record of the two towns
# before 1448 / 1397 fell to `early_entity`. Kiel is NOT: a town of the
# Schauenburg counts of Holstein, an imperial fief, which came to the Danish
# king only in 1460 (docs/research/hans_silver_1481_1513.md §10.1).
_EARLY_YEAR_FROM = 1350
_EARLY_ENTITIES = {"danish_realm", "danish_norway", "royal_slesvig",
                   "flensborg_medieval", "ribe_medieval"}


def _early_out_of_scope(yf: int | None, entity) -> bool:
    if yf is None or yf > 1480:
        return False
    ents = set(entity) if isinstance(entity, list) else {entity}
    allowed = _EARLY_ENTITIES | ({"royal_holstein"} if yf >= 1460 else set())
    return not ents or not ents <= allowed


# KMM stubs leave the corpus (curator 2026-11-05): a record KMM marks as a
# forgery; a record with neither a weight nor an image; a record with a weight
# but no image and no catalogue index. Such a record carries nothing that
# identifies the coin, yet it joined classes on nominal + ruler + year and was
# the commonest source of conflicts in the Hede-base rule. Image = the cached
# object page (`web/<id>.json` `billeder`, else an ImageObject / «/asset/» in
# `web/<id>.html`); with no page cached the image is unknown and the record is
# KEPT — fetch the page first. The filter runs on every record BEFORE §9a
# thinning, so a representative is chosen among the records that stay; a stub
# already in the seed is purged through write_v2_seed(exclude_ids=…) — the
# scope question belongs to this layer (ARCHITECTURE «Layers»), not to
# per-record `exclusions/` (curator 2026-11-05).
_STUB_IGNORED_CATALOG = frozenset({"numista", "bruun", "galster_volume", "hede_volume"})

# Records the curator keeps although the stub rule would drop them: an index
# record whose coin has no KMM record with an image (curator 2026-12-08:
# «якщо інших КММ з зображенням нема у цієї монети, то залиш»).
_STUB_KEEP = {
    "408018": "Flensborg Viertelwitten, Jesse 340, G. Fig. 2; no KMM record "
              "of this coin has an image (curator 2026-12-08)",
}


def _kmm_has_image(rid) -> bool | None:
    """An image OF THIS OBJECT. A page that shows another object (class C,
    `_RAADATA_INCOHERENT_IDS`, SOURCES §13.19) says nothing about it — then
    only the API record's own assets count (curator 2026-11-06: five FP 1780
    records stayed in the corpus on the neighbour's photographs)."""
    from fetch_kmk_web import WEB_CACHE
    j = WEB_CACHE / f"{rid}.json"
    if j.exists():
        try:
            rd = json.loads(j.read_text("utf-8"))
        except json.JSONDecodeError:
            rd = None
        if rd is not None:
            api = KMK_CACHE / f"{rid}.json"
            src = {}
            if api.exists():
                try:
                    src = json.loads(api.read_text("utf-8"))
                except json.JSONDecodeError:
                    src = {}
            if _raadata_other_object({**src, "id": str(rid)}, rd):
                rel = src.get("related") if isinstance(src.get("related"), dict) else {}
                return bool(rel.get("assets"))
            return bool(rd.get("billeder"))
    h = WEB_CACHE / f"{rid}.html"
    if h.exists():
        t = h.read_text(errors="ignore")
        return "ImageObject" in t or "/asset/" in t
    return None


# id → stub category, filled by build_entry during a run; build_seed passes the
# ids to write_v2_seed(exclude_ids=…) so a stub already in the seed is purged,
# and writes them to data/v2/_scope_dropped/kmk.yml for verify_reflow.
_STUB_DROPPED: dict[str, str] = {}


# Catalogue numbers the curator marked erroneous «(!)» on a KMM seed
# (`catalog_marks`, kind erroneous): {seed id: {(register, value)}}. Such a
# number is KMM's print, kept and shown, but it does not identify the coin, so
# the stub rule does not count it as an index (curator 2026-11-06, the FP 4227
# run whose «Hede 135-173» rise with the inventory number).
_ERRONEOUS_MARKS: dict[str, set] | None = None
# The full `catalog_marks` of every marked record, from the seeds AND from
# `_scope_dropped/kmk.yml`. A record the stub rule keeps out of the seed
# leaves the seed with its marks; the scope file carries them, so the next
# run still knows the number is marked (otherwise the record would come back
# unmarked and be dropped again on the run after — a flip-flop).
_MARKS_FULL: dict[str, list] = {}


def _erroneous_marks() -> dict[str, set]:
    global _ERRONEOUS_MARKS
    if _ERRONEOUS_MARKS is None:
        import yaml
        full: dict[str, list] = {}
        sd = PROJECT_ROOT / "data" / "v2" / "_scope_dropped" / "kmk.yml"
        if sd.exists():
            for sid, mks in ((yaml.safe_load(sd.read_text("utf-8")) or {})
                             .get("catalog_marks") or {}).items():
                if mks:
                    full[str(sid)] = list(mks)
        for p in sorted((PROJECT_ROOT / "data" / "v2" / "seed" / "kmk").glob("*.yml")):
            for c in (yaml.safe_load(p.read_text("utf-8")) or {}).get("coins") or []:
                if c.get("catalog_marks"):
                    full[str(c.get("id"))] = list(c["catalog_marks"])
        out: dict[str, set] = {}
        for sid, mks in full.items():
            for mk in mks:
                if isinstance(mk, dict) and mk.get("kind") == "erroneous" and mk.get("register"):
                    out.setdefault(sid, set()).add(
                        (mk["register"], str(mk.get("value")).strip()))
        _MARKS_FULL.clear()
        _MARKS_FULL.update(full)
        _ERRONEOUS_MARKS = out
    return _ERRONEOUS_MARKS


def _counted_index(entry: dict) -> bool:
    """A catalogue number that identifies the coin: not a register the rule
    ignores, not one the curator marked erroneous on this record."""
    marked = _erroneous_marks().get(str(entry.get("id")), set())
    for k, v in (entry.get("catalog") or {}).items():
        if k in _STUB_IGNORED_CATALOG or not v:
            continue
        vals = v if isinstance(v, (list, tuple)) else [v]
        if any((k, str(x).strip()) not in marked for x in vals if x not in (None, "")):
            return True
    return False


def _kmm_stub_category(entry: dict) -> str | None:
    if entry.get("forgery_flag") or _FORGERY_RE.search(str(entry.get("nominal") or "")):
        return "forgery"
    if entry["id"].split("-", 1)[1] in _STUB_KEEP:
        return None
    img = _kmm_has_image(entry["id"].split("-", 1)[1])
    if img is not False:
        return None
    if not entry.get("weight_rough_g"):
        return "no_weight_no_image"
    if not _counted_index(entry):
        return "weight_no_image_no_index"
    return None


def _kmm_stub(entry: dict) -> bool:
    return _kmm_stub_category(entry) is not None


def build_entry(src) -> dict | None:
    if (_is_exonumia_workdesc(src.get("workDescription"))
            or _is_exonumia_nominal(src.get("nominal"))):
        # Recorded in the scope ledger like a stub, so a final that exists
        # only through such records (a banknote or token classified before
        # the 2026-06-10 exonumia drop) leaves with them in absorb
        # (curator 2026-11-07).
        rid = str(src.get("id") or "")
        if rid.isdigit():
            _STUB_DROPPED[f"kmk-{rid}"] = "exonumia"
        return None
    src = _enrich_from_raadata(src)
    if src.get("id") in _KMM_DROP_IDS or str(src.get("id")) in {str(x) for x in _KMM_DROP_IDS}:
        return None
    rid = src.get("id")
    if not (isinstance(rid, int) or (isinstance(rid, str) and str(rid).isdigit())):
        return None
    rid = int(rid)

    yf, yl, year_verified = _year(src)
    # Era scope gate (mission lower bound 1481 / upper 1914). Undated kept —
    # finer dual-anchor (DK 1514 / German 1559) left to Phase 4.
    if yf is not None and (yf < _EARLY_YEAR_FROM or yf > 1914):
        # In the scope ledger like a stub: an unrecorded None left a record a
        # run before the gate had written in the seed for good (merge_seed
        # keeps what the builder no longer emits; curator 2026-11-25).
        _STUB_DROPPED[f"kmk-{rid}"] = "era"
        return None

    mint, mintmaster = _split_place(src)
    nation = src.get("nation")
    # A mint written in `nominal` with `place` empty («landskrone»): the town
    # moves to `mint`; the nominal stays empty unless a curator erratum
    # supplies it (curator 2026-10-19).
    nominal = src.get("nominal") or None
    _nom_err = _KMM_NOMINAL_ERRATA.get(rid)
    if (mint is None and isinstance(nominal, str)
            and canon_for_alias(nominal.strip().lower()) is not None):
        mint = display_for_alias(nominal.strip().lower())
        nominal = None
    if _nom_err and (src.get("nominal") or "").strip() == _nom_err[0]:
        nominal = _nom_err[1]
    _nominal_printed = None
    if _is_korshvid_hvid(nominal, src.get("authority")):
        _nominal_printed, nominal = nominal, "hvid"
    elif _is_firehvid_skilling(nominal):
        _nominal_printed, nominal = nominal, "skilling"
    # Entity routing: mint first (precise), nation fallback (coarse).
    # An alternative place («Malmø eller København») is routed by every
    # alternative: one entity when they agree, the list when they do not —
    # `classify_mint_to_entity` splits the string itself.
    _alt_place = isinstance(mint, str) and bool(_ALT_PLACE_RE.search(mint))
    entity = classify_mint_to_entity(mint, year=yf) if mint else None
    via = "mint" if entity else None
    if entity is None:
        entity = classify_nation_to_entity(nation, year=yf)
        via = "nation" if entity else None

    metal = _metal(src)
    w = _weight(src)
    catalog = _catalog(src)

    if yf is not None and yl is not None and yf == yl:
        year_label = str(yf)
    elif yf is not None:
        year_label = f"{yf}-{yl}"
    else:
        year_label = None

    entry = {
        "id": f"kmk-{rid}",
        "fuss": "seed_unsorted",
        "phase": "kmk",
        "kind": "kurant",
        "issuing_entity": entity,             # None → _unclassified.yml
        "entity_classified_via": via,
        "nominal": nominal,
        "metal": metal,
        "metal_verified": metal is not None,
        "mint": mint,
        "mint_verified": mint is not None and not _alt_place and not (
            _is_disputed_joint(mint)),
        "ruler": _ruler(src),
        "mintmaster": mintmaster,
        "year_first": yf,
        "year_last": yl,
        "year_label": year_label,
        "year_ranges": [[yf, yl]] if yf is not None else None,
        # Only emitted when False (reign-window estimate); renderer
        # defaults to verified=true, so a normal dated coin stays clean.
        "year_verified": False if not year_verified else None,
        "weight_rough_g": w,
        "weight_rough_verified": w is not None,
        "catalog": catalog or None,
        "verified": False,
        "sources": [_kmm_source(rid, src)],
    }
    # Coin.uncertainty (curator 2026-10-29): a reign-window year is ours; a
    # ruler KMM itself questions («Christian 1?») is the museum's own doubt.
    if not year_verified:
        unc.add(entry, "year", "reign", "kmk", value=unc.year_value(yf, yl))
    elif src.get("_raadata_open_end") and yf is not None:
        entry["year_verified"] = False
        unc.add(entry, "year", "after", "kmk",
                as_printed=f"{src['_raadata_open_end']} –",
                value=unc.year_value(yf, yl))
    if "?" in (src.get("authority") or ""):
        unc.add(entry, "ruler", "doubt", "kmk",
                as_printed=src["authority"].strip(), value=entry.get("ruler"))
    # KMM's own forgery remark (typeNumber «falsk?», «Falsk som H. 52»,
    # «samtidig forfalskning?»; workDescription «Mønt, falsk»), verbatim.
    # Not acted on anywhere yet (curator 2026-10-17).
    _fl = [s for s in (src.get("typeNumber"), src.get("workDescription"))
           if isinstance(s, str) and _FORGERY_RE.search(s)]
    if _fl:
        entry["forgery_flag"] = "; ".join(_fl)
    _alt = _KMM_PUBLISHED_UNDER.get(str(rid))
    if _alt:
        entry["sources"].append({
            "type": "museum",
            "url": f"https://samlinger.natmus.dk/KMM/object/{_alt}",
            "ref": f"KMM {_alt} (Inv. {_inventory(src)})",
        })
    _err = _KMM_PLACE_ERRATA.get(rid)
    if _err and (src.get("place") or "").strip() == _err[0]:
        entry["sources"].append(dict(_err[2]))
    if _nom_err and (src.get("nominal") or "").strip() == _nom_err[0]:
        entry["sources"].append(dict(_nom_err[2]))
    if _nominal_printed:
        # What KMM printed, kept beside the renamed nominal (trace_coin why).
        entry["_nominal_printed"] = _nominal_printed
    _colony = _KMM_COLONY_PLACES.get((src.get("place") or "").strip().casefold())
    if _colony:
        entry["issuing_entity"] = _colony
        entry["entity_classified_via"] = "place"
    # Tradition-driven entity rules (`data/v2/entity_routing_rules.yml`), the
    # same layer the Numista and NumisMaster builders apply. Without it the
    # Gottorp / Sonderburg ducal relocations of 66f1eb5 lived only in the seed
    # data, applied after the fact by audit_entity_misclassifications — so a
    # plain KMM re-seed silently sent 147 ducal coins back to the Danish pages
    # (measured 2026-10-06). Safe-mode as everywhere: a rule re-routes only a
    # coin whose mint is absent or unverified; otherwise it leaves a hint.
    routed_ent, hint = route_entity_with_rules(dict(entry), default_entity=entry["issuing_entity"])
    if routed_ent != entry["issuing_entity"]:
        entry["issuing_entity"] = routed_ent
    if _early_out_of_scope(yf, entry["issuing_entity"]):
        _STUB_DROPPED[entry["id"]] = "early_entity"     # see the era gate
        return None
    if hint is not None:
        entry["_entity_routing_hint"] = hint
    # _source_note candidate (Phase-1, commit 80a1b62): KMM's `motif` (Danish),
    # cleaned + language-tagged for the later note-selector. Non-schema
    # (underscore) → stripped before the strict Coin schema at final/render.
    # Wiring here (the deferred follow-up) makes a re-seed reproduce it durably
    # instead of dropping the one-off population. None → filtered out below.
    entry["_source_note"] = source_note(src.get("motif"), "da")
    _cat = _kmm_stub_category(entry)
    if _cat:
        _STUB_DROPPED[entry["id"]] = _cat
        return None
    # A record back in scope takes its marks back from the scope file.
    if not entry.get("catalog_marks") and _MARKS_FULL.get(entry["id"]):
        entry["catalog_marks"] = _MARKS_FULL[entry["id"]]
    return {k: v for k, v in entry.items() if v is not None}


def _thin_post_merge(coins: list) -> list:
    """Seed-layer volume control (§9a-safe: same-weight duplicates + weightless
    excess, never a curated record — see lib.seed_thin.thin_safe), applied by
    write_v2_seed to each entity's merged list BEFORE the file is rendered, so
    an unchanged entity keeps its generated_at. Same rule the standalone
    thin_kmk_seed.py applies to files on disk."""
    from lib.seed_thin import prune_stale_thinned, thin_safe
    own = {f"kmk-{rid}" for rid in _KMM_OWN_RECORD}
    kept, st = thin_safe([c for c in coins if c.get("id") not in own],
                         protected=_EXCLUDED_IDS)
    keep_ids = {id(c) for c in kept} | {id(c) for c in coins if c.get("id") in own}
    kept = [c for c in coins if id(c) in keep_ids]       # input order
    print(f"    thinned {st['before']} → {st['after']} "
          f"({st['thinned_buckets']} buckets)")
    if _DECIDED_IDS:
        pr = prune_stale_thinned(kept, _DECIDED_IDS, st["assignments"],
                                 _kmm_source_id)
        if pr["links_pruned"]:
            print(f"    pruned {pr['links_pruned']} stale _thinned_from link(s), "
                  f"{pr['citations_pruned']} citation(s) they had carried")
    return kept


# Ids this run emits (set by build_seed before write_v2_seed). Thinning runs per
# entity inside the writer, so the whole-source view the stale-link pruning
# needs has to be handed in from here.
_DECIDED_IDS: set[str] = set()


def _load_excluded_ids() -> frozenset:
    """Every seed id listed in data/v2/exclusions/*.yml (any entity)."""
    import yaml as _yaml
    out: set[str] = set()
    for p in (PROJECT_ROOT / "data" / "v2" / "exclusions").glob("*.yml"):
        for e in (_yaml.safe_load(p.read_text()) or {}).get("exclusions") or []:
            if isinstance(e, dict) and e.get("id"):
                out.add(str(e["id"]))
    return frozenset(out)


_EXCLUDED_IDS: frozenset = frozenset()

# KMM records the curator keeps as records of their own: the seed-layer
# thinning never folds them into a bucket representative, and they are never
# made one. A weightless record otherwise collapses with every weightless
# record of the same nominal + ruler, whatever the KMM record holds beyond
# that. Keyed by KMM object id.
#   * 427531, 427532, 427533 (FP 1953.36, .35, .34) — Hans «skilling», no
#     weight and no typeNumber, three photographs each; folded into kmk-312170
#     (the undocumented Hans Skilling) by thinning. Curator (Serhii) 2026-10-22.
_KMM_OWN_RECORD = {"427531", "427532", "427533"}

_KMM_OBJECT_RE = re.compile(r"/KMM/object/(\d+)")


def _kmm_source_id(source: dict) -> str | None:
    """Seed id of the KMM object a citation points at («…/KMM/object/354144»
    → «kmk-354144»), or None for any other citation."""
    m = _KMM_OBJECT_RE.search(str(source.get("url") or ""))
    return f"kmk-{m.group(1)}" if m else None


def _write_scope_dropped() -> None:
    """data/v2/_scope_dropped/kmk.yml — every KMM record the stub rule keeps
    out of the seed, with its category. Machine-written on each full run;
    verify_reflow reads it to tell a deliberate scope drop from data loss."""
    out = PROJECT_ROOT / "data" / "v2" / "_scope_dropped" / "kmk.yml"
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "source": "kmk",
        "rule": ("KMM stub (curator 2026-11-05): a forgery; no weight and no "
                 "image; or a weight with no image and no catalogue index. "
                 "exonumia (§9.2; ledger since curator 2026-11-07): a medal, "
                 "jeton, token, banknote or other non-coin object. "
                 "era / early_entity (curator 2026-11-25): dated before 1370 "
                 "or after 1914, or before 1481 under an entity outside the "
                 "early scope."),
        "dropped": {k: _STUB_DROPPED[k] for k in sorted(_STUB_DROPPED)},
    }
    _erroneous_marks()
    kept = {k: _MARKS_FULL[k] for k in sorted(_STUB_DROPPED) if _MARKS_FULL.get(k)}
    if kept:
        payload["catalog_marks"] = kept
    # The file's own serializer (yaml_io family), so a re-read and re-save
    # does not reformat it (pre-commit Check 9).
    from lib import yaml_io
    with open(out, "w") as f:
        yaml_io.make_yaml(out).dump(payload, f)


def _web_only_sources(es_ids: set[str]) -> list[dict]:
    """ES-shaped shells for objects cached only as a web page. Only the
    fields the ES record would carry and the rådata cannot fill through
    `_enrich_from_raadata`: id, inventory number, KMM collection, the realm
    (the head of the «Fremstilling» locality, «Danmark - Flensborg» →
    «Danmark»), and whether images exist. A page of another collection
    (FLM, DO — noise of the web search) is not a KMM record and is skipped."""
    out = []
    web = KMK_CACHE / "web"
    ids = sorted({p.stem for p in web.glob("[0-9]*.*")
                  if p.suffix in (".json", ".html")} - es_ids, key=int)
    for rid in ids:
        rd = load_raadata(rid)
        if not rd or (rd.get("samling") or "KMM") != "KMM":
            continue
        fremst = [h for h in (rd.get("haendelser") or [])
                  if h.get("titel") == "Fremstilling"]
        loc = (((fremst[0].get("lokalitet") or {}).get("angivelser") or "")
               if fremst else "")
        # «Danmark - Flensborg» → the head; a bare «Danmark» (KMM 651168, no
        # mint recorded) is the realm itself.
        nation = loc.split(" - ")[0].strip()
        out.append({
            "id": int(rid),
            "collection": "KMM",
            "objectIdentification": (rd.get("identifikation") or "").strip(),
            "nation": nation,
            "place": "",
            "nominal": "",
            "drawingExists": bool(rd.get("billeder")),
            "_web_only": True,
        })
    return out


def build_seed(dry_run: bool, limit: int | None,
               no_thin: bool = False) -> int:
    files = sorted(p for p in KMK_CACHE.glob("[0-9]*.json"))
    _erroneous_marks()  # load marks (seeds + scope file) before any entry
    entries: list[dict] = []
    scanned = skipped = 0
    srcs = []
    for p in files:
        try:
            srcs.append(json.loads(p.read_text()))
        except json.JSONDecodeError:
            continue
    # Records cached ONLY as a web object page (curator 2026-12-08): the ES
    # endpoint is dead, so objects found after its shutdown (the Flensborg /
    # Ribe Witten of period 0) exist only in `web/`. They enter as an ES-shaped
    # shell that `_enrich_from_raadata` fills exactly like an ES record whose
    # fields are empty.
    if _USE_RAADATA:
        srcs.extend(_web_only_sources({str(s.get("id")) for s in srcs}))
    for src in srcs:
        if limit is not None and scanned >= limit:
            break
        scanned += 1
        e = build_entry(src)
        if e is not None and src.get("_web_only") and not e.get("issuing_entity"):
            e = None    # a web-only object outside every entity (Rome, …)
        if e is None:
            skipped += 1
            continue
        entries.append(e)

    classified = sum(1 for e in entries if e.get("issuing_entity"))
    via_mint = sum(1 for e in entries if e.get("entity_classified_via") == "mint")
    via_nation = sum(1 for e in entries if e.get("entity_classified_via") == "nation")
    print(f"  scanned {scanned} cache files → {len(entries)} coin entries "
          f"({skipped} skipped: exonumia/era/no-id); "
          f"{classified} entity-classified (mint={via_mint}, nation={via_nation}), "
          f"{len(entries) - classified} → _unclassified")

    scope_note = (
        "KMM Copenhagen seed — records from the Royal Coin Cabinet "
        "(Den Kgl. Mønt- og Medaillesamling, Nationalmuseet; api.natmus.dk), "
        "built directly from the whole-record _source cache (nation-scoped at "
        "harvest). Coin-only (§9.2 exonumia excluded; era 1481-1914, undated "
        "kept). Mint city → entity via classify_mint_to_entity; realm fallback "
        "via classify_nation_to_entity (entity_classified_via records which). "
        "Museum-attested fields carry verified=true (weight only — no diameter/"
        "fineness). Phase-4 assigns Müntzfuß/phase; cross-source merger "
        "deduplicates against Hede/Bruun/Numista/IKMK/etc."
    )
    _DECIDED_IDS.clear()
    _DECIDED_IDS.update(e["id"] for e in entries if e.get("id"))
    global _EXCLUDED_IDS
    _EXCLUDED_IDS = _load_excluded_ids()
    write_v2_seed(
        entries,
        source_name="kmk",
        source_label="KMM (Nationalmuseet, api.natmus.dk)",
        scope_note=scope_note,
        dry_run=dry_run,
        post_merge=None if no_thin else _thin_post_merge,
        exclude_ids=frozenset(_STUB_DROPPED),
    )
    if not dry_run and limit is None:
        _write_scope_dropped()
    # Seed-layer volume control runs INSIDE write_v2_seed (post_merge =
    # _thin_post_merge), on each entity's merged list before the file is
    # rendered. The §9a envelope itself is computed after absorb, on a merged
    # coin's weight list (thin_final_weight_lists.py, run_v2_pipeline.sh).
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true", help="persist (default: dry-run)")
    ap.add_argument("--limit", type=int, default=None,
                    help="process only N cache files (subset test)")
    ap.add_argument("--no-thin", action="store_true",
                    help="skip the §9a over-sample thinning post-pass "
                         "(emit the raw per-specimen seed)")
    ap.add_argument("--raadata", action="store_true",
                    help="deprecated no-op — rådata enrichment is now the "
                         "default; kept so existing invocations keep working")
    ap.add_argument("--no-raadata", action="store_true",
                    help="§DB: SKIP the web-rådata enrichment "
                         "(scripts/cache/kmk/web/<id>.json — weight/year/mint/"
                         "catalogue) and build purely from the ES cache. Not the "
                         "default: the committed seed is the enriched artefact, "
                         "and a plain re-seed without enrichment DELETES the "
                         "year/mint/catalogue it supplied (merge_one drops an "
                         "un-curated field the fresh entry omits). Use only when "
                         "you deliberately want the un-enriched shape.")
    args = ap.parse_args()
    global _USE_RAADATA
    _USE_RAADATA = not args.no_raadata
    return build_seed(dry_run=not args.write,
                      limit=args.limit, no_thin=args.no_thin)


if __name__ == "__main__":
    raise SystemExit(main())
