"""Lazy fragments carry their own tooltip table (lib.lazy_fuss.localise_tooltips).

A page and its `t/<fuss>.html` fragments are separate files; a cached or
copied page could meet a newer fragment, and `data-tt` indices into the
page's `window.__TT` then read the wrong entry or none (2026-12-08).
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from lib.lazy_fuss import localise_tooltips  # noqa: E402


class LocaliseTooltips(unittest.TestCase):
    PAGE = '<body><script>window.__TT=["a","b <\\/i>","c","d"];</script></body>'

    def test_fragment_gets_own_table(self):
        frags = {"x": '<span data-tt="3">1</span><span data-tt="1">2</span><span data-tt="3">3</span>'}
        out = localise_tooltips(self.PAGE, frags)["x"]
        m = re.match(r'<script type="application/json" class="tt-local">(.*?)</script>', out)
        table = json.loads(m.group(1).replace("<\\/", "</"))
        self.assertEqual(table, ["d", "b </i>"])
        self.assertIn('<span data-tt="0">1</span><span data-tt="1">2</span><span data-tt="0">3</span>', out)

    def test_fragment_without_indices_unchanged(self):
        self.assertEqual(localise_tooltips(self.PAGE, {"y": "<p>x</p>"})["y"], "<p>x</p>")

    def test_page_without_table(self):
        frags = {"x": '<span data-tt="0">1</span>'}
        self.assertEqual(localise_tooltips("<body></body>", frags), frags)


if __name__ == "__main__":
    unittest.main()
