#!/usr/bin/env python3
"""Chuyển một OSM way dạng polygon (XML) thành GeoJSON boundary.

File XML tải từ openstreetmap.org (ví dụ qua JOSM hoặc /api/0.6/way/{id})
thường chỉ chứa danh sách <nd ref="..."/> mà không kèm toạ độ node. Khi đó
script tự tải toạ độ các node còn thiếu từ OSM API và ghép lại thành vòng
polygon. Toạ độ đầu ra theo EPSG:4326, thứ tự [lon, lat] đúng RFC 7946.

Ví dụ:
    python scripts/osm_way_to_geojson.py "923220611 (1).xml" \
        --output data/boundary/hoa-lac-study-area.geojson
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

OSM_API = "https://api.openstreetmap.org/api/0.6"
NODE_BATCH_SIZE = 100


def parse_osm(xml_path: Path) -> tuple[dict[int, tuple[float, float]], list[ET.Element]]:
    """Trả về ({node_id: (lon, lat)}, [way elements])."""
    root = ET.parse(xml_path).getroot()
    nodes: dict[int, tuple[float, float]] = {}
    for node in root.findall("node"):
        if node.get("visible") == "false":
            continue
        lat, lon = node.get("lat"), node.get("lon")
        if lat is not None and lon is not None:
            nodes[int(node.get("id"))] = (float(lon), float(lat))
    return nodes, root.findall("way")


def fetch_nodes(node_ids: list[int]) -> dict[int, tuple[float, float]]:
    """Tải toạ độ node theo lô từ OSM API chính thức."""
    nodes: dict[int, tuple[float, float]] = {}
    for start in range(0, len(node_ids), NODE_BATCH_SIZE):
        batch = node_ids[start : start + NODE_BATCH_SIZE]
        url = f"{OSM_API}/nodes?nodes={','.join(map(str, batch))}"
        request = urllib.request.Request(
            url, headers={"User-Agent": "HolaRoute-boundary-converter/1.0"}
        )
        with urllib.request.urlopen(request, timeout=60) as response:
            root = ET.fromstring(response.read())
        for node in root.findall("node"):
            nodes[int(node.get("id"))] = (float(node.get("lon")), float(node.get("lat")))
    return nodes


def signed_area(ring: list[tuple[float, float]]) -> float:
    """Diện tích có dấu (shoelace); dương là chiều ngược kim đồng hồ."""
    total = 0.0
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        total += x1 * y2 - x2 * y1
    return total / 2.0


def build_geojson(
    xml_path: Path, way_id: int | None, output: Path, source_url: str | None
) -> dict:
    nodes, ways = parse_osm(xml_path)
    if not ways:
        raise SystemExit(f"Không tìm thấy <way> nào trong {xml_path}")
    if way_id is None:
        if len(ways) != 1:
            ids = ", ".join(w.get("id", "?") for w in ways)
            raise SystemExit(f"File có nhiều way ({ids}); hãy truyền --way-id")
        way = ways[0]
    else:
        way = next((w for w in ways if int(w.get("id")) == way_id), None)
        if way is None:
            raise SystemExit(f"Không tìm thấy way/{way_id} trong {xml_path}")

    refs = [int(nd.get("ref")) for nd in way.findall("nd")]
    if len(refs) < 4 or refs[0] != refs[-1]:
        raise SystemExit(
            "Way không phải polygon khép kín (cần >= 4 node và node đầu = node cuối)"
        )

    missing = sorted({ref for ref in refs if ref not in nodes})
    if missing:
        print(f"Tải {len(missing)} toạ độ node còn thiếu từ OSM API...")
        nodes.update(fetch_nodes(missing))
    still_missing = [ref for ref in refs if ref not in nodes]
    if still_missing:
        raise SystemExit(f"Không lấy được toạ độ cho node: {still_missing}")

    ring = [nodes[ref] for ref in refs]
    if signed_area(ring) < 0:
        ring.reverse()

    tags = {tag.get("k"): tag.get("v") for tag in way.findall("tag")}
    osm_way_id = int(way.get("id"))
    return {
        "type": "FeatureCollection",
        "name": "hoa-lac-study-area",
        "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:OGC:1.3:CRS84"}},
        "features": [
            {
                "type": "Feature",
                "id": f"way/{osm_way_id}",
                "properties": {
                    "boundary_role": "study_area_candidate",
                    "osm_type": "way",
                    "osm_id": osm_way_id,
                    "osm_version": int(way.get("version")),
                    "osm_timestamp": way.get("timestamp"),
                    "osm_changeset": int(way.get("changeset")),
                    "name": tags.get("name"),
                    "name_en": tags.get("name:en"),
                    "amenity": tags.get("amenity"),
                    "education": tags.get("education"),
                    "check_date": tags.get("check_date"),
                    "tags": tags,
                    "source": "OpenStreetMap",
                    "source_url": source_url
                    or f"https://www.openstreetmap.org/way/{osm_way_id}",
                    "license": "ODbL 1.0",
                    "attribution": "© OpenStreetMap contributors",
                    "retrieved_at_utc": datetime.now(timezone.utc)
                    .replace(microsecond=0)
                    .isoformat(),
                },
                "geometry": {"type": "Polygon", "coordinates": [ring]},
            }
        ],
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="File OSM XML chứa way")
    parser.add_argument("--way-id", type=int, help="ID way cần chuyển (mặc định: way duy nhất)")
    parser.add_argument("--output", type=Path, required=True, help="Đường dẫn GeoJSON đầu ra")
    parser.add_argument("--source-url", help="URL nguồn ghi vào properties")
    args = parser.parse_args()

    data = build_geojson(args.input, args.way_id, args.output, args.source_url)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Đã ghi {args.output}")


if __name__ == "__main__":
    main()
