#!/usr/bin/env python3
"""Build the OSM Hanoi city-wide compact benchmark graph and distance sidecar.

Reads the pinned OSMnx GraphML snapshot (no OSM reload), writes a deterministic
compact directed HRAG CSR graph plus a distance-only HRWD weight sidecar, and
records provenance/validation in the output manifest and report.

The graph is a benchmark topology only. Access decisions are not inferred and
travel-time weights are intentionally not produced until mode/objective and
speed-profile semantics are agreed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import struct
import sys
import xml.etree.ElementTree as ET
from array import array
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pyproj
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.formats.adjacency import (  # noqa: E402
    DirectedEdge,
    read_adjacency,
    write_adjacency,
)

SOURCE_GRAPHML = ROOT / "data/processed/osm/hanoi-citywide.graphml"
SOURCE_PBF = ROOT / "data/processed/osm/hanoi-citywide.osm.pbf"
SOURCE_MANIFEST = ROOT / "data/manifests/osm-hanoi-citywide.json"
OUTPUT_DIR = ROOT / "data/processed/benchmarks/osm-hanoi-citywide"
GRAPH_FILENAME = "hanoi-citywide.hrag"
WEIGHTS_FILENAME = "hanoi-citywide-distance.hrwd"
MANIFEST_FILENAME = "manifest.json"
REPORT_FILENAME = "validation-report.md"

SOURCE_CRS = "EPSG:4326"
DISTANCE_CRS = "EPSG:32648"
GRAPH_SCHEMA_VERSION = "benchmark-graph-1"
DATASET_ID = "osm-hanoi-citywide-benchmark"
SNAPSHOT_ID = "osm-hanoi-citywide-2026-12-14"
DIRECTION_ALONG_WAY = 1
DIRECTION_AGAINST_WAY = -1
WEIGHTS_MAGIC = b"HRWD"
WEIGHTS_VERSION = 1
WEIGHTS_HEADER = struct.Struct("<4sHHQ")


@dataclass(slots=True)
class ParsedGraphML:
    graph_attributes: dict[str, str]
    edgedefault: str
    node_ids: np.ndarray
    lons: np.ndarray
    lats: np.ndarray
    edge_from: np.ndarray
    edge_to: np.ndarray
    edge_way: np.ndarray
    edge_reversed: np.ndarray
    edge_oneway: np.ndarray
    edge_osmnx_length: np.ndarray
    node_attr_counts: dict[str, int]
    edge_attr_counts: dict[str, int]
    key_attr_names: dict[str, str]


@dataclass(slots=True)
class EdgeMapping:
    from_node: np.ndarray
    to_node: np.ndarray
    way_id: np.ndarray
    direction: np.ndarray
    segment: np.ndarray
    stats: dict[str, Any]


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _parse_bool(value: str, field_name: str) -> bool:
    text = value.strip().lower()
    if text in {"true", "1"}:
        return True
    if text in {"false", "0"}:
        return False
    raise ValueError(f"invalid {field_name} boolean value {value!r}")


def _parse_positive_int(value: str, field_name: str) -> int:
    text = value.strip()
    if not text or not text.isdecimal():
        raise ValueError(f"invalid {field_name} integer value {value!r}")
    number = int(text)
    if number <= 0:
        raise ValueError(f"{field_name} must be positive, got {number}")
    return number


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_graphml(path: Path) -> ParsedGraphML:
    """Stream-parse an OSMnx-style GraphML file into compact arrays."""
    keys: dict[str, tuple[str, str]] = {}
    node_ids = array("q")
    lons = array("d")
    lats = array("d")
    edge_from = array("q")
    edge_to = array("q")
    edge_way = array("q")
    edge_reversed = array("b")
    edge_oneway = array("b")
    edge_osmnx_length = array("d")
    node_attr_counts: dict[str, int] = {}
    edge_attr_counts: dict[str, int] = {}
    graph_attributes: dict[str, str] = {}
    edgedefault: str | None = None
    root: ET.Element | None = None
    saw_edge = False

    for event, elem in ET.iterparse(path, events=("start", "end")):
        tag = _local_name(elem.tag)
        if event == "start":
            if root is None:
                root = elem
            if tag == "key":
                key_id = elem.attrib.get("id")
                attr_name = elem.attrib.get("attr.name")
                if key_id and attr_name:
                    keys[key_id] = (elem.attrib.get("for", ""), attr_name)
                elem.clear()
            elif tag == "graph":
                edgedefault = elem.attrib.get("edgedefault")
            continue

        if tag == "node":
            if saw_edge:
                raise ValueError("GraphML nodes must appear before edges")
            node_id_raw = elem.attrib.get("id", "")
            attrs: dict[str, str] = {}
            for child in elem:
                if _local_name(child.tag) != "data":
                    continue
                key = child.attrib.get("key", "")
                name = keys.get(key, ("", ""))[1]
                if name:
                    attrs[name] = child.text or ""
            for name in attrs:
                node_attr_counts[name] = node_attr_counts.get(name, 0) + 1
            if "x" not in attrs or "y" not in attrs:
                raise ValueError(f"node {node_id_raw!r} is missing x/y coordinates")
            try:
                node_id = _parse_positive_int(node_id_raw, "node id")
                lon = float(attrs["x"])
                lat = float(attrs["y"])
            except ValueError as error:
                raise ValueError(f"invalid node record {node_id_raw!r}: {error}") from error
            if not math.isfinite(lon) or not math.isfinite(lat):
                raise ValueError(f"node {node_id} has non-finite coordinates")
            if not (-180.0 <= lon <= 180.0 and -90.0 <= lat <= 90.0):
                raise ValueError(f"node {node_id} has out-of-range WGS84 coordinates")
            node_ids.append(node_id)
            lons.append(lon)
            lats.append(lat)
            elem.clear()
            if root is not None:
                root.clear()
        elif tag == "edge":
            saw_edge = True
            source_raw = elem.attrib.get("source", "")
            target_raw = elem.attrib.get("target", "")
            attrs = {}
            for child in elem:
                if _local_name(child.tag) != "data":
                    continue
                key = child.attrib.get("key", "")
                name = keys.get(key, ("", ""))[1]
                if name:
                    attrs[name] = child.text or ""
            for name in attrs:
                edge_attr_counts[name] = edge_attr_counts.get(name, 0) + 1
            for required in ("osmid", "reversed", "oneway", "length"):
                if required not in attrs:
                    raise ValueError(f"edge {source_raw}->{target_raw} is missing {required}")
            try:
                source = _parse_positive_int(source_raw, "edge source")
                target = _parse_positive_int(target_raw, "edge target")
                way_id = _parse_positive_int(attrs["osmid"], "edge osmid")
                reversed_flag = _parse_bool(attrs["reversed"], "edge reversed")
                oneway_flag = _parse_bool(attrs["oneway"], "edge oneway")
                osmnx_length = float(attrs["length"])
            except ValueError as error:
                raise ValueError(f"invalid edge {source_raw}->{target_raw}: {error}") from error
            if not math.isfinite(osmnx_length) or osmnx_length < 0:
                raise ValueError(f"edge {source_raw}->{target_raw} has invalid length attribute")
            edge_from.append(source)
            edge_to.append(target)
            edge_way.append(way_id)
            edge_reversed.append(1 if reversed_flag else 0)
            edge_oneway.append(1 if oneway_flag else 0)
            edge_osmnx_length.append(osmnx_length)
            elem.clear()
            if root is not None:
                root.clear()
        elif tag == "graph":
            for child in elem:
                if _local_name(child.tag) != "data":
                    continue
                key = child.attrib.get("key", "")
                name = keys.get(key, ("", ""))[1]
                if name:
                    graph_attributes[name] = child.text or ""
    if edgedefault != "directed":
        raise ValueError(f"GraphML must be directed, got edgedefault={edgedefault!r}")
    if not node_ids:
        raise ValueError("GraphML contains no nodes")
    if not edge_from:
        raise ValueError("GraphML contains no edges")

    return ParsedGraphML(
        graph_attributes=graph_attributes,
        edgedefault=edgedefault,
        node_ids=np.frombuffer(node_ids, dtype=np.int64).copy(),
        lons=np.frombuffer(lons, dtype=np.float64).copy(),
        lats=np.frombuffer(lats, dtype=np.float64).copy(),
        edge_from=np.frombuffer(edge_from, dtype=np.int64).copy(),
        edge_to=np.frombuffer(edge_to, dtype=np.int64).copy(),
        edge_way=np.frombuffer(edge_way, dtype=np.int64).copy(),
        edge_reversed=np.frombuffer(edge_reversed, dtype=np.int8).copy(),
        edge_oneway=np.frombuffer(edge_oneway, dtype=np.int8).copy(),
        edge_osmnx_length=np.frombuffer(edge_osmnx_length, dtype=np.float64).copy(),
        node_attr_counts=node_attr_counts,
        edge_attr_counts=edge_attr_counts,
        key_attr_names={key: info[1] for key, info in keys.items()},
    )


def _validate_parsed_graph(parsed: ParsedGraphML) -> None:
    node_ids = parsed.node_ids
    if len(np.unique(node_ids)) != len(node_ids):
        raise ValueError("GraphML contains duplicate node IDs")
    if np.any(node_ids <= 0):
        raise ValueError("GraphML contains non-positive node IDs")
    if np.any(parsed.edge_way <= 0):
        raise ValueError("GraphML contains non-positive way IDs")
    order = np.argsort(node_ids)
    sorted_ids = node_ids[order]
    for endpoints in (parsed.edge_from, parsed.edge_to):
        pos = np.searchsorted(sorted_ids, endpoints)
        valid = (pos < len(sorted_ids)) & (sorted_ids[np.minimum(pos, len(sorted_ids) - 1)] == endpoints)
        if not bool(np.all(valid)):
            raise ValueError("GraphML edge references an unknown node")
    self_loops = parsed.edge_from == parsed.edge_to
    if bool(np.any(self_loops)):
        raise ValueError(f"GraphML contains {int(self_loops.sum())} self-loop edge(s)")


def _source_manifest_checks(
    manifest: dict[str, Any],
    graphml_sha: str,
    graphml_bytes: int,
    pbf_sha: str,
    pbf_bytes: int,
    parsed: ParsedGraphML,
) -> dict[str, Any]:
    graph_import = manifest.get("graph_import")
    if not isinstance(graph_import, dict):
        raise ValueError("source manifest is missing graph_import")
    output = graph_import.get("output")
    if not isinstance(output, dict):
        raise ValueError("source manifest graph_import.output is missing")
    expected_graphml_sha = output.get("sha256")
    if expected_graphml_sha != graphml_sha:
        raise ValueError(
            f"GraphML SHA-256 {graphml_sha} differs from source manifest {expected_graphml_sha!r}"
        )
    if "bytes" in output and output["bytes"] != graphml_bytes:
        raise ValueError("GraphML byte size differs from source manifest")
    counts = output.get("count")
    if not isinstance(counts, dict):
        raise ValueError("source manifest graph_import.output.count is missing")
    actual_counts = {
        "nodes": int(len(parsed.node_ids)),
        "directed_edges": int(len(parsed.edge_from)),
        "unique_osm_ways": int(len(np.unique(parsed.edge_way))),
    }
    for key, actual in actual_counts.items():
        if key in counts and int(counts[key]) != actual:
            raise ValueError(
                f"GraphML {key} count {actual} differs from source manifest {counts[key]}"
            )
    source_output = manifest.get("output")
    if not isinstance(source_output, dict):
        raise ValueError("source manifest output is missing")
    expected_pbf_sha = source_output.get("sha256")
    if expected_pbf_sha != pbf_sha:
        raise ValueError(
            f"PBF SHA-256 {pbf_sha} differs from source manifest {expected_pbf_sha!r}"
        )
    if "bytes" in source_output and source_output["bytes"] != pbf_bytes:
        raise ValueError("PBF byte size differs from source manifest")
    graph_input = graph_import.get("input")
    if isinstance(graph_input, dict) and graph_input.get("sha256") != pbf_sha:
        raise ValueError("source manifest graph_import.input.sha256 differs from PBF SHA-256")
    graph_attrs = parsed.graph_attributes
    if graph_attrs.get("crs", "").lower() != "epsg:4326":
        raise ValueError(f"GraphML CRS must be EPSG:4326, got {graph_attrs.get('crs')!r}")
    if graph_attrs.get("source_pbf_sha256") not in (None, pbf_sha):
        raise ValueError("GraphML source_pbf_sha256 differs from PBF SHA-256")
    if graph_attrs.get("network_type") not in (None, "all"):
        raise ValueError(
            f"GraphML network_type must be 'all', got {graph_attrs.get('network_type')!r}"
        )
    return {
        "graphml_sha256_matches_source_manifest": True,
        "graphml_bytes_matches_source_manifest": "bytes" in output,
        "pbf_sha256_matches_source_manifest": True,
        "pbf_bytes_matches_source_manifest": "bytes" in source_output,
        "graphml_counts_match_source_manifest": True,
        "graphml_counts": actual_counts,
        "graphml_edgedefault": parsed.edgedefault,
        "graphml_crs": graph_attrs.get("crs"),
        "graphml_network_type": graph_attrs.get("network_type"),
        "graphml_simplified": graph_attrs.get("simplified"),
        "graphml_retain_all": graph_attrs.get("retain_all"),
        "graphml_created_with": graph_attrs.get("created_with"),
        "graphml_source_pbf_sha256": graph_attrs.get("source_pbf_sha256"),
    }


def map_edges(parsed: ParsedGraphML) -> EdgeMapping:
    """Recover HRAG direction/segment fields deterministically from GraphML."""
    u = parsed.edge_from
    v = parsed.edge_to
    way = parsed.edge_way
    reversed_flag = parsed.edge_reversed.astype(bool)
    edge_count = len(u)
    directions = np.empty(edge_count, dtype=np.int8)
    segments = np.empty(edge_count, dtype=np.int64)
    order = np.argsort(way, kind="stable")
    sorted_way = way[order]
    boundaries = np.flatnonzero(np.r_[True, sorted_way[1:] != sorted_way[:-1], True])
    ways_path = 0
    ways_cycle = 0
    base_arcs = 0
    reverse_arcs = 0
    max_segments = 0

    for start_pos, end_pos in zip(boundaries[:-1], boundaries[1:]):
        group = order[start_pos:end_pos]
        group_reversed = reversed_flag[group]
        base = group[~group_reversed]
        reverse = group[group_reversed]
        if len(base) == 0:
            way_value = int(way[group[0]])
            raise ValueError(f"way {way_value} has no forward/reversed=False base edge")
        base_arcs += int(len(base))
        reverse_arcs += int(len(reverse))
        max_segments = max(max_segments, int(len(base)))
        out_edges: dict[int, list[tuple[int, int]]] = {}
        in_counts: dict[int, int] = {}
        out_counts: dict[int, int] = {}
        for edge_index in base.tolist():
            source = int(u[edge_index])
            target = int(v[edge_index])
            out_edges.setdefault(source, []).append((target, edge_index))
            out_counts[source] = out_counts.get(source, 0) + 1
            in_counts[target] = in_counts.get(target, 0) + 1
        starts = [node for node, degree in out_counts.items() if degree - in_counts.get(node, 0) == 1]
        ends = [
            node
            for node in set(out_counts) | set(in_counts)
            if out_counts.get(node, 0) - in_counts.get(node, 0) == -1
        ]
        imbalanced = [
            node
            for node in set(out_counts) | set(in_counts)
            if out_counts.get(node, 0) - in_counts.get(node, 0) not in (-1, 0, 1)
        ]
        if imbalanced:
            way_value = int(way[group[0]])
            raise ValueError(f"way {way_value} has a node with invalid degree balance")
        if len(starts) == 1 and len(ends) == 1:
            start_node = starts[0]
            is_cycle = False
        elif len(starts) == 0 and len(ends) == 0:
            start_node = min(out_edges)
            is_cycle = True
        else:
            way_value = int(way[group[0]])
            raise ValueError(
                f"way {way_value} has multiple starts/ends; cannot map a single trail"
            )
        # Deterministic Hierholzer trail; repeated nodes/closed loops are resolved
        # by choosing the smallest target node ID first at each branching point.
        adjacency_lists = {
            node: sorted(edges, key=lambda item: (item[0], item[1]), reverse=True)
            for node, edges in out_edges.items()
        }
        stack_nodes = [start_node]
        stack_edges: list[int] = []
        trail_edges: list[int] = []
        while stack_nodes:
            node = stack_nodes[-1]
            candidates = adjacency_lists.get(node)
            if candidates:
                target, edge_index = candidates.pop()
                stack_nodes.append(target)
                stack_edges.append(edge_index)
            else:
                stack_nodes.pop()
                if stack_edges:
                    trail_edges.append(stack_edges.pop())
        trail_edges.reverse()
        if len(trail_edges) != len(base):
            way_value = int(way[group[0]])
            raise ValueError(f"way {way_value} is disconnected; cannot map segments")
        segment_by_edge: dict[int, int] = {}
        segment_by_pair: dict[tuple[int, int], int] = {}
        for segment_index, edge_index in enumerate(trail_edges):
            segment_by_edge[edge_index] = segment_index
            segment_by_pair[(int(u[edge_index]), int(v[edge_index]))] = segment_index
        if is_cycle:
            ways_cycle += 1
        else:
            ways_path += 1
        for edge_index in base.tolist():
            directions[edge_index] = DIRECTION_ALONG_WAY
            segments[edge_index] = segment_by_edge[edge_index]
        for edge_index in reverse.tolist():
            source = int(u[edge_index])
            target = int(v[edge_index])
            reverse_segment = segment_by_pair.get((target, source))
            if reverse_segment is None:
                way_value = int(way[edge_index])
                raise ValueError(
                    f"way {way_value} reverse edge {source}->{target} has no base counterpart"
                )
            directions[edge_index] = DIRECTION_AGAINST_WAY
            segments[edge_index] = reverse_segment

    sort_order = np.lexsort((segments, directions, way, v, u))
    return EdgeMapping(
        from_node=u[sort_order],
        to_node=v[sort_order],
        way_id=way[sort_order],
        direction=directions[sort_order],
        segment=segments[sort_order],
        stats={
            "unique_ways": int(len(np.unique(way))),
            "ways_mapped_as_path": ways_path,
            "ways_mapped_as_cycle": ways_cycle,
            "base_arcs_reversed_false": base_arcs,
            "reverse_arcs_reversed_true": reverse_arcs,
            "direction_plus_one_arcs": int(np.sum(directions == 1)),
            "direction_minus_one_arcs": int(np.sum(directions == -1)),
            "max_segments_per_way": max_segments,
            "cycle_segment_origin_rule": "smallest OSM node ID in the closed way cycle",
        },
    )


def write_distance_weights(path: Path, weights: np.ndarray) -> None:
    values = np.asarray(weights, dtype="<f8")
    if values.ndim != 1:
        raise ValueError("distance weights must be a 1-D array")
    if not bool(np.all(np.isfinite(values))):
        raise ValueError("distance weights must be finite")
    if bool(np.any(values < 0)):
        raise ValueError("distance weights must be non-negative")
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("wb") as handle:
        handle.write(WEIGHTS_HEADER.pack(WEIGHTS_MAGIC, WEIGHTS_VERSION, 0, len(values)))
        handle.write(values.tobytes())


def read_distance_weights(path: Path, expected_count: int | None = None) -> np.ndarray:
    source = Path(path)
    with source.open("rb") as handle:
        header = handle.read(WEIGHTS_HEADER.size)
        if len(header) != WEIGHTS_HEADER.size:
            raise ValueError("truncated distance-weight header")
        magic, version, flags, count = WEIGHTS_HEADER.unpack(header)
        if magic != WEIGHTS_MAGIC:
            raise ValueError("bad distance-weight magic")
        if version != WEIGHTS_VERSION or flags != 0:
            raise ValueError("unsupported distance-weight version/flags")
        if expected_count is not None and count != expected_count:
            raise ValueError(
                f"distance-weight count {count} does not match expected {expected_count}"
            )
        expected_bytes = WEIGHTS_HEADER.size + count * 8
        if source.stat().st_size != expected_bytes:
            raise ValueError("distance-weight file size does not match header count")
        raw = handle.read(count * 8)
    values = np.frombuffer(raw, dtype="<f8").astype(np.float64, copy=False)
    if not bool(np.all(np.isfinite(values))):
        raise ValueError("distance weights contain non-finite values")
    if bool(np.any(values < 0)):
        raise ValueError("distance weights contain negative values")
    return values


def _project_nodes(lons: np.ndarray, lats: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    transformer = Transformer.from_crs(SOURCE_CRS, DISTANCE_CRS, always_xy=True)
    xs, ys = transformer.transform(lons, lats)
    x = np.asarray(xs, dtype=np.float64)
    y = np.asarray(ys, dtype=np.float64)
    if not bool(np.all(np.isfinite(x))) or not bool(np.all(np.isfinite(y))):
        raise ValueError("projected coordinates contain non-finite values")
    return x, y


def _projected_edge_lengths(
    mapping: EdgeMapping,
    sorted_node_ids: np.ndarray,
    node_x: np.ndarray,
    node_y: np.ndarray,
) -> np.ndarray:
    source_pos = np.searchsorted(sorted_node_ids, mapping.from_node)
    target_pos = np.searchsorted(sorted_node_ids, mapping.to_node)
    if np.any(source_pos >= len(sorted_node_ids)) or np.any(target_pos >= len(sorted_node_ids)):
        raise ValueError("mapped edge references node outside node table")
    if not bool(np.all(sorted_node_ids[source_pos] == mapping.from_node)):
        raise ValueError("mapped edge source node missing from node table")
    if not bool(np.all(sorted_node_ids[target_pos] == mapping.to_node)):
        raise ValueError("mapped edge target node missing from node table")
    dx = node_x[target_pos] - node_x[source_pos]
    dy = node_y[target_pos] - node_y[source_pos]
    lengths = np.hypot(dx, dy)
    if not bool(np.all(np.isfinite(lengths))):
        raise ValueError("projected edge lengths contain non-finite values")
    if bool(np.any(lengths < 0)):
        raise ValueError("projected edge lengths contain negative values")
    return np.round(lengths, 3)


def _display_path(path: Path) -> str:
    resolved = path.resolve()
    try:
        return resolved.relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return str(resolved)


def _write_report(path: Path, manifest: dict[str, Any]) -> None:
    weights = manifest["distance_weight"]
    validation = manifest["validation"]
    counts = manifest["counts"]
    source = manifest["source"]
    parsed_info = manifest["input_validation"]
    lines = [
        "# OSM Hanoi city-wide benchmark graph — validation report",
        "",
        "## Scope",
        "",
        "- Benchmark topology graph for N2 data preparation; not the Hòa Lạc product graph.",
        "- Built from the pinned OSMnx GraphML snapshot without reloading OSM.",
        "- No access decisions are inferred; raw `unknown` facts are not promoted to `allowed`.",
        "- No travel-time weights, query set, Dijkstra/ALT/CH code, benchmark harness, or OSRM installation are included.",
        "",
        "## Input verification",
        "",
        f"- Source manifest: `{manifest['source']['manifest']['local_file']}` (SHA-256 `{manifest['source']['manifest']['sha256']}`).",
        f"- Source PBF: `{source['pbf']['local_file']}` ({source['pbf']['bytes']} bytes, SHA-256 `{source['pbf']['sha256']}`).",
        f"- Source GraphML: `{source['graphml']['local_file']}` ({source['graphml']['bytes']} bytes, SHA-256 `{source['graphml']['sha256']}`).",
        f"- Source counts: {source['graphml']['counts']['nodes']:,} nodes, {source['graphml']['counts']['directed_edges']:,} directed edges, {source['graphml']['counts']['unique_osm_ways']:,} unique OSM ways.",
        f"- GraphML edgedefault: `{parsed_info['graphml_edgedefault']}`; source CRS: `{parsed_info['graphml_crs']}`; `network_type={parsed_info['graphml_network_type']}`, `simplified={parsed_info['graphml_simplified']}`, `retain_all={parsed_info['graphml_retain_all']}`.",
        f"- Self-loops: {validation['self_loops']}; duplicate directed endpoint pairs (parallel arcs): {validation['source_parallel_directed_arcs']}.",
        "",
        "## Output artifacts",
        "",
        "| Artifact | Bytes | SHA-256 |",
        "|---|---:|---|",
    ]
    for artifact in manifest["outputs"]:
        lines.append(
            f"| `{artifact['path']}` | {artifact['bytes']} | `{artifact['sha256']}` |"
        )
    lines.extend(
        [
            "",
            "## Graph representation",
            "",
            f"- Format: HRAG v1 compact directed CSR (writer/reader `engine/formats/adjacency.py`), schema metadata `{manifest['graph']['schema_version']}`.",
            f"- Nodes: {counts['nodes']:,}; directed edges: {counts['directed_edges']:,}; directed: yes.",
            "- Edge order: deterministic sort by `(source index, target index, way_id, direction, segment)`.",
            f"- Direction mapping: +1 along the OSMnx base path ({manifest['edge_mapping']['direction_plus_one_arcs']:,} arcs), -1 for synthetic reversed arcs ({manifest['edge_mapping']['direction_minus_one_arcs']:,}).",
            f"- Ways mapped as paths: {manifest['edge_mapping']['ways_mapped_as_path']:,}; closed ways mapped as cycles: {manifest['edge_mapping']['ways_mapped_as_cycle']:,}.",
            "- Parallel arcs are preserved, never deduplicated. Each edge retains OSM node IDs, OSM way ID, direction and segment index.",
            "",
            "## Distance weights",
            "",
            f"- Sidecar: `{weights['path']}` ({weights['format']}); entry count: {weights['count']:,} (aligned 1:1 with CSR edge index order).",
            f"- Units/CRS: metres on `{weights['crs']}`; computation: Euclidean chord length between projected edge endpoint nodes, rounded to 0.001 m.",
            f"- Weight stats (m): min {weights['stats']['min']}, max {weights['stats']['max']}, mean {weights['stats']['mean']}, sum {weights['stats']['sum']}; negative: {weights['stats']['negative_count']}; non-finite: {weights['stats']['non_finite_count']}.",
            f"- Travel-time weight sidecar: not produced. {weights['travel_time_status']['reason']}",
            "",
            "## Validation checks",
            "",
            f"- Round-trip read/write check: {'PASS' if validation['round_trip'] else 'FAIL'}.",
            f"- Node/edge count check: {'PASS' if validation['counts_match'] else 'FAIL'}.",
            f"- Weight count/alignment check: {'PASS' if validation['weights_aligned'] else 'FAIL'}.",
            f"- Finite/non-negative weight check: {'PASS' if validation['weights_valid'] else 'FAIL'}.",
            f"- Parallel-arc preservation check: {'PASS' if validation['parallel_arcs_preserved'] else 'FAIL'}.",
            f"- Source node/way/direction/segment mapping check: {'PASS' if validation['mapping_preserved'] else 'FAIL'}.",
            "",
            "## Access and dataset limitations",
            "",
            "- OSMnx `network_type=all` applies OSMnx's built-in way filter; it is not the HolaRoute three-mode access evaluator and does not grant permission for any mode.",
            "- Raw access tags remain unchanged in the source artifacts; this benchmark graph does not interpret them and does not infer access for foot, motorcycle or motorcar.",
            "- The GraphML snapshot has no per-edge geometry and no original way segment indices; lengths are straight projected segment chords between OSM nodes, and directions/segments follow OSMnx's emitted path (oneway=-1 paths were already reversed by OSMnx). Closed-way segment origins use the smallest node ID in the cycle.",
            "",
            "## Blockers and not performed",
            "",
        ]
    )
    for blocker in manifest["blockers"]:
        lines.append(f"- {blocker}")
    lines.append("")
    lines.append("Reproduce with: `python scripts/build_hanoi_benchmark_graph.py`.")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def build_benchmark_graph(
    graphml_path: Path,
    pbf_path: Path,
    source_manifest_path: Path,
    output_dir: Path,
    *,
    dataset_id: str = DATASET_ID,
    snapshot_id: str = SNAPSHOT_ID,
) -> dict[str, Any]:
    for label, path in (
        ("GraphML", graphml_path),
        ("PBF", pbf_path),
        ("source manifest", source_manifest_path),
    ):
        if not path.is_file():
            raise FileNotFoundError(f"{label} not found: {path}")

    graphml_bytes = graphml_path.stat().st_size
    pbf_bytes = pbf_path.stat().st_size
    graphml_sha = sha256_file(graphml_path)
    pbf_sha = sha256_file(pbf_path)
    manifest_sha = sha256_file(source_manifest_path)
    source_manifest = json.loads(source_manifest_path.read_text(encoding="utf-8"))

    parsed = parse_graphml(graphml_path)
    _validate_parsed_graph(parsed)
    input_validation = _source_manifest_checks(
        source_manifest, graphml_sha, graphml_bytes, pbf_sha, pbf_bytes, parsed
    )

    pairs = np.stack((parsed.edge_from, parsed.edge_to), axis=1)
    unique_pairs = np.unique(pairs, axis=0)
    source_parallel = int(len(parsed.edge_from) - len(unique_pairs))
    pair_key = np.stack((parsed.edge_from, parsed.edge_to, parsed.edge_way), axis=1)
    unique_pair_way = np.unique(pair_key, axis=0)
    source_same_way_duplicates = int(len(parsed.edge_from) - len(unique_pair_way))
    self_loops = int(np.sum(parsed.edge_from == parsed.edge_to))
    if source_same_way_duplicates:
        raise ValueError("same (source, target, way) duplicate edges are ambiguous for HRAG mapping")
    node_order = np.argsort(parsed.node_ids)
    sorted_node_ids = parsed.node_ids[node_order]
    sorted_lons = parsed.lons[node_order]
    sorted_lats = parsed.lats[node_order]
    node_x, node_y = _project_nodes(sorted_lons, sorted_lats)

    mapping = map_edges(parsed)
    weights = _projected_edge_lengths(mapping, sorted_node_ids, node_x, node_y)
    if len(weights) != len(mapping.from_node):
        raise ValueError("weight count does not match mapped edge count")
    if len(mapping.from_node) != len(parsed.edge_from):
        raise ValueError("mapped edge count does not match source GraphML edge count")
    if bool(np.any(weights < 0)) or not bool(np.all(np.isfinite(weights))):
        raise ValueError("computed distance weights are invalid")

    osmnx_lengths = parsed.edge_osmnx_length
    source_osmnx_stats = {
        "attribute_name": "length",
        "source": "OSMnx graph_from_pbf length attribute retained in intermediate GraphML; not used as the benchmark weight",
        "min": round(float(np.min(osmnx_lengths)), 3),
        "max": round(float(np.max(osmnx_lengths)), 3),
        "sum": round(float(np.sum(osmnx_lengths)), 3),
    }
    del pairs, unique_pairs, pair_key, unique_pair_way

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    graph_path = output_dir / GRAPH_FILENAME
    weights_path = output_dir / WEIGHTS_FILENAME
    report_path = output_dir / REPORT_FILENAME
    manifest_path = output_dir / MANIFEST_FILENAME
    graph_metadata = {
        "dataset_id": dataset_id,
        "snapshot_id": snapshot_id,
        "schema_version": GRAPH_SCHEMA_VERSION,
        "crs": SOURCE_CRS,
    }
    edges_iter = (
        DirectedEdge(int(a), int(b), int(w), int(d), int(s))
        for a, b, w, d, s in zip(
            mapping.from_node.tolist(),
            mapping.to_node.tolist(),
            mapping.way_id.tolist(),
            mapping.direction.tolist(),
            mapping.segment.tolist(),
        )
    )
    write_adjacency(graph_path, sorted_node_ids.tolist(), edges_iter, graph_metadata)
    write_distance_weights(weights_path, weights)

    loaded = read_adjacency(graph_path)
    loaded_weights = read_distance_weights(weights_path, expected_count=len(loaded.edges))
    if loaded.metadata != graph_metadata:
        raise ValueError("reloaded HRAG metadata differs from written metadata")
    round_trip = (
        len(loaded.node_ids) == len(sorted_node_ids)
        and len(loaded.edges) == len(mapping.from_node)
        and bool(np.array_equal(np.asarray(loaded.node_ids, dtype=np.int64), sorted_node_ids))
    )
    if not round_trip:
        raise ValueError("reloaded graph counts/node IDs differ from written graph")
    mapping_preserved = True
    for index, edge in enumerate(loaded.edges):
        if (
            edge.from_node != int(mapping.from_node[index])
            or edge.to_node != int(mapping.to_node[index])
            or edge.way_id != int(mapping.way_id[index])
            or edge.direction != int(mapping.direction[index])
            or edge.segment != int(mapping.segment[index])
        ):
            mapping_preserved = False
            break
    if not mapping_preserved:
        raise ValueError("reloaded HRAG edge mapping differs from computed mapping")
    weights_aligned = bool(np.array_equal(loaded_weights, weights))
    if not weights_aligned:
        raise ValueError("reloaded distance weights are not aligned with CSR edges")
    loaded_from = np.fromiter(
        (edge.from_node for edge in loaded.edges), dtype=np.int64, count=len(loaded.edges)
    )
    loaded_to = np.fromiter(
        (edge.to_node for edge in loaded.edges), dtype=np.int64, count=len(loaded.edges)
    )
    source_pos = np.searchsorted(sorted_node_ids, loaded_from)
    target_pos = np.searchsorted(sorted_node_ids, loaded_to)
    expected_loaded_lengths = np.round(
        np.hypot(node_x[target_pos] - node_x[source_pos], node_y[target_pos] - node_y[source_pos]),
        3,
    )
    weights_aligned = weights_aligned and bool(np.array_equal(loaded_weights, expected_loaded_lengths))
    if not weights_aligned:
        raise ValueError("reloaded distance weights do not match projected CSR endpoints")
    counts_match = len(loaded.node_ids) == len(parsed.node_ids) and len(loaded.edges) == len(
        parsed.edge_from
    )
    if not counts_match:
        raise ValueError("reloaded graph node/edge counts do not match source")
    output_parallel = len(loaded.edges) - len(
        np.unique(np.stack((loaded_from, loaded_to), axis=1), axis=0)
    )
    parallel_arcs_preserved = output_parallel == source_parallel
    if not parallel_arcs_preserved:
        raise ValueError("parallel directed arcs were not preserved")

    weights_stats = {
        "min": round(float(np.min(loaded_weights)), 3),
        "max": round(float(np.max(loaded_weights)), 3),
        "mean": round(float(np.mean(loaded_weights)), 3),
        "sum": round(float(np.sum(loaded_weights)), 3),
        "zero_count": int(np.sum(loaded_weights == 0)),
        "negative_count": int(np.sum(loaded_weights < 0)),
        "non_finite_count": int(np.sum(~np.isfinite(loaded_weights))),
    }
    graph_sha = sha256_file(graph_path)
    weights_sha = sha256_file(weights_path)
    blockers = [
        "Travel-time weights are intentionally omitted: no agreed mode/speed profile or benchmark objective semantics for N2; no placeholder values were written.",
        "OSM access is not evaluated or inferred; benchmark graph does not decide permissions for foot/motorcycle/motorcar and does not modify Hòa Lạc access decisions.",
        "GraphML has no per-edge geometry; distance weights are EPSG:32648 straight segment chords between OSM nodes, not full polyline lengths.",
        "GraphML does not carry original OSM segment indices or pre-reversal oneway=-1 orientation; segment/direction mapping follows OSMnx's emitted path and deterministic cycle origin.",
        "No N2 benchmark run, query set, Dijkstra/ALT/CH implementation, benchmark harness, or OSRM installation was performed.",
    ]
    manifest: dict[str, Any] = {
        "manifest_schema_version": "osm-hanoi-benchmark-graph-manifest-1",
        "status": "built-and-validated",
        "dataset_id": dataset_id,
        "snapshot_id": snapshot_id,
        "role": "N2 benchmark graph input (city-wide OSM Hanoi); separate from Hòa Lạc product graph",
        "source": {
            "manifest": {
                "local_file": _display_path(source_manifest_path),
                "bytes": source_manifest_path.stat().st_size,
                "sha256": manifest_sha,
                "source_id": source_manifest.get("source_id"),
            },
            "snapshot": source_manifest.get("source_snapshot"),
            "license": source_manifest.get("source_snapshot", {}).get("license"),
            "attribution": source_manifest.get("source_snapshot", {}).get("attribution"),
            "pbf": {
                "local_file": _display_path(pbf_path),
                "bytes": pbf_bytes,
                "sha256": pbf_sha,
            },
            "graphml": {
                "local_file": _display_path(graphml_path),
                "bytes": graphml_bytes,
                "sha256": graphml_sha,
                "counts": input_validation["graphml_counts"],
                "created_with": input_validation["graphml_created_with"],
            },
        },
        "input_validation": {
            **input_validation,
            "node_attribute_counts": dict(sorted(parsed.node_attr_counts.items())),
            "edge_attribute_counts": dict(sorted(parsed.edge_attr_counts.items())),
        },
        "graph": {
            "path": GRAPH_FILENAME,
            "format": "HRAG v1 compact directed CSR",
            "writer_reader": "engine/formats/adjacency.py",
            "schema_version": GRAPH_SCHEMA_VERSION,
            "dataset_id": dataset_id,
            "snapshot_id": snapshot_id,
            "crs": SOURCE_CRS,
            "directed": True,
            "edge_order": "(source index, target index, way_id, direction, segment)",
            "parallel_arcs_policy": "preserve; no deduplication",
        },
        "counts": {
            "nodes": int(len(loaded.node_ids)),
            "directed_edges": int(len(loaded.edges)),
            "unique_osm_ways": mapping.stats["unique_ways"],
        },
        "edge_mapping": {
            "fields": [
                "from_node (OSM node ID)",
                "to_node (OSM node ID)",
                "way_id (OSM way ID)",
                "direction (+1/-1)",
                "segment (zero-based path index)",
            ],
            "direction_convention": "+1 along OSMnx emitted base path (reversed=False in GraphML), -1 for synthetic reversed arcs (reversed=True)",
            "segment_convention": "zero-based segment order along the way path reconstructed from reversed=False edges",
            "limitation": "OSMnx reverses nodes for oneway=-1 before graph creation; GraphML omits original segment indices and per-edge geometry",
            **mapping.stats,
        },
        "crs": {
            "source_coordinates": SOURCE_CRS,
            "distance_weights": DISTANCE_CRS,
            "distance_projection": "pyproj Transformer EPSG:4326 -> EPSG:32648 (always_xy=True)",
            "source_coordinate_bbox_lon_lat": [
                round(float(np.min(parsed.lons)), 7),
                round(float(np.min(parsed.lats)), 7),
                round(float(np.max(parsed.lons)), 7),
                round(float(np.max(parsed.lats)), 7),
            ],
            "projected_bbox_m": [
                round(float(np.min(node_x)), 3),
                round(float(np.min(node_y)), 3),
                round(float(np.max(node_x)), 3),
                round(float(np.max(node_y)), 3),
            ],
        },
        "distance_weight": {
            "path": WEIGHTS_FILENAME,
            "format": "HRWD v1 little-endian (magic 4s, version uint16, flags uint16, edge_count uint64, then float64 per CSR edge)",
            "kind": "distance/length",
            "unit": "metre",
            "crs": DISTANCE_CRS,
            "dtype": "float64",
            "count": int(len(loaded_weights)),
            "alignment": "entry i equals CSR edge index i in the deterministic sorted HRAG order",
            "computation": "Euclidean chord distance between projected OSM node endpoints on EPSG:32648, rounded to 0.001 m",
            "rounding_decimals": 3,
            "stats": weights_stats,
            "source_osmnx_length_attribute": source_osmnx_stats,
            "travel_time_status": {
                "included": False,
                "reason": "No mode/speed profile and benchmark objective semantics have been agreed for N2; no travel-time or placeholder values were written.",
            },
        },
        "access_semantics": {
            "benchmark_graph_only": True,
            "access_decisions_applied": False,
            "unknown_promoted_to_allowed": False,
            "inferred_mode_access": False,
            "osmnx_network_type": "all",
            "osmnx_network_type_limitation": "OSMnx network_type=all applies OSMnx's built-in way/access filter; it is not the HolaRoute three-mode access evaluator and grants no mode permission.",
            "raw_access_tags_preserved_in_source_only": True,
            "hoa_lac_artifacts_modified": False,
            "hrag_hrwg_semantics_modified": False,
        },
        "tool_versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "pyproj": pyproj.__version__,
            "proj": pyproj.proj_version_str,
            "hrag_format": "HRAG v1 (engine/formats/adjacency.py)",
            "hrwd_format": "HRWD v1 (distance-only benchmark sidecar; distinct from HRWG)",
            "source_osmnx": input_validation["graphml_created_with"],
        },
        "validation": {
            "round_trip": round_trip,
            "counts_match": counts_match,
            "weights_aligned": weights_aligned,
            "weights_valid": bool(np.all(np.isfinite(loaded_weights)) and np.all(loaded_weights >= 0)),
            "parallel_arcs_preserved": parallel_arcs_preserved,
            "mapping_preserved": mapping_preserved,
            "source_parallel_directed_arcs": source_parallel,
            "output_parallel_directed_arcs": output_parallel,
            "self_loops": self_loops,
            "summary": "PASS"
            if (
                round_trip
                and counts_match
                and weights_aligned
                and parallel_arcs_preserved
                and mapping_preserved
            )
            else "FAIL",
        },
        "blockers": blockers,
        "reproduce": {
            "script": "scripts/build_hanoi_benchmark_graph.py",
            "command": "python scripts/build_hanoi_benchmark_graph.py",
        },
    }
    manifest["outputs"] = [
        {
            "path": GRAPH_FILENAME,
            "local_file": _display_path(graph_path),
            "role": "compact directed CSR graph",
            "bytes": graph_path.stat().st_size,
            "sha256": graph_sha,
            "nodes": int(len(loaded.node_ids)),
            "edges": int(len(loaded.edges)),
        },
        {
            "path": WEIGHTS_FILENAME,
            "local_file": _display_path(weights_path),
            "role": "distance weight sidecar aligned with CSR edge order",
            "bytes": weights_path.stat().st_size,
            "sha256": weights_sha,
            "weights": int(len(loaded_weights)),
        },
    ]
    _write_report(report_path, manifest)
    report_sha = sha256_file(report_path)
    report_artifact = {
        "path": REPORT_FILENAME,
        "local_file": _display_path(report_path),
        "role": "validation report",
        "bytes": report_path.stat().st_size,
        "sha256": report_sha,
    }
    manifest["outputs"].append(report_artifact)
    manifest["validation_report"] = {
        "path": REPORT_FILENAME,
        "local_file": _display_path(report_path),
        "sha256": report_sha,
    }
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return manifest


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graphml", type=Path, default=SOURCE_GRAPHML)
    parser.add_argument("--pbf", type=Path, default=SOURCE_PBF)
    parser.add_argument("--source-manifest", type=Path, default=SOURCE_MANIFEST)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    parser.add_argument("--dataset-id", default=DATASET_ID)
    parser.add_argument("--snapshot-id", default=SNAPSHOT_ID)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    manifest = build_benchmark_graph(
        args.graphml,
        args.pbf,
        args.source_manifest,
        args.output_dir,
        dataset_id=args.dataset_id,
        snapshot_id=args.snapshot_id,
    )
    counts = manifest["counts"]
    print(
        f"Built benchmark graph: {counts['nodes']:,} nodes, "
        f"{counts['directed_edges']:,} directed edges, "
        f"{manifest['distance_weight']['count']:,} distance weights"
    )
    for artifact in manifest["outputs"]:
        print(f"  {artifact['path']}: {artifact['bytes']} bytes, SHA-256 {artifact['sha256']}")
    print(f"Manifest: {_display_path(Path(args.output_dir) / MANIFEST_FILENAME)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
