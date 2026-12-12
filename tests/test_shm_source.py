"""SHM (samlingar.shm.se) — record → sidecar → seed entry (2026-12-01).

The parser reads the record's own strings («Vikt 1.38 g», «1359 – 1378»,
«Der wendische Münzverein, 1928, Jesse 339 (Jesse, Wilhelm)»); the builder
turns a locator into the typed register, the production place into the mint
and, with the first year, into the entity (Flensburg before 1448 →
flensborg_medieval). The forms the two first records do not have — «(Cirka)»,
several places or issuers, «20/23», «G:31», «Jfr.» (2026-12-02, read from the
records of the candidates list) — are tested on a synthetic record with the
record's own strings; the last test reads the live cache.
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "maintenance"))

import parse_shm as ps  # noqa: E402
import build_shm_seed as bs  # noqa: E402
import absorb_seeds_into_final_v2 as absorb  # noqa: E402
import merge_seeds_cross_source as merge  # noqa: E402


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


_GALSTER = ("Unionstidens udmøntninger. Danmark og Norge 1397-1540. "
            "Sverige 1363-1521, 1972, {} (Galster, Georg)")


class Locator(unittest.TestCase):
    def check(self, printed, number=None, open_number=None, register="Galster"):
        lit = ps.parse_literature(_GALSTER.format(printed))
        self.assertEqual((lit.get("register"), lit.get("number"), lit.get("open_number")),
                         (register, number, open_number), printed)

    def test_one_number(self):
        for printed in ("Galster 31", "Galster  31", "Galster 31 ", "G:31", "Glaster 31"):
            self.check(printed, "31")
        self.check("Galster 23c", "23c")
        for printed in ("Galster 23c-d", "Galster 23a-d", "Galster 23c/d"):
            self.check(printed, "23")
        self.check("Galster 42/ jfr. Ahlström 1976: s. 32", "42")

    def test_open_number_is_no_number(self):
        for printed in ("20/23", "31/34/36", "5?", "20/23?", "155, 157-160",
                        '19B? treklöver "...S  N")("...MALM..."'):
            self.check(f"Galster {printed}", open_number=printed)

    def test_comparison_is_no_reference(self):
        self.check("Jfr. Galster 37B", register=None)

    def test_work_without_locator(self):
        line = ("Unionstidens udmøntninger. Danmark og Norge 1397-1540. "
                "Sverige 1363-1521, 1972 (Galster, Georg)")
        self.assertEqual(ps.parse_literature(line), {"as_printed": line})


def _places(*names):
    return {"value": [{"value": n} for n in names]}


def _creators(*pairs):
    return {"value": [{"value": n, **({"category": r} if r else {})} for n, r in pairs]}


class SeedForms(unittest.TestCase):
    def entry(self, **fields):
        return bs.entry_for(ps.parse_record(_record(**fields)))

    def test_circa_years(self):
        for printed in ("1448 (Cirka) – 1481 (Cirka)", "1448 (cirka) – 1481"):
            e = self.entry(productionDates={"value": {"dates": [printed]}})
            self.assertEqual((e["year_first"], e["year_last"], e["year_verified"]),
                             (1448, 1481, False))
            self.assertEqual(e["uncertainty"]["year"], [
                {"kind": "hedged", "how": "circa", "source": "shm",
                 "as_printed": printed, "value": "1448-1481"}])
        for printed, how in (("1481 (Cika) – 1513 (Cirka)", "circa"),
                             ("1440 (?) – 1448 (?)", "query")):
            e = self.entry(productionDates={"value": {"dates": [printed]}})
            self.assertFalse(e["year_verified"])
            self.assertEqual(e["uncertainty"]["year"][0]["how"], how)
        self.assertNotIn("year_verified", self.entry())
        e = self.entry(productionDates={"value": {"dates": ["1448 (januari) – 1448 (september)"]}})
        self.assertEqual((e["year_label"], e.get("year_verified")), ("1448", None))

    def test_issuer_mint_and_number(self):
        e = self.entry(productionPlaces=_places("Danmark", "Köpenhamn"),
                       productionDates={"value": {"dates": ["1512"]}},
                       creators=_creators(("Hans (Johan II)", "Myntherre")),
                       documentation={"value": [_GALSTER.format("Galster 32")]})
        self.assertEqual((e["ruler"], e["mint"], e["issuing_entity"], e["catalog"]),
                         ("Hans", "Kopenhagen", "danish_realm", {"galster": "32"}))

    def test_alternatives(self):
        e = self.entry(productionPlaces=_places("Danmark", "Lund (Skåne)", "Malmö"),
                       productionDates={"value": {"dates": ["1440 – 1481"]}},
                       creators=_creators(("Kristofer av Bayern", "Myntherre"),
                                          ("Kristian I", None)),
                       documentation={"value": [_GALSTER.format("Galster 20/23")]})
        self.assertEqual((e["ruler"], e["mint"], e["mint_verified"], e["catalog"]),
                         (None, ["Lund", "Malmø"], False, {}))
        self.assertEqual(e["uncertainty"]["ruler"][0]["value"], "Christoffer III, Christian I")
        self.assertEqual(e["uncertainty"]["mint"][0]["as_printed"],
                         "Danmark, Lund (Skåne), Malmö")
        self.assertIn("cites «Galster 20/23»", e["sources"][0]["ref"])
        self.assertEqual(e["catalog_marks"], [
            {"register": "galster", "value": n, "kind": "unverified",
             "as_printed": "Galster 20/23", "options": ["20", "23"]} for n in ("20", "23")])

    def test_open_numbers(self):
        for printed, want in (("20/23?", ["20", "23"]), ("5?", ["5"]),
                              ("155, 157-160", ["155", "157", "158", "159", "160"]),
                              ('19B? treklöver "...S  N")', ["19B"])):
            self.assertEqual(bs._open_numbers(printed), want)
        e = self.entry(documentation={"value": [_GALSTER.format("Galster 5?")]})
        self.assertEqual(e["catalog_marks"], [{"register": "galster", "value": "5",
                         "kind": "unverified", "as_printed": "Galster 5?"}])

    def test_old_dating_is_marked(self):
        def coin(number, dating):
            return self.entry(productionPlaces=_places("Danmark", "Malmö"),
                              productionDates={"value": {"dates": [dating]}},
                              creators=_creators(("Riksrådet i Danmark", "Myntherre")),
                              documentation={"value": [_GALSTER.format(f"Galster {number}")]})
        e = coin(22, "1448")
        self.assertEqual((e["year_mark"]["kind"], e["year_mark"]["value"]), ("erroneous", "1448"))
        self.assertEqual(set(e["year_mark"]["reason"]), {"de", "en", "uk", "da"})
        self.assertNotIn("year_first", e)
        self.assertEqual(coin(22, "1481 – 1483")["year_label"], "1481-1483")
        self.assertEqual(coin(21, "1448")["year_label"], "1448")

    def test_mintmaster(self):
        e = self.entry(creators=_creators(("Kristian II av Danmark", "Myntherre"),
                                          ("Blicher, Dines", "Myntmästare")))
        self.assertEqual((e["ruler"], e["mintmaster"]), ("Christian II", "Dines Blicher"))

    def test_country_without_town(self):
        e = self.entry(productionPlaces=_places("Danmark"))
        self.assertEqual((e["mint"], e["mint_verified"], e["issuing_entity"]),
                         (None, False, "danish_realm"))
        self.assertEqual(self.entry(productionPlaces=_places("Danmark", "Norge"))
                         ["issuing_entity"], "danish_norway")
        self.assertIsNone(self.entry(productionPlaces=_places())["issuing_entity"])

    def test_nominals(self):
        for raw, want in (("rhensk gyllen", "Rhinsk Gylden"), ("hvid", "Hvid"),
                          ("1 kopparsterling", "1 Kobbersterling"),
                          ("1/2 skilling", "1 Søsling"), ("1/2 hvid", "1/2 Hvid")):
            self.assertEqual(bs._nominal([raw]), want)
        erik = _creators(("Erik av Pommern", "Myntherre"))
        nine = {"value": ["9 penning"]}
        self.assertEqual(self.entry(nominalValues=nine, creators=erik)["nominal"], "1 Gros")
        self.assertEqual(self.entry(nominalValues=nine)["nominal"], "9 Penning")

    def test_silver_copper_sterling_is_unverified(self):
        e = self.entry(nominalValues={"value": ["kopparsterling"]})
        self.assertEqual((e["metal"], e["metal_verified"]), ("silver", False))

    def test_impossible_weight_is_marked(self):
        e = self.entry(nominalValues={"value": ["hvid"]}, dimensions={"value": ["Vikt 368 g"]})
        self.assertEqual(set(e["weight_rough_g"][0]["erroneous"]), {"de", "en", "uk", "da"})
        self.assertFalse(e["weight_rough_verified"])
        e = self.entry(nominalValues={"value": ["hvid"]}, dimensions={"value": ["Vikt 0.8 g"]})
        self.assertNotIn("erroneous", e["weight_rough_g"][0])

    def test_suspect_weight(self):
        side = {**ps.parse_record(_record()), "object_number": "3415368", "weight_g": 1.43}
        self.assertEqual(set(bs.entry_for(side)["weight_rough_g"][0]["suspect"]),
                         {"de", "en", "uk", "da"})

    def test_fragment_weight(self):
        def of(descriptions=None, names=("Mynt",)):
            rec = _record(objectNames={"value": [{"value": n} for n in names]})
            rec["descriptions"] = descriptions
            side = ps.parse_record(rec)
            return side.get("fragment_raw"), bs.entry_for(side)["weight_rough_g"][0].get("fragment")
        for d, raw in ((["fragment"], "fragment"),
                       (["Fragment. Krona inom strålring "], "Fragment"),
                       (["fragmenterad, fragment"], "fragment"),
                       (["fragmenterad"], "fragmenterad")):
            got, why = of(d)
            self.assertEqual(got, raw)
            self.assertEqual(set(why), {"de", "en", "uk", "da"})
            self.assertIn(f"«{raw}»", why["uk"])
        got, why = of(names=("Mynt", "Obestämt myntfragment"))
        self.assertEqual(got, "Obestämt myntfragment")
        self.assertIn("overs.", why["da"])
        # a coin in pieces is not said to be a fragment
        for d in (None, ["6 fragment"], ["kantskada"]):
            self.assertEqual(of(d), (None, None))

    def test_cabinet_number(self):
        e = self.entry(objectNumber={"value": "302226_KMK"}, documentation=None)
        self.assertEqual((e["id"], e["catalog"]), ("shm-302226-kmk", {}))

    def test_several_pieces_have_no_weight(self):
        self.assertIsNone(self.entry(numberOfParts={"value": "3"})["weight_rough_g"])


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

    def test_image_is_recorded(self):
        self.assertFalse(bs.entry_for(ps.parse_record(_record()))["sources"][0]["image"])
        rec = _record()
        rec["images"] = [{"url": "https://x/1.jpg"}]
        side = ps.parse_record(rec)
        self.assertTrue(side["has_image"])
        self.assertTrue(bs.entry_for(side)["sources"][0]["image"])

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


def _coin(cid, ruler="Hans", years=(1481, 1513), mint="Malmø", **kw):
    return {"id": cid, "nominal": "1 Hvid", "metal": "silver", "metal_verified": True,
            "ruler": ruler, "mint": mint, "mint_verified": True,
            "year_first": years[0], "year_last": years[1],
            "year_label": f"{years[0]}-{years[1]}", "year_ranges": [list(years)], **kw}


class MergeRules(unittest.TestCase):
    def test_shm_fills_gaps_only(self):
        other = _coin("kmk-1", years=(1502, 1513))
        shm = _coin("shm-1", mint="Aalborg")
        out = merge._shm_yields([other, shm])
        self.assertEqual(out[0], other)
        self.assertNotIn("year_first", out[1])
        self.assertIsNone(out[1]["mint"])
        self.assertEqual(shm["year_first"], 1481, "the seed itself stays whole")

    def test_shm_alone_keeps_its_data(self):
        ms = [_coin("shm-1"), _coin("shm-2")]
        self.assertIs(merge._shm_yields(ms), ms)
        undated = {"id": "kmk-1", "nominal": "1 Hvid"}
        self.assertIs(merge._shm_yields([undated, ms[0]])[1], ms[0])

    def test_marked_mint_stays(self):
        shm = _coin("shm-1", mint="Flensburg", mint_mark={"kind": "suspect"})
        self.assertEqual(merge._shm_yields([_coin("kmk-1"), shm])[1]["mint"], "Flensburg")

    def test_issuer_doubt_yields_to_a_named_issuer(self):
        """Galster 20/23: the museum names two kings; once the coin sits in a
        class whose sources name one, the doubt is settled."""
        doubt = {"ruler": [{"kind": "hedged", "source": "shm"}]}
        shm = _coin("shm-1", ruler=None, uncertainty=doubt)
        named = _coin("kmk-1", ruler="Christoffer III")
        self.assertNotIn("uncertainty", merge._shm_yields([named, shm])[1])
        self.assertEqual(shm["uncertainty"], doubt, "the seed itself stays whole")
        self.assertEqual(
            merge._shm_yields([_coin("kmk-1", ruler=None), shm])[1]["uncertainty"], doubt)

    def test_silver_does_not_confirm_billon(self):
        billon = {**_coin("kmk-1"), "metal": "billon", "metal_verified": False}
        self.assertFalse(merge._shm_yields([billon, _coin("shm-1")])[1]["metal_verified"])
        self.assertTrue(merge._shm_yields([_coin("kmk-1"), _coin("shm-1")])[1]["metal_verified"])

    def test_no_match_without_a_shared_number(self):
        def decide(a, b):
            return merge.match_pair(a, b, "danish_realm")["decision"]
        g = {"galster": "34"}
        self.assertNotEqual(decide(_coin("kmk-1"), _coin("shm-1")), "confident")
        self.assertNotEqual(decide(_coin("kmk-1"), _coin("shm-1", catalog=g)), "confident")
        self.assertEqual(decide(_coin("kmk-1", catalog=g), _coin("shm-1", catalog=g)),
                         "confident")


class FragmentReadings(unittest.TestCase):
    """A fragment and a whole coin can weigh the same; only the fragment is (f)."""

    @staticmethod
    def seed(cid, *readings):
        return {"id": cid, "weight_rough_g": [dict(r, source="shm") for r in readings]}

    def test_equal_weights_stay_two_readings(self):
        whole, frag = {"value": 0.28}, {"value": 0.28, "fragment": {"de": "x"}}
        for order in ((whole, frag, frag), (frag, whole, whole)):
            got = merge._collect_field_list(
                [self.seed(f"shm-{i}", r) for i, r in enumerate(order)], "weight_rough_g")
            self.assertEqual([bool(e.get("fragment")) for e in got], [False, True])

    def test_a_disbelief_still_wins(self):
        got = merge._collect_field_list(
            [self.seed("shm-1", {"value": 7.0}),
             self.seed("shm-2", {"value": 7.0, "erroneous": {"de": "x"}})], "weight_rough_g")
        self.assertEqual(len(got), 1)
        self.assertTrue(got[0]["erroneous"])


class SurplusCitations(unittest.TestCase):
    """Hundreds of hoard coins of one type: the page shows the citations of the
    weights it shows, a photographed specimen first; nothing is deleted."""

    def run_on(self, specimens, weights, other=True):
        srcs = [{"type": "museum", "ref": f"SHM {i}", "image": img,
                 "url": f"https://samlingar.shm.se/object/U{i}"}
                for i, (_, img) in enumerate(specimens)]
        coin = {"sources": srcs + ([{"url": "https://x/1", "type": "web"}] if other else []),
                "weight_rough_g": [{"value": w, "source": "shm"} for w in weights]}
        table = {f"u{i}": w for i, (w, _) in enumerate(specimens) if w is not None}
        with mock.patch.object(absorb, "_shm_weights", lambda: table):
            for _ in range(2):          # a second run changes nothing
                absorb._suppress_shm_overcollection(coin)
        return ([i for i, s in enumerate(srcs) if s.get("display") is not False],
                [w["value"] for w in coin["weight_rough_g"] if w.get("display") is not False])

    def test_one_photographed_citation_per_weight_shown(self):
        spec = [(1.0, False), (1.0, True), (1.1, True), (1.2, True), (1.3, True), (1.4, False)]
        self.assertEqual(self.run_on(spec, [1.0, 1.2, 1.4]), ([1, 3, 5], [1.0, 1.2, 1.4]))

    def test_unthinned_list_is_cut_to_three(self):
        spec = [(w, True) for w in (1.0, 1.1, 1.2, 1.3, 1.4)]
        self.assertEqual(self.run_on(spec, [w for w, _ in spec]), ([0, 2, 4], [1.0, 1.2, 1.4]))

    def test_fragments_are_their_own_bucket(self):
        frags = [0.1, 0.12, 0.14, 0.16, 0.3]
        wholes = [0.3, 0.4]
        srcs = [{"type": "museum", "ref": f"SHM {i}", "image": True,
                 "url": f"https://samlingar.shm.se/object/U{i}"} for i in range(7)]
        coin = {"sources": srcs, "weight_rough_g": [
            *({"value": w, "source": "shm", "fragment": {"de": "x"}} for w in frags),
            *({"value": w, "source": "shm"} for w in wholes)]}
        index = {f"u{i}": {"weight_g": w, **({"fragment": True} if i < 5 else {})}
                 for i, w in enumerate(frags + wholes)}
        with mock.patch.object(absorb, "_shm_index", lambda: index):
            absorb._suppress_shm_overcollection(coin)
        self.assertEqual([(w["value"], "fragment" in w) for w in coin["weight_rough_g"]
                          if w.get("display") is not False],
                         [(0.1, True), (0.14, True), (0.3, True), (0.3, False), (0.4, False)])
        self.assertEqual([i for i, s in enumerate(srcs) if s.get("display") is not False],
                         [0, 2, 4, 5, 6])

    def test_without_weight(self):
        self.assertEqual(self.run_on([(None, True)] * 5, [])[0], [0, 1, 2])
        self.assertEqual(self.run_on([(None, False)] * 2, [])[0], [])
        self.assertEqual(self.run_on([(None, False)] * 2, [], other=False)[0], [0])


if __name__ == "__main__":
    unittest.main()
