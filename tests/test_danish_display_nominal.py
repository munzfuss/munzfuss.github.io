"""Danish display names of denominations on the Denmark page's entities
(`lib.nominal_synonyms.danish_display_nominal`).

- «Witten» → «Hvid», «Kobbersterling» → «Sterling» (curator 2026-10-26).
- «Lebard» → «Penning»: the lebard is the hollow penny of the 1424 recess,
  worth one penning; the nominal gives the value (curator 2026-11-02).
- Entities off the Denmark page keep the source's word.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from lib.nominal_synonyms import danish_display_nominal  # noqa: E402


class DanishDisplayNominal(unittest.TestCase):
    def test_denmark_page_entity(self):
        self.assertEqual(danish_display_nominal("1 Witten", "danish_realm"), "1 Hvid")
        self.assertEqual(danish_display_nominal("1 Kobbersterling", "danish_realm"), "1 Sterling")
        self.assertEqual(danish_display_nominal("1 Lebard", "danish_realm"), "1 Penning")

    def test_flensborg_quarter_witten(self):
        self.assertEqual(danish_display_nominal("1 Viertelwitten", "flensborg_medieval"), "¼ Witten")
        self.assertEqual(danish_display_nominal("1 Witten", "flensborg_medieval"), "1 Witten")
        self.assertEqual(danish_display_nominal("1 Dreling", "flensborg_medieval"), "1 Dreiling")

    def test_other_entity_keeps_the_source_word(self):
        self.assertEqual(danish_display_nominal("1 Lebard", "hanseatic_lubeck"), "1 Lebard")
        self.assertEqual(danish_display_nominal("1 Witten", "hanseatic_lubeck"), "1 Witten")


if __name__ == "__main__":
    unittest.main()
