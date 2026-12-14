#!/usr/bin/env python3
"""Build an OSM highway-way inventory intersecting the Hòa Lạc study polygon."""

import csv
import json
import math
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/raw/osm-hoa-lac-osm-api-map.xml"
BOUNDARY = ROOT / "data/boundary/hoa-lac-study-area.geojson"
OUTPUT = ROOT / "data/derived/roads-inventory.csv"

FIELDS = [
    "osm_way_id", "version", "timestamp", "changeset", "highway", "name", "ref",
    "oneway", "access", "foot", "vehicle", "motor_vehicle", "motorcycle", "motorcar",
    "access:conditional", "foot:conditional", "vehicle:conditional",
    "motor_vehicle:conditional", "motorcycle:conditional", "motorcar:conditional",
    "surface", "smoothness", "width", "maxspeed", "service", "construction",
    "bridge", "tunnel", "layer", "ford", "node_ids", "geometry_wgs84",
    "geometry_complete", "missing_node_count", "selection_rule", "provenance_status",
    "access_status", "raw_tags_json",
]
EPSILON = 1e-12


def orientation(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def on_segment(a, b, point):
    return (
        abs(orientation(a, b, point)) <= EPSILON
        and min(a[0], b[0]) - EPSILON <= point[0] <= max(a[0], b[0]) + EPSILON
        and min(a[1], b[1]) - EPSILON <= point[1] <= max(a[1], b[1]) + EPSILON
    )


def segments_intersect(a, b, c, d):
    o1, o2 = orientation(a, b, c), orientation(a, b, d)
    o3, o4 = orientation(c, d, a), orientation(c, d, b)
    if ((o1 > EPSILON and o2 < -EPSILON) or (o1 < -EPSILON and o2 > EPSILON)) and (
        (o3 > EPSILON and o4 < -EPSILON) or (o3 < -EPSILON and o4 > EPSILON)
    ):
        return True
    return (
        (abs(o1) <= EPSILON and on_segment(a, b, c))
        or (abs(o2) <= EPSILON and on_segment(a, b, d))
        or (abs(o3) <= EPSILON and on_segment(c, d, a))
        or (abs(o4) <= EPSILON and on_segment(c, d, b))
    )


def point_in_ring(point, ring):
    inside = False
    for a, b in zip(ring, ring[1:]):
        if on_segment(a, b, point):
            return True
        if (a[1] > point[1]) != (b[1] > point[1]):
            crossing_x = (b[0] - a[0]) * (point[1] - a[1]) / (b[1] - a[1]) + a[0]
            if point[0] < crossing_x:
                inside = not inside
    return inside


def validate_ring(raw_ring):
    if not isinstance(raw_ring, list) or len(raw_ring) < 4:
        raise ValueError("Polygon exterior ring must contain at least four coordinates")
    ring = []
    for coordinate in raw_ring:
        if (
            not isinstance(coordinate, list)
            or len(coordinate) != 2
            or any(isinstance(value, bool) or not isinstance(value, (int, float)) for value in coordinate)
        ):
            raise ValueError("Expected numeric 2D [longitude, latitude] coordinates")
        x, y = coordinate
        if not math.isfinite(x) or not math.isfinite(y) or not -180 <= x <= 180 or not -90 <= y <= 90:
            raise ValueError(f"Invalid WGS84 coordinate: {coordinate!r}")
        ring.append((x, y))
    if ring[0] != ring[-1]:
        raise ValueError("Polygon exterior ring is not closed")
    if any(a == b for a, b in zip(ring, ring[1:])):
        raise ValueError("Polygon exterior ring has consecutive duplicate coordinates")
    if abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:])) / 2) <= EPSILON:
        raise ValueError("Polygon exterior ring has zero area")

    edge_count = len(ring) - 1
    for i in range(edge_count):
        for j in range(i + 1, edge_count):
            adjacent = j == i + 1 or (i == 0 and j == edge_count - 1)
            if adjacent:
                if j == i + 1:
                    shared, left, right = ring[i + 1], ring[i], ring[j + 1]
                else:
                    shared, left, right = ring[0], ring[i + 1], ring[j]
                if abs(orientation(left, shared, right)) <= EPSILON and (
                    on_segment(left, shared, right) or on_segment(shared, right, left)
                ):
                    raise ValueError("Polygon exterior ring has overlapping adjacent edges")
            elif segments_intersect(ring[i], ring[i + 1], ring[j], ring[j + 1]):
                raise ValueError("Polygon exterior ring self-intersects")
    return ring


def load_study_polygon(path):
    document = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(document, dict) or document.get("type") != "FeatureCollection" or len(document.get("features", [])) != 1:
        raise ValueError("Expected a non-empty GeoJSON FeatureCollection with exactly one feature")
    crs = document.get("crs")
    if crs is not None:
        crs_name = crs.get("properties", {}).get("name", "") if isinstance(crs, dict) else ""
        if not any(token in crs_name.upper() for token in ("EPSG:4326", "CRS84")):
            raise ValueError(f"Study boundary must use WGS84 coordinates, got CRS {crs_name!r}")
    feature = document["features"][0]
    if not isinstance(feature, dict) or feature.get("type") != "Feature":
        raise ValueError("Expected a GeoJSON Feature")
    geometry = feature.get("geometry")
    if not geometry or geometry.get("type") != "Polygon":
        raise ValueError("Study boundary must be a non-empty GeoJSON Polygon")
    coordinates = geometry.get("coordinates")
    if not isinstance(coordinates, list) or len(coordinates) != 1:
        raise ValueError("Expected one exterior ring; interior rings are not supported")
    return validate_ring(coordinates[0])


def line_intersects_polygon(line, ring):
    if len(line) < 2:
        raise ValueError("OSM highway way must have at least two coordinates")
    if any(point_in_ring(point, ring) for point in line):
        return True
    return any(
        segments_intersect(line[i], line[i + 1], ring[j], ring[j + 1])
        for i in range(len(line) - 1)
        for j in range(len(ring) - 1)
    )


def run_geometry_self_checks():
    square = validate_ring([[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]])
    assert line_intersects_polygon([(-1, 5), (11, 5)], square)
    assert not line_intersects_polygon([(-2, -2), (-1, -1)], square)
    try:
        validate_ring([[0, 0], [2, 2], [0, 2], [2, 0], [0, 0]])
    except ValueError:
        pass
    else:
        raise AssertionError("Self-intersecting polygon was accepted")


def validate_csv(path, expected_rows):
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != FIELDS:
            raise ValueError("Generated CSV schema does not match the inventory schema")
        rows = list(reader)
    ids = [row["osm_way_id"] for row in rows]
    if len(rows) != expected_rows or len(ids) != len(set(ids)):
        raise ValueError("Generated CSV row count or OSM way IDs are invalid")
    for row in rows:
        tags = json.loads(row["raw_tags_json"])
        geometry = json.loads(row["geometry_wgs84"])
        if (
            geometry.get("type") != "LineString"
            or len(geometry.get("coordinates", [])) < 2
            or row["geometry_complete"] != "true"
            or row["missing_node_count"] != "0"
            or tags.get("highway") != row["highway"]
            or row["access_status"] != "unknown"
            or row["provenance_status"] != "osm_only"
        ):
            raise ValueError(f"Invalid inventory row for OSM way {row['osm_way_id']}")
    return rows


def build_inventory(source_path=SOURCE, boundary_path=BOUNDARY, output_path=OUTPUT):
    run_geometry_self_checks()
    ring = load_study_polygon(boundary_path)
    osm = ET.parse(source_path).getroot()
    if osm.tag != "osm":
        raise ValueError("Input is not an OSM XML document")

    nodes = osm.findall("node")
    node_coords = {}
    node_ids = set()
    for node in nodes:
        node_id = node.attrib["id"]
        if node_id in node_ids:
            raise ValueError(f"Duplicate OSM node ID in source snapshot: {node_id}")
        node_ids.add(node_id)
        if node.get("visible") != "false":
            node_coords[node_id] = (float(node.attrib["lon"]), float(node.attrib["lat"]))

    ways = osm.findall("way")
    way_ids = [way.attrib["id"] for way in ways]
    if len(way_ids) != len(set(way_ids)):
        raise ValueError("Duplicate OSM way IDs in source snapshot")

    highway_ways = []
    invalid_ids = []
    for way in ways:
        tags = {}
        for tag in way.findall("tag"):
            key = tag.attrib["k"]
            if key in tags:
                raise ValueError(f"Duplicate OSM tag key {key!r} on way/{way.attrib['id']}")
            tags[key] = tag.attrib["v"]
        if "highway" not in tags:
            continue
        refs = [node.attrib["ref"] for node in way.findall("nd")]
        if len(refs) < 2 or any(ref not in node_coords for ref in refs):
            invalid_ids.append(way.attrib["id"])
            continue
        coordinates = [node_coords[ref] for ref in refs]
        if len(set(coordinates)) < 2 or any(
            not math.isfinite(x) or not math.isfinite(y) or not -180 <= x <= 180 or not -90 <= y <= 90
            for x, y in coordinates
        ):
            invalid_ids.append(way.attrib["id"])
            continue
        if line_intersects_polygon(coordinates, ring):
            highway_ways.append((way, tags, refs, coordinates))

    if invalid_ids:
        raise ValueError(
            f"Cannot test polygon intersection for {len(invalid_ids)} highway ways with missing/empty geometry; "
            f"first IDs: {', '.join(invalid_ids[:10])}"
        )

    rows = []
    for way, tags, refs, coordinates in highway_ways:
        row = {field: tags.get(field, "") for field in FIELDS}
        row.update({
            "osm_way_id": way.attrib["id"],
            "version": way.attrib.get("version", ""),
            "timestamp": way.attrib.get("timestamp", ""),
            "changeset": way.attrib.get("changeset", ""),
            "node_ids": json.dumps(refs, separators=(",", ":")),
            "geometry_wgs84": json.dumps(
                {"type": "LineString", "coordinates": coordinates}, separators=(",", ":")
            ),
            "geometry_complete": "true",
            "missing_node_count": 0,
            "selection_rule": "OSM LineString intersects validated study Polygon",
            "provenance_status": "osm_only",
            "access_status": "unknown",
            "raw_tags_json": json.dumps(tags, ensure_ascii=False, sort_keys=True, separators=(",", ":")),
        })
        rows.append(row)

    rows.sort(key=lambda row: int(row["osm_way_id"]))
    if not rows:
        raise ValueError("No highway ways intersect the study polygon")
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return validate_csv(output_path, len(rows))


def main():
    rows = build_inventory()
    counts = Counter(row["highway"] for row in rows)
    print(f"Wrote {len(rows)} intersecting highway ways to {OUTPUT.relative_to(ROOT)}")
    print(f"Highway types: {dict(sorted(counts.items()))}")
    print("Missing/empty highway geometries: 0; duplicate IDs: 0; access_status remains unknown")


if __name__ == "__main__":
    main()
