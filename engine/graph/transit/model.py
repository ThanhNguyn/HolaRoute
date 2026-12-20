"""GTFS transit model (connections, service calendar, transfers, walk links).

Consumes the normalized GTFS directory produced by
``engine.formats.gtfs.normalize_gtfs`` (CSV tables with LF endings). The model is
a Phase 4 input for CSA/RAPTOR and is deliberately separate from the road graph.
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Iterable, Mapping

from engine.graph.model import haversine_m
from engine.graph.weights.model import SPEED_PROFILES

REQUIRED_TABLES = ("stops", "routes", "trips", "stop_times", "calendar")
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


@dataclass(frozen=True, slots=True)
class Stop:
    stop_id: str
    name: str
    lon: float
    lat: float
    source_ref: str


@dataclass(frozen=True, slots=True)
class ServiceCalendar:
    service_id: str
    days: tuple[bool, ...]
    start_date: str
    end_date: str
    source_ref: str


@dataclass(frozen=True, slots=True)
class ServiceException:
    service_id: str
    service_date: str
    exception_type: int
    source_ref: str


@dataclass(frozen=True, slots=True)
class TransitConnection:
    connection_id: str
    trip_id: str
    route_id: str
    service_id: str
    from_stop_id: str
    to_stop_id: str
    departure_sec: int
    arrival_sec: int
    from_sequence: int
    to_sequence: int
    source_refs: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "connection_id": self.connection_id,
            "trip_id": self.trip_id,
            "route_id": self.route_id,
            "service_id": self.service_id,
            "from_stop_id": self.from_stop_id,
            "to_stop_id": self.to_stop_id,
            "departure_sec": self.departure_sec,
            "arrival_sec": self.arrival_sec,
            "from_sequence": self.from_sequence,
            "to_sequence": self.to_sequence,
            "source_refs": list(self.source_refs),
        }


@dataclass(frozen=True, slots=True)
class TransferRule:
    from_stop_id: str
    to_stop_id: str
    min_transfer_time_s: int
    transfer_type: int
    source_ref: str


@dataclass(frozen=True, slots=True)
class StopWalkLink:
    from_stop_id: str
    to_stop_id: str
    distance_m: float
    walk_time_s: float
    source_ref: str
    basis: str = "straight_line_haversine"


@dataclass(frozen=True, slots=True)
class AccessLink:
    road_node_id: str
    stop_id: str
    distance_m: float
    walk_time_s: float
    source_ref: str
    direction: str = "both"
    basis: str = "straight_line_haversine"


@dataclass(slots=True)
class TransitNetwork:
    feed_id: str
    timezone: str
    stops: dict[str, Stop] = field(default_factory=dict)
    connections: tuple[TransitConnection, ...] = ()
    calendars: dict[str, ServiceCalendar] = field(default_factory=dict)
    exceptions: tuple[ServiceException, ...] = ()
    transfers: tuple[TransferRule, ...] = ()
    trips: dict[str, dict[str, str]] = field(default_factory=dict)
    routes: dict[str, dict[str, str]] = field(default_factory=dict)
    warnings: tuple[str, ...] = ()

    def validate(self) -> None:
        if not self.feed_id.strip() or not self.timezone.strip():
            raise ValueError("feed_id and timezone are required")
        for stop_id, stop in self.stops.items():
            if stop.stop_id != stop_id:
                raise ValueError(f"stop key {stop_id!r} != stop_id {stop.stop_id!r}")
            _check_lon_lat(stop.lon, stop.lat, f"stop {stop_id}")
            if not stop.source_ref.strip():
                raise ValueError(f"stop {stop_id}: source_ref is required")
        for connection in self.connections:
            if connection.from_stop_id not in self.stops or connection.to_stop_id not in self.stops:
                raise ValueError(f"connection {connection.connection_id}: unknown stop")
            if connection.trip_id not in self.trips:
                raise ValueError(f"connection {connection.connection_id}: unknown trip")
            if connection.service_id not in self.calendars:
                raise ValueError(f"connection {connection.connection_id}: unknown service")
            if connection.departure_sec < 0 or connection.arrival_sec < connection.departure_sec:
                raise ValueError(
                    f"connection {connection.connection_id}: arrival before departure or negative"
                )
            if not connection.source_refs:
                raise ValueError(f"connection {connection.connection_id}: source refs required")
        for rule in self.transfers:
            if rule.from_stop_id not in self.stops or rule.to_stop_id not in self.stops:
                raise ValueError(f"transfer {rule.source_ref}: unknown stop")
            if rule.min_transfer_time_s < 0:
                raise ValueError(f"transfer {rule.source_ref}: negative min_transfer_time")
        for exception in self.exceptions:
            if exception.exception_type not in (1, 2):
                raise ValueError(f"service exception {exception.source_ref}: invalid exception_type")

    def service_active_on(self, service_id: str, service_date: date | str) -> bool:
        """Apply calendar weekday/range plus calendar_dates exceptions."""
        day = _parse_date(service_date)
        stamp = day.strftime("%Y%m%d")
        active = False
        calendar = self.calendars.get(service_id)
        if calendar is not None:
            active = (
                calendar.start_date <= stamp <= calendar.end_date
                and calendar.days[day.weekday()]
            )
        for exception in self.exceptions:
            if exception.service_id == service_id and exception.service_date == stamp:
                active = exception.exception_type == 1
        return active

    def stats(self) -> dict[str, int]:
        return {
            "stops": len(self.stops),
            "routes": len(self.routes),
            "trips": len(self.trips),
            "connections": len(self.connections),
            "calendars": len(self.calendars),
            "service_exceptions": len(self.exceptions),
            "transfers": len(self.transfers),
        }


@dataclass(frozen=True, slots=True)
class TransferModel:
    network: TransitNetwork
    stop_walk_links: tuple[StopWalkLink, ...]
    access_links: tuple[AccessLink, ...]
    max_walk_m: float
    foot_speed_mps: float
    source: str

    def transfer_duration_s(self, from_stop_id: str, to_stop_id: str) -> float | None:
        """Best available stop-to-stop transfer duration (walk link or explicit rule)."""
        if from_stop_id == to_stop_id:
            return 0.0
        options: list[float] = []
        for link in self.stop_walk_links:
            if link.from_stop_id == from_stop_id and link.to_stop_id == to_stop_id:
                options.append(link.walk_time_s)
        for rule in self.network.transfers:
            if rule.from_stop_id == from_stop_id and rule.to_stop_id == to_stop_id:
                options.append(float(rule.min_transfer_time_s))
        return max(options) if options else None

    def nearby_stops(self, road_node_id: str) -> tuple[AccessLink, ...]:
        return tuple(link for link in self.access_links if link.road_node_id == road_node_id)


def load_normalized_gtfs(directory: str | Path) -> dict[str, list[dict[str, str]]]:
    """Load normalized GTFS CSV tables from a directory."""
    root = Path(directory)
    if not root.is_dir():
        raise ValueError(f"normalized GTFS directory not found: {root}")
    tables: dict[str, list[dict[str, str]]] = {}
    for path in sorted(root.glob("*.txt")):
        with path.open(encoding="utf-8-sig", newline="") as handle:
            tables[path.stem] = [dict(row) for row in csv.DictReader(handle)]
    missing = [table for table in REQUIRED_TABLES if table not in tables]
    if missing:
        raise ValueError(f"normalized GTFS is missing tables: {', '.join(missing)}")
    return tables


def build_transit_network(
    tables: Mapping[str, list[dict[str, str]]],
    *,
    feed_id: str = "gtfs",
    timezone: str | None = None,
) -> TransitNetwork:
    """Build deterministic transit connections and calendars from normalized tables."""
    missing = [table for table in REQUIRED_TABLES if table not in tables]
    if missing:
        raise ValueError(f"GTFS tables missing: {', '.join(missing)}")
    resolved_tz = timezone or _first_agency_timezone(tables.get("agency", []))
    if not resolved_tz:
        raise ValueError("GTFS timezone is required (agency.agency_timezone or timezone arg)")

    stops: dict[str, Stop] = {}
    for row in tables["stops"]:
        stop_id = _required(row, "stop_id", "stops")
        if stop_id in stops:
            raise ValueError(f"duplicate stop_id {stop_id!r}")
        lon = _float(row.get("stop_lon"), f"stops {stop_id} stop_lon")
        lat = _float(row.get("stop_lat"), f"stops {stop_id} stop_lat")
        _check_lon_lat(lon, lat, f"stop {stop_id}")
        stops[stop_id] = Stop(
            stop_id=stop_id,
            name=(row.get("stop_name") or "").strip(),
            lon=lon,
            lat=lat,
            source_ref=f"gtfs:stops/{stop_id}",
        )

    routes = {row["route_id"]: dict(row) for row in tables["routes"] if row.get("route_id")}
    trips: dict[str, dict[str, str]] = {}
    for row in tables["trips"]:
        trip_id = _required(row, "trip_id", "trips")
        if trip_id in trips:
            raise ValueError(f"duplicate trip_id {trip_id!r}")
        if row.get("route_id") not in routes:
            raise ValueError(f"trip {trip_id}: unknown route_id {row.get('route_id')!r}")
        trips[trip_id] = dict(row)

    calendars: dict[str, ServiceCalendar] = {}
    for row in tables["calendar"]:
        service_id = _required(row, "service_id", "calendar")
        if service_id in calendars:
            raise ValueError(f"duplicate service_id {service_id!r}")
        days = tuple(_bool_int(row.get(day), f"calendar {service_id} {day}") for day in WEEKDAYS)
        start_date = _date_string(row.get("start_date"), f"calendar {service_id}")
        end_date = _date_string(row.get("end_date"), f"calendar {service_id}")
        if start_date > end_date:
            raise ValueError(f"calendar {service_id}: start_date after end_date")
        calendars[service_id] = ServiceCalendar(
            service_id, days, start_date, end_date, f"gtfs:calendar/{service_id}"
        )

    exceptions: list[ServiceException] = []
    for index, row in enumerate(tables.get("calendar_dates", []), start=2):
        service_id = _required(row, "service_id", f"calendar_dates row {index}")
        service_date = _date_string(row.get("date"), f"calendar_dates row {index}")
        exception_type = _int(row.get("exception_type"), f"calendar_dates row {index} exception_type")
        if exception_type not in (1, 2):
            raise ValueError(f"calendar_dates row {index}: invalid exception_type")
        exceptions.append(
            ServiceException(
                service_id,
                service_date,
                exception_type,
                f"gtfs:calendar_dates/{service_id}/{service_date}",
            )
        )

    transfers: list[TransferRule] = []
    for index, row in enumerate(tables.get("transfers", []), start=2):
        from_id = _required(row, "from_stop_id", f"transfers row {index}")
        to_id = _required(row, "to_stop_id", f"transfers row {index}")
        if from_id not in stops or to_id not in stops:
            raise ValueError(f"transfers row {index}: unknown stop id")
        transfer_type = _int(row.get("transfer_type") or "0", f"transfers row {index} transfer_type")
        min_time_raw = (row.get("min_transfer_time") or "").strip()
        min_time = 0 if not min_time_raw else _int(min_time_raw, f"transfers row {index} min_transfer_time")
        if min_time < 0:
            raise ValueError(f"transfers row {index}: negative min_transfer_time")
        transfers.append(
            TransferRule(
                from_id,
                to_id,
                min_time,
                transfer_type,
                f"gtfs:transfers/{from_id}/{to_id}",
            )
        )

    by_trip: dict[str, list[tuple[int, dict[str, str]]]] = {}
    for index, row in enumerate(tables["stop_times"], start=2):
        trip_id = _required(row, "trip_id", f"stop_times row {index}")
        if trip_id not in trips:
            raise ValueError(f"stop_times row {index}: unknown trip_id {trip_id!r}")
        stop_id = _required(row, "stop_id", f"stop_times row {index}")
        if stop_id not in stops:
            raise ValueError(f"stop_times row {index}: unknown stop_id {stop_id!r}")
        sequence = _int(row.get("stop_sequence"), f"stop_times row {index} stop_sequence")
        by_trip.setdefault(trip_id, []).append((sequence, row))

    connections: list[TransitConnection] = []
    warnings: list[str] = []
    for trip_id in sorted(by_trip):
        rows = sorted(by_trip[trip_id], key=lambda item: item[0])
        for (seq_a, row_a), (seq_b, row_b) in zip(rows, rows[1:]):
            departure_raw = (row_a.get("departure_sec") or "").strip()
            arrival_raw = (row_b.get("arrival_sec") or "").strip()
            if not departure_raw or not arrival_raw:
                warnings.append(f"missing_time:{trip_id}:{seq_a}->{seq_b}")
                continue
            departure = _int(departure_raw, f"stop_times trip {trip_id} departure_sec")
            arrival = _int(arrival_raw, f"stop_times trip {trip_id} arrival_sec")
            if departure < 0 or arrival < departure:
                raise ValueError(f"trip {trip_id}: invalid times at {seq_a}->{seq_b}")
            service_id = trips[trip_id].get("service_id", "")
            if service_id not in calendars:
                raise ValueError(f"trip {trip_id}: unknown service_id {service_id!r}")
            from_stop = row_a["stop_id"]
            to_stop = row_b["stop_id"]
            connections.append(
                TransitConnection(
                    connection_id=f"{trip_id}:{seq_a}->{seq_b}",
                    trip_id=trip_id,
                    route_id=trips[trip_id]["route_id"],
                    service_id=service_id,
                    from_stop_id=from_stop,
                    to_stop_id=to_stop,
                    departure_sec=departure,
                    arrival_sec=arrival,
                    from_sequence=seq_a,
                    to_sequence=seq_b,
                    source_refs=(
                        f"gtfs:stop_times/{trip_id}/{seq_a}",
                        f"gtfs:stop_times/{trip_id}/{seq_b}",
                    ),
                )
            )

    network = TransitNetwork(
        feed_id=feed_id,
        timezone=resolved_tz,
        stops=stops,
        connections=tuple(connections),
        calendars=calendars,
        exceptions=tuple(exceptions),
        transfers=tuple(transfers),
        trips=trips,
        routes=routes,
        warnings=tuple(warnings),
    )
    network.validate()
    return network


def build_transfer_model(
    network: TransitNetwork,
    *,
    road_nodes: Iterable[tuple[str, float, float]] = (),
    max_walk_m: float = 400.0,
    foot_speed_mps: float | None = None,
) -> TransferModel:
    """Build walk links between nearby stops and from road nodes to stops."""
    if not math.isfinite(max_walk_m) or max_walk_m < 0:
        raise ValueError("max_walk_m must be finite and non-negative")
    speed = foot_speed_mps if foot_speed_mps is not None else SPEED_PROFILES["foot"].base_speed_mps
    if not math.isfinite(speed) or speed <= 0:
        raise ValueError("foot_speed_mps must be finite and positive")

    stop_ids = sorted(network.stops)
    stop_links: list[StopWalkLink] = []
    for index, from_id in enumerate(stop_ids):
        a = network.stops[from_id]
        for to_id in stop_ids[index + 1 :]:
            b = network.stops[to_id]
            distance = haversine_m(a.lon, a.lat, b.lon, b.lat)
            if distance > max_walk_m:
                continue
            walk_time = round(distance / speed, 3)
            for first, second in ((a, b), (b, a)):
                stop_links.append(
                    StopWalkLink(
                        from_stop_id=first.stop_id,
                        to_stop_id=second.stop_id,
                        distance_m=round(distance, 3),
                        walk_time_s=walk_time,
                        source_ref=f"derived:walk/{first.stop_id}/{second.stop_id}",
                    )
                )

    access_links: list[AccessLink] = []
    named_nodes = sorted(road_nodes, key=lambda item: str(item[0]))
    for node_id, lon, lat in named_nodes:
        _check_lon_lat(lon, lat, f"road node {node_id}")
        for stop_id in stop_ids:
            stop = network.stops[stop_id]
            distance = haversine_m(lon, lat, stop.lon, stop.lat)
            if distance > max_walk_m:
                continue
            access_links.append(
                AccessLink(
                    road_node_id=str(node_id),
                    stop_id=stop_id,
                    distance_m=round(distance, 3),
                    walk_time_s=round(distance / speed, 3),
                    source_ref=f"derived:access/{node_id}/{stop_id}",
                )
            )

    model = TransferModel(
        network=network,
        stop_walk_links=tuple(stop_links),
        access_links=tuple(access_links),
        max_walk_m=max_walk_m,
        foot_speed_mps=speed,
        source="HolaRoute phase-3 transfer model v1 (straight-line walk distance; upgrade to road network path before production)",
    )
    return model


def _first_agency_timezone(rows: list[dict[str, str]]) -> str | None:
    for row in rows:
        value = (row.get("agency_timezone") or "").strip()
        if value:
            return value
    return None


def _required(row: Mapping[str, str], field: str, table: str) -> str:
    value = (row.get(field) or "").strip()
    if not value:
        raise ValueError(f"{table}: missing required field {field!r}")
    return value


def _int(value: str | None, label: str) -> int:
    try:
        return int((value or "").strip())
    except ValueError as error:
        raise ValueError(f"{label} must be an integer") from error


def _float(value: str | None, label: str) -> float:
    try:
        number = float((value or "").strip())
    except ValueError as error:
        raise ValueError(f"{label} must be a number") from error
    if not math.isfinite(number):
        raise ValueError(f"{label} must be finite")
    return number


def _bool_int(value: str | None, label: str) -> bool:
    parsed = _int(value, label)
    if parsed not in (0, 1):
        raise ValueError(f"{label} must be 0 or 1")
    return parsed == 1


def _date_string(value: str | None, label: str) -> str:
    text = (value or "").strip()
    if len(text) != 8 or not text.isdigit():
        raise ValueError(f"{label}: date must be YYYYMMDD")
    date(int(text[:4]), int(text[4:6]), int(text[6:]))
    return text


def _parse_date(value: date | str) -> date:
    if isinstance(value, date):
        return value
    if len(value) == 8 and value.isdigit():
        return date(int(value[:4]), int(value[4:6]), int(value[6:]))
    return date.fromisoformat(value)


def _check_lon_lat(lon: float, lat: float, label: str) -> None:
    if not (-180.0 <= lon <= 180.0 and -90.0 <= lat <= 90.0):
        raise ValueError(f"{label}: lon/lat outside WGS84 range")
