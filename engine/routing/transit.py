"""Connection Scan Algorithm (CSA, T6/F7) for earliest-arrival transit routing."""

from __future__ import annotations

import heapq
import math
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone, tzinfo
from typing import Any, Mapping, Sequence

from .types import SearchStats

# ZoneInfo relies on the system tz database; on minimal Windows installs the
# ``tzdata`` package is absent, so keep a small fallback for the project's
# study-area timezone and UTC. Unknown names still fail with invalid_timezone.
_FALLBACK_TZ_OFFSET_HOURS = {
    "Asia/Ho_Chi_Minh": 7.0,
    "UTC": 0.0,
    "Etc/UTC": 0.0,
}
_VALID_ACCESS_MODES = frozenset({"stop", "road"})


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


def _field(obj: Any, *names: str, default: Any = None) -> Any:
    if isinstance(obj, Mapping):
        for name in names:
            if name in obj and obj[name] is not None:
                return obj[name]
        return default
    for name in names:
        value = getattr(obj, name, None)
        if value is not None:
            return value
    return default


def _extract_connections(network: Any) -> list[dict[str, Any]]:
    cached = None if isinstance(network, Mapping) else getattr(network, "_holaroute_sorted_conns", None)
    if cached is not None:
        return cached
    raw = network.get("connections", ()) if isinstance(network, Mapping) else getattr(network, "connections", ())
    out: list[dict[str, Any]] = []
    for idx, c in enumerate(raw):
        out.append(
            {
                "connection_id": str(_field(c, "connection_id", default=f"c{idx}")),
                "from_stop": str(_field(c, "from_stop", "from_stop_id")),
                "to_stop": str(_field(c, "to_stop", "to_stop_id")),
                "departure_sec": float(_field(c, "departure_sec")),
                "arrival_sec": float(_field(c, "arrival_sec")),
                "trip_id": str(_field(c, "trip_id", default="")),
                "route_id": str(_field(c, "route_id", default="")),
                "service_id": str(_field(c, "service_id", default="")),
                "source_ref": str(_field(c, "source_ref", default="")),
            }
        )
    result = sorted(out, key=lambda x: (x["departure_sec"], x["arrival_sec"], x["connection_id"]))
    if not isinstance(network, Mapping):
        try:
            setattr(network, "_holaroute_sorted_conns", result)
        except Exception:  # noqa: BLE001 - frozen/slotted network objects stay uncached
            pass
    return result


def _extract_walk_edges(
    transfer_model: Any, access_mode: str
) -> dict[str, list[tuple[str, float, str, str]]]:
    """Return adjacency of walking transitions: node -> [(to, seconds, kind, source_ref)]."""
    walk: dict[str, list[tuple[str, float, str, str]]] = {}

    def add(u: str, v: str, seconds: float, kind: str, source_ref: str) -> None:
        if u == v or not math.isfinite(seconds) or seconds < 0.0:
            return
        bucket = walk.setdefault(u, [])
        bucket.append((v, seconds, kind, source_ref))

    if transfer_model is None:
        return walk

    if isinstance(transfer_model, Mapping):
        raw: Sequence[Any] = (
            transfer_model.get("footpaths")
            or transfer_model.get("stop_transfers")
            or transfer_model.get("stop_walk_links")
            or ()
        )
    else:
        raw = (
            getattr(transfer_model, "stop_walk_links", None)
            or getattr(transfer_model, "stop_transfers", None)
            or getattr(transfer_model, "footpaths", None)
            or ()
        )
    for fp in raw:
        u = str(_field(fp, "from_stop", "from_stop_id"))
        v = str(_field(fp, "to_stop", "to_stop_id"))
        w = float(_field(fp, "walk_time_s", "min_transfer_time_s"))
        add(u, v, w, "footpath", str(_field(fp, "source_ref", default="")))

    # Explicit GTFS transfers (min_transfer_time / transfer_type) govern transfer links.
    # GTFS spec: 3 = no transfer allowed, 4 = in-seat transfer, 5 = must alight.
    # Types 4 and 5 cannot be modeled as ordinary walking footpaths.
    network = getattr(transfer_model, "network", None)
    if network is not None:
        for rule in getattr(network, "transfers", ()):
            u = str(_field(rule, "from_stop_id", "from_stop"))
            v = str(_field(rule, "to_stop_id", "to_stop"))
            t_type = int(_field(rule, "transfer_type", default=0))
            if t_type == 3:
                if u in walk:
                    walk[u] = [item for item in walk[u] if not (item[0] == v and item[2] == "footpath")]
                continue
            if t_type in (4, 5):
                continue
            w = float(_field(rule, "min_transfer_time_s", "min_transfer_time", default=0.0))
            source_ref = str(_field(rule, "source_ref", default=""))
            # Keep the larger of walk link and minimum transfer time for the pair.
            existing = walk.get(u, [])
            merged = False
            for idx, (dst, old_w, kind, old_ref) in enumerate(existing):
                if dst == v and kind == "footpath":
                    existing[idx] = (dst, max(old_w, w), kind, old_ref or source_ref)
                    merged = True
                    break
            if not merged and w > 0.0:
                add(u, v, w, "footpath", source_ref)

    if access_mode == "road" and not isinstance(transfer_model, Mapping):
        for link in getattr(transfer_model, "access_links", ()):
            road = str(_field(link, "road_node_id", "node_id"))
            stop = str(_field(link, "stop_id"))
            w = float(_field(link, "walk_time_s"))
            source_ref = str(_field(link, "source_ref", default=""))
            add(road, stop, w, "access", source_ref)
            if str(_field(link, "direction", default="both")) == "both":
                add(stop, road, w, "egress", source_ref)
    return walk


def _resolve_tz(name: str) -> tzinfo | None:
    if not name:
        return None
    try:
        from zoneinfo import ZoneInfo

        try:
            return ZoneInfo(name)
        except Exception:  # noqa: BLE001 - missing tzdata or unknown key
            pass
    except ImportError:  # pragma: no cover - Python always has zoneinfo
        pass
    if name in _FALLBACK_TZ_OFFSET_HOURS:
        return timezone(timedelta(hours=_FALLBACK_TZ_OFFSET_HOURS[name]))
    raise ValueError(f"invalid_timezone: {name!r}")


def _resolve_departure(
    departure_time: str | float | int, network: Any, service_date: str
) -> tuple[float, str]:
    tz_name = (
        str(network.get("timezone", "") or "")
        if isinstance(network, Mapping)
        else str(getattr(network, "timezone", "") or "")
    )
    tz = _resolve_tz(tz_name)
    if isinstance(departure_time, (int, float)) and not isinstance(departure_time, bool):
        if not math.isfinite(float(departure_time)):
            raise ValueError("invalid_departure_time: must be finite")
        return float(departure_time), service_date
    try:
        dt = datetime.fromisoformat(str(departure_time))
    except ValueError as exc:
        raise ValueError(f"invalid_departure_time: {departure_time!r}") from exc
    if dt.tzinfo is not None and tz is not None:
        local = dt.astimezone(tz)
    else:
        local = dt
    depart_sec = local.hour * 3600.0 + local.minute * 60.0 + local.second + local.microsecond / 1_000_000.0
    resolved_date = service_date or local.date().isoformat()
    return depart_sec, resolved_date


def _filter_active_connections(
    connections: list[dict[str, Any]], network: Any, service_date: str
) -> list[dict[str, Any]]:
    service_active_on = getattr(network, "service_active_on", None)
    if not service_date or not callable(service_active_on):
        return connections
    active: list[dict[str, Any]] = []
    for c in connections:
        service_id = c.get("service_id", "")
        if not service_id or service_active_on(service_id, service_date):
            active.append(c)
    return active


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
    if access_mode not in _VALID_ACCESS_MODES:
        raise ValueError(f"invalid access_mode: {access_mode!r}")
    depart_sec, resolved_date = _resolve_departure(departure_time, network, service_date)
    if source == target:
        return TransitJourney(
            True,
            source,
            target,
            depart_sec,
            depart_sec,
            0.0,
            resolved_date,
            (source,),
            (),
            SearchStats(elapsed_ms=(time.perf_counter() - t0) * 1000.0),
        )

    connections = _filter_active_connections(_extract_connections(network), network, resolved_date)
    walk_edges = _extract_walk_edges(transfer_model, access_mode)
    best_arr: dict[str, float] = {source: depart_sec}
    prev_leg: dict[str, TransitLeg] = {}

    def relax_walk(start: str, start_t: float) -> None:
        """Dijkstra closure over walking/transfer/access links from one node."""
        heap: list[tuple[float, str]] = [(start_t, start)]
        while heap:
            cur_t, u = heapq.heappop(heap)
            if cur_t > best_arr.get(u, math.inf):
                continue
            for nxt, walk_s, kind, source_ref in walk_edges.get(u, ()):
                nxt_t = cur_t + walk_s
                if nxt_t < best_arr.get(nxt, math.inf):
                    best_arr[nxt] = nxt_t
                    prev_leg[nxt] = TransitLeg(
                        kind=kind,
                        from_stop=u,
                        to_stop=nxt,
                        departure_sec=cur_t,
                        arrival_sec=nxt_t,
                        walk_time_s=walk_s,
                        source_ref=source_ref,
                    )
                    heapq.heappush(heap, (nxt_t, nxt))

    relax_walk(source, depart_sec)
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
            relax_walk(v, arr_t)

    elapsed = (time.perf_counter() - t0) * 1000.0
    stats = SearchStats(edges_relaxed=relaxed, elapsed_ms=elapsed)
    if target not in best_arr:
        return TransitJourney(False, source, target, depart_sec, None, None, resolved_date, (), (), stats)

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
    return TransitJourney(
        True, source, target, depart_sec, arr_final, arr_final - depart_sec, resolved_date, tuple(stops), tuple(legs), stats
    )
