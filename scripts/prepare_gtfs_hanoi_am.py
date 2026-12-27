"""Normalize and validate the World Bank Hanoi GTFS AM feed for N4 prep.

This script recreates ``data/processed/gtfs/hanoi-am`` from the pinned source
archive, verifies the source manifest checksum, runs the existing GTFS
normalizer/transit network builder, and writes a deterministic manifest plus
validation report. It does not generate N4 queries or run any benchmark.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import platform
import sys
import tempfile
import zipfile
from datetime import date, timedelta
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.formats.gtfs import normalize_gtfs  # noqa: E402
from engine.graph.transit.model import (  # noqa: E402
    TransitNetwork,
    build_transit_network,
    load_normalized_gtfs,
)

DEFAULT_SOURCE_MANIFEST = ROOT / "data/manifests/worldbank-hanoi-gtfs.json"
DEFAULT_SOURCE_ZIP = ROOT / "data/raw/gtfs/hanoi_gtfs_am.zip"
DEFAULT_OUTPUT_DIR = ROOT / "data/processed/gtfs/hanoi-am"
PERIOD = "AM"
FEED_ID = "worldbank-hanoi-gtfs-am"
EXPECTED_TIMEZONE = "Asia/Ho_Chi_Minh"
MANIFEST_FILENAME = "manifest.json"
REPORT_FILENAME = "validation-report.md"
OPTIONAL_TABLES = ("calendar_dates", "shapes", "transfers")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _display_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def _read_source_tables(
    source_zip: Path,
) -> dict[str, tuple[list[str], list[dict[str, str]]]]:
    tables: dict[str, tuple[list[str], list[dict[str, str]]]] = {}
    with zipfile.ZipFile(source_zip) as archive:
        for member in archive.namelist():
            if not member.lower().endswith(".txt") or member.endswith("/"):
                continue
            table = Path(member).stem
            text = archive.read(member).decode("utf-8-sig")
            rows = [
                [cell.strip() for cell in row]
                for row in csv.reader(io.StringIO(text, newline=""))
                if any(cell.strip() for cell in row)
            ]
            if not rows:
                raise ValueError(f"empty source GTFS table {member}")
            header = rows[0]
            if len(set(header)) != len(header):
                raise ValueError(f"duplicate source GTFS column in {member}")
            records = []
            for number, row in enumerate(rows[1:], start=2):
                if len(row) != len(header):
                    raise ValueError(f"{member} row {number}: wrong column count")
                records.append(dict(zip(header, row)))
            tables[table] = (header, records)
    return tables


def _parse_time_seconds(value: str) -> int:
    parts = value.strip().split(":")
    if len(parts) != 3:
        raise ValueError(f"invalid GTFS time {value!r}")
    hours, minutes, seconds = (int(part) for part in parts)
    if minutes > 59 or seconds > 59 or hours < 0:
        raise ValueError(f"invalid GTFS time {value!r}")
    return hours * 3600 + minutes * 60 + seconds


def _parse_date(value: str) -> date:
    if len(value) != 8 or not value.isdigit():
        raise ValueError(f"invalid GTFS date {value!r}")
    return date(int(value[:4]), int(value[4:6]), int(value[6:]))


def _validate_source_manifest(
    source_manifest_path: Path,
    source_zip: Path,
    period: str,
) -> tuple[dict[str, Any], dict[str, Any], str, int]:
    manifest = json.loads(source_manifest_path.read_text(encoding="utf-8"))
    entries = [entry for entry in manifest.get("files", []) if entry.get("period") == period]
    if len(entries) != 1:
        raise ValueError(f"source manifest must contain exactly one {period} entry")
    entry = entries[0]
    expected_sha = str(entry.get("sha256", "")).strip().upper()
    expected_bytes = int(entry.get("bytes", -1))
    actual_sha = sha256_file(source_zip).upper()
    actual_bytes = source_zip.stat().st_size
    if expected_sha != actual_sha:
        raise ValueError(
            f"source SHA-256 mismatch for {source_zip}: "
            f"expected {expected_sha}, got {actual_sha}"
        )
    if expected_bytes != actual_bytes:
        raise ValueError(
            f"source byte size mismatch for {source_zip}: "
            f"expected {expected_bytes}, got {actual_bytes}"
        )
    return manifest, entry, actual_sha, actual_bytes


def _check_references_and_schedule(
    tables: dict[str, list[dict[str, str]]],
) -> tuple[bool, bool, bool, int, dict[str, Any]]:
    stop_ids = {row["stop_id"] for row in tables["stops"]}
    route_ids = {row["route_id"] for row in tables["routes"]}
    trip_ids = {row["trip_id"] for row in tables["trips"]}
    calendar_ids = {row["service_id"] for row in tables["calendar"]}
    exception_service_ids = {
        row["service_id"] for row in tables.get("calendar_dates", []) if row.get("service_id")
    }
    agency_ids = {row["agency_id"] for row in tables.get("agency", []) if row.get("agency_id")}

    references_ok = True
    for row in tables["trips"]:
        if row.get("route_id") not in route_ids:
            references_ok = False
        if row.get("service_id") not in (calendar_ids | exception_service_ids):
            references_ok = False
    for row in tables["routes"]:
        agency_id = (row.get("agency_id") or "").strip()
        if agency_id and agency_ids and agency_id not in agency_ids:
            references_ok = False

    seconds_ok = True
    by_trip: dict[str, list[tuple[int, dict[str, str]]]] = {}
    min_sec: int | None = None
    max_sec: int | None = None
    for row in tables["stop_times"]:
        if row.get("trip_id") not in trip_ids:
            references_ok = False
        if row.get("stop_id") not in stop_ids:
            references_ok = False
        try:
            sequence = int(row.get("stop_sequence", ""))
            arrival = _parse_time_seconds(row.get("arrival_time", ""))
            departure = _parse_time_seconds(row.get("departure_time", ""))
        except (TypeError, ValueError):
            seconds_ok = False
            continue
        if row.get("arrival_sec") != str(arrival) or row.get("departure_sec") != str(departure):
            seconds_ok = False
        if departure < arrival:
            seconds_ok = False
        min_sec = arrival if min_sec is None else min(min_sec, arrival)
        max_sec = arrival if max_sec is None else max(max_sec, arrival)
        by_trip.setdefault(row["trip_id"], []).append((sequence, row))

    for trip_id, entries in by_trip.items():
        entries.sort(key=lambda item: item[0])
        sequences = [sequence for sequence, _ in entries]
        if len(set(sequences)) != len(sequences):
            references_ok = False
        previous_departure: int | None = None
        for _, row in entries:
            arrival = int(row["arrival_sec"])
            departure = int(row["departure_sec"])
            if previous_departure is not None and arrival < previous_departure:
                seconds_ok = False
            previous_departure = departure

    calendar_ok = True
    service_dates: list[tuple[str, str]] = []
    for row in tables["calendar"]:
        try:
            for day in (
                "monday",
                "tuesday",
                "wednesday",
                "thursday",
                "friday",
                "saturday",
                "sunday",
            ):
                if row.get(day) not in ("0", "1"):
                    calendar_ok = False
            start = _parse_date(row.get("start_date", ""))
            end = _parse_date(row.get("end_date", ""))
            if start > end:
                calendar_ok = False
            service_dates.append((row["start_date"], row["end_date"]))
        except (KeyError, ValueError):
            calendar_ok = False
    for row in tables.get("calendar_dates", []):
        try:
            _parse_date(row.get("date", ""))
            if row.get("exception_type") not in ("1", "2"):
                calendar_ok = False
        except (KeyError, ValueError):
            calendar_ok = False
    details = {
        "stop_times": len(tables["stop_times"]),
        "trips_with_stop_times": len(by_trip),
        "min_arrival_sec": min_sec,
        "max_arrival_sec": max_sec,
        "service_date_ranges": sorted(set(service_dates)),
    }
    return references_ok, seconds_ok, calendar_ok, len(by_trip), details


def _expected_connections(
    tables: dict[str, list[dict[str, str]]],
) -> list[tuple[str, str, str, str, str, str, int, int, int, int]]:
    trips = {row["trip_id"]: row for row in tables["trips"]}
    by_trip: dict[str, list[tuple[int, dict[str, str]]]] = {}
    for row in tables["stop_times"]:
        by_trip.setdefault(row["trip_id"], []).append((int(row["stop_sequence"]), row))
    expected: list[tuple[str, str, str, str, str, str, int, int, int, int]] = []
    for trip_id in sorted(by_trip):
        rows = sorted(by_trip[trip_id], key=lambda item: item[0])
        trip = trips[trip_id]
        for (seq_a, row_a), (seq_b, row_b) in zip(rows, rows[1:]):
            expected.append(
                (
                    f"{trip_id}:{seq_a}->{seq_b}",
                    trip_id,
                    trip["route_id"],
                    trip["service_id"],
                    row_a["stop_id"],
                    row_b["stop_id"],
                    int(row_a["departure_sec"]),
                    int(row_b["arrival_sec"]),
                    seq_a,
                    seq_b,
                )
            )
    return expected


def _active_service_dates(network: TransitNetwork) -> tuple[int, str | None, str | None]:
    starts = [calendar.start_date for calendar in network.calendars.values()]
    ends = [calendar.end_date for calendar in network.calendars.values()]
    if not starts or not ends:
        return 0, None, None
    first = min(_parse_date(value) for value in starts)
    last = max(_parse_date(value) for value in ends)
    active: set[str] = set()
    current = first
    while current <= last:
        stamp = current.strftime("%Y%m%d")
        if any(network.service_active_on(service_id, current) for service_id in network.calendars):
            active.add(stamp)
        current += timedelta(days=1)
    return len(active), starts[0], ends[0]


def _render_report(manifest: dict[str, Any]) -> str:
    counts = manifest["counts"]
    checks = manifest["validation"]["checks"]
    lines = [
        "# Hanoi GTFS AM normalized dataset — validation report",
        "",
        "## Scope",
        "",
        "- Historical World Bank Hanoi GTFS AM snapshot (2018 service dates); "
        "this is not current 2026 Hanoi transit service.",
        "- Prepared as an N4 transit benchmark input only; no query set, CSA/RAPTOR "
        "changes, or benchmark runs are included.",
        "- Optional tables absent from the source feed are recorded and not fabricated.",
        "",
        "## Source verification",
        "",
        f"- Source manifest: `{manifest['source']['manifest']['local_file']}` "
        f"(SHA-256 `{manifest['source']['manifest']['sha256']}`).",
        f"- Source archive: `{manifest['source']['local_file']}` "
        f"({manifest['source']['bytes']} bytes, SHA-256 `{manifest['source']['sha256']}`).",
        f"- SHA-256 matches manifest: `{checks['source_sha256_matches_manifest']}`; "
        f"byte size matches manifest: `{checks['source_bytes_match_manifest']}`.",
        f"- Source period: `{manifest['source']['period']}`; license: "
        f"{manifest['source']['license']}; attribution: {manifest['source']['attribution']}.",
        "",
        "## Counts",
        "",
        "| Table / quantity | Source rows | Normalized rows |",
        "|---|---:|---:|",
    ]
    for table in ("stops", "routes", "trips", "stop_times", "calendar", "agency"):
        lines.append(
            f"| {table} | {manifest['source_counts'][table]:,} | "
            f"{manifest['normalized_counts'][table]:,} |"
        )
    lines.extend(
        [
            f"| connections (derived) | — | {counts['connections']:,} |",
            f"| agencies | {manifest['source_counts']['agency']:,} | {counts['agencies']:,} |",
            "",
            "## Validation checks",
            "",
        ]
    )
    for name, passed in checks.items():
        lines.append(f"- `{name}`: {'PASS' if passed else 'FAIL'}")
    lines.extend(
        [
            "",
            "## Normalized outputs",
            "",
            "| Artifact | Bytes | SHA-256 | Rows |",
            "|---|---:|---|---:|",
        ]
    )
    for artifact in manifest["outputs"]:
        if "rows" in artifact:
            lines.append(
                f"| `{artifact['path']}` | {artifact['bytes']} | "
                f"`{artifact['sha256']}` | {artifact['rows']:,} |"
            )
    lines.extend(
        [
            "",
            "## Missing optional tables",
            "",
            "- Present: "
            + (", ".join(f"`{t}`" for t in manifest["optional_tables"]["present"]) or "none")
            + ".",
            "- Missing: "
            + (", ".join(f"`{t}`" for t in manifest["optional_tables"]["missing"]) or "none")
            + ". No substitute tables or inferred values were created.",
            "",
            "## Timezone, calendar, and network",
            "",
            f"- Timezone: `{manifest['timezone']}` (agency, manifest, and network agree).",
            "- Service window: "
            f"`{manifest['service_window']['start_date']}` to "
            f"`{manifest['service_window']['end_date']}`; active service dates: "
            f"{manifest['service_window']['active_dates']} (2018 historical).",
            f"- Calendar services: {counts['calendar_services']}; service exceptions: "
            f"{counts['service_exceptions']}.",
            f"- Transit network stats: `{json.dumps(manifest['network']['stats'], sort_keys=True)}`.",
            f"- Connections complete and deterministic: "
            f"`{checks['connections_complete_and_deterministic']}`.",
            f"- Network warnings: {manifest['network']['warnings']}.",
            "",
            "## Known gaps",
            "",
        ]
    )
    for gap in manifest["known_gaps"]:
        lines.append(f"- {gap}")
    lines.extend(
        [
            "",
            "Reproduce with: `"
            + manifest["reproduce"]["command"]
            + "`",
            "",
        ]
    )
    return "\n".join(lines)


def prepare_gtfs_hanoi_am(
    source_zip: Path = DEFAULT_SOURCE_ZIP,
    source_manifest_path: Path = DEFAULT_SOURCE_MANIFEST,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    *,
    period: str = PERIOD,
) -> dict[str, Any]:
    source_manifest, entry, source_sha, source_bytes = _validate_source_manifest(
        source_manifest_path, source_zip, period
    )
    source_manifest_bytes = source_manifest_path.stat().st_size
    source_manifest_sha = sha256_file(source_manifest_path)
    expected_timezone = source_manifest.get("timezone")
    if expected_timezone != EXPECTED_TIMEZONE:
        raise ValueError(
            f"unexpected source manifest timezone {expected_timezone!r}; "
            f"expected {EXPECTED_TIMEZONE!r}"
        )

    source_tables = _read_source_tables(source_zip)
    source_counts = {table: len(rows) for table, (_, rows) in source_tables.items()}
    source_tables_set = set(source_tables)
    missing_optional = [table for table in OPTIONAL_TABLES if table not in source_tables]

    output_dir.mkdir(parents=True, exist_ok=True)
    summary = normalize_gtfs(source_zip, output_dir)
    normalized = load_normalized_gtfs(output_dir)
    network = build_transit_network(
        normalized,
        feed_id=FEED_ID,
        timezone=EXPECTED_TIMEZONE,
    )
    network.validate()
    second_network = build_transit_network(
        load_normalized_gtfs(output_dir),
        feed_id=FEED_ID,
        timezone=EXPECTED_TIMEZONE,
    )
    second_network.validate()

    normalized_counts = {table: len(rows) for table, rows in normalized.items()}
    output_table_names = {path.stem for path in output_dir.glob("*.txt")}

    # Source-manifest count agreement (validator summary counts).
    validation_info = entry.get("validation", {})
    expected_counts = validation_info.get("counts", {})
    manifest_count_checks: dict[str, bool] = {}
    actual_for_manifest = {
        "stops": normalized_counts.get("stops", 0),
        "routes": normalized_counts.get("routes", 0),
        "trips": normalized_counts.get("trips", 0),
        "agencies": normalized_counts.get("agency", 0),
    }
    for key, expected in expected_counts.items():
        manifest_count_checks[key] = actual_for_manifest.get(key) == expected
    if "calendar_services" in validation_info:
        manifest_count_checks["calendar_services"] = (
            normalized_counts.get("calendar", 0) == validation_info["calendar_services"]
        )
    if "shapes" in validation_info:
        manifest_count_checks["shapes"] = normalized_counts.get("shapes", 0) == validation_info["shapes"]
    counts_match_source_manifest = bool(manifest_count_checks) and all(manifest_count_checks.values())
    counts_match_source_rows = normalized_counts == source_counts

    # Preserve every source cell (coordinates follow normalize_gtfs 7-decimal formatting).
    preservation: dict[str, dict[str, int | bool | list[str]]] = {}
    preservation_ok = True
    coordinate_canonicalized = 0
    for table, (source_header, source_rows) in source_tables.items():
        normalized_rows = normalized[table]
        normalized_header = list(summary["tables"][table]["columns"])
        missing_columns = [column for column in source_header if column not in normalized_header]
        added_columns = [column for column in normalized_header if column not in source_header]
        expected_added = ["arrival_sec", "departure_sec"] if table == "stop_times" else []
        cell_mismatches = 0
        for source_row, normalized_row in zip(source_rows, normalized_rows):
            for column in source_header:
                source_value = source_row.get(column, "")
                normalized_value = normalized_row.get(column, "")
                if table == "stops" and column in ("stop_lat", "stop_lon"):
                    if source_value != normalized_value:
                        coordinate_canonicalized += 1
                    if abs(float(source_value) - float(normalized_value)) > 1e-7:
                        cell_mismatches += 1
                elif source_value != normalized_value:
                    cell_mismatches += 1
        table_ok = (
            len(source_rows) == len(normalized_rows)
            and not missing_columns
            and added_columns == expected_added
            and cell_mismatches == 0
        )
        preservation_ok = preservation_ok and table_ok
        preservation[table] = {
            "rows": len(normalized_rows),
            "missing_source_columns": missing_columns,
            "added_columns": added_columns,
            "cell_mismatches": cell_mismatches,
            "pass": table_ok,
        }

    references_ok, seconds_ok, calendar_ok, trips_with_stop_times, schedule_details = (
        _check_references_and_schedule(normalized)
    )

    agency_timezones = sorted(
        {row.get("agency_timezone", "") for row in normalized.get("agency", [])}
    )
    timezone_ok = (
        agency_timezones == [EXPECTED_TIMEZONE]
        and network.timezone == EXPECTED_TIMEZONE
        and second_network.timezone == EXPECTED_TIMEZONE
    )

    active_dates, window_start, window_end = _active_service_dates(network)
    service_date_ranges = {
        (calendar.start_date, calendar.end_date) for calendar in network.calendars.values()
    }
    calendar_dates_ok = (
        calendar_ok
        and bool(network.calendars)
        and all(
            any(
                _parse_date(start) <= _parse_date(service_date) <= _parse_date(end)
                for start, end in service_date_ranges
            )
            for exception in network.exceptions
            for service_date in [exception.service_date]
        )
    )

    expected = _expected_connections(normalized)
    actual_connections = [
        (
            connection.connection_id,
            connection.trip_id,
            connection.route_id,
            connection.service_id,
            connection.from_stop_id,
            connection.to_stop_id,
            connection.departure_sec,
            connection.arrival_sec,
            connection.from_sequence,
            connection.to_sequence,
        )
        for connection in network.connections
    ]
    even_without_warnings = not network.warnings
    connections_complete = (
        actual_connections == expected
        and len(network.connections) == sum(
            max(len(rows) - 1, 0)
            for rows in _group_stop_times(normalized).values()
        )
        and even_without_warnings
    )
    connections_deterministic = (
        network.connections == second_network.connections
        and network.stops == second_network.stops
        and network.calendars == second_network.calendars
        and network.trips == second_network.trips
        and network.routes == second_network.routes
    )

    normalized_files_deterministic = True
    with tempfile.TemporaryDirectory() as tmp:
        normalize_gtfs(source_zip, tmp)
        for path in sorted(output_dir.glob("*.txt")):
            sibling = Path(tmp) / path.name
            if not sibling.is_file() or sha256_file(path) != sha256_file(sibling):
                normalized_files_deterministic = False

    optional_not_fabricated = (
        all(
            not (output_dir / f"{table}.txt").exists()
            for table in missing_optional
        )
        and output_table_names == source_tables_set
    )

    checks = {
        "source_sha256_matches_manifest": True,
        "source_bytes_match_manifest": True,
        "counts_match_source_manifest": counts_match_source_manifest,
        "counts_match_source_rows": counts_match_source_rows,
        "source_cells_preserved": preservation_ok,
        "trip_and_stop_references_valid": references_ok,
        "arrival_departure_seconds_valid": seconds_ok,
        "calendar_service_dates_valid": calendar_dates_ok,
        "timezone_matches": timezone_ok,
        "connections_complete_and_deterministic": (
            connections_complete and connections_deterministic
        ),
        "normalized_files_deterministic": normalized_files_deterministic,
        "optional_tables_not_fabricated": optional_not_fabricated,
        "network_warning_free": even_without_warnings,
    }
    failed = [name for name, passed in checks.items() if not passed]
    if failed:
        raise ValueError("GTFS validation failed: " + ", ".join(failed))

    counts = {
        "stops": normalized_counts.get("stops", 0),
        "routes": normalized_counts.get("routes", 0),
        "trips": normalized_counts.get("trips", 0),
        "stop_times": normalized_counts.get("stop_times", 0),
        "agencies": normalized_counts.get("agency", 0),
        "calendar_services": normalized_counts.get("calendar", 0),
        "calendar_dates": normalized_counts.get("calendar_dates", 0),
        "shapes": normalized_counts.get("shapes", 0),
        "transfers": normalized_counts.get("transfers", 0),
        "connections": len(network.connections),
        "service_exceptions": len(network.exceptions),
    }

    txt_artifacts: list[dict[str, Any]] = []
    for table in sorted(output_table_names):
        path = output_dir / f"{table}.txt"
        txt_artifacts.append(
            {
                "path": path.name,
                "local_file": _display_path(path),
                "role": f"normalized GTFS {table} table",
                "bytes": path.stat().st_size,
                "sha256": sha256_file(path),
                "rows": len(normalized.get(table, [])),
                "columns": summary["tables"][table]["columns"],
            }
        )

    manifest: dict[str, Any] = {
        "manifest_schema_version": "gtfs-hanoi-am-normalized-manifest-1",
        "status": "normalized-and-validated",
        "dataset_id": "worldbank-hanoi-gtfs-am-normalized",
        "role": "N4 GTFS transit benchmark input (historical 2018 AM snapshot)",
        "historical_snapshot": True,
        "caveat": (
            "Historical World Bank Hanoi GTFS AM snapshot with 2018 service dates; "
            "must not be presented as current Hanoi transit service."
        ),
        "source": {
            "source_id": source_manifest.get("source_id"),
            "period": period,
            "local_file": _display_path(source_zip),
            "bytes": source_bytes,
            "sha256": source_sha,
            "sha256_matches_manifest": True,
            "bytes_match_manifest": True,
            "license": source_manifest.get("license"),
            "attribution": source_manifest.get("attribution"),
            "source_url": entry.get("source_url"),
            "data_timestamp": source_manifest.get("data_timestamp"),
            "manifest": {
                "local_file": _display_path(source_manifest_path),
                "bytes": source_manifest_bytes,
                "sha256": source_manifest_sha,
                "source_id": source_manifest.get("source_id"),
            },
        },
        "timezone": EXPECTED_TIMEZONE,
        "service_window": {
            "start_date": window_start,
            "end_date": window_end,
            "active_dates": active_dates,
            "historical_year": 2018,
            "current_service": False,
        },
        "counts": counts,
        "source_counts": source_counts,
        "normalized_counts": normalized_counts,
        "source_manifest_count_checks": manifest_count_checks,
        "optional_tables": {
            "present": sorted(source_tables_set & set(OPTIONAL_TABLES)),
            "missing": missing_optional,
            "fabricated_substitutes": False,
            "note": (
                "Missing optional tables were not created and no replacement values "
                "were inferred."
            ),
        },
        "network": {
            "feed_id": network.feed_id,
            "timezone": network.timezone,
            "stats": network.stats(),
            "warnings": list(network.warnings),
            "connection_sample": [
                connection.to_dict() for connection in network.connections[:3]
            ],
        },
        "schedule": {
            **schedule_details,
            "stop_times_without_times": sum(
                1
                for row in normalized["stop_times"]
                if not row.get("arrival_sec") or not row.get("departure_sec")
            ),
            "connections_expected": len(expected),
            "connections_actual": len(network.connections),
            "trips_with_stop_times": trips_with_stop_times,
        },
        "coordinate_canonicalization": {
            "implementation": "engine.formats.gtfs.normalize_gtfs (max 7 decimal places)",
            "cells_string_changed": coordinate_canonicalized,
            "max_numeric_delta": 1e-7,
        },
        "source_preservation": preservation,
        "validation": {
            "summary": "PASS",
            "checks": checks,
        },
        "known_gaps": [
            (
                "Historical 2018 snapshot (service window 2018-01-01 to 2018-12-31); "
                "not current Hanoi transit service."
            ),
            (
                "Optional tables absent from source and not fabricated: "
                + ", ".join(f"{table}.txt" for table in missing_optional)
                + "."
            ),
            (
                "No shapes geometry, no calendar_dates exceptions, and no explicit "
                "transfers exist in the source AM feed."
            ),
            (
                "Upstream canonical validator reported warnings (0 errors) for the "
                "AM archive; see data/reports/gtfs-validator/am/report.json."
            ),
            (
                "Existing normalize_gtfs canonicalizes stop coordinates to at most 7 "
                "decimal places; all other source cells are preserved verbatim."
            ),
            (
                "AM timetable only; MD/PM archives remain separate and no N4 query set "
                "or benchmark was executed in this task."
            ),
        ],
        "tool_versions": {
            "python": platform.python_version(),
            "engine_formats_gtfs": "engine/formats/gtfs.py::normalize_gtfs",
            "engine_transit_model": (
                "engine/graph/transit/model.py::"
                "load_normalized_gtfs,build_transit_network"
            ),
            "source_validator": (
                "MobilityData Canonical GTFS Schedule Validator 9.0.1 "
                "(upstream report only)"
            ),
        },
        "outputs": txt_artifacts,
        "reproduce": {
            "script": "scripts/prepare_gtfs_hanoi_am.py",
            "command": "python scripts/prepare_gtfs_hanoi_am.py",
        },
    }

    report_path = output_dir / REPORT_FILENAME
    report_text = _render_report(manifest)
    report_path.write_text(report_text, encoding="utf-8", newline="\n")
    report_bytes = report_path.read_bytes()
    report_artifact = {
        "path": REPORT_FILENAME,
        "local_file": _display_path(report_path),
        "role": "validation report",
        "bytes": len(report_bytes),
        "sha256": hashlib.sha256(report_bytes).hexdigest(),
    }
    manifest["outputs"].append(report_artifact)
    manifest["validation_report"] = {
        "path": REPORT_FILENAME,
        "local_file": _display_path(report_path),
        "sha256": report_artifact["sha256"],
    }

    manifest_path = output_dir / MANIFEST_FILENAME
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return manifest


def _group_stop_times(
    tables: dict[str, list[dict[str, str]]],
) -> dict[str, list[dict[str, str]]]:
    grouped: dict[str, list[dict[str, str]]] = {}
    for row in tables["stop_times"]:
        grouped.setdefault(row["trip_id"], []).append(row)
    return grouped


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-zip", type=Path, default=DEFAULT_SOURCE_ZIP)
    parser.add_argument("--source-manifest", type=Path, default=DEFAULT_SOURCE_MANIFEST)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--period", default=PERIOD)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    manifest = prepare_gtfs_hanoi_am(
        args.source_zip,
        args.source_manifest,
        args.output_dir,
        period=args.period,
    )
    counts = manifest["counts"]
    print(
        f"Prepared GTFS {args.period}: {counts['stops']:,} stops, "
        f"{counts['routes']:,} routes, {counts['trips']:,} trips, "
        f"{counts['stop_times']:,} stop_times, "
        f"{counts['connections']:,} connections"
    )
    print(f"Missing optional tables: {', '.join(manifest['optional_tables']['missing'])}")
    print(f"Manifest: {_display_path(args.output_dir / MANIFEST_FILENAME)}")
    print(f"Validation: {manifest['validation']['summary']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
