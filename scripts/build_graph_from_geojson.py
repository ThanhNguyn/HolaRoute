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
from shapely.geometry.base import BaseGeometry

LOGGER = logging.getLogger("build_graph_from_geojson")
SOURCE_CRS = "EPSG:4326"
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
        "--coord-precision",
        type=int,
        default=7,
        help="Decimal places used to snap endpoint nodes (default: 7)",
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


def build_graph(gdf: gpd.GeoDataFrame, input_path: Path, input_hash: str, precision: int) -> nx.MultiDiGraph:
    if gdf.crs is None or gdf.crs.to_epsg() != 4326:
        raise ValueError(f"Input CRS must be {SOURCE_CRS}, got {gdf.crs}")
    missing = REQUIRED_COLUMNS - set(gdf.columns)
    if missing:
        raise ValueError(f"Input is missing required columns: {', '.join(sorted(missing))}")

    graph = nx.MultiDiGraph(
        crs=SOURCE_CRS,
        source_file=input_path.as_posix(),
        source_sha256=input_hash,
        coordinate_precision=precision,
        access_policy="Raw tags retained; no access permission inferred.",
    )
    for row in gdf.itertuples(index=False):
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

    input_hash = sha256(input_path)
    gdf = gpd.read_file(input_path)
    graph = build_graph(gdf, input_path, input_hash, args.coord_precision)
    summary = write_graph(graph, input_path, input_hash, args.output, args.summary)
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
