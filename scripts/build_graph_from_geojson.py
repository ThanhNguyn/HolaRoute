#!/usr/bin/env python3
"""Build a provenance-preserving directed road graph from validated GeoJSON/GPKG."""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import math
import numbers
import tempfile
from pathlib import Path
from typing import Any

import geopandas as gpd
import networkx as nx
from shapely.geometry import Point
from shapely.geometry.base import BaseGeometry

LOGGER = logging.getLogger("build_graph_from_geojson")
SOURCE_CRS = "EPSG:4326"
METRIC_CRS = "EPSG:32648"
TOPOLOGY_COORD_TOLERANCE_M = 0.1
REQUIRED_COLUMNS = {
    "osm_id",
    "part_id",
    "zone",
    "highway",
    "tags_json",
    "is_clipped",
    "length_m",
    "geometry",
}
FORWARD_ONEWAY = {"yes", "true", "1"}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="Validated GeoJSON/GPKG")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/processed/hoa-lac.graphml"),
        help="Output GraphML path",
    )
    parser.add_argument(
        "--summary",
        type=Path,
        default=Path("data/processed/hoa-lac-graph_summary.json"),
        help="Summary JSON path",
    )
    parser.add_argument(
        "--nodes",
        type=Path,
        help="Topology nodes GeoJSON (required when edge topology IDs are present)",
    )
    parser.add_argument(
        "--coord-precision",
        type=int,
        default=7,
        help="Decimal places used to snap endpoint nodes in legacy coordinate mode (default: 7)",
    )
    args = parser.parse_args(argv)
    if args.coord_precision < 0:
        parser.error("--coord-precision must be non-negative")
    return args


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def graphml_scalar(value: Any) -> Any:
    if hasattr(value, "item"):
        value = value.item()
    if isinstance(value, (bool, int, float, str)):
        return value
    raise ValueError(f"Unsupported GraphML attribute value: {value!r}")


def clipped_bool(value: Any, osm_id: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, numbers.Integral) and value in (0, 1):
        return bool(value)
    raise ValueError(f"Invalid is_clipped for {osm_id}: {value!r}")


def endpoint_node(graph: nx.MultiDiGraph, coordinate: tuple[float, ...], precision: int) -> str:
    lon = round(float(coordinate[0]), precision)
    lat = round(float(coordinate[1]), precision)
    node_id = f"{lon:.{precision}f},{lat:.{precision}f}"
    graph.add_node(node_id, x=lon, y=lat)
    return node_id


def build_graph(
    gdf: gpd.GeoDataFrame,
    input_path: Path,
    input_hash: str,
    precision: int,
    nodes_gdf: gpd.GeoDataFrame | None = None,
) -> nx.MultiDiGraph:
    if gdf.crs is None or gdf.crs.to_epsg() != 4326:
        raise ValueError(f"Input CRS must be {SOURCE_CRS}, got {gdf.crs}")
    missing = REQUIRED_COLUMNS - set(gdf.columns)
    if missing:
        raise ValueError(f"Input is missing required columns: {', '.join(sorted(missing))}")

    topology_columns = {"from_node_id", "to_node_id"}
    present_topology_columns = topology_columns & set(gdf.columns)
    if present_topology_columns and present_topology_columns != topology_columns:
        raise ValueError("Topology mode requires both from_node_id and to_node_id")
    topology_mode = present_topology_columns == topology_columns
    if topology_mode and nodes_gdf is None:
        raise ValueError("Topology edge IDs require a topology nodes GeoJSON via --nodes")
    if nodes_gdf is not None and not topology_mode:
        raise ValueError("Topology nodes were provided, but edges have no topology node IDs")

    topology_nodes: dict[str, tuple[Point, dict[str, Any]]] = {}
    metric_edge_geometries: list[BaseGeometry] = []
    if topology_mode:
        assert nodes_gdf is not None
        if nodes_gdf.crs is None or nodes_gdf.crs.to_epsg() != 4326:
            raise ValueError(f"Topology nodes CRS must be {SOURCE_CRS}, got {nodes_gdf.crs}")
        if "topology_node_id" not in nodes_gdf.columns:
            raise ValueError("Topology nodes are missing required column: topology_node_id")
        if "geometry" not in nodes_gdf.columns:
            raise ValueError("Topology nodes are missing required geometry")

        metric_nodes = nodes_gdf.to_crs(METRIC_CRS)
        for (_, row), (_, metric_row) in zip(nodes_gdf.iterrows(), metric_nodes.iterrows(), strict=True):
            node_id = row["topology_node_id"]
            geometry = row.geometry
            metric_geometry = metric_row.geometry
            if not isinstance(node_id, str) or not node_id.strip():
                raise ValueError(f"Invalid topology_node_id: {node_id!r}")
            if not isinstance(geometry, Point) or geometry.is_empty:
                raise ValueError(f"{node_id}: topology node geometry must be a non-empty Point")
            if not isinstance(metric_geometry, Point) or metric_geometry.is_empty:
                raise ValueError(f"{node_id}: invalid projected topology node geometry")

            node_attributes: dict[str, Any] = {
                "x": float(geometry.x),
                "y": float(geometry.y),
                "topology_node_id": node_id,
            }
            for key in ("bridge", "tunnel", "layer", "osm_id"):
                value = row.get(key)
                if value is not None and not (isinstance(value, numbers.Real) and math.isnan(float(value))):
                    node_attributes[key] = graphml_scalar(value)

            existing = topology_nodes.get(node_id)
            if existing is not None:
                if existing[0].distance(metric_geometry) > TOPOLOGY_COORD_TOLERANCE_M:
                    raise ValueError(f"{node_id}: inconsistent coordinates in topology nodes")
                continue
            topology_nodes[node_id] = (metric_geometry, node_attributes)

        refs: set[str] = set()
        for row in gdf.itertuples(index=False):
            values = row._asdict()
            for key in ("from_node_id", "to_node_id"):
                node_id = values[key]
                if not isinstance(node_id, str) or not node_id.strip():
                    raise ValueError(f"{values['osm_id']}: invalid {key}: {node_id!r}")
                refs.add(node_id)
        missing_node_ids = refs - set(topology_nodes)
        if missing_node_ids:
            raise ValueError(
                "Edge references topology node IDs missing from nodes file: "
                + ", ".join(sorted(missing_node_ids))
            )
        metric_edge_geometries = list(gdf.to_crs(METRIC_CRS).geometry)

    graph = nx.MultiDiGraph(
        crs=SOURCE_CRS,
        source_file=input_path.as_posix(),
        source_sha256=input_hash,
        coordinate_precision=precision,
        node_identity_mode="topology" if topology_mode else "coordinate",
        access_policy="Raw tags retained; no access permission inferred.",
    )
    for index, row in enumerate(gdf.itertuples(index=False)):
        values = row._asdict()
        osm_id = values["osm_id"]
        if not isinstance(osm_id, str) or not osm_id:
            raise ValueError(f"Invalid osm_id: {osm_id!r}")

        geometry = values["geometry"]
        if (
            not isinstance(geometry, BaseGeometry)
            or geometry.is_empty
            or geometry.geom_type != "LineString"
            or len(geometry.coords) < 2
        ):
            raise ValueError(f"{osm_id}: geometry must be a non-empty LineString")

        raw_tags = values["tags_json"]
        if isinstance(raw_tags, dict):
            tags = raw_tags
            tags_json = json.dumps(raw_tags, ensure_ascii=False, separators=(",", ":"))
        elif isinstance(raw_tags, str):
            try:
                tags = json.loads(raw_tags)
            except json.JSONDecodeError as error:
                raise ValueError(f"{osm_id}: invalid tags_json") from error
            if not isinstance(tags, dict):
                raise ValueError(f"{osm_id}: tags_json must contain a JSON object")
            tags_json = raw_tags
        else:
            raise ValueError(f"{osm_id}: tags_json must be a JSON string or object")

        zone = values["zone"]
        highway = values["highway"]
        if zone not in {"core", "buffer"}:
            raise ValueError(f"{osm_id}: invalid zone {zone!r}")
        if not isinstance(highway, str) or not highway:
            raise ValueError(f"{osm_id}: invalid highway {highway!r}")
        length_m = float(values["length_m"])
        if not math.isfinite(length_m) or length_m < 0:
            raise ValueError(f"{osm_id}: invalid length_m {values['length_m']!r}")
        part_id = graphml_scalar(values["part_id"])
        is_clipped = clipped_bool(values["is_clipped"], osm_id)

        first, last = geometry.coords[0], geometry.coords[-1]
        if topology_mode:
            start = values["from_node_id"]
            end = values["to_node_id"]
            metric_geometry = metric_edge_geometries[index]
            for direction, node_id, endpoint in (
                ("from", start, Point(metric_geometry.coords[0])),
                ("to", end, Point(metric_geometry.coords[-1])),
            ):
                node_metric_geometry, node_attributes = topology_nodes[node_id]
                distance = endpoint.distance(node_metric_geometry)
                if distance > TOPOLOGY_COORD_TOLERANCE_M:
                    raise ValueError(
                        f"{osm_id}: {node_id} {direction} node geometry differs from edge endpoint "
                        f"by {distance:.3f} m (tolerance {TOPOLOGY_COORD_TOLERANCE_M:.3f} m)"
                    )
                graph.add_node(node_id, **node_attributes)
        else:
            start = endpoint_node(graph, first, precision)
            end = endpoint_node(graph, last, precision)

        raw_oneway = tags.get("oneway", "")
        oneway_value = str(raw_oneway) if raw_oneway is not None else ""
        oneway = oneway_value.strip().lower()
        edge_data = {
            "osm_id": osm_id,
            "part_id": part_id,
            "zone": zone,
            "highway": highway,
            "length_m": length_m,
            "is_clipped": is_clipped,
            "oneway": oneway_value,
            "tags_json": tags_json,
            "geometry": geometry.wkt,
        }
        for key in ("bridge", "tunnel", "layer"):
            value = values.get(key)
            if value is not None and not (isinstance(value, numbers.Real) and math.isnan(float(value))):
                edge_data[key] = graphml_scalar(value)
        if oneway == "-1":
            graph.add_edge(end, start, **edge_data)
        elif oneway in FORWARD_ONEWAY:
            graph.add_edge(start, end, **edge_data)
        else:
            graph.add_edge(start, end, **edge_data)
            graph.add_edge(end, start, **edge_data)

    return graph


def write_graph(
    graph: nx.MultiDiGraph,
    input_path: Path,
    input_hash: str,
    output_path: Path,
    summary_path: Path,
) -> dict[str, Any]:
    output_path = output_path.resolve()
    summary_path = summary_path.resolve()
    if output_path == summary_path or input_path.resolve() in {output_path, summary_path}:
        raise ValueError("Input, GraphML output, and summary paths must be different")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        prefix="road-graph-", suffix=".graphml", dir=output_path.parent, delete=False
    ) as temporary:
        staged = Path(temporary.name)
    try:
        nx.write_graphml(graph, staged)
        output_hash = sha256(staged)
        output_bytes = staged.stat().st_size
        staged.replace(output_path)
    finally:
        staged.unlink(missing_ok=True)

    zone_counts = {"core": 0, "buffer": 0}
    for _, _, data in graph.edges(data=True):
        zone_counts[data["zone"]] += 1
    summary = {
        "node_identity_mode": graph.graph["node_identity_mode"],
        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),
        "unique_osm_ways": len({data["osm_id"] for _, _, data in graph.edges(data=True)}),
        "weakly_connected_components": nx.number_weakly_connected_components(graph),
        "edges_by_zone": zone_counts,
        "input_sha256": input_hash,
        "output_sha256": output_hash,
        "output_bytes": output_bytes,
    }
    with summary_path.open("w", encoding="utf-8", newline="\n") as output:
        json.dump(summary, output, ensure_ascii=False, indent=2)
        output.write("\n")
    return summary


def main(argv: list[str] | None = None) -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    args = parse_args(argv)
    input_path = args.input.resolve()
    if not input_path.is_file():
        raise FileNotFoundError(f"Input GeoJSON/GPKG not found: {input_path}")

    nodes_path = args.nodes.resolve() if args.nodes else None
    if nodes_path is not None and not nodes_path.is_file():
        raise FileNotFoundError(f"Topology nodes GeoJSON not found: {nodes_path}")
    if nodes_path is not None and nodes_path in {
        input_path,
        args.output.resolve(),
        args.summary.resolve(),
    }:
        raise ValueError("Topology nodes input must be different from edge input and output files")

    input_hash = sha256(input_path)
    gdf = gpd.read_file(input_path)
    nodes_gdf = gpd.read_file(nodes_path) if nodes_path is not None else None
    graph = build_graph(gdf, input_path, input_hash, args.coord_precision, nodes_gdf)
    summary = write_graph(graph, input_path, input_hash, args.output, args.summary)
    LOGGER.info("Node identity mode: %s", summary["node_identity_mode"])
    LOGGER.info(
        "Built graph: %d nodes, %d directed edges, %d OSM ways, %d weak components",
        summary["nodes"],
        summary["edges"],
        summary["unique_osm_ways"],
        summary["weakly_connected_components"],
    )
    LOGGER.info("GraphML: %s (%d bytes)", args.output, summary["output_bytes"])
    LOGGER.info("Summary: %s", args.summary)


if __name__ == "__main__":
    main()
