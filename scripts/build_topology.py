#!/usr/bin/env python3
"""Split validated road edges at OSM-connected, same-level junctions."""

from __future__ import annotations

import argparse
import csv
import json
import logging
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import geopandas as gpd
import osmium
import pandas as pd
from shapely.geometry import LineString, MultiPoint, Point
from shapely.geometry.base import BaseGeometry
from shapely.ops import snap, split
from shapely.strtree import STRtree

LOGGER = logging.getLogger("build_topology")
SOURCE_CRS = "EPSG:4326"
METRIC_CRS = "EPSG:32648"
OUTPUT_COLUMNS = [
    "osm_id",
    "part_id",
    "zone",
    "highway",
    "tags_json",
    "is_clipped",
    "length_m",
    "from_node_id",
    "to_node_id",
    "geometry",
]
INPUT_COLUMNS = [
    "osm_id",
    "part_id",
    "zone",
    "highway",
    "tags_json",
    "is_clipped",
    "length_m",
    "geometry",
]
REQUIRED_INPUT = set(INPUT_COLUMNS)
NODE_MATCH_TOLERANCE_M = 0.02
AUDIT_DISTANCE_M = 5.0


@dataclass(frozen=True)
class OSMNode:
    node_id: int
    lon: float
    lat: float
    tags: dict[str, str]


@dataclass(frozen=True)
class OSMWay:
    way_id: int
    node_ids: tuple[int, ...]
    tags: dict[str, str]


@dataclass
class Edge:
    properties: dict[str, Any]
    geometry: LineString
    way: OSMWay
    level: tuple[str, str, str]


class PBFCollector(osmium.SimpleHandler):
    """Keep highway way node references and tagged barrier-node coordinates."""

    def __init__(self) -> None:
        super().__init__()
        self.ways: dict[int, OSMWay] = {}
        self.nodes: dict[int, OSMNode] = {}

    def node(self, node: osmium.osm.Node) -> None:
        tags = {tag.k: tag.v for tag in node.tags}
        if "barrier" in tags and node.location.valid():
            self.nodes[node.id] = OSMNode(
                node.id, node.location.lon, node.location.lat, tags
            )

    def way(self, way: osmium.osm.Way) -> None:
        tags = {tag.k: tag.v for tag in way.tags}
        if "highway" in tags:
            node_ids = tuple(node.ref for node in way.nodes)
            for node in way.nodes:
                if node.location.valid():
                    self.nodes.setdefault(
                        node.ref,
                        OSMNode(node.ref, node.location.lon, node.location.lat, {}),
                    )
            self.ways[way.id] = OSMWay(way.id, node_ids, tags)


def layer_signature(tags: dict[str, str]) -> tuple[str, str, str]:
    """Normalize bridge/tunnel/layer tags; unequal signatures never connect."""
    def structure(key: str) -> str:
        value = tags.get(key, "").strip().lower()
        return "" if value in {"", "no", "false", "0"} else "yes"

    raw_layer = tags.get("layer", "0").strip() or "0"
    try:
        layer = str(float(raw_layer)).removesuffix(".0")
    except ValueError:
        layer = raw_layer.lower()
    return structure("bridge"), structure("tunnel"), layer


def format_level(level: tuple[str, str, str]) -> str:
    bridge, tunnel, layer = level
    return f"bridge={bridge or 'no'},tunnel={tunnel or 'no'},layer={layer}"


def load_edges(input_path: Path, ways: dict[int, OSMWay]) -> list[Edge]:
    source = gpd.read_file(input_path)
    if source.crs is None or source.crs.to_epsg() != 4326:
        raise ValueError(f"Input CRS must be {SOURCE_CRS}, got {source.crs}")
    missing = REQUIRED_INPUT - set(source.columns)
    if missing:
        raise ValueError(f"Input is missing required columns: {', '.join(sorted(missing))}")
    metric = source.to_crs(METRIC_CRS)
    edges: list[Edge] = []
    for _, row in metric.iterrows():
        osm_id = row["osm_id"]
        match = re.fullmatch(r"way/(\d+)", str(osm_id))
        if match is None or int(match.group(1)) not in ways:
            raise ValueError(f"No matching OSM way in PBF for osm_id={osm_id!r}")
        geometry = row[metric.geometry.name]
        if not isinstance(geometry, LineString) or geometry.is_empty or not geometry.is_valid:
            raise ValueError(f"{osm_id}: geometry must be a non-empty valid LineString")
        way = ways[int(match.group(1))]
        if not way.node_ids:
            raise ValueError(f"{osm_id}: PBF way has no node references")
        props = row.drop(labels=[metric.geometry.name]).to_dict()
        edges.append(Edge(props, geometry, way, layer_signature(way.tags)))
    return edges


def projected_node_points(
    nodes: dict[int, OSMNode], crs: str = METRIC_CRS
) -> dict[int, Point]:
    if not nodes:
        return {}
    frame = gpd.GeoDataFrame(
        {"node_id": list(nodes)},
        geometry=[Point(node.lon, node.lat) for node in nodes.values()],
        crs=SOURCE_CRS,
    ).to_crs(crs)
    return {int(node_id): geometry for node_id, geometry in zip(frame["node_id"], frame.geometry)}


def split_edges(
    edges: list[Edge],
    nodes: dict[int, OSMNode],
) -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame, dict[str, int]]:
    """Split only at common same-level OSM nodes (and tagged barrier nodes)."""
    ways_by_node: dict[int, OSMWay] = {}
    for edge in edges:
        ways_by_node[edge.way.way_id] = edge.way
    refs_to_ways: dict[int, set[int]] = defaultdict(set)
    for way in ways_by_node.values():
        for node_id in way.node_ids:
            refs_to_ways[node_id].add(way.way_id)

    candidate_junctions: dict[int, set[int]] = {}
    way_levels = {way_id: layer_signature(way.tags) for way_id, way in ways_by_node.items()}
    for node_id, linked_ways in refs_to_ways.items():
        compatible = {
            way_id for way_id in linked_ways
            if any(
                other != way_id and way_levels[other] == way_levels[way_id]
                for other in linked_ways
            )
        }
        if len(compatible) >= 2:
            candidate_junctions[node_id] = compatible

    pbf_points = projected_node_points(nodes)
    geometries_by_way: dict[int, list[LineString]] = defaultdict(list)
    for edge in edges:
        geometries_by_way[edge.way.way_id].append(edge.geometry)
    junctions: dict[int, set[int]] = {}
    shared_by_way: dict[int, set[int]] = defaultdict(set)
    t_common: set[int] = set()
    for node_id, linked_ways in candidate_junctions.items():
        point = pbf_points.get(node_id)
        if point is None:
            continue
        present_ways = {
            way_id for way_id in linked_ways
            if any(
                geometry.distance(point) <= NODE_MATCH_TOLERANCE_M
                for geometry in geometries_by_way[way_id]
            )
        }
        if len(present_ways) < 2:
            continue
        junctions[node_id] = present_ways
        for way_id in present_ways:
            shared_by_way[way_id].add(node_id)
        endpoint_ways = {
            way_id for way_id in present_ways
            if node_id in (ways_by_node[way_id].node_ids[0], ways_by_node[way_id].node_ids[-1])
        }
        interior_ways = {
            way_id for way_id in present_ways
            if node_id in ways_by_node[way_id].node_ids[1:-1]
        }
        if endpoint_ways and interior_ways:
            t_common.add(node_id)
    cross_level_ids: set[int] = set()
    for node_id, linked_ways in refs_to_ways.items():
        point = pbf_points.get(node_id)
        if point is None or len({way_levels[way_id] for way_id in linked_ways}) < 2:
            continue
        present_ways = {
            way_id for way_id in linked_ways
            if any(
                geometry.distance(point) <= NODE_MATCH_TOLERANCE_M
                for geometry in geometries_by_way[way_id]
            )
        }
        if len({way_levels[way_id] for way_id in present_ways}) > 1:
            cross_level_ids.add(node_id)
    split_by_way: dict[int, set[int]] = defaultdict(set)
    for way_id, node_ids in shared_by_way.items():
        split_by_way[way_id].update(node_ids)
    for edge in edges:
        split_by_way[edge.way.way_id].update(
            node_id
            for node_id in edge.way.node_ids
            if node_id in nodes and nodes[node_id].tags.get("barrier")
        )

    rows: list[dict[str, Any]] = []
    output_nodes: dict[tuple[Any, ...], dict[str, Any]] = {}
    represented_node_ways: dict[int, set[int]] = defaultdict(set)
    split_node_ways: dict[int, set[int]] = defaultdict(set)
    part_next: dict[str, int] = defaultdict(int)

    def resolve_endpoint_node(
        point: Point, cut_entries: list[tuple[int, Point]], edge: Edge
    ) -> int | None:
        """Match a split endpoint to an OSM node by topology/geometry, never by way proximity."""
        cut_best: tuple[float, int] | None = None
        for node_id, cut_point in cut_entries:
            distance = point.distance(cut_point)
            if distance <= NODE_MATCH_TOLERANCE_M:
                cut_candidate = (distance, node_id)
                if cut_best is None or cut_candidate < cut_best:
                    cut_best = cut_candidate
        if cut_best is not None:
            return cut_best[1]

        way_refs = edge.way.node_ids
        endpoint_refs = (way_refs[0], way_refs[-1]) if way_refs else ()
        way_best: tuple[float, int, int] | None = None
        for index, node_id in enumerate(endpoint_refs):
            source_point = pbf_points.get(node_id)
            if source_point is None:
                continue
            distance = point.distance(source_point)
            if distance <= NODE_MATCH_TOLERANCE_M:
                way_candidate = (distance, index, node_id)
                if way_best is None or way_candidate < way_best:
                    way_best = way_candidate
        return way_best[2] if way_best is not None else None

    def register_endpoint_node(
        osm_node_id: int | None, point: Point, edge: Edge
    ) -> str:
        level = edge.level
        level_text = f"{level[0]}:{level[1]}:{level[2]}"
        if osm_node_id is not None:
            key: tuple[Any, ...] = ("osm", osm_node_id, level)
            topology_node_id = f"node/{osm_node_id}@{level_text}"
            barrier = nodes[osm_node_id].tags.get("barrier", "") if osm_node_id in nodes else ""
            meta = output_nodes.setdefault(
                key,
                {
                    "topology_node_id": topology_node_id,
                    "osm_node_ids": {osm_node_id},
                    "ways": set(),
                    "barriers": {barrier} if barrier else set(),
                    "level": level,
                    "geometry": point,
                },
            )
        else:
            x_key, y_key = round(point.x, 6), round(point.y, 6)
            key = ("coord", edge.way.way_id, x_key, y_key, level)
            topology_node_id = (
                f"coord/way/{edge.way.way_id}/{x_key:.6f},{y_key:.6f}@{level_text}"
            )
            meta = output_nodes.setdefault(
                key,
                {
                    "topology_node_id": topology_node_id,
                    "osm_node_ids": set(),
                    "ways": {edge.way.way_id},
                    "barriers": set(),
                    "level": level,
                    "geometry": point,
                },
            )
        meta["ways"].add(edge.way.way_id)
        return meta["topology_node_id"]

    for edge in edges:
        cut_points: list[Point] = []
        cut_entries: list[tuple[int, Point]] = []
        for node_id in sorted(split_by_way[edge.way.way_id]):
            point = pbf_points.get(node_id)
            if point is None or edge.geometry.distance(point) > NODE_MATCH_TOLERANCE_M:
                continue
            cut_points.append(point)
            cut_entries.append((node_id, point))
            represented_node_ways[node_id].add(edge.way.way_id)
            if node_id in junctions:
                split_node_ways[node_id].add(edge.way.way_id)

        geometry = edge.geometry
        if cut_points:
            geometry = snap(geometry, MultiPoint(cut_points), NODE_MATCH_TOLERANCE_M)
            pieces = list(split(geometry, MultiPoint(cut_points)).geoms)
        else:
            pieces = [geometry]
        lines = [piece for piece in pieces if isinstance(piece, LineString) and piece.length > 0]
        lines.sort(key=lambda line: geometry.project(Point(line.coords[0])))
        if not lines:
            raise ValueError(f"{edge.properties['osm_id']}: topology split produced no edges")
        for line in lines:
            props = dict(edge.properties)
            osm_id = str(props["osm_id"])
            props["part_id"] = part_next[osm_id]
            part_next[osm_id] += 1
            props["length_m"] = round(float(line.length), 6)
            start_point = Point(line.coords[0])
            end_point = Point(line.coords[-1])
            props["from_node_id"] = register_endpoint_node(
                resolve_endpoint_node(start_point, cut_entries, edge), start_point, edge
            )
            props["to_node_id"] = register_endpoint_node(
                resolve_endpoint_node(end_point, cut_entries, edge), end_point, edge
            )
            rows.append({**props, "geometry": line})

    edge_gdf = gpd.GeoDataFrame(rows, geometry="geometry", crs=METRIC_CRS)
    if not edge_gdf.empty:
        edge_gdf = edge_gdf[OUTPUT_COLUMNS].to_crs(SOURCE_CRS)
    else:
        edge_gdf = gpd.GeoDataFrame(columns=OUTPUT_COLUMNS, geometry="geometry", crs=SOURCE_CRS)

    node_rows: list[dict[str, Any]] = []
    for meta in sorted(output_nodes.values(), key=lambda item: item["topology_node_id"]):
        level = meta["level"]
        ids = sorted(meta["osm_node_ids"])
        node_rows.append({
            "topology_node_id": meta["topology_node_id"],
            "osm_node_ids": ",".join(map(str, ids)),
            "osm_way_ids": ",".join(map(str, sorted(meta["ways"]))),
            "barrier": ",".join(sorted(meta["barriers"])),
            "bridge": level[0],
            "tunnel": level[1],
            "layer": level[2],
            "geometry": meta["geometry"],
        })
    node_gdf = gpd.GeoDataFrame(node_rows, geometry="geometry", crs=METRIC_CRS)
    if node_gdf.empty:
        node_gdf = gpd.GeoDataFrame(
            columns=["topology_node_id", "osm_node_ids", "osm_way_ids", "barrier", "bridge", "tunnel", "layer", "geometry"],
            geometry="geometry", crs=METRIC_CRS,
        )
    node_gdf = node_gdf.to_crs(SOURCE_CRS)
    metrics = {
        "input_edges": len(edges),
        "output_edges": len(edge_gdf),
        "input_nodes": len({(round(edge.geometry.coords[0][0], 6), round(edge.geometry.coords[0][1], 6), edge.level) for edge in edges} | {(round(edge.geometry.coords[-1][0], 6), round(edge.geometry.coords[-1][1], 6), edge.level) for edge in edges}),
        "output_nodes": len(node_gdf),
        "shared_osm_junction_nodes": len(junctions),
        "shared_osm_nodes_across_levels": len(cross_level_ids),
        "shared_junction_nodes_in_edges": sum(len(v) >= 2 for v in split_node_ways.values()),
        "t_junctions_with_shared_node": len(t_common),
        "barrier_nodes_on_edges": len({node_id for node_id, linked in represented_node_ways.items() if node_id in nodes and nodes[node_id].tags.get("barrier")}),
        "new_edge_splits": len(edge_gdf) - len(edges),
    }
    return edge_gdf, node_gdf, metrics


def geometric_audit(edges: list[Edge], nodes: dict[int, OSMNode]) -> dict[str, Any]:
    """Find un-noded same-level crossings/T-junctions and grade-separated crossings."""
    if len(edges) < 2:
        return {
            "t_without_node": [],
            "crossings_without_node": [],
            "different_level": 0,
            "different_level_crossings": [],
            "shared_nodes_across_levels": [],
        }
    geometries = [edge.geometry for edge in edges]
    tree = STRtree(geometries)
    point_locations = projected_node_points(nodes)
    ways_by_id = {edge.way.way_id: edge.way for edge in edges}
    way_ids_by_node: dict[int, list[int]] = defaultdict(list)
    geometries_by_way: dict[int, list[LineString]] = defaultdict(list)
    for way in ways_by_id.values():
        for node_id in way.node_ids:
            way_ids_by_node[node_id].append(way.way_id)
    for edge in edges:
        geometries_by_way[edge.way.way_id].append(edge.geometry)
    shared_nodes_across_levels: list[dict[str, Any]] = []
    for node_id, linked_way_ids in way_ids_by_node.items():
        linked = [ways_by_id[way_id] for way_id in linked_way_ids]
        level_groups = {layer_signature(way.tags) for way in linked}
        point = point_locations.get(node_id)
        present = [
            way for way in linked
            if point is not None and any(
                geometry.distance(point) <= NODE_MATCH_TOLERANCE_M
                for geometry in geometries_by_way[way.way_id]
            )
        ]
        if len(level_groups) > 1 and len({layer_signature(way.tags) for way in present}) > 1:
            shared_nodes_across_levels.append({
                "node_id": node_id,
                "ways": ",".join(str(way.way_id) for way in sorted(present, key=lambda way: way.way_id)),
                "levels": "; ".join(
                    f"way/{way.way_id}[{format_level(layer_signature(way.tags))}]"
                    for way in sorted(present, key=lambda way: way.way_id)
                ),
            })
    t_findings: dict[tuple[int, int, int, int], dict[str, Any]] = {}
    crossing_findings: dict[tuple[int, int, int, int], dict[str, Any]] = {}
    different_level_findings: dict[tuple[int, int, int, int], dict[str, Any]] = {}
    nodes_by_way = {
        edge.way.way_id: set(edge.way.node_ids)
        for edge in edges
    }

    def intersection_points(geometry: BaseGeometry) -> list[Point]:
        if isinstance(geometry, Point):
            return [geometry]
        if hasattr(geometry, "geoms"):
            return [point for part in geometry.geoms for point in intersection_points(part)]
        return []

    def crossing_record(
        way_a: int, way_b: int, point: Point, level_a: tuple[str, str, str],
        level_b: tuple[str, str, str],
    ) -> dict[str, Any]:
        return {
            "way_a": way_a,
            "way_b": way_b,
            "x_m": round(point.x, 3),
            "y_m": round(point.y, 3),
            "signature_a": format_level(level_a),
            "signature_b": format_level(level_b),
        }

    for i, edge in enumerate(edges):
        for j in sorted(int(index) for index in tree.query(edge.geometry.buffer(AUDIT_DISTANCE_M))):
            if j <= i or edges[j].way.way_id == edge.way.way_id:
                continue
            other = edges[j]
            way_a, way_b = sorted((edge.way.way_id, other.way.way_id))
            pair_common_ids = nodes_by_way[way_a] & nodes_by_way[way_b]
            intersection = edge.geometry.intersection(other.geometry)
            if edge.level != other.level:
                for point in intersection_points(intersection):
                    key = (way_a, way_b, round(point.x * 1000), round(point.y * 1000))
                    different_level_findings.setdefault(
                        key,
                        crossing_record(
                            way_a, way_b, point,
                            layer_signature(ways_by_id[way_a].tags),
                            layer_signature(ways_by_id[way_b].tags),
                        ),
                    )
                continue
            for point in intersection_points(intersection):
                # A shared OSM node connects only this intersection location (2 cm tolerance).
                connected_here = any(
                    node_id in point_locations
                    and point_locations[node_id].distance(point) <= NODE_MATCH_TOLERANCE_M
                    for node_id in pair_common_ids
                )
                if not connected_here:
                    key = (way_a, way_b, round(point.x * 1000), round(point.y * 1000))
                    record = crossing_record(way_a, way_b, point, edge.level, other.level)
                    crossing_findings.setdefault(key, record)

            for endpoint, target, endpoint_way, target_way in (
                (Point(edge.geometry.coords[0]), other.geometry, edge.way.way_id, other.way.way_id),
                (Point(edge.geometry.coords[-1]), other.geometry, edge.way.way_id, other.way.way_id),
                (Point(other.geometry.coords[0]), edge.geometry, other.way.way_id, edge.way.way_id),
                (Point(other.geometry.coords[-1]), edge.geometry, other.way.way_id, edge.way.way_id),
            ):
                gap = endpoint.distance(target)
                if gap > AUDIT_DISTANCE_M:
                    continue
                measure = target.project(endpoint)
                if measure <= 0.05 or target.length - measure <= 0.05:
                    continue
                if any(
                    endpoint.distance(point_locations[node_id]) <= NODE_MATCH_TOLERANCE_M
                    for node_id in pair_common_ids if node_id in point_locations
                ):
                    continue
                key = (endpoint_way, target_way, round(endpoint.x * 1000), round(endpoint.y * 1000))
                t_findings.setdefault(key, {
                    "endpoint_way": endpoint_way,
                    "target_way": target_way,
                    "distance_m": round(gap, 3),
                    "layer": format_level(edge.level),
                    "x_m": round(endpoint.x, 3),
                    "y_m": round(endpoint.y, 3),
                })
    sort_findings = lambda findings: sorted(
        findings.values(),
        key=lambda item: (item["way_a"], item["way_b"], item["x_m"], item["y_m"]),
    )
    return {
        "t_without_node": sorted(
            t_findings.values(),
            key=lambda item: (item["distance_m"], item["endpoint_way"], item["target_way"], item["x_m"], item["y_m"]),
        ),
        "crossings_without_node": sort_findings(crossing_findings),
        "different_level": len(different_level_findings),
        "different_level_crossings": sort_findings(different_level_findings),
        "shared_nodes_across_levels": shared_nodes_across_levels,
    }


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def access_counts(path: Path) -> Counter[str]:
    rows = read_csv_rows(path)
    if not rows or "decision" not in rows[0]:
        raise ValueError(f"Invalid access decisions CSV: {path}")
    return Counter(row.get("decision", "") for row in rows)


def related_barriers(path: Path, node_gdf: gpd.GeoDataFrame, represented_ways: set[int]) -> list[dict[str, str]]:
    output_ids = {
        int(value)
        for values in node_gdf.get("osm_node_ids", pd.Series(dtype=str)).dropna()
        for value in str(values).split(",") if value
    }
    rows = read_csv_rows(path)
    result: list[dict[str, str]] = []
    for row in rows:
        if row.get("osm_type") != "node" or row.get("access_status") != "unknown":
            continue
        try:
            node_id = int(row["osm_id"])
        except (KeyError, ValueError):
            continue
        way_ids = {int(value) for value in row.get("related_highway_way_ids", "").split(",") if value.isdecimal()}
        if node_id in output_ids and (not way_ids or way_ids & represented_ways):
            result.append({
                "node_id": str(node_id),
                "barrier": row.get("barrier_type", ""),
                "way_ids": ",".join(map(str, sorted(way_ids))),
                "access_status": row.get("access_status", "unknown"),
                "relation": row.get("crossing_or_longitudinal", ""),
            })
    return result


def markdown_cell(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def render_report(
    input_path: Path,
    pbf_path: Path,
    metrics: dict[str, int],
    audit: dict[str, Any],
    access: Counter[str],
    barriers: list[dict[str, str]],
) -> str:
    lines = [
        "# Báo cáo kiểm toán topology",
        "",
        f"- GeoJSON đã validate: `{input_path}`",
        f"- OSM node_id nguồn: `{pbf_path}`",
        f"- CRS đầu ra: `{SOURCE_CRS}`; CRS tính chiều dài: `{METRIC_CRS}`",
        f"- Chỉ nối tại node OSM dùng chung và cùng chữ ký `bridge/tunnel/layer`; tolerance xác nhận node tại giao cắt là {NODE_MATCH_TOLERANCE_M:.2f} m.",
        f"- Near-miss T-junction dùng bán kính audit {AUDIT_DISTANCE_M:.1f} m; không tự snap, split hoặc nối candidate.",
        "- Không đánh giá/cập nhật quyền đi. `tags_json` được giữ nguyên; `unknown` không được nâng thành `allowed`.",
        "",
        "## Tổng quan",
        "",
        "| Chỉ số | Trước | Sau / kết quả |",
        "|---|---:|---:|",
        f"| Node hình học đầu mút (phân biệt tầng) | {metrics['input_nodes']} | {metrics['output_nodes']} |",
        f"| Edge | {metrics['input_edges']} | {metrics['output_edges']} |",
        f"| Node OSM chung cùng tầng | — | {metrics['shared_osm_junction_nodes']} |",
        f"| Node junction chung hiện diện trong edge đầu ra | — | {metrics['shared_junction_nodes_in_edges']} |",
        f"| T-junction có node OSM chung | — | {metrics['t_junctions_with_shared_node']} |",
        f"| Edge con mới tạo do split | — | {metrics['new_edge_splits']} |",
        f"| Vị trí giao cắt khác tầng giữ nguyên | — | {audit['different_level']} |",
        f"| Node OSM dùng chung nhưng tag tầng mâu thuẫn | — | {metrics['shared_osm_nodes_across_levels']} |",
        f"| Barrier node trên edge đầu ra | — | {metrics['barrier_nodes_on_edges']} |",
        "",
        "Số node trước/sau là số tọa độ đầu mút duy nhất trong EPSG:32648 (làm tròn 1 µm), phân biệt theo tầng; không phải tổng node OSM trong bbox.",
        "",
        "## Node OSM chung nhưng khác tầng",
        "",
        "Các node dưới được giữ tách theo chữ ký tầng; không tạo split/join tại node mâu thuẫn.",
        "",
        "| OSM node | Way và chữ ký bridge/tunnel/layer |",
        "|---:|---|",
    ]
    for item in audit["shared_nodes_across_levels"]:
        lines.append(f"| {item['node_id']} | {markdown_cell(item['levels'])} |")
    if not audit["shared_nodes_across_levels"]:
        lines.append("| — | Không phát hiện |")
    lines.extend([
        "",
        "**Graph Builder:** `build_graph_from_geojson.py` dùng `from_node_id`/`to_node_id` và topology nodes để giữ node identity, phân biệt các node khác tầng.",
        "",
        "## T-junction không có node chung — cần kiểm chứng thủ công",
        "",
        f"Tìm endpoint cùng tầng cách phần interior của way khác tối đa {AUDIT_DISTANCE_M:.1f} m: **{len(audit['t_without_node'])}**. Không điểm nào được tự nối.",
        "",
        "| Way endpoint | Way interior | Khoảng cách (m) | Bridge/Tunnel/Layer | Điểm UTM 48N (m) |",
        "|---:|---:|---:|---|---|",
    ])
    for item in audit["t_without_node"]:
        lines.append(
            f"| {item['endpoint_way']} | {item['target_way']} | {item['distance_m']:.3f} | "
            f"{markdown_cell(item['layer'])} | {item['x_m']}, {item['y_m']} |"
        )
    if not audit["t_without_node"]:
        lines.append("| — | — | — | — | Không phát hiện |")
    lines.extend([
        "",
        "## Giao cắt cùng tầng chưa có node OSM tại vị trí giao cắt",
        "",
        f"Số vị trí giao cắt chưa được kết nối bởi node OSM chung trong tolerance {NODE_MATCH_TOLERANCE_M:.2f} m: **{len(audit['crossings_without_node'])}**. Không tự tách/nối.",
        "",
        "| Way A | Way B | X (m, EPSG:32648) | Y (m, EPSG:32648) | Signature A | Signature B |",
        "|---:|---:|---:|---:|---|---|",
    ])
    for item in audit["crossings_without_node"]:
        lines.append(
            f"| {item['way_a']} | {item['way_b']} | {item['x_m']:.3f} | {item['y_m']:.3f} | "
            f"{markdown_cell(item['signature_a'])} | {markdown_cell(item['signature_b'])} |"
        )
    if not audit["crossings_without_node"]:
        lines.append("| — | — | — | — | — | — |")
    lines.extend([
        "",
        "## Giao cắt khác tầng — không đề xuất nối",
        "",
        f"Số vị trí giao cắt hình học khác chữ ký tầng: **{audit['different_level']}**. Các candidate chỉ để audit.",
        "",
        "| Way A | Way B | X (m, EPSG:32648) | Y (m, EPSG:32648) | Signature A | Signature B |",
        "|---:|---:|---:|---:|---|---|",
    ])
    for item in audit["different_level_crossings"]:
        lines.append(
            f"| {item['way_a']} | {item['way_b']} | {item['x_m']:.3f} | {item['y_m']:.3f} | "
            f"{markdown_cell(item['signature_a'])} | {markdown_cell(item['signature_b'])} |"
        )
    if not audit["different_level_crossings"]:
        lines.append("| — | — | — | — | — | — |")
    lines.extend([
        "",
        "## Barrier node liên quan",
        "",
        "Các dòng dưới lấy từ `barriers-inventory.csv`, nằm trên node đầu ra và vẫn `unknown`.",
        "",
        "| Node OSM | Barrier | Way liên quan | Quan hệ | Access |",
        "|---:|---|---|---|---|",
    ])
    for barrier in barriers:
        lines.append(
            f"| {barrier['node_id']} | {barrier['barrier']} | {barrier['way_ids']} | "
            f"{markdown_cell(barrier['relation'])} | {barrier['access_status']} |"
        )
    if not barriers:
        lines.append("| — | — | — | Không có barrier inventory tại node đầu ra | — |")
    lines.extend([
        "",
        "## Access fail-closed",
        "",
        f"Access CSV: `{access['unknown']}` unknown, `{access['allowed']}` allowed, "
        f"`{access['prohibited']}` prohibited, `{access['conditional']}` conditional. "
        "Topology không dùng decision để đổi tags hay tạo quyền đi; cạnh sau split kế thừa nguyên trạng dữ liệu nguồn.",
        "",
        "## Giới hạn",
        "",
        "- T-junction near-miss dùng ngưỡng audit 5 m để đưa vào danh sách review; đây không phải dung sai snap.",
        "- Giao cắt không có node chung và giao cắt khác tầng chỉ được ghi nhận; không tạo node/cạnh nối.",
        "- Đường bị cắt theo boundary chỉ được xử lý trong phạm vi GeoJSON đầu vào.",
        "",
    ])
    return "\n".join(lines)


def write_vector(gdf: gpd.GeoDataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if gdf.empty and path.suffix.lower() == ".geojson":
        path.write_text('{"type":"FeatureCollection","features":[]}\n', encoding="utf-8")
        return
    gdf.to_file(path, driver="GeoJSON")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Validated EPSG:4326 GeoJSON")
    parser.add_argument("--pbf", required=True, type=Path, help="Source OSM PBF containing original node IDs")
    parser.add_argument("--output-edges", type=Path, default=Path("data/processed/hoa-lac-topology-edges.geojson"))
    parser.add_argument("--output-nodes", type=Path, default=Path("data/processed/hoa-lac-topology-nodes.geojson"))
    parser.add_argument("--report", type=Path, default=Path("docs/reports/topology-audit-auto.md"))
    parser.add_argument("--access-decisions", type=Path, default=Path("data/derived/access-decisions.csv"))
    parser.add_argument("--barriers", type=Path, default=Path("data/derived/barriers-inventory.csv"))
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    report_path = args.report.resolve()
    protected_reports = {
        (Path(__file__).resolve().parents[1] / "docs/reports" / name).resolve()
        for name in (
            "topology-audit-review.md",
            "topology-audit-archive.md",
            "topology-audit.md",
        )
    }
    if report_path in protected_reports:
        raise ValueError(f"--report cannot overwrite protected report: {args.report}")
    input_path = args.input.resolve()
    outputs = [args.output_edges.resolve(), args.output_nodes.resolve(), report_path]
    sources = [input_path, args.pbf.resolve(), args.access_decisions.resolve(), args.barriers.resolve()]
    if not input_path.is_file() or not args.pbf.is_file():
        raise FileNotFoundError("Input GeoJSON and PBF must exist")
    if len(set(sources + outputs)) != len(sources) + len(outputs):
        raise ValueError("Input, audit sources, and outputs must use different paths")
    if any(path.suffix.lower() != ".geojson" for path in outputs[:2]):
        raise ValueError("Edge and node outputs must end with .geojson")
    collector = PBFCollector()
    collector.apply_file(str(args.pbf), locations=True)
    edges = load_edges(args.input, collector.ways)
    edge_output, node_output, metrics = split_edges(edges, collector.nodes)
    audit = geometric_audit(edges, collector.nodes)
    access = access_counts(args.access_decisions)
    barriers = related_barriers(
        args.barriers, node_output, {edge.way.way_id for edge in edges}
    )
    write_vector(edge_output, args.output_edges)
    write_vector(node_output, args.output_nodes)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(
        render_report(args.input, args.pbf, metrics, audit, access, barriers), encoding="utf-8"
    )
    LOGGER.info("Wrote %d edges and %d topology nodes", len(edge_output), len(node_output))
    LOGGER.info("Audit report: %s", args.report)
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    raise SystemExit(main())
