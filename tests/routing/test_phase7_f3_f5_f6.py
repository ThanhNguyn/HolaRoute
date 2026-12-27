"""Phase 7.5 coverage for F3 (modes/access/avoid_area), F5 (time-dependent) and F6 (Yen).

All graphs here are synthetic fixtures; they are not field verification of Hoa Lac access.
"""

from __future__ import annotations

import itertools
import math
from typing import Any

import pytest

from engine.routing import (
    ASSUMPTION_LABEL,
    DEFAULT_MAX_OVERLAP,
    FASTEST_WARNING,
    RouteRequest,
    check_step_fifo,
    graph_from_weight_edges,
    route,
    time_dependent_search,
)

MODES = ("foot", "motorcycle", "motorcar")


def _mode_graph(mode: str) -> Any:
    return graph_from_weight_edges(
        nodes=["A", "B", "C", "D"],
        edges=[
            {"id": "ab", "from": "A", "to": "B", "length_m": 100.0, "time_s": 10.0},
            {"id": "bd", "from": "B", "to": "D", "length_m": 100.0, "time_s": 10.0},
            {"id": "ac", "from": "A", "to": "C", "length_m": 140.0, "time_s": 28.0},
            {"id": "cd", "from": "C", "to": "D", "length_m": 140.0, "time_s": 28.0},
            {"id": "ad_unknown", "from": "A", "to": "D", "length_m": 1.0, "time_s": 1.0, "access_state": "unknown"},
            {"id": "bc_prohibited", "from": "B", "to": "C", "length_m": 1.0, "time_s": 1.0, "access_state": "prohibited"},
            {"id": "cb_conditional", "from": "C", "to": "B", "length_m": 1.0, "time_s": 1.0, "access_state": "conditional"},
        ],
        coords={
            "A": (105.500, 21.000),
            "B": (105.501, 21.000),
            "C": (105.501, 21.001),
            "D": (105.502, 21.000),
        },
        crs="EPSG:4326",
        mode=mode,
    )


def test_mode_matrix_three_modes_shortest_fastest() -> None:
    for mode in MODES:
        graph = _mode_graph(mode)
        assert set(graph.edges) == {"ab", "bd", "ac", "cd"}
        for objective, expected_cost, expected_unit in (
            ("shortest", 200.0, "m"),
            ("fastest", 20.0, "s"),
        ):
            res = route(graph, RouteRequest(source="A", target="D", mode=mode, objective=objective))
            assert res.status == "ok", (mode, objective)
            item = res.routes[0]
            assert item.edges == ("ab", "bd")
            assert item.cost == pytest.approx(expected_cost)
            assert item.cost_unit == expected_unit
            assert item.distance_m == pytest.approx(200.0)
            assert item.estimated_time_s == pytest.approx(20.0)
            assert all(detail.access_state == "allowed" for detail in item.edge_details)
            assert (FASTEST_WARNING in res.warnings) is (objective == "fastest")


def test_oneway_and_restrictions_per_mode() -> None:
    for mode in MODES:
        oneway = graph_from_weight_edges(
            nodes=["A", "B"],
            edges=[
                {"id": "ab", "from": "A", "to": "B", "length_m": 50.0, "time_s": 5.0, "direction": 1},
                {"id": "ba", "from": "B", "to": "A", "length_m": 50.0, "time_s": 5.0, "access_state": "prohibited"},
            ],
            mode=mode,
        )
        forward = route(oneway, RouteRequest(source="A", target="B", mode=mode))
        assert forward.status == "ok" and forward.routes[0].edges == ("ab",)
        backward = route(oneway, RouteRequest(source="B", target="A", mode=mode))
        assert backward.status == "no_route" and backward.reason == "unreachable"

        blocked = graph_from_weight_edges(
            nodes=["A", "B"],
            edges=[
                {"id": "ab", "from": "A", "to": "B", "weight": 1.0, "access_state": "unknown"},
                {"id": "ba", "from": "B", "to": "A", "weight": 1.0, "access_state": "prohibited"},
                {"id": "ab2", "from": "A", "to": "B", "weight": 1.0, "access_state": "conditional"},
            ],
            mode=mode,
        )
        assert blocked.edges == {}
        res = route(blocked, RouteRequest(source="A", target="B", mode=mode))
        assert res.status == "no_allowed_edges"
        assert res.reason == "EVIDENCE_UNVERIFIED"
        assert res.routes == ()


def test_unknown_shortcut_never_used_for_any_mode() -> None:
    for mode in MODES:
        graph = graph_from_weight_edges(
            nodes=["A", "B", "C"],
            edges=[
                {"id": "ab", "from": "A", "to": "B", "length_m": 100.0, "time_s": 100.0},
                {"id": "bc", "from": "B", "to": "C", "length_m": 100.0, "time_s": 100.0},
                {"id": "ac_unknown", "from": "A", "to": "C", "length_m": 0.1, "time_s": 0.1, "access_state": "unknown"},
            ],
            mode=mode,
        )
        for objective in ("shortest", "fastest"):
            res = route(graph, RouteRequest(source="A", target="C", mode=mode, objective=objective))
            assert res.status == "ok"
            assert res.routes[0].edges == ("ab", "bc")
            assert "ac_unknown" not in res.routes[0].edges


def _avoid_polygon() -> dict[str, Any]:
    return {
        "type": "Polygon",
        "coordinates": [
            [
                [105.5008, 20.9998],
                [105.5012, 20.9998],
                [105.5012, 21.0002],
                [105.5008, 21.0002],
                [105.5008, 20.9998],
            ]
        ],
    }


def test_f3_avoid_area_detour_and_edge_cases() -> None:
    graph = _mode_graph("foot")
    base = route(graph, RouteRequest(source="A", target="D", objective="shortest"))
    assert base.routes[0].nodes == ("A", "B", "D")

    avoided = route(
        graph,
        RouteRequest(source="A", target="D", objective="shortest", options={"avoid_area": _avoid_polygon()}),
    )
    assert avoided.status == "ok"
    assert avoided.routes[0].nodes == ("A", "C", "D")
    assert any(w.startswith("f3_avoid_area: excluded 2 edges") for w in avoided.warnings)

    far_away = {
        "type": "Polygon",
        "coordinates": [[[105.6, 21.1], [105.61, 21.1], [105.61, 21.11], [105.6, 21.11], [105.6, 21.1]]],
    }
    untouched = route(
        graph,
        RouteRequest(source="A", target="D", objective="shortest", options={"avoid_area": far_away}),
    )
    assert untouched.routes[0].nodes == ("A", "B", "D")
    assert not any(w.startswith("f3_avoid_area") for w in untouched.warnings)

    for invalid in (
        {"type": "Point", "coordinates": [105.501, 21.0]},
        {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1]]]},
        "not-a-polygon",
    ):
        ignored = route(
            graph,
            RouteRequest(source="A", target="D", objective="shortest", options={"avoid_area": invalid}),
        )
        assert ignored.status == "ok"
        assert not any(w.startswith("f3_avoid_area") for w in ignored.warnings)

    everything = {
        "type": "Polygon",
        "coordinates": [[[105.49, 20.99], [105.51, 20.99], [105.51, 21.01], [105.49, 21.01], [105.49, 20.99]]],
    }
    blocked = route(
        graph,
        RouteRequest(source="A", target="D", objective="shortest", options={"avoid_area": everything}),
    )
    assert blocked.status == "no_route"
    assert any(w.startswith("f3_avoid_area: excluded 4 edges") for w in blocked.warnings)


def test_f3_avoid_area_midpoint_only_and_missing_coords() -> None:
    graph = graph_from_weight_edges(
        nodes=["A", "B", "C", "D"],
        edges=[
            {"id": "ad", "from": "A", "to": "D", "length_m": 50.0, "time_s": 5.0},
            {"id": "ab", "from": "A", "to": "B", "length_m": 100.0, "time_s": 10.0},
            {"id": "bd", "from": "B", "to": "D", "length_m": 100.0, "time_s": 10.0},
        ],
        coords={
            "A": (105.500, 21.000),
            "B": (105.501, 21.001),
            "C": (105.501, 21.002),
            "D": (105.502, 21.000),
        },
        crs="EPSG:4326",
    )
    midpoint_polygon = {
        "type": "Polygon",
        "coordinates": [
            [
                [105.5008, 20.9999],
                [105.5012, 20.9999],
                [105.5012, 21.0001],
                [105.5008, 21.0001],
                [105.5008, 20.9999],
            ]
        ],
    }
    direct = route(graph, RouteRequest(source="A", target="D"))
    assert direct.routes[0].edges == ("ad",)
    detour = route(graph, RouteRequest(source="A", target="D", options={"avoid_area": midpoint_polygon}))
    assert detour.routes[0].edges == ("ab", "bd")
    assert any("excluded 1 edges" in w for w in detour.warnings)

    no_coords = graph_from_weight_edges(
        nodes=["A", "B"],
        edges=[{"id": "ab", "from": "A", "to": "B", "weight": 1.0}],
    )
    res = route(no_coords, RouteRequest(source="A", target="B", options={"avoid_area": _avoid_polygon()}))
    assert res.status == "ok"
    assert not any(w.startswith("f3_avoid_area") for w in res.warnings)


def _f5_graph(mode: str) -> Any:
    return graph_from_weight_edges(
        nodes=["A", "D"],
        edges=[{"id": "ad", "from": "A", "to": "D", "length_m": 100.0, "time_s": 100.0}],
        mode=mode,
    )


@pytest.mark.parametrize(
    ("clock", "expected_factor"),
    [
        ("06:29:59", 1.0),
        ("06:30:00", 1.0),
        ("06:45:00", 1.175),
        ("07:00:00", 1.35),
        ("07:30:00", 1.35),
        ("09:00:00", 1.35),
        ("09:15:00", 1.175),
        ("09:30:00", 1.0),
        ("15:29:59", 1.0),
        ("15:30:00", 1.0),
        ("15:45:00", 1.175),
        ("16:00:00", 1.35),
        ("18:30:00", 1.35),
        ("18:45:00", 1.175),
        ("19:00:00", 1.0),
        ("22:00:00", 1.0),
    ],
)
def test_f5_peak_windows_before_during_after(clock: str, expected_factor: float) -> None:
    graph = _f5_graph("motorcycle")
    res = route(
        graph,
        RouteRequest(
            source="A",
            target="D",
            objective="fastest",
            departure_time=f"2026-12-24T{clock}",
        ),
        algorithm="time_dependent",
    )
    assert res.status == "ok"
    expected = 100.0 * expected_factor
    assert res.routes[0].cost == pytest.approx(expected)
    assert res.routes[0].estimated_time_s == pytest.approx(expected)
    assert FASTEST_WARNING in res.warnings
    assert ASSUMPTION_LABEL in res.warnings
    assert any(w.startswith("time_profile:motorcycle") for w in res.warnings)


def test_f5_fifo_monotonic_and_timezone_normalization() -> None:
    graph = _f5_graph("motorcycle")
    # Crossing peak boundary must satisfy FIFO: arrival(09:00:01) >= arrival(09:00:00).
    for t_before, t_after in (("09:00:00", "09:00:01"), ("18:30:00", "18:30:01")):
        r1 = route(graph, RouteRequest(source="A", target="D", objective="fastest", departure_time=f"2026-12-24T{t_before}"), algorithm="time_dependent")
        r2 = route(graph, RouteRequest(source="A", target="D", objective="fastest", departure_time=f"2026-12-24T{t_after}"), algorithm="time_dependent")
        assert r1.status == "ok" and r2.status == "ok"
        assert (1.0 + r2.routes[0].cost) >= r1.routes[0].cost - 1e-6

    # 00:30 UTC == 07:30 Asia/Ho_Chi_Minh (morning peak 1.35x).
    utc_peak = route(graph, RouteRequest(source="A", target="D", objective="fastest", departure_time="2026-12-24T00:30:00+00:00"), algorithm="time_dependent")
    vn_peak = route(graph, RouteRequest(source="A", target="D", objective="fastest", departure_time="2026-12-24T07:30:00+07:00"), algorithm="time_dependent")
    assert utc_peak.status == "ok" and vn_peak.status == "ok"
    assert utc_peak.routes[0].cost == pytest.approx(135.0)
    assert utc_peak.routes[0].cost == pytest.approx(vn_peak.routes[0].cost)


def test_f5_foot_profile_is_flat_and_motorcar_matches_motorcycle() -> None:
    for mode, expected in (("foot", 100.0), ("motorcar", 135.0)):
        res = route(
            _f5_graph(mode),
            RouteRequest(source="A", target="D", objective="fastest", departure_time="2026-12-24T07:30:00"),
            algorithm="time_dependent",
        )
        assert res.status == "ok"
        assert res.routes[0].cost == pytest.approx(expected)
        assert any(w.startswith(f"time_profile:{mode}") for w in res.warnings)


def test_f5_time_dependent_route_choice_changes_with_departure() -> None:
    graph = graph_from_weight_edges(
        nodes=["A", "B", "C", "D"],
        edges=[
            {"id": "ab", "from": "A", "to": "B", "length_m": 100.0, "time_s": 10.0},
            {"id": "bd", "from": "B", "to": "D", "length_m": 100.0, "time_s": 10.0},
            {"id": "ac", "from": "A", "to": "C", "length_m": 140.0, "time_s": 50.0},
            {"id": "cd", "from": "C", "to": "D", "length_m": 140.0, "time_s": 50.0},
        ],
    )
    steps = {
        "ab": [(0.0, 10.0), (25200.0, 100.0)],
        "bd": [(0.0, 10.0), (25200.0, 100.0)],
        "ac": [(0.0, 50.0)],
        "cd": [(0.0, 50.0)],
    }
    before = route(
        graph,
        RouteRequest(
            source="A",
            target="D",
            objective="fastest",
            departure_time="2026-12-24T06:00:00",
            options={"edge_travel_times": steps},
        ),
        algorithm="time_dependent",
    )
    during = route(
        graph,
        RouteRequest(
            source="A",
            target="D",
            objective="fastest",
            departure_time="2026-12-24T07:00:00",
            options={"edge_travel_times": steps},
        ),
        algorithm="time_dependent",
    )
    assert before.status == "ok" and before.routes[0].nodes == ("A", "B", "D")
    assert before.routes[0].cost == pytest.approx(20.0)
    assert during.status == "ok" and during.routes[0].nodes == ("A", "C", "D")
    assert during.routes[0].cost == pytest.approx(100.0)


def test_f5_time_dependent_validation_and_unreachable() -> None:
    graph = _f5_graph("motorcycle")
    wrong_obj = route(
        graph,
        RouteRequest(source="A", target="D", objective="shortest", departure_time="2026-12-24T07:00:00"),
        algorithm="time_dependent",
    )
    assert wrong_obj.status == "invalid_input" and wrong_obj.reason == "objective_not_supported"
    missing = route(
        graph,
        RouteRequest(source="A", target="D", objective="fastest"),
        algorithm="time_dependent",
    )
    assert missing.status == "invalid_input" and missing.reason == "missing_departure_time"
    bad_time = route(
        graph,
        RouteRequest(source="A", target="D", objective="fastest", departure_time="not-a-time"),
        algorithm="time_dependent",
    )
    assert bad_time.status == "invalid_input" and bad_time.reason == "invalid_departure_time"

    unreachable = graph_from_weight_edges(
        nodes=["S", "T", "U"],
        edges=[{"id": "su", "from": "S", "to": "U", "weight": 1.0}],
    )
    miss = route(
        unreachable,
        RouteRequest(source="S", target="T", objective="fastest", departure_time="2026-12-24T07:00:00"),
        algorithm="time_dependent",
    )
    assert miss.status == "no_route" and miss.reason == "unreachable"


def test_f5_fifo_checker_edge_cases() -> None:
    assert check_step_fifo([]) is False
    assert check_step_fifo([(0.0, -1.0)]) is False
    assert check_step_fifo([(0.0, 100.0), (50.0, 10.0)]) is False
    assert check_step_fifo([(0.0, 10.0), (100.0, 10.0)]) is True
    assert check_step_fifo([(0.0, 10.0), (100.0, 20.0)]) is True
    assert check_step_fifo([(100.0, 20.0), (0.0, 10.0)]) is True


def _eval_steps(steps: list[tuple[float, float]], depart: float) -> float:
    tau = steps[0][1]
    for t, val in steps:
        if t <= depart:
            tau = val
        else:
            break
    return tau


def _brute_force_time_dependent(
    graph: Any, source: str, target: str, depart: float, steps: dict[str, list[tuple[float, float]]]
) -> float:
    best = math.inf
    nodes = list(graph.nodes)
    for length in range(1, len(nodes)):
        for path in itertools.permutations([n for n in nodes if n not in (source, target)], length - 1):
            seq = (source, *path, target)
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


def test_f5_time_dependent_matches_bruteforce_oracle() -> None:
    graph = graph_from_weight_edges(
        nodes=["S", "A", "B", "T"],
        edges=[
            {"id": "sa", "from": "S", "to": "A", "length_m": 10.0, "time_s": 10.0},
            {"id": "at", "from": "A", "to": "T", "length_m": 10.0, "time_s": 20.0},
            {"id": "sb", "from": "S", "to": "B", "length_m": 10.0, "time_s": 30.0},
            {"id": "bt", "from": "B", "to": "T", "length_m": 10.0, "time_s": 30.0},
            {"id": "ab", "from": "A", "to": "B", "length_m": 1.0, "time_s": 5.0},
            {"id": "ba", "from": "B", "to": "A", "length_m": 1.0, "time_s": 5.0},
            {"id": "st", "from": "S", "to": "T", "length_m": 50.0, "time_s": 100.0},
        ],
    )
    steps = {
        "sa": [(0.0, 10.0), (25200.0, 60.0)],
        "at": [(0.0, 20.0), (25200.0, 20.0)],
        "sb": [(0.0, 30.0)],
        "bt": [(0.0, 30.0), (25200.0, 40.0)],
        "ab": [(0.0, 5.0)],
        "ba": [(0.0, 5.0)],
        "st": [(0.0, 100.0), (25200.0, 100.0)],
    }
    for clock, depart in (("06:00:00", 21600.0), ("07:00:00", 25200.0), ("09:00:00", 32400.0)):
        expected_arrival = _brute_force_time_dependent(graph, "S", "T", depart, steps)
        n_opt, e_opt, travel_s, fifo_ok, _stats = time_dependent_search(
            graph, "S", "T", depart, edge_travel_times=steps
        )
        assert fifo_ok is True
        assert n_opt is not None and e_opt is not None
        assert depart + travel_s == pytest.approx(expected_arrival)
        res = route(
            graph,
            RouteRequest(
                source="S",
                target="T",
                objective="fastest",
                departure_time=f"2026-12-24T{clock}",
                options={"edge_travel_times": steps},
            ),
            algorithm="time_dependent",
        )
        assert res.status == "ok"
        assert res.routes[0].cost == pytest.approx(expected_arrival - depart)
    assert _brute_force_time_dependent(graph, "S", "T", 25200.0, steps) == pytest.approx(25200.0 + 55.0)


def test_f5_time_dependent_stale_heap_entry() -> None:
    graph = graph_from_weight_edges(
        nodes=["S", "A", "B", "T"],
        edges=[
            {"id": "sa", "from": "S", "to": "A", "length_m": 1.0, "time_s": 10.0},
            {"id": "sb", "from": "S", "to": "B", "length_m": 1.0, "time_s": 1.0},
            {"id": "ba", "from": "B", "to": "A", "length_m": 1.0, "time_s": 1.0},
            {"id": "at", "from": "A", "to": "T", "length_m": 1.0, "time_s": 100.0},
            {"id": "bt", "from": "B", "to": "T", "length_m": 1.0, "time_s": 200.0},
        ],
    )
    n_opt, e_opt, travel_s, fifo_ok, stats = time_dependent_search(graph, "S", "T", 0.0)
    assert fifo_ok is True
    assert n_opt == ["S", "B", "A", "T"]
    assert e_opt == ["sb", "ba", "at"]
    assert travel_s == pytest.approx(102.0)
    assert stats.nodes_popped > stats.nodes_settled


def _yen_graph() -> Any:
    return graph_from_weight_edges(
        nodes=["S", "A", "B", "C", "T"],
        edges=[
            {"id": "sa", "from": "S", "to": "A", "length_m": 10.0, "time_s": 10.0},
            {"id": "at", "from": "A", "to": "T", "length_m": 10.0, "time_s": 10.0},
            {"id": "sb", "from": "S", "to": "B", "length_m": 12.0, "time_s": 12.0},
            {"id": "bt", "from": "B", "to": "T", "length_m": 12.0, "time_s": 12.0},
            {"id": "sc", "from": "S", "to": "C", "length_m": 15.0, "time_s": 15.0},
            {"id": "ct", "from": "C", "to": "T", "length_m": 15.0, "time_s": 15.0},
            {"id": "ab", "from": "A", "to": "B", "length_m": 1.0, "time_s": 1.0},
            {"id": "ba", "from": "B", "to": "A", "length_m": 1.0, "time_s": 1.0},
            {"id": "st", "from": "S", "to": "T", "length_m": 50.0, "time_s": 50.0},
        ],
    )


def test_f6_yen_loopless_k_limit_ordering_and_duplicates() -> None:
    graph = _yen_graph()
    res = route(graph, RouteRequest(source="S", target="T", k=3), algorithm="yen")
    assert res.status == "ok"
    assert len(res.routes) == 3
    costs = [r.cost for r in res.routes]
    assert costs == sorted(costs)
    assert costs == pytest.approx([20.0, 23.0, 23.0])
    edge_sets = [r.edges for r in res.routes]
    assert len(set(edge_sets)) == len(edge_sets)
    for item in res.routes:
        assert len(item.nodes) == len(set(item.nodes))
        assert item.nodes[0] == "S" and item.nodes[-1] == "T"
        assert item.cost == pytest.approx(sum(graph.edges[e].length_m for e in item.edges))

    many = route(graph, RouteRequest(source="S", target="T", k=10), algorithm="yen")
    assert many.status == "ok"
    assert len(many.routes) == 6
    assert any(w.startswith("k_greater_than_available: requested k=10, found 6") for w in many.warnings)
    assert [r.cost for r in many.routes] == sorted(r.cost for r in many.routes)
    assert len({r.edges for r in many.routes}) == 6

    single = route(graph, RouteRequest(source="S", target="T", k=1), algorithm="yen")
    assert single.status == "ok" and len(single.routes) == 1
    assert not any(w.startswith("f6_overlap_filter") for w in single.warnings)

    via_dijkstra = route(graph, RouteRequest(source="S", target="T", k=2), algorithm="dijkstra")
    assert via_dijkstra.status == "ok"
    assert via_dijkstra.algorithm == "yen"
    assert len(via_dijkstra.routes) == 2


def test_f6_yen_overlap_filter_thresholds() -> None:
    graph = _yen_graph()
    strict = route(
        graph,
        RouteRequest(source="S", target="T", k=3, options={"max_overlap": 0.0}),
        algorithm="yen",
    )
    assert strict.status == "ok"
    assert [r.cost for r in strict.routes] == pytest.approx([20.0, 24.0, 30.0])
    assert any(w.startswith("f6_overlap_filter: max_overlap=0.0") for w in strict.warnings)

    boundary = route(
        graph,
        RouteRequest(source="S", target="T", k=3, options={"max_overlap": 0.5}),
        algorithm="yen",
    )
    assert boundary.status == "ok"
    assert [r.cost for r in boundary.routes] == pytest.approx([20.0, 23.0, 23.0])

    default = route(
        graph,
        RouteRequest(source="S", target="T", k=3, options={"max_overlap": DEFAULT_MAX_OVERLAP}),
        algorithm="yen",
    )
    assert default.status == "ok"
    assert len(default.routes) == 3


def test_f6_yen_zero_length_overlap_and_disconnected() -> None:
    zero = graph_from_weight_edges(
        nodes=["S", "A", "T"],
        edges=[
            {"id": "st", "from": "S", "to": "T", "length_m": 0.0, "time_s": 1.0},
            {"id": "sa", "from": "S", "to": "A", "length_m": 0.0, "time_s": 1.0},
            {"id": "at", "from": "A", "to": "T", "length_m": 0.0, "time_s": 1.0},
        ],
    )
    res = route(
        zero,
        RouteRequest(source="S", target="T", k=2, options={"max_overlap": 0.0}),
        algorithm="yen",
    )
    assert res.status == "ok"
    assert len(res.routes) == 2

    disconnected = graph_from_weight_edges(
        nodes=["S", "T", "U"],
        edges=[{"id": "su", "from": "S", "to": "U", "weight": 1.0}],
    )
    miss = route(disconnected, RouteRequest(source="S", target="T", k=2), algorithm="yen")
    assert miss.status == "no_route" and miss.reason == "unreachable"


def test_astar_branches_and_unreachable_for_all_algorithms() -> None:
    graph = _mode_graph("motorcycle")
    explicit = route(
        graph,
        RouteRequest(source="A", target="D", objective="shortest"),
        algorithm="astar",
        heuristic=lambda _u, _t: 0.0,
    )
    assert explicit.status == "ok" and explicit.routes[0].cost == pytest.approx(200.0)
    fastest = route(
        graph,
        RouteRequest(source="A", target="D", objective="fastest"),
        algorithm="astar",
    )
    assert fastest.status == "ok" and fastest.routes[0].cost == pytest.approx(20.0)

    unreachable = graph_from_weight_edges(
        nodes=["S", "T", "U"],
        edges=[{"id": "su", "from": "S", "to": "U", "weight": 1.0}],
    )
    for algo in ("astar", "bidirectional", "alt", "ch"):
        miss = route(unreachable, RouteRequest(source="S", target="T"), algorithm=algo)
        assert miss.status == "no_route", algo
        assert miss.reason == "unreachable", algo
