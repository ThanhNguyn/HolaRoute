"""Connection Scan Algorithm (CSA, T6/F7) for earliest-arrival transit routing."""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Mapping, Sequence

from .types import SearchStats


@dataclass(frozen=True)
class TransitLeg:
    kind: str  # "connection" | "footpath" | "access" | "egress"
    from_stop: str
    to_stop: str
    departure_sec: float
    arrival_sec: float
    connection_id: str = ""
    trip_id: str = ""
    route_id: str = ""
    walk_time_s: float = 0.0
    source_ref: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "from_stop": self.from_stop,
            "to_stop": self.to_stop,
            "departure_sec": self.departure_sec,
            "arrival_sec": self.arrival_sec,
            "connection_id": self.connection_id,
            "trip_id": self.trip_id,
            "route_id": self.route_id,
            "walk_time_s": self.walk_time_s,
            "source_ref": self.source_ref,
        }


@dataclass(frozen=True)
class TransitJourney:
    found: bool
    source: str
    target: str
    departure_sec: float
    arrival_sec: float | None
    travel_time_s: float | None
    service_date: str
    stops: tuple[str, ...]
    legs: tuple[TransitLeg, ...]
    search_stats: SearchStats = field(default_factory=SearchStats)

    def to_dict(self) -> dict[str, Any]:
        return {
            "found": self.found,
            "source": self.source,
            "target": self.target,
            "departure_sec": self.departure_sec,
            "arrival_sec": self.arrival_sec,
            "travel_time_s": self.travel_time_s,
            "service_date": self.service_date,
            "stops": list(self.stops),
            "legs": [leg.to_dict() for leg in self.legs],
            "search_stats": self.search_stats.to_dict(),
        }


def _extract_connections(network: Any) -> list[dict[str, Any]]:
    raw = network.get("connections", ()) if isinstance(network, Mapping) else getattr(network, "connections", ())
    out: list[dict[str, Any]] = []
    for idx, c in enumerate(raw):
        if isinstance(c, Mapping):
            out.append(
                {
                    "connection_id": str(c.get("connection_id", f"c{idx}")),
                    "from_stop": str(c["from_stop"]),
                    "to_stop": str(c["to_stop"]),
                    "departure_sec": float(c["departure_sec"]),
                    "arrival_sec": float(c["arrival_sec"]),
                    "trip_id": str(c.get("trip_id", "")),
                    "route_id": str(c.get("route_id", "")),
                    "source_ref": str(c.get("source_ref", "")),
                }
            )
        else:
            from_stop = getattr(c, "from_stop", None)
            if from_stop is None:
                from_stop = c.from_stop_id
            to_stop = getattr(c, "to_stop", None)
            if to_stop is None:
                to_stop = c.to_stop_id
            out.append(
                {
                    "connection_id": str(getattr(c, "connection_id", f"c{idx}")),
                    "from_stop": str(from_stop),
                    "to_stop": str(to_stop),
                    "departure_sec": float(c.departure_sec),
                    "arrival_sec": float(c.arrival_sec),
                    "trip_id": str(getattr(c, "trip_id", "")),
                    "route_id": str(getattr(c, "route_id", "")),
                    "source_ref": str(getattr(c, "source_ref", "")),
                }
            )
    return sorted(out, key=lambda x: (x["departure_sec"], x["arrival_sec"], x["connection_id"]))


def _extract_footpaths(transfer_model: Any) -> dict[str, list[tuple[str, float]]]:
    res: dict[str, list[tuple[str, float]]] = {}
    if transfer_model is None:
        return res
    raw: Sequence[Any] = (
        transfer_model.get("footpaths", ())
        if isinstance(transfer_model, Mapping)
        else getattr(transfer_model, "stop_transfers", getattr(transfer_model, "footpaths", ()))
    )
    for fp in raw:
        if isinstance(fp, Mapping):
            u, v, w = str(fp["from_stop"]), str(fp["to_stop"]), float(fp["walk_time_s"])
        else:
            u, v, w = str(fp.from_stop), str(fp.to_stop), float(fp.walk_time_s)
        res.setdefault(u, []).append((v, w))
    return res


def _parse_depart_sec(departure_time: str | float | int) -> float:
    if isinstance(departure_time, (int, float)):
        return float(departure_time)
    dt = datetime.fromisoformat(departure_time)
    return dt.hour * 3600.0 + dt.minute * 60.0 + dt.second


def plan_transit_journey(
    network: Any,
    *,
    source: str,
    target: str,
    departure_time: str | float | int,
    service_date: str = "",
    transfer_model: Any = None,
    access_mode: str = "stop",
) -> TransitJourney:
    """Earliest-arrival Connection Scan Algorithm (CSA) over static timetable connections."""
    t0 = time.perf_counter()
    if not source or not target or departure_time is None:
        raise ValueError("source, target, and departure_time are required")
    depart_sec = _parse_depart_sec(departure_time)
    if source == target:
        return TransitJourney(True, source, target, depart_sec, depart_sec, 0.0, service_date, (source,), (), SearchStats(elapsed_ms=(time.perf_counter() - t0) * 1000.0))

    connections = _extract_connections(network)
    footpaths = _extract_footpaths(transfer_model)
    best_arr: dict[str, float] = {source: depart_sec}
    prev_leg: dict[str, TransitLeg] = {}

    def relax_footpaths(stop: str, arr_t: float) -> None:
        for nxt, walk_s in footpaths.get(stop, ()):
            if arr_t + walk_s < best_arr.get(nxt, math.inf):
                best_arr[nxt] = arr_t + walk_s
                prev_leg[nxt] = TransitLeg("footpath", stop, nxt, arr_t, arr_t + walk_s, walk_time_s=walk_s)

    relax_footpaths(source, depart_sec)
    relaxed = 0
    for c in connections:
        dep_t = c["departure_sec"]
        if dep_t < depart_sec:
            continue
        u, v, arr_t = c["from_stop"], c["to_stop"], c["arrival_sec"]
        if best_arr.get(u, math.inf) <= dep_t and arr_t < best_arr.get(v, math.inf):
            relaxed += 1
            best_arr[v] = arr_t
            prev_leg[v] = TransitLeg(
                kind="connection",
                from_stop=u,
                to_stop=v,
                departure_sec=dep_t,
                arrival_sec=arr_t,
                connection_id=c["connection_id"],
                trip_id=c["trip_id"],
                route_id=c["route_id"],
                source_ref=c["source_ref"],
            )
            relax_footpaths(v, arr_t)

    elapsed = (time.perf_counter() - t0) * 1000.0
    stats = SearchStats(edges_relaxed=relaxed, elapsed_ms=elapsed)
    if target not in best_arr:
        return TransitJourney(False, source, target, depart_sec, None, None, service_date, (), (), stats)

    legs: list[TransitLeg] = []
    stops = [target]
    cur = target
    while cur != source:
        leg = prev_leg[cur]
        legs.append(leg)
        cur = leg.from_stop
        stops.append(cur)
    legs.reverse()
    stops.reverse()
    arr_final = best_arr[target]
    return TransitJourney(True, source, target, depart_sec, arr_final, arr_final - depart_sec, service_date, tuple(stops), tuple(legs), stats)
