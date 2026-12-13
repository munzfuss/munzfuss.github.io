"""«Gurre og Lund» (KMM, every gros of Erik VII) stays unverified: the
catalogues give one mint per type (2026-12-13). The place reaches build_entry as
one string, which the seed writer splits only later."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "maintenance")]

from build_kmk_seed import _is_disputed_joint  # noqa: E402


class DisputedJointMint(unittest.TestCase):
    def test_both_shapes(self):
        self.assertTrue(_is_disputed_joint("Gurre og Lund"))
        self.assertTrue(_is_disputed_joint(["Kopenhagen", "Frederiksborg"]))

    def test_others_are_not_touched(self):
        for m in ("Lund", "Næstved og Lund", ["Lund", "Næstved"], None):
            self.assertFalse(_is_disputed_joint(m), m)


if __name__ == "__main__":
    unittest.main()
