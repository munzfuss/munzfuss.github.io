"""
Layer C → HTML: render categorized tree to HTML via Jinja2.
"""
from __future__ import annotations

import re
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, select_autoescape

from . import i18n
from . import styles


# City names follow the power that ruled the city at the time (CLAUDE.md i18n
# policy). The mint registry stores one canonical name per mint town, which for
# Oslo is «Christiania» (the town's name 1624-1924). Until the refoundation as
# Christiania in 1624 the Danish crown's name for the town was «Oslo» (danskmoent
# / Wilcke / Galster: «mints in Bergen, Oslo», «1 skilling 1531, Oslo»), so the
# render shows that name for a coin first struck before 1624. Display only: the
# data keeps the canonical value, on which merging and entity routing depend.
_MINT_RENAMES_BEFORE = (
    ("Christiania", 1624, "Oslo"),
)


def mint_label(mint, year_first=None) -> str:
    """Mint name(s) of one coin for display — a list is joined with «, »."""
    names = mint if isinstance(mint, list) else [mint]
    out = []
    for n in names:
        if isinstance(n, str) and isinstance(year_first, int):
            for canon, until, old in _MINT_RENAMES_BEFORE:
                if n == canon and year_first < until:
                    n = old
                    break
        out.append(n)
    return ", ".join(str(n) for n in out if n)


def _asset_version() -> str:
    """Short hash of everything style.css and app.js are made from, appended to
    their URLs (`?v=`) so a browser re-fetches them after a change instead of
    serving a cached copy (phones held the old stylesheet, 2026-12-07)."""
    import hashlib
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    h = hashlib.sha1()
    for rel in ("scripts/lib/style.base.css", "scripts/lib/styles.py",
                "scripts/lib/entity_palette.py", "config/theme.yml",
                "assets/app.js"):
        f = root / rel
        if f.exists():
            h.update(f.read_bytes())
    return h.hexdigest()[:10]


def build_env(template_dir: str) -> Environment:
    env = Environment(
        loader=FileSystemLoader(template_dir),
        autoescape=select_autoescape(["html"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )

    # Register filters
    env.filters["t"] = i18n.t
    env.filters["group_alts"] = group_alts
    from .sites import sister_site_url
    env.globals["sister_site_url"] = sister_site_url
    env.globals["rebuild_scope"] = _rebuild_scope()
    from .categorize import BASE_METALS
    env.globals["base_metals"] = BASE_METALS
    env.globals["asset_v"] = _asset_version()
    env.filters["fmt_num"] = i18n.fmt_num
    env.filters["fmt_pct"] = i18n.fmt_pct
    env.filters["fmt_delta"] = i18n.fmt_delta
    env.filters["group_bars"] = group_timeline_bars
    env.filters["first_sentence"] = first_sentence
    env.filters["ruler"] = ruler_for_lang
    env.filters["ruler_regent"] = ruler_regent
    env.filters["nominal_nbsp"] = nominal_nbsp
    env.filters["year_part"] = year_part
    env.filters["mint_label"] = mint_label
    env.filters["nb_dashes"] = nb_dashes
    env.filters["nb_units"] = nb_units
    env.filters["gw_kv"] = gw_kv
    env.filters["plain_tip"] = plain_tip
    env.filters["fin_unit"] = fin_unit
    env.filters["fin_txt"] = fin_txt
    env.filters["fuss_spec"] = fuss_spec
    env.filters["phase_spec"] = phase_spec
    env.filters["strip_phase_marker"] = strip_phase_marker
    env.filters["gw_grouped"] = gw_grouped
    env.filters["phase_parent"] = phase_parent
    env.filters["phase_sub_span"] = phase_sub_span

    return env


# Nearest-simple-fraction table: fractional value → glyph. "CARRY" means the
# fraction rounds up to a whole unit (carry into the integer part).
_FIN_FRACTIONS = [
    (0.0, ""),
    (1 / 8, "⅛"),
    (1 / 4, "¼"),
    (1 / 3, "⅓"),
    (3 / 8, "⅜"),
    (1 / 2, "½"),
    (5 / 8, "⅝"),
    (2 / 3, "⅔"),
    (3 / 4, "¾"),
    (7 / 8, "⅞"),
    (1.0, "CARRY"),
]

# gold → Cölln Mark ÷ 24 Karat; silver/billon → ÷ 16 Lot. Unit nouns are
# period numismatic terms (don't translate for DE/EN per the i18n policy);
# UK uses the established Cyrillic forms, DA the Danish ones (`lod`, not the
# German `Lot`), lowercase as Danish writes unit nouns.
_FIN_UNITS = {
    "gold": (24, {"de": "Karat", "en": "Karat", "uk": "карат", "da": "karat"}),
    "silver": (16, {"de": "Lot", "en": "Lot", "uk": "лот", "da": "lod"}),
    "billon": (16, {"de": "Lot", "en": "Lot", "uk": "лот", "da": "lod"}),
    "silver_billon": (16, {"de": "Lot", "en": "Lot", "uk": "лот", "da": "lod"}),
}


def fin_unit(value, metal: str | None, lang: str):
    """Re-express a stored fineness fraction (e.g. 0.986) in its period unit
    as an inline `<span class="fin-unit">` carrying `(23⅔&nbsp;Karat)` for gold,
    `(14&nbsp;Lot)` for silver/billon. The template wraps this span together
    with the fineness `(?)` marker in a block `.fin-eq` line, so the whole
    equivalent (unit + marker) drops onto its own left-aligned line under the
    `.xxx` value. Returns "" when not applicable
    (no value, or a metal without a fineness-unit convention).

    Pure computation — a unit re-expression of the same number the `.xxx`
    column already shows (like Feingewicht), so it needs no separate source.
    """
    import math
    from markupsafe import Markup

    if value is None or metal not in _FIN_UNITS:
        return ""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return ""

    factor, labels = _FIN_UNITS[metal]
    unit = labels.get(lang, labels["en"])

    raw = v * factor
    whole = math.floor(raw)
    frac = raw - whole
    # nearest simple fraction
    _, glyph = min(_FIN_FRACTIONS, key=lambda pair: abs(frac - pair[0]))
    if glyph == "CARRY":
        whole += 1
        glyph = ""

    # Below 1 % silver the content is «0 lod» (Heljeback 2016, Metallanalyser
    # av mynt 2016:1), not the nearest eighth of a Lot (curator 2026-11-03).
    if factor == 16 and v < 0.01:
        num = "0"
    # "0⅝" reads oddly for very low finenesses — show the bare fraction "⅝".
    elif whole == 0 and glyph:
        num = glyph
    else:
        num = f"{whole}{glyph}"
    return Markup(f'<span class="fin-unit">({num}&nbsp;{unit})</span>')


def fin_txt(value, decimals: int = 3) -> str:
    """A fineness fraction as the table prints it: «.986», «.2378», and a
    sub-per-cent assay with its leading zeros, «.0054» (0.54 % Ag). Rounding
    the scaled value to an integer dropped those zeros, so 0.0054 read «.54»."""
    d = max(int(decimals), 1)
    v = float(value)
    if v >= 1:
        return f"{v:.{d}f}"
    return f"{v:.{d}f}"[1:]


def _or_years(a: int, b: int) -> str:
    lo, hi = sorted((a, b))
    return f"{lo}/{str(hi)[2:]}" if str(lo)[:2] == str(hi)[:2] else f"{lo}/{hi}"


def year_part(part: str, raw, is_first: bool, is_last: bool) -> str:
    """One chunk of the year label, with a bound the works give as one of two
    years shown as «1379/81» (Coin.year_first_or / year_last_or; curator
    2026-12-11). The label itself stays plain decimal (§3a)."""
    get = raw.get if isinstance(raw, dict) else (lambda k: getattr(raw, k, None))
    s = part
    yf, yfo = get("year_first"), get("year_first_or")
    if is_first and yf and yfo and s.startswith(str(yf)):
        s = _or_years(yf, yfo) + s[len(str(yf)):]
    yl, ylo = get("year_last"), get("year_last_or")
    if is_last and yl and ylo and s.endswith(str(yl)):
        s = s[:-len(str(yl))] + _or_years(yl, ylo)
    return s


def nominal_nbsp(s: str | None) -> str:
    """Glue the nominal's leading number to its first word with NBSP so
    the «1 Rigsbankdaler» line never wraps between the count and the
    denomination. Subsequent spaces stay normal — the rest of the
    denomination phrase wraps naturally on narrow viewports.

    Dual-denomination nominals (two face values on one coin, separated
    by ` = ` in the YAML — e.g. «8 Rigsbankskilling = 2½ Schilling
    Courant») render with each denomination on its own line: the « = »
    becomes the line-break point, and each side gets its own NBSP-
    glued leading number. This gives a stable two-row visual layout
    in narrow nominal columns instead of letting the natural wrap
    break wherever it lands.

    Marked safe: returned with raw `&nbsp;` entity, applied via |safe in
    the template. Other characters are NOT escaped because the upstream
    template still owns autoescape control — callers must apply this
    only to trusted nominal strings (which they always are; nominals
    come from the YAML, never user input).
    """
    if not s:
        return ""
    import html
    import re
    escaped = html.escape(s)
    if " = " in escaped:
        left, right = escaped.split(" = ", 1)
        left = re.sub(r"\s+", "&nbsp;", left, count=1)
        right = re.sub(r"\s+", "&nbsp;", right, count=1)
        return f"{left} =<br>{right}"
    return re.sub(r"\s+", "&nbsp;", escaped, count=1)


def plain_tip(s: str | None) -> str | None:
    """Drop the tooltip markup tags ([b]…[/b], [i]…[/i]) for a tooltip that
    is a CSS ::after (outside the portal), which would show them raw."""
    return re.sub(r"\[/?[bi]\]", "", s) if s else s


_NB_DASH_RE = None  # lazy-compiled — see nb_dashes()


def nb_dashes(s: str | None) -> str:
    """Insert U+2060 WORD JOINER on both sides of any «-», «–» or «—»
    that sits between two non-space characters. The browser then refuses
    to break the line at that position, so compound year ranges
    («1644—1696»), compound place names («Шлезвіг-Гольштейн») and
    similar tight punctuation never break across two lines mid-token.

    Plain prose dashes that ARE surrounded by spaces are not touched —
    those are valid soft-break opportunities.

    Use as a Jinja filter on `data-tooltip` attribute values:
        data-tooltip="{{ '...' | nb_dashes }}"
    """
    if not s:
        return s
    global _NB_DASH_RE
    if _NB_DASH_RE is None:
        import re
        _NB_DASH_RE = re.compile(r"(\S)([\-‐‑‒–—―])(\S)")
    return _NB_DASH_RE.sub("\\1⁠\\2⁠\\3", s)


_NB_UNIT_TAG_RE = re.compile(r"(<[^>]+>)")
# «(= .9375)», «= 1,344 × 15/16»: never leave «=» / «≈» alone at a line end.
_NB_EQ_RE = re.compile(r"([=≈]) ")
# «1,344 г», «233,856 g)»: never part a number from its gram sign.
_NB_GRAM_RE = re.compile(r"(\d) ([гg])(?![^\W\d_])")


def nb_units(s):
    """Non-breaking spaces in a value line (curator 2026-11-30): after «=» /
    «≈», and between a number and the gram sign «г» / «g». Text outside HTML
    tags only, so attributes and links stay as written."""
    from markupsafe import Markup
    if not s:
        return s
    parts = _NB_UNIT_TAG_RE.split(str(s))
    for i in range(0, len(parts), 2):
        parts[i] = _NB_GRAM_RE.sub("\\1\u00a0\\2", _NB_EQ_RE.sub("\\1\u00a0", parts[i]))
    return Markup("".join(parts))


# Card-value labels that name a parameter of the standard. Their line reads
# «LABEL: value» when the value fits on that line (app.js `gwKvLayout`
# decides, after layout) and «LABEL» over an indented value otherwise
# (curator 2026-11-30). Other labels («Kurs», «Pfennig», «Norwegen») head free
# text and keep the label above. A compound label («A / B», «A · coin») is a
# parameter label when each part's head is one.
_GW_KV_LABELS = frozenset({
    # de
    "Nominale", "Parameter", "Stück aus der Marck", "Stückelung", "Rauhgewicht",
    "Raugewicht", "Probe", "Feingehalt", "Feingewicht", "Weitere Parameter",
    # en
    "Denominations", "Parameters", "Pieces per mark", "Rough weight", "Fineness",
    "Fine weight", "Other parameters",
    # uk
    "Номінали", "Параметри", "Штук з марки", "Повна вага", "Проба", "Чиста вага", "Інші параметри",
    # da
    "Nominaler", "Parametre", "Stykker af marken", "Styktal pr. mark", "Bruttovægt",
    "Lødighed", "Finvægt", "Øvrige parametre",
})
_GW_PHASE_RE = re.compile(r"""<span class=(['"])gw-phase\1>(<span class=(['"])gw-phase-label\3>)([^<]*)</span>""")


def _gw_kv_label(label: str) -> bool:
    parts = [p.split("·")[0].strip() for p in label.split("/")]
    return bool(parts) and all(p in _GW_KV_LABELS for p in parts)


def gw_kv(s):
    """Add class `kv` to every card-value phase whose label names a parameter
    (`_GW_KV_LABELS`), for the «LABEL: value» layout."""
    from markupsafe import Markup
    if not s:
        return s
    def sub(m):
        if not _gw_kv_label(m.group(4)):
            return m.group(0)
        q = m.group(1)
        # The colon and the space are real text (not CSS ::after), so a copied
        # line reads «LABEL: value» (curator 2026-12-10).
        return f"<span class={q}gw-phase kv{q}>{m.group(2)}{m.group(4)}<span class={q}gw-colon{q}>:</span></span> "
    return Markup(_GW_PHASE_RE.sub(sub, str(s)))


# A Danish king written exactly as `canonical_ruler_display` writes him,
# «Christian IV» — the DE page adds the period. Compound and annotated forms
# («Christian I/Hans», «Christian V / Frederick III») keep their stored form.
_DE_KING_ORDINAL_RE = re.compile(r"^((?:Christian|Frederik|Erik|Margrete)[ \u00a0][IVX]+)$")


_REBUILD_SCOPE: frozenset[str] | None = None


def _rebuild_scope() -> frozenset[str]:
    """The Fuß of data/v2/_rebuild_scope.yml — the finals rebuilt from their
    members, which carry the period-less king's name."""
    global _REBUILD_SCOPE
    if _REBUILD_SCOPE is None:
        import yaml
        p = Path(__file__).resolve().parents[2] / "data" / "v2" / "_rebuild_scope.yml"
        doc = yaml.safe_load(p.read_text(encoding="utf-8")) if p.exists() else {}
        _REBUILD_SCOPE = frozenset((doc or {}).get("fuss") or [])
    return _REBUILD_SCOPE


def ruler_for_lang(name: str | None, lang: str, fuss: str | None = None) -> str:
    """Render a ruler name appropriate to the target language.

    A Roman-numeral ordinal carries a trailing period in German only
    («Christian IV.» = «Christian der IV.»); English, Ukrainian and Danish
    write «Christian IV». The data stores the period-less form for the
    Danish kings (curator 2026-10-24, `lib.ruler_reigns.canonical_ruler_display`;
    finals not yet rebuilt still carry the older «Christian IV.»), so the
    period is the renderer's: added on DE for a Danish king written without
    it, stripped everywhere else. Other rulers keep their stored form on DE.
    The DE period is added only to a coin of a Fuß in data/v2/_rebuild_scope.yml
    (curator 2026-10-24: the change applies to the listed Fuß only); outside
    it a DE row shows what the final stores, as before.
    """
    if not name:
        return "—"
    import re
    # NBSP-glue the space before a Roman-numeral ordinal (Christian III,
    # Friedrich III. von Gottorp) so the numeral never wraps onto its own line
    # away from the name in the narrow Ruler column — also inside an
    # alternative («Christian I/Frederik I/Christian III»).   is a literal NBSP
    # char — the ruler cell renders WITHOUT |safe, so an &nbsp; entity would be
    # escaped, but the char is not. Roman numerals: I, V, X combos (1..30 —
    # sufficient for monarchs); trailing period optional, token-boundary anchored.
    name = re.sub(r"\s+([IVX]+\.?)(?=[\s/,;)]|$)", " \\1", name)
    if lang == "de":
        if fuss in _rebuild_scope():
            return _DE_KING_ORDINAL_RE.sub(r"\1.", name)
        return name
    # en/uk/da: Roman-numeral ordinals don't carry the German trailing period.
    return re.sub(r"( [IVX]+)\.", r"\1", name)


# Coins struck in Erik VII's name while Margrete I was the actual regent
# (Galster 1973 p. 23: «Dronning Margrethe genopretter møntvæsenet i Erik af
# Pommerns navn 1397»; she died in October 1412). The data keeps «Erik VII»,
# the name the sources print; the regent is the renderer's, in brackets
# (curator 2026-10-30). Only coins whose whole span falls in the regency —
# Galster dates its first issues «1396-1413», hence the 1413 bound.
# The last item is the ui.yml key of the bracket's tooltip.
_REGENCIES = (("Erik VII", "Margrete I", 1412, 1413, "ruler.regent.margrete_i"),)


def ruler_regent(raw, lang: str) -> tuple[str, str] | None:
    """(regent display name, tooltip ui key) for a coin struck under a
    regency, else None."""
    from .ruler_reigns import DANISH_CROWN_ENTITIES
    get = raw.get if isinstance(raw, dict) else (lambda k: getattr(raw, k, None))
    ie = get("issuing_entity")
    ents = set(ie) if isinstance(ie, (list, tuple)) else {ie}
    if not ents & DANISH_CROWN_ENTITIES:
        return None
    first, last = get("year_first"), get("year_last") or get("year_first")
    if not isinstance(first, int) or not isinstance(last, int):
        return None
    for king, regent, first_max, last_max, tip in _REGENCIES:
        if get("ruler") == king and first <= first_max and last <= last_max:
            return ruler_for_lang(regent, lang, get("fuss")), tip
    return None


# Every language's word for a period (formerly «phase» — renamed 2026-10-11;
# the old words stay matched for untranslated or not-yet-renamed titles), so the marker can be stripped off a
# title no matter which language that title came from. Kept here rather than
# read from ui.yml at call time because the filter runs once per phase per
# page and the set is four words long.
_PHASE_WORDS = ("Periode", "Period", "Період", "Phase", "Fase", "Фаза")
_PHASE_MARKER_RE = re.compile(
    r"^(?:%s)\s+(\S+)\s+·\s+" % "|".join(_PHASE_WORDS)
)


def strip_phase_marker(title: str | None, phase_id: str) -> str:
    """Drop a leading «Phase I · » from a phase title.

    The template emits the marker itself, so a title that repeats it would
    show it twice. The catch is that the title and the marker need not be in
    the same LANGUAGE: a page renders the marker in its own language but
    falls back to another for an untranslated title, which is how the Danish
    page came to read «Fase I · 1514 → 1532 · Phase I · …». So the match is on
    any language's word for a phase, and on the phase id, which must agree —
    a descriptive title that merely opens with a word and a dot is left alone.
    """
    if not title:
        return title or ""
    m = _PHASE_MARKER_RE.match(title)
    if m and m.group(1) == str(phase_id):
        return title[m.end():]
    return title


def first_sentence(html_text: str) -> str:
    """Extract the first sentence from a (possibly HTML) string for the
    title-block teaser. Strips tags, then truncates after the first
    period/question/exclamation followed by whitespace or end of string.
    Used by location.html.j2 to render the short summary in each Müntzfuß
    title from the long `hintergrund` text without requiring a separate
    `tldr` field per phase."""
    import re
    if not html_text:
        return ""
    # Strip all HTML tags
    text = re.sub(r"<[^>]+>", "", str(html_text))
    # Decode common entities
    text = text.replace("&nbsp;", " ").replace("&amp;", "&")
    # Collapse whitespace
    text = re.sub(r"\s+", " ", text).strip()
    # Find first sentence terminator (. ? !) followed by whitespace + capital,
    # or end of string. Skip abbreviations like "ca." or "Chr." or "1½."
    # by requiring the next char after the terminator to be uppercase or end.
    # Start search after the first 30 chars to skip leading "1618 (Corona...)" type stuff.
    m = re.search(r"([.!?])\s+(?=[A-ZА-ЯÄÖÜ])", text[30:])
    if m:
        return text[:30 + m.end(1)].strip()
    return text


def group_timeline_bars(bars):
    """
    Fold consecutive overlay-bars into the preceding non-overlay bar.
    Returns list of dicts: {"primary": TimelineBar, "overlays": [TimelineBar...]}
    Used by location.html.j2 to render Schilling-Theilung etc. inside their parent track.
    """
    groups = []
    for bar in bars:
        if bar.overlay and groups:
            groups[-1]["overlays"].append(bar)
        else:
            groups.append({"primary": bar, "overlays": []})
    return groups


# A reading with no label of its own is labelled by the merger with its
# pipeline source id (`_source_label_from_id`). Those ids are internal; the
# tooltip names the source as the reader knows it (curator 2026-10-26). «kmk»
# is the Copenhagen KMM, not the Berlin Münzkabinett our prose calls «KMK».
_SOURCE_DISPLAY = {
    "kmk": "KMM",
    "ikmk": "IKMK Berlin",
    "shm": "SHM Stockholm",
    "numista": "Numista",
    "numismaster": "NumisMaster",
    "ngc": "NGC",
    "hede": "Hede",
    "bruun": "Bruun",
    "galster": "Galster",
}


def resolve_tips(items, ui: dict, lang: str) -> str:
    """Join a tooltip's lines, resolving any that are a localisation KEY.

    A tooltip line is normally a source label — free text, passed through
    untouched. But a DERIVED measurement's label is written by
    `lib/compute.py::_derived_label`, which runs once per location for every
    language the site publishes and therefore cannot spell a sentence. It
    emits `marker.<key>\x1f<arg>…` instead, and this resolves it against
    data/i18n/ui.yml, substituting `{w}` (weight source) and `{f}` (fineness
    source).

    An unknown key is left as the raw label rather than rendered as `[key]`:
    a tooltip is an aid, and showing a bracketed key in its place would be
    worse than showing the untranslated text.
    """
    from .compute import DERIVED_SEP, READING_SEP
    # A per-reading suffix (compute.READING_SEP) never reaches the reader.
    _rs = re.compile(re.escape(READING_SEP) + r"\d+")
    # A weight-range bound is shown by its ▲ / ▼ beside the value, so the
    # plain source label drops «(lower / upper bound …)»; a derived label
    # («weight — <source> (upper bound …)») keeps it (curator 2026-12-09).
    from .weight_range import UI_KEY_MARK as _UK
    _bound = re.compile(r" \(" + re.escape(_UK) + r"weight_range\.(?:lower|upper)"
                        + re.escape(_UK) + r"\)")
    _clean: list = []
    for i in items or []:
        i = _rs.sub("", i) if isinstance(i, str) else i
        if isinstance(i, str) and DERIVED_SEP not in i:
            i = "\n".join(_bound.sub("", ln) for ln in i.split("\n"))
        if not (isinstance(i, str) and i in _clean):
            _clean.append(i)
    items = _clean

    # A label that is a Fuß name marks a value set from the standard
    # (tooltip-text rule 10); the tooltip says so instead of the bare name.
    fuss_labels = {n for v in _fuss_names().values()
                   for n in ((v.values() if isinstance(v, dict) else [v]))}

    def fuss_label(label: str, key: str) -> str:
        if label not in fuss_labels:
            return _SOURCE_DISPLAY.get(label, label)
        return i18n.ui_get(ui, key, lang).replace("{fuss}", label)

    out: list[str] = []
    derived_head = False
    for item in items or []:
        if not isinstance(item, str) or DERIVED_SEP not in item:
            out.append(fuss_label(item, "source.fuss_value") if isinstance(item, str) else item)
            continue
        key, *args = item.split(DERIVED_SEP)
        args = [fuss_label(a, "source.fuss_basis") for a in args]
        text = i18n.ui_get(ui, key, lang)
        if text.startswith("["):          # ui_get's not-found form
            out.append(DERIVED_SEP.join(args))
            continue
        names = dict(zip(("w", "f"), args))
        # `.format` would choke on a source label containing a brace.
        for slot, value in names.items():
            text = text.replace("{" + slot + "}", value)
        if not derived_head:
            derived_head = True
            head = i18n.ui_get(ui, "marker.derived_head", lang)
            if not head.startswith("["):
                out.append(head)
        out.append(text)
    # Localisation keys embedded in a source label (lib/weight_range.ui_key),
    # also when nested inside a derived label above.
    from .weight_range import UI_KEY_MARK
    if any(UI_KEY_MARK in o for o in out):
        pat = re.compile(re.escape(UI_KEY_MARK) + r"([\w.]+)" + re.escape(UI_KEY_MARK))
        out = [pat.sub(lambda m: i18n.ui_get(ui, m.group(1), lang), o) for o in out]
    # «{source.<key>}» in a source label: a word of the label that needs the
    # reader's language («KMM 264809 ({source.museum_ticket})»).
    out = [re.sub(r"\{(source\.\w+)\}", lambda m: i18n.ui_get(ui, m.group(1), lang), o)
           if isinstance(o, str) else o for o in out]
    return "\n".join(out)


def generate_css(theme: dict, languages: list[str] | None = None) -> str:
    """Build the two-theme stylesheet (v3 dark / v1 light).

    Returns `prefix + styles.base.css` — the prefix is generated from
    `theme.yml` (Noir palette tokens, per-`html[lang]` body line-height,
    timeline-bar palette); the body lives as a static .css file alongside
    `styles.py`. The v1 light palette is hardcoded inside the static
    base — those themes don't read from theme.yml.

    One stylesheet serves every language of one site; the per-language
    line-height is selected via `html[lang="…"] { --body-line-height: … }`
    rules in the prefix, emitted only for the languages `languages` names.
    """
    return styles.build_css(theme, languages)


# `.pspec` — the parameter line under a fuss title. Unit nouns follow the
# `_FIN_UNITS` convention above: period terms kept in DE/EN, Cyrillic forms in
# UK, Danish forms in DA. The coin name is never translated (§2 tier 2).
_SPEC_UNIT = {
    "cologne_mark": {"de": "Cöllnische Marck", "en": "Cologne mark", "uk": "кельнська марка", "da": "Cöllnische Marck"},
    "troy_mark": {"de": "Troy-Marck", "en": "troy mark", "uk": "тройська марка", "da": "troisk mark"},
    "troy_pound": {"de": "Troy-Pfund", "en": "troy pound", "uk": "тройський фунт", "da": "troypund"},
    "kilogram": {"de": "Kilogramm", "en": "kilogram", "uk": "кілограм", "da": "kilogram"},
}
# (rauh, fein) and whether the word precedes the unit
_SPEC_BASIS = {
    "de": ({"rauh": "rauh", "fein": "fein"}, False),
    "en": ({"rauh": "rough", "fein": "fine"}, True),
    "uk": ({"rauh": "повна", "fein": "чиста"}, True),
    "da": ({"rauh": "rå", "fein": "fin"}, False),
}
_SPEC_UK_BASIS_M = {"rauh": "повний", "fein": "чистий"}   # masculine nouns (фунт, кілограм)
_SPEC_WORDS = {
    "Karat": {"uk": "карат", "da": "karat"},
    "Lod": {"uk": "лот", "da": "lod"},
    "Loth": {"uk": "лот", "da": "lod"},
    "Grän": {"uk": "гран", "da": "gren"},
}


def _spec_words(text: str, lang: str) -> str:
    # Ukrainian takes the genitive singular after a fractional number:
    # «17¾ карата», «23½ карата», but «18 карат».
    if lang == "uk":
        text = re.sub(r"(?<=[½⅓⅔¼¾⅛⅜⅝⅞]) Karat\b", " карата", text)
    for w, tr in _SPEC_WORDS.items():
        if lang in tr:
            text = re.sub(rf"\b{w}\b", tr[lang], text)
    return text


# Sub-phases: a phase id «I.a» is sub-phase «a» of phase «I». Detected from
# the id alone, so every fuss gets the grouping without extra data.
_SUB_ID_RE = re.compile(r"^(0|[IVX]+)\.([a-z])$")
# A label / key that names a sub-phase: «Фаза I.a (1514-1533) · …».
_SUB_LABEL_RE = re.compile(r"^(?P<pre>\S+ )(?P<par>0|[IVX]+)\.(?P<sub>[a-z])\b(?P<rest>.*)$", re.S)
_YEARS_RE = re.compile(r"\((\d{4})(?:\s*[-–]\s*(\d{4}))?\)")


def phase_parent(phase_id) -> str:
    """«I.a» → «I»; any other id is its own parent."""
    m = _SUB_ID_RE.match(str(phase_id))
    return m.group(1) if m else str(phase_id)


def phase_sub_span(phase_id: str):
    """For a sub-phase id «I.a» → «I.<span class="ph-subl">a</span>», so an
    uppercase header does not turn the letter into «I.A»."""
    from markupsafe import Markup, escape
    m = _SUB_ID_RE.match(str(phase_id))
    if not m:
        return escape(phase_id)
    return escape(m.group(1)) + Markup('.<span class="ph-subl">') + escape(m.group(2)) + Markup("</span>")


def gw_grouped(rows, lang: str) -> list[dict]:
    """Grundwerte rows with sub-phase rows («Phase I.a …») gathered under a
    group header «Phase I (first-last)». Returns items
    {kind: 'row'|'group'|'sub', key: Markup, row}."""
    from markupsafe import Markup, escape
    items: list[dict] = []
    for row in rows or []:
        key = i18n.t(row.key, lang) or ""
        m = _SUB_LABEL_RE.match(key or "")
        if not m:
            items.append({"kind": "row", "key": escape(key), "row": row})
            continue
        par = m.group("par")
        last_group = next((i for i in reversed(items) if i["kind"] == "group"), None)
        if not (items and items[-1]["kind"] == "sub" and last_group and last_group["par"] == par):
            prev = items[-1] if items else None
            # A plain «Phase I (…) · …» row right before «Phase I.a» is the group
            # header itself, carrying the values the sub-phases share.
            if prev and prev["kind"] == "row" and re.match(
                    rf"^\S+ {re.escape(par)}(?![.\w])", str(prev["key"])):
                last_group = {"kind": "group", "par": par, "row": prev["row"], "key": prev["key"]}
                items[-1] = last_group
            else:
                last_group = {"kind": "group", "par": par, "pre": m.group("pre"), "years": []}
                items.append(last_group)
        y = _YEARS_RE.search(m.group("rest"))
        if y and "years" in last_group:
            last_group["years"] += [int(y.group(1)), int(y.group(2) or y.group(1))]
        items.append({"kind": "sub", "row": row,
                      "key": escape(par) + Markup('.<span class="ph-subl">') + escape(m.group("sub"))
                             + Markup("</span>") + escape(m.group("rest"))})
    for g in items:
        if g["kind"] == "group" and "years" in g:
            yrs = g.pop("years")
            span = f" ({min(yrs)}-{max(yrs)})" if yrs else ""
            g["key"] = escape(f"{g['pre']}{g['par']}{span}")
    return items


def fuss_spec(spec, lang: str):
    """Render a FussSpec — or a list of them, one line per successive
    standard — as «count coin / unit basis / fineness» HTML."""
    from markupsafe import Markup, escape
    if not spec:
        return ""
    if isinstance(spec, (list, tuple)):
        out = Markup("")
        parent = None
        for s in spec:
            g = s if isinstance(s, dict) else s.model_dump()
            label = (g.get("label") or {})
            text = label.get(lang) or label.get("en") or ""
            m = _SUB_LABEL_RE.match(text)
            if m and m.group("rest") == "":
                if parent != m.group("par"):
                    parent = m.group("par")
                    out += (Markup('<span class="pspec-line pspec-group"><span class="pspec-label">')
                            + escape(m.group("pre") + parent) + Markup("</span></span>"))
                g = dict(g, label={lang: m.group("sub")})
                out += Markup('<span class="pspec-line pspec-sub">') + _fuss_spec_line(g, lang) + Markup("</span>")
            else:
                parent = None
                out += Markup('<span class="pspec-line">') + _fuss_spec_line(s, lang) + Markup("</span>")
        return out
    return _fuss_spec_line(spec, lang)


def phase_spec(spec, phase_id, lang: str):
    """The formula of the spec entry that lists `phase_id` in its `phases`,
    without the phase label, as a line to put under that phase's header."""
    from markupsafe import Markup
    if not spec or not isinstance(spec, (list, tuple)):
        return ""
    for s in spec:
        g = s if isinstance(s, dict) else s.model_dump()
        if str(phase_id) in [str(x) for x in (g.get("phases") or [])]:
            return _fuss_spec_line(dict(g, label=None), lang)
    return ""


def _fuss_spec_line(spec, lang: str):
    from markupsafe import Markup, escape
    g = spec if isinstance(spec, dict) else spec.model_dump()
    count = g["count"]
    if lang == "en":
        count = re.sub(r"(?<=\d),(?=\d)", ".", count)
    unit = _SPEC_UNIT[g.get("unit") or "cologne_mark"][lang]
    words, before = _SPEC_BASIS[lang]
    basis = words[g["basis"]]
    if lang == "uk" and g.get("unit") in ("troy_pound", "kilogram"):
        basis = _SPEC_UK_BASIS_M[g["basis"]]
    mark = f"{basis} {unit}" if before else f"{unit} {basis}"
    sep = " · " if g.get("fineness_join") == "per_denomination" else " → "
    fin = sep.join(g["fineness"])
    if g.get("fineness_unit"):
        fin = f"{fin} {g['fineness_unit']}"
    fin = _spec_words(fin, lang)
    slash = Markup('<span class="pspec-sep"> / </span>')
    note = g.get("fineness_note") or {}
    note = note.get(lang) or note.get("en") or ""
    if note:
        q = Markup('&nbsp;<span class="pspec-q" data-tooltip="') + escape(note) + Markup('">(?)</span>')
    else:
        q = Markup('&nbsp;<span class="pspec-q">(?)</span>')
    out = Markup("")
    label = g.get("label")
    if label:
        text = label.get(lang) or label.get("en") or ""
        out += Markup('<span class="pspec-label">') + escape(text) + Markup("</span> ")
    out += escape(f"{count} {g['coin']}") + slash + escape(mark) + slash + escape(fin)
    if g.get("fineness_unverified") or g.get("unverified"):
        out += q
    return Markup(out)


_UNC_SOURCE = {
    **_SOURCE_DISPLAY,
    "galster": "Galster (danskmoent.dk)",
    "galster_1942": "Galster 1942",
    "hauberg": "Hauberg 1886",
    "jesse": "Jesse 1928",
    "kuenker": "Künker",
    "lindahl": "Lindahl 1955",
    "metallanalyser": "Lindblad, Metallanalyser",
    "ucoin": "ucoin",
}


# Inferences whose tooltip is a sentence naming the basis
# (ui.yml uncertainty.basis.*); every other kind keeps «basis: value».
_BASIS_HOWS = ("standard", "standard_weight", "from_name", "reign",
               "reign_holstein", "feud_window", "type_assay")
# Of those, the ones that open with «the sources give no …»: a type assay is
# a source's figure, only not of this specimen.
_NOSRC_HOWS = frozenset(_BASIS_HOWS) - {"type_assay"}
_FUSS_NAMES: dict | None = None


def _fuss_names() -> dict:
    """{fuss id: name} from data/shared/fuesse.yml — the name only, read once."""
    global _FUSS_NAMES
    if _FUSS_NAMES is None:
        import yaml
        path = Path(__file__).resolve().parents[2] / "data" / "shared" / "fuesse.yml"
        with open(path, encoding="utf-8") as f:
            raw = yaml.safe_load(f) or {}
        _FUSS_NAMES = {k: v.get("name") for k, v in raw.items()
                       if isinstance(v, dict) and v.get("name")}
    return _FUSS_NAMES


def _fuss_name(fuss_id, lang: str) -> str:
    return i18n.t(_fuss_names().get(fuss_id), lang) or str(fuss_id or "")


def _ruler_text(ruler, entity=None) -> str:
    """The ruler whose reign gives the years, for the tooltip sentence.

    The class's ruler is often a museum's raw spelling («Chritian 4», «Christian
    IV.»); the reign window was looked up under the canonical key of the
    kings' table, so that key is the name shown (curator 2026-11-03: the
    group's normalised ruler, where there is one). A ducal ruler the house
    table resolves keeps its own name without the trailing dot. Anything else
    — no ruler, «?», a name the tables do not hold whole, «Kongeløs tid» —
    returns "" and the sentence names no ruler."""
    from . import ruler_reigns as R
    if isinstance(ruler, list) or not isinstance(ruler, str):
        return ""
    if R.reign_lookup_is_exact(ruler):
        key = R.normalise_ruler_name(ruler)
        if key in ("Kongeløs tid", "Rigsrådet"):
            return ""
        return "Hans" if key == "Hans I" else key
    for house in (entity if isinstance(entity, list) else [entity]):
        if R.house_reign_window(ruler, house):
            return ruler.strip().rstrip(".")
    return ""


# Translations of a source's own short date mark, keyed by its folded form
# (lower case, no spaces or dots). No entry in the mark's own language: the
# Danish «u.år» stays as it is on the Danish page, «ND» on the English one.
# Here rather than in ui.yml, whose every key carries all four languages.
_PRINTED_MARK_TR = {
    "uår": {"de": "ohne Jahr", "en": "no year", "uk": "без року"},
    "nd": {"de": "ohne Jahr", "uk": "без дати", "da": "uden år"},
}


def _printed_tr(ui: dict, q: str, lang: str) -> str:
    """« («translation»)» for a source's short date mark («u.år», «ND»)."""
    txt = _PRINTED_MARK_TR.get(re.sub(r"[\s.]", "", q.lower()), {}).get(lang)
    return f" («{txt}»)" if txt else ""


def catalog_query_tip(said) -> str:
    """Tooltip of a «(?)» catalogue number a source prints with a reservation:
    each source in bold, its own text («Galster 20/23») in italics."""
    return "\n".join(f"[b]{_UNC_SOURCE.get(s, s)}[/b]\n[i]«{q}»[/i]" for s, q in said)


def uncertainty_mark(raw: dict, field: str, ui: dict, lang: str) -> dict | None:
    """How the page marks an unverified value from Coin.uncertainty
    (docs/plans/uncertainty_markers.md, curator 2026-10-29).

    Returns None when the coin records nothing for `field` (the caller keeps
    the generic «(?)»). Otherwise `{"kind": "hedged" | "inferred", "tip": …}`:
    hedged when any source prints the value uncertainly — the value is the
    source's, so «(?)»; inferred when every entry is the pipeline's own basis
    — «[ … ]». The tooltip lists every entry: each source with its own text,
    then each basis with its value; for a year in conflict, the sources that
    print it plainly as well."""
    def _get(obj, key):
        return obj.get(key) if isinstance(obj, dict) else getattr(obj, key, None)

    def _plain(obj):
        return obj.model_dump(exclude_none=True) if hasattr(obj, "model_dump") else obj

    # Copies: the metal branch below rewrites a value for display, and the
    # same coin renders once per language.
    entries = [dict(_plain(e)) for e in (_get(raw, "uncertainty") or {}).get(field) or []]
    if not entries:
        return None

    def src(e):
        return _UNC_SOURCE.get(e.get("source"), e.get("source") or "")

    def how(e):
        t = i18n.ui_get(ui, f"uncertainty.how.{e.get('how')}", lang)
        return "" if t.startswith("[") else t

    if field in ("metal", "mint"):
        # Only an entry about the value the cell shows decides its mark: a
        # member that inferred «billon» from the name says nothing about the
        # «silver» another source gave the class.
        shown = _get(raw, field)
        shown = ", ".join(map(str, shown)) if isinstance(shown, list) else str(shown or "")
        entries = [e for e in entries if e.get("value") in (None, shown)
                   or (field == "mint" and e.get("value") and set(
                       str(e["value"]).split(", ")) & set(shown.split(", ")))]
        if not entries:
            return None
    if field == "metal":
        # The value is a metal key («billon»); show it as the column does.
        for e in entries:
            t = i18n.ui_get(ui, f"metal.{e.get('value')}", lang)
            if e.get("value") and not t.startswith("["):
                e["value"] = t
    if field == "year":
        # An inference explains the cell only when the cell shows it: a reign
        # placeholder set aside for a source's own year («Numista 1505-1510»
        # over Galster's «u. år» → 1483-1513) is not the shown value's basis
        # (curator 2026-10-29). A source's own reservation is always listed.
        shown_year = str(_get(raw, "year_label") or "")
        entries = [e for e in entries if e.get("kind") != "inferred"
                   or str(e.get("value") or "") == shown_year]
        # A year shown beside the label as a marked alternative («1501-1510
        # (*)») carries its own tooltip; its entry does not explain the label
        # (curator 2026-10-30).
        alt_years = {str(_get(a, "value") or "") for a in (_get(raw, "year_alts") or [])}
        entries = [e for e in entries
                   if not (e.get("value") and str(e["value"]) in alt_years
                           and str(e["value"]) != shown_year)]
        if not entries:
            return None
    hedged = [e for e in entries if e.get("kind") == "hedged"]
    inferred = [e for e in entries if e.get("kind") == "inferred"]
    lines: list[str] = []
    seen: set[str] = set()

    def push(line: str):
        if line and line not in seen:
            seen.add(line)
            lines.append(line)

    def tr(e):
        # A translation of a quoted work, in the page language; a Danish page
        # reads the Danish quote as it stands.
        t = e.get("translation") or {}
        if not t or lang == "da":
            return ""
        txt = t.get(lang) or t.get("en") or t.get("de")
        return f" («{txt}»)" if txt else ""

    # Tooltip markup read by assets/app.js: [b]…[/b] bold (the work or
    # source), [i]…[/i] italic (its quote). One entry: the source on its own
    # line, the quote and its translation on the next (curator 2026-10-29).
    quoted: set[str] = set()

    def entry(e, prefix: str = ""):
        q = e.get("as_printed")
        if q and any(q in x or x in q for x in quoted):
            return                      # the same passage reached twice
        if q:
            quoted.add(q)
            lines.append(f"{prefix}[b]{src(e)}[/b]")
            lines.append(f"[i]«{q}»[/i]{tr(e)}")
        else:
            # The same source and value reached from several members (nine
            # Lindblad rows of one Gote) is one line.
            push(f"{prefix}[b]{src(e)}[/b]: {e.get('value') or ''}"
                 + (f" ({how(e)})" if how(e) else ""))

    for e in hedged:
        entry(e)
    if inferred and hedged:
        push(i18n.ui_get(ui, "uncertainty.inferred_also", lang))
    # A value the pipeline supplies says where it comes from, not what it is —
    # the cell shows the value (curator 2026-11-03): «the sources give no
    # fineness. It is derived from the parameters of the standard X.», then
    # each source's own words. A dating compiled from works keeps its form.
    if not any(e.get("how") in ("compiled", "curator_window") for e in inferred):
        groups: dict[str, list] = {}
        for e in inferred:
            if e.get("how") in _BASIS_HOWS:
                groups.setdefault(e["how"], []).append(e)
        for h, es in groups.items():
            ruler = _ruler_text(_get(raw, "ruler"), _get(raw, "issuing_entity"))
            lead = "" if hedged or h not in _NOSRC_HOWS else i18n.ui_get(
                ui, f"uncertainty.nosrc.{field}", lang, " ").strip()
            if h == "reign" and not ruler:
                h = "reign_unnamed"
            basis = i18n.ui_get(ui, f"uncertainty.basis.{h}", lang)
            basis = (basis.replace("{fuss}", _fuss_name(_get(raw, "fuss"), lang))
                          .replace("{ruler}", ruler)
                          .replace("{value}", str(es[0].get("value") or "")))
            push(f"{lead} {basis}".strip())
            for e in es:
                if e.get("source") in ("ruler_reigns", "merge_decisions", "standard"):
                    continue
                q = e.get("as_printed")
                if q:
                    push(f"[b]{src(e)}[/b]: [i]«{q}»[/i]{tr(e) or _printed_tr(ui, q, lang)}")
                else:
                    push(f"[b]{src(e)}[/b]")
        inferred = [e for e in inferred if e.get("how") not in _BASIS_HOWS]
    compiled_head = False
    for e in inferred:
        if e.get("how") == "compiled" and e.get("as_printed"):
            # An attribution compiled from works: the basis once, then each
            # work with its quote.
            if not compiled_head:
                lines.append(f"{how(e)}: {e.get('value') or ''}")
                compiled_head = True
            entry(e)
            continue
        basis = how(e)
        val = e.get("value") or ""
        line = f"{basis}: {val}" if val else basis
        own = e.get("source") not in ("ruler_reigns", "merge_decisions", "standard")
        if e.get("as_printed") and own:
            line += f" — [b]{src(e)}[/b]: [i]«{e['as_printed']}»[/i]{tr(e)}"
        elif own:
            line += f" — [b]{src(e)}[/b]"
        push(line)
    if field == "year":
        yc = _plain(_get(raw, "year_conflict")) or {}
        conf = yc.get("confident") or []
        if conf:
            push(i18n.ui_get(ui, "uncertainty.confident", lang))
            for r in conf:
                push(f"[b]{_UNC_SOURCE.get(r.get('source'), r.get('source'))}[/b]: {r.get('years') or ''}")
    out = {"kind": "hedged" if hedged else "inferred", "tip": "\n".join(lines)}
    # A year range compiled from works whose datings carry their own
    # reservation («ca. 1350», «efter reces 1379/81») is both: the range is
    # the compilation, «[ ]», and its bounds are hedged, «(?)» — the page
    # shows «[1350–1381] (?)» (curator 2026-11-30, variant B).
    if field == "year" and hedged and any(e.get("how") == "compiled" for e in inferred):
        out["bracket"] = True
    return out


def derived_mark(raw, ui: dict, lang: str) -> dict | None:
    """How a DERIVED value (fine weight, Δ, pieces per mark) is marked when an
    input is unverified (curator 2026-10-29). When every unverified input is
    our inference (the standard's fineness, «[ ]»), the derived value carries
    «[?]» and a tooltip naming those inputs; otherwise None — the generic
    «(?)» of `marker.derived_unverified` stays (a source's own reservation, or
    an input without an entry)."""
    def _get(obj, key):
        return obj.get(key) if isinstance(obj, dict) else getattr(obj, key, None)

    inputs = [f for f, flag in (("fineness", "fineness_verified"),
                                ("weight", "weight_rough_verified"))
              if _get(raw, flag) is False]
    if not inputs:
        return None
    tips = []
    for f in inputs:
        m = uncertainty_mark(raw, f, ui, lang)
        if not m or m["kind"] != "inferred":
            return None
        tips.append(m["tip"])
    return {"kind": "derived", "tip": "\n".join(tips)}


def _union_tip_lines(tips: list[str]) -> str:
    """One tooltip out of several: every distinct line once. A line new to the
    result goes before the next line both share, so a common heading stays
    first and a common closing source last."""
    out: list[str] = []
    for tip in tips:
        lines = tip.split("\n")
        for i, line in enumerate(lines):
            if line in out:
                continue
            at = next((out.index(x) for x in lines[i + 1:] if x in out), len(out))
            out.insert(at, line)
    return "\n".join(out)


def group_alts(alts, lang: str) -> list[dict]:
    """A `*_alts` list for display: one entry per (value, mark kind).

    The data keeps one entry per source (§9a); sources that give the same
    marked value would otherwise repeat it in the cell («1448 (!)» three
    times). Their reasons are united in the one tooltip (curator
    2026-12-13). Returns [{value, kind, tip}] in first-seen order."""
    def _get(o, k):
        return o.get(k) if isinstance(o, dict) else getattr(o, k, None)

    groups: dict[tuple, list[str]] = {}
    for a in alts or []:
        groups.setdefault((_get(a, "value"), _get(a, "kind")), []).append(
            i18n.t(_get(a, "reason"), lang) or "")
    return [{"value": v, "kind": k, "tip": _union_tip_lines(tips)}
            for (v, k), tips in groups.items()]


def mint_hedged_alts(raw) -> list[str]:
    """Mints a source names only as an alternative («København eller
    Christiania» — a hedged `uncertainty.mint` entry, how «alternatives»)
    that the cell does not show: rendered beside the mint with «(?)» and the
    entry's tooltip (curator 2026-11-08, Frederik III Hede 39)."""
    from .mint_registry import canon_for_alias, display_for_alias

    def _get(obj, key):
        return obj.get(key) if isinstance(obj, dict) else getattr(obj, key, None)

    shown = _get(raw, "mint")
    shown = shown if isinstance(shown, list) else ([shown] if shown else [])
    have = {canon_for_alias(str(x)) or str(x) for x in shown}
    out: list[str] = []
    for e in (_get(raw, "uncertainty") or {}).get("mint") or []:
        e = e.model_dump(exclude_none=True) if hasattr(e, "model_dump") else e
        if e.get("kind") != "hedged" or e.get("how") != "alternatives":
            continue
        for n in re.split(r"\s+(?:eller|or|oder)\s+|\s*,\s*|/", str(e.get("as_printed") or "")):
            c = canon_for_alias(n.strip()) if n.strip() else None
            if c and c not in have:
                d = display_for_alias(n.strip()) or n.strip()
                if d not in out:
                    out.append(d)
    return out
