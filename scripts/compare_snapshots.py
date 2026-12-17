#!/usr/bin/env python3
"""Load and prepare two QA-checked road snapshots for comparison."""

from __future__ import annotations

import argparse
import json
import logging
import math
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

import geopandas as gpd
from pyproj import Transformer
from shapely import wkt
from shapely.geometry.base import BaseGeometry

try:
    from shapely import transform as shapely_transform
except ImportError:
    shapely_transform = None
from shapely.ops import transform as legacy_transform

LOGGER = logging.getLogger("compare_snapshots")
SOURCE_CRS = "EPSG:4326"
METRIC_CRS = "EPSG:32648"
TO_METRIC = Transformer.from_crs(SOURCE_CRS, METRIC_CRS, always_xy=True)
REQUIRED_COLUMNS = {"osm_id", "zone", "tags_json", "orig_wkt", "length_m"}
ChangeStatus = Literal["added", "removed", "tags_changed", "geometry_changed", "unchanged"]
STATUS_ORDER: tuple[ChangeStatus, ...] = (
    "added", "removed", "tags_changed", "geometry_changed", "unchanged"
)


@dataclass
class SnapshotWay:
    tags: dict[str, Any]
    orig_geom: BaseGeometry
    zones: list[str] = field(default_factory=list)
    length_m: float = 0.0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--old", type=Path, required=True, help="Older snapshot file")
    parser.add_argument("--new", type=Path, required=True, help="Newer snapshot file")
    parser.add_argument(
        "--output-json",
        type=Path,
        default=Path("docs/reports/snapshot_diff.json"),
        help="Detailed JSON report (default: docs/reports/snapshot_diff.json)",
    )
    parser.add_argument(
        "--output-md",
        type=Path,
        default=Path("docs/reports/snapshot_diff.md"),
        help="Markdown report (default: docs/reports/snapshot_diff.md)",
    )
    parser.add_argument(
        "--geom-tol-m",
        type=float,
        default=0.05,
        help="Geometry-change tolerance in meters (default: 0.05)",
    )
    args = parser.parse_args(argv)
    if not math.isfinite(args.geom_tol_m) or args.geom_tol_m < 0:
        parser.error("--geom-tol-m must be a finite, non-negative number")
    return args


def load_snapshot(path: Path) -> dict[str, SnapshotWay]:
    """Load a snapshot and group its rows by OSM way ID, never by row position."""
    if not path.is_file():
        raise FileNotFoundError(f"Snapshot file not found: {path}")

    gdf = gpd.read_file(path)
    if gdf.crs is None or gdf.crs.to_epsg() != 4326:
        raise ValueError(f"{path}: expected CRS {SOURCE_CRS}, got {gdf.crs}")
    missing = REQUIRED_COLUMNS - set(gdf.columns)
    if missing:
        raise ValueError(f"{path}: missing required columns: {', '.join(sorted(missing))}")

    ways: dict[str, SnapshotWay] = {}
    for row in gdf.itertuples(index=False):
        values = row._asdict()
        osm_id = values["osm_id"]
        if not isinstance(osm_id, str) or not osm_id:
            raise ValueError(f"{path}: invalid osm_id {osm_id!r}")

        raw_tags = values["tags_json"]
        try:
            tags = raw_tags if isinstance(raw_tags, dict) else json.loads(raw_tags)
        except (TypeError, json.JSONDecodeError) as error:
            raise ValueError(f"{path}: invalid tags_json for {osm_id}") from error
        if not isinstance(tags, dict):
            raise ValueError(f"{path}: tags_json for {osm_id} must be a JSON object")
        try:
            orig_geom = wkt.loads(values["orig_wkt"])
        except Exception as error:
            raise ValueError(f"{path}: invalid orig_wkt for {osm_id}") from error
        if not isinstance(orig_geom, BaseGeometry):
            raise ValueError(f"{path}: orig_wkt for {osm_id} is not a geometry")

        zone = values["zone"]
        if not isinstance(zone, str) or not zone:
            raise ValueError(f"{path}: invalid zone for {osm_id}: {zone!r}")
        try:
            length_m = float(values["length_m"])
        except (TypeError, ValueError) as error:
            raise ValueError(f"{path}: invalid length_m for {osm_id}") from error
        if not math.isfinite(length_m):
            raise ValueError(f"{path}: invalid length_m for {osm_id}")

        way = ways.get(osm_id)
        if way is None:
            way = ways[osm_id] = SnapshotWay(tags=tags, orig_geom=orig_geom)
        if zone not in way.zones:
            way.zones.append(zone)
        way.length_m += length_m

    LOGGER.info("Loaded %d OSM ways from %s", len(ways), path)
    return ways


def load_snapshots(
    old_path: Path, new_path: Path
) -> tuple[dict[str, SnapshotWay], dict[str, SnapshotWay]]:
    """Load both snapshots into OSM-ID keyed mappings."""
    return load_snapshot(old_path), load_snapshot(new_path)


def _to_metric(geometry: BaseGeometry) -> BaseGeometry:
    if shapely_transform is not None:
        try:
            return shapely_transform(geometry, TO_METRIC.transform, interleaved=False)
        except TypeError:
            pass  # Shapely 2.0 does not accept interleaved.
    return legacy_transform(TO_METRIC.transform, geometry)


def geometry_distance_m(old_geom: BaseGeometry, new_geom: BaseGeometry) -> float:
    """Return the projected Hausdorff distance in meters."""
    if old_geom.is_empty or new_geom.is_empty:
        raise ValueError("Cannot compare an empty original geometry")
    try:
        distance = _to_metric(old_geom).hausdorff_distance(_to_metric(new_geom))
    except Exception as error:
        raise ValueError(f"Cannot compare geometries: {error}") from error
    if not math.isfinite(distance):
        raise ValueError("Geometry comparison produced a non-finite distance")
    return distance


def compare_snapshots(
    old_ways: dict[str, SnapshotWay],
    new_ways: dict[str, SnapshotWay],
    geom_tol_m: float,
) -> list[dict[str, Any]]:
    """Compare snapshots by OSM ID; status is primary, change flags are independent."""
    if not math.isfinite(geom_tol_m) or geom_tol_m < 0:
        raise ValueError("Geometry tolerance must be finite and non-negative")

    diffs: list[dict[str, Any]] = []
    for osm_id in sorted(old_ways.keys() | new_ways.keys()):
        old = old_ways.get(osm_id)
        new = new_ways.get(osm_id)
        tags_changed = geometry_changed = False
        geometry_distance: float | None = None
        added_keys: list[str] = []
        removed_keys: list[str] = []
        changed_keys: dict[str, dict[str, Any]] = {}

        if old is None:
            status: ChangeStatus = "added"
        elif new is None:
            status = "removed"
        else:
            added_keys = sorted(new.tags.keys() - old.tags.keys())
            removed_keys = sorted(old.tags.keys() - new.tags.keys())
            changed_keys = {
                key: {"old": old.tags[key], "new": new.tags[key]}
                for key in sorted(old.tags.keys() & new.tags.keys())
                if old.tags[key] != new.tags[key]
            }
            tags_changed = bool(added_keys or removed_keys or changed_keys)
            geometry_distance = geometry_distance_m(old.orig_geom, new.orig_geom)
            geometry_changed = geometry_distance > geom_tol_m
            # Keep exactly one of the five statuses; flags preserve overlapping changes.
            status = (
                "tags_changed"
                if tags_changed
                else "geometry_changed"
                if geometry_changed
                else "unchanged"
            )

        diffs.append(
            {
                "osm_id": osm_id,
                "status": status,
                "tags_changed": tags_changed,
                "geometry_changed": geometry_changed,
                "added_keys": added_keys,
                "removed_keys": removed_keys,
                "changed_keys": changed_keys,
                "geom_diff_m": geometry_distance,
            }
        )
    return diffs


def make_report(
    old_path: Path,
    new_path: Path,
    geom_tol_m: float,
    old_ways: dict[str, SnapshotWay],
    new_ways: dict[str, SnapshotWay],
    diffs: list[dict[str, Any]],
) -> dict[str, Any]:
    summary = {
        "old_osm_id_count": len(old_ways),
        "new_osm_id_count": len(new_ways),
        "added": sum(diff["status"] == "added" for diff in diffs),
        "removed": sum(diff["status"] == "removed" for diff in diffs),
        "tags_changed": sum(diff["tags_changed"] for diff in diffs),
        "geometry_changed": sum(diff["geometry_changed"] for diff in diffs),
        "unchanged": sum(diff["status"] == "unchanged" for diff in diffs),
    }
    detail_fields = (
        "osm_id",
        "status",
        "tags_changed",
        "geometry_changed",
        "added_keys",
        "removed_keys",
        "changed_keys",
        "geom_diff_m",
    )
    return {
        "metadata": {
            "old": old_path.as_posix(),
            "new": new_path.as_posix(),
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "geom_tol_m": geom_tol_m,
        },
        "summary": summary,
        "details": [
            {field: diff[field] for field in detail_fields}
            for diff in diffs
            if diff["status"] != "unchanged"
        ],
    }


def _md_cell(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def render_markdown(report: dict[str, Any]) -> str:
    metadata = report["metadata"]
    summary = report["summary"]
    lines = [
        "# Snapshot comparison",
        "",
        f"- Snapshot A (`--old`): `{_md_cell(metadata['old'])}`",
        f"- Snapshot B (`--new`): `{_md_cell(metadata['new'])}`",
        f"- Generated (UTC): `{metadata['generated_at_utc']}`",
        f"- Geometry tolerance: `{metadata['geom_tol_m']} m`",
        "",
        "## Summary",
        "",
        "| Trạng thái | Số lượng |",
        "|---|---:|",
    ]
    for status in STATUS_ORDER:
        lines.append(f"| `{status}` | {summary[status]} |")
    lines.extend(
        [
            "",
            f"Snapshot A có {summary['old_osm_id_count']} `osm_id`; "
            f"snapshot B có {summary['new_osm_id_count']} `osm_id`.",
            "Tag và geometry được đếm bằng cờ độc lập; một `osm_id` có thể được tính ở cả hai mục.",
            "",
            "## Top changed OSM IDs",
            "",
        ]
    )

    details = sorted(
        report["details"],
        key=lambda detail: (
            detail["geom_diff_m"] is None,
            -(detail["geom_diff_m"] or 0.0),
            detail["osm_id"],
        ),
    )[:20]
    if details:
        lines.extend(
            [
                "| osm_id | status | tags_changed | geometry_changed | tag keys | geom_diff_m |",
                "|---|---|---:|---:|---|---:|",
            ]
        )
        for detail in details:
            tag_keys = [
                *(f"+ {key}" for key in detail["added_keys"]),
                *(f"- {key}" for key in detail["removed_keys"]),
                *(f"~ {key}" for key in detail["changed_keys"]),
            ]
            geom_diff = detail["geom_diff_m"]
            geom_text = "—" if geom_diff is None else f"{geom_diff:.3f}"
            lines.append(
                f"| `{_md_cell(detail['osm_id'])}` | `{detail['status']}` "
                f"| {detail['tags_changed']} | {detail['geometry_changed']} "
                f"| {_md_cell(', '.join(tag_keys) or '—')} | {geom_text} |"
            )
    else:
        lines.append("Không có `osm_id` thay đổi.")

    added_rate = (
        summary["added"] / summary["new_osm_id_count"]
        if summary["new_osm_id_count"]
        else 0.0
    )
    removed_rate = (
        summary["removed"] / summary["old_osm_id_count"]
        if summary["old_osm_id_count"]
        else 0.0
    )
    unusual_rates = []
    if added_rate > 0.05:
        unusual_rates.append(
            f"- `added`: {added_rate:.1%} ({summary['added']}/"
            f"{summary['new_osm_id_count']} ID của snapshot B)."
        )
    if removed_rate > 0.05:
        unusual_rates.append(
            f"- `removed`: {removed_rate:.1%} ({summary['removed']}/"
            f"{summary['old_osm_id_count']} ID của snapshot A)."
        )

    lines.extend(["", "## Cảnh báo phạm vi (Scope Note)", ""])
    if unusual_rates:
        lines.extend(unusual_rates)
        lines.append(
            "Tỷ lệ trên 5% là bất thường. Hãy kiểm tra ranh giới cắt và phạm vi hai "
            "snapshot: chênh lệch có thể do phạm vi cắt khác nhau, không phải đường "
            "thực sự được thêm hoặc xóa trên OSM."
        )
    else:
        lines.append(
            "Không có tỷ lệ `added` hoặc `removed` vượt 5%. Nếu hai snapshot dùng "
            "ranh giới cắt khác nhau, chênh lệch phạm vi vẫn có thể ảnh hưởng kết quả."
        )
    return "\n".join(lines) + "\n"


def write_report(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as output:
        output.write(content)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    args = parse_args()
    try:
        old_ways, new_ways = load_snapshots(args.old, args.new)
        diffs = compare_snapshots(old_ways, new_ways, args.geom_tol_m)
        report = make_report(args.old, args.new, args.geom_tol_m, old_ways, new_ways, diffs)
        write_report(
            args.output_json,
            json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        )
        write_report(args.output_md, render_markdown(report))
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as error:
        LOGGER.error("%s", error)
        raise SystemExit(1) from error

    LOGGER.info(
        "Wrote reports: %s and %s", args.output_json, args.output_md
    )


if __name__ == "__main__":
    main()
