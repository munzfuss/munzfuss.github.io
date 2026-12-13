"""Attributions (data/v2/attributions/<entity>.yml, D52, curator 2026-10-29):
a class's value from scholarly works, found by the type's catalogue number."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "maintenance"))

import merge_seeds_cross_source as M  # noqa: E402

ATTR = {"type": {"galster": "27", "galster_volume": "hg"}, "field": "year",
        "basis": "given", "value": 1497,
        "works": [{"work": "Zinck I", "page": 9, "how": "circa",
                   "quote": "blev formentlig slået omkring 1497",
                   "translation": {"de": "d", "en": "e", "uk": "u"}}]}


class Attributions(unittest.TestCase):
    def test_found_by_scoped_type_number_including_sub_letter(self):
        members = [{"id": "dk-bruun-3839", "ruler": "Hans",
                    "catalog": {"galster": "27A", "schou": "2"}}]
        self.assertTrue(M._attribution_matches(ATTR, members, "danish_realm"))

    def test_hede_type_scoped_by_ruler_in_type(self):
        # Members key Hede by their ruler («hede/christian iii»); a type that
        # names the ruler meets them, the bare volume code alone does not.
        members = [{"id": "dk-hede-c3h24", "ruler": "Christian III",
                    "catalog": {"hede": "24", "hede_volume": "c3h"}}]
        with_ruler = dict(ATTR, type={"hede": "24", "ruler": "Christian III"})
        self.assertTrue(M._attribution_matches(with_ruler, members, "royal_slesvig"))
        other = dict(ATTR, type={"hede": "24", "ruler": "Christian IV"})
        self.assertFalse(M._attribution_matches(other, members, "royal_slesvig"))

    def test_metal_tells_two_issues_of_one_number_apart(self):
        # Galster 5: billon and copper penny under one number (2026-12-13).
        def members(metal):
            return [{"id": "dk-galster-x", "ruler": "Hans", "metal": metal,
                     "metal_verified": True,
                     "catalog": {"galster": "27", "galster_volume": "hg"}},
                    {"id": "kmk-1", "ruler": "Hans", "catalog": {"galster": "27"}}]
        billon = dict(ATTR, type={**ATTR["type"], "metal": "billon"})
        copper = dict(ATTR, type={**ATTR["type"], "metal": "copper"})
        for metal, b, c in (("silver", True, False), ("silver_billon", True, False),
                            ("copper", False, True)):
            self.assertEqual(M._attribution_matches(billon, members(metal), "danish_realm"), b)
            self.assertEqual(M._attribution_matches(copper, members(metal), "danish_realm"), c)

    def test_other_volume_does_not_match(self):
        members = [{"id": "x", "ruler": "Christian III",
                    "catalog": {"galster": "27", "galster_volume": "c3g"}}]
        self.assertFalse(M._attribution_matches(ATTR, members, "danish_realm"))

    def test_apply_sets_year_records_work_not_source(self):
        u = {"year_first": 1496, "year_last": 1497, "year_label": "1496-1497",
             "year_ranges": [[1496, 1497]], "sources": []}
        M.apply_attribution(u, ATTR)
        self.assertEqual((u["year_label"], u["year_verified"]), ("1497", False))
        e = u["uncertainty"]["year"][0]
        self.assertEqual((e["kind"], e["source"], e["as_printed"]),
                         ("hedged", "Zinck I, s. 9", "blev formentlig slået omkring 1497"))
        # a work that dates the type is not a source of specimen data (curator 2026-11-02)
        self.assertEqual(u["sources"], [])

    def test_approx_first_sets_flag_label_stays_plain(self):
        # «~1365–1381» (curator 2026-12-11): the label stays plain (§3a), the
        # «~» comes from year_first_approx; without the key the flag is cleared.
        a = dict(ATTR, basis="compiled", value=[1365, 1381], approx_first=True)
        u = {"sources": []}
        M.apply_attribution(u, a)
        self.assertEqual((u["year_label"], u["year_first_approx"]), ("1365-1381", True))
        M.apply_attribution(u, dict(ATTR, basis="compiled", value=[1365, 1381]))
        self.assertNotIn("year_first_approx", u)
        bad = {"attributions": [dict(ATTR, approx_first="yes")]}
        self.assertTrue(any("approx_first" in e for e in M.validate_attributions_doc(bad)))

    def test_or_bounds_flag_and_render(self):
        from lib.render import year_part
        a = dict(ATTR, basis="compiled", value=[1365, 1381], last_or=1379)
        u = {"sources": []}
        M.apply_attribution(u, a)
        self.assertEqual((u["year_label"], u["year_last_or"]), ("1365-1381", 1379))
        self.assertEqual(year_part(u["year_label"], u, True, True), "1365-1379/81")
        v = {"year_first": 1379, "year_last": 1387, "year_first_or": 1381}
        self.assertEqual(year_part("1379-1387", v, True, True), "1379/81-1387")
        bad = {"attributions": [dict(ATTR, basis="compiled", value=[1365, 1381], last_or=1390)]}
        self.assertTrue(any("last_or" in e for e in M.validate_attributions_doc(bad)))

    def test_compiled_basis_is_inferred(self):
        a = dict(ATTR, basis="compiled", value=[1373, 1381])
        u = {"sources": []}
        M.apply_attribution(u, a)
        self.assertEqual(u["uncertainty"]["year"][0]["kind"], "inferred")

    def test_several_spans_each_work_its_own_dating(self):
        # Galster 174: Schive 1865 dates the type 1518, Galster 1531-32 (curator 2026-11-10)
        a = dict(ATTR, value=[[1531, 1532], [1518, 1518]], works=[
            {"work": "Schive 1865", "page": 140, "how": "possibly", "value": 1518, "quote": "q1"},
            {"work": "danskmoent.dk (Galster 174)", "how": "query", "value": [1531, 1532],
             "quote": "u. år (1531-32)?"}])
        self.assertEqual(M.validate_attributions_doc({"attributions": [a]}), [])
        u = {"sources": []}
        M.apply_attribution(u, a)
        self.assertEqual((u["year_label"], u["year_first"], u["year_last"], u["year_ranges"]),
                         ("1518, 1531-1532", 1518, 1532, [[1518, 1518], [1531, 1532]]))
        self.assertFalse(u["year_verified"])
        self.assertEqual([e["value"] for e in u["uncertainty"]["year"]], ["1518", "1531-1532"])

    def test_malformed_spans_rejected(self):
        for v in ([[1532, 1531]], [1518, [1531]], [], True):
            self.assertTrue(M.validate_attributions_doc(
                {"attributions": [dict(ATTR, value=v)]}), v)

    def test_validation(self):
        self.assertEqual(M.validate_attributions_doc({"attributions": [ATTR]}), [])
        bad = dict(ATTR, works=[{"work": "X", "how": "guess", "quote": "q"}])
        self.assertTrue(M.validate_attributions_doc({"attributions": [bad]}))
        self.assertTrue(M.validate_decisions_doc({"year_window": [{"members": ["a"]}]}, "x.yml"))


if __name__ == "__main__":
    unittest.main()
