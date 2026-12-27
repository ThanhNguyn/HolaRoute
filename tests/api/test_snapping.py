"""Tests for safe mode-aware snapping (Phase 5.3) and real VNU POI catalogue."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from api.main import create_app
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
    # Midpoint projection onto edge `ab` is ~5.5 m perpendicular, but ~104 m to nearest endpoint.
    # Reject under max_snap_m=50 so routing never silently jumps > max_snap_m from user point.
    mid_rejected = snap_point_to_graph(graph, 105.501, 21.00005, max_snap_m=50.0, allowed_layer=0)
    assert mid_rejected.ok is False and mid_rejected.reason == "exceeds_max_snap_distance"
    assert mid_rejected.snap_distance_m is not None and mid_rejected.snap_distance_m > 100.0

    # With max_snap_m=120, snap succeeds and reports real endpoint distance.
    mid = snap_point_to_graph(graph, 105.501, 21.00005, max_snap_m=120.0, allowed_layer=0)
    assert mid.ok is True
    assert mid.edge_id == "ab"
    assert mid.target_kind == "edge"
    assert mid.snapped_coord is not None
    assert mid.snap_distance_m is not None and 100.0 < mid.snap_distance_m < 110.0

    # Layer filter skips ground edge `ab` and snaps to overpass `bc` (endpoint ~55.6 m away).
    over = snap_point_to_graph(graph, 105.502, 21.0005, max_snap_m=60.0, allowed_layer=1)
    assert over.ok is True and over.edge_id == "bc"

    # Blocked barrier node forces snapping to the non-blocked endpoint B (~207.6 m away).
    bar_rejected = snap_point_to_graph(graph, 105.500, 21.000, max_snap_m=50.0, allowed_layer=0, blocked_nodes={"A"})
    assert bar_rejected.ok is False and bar_rejected.reason == "exceeds_max_snap_distance"
    bar = snap_point_to_graph(graph, 105.500, 21.000, max_snap_m=220.0, allowed_layer=0, blocked_nodes={"A"})
    assert bar.ok is True and bar.node_id == "B"

    # Unknown edge `cd` is never snapped to.
    unk = snap_point_to_graph(graph, 105.503, 21.001, max_snap_m=50.0, allowed_layer=0)
    assert unk.ok is False and unk.reason == "exceeds_max_snap_distance"


def test_snap_empty_graph_fails_closed() -> None:
    empty = graph_from_weight_edges(nodes=["A"], edges=[])
    res = snap_point_to_graph(empty, 105.5, 21.0)
    assert res.ok is False and res.reason == "no_allowed_edges"


def test_real_vnu_poi_catalogue_loaded_by_default() -> None:
    app = create_app(graph_dir=Path("data/processed/graphs"))
    with TestClient(app) as client:
        meta = client.get("/metadata")
        assert meta.status_code == 200
        assert meta.json()["pois_count"] == 87

        r = client.get("/pois/search", params={"q": "cong so 3"})
        assert r.status_code == 200
        assert r.json()["total"] >= 1
