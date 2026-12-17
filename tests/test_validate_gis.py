from __future__ import annotations

import json
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pytest
from shapely import wkt
from shapely.geometry import LineString, Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import validate_gis


@pytest.fixture
def good_line() -> LineString:
    return LineString([(105.0, 21.0), (105.01, 21.0)])


@pytest.fixture
def valid_row(good_line: LineString) -> dict[str, object]:
    length_m = gpd.GeoDataFrame(
        {"geometry": [good_line]}, geometry="geometry", crs="EPSG:4326"
    ).to_crs("EPSG:32648").geometry.iloc[0].length
    return {
        "osm_id": "way/10",
        "part_id": 0,
        "zone": "core",
        "highway": "service",
        "tags_json": json.dumps({"highway": "service"}),
        "orig_wkt": good_line.wkt,
        "inside_core": False,
        "inside_buffer": False,
        "is_clipped": True,
        "length_m": length_m,
        "geometry": good_line,
    }


@pytest.fixture
def frame_factory():
    def make_frame(rows: list[dict[str, object]], crs: str | None = "EPSG:4326"):
        return gpd.GeoDataFrame(rows, geometry="geometry", crs=crs)

    return make_frame


def issue_codes(issues: list[validate_gis.Issue]) -> set[str]:
    return {issue.code for issue in issues}


def test_geometry_valid_empty_and_invalid(valid_row: dict[str, object]) -> None:
    issues, can_project = validate_gis.validate_geometry(valid_row["geometry"])
    assert issues == []
    assert can_project

    empty_issues, can_project = validate_gis.validate_geometry(LineString())
    assert {"empty_geometry", "too_few_points"} <= issue_codes(empty_issues)
    assert not can_project

    bow_tie = Polygon([(0, 0), (1, 1), (0, 1), (1, 0), (0, 0)])
    invalid_issues, can_project = validate_gis.validate_geometry(bow_tie)
    assert {"invalid_geometry", "invalid_geometry_type"} <= issue_codes(invalid_issues)
    assert not can_project


def test_crs_missing_or_not_wgs84(
    frame_factory, good_line: LineString
) -> None:
    missing_crs = frame_factory([{"geometry": good_line}], crs=None)
    with pytest.raises(ValueError, match="no CRS"):
        validate_gis.validate_crs(missing_crs)

    wrong_crs = frame_factory([{"geometry": good_line}], crs="EPSG:3857")
    with pytest.raises(ValueError, match="EPSG:4326"):
        validate_gis.validate_crs(wrong_crs)


def test_attributes_tags_and_length_mismatch(valid_row: dict[str, object]) -> None:
    missing_id = pd.Series({**valid_row, "osm_id": None})
    assert "missing_osm_id" in issue_codes(validate_gis.validate_attributes(missing_id))

    malformed_tags = pd.Series({**valid_row, "tags_json": "{bad json"})
    assert "invalid_tags_json" in issue_codes(
        validate_gis.validate_attributes(malformed_tags)
    )

    mismatched_tags = pd.Series(
        {**valid_row, "tags_json": json.dumps({"highway": "residential"})}
    )
    assert "highway_mismatch" in issue_codes(
        validate_gis.validate_attributes(mismatched_tags)
    )

    length_row = pd.Series({**valid_row, "length_m": 50.0})
    issues = validate_gis.validate_length(length_row, projected_length=100.0)
    assert len(issues) == 1
    assert issues[0].severity == "WARNING"
    assert "difference=50.000000 m" in issues[0].message
    assert "50.000000%" in issues[0].message


def test_invalid_zone_and_segment_outside_boundary(
    valid_row: dict[str, object],
) -> None:
    invalid_zone = pd.Series({**valid_row, "zone": "unknown"})
    assert "invalid_zone" in issue_codes(validate_gis.validate_attributes(invalid_zone))

    far_boundary = Polygon([(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)])
    issues = validate_gis.validate_spatial(
        valid_row["geometry"], "core", {"core": far_boundary, "buffer": None}
    )
    assert len(issues) == 1
    assert issues[0].severity == "ERROR"
    assert issues[0].code == "outside_zone_boundary"


def test_duplicate_composite_key_is_error(
    frame_factory, valid_row: dict[str, object]
) -> None:
    duplicate_frame = frame_factory([valid_row.copy(), valid_row.copy()])
    duplicates = validate_gis.find_duplicate_keys(duplicate_frame)
    assert set(duplicates) == {0, 1}
    assert all(issue.code == "duplicate_key" for issue in duplicates.values())
    assert all(issue.severity == "ERROR" for issue in duplicates.values())


def test_same_osm_id_with_distinct_part_or_zone_passes(
    frame_factory, valid_row: dict[str, object]
) -> None:
    rows = [
        valid_row.copy(),
        {**valid_row, "part_id": 1},
        {**valid_row, "part_id": 0, "zone": "buffer"},
    ]
    frame = frame_factory(rows)
    assert validate_gis.find_duplicate_keys(frame) == {}
    for row in rows:
        issues = validate_gis.validate_attributes(pd.Series(row))
        geometry_issues, _ = validate_gis.validate_geometry(row["geometry"])
        issues.extend(geometry_issues)
        issues.extend(validate_gis.validate_length(pd.Series(row), row["length_m"]))
        assert validate_gis._status(issues) == "PASS"


def test_quarantine_preserves_provenance_and_original_geometry(
    tmp_path, valid_row: dict[str, object], frame_factory
) -> None:
    repeated_line = LineString([(105.0, 21.0), (105.0, 21.0), (105.01, 21.0)])
    projected_length = gpd.GeoDataFrame(
        {"geometry": [repeated_line]}, geometry="geometry", crs="EPSG:4326"
    ).to_crs("EPSG:32648").geometry.iloc[0].length
    bad_row = {
        **valid_row,
        "osm_id": "way/11",
        "orig_wkt": repeated_line.wkt,
        "length_m": projected_length,
        "geometry": repeated_line,
        "tags_json": json.dumps({"highway": "service", "name": "kept"}),
    }
    input_path = tmp_path / "input.geojson"
    output_path = tmp_path / "processed.geojson"
    quarantine_path = tmp_path / "quarantine.geojson"
    report_path = tmp_path / "report.md"
    frame_factory([valid_row, bad_row]).to_file(input_path, driver="GeoJSON")

    exit_code = validate_gis.main(
        [
            "--input",
            str(input_path),
            "--output",
            str(output_path),
            "--quarantine",
            str(quarantine_path),
            "--report",
            str(report_path),
        ]
    )

    assert exit_code == 1
    quarantined = gpd.read_file(quarantine_path)
    assert len(quarantined) == 1
    feature = quarantined.iloc[0]
    assert feature["osm_id"] == "way/11"
    assert feature["tags_json"] == json.loads(bad_row["tags_json"])
    assert feature["orig_wkt"] == bad_row["orig_wkt"]
    assert list(feature.geometry.coords) == list(repeated_line.coords)
    assert "consecutive_duplicate_point" in feature["quarantine_reason"]
    assert feature["severity"] == "ERROR"
    assert feature["geometry_repaired"]
    repaired = wkt.loads(feature["repaired_geometry_wkt"])
    assert len(repaired.coords) == 2
    assert list(feature.geometry.coords) == list(repeated_line.coords)
    assert len(gpd.read_file(output_path)) == 1
    assert report_path.is_file()
    assert "PASS: **1**" in report_path.read_text(encoding="utf-8")
    assert "ERROR: **1**" in report_path.read_text(encoding="utf-8")
