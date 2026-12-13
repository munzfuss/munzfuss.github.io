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
  the figure would be theirs together. The weight of a piece the record calls a
  fragment (``fragment_raw``) carries the mark «(f)»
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

# Records whose metal cannot stand beside the type they cite. SHM 302225 has
# «Koppar» on the hvid Galster 142, whose assayed specimens (Lindblad 2017) are
# billon → no metal, the type's own stands. (SHM 3259348, «Koppar» on Galster 5,
# is the copper issue of that penny: kept, curator 2026-12-13. A «kopparsterling» of «Silver», 3 records, is caught by name.)
_DOUBTED_METAL = {"302225_KMK"}

# «Silver, Koppar» in the record, about 0,5 % Ag in the assay of the very same
# piece: SHM 3490160 / 3490166 / 3490159 are Heljeback 2016:1 Nr 35 / 36 / 37
# (weight, outline and holes agree on the photographs) — the copper issue of
# Galster 5 (curator 2026-12-13). One piece counts once: its weight stands with
# the assay it pairs with, the SHM record adds the museum citation and photo.
_ASSAYED_METAL = {"3490160": "copper", "3490166": "copper", "3490159": "copper"}

# Weights no hvid can have (368, 85 and 7 g; the museum's other hvide weigh
# 0.07–1.8 g): kept as printed, marked «(!)» and out of all arithmetic.
_HVID_MAX_G = 5


def _wrong_weight(w: float) -> dict:
    de = f"{w:g}".replace(".", ",")
    return {
        "de": f"Als Gewicht eines Hvid nicht möglich. Der Datensatz gibt {de} g; die übrigen Hvide im SHM Stockholm wiegen unter 2 g. Vermutlich ein falsch gesetztes Dezimalkomma; das richtige Gewicht ist nicht bekannt.",
        "en": f"Not possible as the weight of a hvid. The record gives {w:g} g; the other hvide at SHM Stockholm weigh less than 2 g. Presumably a misplaced decimal point; the correct weight is not known.",
        "uk": f"Неможлива вага для гвіда. Запис подає {de} г; решта гвідів у SHM Stockholm важить менше 2 г. Імовірно, неправильно поставлено десяткову кому; правильна вага невідома.",
        "da": f"Ikke mulig som vægt for en hvid. Posten angiver {de} g; de øvrige hvide i SHM Stockholm vejer under 2 g. Formentlig et forkert sat decimalkomma; den rigtige vægt kendes ikke.",
    }


# Readings the curator called suspect (2026-12-03): object number → reason
_SUSPECT_WEIGHTS = {
    "3415368": {
        "de": "Doppelt so schwer wie der Typ. Der Datensatz gibt 1,43 g für ein Stück; die übrigen 573 gewogenen Sterlinge Galster 4 im SHM Stockholm wiegen 0,30–1,08 g, im Median 0,72 g. Ob ein Schreibfehler, zwei zusammen gewogene Stücke oder ein überschweres Stück vorliegt, ist nicht geklärt.",
        "en": "Twice the weight of the type. The record gives 1.43 g for one piece; the other 573 weighed sterlings Galster 4 at SHM Stockholm weigh 0.30–1.08 g, with a median of 0.72 g. Whether this is a slip, two pieces weighed together or an overweight piece is not settled.",
        "uk": "Удвічі важчий за тип. Запис подає 1,43 г для однієї монети; решта 573 зважених стерлінгів Galster 4 у SHM Stockholm важить 0,30–1,08 г, медіана 0,72 г. Чи це описка, чи дві монети, зважені разом, чи надважкий екземпляр, не з'ясовано.",
        "da": "Dobbelt så tung som typen. Posten angiver 1,43 g for ét stykke; de øvrige 573 vejede sterlinge Galster 4 i SHM Stockholm vejer 0,30–1,08 g, med en median på 0,72 g. Om det er en skrivefejl, to stykker vejet sammen eller et overvægtigt stykke, er ikke afklaret.",
    },
}

# The weight of a piece the record itself calls a fragment (curator 2026-12-12).
# The record's words → their translation; in Danish «fragment» needs none.
_FRAGMENT_TERMS = {
    "fragment": {"de": "Fragment", "en": "fragment", "uk": "фрагмент"},
    "obestämt myntfragment": {
        "de": "unbestimmtes Münzfragment", "en": "undetermined coin fragment",
        "uk": "невизначений монетний фрагмент", "da": "ubestemt møntfragment"},
    "fragmenterad": {"de": "fragmentiert", "en": "fragmented",
                     "uk": "фрагментований", "da": "fragmenteret"},
}
# whose weight it is: the fragment's, or the fragmented piece's
_FRAGMENT_OF = {
    "fragment": {"de": "des Fragments", "en": "of the fragment",
                 "uk": "фрагменту", "da": "fragmentets"},
    "piece": {"de": "des fragmentierten Stücks", "en": "of the fragmented piece",
              "uk": "фрагментованому екземпляру", "da": "det fragmenterede stykkes"},
}


def _fragment_weight(raw: str) -> dict:
    tr = _FRAGMENT_TERMS[raw.lower()]        # a new wording must be translated
    da = f" (overs.: «{tr['da']}»)" if "da" in tr else ""
    of = _FRAGMENT_OF["piece" if raw.lower() == "fragmenterad" else "fragment"]
    return {
        "de": f"SHM Stockholm beschreibt das Stück als «{raw}» (dt.: «{tr['de']}»). Das Gewicht ist das {of['de']}, nicht einer ganzen Münze.",
        "en": f"SHM Stockholm describes the piece as «{raw}» (transl.: «{tr['en']}»). The weight is that {of['en']}, not of a whole coin.",
        "uk": f"SHM Stockholm описує екземпляр як «{raw}» (перекл.: «{tr['uk']}»). Вага належить {of['uk']}, а не цілій монеті.",
        "da": f"SHM Stockholm beskriver stykket som «{raw}»{da}. Vægten er {of['da']}, ikke en hel mønts.",
    }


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


# A dating SHM prints that the literature has given up: (register, number,
# dating) → (kind of mark, reason). The seed then carries no year (the class's comes
# from the other sources) and shows the printed one as `year_mark` «(!)» / «(*)».
# Galster 22, the Council's hvid of Malmø: 119 of SHM's 128 have «1448», the
# dating before Østergaard 1995, 8 have «1481 – 1483» (curator 2026-12-02).
# Galster 21, the skilling, IS of 1448 (Stefke 1995): not listed here.
# Hede 23, the blaffert with the crowned C: Christian II's, with the texts of the
# KMM records of the type (curator 2026-11-08).
_OLD_DATINGS = {
    ("galster", "22", "1448"): ("erroneous", {
        "de": "Ältere Datierung.\n[b]danskmoent.dk[/b]: [i]«Denne hvid henførtes længe til interregnet 1448, men synes nu præget af rigsrådet i perioden 1481-1483 inden kong Hans.»[/i] (dt.: «Dieser Hvid wurde lange dem Interregnum 1448 zugewiesen, scheint nun aber vom Reichsrat in der Zeit 1481–1483 vor König Hans geprägt.»)\n[b]Stefke 1995[/b]: [i]«Det danske rigsråd har i 1448 kun ladet præge skillinge og 1481-83 kun hvide»[/i] (dt.: «Der dänische Reichsrat hat 1448 nur Skillinge und 1481–83 nur Hvide prägen lassen»).",
        "en": "Older dating.\n[b]danskmoent.dk[/b]: [i]«Denne hvid henførtes længe til interregnet 1448, men synes nu præget af rigsrådet i perioden 1481-1483 inden kong Hans.»[/i] (transl.: «This hvid was long assigned to the interregnum of 1448, but now appears to have been struck by the Council of the Realm in the period 1481–1483, before King Hans.»)\n[b]Stefke 1995[/b]: [i]«Det danske rigsråd har i 1448 kun ladet præge skillinge og 1481-83 kun hvide»[/i] (transl.: «The Danish Council of the Realm had only skillings struck in 1448 and only hvide in 1481–83»).",
        "uk": "Старе датування.\n[b]danskmoent.dk[/b]: [i]«Denne hvid henførtes længe til interregnet 1448, men synes nu præget af rigsrådet i perioden 1481-1483 inden kong Hans.»[/i] (перекл.: «Цей гвід довго відносили до міжкоролів’я 1448 року, але тепер видається, що його карбувала державна рада в період 1481–1483 років, до короля Ганса.»)\n[b]Stefke 1995[/b]: [i]«Det danske rigsråd har i 1448 kun ladet præge skillinge og 1481-83 kun hvide»[/i] (перекл.: «Данська державна рада в 1448 році карбувала лише скілінги, а в 1481–83 роках — лише гвіди»).",
        "da": "Ældre datering.\n[b]danskmoent.dk[/b]: [i]«Denne hvid henførtes længe til interregnet 1448, men synes nu præget af rigsrådet i perioden 1481-1483 inden kong Hans.»[/i]\n[b]Stefke 1995[/b]: [i]«Det danske rigsråd har i 1448 kun ladet præge skillinge og 1481-83 kun hvide»[/i].",
    }),
    ("hede", "23", "1534-1559"): ("suspect", {
        "de": "SHM Stockholm gibt die Regierungszeit Christians III., dem es das Stück zuschreibt.\n[b]danskmoent.dk (Blaffert)[/b]: [i]«Christian 2. (1513-1523) … Tidligere henført til Christian 1. og Christian 3.»[/i] (Übers.: «Christian II. (1513–1523) … Früher Christian I. und Christian III. zugeschrieben»).\n[b]Ingvardson 2023 (Myntstudier 2023:1, S. 23)[/b]: [i]«Omdateret, se Siegs Møntkatalog»[/i] (Übers.: «umdatiert, siehe Siegs Møntkatalog»).",
        "en": "SHM Stockholm gives the reign of Christian III, to whom it attributes the piece.\n[b]danskmoent.dk (Blaffert)[/b]: [i]«Christian 2. (1513-1523) … Tidligere henført til Christian 1. og Christian 3.»[/i] (transl.: «Christian II (1513–1523) … Formerly attributed to Christian I and Christian III»).\n[b]Ingvardson 2023 (Myntstudier 2023:1, p. 23)[/b]: [i]«Omdateret, se Siegs Møntkatalog»[/i] (transl.: «redated, see Siegs Møntkatalog»).",
        "uk": "SHM Stockholm подає роки правління Christian III, якому приписує монету.\n[b]danskmoent.dk (Blaffert)[/b]: [i]«Christian 2. (1513-1523) … Tidligere henført til Christian 1. og Christian 3.»[/i] (перекл.: «Christian II (1513–1523) … Раніше відносили до Christian I і Christian III»).\n[b]Ingvardson 2023 (Myntstudier 2023:1, с. 23)[/b]: [i]«Omdateret, se Siegs Møntkatalog»[/i] (перекл.: «передатовано, див. Siegs Møntkatalog»).",
        "da": "SHM Stockholm angiver Christian 3.s regeringstid og henfører stykket til ham.\n[b]danskmoent.dk (Blaffert)[/b]: [i]«Christian 2. (1513-1523) … Tidligere henført til Christian 1. og Christian 3.»[/i].\n[b]Ingvardson 2023 (Myntstudier 2023:1, s. 23)[/b]: [i]«Omdateret, se Siegs Møntkatalog»[/i].",
    }),
}

# A mint SHM gives that the literature doubts: (register, number, mint) → reason
# of the suspect `mint_mark`.
_SUSPECT_MINTS = {
    ("hede", "23", "Flensburg"): {
        "de": "Prägeort nach SHM Stockholm.\n[b]danskmoent.dk (Hede 23)[/b] nach Sømod: [i]«C'et er kronet og at mønten derfor må være præget i kongeriget (Malmø)»[/i] (Übers.: «das C ist gekrönt, daher muss die Münze im Königreich (Malmø) geprägt sein»); in Schleswig und Holstein war der König nur Herzog, und Herzogskronen sind auf Münzen nicht bekannt.\n[b]Nöbbe (NNÅ 1938)[/b] zählt den Blaffert mit gekröntem C zu den Flensburger Prägungen und druckt zwei Schriftstücke Christians III. zur Flensburger Münze, die den Blaffert nennen: seinen Brief an Lübeck und Hamburg vom Dezember 1544, [i]«vf doppelte vnnd einfaltige schilling, söszling, wittenn, blaffert vnnd pfenninge»[/i], und die Münzordnung vom 22. Januar 1547, [i]«vnd dan blaffert vnnd pfennifige soll gemuntzt vnd geschlagenn werdenn»[/i]. Beide nennen die Münzsorte, nicht das Münzbild.\nEin Fund, der die Zuweisung entscheidet, ist nicht bekannt.",
        "en": "Mint as given by SHM Stockholm.\n[b]danskmoent.dk (Hede 23)[/b] after Sømod: [i]«C'et er kronet og at mønten derfor må være præget i kongeriget (Malmø)»[/i] (transl.: «the C is crowned, so the coin must have been struck in the kingdom (Malmø)»); in Schleswig and Holstein the king was only duke, and ducal crowns are not known on coins.\n[b]Nöbbe (NNÅ 1938)[/b] counts the blaffert with the crowned C among the Flensborg strikes and prints two documents of Christian III on the Flensborg mint that name the blaffert: his letter to Lübeck and Hamburg of December 1544, [i]«vf doppelte vnnd einfaltige schilling, söszling, wittenn, blaffert vnnd pfenninge»[/i] (transl.: «on double and single schillings, sechslings, wittens, blafferts and pfennigs»), and the mint ordinance of 22 January 1547, [i]«vnd dan blaffert vnnd pfennifige soll gemuntzt vnd geschlagenn werdenn»[/i] (transl.: «and then blafferts and pfennigs shall be coined and struck»). Both name the denomination, not the design.\nNo find that settles the attribution is known.",
        "uk": "Місце карбування за SHM Stockholm.\n[b]danskmoent.dk (Hede 23)[/b] за Sømod: [i]«C'et er kronet og at mønten derfor må være præget i kongeriget (Malmø)»[/i] (перекл.: «C коронований, тож монету мусили карбувати в королівстві (Malmø)»); у Шлезвігу й Гольштейні король був лише герцогом, а герцогських корон на монетах не знають.\n[b]Nöbbe (NNÅ 1938)[/b] зараховує блаферт із коронованим C до флензбурзьких карбувань і друкує два документи Christian III про монетний двір у Flensborg, де названо блаферт: лист до Lübeck і Hamburg, грудень 1544 р., [i]«vf doppelte vnnd einfaltige schilling, söszling, wittenn, blaffert vnnd pfenninge»[/i] (перекл.: «щодо подвійних і простих шилінгів, зекслінгів, вітенів, блафертів і пфенігів»), та монетну ординацію від 22 січня 1547 р., [i]«vnd dan blaffert vnnd pfennifige soll gemuntzt vnd geschlagenn werdenn»[/i] (перекл.: «а потім мають карбувати блаферти та пфеніги»). Обидва називають номінал, а не зображення на монеті.\nЗнахідки, яка розв'язала б атрибуцію, не відомо.",
        "da": "Møntsted efter SHM Stockholm.\n[b]danskmoent.dk (Hede 23)[/b] efter Sømod: [i]«C'et er kronet og at mønten derfor må være præget i kongeriget (Malmø)»[/i]; i Slesvig og Holsten var kongen kun hertug, og hertugkroner kendes ikke på mønter.\n[b]Nöbbe (NNÅ 1938)[/b] regner blafferten med det kronede C til de flensborgske prægninger og trykker to dokumenter af Christian 3. om mønten i Flensborg, der nævner blafferten: hans brev til Lübeck og Hamburg fra december 1544, [i]«vf doppelte vnnd einfaltige schilling, söszling, wittenn, blaffert vnnd pfenninge»[/i] (overs.: «om dobbelte og enkelte skillinge, søslinge, hvide, blafferter og penninge»), og møntordningen af 22. januar 1547, [i]«vnd dan blaffert vnnd pfennifige soll gemuntzt vnd geschlagenn werdenn»[/i] (overs.: «og dernæst skal der møntes og slås blafferter og penninge»). Begge nævner møntsorten, ikke møntbilledet.\nEt fund, der afgør henførelsen, kendes ikke.",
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
    # An undated coin with a Jesse number is of the Wendish union's time, before
    # 1448 at Flensburg (all its Jesse numbers are of 1350–1400).
    year = y0 or (1400 if any(lit.get("register") == "Jesse"
                              for lit in side.get("literature") or []) else None)
    entity = classify_mint_to_entity(towns, year=year) if towns else None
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
    metal = (None if side["object_number"] in _DOUBTED_METAL
             else _ASSAYED_METAL.get(side["object_number"])
             or _metal(side.get("materials") or []))
    w, d = side.get("weight_g"), side.get("diameter_mm")
    if str(side.get("parts") or "1") != "1":      # «1» — a string in the API
        print(f"  SHM {side['object_number']}: {side['parts']} pieces, "
              "measurements left out", file=sys.stderr)
        w = d = None
    if side["object_number"] in _ASSAYED_METAL:
        w = None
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
        # kept as printed, but it decides nothing against another source
        "metal_verified": (metal is not None
                           and not (metal == "silver" and (nominal or "").endswith("Kobbersterling"))),
        "weight_rough_g": [{"value": w, "source": SOURCE}] if w is not None else None,
        "weight_rough_verified": w is not None,
        "diameter_mm": [{"value": d, "source": SOURCE}] if d is not None else None,
        "diameter_mm_verified": d is not None,
        "issuing_entity": entity,
        "verified": False,
        "sources": [{"type": "museum", "url": side["url"], "ref": _ref(side),
                     "image": bool(side.get("images"))}],
    }
    if w is not None and w > _HVID_MAX_G and (nominal or "").endswith("Hvid"):
        e["weight_rough_g"][0]["erroneous"] = _wrong_weight(w)
        e["weight_rough_verified"] = False
    elif w is not None and side["object_number"] in _SUSPECT_WEIGHTS:
        e["weight_rough_g"][0]["suspect"] = dict(_SUSPECT_WEIGHTS[side["object_number"]])
    elif w is not None and side.get("fragment_raw"):
        e["weight_rough_g"][0]["fragment"] = _fragment_weight(side["fragment_raw"])
    marks = _open_marks(side.get("literature") or [], e["catalog"])
    if marks:
        e["catalog_marks"] = marks
    if via == "nation":
        e["entity_classified_via"] = via
    if masters:
        e["mintmaster"] = ", ".join(masters)
    old = None
    if y0 and len(side.get("dates_raw") or []) == 1:
        dating = str(y0) if y0 == y1 else f"{y0}-{y1}"
        old = next((v for (reg, num, d), v in _OLD_DATINGS.items()
                    if d == dating and e["catalog"].get(reg) == num), None)
    if old:
        e["year_mark"] = {"kind": old[0], "value": dating,
                          "reason": dict(old[1])}
    elif y0:
        e.update(year_first=y0, year_last=y1,
                 year_label=f"{y0}" if y0 == y1 else f"{y0}-{y1}",
                 year_ranges=[[y0, y1]])
        if side.get("year_circa") or side.get("year_query"):
            e["year_verified"] = False
            unc.add(e, "year", "circa" if side.get("year_circa") else "query", SOURCE, as_printed=side["dates_raw"][0],
                    value=unc.year_value(y0, y1))
    for (reg, num, town), reason in _SUSPECT_MINTS.items():
        if e["mint"] == town and e["catalog"].get(reg) == num:
            e["mint_mark"] = {"kind": "suspect", "reason": dict(reason)}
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
