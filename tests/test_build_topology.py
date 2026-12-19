import json
import re
import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import geopandas as gpd
from shapely.geometry import LineString, Point

from scripts.build_topology import (
    Edge,
    OSMNode,
    OSMWay,
    geometric_audit,
    main,
    parse_args,
    render_report,
    split_edges,
)


class TopologyBuilderTests(unittest.TestCase):
    def make_edges(self):
        coords = {
            1: (500000, 2320000),
            2: (500050, 2320000),
            3: (500100, 2320000),
            4: (500050, 2320050),
            5: (500050, 2319950),
            6: (500050, 2320002),
            7: (500050, 2320020),
        }
        geographic = gpd.GeoSeries(
            [Point(coordinate) for coordinate in coords.values()], crs="EPSG:32648"
        ).to_crs("EPSG:4326")
        node_coordinates = {
            node_id: (geometry.x, geometry.y)
            for node_id, geometry in zip(coords, geographic)
        }
        definitions = [
            (100, (1, 2, 3), {}, [1, 2, 3]),
            (200, (4, 2), {}, [4, 2]),
            (300, (5, 2), {"bridge": "yes", "layer": "1"}, [5, 2]),
            (400, (6, 7), {}, [6, 7]),
        ]
        nodes = {
            node_id: OSMNode(node_id, lon, lat, {})
            for node_id, (lon, lat) in node_coordinates.items()
        }
        edges = []
        for way_id, refs, extra_tags, geom_refs in definitions:
            tags = {"highway": "residential", **extra_tags}
            way = OSMWay(way_id, refs, tags)
            line = LineString([coords[node_id] for node_id in geom_refs])
            edges.append(
                Edge(
                    {
                        "osm_id": f"way/{way_id}",
                        "part_id": 0,
                        "zone": "core",
                        "highway": "residential",
                        "tags_json": '{"highway":"residential"}',
                        "is_clipped": False,
                    },
                    line,
                    way,
                    ("yes" if extra_tags.get("bridge") else "", "", extra_tags.get("layer", "0")),
                )
            )
        return edges, nodes

    def test_report_describes_graph_builder_node_identity(self):
        metrics = {
            "input_nodes": 0,
            "output_nodes": 0,
            "input_edges": 0,
            "output_edges": 0,
            "shared_osm_junction_nodes": 0,
            "shared_junction_nodes_in_edges": 0,
            "t_junctions_with_shared_node": 0,
            "new_edge_splits": 0,
            "shared_osm_nodes_across_levels": 0,
            "barrier_nodes_on_edges": 0,
        }
        audit = {
            "different_level": 0,
            "shared_nodes_across_levels": [],
            "t_without_node": [],
            "crossings_without_node": [],
            "different_level_crossings": [],
        }

        report = render_report(
            Path("input.geojson"), Path("source.osm.pbf"), metrics, audit,
            Counter(unknown=0, allowed=0, prohibited=0, conditional=0), [],
        )

        self.assertIn("`from_node_id`/`to_node_id`", report)
        self.assertIn("topology nodes để giữ node identity", report)
        self.assertIn("phân biệt các node khác tầng", report)
        self.assertNotIn("ghép node chỉ theo tọa độ đầu mút", report)
        self.assertNotIn("không đọc chữ ký tầng", report)

    def test_shared_node_elsewhere_does_not_hide_unconnected_crossing(self):
        edges, nodes = self.build_custom_edges([
            (1000, (1, 2, 3), [(0, 0), (20, 0), (100, 0)], {1: (0, 0), 2: (20, 0), 3: (100, 0)}, {}),
            (2000, (2, 4, 5), [(20, -20), (20, 0), (20, 20), (80, 20), (80, -20)], {2: (20, 0), 4: (20, -20), 5: (80, -20)}, {}),
        ])

        audit = geometric_audit(edges, nodes)

        self.assertEqual(len(audit["crossings_without_node"]), 1)
        crossing = audit["crossings_without_node"][0]
        self.assertEqual((crossing["way_a"], crossing["way_b"]), (1000, 2000))
        self.assertEqual((crossing["x_m"], crossing["y_m"]), (80.0, 0.0))

    def test_shared_osm_node_at_crossing_is_not_reported_missing(self):
        edges, nodes = self.build_custom_edges([
            (1100, (11, 12), [(0, 0), (100, 0)], {11: (0, 0), 12: (100, 0)}, {}),
            (1200, (12, 13), [(100, -50), (100, 50)], {12: (100, 0), 13: (100, 50)}, {}),
        ])

        audit = geometric_audit(edges, nodes)

        self.assertEqual(audit["crossings_without_node"], [])

    def test_different_level_intersection_is_recorded_separately(self):
        edges, nodes = self.build_custom_edges([
            (1300, (21, 22), [(0, 0), (100, 0)], {21: (0, 0), 22: (100, 0)}, {}),
            (1400, (23, 24), [(50, -50), (50, 50)], {23: (50, -50), 24: (50, 50)}, {"bridge": "yes", "layer": "1"}),
        ])

        audit = geometric_audit(edges, nodes)

        self.assertEqual(audit["crossings_without_node"], [])
        self.assertEqual(audit["different_level"], 1)
        crossing = audit["different_level_crossings"][0]
        self.assertEqual((crossing["way_a"], crossing["way_b"]), (1300, 1400))
        self.assertEqual((crossing["x_m"], crossing["y_m"]), (50.0, 0.0))
        self.assertNotEqual(crossing["signature_a"], crossing["signature_b"])

    def test_near_miss_t_junction_is_detected_within_five_meters(self):
        edges, nodes = self.make_edges()

        audit = geometric_audit(edges, nodes)

        self.assertTrue(any(
            item["endpoint_way"] == 400 and item["target_way"] == 100
            and item["distance_m"] == 2.0
            for item in audit["t_without_node"]
        ))

    def test_geometric_audit_is_stable_across_repeated_runs(self):
        edges, nodes = self.make_edges()

        self.assertEqual(geometric_audit(edges, nodes), geometric_audit(edges, nodes))
        self.assertEqual(geometric_audit(edges, nodes), geometric_audit(list(reversed(edges)), nodes))

    def test_splits_shared_same_level_node_but_keeps_bridge_and_near_miss(self):
        edges, nodes = self.make_edges()
        edge_output, node_output, metrics = split_edges(edges, nodes)
        audit = geometric_audit(edges, nodes)

        self.assertEqual(len(edge_output), 5)
        self.assertEqual(metrics["shared_osm_junction_nodes"], 1)
        self.assertEqual(metrics["t_junctions_with_shared_node"], 1)
        self.assertEqual(metrics["shared_osm_nodes_across_levels"], 1)
        self.assertEqual(metrics["new_edge_splits"], 1)
        self.assertEqual(audit["different_level"], 2)
        self.assertEqual(len(audit["shared_nodes_across_levels"]), 1)
        self.assertTrue(any(item["endpoint_way"] == 400 for item in audit["t_without_node"]))
        self.assertTrue(edge_output.crs.equals("EPSG:4326"))
        self.assertEqual(
            set(edge_output.columns),
            {
                "osm_id",
                "part_id",
                "zone",
                "highway",
                "tags_json",
                "is_clipped",
                "length_m",
                "from_node_id",
                "to_node_id",
                "geometry",
            },
        )
        self.assertTrue((edge_output["tags_json"] == '{"highway":"residential"}').all())
        self.assertTrue((edge_output["zone"] == "core").all())

        way_100 = edge_output.loc[edge_output["osm_id"] == "way/100"]
        self.assertEqual(sorted(way_100["part_id"].tolist()), [0, 1])
        way_200_geometry = edge_output.loc[edge_output["osm_id"] == "way/200", "geometry"].iloc[0]
        way_100_endpoints = {
            coordinate
            for geometry in way_100.geometry
            for coordinate in (geometry.coords[0], geometry.coords[-1])
        }
        way_200_endpoints = {
            way_200_geometry.coords[0], way_200_geometry.coords[-1]
        }
        self.assertEqual(len(way_100_endpoints & way_200_endpoints), 1)
        shared_nodes = node_output.loc[node_output["osm_node_ids"] == "2"]
        self.assertEqual(len(shared_nodes), 2)  # level 0 and bridge level remain separate
        self.assertEqual(set(shared_nodes["layer"]), {"0", "1"})
        self.assert_edge_node_consistency(edge_output, node_output)

    def assert_edge_node_consistency(self, edge_output, node_output):
        node_points = {
            row.topology_node_id: row.geometry for row in node_output.itertuples()
        }
        self.assertEqual(len(node_points), len(node_output))
        for row in edge_output.itertuples():
            self.assertIn(row.from_node_id, node_points)
            self.assertIn(row.to_node_id, node_points)
            for node_ref, coordinate in (
                (row.from_node_id, row.geometry.coords[0]),
                (row.to_node_id, row.geometry.coords[-1]),
            ):
                point = Point(coordinate)
                node_point = node_points[node_ref]
                self.assertAlmostEqual(point.x, node_point.x, places=9)
                self.assertAlmostEqual(point.y, node_point.y, places=9)

    def build_custom_edges(self, definitions):
        """definitions: (way_id, way_node_ids, coords, node_coords_by_id, tags)."""
        all_points = {}
        for way_id, way_node_ids, coords, node_coords, tags in definitions:
            all_points.update(node_coords)
        geographic = gpd.GeoSeries(
            [Point(point) for point in all_points.values()], crs="EPSG:32648"
        ).to_crs("EPSG:4326")
        nodes = {
            node_id: OSMNode(node_id, geometry.x, geometry.y, {})
            for node_id, geometry in zip(all_points, geographic)
        }
        edges = []
        for way_id, way_node_ids, coords, node_coords, tags in definitions:
            # Ensure node_coords referenced by this way exist even when only geometry is used.
            for node_id, point in node_coords.items():
                if node_id not in all_points:
                    geo = gpd.GeoSeries([Point(point)], crs="EPSG:32648").to_crs("EPSG:4326").iloc[0]
                    nodes[node_id] = OSMNode(node_id, geo.x, geo.y, {})
            way_tags = {"highway": "residential", **tags}
            edges.append(
                Edge(
                    {
                        "osm_id": f"way/{way_id}",
                        "part_id": 0,
                        "zone": "core",
                        "highway": "residential",
                        "tags_json": '{"highway":"residential"}',
                        "is_clipped": False,
                    },
                    LineString(coords),
                    OSMWay(way_id, way_node_ids, way_tags),
                    (
                        "yes" if tags.get("bridge") else "",
                        "yes" if tags.get("tunnel") else "",
                        tags.get("layer", "0"),
                    ),
                )
            )
        return edges, nodes

    def test_same_osm_node_same_level_connects(self):
        edges, nodes = self.make_edges()
        edge_output, node_output, _ = split_edges(edges, nodes)
        way_100 = edge_output.loc[edge_output["osm_id"] == "way/100"]
        way_200 = edge_output.loc[edge_output["osm_id"] == "way/200"]
        shared_id = set(way_100["to_node_id"]) & set(way_200["to_node_id"])
        self.assertEqual(len(shared_id), 1)
        self.assertTrue(str(shared_id.pop()).startswith("node/2@"))
        self.assert_edge_node_consistency(edge_output, node_output)

    def test_same_coordinate_different_osm_node_ids_do_not_connect(self):
        a, b, c = (500000, 2320000), (500100, 2320000), (500200, 2320000)
        edges, nodes = self.build_custom_edges([
            (500, (11, 12), [a, b], {11: a, 12: b}, {}),
            (600, (21, 22), [b, c], {21: b, 22: c}, {}),
        ])
        edge_output, node_output, _ = split_edges(edges, nodes)
        way_500 = edge_output.loc[edge_output["osm_id"] == "way/500"].iloc[0]
        way_600 = edge_output.loc[edge_output["osm_id"] == "way/600"].iloc[0]
        self.assertNotEqual(way_500["to_node_id"], way_600["from_node_id"])
        self.assertEqual(
            set(node_output.loc[node_output["osm_node_ids"].isin(["12", "21"]), "osm_node_ids"]),
            {"12", "21"},
        )
        self.assertEqual(len(node_output), 4)
        self.assert_edge_node_consistency(edge_output, node_output)

    def test_same_osm_node_different_level_does_not_connect(self):
        a, b, c = (500000, 2320000), (500100, 2320000), (500200, 2320000)
        edges, nodes = self.build_custom_edges([
            (700, (30, 31), [a, b], {30: a, 31: b}, {}),
            (800, (30, 32), [a, c], {30: a, 32: c}, {"bridge": "yes", "layer": "1"}),
        ])
        edge_output, node_output, _ = split_edges(edges, nodes)
        shared_nodes = node_output.loc[node_output["osm_node_ids"] == "30"]
        self.assertEqual(len(shared_nodes), 2)
        self.assertEqual(len(set(shared_nodes["topology_node_id"])), 2)
        way_700 = edge_output.loc[edge_output["osm_id"] == "way/700"].iloc[0]
        way_800 = edge_output.loc[edge_output["osm_id"] == "way/800"].iloc[0]
        self.assertNotEqual(way_700["from_node_id"], way_800["from_node_id"])
        self.assert_edge_node_consistency(edge_output, node_output)

    def test_synthetic_endpoints_are_stable_and_not_shared(self):
        a, b = (500000, 2320000), (500100, 2320000)
        far = (500500, 2320500)
        edges, nodes = self.build_custom_edges([
            (900, (41, 42), [a, b], {41: far, 42: far}, {}),
            (901, (51, 52), [a, b], {51: far, 52: far}, {}),
        ])
        edge_output_1, node_output_1, _ = split_edges(edges, nodes)
        edge_output_2, node_output_2, _ = split_edges(list(reversed(edges)), nodes)
        synthetic_1 = set(
            node_output_1.loc[
                node_output_1["topology_node_id"].str.startswith("coord/"),
                "topology_node_id",
            ]
        )
        synthetic_2 = set(
            node_output_2.loc[
                node_output_2["topology_node_id"].str.startswith("coord/"),
                "topology_node_id",
            ]
        )
        self.assertEqual(len(synthetic_1), 4)
        self.assertEqual(synthetic_1, synthetic_2)
        way_900 = edge_output_1.loc[edge_output_1["osm_id"] == "way/900"].iloc[0]
        way_901 = edge_output_1.loc[edge_output_1["osm_id"] == "way/901"].iloc[0]
        self.assertNotEqual(way_900["from_node_id"], way_901["from_node_id"])
        self.assertNotEqual(way_900["to_node_id"], way_901["to_node_id"])
        synthetic_rows = node_output_1.loc[
            node_output_1["topology_node_id"].str.startswith("coord/")
        ]
        self.assertTrue((synthetic_rows["osm_node_ids"] == "").all())
        self.assert_edge_node_consistency(edge_output_1, node_output_1)
        self.assert_edge_node_consistency(edge_output_2, node_output_2)


class TopologyAuditReportTests(unittest.TestCase):
    def test_default_report_is_automated_report(self):
        args = parse_args(["--input", "input.geojson", "--pbf", "source.osm.pbf"])

        self.assertEqual(args.report, Path("docs/reports/topology-audit-auto.md"))

    def test_pipeline_can_rewrite_automated_report(self):
        metrics = {
            "input_nodes": 0,
            "output_nodes": 0,
            "input_edges": 0,
            "output_edges": 0,
            "shared_osm_junction_nodes": 0,
            "shared_junction_nodes_in_edges": 0,
            "t_junctions_with_shared_node": 0,
            "new_edge_splits": 0,
            "shared_osm_nodes_across_levels": 0,
            "barrier_nodes_on_edges": 0,
        }
        audit = {
            "different_level": 0,
            "shared_nodes_across_levels": [],
            "t_without_node": [],
            "crossings_without_node": [],
            "different_level_crossings": [],
        }
        with TemporaryDirectory() as directory:
            root = Path(directory)
            input_path = root / "input.geojson"
            pbf_path = root / "source.osm.pbf"
            report_path = root / "topology-audit-auto.md"
            access_path = root / "access.csv"
            barriers_path = root / "barriers.csv"
            for path in (input_path, pbf_path, access_path, barriers_path):
                path.write_text("", encoding="utf-8")
            args = [
                "--input", str(input_path), "--pbf", str(pbf_path),
                "--output-edges", str(root / "edges.geojson"),
                "--output-nodes", str(root / "nodes.geojson"),
                "--report", str(report_path),
                "--access-decisions", str(access_path),
                "--barriers", str(barriers_path),
            ]
            with (
                patch("scripts.build_topology.PBFCollector"),
                patch("scripts.build_topology.load_edges", return_value=[]),
                patch("scripts.build_topology.split_edges", return_value=([], [], metrics)),
                patch("scripts.build_topology.geometric_audit", return_value=audit),
                patch(
                    "scripts.build_topology.access_counts",
                    return_value=Counter(unknown=0, allowed=0, prohibited=0, conditional=0),
                ),
                patch("scripts.build_topology.related_barriers", return_value=[]),
                patch("scripts.build_topology.write_vector"),
            ):
                self.assertEqual(main(args), 0)
                first_content = report_path.read_text(encoding="utf-8")
                report_path.write_text("stale", encoding="utf-8")
                self.assertEqual(main(args), 0)

            self.assertEqual(report_path.read_text(encoding="utf-8"), first_content)

    def test_pipeline_rejects_protected_reports(self):
        reports = Path(__file__).resolve().parents[1] / "docs/reports"
        for name in (
            "topology-audit-review.md",
            "topology-audit-archive.md",
            "topology-audit.md",
        ):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "protected report"):
                main([
                    "--input", "missing.geojson",
                    "--pbf", "missing.osm.pbf",
                    "--report", str(reports / name),
                ])

    def test_auto_report_excludes_manual_review(self):
        root = Path(__file__).resolve().parents[1] / "docs/reports"
        report = (root / "topology-audit-auto.md").read_text(encoding="utf-8")

        self.assertNotIn("Phân tích chi tiết 56 node", report)
        self.assertNotIn("35 node confirmed", report)
        self.assertNotIn("19 node candidate", report)
        self.assertNotIn("Kết luận audit sau review", report)

    def test_manual_review_conclusions_are_preserved(self):
        root = Path(__file__).resolve().parents[1] / "docs/reports"
        review = (root / "topology-audit-review.md").read_text(encoding="utf-8")

        self.assertIn("35 node confirmed (cấp dữ liệu OSM)", review)
        self.assertIn("19 node candidate và 2 node unresolved", review)
        self.assertIn("| **Tổng** | **35** | **19** | **2** | **56** |", review)
        self.assertIn(
            "không phải xác nhận khảo sát thực địa và không phải lệnh nối node",
            review,
        )
        self.assertIn("không sửa code, không đổi tọa độ", review)


class RealTopologyOutputTests(unittest.TestCase):
    """Validate the tracked topology outputs regenerated from the Hòa Lạc PBF."""

    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        cls.edges = gpd.read_file(root / "data/processed/hoa-lac-topology-edges.geojson")
        cls.nodes = gpd.read_file(root / "data/processed/hoa-lac-topology-nodes.geojson")
        cls.source = gpd.read_file(root / "data/processed/hoa-lac-valid.geojson")

    def test_edges_reference_existing_nodes_with_matching_geometry(self):
        self.assertEqual(self.edges.crs.to_epsg(), 4326)
        self.assertEqual(self.nodes.crs.to_epsg(), 4326)
        expected_columns = {
            "osm_id",
            "part_id",
            "zone",
            "highway",
            "tags_json",
            "is_clipped",
            "length_m",
            "from_node_id",
            "to_node_id",
            "geometry",
        }
        self.assertEqual(set(self.edges.columns), expected_columns)
        self.assertFalse(self.edges["from_node_id"].isna().any())
        self.assertFalse(self.edges["to_node_id"].isna().any())

        node_points = {
            row.topology_node_id: row.geometry for row in self.nodes.itertuples()
        }
        self.assertEqual(len(node_points), len(self.nodes))
        self.assertFalse(self.nodes["topology_node_id"].duplicated().any())
        for row in self.edges.itertuples():
            self.assertIn(row.from_node_id, node_points)
            self.assertIn(row.to_node_id, node_points)
            for node_ref, coordinate in (
                (row.from_node_id, row.geometry.coords[0]),
                (row.to_node_id, row.geometry.coords[-1]),
            ):
                point = Point(coordinate)
                node_point = node_points[node_ref]
                self.assertAlmostEqual(point.x, node_point.x, places=8)
                self.assertAlmostEqual(point.y, node_point.y, places=8)
                self.assertAlmostEqual(point.z if point.has_z else 0.0, 0.0, places=8)

    def test_node_identity_keeps_osm_ids_and_levels_separate(self):
        osm_nodes = self.nodes[self.nodes["osm_node_ids"] != ""]
        self.assertGreater(len(osm_nodes), 0)
        self.assertTrue(osm_nodes["osm_node_ids"].str.fullmatch(r"\d+").all())
        for osm_id, group in osm_nodes.groupby("osm_node_ids"):
            levels = list(zip(group["bridge"], group["tunnel"], group["layer"]))
            self.assertEqual(len(levels), len(set(levels)), f"duplicate level for {osm_id}")
        # OSM nodes at identical coordinates/level must remain distinct when IDs differ.
        keyed = osm_nodes.assign(
            _coord=osm_nodes.geometry.apply(lambda geom: (round(geom.x, 8), round(geom.y, 8)))
        )
        for _, group in keyed.groupby(["_coord", "bridge", "tunnel", "layer"]):
            self.assertEqual(
                group["osm_node_ids"].nunique(),
                len(group),
                "two different OSM node IDs were merged at the same coordinate/level",
            )

    def test_synthetic_ids_are_deterministic_and_not_shared_between_ways(self):
        synthetic = self.nodes[
            self.nodes["topology_node_id"].str.startswith("coord/way/")
        ]
        self.assertGreater(len(synthetic), 0)
        self.assertTrue((synthetic["osm_node_ids"] == "").all())
        self.assertTrue(synthetic["osm_way_ids"].str.fullmatch(r"\d+").all())
        metric = synthetic.to_crs("EPSG:32648")
        pattern = re.compile(
            r"^coord/way/(\d+)/([0-9.]+),([0-9.]+)@([^:]*):([^:]*):(.+)$"
        )
        for row in metric.itertuples():
            match = pattern.fullmatch(row.topology_node_id)
            self.assertIsNotNone(match, row.topology_node_id)
            assert match is not None
            way_id, x_key, y_key, bridge, tunnel, layer = match.groups()
            self.assertEqual(way_id, str(row.osm_way_ids))
            self.assertAlmostEqual(float(x_key), row.geometry.x, places=5)
            self.assertAlmostEqual(float(y_key), row.geometry.y, places=5)
            self.assertEqual((bridge, tunnel, layer), (row.bridge, row.tunnel, row.layer))

        nodes_by_id = self.nodes.set_index("topology_node_id")
        for row in self.edges.itertuples():
            way_id = row.osm_id.split("/", 1)[1]
            for node_ref in (row.from_node_id, row.to_node_id):
                if node_ref.startswith("coord/way/"):
                    self.assertTrue(node_ref.startswith(f"coord/way/{way_id}/"))
                    self.assertEqual(str(nodes_by_id.loc[node_ref, "osm_way_ids"]), way_id)

    def test_raw_fields_and_lengths_are_preserved(self):
        self.assertEqual(set(self.edges["osm_id"]), set(self.source["osm_id"]))
        source_tags = dict(zip(self.source["osm_id"], self.source["tags_json"]))
        for row in self.edges.itertuples():
            self.assertIn(row.osm_id, source_tags)
            self.assertEqual(row.tags_json, source_tags[row.osm_id])
            tags = (
                row.tags_json
                if isinstance(row.tags_json, dict)
                else json.loads(row.tags_json)
            )
            self.assertIsInstance(tags, dict)
            self.assertGreater(len(tags), 0)
        for osm_id, group in self.edges.groupby("osm_id"):
            self.assertEqual(sorted(group["part_id"].tolist()), list(range(len(group))))
        self.assertTrue((self.edges["length_m"] > 0).all())
        metric_edges = self.edges.to_crs("EPSG:32648")
        self.assertTrue(
            ((metric_edges.geometry.length - metric_edges["length_m"]).abs() < 1e-4).all()
        )
        self.assertFalse(self.edges["zone"].isna().any())
        self.assertFalse(self.edges["highway"].isna().any())


if __name__ == "__main__":
    unittest.main()
