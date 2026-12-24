from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

from shapely.geometry import shape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.export_map_layers import (  # noqa: E402
    export_map_layers,
    normalize_way_id,
)

LAYERS = ROOT / "data/derived/map-layers"
MODES = ("foot", "motorcycle", "motorcar")
DIRECTIONS = ("forward", "backward")
ACCESS_COLUMNS = [
    "osm_way_id",
    "highway",
    "lifecycle_status",
    "mode",
    "direction",
    "decision",
    "evidence_source",
    "reason_code",
    "review_status",
    "evidence_status",
    "review_priority",
    "related_barrier_ids",
    "raw_tags_json",
]
INVENTORY_COLUMNS = [
    "osm_way_id",
    "highway",
    "name",
    "provenance_status",
    "access_status",
]
BARRIER_COLUMNS = [
    "osm_type",
    "osm_id",
    "barrier_type",
    "raw_tags_json",
    "version",
    "timestamp_utc",
    "lon",
    "lat",
    "node_count",
    "length_m",
    "in_study_polygon",
    "containing_way_ids",
    "related_highway_way_ids",
    "nearest_highway_way_id",
    "nearest_highway_distance_m",
    "spatial_link_method",
    "relation_class",
    "crossing_or_longitudinal",
    "relation_details_json",
    "potential_impact_foot",
    "potential_impact_motorcycle",
    "potential_impact_motorcar",
    "access_status",
    "verification_status",
    "field_verification_priority",
    "notes",
]


def write_csv(path: Path, columns: list[str], rows: list[dict[str, str]], bom: bool = False) -> None:
    encoding = "utf-8-sig" if bom else "utf-8"
    with path.open("w", encoding=encoding, newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def make_fixture(tmp_path: Path) -> dict[str, Path]:
    valid = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "osm_id": "way/100",
                    "part_id": 0,
                    "zone": "core",
                    "highway": "residential",
                    "tags_json": {"highway": "residential", "name": "Road A"},
                    "length_m": 10.0,
                    "is_clipped": False,
                },
                "geometry": {"type": "LineString", "coordinates": [[105.5, 21.0], [105.51, 21.0]]},
            },
            {
                "type": "Feature",
                "properties": {
                    "osm_id": "way/100",
                    "part_id": 1,
                    "zone": "buffer",
                    "highway": "residential",
                    "tags_json": {"highway": "residential", "name": "Road A"},
                    "length_m": 20.0,
                    "is_clipped": True,
                },
                "geometry": {"type": "LineString", "coordinates": [[105.52, 21.0], [105.53, 21.0]]},
            },
            {
                "type": "Feature",
                "properties": {
                    "osm_id": "way/200",
                    "part_id": 0,
                    "zone": "buffer",
                    "highway": "construction",
                    "tags_json": {"highway": "construction"},
                    "length_m": 30.0,
                    "is_clipped": False,
                },
                "geometry": {"type": "LineString", "coordinates": [[105.54, 21.0], [105.55, 21.0]]},
            },
        ],
    }
    valid_path = tmp_path / "valid.geojson"
    valid_path.write_text(json.dumps(valid), encoding="utf-8")

    access_rows = []
    for mode in MODES:
        for direction in DIRECTIONS:
            access_rows.append(
                {
                    "osm_way_id": "100",
                    "highway": "residential",
                    "lifecycle_status": "existing_osm_tagged",
                    "mode": mode,
                    "direction": direction,
                    "decision": "unknown",
                    "evidence_source": "E0:test",
                    "reason_code": "NO_E2_EVIDENCE_DEFAULT_UNKNOWN",
                    "review_status": "pending",
                    "evidence_status": "osm_only",
                    "review_priority": "P3",
                    "related_barrier_ids": "",
                    "raw_tags_json": "{}",
                }
            )
    access_path = tmp_path / "access.csv"
    write_csv(access_path, ACCESS_COLUMNS, access_rows)

    inventory_path = tmp_path / "roads.csv"
    write_csv(
        inventory_path,
        INVENTORY_COLUMNS,
        [
            {
                "osm_way_id": "100",
                "highway": "residential",
                "name": "Road A",
                "provenance_status": "osm_only",
                "access_status": "unknown",
            }
        ],
        bom=True,
    )

    barrier_rows = [
        {
            "osm_type": "node",
            "osm_id": "5",
            "barrier_type": "gate",
            "raw_tags_json": '{"barrier":"gate"}',
            "version": "1",
            "timestamp_utc": "2026-01-01T00:00:00Z",
            "lon": "105.50",
            "lat": "21.00",
            "node_count": "",
            "length_m": "",
            "in_study_polygon": "true",
            "containing_way_ids": "",
            "related_highway_way_ids": "100",
            "nearest_highway_way_id": "100",
            "nearest_highway_distance_m": "0.00",
            "spatial_link_method": "shared_node_vertex_on_highway_way",
            "relation_class": "crossing_on_highway",
            "crossing_or_longitudinal": "crossing",
            "relation_details_json": "[]",
            "potential_impact_foot": "may_block_if_closed_or_locked_unverified",
            "potential_impact_motorcycle": "may_block_if_closed_or_locked_unverified",
            "potential_impact_motorcar": "may_block_if_closed_or_locked_unverified",
            "access_status": "unknown",
            "verification_status": "osm_tag_spatial_link_unverified",
            "field_verification_priority": "P1",
            "notes": "cue only",
        },
        {
            "osm_type": "way",
            "osm_id": "7",
            "barrier_type": "kerb",
            "raw_tags_json": '{"barrier":"kerb"}',
            "version": "2",
            "timestamp_utc": "2026-01-02T00:00:00Z",
            "lon": "105.51",
            "lat": "21.01",
            "node_count": "4",
            "length_m": "12.5",
            "in_study_polygon": "false",
            "containing_way_ids": "100,101",
            "related_highway_way_ids": "",
            "nearest_highway_way_id": "",
            "nearest_highway_distance_m": "",
            "spatial_link_method": "",
            "relation_class": "longitudinal",
            "crossing_or_longitudinal": "longitudinal",
            "relation_details_json": "[]",
            "potential_impact_foot": "unlikely_to_block_unverified",
            "potential_impact_motorcycle": "unlikely_to_block_unverified",
            "potential_impact_motorcar": "unlikely_to_block_unverified",
            "access_status": "unknown",
            "verification_status": "osm_tag_spatial_link_unverified",
            "field_verification_priority": "P3",
            "notes": "",
        },
    ]
    barriers_path = tmp_path / "barriers.csv"
    write_csv(barriers_path, BARRIER_COLUMNS, barrier_rows)
    return {
        "valid": valid_path,
        "access": access_path,
        "inventory": inventory_path,
        "barriers": barriers_path,
        "out": tmp_path / "out",
    }


def test_normalize_way_id() -> None:
    assert normalize_way_id("way/123") == "123"
    assert normalize_way_id("123") == "123"


def test_export_join_and_no_decision_behavior(tmp_path: Path) -> None:
    paths = make_fixture(tmp_path)
    manifest = export_map_layers(
        valid_path=paths["valid"],
        access_path=paths["access"],
        inventory_path=paths["inventory"],
        barriers_path=paths["barriers"],
        out_dir=paths["out"],
    )
    roads = json.loads((paths["out"] / "roads.geojson").read_text(encoding="utf-8"))
    assert len(roads["features"]) == 3
    assert manifest["roads"]["unique_osm_way_ids"] == 2
    assert manifest["roads"]["ways_with_access_records"] == 1
    assert manifest["roads"]["ways_without_access_records"] == 1

    # Same way in core and buffer stays two distinct features with original geometry.
    core, buffer_part = roads["features"][0], roads["features"][1]
    assert core["properties"]["zone"] == "core"
    assert core["properties"]["part_id"] == 0
    assert buffer_part["properties"]["zone"] == "buffer"
    assert buffer_part["properties"]["part_id"] == 1
    assert core["geometry"]["coordinates"] != buffer_part["geometry"]["coordinates"]
    for feature in (core, buffer_part):
        assert feature["properties"]["osm_id"] == "way/100"
        assert feature["properties"]["access_record_status"] == "records_joined"
        for mode in MODES:
            for direction in DIRECTIONS:
                slot = feature["properties"]["access"][mode][direction]
                assert slot["decision"] == "unknown"
                assert slot["review_status"] == "pending"
                assert slot["evidence_status"] == "osm_only"

    buffer_only = roads["features"][2]
    assert buffer_only["properties"]["access_record_status"] == "no_decision"
    assert buffer_only["properties"]["inventory_matched"] is False
    for mode in MODES:
        for direction in DIRECTIONS:
            slot = buffer_only["properties"]["access"][mode][direction]
            assert slot["decision"] == "no_decision"
            assert slot["review_status"] is None

    barriers = json.loads((paths["out"] / "barriers.geojson").read_text(encoding="utf-8"))
    assert len(barriers["features"]) == 2
    node, way = barriers["features"]
    assert node["properties"]["barrier_id"] == "node/5"
    assert node["properties"]["geometry_kind"] == "node"
    assert node["geometry"] == {"type": "Point", "coordinates": [105.5, 21.0]}
    assert way["properties"]["barrier_id"] == "way/7"
    assert way["properties"]["geometry_kind"] == "way_centroid"
    assert way["properties"]["length_m"] == 12.5
    assert way["properties"]["node_count"] == 4
    assert way["properties"]["related_highway_way_ids"] == []
    assert way["properties"]["containing_way_ids"] == ["100", "101"]
    assert way["properties"]["in_study_polygon"] is False


def test_export_is_deterministic(tmp_path: Path) -> None:
    paths = make_fixture(tmp_path)
    kwargs = {
        "valid_path": paths["valid"],
        "access_path": paths["access"],
        "inventory_path": paths["inventory"],
        "barriers_path": paths["barriers"],
        "out_dir": paths["out"],
    }
    export_map_layers(**kwargs)
    first = {
        name: (paths["out"] / name).read_bytes()
        for name in ("roads.geojson", "barriers.geojson", "manifest.json")
    }
    export_map_layers(**kwargs)
    second = {
        name: (paths["out"] / name).read_bytes()
        for name in ("roads.geojson", "barriers.geojson", "manifest.json")
    }
    assert first == second


def test_real_export_counts_and_invariants() -> None:
    manifest = json.loads((LAYERS / "manifest.json").read_text(encoding="utf-8"))
    roads = json.loads((LAYERS / "roads.geojson").read_text(encoding="utf-8"))
    barriers = json.loads((LAYERS / "barriers.geojson").read_text(encoding="utf-8"))

    assert manifest["roads"]["feature_count"] == 944
    assert manifest["roads"]["unique_osm_way_ids"] == 923
    assert manifest["roads"]["ways_with_access_records"] == 899
    assert manifest["roads"]["ways_without_access_records"] == 24
    assert manifest["roads"]["features_with_access_records"] == 917
    assert manifest["roads"]["features_without_access_records"] == 27
    assert len(roads["features"]) == 944

    way_ids = set()
    keys = set()
    with_access = 0
    without_access = 0
    for feature in roads["features"]:
        props = feature["properties"]
        way_ids.add(normalize_way_id(props["osm_id"]))
        key = (props["osm_id"], props["part_id"], props["zone"])
        assert key not in keys
        keys.add(key)
        geom = shape(feature["geometry"])
        assert geom.is_valid and not geom.is_empty
        assert geom.geom_type == "LineString"
        assert feature["properties"]["osm_id"].startswith("way/")
        for mode in MODES:
            for direction in DIRECTIONS:
                slot = props["access"][mode][direction]
                assert slot["decision"] in ("unknown", "no_decision")
                assert slot["decision"] not in ("allowed", "prohibited")
                if props["access_record_status"] == "records_joined":
                    assert slot["decision"] == "unknown"
                    assert slot["review_status"] == "pending"
                    assert slot["evidence_status"] == "osm_only"
                else:
                    assert slot["decision"] == "no_decision"
        if props["access_record_status"] == "records_joined":
            with_access += 1
        else:
            without_access += 1
            assert props["zone"] == "buffer"
    assert len(way_ids) == 923
    assert with_access == 917
    assert without_access == 27
    assert manifest["roads"]["decision_counts"]["foot"]["forward"] == {
        "no_decision": 27,
        "unknown": 917,
    }

    assert manifest["barriers"]["feature_count"] == 1704
    assert len(barriers["features"]) == 1704
    barrier_ids = set()
    for feature in barriers["features"]:
        props = feature["properties"]
        barrier_ids.add(props["barrier_id"])
        assert props["barrier_id"] == f"{props['osm_type']}/{props['osm_id']}"
        assert props["geometry_kind"] in ("node", "way_centroid")
        assert props["geometry_kind"] == (
            "node" if props["osm_type"] == "node" else "way_centroid"
        )
        point = shape(feature["geometry"])
        assert point.is_valid and not point.is_empty
        assert point.geom_type == "Point"
        lon, lat = feature["geometry"]["coordinates"]
        assert props["lon"] == lon and props["lat"] == lat
        assert -180.0 <= lon <= 180.0 and -90.0 <= lat <= 90.0
        assert 105.0 < lon < 106.0 and 20.0 < lat < 22.0
        assert props["access_status"] == "unknown"
        assert props["verification_status"] == "osm_tag_spatial_link_unverified"
        for field in (
            "in_study_polygon",
            "barrier_type",
            "field_verification_priority",
            "relation_class",
        ):
            assert field in props
    assert len(barrier_ids) == 1704
