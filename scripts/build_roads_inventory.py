#!/usr/bin/env python3
"""Build a conservative OSM highway-way inventory for the Hòa Lạc study polygon."""

import csv
import json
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


def inside_or_on_boundary(point, ring):
    x, y = point
    inside = False
    for i, (x1, y1) in enumerate(ring):
        x2, y2 = ring[(i + 1) % len(ring)]
        cross = (x - x1) * (y2 - y1) - (y - y1) * (x2 - x1)
        if abs(cross) < 1e-12 and min(x1, x2) <= x <= max(x1, x2) and min(y1, y2) <= y <= max(y1, y2):
            return True
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def main():
    boundary = json.loads(BOUNDARY.read_text(encoding="utf-8"))
    ring = boundary["features"][0]["geometry"]["coordinates"][0]
    assert inside_or_on_boundary(ring[0], ring)

    osm = ET.parse(SOURCE).getroot()
    node_coords = {
        node.attrib["id"]: [float(node.attrib["lon"]), float(node.attrib["lat"])]
        for node in osm.findall("node")
    }
    rows = []
    for way in osm.findall("way"):
        tags = {tag.attrib["k"]: tag.attrib["v"] for tag in way.findall("tag")}
        if "highway" not in tags:
            continue
        refs = [node.attrib["ref"] for node in way.findall("nd")]
        if not any(
            ref in node_coords and inside_or_on_boundary(node_coords[ref], ring)
            for ref in refs
        ):
            continue

        coordinates = [node_coords[ref] for ref in refs if ref in node_coords]
        complete = len(coordinates) == len(refs)
        geometry = (
            json.dumps({"type": "LineString", "coordinates": coordinates}, separators=(",", ":"))
            if complete and len(coordinates) >= 2 else ""
        )
        row = {field: tags.get(field, "") for field in FIELDS}
        row.update({
            "osm_way_id": way.attrib["id"],
            "version": way.attrib.get("version", ""),
            "timestamp": way.attrib.get("timestamp", ""),
            "changeset": way.attrib.get("changeset", ""),
            "node_ids": json.dumps(refs, separators=(",", ":")),
            "geometry_wgs84": geometry,
            "geometry_complete": str(complete).lower(),
            "missing_node_count": len(refs) - len(coordinates),
            "selection_rule": "at least one way node is inside/on the study polygon",
            "provenance_status": "osm_only",
            "access_status": "unknown",
            "raw_tags_json": json.dumps(tags, ensure_ascii=False, sort_keys=True, separators=(",", ":")),
        })
        rows.append(row)

    rows.sort(key=lambda row: int(row["osm_way_id"]))
    ids = [row["osm_way_id"] for row in rows]
    assert rows and len(ids) == len(set(ids)), "Expected non-empty inventory with unique OSM way IDs"
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    counts = Counter(row["highway"] for row in rows)
    incomplete = sum(row["geometry_complete"] == "false" for row in rows)
    print(f"Wrote {len(rows)} highway ways to {OUTPUT.relative_to(ROOT)}")
    print(f"Highway types: {dict(sorted(counts.items()))}")
    print(f"Incomplete geometry: {incomplete}; all access_status values remain unknown")


if __name__ == "__main__":
    main()
