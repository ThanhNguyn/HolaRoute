"""Contract, T1-T6 fixture, and oracle property tests for engine.routing (Phase 4)."""

from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Any

import pytest

from engine.routing import (
    DEFAULT_MAX_OVERLAP,
    FASTEST_WARNING,
    SCHEMA_VERSION,
    GraphDataError,
    RouteRequest,
    build_alt_index,
    build_ch_index,
    check_step_fifo,
    graph_from_weight_edges,
    plan_transit_journey,
    route,
)

FIXTURE_DIR = Path(__file__).resolve().parents[1] / "fixtures" / "routing"


def _load_fixture(name: str) -> dict[str, Any]:
    return json.loads((FIXTURE_DIR / name).read_text(encoding="utf-8"))


def test_contract_shortest_vs_fastest_and_payload() -> None:
    graph = graph_from_weight_edges(
        nodes=["A", "B", "C"],
        edges=[
            {"id": "ab", "from": "A", "to": "B", "length_m": 100.0, "time_s": 100.0},
            {"id": "bc", "from": "B", "to": "C", "length_m": 100.0, "time_s": 100.0},
            {"id": "ac", "from": "A", "to": "C", "length_m": 300.0, "time_s": 20.0},
        ],
        coords={"A": (105.0, 21.0), "B": (105.001, 21.0), "C": (105.002, 21.0)},
        crs="EPSG:4326",
        dataset_id="demo",
        snapshot_id="demo-v1",
    )
    shortest = route(graph, RouteRequest(source="A", target="C", objective="shortest"))
    fastest = route(graph, RouteRequest(source="A", target="C", objective="fastest"))

    assert shortest.status == "ok"
    assert shortest.schema_version == SCHEMA_VERSION
    assert shortest.routes[0].cost == 200.0 and shortest.routes[0].cost_unit == "m"
    assert shortest.routes[0].edges == ("ab", "bc")
    assert shortest.routes[0].geometry is not None
    assert fastest.status == "ok"
    assert fastest.routes[0].cost == 20.0 and fastest.routes[0].cost_unit == "s"
    assert fastest.routes[0].edges == ("ac",)
    assert fastest.routes[0].distance_m == 300.0
    assert FASTEST_WARNING in fastest.warnings
    assert shortest.to_dict()["graph_version"] == "demo@demo-v1"


def test_fail_closed_unknown_edges_and_invalid_inputs() -> None:
    empty_profile = graph_from_weight_edges(
        nodes=["A", "B"],
        edges=[
            {"id": "ab", "from": "A", "to": "B", "weight": 10.0, "access_state": "unknown"},
            {"id": "ba", "from": "B", "to": "A", "weight": 10.0, "access_state": "prohibited"},
        ],
        mode="motorcar",
    )
    res = route(empty_profile, RouteRequest(source="A", target="B", mode="motorcar"))
    assert res.status == "no_allowed_edges"
    assert res.reason == "EVIDENCE_UNVERIFIED"
    assert res.routes == ()

    g = graph_from_weight_edges(nodes=["A", "B"], edges=[{"id": "ab", "from": "A", "to": "B", "weight": 5.0}], mode="foot")
    assert route(g, RouteRequest(source="A", target="B", mode="transit")).reason == "transit_requires_transit_router"
    assert route(g, RouteRequest(source="A", target="B", mode="bicycle")).reason == "unsupported_mode"
    assert route(g, RouteRequest(source="A", target="B", mode="motorcar")).reason == "mode_mismatch"
    assert route(g, RouteRequest(source="A", target="B", objective="cheapest")).reason == "unsupported_objective"
    assert route(g, RouteRequest(source="A", target="B", k=0)).reason == "invalid_k"
    assert route(g, RouteRequest(source="A", target="B"), algorithm="bogus").reason == "unsupported_algorithm"
    assert route(g, RouteRequest(source="A", target="B", k=2), algorithm="ch").reason == "k_not_supported_for_algorithm"
    assert route(g, RouteRequest(source="Z", target="B")).reason == "source_outside_profile"
    assert route(g, RouteRequest(source="A", target="Z")).reason == "target_outside_profile"

    same = route(g, RouteRequest(source="A", target="A"))
    assert same.status == "ok" and same.routes[0].cost == 0.0 and same.routes[0].edges == ()
    no_path = route(g, RouteRequest(source="B", target="A"))
    assert no_path.status == "no_route"

    with pytest.raises(GraphDataError):
        graph_from_weight_edges(nodes=["A", "B"], edges=[{"id": "ab", "from": "A", "to": "B", "weight": -1.0}])


def test_t1_t2_t3_fixtures_match_dijkstra_oracle() -> None:
    t1 = _load_fixture("t1_dijkstra.json")
    edges = [{"id": f"e{i}", "from": e["from"], "to": e["to"], "weight": e["weight"]} for i, e in enumerate(t1["edges"])]
    graph = graph_from_weight_edges(nodes=t1["nodes"], edges=edges)
    alt = build_alt_index(graph, "shortest", landmark_count=2)
    ch = build_ch_index(graph, "shortest")

    for q in t1["queries"]:
        for algo in ("dijkstra", "astar", "bidirectional", "alt", "ch"):
            res = route(graph, RouteRequest(source=q["source"], target=q["target"]), algorithm=algo, alt_index=alt, ch_index=ch)
            assert res.status == "ok", algo
            assert res.routes[0].cost == pytest.approx(q["expected_distance"]), algo
        dijk = route(graph, RouteRequest(source=q["source"], target=q["target"]), algorithm="dijkstra")
        assert list(dijk.routes[0].nodes) == q["expected_path"]


def test_t4_time_dependent_and_fifo_violation() -> None:
    t4 = _load_fixture("t4_time_dependent.json")
    edges: list[dict[str, Any]] = []
    step_map: dict[str, list[tuple[float, float]]] = {}
    for i, e in enumerate(t4["edges"]):
        eid = f"e{i}"
        edges.append({"id": eid, "from": e["from"], "to": e["to"], "length_m": 10.0, "time_s": float(e["travel_time"][0][1])})
        step_map[eid] = [(float(t), float(w)) for t, w in e["travel_time"]]
    graph = graph_from_weight_edges(nodes=t4["nodes"], edges=edges)

    for q in t4["queries"]:
        dep = int(q["depart"])
        hh, mm, ss = dep // 3600, (dep % 3600) // 60, dep % 60
        iso = f"2026-01-01T{hh:02d}:{mm:02d}:{ss:02d}"
        res = route(
            graph,
            RouteRequest(source=q["source"], target=q["target"], objective="fastest", departure_time=iso, options={"edge_travel_times": step_map}),
            algorithm="time_dependent",
        )
        assert res.status == "ok"
        assert res.routes[0].cost == pytest.approx(q["expected_arrival"] - dep)
        assert list(res.routes[0].nodes) == q["expected_path"]

    bad_steps = [(float(t), float(w)) for t, w in t4["fifo_violation_edges"][0]["travel_time"]]
    assert check_step_fifo(bad_steps) is False
    bad_res = route(
        graph,
        RouteRequest(source="A", target="C", objective="fastest", departure_time="2026-01-01T00:00:00", options={"edge_travel_times": {"e0": bad_steps}}),
        algorithm="time_dependent",
    )
    assert bad_res.status == "fifo_violation"
    assert bad_res.reason == "FIFO_VIOLATION"


def test_t5_yen_loopless_and_f6_overlap() -> None:
    graph = graph_from_weight_edges(
        nodes=["S", "A", "B", "T"],
        edges=[
            {"id": "sa", "from": "S", "to": "A", "length_m": 10.0, "time_s": 10.0},
            {"id": "at", "from": "A", "to": "T", "length_m": 10.0, "time_s": 10.0},
            {"id": "sb", "from": "S", "to": "B", "length_m": 12.0, "time_s": 12.0},
            {"id": "bt", "from": "B", "to": "T", "length_m": 12.0, "time_s": 12.0},
            {"id": "ab", "from": "A", "to": "B", "length_m": 1.0, "time_s": 1.0},
        ],
    )
    res = route(graph, RouteRequest(source="S", target="T", k=3, options={"max_overlap": DEFAULT_MAX_OVERLAP}), algorithm="yen")
    assert res.status == "ok"
    assert len(res.routes) >= 2
    assert res.routes[0].cost == pytest.approx(20.0)
    for item in res.routes:
        assert len(item.nodes) == len(set(item.nodes))  # loopless
    assert [r.cost for r in res.routes] == sorted(r.cost for r in res.routes)


def test_t6_csa_earliest_arrival_fixture() -> None:
    t6 = _load_fixture("t6_transit.json")
    conns: list[dict[str, Any]] = []
    cid = 0
    for trip in t6["trips"]:
        sts = trip["stop_times"]
        for i in range(len(sts) - 1):
            conns.append(
                {
                    "connection_id": f"c{cid}",
                    "from_stop": sts[i]["stop"],
                    "to_stop": sts[i + 1]["stop"],
                    "departure_sec": float(sts[i]["dep"]),
                    "arrival_sec": float(sts[i + 1]["arr"]),
                    "trip_id": trip["id"],
                    "route_id": trip["id"],
                }
            )
            cid += 1
    net = {"connections": conns}
    for q in t6["queries"]:
        j = plan_transit_journey(net, source=q["source"], target=q["target"], departure_time=q["depart"])
        assert j.found is True
        assert j.arrival_sec == pytest.approx(q["expected_arrival"])
        assert j.to_dict()["stops"][0] == q["source"]
        assert j.to_dict()["stops"][-1] == q["target"]

    miss = plan_transit_journey(net, source="S3", target="S0", departure_time=0)
    assert miss.found is False and miss.arrival_sec is None


def test_search_trace_matches_stats_for_all_algorithms() -> None:
    graph = graph_from_weight_edges(
        nodes=["A", "B", "C", "D"],
        edges=[
            {"id": "ab", "from": "A", "to": "B", "length_m": 100.0, "time_s": 10.0},
            {"id": "bc", "from": "B", "to": "C", "length_m": 100.0, "time_s": 10.0},
            {"id": "ad", "from": "A", "to": "D", "length_m": 150.0, "time_s": 30.0},
            {"id": "dc", "from": "D", "to": "C", "length_m": 150.0, "time_s": 30.0},
            {"id": "ac", "from": "A", "to": "C", "length_m": 400.0, "time_s": 5.0},
        ],
        coords={"A": (105.0, 21.0), "B": (105.001, 21.0), "C": (105.002, 21.0), "D": (105.001, 21.001)},
        crs="EPSG:4326",
    )
    alt = build_alt_index(graph, "shortest", landmark_count=2)
    ch = build_ch_index(graph, "shortest")
    for algo in ("dijkstra", "astar", "bidirectional", "alt", "ch"):
        res = route(graph, RouteRequest(source="A", target="C", objective="shortest"), algorithm=algo, alt_index=alt, ch_index=ch)
        assert res.status == "ok", algo
        payload = res.to_dict()
        trace = payload["search_trace"]
        assert trace is not None
        assert trace["algorithm"] == algo and trace["objective"] == "shortest"
        assert len(trace["expanded"]) == payload["search_stats"]["nodes_popped"]
        assert len(trace["settled"]) == payload["search_stats"]["nodes_settled"]
        if algo in ("bidirectional", "ch"):
            assert {e["phase"] for e in trace["expanded"]} <= {"forward", "backward"}
        else:
            assert all(e["phase"] == "forward" for e in trace["expanded"])

    yen = route(graph, RouteRequest(source="A", target="C", k=2), algorithm="yen")
    yen_trace = yen.to_dict()["search_trace"]
    assert yen_trace is not None and yen_trace["algorithm"] == "yen"
    assert len(yen_trace["expanded"]) == yen.search_stats.nodes_popped
    assert len(yen_trace["settled"]) == yen.search_stats.nodes_settled

    td = route(
        graph,
        RouteRequest(source="A", target="C", objective="fastest", departure_time="2026-01-01T07:00:00"),
        algorithm="time_dependent",
    )
    assert td.status == "ok"
    td_trace = td.to_dict()["search_trace"]
    assert td_trace is not None and td_trace["algorithm"] == "time_dependent"
    assert len(td_trace["expanded"]) == td.search_stats.nodes_popped
    assert len(td_trace["settled"]) == td.search_stats.nodes_settled

    unreachable = graph_from_weight_edges(
        nodes=["S", "T", "U"],
        edges=[{"id": "st", "from": "S", "to": "T", "weight": 1.0}],
    )
    miss = route(unreachable, RouteRequest(source="S", target="U"))
    miss_trace = miss.to_dict()["search_trace"]
    assert miss.status == "no_route"
    assert miss_trace is not None and [e["node_id"] for e in miss_trace["settled"]] == ["S", "T"]
    assert route(unreachable, RouteRequest(source="S", target="U", mode="transit")).to_dict()["search_trace"] is None


def test_random_directed_graphs_all_algorithms_match_dijkstra() -> None:
    rng = random.Random(42)
    nodes = [f"n{i}" for i in range(12)]
    edges: list[dict[str, Any]] = []
    eid = 0
    for u in nodes:
        for v in nodes:
            if u != v and rng.random() < 0.25:
                edges.append({"id": f"e{eid}", "from": u, "to": v, "weight": round(rng.uniform(1.0, 20.0), 2)})
                eid += 1
    graph = graph_from_weight_edges(nodes=nodes, edges=edges, dataset_id="rand", snapshot_id="s1")
    alt = build_alt_index(graph, "shortest", landmark_count=3)
    ch = build_ch_index(graph, "shortest")

    for _ in range(15):
        s, t = rng.choice(nodes), rng.choice(nodes)
        ref = route(graph, RouteRequest(source=s, target=t), algorithm="dijkstra")
        for algo in ("bidirectional", "alt", "ch"):
            got = route(graph, RouteRequest(source=s, target=t), algorithm=algo, alt_index=alt, ch_index=ch)
            assert got.status == ref.status
            if ref.status == "ok":
                assert math.isclose(got.routes[0].cost, ref.routes[0].cost, rel_tol=1e-9, abs_tol=1e-9)


def test_real_package_integration_and_nonempty_profile() -> None:
    from engine.formats.adjacency import AdjacencyGraph, DirectedEdge
    from engine.graph.packaging import LoadedPackage, ProfileData, load_package
    from engine.routing import route_from_package

    real_pkg = load_package(Path("data/processed/graphs"))
    for mode in ("foot", "motorcycle", "motorcar"):
        res = route_from_package(real_pkg, RouteRequest(source="osm:node/1", target="osm:node/2", mode=mode))
        assert res.status == "no_allowed_edges"
        assert res.reason == "EVIDENCE_UNVERIFIED"

    syn_adj = AdjacencyGraph(
        node_ids=(1, 2),
        offsets=(0, 1, 1),
        edges=(DirectedEdge(from_node=1, to_node=2, way_id=99, direction=1, segment=0),),
        metadata={},
    )
    syn_pkg = LoadedPackage(
        manifest={"dataset_id": "syn", "snapshot_id": "s1"},
        candidate=syn_adj,
        profiles={"foot": ProfileData(mode="foot", graph=syn_adj, weights=((12.5, 10.0),))},
    )
    ok = route_from_package(syn_pkg, RouteRequest(source="osm:node/1", target="osm:node/2", mode="foot", objective="shortest"))
    assert ok.status == "ok"
    assert ok.routes[0].cost == pytest.approx(12.5)
    assert ok.routes[0].edges == ("osm:way/99#seg/0:f",)

