"""Cross-language terms of the kb search (scripts/kb/terms.py, `search --xl`).

What must not break silently: a form with no hit in the corpus never enters a
search, a rejected form is not added again, one word never means two concepts,
and a query is cut into the longest known phrase («lötige Mark», not «Mark»).
"""
from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "kb"))

import kb  # noqa: E402
import terms as T  # noqa: E402

TEXTS = ["Der Schlagschatz von der lötigen Mark", "Slagskatten af en lødig mark sølv",
         "Smaa-Myndt maa ikke indføres", "smaa sager", "smaa folk", "Myndten", "Myndt og Mynt", "Mynt",
         "monetarius noster dabit", "En mark danske", "Møntmesteren og Flemming"]


def _con() -> sqlite3.Connection:
    con = sqlite3.connect(":memory:")
    con.executescript(kb.SCHEMA)
    con.execute("INSERT INTO work VALUES ('w', 't', '', '', 'source')")
    for i, t in enumerate(TEXTS, 1):
        con.execute("INSERT INTO passage(id, work, lang, text, line_start) VALUES (?, 'w', 'da', ?, 1)", (i, t))
        con.execute("INSERT INTO fts(rowid, body) VALUES (?, ?)", (i, kb.normalize(t)))
    return con


class Terms(unittest.TestCase):
    def setUp(self):
        self.con, self.data = _con(), {"names": [], "concepts": []}

    def add(self, cid, forms, **kw):
        return T.add(self.con, self.data, cid, "m", forms, **kw)

    def test_xl_finds_the_other_language(self):
        self.add("seigniorage", {"da": ["slagskat"], "de": ["Schlagschatz"]})
        plain = {r[0] for r in kb.search(self.con, "Schlagschatz")[0]}
        both = {r[0] for r in kb.search(self.con, "Schlagschatz", xl=self.data)[0]}
        self.assertEqual((plain, both), ({1}, {1, 2}))

    def test_form_without_hits_goes_to_absent(self):
        self.add("seigniorage", {"da": ["slagskat"], "la": ["monetagium"]})
        c = self.data["concepts"][0]
        self.assertEqual((c["forms"], c["absent"]), ({"da": ["slagskat"]}, ["monetagium"]))

    def test_rejected_form_is_not_added_again(self):
        self.add("seigniorage", {"da": ["slagskat"], "de": ["Mark"]})
        T.reject(self.data, "seigniorage", "Mark", "another word")
        with self.assertRaises(ValueError):
            self.add("seigniorage", {"de": ["Marck"]})

    def test_one_form_one_concept_and_failed_add_changes_nothing(self):
        self.add("mark", {"de": ["Mark"]})
        with self.assertRaises(ValueError):
            self.add("other", {"da": ["slagskat", "marck"]})
        self.assertEqual([c["id"] for c in self.data["concepts"]], ["mark"])

    def test_longest_phrase_and_unknown_words(self):
        self.add("mark", {"de": ["Mark"]})
        self.add("fine-mark", {"da": ["lødig mark"]})
        self.data["names"] = ["Flemming"]
        groups, unknown = T.expand(self.data, kb.query_terms("lødig mark Flemming 1607 korn"))
        self.assertEqual([c and c["id"] for _, c in groups], ["fine-mark", None, None, None])
        self.assertEqual(unknown, ["korn"])

    def test_short_word_is_not_an_inflection(self):
        self.add("gulden", {"de": ["Guldin"]})
        self.assertIsNone(T.find(self.data, T.norm("guld")))

    def test_inflected_query_word_is_known(self):
        self.add("mintmaster", {"da": ["møntmester"], "la": ["monetari*"]})
        self.assertIsNotNone(T.find(self.data, T.norm("møntmesteren")))
        self.assertEqual(len(kb.search(self.con, "møntmester", xl=self.data)[0]), 2)

    def test_feedback_names_the_form_that_brought_the_hit(self):
        self.add("seigniorage", {"da": ["slagskat"], "de": ["Schlagschatz"]})
        rows, terms = kb.search(self.con, "Schlagschatz", xl=self.data)
        groups, _ = T.expand(self.data, terms)
        via, lines = T.feedback(self.con, groups, [r[0] for r in rows],
                                lambda ws: kb._term_group(self.con, ws[0], True, False))
        self.assertEqual(via, {1: [], 2: ["slagskat"]})
        self.assertIn("slagskat (da) 1/2", lines[0])
        self.assertTrue(any("no form in nds, la" in ln for ln in lines))

    def test_feedback_flags_a_broad_form_and_a_concept_without_hits(self):
        self.add("mark", {"de": ["Mark"], "da": ["danske"]})
        self.add("mintmaster", {"da": ["møntmester"]})
        groups, _ = T.expand(self.data, kb.query_terms("danske møntmester"))
        _, lines = T.feedback(self.con, groups, [1, 4], lambda ws: f'"{ws[0]}"*')
        text = "\n".join(lines)
        self.assertIn("«Mark» is broad", text)
        self.assertIn("no hit holds this concept", text)

    def test_compound_form_matches_its_split_spelling(self):
        self.add("small-change", {"da": ["småmønt"], "de": ["Scheidemünze"]})
        rows, _ = kb.search(self.con, "Scheidemünze", xl=self.data)
        self.assertIn("Smaa-Myndt maa ikke indføres", [r[8] for r in rows])

    def test_save_and_load_round_trip(self):
        self.add("seigniorage", {"da": ["slagskat"]})
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "terms.yml"
            T.save(self.data, p)
            self.assertEqual(T.load(p), self.data)


class Probe(unittest.TestCase):
    def test_probe_reports_merges_and_skips_rare_terms(self):
        con = _con()
        for i, t in enumerate(["copper kopper", "copper", "kopper", "cane"], 10):
            con.execute("INSERT INTO fts(rowid, body) VALUES (?, ?)", (i, kb.normalize(t)))
        _, merges = T.probe(con, "^c(?=[aour])", "k", min_doc=1)
        self.assertEqual(merges, [[("copper", 2), ("kopper", 2)]])
        changed, merges = T.probe(con, "^c(?=[aour])", "k", min_doc=3)
        self.assertEqual((changed, merges), (0, []))


class TermsFile(unittest.TestCase):
    def test_no_form_belongs_to_two_concepts(self):
        seen: dict = {}
        for c in T.load()["concepts"]:
            for k in {T.norm(f) for f in T.all_forms(c)}:
                self.assertNotIn(k, seen, f"{k} in {c['id']} and {seen.get(k)}")
                seen[k] = c["id"]


if __name__ == "__main__":
    unittest.main()
