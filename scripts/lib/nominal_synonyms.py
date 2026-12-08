"""Danish ↔ English/German denomination synonym table for nominal-
based matching across cross-source pipeline stages.

Hede / Galster / Bruun / our project YAML use Danish / period German
forms («Nobel», «Dukat», «Daler», «Skilling»). Numista / NumisMaster
use English forms («Noble», «Ducat», «Thaler», «Schilling»).
Without normalisation, code that performs substring or equality
checks on coin nominals fragments identical types across sources.

Direction is English/German → Danish (canonical Hede form), applied
AFTER lowercasing. Compound forms come FIRST so single-word patterns
don't partially substitute (e.g. «Rose Noble» → «rosenobel» before
bare «Noble» → «nobel»). Word-boundary anchored to preserve
sub-variant qualifiers (e.g. «Skilling Lybsk» stays whole).

Consumers:
  * `scripts/maintenance/merge_seeds_cross_source.py::_normalise_nominal`
    — cross-source coin matcher (primary signal comparison).
  * `scripts/maintenance/auto_classify_seed_unsorted.py::_normalise_nominal_for_anchor`
    — denomination-anchor classifier rule patterns.

Keep additions to this list narrow + verified by survey before
adding new synonyms — false-fold risk is real (e.g. don't conflate
«Krone» with «Crown» unless every source uses identical-meaning,
which isn't the case for our scope).
"""
from __future__ import annotations

import re
from functools import lru_cache

# ---------------------------------------------------------------------------
# Pre-substitution normalisation (format noise, not denomination synonyms).
# Applied in `normalise_nominal` BEFORE the NOMINAL_SYNONYMS table. These were
# mined from same-coin nominal divergences (entries sharing a globally-unique
# bruun_collection_id) — they are pure spelling/format variants of the SAME
# denomination, safe for the matcher. Genuine denomination DIFFERENCES (Ungersk
# vs Rhinsk Gylden, Krone≡4 Mark accounting equivalence, Klippe sub-variants)
# are deliberately NOT folded here — they stay distinct.
# ---------------------------------------------------------------------------

# Unicode vulgar fractions + the U+2044 fraction slash → ASCII «n/m» so
# «½ Daler» ≡ «1/2 Daler» and «1⁄16 Daler» ≡ «1/16 Daler».
_UNICODE_FRACTIONS = {
    "½": "1/2", "⅓": "1/3", "⅔": "2/3", "¼": "1/4", "¾": "3/4",
    "⅕": "1/5", "⅖": "2/5", "⅗": "3/5", "⅘": "4/5", "⅙": "1/6",
    "⅚": "5/6", "⅛": "1/8", "⅜": "3/8", "⅝": "5/8", "⅞": "7/8",
    "⁄": "/",
}

# Danish diacritics → ASCII (matching only — «Portugaløser» ≡ «Portugaloser»).
_DIACRITIC_FOLD = {"ø": "o", "æ": "ae", "å": "a", "ö": "o", "ä": "ae", "ü": "u"}

# Bruun-catalogue region/issuer prefixes («Lübeck. Daler», «Oldenburg. Taler»).
# Stripped leading-segment-wise; the region is not a coin-identity discriminator
# (and the per-entity matcher never compares across regions anyway). Includes a
# known OCR typo variant («s chleswig…»).
_REGION_PREFIXES = frozenset({
    "lübeck", "lubeck", "oldenburg", "bremen", "bremen & verden", "lower saxony",
    "osnabrück", "osnabruck", "hesse-kassel", "lauenburg", "wismar", "rantzau",
    "copenhagen", "danish east india company",
    "schleswig-holstein-schaumburg-pinneberg", "s chleswig-holstein-schaumburg-pinneberg",
    "lübeck (bishopric)", "lubeck (bishopric)",
})


def _strip_region_prefixes(s: str) -> str:
    """Drop leading «Region. » segments (one or more) from a «. »-delimited
    nominal, keeping from the first non-region segment onward."""
    if ". " not in s:
        return s
    parts = s.split(". ")
    i = 0
    while i < len(parts) - 1 and parts[i].strip() in _REGION_PREFIXES:
        i += 1
    return ". ".join(parts[i:])


# Mint cities that appear as a trailing «. Mint[ og Mint]» SUFFIX on some
# Numista nominals (e.g. «4 Skilling Rigsmønt. København og Altona»). The
# mint belongs in the `mint` field, never in the nominal — stripping the
# suffix lets the coin merge with the mint-less form. Raw (un-diacritic-
# folded) spellings, since the strip runs before _DIACRITIC_FOLD.
_MINT_SUFFIX_WORDS = frozenset({
    "københavn", "kobenhavn", "altona", "glückstadt", "gluckstadt",
    "kongsberg", "christiania", "helsingør", "helsingor", "ribe",
})


def _strip_mint_suffix(s: str) -> str:
    """Drop a trailing «. <Mint>[ og/and <Mint>]» segment when the LAST
    «. »-delimited segment is composed ONLY of known mint names (+ the
    connectors og / and / comma). Conservative: a segment with any non-mint
    token (an abbreviation like «Conr.», a denomination like «Mark») is left
    intact, so «100 Rd. Conr.» and «1 Thaler = 1/14 Cölln. Mark» are untouched.
    """
    if ". " not in s:
        return s
    head, _, tail = s.rpartition(". ")
    tokens = [t for t in re.split(r"\s+og\s+|\s+and\s+|,\s*|\s+", tail.strip()) if t]
    if tokens and all(t in _MINT_SUFFIX_WORDS for t in tokens):
        return head.strip()
    return s


def _normalise_dor(s: str) -> str:
    """Unify «d'or» spellings: curly/straight apostrophe, stray space, and a
    missing space before «d'or» («Frederikd'or» → «frederik d'or»)."""
    s = s.replace("’", "'").replace("`", "'")
    s = re.sub(r"d'\s+or\b", "d'or", s)          # «d' or» → «d'or»
    s = re.sub(r"([a-zäöü])d'or\b", r"\1 d'or", s)  # «frederikd'or» → «frederik d'or»
    return s


def _preprocess(s: str) -> str:
    """Format-noise normalisation applied before the synonym table."""
    # Separate a mixed-number quantity from a following vulgar fraction so
    # «1½» → «1 ½» → «1 1/2» (not the garbled «11/2»). Covers EVERY unicode
    # fraction, any whole part («2½», «1¼», «1¾», …). The space lets the
    # leading-«1 » strip below correctly skip a «1 1/2» mixed number.
    s = re.sub(r"(?<=\d)(?=[½⅓⅔¼¾⅕⅖⅗⅘⅙⅚⅛⅜⅝⅞])", " ", s)
    for u, a in _UNICODE_FRACTIONS.items():
        s = s.replace(u, a)
    s = _normalise_dor(s)
    s = re.sub(r"\s*\([^)]*\)", "", s)   # drop parenthetical glosses «X (Y)» → «X»
    # Worth-equivalence tail «X = Y[ = Z]» — «2 Thaler = 1/7 Cölln. Mark =
    # 3.5 Gulden» / «1 Thaler = 1/14 Cölln. Mark»: everything from the first
    # «=» on is an accounting-worth annotation, not part of the denomination.
    # Same principle as the «, N <unit>» worth-gloss strip in NOMINAL_SYNONYMS;
    # «=» never appears inside a real denomination, so the strip is safe.
    s = re.sub(r"\s*=\s*.*$", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    s = _strip_region_prefixes(s)
    s = _strip_mint_suffix(s)
    for d, a in _DIACRITIC_FOLD.items():
        s = s.replace(d, a)
    return s


# (regex pattern, replacement) — applied in order. Compound patterns
# FIRST so single-word substitutions don't corrupt them.
NOMINAL_SYNONYMS: list[tuple[str, str]] = [
    # Multi-word compounds (must precede single-word patterns below).
    # English-plural forms «Rose Nobles» / «Specie Thalers» handled by
    # the optional `s?` in the last token of each pattern.
    (r"\brose\s+nobles?\b", "rosenobel"),
    (r"\bspecie\s+thalers?\b", "speciedaler"),
    (r"\bspecie\s+dalers?\b", "speciedaler"),
    (r"\bsilver\s+guldens?\b", "sølvgylden"),
    (r"\bsilver\s+guilders?\b", "sølvgylden"),
    # «Rhinsk Gylden» / «Rhinsk Gulden» — Danish/Norwegian per-source
    # variants of the Rhenish Gulden (18½-karat gold). Normalise the
    # spelling variant to the canonical Hede form.
    (r"\brhinsk\s+gulden\b", "rhinsk gylden"),
    # «Rigsdaler Courant» / «Courant Rigsdaler» ≡ «Kurantdaler» — the same
    # 1-courant-rigsdaler coin (Numista/NumisMaster vs Danish / project
    # form). Compound, so precede the single-word `taler` rule below.
    (r"\brigsdaler\s+courant\b", "kurantdaler"),
    (r"\bcourant\s+rigsdaler\b", "kurantdaler"),
    # Genitive-s before «D'or»: NumisMaster «Frederiks D'or» vs project
    # «Frederik D'or» (same coin). Drop ONLY the genitive s, keep the king,
    # so «Frederik» vs «Christian» D'or stay DISTINCT (different coins).
    (r"\b(frederik|christian)s\s+d'or\b", r"\1 d'or"),
    # Single-word denomination synonyms — handle English «-s» plural
    # («2 Nobles», «3 Ducats», «Thalers», «Schillings»). Danish forms
    # don't take English-style «s» pluralisation, so a trailing «s»
    # (when present) signals an English-form variant safely.
    (r"\bnobles?\b", "nobel"),
    (r"\bducats?\b", "dukat"),
    (r"\bducaten\b", "dukat"),
    # German plural «Dukaten» spelled with «k» (the `ducaten` rule above only
    # catches the «c» spelling) — «2 Dukaten» ≡ «2 Dukat» (same coin sharing
    # Hede/Fr; corpus sweep 2026-06-09: 50+ occurrences «2/3/4/5/10/20 Dukaten»).
    (r"\bdukaten\b", "dukat"),
    (r"\bthalers?\b", "daler"),
    # «Reichsthaler» (one word) ≡ the standard «Daler»/Thaler in our scope —
    # the existing `\bthalers?\b` rule can't reach it (no word boundary
    # before the mid-word «thaler»). «Taler» is just the modern spelling of
    # period «Thaler» (CLAUDE.md §2); fold both to «daler». Qualifiers
    # (Specie-/Kurant-/Rigs-daler) are already distinct one-word forms.
    (r"\breichsthalers?\b", "daler"),
    (r"\btalers?\b", "daler"),
    # «Marck» = the period-German spelling of «Mark» (CLAUDE.md §2). Fold
    # for matching so «4 Marck» ≡ «4 Mark», «Marck Banco» ≡ «Mark Banco».
    (r"\bmarcks?\b", "mark"),
    (r"\bschillings?\b", "skilling"),
    # English «Shilling(s)» (no «c») — Numista uses it for Danish/SH Skilling
    # («8 Shillings» ≡ «8 Skilling», shared N#; sweep 2026-06-09). Distinct from
    # «schilling» above (the «c» spelling); never matches inside «schilling».
    (r"\bshillings?\b", "skilling"),
    # Abbreviations: «Rigsbanksk.» → rigsbankskilling FIRST (so the bare «sk.»
    # rule can't mis-touch it), then «Sk.» → skilling. «Sk.» is the period-
    # anchored Danish abbreviation (76+ «1/2/4/12/24 Sk.» in the corpus sharing
    # a Hede ref with the spelled-out «… Skilling»); the required «.» keeps it
    # from matching «skilling» / «lybsk» (no period).
    (r"\brigsbanksk\.", "rigsbankskilling"),
    (r"\bsk\.", "skilling"),
    # «Guilder» (English) ≡ «Gulden» (German) ≡ «Gylden» (Danish).
    # NumisMaster uses «Guilder» for Rhenish/Danish gold guldens; Hede
    # uses «Gylden». Both refer to the same gold-coin family — normalise
    # to «gylden» as canonical (matches Hede / project YAML).
    (r"\bguilders?\b", "gylden"),
    (r"\bguldens?\b", "gylden"),
    # --- format/spelling equivalences mined from same-bruun-id divergences ---
    # (run AFTER the thaler→daler / schilling→skilling rules above so the
    #  post-substitution forms are what these match).
    (r"\bkroner\b", "krone"),                              # Danish plural «2 Kroner»≡«2 Krone»
    (r"\breichsbank[ -]?s(?:ch|k)illings?\b", "rigsbankskilling"),  # «Reichsbank Schilling» / fused «Reichsbankschilling» (Bruun 8084) ≡ «Rigsbankskilling»
    (r"\bspecies[ -]?(?:thaler|taler|daler)s?\b", "speciedaler"),
    (r"\bdaler species\b", "speciedaler"),                 # «1 Thaler Species»→«speciedaler»
    (r"\bdouble daler\b", "2 daler"),                      # «Double Taler»→«2 daler»
    (r"\bguldnobel\b", "nobel"),                           # Guldnobel («gold noble») ≡ the Nobel (gold by definition)
    (r"\bguldkrone\b", "gold krone"),                      # Guldkrone≡Gold Krone
    (r"\bgold (\d+|\d+/\d+) krone\b", r"\1 gold krone"),   # «gold 2 krone»→«2 gold krone»
    # --- Danish «Dobbelt» (double) + «Specie» equivalences (nominal-
    #     discriminator synonym table, 2026-06-08) ---
    # «Dobbelt X» (Danish «double») ≡ «2 X». Folded ONLY when «dobbelt»
    # HEADS the nominal (optionally behind a spurious implicit-one «1 »),
    # so the multiplied form «4 Dobbelt Groschen» (a 4-fold coin, NOT
    # 2×) is left intact. Covers «Dobbelt dukat / speciedaler / krone /
    # skilling / hvid / royalin / mariengroschen / groschen / ungarsk
    # gylden / guldkrone», one-word («Dobbeltkrone») or spaced. The «t» is
    # optional — both «Dobbelt-» and «Dobbel-» (Dobbeldukat) spellings occur.
    (r"^(?:1\s+)?dobbelt?[- ]?", "2 "),
    # «Specie(s)-Dukat» / «Ducat Specie» = a Speciedukat (specie-grade
    # GOLD ducat), NOT a Speciedaler — guard BEFORE the bare specie fold
    # so the «specie» adjective isn't mis-read as the daler denomination.
    (r"\bspecies?[- ]?dukat\b", "speciedukat"),
    (r"\bdukat[- ]?species?\b", "speciedukat"),
    # «Specie» / «Species» (standalone) and the «Rigsdaler Specie» /
    # «Specie norsk» / «Speciemønt» forms ≡ «Speciedaler» (the bare
    # specie IS the Rigsdaler-Species / Speciedaler). Compound guards
    # FIRST so the daler isn't doubled («Rigsdaler Specie» → speciedaler,
    # NOT «rigsdaler speciedaler»). «Speciedaler» / «Speciedukat» are
    # untouched — there's no word boundary inside «specie­daler/dukat».
    (r"\brigsdaler\s+species?\b", "speciedaler"),
    (r"\bspecie[- ]?norsk\b", "speciedaler"),
    (r"\bspeciem[øo]nt\b", "speciedaler"),
    (r"\bspecies?\b", "speciedaler"),
    # --- label-variance folds that surfaced as FALSE splits when the
    #     nominal discriminator was first dry-run (2026-06-08) ---
    # Value-gloss tail «X, N <unit>» — «1 Krone, 4 Mark» / «1 Sovereign,
    # 3 Guilder»: the «, N …» is a worth-annotation, not part of the
    # denomination → strip it. MUST precede the comma-normaliser below so
    # the comma is still present to anchor on. (A bare «, <word>» without a
    # leading digit — «1 Skilling, norsk» — is a qualifier, NOT stripped.)
    (r",\s*\d[\d/]*\s+\w.*$", ""),
    (r",\s+", " "),                                  # remaining «X, qualifier» comma → space
    # «dansk» / «danske» is the DEFAULT (Danish) qualifier — «6 Skilling
    # dansk» ≡ «6 Skilling». Stripped as a standalone word. «lybsk» (Lübeck)
    # and «norsk» (Norwegian) are GENUINELY distinguishing and are kept.
    (r"\s*\bdanske?\b", ""),
    # «Halv-X» (Danish «half») ≡ «½ X»: «Halvkrone»→«1/2 krone»,
    # «Halvdaler», «Halvskilling», «Halv ørtug», «halv dukat», …. The
    # leading form CONSUMES the implicit-one («1 Halvkrone» = one half-
    # krone = ½ krone, NOT «1 1/2 krone») — otherwise it would collide with
    # the genuine mixed number «1½ Krone» after the «1½»→«1 1/2» fraction
    # split. Anchored rule first, then a general one for a non-leading
    # «halv» («½ Halvdaler»).
    (r"^(?:1\s+)?halv[ -]?", "1/2 "),
    (r"\bhalv[ -]?", "1/2 "),
    # «Lion Daler / Taler / Dalar» (EN/spelling variants) ≡ «Løvedaler»
    # (DA «lion daler»); fold to the diacritic-folded «lovedaler».
    (r"\blion\s+(?:dal[ae]r|taler)\b", "lovedaler"),
    # Genitive-s spelling typos: «Rigsbanksdaler»→«Rigsbankdaler»,
    # «Rigsbanksskilling»→«Rigsbankskilling» (explicit full words so the
    # CORRECT «Rigsbankskilling» is never corrupted).
    (r"\brigsbanksdaler\b", "rigsbankdaler"),
    (r"\brigsbanksskilling\b", "rigsbankskilling"),
    # «Courant» (EN/FR period spelling) ≡ «Kurant» (DE) — fold for matching
    # only (display keeps the period «Courant» per CLAUDE.md §2). Then the
    # spaced «Kurant Dukat» collapses to the one-word «Kurantdukat».
    (r"\bcourant\b", "kurant"),
    (r"\bkurant\s+dukat\b", "kurantdukat"),
    # «Kurant Daler» (spaced) ≡ «Kurantdaler» — same coin (shared Fr/KM); the
    # spaced form is a Numista label variant. Runs after courant→kurant so
    # «Courant Daler» is also caught.
    (r"\bkurant\s+daler\b", "kurantdaler"),
]


@lru_cache(maxsize=None)
def normalise_nominal(nominal: str | None) -> str:
    """Lowercase the nominal, normalise dashes/whitespace, then apply
    the canonical synonym substitutions. Returns empty string on
    None / empty input.

    A leading «1 » prefix is stripped at the end — different sources
    write the same denomination with or without the implicit «one of»
    quantifier:

      Numista:  «1 Noble»     → «1 nobel» → «nobel»
      Bruun:    «Noble»                   → «nobel»
      Hede:     «Speciedaler»             → «speciedaler»
      ucoin:    «1 Speciedaler»           → «speciedaler»

    Only a bare integer «1 » followed by whitespace is stripped —
    fractions «½ Ducat» / «¼ Speciedaler» and other quantities «2 Nobles»
    stay distinct (those genuinely differ in denomination weight).
    """
    if not nominal:
        return ""
    s = str(nominal).lower().strip()
    s = s.replace("müntze", "münze")
    s = re.sub(r"[‒–—]+", "-", s)
    s = re.sub(r"\s+", " ", s)
    s = _preprocess(s)   # fractions, d'or, parenthetical glosses, region prefix, diacritics
    # The count and the unit are one key whatever separates them: the KMM
    # records write «2-skilling», «3-skilling lybsk», «10-Øre», «2skilling»,
    # «16rdr» for what every other source writes «2 Skilling». Until
    # 2026-10-11 the key kept the hyphen / the run-together form, so ~170
    # KMM seeds never matched their peers on the nominal
    # (tests/test_cross_entity_completeness::test_norm_nominal had been red
    # since 5e4dfce made this the guard's key too). Before the synonyms, so
    # «2 sk.» still expands; ordinals («2nd», «50th») and a single
    # sub-letter («1A») are left alone.
    s = re.sub(r"(?<=\d)-?(?=[a-z]{2})(?!(?:st|nd|rd|th)\b)", " ", s)
    for pattern, replacement in NOMINAL_SYNONYMS:
        s = re.sub(pattern, replacement, s)
    # Removing a leading «dansk» above leaves a space behind.
    s = s.strip()
    # Strip leading «1 » (implicit-one quantifier). Applied AFTER synonyms
    # so «1 Rose Noble» → «1 rosenobel» → «rosenobel» works correctly.
    # `^1\s+` won't touch «1/2», «1.5», «10», «1A», «2 Nobles». The
    # negative-lookahead `(?!\d)` protects a «1 1/2» mixed number (the
    # leading «1» is the whole part, NOT the implicit-one quantifier) —
    # otherwise «1½ Daler» would collapse to «1/2 daler».
    s = re.sub(r"^1\s+(?!\d)", "", s)
    return s


# ---------------------------------------------------------------------------
# Display form of the gold gulden (curator 2026-10-24): the class writes
# «Goldgulden» whatever its top member printed — Hede «Rhinsk Gylden», Bruun
# «Gold Gulden», Numista «Gulden» / «Guldens», NumisMaster «Guilder». The
# seed keeps its source's spelling; the merger applies this to the unified
# entry, gold only, on the entities of the Denmark page. Ungersk / Ungarsk /
# Hungarian gylden is the ducat and is never touched, nor is a nominal that
# carries anything besides the count and the name (glosses, «=» forms).
# ---------------------------------------------------------------------------
GOLDGULDEN_ENTITIES = frozenset({
    "danish_realm", "christian_ii_supporters", "christian_ii_reconquest",
    "norby_gotland", "danish_norway", "royal_holstein", "royal_slesvig",
    "gottorp_duchy", "sonderburg_duchy", "norburg_plon_duchy", "glucksburg_duchy",
})
_GOLDGULDEN_RE = re.compile(
    r"^\s*(?P<count>\d+(?:[/⁄]\d+)?|[½¼¾⅓⅔]|\d+[½¼¾])?\s*"
    r"(?:rhinsk\s+g[uy]lden|gold\s*gulden|guldens?|gylden|guilders?)\s*$",
    re.IGNORECASE)


def canonical_nominal_display(raw, metal, entity):
    """«Goldgulden» form of a gold gulden's nominal on a Denmark-page entity;
    the input unchanged when the rule does not apply.

    «1 Rhinsk Gylden» → «1 Goldgulden»; «2 Guldens» → «2 Goldgulden»;
    «½ Gulden» → «½ Goldgulden»; «1 Ungersk Gylden», silver «1 Gulden»,
    «1 Goldgulden (3.25)» come back as they were.
    """
    if not isinstance(raw, str) or metal != "gold" or entity not in GOLDGULDEN_ENTITIES:
        return raw
    m = _GOLDGULDEN_RE.match(raw)
    if not m:
        return raw
    return f"{m.group('count') or '1'} Goldgulden"


# A penning equivalent written into the nominal by the cataloguer — Numista
# «1 Sterling (= 3 Pennings)», «Gros = 9 Pennings», Galster «1 Gros (9
# Penning)». It is not on the coin (CLAUDE.md §1), so the display nominal
# drops it and the note carries it (curator 2026-10-26). Penning equivalents
# only: «1 Krone (4 Mark)» and «¼ Ducat / 3 Mark» name the same value twice
# and stay as printed.
_PENNING_EQUIV_RE = re.compile(
    r"^\s*(?P<base>.+?)\s*(?:\(\s*=?\s*(?P<n1>\d+)\s+Penn(?:ing|y)s?\s*\)"
    r"|=\s*(?P<n2>\d+)\s+Penn(?:ing|y)s?)\s*$",
    re.IGNORECASE)
_LEADING_COUNT_RE = re.compile(r"^\s*(\d|[½⅓¼⅙⅛])")
_PLAIN_DOUBT_RE = re.compile(
    r"^[\d½⅓¼⅙⅛/]+\s+[A-Za-zÆØÅæøåÄÖÜäöüß.]+(?:\s+[a-zæøå]+)?\s*\?$")


def split_nominal(raw):
    """(nominal, penning equivalent or None, uncertain) for a display nominal.

    «1 Sterling (= 3 Pennings)» → («1 Sterling», «3 Penning», False);
    «Gros = 9 Pennings» → («1 Gros», «9 Penning», False);
    «1 Kobbersterling?» → («1 Kobbersterling», None, True) — the source's own
    doubt, shown as «(?)». Anything else comes back as it was.
    """
    if not isinstance(raw, str):
        return raw, None, False
    s, doubt = raw.strip(), False
    # Only «count + denomination» («1 Hvid?», «1 Søsling ?»): a «?» after
    # «… samtidig forfalskning?» or «søsling el. 14 Penning??» doubts
    # something else and the nominal stays as printed.
    if _PLAIN_DOUBT_RE.match(s):
        s, doubt = s.rstrip("?").rstrip(), True
    equiv = None
    m = _PENNING_EQUIV_RE.match(s)
    if m:
        s = m.group("base").strip()
        equiv = f"{m.group('n1') or m.group('n2')} Penning"
        if not _LEADING_COUNT_RE.match(s):
            s = f"1 {s}"
    return s, equiv, doubt


_WITTEN_RE = re.compile(r"\bWitten\b")
_KOBBERSTERLING_RE = re.compile(r"\bKobbersterling\b")
_LEBARD_RE = re.compile(r"\bLebard\b")
_VIERTELWITTEN_RE = re.compile(r"\bViertelwitten\b")
# Per-entity forms that override the Denmark-page Danish names. Flensborg's
# town coins carry «MONETA HOLSACIE» and belong to the Holstein (Wendish)
# coinage — Lindahl 1955 s. 74 n. 3, s. 76 n. 6 — so they keep the German
# names Witten and Dreiling (Lindahl prints «Dreling», Numista «Dreiling»);
# the quarter witten shows as «¼ Witten» (curator 2026-12-08, replacing the
# «1 Penning» of 2026-11-04; the Hvid / Dreling forms of 2026-10-26 and
# 2026-11-02 were replaced earlier). Entity forms apply before the general
# Viertelwitten → Penning rule.
_ENTITY_FORMS = {
    "flensborg_medieval": (
        (re.compile(r"(?:\b1\s+)?\bViertelwitten\b"), "¼ Witten"),
        (re.compile(r"\bDreling\b"), "Dreiling"),
    ),
}
_ENTITY_KEEP_WITTEN = frozenset({"flensborg_medieval"})


@lru_cache(maxsize=1)
def denmark_page_entities() -> frozenset:
    """The entities the Denmark page consumes (data/v2/locations/denmark.yml
    `consumes_entities`)."""
    from pathlib import Path
    import yaml
    p = Path(__file__).resolve().parents[2] / "data" / "v2" / "locations" / "denmark.yml"
    doc = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    return frozenset(e if isinstance(e, str) else e.get("entity")
                     for e in doc.get("consumes_entities") or [])


def danish_display_nominal(raw, entity):
    """The Danish name of a denomination for an entity of the Denmark page:
    «Witten» → «Hvid» (the Danish hvid is the Wendish witten; Lindahl writes
    «Witten» where Galster writes «Hvid»), «Kobbersterling» → «Sterling» (the
    metal column says copper) — curator 2026-10-26, «лише для файлів що на
    сторінці Данії». A seed keeps its source's word; the merger writes this on
    the class and compares nominals in this form. Other entities come back as
    they were (a Lübeck witten stays a witten). «Lebard» → «Penning»: the
    lebard is the hollow penny of the 1424 recess, named for its leopard
    («de holen pennning enen lebaren», Denar til daler 2018 s. 391), worth one
    penning; the nominal gives the value, not the hollow form (curator
    2026-11-02). «Viertelwitten» → «Penning»: the quarter witten is one
    penning («viertelwitten (= 1 penning)», Denar til daler 2018 s. 368;
    curator 2026-11-03); on flensborg_medieval it shows as «¼ Witten»
    (curator 2026-12-08)."""
    if not isinstance(raw, str) or entity not in denmark_page_entities():
        return raw
    return _danish_display_str(raw, entity)


@lru_cache(maxsize=None)
def _danish_display_str(raw: str, entity) -> str:
    """`danish_display_nominal` for a string on a Denmark-page entity — a pure
    function of the two, memoised (the merger asks it twice per candidate
    pair, ~40 M times for danish_realm)."""
    raw = _LEBARD_RE.sub("Penning", raw)
    for rx, word in _ENTITY_FORMS.get(entity, ()):
        raw = rx.sub(word, raw)
    raw = _VIERTELWITTEN_RE.sub("Penning", raw)
    if entity not in _ENTITY_KEEP_WITTEN:
        raw = _WITTEN_RE.sub("Hvid", raw)
    return _KOBBERSTERLING_RE.sub("Sterling", raw)
