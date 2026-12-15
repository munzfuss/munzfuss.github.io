"""Cross-language terms for `kb.py search --xl` — a lazily grown list of
equivalents (`terms.yml`).

The unit is a CONCEPT, not a query: «slagskat 1607» and «slagskat Flemming»
share one entry. kb.py generates nothing: a term it does not know is named on
stderr, the researcher (or Claude) gives the equivalents with `kb.py term add`,
and every later search reuses them. Only the query is expanded, so a new term
needs no index rebuild.

Guards: a form is counted in the corpus when it is added, and one with no hit
goes to `absent`, never into a search; near-synonyms and ambiguous words go to
`related`; a form found wrong goes to `rejected` with its reason instead of
being deleted, so it is not added again. The file is a search aid, not a
source: it proves no equivalence and is never cited.
"""
from __future__ import annotations

import datetime as dt
import functools
import os
import sys
from pathlib import Path

import yaml

TERMS = Path(__file__).resolve().parent / "terms.yml"
LANGS = ("da", "de", "nds", "la", "sv", "no", "nl", "fr", "en")
HEADER = """\
# Cross-language equivalents for `kb.py search --xl` (scripts/kb/terms.py).
# Written by `kb.py term add|reject|name` — comments below this header are lost.
#   forms     exact equivalents that occur in the corpus; these expand a query.
#             «monetari*» = a stem; a form of 5+ letters matches as a prefix anyway.
#   absent    equivalents with no hit in the corpus when added; `term check` recounts.
#   related   close or ambiguous words; shown, never searched.
#   rejected  forms found wrong, with the reason; `term add` refuses them.
#   names     words that are not translated (people, places with one form).
# A search aid, not a source: never cite it as proof that two terms are equal.

"""


def load(path: Path | None = None) -> dict:
    p = path or TERMS
    d = (yaml.safe_load(p.read_text(encoding="utf-8")) or {}) if p.exists() else {}
    return {"names": list(d.get("names") or []), "concepts": list(d.get("concepts") or [])}


def save(data: dict, path: Path | None = None) -> None:
    p = path or TERMS
    data = {"names": sorted(set(data["names"]), key=str.lower),
            "concepts": sorted(data["concepts"], key=lambda c: c["id"])}
    tmp = p.with_suffix(".tmp")
    tmp.write_text(HEADER + yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=100,
                                           default_flow_style=None), encoding="utf-8")
    os.replace(tmp, p)


@functools.lru_cache(maxsize=None)
def norm(form: str) -> tuple[str, ...]:
    import kb
    return tuple(kb.query_terms(form))


def fts_phrase(form: str) -> str:
    """FTS5 phrase for one form; '' when nothing searchable is left."""
    toks = norm(form)
    if not toks:
        return ""
    prefix = form.rstrip().endswith("*") or len(toks[-1]) >= 5
    return f'"{" ".join(toks)}"' + ("*" if prefix else "")


def form_expr(con, form: str, split: bool = True) -> str:
    """FTS5 expression for one form, with its compound spellings.

    A one-word form also matches its split parts as a phrase («småmønt» →
    «smaa moent», which is «Smaa-Myndt»); a two-word form also matches the
    closed compound when the index holds it («golt gulden» → «goldgylden»).
    """
    import kb
    phrase = fts_phrase(form)
    if not phrase or not split or con is None:
        return phrase
    toks = norm(form)
    star = "*" if phrase.endswith("*") else ""
    alts = [phrase]
    if len(toks) == 1:
        alts += [f'"{a} {b}"{star}' for a, b in kb.compound_splits(con, toks[0])]
    elif len(toks) == 2 and kb._prefix_count(con, "".join(toks)):
        alts.append(f'"{"".join(toks)}"{star}')
    return alts[0] if len(alts) == 1 else "(" + " OR ".join(alts) + ")"


def count(con, form: str) -> int:
    expr = form_expr(con, form)
    return con.execute("SELECT count(*) FROM fts WHERE fts MATCH ?", (expr,)).fetchone()[0] if expr else 0


def all_forms(c: dict) -> list[str]:
    return [f for fs in (c.get("forms") or {}).values() for f in fs]


def _same_word(q: tuple[str, ...], f: tuple[str, ...]) -> bool:
    """Equal, or the last word differs only by an ending of up to 3 letters
    («Pfennige» / «Pfennig», «Grafen» / «Graf»). The shorter word needs 5+
    letters: «guld» (gold) is not an ending-less «Guldin» (2026-12-15)."""
    if len(q) != len(f) or q[:-1] != f[:-1]:
        return False
    a, b = sorted((q[-1], f[-1]), key=len)
    return a == b or (len(a) >= 5 and b.startswith(a) and len(b) - len(a) <= 3)


def find(data: dict, toks: tuple[str, ...]) -> dict | None:
    """The concept a word or phrase belongs to; an exact form wins over an inflected one."""
    for test in (lambda f: f == toks, lambda f: _same_word(toks, f)):
        for c in data["concepts"]:
            if any(test(norm(f)) for f in all_forms(c) + list(c.get("absent") or [])):
                return c
    return None


def expand(data: dict, terms: list[str], longest: int = 4) -> tuple[list[tuple[list[str], dict | None]], list[str]]:
    """Cut a normalised query into groups, longest known phrase first.

    Returns [(query words, concept or None)] and the words nothing is known
    about (numbers, 1–2 letter words and `names` are not reported).
    """
    names = {norm(n) for n in data["names"]}
    groups, unknown, i = [], [], 0
    while i < len(terms):
        for n in range(min(longest, len(terms) - i), 0, -1):
            toks = tuple(terms[i:i + n])
            c = find(data, toks)
            if c or n == 1:
                groups.append((list(toks), c))
                if not c and toks not in names and len(toks[0]) > 2 and not toks[0].isdigit():
                    unknown.append(toks[0])
                i += n
                break
    return groups, unknown


BROAD = 0.03  # a form in more than this share of all passages says little


def feedback(con, groups, hit_ids: list[int], own) -> tuple[dict[int, list[str]], list[str]]:
    """What each recorded form did in this search.

    Returns, per hit, the equivalents it holds INSTEAD of the query's own word
    (empty = a plain search would have matched it too), and per concept a line
    «form n/N» with what to look at: a broad form that carried hits, a concept
    no hit holds, a corpus language without a form. `own(words)` gives the FTS
    expression of the query's own words.
    """
    total = con.execute("SELECT count(*) FROM passage").fetchone()[0] or 1
    marks = ",".join(str(int(i)) for i in hit_ids) or "0"

    def holding(expr: str) -> set[int]:
        return {r[0] for r in con.execute(
            f"SELECT rowid FROM fts WHERE fts MATCH ? AND rowid IN ({marks})", (expr,))}

    via: dict[int, list[str]] = {i: [] for i in hit_ids}
    lines = []
    for words, c in groups:
        if not c:
            continue
        mine = holding(own(words))
        used, idle, flags, seen = [f"own word {len(mine)}/{len(hit_ids)}"], 0, [], set(mine)
        done = {tuple(words)}
        for lang, fs in c["forms"].items():
            for f in fs:
                if norm(f) in done:
                    continue
                done.add(norm(f))
                got = holding(form_expr(con, f))
                if not got:
                    idle += 1
                    continue
                seen |= got
                used.append(f"{f} ({lang}) {len(got)}/{len(hit_ids)}")
                for i in got - mine:
                    via[i].append(f)
                n = count(con, f)
                if got - mine and n > BROAD * total:
                    flags.append(f"«{f}» is broad ({n} passages) and carried {len(got - mine)} hit(s): "
                                 f"check them, perhaps `term reject {c['id']} \"{f}\" --reason …`")
        if not seen:
            flags.append("no hit holds this concept: more forms needed, or drop the word")
        missing = [lg for lg in ("da", "de", "nds", "la") if not c["forms"].get(lg)]
        if missing:
            flags.append(f"no form in {', '.join(missing)}")
        lines.append(f"  {c['id']}: {' · '.join(used)}" + (f" · {idle} form(s) in no hit" if idle else ""))
        lines += [f"    ⚠ {x}" for x in flags]
    return via, lines


# --- commands --------------------------------------------------------------


def add(con, data: dict, cid: str, meaning: str | None, forms: dict[str, list[str]],
        related: list[str] = (), today: str | None = None) -> list[str]:
    """Add or extend one concept; returns report lines. Raises ValueError on a
    rejected form or one that already belongs to another concept."""
    c = next((x for x in data["concepts"] if x["id"] == cid), None)
    new = c is None
    if new:
        if not meaning:
            raise ValueError(f"{cid}: a new concept needs --meaning")
        c = {"id": cid, "meaning": meaning, "forms": {}, "added": today or dt.date.today().isoformat()}
    rejected = {norm(r["form"]): r["reason"] for r in c.get("rejected") or []}
    out, placed = [], []
    for lang, fs in forms.items():
        if lang not in LANGS:
            raise ValueError(f"unknown language {lang!r} (known: {', '.join(LANGS)})")
        for f in fs:
            key = norm(f)
            if not key:
                raise ValueError(f"{cid}: form {f!r} has no searchable word")
            if key in rejected:
                raise ValueError(f"{cid}: {f!r} was rejected: {rejected[key]}")
            other = next((x["id"] for x in data["concepts"] if x["id"] != cid
                          and any(norm(g) == key for g in all_forms(x))), None)
            if other:
                raise ValueError(f"{cid}: {f!r} already belongs to {other!r}; use a longer phrase or --related")
            n = count(con, f)
            placed.append((lang, f, key, n))
    for lang, f, key, n in placed:
        if n == 0:
            if key not in {norm(a) for a in c.get("absent") or []}:
                c.setdefault("absent", []).append(f)
            out.append(f"  {lang}: {f} — 0 hits → absent")
            continue
        c["absent"] = [a for a in c.get("absent") or [] if norm(a) != key]
        if key not in {norm(g) for g in all_forms(c)}:
            c["forms"].setdefault(lang, []).append(f)
            out.append(f"  {lang}: {f} — {n} passages")
        else:
            out.append(f"  {lang}: {f} — {n} passages (same as an existing form once normalised)")
    for r in related:
        if norm(r) not in {norm(x) for x in (c.get("related") or []) + all_forms(c)}:
            c.setdefault("related", []).append(r)
    if not c.get("absent"):
        c.pop("absent", None)
    if new:
        data["concepts"].append(c)
    return out


def reject(data: dict, cid: str, form: str, reason: str) -> None:
    c = next((x for x in data["concepts"] if x["id"] == cid), None)
    if c is None:
        raise ValueError(f"no concept {cid!r}")
    key = norm(form)
    if key not in {norm(f) for f in all_forms(c) + list(c.get("absent") or [])}:
        raise ValueError(f"{cid} has no form {form!r}")
    c["forms"] = {l: kept for l, fs in c["forms"].items() if (kept := [f for f in fs if norm(f) != key])}
    c["absent"] = [a for a in c.get("absent") or [] if norm(a) != key]
    if not c["absent"]:
        c.pop("absent")
    c.setdefault("rejected", []).append({"form": form, "reason": reason})


def cmd_term(args) -> int:
    import sqlite3
    data = load()
    if args.action == "show":
        for c in data["concepts"]:
            if args.words and not any(w.lower() in str(c).lower() for w in args.words):
                continue
            print(f"{c['id']} — {c['meaning']}")
            for k, v in (c.get("forms") or {}).items():
                print(f"  {k}: {', '.join(v)}")
            for k in ("related", "absent"):
                if c.get(k):
                    print(f"  {k}: {', '.join(c[k])}")
            for r in c.get("rejected") or []:
                print(f"  rejected: {r['form']} — {r['reason']}")
        return 0
    if args.action == "name":
        data["names"] += args.words
        save(data)
        return 0
    con = sqlite3.connect(args.db)
    try:
        if args.action == "check":
            for c in data["concepts"]:
                gone = [f for f in all_forms(c) if count(con, f) == 0]
                back = [f for f in c.get("absent") or [] if count(con, f) > 0]
                if gone or back:
                    print(f"{c['id']}: no longer found: {gone or '—'}; now found (re-add): {back or '—'}")
            return 0
        if args.action == "reject":
            if len(args.words) != 2 or not args.reason:
                raise ValueError("usage: term reject <id> <form> --reason «…»")
            reject(data, args.words[0], args.words[1], args.reason)
        else:
            if args.file:
                items = yaml.safe_load(Path(args.file).read_text(encoding="utf-8"))
            else:
                if len(args.words) != 1 or not args.form:
                    raise ValueError("usage: term add <id> --meaning «…» --form da:slagskat --form de:Schlagschatz")
                forms: dict[str, list[str]] = {}
                for f in args.form:
                    lang, _, w = f.partition(":")
                    forms.setdefault(lang, []).append(w)
                items = [{"id": args.words[0], "meaning": args.meaning, "forms": forms, "related": args.related}]
            for it in items:
                print(it["id"])
                print("\n".join(add(con, data, it["id"], it.get("meaning"), it["forms"], it.get("related") or [])))
        save(data)
    except ValueError as e:
        print(f"✗ {e} — nothing written", file=sys.stderr)
        return 2
    return 0


def cmd_variants(args) -> int:
    """`kb.py variants pairs`: is each spelling pair already folded, and how
    many passages hold each form (spelling_pairs.yml)."""
    import sqlite3
    import kb
    con = sqlite3.connect(args.db)
    pairs = yaml.safe_load((Path(__file__).resolve().parent / "spelling_pairs.yml").read_text(encoding="utf-8"))["pairs"]

    def n(form: str) -> int:
        expr = fts_phrase(form.rstrip("*"))
        return con.execute("SELECT count(*) FROM fts WHERE fts MATCH ?", (expr.rstrip("*"),)).fetchone()[0] if expr else 0

    if args.action == "probe":
        if not args.pattern or args.replace is None:
            print("usage: kb.py variants probe <pattern> <replace>  (regex on normalised index terms)", file=sys.stderr)
            return 2
        return cmd_probe(args, con)
    rows, tally = [], {}
    for p in pairs:
        a, b = kb.query_terms(str(p["a"])), kb.query_terms(str(p["b"]))
        state = "folded" if a == b else "OPEN"
        if state == "OPEN" and "".join(a) == "".join(b):
            state = "OPEN (compound)"
        if args.lang and p["lang"] != args.lang:
            continue
        rows.append((p["lang"], state, p["a"], n(str(p["a"])), p["b"], n(str(p["b"])), p["from"],
                     " ".join(a), " ".join(b)))
        tally[state] = tally.get(state, 0) + 1
    for lang, state, a, na, b, nb, frm, ka, kbb in rows:
        if args.open and state == "folded":
            continue
        print(f"{lang:4s} {state:16s} {a:>14s} {na:6d}  {b:<14s} {nb:6d}  {frm:11s} {ka} | {kbb}")
    print(" · ".join(f"{k}: {v}" for k, v in tally.items()))
    return 0


def probe(con, pattern: str, replace: str, *, min_doc: int = 2) -> tuple[int, list[list[tuple[str, int]]]]:
    """What a candidate N1 rule would merge, read off the index vocabulary.

    The rule runs on the already normalised index terms (the real rule would
    run inside `normalize`, before the final ae→e fold, so this is an
    approximation). Returns the number of terms the rule changes and the merge
    groups: index terms that would become one, as (term, passages) — sorted by
    the second-largest member, so a group where both sides are frequent comes
    first. Terms in fewer than `min_doc` passages are skipped (OCR noise).
    """
    import re
    rx = re.compile(pattern)
    groups: dict[str, list[tuple[str, int]]] = {}
    changed = 0
    for term, doc in con.execute("SELECT term, doc FROM vocab WHERE doc >= ?", (min_doc,)):
        new = rx.sub(replace, term)
        changed += new != term
        groups.setdefault(new, []).append((term, doc))
    merges = [sorted(g, key=lambda x: -x[1]) for g in groups.values() if len(g) > 1]
    merges.sort(key=lambda g: -g[1][1])
    return changed, merges


def _context(con, term: str, width: int = 90) -> str:
    """One line of original text holding the index term."""
    import re
    import kb
    r = con.execute("SELECT p.text FROM fts JOIN passage p ON p.id = fts.rowid WHERE fts MATCH ? LIMIT 1",
                    (f'"{term}"',)).fetchone()
    if not r:
        return ""
    for line in r[0].split("\n"):
        if term in kb._TOKEN.findall(kb.normalize(line, join_lines=False)):
            line = re.sub(r"\s+", " ", line).strip()
            return line[:width]
    return ""


def cmd_probe(args, con) -> int:
    import kb
    pairs = yaml.safe_load((Path(__file__).resolve().parent / "spelling_pairs.yml").read_text(encoding="utf-8"))["pairs"]
    wanted = {frozenset((kb.normalize(str(p["a"])), kb.normalize(str(p["b"])))) for p in pairs}
    changed, merges = probe(con, args.pattern, args.replace, min_doc=args.min_doc)
    total = len(merges)
    listed = [g for g in merges if any(frozenset((a[0], b[0])) in wanted for a in g for b in g if a != b)]
    print(f"rule {args.pattern!r} → {args.replace!r}: changes {changed} index terms (≥{args.min_doc} passages), "
          f"{total} merge groups, {len(listed)} of them pairs listed in spelling_pairs.yml")
    print("✓ = a pair listed in spelling_pairs.yml; read the rest: a merge of two different words is a collision\n")
    for g in merges[:args.top]:
        mark = "✓" if any(frozenset((a[0], b[0])) in wanted for a in g for b in g if a != b) else " "
        print(f"{mark} " + "  +  ".join(f"{t} ({d})" for t, d in g[:5]) + (" …" if len(g) > 5 else ""))
        if args.context:
            for t, _ in g[:3]:
                print(f"      {t:>18s}: {_context(con, t)}")
    return 0
