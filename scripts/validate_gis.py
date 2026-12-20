#!/usr/bin/env python3
"""Validate clipped GIS features and quarantine rows with errors."""

from __future__ import annotations

import argparse
import json
import logging
import math
import numbers
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import geopandas as gpd
import pandas as pd
from shapely import wkt
from shapely.geometry import LineString
from shapely.geometry.base import BaseGeometry

LOGGER = logging.getLogger("validate_gis")
SOURCE_CRS = "EPSG:4326"
METRIC_CRS = "EPSG:32648"
LENGTH_TOLERANCE_M = 1e-6
REQUIRED_COLUMNS = {
    "osm_id",
    "part_id",
    "zone",
    "highway",
    "tags_json",
    "orig_wkt",
    "inside_core",
    "inside_buffer",
    "is_clipped",
    "length_m",
    "geometry",
}
OSM_WAY_ID = re.compile(r"way/[0-9]+\Z")
Severity = Literal["ERROR", "WARNING", "INFO"]


@dataclass(frozen=True)
class Issue:
    severity: Severity
    code: str
    message: str

    def __str__(self) -> str:
        return f"{self.severity}:{self.code}:{self.message}"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate CRS, geometry, spatial coverage, and OSM provenance."
    )
    parser.add_argument("--input", type=Path, required=True, help="Input vector file")
    parser.add_argument(
        "--summary", type=Path, help="clip_study_area.py summary JSON for count checks"
    )
    parser.add_argument("--core", type=Path, help="Core boundary vector file")
    parser.add_argument("--buffer", type=Path, help="Buffer boundary vector file")
    parser.add_argument("--output", type=Path, required=True, help="Valid features output")
    parser.add_argument(
        "--quarantine",
        type=Path,
        default=Path("data/quarantine/quarantined_ways.geojson"),
        help="Features containing errors (default: data/quarantine/quarantined_ways.geojson)",
    )
    parser.add_argument(
        "--report",
        type=Path,
        default=Path("docs/reports/data-quality-report.md"),
        help="Markdown quality report (default: docs/reports/data-quality-report.md)",
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="Validate without writing vector outputs"
    )
    return parser.parse_args(argv)


def _is_missing(value: Any) -> bool:
    if value is None:
        return True
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def _valid_part_id(value: Any) -> bool:
    if isinstance(value, bool) or _is_missing(value):
        return False
    if isinstance(value, numbers.Integral):
        return int(value) >= 0
    if isinstance(value, numbers.Real):
        val = float(value)
        return math.isfinite(val) and val >= 0 and val.is_integer()
    return isinstance(value, str) and value.isdecimal()


def _as_bool(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    if isinstance(value, numbers.Integral) and value in (0, 1):
        return bool(value)
    return None


def validate_crs(gdf: gpd.GeoDataFrame) -> None:
    """Require explicitly declared WGS84 and confirm UTM 48N is available."""
    if gdf.crs is None:
        raise ValueError("Input has no CRS; refusing to assign one implicitly")
    if gdf.crs.to_epsg() != 4326:
        raise ValueError(f"Input CRS must be {SOURCE_CRS}, got {gdf.crs}")
    try:
        gdf.geometry.iloc[:0].to_crs(METRIC_CRS)
    except Exception as error:
        raise ValueError(f"Input cannot be projected to {METRIC_CRS}: {error}") from error


def load_boundary(path: Path | None, label: str) -> BaseGeometry | None:
    if path is None:
        return None
    if not path.is_file():
        raise FileNotFoundError(f"{label} boundary not found: {path}")
    gdf = gpd.read_file(path)
    if gdf.empty:
        raise ValueError(f"{label} boundary contains no features: {path}")
    for col in ("boundary_role", "role", "zone"):
        if col in gdf.columns:
            roles = gdf[col].fillna("").astype(str).str.lower()
            mask = roles.str.startswith("buffer") if label == "buffer" else roles.eq("core")
            if mask.any():
                gdf = gdf.loc[mask]
                break
    if gdf.crs is None:
        raise ValueError(f"{label} boundary has no CRS: {path}")
    try:
        gdf = gdf.to_crs(SOURCE_CRS)
    except Exception as error:
        raise ValueError(f"Cannot project {label} boundary to {SOURCE_CRS}: {error}") from error

    polygons: list[BaseGeometry] = []
    for position, geometry in enumerate(gdf.geometry):
        if (
            not isinstance(geometry, BaseGeometry)
            or geometry.is_empty
            or not geometry.is_valid
            or geometry.geom_type not in {"Polygon", "MultiPolygon"}
        ):
            raise ValueError(
                f"Invalid {label} boundary geometry at feature {position}; "
                "expected a valid Polygon or MultiPolygon"
            )
        polygons.append(geometry)

    boundary = polygons[0]
    for polygon in polygons[1:]:
        boundary = boundary.union(polygon)
    if boundary.is_empty or not boundary.is_valid:
        raise ValueError(f"Unioned {label} boundary is empty or invalid")
    return boundary


def validate_attributes(row: pd.Series) -> list[Issue]:
    issues: list[Issue] = []

    for field in ("osm_id", "part_id", "zone", "highway", "orig_wkt"):
        if _is_missing(row[field]):
            issues.append(Issue("ERROR", f"missing_{field}", f"{field} is empty"))

    osm_id = row["osm_id"]
    if not _is_missing(osm_id) and (
        not isinstance(osm_id, str) or OSM_WAY_ID.fullmatch(osm_id) is None
    ):
        issues.append(Issue("ERROR", "invalid_osm_id", repr(osm_id)))

    part_id = row["part_id"]
    if not _is_missing(part_id) and not _valid_part_id(part_id):
        issues.append(Issue("ERROR", "invalid_part_id", repr(part_id)))

    zone = row["zone"]
    if not _is_missing(zone) and zone not in ("core", "buffer"):
        issues.append(Issue("ERROR", "invalid_zone", repr(zone)))

    highway = row["highway"]
    if not _is_missing(highway) and not isinstance(highway, str):
        issues.append(Issue("ERROR", "invalid_highway", repr(highway)))

    tags: Any = None
    tags_json = row["tags_json"]
    if _is_missing(tags_json):
        issues.append(Issue("ERROR", "missing_tags_json", "tags_json is empty"))
    else:
        try:
            tags = tags_json if isinstance(tags_json, dict) else json.loads(tags_json)
            if not isinstance(tags, dict):
                issues.append(Issue("ERROR", "tags_json_not_object", "expected JSON object"))
                tags = None
        except (TypeError, json.JSONDecodeError):
            issues.append(Issue("ERROR", "invalid_tags_json", "cannot parse tags_json"))
    if tags is not None and not _is_missing(highway) and tags.get("highway") != highway:
        issues.append(
            Issue("ERROR", "highway_mismatch", f"column={highway!r}, tags={tags.get('highway')!r}")
        )

    orig_wkt = row["orig_wkt"]
    if not _is_missing(orig_wkt):
        try:
            original_geometry = wkt.loads(orig_wkt)
            if not isinstance(original_geometry, BaseGeometry):
                raise TypeError("WKT did not produce a geometry")
        except Exception:
            issues.append(Issue("ERROR", "invalid_orig_wkt", "cannot parse orig_wkt"))

    if _as_bool(row["is_clipped"]) is None:
        issues.append(Issue("ERROR", "invalid_is_clipped", repr(row["is_clipped"])))

    return issues


def validate_geometry(geometry: Any) -> tuple[list[Issue], bool]:
    """Validate a clipped geometry and return whether its coordinates can be projected."""
    issues: list[Issue] = []
    if not isinstance(geometry, BaseGeometry):
        return [Issue("ERROR", "missing_geometry", "geometry is null or not a geometry")], False
    if geometry.is_empty:
        issues.append(Issue("ERROR", "empty_geometry", "geometry is empty"))
    if not geometry.is_valid:
        issues.append(Issue("ERROR", "invalid_geometry", "geometry is not valid"))
    if geometry.geom_type != "LineString":
        issues.append(
            Issue("ERROR", "invalid_geometry_type", f"expected LineString, got {geometry.geom_type}")
        )
        return issues, False

    coordinates = list(geometry.coords)
    if len(coordinates) < 2:
        issues.append(Issue("ERROR", "too_few_points", f"got {len(coordinates)} point(s)"))

    coordinates_ok = True
    for index, coordinate in enumerate(coordinates):
        try:
            finite = all(math.isfinite(float(value)) for value in coordinate)
            in_wgs84 = -180 <= coordinate[0] <= 180 and -90 <= coordinate[1] <= 90
        except (TypeError, ValueError, OverflowError, IndexError):
            finite = False
            in_wgs84 = False
        if not finite:
            coordinates_ok = False
            issues.append(Issue("ERROR", "non_finite_coordinate", f"point {index}: {coordinate!r}"))
        elif not in_wgs84:
            coordinates_ok = False
            issues.append(Issue("ERROR", "coordinate_out_of_wgs84", f"point {index}: {coordinate!r}"))

    if any(a[:2] == b[:2] for a, b in zip(coordinates, coordinates[1:])):
        issues.append(Issue("ERROR", "consecutive_duplicate_point", "adjacent coordinates repeat"))
    if geometry.length <= 0:
        issues.append(Issue("ERROR", "zero_length_geometry", "planar geometry length <= 0"))

    can_project = not geometry.is_empty and len(coordinates) >= 2 and coordinates_ok
    return issues, can_project


def repair_geometry_safely(geometry: Any) -> LineString | None:
    """Remove only exact adjacent repeats when the resulting line is equivalent."""
    if not isinstance(geometry, LineString) or geometry.is_empty:
        return None
    coordinates = list(geometry.coords)
    cleaned = [coordinates[0]] if coordinates else []
    for coordinate in coordinates[1:]:
        if coordinate != cleaned[-1]:
            cleaned.append(coordinate)
    if len(cleaned) == len(coordinates) or len(cleaned) < 2:
        return None
    if any(
        not all(math.isfinite(float(value)) for value in coordinate)
        or not -180 <= coordinate[0] <= 180
        or not -90 <= coordinate[1] <= 90
        for coordinate in cleaned
    ):
        return None
    try:
        repaired = LineString(cleaned)
        if (
            repaired.is_empty
            or not repaired.is_valid
            or repaired.length <= 0
            or not repaired.equals(geometry)
        ):
            return None
    except Exception:
        return None
    return repaired


def project_lengths(
    gdf: gpd.GeoDataFrame,
    positions: list[int],
) -> tuple[dict[int, float], dict[int, Issue]]:
    """Project eligible clipped geometries in a batch and return metric lengths."""
    if not positions:
        return {}, {}
    lengths: dict[int, float] = {}
    errors: dict[int, Issue] = {}
    try:
        projected = gdf.iloc[positions].to_crs(METRIC_CRS)
        for position, geometry in zip(positions, projected.geometry):
            lengths[position] = float(geometry.length)
    except Exception:
        # Retry individually so a single projection failure does not hide other rows.
        for position in positions:
            try:
                projected = gdf.iloc[[position]].to_crs(METRIC_CRS)
                lengths[position] = float(projected.geometry.iloc[0].length)
            except Exception as error:
                errors[position] = Issue("ERROR", "projection_failed", str(error))
    for position, length in list(lengths.items()):
        if not math.isfinite(length):
            errors[position] = Issue("ERROR", "non_finite_projected_length", repr(length))
            del lengths[position]
    return lengths, errors


def validate_length(row: pd.Series, projected_length: float) -> list[Issue]:
    value = row["length_m"]
    if isinstance(value, bool) or not isinstance(value, numbers.Real) or not math.isfinite(value):
        return [Issue("ERROR", "invalid_length_m", repr(value))]
    if value <= 0:
        return [Issue("ERROR", "non_positive_length_m", repr(value))]

    difference = abs(float(value) - projected_length)
    if difference <= LENGTH_TOLERANCE_M:
        return []
    percent = difference / abs(projected_length) * 100 if projected_length else None
    percent_text = f"{percent:.6f}%" if percent is not None else "n/a (computed length is zero)"
    return [
        Issue(
            "WARNING",
            "length_mismatch",
            f"stored={value:.6f} m, computed={projected_length:.6f} m, "
            f"difference={difference:.6f} m ({percent_text})",
        )
    ]


def validate_spatial(
    geometry: BaseGeometry,
    zone: Any,
    boundaries: dict[str, BaseGeometry | None],
) -> list[Issue]:
    if _is_missing(zone) or zone not in ("core", "buffer"):
        return []
    boundary = boundaries[zone]
    if boundary is None or geometry.is_empty:
        return []
    try:
        if not geometry.intersects(boundary):
            return [Issue("ERROR", "outside_zone_boundary", f"does not intersect {zone} boundary")]
    except Exception as error:
        return [Issue("ERROR", "spatial_check_failed", str(error))]
    return []


def find_duplicate_keys(gdf: gpd.GeoDataFrame) -> dict[int, Issue]:
    positions_by_key: dict[tuple[str, int, str], list[int]] = defaultdict(list)
    for position, (_, row) in enumerate(gdf.iterrows()):
        osm_id, part_id, zone = row["osm_id"], row["part_id"], row["zone"]
        if (
            isinstance(osm_id, str)
            and OSM_WAY_ID.fullmatch(osm_id)
            and _valid_part_id(part_id)
            and isinstance(zone, str)
            and zone in {"core", "buffer"}
        ):
            positions_by_key[(osm_id, int(part_id), zone)].append(position)
    duplicates: dict[int, Issue] = {}
    for key, positions in positions_by_key.items():
        if len(positions) > 1:
            message = f"key={key!r}, rows={positions}"
            for position in positions:
                duplicates[position] = Issue("ERROR", "duplicate_key", message)
    return duplicates


def check_buffer_overlap(
    core: BaseGeometry | None, buffer: BaseGeometry | None
) -> Issue | None:
    if core is None or buffer is None:
        return None
    overlap = core.intersection(buffer)
    if overlap.is_empty or overlap.area <= 0:
        return None
    overlap_area_m2 = float(gpd.GeoSeries([overlap], crs=SOURCE_CRS).to_crs(METRIC_CRS).area.iloc[0])
    return Issue(
        "WARNING",
        "buffer_core_overlap",
        f"Buffer intersects Core over approximately {overlap_area_m2:.3f} m²; review expected overlap",
    )


def _expected_count(value: Any, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"summary {label} must be a non-negative integer")
    return value


def compare_summary(
    gdf: gpd.GeoDataFrame,
    summary_path: Path | None,
) -> list[Issue]:
    if summary_path is None:
        LOGGER.info("No clip summary supplied; count consistency checks skipped")
        return []
    try:
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        expected_zones = summary["feature_counts"]
        if not isinstance(expected_zones, dict):
            raise ValueError("summary feature_counts must be an object")
        expected = {
            zone: _expected_count(expected_zones[zone], f"feature_counts.{zone}")
            for zone in ("core", "buffer")
        }
        expected_clipped_ways = _expected_count(summary["clipped_ways"], "clipped_ways")
        expected_clipped_features = _expected_count(
            summary["clipped_features"], "clipped_features"
        )
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as error:
        return [Issue("ERROR", "invalid_clip_summary", str(error))]

    actual_zones = {"core": 0, "buffer": 0}
    clipped_ids: set[str] = set()
    clipped_features = 0
    for _, row in gdf.iterrows():
        zone = row["zone"]
        if isinstance(zone, str) and zone in actual_zones:
            actual_zones[zone] += 1
        clipped = _as_bool(row["is_clipped"])
        if clipped is True:
            clipped_features += 1
            osm_id = row["osm_id"]
            if not _is_missing(osm_id):
                clipped_ids.add(str(osm_id))

    issues: list[Issue] = []
    for zone in ("core", "buffer"):
        if actual_zones[zone] != expected[zone]:
            issues.append(
                Issue(
                    "WARNING",
                    "feature_count_mismatch",
                    f"zone={zone}: input={actual_zones[zone]}, clip summary={expected[zone]}",
                )
            )
    if len(clipped_ids) != expected_clipped_ways:
        issues.append(
            Issue(
                "WARNING",
                "clipped_ways_mismatch",
                f"input={len(clipped_ids)}, clip summary={expected_clipped_ways}",
            )
        )
    if clipped_features != expected_clipped_features:
        issues.append(
            Issue(
                "WARNING",
                "clipped_features_mismatch",
                f"input={clipped_features}, clip summary={expected_clipped_features}",
            )
        )
    return issues


def write_vector(gdf: gpd.GeoDataFrame, path: Path) -> None:
    suffix = path.suffix.lower()
    if suffix not in {".geojson", ".gpkg"}:
        raise ValueError(f"Output must end with .geojson or .gpkg, got {path.name!r}")
    path.parent.mkdir(parents=True, exist_ok=True)
    if gdf.empty and suffix == ".geojson":
        path.write_text('{"type":"FeatureCollection","features":[]}\n', encoding="utf-8")
        return
    if suffix == ".gpkg":
        gdf.to_file(path, driver="GPKG")
    else:
        gdf.to_file(path, driver="GeoJSON")


def _log_issue(issue: Issue, *, row: int | None = None) -> None:
    log_method = getattr(LOGGER, issue.severity.lower())
    prefix = f"row {row}: " if row is not None else ""
    log_method("%s%s — %s", prefix, issue.code, issue.message)


def _status(issues: list[Issue]) -> str:
    if any(issue.severity == "ERROR" for issue in issues):
        return "ERROR"
    if any(issue.severity == "WARNING" for issue in issues):
        return "WARNING"
    return "PASS"


def _issue_group(code: str) -> str:
    if code.startswith(("empty_geometry", "invalid_geometry", "missing_geometry", "too_few", "non_finite_coordinate", "coordinate_out_of", "consecutive_duplicate", "zero_length", "projection_", "non_finite_projected")):
        return "Geometry"
    if code.startswith("length_") or code in {"invalid_length_m", "non_positive_length_m"}:
        return "Length"
    if code == "duplicate_key":
        return "Duplicate & consistency"
    if code.startswith(("outside_zone", "spatial_", "buffer_core")):
        return "Spatial"
    if code in {
        "feature_count_mismatch",
        "clipped_ways_mismatch",
        "clipped_features_mismatch",
        "invalid_clip_summary",
    }:
        return "Summary consistency"
    return "Attributes & provenance"


def _markdown_cell(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def build_report(
    gdf: gpd.GeoDataFrame,
    row_issues: dict[int, list[Issue]],
    dataset_issues: list[Issue],
    *,
    input_path: Path,
    quarantine_count: int,
    repaired_count: int,
    boundaries: dict[str, BaseGeometry | None],
    summary_provided: bool,
) -> str:
    status_counts = Counter(_status(row_issues[position]) for position in range(len(gdf)))
    by_zone: Counter[tuple[str, str]] = Counter()
    by_highway: Counter[tuple[str, str]] = Counter()
    issue_counts: Counter[tuple[str, str, str]] = Counter()
    issue_examples: dict[tuple[str, str, str], str] = {}

    for position, (_, row) in enumerate(gdf.iterrows()):
        status = _status(row_issues[position])
        zone = "(missing)" if _is_missing(row["zone"]) else str(row["zone"])
        highway = "(missing)" if _is_missing(row["highway"]) else str(row["highway"])
        by_zone[(zone, status)] += 1
        by_highway[(highway, status)] += 1
        for issue in row_issues[position]:
            key = (_issue_group(issue.code), issue.severity, issue.code)
            issue_counts[key] += 1
            issue_examples.setdefault(key, issue.message)

    for issue in dataset_issues:
        key = (_issue_group(issue.code), issue.severity, issue.code)
        issue_counts[key] += 1
        issue_examples.setdefault(key, issue.message)

    lines = [
        "# Báo cáo chất lượng dữ liệu GIS",
        "",
        f"- Input: `{_markdown_cell(input_path)}`",
        f"- CRS đầu vào: `{SOURCE_CRS}`; CRS tính chiều dài: `{METRIC_CRS}`",
        f"- Tổng feature: **{len(gdf)}**",
        f"- PASS: **{status_counts['PASS']}** | WARNING: **{status_counts['WARNING']}** | ERROR: **{status_counts['ERROR']}**",
        f"- Feature quarantine: **{quarantine_count}**",
        f"- Geometry sửa an toàn, lưu riêng dưới dạng WKT: **{repaired_count}**",
        f"- Issue cấp dataset: **{len(dataset_issues)}**",
        "",
        "## Trạng thái theo zone",
        "",
        "| Zone | PASS | WARNING | ERROR | Tổng |",
        "|---|---:|---:|---:|---:|",
    ]
    for zone in sorted({key[0] for key in by_zone}):
        values = [by_zone[(zone, status)] for status in ("PASS", "WARNING", "ERROR")]
        lines.append(f"| {_markdown_cell(zone)} | {values[0]} | {values[1]} | {values[2]} | {sum(values)} |")
    if not by_zone:
        lines.append("| _(none)_ | 0 | 0 | 0 | 0 |")

    lines.extend(
        [
            "",
            "## Trạng thái theo highway",
            "",
            "| Highway | PASS | WARNING | ERROR | Tổng |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for highway in sorted({key[0] for key in by_highway}):
        values = [by_highway[(highway, status)] for status in ("PASS", "WARNING", "ERROR")]
        lines.append(f"| {_markdown_cell(highway)} | {values[0]} | {values[1]} | {values[2]} | {sum(values)} |")
    if not by_highway:
        lines.append("| _(none)_ | 0 | 0 | 0 | 0 |")

    lines.extend(
        [
            "",
            "## Chi tiết lỗi và cảnh báo theo nhóm",
            "",
            "| Nhóm | Mức | Mã | Số lần | Ví dụ |",
            "|---|---|---|---:|---|",
        ]
    )
    for (group, severity, code), count in sorted(issue_counts.items()):
        lines.append(
            f"| {group} | {severity} | `{code}` | {count} | "
            f"{_markdown_cell(issue_examples[(group, severity, code)])} |"
        )
    if not issue_counts:
        lines.append("| _(none)_ | INFO | — | 0 | Không phát hiện issue. |")

    limits = [
        "`inside_core` và `inside_buffer` được giữ nguyên; chưa xác minh lại trên `orig_wkt`.",
        "Không suy luận quyền đi, tính pháp lý của cổng hoặc trạng thái hiện trường từ geometry.",
        "Sửa geometry chỉ loại bỏ điểm trùng liên tiếp giống hệt khi đường sau sửa hợp lệ và tương đương topo; geometry đầu vào không bị ghi đè.",
        "Geometry sửa được lưu ở `repaired_geometry_wkt`; chưa thay thế geometry active trong quarantine.",
    ]
    for zone, boundary in boundaries.items():
        if boundary is None:
            limits.append(f"Chưa kiểm tra giao cắt với boundary `{zone}` vì không được cung cấp.")
    if not summary_provided:
        limits.append("Không đối chiếu counts với summary của `clip_study_area.py` vì không được cung cấp.")
    lines.extend(["", "## Giới hạn chưa xác minh", ""])
    lines.extend(f"- {limit}" for limit in limits)
    return "\n".join(lines) + "\n"


def write_report(content: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    try:
        input_path = args.input.resolve()
        generated_paths = [args.output.resolve(), args.quarantine.resolve(), args.report.resolve()]
        if input_path in generated_paths or len(set(generated_paths)) != len(generated_paths):
            raise ValueError("Input, output, quarantine, and report paths must be different")
        if args.summary and args.summary.resolve() in {input_path, *generated_paths}:
            raise ValueError("Summary path must not overwrite input or generated outputs")
        if not args.input.is_file():
            raise FileNotFoundError(f"Input file not found: {args.input}")

        gdf = gpd.read_file(args.input)
        validate_crs(gdf)
        missing_columns = sorted(REQUIRED_COLUMNS - set(gdf.columns))
        if missing_columns:
            raise ValueError(f"Missing required columns: {', '.join(missing_columns)}")

        boundaries = {
            "core": load_boundary(args.core, "core"),
            "buffer": load_boundary(args.buffer, "buffer"),
        }
        for zone, boundary in boundaries.items():
            if boundary is None:
                LOGGER.info("No %s boundary supplied; spatial check for that zone skipped", zone)
        dataset_issues: list[Issue] = []
        overlap_issue = check_buffer_overlap(boundaries["core"], boundaries["buffer"])
        if overlap_issue:
            dataset_issues.append(overlap_issue)

        row_issues: dict[int, list[Issue]] = {}
        projectable_positions: list[int] = []
        geometries: list[Any] = []
        repaired_geometries: dict[int, LineString] = {}
        for position, (_, row) in enumerate(gdf.iterrows()):
            geometry = row[gdf.geometry.name]
            geometries.append(geometry)
            repaired_geometry = repair_geometry_safely(geometry)
            if repaired_geometry is not None:
                repaired_geometries[position] = repaired_geometry
            issues = validate_attributes(row)
            geometry_issues, can_project = validate_geometry(geometry)
            issues.extend(geometry_issues)
            if can_project:
                projectable_positions.append(position)
            row_issues[position] = issues

        metric_lengths, projection_errors = project_lengths(gdf, projectable_positions)
        for position, issue in projection_errors.items():
            row_issues[position].append(issue)

        duplicates = find_duplicate_keys(gdf)
        for position, issue in duplicates.items():
            row_issues[position].append(issue)

        for position, (_, row) in enumerate(gdf.iterrows()):
            geometry = geometries[position]
            if isinstance(geometry, BaseGeometry) and not geometry.is_empty:
                row_issues[position].extend(
                    validate_spatial(geometry, row["zone"], boundaries)
                )
            if position in metric_lengths:
                row_issues[position].extend(validate_length(row, metric_lengths[position]))

        dataset_issues.extend(compare_summary(gdf, args.summary))
        all_issues = [issue for issues in row_issues.values() for issue in issues]
        for position, issues in row_issues.items():
            for issue in issues:
                _log_issue(issue, row=position)
        for issue in dataset_issues:
            _log_issue(issue)

        invalid_positions = [
            position
            for position, issues in row_issues.items()
            if any(issue.severity == "ERROR" for issue in issues)
        ]
        invalid_set = set(invalid_positions)
        valid_positions = [position for position in range(len(gdf)) if position not in invalid_set]
        valid = gdf.iloc[valid_positions].copy()
        quarantine = gdf.iloc[invalid_positions].copy()
        quarantine["quarantine_reason"] = [
            "; ".join(str(issue) for issue in row_issues[position])
            for position in invalid_positions
        ]
        quarantine["severity"] = ["ERROR"] * len(invalid_positions)
        quarantine["geometry_repaired"] = [
            position in repaired_geometries for position in invalid_positions
        ]
        quarantine["repaired_geometry_wkt"] = [
            repaired_geometries[position].wkt if position in repaired_geometries else None
            for position in invalid_positions
        ]

        counts = Counter(issue.severity for issue in all_issues + dataset_issues)
        LOGGER.info(
            "Validated %d features: %d kept, %d quarantined; issues ERROR=%d WARNING=%d INFO=%d",
            len(gdf),
            len(valid),
            len(quarantine),
            counts["ERROR"],
            counts["WARNING"],
            counts["INFO"],
        )
        report = build_report(
            gdf,
            row_issues,
            dataset_issues,
            input_path=args.input,
            quarantine_count=len(quarantine),
            repaired_count=sum(position in repaired_geometries for position in invalid_positions),
            boundaries=boundaries,
            summary_provided=args.summary is not None,
        )
        if not args.dry_run:
            write_vector(valid, args.output)
            write_vector(quarantine, args.quarantine)
            write_report(report, args.report)
            LOGGER.info("Markdown report written to %s", args.report)
        else:
            LOGGER.info("Dry run: processed, quarantine, and report files were not written")

        has_errors = bool(invalid_positions) or any(
            issue.severity == "ERROR" for issue in dataset_issues
        )
        return 1 if has_errors else 0
    except Exception as error:
        LOGGER.error("Validation failed: %s", error)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
