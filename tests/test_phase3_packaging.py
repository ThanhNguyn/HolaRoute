import contextlib
import csv
import hashlib
import io
import json
import math
import struct
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from engine.graph.build import SourceWay, build_graph
from engine.graph.packaging import (
    PACKAGE_SCHEMA_VERSION,
    WEIGHTS_ENTRY,
    WEIGHTS_HEADER,
    WEIGHTS_MAGIC,
    WEIGHTS_VERSION,
    load_package,
    package_graph,
    read_weights,
    verify_reload,
    write_weights,
)
from engine.graph.pipeline import main, parse_args, tag_rule_preview

FIXTURES = Path(__file__).parent / "fixtures" / "graph"
MODEL_CASES = json.loads((FIXTURES / "model-cases.json").read_text(encoding="utf-8"))


def fixture_ways():
    return [
        SourceWay(
            osm_way_id=item["osm_way_id"],
            node_ids=tuple(item["node_ids"]),
            lon_lats=tuple((lon, lat) for lon, lat in item["coordinates"]),
            tags=dict(item["tags"]),
            evidence_status=item.get("evidence_status", "unknown"),
        )
        for item in MODEL_CASES["ways"]
    ]


def fixture_graph(verified_access=True):
    return build_graph(
        fixture_ways(),
        dataset_id="hoa-lac",
        snapshot_id="test-snap",
        verified_access=verified_access,
    )


def package_fixture(root: Path, *, verified_access=True):
    result = fixture_graph(verified_access=verified_access)
    graph = result.graph
    ways = fixture_ways()
    tags = {way.osm_way_id: way.tags for way in ways}
    manifest = package_graph(
        graph,
        root,
        dataset_slug="test",
        dropped_ways=result.dropped_ways,
        source_meta={"inventory_rows": len(ways), "inventory_sha256": "abc"},
        way_tags=tags,
    )
    return manifest, graph, tags


def edit_manifest(path: Path, mutator):
    data = json.loads(path.read_text(encoding="utf-8"))
    mutator(data)
    path.write_text(json.dumps(data), encoding="utf-8", newline="\n")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class PackageTests(unittest.TestCase):
    def test_package_manifest_artifacts_and_reload(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest, graph, tags = package_fixture(root)
            self.assertEqual(manifest["package_schema_version"], PACKAGE_SCHEMA_VERSION)
            self.assertEqual(manifest["dataset_id"], "hoa-lac")
            self.assertEqual(manifest["snapshot_id"], "test-snap")
            self.assertEqual(manifest["source"]["inventory_rows"], 10)
            self.assertEqual(
                manifest["counts"],
                {"nodes": 15, "directed_edges": 18, "pois": 0, "virtual_snap_nodes": 0},
            )
            self.assertEqual(len(manifest["dropped_source_ways"]), 3)
            self.assertEqual(len(manifest["artifacts"]), 4)
            artifacts = manifest["artifacts"]
            candidate = next(item for item in artifacts if item["kind"] == "candidate")
            self.assertEqual(candidate["path"], "test-candidate.hrag")
            self.assertEqual((candidate["nodes"], candidate["edges"], candidate["routable"]), (15, 18, False))
            self.assertEqual(candidate["sha256"], sha256(root / candidate["path"]))
            self.assertEqual(candidate["bytes"], (root / candidate["path"]).stat().st_size)

            expectations = {
                "foot": (13, 16),
                "motorcycle": (11, 12),
                "motorcar": (11, 12),
            }
            for mode, (nodes, edges) in expectations.items():
                artifact = next(
                    item
                    for item in artifacts
                    if item["kind"] == "profile" and item["mode"] == mode
                )
                self.assertEqual(artifact["path"], f"test-{mode}.hrag")
                self.assertEqual(artifact["nodes"], nodes)
                self.assertEqual(artifact["edges"], edges)
                self.assertTrue(artifact["routable"])
                weights_path = root / artifact["weights_path"]
                self.assertTrue(weights_path.is_file())
                self.assertEqual(artifact["weights_sha256"], sha256(weights_path))
                self.assertEqual(artifact["weights_bytes"], weights_path.stat().st_size)
                self.assertEqual(artifact["weights_bytes"], WEIGHTS_HEADER.size + edges * WEIGHTS_ENTRY.size)
                info = manifest["modes"][mode]
                self.assertEqual(info["profile_status"], "routable")
                self.assertEqual(info["allowed_edges"], edges)
                self.assertTrue(info["fifo"]["valid"])
                self.assertEqual(info["fifo"]["violations"], 0)
                self.assertEqual(info["fifo"]["edges_checked"], 18)
                self.assertIn("uncalibrated", info["speed_profile"]["source"])
                self.assertTrue(info["time_profile"]["breakpoints"])
                self.assertTrue(info["time_profile"]["source"])
            self.assertEqual(manifest["modes"]["foot"]["states"]["unknown"], 2)
            self.assertEqual(manifest["modes"]["motorcycle"]["states"]["prohibited"], 4)
            self.assertEqual(manifest["modes"]["motorcar"]["states"]["prohibited"], 4)
            self.assertIsNone(manifest["modes"]["foot"]["fifo"]["max_base_time_s"])
            self.assertAlmostEqual(
                manifest["modes"]["motorcycle"]["fifo"]["max_base_time_s"], 5142.857
            )
            self.assertEqual(len(manifest["modes"]["foot"]["time_profile"]["breakpoints"]), 2)
            self.assertEqual(len(manifest["modes"]["motorcycle"]["time_profile"]["breakpoints"]), 8)

            loaded = load_package(root)
            self.assertEqual(loaded.manifest["counts"]["directed_edges"], 18)
            self.assertEqual(len(loaded.candidate.node_ids), 15)
            self.assertEqual(len(loaded.candidate.edges), 18)
            self.assertEqual(set(loaded.profiles), {"foot", "motorcycle", "motorcar"})
            for mode, (_, edges) in expectations.items():
                profile = loaded.profiles[mode]
                self.assertEqual(len(profile.graph.edges), edges)
                self.assertEqual(len(profile.weights), edges)
                for length_weight, time_weight in profile.weights:
                    self.assertTrue(math.isfinite(length_weight) and length_weight >= 0)
                    self.assertTrue(math.isfinite(time_weight) and time_weight >= 0)
            verify_reload(graph, loaded, way_tags=tags)

    def test_packaging_is_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            first_root = Path(tmp) / "first"
            second_root = Path(tmp) / "second"
            first_manifest, _, _ = package_fixture(first_root)
            second_manifest, _, _ = package_fixture(second_root)
            self.assertEqual(first_manifest, second_manifest)
            for name in ("test-candidate.hrag", "test-foot.hrag", "test-foot.hrw"):
                self.assertEqual((first_root / name).read_bytes(), (second_root / name).read_bytes())

    def test_unverified_package_has_empty_profiles_but_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest, graph, tags = package_fixture(root, verified_access=False)
            candidate = next(item for item in manifest["artifacts"] if item["kind"] == "candidate")
            self.assertEqual((candidate["nodes"], candidate["edges"]), (15, 18))
            for mode in ("foot", "motorcycle", "motorcar"):
                info = manifest["modes"][mode]
                self.assertEqual(info["profile_status"], "no_allowed_edges")
                self.assertEqual(info["allowed_edges"], 0)
                self.assertEqual(info["states"].get("allowed", 0), 0)
                artifact = next(
                    item
                    for item in manifest["artifacts"]
                    if item["kind"] == "profile" and item["mode"] == mode
                )
                self.assertEqual((artifact["nodes"], artifact["edges"]), (0, 0))
                self.assertFalse(artifact["routable"])
                self.assertEqual(artifact["weights_bytes"], WEIGHTS_HEADER.size)
            loaded = load_package(root)
            verify_reload(graph, loaded, way_tags=tags)

    def test_load_package_detects_corruption_and_bad_manifest(self):
        scenarios = {
            "missing_artifact": (
                lambda root, m: (root / next(a for a in m["artifacts"] if a["kind"] == "candidate")["path"]).unlink(),
                "missing artifact",
            ),
            "artifact_size": (
                lambda root, m: (root / next(a for a in m["artifacts"] if a["kind"] == "candidate")["path"]).open("ab").write(b"x"),
                "artifact size mismatch",
            ),
            "artifact_checksum": (
                lambda root, m: _flip_last_byte(root / next(a for a in m["artifacts"] if a["kind"] == "candidate")["path"]),
                "artifact checksum mismatch",
            ),
            "artifact_counts": (
                lambda root, m: edit_manifest(
                    root / "manifest.json",
                    lambda data: next(a for a in data["artifacts"] if a["kind"] == "candidate").__setitem__("nodes", 999),
                ),
                "artifact counts mismatch",
            ),
            "schema_version": (
                lambda root, m: edit_manifest(
                    root / "manifest.json",
                    lambda data: data.__setitem__("package_schema_version", "old"),
                ),
                "unsupported package schema version",
            ),
            "no_candidate": (
                lambda root, m: edit_manifest(
                    root / "manifest.json",
                    lambda data: data.__setitem__(
                        "artifacts", [a for a in data["artifacts"] if a["kind"] != "candidate"]
                    ),
                ),
                "package has no candidate graph",
            ),
            "missing_weights": (
                lambda root, m: (
                    root
                    / next(
                        a
                        for a in m["artifacts"]
                        if a["kind"] == "profile" and a["mode"] == "foot"
                    )["weights_path"]
                ).unlink(),
                "missing weights artifact",
            ),
            "weights_size": (
                lambda root, m: (
                    root
                    / next(
                        a
                        for a in m["artifacts"]
                        if a["kind"] == "profile" and a["mode"] == "foot"
                    )["weights_path"]
                ).open("ab").write(b"x"),
                "weights size mismatch",
            ),
            "weights_checksum": (
                lambda root, m: _flip_last_byte(
                    root
                    / next(
                        a
                        for a in m["artifacts"]
                        if a["kind"] == "profile" and a["mode"] == "foot"
                    )["weights_path"]
                ),
                "weights checksum mismatch",
            ),
            "weights_count": (
                lambda root, m: _rewrite_profile_weights(root),
                "weights count mismatch",
            ),
        }
        for name, (mutate, pattern) in scenarios.items():
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                manifest, _, _ = package_fixture(root)
                mutate(root, manifest)
                with self.assertRaisesRegex(ValueError, pattern):
                    load_package(root)

    def test_verify_reload_detects_mismatches(self):
        scenarios = [
            (lambda loaded: setattr(loaded.candidate, "node_ids", ()), "candidate node IDs differ"),
            (lambda loaded: setattr(loaded.candidate, "edges", ()), "candidate edges differ"),
            (lambda loaded: loaded.profiles.pop("foot"), "missing reloaded profile foot"),
            (lambda loaded: setattr(loaded.profiles["foot"].graph, "edges", ()), "foot profile edges differ"),
            (lambda loaded: setattr(loaded.profiles["foot"], "weights", ()), "foot profile weights differ"),
        ]
        for mutate, pattern in scenarios:
            with self.subTest(pattern=pattern), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                _, graph, tags = package_fixture(root)
                loaded = load_package(root)
                mutate(loaded)
                with self.assertRaisesRegex(ValueError, pattern):
                    verify_reload(graph, loaded, way_tags=tags)

    def test_packaging_rejects_non_osm_or_multi_way_edges(self):
        def attempt(mutator, pattern):
            with tempfile.TemporaryDirectory() as tmp:
                graph = fixture_graph(verified_access=True).graph
                mutator(graph)
                tags = {way.osm_way_id: way.tags for way in fixture_ways()}
                with self.assertRaisesRegex(ValueError, pattern):
                    package_graph(graph, Path(tmp), dataset_slug="bad", way_tags=tags)

        attempt(
            lambda g: g.nodes.__setitem__(
                "osm:node/10", replace(g.nodes["osm:node/10"], source_ref="vnu:node/10")
            ),
            "only supports OSM node refs",
        )
        attempt(
            lambda g: g.nodes.__setitem__(
                "osm:node/10", replace(g.nodes["osm:node/10"], source_ref="osm:node/0")
            ),
            "invalid OSM node ID",
        )
        attempt(
            lambda g: g.edges.__setitem__(
                "osm:way/1001#seg/0:f",
                replace(
                    g.edges["osm:way/1001#seg/0:f"],
                    source_way_ids=("vnu:way/1",),
                    source_ref="vnu:way/1",
                ),
            ),
            "only supports OSM way refs",
        )
        attempt(
            lambda g: g.edges.__setitem__(
                "osm:way/1001#seg/0:f",
                replace(
                    g.edges["osm:way/1001#seg/0:f"],
                    source_way_ids=("osm:way/0",),
                    source_ref="osm:way/0",
                ),
            ),
            "invalid OSM way ID",
        )
        attempt(
            lambda g: g.edges.__setitem__(
                "osm:way/1001#seg/0:f",
                replace(
                    g.edges["osm:way/1001#seg/0:f"],
                    source_way_ids=("osm:way/1001", "osm:way/1002"),
                ),
            ),
            "expects exactly one source way",
        )


def _flip_last_byte(path: Path) -> int:
    data = bytearray(path.read_bytes())
    data[-1] ^= 0xFF
    path.write_bytes(data)
    return len(data)


def _rewrite_profile_weights(root: Path) -> None:
    manifest_path = root / "manifest.json"
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    artifact = next(
        item for item in data["artifacts"] if item["kind"] == "profile" and item["mode"] == "foot"
    )
    weights_path = root / artifact["weights_path"]
    write_weights(weights_path, [])
    artifact["weights_bytes"] = weights_path.stat().st_size
    artifact["weights_sha256"] = sha256(weights_path)
    manifest_path.write_text(json.dumps(data), encoding="utf-8", newline="\n")


class WeightsBinaryTests(unittest.TestCase):
    def test_write_and_read_weights_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "w.hrw"
            entries = [(0.0, 0.0), (1.5, 2.25), (100.0, 80.0)]
            write_weights(path, entries)
            self.assertEqual(read_weights(path), tuple(entries))
            self.assertEqual(path.stat().st_size, WEIGHTS_HEADER.size + 3 * WEIGHTS_ENTRY.size)

    def test_write_weights_rejects_invalid_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "w.hrw"
            for entry in [
                (-1.0, 1.0),
                (1.0, -1.0),
                (float("nan"), 1.0),
                (1.0, float("inf")),
                (True, 1.0),
                (1.0, "2"),
            ]:
                with self.subTest(entry=entry), self.assertRaises(ValueError):
                    write_weights(path, [entry])  # type: ignore[list-item]

    def test_read_weights_rejects_corrupt_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "w.hrw"
            write_weights(path, [(1.0, 2.0)])
            raw = path.read_bytes()

            def check(name, data, pattern):
                target = root / f"{name}.hrw"
                target.write_bytes(data)
                with self.subTest(name=name), self.assertRaisesRegex(ValueError, pattern):
                    read_weights(target)

            check("truncated_header", raw[:6], "truncated weights header")
            check("bad_magic", b"NOPE" + raw[4:], "bad weights magic")
            bad_version = WEIGHTS_HEADER.pack(
                WEIGHTS_MAGIC, WEIGHTS_VERSION + 1, 0, 1
            ) + raw[WEIGHTS_HEADER.size :]
            check("bad_version", bad_version, "unsupported weights header")
            bad_flags = WEIGHTS_HEADER.pack(WEIGHTS_MAGIC, WEIGHTS_VERSION, 1, 1) + raw[
                WEIGHTS_HEADER.size :
            ]
            check("bad_flags", bad_flags, "unsupported weights header")
            check("size_mismatch", raw + b"x", "weights file size does not match header")
            for name, value in (("nan", float("nan")), ("inf", float("inf")), ("negative", -1.0)):
                header = WEIGHTS_HEADER.pack(WEIGHTS_MAGIC, WEIGHTS_VERSION, 0, 1)
                payload = header + WEIGHTS_ENTRY.pack(value, 1.0)
                check(name, payload, "contains NaN, infinity or negative value")


class PipelineTests(unittest.TestCase):
    def _write_inventory(self, root: Path) -> Path:
        path = root / "inventory.csv"
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(
                ["osm_way_id", "node_ids", "geometry_wgs84", "raw_tags_json", "provenance_status"]
            )
            writer.writerow(
                [
                    "1",
                    json.dumps([101, 102]),
                    json.dumps({"type": "LineString", "coordinates": [[105.5, 21.0], [105.501, 21.0]]}),
                    json.dumps({"highway": "residential", "oneway": "yes"}),
                    "osm_only",
                ]
            )
            writer.writerow(
                [
                    "2",
                    json.dumps([201, 202]),
                    json.dumps({"type": "LineString", "coordinates": [[105.502, 21.0], [105.503, 21.0]]}),
                    json.dumps({"highway": "construction"}),
                    "osm_only",
                ]
            )
        return path

    def test_pipeline_builds_package_and_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inventory = self._write_inventory(root)
            output = root / "graphs"
            report = root / "reports" / "graph-build-report.md"
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = main(
                    [
                        "--inventory",
                        str(inventory),
                        "--output-dir",
                        str(output),
                        "--report",
                        str(report),
                        "--dataset-slug",
                        "fixture",
                    ]
                )
            self.assertEqual(code, 0)
            payload = json.loads(stdout.getvalue().strip())
            self.assertEqual(payload["nodes"], 2)
            self.assertEqual(payload["directed_edges"], 2)
            self.assertEqual(payload["artifacts"], 4)
            self.assertTrue(payload["reload_verified"])
            self.assertEqual(set(payload["profiles"].values()), {"no_allowed_edges"})
            manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["dataset_id"], "hoa-lac")
            self.assertEqual(manifest["counts"]["nodes"], 2)
            self.assertEqual(manifest["counts"]["directed_edges"], 2)
            self.assertEqual(manifest["source"]["inventory_rows"], 2)
            self.assertEqual(
                manifest["dropped_source_ways"],
                [{"source_ref": "osm:way/2", "reason": "HIGHWAY_NOT_CURRENT"}],
            )
            self.assertIn("fixture-candidate.hrag", {item["path"] for item in manifest["artifacts"]})
            self.assertEqual(len(load_package(output).profiles), 3)
            text = report.read_text(encoding="utf-8")
            self.assertIn("# Báo cáo build graph", text)
            self.assertIn("toàn bộ 2 way", text)
            self.assertIn("HIGHWAY_NOT_CURRENT=1", text)
            self.assertIn("fixture-candidate.hrag", text)
            self.assertIn("không giới hạn", text)

    def test_parse_args_and_tag_rule_preview(self):
        defaults = parse_args([])
        self.assertEqual(defaults.dataset_slug, "hoa-lac")
        self.assertEqual(defaults.inventory, Path("data/derived/roads-inventory.csv"))
        custom = parse_args(
            ["--dataset-slug", "x", "--inventory", "a.csv", "--output-dir", "o", "--report", "r.md"]
        )
        self.assertEqual(custom.dataset_slug, "x")
        self.assertEqual(custom.output_dir, Path("o"))
        ways = fixture_ways()
        preview = tag_rule_preview(ways)
        self.assertEqual(set(preview), {"foot", "motorcycle", "motorcar"})
        for mode in preview:
            self.assertIn("states", preview[mode])
            self.assertTrue(preview[mode]["top_reasons"])
            self.assertEqual(
                sum(preview[mode]["states"].values()),
                sum(len(way.node_ids) - 1 for way in ways) * 2,
            )


if __name__ == "__main__":
    unittest.main()
