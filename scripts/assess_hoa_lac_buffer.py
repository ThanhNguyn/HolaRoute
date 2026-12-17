#!/usr/bin/env python3
"""Assess Hola Lac connection corridors outside the VNU core and emit a candidate buffer GeoJSON.

Reads the VNU core, Phase 1 inventory, and a selected OSM XML snapshot. Does NOT
modify Phase 1 data, manifests, or the VNU boundary. Buffer extent along each
corridor is data-driven (OSM way geometry to the first arterial junction).
Lateral padding is configurable with --corridor-half-width-m.

With --apply-corridor-review, only the 10 KEEP ways from
docs/reports/hoa-lac-corridor-review.md are buffered, split into Gate 3 and
Gate 4 features; the 46 REVIEW ways are recorded as excluded metadata only.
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
from shapely.geometry import LineString, MultiPolygon, Point, mapping, shape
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

# docs/reports/hoa-lac-corridor-review.md: provisional KEEP corridors by gate.
REVIEWED_KEEP_GROUPS = {
    "gate3": ["1569609412", "1569001130", "1569001131", "1569960910"],
    "gate4": ["640496776", "1570306256", "1570281036", "1570311895", "1570311896", "1551903470"],
}
REVIEWED_GATE_LABELS = {"gate3": "Cổng 3", "gate4": "Cổng 4"}
# The remaining 46 reviewed ways keep status REVIEW and are not buffered.
REVIEWED_REVIEW_WAY_IDS = [
    "485079363", "733919206", "896404724", "896414635", "896500030", "896548431",
    "897393648", "897495757", "897511672", "897512775", "897528857", "898252085",
    "952553927", "952579547", "952584720", "952586031", "952586786", "952707636",
    "952863373", "954246262", "954446012", "954467300", "954470099", "956686189",
    "956688690", "957180923", "957180924", "957752518", "1016759173", "1016759174",
    "1051440599", "1055287669", "1072584016", "1073109944", "1092053804", "1212165123",
    "1299902913", "1300477566", "1300477569", "1314324281", "1364735076", "1534211836",
    "1569059109", "1569589277", "1574335971", "1581141799",
]


def select_reviewed_corridors(corridor_ids):
    """Split derived corridor IDs into reviewed KEEP groups and REVIEW IDs, or fail closed."""
    corridor = set(corridor_ids)
    keep = {way for ways in REVIEWED_KEEP_GROUPS.values() for way in ways}
    review = set(REVIEWED_REVIEW_WAY_IDS)
    if len(keep) != 10 or len(review) != 46 or keep & review:
        raise ValueError("Invalid reviewed corridor constants")
    missing = sorted(keep - corridor, key=int)
    unexpected = sorted(corridor - keep - review, key=int)
    not_derived_review = sorted(review - (corridor - keep), key=int)
    if missing or unexpected or not_derived_review:
        raise ValueError(
            f"Reviewed corridor set mismatch: missing KEEP={missing}, "
            f"unexpected={unexpected}, REVIEW not in derived set={not_derived_review}"
        )
    groups = {gate: sorted(ways, key=int) for gate, ways in REVIEWED_KEEP_GROUPS.items()}
    return groups, sorted(corridor - keep, key=int)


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
    parser.add_argument(
        "--apply-corridor-review",
        action="store_true",
        help="Buffer only the 10 reviewed KEEP ways (Gate 3 and Gate 4 groups) and record 46 REVIEW ways as excluded.",
    )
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
    adjacency: dict[str, dict[str, float]] = collections.defaultdict(dict)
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

    confirmed: dict[str, dict[str, object]] = {}  # way_id -> info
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

    if args.apply_corridor_review:
        groups, review_ids = select_reviewed_corridors(corridor_ids)
        missing_ways = sorted({w for ways in groups.values() for w in ways if w not in highway}, key=int)
        if missing_ways:
            raise ValueError(f"KEEP ways missing from OSM snapshot: {missing_ways}")
        provisional_parameter = {
            "name": "corridor_half_width_m",
            "corridor_half_width_m": args.corridor_half_width_m,
            "value": args.corridor_half_width_m,
            "unit": "m",
            "status": "provisional_parameter",
            "note": (
                "Configurable lateral padding applied in EPSG:32648 to OSM corridor centrelines "
                "outside the core; not an official width, land boundary or access approval."
            ),
        }
        features = [{
            "type": "Feature",
            "id": "core:vnu-study-area",
            "properties": {
                "boundary_role": "core",
                "name": "Khu do thi DHQGHN tai Hoa Lac (RG 1000 ha)",
                "source": "data/boundary/hoa-lac-study-area.geojson (unchanged geometry copy)",
                "area_ha_geodesic": 1000.18,
            },
            "geometry": mapping(poly),
        }]
        group_areas = {}
        group_components = {}
        group_farthest = {}
        core_utm = transform(TO_UTM, poly)
        for gate, ids in groups.items():
            lines = unary_union([line_of(w).difference(poly) for w in ids])
            buffer_utm = transform(TO_UTM, lines).buffer(
                args.corridor_half_width_m, join_style=2, cap_style=2
            )
            # Tiny UTM epsilon avoids numerical slivers along the shared core boundary after WGS84 reprojection.
            buffer_wgs = transform(TO_WGS, buffer_utm.difference(core_utm.buffer(0.01)))
            if buffer_wgs.geom_type == "Polygon":
                buffer_wgs = MultiPolygon([buffer_wgs])
            components = len(buffer_wgs.geoms)
            area_ha = round(transform(TO_UTM, buffer_wgs).area / 10000, 2)
            outside_points = [
                Point(c) for geom in getattr(lines, "geoms", [lines]) for c in geom.coords
            ]
            farthest_m = max(
                GEOD.inv(p.x, p.y, *nearest_points(p, poly.boundary)[1].coords[0])[2]
                for p in outside_points
            )
            group_areas[gate] = area_ha
            group_components[gate] = components
            group_farthest[gate] = round(farthest_m, 1)
            features.append({
                "type": "Feature",
                "id": f"buffer:candidate-corridors-{gate}",
                "properties": {
                    "boundary_role": "buffer_candidate",
                    "gate": REVIEWED_GATE_LABELS[gate],
                    "gate_group": gate,
                    "status": "provisional_not_for_final_use",
                    "definition": (
                        "Union of actual OSM geometries of the reviewed KEEP ways outside the core, "
                        "buffered laterally by the provisional parameter and clipped to exclude the core."
                    ),
                    "provisional_parameter": provisional_parameter,
                    "corridor_way_ids": ids,
                    "corridor_way_count": len(ids),
                    "source": source_label,
                    "geometry_components": components,
                    "area_ha_utm48n": area_ha,
                    "farthest_corridor_vertex_from_core_m": round(farthest_m, 1),
                    "core_overlap": False,
                    "access_rights_inferred": False,
                    "final_boundary": False,
                },
                "geometry": mapping(buffer_wgs),
            })
        fc = {
            "type": "FeatureCollection",
            "name": "hoa-lac-buffer-candidate",
            "properties": {
                "status": "provisional_not_for_final_use",
                "generated_from": [
                    "data/boundary/hoa-lac-study-area.geojson",
                    "data/derived/roads-inventory.csv",
                    source_label,
                    "docs/reports/hoa-lac-corridor-review.md",
                ],
                "core_modified": False,
                "final_boundary_created": False,
                "provisional_parameter": provisional_parameter,
                "keep_groups": groups,
                "keep_way_ids": sorted({w for ways in groups.values() for w in ways}, key=int),
                "keep_way_count": 10,
                "excluded_review_way_ids": review_ids,
                "excluded_review_way_count": len(review_ids),
                "excluded_review_status": "REVIEW",
                "review_report": "docs/reports/hoa-lac-corridor-review.md",
            },
            "features": features,
        }
        with args.output.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(fc, ensure_ascii=False, indent=2) + "\n")
        print(f"crossing ways: {len(crossing)}; derived corridor ways: {len(corridor_ids)}")
        print(f"reviewed KEEP ways: {sum(len(v) for v in groups.values())}; REVIEW ways excluded: {len(review_ids)}")
        for gate in groups:
            print(f"{gate}: area ha {group_areas[gate]:.2f}; components {group_components[gate]}; farthest corridor vertex m {group_farthest[gate]:.1f}")
        print("wrote", args.output)
        return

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
