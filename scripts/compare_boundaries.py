#!/usr/bin/env python3
"""Compare two WGS84 GeoJSON Polygons; measure geodesically and overlay in UTM 48N."""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import math
import platform
import sys
from importlib.metadata import version
from pathlib import Path
from typing import Any

import pyproj
from pyproj import Geod, Transformer
from shapely.geometry import Point, Polygon, mapping

try:
    from shapely import transform as shapely_transform
except ImportError:
    shapely_transform = None
from shapely.ops import transform as legacy_transform

GEOD = Geod(ellps="WGS84")
TO_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32648", always_xy=True)
TO_WGS = Transformer.from_crs("EPSG:32648", "EPSG:4326", always_xy=True)


def runtime_tool_versions() -> dict[str, str]:
    details = io.StringIO()
    show_versions = getattr(pyproj, "show_versions", None)
    if show_versions is not None:
        with contextlib.redirect_stdout(details):
            show_versions()
    proj_runtime = next(
        (line.split(":", 1)[1].strip() for line in details.getvalue().splitlines()
         if line.strip().startswith("PROJ (runtime):")),
        "not reported by pyproj",
    )
    return {
        "python": platform.python_version(),
        "Shapely": version("Shapely"),
        "pyproj": version("pyproj"),
        "PROJ": proj_runtime,
    }


def load_polygon(path: Path) -> tuple[dict, Polygon]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("type") != "FeatureCollection":
        raise ValueError(f"{path}: expected GeoJSON FeatureCollection")
    crs = data.get("crs")
    if crs is not None:
        crs_name = crs.get("properties", {}).get("name", "") if isinstance(crs, dict) else ""
        if not any(token in crs_name.upper() for token in ("EPSG:4326", "CRS84")):
            raise ValueError(f"{path}: expected WGS84 GeoJSON, got CRS {crs_name!r}")
    features = data.get("features")
    if not isinstance(features, list) or len(features) != 1:
        raise ValueError(f"{path}: expected exactly one GeoJSON Feature")
    feature = features[0]
    if not isinstance(feature, dict) or feature.get("type") != "Feature":
        raise ValueError(f"{path}: expected a GeoJSON Feature")
    geometry = feature.get("geometry")
    if not isinstance(geometry, dict) or geometry.get("type") != "Polygon":
        raise ValueError(f"{path}: expected Polygon geometry")
    coordinates = geometry.get("coordinates")
    if not isinstance(coordinates, list) or not coordinates:
        raise ValueError(f"{path}: Polygon has no rings")
    for ring in coordinates:
        if not isinstance(ring, list) or len(ring) < 4 or ring[0] != ring[-1]:
            raise ValueError(f"{path}: Polygon ring must have at least four coordinates and be closed")
        for point in ring:
            if (not isinstance(point, (list, tuple)) or len(point) < 2
                    or any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in point[:2])):
                raise ValueError(f"{path}: expected numeric [longitude, latitude] coordinates")
            lon, lat = point[:2]
            if not math.isfinite(lon) or not math.isfinite(lat) or not -180 <= lon <= 180 or not -90 <= lat <= 90:
                raise ValueError(f"{path}: invalid WGS84 coordinate {point!r}")
    polygon = Polygon(coordinates[0], coordinates[1:])
    if polygon.is_empty or not polygon.is_valid or polygon.area == 0:
        raise ValueError(f"{path}: Polygon is empty, zero-area, or invalid")
    return feature, polygon


def reproject(geom, transformer: Transformer):
    if shapely_transform is not None:
        try:
            return shapely_transform(geom, transformer.transform, interleaved=False)
        except TypeError:
            pass  # Shapely 2.0 lacks the interleaved argument.
    return legacy_transform(transformer.transform, geom)


def geodesic(polygon: Polygon) -> tuple[float, float]:
    area_ha = perimeter_km = 0.0
    for index, ring in enumerate([polygon.exterior, *polygon.interiors]):
        coords = list(ring.coords)
        area, perimeter = GEOD.polygon_area_perimeter(
            [point[0] for point in coords], [point[1] for point in coords]
        )
        area_ha += abs(area) / 10000 * (1 if index == 0 else -1)
        perimeter_km += perimeter / 1000
    return area_ha, perimeter_km


def distance_stats(vertices, other: Polygon) -> dict[str, float]:
    distances = [other.distance(Point(x, y)) for x, y, *_ in vertices]
    return {"max_m": round(max(distances), 1), "mean_m": round(sum(distances) / len(distances), 1)}


def geometry_feature(geom, role: str, properties: dict) -> dict:
    return {
        "type": "Feature",
        "properties": {"boundary_role": role, **properties},
        "geometry": mapping(reproject(geom, TO_WGS)),
    }


def compare(primary_path: Path, secondary_path: Path) -> tuple[dict, dict]:
    primary_feature, primary_ll = load_polygon(primary_path)
    secondary_feature, secondary_ll = load_polygon(secondary_path)
    primary = reproject(primary_ll, TO_UTM)
    secondary = reproject(secondary_ll, TO_UTM)
    primary_only = primary.difference(secondary)
    secondary_only = secondary.difference(primary)
    intersection = primary.intersection(secondary)
    p_area, p_perim = geodesic(primary_ll)
    s_area, s_perim = geodesic(secondary_ll)
    metrics: dict[str, Any] = {
        "primary": {
            "file": primary_path.as_posix(), "name": primary_feature.get("properties", {}).get("name"),
            "area_ha_geodesic": round(p_area, 2), "perimeter_km_geodesic": round(p_perim, 3),
            "vertices": len(primary_ll.exterior.coords) - 1,
        },
        "secondary": {
            "file": secondary_path.as_posix(), "name": secondary_feature.get("properties", {}).get("name"),
            "area_ha_geodesic": round(s_area, 2), "perimeter_km_geodesic": round(s_perim, 3),
            "vertices": len(secondary_ll.exterior.coords) - 1,
        },
        "utm_crs": "EPSG:32648",
        "overlay_ha": {
            "primary_only": round(primary_only.area / 10000, 2),
            "secondary_only": round(secondary_only.area / 10000, 2),
            "intersection": round(intersection.area / 10000, 2),
        },
        "vertex_distance": {
            "primary_vertices_to_secondary": distance_stats(primary.exterior.coords, secondary),
            "secondary_vertices_to_primary": distance_stats(secondary.exterior.coords, primary),
        },
        "primary_bounds_wgs84": [round(value, 7) for value in primary_ll.bounds],
        "secondary_bounds_wgs84": [round(value, 7) for value in secondary_ll.bounds],
    }
    output = {
        "type": "FeatureCollection",
        "name": "hoa-lac-boundary-comparison",
        "features": [
            geometry_feature(primary, "study_area_primary", {"name": metrics["primary"]["name"]}),
            geometry_feature(secondary, "osm_campus_candidate", {"name": metrics["secondary"]["name"]}),
            geometry_feature(primary_only, "primary_only", {"area_ha_utm": metrics["overlay_ha"]["primary_only"]}),
            geometry_feature(secondary_only, "secondary_only", {"area_ha_utm": metrics["overlay_ha"]["secondary_only"]}),
            geometry_feature(intersection, "intersection", {"area_ha_utm": metrics["overlay_ha"]["intersection"]}),
        ],
    }
    return output, metrics


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--primary", type=Path, required=True)
    parser.add_argument("--secondary", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--metrics", type=Path, required=True)
    args = parser.parse_args()
    try:
        output, metrics = compare(args.primary, args.secondary)
    except (ValueError, KeyError) as error:
        parser.error(str(error))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(output, ensure_ascii=False, indent=2) + "\n")
    metrics["comparison_geojson"] = {
        "file": args.output.as_posix(),
        "sha256": hashlib.sha256(args.output.read_bytes()).hexdigest(),
        "features": [feature["properties"]["boundary_role"] for feature in output["features"]],
    }
    metrics["tool_versions"] = runtime_tool_versions()
    args.metrics.parent.mkdir(parents=True, exist_ok=True)
    with args.metrics.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(metrics, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
