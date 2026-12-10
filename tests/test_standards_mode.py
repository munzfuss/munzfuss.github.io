"""Standards mode (D58): a coin measured against named norms with S.

Unit-level: builds a Fuss with norms and a Coin with standards, runs
compute_coin, and checks the row assignment, the targets and Δ."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from lib.schema import Coin, Fuss  # noqa: E402
from lib.compute import _compute_coin as compute_coin  # noqa: E402

M = 233.856


def _fuss():
    """The real Lybsk Møntfod, whose `norms` hold the period-0 norms."""
    import yaml
    d = yaml.safe_load((Path(__file__).resolve().parents[1] / "data/shared/fuesse.yml").read_text())
    d = d.get("fuesse", d)
    return Fuss.model_validate(d["luebischer_muenzfuss"])


def _coin(weights, fins, standards):
    return Coin.model_validate({
        "id": "t-1", "nominal": "1 Dreiling", "year_label": "1392",
        "year_first": 1392, "year_last": 1392, "metal": "silver",
        "fuss": "luebischer_muenzfuss", "phase": "0", "kind": "kurant",
        "weight_rough_g": [{"value": w, "source": f"S{i}"} for i, w in enumerate(weights)],
        "fineness": [{"value": f, "source": "Lindahl"} for f in fins],
        "standards": standards,
    })


class StandardsMode(unittest.TestCase):
    def test_rows_targets_delta(self):
        coin = _coin([1.18, 0.98, 0.84, 0.84], [0.759, 0.675],
                     [{"norm": "dreiling-230-13", "s": 14.95}, {"norm": "dreiling-recess-1392", "s": 15.0}, {"norm": "dreiling-240-11-5", "s": 15.03}])
        cc = compute_coin(coin, _fuss())
        self.assertTrue(cc.std_mode)
        spans = [g["span"] for g in cc.std_groups]
        self.assertEqual(spans, [1, 1, 2])           # 1.18 under a and b; 0.98, 0.84 under c
        r = cc.std_rows[0]
        self.assertAlmostEqual(r["rough"], 1.18)
        self.assertAlmostEqual(cc.std_groups[0]["sr"], M / 230, places=5)
        self.assertAlmostEqual(cc.std_groups[0]["sf"], M / 230 * 13 * 14.95 / 256, places=6)
        # S from the same assay: fine Δ % equals rough Δ %
        self.assertAlmostEqual(r["delta_pct"], (1.18 - M / 230) / (M / 230) * 100, places=6)
        self.assertAlmostEqual(r["chem_lo"], 1.18 * 0.675, places=6)
        self.assertAlmostEqual(r["chem_hi"], 1.18 * 0.759, places=6)
        # two sources giving 0.84 share one row
        self.assertEqual(cc.std_rows[-1]["sources"], ["S2", "S3"])

    def test_unknown_s_measures_rough(self):
        coin = _coin([1.27], [], [{"norm": "recess-witten-180", "s": None}])
        cc = compute_coin(coin, _fuss())
        r = cc.std_rows[0]
        self.assertEqual(r["basis"], "rauh")
        self.assertIsNone(r["fine_std"])
        self.assertIsNone(cc.std_groups[0]["sf"])


if __name__ == "__main__":
    unittest.main()
