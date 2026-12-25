import csv
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "audit_graph_snapshot_consistency.py"
FILES = (
    "data/boundary/hoa-lac-study-area.geojson",
    "data/derived/roads-inventory.csv",
    "data/derived/access-decisions.csv",
    "data/derived/barriers-inventory.csv",
    "data/processed/hoa-lac-valid.geojson",
    "data/derived/map-layers/roads.geojson",
    "data/derived/map-layers/barriers.geojson",
    "data/derived/map-layers/manifest.json",
    "data/processed/graphs/manifest.json",
    "data/manifests/osm-hoa-lac-snapshot.json",
    "data/manifests/osm-hoa-lac-bbox-extract.json",
    "data/manifests/vnu-campus-map-kml.json",
)


class GraphSnapshotConsistencyAuditTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        for rel in FILES:
            target = self.base / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / rel, target)

    def tearDown(self):
        self._tmp.cleanup()

    def run_audit(self, output_name="audit"):
        out_json = self.base / f"{output_name}.json"
        out_md = self.base / f"{output_name}.md"
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--base-dir",
                str(self.base),
                "--output-json",
                str(out_json),
                "--output-md",
                str(out_md),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(out_json.read_text(encoding="utf-8")), out_json.read_bytes(), out_md.read_bytes()

    @staticmethod
    def check_by_id(report, check_id):
        for item in report["checks"]:
            if item["id"] == check_id:
                return item
        raise AssertionError(f"check not found: {check_id}")

    def load_json(self, rel):
        return json.loads((self.base / rel).read_text(encoding="utf-8"))

    def write_json(self, rel, data):
        (self.base / rel).write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
        )

    def read_csv(self, rel):
        with (self.base / rel).open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            return list(reader), list(reader.fieldnames or [])

    def write_csv(self, rel, rows, fields):
        with (self.base / rel).open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)

    def test_baseline_checksums_and_not_checked_raw(self):
        report, _, _ = self.run_audit()
        self.assertEqual(self.check_by_id(report, "boundary_sha_snapshot_manifest")["status"], "PASS")
        self.assertEqual(self.check_by_id(report, "boundary_sha_kml_manifest")["status"], "PASS")
        self.assertEqual(self.check_by_id(report, "inventory_sha_graph_manifest")["status"], "PASS")
        self.assertEqual(self.check_by_id(report, "inventory_sha_map_manifest")["status"], "PASS")
        self.assertEqual(self.check_by_id(report, "valid_sha_map_manifest")["status"], "PASS")
        self.assertEqual(self.check_by_id(report, "roads_output_sha_map_manifest")["status"], "PASS")
        self.assertEqual(self.check_by_id(report, "barriers_output_sha_map_manifest")["status"], "PASS")
        self.assertEqual(self.check_by_id(report, "raw_xml_sha256")["status"], "NOT_CHECKED")
        self.assertEqual(self.check_by_id(report, "raw_pbf_source_sha256")["status"], "NOT_CHECKED")
        self.assertEqual(self.check_by_id(report, "raw_pbf_extract_sha256")["status"], "NOT_CHECKED")
        self.assertEqual(report["overall"]["status"], "NOT_CHECKED")
        self.assertNotEqual(report["overall"]["status"], "PASS")

    def test_wrong_checksum_fails(self):
        boundary = self.base / "data/boundary/hoa-lac-study-area.geojson"
        boundary.write_bytes(boundary.read_bytes() + b"\n")
        report, _, _ = self.run_audit()
        self.assertEqual(self.check_by_id(report, "boundary_sha_snapshot_manifest")["status"], "FAIL")
        self.assertEqual(self.check_by_id(report, "boundary_sha_kml_manifest")["status"], "FAIL")
        self.assertEqual(report["overall"]["status"], "FAIL")

    def test_wrong_manifest_checksum_fails(self):
        graph_rel = "data/processed/graphs/manifest.json"
        graph = self.load_json(graph_rel)
        graph["source"]["inventory_sha256"] = "0" * 64
        self.write_json(graph_rel, graph)
        report, _, _ = self.run_audit()
        item = self.check_by_id(report, "inventory_sha_graph_manifest")
        self.assertEqual(item["status"], "FAIL")
        self.assertIn("mismatch", item["message"].lower())

    def test_missing_file_is_reported(self):
        (self.base / "data/derived/roads-inventory.csv").unlink()
        report, _, _ = self.run_audit()
        item = self.check_by_id(report, "inventory_sha_graph_manifest")
        self.assertEqual(item["status"], "FAIL")
        self.assertIn("missing", item["message"].lower())
        self.assertEqual(self.check_by_id(report, "required_inputs_present")["status"], "FAIL")
        self.assertEqual(report["overall"]["status"], "FAIL")

    def test_manifest_bad_path_fails(self):
        manifest_rel = "data/derived/map-layers/manifest.json"
        manifest = self.load_json(manifest_rel)
        manifest["outputs"]["roads"]["path"] = "missing-roads.geojson"
        self.write_json(manifest_rel, manifest)
        report, _, _ = self.run_audit()
        item = self.check_by_id(report, "manifest_reference_paths")
        self.assertEqual(item["status"], "FAIL")
        self.assertTrue(any("outputs.roads.path" in err for err in item["details"]["errors"]))

    def test_id_mismatch_fails(self):
        valid_rel = "data/processed/hoa-lac-valid.geojson"
        valid = self.load_json(valid_rel)
        valid["features"].pop(0)
        self.write_json(valid_rel, valid)
        report, _, _ = self.run_audit()
        self.assertEqual(
            self.check_by_id(report, "valid_geojson_way_ids_and_features")["status"], "FAIL"
        )
        self.assertEqual(self.check_by_id(report, "inventory_valid_overlap")["status"], "FAIL")
        self.assertEqual(report["overall"]["status"], "FAIL")

    def test_part_id_null_or_invalid_fails_without_crash(self):
        valid_rel = "data/processed/hoa-lac-valid.geojson"
        original = (self.base / valid_rel).read_text(encoding="utf-8")
        for value, label in ((None, "null"), ("not-an-int", "string"), (-1, "negative")):
            with self.subTest(part_id=value):
                valid = json.loads(original)
                valid["features"][0]["properties"]["part_id"] = value
                self.write_json(valid_rel, valid)
                report, _, _ = self.run_audit(f"part-{label}")
                item = self.check_by_id(report, "valid_geojson_way_ids_and_features")
                self.assertEqual(item["status"], "FAIL")
                self.assertTrue(
                    any("part_id" in error for error in item["details"]["malformed_errors"])
                )
                self.assertEqual(
                    self.check_by_id(report, "split_and_multizone_features")["status"], "FAIL"
                )
                self.assertEqual(report["overall"]["status"], "FAIL")
                (self.base / valid_rel).write_text(original, encoding="utf-8", newline="\n")

    def test_malformed_access_structure_fails_without_crash(self):
        roads_rel = "data/derived/map-layers/roads.geojson"
        roads = self.load_json(roads_rel)
        buffer_feature = next(
            f
            for f in roads["features"]
            if f["properties"]["access_record_status"] == "no_decision"
        )
        buffer_feature["properties"]["access"] = "not-an-object"
        joined_feature = next(
            f
            for f in roads["features"]
            if f["properties"]["access_record_status"] == "records_joined"
        )
        joined_feature["properties"]["access"]["foot"] = "not-an-object"
        joined_feature["properties"]["access"]["motorcycle"] = {"forward": "not-an-object"}
        joined_feature["properties"]["access"]["motorcar"] = {"forward": {}, "backward": []}
        self.write_json(roads_rel, roads)
        report, _, _ = self.run_audit()
        buffer_item = self.check_by_id(report, "buffer_only_no_decision_distinction")
        self.assertEqual(buffer_item["status"], "FAIL")
        self.assertIn("access has type str", " ".join(buffer_item["details"]["errors"]))
        propagation_item = self.check_by_id(report, "map_roads_access_propagation")
        self.assertEqual(propagation_item["status"], "FAIL")
        errors = " ".join(propagation_item["details"]["errors"])
        self.assertIn("access['foot'] has type str", errors)
        self.assertIn("access['motorcycle']['forward'] has type str", errors)
        self.assertIn("access['motorcar']['backward'] has type list", errors)
        self.assertEqual(report["overall"]["status"], "FAIL")

    def test_graph_scope_is_explicitly_inferred_not_binary_verified(self):
        report, _, _ = self.run_audit()
        item = self.check_by_id(report, "graph_scope_expected_from_manifest")
        self.assertEqual(item["status"], "PASS")
        self.assertEqual(
            item["details"]["verification_method"],
            "inferred_from_manifest_inventory_minus_dropped_source_ways",
        )
        self.assertFalse(item["details"]["binary_hrag_decoded"])
        self.assertFalse(item["details"]["direct_artifact_verification"])
        self.assertIn("chưa đọc/xác minh trực tiếp", item["message"])
        verification = report["scope"]["graph_scope_verification"]
        self.assertFalse(verification["binary_hrag_decoded"])
        self.assertFalse(verification["direct_artifact_verification"])
        lineage_scope = report["lineage"]["scope_differences"]
        self.assertFalse(lineage_scope["graph_binary_hrag_decoded"])

    def test_raw_source_modes_distinguish_clean_checkout_and_local_files(self):
        clean_report, _, _ = self.run_audit("clean")
        self.assertEqual(clean_report["raw_sources"]["mode"], "clean_checkout_raw_not_available")
        self.assertEqual(clean_report["raw_sources"]["raw_checks_not_checked"], 3)
        self.assertEqual(len(clean_report["raw_sources"]["missing_files"]), 3)
        self.assertEqual(clean_report["overall"]["status"], "NOT_CHECKED")

        xml_rel = "data/raw/osm-hoa-lac-osm-api-map.xml"
        pbf_in_rel = "data/raw/vietnam-261214.osm.pbf"
        pbf_ext_rel = "data/processed/osm/hoa-lac-bbox-extract.osm.pbf"
        raw_contents = {
            xml_rel: b"<osm version=\"0.6\"/>",
            pbf_in_rel: b"dummy-pbf-source",
            pbf_ext_rel: b"dummy-pbf-extract",
        }
        for rel, content in raw_contents.items():
            target = self.base / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        snapshot_rel = "data/manifests/osm-hoa-lac-snapshot.json"
        snapshot = self.load_json(snapshot_rel)
        snapshot["sha256"] = hashlib.sha256(raw_contents[xml_rel]).hexdigest()
        self.write_json(snapshot_rel, snapshot)
        bbox_rel = "data/manifests/osm-hoa-lac-bbox-extract.json"
        bbox = self.load_json(bbox_rel)
        bbox["input"]["sha256"] = hashlib.sha256(raw_contents[pbf_in_rel]).hexdigest()
        bbox["output"]["sha256"] = hashlib.sha256(raw_contents[pbf_ext_rel]).hexdigest()
        self.write_json(bbox_rel, bbox)

        local_report, _, _ = self.run_audit("local")
        self.assertEqual(local_report["raw_sources"]["mode"], "local_raw_files_available")
        self.assertEqual(local_report["raw_sources"]["raw_checks_not_checked"], 0)
        self.assertEqual(local_report["raw_sources"]["raw_checks_passed_or_failed"], 3)
        self.assertEqual(local_report["raw_sources"]["missing_files"], [])
        for check_id in ("raw_xml_sha256", "raw_pbf_source_sha256", "raw_pbf_extract_sha256"):
            self.assertEqual(self.check_by_id(local_report, check_id)["status"], "PASS")
        self.assertNotEqual(local_report["overall"]["status"], "NOT_CHECKED")
        self.assertNotEqual(local_report["overall"]["status"], "PASS")

    def test_split_way_multiple_parts_is_reported(self):
        valid_rel = "data/processed/hoa-lac-valid.geojson"
        valid = self.load_json(valid_rel)
        source_feature = next(
            feature
            for feature in valid["features"]
            if sum(
                1
                for other in valid["features"]
                if other["properties"]["osm_id"] == feature["properties"]["osm_id"]
            )
            == 1
        )
        way_id = source_feature["properties"]["osm_id"]
        clone = json.loads(json.dumps(source_feature))
        clone["properties"]["part_id"] = int(clone["properties"]["part_id"]) + 10
        valid["features"].append(clone)
        self.write_json(valid_rel, valid)
        report, _, _ = self.run_audit()
        item = self.check_by_id(report, "split_and_multizone_features")
        self.assertEqual(item["status"], "FAIL")
        self.assertEqual(item["details"]["split_way_count"], 18)
        self.assertIn(
            way_id.removeprefix("way/"),
            [entry["osm_way_id"] for entry in item["details"]["split_ways"]],
        )

    def test_24_buffer_only_ways_distinct_from_unknown(self):
        report, _, _ = self.run_audit()
        item = self.check_by_id(report, "buffer_only_ways")
        self.assertEqual(item["status"], "PASS")
        self.assertEqual(item["details"]["count"], 24)
        self.assertEqual(
            self.check_by_id(report, "buffer_only_no_decision_distinction")["status"], "PASS"
        )
        # Adding an access record to a buffer-only way must be caught.
        rows, fields = self.read_csv("data/derived/access-decisions.csv")
        buffer_way = item["details"]["way_ids"][0]
        extra = dict(rows[0])
        extra["osm_way_id"] = buffer_way
        rows.append(extra)
        self.write_csv("data/derived/access-decisions.csv", rows, fields)
        report, _, _ = self.run_audit("buffer")
        self.assertEqual(
            self.check_by_id(report, "buffer_only_no_decision_distinction")["status"], "FAIL"
        )

    def test_missing_access_record_fails_coverage(self):
        rows, fields = self.read_csv("data/derived/access-decisions.csv")
        removed = rows.pop(0)
        self.write_csv("data/derived/access-decisions.csv", rows, fields)
        report, _, _ = self.run_audit()
        item = self.check_by_id(report, "access_coverage")
        self.assertEqual(item["status"], "FAIL")
        self.assertEqual(item["details"]["rows"], 5393)
        self.assertGreaterEqual(item["details"]["missing_record_count"], 1)
        self.assertIn(removed["osm_way_id"], " ".join(item["details"]["missing_record_sample"]))

    def test_unknown_not_silently_turned_into_allowed(self):
        rows, fields = self.read_csv("data/derived/access-decisions.csv")
        changed = rows[0]
        changed["decision"] = "allowed"
        self.write_csv("data/derived/access-decisions.csv", rows, fields)
        report, _, _ = self.run_audit()
        item = self.check_by_id(report, "access_fail_closed_unknown")
        self.assertEqual(item["status"], "FAIL")
        self.assertTrue(item["details"]["unknown_to_allowed_violations"])
        self.assertIn(changed["osm_way_id"], item["details"]["unknown_to_allowed_violations"][0])

    def test_map_unknown_not_turned_into_allowed(self):
        roads_rel = "data/derived/map-layers/roads.geojson"
        roads = self.load_json(roads_rel)
        feature = next(
            f for f in roads["features"] if f["properties"]["access_record_status"] == "records_joined"
        )
        feature["properties"]["access"]["foot"]["forward"]["decision"] = "allowed"
        self.write_json(roads_rel, roads)
        report, _, _ = self.run_audit()
        self.assertEqual(
            self.check_by_id(report, "map_roads_access_propagation")["status"], "FAIL"
        )

    def test_lineage_different_dates_is_warn_not_fail(self):
        report, _, _ = self.run_audit()
        item = self.check_by_id(report, "lineage_cross_source")
        self.assertEqual(item["status"], "WARN")
        self.assertEqual(item["details"]["graph_xml_date"], "2026-12-13")
        self.assertEqual(item["details"]["gis_pbf_replication_date"], "2026-12-14")
        self.assertEqual(item["details"]["gis_pbf_replication_sequence_number"], 5000)
        self.assertFalse(item["details"]["same_calendar_date"])
        self.assertFalse(item["details"]["atomic_single_snapshot_claimed"])
        # Same calendar date is classified PASS (still not claiming atomic snapshot).
        bbox_rel = "data/manifests/osm-hoa-lac-bbox-extract.json"
        bbox = self.load_json(bbox_rel)
        bbox["input"]["replication_timestamp_utc"] = "2026-12-13T14:44:51Z"
        self.write_json(bbox_rel, bbox)
        report, _, _ = self.run_audit("same-date")
        item = self.check_by_id(report, "lineage_cross_source")
        self.assertEqual(item["status"], "PASS")
        self.assertTrue(item["details"]["same_calendar_date"])
        self.assertFalse(item["details"]["atomic_single_snapshot_claimed"])

    def test_inventory_change_without_manifest_update_fails_all_inventory_checks(self):
        inv_rel = "data/derived/roads-inventory.csv"
        inv_path = self.base / inv_rel
        original = inv_path.read_bytes()
        changed = original + b"\n"
        inv_path.write_bytes(changed)
        report, _, _ = self.run_audit()
        for check_id in (
            "inventory_sha_snapshot_manifest",
            "inventory_sha_graph_manifest",
            "inventory_sha_map_manifest",
        ):
            item = self.check_by_id(report, check_id)
            self.assertEqual(item["status"], "FAIL", check_id)
            self.assertEqual(
                item["details"]["expected_sha256"],
                hashlib.sha256(original).hexdigest(),
            )
            self.assertEqual(
                item["details"]["actual_sha256"],
                hashlib.sha256(changed).hexdigest(),
            )
        self.assertEqual(report["overall"]["status"], "FAIL")

    def test_manifest_reference_wrong_file_or_wrong_path_fails(self):
        graph_rel = "data/processed/graphs/manifest.json"
        graph = self.load_json(graph_rel)
        graph["source"]["inventory_file"] = "data/derived/access-decisions.csv"
        self.write_json(graph_rel, graph)
        report, _, _ = self.run_audit("wrong-source")
        item = self.check_by_id(report, "manifest_reference_paths")
        self.assertEqual(item["status"], "FAIL")
        self.assertTrue(
            any("graph_manifest.source.inventory_file" in err for err in item["details"]["errors"])
        )

        graph["source"]["inventory_file"] = "data/derived/roads-inventory.csv"
        self.write_json(graph_rel, graph)
        snapshot_rel = "data/manifests/osm-hoa-lac-snapshot.json"
        snapshot = self.load_json(snapshot_rel)
        snapshot["derived_artifacts"][0]["file"] = "data/derived/other-inventory.csv"
        self.write_json(snapshot_rel, snapshot)
        report, _, _ = self.run_audit("wrong-derived")
        item = self.check_by_id(report, "manifest_reference_paths")
        self.assertEqual(item["status"], "FAIL")
        self.assertTrue(
            any("derived_artifacts" in err for err in item["details"]["errors"])
        )

    def test_boundary_checksum_disagreement_between_manifests_fails(self):
        snapshot_rel = "data/manifests/osm-hoa-lac-snapshot.json"
        snapshot = self.load_json(snapshot_rel)
        snapshot["bbox_or_boundary_id"]["boundary_sha256"] = "0" * 64
        self.write_json(snapshot_rel, snapshot)
        report, _, _ = self.run_audit()
        snap_item = self.check_by_id(report, "boundary_sha_snapshot_manifest")
        kml_item = self.check_by_id(report, "boundary_sha_kml_manifest")
        self.assertEqual(snap_item["status"], "FAIL")
        self.assertEqual(kml_item["status"], "PASS")
        self.assertEqual(snap_item["details"]["expected_sha256"], "0" * 64)
        self.assertEqual(
            snap_item["details"]["actual_sha256"],
            kml_item["details"]["expected_sha256"],
        )
        self.assertEqual(report["overall"]["status"], "FAIL")

    def test_inventory_version_mismatch_between_map_and_graph_manifest_fails(self):
        inv_rel = "data/derived/roads-inventory.csv"
        inv_path = self.base / inv_rel
        original_sha = hashlib.sha256(inv_path.read_bytes()).hexdigest()
        inv_path.write_bytes(inv_path.read_bytes() + b"\n")
        new_sha = hashlib.sha256(inv_path.read_bytes()).hexdigest()

        snapshot_rel = "data/manifests/osm-hoa-lac-snapshot.json"
        snapshot = self.load_json(snapshot_rel)
        snapshot["derived_artifacts"][0]["sha256"] = new_sha.upper()
        self.write_json(snapshot_rel, snapshot)
        map_rel = "data/derived/map-layers/manifest.json"
        map_manifest = self.load_json(map_rel)
        map_manifest["sources"]["roads_inventory_csv"]["sha256"] = new_sha
        self.write_json(map_rel, map_manifest)

        report, _, _ = self.run_audit()
        self.assertEqual(
            self.check_by_id(report, "inventory_sha_snapshot_manifest")["status"], "PASS"
        )
        self.assertEqual(
            self.check_by_id(report, "inventory_sha_map_manifest")["status"], "PASS"
        )
        graph_item = self.check_by_id(report, "inventory_sha_graph_manifest")
        self.assertEqual(graph_item["status"], "FAIL")
        self.assertEqual(graph_item["details"]["expected_sha256"], original_sha)
        self.assertEqual(graph_item["details"]["actual_sha256"], new_sha)
        self.assertEqual(report["overall"]["status"], "FAIL")

    def test_graph_snapshot_id_mismatch_fails_lineage_not_warn(self):
        graph_rel = "data/processed/graphs/manifest.json"
        graph = self.load_json(graph_rel)
        graph["snapshot_id"] = "osm-hoa-lac-2026-12-20"
        self.write_json(graph_rel, graph)
        report, _, _ = self.run_audit()
        self.assertEqual(
            self.check_by_id(report, "lineage_graph_source")["status"], "FAIL"
        )
        self.assertEqual(
            self.check_by_id(report, "lineage_cross_source")["status"], "FAIL"
        )
        self.assertEqual(report["overall"]["status"], "FAIL")

    def test_raw_content_mismatch_fails_checksums_but_date_difference_stays_warn(self):
        raw_files = {
            "data/raw/osm-hoa-lac-osm-api-map.xml": b"tampered xml",
            "data/raw/vietnam-261214.osm.pbf": b"tampered source pbf",
            "data/processed/osm/hoa-lac-bbox-extract.osm.pbf": b"tampered extract",
        }
        for rel, content in raw_files.items():
            target = self.base / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        report, _, _ = self.run_audit("tampered-raw")
        for check_id in (
            "raw_xml_sha256",
            "raw_pbf_source_sha256",
            "raw_pbf_extract_sha256",
        ):
            item = self.check_by_id(report, check_id)
            self.assertEqual(item["status"], "FAIL", check_id)
            self.assertNotEqual(
                item["details"]["expected_sha256"], item["details"]["actual_sha256"]
            )
        lineage = self.check_by_id(report, "lineage_cross_source")
        self.assertEqual(lineage["status"], "WARN")
        self.assertEqual(lineage["details"]["graph_xml_date"], "2026-12-13")
        self.assertEqual(lineage["details"]["gis_pbf_replication_date"], "2026-12-14")
        self.assertFalse(lineage["details"]["atomic_single_snapshot_claimed"])
        self.assertEqual(report["overall"]["status"], "FAIL")

    def test_output_is_deterministic(self):
        report_a, json_a, md_a = self.run_audit("run-a")
        report_b, json_b, md_b = self.run_audit("run-b")
        self.assertEqual(report_a, report_b)
        self.assertEqual(json_a, json_b)
        self.assertEqual(md_a, md_b)
        self.assertNotIn(b"generated_at", json_a)
        self.assertNotIn(b"generated_at", md_a)


if __name__ == "__main__":
    unittest.main()
