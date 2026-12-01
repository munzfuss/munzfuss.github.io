"""SHM (samlingar.shm.se) — record → sidecar → seed entry (2026-12-01).

The parser reads the record's own strings («Vikt 1.38 g», «1359 – 1378»,
«Der wendische Münzverein, 1928, Jesse 339 (Jesse, Wilhelm)»); the builder
turns a locator into the typed register, the production place into the mint
and, with the first year, into the entity (Flensburg before 1448 →
flensborg_medieval). The first two tests use a synthetic record; the last
reads the live cache.
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "maintenance"))

import parse_shm as ps  # noqa: E402
import build_shm_seed as bs  # noqa: E402


def _record(**fields):
    base = {
        "objectNumber": {"value": "3395589"},
        "uri": {"value": "https://samlingar.shm.se/object/805fbf9e-71a8-4fe3-af4e-941c840b47bf"},
        "nominalValues": {"value": ["1 witten"]},
        "materials": {"value": [{"value": "Silver"}]},
        "dimensions": {"value": ["Vikt 1.38 g"]},
        "productionDates": {"value": {"dates": ["1359 – 1378"], "notes": None}},
        "productionPlaces": {"value": [{"value": "Tyskland"}, {"value": "Flensburg"}]},
        "documentation": {"value": ["Der wendische Münzverein, 1928, Jesse 339 (Jesse, Wilhelm)"]},
        "alternativeNumbers": {"value": ["Undernummer: 53"]},
        "relatedAccession": {"value": {"value": "6550", "url": "x"}},
    }
    base.update(fields)
    return {"id": "805fbf9e-71a8-4fe3-af4e-941c840b47bf", "fields": base}


class Parse(unittest.TestCase):
    def test_fields(self):
        s = ps.parse_record(_record())
        self.assertEqual(s["weight_g"], 1.38)
        self.assertEqual((s["year_first"], s["year_last"]), (1359, 1378))
        self.assertEqual(s["sub_number"], "53")
        lit = s["literature"][0]
        self.assertEqual((lit["register"], lit["number"], lit["year"]), ("Jesse", "339", 1928))
        self.assertEqual(lit["author"], "Jesse, Wilhelm")

    def test_single_year_and_unparsed_literature(self):
        s = ps.parse_record(_record(productionDates={"value": {"dates": ["1392"]}},
                                    documentation={"value": ["Okänd referens"]}))
        self.assertEqual((s["year_first"], s["year_last"]), (1392, 1392))
        self.assertEqual(s["literature"], [{"as_printed": "Okänd referens"}])


class Seed(unittest.TestCase):
    def test_entry(self):
        e = bs.entry_for(ps.parse_record(_record()))
        self.assertEqual(e["id"], "shm-3395589")
        self.assertEqual(e["nominal"], "1 Witten")
        self.assertEqual(e["mint"], "Flensburg")
        self.assertEqual(e["issuing_entity"], "flensborg_medieval")
        self.assertEqual(e["catalog"], {"jesse": "339"})
        self.assertEqual(e["weight_rough_g"], [{"value": 1.38, "source": "shm"}])
        self.assertEqual(e["sources"][0]["ref"], "SHM 3395589 (acc. 6550, sub-no. 53)")

    def test_unknown_register_goes_to_others(self):
        e = bs.entry_for(ps.parse_record(_record(documentation={"value": [
            "Sveriges mynt, 1990, Ahlström 12 (Ahlström, B.)"]})))
        self.assertEqual(e["catalog"], {"others": ["Ahlström# 12"]})

    @unittest.skipUnless((bs.SHM_CACHE / "3395589.json").exists(),
                         "harvest cache (scripts/cache submodule) not attached")
    def test_live_cache(self):
        ids = {c["id"]: c for c in bs.collect()}
        self.assertEqual(ids["shm-3395588"]["weight_rough_g"][0]["value"], 1.28)
        self.assertEqual(ids["shm-3395589"]["weight_rough_g"][0]["value"], 1.38)
        side = json.loads((bs.SHM_CACHE / "3395589.json").read_text(encoding="utf-8"))
        self.assertEqual(side["find_place"][0][:15], "Plats: Ven, Tun")


if __name__ == "__main__":
    unittest.main()
