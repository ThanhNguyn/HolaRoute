#!/usr/bin/env python3
"""Export deterministic map-layer GeoJSON (roads, barriers) for Phase 6.

Sources are read-only:
- data/processed/hoa-lac-valid.geojson (geometry + osm_id/part_id/zone)
- data/derived/access-decisions.csv (3 modes x 2 directions per way)
- data/derived/roads-inventory.csv (attribute cross-check, UTF-8 BOM)
- data/derived/barriers-inventory.csv (point node / way centroid)

No access decision is ever inferred: rows keep their source decision, and
buffer-only ways without an access record are marked `no_decision`.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
VALID = ROOT / "data/processed/hoa-lac-valid.geojson"
ACCESS = ROOT / "data/derived/access-decisions.csv"
ROADS_INVENTORY = ROOT / "data/derived/roads-inventory.csv"
BARRIERS = ROOT / "data/derived/barriers-inventory.csv"
OUT_DIR = ROOT / "data/derived/map-layers"

MODES = ("foot", "motorcycle", "motorcar")
DIRECTIONS = ("forward", "backward")
DECISION_META = (
    "evidence_source",
    "reason_code",
    "review_status",
    "evidence_status",
    "review_priority",
    "related_barrier_ids",
)
CRS = {"type": "name", "properties": {"name": "urn:ogc:def:crs:OGC:1.3:CRS84"}}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize_way_id(raw: str) -> str:
    """`way/123` and `123` both map to bare `123`."""
    value = str(raw).strip()
    if value.startswith("way/"):
        value = value[4:]
    return value


def valid_lon_lat(lon: float, lat: float) -> bool:
    return (
        isinstance(lon, (int, float))
        and isinstance(lat, (int, float))
        and lon == lon
        and lat == lat
        and -180.0 <= lon <= 180.0
        and -90.0 <= lat <= 90.0
    )


def validate_linestring(coords: Any) -> bool:
    if not isinstance(coords, list) or len(coords) < 2:
        return False
    for pos in coords:
        if (
            not isinstance(pos, list)
            or len(pos) < 2
            or not valid_lon_lat(pos[0], pos[1])
        ):
            return False
    return True


def load_access(path: Path) -> dict[str, dict[str, dict[str, Any]]]:
    """Return {bare_way_id: {mode: {direction: metadata}}}."""
    access: dict[str, dict[str, dict[str, Any]]] = {}
    with path.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            way_id = normalize_way_id(row["osm_way_id"])
            mode = row["mode"]
            direction = row["direction"]
            if mode not in MODES or direction not in DIRECTIONS:
                raise ValueError(f"Unexpected mode/direction: {mode}/{direction}")
            entry = {"decision": row["decision"]}
            for key in DECISION_META:
                entry[key] = row.get(key) or None
            entry["lifecycle_status"] = row.get("lifecycle_status") or None
            slot = access.setdefault(way_id, {}).setdefault(mode, {})
            if direction in slot:
                raise ValueError(f"Duplicate access row for way {way_id} {mode} {direction}")
            slot[direction] = entry
    return access


def load_roads_inventory(path: Path) -> dict[str, dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    inventory: dict[str, dict[str, str]] = {}
    for row in rows:
        way_id = normalize_way_id(row["osm_way_id"])
        if way_id in inventory:
            raise ValueError(f"Duplicate road inventory way {way_id}")
        inventory[way_id] = row
    return inventory


def no_decision_slot(lifecycle_status: str | None = None) -> dict[str, dict[str, Any]]:
    slot: dict[str, Any] = {"decision": "no_decision"}
    for key in DECISION_META:
        slot[key] = None
    slot["lifecycle_status"] = lifecycle_status
    return slot


def build_roads(
    valid_path: Path, access_path: Path, inventory_path: Path
) -> tuple[dict[str, Any], dict[str, Any]]:
    valid = json.loads(valid_path.read_text(encoding="utf-8"))
    access = load_access(access_path)
    inventory = load_roads_inventory(inventory_path)

    features_out: list[dict[str, Any]] = []
    way_ids: set[str] = set()
    zone_counts: Counter[str] = Counter()
    features_with_access = 0
    features_without_access = 0
    decision_counts: dict[str, dict[str, dict[str, int]]] = {
        mode: {direction: Counter() for direction in DIRECTIONS}
        for mode in MODES
    }
    access_ways_used: set[str] = set()
    seen_keys: set[tuple[str, int, str]] = set()

    for feature in valid["features"]:
        props = feature["properties"]
        raw_osm_id = str(props["osm_id"])
        if not raw_osm_id.startswith("way/"):
            raise ValueError(f"Unexpected osm_id format in valid: {raw_osm_id}")
        way_id = normalize_way_id(raw_osm_id)
        part_id = int(props["part_id"])
        zone = str(props["zone"])
        key = (raw_osm_id, part_id, zone)
        if key in seen_keys:
            raise ValueError(f"Duplicate road feature key {key}")
        seen_keys.add(key)

        geometry = feature["geometry"]
        if geometry.get("type") != "LineString" or not validate_linestring(
            geometry.get("coordinates")
        ):
            raise ValueError(f"Invalid LineString geometry for {key}")

        tags = props.get("tags_json")
        if isinstance(tags, str):
            tags = json.loads(tags)
        tags = tags or {}

        inv_row = inventory.get(way_id)
        if inv_row is not None and inv_row.get("highway") != props.get("highway"):
            raise ValueError(
                f"Highway mismatch for way {way_id}: {props.get('highway')!r} vs {inv_row.get('highway')!r}"
            )
        name = tags.get("name")
        if name is None and inv_row is not None:
            name = inv_row.get("name") or None

        way_access = access.get(way_id)
        if way_access is None:
            access_record_status = "no_decision"
            features_without_access += 1
            lifecycle = None
            access_payload: dict[str, dict[str, Any]] = {}
            for mode in MODES:
                access_payload[mode] = {}
                for direction in DIRECTIONS:
                    slot = no_decision_slot(lifecycle)
                    access_payload[mode][direction] = slot
                    decision_counts[mode][direction][slot["decision"]] += 1
        else:
            for mode in MODES:
                for direction in DIRECTIONS:
                    if direction not in way_access.get(mode, {}):
                        raise ValueError(
                            f"Incomplete access record for way {way_id}: {mode}/{direction}"
                        )
            access_record_status = "records_joined"
            features_with_access += 1
            access_ways_used.add(way_id)
            lifecycle = next(
                iter(
                    way_access[mode][direction].get("lifecycle_status")
                    for mode in MODES
                    for direction in DIRECTIONS
                    if way_access[mode][direction].get("lifecycle_status")
                ),
                None,
            )
            access_payload = {
                mode: {
                    direction: dict(way_access[mode][direction])
                    for direction in DIRECTIONS
                }
                for mode in MODES
            }
            for mode in MODES:
                for direction in DIRECTIONS:
                    decision_counts[mode][direction][
                        access_payload[mode][direction]["decision"]
                    ] += 1

        out_props: dict[str, Any] = {
            "layer": "roads",
            "osm_id": raw_osm_id,
            "osm_way_id": way_id,
            "part_id": part_id,
            "zone": zone,
            "highway": props.get("highway"),
            "name": name,
            "length_m": props.get("length_m"),
            "is_clipped": props.get("is_clipped"),
            "tags_json": tags,
            "inventory_matched": inv_row is not None,
            "inventory_provenance_status": (
                inv_row.get("provenance_status") if inv_row is not None else None
            ),
            "access_record_status": access_record_status,
            "lifecycle_status": lifecycle,
            "access": access_payload,
        }
        features_out.append(
            {
                "type": "Feature",
                "properties": out_props,
                "geometry": geometry,
            }
        )
        way_ids.add(way_id)
        zone_counts[zone] += 1

    missing_access_ways = sorted(set(access) - access_ways_used)
    if missing_access_ways:
        raise ValueError(
            f"Access records without road geometry: {missing_access_ways[:5]}"
        )

    collection = {
        "type": "FeatureCollection",
        "name": "hoa-lac-roads",
        "crs": CRS,
        "features": features_out,
    }
    stats = {
        "feature_count": len(features_out),
        "unique_osm_way_ids": len(way_ids),
        "zone_feature_counts": dict(sorted(zone_counts.items())),
        "features_with_access_records": features_with_access,
        "features_without_access_records": features_without_access,
        "ways_with_access_records": len(access_ways_used),
        "ways_without_access_records": len(way_ids - access_ways_used),
        "access_record_status_counts": {
            "records_joined": features_with_access,
            "no_decision": features_without_access,
        },
        "decision_counts": {
            mode: {
                direction: dict(sorted(counts.items()))
                for direction, counts in directions.items()
            }
            for mode, directions in decision_counts.items()
        },
    }
    return collection, stats


def parse_bool(value: str) -> bool:
    lowered = str(value).strip().lower()
    if lowered == "true":
        return True
    if lowered == "false":
        return False
    raise ValueError(f"Invalid boolean value: {value!r}")


def parse_optional_int(value: str | None) -> int | None:
    if value is None or str(value).strip() == "":
        return None
    return int(str(value).strip())


def parse_optional_float(value: str | None) -> float | None:
    if value is None or str(value).strip() == "":
        return None
    return float(str(value).strip())


def parse_id_list(value: str | None) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def parse_tags(value: str | None) -> dict[str, Any]:
    if not value:
        return {}
    parsed = json.loads(value)
    return parsed if isinstance(parsed, dict) else {}


def build_barriers(path: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    features_out: list[dict[str, Any]] = []
    ids: set[str] = set()
    by_osm_type: Counter[str] = Counter()
    by_geometry_kind: Counter[str] = Counter()
    by_barrier_type: Counter[str] = Counter()
    by_in_study: Counter[str] = Counter()
    by_access_status: Counter[str] = Counter()
    by_verification_status: Counter[str] = Counter()
    by_priority: Counter[str] = Counter()
    by_relation_class: Counter[str] = Counter()

    with path.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            osm_type = row["osm_type"].strip()
            osm_id = row["osm_id"].strip()
            if osm_type not in ("node", "way"):
                raise ValueError(f"Unexpected barrier osm_type: {osm_type!r}")
            barrier_id = f"{osm_type}/{osm_id}"
            if barrier_id in ids:
                raise ValueError(f"Duplicate barrier_id: {barrier_id}")
            ids.add(barrier_id)

            lon = parse_optional_float(row["lon"])
            lat = parse_optional_float(row["lat"])
            if lon is None or lat is None or not valid_lon_lat(lon, lat):
                raise ValueError(f"Invalid barrier coordinates for {barrier_id}")

            geometry_kind = "node" if osm_type == "node" else "way_centroid"
            in_study = parse_bool(row["in_study_polygon"])
            props: dict[str, Any] = {
                "layer": "barriers",
                "barrier_id": barrier_id,
                "osm_type": osm_type,
                "osm_id": osm_id,
                "barrier_type": row["barrier_type"],
                "geometry_kind": geometry_kind,
                "lon": lon,
                "lat": lat,
                "in_study_polygon": in_study,
                "relation_class": row.get("relation_class") or None,
                "crossing_or_longitudinal": row.get("crossing_or_longitudinal") or None,
                "access_status": row.get("access_status") or None,
                "verification_status": row.get("verification_status") or None,
                "field_verification_priority": row.get("field_verification_priority") or None,
                "potential_impact_foot": row.get("potential_impact_foot") or None,
                "potential_impact_motorcycle": row.get("potential_impact_motorcycle") or None,
                "potential_impact_motorcar": row.get("potential_impact_motorcar") or None,
                "related_highway_way_ids": parse_id_list(row.get("related_highway_way_ids")),
                "containing_way_ids": parse_id_list(row.get("containing_way_ids")),
                "nearest_highway_way_id": row.get("nearest_highway_way_id") or None,
                "nearest_highway_distance_m": parse_optional_float(
                    row.get("nearest_highway_distance_m")
                ),
                "spatial_link_method": row.get("spatial_link_method") or None,
                "node_count": parse_optional_int(row.get("node_count")),
                "length_m": parse_optional_float(row.get("length_m")),
                "version": parse_optional_int(row.get("version")),
                "timestamp_utc": row.get("timestamp_utc") or None,
                "notes": row.get("notes") or None,
                "tags": parse_tags(row.get("raw_tags_json")),
            }
            features_out.append(
                {
                    "type": "Feature",
                    "properties": props,
                    "geometry": {
                        "type": "Point",
                        "coordinates": [lon, lat],
                    },
                }
            )
            by_osm_type[osm_type] += 1
            by_geometry_kind[geometry_kind] += 1
            by_barrier_type[row["barrier_type"]] += 1
            by_in_study["true" if in_study else "false"] += 1
            by_access_status[str(props["access_status"])] += 1
            by_verification_status[str(props["verification_status"])] += 1
            by_priority[str(props["field_verification_priority"])] += 1
            by_relation_class[str(props["relation_class"])] += 1

    collection = {
        "type": "FeatureCollection",
        "name": "hoa-lac-barriers",
        "crs": CRS,
        "features": features_out,
    }
    stats = {
        "feature_count": len(features_out),
        "unique_barrier_ids": len(ids),
        "by_osm_type": dict(sorted(by_osm_type.items())),
        "by_geometry_kind": dict(sorted(by_geometry_kind.items())),
        "by_barrier_type": dict(sorted(by_barrier_type.items())),
        "by_in_study_polygon": dict(sorted(by_in_study.items())),
        "by_access_status": dict(sorted(by_access_status.items())),
        "by_verification_status": dict(sorted(by_verification_status.items())),
        "by_field_verification_priority": dict(sorted(by_priority.items())),
        "by_relation_class": dict(sorted(by_relation_class.items())),
    }
    return collection, stats


def write_json(path: Path, payload: Any, *, compact: bool = False) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    if compact:
        text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    else:
        text = json.dumps(payload, ensure_ascii=False, indent=2)
    path.write_text(text + "\n", encoding="utf-8", newline="\n")
    return hashlib.sha256((text + "\n").encode("utf-8")).hexdigest()


def export_map_layers(
    valid_path: Path = VALID,
    access_path: Path = ACCESS,
    inventory_path: Path = ROADS_INVENTORY,
    barriers_path: Path = BARRIERS,
    out_dir: Path = OUT_DIR,
) -> dict[str, Any]:
    roads, road_stats = build_roads(valid_path, access_path, inventory_path)
    barriers, barrier_stats = build_barriers(barriers_path)

    roads_path = out_dir / "roads.geojson"
    barriers_path_out = out_dir / "barriers.geojson"
    manifest_path = out_dir / "manifest.json"

    roads_sha = write_json(roads_path, roads, compact=True)
    barriers_sha = write_json(barriers_path_out, barriers, compact=True)

    inputs = {
        "valid_geojson": valid_path,
        "access_decisions_csv": access_path,
        "roads_inventory_csv": inventory_path,
        "barriers_inventory_csv": barriers_path,
    }
    manifest: dict[str, Any] = {
        "schema_version": 1,
        "generator": "scripts/export_map_layers.py",
        "deterministic": True,
        "crs": "WGS84 / EPSG:4326 ([lon, lat])",
        "sources": {
            name: {
                "path": path.resolve().relative_to(ROOT).as_posix()
                if path.resolve().is_relative_to(ROOT)
                else str(path),
                "sha256": sha256(path),
            }
            for name, path in inputs.items()
        },
        "outputs": {
            "roads": {
                "path": "roads.geojson",
                "sha256": roads_sha,
                "feature_count": road_stats["feature_count"],
            },
            "barriers": {
                "path": "barriers.geojson",
                "sha256": barriers_sha,
                "feature_count": barrier_stats["feature_count"],
            },
        },
        "roads": road_stats,
        "barriers": barrier_stats,
    }
    write_json(manifest_path, manifest)
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--valid", default=str(VALID))
    parser.add_argument("--access", default=str(ACCESS))
    parser.add_argument("--roads-inventory", default=str(ROADS_INVENTORY))
    parser.add_argument("--barriers", default=str(BARRIERS))
    parser.add_argument("--out-dir", default=str(OUT_DIR))
    args = parser.parse_args(argv)

    manifest = export_map_layers(
        valid_path=Path(args.valid),
        access_path=Path(args.access),
        inventory_path=Path(args.roads_inventory),
        barriers_path=Path(args.barriers),
        out_dir=Path(args.out_dir),
    )
    print(
        "Wrote map layers: "
        f"roads={manifest['roads']['feature_count']} features, "
        f"barriers={manifest['barriers']['feature_count']} features"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
