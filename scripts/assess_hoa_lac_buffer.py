#!/usr/bin/env python3
"""Assess Hola Lac connection corridors outside the VNU core and emit a candidate buffer GeoJSON.

Reads the VNU core, Phase 1 inventory, and a selected OSM XML snapshot. Does NOT
modify Phase 1 data, manifests, or the VNU boundary. Buffer extent along each
corridor is data-driven (OSM way geometry to the first arterial junction).
Lateral padding is configurable with --corridor-half-width-m.
"""

from __future__ import annotations

import argparse
import collections
import csv
import heapq
import json
import warnings
import xml.etree.ElementTree as ET
from pathlib import Path

from pyproj import Geod, Transformer
from shapely.geometry import LineString, Point, mapping, shape
from shapely.ops import nearest_points, transform, unary_union

warnings.filterwarnings("ignore", category=DeprecationWarning)

ROOT = Path(__file__).resolve().parents[1]
BOUNDARY = ROOT / "data/boundary/hoa-lac-study-area.geojson"
INVENTORY = ROOT / "data/derived/roads-inventory.csv"
OSM_XML = ROOT / "data/raw/osm-hoa-lac-osm-api-map.xml"
DEFAULT_OUT = ROOT / "data/boundary/hoa-lac-buffer-candidate.geojson"
GEOD = Geod(ellps="WGS84")
TO_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32648", always_xy=True).transform
TO_WGS = Transformer.from_crs("EPSG:32648", "EPSG:4326", always_xy=True).transform
EXCLUDED_CLASSES = {"footway", "cycleway", "path", "steps", "proposed", "construction"}
ARTERIAL_CLASSES = {"trunk", "trunk_link", "primary", "secondary"}


def load_osm(path):
    nodes, ways = {}, {}
    for _, el in ET.iterparse(path, events=("end",)):
        if el.tag == "node":
            nodes[el.get("id")] = (float(el.get("lon")), float(el.get("lat")))
        elif el.tag == "way":
            tags = {t.get("k"): t.get("v") for t in el.findall("tag")}
            ways[el.get("id")] = ([nd.get("ref") for nd in el.findall("nd")], tags)
        if el.tag in ("node", "way"):
            el.clear()
    return nodes, ways


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corridor-half-width-m", type=float, default=15.0)
    parser.add_argument("--osm-xml", type=Path, default=OSM_XML)
    parser.add_argument("--source-label", default=None, help="Stable source description for output provenance")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    source_label = args.source_label or str(args.osm_xml)

    poly = shape(json.loads(BOUNDARY.read_text(encoding="utf-8"))["features"][0]["geometry"])
    nodes, ways = load_osm(args.osm_xml)
    highway = {w: (n, t) for w, (n, t) in ways.items() if "highway" in t}
    inventory = {r["osm_way_id"]: r for r in csv.DictReader(INVENTORY.open(encoding="utf-8-sig"))}

    def inside(node_id):
        return poly.contains(Point(nodes[node_id]))

    def line_of(way_id):
        return LineString([nodes[r] for r in highway[way_id][0] if r in nodes])

    # Outside-only graph of vehicle-capable ways; used to find arterial reachability.
    vehicle = {w: (n, t) for w, (n, t) in highway.items() if t.get("highway") not in EXCLUDED_CLASSES}
    adjacency = collections.defaultdict(dict)
    edge_ways = collections.defaultdict(set)
    for wid, (refs, _) in vehicle.items():
        for a, b in zip(refs, refs[1:]):
            if a in nodes and b in nodes and not inside(a) and not inside(b):
                d = GEOD.inv(*nodes[a], *nodes[b])[2]
                adjacency[a][b] = d
                adjacency[b][a] = d
                edge_ways[frozenset((a, b))].add(wid)
    arterial_nodes = {
        r for w, (n, t) in vehicle.items() if t.get("highway") in ARTERIAL_CLASSES for r in n if r in nodes
    }

    def path_to_arterial(start_nodes):
        dist = {s: 0.0 for s in start_nodes}
        prev = {}
        pq = [(0.0, s) for s in start_nodes]
        heapq.heapify(pq)
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist.get(u, 1e12):
                continue
            if u in arterial_nodes:
                path, x = [], u
                while x in prev:
                    path.append(x)
                    x = prev[x]
                path.append(x)
                return d, u, path[::-1]
            for v, weight in adjacency[u].items():
                nd = d + weight
                if nd < dist.get(v, 1e12):
                    dist[v] = nd
                    prev[v] = u
                    heapq.heappush(pq, (nd, v))
        return None

    crossing = [
        w for w in inventory
        if w in highway and line_of(w).crosses(poly.boundary)
    ]

    confirmed = {}  # way_id -> info
    unverified = {}
    for w in sorted(crossing, key=int):
        refs, tags = highway[w]
        outside_nodes = [r for r in refs if r in nodes and not inside(r)]
        if not outside_nodes:
            continue
        if tags.get("highway") in EXCLUDED_CLASSES:
            continue
        result = path_to_arterial(outside_nodes)
        if result is None:
            unverified[w] = {"highway": tags.get("highway"), "name": tags.get("name", "")}
            continue
        dist, arterial_node, path = result
        path_ways = set()
        for a, b in zip(path, path[1:]):
            path_ways.update(edge_ways[frozenset((a, b))])
        path_ways.add(w)
        for pw in path_ways:
            confirmed.setdefault(pw, {"highway": highway[pw][1].get("highway"), "name": highway[pw][1].get("name", "")})
        confirmed[w]["arterial_node"] = arterial_node
        confirmed[w]["arterial_dist_m"] = round(dist)

    corridor_ids = sorted(confirmed, key=int)
    corridor_lines = unary_union([line_of(w).difference(poly) for w in corridor_ids])
    corridor_buffer_utm = transform(TO_UTM, corridor_lines).buffer(
        args.corridor_half_width_m, join_style=2, cap_style=2
    )
    corridor_buffer = transform(TO_WGS, corridor_buffer_utm).difference(poly)

    # Keep the previously identified gate approaches separate only while unresolved.
    gate_unverified = {w: info for w, info in unverified.items() if w in ("1569609412", "640496776")}
    unverified_lines = unary_union([line_of(w).difference(poly) for w in gate_unverified])
    blockers = [
        f"Gate {3 if wid == '1569609412' else 4} approach (way/{wid}) has no path to an arterial in the selected snapshot."
        for wid in sorted(gate_unverified, key=int)
    ]

    features = [
        {
            "type": "Feature",
            "id": "core:vnu-study-area",
            "properties": {
                "boundary_role": "core",
                "name": "Khu do thi DHQGHN tai Hoa Lac (RG 1000 ha)",
                "source": "data/boundary/hoa-lac-study-area.geojson (unchanged geometry copy)",
                "area_ha_geodesic": 1000.18,
            },
            "geometry": mapping(poly),
        },
        {
            "type": "Feature",
            "id": "buffer:candidate-corridors",
            "properties": {
                "boundary_role": "buffer_candidate",
                "status": "provisional_not_for_final_use",
                "definition": "Union of actual OSM way geometries outside the core along confirmed vehicle corridors to the first arterial junction, buffered laterally by the configurable parameter corridor_half_width_m and clipped to exclude the core.",
                "corridor_half_width_m": args.corridor_half_width_m,
                "corridor_way_ids": corridor_ids,
                "corridor_way_count": len(corridor_ids),
                "source": source_label,
                "core_overlap": False,
                "blockers": blockers,
            },
            "geometry": mapping(corridor_buffer),
        },
        {
            "type": "Feature",
            "id": "buffer:unverified-approaches",
            "properties": {
                "boundary_role": "buffer_candidate_unverified",
                "status": "none_unresolved" if not gate_unverified else "unverified_no_arterial_path_in_snapshot",
                "way_ids": sorted(gate_unverified, key=int),
                "ways": gate_unverified,
                "note": (
                    "Gate 3 and Gate 4 have paths to an arterial in this snapshot; no unresolved approach geometry."
                    if not gate_unverified else
                    "Unresolved gate approach geometry outside the core; not merged into the buffer polygon."
                ),
            },
            "geometry": mapping(unverified_lines),
        },
    ]

    fc = {
        "type": "FeatureCollection",
        "name": "hoa-lac-buffer-candidate",
        "properties": {
            "generated_from": [
                "data/boundary/hoa-lac-study-area.geojson",
                "data/derived/roads-inventory.csv",
                source_label,
            ],
            "core_modified": False,
            "corridor_half_width_m": args.corridor_half_width_m,
        },
        "features": features,
    }
    with args.output.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(fc, ensure_ascii=False, indent=2) + "\n")
    print(f"crossing ways: {len(crossing)}; corridor ways: {len(corridor_ids)}")
    print(f"buffer area ha: {corridor_buffer_utm.area / 10000:.2f}")
    outside_points = [Point(c) for g in getattr(corridor_lines, "geoms", [corridor_lines]) for c in g.coords]
    far = max(
        outside_points,
        key=lambda p: GEOD.inv(p.x, p.y, *nearest_points(p, poly.boundary)[1].coords[0])[2],
    )
    print(f"farthest corridor vertex from boundary m: {GEOD.inv(far.x, far.y, *nearest_points(far, poly.boundary)[1].coords[0])[2]:.0f}")
    print("wrote", args.output)


if __name__ == "__main__":
    main()
