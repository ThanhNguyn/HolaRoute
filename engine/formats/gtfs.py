"""Normalize a GTFS feed into typed, deterministic CSV tables.

The normalized dataset keeps every source column; known fields are validated and
canonicalized, and ``stop_times`` gains integer ``arrival_sec``/``departure_sec``
columns so schedule values can be consumed without re-parsing ``HH:MM:SS``.
"""

from __future__ import annotations

import csv
import io
import math
import re
import zipfile
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Any, Iterable

CORE_TABLES = ("stops", "routes", "trips", "stop_times", "calendar")
CANONICAL_COLUMNS = {
    "stops": ["stop_id", "stop_name", "stop_lat", "stop_lon", "stop_desc", "zone_id", "stop_url"],
    "routes": [
        "route_id",
        "agency_id",
        "route_short_name",
        "route_long_name",
        "route_desc",
        "route_type",
        "route_url",
        "route_color",
        "route_text_color",
    ],
    "trips": [
        "route_id",
        "service_id",
        "trip_id",
        "trip_headsign",
        "direction_id",
        "block_id",
        "shape_id",
    ],
    "stop_times": [
        "trip_id",
        "arrival_time",
        "departure_time",
        "arrival_sec",
        "departure_sec",
        "stop_id",
        "stop_sequence",
        "stop_headsign",
        "pickup_type",
        "drop_off_type",
        "shape_dist_traveled",
    ],
    "calendar": [
        "service_id",
        "monday",
        "tuesday",
        "wednesday",
        "thursday",
        "friday",
        "saturday",
        "sunday",
        "start_date",
        "end_date",
    ],
    "agency": ["agency_id", "agency_name", "agency_url", "agency_timezone"],
    "calendar_dates": ["service_id", "date", "exception_type"],
}
REQUIRED_COLUMNS = {
    "stops": ("stop_id", "stop_name", "stop_lat", "stop_lon"),
    "routes": ("route_id", "route_type"),
    "trips": ("route_id", "service_id", "trip_id"),
    "stop_times": ("trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"),
    "calendar": (
        "service_id",
        "monday",
        "tuesday",
        "wednesday",
        "thursday",
        "friday",
        "saturday",
        "sunday",
        "start_date",
        "end_date",
    ),
}
TIME_RE = re.compile(r"^(\d{1,3}):([0-5]\d):([0-5]\d)$")
DATE_RE = re.compile(r"^\d{8}$")


def normalize_gtfs(source: str | Path, output_dir: str | Path) -> dict[str, Any]:
    """Read a GTFS zip or directory, validate it, and write normalized CSV tables."""
    tables, headers = _read_tables(Path(source))
    missing = [table for table in CORE_TABLES if table not in tables]
    if missing:
        raise ValueError(f"GTFS feed is missing required tables: {', '.join(missing)}")
    for table, columns in REQUIRED_COLUMNS.items():
        missing_columns = [column for column in columns if column not in headers[table]]
        if missing_columns:
            raise ValueError(f"{table}.txt is missing columns: {', '.join(missing_columns)}")

    normalized = _normalize_tables(tables)
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    summary: dict[str, Any] = {"tables": {}}
    for table in sorted(normalized):
        out_columns = _output_columns(table, headers[table])
        rows = normalized[table]
        _write_table(destination / f"{table}.txt", out_columns, rows)
        summary["tables"][table] = {"rows": len(rows), "columns": out_columns}
    return summary


def _read_tables(source: Path) -> tuple[dict[str, list[dict[str, str]]], dict[str, list[str]]]:
    if source.is_file() and zipfile.is_zipfile(source):
        with zipfile.ZipFile(source) as archive:
            names: dict[str, str] = {}
            for name in archive.namelist():
                if name.lower().endswith(".txt") and not name.endswith("/"):
                    base = PurePosixPath(name).name
                    if base in names:
                        raise ValueError(f"duplicate GTFS table name {base!r}")
                    names[base] = name
            tables = {
                Path(base).stem: _parse_csv(archive.read(member))
                for base, member in names.items()
            }
    elif source.is_dir():
        tables = {
            path.stem: _parse_csv(path.read_bytes())
            for path in source.glob("*.txt")
        }
    else:
        raise ValueError(f"GTFS source is neither a zip file nor a directory: {source}")

    headers = {table: rows[0] for table, rows in tables.items() if rows}
    return {
        table: [dict(zip(headers[table], row)) for row in rows[1:]]
        for table, rows in tables.items()
    }, headers


def _parse_csv(raw: bytes) -> list[list[str]]:
    text = raw.decode("utf-8-sig")
    reader = csv.reader(io.StringIO(text, newline=""))
    rows = [[cell.strip() for cell in row] for row in reader if any(cell.strip() for cell in row)]
    if not rows:
        raise ValueError("empty GTFS table")
    header = rows[0]
    if len(set(header)) != len(header):
        raise ValueError("duplicate GTFS column name")
    width = len(header)
    for number, row in enumerate(rows[1:], start=2):
        if len(row) != width:
            raise ValueError(f"GTFS row {number} has {len(row)} columns, expected {width}")
    return rows


def _normalize_tables(tables: dict[str, list[dict[str, str]]]) -> dict[str, list[dict[str, str]]]:
    stops = tables["stops"]
    routes = tables["routes"]
    trips = tables["trips"]
    stop_times = tables["stop_times"]
    calendar = tables["calendar"]
    calendar_dates = tables.get("calendar_dates", [])

    stop_ids = _unique_ids(stops, "stop_id", "stops")
    route_ids = _unique_ids(routes, "route_id", "routes")
    trip_ids = _unique_ids(trips, "trip_id", "trips")
    calendar_ids = _unique_ids(calendar, "service_id", "calendar")
    service_ids = calendar_ids | {row["service_id"].strip() for row in calendar_dates}

    for index, row in enumerate(stops, start=2):
        lat = _float(row["stop_lat"], "stops", index, "stop_lat")
        lon = _float(row["stop_lon"], "stops", index, "stop_lon")
        if not -90.0 <= lat <= 90.0 or not -180.0 <= lon <= 180.0:
            raise ValueError(f"stops row {index}: lat/lon outside WGS84 range")
        row["stop_lat"] = f"{lat:.7f}".rstrip("0").rstrip(".")
        row["stop_lon"] = f"{lon:.7f}".rstrip("0").rstrip(".")

    for index, row in enumerate(routes, start=2):
        row["route_type"] = str(_int(row["route_type"], "routes", index, "route_type"))

    for index, row in enumerate(trips, start=2):
        if row["route_id"] not in route_ids:
            raise ValueError(f"trips row {index}: unknown route_id {row['route_id']!r}")
        if row["service_id"] not in service_ids:
            raise ValueError(f"trips row {index}: unknown service_id {row['service_id']!r}")
        if row.get("direction_id", "") != "":
            row["direction_id"] = str(_int(row["direction_id"], "trips", index, "direction_id"))

    for index, row in enumerate(calendar, start=2):
        for day in ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"):
            value = _int(row[day], "calendar", index, day)
            if value not in (0, 1):
                raise ValueError(f"calendar row {index}: {day} must be 0 or 1")
            row[day] = str(value)
        start = _date(row["start_date"], "calendar", index, "start_date")
        end = _date(row["end_date"], "calendar", index, "end_date")
        if start > end:
            raise ValueError(f"calendar row {index}: start_date is after end_date")

    sequences: dict[str, set[int]] = {}
    schedule: dict[str, list[tuple[int, int | None, int | None]]] = {}
    for index, row in enumerate(stop_times, start=2):
        if row["trip_id"] not in trip_ids:
            raise ValueError(f"stop_times row {index}: unknown trip_id {row['trip_id']!r}")
        if row["stop_id"] not in stop_ids:
            raise ValueError(f"stop_times row {index}: unknown stop_id {row['stop_id']!r}")
        sequence = _int(row["stop_sequence"], "stop_times", index, "stop_sequence")
        seen = sequences.setdefault(row["trip_id"], set())
        if sequence in seen:
            raise ValueError(f"stop_times row {index}: duplicate stop_sequence {sequence}")
        seen.add(sequence)
        arrival = _time(row["arrival_time"], "stop_times", index, "arrival_time")
        departure = _time(row["departure_time"], "stop_times", index, "departure_time")
        if arrival is not None and departure is not None and departure < arrival:
            raise ValueError(f"stop_times row {index}: departure before arrival")
        row["arrival_sec"] = "" if arrival is None else str(arrival)
        row["departure_sec"] = "" if departure is None else str(departure)
        row["stop_sequence"] = str(sequence)
        for field in ("pickup_type", "drop_off_type"):
            if row.get(field, "") != "":
                row[field] = str(_int(row[field], "stop_times", index, field))
        schedule.setdefault(row["trip_id"], []).append((sequence, arrival, departure))

    for trip_id, rows in schedule.items():
        rows.sort()
        previous_departure: int | None = None
        for sequence, arrival, departure in rows:
            if previous_departure is not None and arrival is not None and arrival < previous_departure:
                raise ValueError(
                    f"stop_times trip {trip_id!r}: arrival decreases at stop_sequence {sequence}"
                )
            previous_departure = departure if departure is not None else previous_departure

    return tables


def _unique_ids(rows: Iterable[dict[str, str]], field: str, table: str) -> set[str]:
    ids: set[str] = set()
    for index, row in enumerate(rows, start=2):
        value = row.get(field, "")
        if not value:
            raise ValueError(f"{table} row {index}: {field} is empty")
        if value in ids:
            raise ValueError(f"{table} row {index}: duplicate {field} {value!r}")
        ids.add(value)
    return ids


def _int(value: str, table: str, row: int, field: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{table} row {row}: {field} must be an integer") from error


def _float(value: str, table: str, row: int, field: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{table} row {row}: {field} must be a number") from error
    if not math.isfinite(number):
        raise ValueError(f"{table} row {row}: {field} must be finite")
    return number


def _date(value: str, table: str, row: int, field: str) -> datetime:
    if DATE_RE.search(value) is None:
        raise ValueError(f"{table} row {row}: {field} must use YYYYMMDD")
    try:
        return datetime.strptime(value, "%Y%m%d")
    except ValueError as error:
        raise ValueError(f"{table} row {row}: invalid {field}") from error


def _time(value: str, table: str, row: int, field: str) -> int | None:
    if value == "":
        return None
    match = TIME_RE.search(value)
    if match is None:
        raise ValueError(f"{table} row {row}: {field} must use H:MM:SS")
    hours, minutes, seconds = (int(part) for part in match.groups())
    return hours * 3600 + minutes * 60 + seconds


def _output_columns(table: str, source_columns: list[str]) -> list[str]:
    known = [column for column in CANONICAL_COLUMNS.get(table, []) if column in source_columns or column in {"arrival_sec", "departure_sec"}]
    if table == "stop_times":
        for derived in ("arrival_sec", "departure_sec"):
            if derived in source_columns:
                raise ValueError(f"stop_times.txt already contains reserved column {derived}")
    return known + [column for column in source_columns if column not in known]


def _write_table(path: Path, columns: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({column: row.get(column, "") for column in columns})
