#!/usr/bin/env python3
"""Report structural and access-filtered diagnostics for the Hòa Lạc graph."""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path
from typing import Any

MODES = ("motorcar", "motorcycle", "foot", "pedestrian_bus")
DECISIONS = {"allowed", "prohibited", "conditional", "unknown"}
DIRECTIONS = {"forward", "backward"}
ONEWAY_FORWARD = {"yes", "true", "1"}
ACCESS_FIELDS = {"osm_way_id", "mode", "direction", "decision"}
EDGE_FIELDS = {
    "osm_id", "part_id", "zone", "highway", "tags_json", "is_clipped", "length_m",
    "from_node_id", "to_node_id",
}


def components(nodes: set[str], edges: list[tuple[str, str]]) -> list[set[str]]:
    adjacency: dict[str, set[str]] = {node: set() for node in nodes}
    for start, end in edges:
        adjacency[start].add(end)
        adjacency[end].add(start)

    result: list[set[str]] = []
    unseen = set(nodes)
    while unseen:
        seed = unseen.pop()
        component = {seed}
        pending = [seed]
        while pending:
            current = pending.pop()
            neighbors = adjacency[current] & unseen
            unseen.difference_update(neighbors)
            component.update(neighbors)
            pending.extend(neighbors)
        result.append(component)
    return sorted(result, key=lambda group: (-len(group), min(group)))


def read_geojson(path: Path) -> list[dict[str, Any]]:
    document = json.loads(path.read_text(encoding="utf-8"))
    if document.get("type") != "FeatureCollection" or not isinstance(document.get("features"), list):
        raise ValueError(f"Expected a GeoJSON FeatureCollection: {path}")
    return document["features"]


def load_nodes(path: Path) -> tuple[set[str], int]:
    nodes: set[str] = set()
    invalid = 0
    for feature in read_geojson(path):
        properties = feature.get("properties") or {}
        node_id = properties.get("topology_node_id")
        geometry = feature.get("geometry") or {}
        coordinates = geometry.get("coordinates")
        if (
            not isinstance(node_id, str)
            or not node_id.strip()
            or geometry.get("type") != "Point"
            or not isinstance(coordinates, list)
            or len(coordinates) < 2
            or not all(isinstance(value, (int, float)) and math.isfinite(value) for value in coordinates[:2])
        ):
            invalid += 1
            continue
        if node_id in nodes:
            invalid += 1
            continue
        nodes.add(node_id)
    return nodes, invalid


def load_edges(path: Path, nodes: set[str]) -> tuple[list[dict[str, Any]], int]:
    edges: list[dict[str, Any]] = []
    invalid = 0
    for feature in read_geojson(path):
        properties = feature.get("properties") or {}
        geometry = feature.get("geometry") or {}
        tags = properties.get("tags_json")
        if isinstance(tags, str):
            try:
                tags = json.loads(tags)
            except json.JSONDecodeError:
                tags = None
        length = properties.get("length_m")
        if (
            not EDGE_FIELDS <= properties.keys()
            or not isinstance(properties.get("osm_id"), str)
            or not properties["osm_id"].startswith("way/")
            or not isinstance(properties.get("part_id"), (str, int))
            or properties.get("zone") not in {"core", "buffer"}
            or not isinstance(properties.get("is_clipped"), bool)
            or not isinstance(properties.get("highway"), str)
            or not properties["highway"]
            or not isinstance(tags, dict)
            or not isinstance(length, (int, float))
            or not math.isfinite(length)
            or length < 0
            or not isinstance(properties.get("from_node_id"), str)
            or not isinstance(properties.get("to_node_id"), str)
            or properties["from_node_id"] not in nodes
            or properties["to_node_id"] not in nodes
            or geometry.get("type") != "LineString"
            or not isinstance(geometry.get("coordinates"), list)
            or len(geometry["coordinates"]) < 2
            or any(
                not isinstance(coordinate, list)
                or len(coordinate) < 2
                or not all(isinstance(value, (int, float)) and math.isfinite(value) for value in coordinate[:2])
                for coordinate in geometry["coordinates"]
            )
        ):
            invalid += 1
            continue
        edges.append({**properties, "tags": tags})
    return edges, invalid


def load_access(path: Path) -> tuple[dict[tuple[str, str, str], str], set[str], int]:
    decisions: dict[tuple[str, str, str], str] = {}
    modes: set[str] = set()
    row_count = 0
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None or not ACCESS_FIELDS <= set(reader.fieldnames):
            raise ValueError(f"Access CSV missing required columns: {path}")
        for row in reader:
            row_count += 1
            mode, direction, decision = row["mode"], row["direction"], row["decision"]
            if direction not in DIRECTIONS or decision not in DECISIONS:
                raise ValueError(f"Invalid access row {row_count}: {row!r}")
            modes.add(mode)
            key = (row["osm_way_id"], mode, direction)
            if key in decisions:
                raise ValueError(f"Duplicate access decision key: {key!r}")
            decisions[key] = decision
    return decisions, modes, row_count


def analyze(
    nodes: set[str], edges: list[dict[str, Any]], invalid_nodes: int, invalid_edges: int,
    decisions: dict[tuple[str, str, str], str], supported_modes: set[str], access_row_count: int,
) -> dict[str, Any]:
    arcs: list[tuple[str, str, str, str, str]] = []
    duplicate_keys: Counter[tuple[str, str, str, str]] = Counter()
    parallel_keys: Counter[tuple[str, str]] = Counter()
    for edge in edges:
        start, end = edge["from_node_id"], edge["to_node_id"]
        osm_id = edge["osm_id"]
        way_id = osm_id.removeprefix("way/")
        oneway = str(edge["tags"].get("oneway", "")).strip().lower()
        if oneway == "-1":
            directions = [(end, start, "backward")]
        elif oneway in ONEWAY_FORWARD:
            directions = [(start, end, "forward")]
        else:
            directions = [(start, end, "forward"), (end, start, "backward")]
        for source, target, direction in directions:
            arcs.append((source, target, way_id, direction, osm_id))
            duplicate_keys[(source, target, osm_id, str(edge["part_id"]))] += 1
            parallel_keys[(source, target)] += 1

    structural_components = components(nodes, [(start, end) for start, end, *_ in arcs])
    structural_degrees = Counter(node for start, end, *_ in arcs for node in (start, end))
    structural = {
        "nodes": len(nodes),
        "edges": len(arcs),
        "components": structural_components,
        "isolated_nodes": sorted(node for node in nodes if structural_degrees[node] == 0),
        "self_loops": sum(start == end for start, end, *_ in arcs),
        "duplicate_edges": sum(count - 1 for count in parallel_keys.values() if count > 1),
        "duplicate_source_segments": sum(count - 1 for count in duplicate_keys.values() if count > 1),
        "invalid_nodes": invalid_nodes,
        "invalid_edges": invalid_edges,
        "source_edge_features": len(edges) + invalid_edges,
    }

    per_mode: dict[str, dict[str, Any]] = {}
    all_edge_ways = {arc[4] for arc in arcs}
    access_ways = {way for way, mode, _ in decisions if mode in supported_modes}
    for mode in MODES:
        if mode not in supported_modes:
            per_mode[mode] = {"supported": False}
            continue
        counts = Counter({decision: 0 for decision in DECISIONS})
        eligible: list[tuple[str, str]] = []
        missing_decisions = 0
        for source, target, way_id, direction, _ in arcs:
            decision = decisions.get((way_id, mode, direction))
            if decision is None:
                missing_decisions += 1
                continue
            counts[decision] += 1
            if decision == "allowed":
                eligible.append((source, target))
        eligible_components = components(nodes, eligible)
        eligible_degrees = Counter(node for start, end in eligible for node in (start, end))
        participating_nodes = {node for edge in eligible for node in edge}
        per_mode[mode] = {
            "supported": True,
            "decisions": dict(counts),
            "nodes": len(participating_nodes),
            "components": eligible_components,
            "isolated_nodes": sorted(node for node in nodes if eligible_degrees[node] == 0),
            "eligible_edges": len(eligible),
            "missing_decisions": missing_decisions,
            "decision_coverage_pct": round(100 * (len(arcs) - missing_decisions) / len(arcs), 2) if arcs else 100.0,
        }

    graph_way_ids = {osm_id.removeprefix("way/") for osm_id in all_edge_ways}
    return {
        "structural": structural,
        "per_mode": per_mode,
        "access": {
            "rows": access_row_count,
            "supported_modes": sorted(supported_modes),
            "graph_ways_without_access": sorted(graph_way_ids - access_ways),
            "access_ways_without_graph_edges": sorted(access_ways - graph_way_ids),
        },
    }


def render_report(result: dict[str, Any], graph_path: Path, nodes_path: Path, access_path: Path) -> str:
    structural = result["structural"]
    lines = [
        "# Graph diagnostics — Hòa Lạc",
        "",
        f"- Topology edges: `{graph_path}`; topology nodes: `{nodes_path}`.",
        f"- Access decisions: `{access_path}`.",
        "- Structural connectivity uses node IDs and undirected/weak connectivity; coordinates do not merge identities.",
        "- Directed arcs follow Graph Builder policy: `oneway=yes/true/1` forward only, `oneway=-1` backward only, otherwise both directions.",
        "- Routing eligibility includes only arcs with evaluator decision `allowed`; `conditional`, `unknown`, prohibited and missing decisions are not eligible.",
        "- Per-mode components retain all topology nodes, so isolated counts show vertices left without an allowed incident edge.",
        "",
        "## Schema and provenance",
        "",
        "Access rows are keyed by `osm_way_id × mode × direction`; decisions are `allowed`, `prohibited`, `conditional`, or `unknown`. Supported modes in the file: "
        + ", ".join(f"`{mode}`" for mode in result["access"]["supported_modes"])
        + ". `pedestrian_bus` is reported unsupported when absent; it is not inferred from `foot`.",
        "",
        "The CSV decisions classify source way directions. Each topology segment inherits that decision through `osm_id` (`way/<id>`) and its directed arc orientation. Missing matches are counted separately, not silently converted to `unknown`.",
        "",
        "## Structural diagnostics",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Topology nodes | {structural['nodes']} |",
        f"| Topology edge features | {structural['source_edge_features']} |",
        f"| Directed graph arcs | {structural['edges']} |",
        f"| Weakly connected components | {len(structural['components'])} |",
        f"| Largest component (nodes) | {max(map(len, structural['components']), default=0)} |",
        f"| Isolated nodes | {len(structural['isolated_nodes'])} |",
        f"| Self-loop arcs | {structural['self_loops']} |",
        f"| Parallel directed edge arcs (same endpoints) | {structural['duplicate_edges']} |",
        f"| Exact duplicate source segments (same way/part/endpoints) | {structural['duplicate_source_segments']} |",
        f"| Invalid node features | {structural['invalid_nodes']} |",
        f"| Invalid edge features | {structural['invalid_edges']} |",
        "",
        "Component sizes (descending): " + (", ".join(map(str, (len(c) for c in structural["components"]))) or "none") + ".",
        "",
        "## Per-mode diagnostics",
        "",
        "Counts are directed graph arcs, including one record per source direction; the eligible graph uses only `allowed` arcs.",
        "",
        "| Mode | Allowed | Prohibited | Conditional | Unknown | Missing decision | Eligible nodes | Eligible arcs | Components* | Largest* | Isolated* |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for mode in MODES:
        item = result["per_mode"][mode]
        if not item["supported"]:
            lines.append(f"| {mode} | — | — | — | — | — | — | — | — | — | — |")
            continue
        counts = item["decisions"]
        lines.append(
            f"| {mode} | {counts['allowed']} | {counts['prohibited']} | {counts['conditional']} | {counts['unknown']} | "
            f"{item['missing_decisions']} | {item['nodes']} | {item['eligible_edges']} | {len(item['components'])} | "
            f"{max(map(len, item['components']), default=0)} | {len(item['isolated_nodes'])} |"
        )
    lines.extend([
        "",
        "* Components and isolated nodes include the full topology node set, including nodes with zero allowed incident edges. `Eligible nodes` counts only endpoints of allowed arcs.",
        "",
        "Component-size distribution by mode (size: number of components):",
        "",
    ])
    for mode in MODES:
        item = result["per_mode"][mode]
        if item["supported"]:
            distribution = Counter(len(component) for component in item["components"])
            summary = ", ".join(f"{size}: {count}" for size, count in sorted(distribution.items(), reverse=True)) or "none"
            lines.append(f"- `{mode}`: {summary}.")
        else:
            lines.append(f"- `{mode}`: unsupported by access evaluator.")
    lines.extend([
        "",
        "## Access coverage and notable findings",
        "",
        f"- Access rows: {result['access']['rows']}; modes represented: {', '.join(result['access']['supported_modes'])}.",
        f"- Graph ways absent from access decisions: {len(result['access']['graph_ways_without_access'])}.",
        f"- Access ways with no graph edge: {len(result['access']['access_ways_without_graph_edges'])}.",
        f"- Invalid source features: {structural['invalid_nodes']} nodes, {structural['invalid_edges']} edges.",
        "- `unknown` and `conditional` remain separate from `allowed`; neither creates a routing edge.",
        "",
        "### Graph ways absent from access decisions",
        "",
    ])
    missing_ways = result["access"]["graph_ways_without_access"]
    lines.append(", ".join(f"`{way}`" for way in missing_ways) if missing_ways else "None.")
    lines.extend(["", "### Access ways with no graph edge", ""])
    extra_ways = result["access"]["access_ways_without_graph_edges"]
    lines.append(", ".join(f"`{way}`" for way in extra_ways) if extra_ways else "None.")
    lines.extend([
        "",
        "## Limitations and assumptions",
        "",
        "- No GraphML build output was present. Diagnostics use the current topology edge/node GeoJSON artifacts and reconstruct directed arcs using `build_graph_from_geojson.py` oneway rules; source topology files are not changed.",
        "- The evaluator currently contains three modes and all its decisions are `unknown` (per the checked CSV); therefore all three eligible graphs have zero edges. This is not a finding that roads are prohibited.",
        "- Evaluator rows classify access only. Lifecycle/status fields are not used to invent a different decision or alter the source topology.",
        "- A way-level decision is propagated to each split segment; this does not evaluate turn restrictions, time conditions, or barrier traversal beyond what the evaluator row encodes.",
        "- Weak components describe structural connectivity, not directed reachability. Coordinates are informational only; topology IDs are graph identity.",
        "",
    ])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--edges", type=Path, default=Path("data/processed/hoa-lac-topology-edges.geojson"))
    parser.add_argument("--nodes", type=Path, default=Path("data/processed/hoa-lac-topology-nodes.geojson"))
    parser.add_argument("--access", type=Path, default=Path("data/derived/access-decisions.csv"))
    parser.add_argument("--output", type=Path, default=Path("docs/reports/graph-diagnostics.md"))
    args = parser.parse_args(argv)
    nodes, invalid_nodes = load_nodes(args.nodes)
    edges, invalid_edges = load_edges(args.edges, nodes)
    decisions, supported_modes, row_count = load_access(args.access)
    result = analyze(nodes, edges, invalid_nodes, invalid_edges, decisions, supported_modes, row_count)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render_report(result, args.edges, args.nodes, args.access), encoding="utf-8", newline="\n")
    print(json.dumps({"structural": {key: value for key, value in result["structural"].items() if key != "components"}, "per_mode": {mode: {key: value for key, value in item.items() if key not in {"components", "isolated_nodes"}} for mode, item in result["per_mode"].items()}}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
