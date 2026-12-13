"""An assay takes the weight its own WORK gives on another page.

Curator 2026-12-13: Hauberg 1886 prints a type's weight on one page and its
assay on another (s. 162 / s. 165), so the full source labels differ; the
assay used to take the coin's lightest weight, another source's. It pairs
with the work's weight, only when the work gives one weight of the coin.

Run via:
    .venv/bin/python -m unittest tests.test_work_weight_pairing -v
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from lib import compute  # noqa: E402
from tests.test_average_weight_pairing import _coin, _fine, _fuss  # noqa: E402

HB = "Hauberg 1886 (Aarbøger 1886)"
OTHER = [{"value": 0.8, "source": "B"}, {"value": 0.7, "source": "C"}]
LIGHT = {"value": 0.34, "source": "shm"}


def _rows(cc):
    """(source labels, fine weight) of every fine-weight segment."""
    return [(s["value"], s["sources"]) for s in cc.msr_fein_segs if s["value"]]


class WorkPairing(unittest.TestCase):
    def test_assay_takes_both_bounds_of_its_work_not_the_lightest(self):
        cc = compute._compute_coin(_coin(
            [LIGHT], [{"value": 0.5, "source": f"{HB}, s. 165"}, *OTHER],
            [{"min": 0.75, "max": 1.0, "source": f"{HB}, s. 162"}]), _fuss())
        self.assertEqual([f for f in _fine(cc) if f in (0.17, 0.375, 0.5)], [0.375, 0.5])
        self.assertIn(0.34, [round(g.value, 5) for g in cc.weight_groups])

    def test_note_after_the_page_does_not_split_the_work(self):
        cc = compute._compute_coin(_coin(
            [LIGHT, {"value": 2.0, "source": "Lindahl 1955, s. 84"}],
            [{"value": 0.5, "source": "Lindahl 1955, s. 84 (after Rasmusson)"}, *OTHER],
            None), _fuss())
        self.assertIn(1.0, _fine(cc))
        self.assertNotIn(0.17, _fine(cc))

    def test_several_weights_of_a_work_pair_with_none(self):
        cc = compute._compute_coin(_coin(
            [LIGHT, {"value": 1.0, "source": f"{HB}, s. 162"},
             {"value": 2.0, "source": f"{HB}, s. 163"}],
            [{"value": 0.5, "source": f"{HB}, s. 165"}, *OTHER], None), _fuss())
        self.assertEqual([f for f in _fine(cc) if f in (0.5, 1.0)], [])

    def test_the_work_as_the_first_weight(self):
        cc = compute._compute_coin(_coin(
            [{"value": 1.0, "source": f"{HB}, s. 162"}, LIGHT],
            [{"value": 0.5, "source": f"{HB}, s. 165"}, *OTHER], None), _fuss())
        self.assertIn(0.5, _fine(cc))
        self.assertNotIn(0.17, _fine(cc))

    def test_a_label_quoting_the_work_shares_its_row(self):
        jesse = "Jesse 1928, S. 268 (Aarb. 1886 S. 182, 22)"
        cc = compute._compute_coin(_coin(
            [LIGHT, {"value": 1.0, "source": f"{HB}, s. 182"},
             {"value": 1.0, "source": jesse}, {"value": 1.0, "source": "numista"}],
            [{"value": 0.5, "source": f"{HB}, s. 183"}, *OTHER], None), _fuss())
        at_1g = [s["sources"] for s in cc.msr_weight_segs if s["value"] == 1.0]
        self.assertEqual(sorted(map(sorted, at_1g)),
                         sorted([sorted([f"{HB}, s. 182", jesse]), ["numista"]]))

    def test_a_piece_two_works_assayed_keeps_both(self):
        cc = compute._compute_coin(_coin(
            [{"value": 1.04, "source": "Heljeback 2016, Nr 73"},
             {"value": 1.04, "source": "Lindahl 1955, s. 84"}],
            [{"value": 0.6, "source": "Heljeback 2016, Nr 73"},
             {"value": 0.75, "source": "Lindahl 1955, s. 84 (after Rasmusson)"}],
            None), _fuss())
        self.assertEqual(_fine(cc), [0.624, 0.78])
        low = [s for s in cc.msr_weight_segs if "Heljeback 2016, Nr 73" in s["sources"]]
        self.assertIn("Lindahl 1955, s. 84", low[0]["sources"])


if __name__ == "__main__":
    unittest.main()
