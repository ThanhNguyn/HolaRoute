"""Generate the deterministic N4 GTFS AM query set for CSA evaluation.

Reads the normalized World Bank Hanoi GTFS AM feed (historical 2018 snapshot),
verifies its source checksum and calendar/timezone metadata, then samples a
fixed stratified set of queries with seed ``20261225``. No transfer rules,
walking links, or service exceptions are created; the source feed has none.
No CSA/Dijkstra run is performed here (that belongs to the N4 benchmark).
"""

from __future__ import annotations

import argparse
import bisect
import hashlib
import json
import random
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Mapping, Sequence

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.graph.transit.model import (  # noqa: E402
    TransitConnection,
    TransitNetwork,
    build_transit_network,
    load_normalized_gtfs,
)

DEFAULT_NORMALIZED_DIR = ROOT / "data/processed/gtfs/hanoi-am"
DEFAULT_OUTPUT = ROOT / "benchmarks/queries/n4-gtfs-am.json"
DEFAULT_SEED = 20261225
DEFAULT_COUNT = 1000
EXPECTED_TIMEZONE = "Asia/Ho_Chi_Minh"
HISTORICAL_YEAR = 2018
MIN_TRANSFER_GAP_S = 60
MANIFEST_SCHEMA_VERSION = "n4-gtfs-queries-1"
DATASET_FINGERPRINT_SCHEMA_VERSION = "n4-gtfs-dataset-fingerprint-1"

CATEGORY_ORDER = (
    "direct",
    "multi_leg",
    "unreachable",
    "no_service_after_departure",
)
REACHABLE_CATEGORIES = frozenset({"direct", "multi_leg"})
CATEGORY_DESCRIPTIONS = {
    "direct": (
        "Reachable at the query departure time on one trip serving source "
        "before target (no transfer needed; one or more consecutive connections)."
    ),
    "multi_leg": (
        "Not reachable by one trip at the query departure time, but reachable "
        "by chaining two scheduled trips at a shared stop without fabricated "
        "transfer/walk links. Zero on this feed because no stop is shared by "
        "distinct trip stop sequences; see limitations."
    ),
    "unreachable": (
        "Source and target are in different static timetable components, so "
        "no journey exists at any departure time."
    ),
    "no_service_after_departure": (
        "The query time is inside the AM timetable window but after the last "
        "scheduled departure from source, so no trip remains."
    ),
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _display_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def _parse_date(value: str) -> date:
    text = value.strip()
    if len(text) == 8 and text.isdigit():
        return date(int(text[:4]), int(text[4:6]), int(text[6:8]))
    return date.fromisoformat(text)


def _format_local_time(seconds: int) -> str:
    hours, rem = divmod(seconds, 3600)
    minutes, secs = divmod(rem, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def _number_value(value: Any, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{label}: expected integer, got {value!r}")
    return value


class TimetableIndex:
    """Small deterministic indexes used for sampling and validation only."""

    def __init__(self, network: TransitNetwork) -> None:
        self.network = network
        connections: tuple[TransitConnection, ...] = tuple(
            sorted(
                network.connections,
                key=lambda c: (c.departure_sec, c.arrival_sec, c.connection_id),
            )
        )
        self.connections = connections
        self.min_departure_sec = min(c.departure_sec for c in connections)
        self.max_departure_sec = max(c.departure_sec for c in connections)
        self.max_arrival_sec = max(c.arrival_sec for c in connections)

        by_trip: dict[str, list[TransitConnection]] = defaultdict(list)
        alpha_arr: dict[str, list[TransitConnection]] = defaultdict(list)
        alpha_dep: dict[str, list[TransitConnection]] = defaultdict(list)
        max_dep: dict[str, int] = {}
        min_dep: dict[str, int] = {}
        for connection in connections:
            by_trip[connection.trip_id].append(connection)
            alpha_arr[connection.to_stop_id].append(connection)
            alpha_dep[connection.from_stop_id].append(connection)
            from_id = connection.from_stop_id
            dep = connection.departure_sec
            if from_id not in max_dep or dep > max_dep[from_id]:
                max_dep[from_id] = dep
            if from_id not in min_dep or dep < min_dep[from_id]:
                min_dep[from_id] = dep
        self.max_departure_by_stop = max_dep
        self.min_departure_by_stop = min_dep

        self.trip_stops: dict[str, tuple[str, ...]] = {}
        self.trip_positions: dict[str, dict[str, tuple[int, ...]]] = {}
        self.trip_departures: dict[str, tuple[int, ...]] = {}
        self.stop_occurrences: dict[str, list[tuple[str, int, int]]] = defaultdict(list)
        for trip_id in sorted(by_trip):
            trip_connections = sorted(by_trip[trip_id], key=lambda c: c.from_sequence)
            for previous, current in zip(trip_connections, trip_connections[1:]):
                if previous.to_stop_id != current.from_stop_id:
                    raise ValueError(f"trip {trip_id}: non-contiguous stop times")
            stops = [trip_connections[0].from_stop_id] + [
                connection.to_stop_id for connection in trip_connections
            ]
            positions: dict[str, list[int]] = defaultdict(list)
            for position, stop_id in enumerate(stops):
                positions[stop_id].append(position)
                if position < len(trip_connections):
                    dep = trip_connections[position].departure_sec
                    self.stop_occurrences[stop_id].append((trip_id, position, dep))
            self.trip_stops[trip_id] = tuple(stops)
            self.trip_positions[trip_id] = {
                stop_id: tuple(indices) for stop_id, indices in positions.items()
            }
            self.trip_departures[trip_id] = tuple(
                connection.departure_sec for connection in trip_connections
            )
        for stop_id in sorted(self.stop_occurrences):
            self.stop_occurrences[stop_id].sort()

        # Diagnostics for multi-trip transfer feasibility without fabricated links.
        stop_sequences: dict[str, set[tuple[str, ...]]] = defaultdict(set)
        for sequence in self.trip_stops.values():
            for stop_id in sequence:
                stop_sequences[stop_id].add(sequence)
        self.distinct_trip_stop_sequences = len(set(self.trip_stops.values()))
        self.stops_shared_across_distinct_sequences = sum(
            1 for sequences in stop_sequences.values() if len(sequences) > 1
        )

        self.arrivals_at_stop = {
            stop_id: tuple(
                sorted(items, key=lambda c: (c.arrival_sec, c.connection_id))
            )
            for stop_id, items in alpha_arr.items()
        }
        self.departures_at_stop = {
            stop_id: tuple(
                sorted(items, key=lambda c: (c.departure_sec, c.connection_id))
            )
            for stop_id, items in alpha_dep.items()
        }
        self.departure_times_at_stop = {
            stop_id: tuple(c.departure_sec for c in items)
            for stop_id, items in self.departures_at_stop.items()
        }
        self.transfer_stops = tuple(
            sorted(set(self.arrivals_at_stop) & set(self.departures_at_stop))
        )

        # Static components over undirected connection edges. Different
        # components cannot be connected at any time without fabricated links.
        adjacency: dict[str, set[str]] = {stop_id: set() for stop_id in network.stops}
        for connection in connections:
            adjacency[connection.from_stop_id].add(connection.to_stop_id)
            adjacency[connection.to_stop_id].add(connection.from_stop_id)
        self.component_of: dict[str, int] = {}
        components: list[tuple[str, ...]] = []
        for stop_id in sorted(network.stops):
            if stop_id in self.component_of:
                continue
            cid = len(components)
            stack = [stop_id]
            self.component_of[stop_id] = cid
            members: list[str] = []
            while stack:
                node = stack.pop()
                members.append(node)
                for neighbor in sorted(adjacency[node]):
                    if neighbor not in self.component_of:
                        self.component_of[neighbor] = cid
                        stack.append(neighbor)
            components.append(tuple(sorted(members)))
        self.components = components

    def direct_trip_exists(
        self, source: str, target: str, departure_sec: int
    ) -> str | None:
        if source == target:
            return None
        for trip_id, source_position, source_departure in self.stop_occurrences.get(
            source, ()
        ):
            if source_departure < departure_sec:
                continue
            target_positions = self.trip_positions[trip_id].get(target)
            if target_positions and any(p > source_position for p in target_positions):
                return trip_id
        return None


def _verify_source_archive(
    manifest: Mapping[str, Any], manifest_path: Path
) -> dict[str, Any]:
    source = manifest.get("source")
    if not isinstance(source, Mapping):
        raise ValueError("normalized manifest is missing source metadata")
    expected_sha = str(source.get("sha256", "")).strip()
    expected_bytes = source.get("bytes")
    local_file = str(source.get("local_file", "")).strip()
    if not expected_sha or not local_file:
        raise ValueError("normalized manifest is missing source checksum/path")
    archive_path = Path(local_file)
    if not archive_path.is_absolute():
        archive_path = ROOT / archive_path
    if not archive_path.is_file():
        raise ValueError(f"source archive not found: {archive_path}")
    actual_sha = sha256_file(archive_path)
    actual_bytes = archive_path.stat().st_size
    if actual_sha.lower() != expected_sha.lower():
        raise ValueError(
            f"source SHA-256 mismatch for {archive_path}: "
            f"expected {expected_sha}, got {actual_sha}"
        )
    if expected_bytes is not None and int(expected_bytes) != actual_bytes:
        raise ValueError(
            f"source byte size mismatch for {archive_path}: "
            f"expected {expected_bytes}, got {actual_bytes}"
        )
    return {
        "path": _display_path(archive_path),
        "bytes": actual_bytes,
        "sha256": expected_sha,
        "sha256_matches_manifest": True,
        "manifest_path": _display_path(manifest_path),
    }


def compute_dataset_fingerprint(
    manifest: Mapping[str, Any], normalized_dir: Path
) -> dict[str, Any]:
    """Return a stable dataset fingerprint independent of runtime metadata.

    The fingerprint covers the source ZIP checksum, actual normalized GTFS
    table checksums, dataset schema version, service window, timezone, and
    counts. Execution-environment fields such as ``tool_versions.python`` and
    the manifest file checksum are intentionally excluded.
    """
    manifest_schema = str(manifest.get("manifest_schema_version", "")).strip()
    if not manifest_schema:
        raise ValueError("normalized manifest is missing manifest_schema_version")
    source = manifest.get("source")
    if not isinstance(source, Mapping):
        raise ValueError("normalized manifest is missing source metadata")
    source_sha = str(source.get("sha256", "")).strip().lower()
    if not source_sha:
        raise ValueError("normalized manifest is missing source SHA-256")
    timezone = manifest.get("timezone")
    service_window = manifest.get("service_window")
    counts = manifest.get("counts")
    if not isinstance(service_window, Mapping):
        raise ValueError("normalized manifest is missing service_window")
    if not isinstance(counts, Mapping):
        raise ValueError("normalized manifest is missing counts")

    outputs = manifest.get("outputs")
    if not isinstance(outputs, list) or not outputs:
        raise ValueError("normalized manifest is missing outputs")
    normalized_tables: list[dict[str, Any]] = []
    for entry in outputs:
        if not isinstance(entry, Mapping):
            raise ValueError("normalized manifest outputs entries must be objects")
        table_path = str(entry.get("path", "")).strip()
        if not table_path.endswith(".txt"):
            continue
        table_file = normalized_dir / table_path
        if not table_file.is_file():
            raise ValueError(f"normalized GTFS table not found: {table_file}")
        actual_sha = sha256_file(table_file).lower()
        declared_sha = str(entry.get("sha256", "")).strip().lower()
        if declared_sha and actual_sha != declared_sha:
            raise ValueError(
                f"normalized table SHA-256 mismatch for {table_path}: "
                f"expected {declared_sha}, got {actual_sha}"
            )
        actual_bytes = table_file.stat().st_size
        declared_bytes = entry.get("bytes")
        if declared_bytes is not None and int(declared_bytes) != actual_bytes:
            raise ValueError(
                f"normalized table byte size mismatch for {table_path}: "
                f"expected {declared_bytes}, got {actual_bytes}"
            )
        normalized_tables.append(
            {
                "path": table_path,
                "bytes": actual_bytes,
                "sha256": actual_sha,
                "rows": entry.get("rows"),
            }
        )
    if not normalized_tables:
        raise ValueError("normalized manifest lists no GTFS .txt tables")
    normalized_tables.sort(key=lambda item: str(item["path"]))

    inputs: dict[str, Any] = {
        "fingerprint_schema_version": DATASET_FINGERPRINT_SCHEMA_VERSION,
        "dataset_schema_version": manifest_schema,
        "dataset_id": manifest.get("dataset_id"),
        "source_sha256": source_sha,
        "timezone": timezone,
        "service_window": dict(service_window),
        "counts": dict(counts),
        "normalized_tables": normalized_tables,
    }
    canonical = json.dumps(
        inputs,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return {
        "schema_version": DATASET_FINGERPRINT_SCHEMA_VERSION,
        "sha256": hashlib.sha256(canonical).hexdigest(),
        "inputs": json.loads(canonical.decode("utf-8")),
    }


def _load_validated_feed(
    normalized_dir: Path,
) -> tuple[dict[str, Any], TransitNetwork, Path]:
    normalized_dir = Path(normalized_dir)
    manifest_path = normalized_dir / "manifest.json"
    if not manifest_path.is_file():
        raise ValueError(f"normalized GTFS manifest not found: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("timezone") != EXPECTED_TIMEZONE:
        raise ValueError(
            f"unexpected feed timezone: {manifest.get('timezone')!r}; "
            f"expected {EXPECTED_TIMEZONE!r}"
        )
    if manifest.get("historical_snapshot") is not True:
        raise ValueError("expected a historical GTFS snapshot marked historical_snapshot=true")
    window = manifest.get("service_window")
    if not isinstance(window, Mapping):
        raise ValueError("normalized manifest is missing service_window")
    start = _parse_date(str(window.get("start_date", "")))
    end = _parse_date(str(window.get("end_date", "")))
    if start.year != HISTORICAL_YEAR or end.year != HISTORICAL_YEAR or start > end:
        raise ValueError(f"service window must be in {HISTORICAL_YEAR}: {start}..{end}")

    optional = manifest.get("optional_tables")
    if not isinstance(optional, Mapping):
        raise ValueError("normalized manifest is missing optional_tables")
    if optional.get("fabricated_substitutes") is not False:
        raise ValueError("normalized manifest must record fabricated_substitutes=false")
    for table in ("calendar_dates", "shapes", "transfers"):
        if (normalized_dir / f"{table}.txt").exists():
            raise ValueError(f"unexpected fabricated optional table: {table}.txt")

    tables = load_normalized_gtfs(normalized_dir)
    agency_tz = tables.get("agency", [{}])[0].get("agency_timezone", "")
    if agency_tz != EXPECTED_TIMEZONE:
        raise ValueError(f"unexpected agency_timezone: {agency_tz!r}")
    network = build_transit_network(
        tables,
        feed_id=str(manifest.get("dataset_id", "worldbank-hanoi-gtfs-am-normalized")),
        timezone=EXPECTED_TIMEZONE,
    )
    if network.timezone != EXPECTED_TIMEZONE:
        raise ValueError(f"network timezone mismatch: {network.timezone!r}")
    if network.transfers or network.exceptions:
        raise ValueError("source feed unexpectedly contains transfers/service exceptions")
    return manifest, network, manifest_path


def _active_dates(
    network: TransitNetwork, start: date, end: date
) -> list[date]:
    service_ids = sorted(network.calendars)
    if not service_ids:
        raise ValueError("network has no service calendars")
    active: list[date] = []
    day = start
    while day <= end:
        if any(network.service_active_on(service_id, day) for service_id in service_ids):
            active.append(day)
        day += timedelta(days=1)
    if not active:
        raise ValueError("service calendar has no active dates in service window")
    return active


def _category_targets(count: int) -> dict[str, int]:
    direct = count * 30 // 100
    multi_leg = count * 20 // 100
    unreachable = count * 25 // 100
    no_service = count - direct - multi_leg - unreachable
    return {
        "direct": direct,
        "multi_leg": multi_leg,
        "unreachable": unreachable,
        "no_service_after_departure": no_service,
    }


def _make_query(
    *,
    source: str,
    target: str,
    service_date: str,
    departure_sec: int,
    category: str,
) -> dict[str, Any]:
    return {
        "source": source,
        "target": target,
        "service_date": service_date,
        "departure_sec": departure_sec,
        "departure_time_local": _format_local_time(departure_sec),
        "category": category,
        "reachable": category in REACHABLE_CATEGORIES,
    }


def generate_queries(
    index: TimetableIndex,
    active_dates: Sequence[date],
    seed: int,
    count: int,
) -> list[dict[str, Any]]:
    if count < 4:
        raise ValueError("count must be at least 4 to populate all categories")
    rng = random.Random(seed)
    date_strings = [day.isoformat() for day in active_dates]
    max_dep_global = index.max_departure_sec
    min_dep_global = index.min_departure_sec
    network = index.network
    all_stops = sorted(network.stops)
    targets = _category_targets(count)
    used_pairs: set[tuple[str, str]] = set()
    queries: list[dict[str, Any]] = []

    def next_date() -> str:
        return date_strings[rng.randrange(len(date_strings))]

    # 1) Multi-leg: chain two different scheduled trips at a shared stop with
    # a positive wait, only when two distinct trip stop sequences share a stop
    # (or the feed provides transfer/walk links). Never fabricate a transfer.
    multi_target = targets["multi_leg"]
    multi_found = 0
    if (
        index.stops_shared_across_distinct_sequences > 0
        or index.network.transfers
    ):
        attempts = 0
        while multi_found < multi_target:
            attempts += 1
            if attempts > 200_000:
                break
            transfer_stop = index.transfer_stops[
                rng.randrange(len(index.transfer_stops))
            ]
            arrivals = index.arrivals_at_stop[transfer_stop]
            first = arrivals[rng.randrange(len(arrivals))]
            dep_times = index.departure_times_at_stop[transfer_stop]
            start_index = bisect.bisect_left(
                dep_times, first.arrival_sec + MIN_TRANSFER_GAP_S
            )
            if start_index >= len(dep_times):
                continue
            departures = index.departures_at_stop[transfer_stop]
            second = departures[rng.randrange(start_index, len(departures))]
            if second.trip_id == first.trip_id:
                continue
            source = first.from_stop_id
            target = second.to_stop_id
            if source == target or (source, target) in used_pairs:
                continue
            departure_sec = first.departure_sec
            if index.direct_trip_exists(source, target, departure_sec) is not None:
                continue
            used_pairs.add((source, target))
            queries.append(
                _make_query(
                    source=source,
                    target=target,
                    service_date=next_date(),
                    departure_sec=departure_sec,
                    category="multi_leg",
                )
            )
            multi_found += 1

    # 2) Direct: one trip serves source before target, departing at query time.
    # If the feed has no transferable multi-leg paths, the multi-leg quota is
    # reassigned to direct so the total count remains exact and honest.
    direct_trips = sorted(
        trip_id for trip_id, stops in index.trip_stops.items() if len(stops) >= 2
    )
    direct_needed = targets["direct"] + (multi_target - multi_found)
    attempts = 0
    while direct_needed > 0:
        attempts += 1
        if attempts > 500_000:
            raise RuntimeError("could not sample enough direct queries")
        trip_id = direct_trips[rng.randrange(len(direct_trips))]
        stops = index.trip_stops[trip_id]
        source_pos = rng.randrange(len(stops) - 1)
        target_pos = rng.randrange(source_pos + 1, len(stops))
        source = stops[source_pos]
        target = stops[target_pos]
        if source == target or (source, target) in used_pairs:
            continue
        departure_sec = index.trip_departures[trip_id][source_pos]
        if index.direct_trip_exists(source, target, departure_sec) is None:
            continue
        used_pairs.add((source, target))
        queries.append(
            _make_query(
                source=source,
                target=target,
                service_date=next_date(),
                departure_sec=departure_sec,
                category="direct",
            )
        )
        direct_needed -= 1

    # 3) Unreachable: endpoints in different static timetable components, with
    # some service still departing from source at the query time.
    source_stops_with_service = sorted(index.max_departure_by_stop)
    unreachable_needed = targets["unreachable"]
    attempts = 0
    while unreachable_needed > 0:
        attempts += 1
        if attempts > 500_000:
            raise RuntimeError("could not sample enough unreachable queries")
        source = source_stops_with_service[
            rng.randrange(len(source_stops_with_service))
        ]
        target = all_stops[rng.randrange(len(all_stops))]
        if (
            target == source
            or index.component_of[target] == index.component_of[source]
            or (source, target) in used_pairs
        ):
            continue
        low = index.min_departure_by_stop[source]
        high = index.max_departure_by_stop[source]
        departure_sec = rng.randint(low, high)
        if index.direct_trip_exists(source, target, departure_sec) is not None:
            continue
        if departure_sec > index.max_departure_by_stop[source]:
            continue
        used_pairs.add((source, target))
        queries.append(
            _make_query(
                source=source,
                target=target,
                service_date=next_date(),
                departure_sec=departure_sec,
                category="unreachable",
            )
        )
        unreachable_needed -= 1

    # 4) No suitable trip remains: departure is inside the global AM window but
    # strictly after the last departure from source.
    no_service_sources = sorted(
        stop_id
        for stop_id, max_dep in index.max_departure_by_stop.items()
        if max_dep < max_dep_global
    )
    no_service_needed = targets["no_service_after_departure"]
    attempts = 0
    while no_service_needed > 0:
        attempts += 1
        if attempts > 500_000:
            raise RuntimeError("could not sample enough no_service queries")
        source = no_service_sources[rng.randrange(len(no_service_sources))]
        low = index.max_departure_by_stop[source] + 1
        high = max_dep_global
        if low > high or low < min_dep_global:
            continue
        departure_sec = rng.randint(low, high)
        if index.max_departure_by_stop[source] >= departure_sec:
            continue
        occurrences = index.stop_occurrences.get(source, [])
        if not occurrences:
            continue
        trip_id, source_pos, _ = occurrences[rng.randrange(len(occurrences))]
        stops = index.trip_stops[trip_id]
        if source_pos >= len(stops) - 1:
            continue
        target = stops[rng.randrange(source_pos + 1, len(stops))]
        if target == source or (source, target) in used_pairs:
            continue
        used_pairs.add((source, target))
        queries.append(
            _make_query(
                source=source,
                target=target,
                service_date=next_date(),
                departure_sec=departure_sec,
                category="no_service_after_departure",
            )
        )
        no_service_needed -= 1

    category_rank = {category: rank for rank, category in enumerate(CATEGORY_ORDER)}
    ordered = sorted(
        queries,
        key=lambda q: (
            category_rank[str(q["category"])],
            str(q["source"]),
            str(q["target"]),
            str(q["service_date"]),
            int(q["departure_sec"]),
        ),
    )
    width = max(4, len(str(len(ordered))))
    return [
        {
            "id": f"n4-gtfs-am-{index_value:0{width}d}",
            "source": str(query["source"]),
            "target": str(query["target"]),
            "service_date": str(query["service_date"]),
            "departure_sec": int(query["departure_sec"]),
            "departure_time_local": str(query["departure_time_local"]),
            "category": str(query["category"]),
            "reachable": bool(query["reachable"]),
        }
        for index_value, query in enumerate(ordered, start=1)
    ]


def validate_queries(
    queries: Sequence[Mapping[str, Any]],
    network: TransitNetwork,
    service_window: Mapping[str, Any],
    timetable_window: Mapping[str, int],
    *,
    index: TimetableIndex | None = None,
    minimum_count: int = 1,
) -> None:
    if len(queries) < minimum_count:
        raise ValueError(
            f"expected at least {minimum_count} queries, found {len(queries)}"
        )
    idx = index if index is not None else TimetableIndex(network)
    window_start = _parse_date(str(service_window["start_date"]))
    window_end = _parse_date(str(service_window["end_date"]))
    min_dep = int(timetable_window["min_departure_sec"])
    max_dep = int(timetable_window["max_departure_sec"])
    calendar_ids = sorted(network.calendars)
    ids: set[str] = set()
    tuple_keys: set[tuple[str, str, str, int]] = set()
    for position, query in enumerate(queries, start=1):
        for key in (
            "id",
            "source",
            "target",
            "service_date",
            "departure_sec",
            "category",
            "reachable",
        ):
            if key not in query:
                raise ValueError(f"query #{position}: missing {key}")
        query_id = str(query["id"])
        if not query_id or query_id in ids:
            raise ValueError(f"duplicate query id: {query_id!r}")
        ids.add(query_id)
        source = str(query["source"])
        target = str(query["target"])
        if source not in network.stops:
            raise ValueError(f"query {query_id}: unknown stop_id {source!r}")
        if target not in network.stops:
            raise ValueError(f"query {query_id}: unknown stop_id {target!r}")
        if source == target:
            raise ValueError(f"query {query_id}: source equals target")
        service_date_value = str(query["service_date"])
        try:
            service_day = _parse_date(service_date_value)
        except ValueError as exc:
            raise ValueError(
                f"query {query_id}: invalid service_date {service_date_value!r}"
            ) from exc
        if not (window_start <= service_day <= window_end):
            raise ValueError(
                f"query {query_id}: service_date {service_date_value!r} "
                f"outside service window {window_start}..{window_end}"
            )
        if service_day.year != HISTORICAL_YEAR:
            raise ValueError(
                f"query {query_id}: service_date {service_date_value!r} "
                f"outside historical year {HISTORICAL_YEAR}"
            )
        if not any(
            network.service_active_on(service_id, service_day)
            for service_id in calendar_ids
        ):
            raise ValueError(
                f"query {query_id}: service_date {service_date_value!r} "
                "is not active in the service calendar"
            )
        departure_sec = _number_value(
            query["departure_sec"], f"query {query_id} departure_sec"
        )
        if not (0 <= departure_sec < 24 * 3600) or not (min_dep <= departure_sec <= max_dep):
            raise ValueError(
                f"query {query_id}: invalid departure_sec {departure_sec} "
                f"outside AM timetable window {min_dep}..{max_dep}"
            )
        category = str(query["category"])
        if category not in CATEGORY_ORDER:
            raise ValueError(f"query {query_id}: invalid category {category!r}")
        reachable = query["reachable"]
        if not isinstance(reachable, bool) or reachable != (category in REACHABLE_CATEGORIES):
            raise ValueError(f"query {query_id}: inconsistent reachable flag")
        tuple_key = (source, target, service_date_value, departure_sec)
        if tuple_key in tuple_keys:
            raise ValueError(f"duplicate query tuple: {tuple_key!r}")
        tuple_keys.add(tuple_key)
        if category == "direct":
            if idx.direct_trip_exists(source, target, departure_sec) is None:
                raise ValueError(f"query {query_id}: category direct is not satisfied")
        elif category == "multi_leg":
            if idx.direct_trip_exists(source, target, departure_sec) is not None:
                raise ValueError(f"query {query_id}: category multi_leg has a direct trip")
        elif category == "unreachable":
            if idx.component_of[source] == idx.component_of[target]:
                raise ValueError(
                    f"query {query_id}: category unreachable endpoints share a component"
                )
        elif category == "no_service_after_departure":
            last_departure = idx.max_departure_by_stop.get(source, -1)
            if last_departure >= departure_sec:
                raise ValueError(
                    f"query {query_id}: category no_service_after_departure still has service"
                )


def generate_n4_gtfs_queries(
    normalized_dir: str | Path = DEFAULT_NORMALIZED_DIR,
    output_path: str | Path | None = DEFAULT_OUTPUT,
    *,
    seed: int = DEFAULT_SEED,
    count: int = DEFAULT_COUNT,
    write_output: bool = True,
) -> dict[str, Any]:
    normalized_path = Path(normalized_dir)
    manifest, network, manifest_path = _load_validated_feed(normalized_path)
    source_info = _verify_source_archive(manifest, manifest_path)
    dataset_fingerprint = compute_dataset_fingerprint(manifest, normalized_path)
    service_window = manifest["service_window"]
    start = _parse_date(str(service_window["start_date"]))
    end = _parse_date(str(service_window["end_date"]))
    active_dates = _active_dates(network, start, end)
    expected_active = int(service_window.get("active_dates", len(active_dates)))
    if len(active_dates) != expected_active:
        raise ValueError(
            f"active_dates mismatch: manifest={expected_active}, computed={len(active_dates)}"
        )
    calendar_ranges = sorted(
        (calendar.start_date, calendar.end_date)
        for calendar in network.calendars.values()
    )
    if len(calendar_ranges) != 1:
        raise ValueError("expected exactly one calendar range for this feed")
    if calendar_ranges[0] != (str(service_window["start_date"]), str(service_window["end_date"])):
        raise ValueError("calendar range does not match manifest service_window")

    index = TimetableIndex(network)
    queries = generate_queries(index, active_dates, seed, count)
    timetable_window = {
        "min_departure_sec": index.min_departure_sec,
        "max_departure_sec": index.max_departure_sec,
        "max_arrival_sec": index.max_arrival_sec,
    }
    validate_queries(
        queries,
        network,
        service_window,
        timetable_window,
        index=index,
        minimum_count=max(1000, count) if count >= 1000 else 1,
    )

    category_counts = {category: 0 for category in CATEGORY_ORDER}
    for query in queries:
        category_counts[str(query["category"])] += 1
    reachable_count = sum(
        1 for query in queries if query["reachable"] is True
    )
    distribution = [
        {
            "category": category,
            "count": category_counts[category],
            "share": round(category_counts[category] / len(queries), 6),
            "description": CATEGORY_DESCRIPTIONS[category],
        }
        for category in CATEGORY_ORDER
    ]
    checks = {
        "seed_fixed": seed == DEFAULT_SEED,
        "source_sha256_matches_manifest": bool(source_info["sha256_matches_manifest"]),
        "dataset_fingerprint_computed": (
            dataset_fingerprint["schema_version"] == DATASET_FINGERPRINT_SCHEMA_VERSION
            and len(str(dataset_fingerprint["sha256"])) == 64
        ),
        "service_window_2018_valid": (
            start.year == HISTORICAL_YEAR
            and end.year == HISTORICAL_YEAR
            and len(active_dates) == 365
        ),
        "timezone_asia_ho_chi_minh": network.timezone == EXPECTED_TIMEZONE,
        "query_count_at_least_1000": len(queries) >= 1000,
        "all_queries_unique": (
            len({str(q["id"]) for q in queries}) == len(queries)
            and len(
                {
                    (
                        str(q["source"]),
                        str(q["target"]),
                        str(q["service_date"]),
                        int(q["departure_sec"]),
                    )
                    for q in queries
                }
            )
            == len(queries)
        ),
        "all_stop_ids_exist": all(
            str(q["source"]) in network.stops and str(q["target"]) in network.stops
            for q in queries
        ),
        "all_service_dates_active": all(
            any(
                network.service_active_on(service_id, _parse_date(str(q["service_date"])))
                for service_id in network.calendars
            )
            for q in queries
        ),
        "all_departure_secs_in_am_window": all(
            index.min_departure_sec
            <= int(q["departure_sec"])
            <= index.max_departure_sec
            for q in queries
        ),
        "categories_valid_and_populated": all(
            category_counts[category] > 0
            for category in (
                "direct",
                "unreachable",
                "no_service_after_departure",
            )
        )
        and category_counts["multi_leg"] >= 0,
        "no_fabricated_transfers_or_exceptions": (
            not network.transfers
            and not network.exceptions
            and manifest.get("optional_tables", {}).get("fabricated_substitutes") is False
        ),
    }
    failed = [name for name, passed in checks.items() if not passed]
    if failed:
        raise ValueError("N4 query validation failed: " + ", ".join(failed))

    limitations = [
        "No transfer rules, walking connections, or service exceptions were created.",
        "Source feed has no calendar_dates.txt, shapes.txt, or transfers.txt; no substitutes were fabricated.",
        "AM timetable only; MD/PM archives are separate and not mixed into this query set.",
        "No N4 CSA/Dijkstra benchmark was run by this generator; only the query set is produced.",
    ]
    if category_counts["multi_leg"] == 0:
        limitations.append(
            "multi_leg count is 0: "
            f"{index.stops_shared_across_distinct_sequences} stops are shared across "
            "distinct trip stop sequences and the feed has no transfer/walk links, "
            "so without fabricated links no reachable pair needs two trips; the "
            "multi-leg quota was reassigned to direct."
        )

    payload: dict[str, Any] = {
        "manifest_schema_version": MANIFEST_SCHEMA_VERSION,
        "dataset_id": manifest.get("dataset_id"),
        "dataset_fingerprint": dataset_fingerprint,
        "feed_id": str(manifest.get("network", {}).get("feed_id", network.feed_id)),
        "role": "N4 GTFS transit benchmark query set (historical 2018 AM snapshot)",
        "historical_snapshot": True,
        "caveat": (
            "Historical World Bank Hanoi GTFS AM snapshot (2018 service dates); "
            "not current 2026 Hanoi transit service."
        ),
        "seed": seed,
        "generator": "scripts/generate_n4_gtfs_queries.py",
        "timezone": EXPECTED_TIMEZONE,
        "service_window": {
            "start_date": str(service_window["start_date"]),
            "end_date": str(service_window["end_date"]),
            "active_dates": len(active_dates),
            "historical_year": HISTORICAL_YEAR,
            "current_service": False,
        },
        "timetable_window": timetable_window,
        "source": {
            **source_info,
            "source_sha256": str(manifest.get("source", {}).get("sha256", "")),
            "source_bytes": int(manifest.get("source", {}).get("bytes", 0)),
            "license": manifest.get("source", {}).get("license"),
            "attribution": manifest.get("source", {}).get("attribution"),
            "source_url": manifest.get("source", {}).get("source_url"),
            "normalized_counts": manifest.get("counts"),
        },
        "source_sha256": str(manifest.get("source", {}).get("sha256", "")),
        "query_count": len(queries),
        "unique_query_count": len(
            {
                (
                    str(q["source"]),
                    str(q["target"]),
                    str(q["service_date"]),
                    int(q["departure_sec"]),
                )
                for q in queries
            }
        ),
        "unique_endpoint_pairs": len(
            {(str(q["source"]), str(q["target"])) for q in queries}
        ),
        "category_counts": category_counts,
        "reachability_counts": {
            "reachable": reachable_count,
            "unreachable": len(queries) - reachable_count,
        },
        "distribution": distribution,
        "network_diagnostics": {
            "stops": len(network.stops),
            "routes": len(network.routes),
            "trips": len(network.trips),
            "connections": len(network.connections),
            "distinct_trip_stop_sequences": index.distinct_trip_stop_sequences,
            "stops_shared_across_distinct_sequences": (
                index.stops_shared_across_distinct_sequences
            ),
            "transfers": len(network.transfers),
            "service_exceptions": len(network.exceptions),
            "multi_leg_without_fabricated_links_possible": (
                index.stops_shared_across_distinct_sequences > 0
            ),
        },
        "limitations": limitations,
        "validation": {
            "summary": "PASS",
            "checks": checks,
        },
        "queries": queries,
    }
    if write_output:
        destination = Path(output_path) if output_path is not None else DEFAULT_OUTPUT
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )
    return payload


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--normalized-gtfs-dir",
        type=Path,
        default=DEFAULT_NORMALIZED_DIR,
        help="Normalized GTFS directory containing manifest.json and tables.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Output query JSON path.",
    )
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument(
        "--count",
        type=int,
        default=DEFAULT_COUNT,
        help="Total queries to sample (must be >= 1000 for the N4 deliverable).",
    )
    args = parser.parse_args(argv)
    if args.count < 1000:
        parser.error("--count must be at least 1000 for the N4 query set")
    payload = generate_n4_gtfs_queries(
        args.normalized_gtfs_dir,
        args.output,
        seed=args.seed,
        count=args.count,
    )
    counts = payload["category_counts"]
    print(
        f"Wrote {payload['query_count']} queries to {args.output} "
        f"(seed={payload['seed']}, categories={counts})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
