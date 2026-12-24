"""Unit tests for safe mode-aware snapping (Phase 5.3)."""

from __future__ import annotations

from api.snapping import snap_point_to_graph
from engine.routing import graph_from_weight_edges


def test_snap_respects_allowed_layer_and_barriers() -> None:
    graph = graph_from_weight_edges(
        nodes=["A", "B", "C", "D"],
        edges=[
            {"id": "ab", "from": "A", "to": "B", "weight": 100.0, "layer": 0, "access_state": "allowed"},
            {"id": "bc", "from": "B", "to": "C", "weight": 100.0, "layer": 1, "access_state": "allowed"},
            {"id": "cd", "from": "C", "to": "D", "weight": 100.0, "layer": 0, "access_state": "unknown"},
        ],
        coords={
            "A": (105.500, 21.000),
            "B": (105.502, 21.000),
            "C": (105.502, 21.001),
            "D": (105.504, 21.001),
        },
        crs="EPSG:4326",
    )
    mid = snap_point_to_graph(graph, 105.501, 21.00005, max_snap_m=50.0, allowed_layer=0)
    assert mid.ok is True
    assert mid.edge_id == "ab"
    assert mid.target_kind == "edge"
    assert mid.snapped_coord is not None
    assert mid.snap_distance_m is not None and mid.snap_distance_m < 10.0

    over = snap_point_to_graph(graph, 105.502, 21.0005, max_snap_m=50.0, allowed_layer=1)
    assert over.ok is True and over.edge_id == "bc"

    bar = snap_point_to_graph(graph, 105.500, 21.000, max_snap_m=50.0, allowed_layer=0, blocked_nodes={"A"})
    assert bar.ok is True and bar.node_id == "B"

    unk = snap_point_to_graph(graph, 105.503, 21.001, max_snap_m=50.0, allowed_layer=0)
    assert unk.ok is False and unk.reason == "exceeds_max_snap_distance"


def test_snap_empty_graph_fails_closed() -> None:
    empty = graph_from_weight_edges(nodes=["A"], edges=[])
    res = snap_point_to_graph(empty, 105.5, 21.0)
    assert res.ok is False and res.reason == "no_allowed_edges"
