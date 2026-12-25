"""Phase 7.5 R3 property-based and differential/oracle tests for engine.routing."""

from __future__ import annotations

import itertools
import math
from typing import Any

import pytest
from hypothesis import given, settings, strategies as st

from engine.routing import (
    DEFAULT_MAX_OVERLAP,
    RouteRequest,
    build_alt_index,
    build_ch_index,
    check_step_fifo,
    graph_from_weight_edges,
    route,
    time_dependent_search,
)

ACCESS_STATES = ("allowed", "unknown", "prohibited", "conditional")


@st.composite
def _random_edges(
    draw: st.DrawFn, nodes: list[str], max_edges: int
) -> list[dict[str, Any]]:
    count = draw(st.integers(min_value=0, max_value=max_edges))
    edges: list[dict[str, Any]] = []
    for i in range(count):
        u = draw(st.sampled_from(nodes))
        v = draw(st.sampled_from([n for n in nodes if n != u]))
        edges.append(
            {
                "id": f"e{i}",
                "from": u,
                "to": v,
                "length_m": float(draw(st.integers(min_value=0, max_value=100))),
                "time_s": float(draw(st.integers(min_value=0, max_value=100))),
                "access_state": "allowed",
            }
        )
    return edges


@st.composite
def _random_graph(draw: st.DrawFn) -> tuple[list[str], list[dict[str, Any]]]:
    n = draw(st.integers(min_value=2, max_value=7))
    nodes = [f"n{i}" for i in range(n)]
    edges = draw(_random_edges(nodes, 14))
    return nodes, edges


def _floyd_warshall(nodes: list[str], edges: list[dict[str, Any]], key: str) -> dict[str, dict[str, float]]:
    dist = {u: {v: math.inf for v in nodes} for u in nodes}
    for u in nodes:
        dist[u][u] = 0.0
    for e in edges:
        if e.get("access_state", "allowed") != "allowed":
            continue
        u, v = e["from"], e["to"]
        if e[key] < dist[u][v]:
            dist[u][v] = e[key]
    for k in nodes:
        for i in nodes:
            for j in nodes:
                via = dist[i][k] + dist[k][j]
                if via < dist[i][j]:
                    dist[i][j] = via
    return dist


def _assert_path_valid(graph: Any, item: Any, objective: str) -> None:
    assert len(item.nodes) >= 1
    assert len(item.edges) == len(item.nodes) - 1
    for eid, u, v in zip(item.edges, item.nodes, item.nodes[1:]):
        edge = graph.edges[eid]
        assert (edge.from_node, edge.to_node) == (u, v)
    total = sum(graph.edges[eid].weight(objective) for eid in item.edges)
    assert item.cost == pytest.approx(total, rel=1e-9, abs=1e-9)


@settings(max_examples=80, deadline=None)
@given(_random_graph(), st.data())
def test_property_dijkstra_matches_floyd_warshall(
    graph_case: tuple[list[str], list[dict[str, Any]]], data: st.DataObject
) -> None:
    nodes, edges = graph_case
    if not edges:
        return
    source = data.draw(st.sampled_from(nodes))
    target = data.draw(st.sampled_from(nodes))
    objective = data.draw(st.sampled_from(("shortest", "fastest")))
    key = "length_m" if objective == "shortest" else "time_s"
    oracle = _floyd_warshall(nodes, edges, key)[source][target]
    graph = graph_from_weight_edges(nodes=nodes, edges=edges)

    res = route(graph, RouteRequest(source=source, target=target, objective=objective), algorithm="dijkstra")
    if math.isinf(oracle):
        assert res.status == "no_route"
        return
    assert res.status == "ok"
    assert res.routes[0].cost == pytest.approx(oracle, rel=1e-9, abs=1e-9)
    _assert_path_valid(graph, res.routes[0], objective)
    unit = "m" if objective == "shortest" else "s"
    assert res.routes[0].cost_unit == unit


@settings(max_examples=40, deadline=None)
@given(_random_graph(), st.data())
def test_property_all_algorithms_agree_with_dijkstra(
    graph_case: tuple[list[str], list[dict[str, Any]]], data: st.DataObject
) -> None:
    nodes, edges = graph_case
    if not edges:
        return
    source = data.draw(st.sampled_from(nodes))
    target = data.draw(st.sampled_from(nodes))
    objective = data.draw(st.sampled_from(("shortest", "fastest")))
    graph = graph_from_weight_edges(nodes=nodes, edges=edges)
    alt = build_alt_index(graph, objective, landmark_count=2)
    ch = build_ch_index(graph, objective)

    reference = route(graph, RouteRequest(source=source, target=target, objective=objective), algorithm="dijkstra")
    for algo in ("astar", "bidirectional", "alt", "ch"):
        kwargs: dict[str, Any] = {}
        if algo == "alt":
            kwargs["alt_index"] = alt
        if algo == "ch":
            kwargs["ch_index"] = ch
        got = route(
            graph,
            RouteRequest(source=source, target=target, objective=objective),
            algorithm=algo,
            **kwargs,
        )
        assert got.status == reference.status, algo
        if reference.status == "ok":
            assert got.routes[0].cost == pytest.approx(reference.routes[0].cost, rel=1e-9, abs=1e-9), algo
            _assert_path_valid(graph, got.routes[0], objective)


@settings(max_examples=50, deadline=None)
@given(_random_graph(), st.data())
def test_property_yen_routes_loopless_distinct_and_ordered(
    graph_case: tuple[list[str], list[dict[str, Any]]], data: st.DataObject
) -> None:
    nodes, edges = graph_case
    if not edges:
        return
    source = data.draw(st.sampled_from(nodes))
    target = data.draw(st.sampled_from(nodes))
    k = data.draw(st.integers(min_value=1, max_value=4))
    graph = graph_from_weight_edges(nodes=nodes, edges=edges)
    options: dict[str, Any] = {"max_overlap": 1.0} if k > 1 else {}
    res = route(
        graph,
        RouteRequest(source=source, target=target, k=k, options=options),
        algorithm="yen",
    )
    if source == target:
        assert res.status == "ok"
        assert len(res.routes) == 1 and res.routes[0].cost == 0.0
        return
    if res.status == "no_route":
        dijkstra = route(graph, RouteRequest(source=source, target=target))
        assert dijkstra.status == "no_route"
        return
    assert res.status == "ok"
    assert 1 <= len(res.routes) <= k
    costs = [item.cost for item in res.routes]
    assert costs == sorted(costs)
    assert len({item.edges for item in res.routes}) == len(res.routes)
    for item in res.routes:
        assert len(item.nodes) == len(set(item.nodes))
        assert item.nodes[0] == source and item.nodes[-1] == target
        _assert_path_valid(graph, item, "shortest")
    reference = route(graph, RouteRequest(source=source, target=target), algorithm="dijkstra")
    assert reference.status == "ok"
    assert res.routes[0].cost == pytest.approx(reference.routes[0].cost, rel=1e-9, abs=1e-9)
    if len(res.routes) < k:
        assert any(w.startswith("k_greater_than_available") for w in res.warnings)


@settings(max_examples=60, deadline=None)
@given(_random_graph(), st.data())
def test_property_shortest_and_fastest_units_never_mix(
    graph_case: tuple[list[str], list[dict[str, Any]]], data: st.DataObject
) -> None:
    nodes, edges = graph_case
    if not edges:
        return
    source = data.draw(st.sampled_from(nodes))
    target = data.draw(st.sampled_from(nodes))
    graph = graph_from_weight_edges(nodes=nodes, edges=edges)
    shortest = route(graph, RouteRequest(source=source, target=target, objective="shortest"))
    fastest = route(graph, RouteRequest(source=source, target=target, objective="fastest"))
    assert shortest.status == fastest.status
    if shortest.status != "ok":
        return
    s_item, f_item = shortest.routes[0], fastest.routes[0]
    assert s_item.cost == pytest.approx(s_item.distance_m)
    assert s_item.cost == pytest.approx(sum(graph.edges[e].length_m for e in s_item.edges))
    assert f_item.cost == pytest.approx(f_item.estimated_time_s)
    assert f_item.cost == pytest.approx(sum(graph.edges[e].time_s for e in f_item.edges))
    assert s_item.cost <= f_item.distance_m + 1e-9
    assert f_item.cost <= s_item.estimated_time_s + 1e-9


@settings(max_examples=60, deadline=None)
@given(
    st.integers(min_value=2, max_value=5),
    st.integers(min_value=0, max_value=10),
    st.data(),
)
def test_property_fail_closed_access_states(
    n_nodes: int, n_edges: int, data: st.DataObject
) -> None:
    nodes = [f"n{i}" for i in range(n_nodes)]
    edges: list[dict[str, Any]] = []
    for i in range(n_edges):
        u = data.draw(st.sampled_from(nodes))
        v = data.draw(st.sampled_from([n for n in nodes if n != u]))
        edges.append(
            {
                "id": f"e{i}",
                "from": u,
                "to": v,
                "length_m": float(data.draw(st.integers(min_value=0, max_value=20))),
                "time_s": float(data.draw(st.integers(min_value=0, max_value=20))),
                "access_state": data.draw(st.sampled_from(ACCESS_STATES)),
            }
        )
    allowed_ids = {e["id"] for e in edges if e["access_state"] == "allowed"}
    graph = graph_from_weight_edges(nodes=nodes, edges=edges, mode=data.draw(st.sampled_from(("foot", "motorcycle", "motorcar"))))
    assert set(graph.edges) == allowed_ids
    source = data.draw(st.sampled_from(nodes))
    target = data.draw(st.sampled_from(nodes))
    res = route(graph, RouteRequest(source=source, target=target, mode=graph.mode))
    if not allowed_ids:
        assert res.status == "no_allowed_edges"
        assert res.reason == "EVIDENCE_UNVERIFIED"
        assert res.routes == ()
        return
    if res.status == "ok":
        for item in res.routes:
            assert set(item.edges) <= allowed_ids
            assert all(detail.access_state == "allowed" for detail in item.edge_details)


@settings(max_examples=60, deadline=None)
@given(
    st.lists(
        st.tuples(st.integers(min_value=0, max_value=20), st.integers(min_value=0, max_value=20)),
        min_size=1,
        max_size=5,
    )
)
def test_property_fifo_checker_monotone_steps(steps: list[tuple[int, int]]) -> None:
    ordered: list[tuple[float, float]] = []
    for t, raw_tau in sorted(steps):
        ordered.append((float(t), float(raw_tau)))
    # Make tau non-decreasing and non-negative: arrival(t) = t + tau(t) is non-decreasing.
    adjusted: list[tuple[float, float]] = []
    last = 0.0
    for t, tau in ordered:
        last = max(last, tau)
        adjusted.append((t, last))
    assert check_step_fifo(adjusted) is True
    if len(adjusted) >= 2 and 0.0 < adjusted[-1][0] < 10.0:
        assert check_step_fifo([(0.0, 10.0), (adjusted[-1][0], 0.0)]) is False


def _eval_steps(steps: list[tuple[float, float]], depart: float) -> float:
    tau = steps[0][1]
    for t, val in steps:
        if t <= depart:
            tau = val
        else:
            break
    return tau


def _brute_force_td(
    graph: Any, source: str, target: str, depart: float, steps: dict[str, list[tuple[float, float]]]
) -> float:
    best = math.inf
    nodes = [n for n in graph.nodes if n not in (source, target)]
    for length in range(0, len(nodes) + 1):
        for middle in itertools.permutations(nodes, length):
            seq = (source, *middle, target)
            t = depart
            ok = True
            for u, v in zip(seq, seq[1:]):
                edge = next((e for e in graph.outgoing.get(u, ()) if e.to_node == v), None)
                if edge is None:
                    ok = False
                    break
                t += _eval_steps(steps[edge.edge_id], t)
            if ok:
                best = min(best, t)
    return best


@settings(max_examples=40, deadline=None)
@given(
    st.integers(min_value=2, max_value=4),
    st.data(),
)
def test_property_time_dependent_matches_bruteforce(n_nodes: int, data: st.DataObject) -> None:
    nodes = [f"n{i}" for i in range(n_nodes)]
    raw_edges: list[dict[str, Any]] = []
    steps: dict[str, list[tuple[float, float]]] = {}
    for i in range(len(nodes)):
        for j in range(len(nodes)):
            if i == j:
                continue
            if not data.draw(st.booleans()):
                continue
            eid = f"e{i}_{j}"
            t1 = float(data.draw(st.integers(min_value=1, max_value=20)))
            tau1 = float(data.draw(st.integers(min_value=0, max_value=10)))
            tau2 = float(data.draw(st.integers(min_value=int(tau1), max_value=20)))
            raw_edges.append(
                {
                    "id": eid,
                    "from": nodes[i],
                    "to": nodes[j],
                    "length_m": 1.0,
                    "time_s": max(tau1, tau2, 1.0),
                }
            )
            steps[eid] = [(0.0, tau1), (t1, tau2)]
    if not raw_edges:
        return
    source = data.draw(st.sampled_from(nodes))
    target = data.draw(st.sampled_from(nodes))
    if source == target:
        return
    graph = graph_from_weight_edges(nodes=nodes, edges=raw_edges)
    depart = float(data.draw(st.integers(min_value=0, max_value=30)))
    expected_arrival = _brute_force_td(graph, source, target, depart, steps)
    n_opt, e_opt, travel_s, fifo_ok, _stats = time_dependent_search(
        graph, source, target, depart, edge_travel_times=steps
    )
    assert fifo_ok is True
    if math.isinf(expected_arrival):
        assert n_opt is None and e_opt is None and math.isinf(travel_s)
    else:
        assert n_opt is not None and e_opt is not None
        assert depart + travel_s == pytest.approx(expected_arrival, rel=1e-9, abs=1e-9)
