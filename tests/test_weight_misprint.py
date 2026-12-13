"""A specimen's misprinted weight hangs on the right reading (schema Misprint,
curator 2026-12-13): one line in the cell, no arithmetic with the wrong figure.
Founding case KMM 264809: the web page prints «1,92 g», the museum's own coin
ticket «1,29»."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "maintenance")]

import absorb_seeds_into_final_v2 as absorb  # noqa: E402
import merge_seeds_cross_source as merger  # noqa: E402
from lib.compute import normalise_field, weight_misprints  # noqa: E402
from lib.schema import FieldValue  # noqa: E402
from lib.seed_merge import merge_one  # noqa: E402

LABEL = "KMM 900000001 ({source.museum_ticket})"
WHY = {"de": "…", "en": "…", "uk": "…"}


def reading():
    return {"value": 1.29, "source": LABEL, "misprint": {"value": 1.92, "reason": WHY}}


class WeightMisprint(unittest.TestCase):
    def test_only_the_right_figure_is_a_reading(self):
        fv = [FieldValue(**reading())]
        self.assertEqual(normalise_field(fv), [(1.29, LABEL)])
        self.assertEqual(weight_misprints(fv)[LABEL].value, 1.92)

    def test_merger_carries_it(self):
        out = merger._collect_field_list(
            [{"id": "kmk-900000001", "weight_rough_g": [reading()]}], "weight_rough_g")
        self.assertEqual(out[0]["misprint"]["value"], 1.92)

    def test_reseed_does_not_restore_the_misprint(self):
        seed = {"id": "kmk-900000001", "weight_rough_g": [reading()],
                "weight_rough_verified": True}
        merge_one(seed, {"id": "kmk-900000001", "weight_rough_g": 1.92,
                         "weight_rough_verified": True})
        self.assertEqual(seed["weight_rough_g"][0]["value"], 1.29)

    def test_thinning_ignores_the_misprint_and_keeps_the_citation(self):
        url = "https://samlinger.natmus.dk/KMM/object/{}"
        weights = {"900000001": 1.92, **{f"90000001{i}": round(0.8 + i / 100, 2) for i in range(5)}}
        old = dict(absorb._KMM_WEIGHT_VALUE_MEMO)
        absorb._KMM_WEIGHT_VALUE_MEMO.update(weights)
        try:
            coin = {"sources": [{"url": url.format(n)} for n in weights],
                    "weight_rough_g": [reading()] + [
                        {"value": w, "source": "kmk"} for n, w in weights.items() if w != 1.92]}
            absorb._suppress_weightless_museum_overcollection(coin)
        finally:
            absorb._KMM_WEIGHT_VALUE_MEMO.clear()
            absorb._KMM_WEIGHT_VALUE_MEMO.update(old)
        self.assertNotIn("display", coin["sources"][0])
        shown = [r["value"] for r in coin["weight_rough_g"] if r.get("display") is not False]
        self.assertEqual(shown, [1.29, 0.8, 0.82, 0.84])


if __name__ == "__main__":
    unittest.main()
