#!/usr/bin/env python3
"""Convert a closed OSM way to GeoJSON using coordinates in the saved XML snapshot."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

from pyproj import Geod
from shapely.geometry import Polygon

OSM_API = "https://api.openstreetmap.org/api/0.6"
NODE_BATCH_SIZE = 100
GEOD = Geod(ellps="WGS84")


def parse_osm(xml_path: Path) -> tuple[dict[int, tuple[float, float]], list[ET.Element], bytes]:
    raw = xml_path.read_bytes()
    root = ET.fromstring(raw)
    if root.tag != "osm":
        raise ValueError("Input is not an OSM XML document")
    nodes: dict[int, tuple[float, float]] = {}
    seen_node_ids = set()
    for node in root.findall("node"):
        node_id = int(node.attrib["id"])
        if node_id in seen_node_ids:
            raise ValueError(f"Duplicate OSM node ID: {node_id}")
        seen_node_ids.add(node_id)
        if node.get("visible") == "false":
            continue
        lat, lon = node.get("lat"), node.get("lon")
        if lat is not None and lon is not None:
            nodes[node_id] = (float(lon), float(lat))
    ways = root.findall("way")
    ids = [int(way.attrib["id"]) for way in ways]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate OSM way IDs in source snapshot")
    return nodes, ways, raw


def fetch_nodes(node_ids: list[int]) -> dict[int, tuple[float, float]]:
    """Explicit, non-snapshot supplement: retrieve missing node coordinates from live OSM API."""
    nodes: dict[int, tuple[float, float]] = {}
    for start in range(0, len(node_ids), NODE_BATCH_SIZE):
        batch = node_ids[start : start + NODE_BATCH_SIZE]
        url = f"{OSM_API}/nodes?nodes={','.join(map(str, batch))}"
        request = urllib.request.Request(url, headers={"User-Agent": "HolaRoute-boundary-converter/1.0"})
        with urllib.request.urlopen(request, timeout=60) as response:
            root = ET.fromstring(response.read())
        for node in root.findall("node"):
            node_id = int(node.attrib["id"])
            if node_id in nodes:
                raise ValueError(f"Duplicate OSM node ID in API response: {node_id}")
            nodes[node_id] = (float(node.attrib["lon"]), float(node.attrib["lat"]))
    return nodes


def signed_area(ring: list[tuple[float, float]]) -> float:
    return sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(ring, ring[1:])) / 2


def build_geojson(
    xml_path: Path,
    way_id: int | None,
    output: Path,
    source_url: str | None,
    role: str,
    name_output: str | None,
    fetch_missing: bool = False,
) -> dict:
    nodes, ways, raw = parse_osm(xml_path)
    if not ways:
        raise ValueError(f"No <way> elements in {xml_path}")
    if way_id is None:
        if len(ways) != 1:
            raise ValueError("Input has multiple ways; specify --way-id")
        way = ways[0]
    else:
        matches = [way for way in ways if int(way.attrib["id"]) == way_id]
        if len(matches) != 1:
            raise ValueError(f"Expected exactly one way/{way_id}; found {len(matches)}")
        way = matches[0]

    refs = [int(nd.attrib["ref"]) for nd in way.findall("nd")]
    if len(refs) < 4 or refs[0] != refs[-1]:
        raise ValueError("OSM way is not a closed polygon (at least four refs; first must equal last)")
    missing = sorted(set(ref for ref in refs if ref not in nodes))
    supplemental_at = None
    if missing and fetch_missing:
        nodes.update(fetch_nodes(missing))
        supplemental_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    still_missing = sorted(set(ref for ref in refs if ref not in nodes))
    if still_missing:
        raise ValueError(f"Missing node coordinates in saved snapshot: {still_missing}")

    ring = [nodes[ref] for ref in refs]
    if any(not math.isfinite(x) or not math.isfinite(y) or not -180 <= x <= 180 or not -90 <= y <= 90
           for x, y in ring):
        raise ValueError("Way contains invalid WGS84 coordinates")
    if len(set(ring[:-1])) < 3:
        raise ValueError("Way polygon has fewer than three unique vertices")
    if signed_area(ring) < 0:
        ring.reverse()
    polygon = Polygon(ring)
    if polygon.is_empty or not polygon.is_valid or polygon.area == 0:
        raise ValueError("OSM way does not form a valid, non-zero-area Polygon")

    tags = {}
    for tag in way.findall("tag"):
        key = tag.attrib["k"]
        if key in tags:
            raise ValueError(f"Duplicate OSM tag key {key!r} on way/{way.attrib['id']}")
        tags[key] = tag.attrib["v"]
    osm_way_id = int(way.attrib["id"])
    area, perimeter = GEOD.polygon_area_perimeter([p[0] for p in ring], [p[1] for p in ring])
    properties = {
        "boundary_role": role,
        "osm_type": "way",
        "osm_id": osm_way_id,
        "osm_version": int(way.attrib["version"]),
        "osm_timestamp": way.attrib["timestamp"],
        "osm_changeset": int(way.attrib["changeset"]),
        "name": name_output or tags.get("name"),
        "name_en": tags.get("name:en"),
        "amenity": tags.get("amenity"),
        "education": tags.get("education"),
        "check_date": tags.get("check_date"),
        "tags": tags,
        "source": "OpenStreetMap",
        "source_url": source_url or f"https://www.openstreetmap.org/way/{osm_way_id}",
        "source_xml_sha256": hashlib.sha256(raw).hexdigest(),
        "node_coordinates_source": "live_osm_api_supplement" if supplemental_at else "source_xml_snapshot",
        "license": "ODbL 1.0",
        "attribution": "© OpenStreetMap contributors",
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "geometry_crs": "EPSG:4326",
        "area_ha_geodesic": round(abs(area) / 10000, 2),
        "perimeter_km_geodesic": round(perimeter / 1000, 3),
        "vertex_count": len(ring) - 1,
    }
    if supplemental_at:
        properties["supplemental_node_fetch"] = {
            "source_url": f"{OSM_API}/nodes",
            "retrieved_at_utc": supplemental_at,
            "node_ids": missing,
            "warning": "Live API coordinates may not match the historical way XML snapshot.",
        }
    return {
        "type": "FeatureCollection",
        "name": output.stem,
        "features": [{
            "type": "Feature",
            "id": f"way/{osm_way_id}",
            "properties": properties,
            "geometry": {"type": "Polygon", "coordinates": [ring]},
        }],
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Saved OSM XML snapshot")
    parser.add_argument("--way-id", type=int, help="OSM way ID (required if multiple ways)")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--source-url")
    parser.add_argument("--role", default="osm_way_candidate")
    parser.add_argument("--name-output")
    parser.add_argument(
        "--fetch-missing-nodes", action="store_true",
        help="Explicitly supplement missing coordinates from the live OSM API; not snapshot-reproducible",
    )
    args = parser.parse_args()
    try:
        data = build_geojson(args.input, args.way_id, args.output, args.source_url,
                             args.role, args.name_output, args.fetch_missing_nodes)
    except (ValueError, KeyError, ET.ParseError) as error:
        parser.error(str(error))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
