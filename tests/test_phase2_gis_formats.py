import csv
import gzip
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from engine.formats.adjacency import (
    DirectedEdge,
    edges_from_way,
    read_adjacency,
    write_adjacency,
)
from engine.formats.dimacs import parse_co, parse_gr
from engine.formats.gis import SchemaError, validate_record
from engine.formats.gtfs import normalize_gtfs

FIXTURES = Path(__file__).parent / "fixtures"


class SchemaTests(unittest.TestCase):
    def test_schema_cases_accept_and_reject_expected_records(self):
        cases = json.loads((FIXTURES / "gis" / "schema-cases.json").read_text(encoding="utf-8"))["cases"]
        for case in cases:
            with self.subTest(case=case["name"]):
                if case["valid"]:
                    validate_record(case["record"], case["definition"])
                else:
                    with self.assertRaises(SchemaError):
                        validate_record(case["record"], case["definition"])

    def test_out_of_range_wgs84_coordinate_is_rejected(self):
        record = json.loads((FIXTURES / "gis" / "schema-cases.json").read_text(encoding="utf-8"))["cases"][0]["record"]
        record["geometry"]["coordinates"][0][0] = 200.0
        with self.assertRaisesRegex(SchemaError, "outside WGS84"):
            validate_record(record)


class AdjacencyTests(unittest.TestCase):
    metadata = {
        "dataset_id": "hoa-lac",
        "snapshot_id": "osm-hoa-lac-2026-12-13",
        "schema_version": "1",
        "crs": "EPSG:4326",
    }
    nodes = [40, 10, 20, 30]
    edges = [
        DirectedEdge(10, 20, 100, 1, 0),
        DirectedEdge(20, 30, 100, 1, 1),
        DirectedEdge(30, 40, 200, 1, 0),
        DirectedEdge(40, 30, 200, -1, 0),
        DirectedEdge(20, 10, 300, -1, 0),
    ]

    def test_roundtrip_preserves_direction_source_ids_and_edge_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "graph.hrag"
            write_adjacency(path, self.nodes, self.edges, self.metadata)
            graph = read_adjacency(path)

        self.assertEqual(graph.metadata, self.metadata)
        self.assertEqual(graph.node_ids, (10, 20, 30, 40))
        self.assertEqual(
            [(edge.from_node, edge.to_node, edge.way_id, edge.direction, edge.segment) for edge in graph.edges],
            [
                (10, 20, 100, 1, 0),
                (20, 10, 300, -1, 0),
                (20, 30, 100, 1, 1),
                (30, 40, 200, 1, 0),
                (40, 30, 200, -1, 0),
            ],
        )
        self.assertEqual(
            [(edge.to_node, edge.way_id, edge.direction) for edge in graph.neighbors(20)],
            [(10, 300, -1), (30, 100, 1)],
        )
        self.assertEqual([edge.to_node for edge in graph.neighbors(10)], [20])
        self.assertEqual([edge.to_node for edge in graph.neighbors(40)], [30])
        with self.assertRaises(KeyError):
            graph.neighbors(999)

    def test_writer_is_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            first, second = Path(tmp) / "a.hrag", Path(tmp) / "b.hrag"
            write_adjacency(first, self.nodes, self.edges, self.metadata)
            write_adjacency(second, reversed(self.nodes), reversed(self.edges), self.metadata)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            self.assertEqual(hashlib.sha256(first.read_bytes()).hexdigest(), hashlib.sha256(second.read_bytes()).hexdigest())

    def test_invalid_edges_and_metadata_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "graph.hrag"
            cases = [
                [DirectedEdge(10, 10, 100)],
                [DirectedEdge(10, 99, 100)],
                [DirectedEdge(10, 20, 0)],
                [DirectedEdge(10, 20, 100, 0)],
                [DirectedEdge(10, 20, 100, 1.0)],
                [DirectedEdge(10, 20, 100, 1, -1)],
                [DirectedEdge(10, 20, 100), DirectedEdge(10, 20, 100)],
            ]
            for edges in cases:
                with self.subTest(edges=edges), self.assertRaises(ValueError):
                    write_adjacency(path, self.nodes, edges, self.metadata)
            with self.assertRaises(ValueError):
                write_adjacency(path, self.nodes, self.edges, {**self.metadata, "snapshot_id": ""})

    def test_truncated_or_bad_magic_files_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "graph.hrag"
            write_adjacency(path, self.nodes, self.edges, self.metadata)
            raw = path.read_bytes()
            path.write_bytes(raw[:-1])
            with self.assertRaisesRegex(ValueError, "file size"):
                read_adjacency(path)
            path.write_bytes(b"BAD!" + raw[4:])
            with self.assertRaisesRegex(ValueError, "magic"):
                read_adjacency(path)

    def test_edges_from_way_respects_explicit_oneway_only(self):
        forward = edges_from_way([1, 2, 3], 500, "yes")
        reverse = edges_from_way([1, 2, 3], 500, "-1")
        both = edges_from_way([1, 2, 3], 500, "no")
        self.assertEqual([(edge.from_node, edge.to_node, edge.segment) for edge in forward], [(1, 2, 0), (2, 3, 1)])
        self.assertEqual([(edge.from_node, edge.to_node, edge.segment) for edge in reverse], [(2, 1, 0), (3, 2, 1)])
        self.assertEqual(len(both), 4)
        self.assertEqual({edge.direction for edge in both}, {-1, 1})
        loop = edges_from_way([1, 2, 3, 1], 500, "yes")
        self.assertEqual([(edge.from_node, edge.to_node) for edge in loop], [(1, 2), (2, 3), (3, 1)])
        with self.assertRaises(ValueError):
            edges_from_way([1, 2], 500, "alternating")


class GtfsTests(unittest.TestCase):
    def make_feed(self, base: Path) -> Path:
        files = {
            "agency.txt": "agency_id,agency_name,agency_url,agency_timezone\nA,Hanoi Bus,https://example.org,Asia/Ho_Chi_Minh\n",
            "stops.txt": (
                "stop_id,stop_name,stop_desc,stop_lat,stop_lon,zone_id,stop_url\n"
                "S1,Stop 1,,21.001,105.501,,\n"
                "S2,Stop 2,,21.002,105.502,,\n"
                "S3,Stop 3,,21.003,105.503,,\n"
            ),
            "routes.txt": (
                "route_id,agency_id,route_short_name,route_long_name,route_desc,route_type,route_url,route_color,route_text_color\n"
                "R1,A,01,Route One,desc,3,,,\n"
            ),
            "trips.txt": (
                "route_id,service_id,trip_id,trip_headsign,direction_id,block_id,shape_id\n"
                "R1,WK,T1,Outbound,0,,\n"
                "R1,WK,T2,Outbound,1,,\n"
            ),
            "stop_times.txt": (
                "trip_id,arrival_time,departure_time,stop_id,stop_sequence,stop_headsign,pickup_type,drop_off_type,shape_dist_traveled\n"
                "T1,24:00:00,24:00:00,S1,1,,0,0,\n"
                "T1,24:05:00,24:05:00,S2,2,,0,0,\n"
                "T1,24:10:00,24:10:00,S3,3,,0,0,\n"
                "T2,25:00:00,25:00:00,S1,1,,0,0,\n"
            ),
            "calendar.txt": (
                "service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\n"
                "WK,1,1,1,1,1,0,0,20180101,20181231\n"
            ),
            "calendar_dates.txt": "service_id,date,exception_type\nWK,20180102,2\n",
        }
        path = base / "feed.zip"
        import zipfile

        with zipfile.ZipFile(path, "w") as archive:
            for name, content in files.items():
                archive.writestr(name, content)
        return path

    def test_normalization_keeps_rows_and_parses_gtfs_times(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            feed = self.make_feed(base)
            summary = normalize_gtfs(feed, base / "out")

            self.assertEqual(summary["tables"]["stops"]["rows"], 3)
            self.assertEqual(summary["tables"]["stop_times"]["rows"], 4)
            self.assertTrue((base / "out" / "calendar_dates.txt").exists())
            with (base / "out" / "stop_times.txt").open(encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(rows[0]["arrival_time"], "24:00:00")
            self.assertEqual(rows[0]["arrival_sec"], "86400")
            self.assertEqual(rows[1]["departure_sec"], "86700")
            self.assertEqual(rows[3]["arrival_sec"], "90000")
            self.assertEqual(rows[0]["stop_sequence"], "1")
            with (base / "out" / "routes.txt").open(encoding="utf-8", newline="") as handle:
                route = next(csv.DictReader(handle))
            self.assertEqual(route["route_desc"], "desc")

    def test_invalid_references_and_times_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            feed = self.make_feed(base)
            import zipfile

            with zipfile.ZipFile(feed) as archive:
                files = {name: archive.read(name) for name in archive.namelist()}
            files["stop_times.txt"] = files["stop_times.txt"].replace(b"S1,1", b"S9,1")
            bad = base / "bad.zip"
            with zipfile.ZipFile(bad, "w") as archive:
                for name, content in files.items():
                    archive.writestr(name, content)
            with self.assertRaisesRegex(ValueError, "unknown stop_id"):
                normalize_gtfs(bad, base / "bad-out")

    def test_missing_required_table_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            feed = self.make_feed(base)
            import zipfile

            with zipfile.ZipFile(feed) as archive:
                files = {name: archive.read(name) for name in archive.namelist() if name != "calendar.txt"}
            bad = base / "bad.zip"
            with zipfile.ZipFile(bad, "w") as zip_handle:
                for name, content in files.items():
                    zip_handle.writestr(name, content)
            with self.assertRaisesRegex(ValueError, "missing required tables"):
                normalize_gtfs(bad, base / "bad-out")


class DimacsTests(unittest.TestCase):
    def test_weighted_graph_and_gzip_roundtrip(self):
        graph_text = "c test\np sp 4 5\na 1 2 7\na 2 3 0\na 3 4 11\na 4 1 3\na 1 4 20\n"
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            plain, compressed = base / "x.gr", base / "x.gr.gz"
            plain.write_text(graph_text, encoding="utf-8")
            with gzip.open(compressed, "wt", encoding="utf-8") as handle:
                handle.write(graph_text)
            for path in (plain, compressed):
                with self.subTest(path=path.name):
                    graph = parse_gr(path)
                    self.assertEqual((graph.problem, graph.node_count, graph.arc_count), ("sp", 4, 5))
                    self.assertEqual([(arc.source, arc.target, arc.weight) for arc in graph.arcs], [(1, 2, 7), (2, 3, 0), (3, 4, 11), (4, 1, 3), (1, 4, 20)])

    def test_invalid_dimacs_records_are_rejected(self):
        cases = [
            "p sp 2 2\na 1 2 1\n",
            "p sp 2 1\na 1 2 -1\n",
            "p sp 2 1\na 1 3 1\n",
            "a 1 2 1\n",
            "p sp 2 1\nx 1 2 1\n",
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.gr"
            for text in cases:
                with self.subTest(text=text), self.assertRaises(ValueError):
                    path.write_text(text, encoding="utf-8")
                    parse_gr(path)

    def test_coordinates_are_parsed_and_counted(self):
        text = "c coords\np aux sp co 2\nv 1 105.5 21.0\nv 2 105.6 21.1\n"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x.co"
            path.write_text(text, encoding="utf-8")
            coordinates = parse_co(path)
        self.assertEqual(coordinates.node_count, 2)
        self.assertEqual(coordinates.coordinates, ((1, 105.5, 21.0), (2, 105.6, 21.1)))
