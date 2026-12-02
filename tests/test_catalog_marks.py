"""Curation marks on catalogue numbers (schema Coin.catalog_marks).

A «suspect» / «erroneous» number a source printed is shown muted with
«(*)» / «(!)» beside the class's numbers (`catalog_alts`) and takes part in
nothing else: `seed_merge.apply_catalog_marks` takes it out of the seed's
catalog, so it neither justifies nor refutes a merge. An «unverified» number
is the coin's attribution without a source printing it; it shows «(?)» until
another member of the class carries the same number unmarked (§4
verified-wins, applied to catalogue numbers).

Founding case (curator 2026-10-20): Numista 476697 / 476698 print «Galster
48» for the ½ Sølvgylden 1532 — Galster 48 is the whole Sølvgylden, Galster
49 the half.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))
sys.path.insert(0, str(PROJECT_ROOT / "scripts" / "maintenance"))

import merge_seeds_cross_source as merger  # noqa: E402
from lib import schema  # noqa: E402
from lib.compute import _apply_catalog_value_marks  # noqa: E402
from lib.render import catalog_query_tip  # noqa: E402
from lib.seed_merge import CURATED_FIELDS, apply_catalog_marks  # noqa: E402

REASON = {"de": "Grund.", "en": "Reason.", "uk": "Причина.", "da": "Grund."}
MARKS = [{"register": "galster", "value": "48", "kind": "suspect", "reason": dict(REASON)},
         {"register": "galster", "value": "49", "kind": "unverified"}]


def _half():
    e = {"id": "dk-numista-476697",
         "catalog": {"numista": "476697", "galster": "48"},
         "catalog_marks": [dict(m) for m in MARKS]}
    apply_catalog_marks(e)
    return e


class ApplyCatalogMarks(unittest.TestCase):
    def test_marked_number_leaves_the_catalog(self):
        self.assertEqual(_half()["catalog"], {"numista": "476697"})

    def test_list_form_keeps_the_other_numbers(self):
        e = {"catalog": {"galster": ["48", "50"], "galster_volume": "f1g"},
             "catalog_marks": [MARKS[0]]}
        apply_catalog_marks(e)
        self.assertEqual(e["catalog"], {"galster": "50", "galster_volume": "f1g"})

    def test_idempotent(self):
        e = _half()
        apply_catalog_marks(e)
        self.assertEqual(e["catalog"], {"numista": "476697"})

    def test_survives_reseed(self):
        self.assertIn("catalog_marks", CURATED_FIELDS)


class ClassSynthesis(unittest.TestCase):
    def test_alone_the_half_shows_48_star_and_49_query(self):
        out = {"catalog": {"numista": "476697"}}
        merger._apply_catalog_marks_to_class([_half()], out)
        self.assertEqual(out["catalog"]["galster"], "49")
        self.assertEqual(out["catalog_unverified"],
                         [{"register": "galster", "value": "49", "source": "numista"}])
        self.assertEqual(out["catalog_alts"],
                         [{"register": "galster", "value": "48", "source": "numista",
                           "kind": "suspect", "reason": REASON}])

    def test_galster_page_member_confirms_49(self):
        page = {"id": "dk-galster-f1g-49", "catalog": {"galster": "49"}}
        out = {"catalog": {"galster": "49", "numista": "476697"}}
        merger._apply_catalog_marks_to_class([page, _half()], out)
        self.assertNotIn("catalog_unverified", out)
        self.assertEqual(out["catalog"]["galster"], "49")
        self.assertEqual(len(out["catalog_alts"]), 1)

    def test_a_re_merged_class_does_not_confirm_its_own_query(self):
        prior = {"id": "unified-dk-numista-476697",
                 "catalog": {"galster": "49"},
                 "catalog_unverified": [{"register": "galster", "value": "49",
                                         "source": "numista"}]}
        out = {"catalog": {"galster": "49"}}
        merger._apply_catalog_marks_to_class([prior], out)
        self.assertEqual(len(out["catalog_unverified"]), 1)


def _open(text, *numbers, sid="shm-1"):
    """A seed whose museum prints `text` («Galster 20/23», «Galster 23?»)."""
    marks = [{"register": "galster", "value": n, "kind": "unverified", "as_printed": text,
              **({"options": list(numbers)} if len(numbers) > 1 else {})} for n in numbers]
    for m in marks:
        schema.CatalogMark.model_validate(m)
    return {"id": sid, "catalog": {}, "catalog_marks": marks}


class SourceLeavesNumberOpen(unittest.TestCase):
    """Curator 2026-12-02: once one of several numbers is confirmed, the others
    are not shown; a single doubted number that disagrees always is."""

    def classed(self, *members, catalog=None):
        out = {"catalog": dict(catalog or {})}
        merger._apply_catalog_marks_to_class(list(members), out)
        return out

    def shown(self, out):
        return [u["value"] for u in out.get("catalog_unverified") or []]

    def test_alone_all_are_shown(self):
        out = self.classed(_open("Galster 20/23", "20", "23"))
        self.assertEqual(out["catalog"]["galster"], ["20", "23"])
        self.assertEqual(out["catalog_unverified"][0],
                         {"register": "galster", "value": "20", "source": "shm",
                          "as_printed": "Galster 20/23", "options": ["20", "23"]})

    def test_one_confirmed_hides_the_others(self):
        for attested in ("20", "20B", "20A-C"):
            page = {"id": "dk-galster-x", "catalog": {"galster": attested}}
            out = self.classed(page, _open("Galster 20/23", "20", "23"),
                               catalog=page["catalog"])
            self.assertEqual(out, {"catalog": {"galster": attested}})

    def test_none_confirmed_all_stay(self):
        page = {"id": "dk-galster-x", "catalog": {"galster": "31"}}
        out = self.classed(page, _open("Galster 20/23", "20", "23"), catalog=page["catalog"])
        self.assertEqual(self.shown(out), ["20", "23"])

    def test_a_single_wrong_number_stays(self):
        page = {"id": "dk-galster-x", "catalog": {"galster": "20"}}
        out = self.classed(page, _open("Galster 23?", "23"),
                           _open("Galster 20/23", "20", "23", sid="shm-2"),
                           catalog=page["catalog"])
        self.assertEqual(self.shown(out), ["23"])
        self.assertEqual(out["catalog"]["galster"], ["20", "23"])
        self.assertNotIn("options", out["catalog_unverified"][0])

    def test_merging_classes_takes_the_settled_number_out(self):
        lone = {"id": "c-1", "label": "unified-shm-1",
                **self.classed(_open("Galster 20/23", "20", "23"))}
        page = {"id": "c-2", "catalog": {"galster": "20"}}
        out = self.classed(page, lone, catalog={"galster": ["20", "23"]})
        self.assertEqual(out, {"catalog": {"galster": "20"}})

    def test_open_numbers_do_not_match(self):
        lone = {"id": "c-1", **self.classed(_open("Galster 20/23", "20", "23"))}
        self.assertEqual(merger._catalog_refs(lone, "danish_realm", fresh=True), {})

    def test_tooltip_names_the_source_and_its_text(self):
        coin = schema.Coin.model_construct(id="c-1", catalog_alts=None, catalog_marks=None,
            catalog_unverified=[schema.CatalogUnverified(
                register="galster", value=v, source="shm", as_printed="Galster 20/23",
                options=["20", "23"]) for v in ("20", "23")])
        marks = _apply_catalog_value_marks(coin, [("Galster", ["20", "23"], None)])
        self.assertEqual(marks["Galster|23"], ("unverified", [("shm", "Galster 20/23")]))
        self.assertEqual(catalog_query_tip(marks["Galster|23"][1]),
                         "[b]SHM Stockholm[/b]\n[i]«Galster 20/23»[/i]")


class AuditCheck10(unittest.TestCase):
    def test_a_seed_without_marks_requires_nothing_of_its_catalog(self):
        # dd6917b regression: every catalogue number of an unmarked seed was
        # demanded in final as an «unverified» mark.
        from maintenance.audit_curation_marks import _marked_readings
        seed = {"id": "x", "catalog": {"dav": "3516A"}}
        self.assertEqual(list(_marked_readings(seed)), [])

    def test_final_carries_the_unverified_number_in_its_catalog(self):
        from maintenance.audit_curation_marks import _marked_readings
        fin = {"catalog": {"galster": "49"}}
        self.assertIn(("catalog.galster", "49", None, "unverified"),
                      set(_marked_readings(fin, final=True)))


class Render(unittest.TestCase):
    def test_groups_carry_both_marks(self):
        coin = schema.Coin.model_construct(
            catalog_alts=[schema.CatalogAlt(register="galster", value="48",
                                            source="numista", kind="suspect",
                                            reason=REASON)],
            catalog_unverified=[schema.CatalogUnverified(
                register="galster", value="49", source="numista")],
            catalog_marks=None)
        groups = [("Galster", ["49"], None), ("N", ["476697"], None)]
        marks = _apply_catalog_value_marks(coin, groups)
        self.assertEqual(groups[0][1], ["49", "48"])
        self.assertEqual(marks["Galster|48"][0], "suspect")
        self.assertEqual(marks["Galster|49"], ("unverified", None))

    def test_attested_number_hides_the_same_marked_number(self):
        # Hede 68: NGC carries KM 287 unmarked, Numista prints KM 287 on the
        # KM 292 variety (marked «(!)»); the page shows a plain 287.
        coin = schema.Coin.model_construct(
            catalog_alts=[schema.CatalogAlt(register="km", value="287",
                                            source="numista", kind="erroneous",
                                            reason=REASON)],
            catalog_unverified=None, catalog_marks=None)
        groups = [("KM", ["262", "287", "292"], None)]
        marks = _apply_catalog_value_marks(coin, groups)
        self.assertEqual(groups[0][1], ["262", "287", "292"])
        self.assertNotIn("KM|287", marks)

    def test_attested_under_a_qualified_km_and_ec_dav(self):
        # The class renders its KM list as «KM-DK#» and Davenport as
        # «EC II 3557»; Bruun's marks are km 292 and davenport 3557.
        coin = schema.Coin.model_construct(
            catalog_alts=[
                schema.CatalogAlt(register="km", value="292", source="bruun",
                                  kind="suspect", reason=REASON),
                schema.CatalogAlt(register="davenport", value="3557", source="bruun",
                                  kind="suspect", reason=REASON)],
            catalog_unverified=None, catalog_marks=None)
        groups = [("KM-DK", ["262", "292", "287"], None),
                  ("Dav", ["EC II 3553", "EC II 3557"], None)]
        marks = _apply_catalog_value_marks(coin, groups)
        self.assertEqual(marks, {})
        self.assertEqual([g[0] for g in groups], ["KM-DK", "Dav"])
        self.assertEqual(groups[1][1], ["EC II 3553", "EC II 3557"])

    def test_unattested_km_mark_joins_the_qualified_group(self):
        coin = schema.Coin.model_construct(
            catalog_alts=[schema.CatalogAlt(register="km", value="239", source="bruun",
                                            kind="erroneous", reason=REASON)],
            catalog_unverified=None, catalog_marks=None)
        groups = [("KM-DK", ["213", "A213"], None)]
        marks = _apply_catalog_value_marks(coin, groups)
        self.assertEqual(groups, [("KM-DK", ["213", "A213", "239"], None)])
        self.assertEqual(marks["KM-DK|239"][0], "erroneous")

    def test_a_query_number_does_not_hide_a_marked_one(self):
        coin = schema.Coin.model_construct(
            catalog_alts=[schema.CatalogAlt(register="galster", value="49",
                                            source="numista", kind="suspect",
                                            reason=REASON)],
            catalog_unverified=[schema.CatalogUnverified(
                register="galster", value="49", source="kmk")],
            catalog_marks=None)
        groups = [("Galster", ["49"], None)]
        marks = _apply_catalog_value_marks(coin, groups)
        self.assertEqual(marks["Galster|49"][0], "suspect")

    def test_schema_accepts_the_fields(self):
        schema.CatalogMark.model_validate(MARKS[0])
        schema.CatalogMark.model_validate(MARKS[1])
        with self.assertRaises(Exception):
            schema.CatalogMark.model_validate({"register": "galster", "value": "48",
                                               "kind": "template"})


if __name__ == "__main__":
    unittest.main()


class VolumeKeyedKmMark(unittest.TestCase):
    """A KM number filed under its Krause volume ({glu: '80'}) is taken out
    by a mark on register «km» (2026-11-22: NumisMaster 92999 / NGC 1051972
    print «KM# 80» for the Glückstadt 4 Mark Danske laurel type, Hede 125C,
    whose KM 80.1 / 80.2 are the 2 Mark)."""

    def _mark(self, km):
        e = {"id": "x", "catalog": {"km": km, "dav": "3680"},
             "catalog_marks": [{"register": "km", "value": "80", "kind": "erroneous",
                                "reason": dict(REASON)}]}
        apply_catalog_marks(e)
        return e["catalog"]

    def test_sole_volume_number_removes_km(self):
        self.assertEqual(self._mark({"glu": "80"}), {"dav": "3680"})

    def test_other_numbers_and_volumes_stay(self):
        self.assertEqual(self._mark({"glu": ["80", "83"], "sh": "114"}),
                         {"km": {"glu": "83", "sh": "114"}, "dav": "3680"})
