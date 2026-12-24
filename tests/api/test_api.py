"""API contract and integration tests for HolaRoute FastAPI service (Phase 5)."""

from __future__ import annotations

from pathlib import Path

import pytest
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


def test_cors_default_local_origin_and_request_id() -> None:
    app = create_app(routing_graphs={"foot": _sample_graph()})
    with TestClient(app) as client:
        preflight = client.options(
            "/route",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type,x-request-id",
            },
        )
        assert preflight.status_code == 200
        assert preflight.headers["access-control-allow-origin"] == "http://localhost:5173"
        assert "POST" in preflight.headers["access-control-allow-methods"]
        allowed_headers = preflight.headers["access-control-allow-headers"].lower()
        assert "content-type" in allowed_headers
        assert "x-request-id" in allowed_headers
        assert "X-Request-ID" in preflight.headers

        posted = client.post(
            "/route",
            headers={"Origin": "http://127.0.0.1:5173"},
            json={
                "origin": {"lon": 105.510, "lat": 21.000},
                "destination": {"lon": 105.512, "lat": 21.000},
                "mode": "foot",
            },
        )
        assert posted.status_code == 200
        assert posted.headers["access-control-allow-origin"] == "http://127.0.0.1:5173"
        assert posted.headers["access-control-expose-headers"] == "X-Request-ID"
        assert "X-Request-ID" in posted.headers

        blocked = client.get("/health", headers={"Origin": "http://evil.example"})
        assert blocked.status_code == 200
        assert "access-control-allow-origin" not in blocked.headers


def test_cors_env_override_and_rejects_wildcard(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HOLAROUTE_CORS_ORIGINS", "http://localhost:3000, http://127.0.0.1:3000")
    app = create_app(routing_graphs={"foot": _sample_graph()})
    with TestClient(app) as client:
        allowed = client.options(
            "/route",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST",
            },
        )
        assert allowed.headers["access-control-allow-origin"] == "http://localhost:3000"
        blocked = client.options(
            "/route",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "POST",
            },
        )
        assert "access-control-allow-origin" not in blocked.headers

    monkeypatch.setenv("HOLAROUTE_CORS_ORIGINS", "*")
    with pytest.raises(ValueError, match="must list explicit origins"):
        create_app(routing_graphs={"foot": _sample_graph()})


def test_route_search_trace_f4_vertices_and_coords() -> None:
    app = create_app(routing_graphs={"foot": _sample_graph()})
    with TestClient(app) as client:
        base = {
            "origin": {"lon": 105.510, "lat": 21.000},
            "destination": {"lon": 105.512, "lat": 21.000},
            "mode": "foot",
        }
        shortest = client.post("/route", json={**base, "objective": "shortest"})
        assert shortest.status_code == 200
        trace = shortest.json()["search_trace"]
        assert trace is not None
        assert trace["algorithm"] == "dijkstra"
        assert trace["objective"] == "shortest"
        assert [v["node_id"] for v in trace["expanded"]] == ["A", "B", "C"]
        assert [v["node_id"] for v in trace["settled"]] == ["A", "B", "C"]
        assert trace["settled"][0] == {
            "node_id": "A",
            "phase": "forward",
            "order": 0,
            "lon": 105.510,
            "lat": 21.000,
        }

        fastest = client.post("/route", json={**base, "objective": "fastest"})
        assert fastest.status_code == 200
        assert [v["node_id"] for v in fastest.json()["search_trace"]["settled"]] == ["A", "C"]

        yen = client.post("/route", json={**base, "algorithm": "yen", "k": 2})
        assert yen.status_code == 200
        assert len(yen.json()["routes"]) == 2
        assert yen.json()["search_trace"]["algorithm"] == "yen"

        far = client.post(
            "/route",
            json={**base, "origin": {"lon": 105.600, "lat": 21.100}, "max_snap_m": 50.0},
        )
        assert far.json()["status"] == "snap_failed"
        assert far.json()["search_trace"] is None

    real_app = create_app(graph_dir=Path("data/processed/graphs"), pois=_sample_pois())
    with TestClient(real_app) as client:
        res = client.post(
            "/route",
            json={
                "origin": {"lon": 105.51, "lat": 21.00},
                "destination": {"lon": 105.52, "lat": 21.01},
            },
        )
        assert res.json()["status"] == "no_allowed_edges"
        assert res.json()["search_trace"] is None


def test_route_search_trace_keeps_events_on_no_route() -> None:
    graph = graph_from_weight_edges(
        nodes=["A", "B", "D", "E"],
        edges=[
            {"id": "ab", "from": "A", "to": "B", "length_m": 10.0, "time_s": 10.0},
            {"id": "de", "from": "D", "to": "E", "length_m": 10.0, "time_s": 10.0},
        ],
        coords={"A": (105.510, 21.000), "B": (105.511, 21.000), "D": (105.520, 21.000), "E": (105.521, 21.000)},
        crs="EPSG:4326",
    )
    app = create_app(routing_graphs={"foot": graph})
    with TestClient(app) as client:
        res = client.post(
            "/route",
            json={
                "origin": {"lon": 105.510, "lat": 21.000},
                "destination": {"lon": 105.521, "lat": 21.000},
                "mode": "foot",
            },
        )
        assert res.status_code == 200
        body = res.json()
        assert body["status"] == "no_route"
        assert body["routes"] == []
        assert [v["node_id"] for v in body["search_trace"]["settled"]] == ["A", "B"]


def test_openapi_exposes_f4_trace_schema_for_typed_clients() -> None:
    app = create_app(routing_graphs={"foot": _sample_graph()})
    with TestClient(app) as client:
        spec = client.get("/openapi.json").json()
        schemas = spec["components"]["schemas"]
        route_props = schemas["RouteAPIResponse"]["properties"]
        assert "search_trace" in route_props
        assert set(schemas["SearchTraceResponse"]["properties"]) == {
            "algorithm",
            "objective",
            "expanded",
            "settled",
        }
        assert set(schemas["SearchTraceVertex"]["properties"]) == {
            "node_id",
            "phase",
            "order",
            "lon",
            "lat",
        }
