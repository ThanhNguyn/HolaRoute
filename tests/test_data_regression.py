from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import networkx as nx
import pandas as pd
import pytest
from shapely.geometry import LineString, box
from shapely.prepared import prep

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.graph.build import build_graph as build_engine_graph  # noqa: E402
from engine.graph.build import load_inventory_ways  # noqa: E402
from scripts import validate_gis  # noqa: E402
from scripts.clip_study_area import clip_way  # noqa: E402
from scripts.export_map_layers import (  # noqa: E402
    build_roads,
    load_access,
    load_roads_inventory,
    normalize_way_id,
)

MODES = ("foot", "motorcycle", "motorcar")
DIRECTIONS = ("forward", "backward")
ACCESS_FIELDS = [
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
INVENTORY_FIELDS = ["osm_way_id", "highway", "name", "provenance_status", "access_status"]


def write_csv(path: Path, fields: list[str], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_valid(path: Path, features: list[dict[str, Any]]) -> None:
    path.write_text(
        json.dumps({"type": "FeatureCollection", "features": features}),
        encoding="utf-8",
    )


def access_row(way_id: str, mode: str, direction: str, **overrides: Any) -> dict[str, Any]:
    row: dict[str, Any] = {
        "osm_way_id": way_id,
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
    row.update(overrides)
    return row


def all_access_rows(way_id: str, **overrides: Any) -> list[dict[str, Any]]:
    return [
        access_row(way_id, mode, direction, **overrides)
        for mode in MODES
        for direction in DIRECTIONS
    ]


def inventory_row(way_id: str, **overrides: Any) -> dict[str, Any]:
    row: dict[str, Any] = {
        "osm_way_id": way_id,
        "highway": "residential",
        "name": "Road A",
        "provenance_status": "osm_only",
        "access_status": "unknown",
    }
    row.update(overrides)
    return row


def road_feature(
    osm_id: str = "way/42",
    *,
    coordinates: list[list[float]] | None = None,
    part_id: int = 0,
    zone: str = "core",
    highway: str = "residential",
    tags: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "type": "Feature",
        "properties": {
            "osm_id": osm_id,
            "part_id": part_id,
            "zone": zone,
            "highway": highway,
            "tags_json": tags or {"highway": highway},
            "length_m": 10.0,
            "is_clipped": False,
        },
        "geometry": {
            "type": "LineString",
            "coordinates": coordinates or [[105.5, 21.0], [105.501, 21.0]],
        },
    }


def validate_id_issues(osm_id: Any) -> set[str]:
    row = pd.Series(
        {
            "osm_id": osm_id,
            "part_id": 0,
            "zone": "core",
            "highway": "residential",
            "tags_json": json.dumps({"highway": "residential"}),
            "orig_wkt": "LINESTRING (105.5 21.0, 105.6 21.0)",
            "is_clipped": False,
            "length_m": 10.0,
        }
    )
    return {issue.code for issue in validate_gis.validate_attributes(row)}


def run_graph_builder(tmp_path: Path, features: list[dict[str, Any]]) -> tuple[nx.MultiDiGraph, dict[str, Any]]:
    source = tmp_path / "roads.geojson"
    write_valid(source, features)
    output = tmp_path / "roads.graphml"
    summary_path = tmp_path / "summary.json"
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "build_graph_from_geojson.py"),
            "--input",
            str(source),
            "--output",
            str(output),
            "--summary",
            str(summary_path),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert result.returncode == 0, result.stderr
    return nx.read_graphml(output), json.loads(summary_path.read_text(encoding="utf-8"))


# B. ID join and data integrity


def test_way_prefix_joins_valid_access_and_inventory(tmp_path: Path) -> None:
    valid = tmp_path / "valid.geojson"
    write_valid(valid, [road_feature("way/42")])
    inventory = tmp_path / "inventory.csv"
    write_csv(inventory, INVENTORY_FIELDS, [inventory_row("way/42")])
    access = tmp_path / "access.csv"
    write_csv(access, ACCESS_FIELDS, all_access_rows("42"))

    roads, stats = build_roads(valid, access, inventory)

    feature = roads["features"][0]
    props = feature["properties"]
    assert props["osm_id"] == "way/42"
    assert props["osm_way_id"] == "42"
    assert props["inventory_matched"] is True
    assert props["inventory_provenance_status"] == "osm_only"
    assert props["access_record_status"] == "records_joined"
    assert props["access"]["foot"]["forward"]["decision"] == "unknown"
    assert props["access"]["foot"]["forward"]["review_status"] == "pending"
    assert stats["feature_count"] == 1
    assert stats["unique_osm_way_ids"] == 1
    assert stats["ways_with_access_records"] == 1
    assert stats["ways_without_access_records"] == 0


def test_namespaced_and_malformed_way_ids_are_rejected(tmp_path: Path) -> None:
    assert normalize_way_id("way/42") == "42"
    assert normalize_way_id("42") == "42"
    assert normalize_way_id("osm:way/42") == "osm:way/42"

    valid = tmp_path / "valid.geojson"
    write_valid(valid, [road_feature("osm:way/42")])
    inventory = tmp_path / "inventory.csv"
    write_csv(inventory, INVENTORY_FIELDS, [inventory_row("42")])
    access = tmp_path / "access.csv"
    write_csv(access, ACCESS_FIELDS, all_access_rows("42"))
    with pytest.raises(ValueError, match="Unexpected osm_id format"):
        build_roads(valid, access, inventory)

    write_valid(valid, [road_feature("way/42")])
    write_csv(access, ACCESS_FIELDS, all_access_rows("osm:way/42"))
    with pytest.raises(ValueError, match="Access records without road geometry"):
        build_roads(valid, access, inventory)

    assert "invalid_osm_id" not in validate_id_issues("way/42")
    for bad_id in ("osm:way/42", "way/abc", "42", "way/42/1"):
        assert "invalid_osm_id" in validate_id_issues(bad_id), bad_id


def test_missing_access_record_stays_no_decision_and_incomplete_record_fails(
    tmp_path: Path,
) -> None:
    valid = tmp_path / "valid.geojson"
    write_valid(valid, [road_feature("way/42")])
    inventory = tmp_path / "inventory.csv"
    write_csv(inventory, INVENTORY_FIELDS, [inventory_row("42")])
    empty_access = tmp_path / "empty-access.csv"
    write_csv(empty_access, ACCESS_FIELDS, [])

    roads, stats = build_roads(valid, empty_access, inventory)

    props = roads["features"][0]["properties"]
    assert props["inventory_matched"] is True
    assert props["access_record_status"] == "no_decision"
    assert props["lifecycle_status"] is None
    for mode in MODES:
        for direction in DIRECTIONS:
            slot = props["access"][mode][direction]
            assert slot["decision"] == "no_decision"
            assert slot["lifecycle_status"] is None
    assert stats["ways_without_access_records"] == 1
    assert stats["features_without_access_records"] == 1
    assert stats["decision_counts"]["foot"]["forward"] == {"no_decision": 1}

    incomplete_rows = [
        row
        for row in all_access_rows("42")
        if not (row["mode"] == "foot" and row["direction"] == "forward")
    ]
    incomplete_access = tmp_path / "incomplete-access.csv"
    write_csv(incomplete_access, ACCESS_FIELDS, incomplete_rows)
    with pytest.raises(ValueError, match="Incomplete access record for way 42: foot/forward"):
        build_roads(valid, incomplete_access, inventory)


def test_duplicate_access_and_inventory_rows_are_rejected(tmp_path: Path) -> None:
    duplicate_access = tmp_path / "duplicate-access.csv"
    rows = all_access_rows("42")
    rows.append(access_row("42", "foot", "forward"))
    write_csv(duplicate_access, ACCESS_FIELDS, rows)
    with pytest.raises(ValueError, match="Duplicate access row for way 42 foot forward"):
        load_access(duplicate_access)

    duplicate_inventory = tmp_path / "duplicate-inventory.csv"
    write_csv(duplicate_inventory, INVENTORY_FIELDS, [inventory_row("42"), inventory_row("42")])
    with pytest.raises(ValueError, match="Duplicate road inventory way 42"):
        load_roads_inventory(duplicate_inventory)


def test_way_without_inventory_is_not_matched_and_orphan_access_is_rejected(
    tmp_path: Path,
) -> None:
    valid = tmp_path / "valid.geojson"
    write_valid(valid, [road_feature("way/200", zone="buffer")])
    inventory = tmp_path / "inventory.csv"
    write_csv(inventory, INVENTORY_FIELDS, [inventory_row("100")])
    access = tmp_path / "access.csv"
    write_csv(access, ACCESS_FIELDS, all_access_rows("200"))

    roads, stats = build_roads(valid, access, inventory)

    props = roads["features"][0]["properties"]
    assert props["osm_way_id"] == "200"
    assert props["inventory_matched"] is False
    assert props["inventory_provenance_status"] is None
    assert props["access_record_status"] == "records_joined"
    assert stats["unique_osm_way_ids"] == 1
    assert stats["features_without_access_records"] == 0

    orphan_access = tmp_path / "orphan-access.csv"
    write_csv(orphan_access, ACCESS_FIELDS, all_access_rows("99"))
    with pytest.raises(ValueError, match="Access records without road geometry"):
        build_roads(valid, orphan_access, inventory)


def test_duplicate_feature_key_rejected_while_split_parts_stay_one_way(
    tmp_path: Path,
) -> None:
    valid = tmp_path / "valid.geojson"
    parts = [
        road_feature("way/42", part_id=0, zone="core"),
        road_feature(
            "way/42",
            coordinates=[[105.51, 21.0], [105.52, 21.0]],
            part_id=1,
            zone="buffer",
        ),
    ]
    write_valid(valid, parts)
    inventory = tmp_path / "inventory.csv"
    write_csv(inventory, INVENTORY_FIELDS, [inventory_row("42")])
    access = tmp_path / "access.csv"
    write_csv(access, ACCESS_FIELDS, all_access_rows("42"))

    roads, stats = build_roads(valid, access, inventory)

    assert len(roads["features"]) == 2
    assert stats["feature_count"] == 2
    assert stats["unique_osm_way_ids"] == 1
    assert {(f["properties"]["part_id"], f["properties"]["zone"]) for f in roads["features"]} == {
        (0, "core"),
        (1, "buffer"),
    }
    assert all(
        f["properties"]["access_record_status"] == "records_joined"
        for f in roads["features"]
    )

    write_valid(valid, [parts[0], parts[0]])
    with pytest.raises(ValueError, match="Duplicate road feature key"):
        build_roads(valid, access, inventory)


# C. Geometry and topology-related data validation


def _issue_codes(issues: list[validate_gis.Issue]) -> set[str]:
    return {issue.code for issue in issues}


def test_validate_gis_reports_missing_malformed_and_invalid_coordinates() -> None:
    missing_issues, can_project = validate_gis.validate_geometry(None)
    assert "missing_geometry" in _issue_codes(missing_issues)
    assert can_project is False

    for line, expected_code in (
        (LineString([(float("nan"), 21.0), (105.6, 21.0)]), "non_finite_coordinate"),
        (LineString([(105.5, float("inf")), (105.6, 21.0)]), "non_finite_coordinate"),
        (LineString([(105.5, 21.0), (105.6, 91.0)]), "coordinate_out_of_wgs84"),
        (LineString([(105.5, 21.0), (105.6, 105.6)]), "coordinate_out_of_wgs84"),
        (
            LineString([(105.5, 21.0), (105.5, 21.0), (105.6, 21.0)]),
            "consecutive_duplicate_point",
        ),
    ):
        issues, projectable = validate_gis.validate_geometry(line)
        assert expected_code in _issue_codes(issues), (expected_code, issues)
        if expected_code != "consecutive_duplicate_point":
            assert projectable is False


@pytest.mark.parametrize(
    "geometry",
    [
        {"type": "Point", "coordinates": [105.5, 21.0]},
        {"type": "LineString"},
        {"type": "LineString", "coordinates": []},
        {"type": "LineString", "coordinates": [[105.5, 21.0]]},
        {"type": "LineString", "coordinates": [[105.5, 21.0], [float("nan"), 21.0]]},
        {"type": "LineString", "coordinates": [[105.5, 21.0], [105.6, float("inf")]]},
        {"type": "LineString", "coordinates": [[105.5, 21.0], [105.6, 105.6]]},
        {"type": "LineString", "coordinates": [["bad", 21.0], [105.6, 21.0]]},
    ],
)
def test_export_map_layers_rejects_malformed_geometry(
    tmp_path: Path, geometry: dict[str, Any]
) -> None:
    valid = tmp_path / "valid.geojson"
    feature = road_feature("way/42")
    feature["geometry"] = geometry
    write_valid(valid, [feature])
    inventory = tmp_path / "inventory.csv"
    write_csv(inventory, INVENTORY_FIELDS, [inventory_row("42")])
    access = tmp_path / "access.csv"
    write_csv(access, ACCESS_FIELDS, all_access_rows("42"))

    with pytest.raises(ValueError, match="Invalid LineString geometry"):
        build_roads(valid, access, inventory)


def test_clip_way_multizone_keeps_source_provenance() -> None:
    core = box(0, 0, 10, 10)
    buffer = box(10, -1, 20, 11)
    line = LineString([(5, 5), (15, 5)])
    tags = {"highway": "residential", "name": "Road A"}

    rows = clip_way(
        way_id=123,
        tags=tags,
        orig_geom=line,
        core_geom=core,
        buffer_geom=buffer,
        prepared_core=prep(core),
        prepared_buffer=prep(buffer),
    )

    assert [(r["osm_id"], r["part_id"], r["zone"]) for r in rows] == [
        ("way/123", 0, "core"),
        ("way/123", 1, "buffer"),
    ]
    for row in rows:
        assert row["orig_wkt"] == line.wkt
        assert row["tags_json"] == json.dumps(tags, ensure_ascii=False, separators=(",", ":"))
        assert row["highway"] == "residential"
        assert row["is_clipped"] is True
        assert row["inside_core"] is False
        assert row["inside_buffer"] is False
    assert rows[0]["geometry"].equals(LineString([(5, 5), (10, 5)]))
    assert rows[1]["geometry"].equals(LineString([(10, 5), (15, 5)]))


def test_clip_way_multipart_same_zone_keeps_identity_and_distinct_part_ids() -> None:
    core = box(0, 0, 10, 10).difference(box(2, 2, 8, 10))
    buffer = box(-1, -1, -0.5, -0.5)
    line = LineString([(-1, 8), (11, 8)])
    tags = {"highway": "path"}

    rows = clip_way(
        way_id=55,
        tags=tags,
        orig_geom=line,
        core_geom=core,
        buffer_geom=buffer,
        prepared_core=prep(core),
        prepared_buffer=prep(buffer),
    )

    assert [(r["osm_id"], r["part_id"], r["zone"]) for r in rows] == [
        ("way/55", 0, "core"),
        ("way/55", 1, "core"),
    ]
    assert all(r["orig_wkt"] == line.wkt for r in rows)
    assert rows[0]["geometry"].equals(LineString([(0, 8), (2, 8)]))
    assert rows[1]["geometry"].equals(LineString([(8, 8), (10, 8)]))


def test_clip_way_inside_core_is_not_clipped() -> None:
    core = box(0, 0, 10, 10)
    buffer = box(10, -1, 20, 11)
    line = LineString([(2, 2), (4, 2)])

    rows = clip_way(
        way_id=7,
        tags={"highway": "service"},
        orig_geom=line,
        core_geom=core,
        buffer_geom=buffer,
        prepared_core=prep(core),
        prepared_buffer=prep(buffer),
    )

    assert len(rows) == 1
    assert (rows[0]["osm_id"], rows[0]["part_id"], rows[0]["zone"]) == ("way/7", 0, "core")
    assert rows[0]["is_clipped"] is False
    assert rows[0]["inside_core"] is True
    assert rows[0]["inside_buffer"] is False
    assert rows[0]["orig_wkt"] == line.wkt


def test_graph_feature_parts_and_edges_are_distinct_identities(tmp_path: Path) -> None:
    tags = {"highway": "residential", "oneway": "yes"}
    features = [
        road_feature(
            "way/77",
            coordinates=[[105.0, 21.0], [105.001, 21.0]],
            part_id=0,
            zone="core",
            tags=tags,
        ),
        road_feature(
            "way/77",
            coordinates=[[105.001, 21.0], [105.002, 21.0]],
            part_id=1,
            zone="buffer",
            tags=tags,
        ),
    ]

    graph, summary = run_graph_builder(tmp_path, features)

    assert summary["nodes"] == 3
    assert summary["edges"] == 2
    assert summary["unique_osm_ways"] == 1
    edge_props = [data for _, _, data in graph.edges(data=True)]
    assert {data["osm_id"] for data in edge_props} == {"way/77"}
    assert {(int(data["part_id"]), data["zone"]) for data in edge_props} == {
        (0, "core"),
        (1, "buffer"),
    }


def test_crossing_features_without_shared_endpoint_stay_disconnected(
    tmp_path: Path,
) -> None:
    features = [
        road_feature(
            "way/1",
            coordinates=[[105.0, 21.0], [105.002, 21.0]],
            tags={"highway": "residential"},
        ),
        road_feature(
            "way/2",
            coordinates=[[105.001, 20.999], [105.001, 21.001]],
            tags={"highway": "residential"},
        ),
    ]

    graph, summary = run_graph_builder(tmp_path, features)

    assert summary["nodes"] == 4
    assert summary["edges"] == 4
    assert summary["weakly_connected_components"] == 2
    assert "105.0010000,21.0000000" not in graph.nodes


# D. Lifecycle and graph inclusion/exclusion


def test_real_inventory_graph_excludes_construction_and_proposed_and_matches_manifest() -> None:
    manifest = json.loads(
        (ROOT / "data/processed/graphs/manifest.json").read_text(encoding="utf-8")
    )
    inventory_path = ROOT / "data/derived/roads-inventory.csv"
    with inventory_path.open(encoding="utf-8-sig", newline="") as handle:
        inventory_rows = list(csv.DictReader(handle))
    noncurrent = {
        row["osm_way_id"]: row["highway"]
        for row in inventory_rows
        if row["highway"] in ("construction", "proposed")
    }
    assert Counter(noncurrent.values()) == {"construction": 11, "proposed": 5}

    ways, _ = load_inventory_ways(inventory_path)
    result = build_engine_graph(
        ways,
        dataset_id=manifest["dataset_id"],
        snapshot_id=manifest["snapshot_id"],
    )
    graph = result.graph
    dropped = dict(result.dropped_ways)

    assert len(ways) == manifest["source"]["inventory_rows"] == 899
    assert set(dropped) == {f"osm:way/{way_id}" for way_id in noncurrent}
    assert set(dropped.values()) == {"HIGHWAY_NOT_CURRENT"}
    assert sorted(dropped) == sorted(
        item["source_ref"] for item in manifest["dropped_source_ways"]
    )
    assert len(graph.nodes) == manifest["counts"]["nodes"]
    assert len(graph.edges) == manifest["counts"]["directed_edges"]

    current_ids = {
        f"osm:way/{row['osm_way_id']}"
        for row in inventory_rows
        if row["osm_way_id"] not in noncurrent
    }
    edge_way_ids = {
        way_id for edge in graph.edges.values() for way_id in edge.source_way_ids
    }
    assert edge_way_ids == current_ids
    assert edge_way_ids.isdisjoint(dropped)
    assert len(edge_way_ids) == 883


def test_buffer_only_without_access_record_gets_no_decision(tmp_path: Path) -> None:
    valid = tmp_path / "valid.geojson"
    write_valid(valid, [road_feature("way/200", zone="buffer")])
    inventory = tmp_path / "inventory.csv"
    write_csv(inventory, INVENTORY_FIELDS, [inventory_row("100")])
    access = tmp_path / "empty-access.csv"
    write_csv(access, ACCESS_FIELDS, [])

    roads, stats = build_roads(valid, access, inventory)

    props = roads["features"][0]["properties"]
    assert props["zone"] == "buffer"
    assert props["inventory_matched"] is False
    assert props["access_record_status"] == "no_decision"
    for mode in MODES:
        for direction in DIRECTIONS:
            assert props["access"][mode][direction]["decision"] == "no_decision"
    assert stats["ways_without_access_records"] == 1


def test_real_graph_profiles_have_no_allowed_edges_and_route_fails_closed() -> None:
    from engine.graph.packaging import load_package
    from engine.routing import RouteRequest, route_from_package

    root = ROOT / "data" / "processed" / "graphs"
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    for mode in MODES:
        info = manifest["modes"][mode]
        assert info["allowed_edges"] == 0
        assert info["profile_status"] == "no_allowed_edges"
        assert info["states"].get("allowed", 0) == 0

    package = load_package(root)
    for mode in MODES:
        result = route_from_package(
            package, RouteRequest(source="osm:node/1", target="osm:node/2", mode=mode)
        )
        assert result.status == "no_allowed_edges"
        assert result.reason == "EVIDENCE_UNVERIFIED"
        assert result.routes == ()


def test_real_access_decisions_rebuild_is_byte_identical_and_fail_closed(
    tmp_path: Path,
) -> None:
    output = tmp_path / "access-decisions.csv"
    summary_path = tmp_path / "access-decisions-summary.json"
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "build_access_decisions.py"),
            "--roads",
            str(ROOT / "data/derived/roads-inventory.csv"),
            "--barriers",
            str(ROOT / "data/derived/barriers-inventory.csv"),
            "--output",
            str(output),
            "--summary",
            str(summary_path),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert result.returncode == 0, result.stderr
    committed = ROOT / "data/derived/access-decisions.csv"
    assert output.read_bytes() == committed.read_bytes()

    rows = list(csv.DictReader(output.open(encoding="utf-8", newline="")))
    assert len(rows) == 5394
    assert {row["decision"] for row in rows} == {"unknown"}
    assert {row["evidence_status"] for row in rows} == {"osm_only"}
    assert {row["review_status"] for row in rows} == {"pending"}

    with (ROOT / "data/derived/roads-inventory.csv").open(
        encoding="utf-8-sig", newline=""
    ) as handle:
        inventory_ids = {row["osm_way_id"] for row in csv.DictReader(handle)}
    assert {row["osm_way_id"] for row in rows} == inventory_ids
    assert len(inventory_ids) == 899
    combos_by_way: dict[str, set[tuple[str, str]]] = {}
    for row in rows:
        combos_by_way.setdefault(row["osm_way_id"], set()).add(
            (row["mode"], row["direction"])
        )
    assert all(len(combos) == 6 for combos in combos_by_way.values())

    lifecycle_counts = Counter(row["lifecycle_status"] for row in rows)
    assert lifecycle_counts["under_construction"] == 66
    assert lifecycle_counts["proposed"] == 30
    assert lifecycle_counts["unverified_lifecycle"] == 54
    barrier_rows = [
        row for row in rows if row["reason_code"] == "NO_E2_EVIDENCE_BARRIER_CROSSING_CUE"
    ]
    assert len(barrier_rows) == 36
    assert all(row["decision"] == "unknown" for row in barrier_rows)
    assert all(row["related_barrier_ids"] for row in barrier_rows)

    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["row_count"] == 5394
    assert summary["decision_counts"] == {"unknown": 5394}
    assert summary["output_sha256"] == hashlib.sha256(output.read_bytes()).hexdigest()
