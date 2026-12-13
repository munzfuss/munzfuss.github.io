"""A KMM object cached only as a web page (no API record since the endpoint
died) keeps its weight and photo in the citation selection: absorb read it as
«neither weight nor image» and hid the citation (KMM 168451, 2026-12-13)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "maintenance")]

import absorb_seeds_into_final_v2 as absorb  # noqa: E402
import build_kmk_seed as builder  # noqa: E402


class WebOnlyRecord(unittest.TestCase):
    def setUp(self):
        self._dir = absorb._KMK_CACHE_DIR
        self._tmp = tempfile.TemporaryDirectory()
        absorb._KMK_CACHE_DIR = Path(self._tmp.name)
        web = Path(self._tmp.name) / "web"
        web.mkdir()
        (web / "900000001.json").write_text(json.dumps({
            "id": 900000001, "identifikation": "FP 1.1",
            "maalinger": [{"vaerdi": 3.61, "enhed": "g"}],
            "billeder": [{"id": "KMM-1"}]}))

    def tearDown(self):
        absorb._KMK_CACHE_DIR = self._dir
        self._tmp.cleanup()

    def test_weight_and_image_are_read_from_the_page(self):
        self.assertEqual(absorb._kmm_specimen_weight("900000001"), 3.61)
        self.assertTrue(absorb._kmm_specimen_has_image("900000001"))

    def test_a_page_saved_whole_is_read_too(self):
        rec = json.dumps({"id": 900000003, "maalinger": [{"vaerdi": 1.25, "enhed": "g"}],
                          "billeder": [{"id": "KMM-2"}]})
        (absorb._KMK_CACHE_DIR / "web" / "900000003.html").write_text(
            "<h3>Rådata</h3><pre>" + rec.replace('"', "&quot;") + "</pre>", "utf-8")
        self.assertEqual(absorb._kmm_specimen_weight("900000003"), 1.25)
        self.assertTrue(absorb._kmm_specimen_has_image("900000003"))

    def test_uncached_object_has_neither(self):
        self.assertIsNone(absorb._kmm_specimen_weight("900000002"))
        self.assertFalse(absorb._kmm_specimen_has_image("900000002"))

    def test_two_word_denominations_are_read(self):
        self.assertEqual(builder._raadata_nominal([" dobbelt hvid"]), "dobbelt hvid")
        self.assertEqual(builder._raadata_nominal(["Sechsling/søsling", "B 171a"]),
                         "Sechsling/søsling")


if __name__ == "__main__":
    unittest.main()
