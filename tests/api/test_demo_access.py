"""Focused tests for opt-in HOLAROUTE_ACCESS_PROFILE=osm_heuristic_demo mode."""

from __future__ import annotations

from fastapi.testclient import TestClient

from api.demo_access import load_osm_heuristic_demo_graphs
from api.main import create_app


def test_demo_graphs_exclude_construction_and_proposed() -> None:
    graphs = load_osm_heuristic_demo_graphs()
    assert set(graphs) == {"foot", "motorcycle", "motorcar"}
    for mode, g in graphs.items():
        assert len(g.edges) > 0, f"{mode} should have demo edges"
        assert g.coords, f"{mode} should include node coordinates"
        assert all(
            e.evidence_status == "osm_tag_heuristic_demo"
            for e in g.edges.values()
        )


def test_demo_profile_api_returns_real_route_with_warning(monkeypatch: object) -> None:
    monkeypatch.setenv("HOLAROUTE_ACCESS_PROFILE", "osm_heuristic_demo")  # type: ignore[attr-defined]
    app = create_app()
    with TestClient(app) as client:
        meta = client.get("/metadata")
        assert meta.status_code == 200
        body = meta.json()
        assert body["dataset_id"] == "hoa-lac-demo"
        assert all(m["routable"] is True and m["status"] == "ok_osm_heuristic_demo" for m in body["modes"])
        assert "CHẾ ĐỘ DEMO" in body["limitations"][0]

        res = client.post(
            "/route",
            json={
                "origin": {"lon": 105.5085, "lat": 20.9982},
                "destination": {"lon": 105.5142, "lat": 20.9957},
                "mode": "foot",
                "objective": "shortest",
                "algorithm": "dijkstra",
                "max_snap_m": 250.0,
            },
        )
        assert res.status_code == 200
        rdata = res.json()
        assert rdata["status"] == "ok"
        assert rdata["routes"][0]["distance_m"] > 0
        assert rdata["routes"][0]["geometry"]["type"] == "LineString"
