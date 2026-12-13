"""Marked alternatives are shown once per value (`lib.render.group_alts`):
three sources giving «1448 (!)» print it once, their reasons united in one
tooltip (curator 2026-12-13)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from lib.render import group_alts  # noqa: E402


def alt(value, kind, reason):
    return {"value": value, "source": "x", "kind": kind, "reason": {"en": reason, "de": reason, "uk": reason}}


class GroupAlts(unittest.TestCase):
    def test_same_value_same_reason_once(self):
        self.assertEqual(group_alts([alt("1448", "erroneous", "Old.")] * 3, "en"),
                         [{"value": "1448", "kind": "erroneous", "tip": "Old."}])

    def test_distinct_reasons_united_between_shared_lines(self):
        got = group_alts([alt("silver", "suspect", "Head.\nA\nTail"),
                          alt("silver", "suspect", "Head.\nB\nTail")], "en")
        self.assertEqual([g["tip"] for g in got], ["Head.\nA\nB\nTail"])

    def test_other_value_or_kind_stays_apart(self):
        got = group_alts([alt("1448", "erroneous", "a"), alt("1448", "suspect", "b"),
                          alt("1449", "erroneous", "c")], "en")
        self.assertEqual(len(got), 3)

    def test_empty(self):
        self.assertEqual(group_alts(None, "en"), [])


if __name__ == "__main__":
    unittest.main()
