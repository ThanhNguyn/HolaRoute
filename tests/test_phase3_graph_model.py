import csv
import json
import math
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from engine.graph.access.policy import MODES, AccessDecision, evaluate_access
from engine.graph.build import (
    SourceWay,
    build_graph,
    layer_from_tags,
    load_inventory_ways,
)
from engine.graph.model import (
    Graph,
    GraphInvariantError,
    Node,
    POI,
    VirtualSnapNode,
    haversine_m,
    utm_length_m,
    validate_graph,
)

FIXTURES = Path(__file__).parent / "fixtures" / "graph"
MODEL_CASES = json.loads((FIXTURES / "model-cases.json").read_text(encoding="utf-8"))


def fixture_ways():
    ways = []
    for item in MODEL_CASES["ways"]:
        ways.append(
            SourceWay(
                osm_way_id=item["osm_way_id"],
                node_ids=tuple(item["node_ids"]),
                lon_lats=tuple((lon, lat) for lon, lat in item["coordinates"]),
                tags=dict(item["tags"]),
                evidence_status=item.get("evidence_status", "unknown"),
            )
        )
    return ways


def fixture_graph(verified_access=False):
    return build_graph(
        fixture_ways(),
        dataset_id="hoa-lac",
        snapshot_id="test-snap",
        verified_access=verified_access,
    )


def minimal_graph():
    geometry = ((105.5, 21.0), (105.501, 21.0))
    length = utm_length_m(geometry)
    nodes = {
        "osm:node/1": Node("osm:node/1", 105.5, 21.0, "endpoint", 0, "osm:node/1", "osm_only"),
        "osm:node/2": Node("osm:node/2", 105.501, 21.0, "endpoint", 0, "osm:node/2", "osm_only"),
    }
    access = {
        mode: evaluate_access({"highway": "residential"}, mode, "forward") for mode in MODES
    }
    edge = EdgeFactory.make(
        id="osm:way/1#seg/0:f",
        from_node="osm:node/1",
        to_node="osm:node/2",
        geometry=geometry,
        length_m=length,
        access=access,
    )
    return Graph(dataset_id="dataset", snapshot_id="snapshot", nodes=nodes, edges={edge.id: edge})


class EdgeFactory:
    @staticmethod
    def make(**overrides):
        from engine.graph.model import Edge

        values = {
            "id": "osm:way/1#seg/0:f",
            "from_node": "osm:node/1",
            "to_node": "osm:node/2",
            "geometry": ((105.5, 21.0), (105.501, 21.0)),
            "source_way_ids": ("osm:way/1",),
            "direction": 1,
            "layer": 0,
            "length_m": utm_length_m(((105.5, 21.0), (105.501, 21.0))),
            "access": {
                mode: evaluate_access({"highway": "residential"}, mode, "forward") for mode in MODES
            },
            "segment": 0,
            "evidence_status": "osm_only",
            "source_ref": "osm:way/1#seg/0",
        }
        values.update(overrides)
        return Edge(**values)


class GraphBuildTests(unittest.TestCase):
    def test_fixture_builds_expected_canonical_graph(self):
        result = fixture_graph(verified_access=False)
        graph = result.graph
        self.assertEqual(len(graph.nodes), 15)
        self.assertEqual(len(graph.edges), 18)
        self.assertEqual(len(result.dropped_ways), 3)
        reasons = dict(result.dropped_ways)
        self.assertEqual(reasons["osm:way/1007"], "HIGHWAY_NOT_CURRENT")
        self.assertEqual(reasons["osm:way/1008"], "PLANNED_2019_EXCLUDED")
        self.assertEqual(reasons["osm:way/1009"], "HIGHWAY_NOT_CURRENT")

        self.assertEqual(graph.nodes["osm:node/21"].kind, "intersection")
        self.assertEqual(graph.nodes["osm:node/11"].kind, "connector")
        self.assertEqual(graph.nodes["osm:node/61"].kind, "connector")
        self.assertEqual(graph.nodes["osm:node/10"].kind, "endpoint")
        self.assertEqual(graph.nodes["osm:node/22"].kind, "endpoint")
        self.assertEqual(graph.nodes["osm:node/50"].layer, 1)
        self.assertEqual(graph.nodes["osm:node/60"].layer, -1)

        forward = graph.edges["osm:way/1005#seg/0:f"]
        backward = graph.edges["osm:way/1005#seg/0:b"]
        self.assertEqual(forward.direction, 1)
        self.assertEqual(backward.direction, -1)
        self.assertEqual(forward.layer, 1)
        self.assertEqual(forward.from_node, "osm:node/50")
        self.assertEqual(forward.to_node, "osm:node/51")
        self.assertEqual(backward.from_node, "osm:node/51")
        self.assertEqual(backward.to_node, "osm:node/50")
        self.assertEqual(forward.geometry, tuple(reversed(backward.geometry)))
        self.assertEqual(forward.length_m, backward.length_m)
        self.assertEqual(forward.source_way_ids, ("osm:way/1005",))
        self.assertEqual(forward.source_ref, "osm:way/1005#seg/0")
        self.assertEqual(forward.segment, 0)
        self.assertEqual(forward.evidence_status, "osm_only")
        tunnel_edges = [edge for edge in graph.edges.values() if "way/1006" in edge.id]
        self.assertEqual(len(tunnel_edges), 4)
        self.assertTrue(all(edge.layer == -1 for edge in tunnel_edges))

    def test_verified_access_profiles_keep_oneway_and_twoway_directions(self):
        graph = fixture_graph(verified_access=True).graph
        oneway_f = graph.edges["osm:way/1001#seg/0:f"]
        oneway_b = graph.edges["osm:way/1001#seg/0:b"]
        self.assertEqual(oneway_f.access["motorcar"].state, "allowed")
        self.assertEqual(oneway_b.access["motorcar"].state, "prohibited")
        self.assertEqual(oneway_f.access["foot"].state, "allowed")
        self.assertEqual(oneway_b.access["foot"].state, "allowed")

        footway = graph.edges["osm:way/1003#seg/0:f"]
        self.assertEqual(footway.access["foot"].state, "allowed")
        self.assertEqual(footway.access["motorcycle"].state, "prohibited")

        barrier = graph.edges["osm:way/1004#seg/0:f"]
        self.assertEqual(barrier.access["foot"].state, "unknown")
        self.assertIn("BARRIER_REQUIRES_ENTRANCE", barrier.access["foot"].reason_codes)

        twoway = graph.edges["osm:way/1002#seg/0:f"]
        self.assertEqual(twoway.access["motorcar"].state, "allowed")

    def test_unverified_graph_never_marks_allowed(self):
        graph = fixture_graph(verified_access=False).graph
        for edge in graph.edges.values():
            for mode in MODES:
                decision = edge.access[mode]
                self.assertNotEqual(decision.state, "allowed")
                if decision.trace and decision.trace[-1].reason_code == "BARRIER_REQUIRES_ENTRANCE":
                    continue

    def test_node_barriers_and_verified_entrances(self):
        ways = [
            SourceWay(2001, (101, 102), ((105.52, 21.02), (105.521, 21.02)), {"highway": "residential"}),
            SourceWay(2002, (102, 103), ((105.521, 21.02), (105.522, 21.02)), {"highway": "residential"}),
        ]
        barriers = {102: {"barrier": "gate"}}
        gated = build_graph(
            ways,
            dataset_id="d",
            snapshot_id="s",
            verified_access=True,
            barrier_nodes=barriers,
        )
        node = gated.graph.nodes["osm:node/102"]
        self.assertEqual(node.kind, "access_point")
        for edge in gated.graph.edges.values():
            self.assertEqual(edge.access["motorcar"].state, "unknown")
            self.assertIn("BARRIER_REQUIRES_ENTRANCE", edge.access["motorcar"].reason_codes)

        entered = build_graph(
            ways,
            dataset_id="d",
            snapshot_id="s",
            verified_access=True,
            barrier_nodes=barriers,
            valid_entrance_nodes=(102,),
        )
        for edge in entered.graph.edges.values():
            self.assertEqual(edge.access["motorcar"].state, "allowed")

        bollard = build_graph(
            ways,
            dataset_id="d",
            snapshot_id="s",
            verified_access=True,
            barrier_nodes={101: {"barrier": "bollard"}},
        )
        edge = bollard.graph.edges["osm:way/2001#seg/0:f"]
        self.assertEqual(edge.access["foot"].state, "allowed")
        self.assertEqual(edge.access["motorcycle"].state, "unknown")
        self.assertEqual(edge.access["motorcar"].state, "prohibited")

    def test_way_barrier_with_entrance_on_endpoint(self):
        ways = [
            SourceWay(
                2100,
                (301, 302),
                ((105.53, 21.03), (105.531, 21.03)),
                {"highway": "residential", "barrier": "gate"},
            )
        ]
        no_entrance = build_graph(
            ways, dataset_id="d", snapshot_id="s", verified_access=True
        )
        self.assertEqual(
            no_entrance.graph.edges["osm:way/2100#seg/0:f"].access["foot"].state, "unknown"
        )
        with_entrance = build_graph(
            ways,
            dataset_id="d",
            snapshot_id="s",
            verified_access=True,
            valid_entrance_nodes=(301,),
        )
        self.assertEqual(
            with_entrance.graph.edges["osm:way/2100#seg/0:f"].access["foot"].state, "allowed"
        )

    def test_shared_node_layer_is_max_but_coordinate_conflict_is_error(self):
        ways = fixture_ways() + [
            SourceWay(
                1011,
                (21, 23),
                ((105.504, 21.001), (105.504, 21.002)),
                {"highway": "residential", "bridge": "yes", "layer": "1"},
            )
        ]
        graph = build_graph(ways, dataset_id="d", snapshot_id="s").graph
        self.assertEqual(graph.nodes["osm:node/21"].layer, 1)

        conflicting = fixture_ways() + [
            SourceWay(
                1012,
                (21, 24),
                ((105.5041, 21.001), (105.5051, 21.001)),
                {"highway": "service"},
            )
        ]
        with self.assertRaisesRegex(GraphInvariantError, "conflicting coordinates"):
            build_graph(conflicting, dataset_id="d", snapshot_id="s")

    def test_separate_poi_and_virtual_snap_nodes(self):
        entities = MODEL_CASES["separate_entities"]
        pois = [POI(**item) for item in entities["pois"]]
        snaps = [VirtualSnapNode(**item) for item in entities["virtual_snap_nodes"]]
        graph = build_graph(
            fixture_ways(),
            dataset_id="d",
            snapshot_id="s",
            pois=pois,
            virtual_snap_nodes=snaps,
        ).graph
        self.assertIn("poi:library", graph.pois)
        self.assertNotIn("poi:library", graph.nodes)
        self.assertIn("snap:way-1002-mid", graph.virtual_snap_nodes)
        self.assertNotIn("snap:way-1002-mid", graph.nodes)
        self.assertEqual(graph.virtual_snap_nodes["snap:way-1002-mid"].target_id, "osm:node/20")
        with self.assertRaisesRegex(GraphInvariantError, "duplicate POI"):
            build_graph(fixture_ways(), dataset_id="d", snapshot_id="s", pois=pois + pois)
        with self.assertRaisesRegex(GraphInvariantError, "duplicate virtual snap"):
            build_graph(
                fixture_ways(), dataset_id="d", snapshot_id="s", virtual_snap_nodes=snaps + snaps
            )

    def test_empty_ways_and_invalid_source_ways_are_rejected(self):
        with self.assertRaises(GraphInvariantError):
            build_graph([], dataset_id="d", snapshot_id="s")
        base = SourceWay(1, (1, 2), ((105.5, 21.0), (105.501, 21.0)), {"highway": "residential"})
        invalid = [
            replace(base, osm_way_id=0),
            replace(base, osm_way_id="x"),
            replace(base, node_ids=(1,)),
            replace(base, lon_lats=((105.5, 21.0),)),
            replace(base, node_ids=(0, 2)),
            replace(base, node_ids=(1, 1)),
            replace(base, lon_lats=((105.5, 21.0), (105.5, 21.0))),
            replace(base, lon_lats=((181.0, 21.0), (105.501, 21.0))),
            replace(base, lon_lats=((105.5, 91.0), (105.501, 21.0))),
        ]
        for way in invalid:
            with self.subTest(way=way), self.assertRaises(ValueError):
                build_graph([way], dataset_id="d", snapshot_id="s")

    def test_layer_from_tags(self):
        self.assertEqual(layer_from_tags({"layer": "2"}), 2)
        self.assertEqual(layer_from_tags({"layer": "-1"}), -1)
        self.assertEqual(layer_from_tags({"layer": "1.4"}), 1)
        self.assertEqual(layer_from_tags({"layer": "abc", "bridge": "viaduct"}), 1)
        self.assertEqual(layer_from_tags({"tunnel": "building_passage"}), -1)
        self.assertEqual(layer_from_tags({"bridge": "no"}), 0)
        self.assertEqual(layer_from_tags({}), 0)

    def test_load_inventory_ways_raw_tags_and_column_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "inventory.csv"
            columns = [
                "osm_way_id",
                "node_ids",
                "geometry_wgs84",
                "raw_tags_json",
                "highway",
                "provenance_status",
            ]
            rows = [
                {
                    "osm_way_id": "1",
                    "node_ids": json.dumps([1, 2]),
                    "geometry_wgs84": json.dumps(
                        {"type": "LineString", "coordinates": [[105.5, 21.0], [105.501, 21.0]]}
                    ),
                    "raw_tags_json": json.dumps({"highway": "footway", "access": None}),
                    "highway": "residential",
                    "provenance_status": "osm_only",
                },
                {
                    "osm_way_id": "2",
                    "node_ids": json.dumps([2, 3]),
                    "geometry_wgs84": json.dumps(
                        {"type": "LineString", "coordinates": [[105.501, 21.0], [105.502, 21.0]]}
                    ),
                    "raw_tags_json": "",
                    "highway": "service",
                    "provenance_status": "planned_2019",
                },
            ]
            with path.open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=columns)
                writer.writeheader()
                writer.writerows(rows)
            ways, name = load_inventory_ways(path)
        self.assertEqual(name, "inventory.csv")
        self.assertEqual(ways[0].tags["highway"], "footway")
        self.assertNotIn("access", ways[0].tags)
        self.assertEqual(ways[0].tags["provenance_status"], "osm_only")
        self.assertEqual(ways[1].tags["highway"], "service")
        self.assertEqual(ways[1].tags["provenance_status"], "planned_2019")

    def test_load_inventory_ways_rejects_bad_geometry(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "inventory.csv"
            bad_geometries = [
                {"type": "Point", "coordinates": [105.5, 21.0]},
                {"type": "LineString", "coordinates": [[105.5, 21.0]]},
            ]
            for index, geometry in enumerate(bad_geometries, start=1):
                with path.open("w", encoding="utf-8", newline="") as handle:
                    writer = csv.writer(handle)
                    writer.writerow(["osm_way_id", "node_ids", "geometry_wgs84", "raw_tags_json"])
                    writer.writerow([str(index), json.dumps([1, 2]), json.dumps(geometry), "{}"])
                with self.assertRaises(ValueError):
                    load_inventory_ways(path)

class GraphInvariantTests(unittest.TestCase):
    def assert_invariant(self, graph, pattern, **kwargs):
        with self.assertRaisesRegex(GraphInvariantError, pattern):
            validate_graph(graph, **kwargs)

    def test_minimal_graph_is_valid(self):
        graph = minimal_graph()
        validate_graph(graph)
        graph.validate()
        self.assertEqual(haversine_m(105.5, 21.0, 105.5, 21.0), 0.0)
        self.assertAlmostEqual(
            haversine_m(105.5, 21.0, 105.5, 22.0), math.pi * 6_371_000.0 / 180.0, places=6
        )
        self.assertGreater(haversine_m(0.0, 90.0, 180.0, -90.0), 20_000_000.0)
        geom = ((105.5, 21.0), (105.501, 21.0))
        self.assertEqual(utm_length_m(geom), utm_length_m(tuple(reversed(geom))))
        self.assertTrue(100.0 < utm_length_m(geom) < 110.0)
        self.assertEqual(utm_length_m(((105.5, 21.0),)), 0.0)

    def test_graph_level_invariants(self):
        for kwargs, pattern in [
            ({"dataset_id": " "}, "dataset_id and snapshot_id"),
            ({"snapshot_id": ""}, "dataset_id and snapshot_id"),
            ({"crs": "EPSG:3857"}, "EPSG:4326"),
            ({"schema_version": "old-schema"}, "unsupported graph schema version"),
        ]:
            graph = minimal_graph()
            for key, value in kwargs.items():
                setattr(graph, key, value)
            with self.subTest(kwargs=kwargs):
                self.assert_invariant(graph, pattern)

    def test_node_invariants(self):
        cases = [
            ("renamed", lambda g: g.nodes.__setitem__("osm:node/9", g.nodes["osm:node/1"]), "does not match node.id"),
            ("kind", lambda g: g.nodes.__setitem__("osm:node/1", replace(g.nodes["osm:node/1"], kind="junction")), "invalid kind"),
            ("layer_bool", lambda g: g.nodes.__setitem__("osm:node/1", replace(g.nodes["osm:node/1"], layer=True)), "layer must be an integer"),
            ("layer_str", lambda g: g.nodes.__setitem__("osm:node/1", replace(g.nodes["osm:node/1"], layer="0")), "layer must be an integer"),
            ("source_ref", lambda g: g.nodes.__setitem__("osm:node/1", replace(g.nodes["osm:node/1"], source_ref="badref")), "invalid source reference"),
            ("evidence", lambda g: g.nodes.__setitem__("osm:node/1", replace(g.nodes["osm:node/1"], evidence_status=" ")), "evidence_status is required"),
            ("snappable", lambda g: g.nodes.__setitem__("osm:node/1", replace(g.nodes["osm:node/1"], snappable=1)), "snappable must be bool"),
        ]
        for name, mutate, pattern in cases:
            with self.subTest(name=name):
                graph = minimal_graph()
                mutate(graph)
                self.assert_invariant(graph, pattern)
        for lon, lat in ((181.0, 21.0), (105.5, -91.0), (float("nan"), 21.0), (True, 21.0)):
            with self.subTest(lon=lon, lat=lat):
                graph = minimal_graph()
                graph.nodes["osm:node/1"] = replace(graph.nodes["osm:node/1"], lon=lon, lat=lat)
                self.assert_invariant(graph, "invalid lon/lat")

    def test_poi_and_virtual_snap_invariants(self):
        poi = POI("poi:1", 105.5, 21.0, "X", "vnu:poi/1", "osm_only")
        snap = VirtualSnapNode("snap:1", 105.5, 21.0, "osm:node/1", "derived:snap/1", "unknown")
        cases = [
            ("poi_mismatch", lambda g: g.pois.__setitem__("poi:2", poi), "does not match id"),
            ("poi_source", lambda g: g.pois.__setitem__("poi:1", replace(poi, source_ref="")), "source reference must be non-empty"),
            ("poi_collision", lambda g: g.pois.__setitem__("osm:node/1", replace(poi, id="osm:node/1")), "must not be a graph node"),
            ("snap_mismatch", lambda g: g.virtual_snap_nodes.__setitem__("snap:2", snap), "does not match id"),
            ("snap_source", lambda g: g.virtual_snap_nodes.__setitem__("snap:1", replace(snap, source_ref="")), "source reference must be non-empty"),
            ("snap_collision", lambda g: g.virtual_snap_nodes.__setitem__("osm:node/1", replace(snap, id="osm:node/1")), "must not collide"),
            ("snap_target", lambda g: g.virtual_snap_nodes.__setitem__("snap:1", replace(snap, target_id="osm:node/999")), "unknown target"),
        ]
        for name, mutate, pattern in cases:
            with self.subTest(name=name):
                graph = minimal_graph()
                mutate(graph)
                self.assert_invariant(graph, pattern)
        graph = minimal_graph()
        graph.pois["poi:1"] = replace(poi, lon=float("inf"))
        self.assert_invariant(graph, "invalid lon/lat")

    def test_edge_endpoint_direction_and_provenance_invariants(self):
        cases = [
            ("from_node", {"from_node": "osm:node/999"}, "unknown from_node"),
            ("to_node", {"to_node": "osm:node/999"}, "unknown to_node"),
            ("self_loop", {"to_node": "osm:node/1"}, "self-loop"),
            ("direction", {"direction": 0}, "direction must be"),
            ("segment_negative", {"segment": -1}, "segment must be"),
            ("segment_bool", {"segment": True}, "segment must be"),
            ("source_way_ids_empty", {"source_way_ids": ()}, "source_way_ids is required"),
            ("source_way_ids_type", {"source_way_ids": ["osm:way/1"]}, "source_way_ids is required"),
            ("source_way_ids_ref", {"source_way_ids": ("bad",)}, "invalid source reference"),
            ("source_ref", {"source_ref": "bad"}, "invalid source reference"),
        ]
        for name, overrides, pattern in cases:
            with self.subTest(name=name):
                edge = EdgeFactory.make(**overrides)
                graph = minimal_graph()
                graph.edges = {edge.id: edge}
                self.assert_invariant(graph, pattern)

    def test_edge_geometry_and_tolerance_invariants(self):
        original = ((105.5, 21.0), (105.501, 21.0))
        shifted_start = ((105.5, 21.001), (105.501, 21.0))
        shifted_end = ((105.5, 21.0), (105.501, 21.001))
        cases = [
            ("geometry_short", {"geometry": original[:1]}, "needs at least 2 positions"),
            ("geometry_not_tuple", {"geometry": list(original)}, "needs at least 2 positions"),
            ("geometry_point", {"geometry": ((105.5, 21.0, 0.0), (105.501, 21.0))}, r"geometry\[0\] must be"),
            ("geometry_bad_coord", {"geometry": ((181.0, 21.0), (105.501, 21.0))}, "invalid lon/lat"),
            ("start_gap", {"geometry": shifted_start, "length_m": utm_length_m(shifted_start)}, "geometry start is"),
            ("end_gap", {"geometry": shifted_end, "length_m": utm_length_m(shifted_end)}, "geometry end is"),
            ("layer", {"layer": True}, "layer must be an integer"),
            ("length_negative", {"length_m": -1.0}, "length_m must be finite and non-negative"),
            ("length_bool", {"length_m": True}, "length_m must be finite and non-negative"),
            ("length_nan", {"length_m": float("nan")}, "length_m must be finite and non-negative"),
            ("length_str", {"length_m": "10"}, "length_m must be finite and non-negative"),
            ("length_mismatch", {"length_m": utm_length_m(original) + 5.0}, "differs from geometry length"),
        ]
        for name, overrides, pattern in cases:
            with self.subTest(name=name):
                edge = EdgeFactory.make(**overrides)
                graph = minimal_graph()
                graph.edges = {edge.id: edge}
                self.assert_invariant(graph, pattern)

        graph = minimal_graph()
        baseline = graph.edges["osm:way/1#seg/0:f"]
        graph.edges["osm:way/1#seg/0:f"] = replace(baseline, length_m=baseline.length_m + 5.0)
        validate_graph(graph, length_tolerance_m=10.0)
        self.assert_invariant(graph, "differs from geometry length", length_tolerance_m=1.0)

        tolerant = minimal_graph()
        tolerant.edges["osm:way/1#seg/0:f"] = replace(
            baseline, geometry=shifted_start, length_m=utm_length_m(shifted_start)
        )
        validate_graph(tolerant, snap_tolerance_m=200.0)
        self.assert_invariant(tolerant, "geometry start is", snap_tolerance_m=0.5)

    def test_edge_access_invariants(self):
        base_edge = minimal_graph().edges["osm:way/1#seg/0:f"]
        good = base_edge.access
        cases = []
        missing = dict(good)
        missing.pop("foot")
        cases.append(("missing_mode", {"access": missing}, "access must cover exactly"))
        extra = dict(good)
        extra["bicycle"] = good["foot"]
        cases.append(("extra_mode", {"access": extra}, "access must cover exactly"))
        cases.append(("not_decision", {"access": {**good, "foot": "allowed"}}, "must be AccessDecision"))
        cases.append(
            (
                "wrong_mode",
                {"access": {**good, "foot": evaluate_access({"highway": "residential"}, "motorcar", "forward")}},
                "has mode",
            )
        )
        cases.append(
            (
                "wrong_direction",
                {"access": {**good, "foot": evaluate_access({"highway": "residential"}, "foot", "backward")}},
                "!= edge forward",
            )
        )
        empty_reason = AccessDecision("foot", "forward", "allowed", (), (), ())
        cases.append(("empty_reason", {"access": {**good, "foot": empty_reason}}, "needs a reason code"))
        blank_reason = AccessDecision("foot", "forward", "allowed", (" ",), (), ())
        cases.append(("blank_reason", {"access": {**good, "foot": blank_reason}}, "needs a reason code"))
        bogus_state = AccessDecision("foot", "forward", "bogus", ("X",), (), ())
        cases.append(("bad_state", {"access": {**good, "foot": bogus_state}}, "invalid access state"))
        for name, overrides, pattern in cases:
            with self.subTest(name=name):
                edge = EdgeFactory.make(**overrides)
                graph = minimal_graph()
                graph.edges = {edge.id: edge}
                self.assert_invariant(graph, pattern)


if __name__ == "__main__":
    unittest.main()
