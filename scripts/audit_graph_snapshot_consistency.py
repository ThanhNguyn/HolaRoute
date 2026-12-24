#!/usr/bin/env python3
"""Deterministic provenance/consistency audit for HolaRoute graph and GIS snapshots.

This tool only reads manifests and derived artifacts. It never rebuilds the graph,
map layers, inventory, access decisions, or raw source files.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

PASS = "PASS"
FAIL = "FAIL"
WARN = "WARN"
NOT_CHECKED = "NOT_CHECKED"
MODE_ORDER = ("foot", "motorcycle", "motorcar")
DIRECTION_ORDER = ("forward", "backward")
VALID_DECISIONS = {"allowed", "prohibited", "conditional", "unknown"}

EXPECTED_INVENTORY_WAYS = 899
EXPECTED_VALID_UNIQUE_WAYS = 923
EXPECTED_VALID_FEATURES = 944
EXPECTED_BUFFER_ONLY_WAYS = 24
EXPECTED_DROPPED_NONCURRENT = 16
EXPECTED_GRAPH_CURRENT_WAYS = 883
EXPECTED_SPLIT_WAYS = 17
EXPECTED_MULTIZONE_WAYS = 9
EXPECTED_ACCESS_ROWS = 5394
EXPECTED_MAP_JOINED_FEATURES = 917
EXPECTED_MAP_NO_DECISION_FEATURES = 27
EXPECTED_GRAPH_SNAPSHOT_ID = "osm-hoa-lac-2026-12-13"

DEFAULTS = {
    "boundary": "data/boundary/hoa-lac-study-area.geojson",
    "inventory": "data/derived/roads-inventory.csv",
    "access_decisions": "data/derived/access-decisions.csv",
    "barriers_inventory": "data/derived/barriers-inventory.csv",
    "valid_geojson": "data/processed/hoa-lac-valid.geojson",
    "roads_geojson": "data/derived/map-layers/roads.geojson",
    "barriers_geojson": "data/derived/map-layers/barriers.geojson",
    "graph_manifest": "data/processed/graphs/manifest.json",
    "snapshot_manifest": "data/manifests/osm-hoa-lac-snapshot.json",
    "bbox_manifest": "data/manifests/osm-hoa-lac-bbox-extract.json",
    "kml_manifest": "data/manifests/vnu-campus-map-kml.json",
    "map_manifest": "data/derived/map-layers/manifest.json",
    "output_json": "data/derived/snapshot-audit/graph-gis-consistency.json",
    "output_md": "docs/reports/graph-snapshot-consistency-check.md",
}

MANIFEST_PATH_RULES = (
    ("snapshot_manifest", "bbox_or_boundary_id.study_boundary", "data/boundary/hoa-lac-study-area.geojson"),
    ("snapshot_manifest", "local_file", "data/raw/osm-hoa-lac-osm-api-map.xml"),
    ("kml_manifest", "boundary_extract.output", "data/boundary/hoa-lac-study-area.geojson"),
    ("kml_manifest", "local_file", "data/raw/vnu-green-smart-campus-map.kml"),
    ("bbox_manifest", "input.local_file", "data/raw/vietnam-261214.osm.pbf"),
    ("bbox_manifest", "output.local_file", "data/processed/osm/hoa-lac-bbox-extract.osm.pbf"),
    ("graph_manifest", "source.inventory_file", "data/derived/roads-inventory.csv"),
    ("map_manifest", "sources.valid_geojson.path", "data/processed/hoa-lac-valid.geojson"),
    ("map_manifest", "sources.access_decisions_csv.path", "data/derived/access-decisions.csv"),
    ("map_manifest", "sources.roads_inventory_csv.path", "data/derived/roads-inventory.csv"),
    ("map_manifest", "sources.barriers_inventory_csv.path", "data/derived/barriers-inventory.csv"),
    ("map_manifest", "outputs.roads.path", "roads.geojson"),
    ("map_manifest", "outputs.barriers.path", "barriers.geojson"),
)
RAW_PATHS = {
    "data/raw/osm-hoa-lac-osm-api-map.xml",
    "data/raw/vnu-green-smart-campus-map.kml",
    "data/raw/vietnam-261214.osm.pbf",
    "data/processed/osm/hoa-lac-bbox-extract.osm.pbf",
}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize_way_id(raw: Any) -> str:
    value = str(raw).strip()
    if value.startswith("way/"):
        value = value[4:]
    elif value.startswith("osm:way/"):
        value = value[len("osm:way/") :]
    return value


def access_slot(
    access: Any, mode: str, direction: str
) -> tuple[dict[str, Any] | None, str | None]:
    """Safely fetch access[mode][direction], returning a structural error instead of raising."""
    if not isinstance(access, dict):
        return None, f"access has type {type(access).__name__}, expected object"
    mode_value = access.get(mode)
    if not isinstance(mode_value, dict):
        return (
            None,
            f"access[{mode!r}] has type {type(mode_value).__name__}, expected object",
        )
    slot = mode_value.get(direction)
    if not isinstance(slot, dict):
        return (
            None,
            f"access[{mode!r}][{direction!r}] has type {type(slot).__name__}, expected object",
        )
    return slot, None


def part_sort_key(item: dict[str, Any]) -> tuple[str, int, int, str]:
    part = item.get("part_id")
    if isinstance(part, int) and not isinstance(part, bool):
        return (str(item.get("zone", "")), 0, part, "")
    return (str(item.get("zone", "")), 1, 0, str(part))


def sorted_ids(ids: set[str] | list[str]) -> list[str]:
    def key(value: str) -> tuple[int, int | str]:
        return (0, int(value)) if value.isdigit() else (1, value)

    return sorted(ids, key=key)


def get_nested(data: Any, dotted: str) -> Any:
    current = data
    for part in dotted.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def check(
    check_id: str,
    category: str,
    status: str,
    message: str,
    details: dict[str, Any] | None = None,
    important: bool = True,
) -> dict[str, Any]:
    return {
        "id": check_id,
        "category": category,
        "status": status,
        "important": important,
        "message": message,
        "details": details or {},
    }


def load_json(path: Path) -> tuple[Any | None, str | None]:
    if not path.is_file():
        return None, f"missing file: {path.as_posix()}"
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except (OSError, json.JSONDecodeError) as error:
        return None, f"cannot read JSON {path.as_posix()}: {error}"


def load_csv(path: Path) -> tuple[list[dict[str, str]] | None, list[str] | None, str | None]:
    if not path.is_file():
        return None, None, f"missing file: {path.as_posix()}"
    try:
        with path.open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            return list(reader), list(reader.fieldnames or []), None
    except OSError as error:
        return None, None, f"cannot read CSV {path.as_posix()}: {error}"


def checksum_check(
    check_id: str,
    category: str,
    path: Path,
    expected: Any,
    description: str,
) -> dict[str, Any]:
    details = {
        "file": path.as_posix(),
        "expected_sha256": expected.lower() if isinstance(expected, str) else expected,
    }
    if not isinstance(expected, str) or not expected:
        return check(check_id, category, FAIL, f"{description}: manifest checksum missing", details)
    if not path.is_file():
        return check(check_id, category, FAIL, f"{description}: source file missing: {path.as_posix()}", details)
    actual = sha256_file(path)
    details["actual_sha256"] = actual
    if actual != expected.lower():
        return check(
            check_id,
            category,
            FAIL,
            f"{description}: SHA-256 mismatch (expected {expected.lower()}, got {actual})",
            details,
        )
    return check(check_id, category, PASS, f"{description}: SHA-256 matches manifest", details)


def run_audit(paths: dict[str, Path], base_dir: Path) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    graph_manifest, graph_err = load_json(paths["graph_manifest"])
    snapshot_manifest, snapshot_err = load_json(paths["snapshot_manifest"])
    bbox_manifest, bbox_err = load_json(paths["bbox_manifest"])
    kml_manifest, kml_err = load_json(paths["kml_manifest"])
    map_manifest, map_err = load_json(paths["map_manifest"])

    manifests = {
        "graph_manifest": (graph_manifest, graph_err),
        "snapshot_manifest": (snapshot_manifest, snapshot_err),
        "bbox_manifest": (bbox_manifest, bbox_err),
        "kml_manifest": (kml_manifest, kml_err),
        "map_manifest": (map_manifest, map_err),
    }

    # 0. Required non-raw inputs exist.
    required = {
        "boundary": paths["boundary"],
        "inventory": paths["inventory"],
        "access_decisions": paths["access_decisions"],
        "barriers_inventory": paths["barriers_inventory"],
        "valid_geojson": paths["valid_geojson"],
        "roads_geojson": paths["roads_geojson"],
        "barriers_geojson": paths["barriers_geojson"],
        **{key: paths[key] for key in manifests},
    }
    missing_required = {key: path.as_posix() for key, path in sorted(required.items()) if not path.is_file()}
    checks.append(
        check(
            "required_inputs_present",
            "provenance",
            FAIL if missing_required else PASS,
            "Thiếu file đầu vào bắt buộc: " + ", ".join(sorted(missing_required))
            if missing_required
            else "Đủ file đầu vào bắt buộc (không tính raw gitignored)",
            {"missing": missing_required},
        )
    )

    # 1. Manifest reference paths.
    path_errors: list[str] = []
    for manifest_name, dotted, expected_path in MANIFEST_PATH_RULES:
        manifest, err = manifests[manifest_name]
        if manifest is None:
            path_errors.append(f"{manifest_name}: {err}")
            continue
        recorded = get_nested(manifest, dotted)
        if recorded != expected_path:
            path_errors.append(
                f"{manifest_name}.{dotted}: expected {expected_path!r}, found {recorded!r}"
            )
            continue
        if expected_path in RAW_PATHS:
            continue
        if manifest_name == "map_manifest" and dotted.startswith("outputs."):
            resolved = paths["map_manifest"].parent / expected_path
        else:
            resolved = base_dir / expected_path
        if not resolved.is_file():
            path_errors.append(f"{manifest_name}.{dotted}: referenced file missing: {resolved.as_posix()}")
    # Snapshot derived inventory path.
    if snapshot_manifest is not None:
        artifacts = snapshot_manifest.get("derived_artifacts") or []
        inv_entries = [
            item for item in artifacts if isinstance(item, dict) and str(item.get("file", "")).endswith("roads-inventory.csv")
        ]
        if not inv_entries or inv_entries[0].get("file") != DEFAULTS["inventory"]:
            path_errors.append("snapshot_manifest.derived_artifacts: roads-inventory.csv path mismatch or missing")
    checks.append(
        check(
            "manifest_reference_paths",
            "provenance",
            FAIL if path_errors else PASS,
            "Manifest tham chiếu sai đường dẫn/thiếu file: " + "; ".join(path_errors)
            if path_errors
            else "Các đường dẫn trong manifest khớp convention và tồn tại",
            {"errors": path_errors},
        )
    )

    # 2. Checksums and provenance.
    boundary_expected_snapshot = get_nested(snapshot_manifest or {}, "bbox_or_boundary_id.boundary_sha256")
    boundary_expected_kml = get_nested(kml_manifest or {}, "boundary_extract.output_sha256")
    checks.append(
        checksum_check(
            "boundary_sha_snapshot_manifest",
            "checksum",
            paths["boundary"],
            boundary_expected_snapshot,
            "Boundary core vs osm-hoa-lac-snapshot.json",
        )
    )
    checks.append(
        checksum_check(
            "boundary_sha_kml_manifest",
            "checksum",
            paths["boundary"],
            boundary_expected_kml,
            "Boundary core vs vnu-campus-map-kml.json",
        )
    )

    inventory_expected_snapshot = None
    if snapshot_manifest is not None:
        for item in snapshot_manifest.get("derived_artifacts") or []:
            if isinstance(item, dict) and str(item.get("file", "")).endswith("roads-inventory.csv"):
                inventory_expected_snapshot = item.get("sha256")
                break
    checks.append(
        checksum_check(
            "inventory_sha_snapshot_manifest",
            "checksum",
            paths["inventory"],
            inventory_expected_snapshot,
            "Inventory vs osm-hoa-lac-snapshot.json",
        )
    )
    checks.append(
        checksum_check(
            "inventory_sha_graph_manifest",
            "checksum",
            paths["inventory"],
            get_nested(graph_manifest or {}, "source.inventory_sha256"),
            "Inventory vs graph manifest",
        )
    )
    checks.append(
        checksum_check(
            "inventory_sha_map_manifest",
            "checksum",
            paths["inventory"],
            get_nested(map_manifest or {}, "sources.roads_inventory_csv.sha256"),
            "Inventory vs map-layer manifest",
        )
    )
    checks.append(
        checksum_check(
            "valid_sha_map_manifest",
            "checksum",
            paths["valid_geojson"],
            get_nested(map_manifest or {}, "sources.valid_geojson.sha256"),
            "valid.geojson vs map-layer manifest",
        )
    )
    checks.append(
        checksum_check(
            "access_sha_map_manifest",
            "checksum",
            paths["access_decisions"],
            get_nested(map_manifest or {}, "sources.access_decisions_csv.sha256"),
            "access-decisions.csv vs map-layer manifest",
        )
    )
    checks.append(
        checksum_check(
            "barriers_inventory_sha_map_manifest",
            "checksum",
            paths["barriers_inventory"],
            get_nested(map_manifest or {}, "sources.barriers_inventory_csv.sha256"),
            "barriers-inventory.csv vs map-layer manifest",
        )
    )
    checks.append(
        checksum_check(
            "roads_output_sha_map_manifest",
            "checksum",
            paths["roads_geojson"],
            get_nested(map_manifest or {}, "outputs.roads.sha256"),
            "roads.geojson output vs map-layer manifest",
        )
    )
    checks.append(
        checksum_check(
            "barriers_output_sha_map_manifest",
            "checksum",
            paths["barriers_geojson"],
            get_nested(map_manifest or {}, "outputs.barriers.sha256"),
            "barriers.geojson output vs map-layer manifest",
        )
    )

    valid_data, valid_err = load_json(paths["valid_geojson"])
    roads_data, roads_err = load_json(paths["roads_geojson"])
    barriers_data, barriers_err = load_json(paths["barriers_geojson"])
    inventory_rows, inventory_fields, inventory_err = load_csv(paths["inventory"])
    access_rows, access_fields, access_err = load_csv(paths["access_decisions"])

    def feature_list(data: Any, err: str | None, label: str) -> tuple[list[dict[str, Any]] | None, str | None]:
        if err:
            return None, err
        if not isinstance(data, dict) or not isinstance(data.get("features"), list):
            return None, f"{label}: invalid FeatureCollection"
        return data["features"], None

    valid_features, valid_f_err = feature_list(valid_data, valid_err, "valid.geojson")
    roads_features, roads_f_err = feature_list(roads_data, roads_err, "roads.geojson")
    barriers_features, barriers_f_err = feature_list(barriers_data, barriers_err, "barriers.geojson")

    def feature_count_check(
        check_id: str,
        manifest_key: str,
        features: list[dict[str, Any]] | None,
        load_error: str | None,
        description: str,
    ) -> dict[str, Any]:
        expected_count = get_nested(map_manifest or {}, f"outputs.{manifest_key}.feature_count")
        extra_count = get_nested(map_manifest or {}, f"{manifest_key}.feature_count")
        if load_error:
            return check(check_id, "checksum", FAIL, f"{description}: {load_error}", {})
        actual = len(features or [])
        details = {"expected_feature_count": expected_count, "actual_feature_count": actual}
        if extra_count is not None:
            details["manifest_section_feature_count"] = extra_count
        errors = []
        if expected_count != actual:
            errors.append(f"outputs.{manifest_key}.feature_count={expected_count} != {actual}")
        if extra_count is not None and extra_count != actual:
            errors.append(f"{manifest_key}.feature_count={extra_count} != {actual}")
        status = FAIL if errors else PASS
        return check(
            check_id,
            "checksum",
            status,
            f"{description}: feature count mismatch: {'; '.join(errors)}"
            if errors
            else f"{description}: feature count matches manifest ({actual})",
            details,
        )

    checks.append(
        feature_count_check(
            "roads_output_feature_count",
            "roads",
            roads_features,
            roads_f_err,
            "roads.geojson",
        )
    )
    checks.append(
        feature_count_check(
            "barriers_output_feature_count",
            "barriers",
            barriers_features,
            barriers_f_err,
            "barriers.geojson",
        )
    )

    # 3. IDs and scope.
    inventory_ids: set[str] = set()
    inventory_duplicates: list[str] = []
    inventory_by_id: dict[str, dict[str, str]] = {}
    if inventory_rows is not None:
        for row in inventory_rows:
            way_id = normalize_way_id(row.get("osm_way_id", ""))
            if way_id in inventory_by_id:
                inventory_duplicates.append(way_id)
            else:
                inventory_by_id[way_id] = row
            inventory_ids.add(way_id)

    inventory_ok = (
        inventory_rows is not None
        and len(inventory_rows) == EXPECTED_INVENTORY_WAYS
        and len(inventory_ids) == EXPECTED_INVENTORY_WAYS
        and not inventory_duplicates
    )
    inv_details = {
        "rows": len(inventory_rows or []),
        "unique_ways": len(inventory_ids),
        "duplicates": sorted_ids(inventory_duplicates),
        "expected_rows": EXPECTED_INVENTORY_WAYS,
        "expected_unique_ways": EXPECTED_INVENTORY_WAYS,
    }
    if inventory_err:
        inv_msg = f"Inventory không đọc được: {inventory_err}"
    elif inventory_ok:
        inv_msg = "Inventory có 899 way duy nhất, không trùng"
    else:
        inv_msg = (
            f"Inventory lệch kỳ vọng: rows={len(inventory_rows or [])}, "
            f"unique={len(inventory_ids)}, duplicates={len(inventory_duplicates)}"
        )
    checks.append(
        check(
            "inventory_way_ids",
            "id_scope",
            PASS if inventory_ok else FAIL,
            inv_msg,
            inv_details,
        )
    )

    valid_way_ids: set[str] = set()
    valid_feature_way_ids: list[str] = []
    way_features: dict[str, list[dict[str, Any]]] = {}
    way_zones: dict[str, set[str]] = {}
    zone_feature_counts: Counter[str] = Counter()
    malformed_valid_errors: list[str] = []
    invalid_feature_ids: list[str] = []
    if valid_features is not None:
        for feature in valid_features:
            props = feature.get("properties") if isinstance(feature, dict) else None
            if not isinstance(props, dict):
                invalid_feature_ids.append("<missing-properties>")
                continue
            raw_id = str(props.get("osm_id", ""))
            way_id = normalize_way_id(raw_id)
            if not raw_id.startswith("way/") or not way_id:
                invalid_feature_ids.append(raw_id)
            valid_feature_way_ids.append(way_id)
            valid_way_ids.add(way_id)
            raw_zone = props.get("zone")
            if not isinstance(raw_zone, str) or not raw_zone:
                malformed_valid_errors.append(
                    f"way {way_id}: invalid zone {raw_zone!r} (expected non-empty string)"
                )
            zone = str(raw_zone) if raw_zone is not None else ""
            zone_feature_counts[zone] += 1
            raw_part_id = props.get("part_id", 0)
            if (
                isinstance(raw_part_id, int)
                and not isinstance(raw_part_id, bool)
                and raw_part_id >= 0
            ):
                part: int | None = raw_part_id
            else:
                part = None
                malformed_valid_errors.append(
                    f"way {way_id}: invalid part_id {raw_part_id!r} (expected non-negative integer)"
                )
            way_features.setdefault(way_id, []).append({"zone": zone, "part_id": part})
            way_zones.setdefault(way_id, set()).add(zone)

    valid_ok = (
        valid_features is not None
        and len(valid_features) == EXPECTED_VALID_FEATURES
        and len(valid_way_ids) == EXPECTED_VALID_UNIQUE_WAYS
        and not invalid_feature_ids
        and not malformed_valid_errors
    )
    valid_error_parts: list[str] = []
    if valid_features is not None:
        if len(valid_features) != EXPECTED_VALID_FEATURES:
            valid_error_parts.append(
                f"features={len(valid_features)} expected={EXPECTED_VALID_FEATURES}"
            )
        if len(valid_way_ids) != EXPECTED_VALID_UNIQUE_WAYS:
            valid_error_parts.append(
                f"unique_ways={len(valid_way_ids)} expected={EXPECTED_VALID_UNIQUE_WAYS}"
            )
        if invalid_feature_ids:
            valid_error_parts.append(f"invalid_ids={len(invalid_feature_ids)}")
        if malformed_valid_errors:
            valid_error_parts.append(f"malformed_fields={len(malformed_valid_errors)}")
    checks.append(
        check(
            "valid_geojson_way_ids_and_features",
            "id_scope",
            PASS if valid_ok else FAIL,
            (
                f"valid.geojson không đọc được: {valid_f_err}"
                if valid_features is None
                else "valid.geojson lệch kỳ vọng: " + "; ".join(valid_error_parts)
            ),
            {
                "features": len(valid_features or []),
                "unique_ways": len(valid_way_ids),
                "expected_features": EXPECTED_VALID_FEATURES,
                "expected_unique_ways": EXPECTED_VALID_UNIQUE_WAYS,
                "invalid_osm_ids": sorted(invalid_feature_ids)[:20],
                "malformed_errors": malformed_valid_errors[:50],
                "zone_feature_counts": {key: zone_feature_counts[key] for key in sorted(zone_feature_counts)},
            },
        )
    )

    dropped_ids: set[str] = set()
    dropped_reasons: Counter[str] = Counter()
    dropped_invalid_ids: list[str] = []
    if graph_manifest is not None:
        for item in graph_manifest.get("dropped_source_ways") or []:
            if not isinstance(item, dict):
                continue
            way_id = normalize_way_id(item.get("source_ref", ""))
            reason = str(item.get("reason", ""))
            dropped_ids.add(way_id)
            dropped_reasons[reason] += 1
            if not way_id:
                dropped_invalid_ids.append(str(item.get("source_ref")))

    missing_from_valid = inventory_ids - valid_way_ids
    extra_in_valid = valid_way_ids - inventory_ids
    overlap_ok = (
        inventory_rows is not None
        and valid_features is not None
        and not missing_from_valid
        and len(extra_in_valid) == EXPECTED_BUFFER_ONLY_WAYS
    )
    checks.append(
        check(
            "inventory_valid_overlap",
            "id_scope",
            PASS if overlap_ok else FAIL,
            (
                f"Giao inventory ∩ valid lệch: inventory={len(inventory_ids)}, valid={len(valid_way_ids)}, "
                f"missing_from_valid={len(missing_from_valid)}, extra_in_valid={len(extra_in_valid)}"
            )
            if not overlap_ok
            else "Toàn bộ 899 way inventory có trong valid.geojson; 24 way còn lại là buffer-only",
            {
                "inventory_count": len(inventory_ids),
                "valid_unique_way_count": len(valid_way_ids),
                "overlap_count": len(inventory_ids & valid_way_ids),
                "missing_from_valid": sorted_ids(missing_from_valid),
                "extra_in_valid_count": len(extra_in_valid),
            },
        )
    )

    buffer_only_ids = extra_in_valid
    buffer_only_non_buffer_zone: list[str] = []
    for way_id in sorted_ids(buffer_only_ids):
        if way_zones.get(way_id) != {"buffer"}:
            buffer_only_non_buffer_zone.append(way_id)
    buffer_only_ok = (
        overlap_ok
        and len(buffer_only_ids) == EXPECTED_BUFFER_ONLY_WAYS
        and not buffer_only_non_buffer_zone
    )
    checks.append(
        check(
            "buffer_only_ways",
            "id_scope",
            PASS if buffer_only_ok else FAIL,
            (
                f"Buffer-only way lệch kỳ vọng: count={len(buffer_only_ids)}, "
                f"không chỉ ở zone buffer={len(buffer_only_non_buffer_zone)}"
            )
            if not buffer_only_ok
            else "Có đúng 24 way buffer-only, chỉ xuất hiện ở zone buffer",
            {
                "count": len(buffer_only_ids),
                "expected_count": EXPECTED_BUFFER_ONLY_WAYS,
                "way_ids": sorted_ids(buffer_only_ids),
                "non_buffer_only_zone": sorted_ids(buffer_only_non_buffer_zone),
            },
        )
    )

    dropped_noncurrent_errors: list[str] = []
    if graph_manifest is not None:
        if len(dropped_ids) != EXPECTED_DROPPED_NONCURRENT:
            dropped_noncurrent_errors.append(
                f"dropped_source_ways count={len(dropped_ids)} expected={EXPECTED_DROPPED_NONCURRENT}"
            )
        if dropped_reasons != Counter({"HIGHWAY_NOT_CURRENT": EXPECTED_DROPPED_NONCURRENT}):
            dropped_noncurrent_errors.append(
                "dropped reasons mismatch: "
                + json.dumps({k: dropped_reasons[k] for k in sorted(dropped_reasons)}, sort_keys=True)
            )
        not_in_inventory = dropped_ids - inventory_ids
        if not_in_inventory:
            dropped_noncurrent_errors.append(
                "dropped ways not in inventory: " + ", ".join(sorted_ids(not_in_inventory))
            )
        bad_highway = []
        for way_id in sorted_ids(dropped_ids):
            inventory_row = inventory_by_id.get(way_id)
            if inventory_row is not None and inventory_row.get("highway") not in {
                "construction",
                "proposed",
            }:
                bad_highway.append(f"{way_id}:{inventory_row.get('highway')}")
        if bad_highway:
            dropped_noncurrent_errors.append("dropped ways not construction/proposed: " + ", ".join(bad_highway))
        if dropped_invalid_ids:
            dropped_noncurrent_errors.append("dropped entries missing source_ref")
    else:
        dropped_noncurrent_errors.append("graph manifest unavailable: " + str(graph_err))
    checks.append(
        check(
            "noncurrent_ways_excluded_from_graph",
            "id_scope",
            FAIL if dropped_noncurrent_errors else PASS,
            "Loại trừ construction/proposed lệch kỳ vọng: " + "; ".join(dropped_noncurrent_errors)
            if dropped_noncurrent_errors
            else "16 way construction/proposed bị loại khỏi graph với reason HIGHWAY_NOT_CURRENT",
            {
                "dropped_count": len(dropped_ids),
                "expected_count": EXPECTED_DROPPED_NONCURRENT,
                "reason_counts": {key: dropped_reasons[key] for key in sorted(dropped_reasons)},
                "dropped_way_ids": sorted_ids(dropped_ids),
                "errors": dropped_noncurrent_errors,
            },
        )
    )

    graph_current_way_ids = inventory_ids - dropped_ids
    graph_scope_errors: list[str] = []
    if len(graph_current_way_ids) != EXPECTED_GRAPH_CURRENT_WAYS:
        graph_scope_errors.append(
            f"current graph ways={len(graph_current_way_ids)} expected={EXPECTED_GRAPH_CURRENT_WAYS}"
        )
    if graph_current_way_ids & buffer_only_ids:
        graph_scope_errors.append("buffer-only way xuất hiện trong graph")
    if graph_current_way_ids & dropped_ids:
        graph_scope_errors.append("dropped noncurrent way vẫn còn trong graph")
    if graph_manifest is not None:
        if get_nested(graph_manifest, "source.inventory_rows") != EXPECTED_INVENTORY_WAYS:
            graph_scope_errors.append(
                f"graph manifest inventory_rows={get_nested(graph_manifest, 'source.inventory_rows')}"
            )
    checks.append(
        check(
            "graph_scope_expected_from_manifest",
            "id_scope",
            FAIL if graph_scope_errors else PASS,
            "Phạm vi graph dự kiến suy ra từ manifest lệch: " + "; ".join(graph_scope_errors)
            if graph_scope_errors
            else (
                "Phạm vi graph dự kiến suy ra từ manifest/inventory: 883 way hiện trạng "
                "(899 inventory − 16 dropped_source_ways), không có buffer-only; "
                "chưa đọc/xác minh trực tiếp nội dung binary .hrag"
            ),
            {
                "verification_method": "inferred_from_manifest_inventory_minus_dropped_source_ways",
                "binary_hrag_decoded": False,
                "direct_artifact_verification": False,
                "inventory_way_count": len(inventory_ids),
                "dropped_noncurrent_count": len(dropped_ids),
                "expected_graph_way_count": len(graph_current_way_ids),
                "expected_graph_way_count_baseline": EXPECTED_GRAPH_CURRENT_WAYS,
                "buffer_only_in_graph": 0,
                "errors": graph_scope_errors,
            },
        )
    )

    split_way_ids = {way_id for way_id, parts in way_features.items() if len(parts) > 1}
    multizone_way_ids = {way_id for way_id, zones in way_zones.items() if len(zones) > 1}
    buffer_only_split = sorted_ids(buffer_only_ids & split_way_ids)
    split_details = []
    for way_id in sorted_ids(split_way_ids):
        parts = sorted(way_features[way_id], key=part_sort_key)
        split_details.append(
            {
                "osm_way_id": way_id,
                "feature_count": len(parts),
                "zones": sorted(way_zones[way_id]),
                "parts": parts,
            }
        )
    split_errors: list[str] = list(malformed_valid_errors)
    if len(split_way_ids) != EXPECTED_SPLIT_WAYS:
        split_errors.append(f"split ways={len(split_way_ids)} expected={EXPECTED_SPLIT_WAYS}")
    if len(multizone_way_ids) != EXPECTED_MULTIZONE_WAYS:
        split_errors.append(
            f"multi-zone ways={len(multizone_way_ids)} expected={EXPECTED_MULTIZONE_WAYS}"
        )
    if len(buffer_only_split) != 3:
        split_errors.append(f"buffer-only split ways={len(buffer_only_split)} expected=3")
    expected_extra_features = len(valid_features or []) - len(valid_way_ids)
    actual_extra_parts = sum(len(parts) - 1 for parts in way_features.values())
    if expected_extra_features != actual_extra_parts:
        split_errors.append(
            f"feature-way arithmetic mismatch: {expected_extra_features} != {actual_extra_parts}"
        )
    checks.append(
        check(
            "split_and_multizone_features",
            "id_scope",
            FAIL if split_errors else PASS,
            "Thống kê split/multi-zone lệch: " + "; ".join(split_errors)
            if split_errors
            else "17 way bị split thành nhiều part; 9 way xuất hiện cả core và buffer (944 feature ≠ 923 way)",
            {
                "unique_ways": len(valid_way_ids),
                "features": len(valid_features or []),
                "extra_features_from_splits": actual_extra_parts,
                "split_way_count": len(split_way_ids),
                "multizone_way_count": len(multizone_way_ids),
                "buffer_only_split_way_ids": buffer_only_split,
                "split_ways": split_details,
                "errors": split_errors,
            },
        )
    )

    # 4. Access and fail-closed.
    access_by_way: dict[str, dict[str, dict[str, dict[str, str]]]] = {}
    access_duplicates: list[str] = []
    access_bad_mode_direction: list[str] = []
    access_no_decision_rows: list[str] = []
    access_decision_counts: Counter[str] = Counter()
    access_errors: list[str] = []
    if access_rows is not None:
        if access_fields is None or "decision" not in access_fields:
            access_errors.append("access CSV missing decision column")
        for row in access_rows:
            way_id = normalize_way_id(row.get("osm_way_id", ""))
            mode = row.get("mode", "")
            direction = row.get("direction", "")
            decision = row.get("decision", "")
            access_decision_counts[decision] += 1
            if decision == "no_decision":
                access_no_decision_rows.append(f"{way_id}:{mode}:{direction}")
            if mode not in MODE_ORDER or direction not in DIRECTION_ORDER:
                access_bad_mode_direction.append(f"{way_id}:{mode}:{direction}")
                continue
            slot = access_by_way.setdefault(way_id, {}).setdefault(mode, {})
            if direction in slot:
                access_duplicates.append(f"{way_id}:{mode}:{direction}")
            slot[direction] = {
                "decision": decision,
                "reason_code": row.get("reason_code", ""),
            }

    missing_access: list[str] = []
    for way_id in sorted_ids(inventory_ids):
        modes = access_by_way.get(way_id, {})
        for mode in MODE_ORDER:
            directions = modes.get(mode, {})
            for direction in DIRECTION_ORDER:
                if direction not in directions:
                    missing_access.append(f"{way_id}:{mode}:{direction}")
    access_extra_ways = set(access_by_way) - inventory_ids
    coverage_errors: list[str] = []
    if access_rows is not None:
        if len(access_rows) != EXPECTED_ACCESS_ROWS:
            coverage_errors.append(f"row_count={len(access_rows)} expected={EXPECTED_ACCESS_ROWS}")
        if missing_access:
            coverage_errors.append(f"missing_records={len(missing_access)}")
        if access_duplicates:
            coverage_errors.append(f"duplicates={len(access_duplicates)}")
        if access_bad_mode_direction:
            coverage_errors.append(f"bad_mode_or_direction={len(access_bad_mode_direction)}")
        if access_extra_ways:
            coverage_errors.append(
                "ways_with_access_not_in_inventory=" + ",".join(sorted_ids(access_extra_ways))
            )
        if access_errors:
            coverage_errors.extend(access_errors)
    else:
        coverage_errors.append(str(access_err))
    checks.append(
        check(
            "access_coverage",
            "access",
            FAIL if coverage_errors else PASS,
            "Coverage access lệch: " + "; ".join(coverage_errors)
            if coverage_errors
            else "899 way inventory có đủ 5.394 quyết định = 899 × 3 mode × 2 direction",
            {
                "rows": len(access_rows or []),
                "expected_rows": EXPECTED_ACCESS_ROWS,
                "ways_with_records": len(access_by_way),
                "expected_ways_with_records": len(inventory_ids),
                "missing_record_count": len(missing_access),
                "missing_record_sample": missing_access[:20],
                "duplicate_count": len(access_duplicates),
                "duplicate_sample": access_duplicates[:20],
                "extra_way_ids": sorted_ids(access_extra_ways),
                "errors": coverage_errors,
            },
        )
    )

    unknown_to_allowed_violations: list[str] = []
    invalid_decision_rows: list[str] = []
    if access_rows is not None:
        for row in access_rows:
            way_id = normalize_way_id(row.get("osm_way_id", ""))
            mode = row.get("mode", "")
            direction = row.get("direction", "")
            decision = row.get("decision", "")
            if decision not in VALID_DECISIONS:
                invalid_decision_rows.append(f"{way_id}:{mode}:{direction}:{decision}")
            inventory_row = inventory_by_id.get(way_id)
            if (
                inventory_row is not None
                and inventory_row.get("access_status", "").strip().lower() == "unknown"
                and decision == "allowed"
            ):
                unknown_to_allowed_violations.append(f"{way_id}:{mode}:{direction}")
    fail_closed_errors: list[str] = []
    if access_rows is None:
        fail_closed_errors.append(str(access_err))
    if unknown_to_allowed_violations:
        fail_closed_errors.append(
            f"unknown->allowed violations={len(unknown_to_allowed_violations)}"
        )
    if access_no_decision_rows:
        fail_closed_errors.append(f"no_decision rows in access CSV={len(access_no_decision_rows)}")
    if invalid_decision_rows:
        fail_closed_errors.append(f"invalid decision values={len(invalid_decision_rows)}")
    checks.append(
        check(
            "access_fail_closed_unknown",
            "access",
            FAIL if fail_closed_errors else PASS,
            "Vi phạm fail-closed: " + "; ".join(fail_closed_errors)
            if fail_closed_errors
            else "Không có unknown nào bị đổi thành allowed; no_decision không phải quyết định access",
            {
                "decision_counts": {
                    key: access_decision_counts[key] for key in sorted(access_decision_counts)
                },
                "inventory_access_status_unknown_ways": sum(
                    1
                    for row in inventory_by_id.values()
                    if str(row.get("access_status", "")).strip().lower() == "unknown"
                ),
                "unknown_to_allowed_violations": sorted(unknown_to_allowed_violations)[:50],
                "no_decision_rows_in_access_csv": sorted(access_no_decision_rows)[:50],
                "invalid_decision_rows": sorted(invalid_decision_rows)[:50],
                "errors": fail_closed_errors,
            },
        )
    )

    # Map roads used to distinguish no_decision from unknown and verify propagation.
    roads_by_way: dict[str, list[dict[str, Any]]] = {}
    roads_access_status_counts: Counter[str] = Counter()
    roads_way_access_statuses: dict[str, set[str]] = {}
    if roads_features is not None:
        for feature in roads_features:
            props = feature.get("properties") if isinstance(feature, dict) else {}
            if not isinstance(props, dict):
                continue
            road_raw_id = props.get("osm_way_id", props.get("osm_id", ""))
            way_id = normalize_way_id(road_raw_id)
            z = props.get("zone")
            roads_by_way.setdefault(way_id, []).append({"zone": z, "access": props.get("access")})
            status = props.get("access_record_status")
            roads_access_status_counts[str(status)] += 1
            roads_way_access_statuses.setdefault(way_id, set()).add(str(status))

    buffer_access_rows = set(access_by_way) & buffer_only_ids
    buffer_access_errors: list[str] = []
    if inventory_rows is not None and valid_features is not None:
        if len(buffer_only_ids) != EXPECTED_BUFFER_ONLY_WAYS:
            buffer_access_errors.append(f"buffer_only_way_count={len(buffer_only_ids)}")
        if buffer_access_rows:
            buffer_access_errors.append(
                "buffer-only ways have access records: " + ",".join(sorted_ids(buffer_access_rows))
            )
    else:
        buffer_access_errors.append("inventory or valid GeoJSON unavailable")
    if roads_features is None:
        buffer_access_errors.append(f"roads.geojson unavailable: {roads_f_err}")
    else:
        buffer_features = [
            entry for way_id in buffer_only_ids for entry in roads_by_way.get(way_id, [])
        ]
        expected_buffer_features = 27
        if len(buffer_features) != expected_buffer_features:
            buffer_access_errors.append(
                f"buffer-only road feature count={len(buffer_features)} expected={expected_buffer_features}"
            )
        for way_id in sorted_ids(buffer_only_ids):
            for entry in roads_by_way.get(way_id, []):
                if entry.get("zone") != "buffer":
                    buffer_access_errors.append(f"{way_id}: buffer-only feature with zone={entry.get('zone')}")
                access = entry.get("access")
                if not isinstance(access, dict):
                    buffer_access_errors.append(
                        f"{way_id}: access has type {type(access).__name__}, expected object"
                    )
                    continue
                for mode in MODE_ORDER:
                    for direction in DIRECTION_ORDER:
                        buffer_slot, slot_error = access_slot(access, mode, direction)
                        if slot_error is not None:
                            buffer_access_errors.append(f"{way_id}: {slot_error}")
                            continue
                        assert buffer_slot is not None
                        buffer_decision = buffer_slot.get("decision")
                        if buffer_decision != "no_decision":
                            buffer_access_errors.append(
                                f"{way_id}:{mode}:{direction}: expected no_decision, got {buffer_decision!r}"
                            )
        if roads_way_access_statuses:
            wrong_statuses = {
                way_id: sorted(statuses)
                for way_id, statuses in roads_way_access_statuses.items()
                if way_id in buffer_only_ids and statuses != {"no_decision"}
            }
            if wrong_statuses:
                buffer_access_errors.append(
                    f"buffer-only features with non-no_decision status: {len(wrong_statuses)}"
                )
    checks.append(
        check(
            "buffer_only_no_decision_distinction",
            "access",
            FAIL if buffer_access_errors else PASS,
            "Buffer-only/no_decision lệch: " + "; ".join(buffer_access_errors)
            if buffer_access_errors
            else "24 buffer-only way không có access record; 27 feature map là no_decision (không phải unknown)",
            {
                "buffer_only_way_count": len(buffer_only_ids),
                "buffer_only_ways_with_access_records": len(buffer_access_rows),
                "buffer_only_features_expected": 27,
                "roads_access_record_status_counts": {
                    key: roads_access_status_counts[key]
                    for key in sorted(roads_access_status_counts)
                },
                "errors": buffer_access_errors[:50],
            },
        )
    )

    propagation_errors: list[str] = []
    if roads_features is None:
        propagation_errors.append(f"roads.geojson unavailable: {roads_f_err}")
    if inventory_rows is None:
        propagation_errors.append("inventory unavailable")
    if access_rows is None:
        propagation_errors.append("access CSV unavailable")
    if roads_features is not None and inventory_rows is not None:
        if len(roads_features) != EXPECTED_VALID_FEATURES:
            propagation_errors.append(
                f"roads feature_count={len(roads_features)} expected={EXPECTED_VALID_FEATURES}"
            )
        if len(roads_by_way) != EXPECTED_VALID_UNIQUE_WAYS:
            propagation_errors.append(
                f"roads unique_ways={len(roads_by_way)} expected={EXPECTED_VALID_UNIQUE_WAYS}"
            )
        if roads_access_status_counts.get("records_joined") != EXPECTED_MAP_JOINED_FEATURES:
            propagation_errors.append(
                f"records_joined features={roads_access_status_counts.get('records_joined')} "
                f"expected={EXPECTED_MAP_JOINED_FEATURES}"
            )
        if roads_access_status_counts.get("no_decision") != EXPECTED_MAP_NO_DECISION_FEATURES:
            propagation_errors.append(
                f"no_decision features={roads_access_status_counts.get('no_decision')} "
                f"expected={EXPECTED_MAP_NO_DECISION_FEATURES}"
            )
        for way_id, features in sorted(roads_by_way.items()):
            if way_id in buffer_only_ids:
                continue
            if way_id not in inventory_ids:
                propagation_errors.append(f"unexpected road way not in inventory/buffer: {way_id}")
                continue
            source_modes = access_by_way.get(way_id, {})
            for feature in features:
                access = feature.get("access")
                if not isinstance(access, dict):
                    propagation_errors.append(
                        f"{way_id}: access has type {type(access).__name__}, expected object"
                    )
                    continue
                for mode in MODE_ORDER:
                    for direction in DIRECTION_ORDER:
                        source_decision = (
                            source_modes.get(mode, {}).get(direction, {}).get("decision")
                        )
                        map_slot, slot_error = access_slot(access, mode, direction)
                        if slot_error is not None:
                            propagation_errors.append(f"{way_id}: {slot_error}")
                            continue
                        assert map_slot is not None
                        map_decision = map_slot.get("decision")
                        if map_decision != source_decision:
                            propagation_errors.append(
                                f"{way_id}:{mode}:{direction}: map={map_decision!r} source={source_decision!r}"
                            )
    # Cross-check map manifest access summary when present.
    if map_manifest is not None:
        expected_manifest = {
            "roads.feature_count": (get_nested(map_manifest, "roads.feature_count"), len(roads_features or [])),
            "roads.unique_osm_way_ids": (
                get_nested(map_manifest, "roads.unique_osm_way_ids"),
                len(roads_by_way),
            ),
            "roads.features_with_access_records": (
                get_nested(map_manifest, "roads.features_with_access_records"),
                roads_access_status_counts.get("records_joined", 0),
            ),
            "roads.features_without_access_records": (
                get_nested(map_manifest, "roads.features_without_access_records"),
                roads_access_status_counts.get("no_decision", 0),
            ),
            "roads.ways_with_access_records": (
                get_nested(map_manifest, "roads.ways_with_access_records"),
                len(set(access_by_way) & set(roads_by_way)),
            ),
            "roads.ways_without_access_records": (
                get_nested(map_manifest, "roads.ways_without_access_records"),
                len(set(roads_by_way) - set(access_by_way)),
            ),
        }
        for key, (recorded, actual) in expected_manifest.items():
            if recorded != actual:
                propagation_errors.append(f"map manifest {key}={recorded} actual={actual}")
        if get_nested(map_manifest, "roads.decision_counts"):
            for mode in MODE_ORDER:
                for direction in DIRECTION_ORDER:
                    counts = get_nested(map_manifest, f"roads.decision_counts.{mode}.{direction}")
                    if not isinstance(counts, dict):
                        propagation_errors.append(
                            f"map manifest decision_counts.{mode}.{direction} is not an object"
                        )
                        continue
                    if counts.get("no_decision") != EXPECTED_MAP_NO_DECISION_FEATURES:
                        propagation_errors.append(
                            f"map manifest decision_counts.{mode}.{direction}.no_decision="
                            f"{counts.get('no_decision')}"
                        )
    checks.append(
        check(
            "map_roads_access_propagation",
            "access",
            FAIL if propagation_errors else PASS,
            "Truyền access sang roads.geojson lệch: " + "; ".join(propagation_errors[:20])
            if propagation_errors
            else "roads.geojson giữ nguyên quyết định access (917 feature records_joined, 27 no_decision)",
            {
                "roads_feature_count": len(roads_features or []),
                "roads_unique_way_count": len(roads_by_way),
                "roads_access_record_status_counts": {
                    key: roads_access_status_counts[key]
                    for key in sorted(roads_access_status_counts)
                },
                "errors": propagation_errors[:50],
            },
        )
    )

    # 5. Snapshot lineage.
    graph_lineage_errors: list[str] = []
    xml_retrieved = None
    graph_snapshot_id = None
    if snapshot_manifest is not None:
        xml_retrieved = snapshot_manifest.get("retrieved_at_utc")
    if graph_manifest is not None:
        graph_snapshot_id = graph_manifest.get("snapshot_id")
    xml_date = str(xml_retrieved)[:10] if isinstance(xml_retrieved, str) and len(xml_retrieved) >= 10 else None
    if snapshot_manifest is None:
        graph_lineage_errors.append(str(snapshot_err))
    if graph_manifest is None:
        graph_lineage_errors.append(str(graph_err))
    if not xml_retrieved:
        graph_lineage_errors.append("snapshot manifest missing retrieved_at_utc")
    if not graph_snapshot_id:
        graph_lineage_errors.append("graph manifest missing snapshot_id")
    elif graph_snapshot_id != EXPECTED_GRAPH_SNAPSHOT_ID:
        graph_lineage_errors.append(
            f"graph snapshot_id={graph_snapshot_id} expected={EXPECTED_GRAPH_SNAPSHOT_ID}"
        )
    if xml_date and graph_snapshot_id and xml_date not in str(graph_snapshot_id):
        graph_lineage_errors.append(
            f"graph snapshot_id={graph_snapshot_id} does not embed XML retrieved date={xml_date}"
        )
    checks.append(
        check(
            "lineage_graph_source",
            "lineage",
            FAIL if graph_lineage_errors else PASS,
            "Lineage graph lệch: " + "; ".join(graph_lineage_errors)
            if graph_lineage_errors
            else f"Graph dùng inventory từ OSM API XML {xml_date} (snapshot_id={graph_snapshot_id})",
            {
                "graph_snapshot_id": graph_snapshot_id,
                "expected_graph_snapshot_id": EXPECTED_GRAPH_SNAPSHOT_ID,
                "xml_source_id": (snapshot_manifest or {}).get("source_id"),
                "xml_retrieved_at_utc": xml_retrieved,
                "graph_inventory_source": get_nested(graph_manifest or {}, "source.inventory_file"),
                "errors": graph_lineage_errors,
            },
        )
    )

    replication_timestamp = get_nested(bbox_manifest or {}, "input.replication_timestamp_utc")
    replication_sequence = get_nested(bbox_manifest or {}, "input.replication_sequence_number")
    map_lineage_errors: list[str] = []
    if bbox_manifest is None:
        map_lineage_errors.append(str(bbox_err))
    if not isinstance(replication_timestamp, str) or len(replication_timestamp) < 10:
        map_lineage_errors.append("bbox manifest missing input.replication_timestamp_utc")
    if not isinstance(replication_sequence, int):
        map_lineage_errors.append("bbox manifest missing input.replication_sequence_number")
    if map_manifest is None:
        map_lineage_errors.append(str(map_err))
    elif not get_nested(map_manifest, "sources.valid_geojson.sha256"):
        map_lineage_errors.append("map manifest missing valid_geojson sha256")
    checks.append(
        check(
            "lineage_map_source",
            "lineage",
            FAIL if map_lineage_errors else PASS,
            "Lineage GIS/map lệch: " + "; ".join(map_lineage_errors)
            if map_lineage_errors
            else (
                f"GIS/map dựa PBF replication {replication_timestamp} "
                f"(sequence {replication_sequence})"
            ),
            {
                "pbf_source_id": (bbox_manifest or {}).get("source_id"),
                "pbf_replication_timestamp_utc": replication_timestamp,
                "pbf_replication_sequence_number": replication_sequence,
                "pbf_input": get_nested(bbox_manifest or {}, "input.local_file"),
                "pbf_extract": get_nested(bbox_manifest or {}, "output.local_file"),
                "valid_geojson_sha256": get_nested(map_manifest or {}, "sources.valid_geojson.sha256"),
                "errors": map_lineage_errors,
            },
        )
    )

    pbf_date = (
        str(replication_timestamp)[:10]
        if isinstance(replication_timestamp, str) and len(replication_timestamp) >= 10
        else None
    )
    boundary_actual_sha = (
        sha256_file(paths["boundary"]) if paths["boundary"].is_file() else None
    )
    lineage_details = {
        "graph_xml_retrieved_at_utc": xml_retrieved,
        "graph_xml_date": xml_date,
        "graph_snapshot_id": graph_snapshot_id,
        "gis_pbf_replication_timestamp_utc": replication_timestamp,
        "gis_pbf_replication_date": pbf_date,
        "gis_pbf_replication_sequence_number": replication_sequence,
        "boundary_sha256": boundary_actual_sha,
        "boundary_sha256_snapshot_manifest": boundary_expected_snapshot,
        "boundary_sha256_kml_manifest": boundary_expected_kml,
        "same_calendar_date": bool(xml_date and pbf_date and xml_date == pbf_date),
        "scope_differences": {
            "graph_inventory_source_ways": EXPECTED_INVENTORY_WAYS,
            "graph_current_ways": len(graph_current_way_ids),
            "graph_scope_verification_method": "inferred_from_manifest_inventory_minus_dropped_source_ways",
            "graph_binary_hrag_decoded": False,
            "graph_dropped_noncurrent_ways": len(dropped_ids),
            "map_valid_unique_ways": len(valid_way_ids),
            "map_valid_features": len(valid_features or []),
            "map_buffer_only_ways": len(buffer_only_ids),
        },
        "atomic_single_snapshot_claimed": False,
    }
    if graph_lineage_errors or map_lineage_errors or not xml_date or not pbf_date:
        lineage_status = FAIL if (graph_lineage_errors or map_lineage_errors) else NOT_CHECKED
        lineage_message = "Chưa đủ metadata để so sánh lineage hai nguồn"
    elif xml_date != pbf_date:
        lineage_status = WARN
        lineage_message = (
            f"Khác mốc nguồn đã biết: graph dùng XML API {xml_date}, GIS/map dùng PBF replication "
            f"{replication_timestamp} (seq {replication_sequence}); không coi là cùng một snapshot nguyên tử; "
            f"scope khác core/buffer (graph {len(graph_current_way_ids)} way hiện trạng dự kiến suy ra từ manifest, "
            f"chưa giải mã .hrag; map {len(valid_way_ids)} way / {len(valid_features or [])} feature "
            f"gồm {len(buffer_only_ids)} buffer-only)"
        )
    else:
        lineage_status = PASS
        lineage_message = (
            f"Hai nguồn cùng ngày {xml_date} nhưng vẫn không tuyên bố cùng snapshot nguyên tử; "
            f"scope khác core/buffer (map có {len(buffer_only_ids)} buffer-only way)"
        )
    checks.append(
        check(
            "lineage_cross_source",
            "lineage",
            lineage_status,
            lineage_message,
            lineage_details,
            important=True,
        )
    )

    # 6. Raw source availability / checksum (gitignored binaries).
    raw_xml_rel = get_nested(snapshot_manifest or {}, "local_file") or "data/raw/osm-hoa-lac-osm-api-map.xml"
    raw_xml_path = base_dir / raw_xml_rel
    raw_xml_expected = (snapshot_manifest or {}).get("sha256")
    if not raw_xml_path.is_file():
        raw_xml_check = check(
            "raw_xml_sha256",
            "raw_source",
            NOT_CHECKED,
            "not_available: raw OSM API XML không có trên máy (gitignored); chưa xác minh SHA-256 trực tiếp",
            {"file": raw_xml_rel, "expected_sha256": raw_xml_expected, "available": False},
        )
    else:
        raw_xml_check = checksum_check(
            "raw_xml_sha256",
            "raw_source",
            raw_xml_path,
            raw_xml_expected,
            "Raw OSM API XML",
        )
    checks.append(raw_xml_check)

    pbf_input_rel = get_nested(bbox_manifest or {}, "input.local_file") or "data/raw/vietnam-261214.osm.pbf"
    pbf_input_path = base_dir / pbf_input_rel
    pbf_input_expected = get_nested(bbox_manifest or {}, "input.sha256")
    if not pbf_input_path.is_file():
        checks.append(
            check(
                "raw_pbf_source_sha256",
                "raw_source",
                NOT_CHECKED,
                "not_available: PBF Vietnam nguồn không có trên máy (gitignored); chưa xác minh SHA-256 trực tiếp",
                {"file": pbf_input_rel, "expected_sha256": pbf_input_expected, "available": False},
            )
        )
    else:
        checks.append(
            checksum_check(
                "raw_pbf_source_sha256",
                "raw_source",
                pbf_input_path,
                pbf_input_expected,
                "Raw PBF Vietnam nguồn",
            )
        )

    pbf_extract_rel = (
        get_nested(bbox_manifest or {}, "output.local_file")
        or "data/processed/osm/hoa-lac-bbox-extract.osm.pbf"
    )
    pbf_extract_path = base_dir / pbf_extract_rel
    pbf_extract_expected = get_nested(bbox_manifest or {}, "output.sha256")
    if not pbf_extract_path.is_file():
        checks.append(
            check(
                "raw_pbf_extract_sha256",
                "raw_source",
                NOT_CHECKED,
                "not_available: PBF bbox extract không có trên máy; chưa xác minh SHA-256 trực tiếp",
                {"file": pbf_extract_rel, "expected_sha256": pbf_extract_expected, "available": False},
            )
        )
    else:
        checks.append(
            checksum_check(
                "raw_pbf_extract_sha256",
                "raw_source",
                pbf_extract_path,
                pbf_extract_expected,
                "PBF bbox extract",
            )
        )

    raw_checks = [item for item in checks if item["category"] == "raw_source"]
    raw_not_checked = [item for item in raw_checks if item["status"] == NOT_CHECKED]
    raw_available = [item for item in raw_checks if item["status"] != NOT_CHECKED]
    if not raw_not_checked:
        raw_mode = "local_raw_files_available"
        raw_note = "Tất cả raw XML/PBF có trên máy và đã được kiểm tra SHA-256 trực tiếp."
    elif raw_available:
        raw_mode = "partial_raw_available"
        raw_note = "Một phần raw XML/PBF có trên máy; các file thiếu được đánh NOT_CHECKED, không giả PASS."
    else:
        raw_mode = "clean_checkout_raw_not_available"
        raw_note = (
            "Không có raw XML/PBF trên máy (thường gặp trên clean checkout vì data/raw bị gitignore); "
            "các kiểm tra raw là NOT_CHECKED và kết luận toàn bộ không thể là PASS."
        )
    raw_sources_summary = {
        "mode": raw_mode,
        "raw_checks_total": len(raw_checks),
        "raw_checks_passed_or_failed": len(raw_available),
        "raw_checks_not_checked": len(raw_not_checked),
        "available_check_ids": [item["id"] for item in raw_available],
        "not_checked_check_ids": [item["id"] for item in raw_not_checked],
        "missing_files": [
            item["details"].get("file")
            for item in raw_not_checked
            if isinstance(item.get("details"), dict)
        ],
        "note": raw_note,
    }

    status_counts = {PASS: 0, FAIL: 0, WARN: 0, NOT_CHECKED: 0}
    for item in checks:
        status_counts[item["status"]] += 1
    important_not_checked = [
        item["id"] for item in checks if item["important"] and item["status"] == NOT_CHECKED
    ]
    important_failed = [item["id"] for item in checks if item["important"] and item["status"] == FAIL]
    if status_counts[FAIL]:
        overall_status = FAIL
        overall_message = (
            f"FAIL: {status_counts[FAIL]} kiểm tra thất bại"
            + (f"; {len(important_not_checked)} kiểm tra chưa chạy" if important_not_checked else "")
        )
    elif important_not_checked:
        overall_status = NOT_CHECKED
        overall_message = (
            f"NOT_CHECKED: còn {len(important_not_checked)} kiểm tra quan trọng chưa chạy; "
            "không kết luận toàn bộ dataset PASS"
        )
    elif status_counts[WARN]:
        overall_status = WARN
        overall_message = (
            f"WARN: {status_counts[WARN]} khác biệt đã biết được giải thích; không có FAIL/NOT_CHECKED"
        )
    else:
        overall_status = PASS
        overall_message = "PASS: mọi kiểm tra quan trọng đã chạy và đạt"

    return {
        "schema_version": 1,
        "generator": "scripts/audit_graph_snapshot_consistency.py",
        "deterministic": True,
        "inputs": {
            key: paths[key].as_posix()
            for key in sorted(DEFAULTS)
            if key not in {"output_json", "output_md"}
        },
        "overall": {
            "status": overall_status,
            "message": overall_message,
            "status_counts": status_counts,
            "important_failed_checks": important_failed,
            "important_not_checked_checks": important_not_checked,
        },
        "checks": checks,
        "provenance": {
            "boundary_sha256_actual": boundary_actual_sha,
            "boundary_sha256_snapshot_manifest": boundary_expected_snapshot,
            "boundary_sha256_kml_manifest": boundary_expected_kml,
        },
        "scope": {
            "inventory_rows": len(inventory_rows or []),
            "inventory_unique_ways": len(inventory_ids),
            "valid_features": len(valid_features or []),
            "valid_unique_ways": len(valid_way_ids),
            "buffer_only_ways": sorted_ids(buffer_only_ids),
            "dropped_noncurrent_ways": sorted_ids(dropped_ids),
            "graph_current_way_count": len(graph_current_way_ids),
            "graph_scope_verification": {
                "method": "inferred_from_manifest_inventory_minus_dropped_source_ways",
                "binary_hrag_decoded": False,
                "direct_artifact_verification": False,
                "note": (
                    "883 way hiện trạng là phạm vi graph dự kiến suy ra từ manifest/inventory "
                    "(899 inventory − 16 dropped_source_ways); chưa đọc trực tiếp binary .hrag "
                    "và không tuyên bố đã xác minh 883 way trong artifact thực tế."
                ),
            },
            "split_ways": split_details,
            "zone_feature_counts": {
                key: zone_feature_counts[key] for key in sorted(zone_feature_counts)
            },
        },
        "raw_sources": raw_sources_summary,
        "access": {
            "rows": len(access_rows or []),
            "ways_with_records": len(access_by_way),
            "decision_counts": {
                key: access_decision_counts[key] for key in sorted(access_decision_counts)
            },
            "inventory_access_status_counts": {
                key: count
                for key, count in sorted(
                    Counter(
                        str(row.get("access_status", "")) for row in inventory_by_id.values()
                    ).items()
                )
            },
            "buffer_only_ways_with_access_records": sorted_ids(buffer_access_rows),
            "map_access_record_status_counts": {
                key: roads_access_status_counts[key]
                for key in sorted(roads_access_status_counts)
            },
        },
        "lineage": lineage_details,
    }


def _cell(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def render_markdown(report: dict[str, Any]) -> str:
    overall = report["overall"]
    checks = report["checks"]
    scope = report["scope"]
    access = report["access"]
    lineage = report["lineage"]
    raw_sources = report["raw_sources"]
    lines = [
        "# Kiểm tra nhất quán Graph/GIS snapshot (tự động)",
        "",
        "> Sinh bởi `scripts/audit_graph_snapshot_consistency.py` (chỉ đọc, không rebuild).",
        "> Tài liệu này là bản kiểm tra tự động; báo cáo điều tra chi tiết Task 1–2 vẫn ở",
        "> `docs/reports/graph-snapshot-consistency-audit.md` và không bị ghi đè.",
        "> Output deterministic: không chứa thời gian chạy hay giá trị ngẫu nhiên.",
        "",
        "## Kết luận",
        "",
        f"- **Trạng thái toàn bộ:** `{overall['status']}`",
        f"- {overall['message']}",
        "- Quy tắc: `PASS` chỉ khi mọi kiểm tra quan trọng đã chạy và đạt; "
        "`FAIL` > `NOT_CHECKED` > `WARN` > `PASS`.",
        "",
        "## Tổng hợp trạng thái",
        "",
        "| Trạng thái | Số kiểm tra |",
        "|---|---:|",
    ]
    for status in (PASS, WARN, FAIL, NOT_CHECKED):
        lines.append(f"| `{status}` | {overall['status_counts'][status]} |")
    lines.extend(
        [
            "",
            f"- Kiểm tra FAIL quan trọng: {', '.join(overall['important_failed_checks']) or '—'}",
            f"- Kiểm tra NOT_CHECKED quan trọng: {', '.join(overall['important_not_checked_checks']) or '—'}",
            "",
            "## Chi tiết kiểm tra",
            "",
            "| ID | Nhóm | Trạng thái | Quan trọng | Ghi chú |",
            "|---|---|---|---|---|",
        ]
    )
    for item in checks:
        lines.append(
            f"| `{_cell(item['id'])}` | `{_cell(item['category'])}` | `{item['status']}` "
            f"| {'có' if item['important'] else 'không'} | {_cell(item['message'])} |"
        )

    lines.extend(
        [
            "",
            "## Phạm vi ID (không nhầm feature với OSM way)",
            "",
            "| Tập | Giá trị |",
            "|---|---:|",
            f"| Inventory rows | {scope['inventory_rows']} |",
            f"| Inventory unique ways | {scope['inventory_unique_ways']} |",
            f"| Valid GeoJSON features | {scope['valid_features']} |",
            f"| Valid GeoJSON unique ways | {scope['valid_unique_ways']} |",
            f"| Buffer-only ways | {len(scope['buffer_only_ways'])} |",
            f"| Construction/proposed bị loại khỏi graph | {len(scope['dropped_noncurrent_ways'])} |",
            f"| Graph way hiện trạng (dự kiến, suy ra từ manifest) | {scope['graph_current_way_count']} |",
            f"| Way bị split thành nhiều part | {len(scope['split_ways'])} |",
            "",
            "Lưu ý mức độ xác minh graph: "
            f"`{scope['graph_scope_verification']['method']}`; "
            f"`binary_hrag_decoded={scope['graph_scope_verification']['binary_hrag_decoded']}`. "
            "883 way là phạm vi dự kiến suy ra từ inventory − `dropped_source_ways`, "
            "**chưa xác minh trực tiếp nội dung binary `.hrag`**.",
            "",
            "Zone feature counts: "
            + ", ".join(f"`{key}`={value}" for key, value in scope["zone_feature_counts"].items()),
            "",
            "Buffer-only OSM way IDs (24):",
            "",
            "`" + ", ".join(scope["buffer_only_ways"]) + "`",
            "",
            "Construction/proposed bị graph loại (16):",
            "",
            "`" + ", ".join(scope["dropped_noncurrent_ways"]) + "`",
            "",
            "Way bị split thành nhiều feature:",
            "",
        ]
    )
    if scope["split_ways"]:
        lines.extend(["| OSM way ID | Số feature | Zone |", "|---|---:|---|"])
        for item in scope["split_ways"]:
            lines.append(
                f"| `{item['osm_way_id']}` | {item['feature_count']} "
                f"| {_cell(', '.join(item['zones']))} |"
            )
    else:
        lines.append("Không có.")

    lines.extend(
        [
            "",
            "## Access và fail-closed",
            "",
            f"- Tổng row access: {access['rows']}",
            f"- Số way inventory có access record: {access['ways_with_records']}",
            "- Phân bố decision: "
            + ", ".join(f"`{key}`={value}" for key, value in access["decision_counts"].items()),
            "- Inventory `access_status`: "
            + ", ".join(
                f"`{key}`={value}"
                for key, value in access["inventory_access_status_counts"].items()
            ),
            "- Buffer-only way có access record: "
            + (
                ", ".join(access["buffer_only_ways_with_access_records"])
                if access["buffer_only_ways_with_access_records"]
                else "0 (đúng fail-closed; map gắn `no_decision`, không phải `unknown`)"
            ),
            "- Roads GeoJSON `access_record_status`: "
            + ", ".join(
                f"`{key}`={value}"
                for key, value in access["map_access_record_status_counts"].items()
            ),
            "",
            "## Snapshot lineage (báo cáo riêng, không ép cùng snapshot ID)",
            "",
            "| Thuộc tính | Giá trị |",
            "|---|---|",
            f"| Graph XML API retrieved_at | `{_cell(lineage.get('graph_xml_retrieved_at_utc'))}` |",
            f"| Graph snapshot ID | `{_cell(lineage.get('graph_snapshot_id'))}` |",
            f"| PBF replication timestamp | `{_cell(lineage.get('gis_pbf_replication_timestamp_utc'))}` |",
            f"| PBF replication sequence | `{_cell(lineage.get('gis_pbf_replication_sequence_number'))}` |",
            f"| Boundary SHA-256 hiện tại | `{_cell(lineage.get('boundary_sha256'))}` |",
            f"| Cùng ngày lịch? | `{lineage.get('same_calendar_date')}` |",
            f"| Tuyên bố cùng snapshot nguyên tử? | `{lineage.get('atomic_single_snapshot_claimed')}` |",
            "",
            "Khác biệt scope: "
            f"graph {lineage['scope_differences']['graph_current_ways']} way hiện trạng dự kiến "
            f"(suy ra từ manifest, chưa giải mã .hrag) trên "
            f"{lineage['scope_differences']['graph_inventory_source_ways']} way inventory; "
            f"map {lineage['scope_differences']['map_valid_unique_ways']} way / "
            f"{lineage['scope_differences']['map_valid_features']} feature gồm "
            f"{lineage['scope_differences']['map_buffer_only_ways']} way buffer-only.",
            "",
            "## Nguồn raw (gitignored) và giới hạn",
            "",
            f"- Chế độ nguồn raw: `{raw_sources['mode']}` "
            f"({raw_sources['raw_checks_passed_or_failed']}/{raw_sources['raw_checks_total']} file có trên máy; "
            f"{raw_sources['raw_checks_not_checked']} kiểm tra `NOT_CHECKED`).",
            f"- {raw_sources['note']}",
            "- Phân biệt lần chạy: có raw files → checksum raw được kiểm tra trực tiếp; "
            "clean checkout không có `data/raw` → raw checks `NOT_CHECKED` và kết luận toàn bộ "
            "không thể là `PASS`.",
            "",
        ]
    )
    missing_raw_files = raw_sources.get("missing_files") or []
    if missing_raw_files:
        lines.append(
            "- File raw thiếu: "
            + ", ".join(f"`{_cell(path)}`" for path in missing_raw_files)
        )
        lines.append("")
    raw_checks = [item for item in checks if item["category"] == "raw_source"]
    if raw_checks:
        lines.extend(["| Kiểm tra | Trạng thái | Ghi chú |", "|---|---|---|"])
        for item in raw_checks:
            lines.append(f"| `{_cell(item['id'])}` | `{item['status']}` | {_cell(item['message'])} |")
    lines.extend(
        [
            "",
            "Không tự động hóa trong công cụ này (giữ ở báo cáo điều tra hoặc cần raw/tool ngoài):",
            "",
            "- Đối chiếu từng object XML/PBF ↔ inventory (cần raw source; công cụ chỉ xác minh hash raw khi có file).",
            "- Đọc trực tiếp header PBF bằng pyosmium để tái xác minh replication timestamp/sequence "
            "(hiện đọc từ manifest; raw PBF không có trong Git).",
            "- Kiểm tra chi tiết nội dung geometry sau clip/split bằng shapely.",
            "- Giải mã nhị phân `.hrag`: phạm vi 883 way hiện trạng chỉ được suy ra gián tiếp từ "
            "`roads-inventory.csv` − `dropped_source_ways`, chưa xác minh trực tiếp nội dung artifact graph.",
            "- `docs/reports/route-validity-audit.md` (chưa tồn tại trong repo).",
            "",
            "## Chạy lại",
            "",
            "```bash",
            "python scripts/audit_graph_snapshot_consistency.py",
            "```",
            "",
            "Hỗ trợ `--base-dir` và các cờ đường dẫn đầu vào/output (`--graph-manifest`, "
            "`--snapshot-manifest`, `--bbox-manifest`, `--kml-manifest`, `--map-manifest`, "
            "`--inventory`, `--access-decisions`, `--valid-geojson`, `--roads-geojson`, "
            "`--barriers-geojson`, `--boundary`, `--output-json`, `--output-md`).",
            "",
        ]
    )
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-dir", type=Path, default=Path("."), help="Base repo/data directory (default: .)")
    for flag, key, help_text in (
        ("--boundary", "boundary", "Boundary core GeoJSON"),
        ("--inventory", "inventory", "roads-inventory.csv"),
        ("--access-decisions", "access_decisions", "access-decisions.csv"),
        ("--barriers-inventory", "barriers_inventory", "barriers-inventory.csv"),
        ("--valid-geojson", "valid_geojson", "hoa-lac-valid.geojson"),
        ("--roads-geojson", "roads_geojson", "map-layers roads.geojson"),
        ("--barriers-geojson", "barriers_geojson", "map-layers barriers.geojson"),
        ("--graph-manifest", "graph_manifest", "graph manifest.json"),
        ("--snapshot-manifest", "snapshot_manifest", "OSM snapshot manifest"),
        ("--bbox-manifest", "bbox_manifest", "bbox extract manifest"),
        ("--kml-manifest", "kml_manifest", "VNU KML manifest"),
        ("--map-manifest", "map_manifest", "map layers manifest"),
        ("--output-json", "output_json", "JSON audit output"),
        ("--output-md", "output_md", "Markdown audit output"),
    ):
        parser.add_argument(flag, dest=key, type=Path, default=None, help=help_text)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    base_dir = args.base_dir
    paths: dict[str, Path] = {}
    for key in DEFAULTS:
        value = getattr(args, key, None)
        if value is None:
            paths[key] = base_dir / DEFAULTS[key]
        else:
            paths[key] = value if value.is_absolute() else Path.cwd() / value

    report = run_audit(paths, base_dir)

    output_json = paths["output_json"]
    output_md = paths["output_md"]
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_md.parent.mkdir(parents=True, exist_ok=True)
    with output_json.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    with output_md.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(render_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
