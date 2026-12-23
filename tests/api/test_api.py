"""API contract and integration tests for HolaRoute FastAPI service (Phase 5)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from api.main import create_app
from api.schemas import POIItem
from engine.routing import graph_from_weight_edges


def _sample_pois() -> list[POIItem]:
    return [
        POIItem(
            id="poi:gate3",
            name="Cổng số 3 ĐHQGHN",
            category="gate",
            lon=105.52189,
            lat=20.99855,
            source="vnu_kml",
            evidence_status="vnu_current_map",
        ),
        POIItem(
            id="poi:gate4",
            name="Cổng số 4 ĐHQGHN",
            category="gate",
            lon=105.51786,
            lat=20.99095,
            source="vnu_kml",
            evidence_status="vnu_current_map",
        ),
    ]


def _sample_graph():
    return graph_from_weight_edges(
        dataset_id="hoa-lac-syn",
        snapshot_id="syn-v1",
        nodes=["A", "B", "C"],
        edges=[
            {"id": "ab", "from": "A", "to": "B", "length_m": 100.0, "time_s": 50.0},
            {"id": "bc", "from": "B", "to": "C", "length_m": 100.0, "time_s": 50.0},
            {"id": "ac", "from": "A", "to": "C", "length_m": 300.0, "time_s": 10.0},
        ],
        coords={"A": (105.510, 21.000), "B": (105.511, 21.000), "C": (105.512, 21.000)},
        crs="EPSG:4326",
        mode="foot",
    )


def test_health_ready_metadata_real_package() -> None:
    app = create_app(graph_dir=Path("data/processed/graphs"), pois=_sample_pois())
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        ready = client.get("/ready")
        assert ready.status_code == 200
        assert ready.json()["ready"] is True
        assert "X-Request-ID" in ready.headers

        meta = client.get("/metadata")
        assert meta.status_code == 200
        body = meta.json()
        assert body["pois_count"] == 2
        assert [m["mode"] for m in body["modes"]] == ["foot", "motorcycle", "motorcar"]
        assert all(m["allowed_edges"] == 0 and not m["routable"] for m in body["modes"])

        # Real Hòa Lạc profile must stay fail-closed (no fake route).
        route_res = client.post(
            "/route",
            json={
                "origin": {"lon": 105.51, "lat": 21.00},
                "destination": {"lon": 105.52, "lat": 21.01},
                "mode": "foot",
                "objective": "shortest",
            },
        )
        assert route_res.status_code == 200
        payload = route_res.json()
        assert payload["status"] == "no_allowed_edges"
        assert payload["reason"] == "EVIDENCE_UNVERIFIED"
        assert payload["routes"] == []


def test_ready_503_when_graph_dir_missing(tmp_path: Path) -> None:
    app = create_app(graph_dir=tmp_path / "missing")
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        ready = client.get("/ready")
        assert ready.status_code == 503
        assert ready.json()["ready"] is False
        assert client.get("/metadata").status_code == 503
        r = client.post(
            "/route",
            json={"origin": {"lon": 105.5, "lat": 21.0}, "destination": {"lon": 105.51, "lat": 21.01}},
        )
        assert r.status_code == 503
        assert r.json()["status"] == "graph_unavailable"


def test_poi_search_vietnamese_and_bounds() -> None:
    app = create_app(routing_graphs={"foot": _sample_graph()}, pois=_sample_pois())
    with TestClient(app) as client:
        r1 = client.get("/pois/search", params={"q": "cong so 3"})
        assert r1.status_code == 200
        assert r1.json()["total"] == 1
        assert r1.json()["items"][0]["name"] == "Cổng số 3 ĐHQGHN"

        r2 = client.get("/pois/search", params={"q": "đhqghn", "category": "gate", "limit": 1, "offset": 1})
        assert r2.status_code == 200
        assert r2.json()["total"] == 2
        assert len(r2.json()["items"]) == 1

        assert client.get("/pois/search", params={"limit": 100}).status_code == 422


def test_route_shortest_fastest_snap_failed_and_validation() -> None:
    app = create_app(routing_graphs={"foot": _sample_graph()})
    with TestClient(app) as client:
        shortest = client.post(
            "/route",
            json={
                "origin": {"lon": 105.510, "lat": 21.000},
                "destination": {"lon": 105.512, "lat": 21.000},
                "mode": "foot",
                "objective": "shortest",
            },
        )
        assert shortest.status_code == 200
        s_body = shortest.json()
        assert s_body["status"] == "ok"
        assert s_body["routes"][0]["cost"] == 200.0
        assert s_body["routes"][0]["edges"] == ["ab", "bc"]
        assert "engine_ms" in s_body["timing_ms"]

        fastest = client.post(
            "/route",
            json={
                "origin": {"lon": 105.510, "lat": 21.000},
                "destination": {"lon": 105.512, "lat": 21.000},
                "mode": "foot",
                "objective": "fastest",
            },
        )
        assert fastest.status_code == 200
        assert fastest.json()["routes"][0]["edges"] == ["ac"]
        assert fastest.json()["routes"][0]["cost"] == 10.0

        # Snap out of range must fail cleanly.
        far = client.post(
            "/route",
            json={
                "origin": {"lon": 105.600, "lat": 21.100},
                "destination": {"lon": 105.512, "lat": 21.000},
                "mode": "foot",
                "max_snap_m": 50.0,
            },
        )
        assert far.status_code == 200
        assert far.json()["status"] == "snap_failed"

        # Invalid coordinate bounds rejected with 422.
        bad = client.post(
            "/route",
            json={
                "origin": {"lon": 200.0, "lat": 21.0},
                "destination": {"lon": 105.512, "lat": 21.0},
            },
        )
        assert bad.status_code == 422


def test_transit_no_service_and_happy_path() -> None:
    app_empty = create_app(routing_graphs={"foot": _sample_graph()})
    with TestClient(app_empty) as client:
        r = client.post(
            "/transit",
            json={"source": "S0", "target": "S1", "departure_time": "2026-01-01T07:00:00"},
        )
        assert r.status_code == 200
        assert r.json()["status"] == "no_service"
        assert r.json()["found"] is False

    net = {
        "connections": [
            {"connection_id": "c1", "from_stop": "S0", "to_stop": "S1", "departure_sec": 25200.0, "arrival_sec": 25500.0, "trip_id": "T1", "route_id": "R1"}
        ]
    }
    app_ok = create_app(routing_graphs={"foot": _sample_graph()}, transit_network=net)
    with TestClient(app_ok) as client:
        r2 = client.post(
            "/transit",
            json={"source": "S0", "target": "S1", "departure_time": "2026-01-01T07:00:00"},
        )
        assert r2.status_code == 200
        assert r2.json()["status"] == "ok"
        assert r2.json()["found"] is True
        assert r2.json()["journey"]["arrival_sec"] == 25500.0
