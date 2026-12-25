"""Phase 7 system integration / E2E API tests (7.2, 7.4, 7.5)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from api.main import create_app, load_transit_network
from engine.routing import RoutingGraph, graph_from_weight_edges

GTFS_FIXTURE_DIR = Path(__file__).resolve().parents[1] / "fixtures" / "graph" / "gtfs"
ORIGIN = {"lon": 105.5005, "lat": 21.0020}
DEST = {"lon": 105.5105, "lat": 20.9985}


def _synthetic_graph() -> RoutingGraph:
    return graph_from_weight_edges(
        dataset_id="hoa-lac-syn",
        snapshot_id="synthetic-phase7",
        nodes=["A", "B", "C", "D"],
        edges=[
            {"id": "e_ab", "from": "A", "to": "B", "length_m": 100.0, "time_s": 20.0},
            {"id": "e_bd", "from": "B", "to": "D", "length_m": 100.0, "time_s": 20.0},
            {"id": "e_ac", "from": "A", "to": "C", "length_m": 140.0, "time_s": 28.0},
            {"id": "e_cd", "from": "C", "to": "D", "length_m": 140.0, "time_s": 28.0},
        ],
        coords={
            "A": (105.500, 21.000),
            "B": (105.501, 21.000),
            "C": (105.501, 21.001),
            "D": (105.502, 21.000),
        },
    )


def test_real_hoa_lac_modes_fail_closed_and_87_pois() -> None:
    app = create_app()
    with TestClient(app) as client:
        meta = client.get("/metadata")
        assert meta.status_code == 200
        body = meta.json()
        assert body["pois_count"] == 87
        assert {m["mode"] for m in body["modes"]} == {"foot", "motorcycle", "motorcar"}
        assert all(m["allowed_edges"] == 0 and m["routable"] is False for m in body["modes"])

        p1 = client.get("/pois/search", params={"q": "", "limit": 50, "offset": 0}).json()
        p2 = client.get("/pois/search", params={"q": "", "limit": 50, "offset": 50}).json()
        assert p1["total"] == 87
        assert len(p1["items"]) + len(p2["items"]) == 87

        for mode in ("foot", "motorcycle", "motorcar"):
            for objective in ("shortest", "fastest"):
                res = client.post(
                    "/route",
                    json={
                        "origin": ORIGIN,
                        "destination": DEST,
                        "mode": mode,
                        "objective": objective,
                        "algorithm": "dijkstra",
                    },
                )
                assert res.status_code == 200
                data = res.json()
                assert data["status"] == "no_allowed_edges"
                assert data["reason"] == "EVIDENCE_UNVERIFIED"
                assert data["routes"] == []
                assert data["search_trace"] is None


def test_synthetic_f3_f4_f5_f6_end_to_end() -> None:
    g = _synthetic_graph()
    app = create_app(routing_graphs={"foot": g, "motorcycle": g, "motorcar": g})
    with TestClient(app) as client:
        req_base = {
            "origin": {"lon": 105.500, "lat": 21.000},
            "destination": {"lon": 105.502, "lat": 21.000},
            "mode": "foot",
            "objective": "shortest",
        }
        # F6 Yen k=2 + F4 search_trace with coords
        yen = client.post("/route", json={**req_base, "algorithm": "yen", "k": 2}).json()
        assert yen["status"] == "ok"
        assert len(yen["routes"]) == 2
        assert yen["routes"][0]["cost"] <= yen["routes"][1]["cost"]
        assert yen["search_trace"] is not None
        assert yen["search_trace"]["expanded"][0]["lon"] is not None

        # F5 time_dependent
        td = client.post(
            "/route",
            json={
                **req_base,
                "objective": "fastest",
                "algorithm": "time_dependent",
                "departure_time": "2026-12-24T07:30:00",
            },
        ).json()
        assert td["status"] == "ok"
        assert td["routes"][0]["distance_m"] == 200.0

        # F3 avoid_area around B forces detour through C
        avoid = client.post(
            "/route",
            json={
                **req_base,
                "algorithm": "dijkstra",
                "avoid_area": {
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
                },
            },
        ).json()
        assert avoid["status"] == "ok"
        assert "C" in avoid["routes"][0]["nodes"]
        assert "B" not in avoid["routes"][0]["nodes"]


def test_gtfs_fixture_loaded_into_api_transit() -> None:
    network = load_transit_network(GTFS_FIXTURE_DIR)
    assert network is not None
    c0 = network.connections[0]
    app = create_app(transit_network=network)
    with TestClient(app) as client:
        res = client.post(
            "/transit",
            json={
                "source": c0.from_stop_id,
                "target": c0.to_stop_id,
                "departure_time": "2026-01-01T00:00:00",
            },
        )
        assert res.status_code == 200
        body = res.json()
        assert body["status"] == "ok"
        assert body["found"] is True
        assert body["journey"]["stops"] == [c0.from_stop_id, c0.to_stop_id]
        assert body["warnings"]


def test_resilience_missing_graph_and_bad_gtfs_dir(monkeypatch: object, tmp_path: Path) -> None:
    bad_gtfs = tmp_path / "bad_gtfs"
    bad_gtfs.mkdir()
    (bad_gtfs / "stops.txt").write_text("stop_id\nS1\n", encoding="utf-8")
    monkeypatch.setenv("HOLAROUTE_GTFS_DIR", str(bad_gtfs))  # type: ignore[attr-defined]

    app = create_app(graph_dir=tmp_path / "does_not_exist")
    with TestClient(app) as client:
        assert client.get("/ready").json()["ready"] is False
        assert client.get("/metadata").status_code == 503
        assert client.post("/route", json={"origin": ORIGIN, "destination": DEST}).status_code == 503
        transit = client.post(
            "/transit",
            json={"source": "A", "target": "B", "departure_time": "2026-01-01T07:00:00"},
        )
        assert transit.status_code == 200
        assert transit.json()["status"] == "no_service"
