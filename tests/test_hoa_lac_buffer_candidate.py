import json
import unittest
from pathlib import Path

from shapely.geometry import shape

from scripts import assess_hoa_lac_buffer as assess

ROOT = Path(__file__).resolve().parents[1]
CANDIDATE = ROOT / "data/boundary/hoa-lac-buffer-candidate.geojson"
STUDY_AREA = ROOT / "data/boundary/hoa-lac-study-area.geojson"
REPORT = ROOT / "docs/reports/hoa-lac-buffer-assessment.md"
KEEP_GATE3 = {"1569609412", "1569001130", "1569001131", "1569960910"}
KEEP_GATE4 = {"640496776", "1570306256", "1570281036", "1570311895", "1570311896", "1551903470"}


class CorridorReviewSelectionTests(unittest.TestCase):
    def test_selection_keeps_exactly_ten_keep_ids_and_excludes_46_review(self):
        keep = KEEP_GATE3 | KEEP_GATE4
        corridor = sorted(keep | set(assess.REVIEWED_REVIEW_WAY_IDS), key=int)
        groups, review = assess.select_reviewed_corridors(corridor)
        self.assertEqual(set(groups["gate3"]), KEEP_GATE3)
        self.assertEqual(set(groups["gate4"]), KEEP_GATE4)
        self.assertEqual(set(sum(groups.values(), [])), keep)
        self.assertEqual(len(review), 46)
        self.assertEqual(set(review), set(assess.REVIEWED_REVIEW_WAY_IDS))
        self.assertFalse(set(review) & keep)

    def test_selection_rejects_missing_or_unreviewed_way(self):
        keep = KEEP_GATE3 | KEEP_GATE4
        corridor = set(keep | set(assess.REVIEWED_REVIEW_WAY_IDS))
        with self.assertRaises(ValueError):
            assess.select_reviewed_corridors(corridor - {"1569609412"})
        with self.assertRaises(ValueError):
            assess.select_reviewed_corridors(corridor - {assess.REVIEWED_REVIEW_WAY_IDS[0]})
        with self.assertRaises(ValueError):
            assess.select_reviewed_corridors(corridor | {"999999999"})


class BufferCandidateArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(CANDIDATE.read_text(encoding="utf-8"))
        cls.study = json.loads(STUDY_AREA.read_text(encoding="utf-8"))

    def test_core_matches_study_area_exactly(self):
        self.assertEqual(self.data["features"][0]["id"], "core:vnu-study-area")
        self.assertEqual(
            self.data["features"][0]["geometry"],
            self.study["features"][0]["geometry"],
        )
        self.assertFalse(self.data["properties"]["core_modified"])

    def test_only_ten_keep_ids_are_buffered_and_46_review_excluded(self):
        keep = KEEP_GATE3 | KEEP_GATE4
        review = set(assess.REVIEWED_REVIEW_WAY_IDS)
        props = self.data["properties"]
        self.assertEqual(props["status"], "provisional_not_for_final_use")
        self.assertEqual(set(props["keep_way_ids"]), keep)
        self.assertEqual(props["keep_way_count"], 10)
        self.assertEqual(set(props["excluded_review_way_ids"]), review)
        self.assertEqual(props["excluded_review_way_count"], 46)
        self.assertEqual(props["excluded_review_status"], "REVIEW")
        self.assertFalse(props["final_boundary_created"])

        features = {f["id"]: f for f in self.data["features"]}
        self.assertEqual(
            set(features),
            {
                "core:vnu-study-area",
                "buffer:candidate-corridors-gate3",
                "buffer:candidate-corridors-gate4",
            },
        )
        gate3 = features["buffer:candidate-corridors-gate3"]
        gate4 = features["buffer:candidate-corridors-gate4"]
        self.assertEqual(set(gate3["properties"]["corridor_way_ids"]), KEEP_GATE3)
        self.assertEqual(set(gate4["properties"]["corridor_way_ids"]), KEEP_GATE4)
        used = set(gate3["properties"]["corridor_way_ids"]) | set(gate4["properties"]["corridor_way_ids"])
        self.assertEqual(used, keep)
        self.assertFalse(used & review)
        for feature in (gate3, gate4):
            self.assertEqual(feature["properties"]["status"], "provisional_not_for_final_use")
            self.assertFalse(feature["properties"]["core_overlap"])
            self.assertFalse(feature["properties"]["access_rights_inferred"])

    def test_geometry_valid_nonempty_and_does_not_overlap_core(self):
        core = shape(self.data["features"][0]["geometry"])
        self.assertTrue(core.is_valid)
        for feature in self.data["features"][1:]:
            geometry = shape(feature["geometry"])
            self.assertTrue(geometry.is_valid, feature["id"])
            self.assertFalse(geometry.is_empty, feature["id"])
            self.assertFalse(geometry.overlaps(core), feature["id"])
            self.assertEqual(geometry.intersection(core).area, 0.0, feature["id"])
            self.assertEqual(feature["properties"]["geometry_components"], len(geometry.geoms))
            self.assertGreater(feature["properties"]["area_ha_utm48n"], 0)

    def test_width_is_only_a_provisional_parameter(self):
        props = self.data["properties"]
        self.assertNotIn("corridor_half_width_m", props)
        param = props["provisional_parameter"]
        self.assertEqual(param["name"], "corridor_half_width_m")
        self.assertEqual(param["value"], 15.0)
        self.assertEqual(param["status"], "provisional_parameter")
        for feature in self.data["features"][1:]:
            self.assertEqual(feature["properties"]["provisional_parameter"], param)
            self.assertIn("hoa-lac-bbox-extract.osm.pbf", feature["properties"]["source"])

    def test_report_records_keep_review_groups_and_provisional_status(self):
        text = REPORT.read_text(encoding="utf-8")
        self.assertIn("provisional_not_for_final_use", text)
        for way_id in KEEP_GATE3 | KEEP_GATE4:
            self.assertIn(way_id, text)
        self.assertIn("Cổng 3", text)
        self.assertIn("Cổng 4", text)
        self.assertIn("46 way REVIEW", text)


if __name__ == "__main__":
    unittest.main()
