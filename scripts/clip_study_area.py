#!/usr/bin/env python3
"""Clip OSM highway ways to the VNU Hola Lac core and buffer candidate zones.

Reads a local ``.osm.pbf`` snapshot with pyosmium (no Overpass / OSMnx), keeps
raw provenance (OSM way id, raw tags JSON, original WKT geometry), and writes
labelled clipped segments in EPSG:4326 (GeoJSON or GeoPackage) plus a summary.
"""

from __future__ import annotations

import argparse
import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import geopandas as gpd
import osmium
import pandas as pd
from shapely.geometry import LineString, MultiLineString, mapping, shape
from shapely.prepared import prep
from shapely.geometry.base import BaseGeometry

LOGGER = logging.getLogger("clip_study_area")

SOURCE_CRS = "EPSG:4326"
METRIC_CRS = "EPSG:32648"  # UTM 48N
OUTPUT_COLUMNS = [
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
]


class HighwayWayCollector(osmium.SimpleHandler):
    """Collect highway-tagged ways and their WGS84 coordinates from a PBF."""

    def __init__(self) -> None:
        super().__init__()
        self.ways: list[tuple[int, dict[str, str], list[tuple[float, float]]]] = []
        self.highway_ways = 0

    def way(self, way: osmium.osm.Way) -> None:
        tags = {tag.k: tag.v for tag in way.tags}
        if "highway" not in tags:
            return
        self.highway_ways += 1
        coords = [
            (node.lon, node.lat)
            for node in way.nodes
            if node.location.valid()
        ]
        self.ways.append((way.id, tags, coords))


def load_boundary_layers(
    boundary_path: Path | None,
    core_path: Path | None,
    buffer_path: Path | None,
) -> tuple[BaseGeometry, BaseGeometry]:
    """Load core and buffer polygons, validating CRS, geometry and roles."""
    core_features: list[dict[str, Any]] = []
    buffer_features: list[dict[str, Any]] = []

    if core_path is not None:
        core_features.extend(_read_features(core_path))
    if buffer_path is not None:
        for feature in _read_features(buffer_path):
            if _classify_feature(feature) == "core":
                raise ValueError(
                    "Buffer input contains a core-classified feature; "
                    "pass --boundary instead of --buffer for combined core+buffer files"
                )
            buffer_features.append(feature)

    if boundary_path is not None:
        for feature in _read_features(boundary_path):
            role = _classify_feature(feature)
            if role == "core":
                if core_path is None:
                    core_features.append(feature)
            elif role == "buffer":
                if buffer_path is None:
                    buffer_features.append(feature)
            else:
                raise ValueError(
                    "Cannot classify boundary feature "
                    f"{feature.get('id')!r} / {feature.get('properties')!r}; "
                    "expected boundary_role core or buffer_candidate"
                )

    if not core_features or not buffer_features:
        raise ValueError(
            "Both core and buffer boundaries are required; provide --boundary "
            "with 3 role-labelled features or pass --core and --buffer"
        )

    core = _union_polygons(core_features, "core")
    buffer = _union_polygons(buffer_features, "buffer")
    return core, buffer


def _read_features(path: Path) -> list[dict[str, Any]]:
    """Read a vector boundary file as GeoJSON-like feature dicts in EPSG:4326."""
    if not path.is_file():
        raise FileNotFoundError(f"Boundary file not found: {path}")
    gdf = gpd.read_file(path)
    if gdf.empty:
        raise ValueError(f"Boundary file contains no features: {path}")
    if gdf.crs is None:
        gdf = gdf.set_crs(SOURCE_CRS)
    else:
        gdf = gdf.to_crs(SOURCE_CRS)
    features: list[dict[str, Any]] = []
    for index, row in gdf.iterrows():
        props = row.drop(labels=["geometry"]).to_dict()
        # Nested GeoJSON properties may arrive as numpy arrays/objects; stringify
        # anything non-serializable while keeping scalar role/gate metadata intact.
        props = json.loads(json.dumps(props, ensure_ascii=False, default=str))
        feature_id = props.get("id") or props.get("fid") or str(index)
        features.append(
            {
                "id": str(feature_id),
                "properties": props,
                "geometry": mapping(row["geometry"]),
            }
        )
    return features


def _classify_feature(feature: dict[str, Any]) -> str | None:
    """Classify a feature as core/buffer using properties or feature id."""
    props = feature.get("properties") or {}
    feature_id = str(feature.get("id") or "")
    role = str(
        props.get("boundary_role")
        or props.get("role")
        or props.get("zone")
        or ""
    ).lower()
    gate_group = str(props.get("gate_group") or "").lower()

    if role in {"core", "vnu_core", "study_area_primary", "study_area"} or feature_id.startswith("core:"):
        return "core"
    if (
        role.startswith("buffer")
        or role in {"buffer_candidate", "candidate_buffer"}
        or gate_group.startswith("gate")
        or feature_id.startswith("buffer:")
    ):
        return "buffer"
    return None


def _union_polygons(features: list[dict[str, Any]], label: str) -> BaseGeometry:
    """Validate and union polygon features into one geometry."""
    geometries: list[BaseGeometry] = []
    for feature in features:
        geometry_data = feature.get("geometry")
        if not geometry_data:
            raise ValueError(f"{label} feature has no geometry")
        geom = shape(geometry_data)
        if geom.is_empty or not geom.is_valid:
            raise ValueError(f"{label} geometry is empty or invalid")
        if geom.geom_type not in {"Polygon", "MultiPolygon"}:
            raise ValueError(
                f"{label} geometry must be Polygon/MultiPolygon, got {geom.geom_type}"
            )
        geometries.append(geom)
    unioned = geometries[0]
    for geom in geometries[1:]:
        unioned = unioned.union(geom)
    if unioned.is_empty or not unioned.is_valid:
        raise ValueError(f"Unioned {label} boundary is empty or invalid")
    return unioned


def extract_line_parts(geometry: BaseGeometry) -> list[LineString]:
    """Flatten an intersection result into LineString parts, dropping points."""
    if geometry is None or geometry.is_empty:
        return []
    if isinstance(geometry, LineString):
        return [geometry] if len(geometry.coords) >= 2 else []
    if isinstance(geometry, MultiLineString):
        parts: list[LineString] = []
        for part in geometry.geoms:
            parts.extend(extract_line_parts(part))
        return parts
    if geometry.geom_type == "GeometryCollection":
        parts = []
        for part in geometry.geoms:
            parts.extend(extract_line_parts(part))
        return parts
    return []


def clip_way(
    *,
    way_id: int,
    tags: dict[str, str],
    orig_geom: LineString,
    core_geom: BaseGeometry,
    buffer_geom: BaseGeometry,
    prepared_core: Any,
    prepared_buffer: Any,
) -> list[dict[str, Any]]:
    """Clip one highway way to core and buffer, returning provenance-bearing rows."""
    osm_id = f"way/{way_id}"
    tags_json = json.dumps(tags, ensure_ascii=False, separators=(",", ":"))
    orig_wkt = orig_geom.wkt
    highway = tags["highway"]
    inside_core = orig_geom.within(core_geom)
    inside_buffer = orig_geom.within(buffer_geom)

    rows: list[dict[str, Any]] = []
    part_id = 0
    for zone, target, prepared in (
        ("core", core_geom, prepared_core),
        ("buffer", buffer_geom, prepared_buffer),
    ):
        if not prepared.intersects(orig_geom):
            continue
        clipped = orig_geom.intersection(target)
        parts = extract_line_parts(clipped)
        if not parts:
            LOGGER.debug("%s intersects %s but produced no line parts", osm_id, zone)
            continue
        is_clipped = not orig_geom.within(target)
        for part in parts:
            rows.append(
                {
                    "osm_id": osm_id,
                    "part_id": part_id,
                    "zone": zone,
                    "highway": highway,
                    "tags_json": tags_json,
                    "orig_wkt": orig_wkt,
                    "inside_core": bool(inside_core),
                    "inside_buffer": bool(inside_buffer),
                    "is_clipped": bool(is_clipped),
                    "geometry": part,
                }
            )
            part_id += 1
    return rows


def build_geodataframe(rows: list[dict[str, Any]]) -> gpd.GeoDataFrame:
    """Build a GeoDataFrame in EPSG:4326."""
    if not rows:
        empty = gpd.GeoDataFrame(columns=OUTPUT_COLUMNS, geometry="geometry", crs=SOURCE_CRS)
        return empty
    frame = pd.DataFrame(rows)
    return gpd.GeoDataFrame(frame, geometry="geometry", crs=SOURCE_CRS)


def attach_length_and_filter(
    gdf: gpd.GeoDataFrame, min_length_m: float
) -> tuple[gpd.GeoDataFrame, int]:
    """Compute metric length via UTM 48N and drop segments below the threshold."""
    if gdf.empty:
        gdf = gdf.copy()
        gdf["length_m"] = pd.Series(dtype="float64")
        return gdf[OUTPUT_COLUMNS], 0
    projected = gdf.to_crs(METRIC_CRS)
    lengths = projected.geometry.length
    gdf = gdf.copy()
    gdf["length_m"] = lengths.round(6).to_numpy()
    keep_mask = lengths >= min_length_m
    dropped = int((~keep_mask).sum())
    gdf = gdf.loc[keep_mask].copy()
    return gdf[OUTPUT_COLUMNS], dropped


def write_output(gdf: gpd.GeoDataFrame, output: Path) -> None:
    """Write clipped features in EPSG:4326 as GeoJSON or GeoPackage."""
    suffix = output.suffix.lower()
    if suffix not in {".geojson", ".gpkg"}:
        raise ValueError(f"Output must end with .geojson or .gpkg, got {output.name!r}")
    output.parent.mkdir(parents=True, exist_ok=True)
    if suffix == ".gpkg":
        gdf.to_file(output, driver="GPKG", layer="study_area_ways")
    else:
        gdf.to_file(output, driver="GeoJSON")


def write_summary(summary: dict[str, Any], summary_path: Path) -> None:
    """Write the run summary JSON (UTF-8, readable Vietnamese tags preserved)."""
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Clip OSM Hola Lac highway ways to core/buffer study zones."
    )
    parser.add_argument("--pbf", required=True, type=Path, help="Input .osm.pbf file")
    parser.add_argument(
        "--boundary",
        type=Path,
        default=None,
        help="GeoJSON with 3 features (core + buffer gate3/gate4)",
    )
    parser.add_argument("--core", type=Path, default=None, help="Core boundary file (optional)")
    parser.add_argument(
        "--buffer", type=Path, default=None, help="Buffer boundary file (optional)"
    )
    parser.add_argument(
        "--output",
        required=True,
        type=Path,
        help="Output vector file (.geojson or .gpkg), EPSG:4326",
    )
    parser.add_argument(
        "--summary",
        type=Path,
        default=None,
        help="Summary JSON path (default: <output>_summary.json)",
    )
    parser.add_argument(
        "--min-length-m",
        type=float,
        default=0.01,
        help="Drop clipped segments shorter than this many metres (default: 0.01)",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging level (default: INFO)",
    )
    args = parser.parse_args(argv)
    if args.boundary is None and (args.core is None or args.buffer is None):
        parser.error("Provide --boundary or both --core and --buffer")
    if args.min_length_m < 0:
        parser.error("--min-length-m must be >= 0")
    if args.output.suffix.lower() not in {".geojson", ".gpkg"}:
        parser.error("--output must end with .geojson or .gpkg")
    if args.summary is None:
        args.summary = Path(f"{args.output}_summary.json")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    started_at = datetime.now(timezone.utc)
    start_clock = time.perf_counter()

    if not args.pbf.is_file():
        raise FileNotFoundError(f"PBF file not found: {args.pbf}")

    core_geom, buffer_geom = load_boundary_layers(args.boundary, args.core, args.buffer)
    prepared_core = prep(core_geom)
    prepared_buffer = prep(buffer_geom)
    LOGGER.info(
        "Loaded boundaries: core=%s buffer=%s", core_geom.geom_type, buffer_geom.geom_type
    )

    collector = HighwayWayCollector()
    collector.apply_file(str(args.pbf), locations=True)
    LOGGER.info(
        "Read %d highway ways from %s", collector.highway_ways, args.pbf
    )

    rows: list[dict[str, Any]] = []
    invalid_ways = 0
    for way_id, tags, coords in collector.ways:
        if len(coords) < 2:
            invalid_ways += 1
            LOGGER.debug("way/%d has fewer than 2 valid coordinates; skipped", way_id)
            continue
        try:
            orig_geom = LineString(coords)
            if orig_geom.is_empty or not orig_geom.is_valid:
                invalid_ways += 1
                LOGGER.debug("way/%d has empty/invalid geometry; skipped", way_id)
                continue
        except Exception as error:  # noqa: BLE001 - defensive per-way skip
            invalid_ways += 1
            LOGGER.debug("way/%d geometry error: %s", way_id, error)
            continue

        rows.extend(
            clip_way(
                way_id=way_id,
                tags=tags,
                orig_geom=orig_geom,
                core_geom=core_geom,
                buffer_geom=buffer_geom,
                prepared_core=prepared_core,
                prepared_buffer=prepared_buffer,
            )
        )

    gdf = build_geodataframe(rows)
    gdf, dropped_short = attach_length_and_filter(gdf, args.min_length_m)
    write_output(gdf, args.output)
    LOGGER.info(
        "Wrote %d features to %s (%d short segments filtered)",
        len(gdf),
        args.output,
        dropped_short,
    )

    zone_counts = {"core": 0, "buffer": 0}
    if not gdf.empty:
        for zone, count in gdf["zone"].value_counts().items():
            zone_counts[str(zone)] = int(count)

    clipped_ways = (
        int(gdf.loc[gdf["is_clipped"], "osm_id"].nunique()) if not gdf.empty else 0
    )
    clipped_features = int(gdf["is_clipped"].sum()) if not gdf.empty else 0

    finished_at = datetime.now(timezone.utc)
    elapsed = round(time.perf_counter() - start_clock, 3)
    summary = {
        "started_at_utc": started_at.isoformat(),
        "finished_at_utc": finished_at.isoformat(),
        "elapsed_seconds": elapsed,
        "pbf": str(args.pbf),
        "output": str(args.output),
        "crs_output": SOURCE_CRS,
        "crs_metric": METRIC_CRS,
        "min_length_m": args.min_length_m,
        "total_highway_ways": collector.highway_ways,
        "invalid_ways_skipped": invalid_ways,
        "feature_counts": zone_counts,
        "total_features": int(len(gdf)),
        "clipped_ways": clipped_ways,
        "clipped_features": clipped_features,
        "dropped_short_segments": dropped_short,
    }
    write_summary(summary, args.summary)
    LOGGER.info("Summary written to %s", args.summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
