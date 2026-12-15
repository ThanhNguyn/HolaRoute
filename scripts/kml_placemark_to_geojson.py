#!/usr/bin/env python3
"""Convert one named KML Polygon placemark to a provenance-rich GeoJSON."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

from pyproj import Geod
from shapely.geometry import Polygon

NS = {"k": "http://www.opengis.net/kml/2.2"}
GEOD = Geod(ellps="WGS84")
DEFAULT_SOURCE_URL = "https://www.google.com/maps/d/viewer?mid=1D9Eaubo9sK9_KCTOqSD4n2_5AbZkoV4"
KML_URL = "https://www.google.com/maps/d/kml?mid=1D9Eaubo9sK9_KCTOqSD4n2_5AbZkoV4&forcekml=1"


def read_kml(source: str) -> bytes:
    if source.startswith(("http://", "https://")):
        with urllib.request.urlopen(source, timeout=120) as response:
            return response.read()
    return Path(source).read_bytes()


def text(element: ET.Element, path: str) -> str:
    return (element.findtext(path, default="", namespaces=NS) or "").strip()


def placemarks(root: ET.Element) -> list[tuple[str, ET.Element]]:
    """Return placemarks with their nearest KML folder name (empty at document root)."""
    result: list[tuple[str, ET.Element]] = []

    def visit(element: ET.Element, folder: str = "") -> None:
        for child in element:
            if child.tag == f"{{{NS['k']}}}Folder":
                visit(child, text(child, "k:name"))
            elif child.tag == f"{{{NS['k']}}}Placemark":
                result.append((folder, child))
            else:
                visit(child, folder)

    visit(root)
    return result


def parse_ring(element: ET.Element) -> list[tuple[float, float]]:
    raw = (element.text or "").strip()
    if not raw:
        raise ValueError("Polygon ring has no coordinates")
    points = []
    for item in raw.split():
        parts = item.split(",")
        if len(parts) < 2:
            raise ValueError(f"Invalid KML coordinate: {item!r}")
        lon, lat = float(parts[0]), float(parts[1])
        if not (-180 <= lon <= 180 and -90 <= lat <= 90):
            raise ValueError(f"Invalid WGS84 coordinate: {item!r}")
        points.append((lon, lat))
    if len(points) < 4 or points[0] != points[-1]:
        raise ValueError("Polygon ring must have at least four coordinates and be closed")
    return points


def polygon_coordinates(
    placemark: ET.Element, allow_closed_line: bool = False
) -> tuple[list[list[tuple[float, float]]], str]:
    polygons = placemark.findall(".//k:Polygon", NS)
    lines = placemark.findall(".//k:LineString", NS)
    if placemark.find(".//k:MultiGeometry", NS) is not None or placemark.find(".//k:Point", NS) is not None:
        raise ValueError("Placemark has unsupported or mixed geometry types; split it before conversion")
    if len(polygons) > 1 or len(lines) > 1 or (polygons and lines):
        raise ValueError("Placemark has multiple or mixed geometry types; split it before conversion")
    polygon = polygons[0] if polygons else None
    if polygon is None:
        line = placemark.find(".//k:LineString/k:coordinates", NS)
        if line is None:
            raise ValueError("Placemark has no Polygon geometry")
        if not allow_closed_line:
            raise ValueError("Placemark geometry is LineString, not Polygon; explicit conversion option required")
        rings = [parse_ring(line)]
        polygon = None
        source_geometry_type = "LineString"
    else:
        outer = polygon.find("k:outerBoundaryIs/k:LinearRing/k:coordinates", NS)
        if outer is None:
            raise ValueError("Polygon has no outer boundary")
        rings = [parse_ring(outer)]
        source_geometry_type = "Polygon"
    if polygon is not None:
        for inner in polygon.findall("k:innerBoundaryIs/k:LinearRing/k:coordinates", NS):
            rings.append(parse_ring(inner))
    shape = Polygon(rings[0], rings[1:])
    if shape.is_empty or not shape.is_valid or shape.area == 0:
        raise ValueError("KML Polygon is empty, zero-area, or invalid (including self-intersection)")
    # GeoJSON RFC 7946 right-hand rule: exterior counter-clockwise, holes clockwise.
    normalized = []
    for index, ring in enumerate(rings):
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:]))
        if (area < 0) != (index > 0):
            ring = list(reversed(ring))
        normalized.append(ring)
    return normalized, source_geometry_type


def convert_kml(
    raw: bytes,
    placemark_name: str,
    folder_name: str | None = None,
    output_name: str = "boundary",
    name_output: str | None = None,
    role: str = "study_area",
    source_url: str | None = None,
    allow_closed_line: bool = False,
) -> dict:
    root = ET.fromstring(raw)
    matches = [
        (folder, pm)
        for folder, pm in placemarks(root)
        if (text(pm, "k:name") == placemark_name or text(pm, "k:description") == placemark_name)
        and (folder_name is None or folder == folder_name)
    ]
    if len(matches) != 1:
        raise ValueError(
            f"Expected exactly one placemark matching {placemark_name!r}; found {len(matches)}. "
            "Use --folder to disambiguate."
        )
    folder, pm = matches[0]
    rings, source_geometry_type = polygon_coordinates(pm, allow_closed_line)
    area = perimeter = 0.0
    for index, ring in enumerate(rings):
        ring_area, ring_perimeter = GEOD.polygon_area_perimeter(
            [point[0] for point in ring], [point[1] for point in ring]
        )
        area += abs(ring_area) * (1 if index == 0 else -1)
        perimeter += ring_perimeter
    return {
        "type": "FeatureCollection",
        "name": output_name,
        "features": [{
            "type": "Feature",
            "id": f"kml:{folder}:{placemark_name}",
            "properties": {
                "boundary_role": role,
                "name": name_output or placemark_name,
                "source": "Green & Smart Campus Map – ĐHQGHN Hòa Lạc (Google My Maps)",
                "source_layer": folder,
                "source_placemark": placemark_name,
                "source_description": text(pm, "k:description"),
                "source_geometry_type": source_geometry_type,
                "geometry_conversion": "closed LineString explicitly interpreted as Polygon" if source_geometry_type == "LineString" else "none",
                "source_url": source_url or DEFAULT_SOURCE_URL,
                "kml_url": KML_URL,
                "license": "Google Maps/My Maps terms; VNU-published reference, not open GIS data",
                "attribution": "ĐHQGHN – Green & Smart Campus Map",
                "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
                "source_sha256": hashlib.sha256(raw).hexdigest(),
                "geometry_crs": "EPSG:4326",
                "area_ha_geodesic": round(area / 10000, 2),
                "perimeter_km_geodesic": round(perimeter / 1000, 3),
                "vertex_count": len(rings[0]) - 1,
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": [[[round(lon, 7), round(lat, 7)] for lon, lat in ring] for ring in rings],
            },
        }],
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="KML file path or URL")
    parser.add_argument("--placemark", required=True, help="Exact placemark name or description")
    parser.add_argument("--folder", help="Restrict search to this exact folder name")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--name-output", help="Name written to properties.name")
    parser.add_argument("--role", default="study_area", help="boundary_role")
    parser.add_argument("--source-url", help="URL of the source map")
    parser.add_argument(
        "--closed-linestring-as-polygon", action="store_true",
        help="Explicitly treat a closed LineString as a Polygon (required for the RG 1000 ha KML placemark)",
    )
    args = parser.parse_args()

    data = convert_kml(read_kml(args.input), args.placemark, args.folder, args.output.stem,
                       args.name_output, args.role, args.source_url, args.closed_linestring_as_polygon)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    print(f"Wrote {args.output} ({data['features'][0]['properties']['area_ha_geodesic']} ha)")


if __name__ == "__main__":
    main()
