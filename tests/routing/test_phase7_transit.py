"""Phase 7.5 F7/N4 tests: GTFS service date, timezone, waiting, transfers, walking
legs, no-service, and an independent time-expanded earliest-arrival oracle."""

from __future__ import annotations

import heapq
import math
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Mapping

import pytest
from hypothesis import given, settings, strategies as st

from engine.graph.transit import (
    AccessLink,
    ServiceCalendar,
    Stop,
    StopWalkLink,
    TransferModel,
    TransferRule,
    TransitConnection,
    TransitNetwork,
    build_transit_network,
    load_normalized_gtfs,
)
from engine.routing import plan_transit_journey
from engine.routing import transit as transit_mod
from engine.routing.transit import TransitLeg

GTFS_DIR = Path(__file__).resolve().parents[1] / "fixtures" / "graph" / "gtfs"


def _fixture_network() -> TransitNetwork:
    return build_transit_network(load_normalized_gtfs(GTFS_DIR))


def _synthetic_network() -> TransitNetwork:
    stops = {
        "S1": Stop("S1", "Stop 1", 105.500, 21.000, "gtfs:stops/S1"),
        "S2": Stop("S2", "Stop 2", 105.501, 21.000, "gtfs:stops/S2"),
        "S3": Stop("S3", "Stop 3", 105.502, 21.000, "gtfs:stops/S3"),
        "S4": Stop("S4", "Stop 4", 105.503, 21.000, "gtfs:stops/S4"),
    }
    connections = (
        TransitConnection("c1", "T1", "R1", "WK", "S1", "S2", 100, 200, 1, 2, ("gtfs:stop_times/T1/1",)),
        TransitConnection("c2", "T2", "R2", "WK", "S3", "S4", 300, 400, 1, 2, ("gtfs:stop_times/T2/1",)),
        TransitConnection("c3", "T3", "R3", "WK", "S2", "S3", 300, 350, 1, 2, ("gtfs:stop_times/T3/1",)),
    )
    trips = {
        "T1": {"trip_id": "T1", "route_id": "R1", "service_id": "WK"},
        "T2": {"trip_id": "T2", "route_id": "R2", "service_id": "WK"},
        "T3": {"trip_id": "T3", "route_id": "R3", "service_id": "WK"},
    }
    routes = {
        "R1": {"route_id": "R1", "route_type": "3"},
        "R2": {"route_id": "R2", "route_type": "3"},
        "R3": {"route_id": "R3", "route_type": "3"},
    }
    network = TransitNetwork(
        feed_id="syn",
        timezone="Asia/Ho_Chi_Minh",
        stops=stops,
        connections=connections,
        calendars={"WK": ServiceCalendar("WK", (True,) * 7, "20260101", "20261231", "gtfs:calendar/WK")},
        transfers=(),
        trips=trips,
        routes=routes,
    )
    network.validate()
    return network


def _transfer_model(
    network: TransitNetwork,
    *,
    walk_links: tuple[StopWalkLink, ...] = (),
    access_links: tuple[AccessLink, ...] = (),
) -> TransferModel:
    return TransferModel(
        network=network,
        stop_walk_links=walk_links,
        access_links=access_links,
        max_walk_m=400.0,
        foot_speed_mps=1.25,
        source="phase-7 test transfer model",
    )


# ---------------------------------------------------------------------------
# Independent time-expanded oracle (N4)
# ---------------------------------------------------------------------------


def _oracle_connections(network: Any, service_date: str) -> list[tuple[str, str, float, float]]:
    raw = network.get("connections", ()) if isinstance(network, Mapping) else network.connections
    out: list[tuple[str, str, float, float]] = []
    for c in raw:
        if isinstance(c, Mapping):
            u = str(c.get("from_stop", c.get("from_stop_id")))
            v = str(c.get("to_stop", c.get("to_stop_id")))
            dep = float(c["departure_sec"])
            arr = float(c["arrival_sec"])
            service_id = str(c.get("service_id", ""))
        else:
            u = str(c.from_stop_id)
            v = str(c.to_stop_id)
            dep = float(c.departure_sec)
            arr = float(c.arrival_sec)
            service_id = str(getattr(c, "service_id", ""))
        if service_date and service_id and hasattr(network, "service_active_on"):
            if not network.service_active_on(service_id, service_date):
                continue
        out.append((u, v, dep, arr))
    return out


def _time_expanded_arrival(
    connections: list[tuple[str, str, float, float]],
    walk_edges: list[tuple[str, str, float]],
    source: str,
    target: str,
    depart: float,
) -> float | None:
    """Earliest arrival by Dijkstra over a time-expanded event graph."""
    usable = [c for c in connections if c[2] >= depart - 1e-9]
    max_time = max([depart] + [c[3] for c in usable])
    cap = max_time + sum(w for _, _, w in walk_edges) + 1.0

    def key(t: float) -> float:
        return round(t, 9)

    times: dict[str, set[float]] = {source: {key(depart)}}
    for u, v, dep, arr in usable:
        times.setdefault(u, set()).add(key(dep))
        times.setdefault(v, set()).add(key(arr))
    changed = True
    while changed:
        changed = False
        for u, ts in list(times.items()):
            for a, b, w in walk_edges:
                if a != u:
                    continue
                bucket = times.setdefault(b, set())
                for t in list(ts):
                    nt = key(t + w)
                    if nt <= cap + 1e-9 and nt not in bucket:
                        bucket.add(nt)
                        changed = True

    ordered = {node: sorted(ts) for node, ts in times.items()}
    adj: dict[tuple[str, float], list[tuple[tuple[str, float], float]]] = {}
    for node, ts in ordered.items():
        for t1, t2 in zip(ts, ts[1:]):
            adj.setdefault((node, t1), []).append(((node, t2), t2 - t1))
    for u, v, dep, arr in usable:
        adj.setdefault((u, key(dep)), []).append(((v, key(arr)), arr - dep))
    for u, v, w in walk_edges:
        for t in ordered.get(u, []):
            nt = key(t + w)
            if nt in ordered.get(v, []):
                adj.setdefault((u, t), []).append(((v, nt), w))

    start = (source, key(depart))
    dist: dict[tuple[str, float], float] = {start: depart}
    heap: list[tuple[float, str, float]] = [(depart, source, key(depart))]
    while heap:
        cost, u, t = heapq.heappop(heap)
        if cost > dist.get((u, t), math.inf) + 1e-9:
            continue
        if u == target:
            return cost
        for (v, t2), w in adj.get((u, t), ()):
            nc = cost + w
            if nc < dist.get((v, t2), math.inf) - 1e-9:
                dist[(v, t2)] = nc
                heapq.heappush(heap, (nc, v, t2))
    return None


# ---------------------------------------------------------------------------
# GTFS service calendar, timezone, waiting, transfers, walking legs
# ---------------------------------------------------------------------------


def test_gtfs_fixture_service_date_and_exceptions() -> None:
    net = _fixture_network()
    monday = plan_transit_journey(net, source="S1", target="S3", departure_time="2026-01-05T06:59:00")
    assert monday.found is True
    assert monday.service_date == "2026-01-05"
    assert monday.arrival_sec == pytest.approx(26400.0)
    assert monday.travel_time_s == pytest.approx(26400.0 - (6 * 3600 + 59 * 60))
    assert monday.stops == ("S1", "S2", "S3")
    assert [leg.kind for leg in monday.legs] == ["connection", "connection"]
    assert monday.legs[0].connection_id == "T1:1->2"
    assert monday.legs[1].connection_id == "T1:2->3"
    assert monday.legs[1].departure_sec - monday.legs[0].arrival_sec == pytest.approx(30.0)
    payload = monday.to_dict()
    assert payload["stops"] == ["S1", "S2", "S3"]
    assert payload["legs"][0]["kind"] == "connection"

    miss = plan_transit_journey(net, source="S1", target="S3", departure_time="2026-01-05T07:10:00")
    assert miss.found is False and miss.arrival_sec is None and miss.stops == ()

    saturday = plan_transit_journey(net, source="S1", target="S2", departure_time="2026-01-03T09:00:00")
    assert saturday.found is True and saturday.arrival_sec == pytest.approx(34200.0)
    assert saturday.legs[0].trip_id == "T3"
    assert plan_transit_journey(net, source="S1", target="S3", departure_time="2026-01-03T06:00:00").found is False

    exception = plan_transit_journey(net, source="S1", target="S2", departure_time="2026-01-01T09:00:00")
    assert exception.found is True and exception.arrival_sec == pytest.approx(34200.0)
    assert plan_transit_journey(net, source="S1", target="S3", departure_time="2026-01-01T06:00:00").found is False

    out_of_range = plan_transit_journey(net, source="S1", target="S2", departure_time="2027-01-05T09:00:00")
    assert out_of_range.found is False

    legacy = plan_transit_journey(net, source="S1", target="S3", departure_time=0)
    assert legacy.found is True and legacy.arrival_sec == pytest.approx(26400.0)
    assert legacy.service_date == ""


def test_timezone_handling() -> None:
    net = _fixture_network()
    utc = plan_transit_journey(net, source="S1", target="S3", departure_time="2026-01-05T00:00:00+00:00")
    assert utc.found is True
    assert utc.departure_sec == pytest.approx(25200.0)
    assert utc.arrival_sec == pytest.approx(26400.0)
    assert utc.service_date == "2026-01-05"

    explicit = plan_transit_journey(net, source="S1", target="S3", departure_time="2026-01-05T07:00:00+07:00")
    assert explicit.found is True and explicit.departure_sec == pytest.approx(25200.0)

    zulu = plan_transit_journey(net, source="S1", target="S2", departure_time="2026-01-03T02:00:00Z")
    assert zulu.found is True and zulu.arrival_sec == pytest.approx(34200.0)

    crossing_midnight = plan_transit_journey(
        net, source="S1", target="S3", departure_time="2026-01-04T17:00:00+00:00"
    )
    assert crossing_midnight.found is True
    assert crossing_midnight.service_date == "2026-01-05"
    assert crossing_midnight.departure_sec == pytest.approx(0.0)

    overridden = plan_transit_journey(
        net,
        source="S1",
        target="S3",
        departure_time="2026-01-04T17:00:00+00:00",
        service_date="2026-01-04",
    )
    assert overridden.found is False

    with pytest.raises(ValueError, match="invalid_timezone"):
        plan_transit_journey(
            {"connections": [], "timezone": "Mars/Olympus"},
            source="S1",
            target="S2",
            departure_time=0,
        )
    utc_network = {"connections": [], "timezone": "UTC"}
    assert plan_transit_journey(utc_network, source="A", target="A", departure_time=0).found is True


def test_waiting_and_connection_legs() -> None:
    net = _synthetic_network()
    journey = plan_transit_journey(net, source="S1", target="S3", departure_time=0, service_date="2026-01-05")
    assert journey.found is True
    assert journey.arrival_sec == pytest.approx(350.0)
    assert journey.travel_time_s == pytest.approx(350.0)
    assert journey.stops == ("S1", "S2", "S3")
    assert [leg.kind for leg in journey.legs] == ["connection", "connection"]
    assert journey.legs[0].connection_id == "c1"
    assert journey.legs[1].connection_id == "c3"
    assert journey.legs[0].arrival_sec == pytest.approx(200.0)
    assert journey.legs[1].departure_sec == pytest.approx(300.0)

    same = plan_transit_journey(net, source="S2", target="S2", departure_time=50)
    assert same.found is True and same.arrival_sec == pytest.approx(50.0)
    assert same.travel_time_s == 0.0 and same.stops == ("S2",) and same.legs == ()


def test_transfer_walk_links_and_gtfs_transfer_rules() -> None:
    net = _synthetic_network()
    base = plan_transit_journey(net, source="S1", target="S4", departure_time=0, service_date="2026-01-05")
    assert base.found is False

    walk = _transfer_model(net, walk_links=(StopWalkLink("S2", "S3", 80.0, 50.0, "derived:walk/S2/S3"),))
    with_walk = plan_transit_journey(
        net, source="S1", target="S4", departure_time=0, service_date="2026-01-05", transfer_model=walk
    )
    assert with_walk.found is True
    assert with_walk.arrival_sec == pytest.approx(400.0)
    assert with_walk.stops == ("S1", "S2", "S3", "S4")
    assert [leg.kind for leg in with_walk.legs] == ["connection", "footpath", "connection"]
    assert with_walk.legs[1].to_dict()["walk_time_s"] == pytest.approx(50.0)
    assert with_walk.legs[1].source_ref == "derived:walk/S2/S3"

    long_rule = replace(net, transfers=(TransferRule("S2", "S3", 120, 1, "gtfs:transfers/S2/S3"),))
    long_net = replace(long_rule, connections=net.connections, trips=net.trips)
    long_walk = _transfer_model(
        long_net, walk_links=(StopWalkLink("S2", "S3", 80.0, 50.0, "derived:walk/S2/S3"),)
    )
    missed = plan_transit_journey(
        long_net, source="S1", target="S4", departure_time=0, service_date="2026-01-05", transfer_model=long_walk
    )
    assert missed.found is False

    short_rule = replace(net, transfers=(TransferRule("S2", "S3", 40, 1, "gtfs:transfers/S2/S3"),))
    short_walk = _transfer_model(
        short_rule, walk_links=(StopWalkLink("S2", "S3", 80.0, 50.0, "derived:walk/S2/S3"),)
    )
    kept = plan_transit_journey(
        short_rule, source="S1", target="S4", departure_time=0, service_date="2026-01-05", transfer_model=short_walk
    )
    assert kept.found is True and kept.arrival_sec == pytest.approx(400.0)

    rule_only = _transfer_model(long_rule)
    assert (
        plan_transit_journey(
            long_rule, source="S1", target="S4", departure_time=0, service_date="2026-01-05", transfer_model=rule_only
        ).found
        is False
    )
    short_rule_only = _transfer_model(short_rule)
    assert (
        plan_transit_journey(
            short_rule, source="S1", target="S4", departure_time=0, service_date="2026-01-05", transfer_model=short_rule_only
        ).found
        is True
    )


def test_mapping_transfer_model_and_invalid_walk_entries() -> None:
    net = _synthetic_network()
    footpaths = {
        "footpaths": [],
        "stop_walk_links": [
            {"from_stop_id": "S2", "to_stop_id": "S3", "min_transfer_time_s": 50.0, "source_ref": "x"},
            {"from_stop": "S2", "to_stop": "S2", "walk_time_s": 1.0},
            {"from_stop": "S2", "to_stop": "S3", "walk_time_s": -5.0},
            {"from_stop": "S2", "to_stop": "S3", "walk_time_s": float("inf")},
        ]
    }
    journey = plan_transit_journey(
        net, source="S1", target="S4", departure_time=0, service_date="2026-01-05", transfer_model=footpaths
    )
    assert journey.found is True and journey.arrival_sec == pytest.approx(400.0)

    stop_transfers = {"stop_transfers": [{"from_stop": "S2", "to_stop": "S3", "min_transfer_time_s": 50.0}]}
    assert (
        plan_transit_journey(
            net, source="S1", target="S4", departure_time=0, service_date="2026-01-05", transfer_model=stop_transfers
        ).found
        is True
    )
    assert (
        plan_transit_journey(
            net, source="S1", target="S4", departure_time=0, service_date="2026-01-05", transfer_model={}
        ).found
        is False
    )


def test_access_and_egress_road_mode() -> None:
    net = _synthetic_network()
    access = (
        AccessLink("R1", "S1", 10.0, 10.0, "derived:access/R1/S1"),
        AccessLink("R2", "S4", 20.0, 20.0, "derived:access/R2/S4"),
    )
    model = _transfer_model(
        net,
        walk_links=(StopWalkLink("S2", "S3", 80.0, 50.0, "derived:walk/S2/S3"),),
        access_links=access,
    )
    journey = plan_transit_journey(
        net,
        source="R1",
        target="R2",
        departure_time=0,
        service_date="2026-01-05",
        transfer_model=model,
        access_mode="road",
    )
    assert journey.found is True
    assert journey.arrival_sec == pytest.approx(420.0)
    assert [leg.kind for leg in journey.legs] == ["access", "connection", "footpath", "connection", "egress"]
    assert journey.stops == ("R1", "S1", "S2", "S3", "S4", "R2")
    assert journey.legs[0].walk_time_s == pytest.approx(10.0)
    assert journey.legs[-1].walk_time_s == pytest.approx(20.0)

    stop_only = plan_transit_journey(
        net,
        source="R1",
        target="R2",
        departure_time=0,
        service_date="2026-01-05",
        transfer_model=model,
    )
    assert stop_only.found is False

    oneway_access = (
        AccessLink("R1", "S1", 10.0, 10.0, "derived:access/R1/S1"),
        AccessLink("R2", "S4", 20.0, 20.0, "derived:access/R2/S4", direction="oneway"),
    )
    oneway_model = _transfer_model(
        net,
        walk_links=(StopWalkLink("S2", "S3", 80.0, 50.0, "derived:walk/S2/S3"),),
        access_links=oneway_access,
    )
    assert (
        plan_transit_journey(
            net,
            source="R1",
            target="R2",
            departure_time=0,
            service_date="2026-01-05",
            transfer_model=oneway_model,
            access_mode="road",
        ).found
        is False
    )


def test_validation_and_mapping_network_defaults() -> None:
    net = _synthetic_network()
    for kwargs in (
        {"source": "", "target": "S2", "departure_time": 0},
        {"source": "S1", "target": "", "departure_time": 0},
        {"source": "S1", "target": "S2", "departure_time": None},
    ):
        with pytest.raises(ValueError, match="source, target, and departure_time are required"):
            plan_transit_journey(net, **kwargs)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="invalid access_mode"):
        plan_transit_journey(net, source="S1", target="S2", departure_time=0, access_mode="fly")
    with pytest.raises(ValueError, match="invalid_departure_time"):
        plan_transit_journey(net, source="S1", target="S2", departure_time=float("nan"))
    with pytest.raises(ValueError, match="invalid_departure_time"):
        plan_transit_journey(net, source="S1", target="S2", departure_time=float("inf"))
    with pytest.raises(ValueError, match="invalid_departure_time"):
        plan_transit_journey(net, source="S1", target="S2", departure_time="yesterday")
    with pytest.raises(ValueError, match="invalid_departure_time"):
        plan_transit_journey(net, source="S1", target="S2", departure_time=True)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        plan_transit_journey(net, source="S1", target="S2", departure_time="2026-01-05T07:00:00", service_date="bad-date")

    mapping_net = {
        "connections": [
            {"from_stop": "A", "to_stop": "B", "departure_sec": 10, "arrival_sec": 20},
            {
                "from_stop_id": "B",
                "to_stop_id": "C",
                "departure_sec": 30,
                "arrival_sec": 40,
                "connection_id": "x",
                "trip_id": "T",
                "route_id": "R",
                "service_id": "SVC",
                "source_ref": "ref",
            },
        ]
    }
    journey = plan_transit_journey(mapping_net, source="A", target="C", departure_time=0)
    assert journey.found is True and journey.arrival_sec == pytest.approx(40.0)
    assert journey.legs[0].connection_id == "c0"
    assert journey.legs[0].trip_id == "" and journey.legs[0].source_ref == ""
    assert journey.legs[1].connection_id == "x" and journey.legs[1].trip_id == "T"
    assert journey.legs[1].route_id == "R" and journey.legs[1].source_ref == "ref"


# ---------------------------------------------------------------------------
# N4: CSA vs time-expanded oracle
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("source", "target", "departure", "service_date", "expected"),
    [
        ("S1", "S3", "2026-01-05T06:59:00", "", 26400.0),
        ("S1", "S3", "2026-01-05T07:10:00", "", None),
        ("S1", "S2", "2026-01-03T09:00:00", "", 34200.0),
        ("S1", "S2", "2026-01-01T09:00:00", "", 34200.0),
        ("S1", "S2", "2027-01-05T09:00:00", "", None),
        ("S1", "S3", "2026-01-04T17:00:00+00:00", "", 26400.0),
        ("S1", "S3", "2026-01-04T17:00:00+00:00", "2026-01-04", None),
    ],
)
def test_fixture_csa_matches_time_expanded_oracle(
    source: str, target: str, departure: str, service_date: str, expected: float | None
) -> None:
    net = _fixture_network()
    journey = plan_transit_journey(
        net, source=source, target=target, departure_time=departure, service_date=service_date
    )
    connections = _oracle_connections(net, journey.service_date)
    oracle = _time_expanded_arrival(connections, [], source, target, journey.departure_sec)
    assert oracle == expected
    assert journey.found is (expected is not None)
    assert journey.arrival_sec == (pytest.approx(expected) if expected is not None else None)


def test_synthetic_csa_matches_time_expanded_oracle_with_walk_and_access() -> None:
    net = _synthetic_network()
    walk = [(a, b, w) for a, b, w in (("S2", "S3", 50.0), ("S3", "S2", 50.0))]
    model = _transfer_model(net, walk_links=(StopWalkLink("S2", "S3", 80.0, 50.0, "derived:walk/S2/S3"),))
    for source, target, depart in (("S1", "S3", 0), ("S1", "S4", 0), ("S1", "S2", 150), ("S4", "S1", 0)):
        journey = plan_transit_journey(
            net, source=source, target=target, departure_time=depart, service_date="2026-01-05", transfer_model=model
        )
        expected = _time_expanded_arrival(
            [(c.from_stop_id, c.to_stop_id, float(c.departure_sec), float(c.arrival_sec)) for c in net.connections],
            walk,
            source,
            target,
            float(depart),
        )
        assert journey.found is (expected is not None)
        if expected is not None:
            assert journey.arrival_sec == pytest.approx(expected)

    access_links = (
        AccessLink("R1", "S1", 10.0, 10.0, "derived:access/R1/S1"),
        AccessLink("R2", "S4", 20.0, 20.0, "derived:access/R2/S4"),
    )
    access_model = _transfer_model(
        net, walk_links=(StopWalkLink("S2", "S3", 80.0, 50.0, "derived:walk/S2/S3"),), access_links=access_links
    )
    journey = plan_transit_journey(
        net,
        source="R1",
        target="R2",
        departure_time=0,
        service_date="2026-01-05",
        transfer_model=access_model,
        access_mode="road",
    )
    access_walks = [
        ("R1", "S1", 10.0),
        ("S1", "R1", 10.0),
        ("R2", "S4", 20.0),
        ("S4", "R2", 20.0),
        *walk,
    ]
    expected = _time_expanded_arrival(
        [(c.from_stop_id, c.to_stop_id, float(c.departure_sec), float(c.arrival_sec)) for c in net.connections],
        access_walks,
        "R1",
        "R2",
        0.0,
    )
    assert journey.found is True and journey.arrival_sec == pytest.approx(expected)


@st.composite
def _random_timetable(draw: st.DrawFn) -> tuple[list[tuple[str, str, float, float]], list[tuple[str, str, float]], str, str, float]:
    n = draw(st.integers(min_value=2, max_value=4))
    stops = [f"S{i}" for i in range(n)]
    count = draw(st.integers(min_value=0, max_value=7))
    conns: list[tuple[str, str, float, float]] = []
    for _ in range(count):
        u = draw(st.sampled_from(stops))
        v = draw(st.sampled_from([s for s in stops if s != u]))
        dep = float(draw(st.integers(min_value=0, max_value=50)))
        dur = float(draw(st.integers(min_value=1, max_value=20)))
        conns.append((u, v, dep, dep + dur))
    walk_count = draw(st.integers(min_value=0, max_value=2))
    walks: list[tuple[str, str, float]] = []
    for _ in range(walk_count):
        u = draw(st.sampled_from(stops))
        v = draw(st.sampled_from([s for s in stops if s != u]))
        walks.append((u, v, float(draw(st.integers(min_value=1, max_value=10)))))
    source = draw(st.sampled_from(stops))
    target = draw(st.sampled_from(stops))
    depart = float(draw(st.integers(min_value=0, max_value=40)))
    return conns, walks, source, target, depart


@settings(max_examples=60, deadline=None)
@given(_random_timetable())
def test_property_csa_matches_time_expanded_oracle(
    case: tuple[list[tuple[str, str, float, float]], list[tuple[str, str, float]], str, str, float],
) -> None:
    conns, walks, source, target, depart = case
    network = {
        "connections": [
            {
                "connection_id": f"c{i}",
                "from_stop": u,
                "to_stop": v,
                "departure_sec": dep,
                "arrival_sec": arr,
            }
            for i, (u, v, dep, arr) in enumerate(conns)
        ]
    }
    transfer_model = {
        "footpaths": [
            {"from_stop": u, "to_stop": v, "walk_time_s": w} for u, v, w in walks
        ]
    }
    journey = plan_transit_journey(
        network,
        source=source,
        target=target,
        departure_time=depart,
        transfer_model=transfer_model,
    )
    expected = _time_expanded_arrival(conns, walks, source, target, depart)
    assert journey.found is (expected is not None)
    if expected is not None:
        assert journey.arrival_sec == pytest.approx(expected, abs=1e-6)
        assert journey.arrival_sec is not None and journey.arrival_sec >= depart - 1e-9
        assert journey.travel_time_s == pytest.approx(journey.arrival_sec - depart)
        assert journey.stops[0] == source and journey.stops[-1] == target
        for leg in journey.legs:
            assert leg.arrival_sec >= leg.departure_sec - 1e-9

# ---------------------------------------------------------------------------
# Normalization / stats / mutation-kill regressions (Phase 7.5)
# ---------------------------------------------------------------------------


def test_leg_and_journey_to_dict_exact_keys() -> None:
    leg = TransitLeg(
        kind="connection",
        from_stop="S1",
        to_stop="S2",
        departure_sec=100.0,
        arrival_sec=200.0,
        connection_id="c1",
        trip_id="T1",
        route_id="R1",
        walk_time_s=0.0,
        source_ref="gtfs:stops/S1",
    )
    assert leg.to_dict() == {
        "kind": "connection",
        "from_stop": "S1",
        "to_stop": "S2",
        "departure_sec": 100.0,
        "arrival_sec": 200.0,
        "connection_id": "c1",
        "trip_id": "T1",
        "route_id": "R1",
        "walk_time_s": 0.0,
        "source_ref": "gtfs:stops/S1",
    }

    journey = plan_transit_journey(
        _synthetic_network(), source="S1", target="S2", departure_time=0, service_date="2026-01-05"
    )
    assert journey.found is True
    assert journey.to_dict() == {
        "found": True,
        "source": "S1",
        "target": "S2",
        "departure_sec": 0.0,
        "arrival_sec": 200.0,
        "travel_time_s": 200.0,
        "service_date": "2026-01-05",
        "stops": ["S1", "S2"],
        "legs": [journey.legs[0].to_dict()],
        "search_stats": journey.search_stats.to_dict(),
    }
    assert set(journey.to_dict()) == {
        "found",
        "source",
        "target",
        "departure_sec",
        "arrival_sec",
        "travel_time_s",
        "service_date",
        "stops",
        "legs",
        "search_stats",
    }


def test_connection_and_walk_helper_normalization() -> None:
    assert transit_mod._extract_connections({}) == []
    conns = transit_mod._extract_connections(
        {"connections": [{"from_stop": "A", "to_stop": "B", "departure_sec": 1, "arrival_sec": 2}]}
    )
    assert conns == [
        {
            "connection_id": "c0",
            "from_stop": "A",
            "to_stop": "B",
            "departure_sec": 1.0,
            "arrival_sec": 2.0,
            "trip_id": "",
            "route_id": "",
            "service_id": "",
            "source_ref": "",
        }
    ]

    inactive = SimpleNamespace(service_active_on=lambda _sid, _date: False)
    legacy = [{"connection_id": "c", "service_id": ""}]
    assert transit_mod._filter_active_connections(legacy, inactive, "2026-01-05") == legacy
    missing_service = [{"connection_id": "c"}]
    assert transit_mod._filter_active_connections(missing_service, inactive, "2026-01-05") == missing_service

    footpaths = {
        "footpaths": [
            {"from_stop": "A", "to_stop": "B", "walk_time_s": 0.5, "source_ref": "ok"},
            {"from_stop": "A", "to_stop": "C", "walk_time_s": 0.0, "source_ref": "zero"},
            {"from_stop": "A", "to_stop": "D", "walk_time_s": -0.1},
            {"from_stop": "A", "to_stop": "E", "walk_time_s": float("inf")},
            {"from_stop": "A", "to_stop": "F", "walk_time_s": float("nan")},
            {"from_stop": "A", "to_stop": "A", "walk_time_s": 1.0},
            {"from_stop": "G", "to_stop": "H", "walk_time_s": 2.0},
        ]
    }
    walk = transit_mod._extract_walk_edges(footpaths, "stop")
    assert walk["A"] == [
        ("B", 0.5, "footpath", "ok"),
        ("C", 0.0, "footpath", "zero"),
    ]
    assert walk["G"] == [("H", 2.0, "footpath", "")]

    object_models = (
        SimpleNamespace(stop_transfers=[{"from_stop": "A", "to_stop": "B", "min_transfer_time_s": 5.0}]),
        SimpleNamespace(
            stop_walk_links=(),
            stop_transfers=[{"from_stop_id": "A", "to_stop_id": "B", "walk_time_s": 5.0}],
        ),
        SimpleNamespace(stop_walk_links=(), footpaths=[{"from_stop": "A", "to_stop": "B", "walk_time_s": 5.0}]),
        SimpleNamespace(
            stop_walk_links=(),
            stop_transfers=(),
            footpaths=[{"from_stop": "A", "to_stop": "B", "walk_time_s": 5.0}],
        ),
    )
    for model in object_models:
        assert transit_mod._extract_walk_edges(model, "stop")["A"][0][:3] == ("B", 5.0, "footpath")

    transfer_rules = [
        {"from_stop": "A", "to_stop": "B", "min_transfer_time": 7.0},
        {"from_stop": "C", "to_stop": "D", "min_transfer_time_s": 0.0},
        {"from_stop": "E", "to_stop": "F", "min_transfer_time_s": 1.0},
        {"from_stop": "G", "to_stop": "H"},
    ]
    rule_model = SimpleNamespace(stop_walk_links=(), network=SimpleNamespace(transfers=transfer_rules))
    rule_walk = transit_mod._extract_walk_edges(rule_model, "stop")
    assert rule_walk["A"] == [("B", 7.0, "footpath", "")]
    assert "C" not in rule_walk
    assert rule_walk["E"] == [("F", 1.0, "footpath", "")]
    assert "G" not in rule_walk

    merge_model = SimpleNamespace(
        stop_walk_links=(
            StopWalkLink("A", "B", 50.0, 50.0, "walk-origin"),
            StopWalkLink("M", "N", 90.0, 90.0, "walk-large"),
            StopWalkLink("P", "Q", 40.0, 40.0, ""),
        ),
        network=SimpleNamespace(
            transfers=[
                {"from_stop": "A", "to_stop": "B", "min_transfer_time_s": 80.0, "source_ref": "rule"},
                {"from_stop": "M", "to_stop": "N", "min_transfer_time_s": 50.0, "source_ref": "rule"},
                {"from_stop": "P", "to_stop": "Q", "min_transfer_time_s": 60.0, "source_ref": "rule-ref"},
                {"from_stop": "X", "to_stop": "Y", "min_transfer_time_s": 30.0, "source_ref": "rule-only"},
            ]
        ),
    )
    merge_walk = transit_mod._extract_walk_edges(merge_model, "stop")
    assert merge_walk["A"] == [("B", 80.0, "footpath", "walk-origin")]
    assert merge_walk["M"] == [("N", 90.0, "footpath", "walk-large")]
    assert merge_walk["P"] == [("Q", 60.0, "footpath", "rule-ref")]
    assert merge_walk["X"] == [("Y", 30.0, "footpath", "rule-only")]

    access_model = SimpleNamespace(
        stop_walk_links=(),
        access_links=[
            {"node_id": "R1", "stop_id": "S1", "walk_time_s": 5.0},
            {"road_node_id": "R2", "stop_id": "S2", "walk_time_s": 6.0, "source_ref": "src2", "direction": "oneway"},
            {"road_node_id": "R3", "stop_id": "S3", "walk_time_s": 7.0, "source_ref": "", "direction": "both"},
        ],
    )
    access_walk = transit_mod._extract_walk_edges(access_model, "road")
    assert access_walk["R1"] == [("S1", 5.0, "access", "")]
    assert access_walk["S1"] == [("R1", 5.0, "egress", "")]
    assert access_walk["R2"] == [("S2", 6.0, "access", "src2")]
    assert "S2" not in access_walk
    assert access_walk["R3"] == [("S3", 7.0, "access", "")]
    assert access_walk["S3"] == [("R3", 7.0, "egress", "")]


def test_resolve_departure_edge_cases() -> None:
    dep, date = transit_mod._resolve_departure(
        "2026-01-05T07:00:30.999999", {"timezone": "Asia/Ho_Chi_Minh"}, ""
    )
    assert dep == pytest.approx(25230.999999, rel=0.0, abs=1e-9)
    assert date == "2026-01-05"

    for network in (
        {"timezone": "Asia/Ho_Chi_Minh"},
        {"timezone": "UTC"},
        SimpleNamespace(),
        SimpleNamespace(timezone=""),
        {"timezone": ""},
    ):
        dep_naive, date_naive = transit_mod._resolve_departure("2026-01-05T07:00:00", network, "")
        assert dep_naive == pytest.approx(25200.0)
        assert date_naive == "2026-01-05"

    dep_aware, date_aware = transit_mod._resolve_departure("2026-01-05T14:00:00+07:00", {"timezone": "UTC"}, "")
    assert dep_aware == pytest.approx(25200.0)
    assert date_aware == "2026-01-05"
    dep_utc, _ = transit_mod._resolve_departure("2026-01-05T00:00:00+00:00", {"timezone": "Asia/Ho_Chi_Minh"}, "")
    assert dep_utc == pytest.approx(25200.0)

    with pytest.raises(ValueError, match=r"^invalid_departure_time: must be finite$"):
        transit_mod._resolve_departure(float("nan"), {}, "")


def test_journey_fields_search_stats_and_validation_messages(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(ValueError, match=r"^source, target, and departure_time are required$"):
        plan_transit_journey({}, source="", target="B", departure_time=0)
    with pytest.raises(ValueError, match=r"^source, target, and departure_time are required$"):
        plan_transit_journey({}, source="A", target="B", departure_time=None)  # type: ignore[arg-type]

    ticks = iter([10.0, 10.25])
    monkeypatch.setattr(transit_mod.time, "perf_counter", lambda: next(ticks))
    same = plan_transit_journey(
        {"connections": []}, source="S1", target="S1", departure_time=0, service_date="2026-01-05"
    )
    assert same.found is True and same.source == "S1" and same.target == "S1"
    assert same.departure_sec == 0.0 and same.arrival_sec == 0.0 and same.travel_time_s == 0.0
    assert same.service_date == "2026-01-05"
    assert same.stops == ("S1",) and same.legs == ()
    assert same.search_stats.edges_relaxed == 0
    assert same.search_stats.elapsed_ms == pytest.approx(250.0)

    ticks = iter([5.0, 5.5])
    monkeypatch.setattr(transit_mod.time, "perf_counter", lambda: next(ticks))
    net = _synthetic_network()
    journey = plan_transit_journey(net, source="S1", target="S3", departure_time=0, service_date="2026-01-05")
    assert journey.found is True and journey.source == "S1" and journey.target == "S3"
    assert journey.legs[0].to_stop == "S2" and journey.legs[1].to_stop == "S3"
    assert journey.search_stats.edges_relaxed == 2
    assert journey.search_stats.elapsed_ms == pytest.approx(500.0)

    ticks = iter([7.0, 7.5])
    monkeypatch.setattr(transit_mod.time, "perf_counter", lambda: next(ticks))
    missing = plan_transit_journey(net, source="S4", target="S1", departure_time=0, service_date="2026-01-05")
    assert missing.found is False and missing.source == "S4" and missing.target == "S1"
    assert missing.departure_sec == 0.0 and missing.arrival_sec is None and missing.travel_time_s is None
    assert missing.service_date == "2026-01-05"
    assert missing.stops == () and missing.legs == ()
    assert missing.search_stats.edges_relaxed == 0
    assert missing.search_stats.elapsed_ms == pytest.approx(500.0)

    ticks = iter([9.0, 9.1])
    empty = plan_transit_journey({}, source="A", target="B", departure_time=0)
    assert empty.found is False and empty.stops == () and empty.legs == ()


def test_walk_relaxation_stale_heap_and_equal_arrivals() -> None:
    stale_walks = {
        "footpaths": [
            {"from_stop": "S0", "to_stop": "X", "walk_time_s": 10.0},
            {"from_stop": "S0", "to_stop": "Y", "walk_time_s": 1.0},
            {"from_stop": "Y", "to_stop": "X", "walk_time_s": 1.0},
            {"from_stop": "S0", "to_stop": "W", "walk_time_s": 20.0},
            {"from_stop": "W", "to_stop": "T", "walk_time_s": 5.0},
        ]
    }
    stale = plan_transit_journey(
        {"connections": []}, source="S0", target="T", departure_time=0, transfer_model=stale_walks
    )
    assert stale.found is True
    assert stale.arrival_sec == pytest.approx(25.0)
    assert stale.stops == ("S0", "W", "T")

    equal_walks = {
        "footpaths": [
            {"from_stop": "S0", "to_stop": "X", "walk_time_s": 1.0},
            {"from_stop": "S0", "to_stop": "Y", "walk_time_s": 1.0},
            {"from_stop": "X", "to_stop": "Y", "walk_time_s": 0.0},
        ]
    }
    equal = plan_transit_journey(
        {"connections": []}, source="S0", target="Y", departure_time=0, transfer_model=equal_walks
    )
    assert equal.found is True and equal.arrival_sec == pytest.approx(1.0)
    assert equal.stops == ("S0", "Y") and len(equal.legs) == 1
    assert equal.legs[0].to_stop == "Y"

    equal_connections = {
        "connections": [
            {"connection_id": "c2", "from_stop": "S", "to_stop": "T", "departure_sec": 10, "arrival_sec": 20},
            {"connection_id": "c1", "from_stop": "S", "to_stop": "T", "departure_sec": 10, "arrival_sec": 20},
        ]
    }
    conn = plan_transit_journey(equal_connections, source="S", target="T", departure_time=0)
    assert conn.found is True and conn.arrival_sec == pytest.approx(20.0)
    assert len(conn.legs) == 1 and conn.legs[0].connection_id == "c1"
    assert conn.legs[0].to_stop == "T"


def test_object_networks_missing_optional_attributes_and_zoneinfo_dispatch(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert transit_mod._extract_connections(SimpleNamespace()) == []

    bare_model = SimpleNamespace(stop_walk_links=(), network=SimpleNamespace())
    assert transit_mod._extract_walk_edges(bare_model, "stop") == {}
    assert transit_mod._extract_walk_edges(bare_model, "road") == {}

    different_dst_model = SimpleNamespace(
        stop_walk_links=(
            StopWalkLink("A", "C", 10.0, 10.0, "walk-c"),
            StopWalkLink("A", "B", 50.0, 50.0, "walk-b"),
        ),
        network=SimpleNamespace(
            transfers=[{"from_stop": "A", "to_stop": "B", "min_transfer_time_s": 80.0, "source_ref": "rule"}]
        ),
    )
    merged = transit_mod._extract_walk_edges(different_dst_model, "stop")
    assert merged["A"] == [
        ("C", 10.0, "footpath", "walk-c"),
        ("B", 80.0, "footpath", "walk-b"),
    ]

    import zoneinfo

    sentinel = object()
    calls: list[str] = []

    def fake_zoneinfo(name: str) -> object:
        calls.append(name)
        return sentinel

    monkeypatch.setattr(zoneinfo, "ZoneInfo", fake_zoneinfo)
    assert transit_mod._resolve_tz("Asia/Ho_Chi_Minh") is sentinel
    assert calls == ["Asia/Ho_Chi_Minh"]
