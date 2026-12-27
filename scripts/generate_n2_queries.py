#!/usr/bin/env python3
"""Provisional N2 query generator for OSM Hanoi and DIMACS 9th FLA graphs.

This script analyses directed graph topology (weak/SCC components and exact
reachability-pair counts), samples reproducible source-target pairs with the
fixed seed, and labels reachable pairs by their *actual* shortest-path cost.
Unreachable pairs are only emitted when a full single-source Dijkstra proves
that the target has no path from the source; nothing is fabricated and hop
count is never used as a distance.

The output is a PROVISIONAL DRAFT, not an official N2 query set.  Query count,
category shares and distance thresholds are not locked in
``docs/reports/benchmark-methodology.md`` yet; defaults here are proposals
only.  OSM (distance HRWD) and DIMACS (distance or travel-time DCSR) never
share an artifact, and distance/travel-time queries are never mixed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import struct
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DEFAULT_SEED = 20261225
# Provisional proposal only (methodology does not lock N2 query count or shares).
DEFAULT_QUERY_COUNT = 1000
DEFAULT_SHARES = (0.25, 0.25, 0.25, 0.25)
DEFAULT_TARGETS_PER_SOURCE = 25
ARTIFACT_SCHEMA_VERSION = "n2-query-provisional-draft-1"
PROVISIONAL_STATUS = "PROVISIONAL_DRAFT_NOT_OFFICIAL"
CATEGORY_ORDER = ("short", "medium", "long", "unreachable")
REACHABLE_CATEGORIES = frozenset({"short", "medium", "long"})
INF_INT = 10**30

CSR_HEADER = struct.Struct("<4sHHQQQ")
HRAG_HEADER = struct.Struct("<4sHHQQQ")
HRWD_HEADER = struct.Struct("<4sHHQ")


@dataclass(slots=True)
class LoadedGraph:
    dataset_id: str
    dataset_key: str
    source_kind: str
    objective: str
    weight_unit: str
    node_count: int
    edge_count: int
    offsets: list[int]
    targets: list[int]
    weights: list[int | float]
    node_ids: list[int] | None
    weights_are_int: bool
    graph_sha256: str
    weights_sha256: str
    weights_path: str


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _display_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def _check_csr_arrays(
    offsets: np.ndarray,
    targets: np.ndarray,
    node_count: int,
    edge_count: int,
) -> None:
    if offsets.shape != (node_count + 1,):
        raise ValueError("CSR offsets length does not match node count + 1")
    if targets.shape != (edge_count,):
        raise ValueError("CSR target array length does not match edge count")
    if int(offsets[0]) != 0 or int(offsets[-1]) != edge_count:
        raise ValueError("invalid CSR offset endpoints")
    if edge_count and bool(np.any(offsets[1:] < offsets[:-1])):
        raise ValueError("CSR offsets are not monotonic")
    if edge_count and bool(np.any(targets >= node_count)):
        raise ValueError("CSR target index out of range")


def load_dcsr(path: Path) -> LoadedGraph:
    source = Path(path)
    with source.open("rb") as handle:
        raw_header = handle.read(CSR_HEADER.size)
        if len(raw_header) != CSR_HEADER.size:
            raise ValueError("truncated DCSR header")
        magic, version, flags, node_count, edge_count, meta_length = CSR_HEADER.unpack(
            raw_header
        )
        if magic != b"DCSR" or version != 1 or flags != 0:
            raise ValueError("unsupported DCSR header")
        metadata = json.loads(handle.read(meta_length).decode("utf-8"))
        offsets = np.frombuffer(handle.read((node_count + 1) * 8), dtype="<u8").copy()
        targets = np.frombuffer(handle.read(edge_count * 4), dtype="<u4").copy()
        weights = np.frombuffer(handle.read(edge_count * 8), dtype="<i8").copy()
    if metadata.get("schema_version") != "dimacs9-fla-csr-1":
        raise ValueError(f"unexpected DCSR schema: {metadata.get('schema_version')!r}")
    _check_csr_arrays(offsets, targets, node_count, edge_count)
    if weights.shape != (edge_count,):
        raise ValueError("DCSR weight array length does not match edge count")
    if edge_count and bool(np.any(weights < 0)):
        raise ValueError("DCSR contains negative weights")
    kind = str(metadata.get("graph_kind", ""))
    objective_map = {"distance": "distance", "travel-time": "travel_time"}
    if kind not in objective_map:
        raise ValueError(f"unsupported DIMACS graph_kind {kind!r}")
    return LoadedGraph(
        dataset_id=str(metadata.get("dataset_id", "dimacs9-usa-road-fla-benchmark")),
        dataset_key="dimacs9-fla",
        source_kind="dimacs",
        objective=objective_map[kind],
        weight_unit="unspecified_dimacs_integer_unit",
        node_count=node_count,
        edge_count=edge_count,
        offsets=offsets.tolist(),
        targets=targets.tolist(),
        weights=weights.tolist(),
        node_ids=None,
        weights_are_int=True,
        graph_sha256=sha256_file(source),
        weights_sha256=sha256_file(source),
        weights_path=_display_path(source),
    )


def load_hrag_hrwd(hrag_path: Path, hrwd_path: Path) -> LoadedGraph:
    hrag = Path(hrag_path)
    hrwd = Path(hrwd_path)
    with hrag.open("rb") as handle:
        raw_header = handle.read(HRAG_HEADER.size)
        if len(raw_header) != HRAG_HEADER.size:
            raise ValueError("truncated HRAG header")
        magic, version, flags, node_count, edge_count, meta_length = HRAG_HEADER.unpack(
            raw_header
        )
        if magic != b"HRAG" or version != 1 or flags != 0:
            raise ValueError("unsupported HRAG header")
        metadata = json.loads(handle.read(meta_length).decode("utf-8"))
        offsets_start = HRAG_HEADER.size + meta_length
        targets_start = offsets_start + (node_count + 1) * 8 + node_count * 8
        handle.seek(offsets_start)
        offsets = np.frombuffer(handle.read((node_count + 1) * 8), dtype="<u8").copy()
        node_ids = np.frombuffer(handle.read(node_count * 8), dtype="<u8").copy()
        handle.seek(targets_start)
        targets = np.frombuffer(handle.read(edge_count * 4), dtype="<u4").copy()
    expected_size = (
        HRAG_HEADER.size
        + meta_length
        + (node_count + 1) * 8
        + node_count * 8
        + edge_count * 4
        + edge_count * 8
        + edge_count
        + edge_count * 4
    )
    if hrag.stat().st_size != expected_size:
        raise ValueError("HRAG file size does not match its header")
    if metadata.get("schema_version") != "benchmark-graph-1":
        raise ValueError(f"unexpected HRAG schema: {metadata.get('schema_version')!r}")
    _check_csr_arrays(offsets, targets, node_count, edge_count)

    with hrwd.open("rb") as handle:
        raw_header = handle.read(HRWD_HEADER.size)
        if len(raw_header) != HRWD_HEADER.size:
            raise ValueError("truncated HRWD header")
        magic, version, flags, count = HRWD_HEADER.unpack(raw_header)
        if magic != b"HRWD" or version != 1 or flags != 0:
            raise ValueError("unsupported HRWD header")
        if count != edge_count:
            raise ValueError("HRWD weight count does not match HRAG edge count")
        weights = np.frombuffer(handle.read(edge_count * 8), dtype="<f8").copy()
    if weights.shape != (edge_count,):
        raise ValueError("HRWD weight array length does not match edge count")
    if edge_count and (
        bool(np.any(~np.isfinite(weights))) or bool(np.any(weights < 0))
    ):
        raise ValueError("HRWD contains non-finite or negative weights")
    return LoadedGraph(
        dataset_id=str(metadata.get("dataset_id", "osm-hanoi-citywide-benchmark")),
        dataset_key="osm-hanoi-citywide",
        source_kind="osm",
        objective="distance",
        weight_unit="metre",
        node_count=node_count,
        edge_count=edge_count,
        offsets=offsets.tolist(),
        targets=targets.tolist(),
        weights=weights.tolist(),
        node_ids=node_ids.tolist(),
        weights_are_int=False,
        graph_sha256=sha256_file(hrag),
        weights_sha256=sha256_file(hrwd),
        weights_path=_display_path(hrwd),
    )


def weak_components(
    node_count: int, offsets: Sequence[int], targets: Sequence[int]
) -> tuple[int, list[int]]:
    parent = list(range(node_count))
    size = [1] * node_count

    def find(node: int) -> int:
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    for node in range(node_count):
        root_node = find(node)
        for edge_index in range(offsets[node], offsets[node + 1]):
            root_target = find(targets[edge_index])
            if root_node == root_target:
                continue
            if size[root_node] < size[root_target]:
                root_node, root_target = root_target, root_node
            parent[root_target] = root_node
            size[root_node] += size[root_target]

    counts: dict[int, int] = {}
    for node in range(node_count):
        root = find(node)
        counts[root] = counts.get(root, 0) + 1
    return len(counts), sorted(counts.values(), reverse=True)


def strongly_connected_components(
    node_count: int, offsets: Sequence[int], targets: Sequence[int]
) -> tuple[int, list[int], list[int]]:
    """Iterative Kosaraju; returns (count, sizes desc, component id per node)."""
    visited = bytearray(node_count)
    order: list[int] = []
    for start in range(node_count):
        if visited[start]:
            continue
        visited[start] = 1
        stack = [start]
        edge_iter = [offsets[start]]
        while stack:
            node = stack[-1]
            index = edge_iter[-1]
            if index < offsets[node + 1]:
                edge_iter[-1] = index + 1
                neighbor = targets[index]
                if not visited[neighbor]:
                    visited[neighbor] = 1
                    stack.append(neighbor)
                    edge_iter.append(offsets[neighbor])
            else:
                order.append(node)
                stack.pop()
                edge_iter.pop()

    degree = [0] * node_count
    for target in targets:
        degree[target] += 1
    reverse_offsets = [0] * (node_count + 1)
    running = 0
    for node, value in enumerate(degree):
        reverse_offsets[node] = running
        running += value
    reverse_offsets[node_count] = running
    reverse_targets = [0] * len(targets)
    position = reverse_offsets[:-1].copy()
    for node in range(node_count):
        for edge_index in range(offsets[node], offsets[node + 1]):
            target = targets[edge_index]
            reverse_targets[position[target]] = node
            position[target] += 1

    component = [-1] * node_count
    sizes: list[int] = []
    for start in reversed(order):
        if component[start] != -1:
            continue
        cid = len(sizes)
        component[start] = cid
        stack = [start]
        size = 0
        while stack:
            node = stack.pop()
            size += 1
            for edge_index in range(
                reverse_offsets[node], reverse_offsets[node + 1]
            ):
                neighbor = reverse_targets[edge_index]
                if component[neighbor] == -1:
                    component[neighbor] = cid
                    stack.append(neighbor)
        sizes.append(size)

    numbered = sorted(
        ((size, cid) for cid, size in enumerate(sizes)), reverse=True
    )
    ranking = {cid: rank for rank, (_, cid) in enumerate(numbered)}
    component = [ranking[cid] for cid in component]
    return len(numbered), [size for size, _ in numbered], component


def _condensation_reachability(
    component_count: int,
    component_sizes: Sequence[int],
    offsets: Sequence[int],
    targets: Sequence[int],
    component: Sequence[int],
) -> tuple[int, int]:
    """Return exact (reachable, unreachable) ordered distinct node-pair counts."""
    successors: list[set[int]] = [set() for _ in range(component_count)]
    for node in range(len(component)):
        source_component = component[node]
        for edge_index in range(offsets[node], offsets[node + 1]):
            target_component = component[targets[edge_index]]
            if source_component != target_component:
                successors[source_component].add(target_component)

    indegree = [0] * component_count
    for edges in successors:
        for target_component in edges:
            indegree[target_component] += 1
    queue = [cid for cid in range(component_count) if indegree[cid] == 0]
    topo: list[int] = []
    head = 0
    while head < len(queue):
        cid = queue[head]
        head += 1
        topo.append(cid)
        for target_component in sorted(successors[cid]):
            indegree[target_component] -= 1
            if indegree[target_component] == 0:
                queue.append(target_component)
    if len(topo) != component_count:
        raise ValueError("condensation graph is not acyclic")

    reachable_bits = [1 << cid for cid in range(component_count)]
    for cid in reversed(topo):
        bits = reachable_bits[cid]
        for successor in successors[cid]:
            bits |= reachable_bits[successor]
        reachable_bits[cid] = bits

    reachable_pairs = 0
    for cid, bits in enumerate(reachable_bits):
        reachable_nodes = 0
        remaining = bits
        while remaining:
            low_bit = remaining & -remaining
            index = low_bit.bit_length() - 1
            reachable_nodes += component_sizes[index]
            remaining ^= low_bit
        reachable_pairs += component_sizes[cid] * (reachable_nodes - 1)
    total_pairs = sum(component_sizes) * (sum(component_sizes) - 1)
    return reachable_pairs, total_pairs - reachable_pairs


def analyze_topology(
    node_count: int, offsets: Sequence[int], targets: Sequence[int]
) -> dict[str, Any]:
    weak_count, weak_sizes = weak_components(node_count, offsets, targets)
    scc_count, scc_sizes, component = strongly_connected_components(
        node_count, offsets, targets
    )
    reachable_pairs, unreachable_pairs = _condensation_reachability(
        scc_count, scc_sizes, offsets, targets, component
    )
    total_pairs = node_count * (node_count - 1)
    return {
        "node_count": node_count,
        "edge_count": len(targets),
        "directed": True,
        "weak_component_count": weak_count,
        "largest_weak_component_sizes": weak_sizes[:10],
        "strong_component_count": scc_count,
        "largest_strong_component_sizes": scc_sizes[:10],
        "largest_scc_size": scc_sizes[0] if scc_sizes else 0,
        "largest_scc_share": (
            round(scc_sizes[0] / node_count, 9) if node_count and scc_sizes else 0.0
        ),
        "ordered_distinct_pairs": total_pairs,
        "reachable_ordered_pairs": reachable_pairs,
        "unreachable_ordered_pairs": unreachable_pairs,
        "unreachable_pair_share": (
            round(unreachable_pairs / total_pairs, 12) if total_pairs else 0.0
        ),
        "unreachable_pairs_feasible": unreachable_pairs > 0,
    }


def dijkstra(
    offsets: Sequence[int],
    targets: Sequence[int],
    weights: Sequence[int | float],
    source: int,
    *,
    weights_are_int: bool,
) -> list[int | float]:
    import heapq

    node_count = len(offsets) - 1
    infinity: int | float = INF_INT if weights_are_int else math.inf
    distances: list[int | float] = [infinity] * node_count
    distances[source] = 0
    heap: list[tuple[int | float, int]] = [(0, source)]
    heappop = heapq.heappop
    heappush = heapq.heappush
    while heap:
        distance, node = heappop(heap)
        if distance != distances[node]:
            continue
        for edge_index in range(offsets[node], offsets[node + 1]):
            neighbor = targets[edge_index]
            candidate = distance + weights[edge_index]
            if candidate < distances[neighbor]:
                distances[neighbor] = candidate
                heappush(heap, (candidate, neighbor))
    return distances


def _tag_seed(seed: int, tag: str) -> int:
    digest = hashlib.sha256(f"{seed}:{tag}".encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "little")


def _allocate_counts(total: int, shares: Sequence[float]) -> dict[str, int]:
    if len(shares) != len(CATEGORY_ORDER):
        raise ValueError("shares must have one value per category")
    if any(share < 0 or not math.isfinite(share) for share in shares):
        raise ValueError("shares must be finite and non-negative")
    if not math.isclose(sum(shares), 1.0, rel_tol=0.0, abs_tol=1e-9):
        raise ValueError("shares must sum to 1.0")
    raw = [total * share for share in shares]
    counts = [int(math.floor(value)) for value in raw]
    remainder = total - sum(counts)
    order = sorted(
        range(len(shares)),
        key=lambda index: (-(raw[index] - counts[index]), index),
    )
    for index in order[:remainder]:
        counts[index] += 1
    return {category: counts[i] for i, category in enumerate(CATEGORY_ORDER)}


def _sample_sources(node_count: int, count: int, seed: int) -> list[int]:
    if count < 1:
        raise ValueError("source count must be positive")
    if count >= node_count:
        return list(range(node_count))
    rng = random.Random(_tag_seed(seed, "sources"))
    selected: set[int] = set()
    while len(selected) < count:
        selected.add(rng.randrange(node_count))
    return sorted(selected)


def _derive_bands(
    graph: LoadedGraph,
    sources: Sequence[int],
    seed: int,
    calibration_sources: int,
) -> tuple[int | float, int | float, dict[str, Any]]:
    rng = random.Random(_tag_seed(seed, "band-calibration"))
    samples: list[int | float] = []
    for source in sources[: min(calibration_sources, len(sources))]:
        distances = dijkstra(
            graph.offsets,
            graph.targets,
            graph.weights,
            source,
            weights_are_int=graph.weights_are_int,
        )
        probe_count = min(graph.node_count, 2000)
        probe_indices: set[int] = set()
        while len(probe_indices) < probe_count:
            probe_indices.add(rng.randrange(graph.node_count))
        for target in probe_indices:
            if target == source:
                continue
            value = distances[target]
            if graph.weights_are_int:
                if value != INF_INT:
                    samples.append(value)
            elif math.isfinite(float(value)):
                samples.append(value)
    if len(samples) < 3:
        raise ValueError("not enough reachable samples to derive distance bands")
    samples.sort()
    short_max = samples[len(samples) // 3]
    medium_max = samples[(2 * len(samples)) // 3]
    if short_max >= medium_max:
        raise ValueError(
            "cannot derive three distinct bands from cost tertiles; "
            "provide --short-max/--medium-max explicitly"
        )
    metadata = {
        "method": "provisional_tertiles_of_sampled_reachable_shortest_path_costs",
        "sampled_reachable_costs": len(samples),
        "short_max": short_max,
        "medium_max": medium_max,
        "classification_rule": "short <= short_max < medium <= medium_max < long",
    }
    return short_max, medium_max, metadata


def generate_queries(
    graph: LoadedGraph,
    *,
    query_count: int = DEFAULT_QUERY_COUNT,
    seed: int = DEFAULT_SEED,
    shares: Sequence[float] = DEFAULT_SHARES,
    targets_per_source: int = DEFAULT_TARGETS_PER_SOURCE,
    short_max: int | float | None = None,
    medium_max: int | float | None = None,
    calibration_sources: int = 8,
    dataset_key: str | None = None,
) -> dict[str, Any]:
    if query_count < 1:
        raise ValueError("query_count must be positive")
    if targets_per_source < 1:
        raise ValueError("targets_per_source must be positive")
    if (short_max is None) != (medium_max is None):
        raise ValueError("short_max and medium_max must be provided together")

    topology = analyze_topology(graph.node_count, graph.offsets, graph.targets)
    requested_counts = _allocate_counts(query_count, shares)
    if requested_counts["unreachable"] > 0 and not topology["unreachable_pairs_feasible"]:
        raise ValueError(
            "graph has no unreachable ordered pairs (single SCC); refusing to "
            "fabricate unreachable queries. Confirm handling with the methodology "
            "owner and set unreachable share to 0 explicitly."
        )

    source_count = max(1, math.ceil(query_count / targets_per_source))
    source_count = min(source_count, graph.node_count)
    sources = _sample_sources(graph.node_count, source_count, seed)

    if short_max is None or medium_max is None:
        short_max, medium_max, band_meta = _derive_bands(
            graph, sources, seed, calibration_sources
        )
    else:
        if short_max < 0 or medium_max <= short_max:
            raise ValueError("distance bands require 0 <= short_max < medium_max")
        band_meta = {
            "method": "explicit_provisional_thresholds",
            "short_max": short_max,
            "medium_max": medium_max,
            "classification_rule": "short <= short_max < medium <= medium_max < long",
        }

    pool_limit = max(8, min(128, math.ceil(query_count / source_count) * 4))
    candidates: dict[str, list[tuple[int, int, int | float | None]]] = {
        category: [] for category in CATEGORY_ORDER
    }
    for source in sources:
        distances = dijkstra(
            graph.offsets,
            graph.targets,
            graph.weights,
            source,
            weights_are_int=graph.weights_are_int,
        )
        buckets: dict[str, list[tuple[int, int | float]]] = {
            category: [] for category in CATEGORY_ORDER
        }
        for target in range(graph.node_count):
            if target == source:
                continue
            value = distances[target]
            if graph.weights_are_int:
                unreachable = value == INF_INT
            else:
                unreachable = not math.isfinite(float(value))
            if unreachable:
                buckets["unreachable"].append((target, 0))
                continue
            numeric = value if graph.weights_are_int else float(value)
            if numeric <= short_max:
                category = "short"
            elif numeric <= medium_max:
                category = "medium"
            else:
                category = "long"
            buckets[category].append((target, numeric))
        rng = random.Random(_tag_seed(seed, f"source-pool:{source}"))
        for category in CATEGORY_ORDER:
            bucket = buckets[category]
            if not bucket or requested_counts[category] == 0:
                continue
            sample_size = min(pool_limit, len(bucket))
            if category == "unreachable":
                chosen = rng.sample(bucket, sample_size)
                for target, _ in chosen:
                    candidates[category].append((source, target, None))
            else:
                chosen_costs = rng.sample(bucket, sample_size)
                for target, cost in chosen_costs:
                    cost_value: int | float
                    if graph.weights_are_int:
                        cost_value = int(cost)
                    else:
                        cost_value = round(float(cost), 6)
                    candidates[category].append((source, target, cost_value))

    selected_by_category: dict[str, list[tuple[int, int, int | float | None]]] = {}
    for category in CATEGORY_ORDER:
        quota = requested_counts[category]
        pool = candidates[category]
        if quota == 0:
            selected_by_category[category] = []
            continue
        if len(pool) < quota:
            raise ValueError(
                f"category {category!r}: only {len(pool)} candidate pairs "
                f"available, {quota} requested"
            )
        rng = random.Random(_tag_seed(seed, f"select:{category}"))
        rng.shuffle(pool)
        selected_by_category[category] = pool[:quota]

    rows: list[tuple[int, int, str, bool, int | float | None]] = []
    for category in CATEGORY_ORDER:
        for q_source, q_target, q_cost in selected_by_category[category]:
            rows.append(
                (q_source, q_target, category, category != "unreachable", q_cost)
            )
    rows.sort(key=lambda row: (row[0], row[1]))
    ids = [row[0] * graph.node_count + row[1] for row in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate (source, target) pair generated")

    dataset_key = dataset_key or graph.dataset_key
    cost_unit = (
        graph.weight_unit
        if graph.objective == "distance"
        else "dimacs_travel_time_integer_unit"
    )
    queries: list[dict[str, Any]] = []
    for index, row in enumerate(rows):
        r_source, r_target, r_category, r_reachable, r_cost = row
        record: dict[str, Any] = {
            "id": f"n2-provisional-{dataset_key}-{graph.objective}-{index:04d}",
            "source": r_source,
            "target": r_target,
            "source_node_id": (
                graph.node_ids[r_source]
                if graph.node_ids is not None
                else r_source + 1
            ),
            "target_node_id": (
                graph.node_ids[r_target]
                if graph.node_ids is not None
                else r_target + 1
            ),
            "category": r_category,
            "reachable": r_reachable,
            "reference_cost": r_cost,
            "cost_unit": cost_unit,
        }
        queries.append(record)

    category_counts = {
        category: sum(1 for query in queries if query["category"] == category)
        for category in CATEGORY_ORDER
    }
    limitations: list[str] = [
        "PROVISIONAL DRAFT ONLY: query count, category shares, and distance "
        "thresholds are not locked in docs/reports/benchmark-methodology.md.",
        "Source/target are 0-based CSR node indices; node IDs are also recorded "
        "for traceability (OSM node ID or DIMACS node ID = CSR index + 1).",
        "Reachable pairs are classified by actual single-source Dijkstra cost, "
        "not hop count; unreachable pairs were proven unreachable by full SSSP.",
    ]
    if not topology["unreachable_pairs_feasible"]:
        limitations.append(
            "Graph is a single strongly connected component: zero unreachable "
            "ordered pairs exist, so no unreachable queries were fabricated; "
            "methodology must decide how DIMACS handles the unreachable stratum."
        )
    payload: dict[str, Any] = {
        "artifact_schema_version": ARTIFACT_SCHEMA_VERSION,
        "status": PROVISIONAL_STATUS,
        "protocol_locked": False,
        "provisional_notice": (
            "Provisional draft artifact generated for N2 query-set readiness. "
            "Not an official N2 query set and not a benchmark result."
        ),
        "dataset": {
            "dataset_id": graph.dataset_id,
            "dataset_key": dataset_key,
            "source_kind": graph.source_kind,
            "objective": graph.objective,
            "weight_unit": graph.weight_unit,
            "directed": True,
            "node_count": graph.node_count,
            "edge_count": graph.edge_count,
            "index_semantics": (
                "source/target are 0-based CSR indices; source_node_id/"
                "target_node_id are original dataset node IDs"
            ),
            "graph_sha256": graph.graph_sha256,
            "weights_sha256": graph.weights_sha256,
            "weights_path": graph.weights_path,
        },
        "seed": seed,
        "query_count": len(queries),
        "requested_category_counts": requested_counts,
        "category_counts": category_counts,
        "reachability_counts": {
            "reachable": sum(
                1 for query in queries if query["category"] in REACHABLE_CATEGORIES
            ),
            "unreachable": category_counts["unreachable"],
        },
        "distance_bands": band_meta,
        "topology": topology,
        "sampling": {
            "sources": sources,
            "source_count": len(sources),
            "targets_per_source": targets_per_source,
            "pool_limit_per_source_category": pool_limit,
        },
        "limitations": limitations,
        "queries": queries,
    }
    validate_payload(payload)
    return payload


def validate_payload(payload: dict[str, Any]) -> None:
    if payload.get("artifact_schema_version") != ARTIFACT_SCHEMA_VERSION:
        raise ValueError("unexpected artifact schema version")
    if payload.get("status") != PROVISIONAL_STATUS or payload.get("protocol_locked") is not False:
        raise ValueError("payload must be marked provisional and unlocked")
    queries = payload.get("queries")
    if not isinstance(queries, list) or not queries:
        raise ValueError("payload has no queries")
    if payload.get("query_count") != len(queries):
        raise ValueError("query_count does not match queries length")
    dataset = payload.get("dataset", {})
    node_count = dataset.get("node_count")
    if not isinstance(node_count, int) or node_count < 2:
        raise ValueError("invalid node_count in dataset metadata")
    bands = payload.get("distance_bands", {})
    short_max = bands.get("short_max")
    medium_max = bands.get("medium_max")
    if not isinstance(short_max, (int, float)) or not isinstance(
        medium_max, (int, float)
    ):
        raise ValueError("distance bands are missing")
    if not short_max < medium_max:
        raise ValueError("distance bands must satisfy short_max < medium_max")

    required_fields = {
        "id",
        "source",
        "target",
        "source_node_id",
        "target_node_id",
        "category",
        "reachable",
        "reference_cost",
        "cost_unit",
    }
    ids: set[str] = set()
    pairs: set[tuple[int, int]] = set()
    previous_id = ""
    category_counts = {category: 0 for category in CATEGORY_ORDER}
    for query in queries:
        if not required_fields.issubset(query):
            missing = sorted(required_fields - set(query))
            raise ValueError(f"query is missing required fields: {missing}")
        query_id = query["id"]
        if not isinstance(query_id, str) or query_id in ids or query_id < previous_id:
            raise ValueError("query ids must be unique and sorted")
        ids.add(query_id)
        previous_id = query_id
        source = query["source"]
        target = query["target"]
        if (
            not isinstance(source, int)
            or isinstance(source, bool)
            or not isinstance(target, int)
            or isinstance(target, bool)
        ):
            raise ValueError("source/target must be integer CSR indices")
        if not (0 <= source < node_count and 0 <= target < node_count):
            raise ValueError("source/target outside graph node range")
        if source == target:
            raise ValueError("self-pair query is not allowed")
        pair = (source, target)
        if pair in pairs:
            raise ValueError("duplicate source-target pair")
        pairs.add(pair)
        category = query["category"]
        if category not in CATEGORY_ORDER:
            raise ValueError(f"unknown query category {category!r}")
        category_counts[category] += 1
        reachable = query["reachable"]
        if reachable is not (category in REACHABLE_CATEGORIES):
            raise ValueError("reachable flag disagrees with category")
        cost = query["reference_cost"]
        if reachable:
            if isinstance(cost, bool) or not isinstance(cost, (int, float)):
                raise ValueError("reachable query must have numeric reference_cost")
            if not math.isfinite(float(cost)) or cost < 0:
                raise ValueError("reference_cost must be finite and non-negative")
            if category == "short" and not cost <= short_max:
                raise ValueError("short query cost exceeds short_max")
            if category == "medium" and not (short_max < cost <= medium_max):
                raise ValueError("medium query cost outside medium band")
            if category == "long" and not cost > medium_max:
                raise ValueError("long query cost does not exceed medium_max")
        elif cost is not None:
            raise ValueError("unreachable query must have null reference_cost")

    if payload.get("category_counts") != category_counts:
        raise ValueError("category_counts does not match queries")
    expected_reachable = (
        category_counts["short"] + category_counts["medium"] + category_counts["long"]
    )
    if payload.get("reachability_counts") != {
        "reachable": expected_reachable,
        "unreachable": category_counts["unreachable"],
    }:
        raise ValueError("reachability_counts does not match queries")


def _format_json(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def _parse_shares(text: str) -> tuple[float, ...]:
    parts = [part.strip() for part in text.split(",")]
    if len(parts) != 4:
        raise argparse.ArgumentTypeError("shares must be four comma-separated numbers")
    shares = tuple(float(part) for part in parts)
    if any(value < 0 for value in shares) or not math.isclose(
        sum(shares), 1.0, rel_tol=0.0, abs_tol=1e-9
    ):
        raise argparse.ArgumentTypeError("shares must be non-negative and sum to 1.0")
    return shares


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", choices=["osm", "dimacs"], required=True)
    parser.add_argument("--hrag", type=Path, help="OSM HRAG graph path")
    parser.add_argument("--hrwd", type=Path, help="OSM HRWD distance weights path")
    parser.add_argument("--dcsr", type=Path, help="DIMACS DCSR graph+weights path")
    parser.add_argument(
        "--objective",
        choices=["distance", "travel_time"],
        help="Required objective check; must match the graph metadata",
    )
    parser.add_argument("--output", type=Path, help="Output JSON path")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--queries", type=int, default=DEFAULT_QUERY_COUNT)
    parser.add_argument(
        "--shares",
        type=_parse_shares,
        default=DEFAULT_SHARES,
        help="short,medium,long,unreachable shares summing to 1 (provisional)",
    )
    parser.add_argument(
        "--targets-per-source", type=int, default=DEFAULT_TARGETS_PER_SOURCE
    )
    parser.add_argument("--short-max", type=float)
    parser.add_argument("--medium-max", type=float)
    parser.add_argument("--dataset-key")
    parser.add_argument("--analyze-only", action="store_true")
    args = parser.parse_args(argv)

    if args.dataset == "osm":
        if args.hrag is None or args.hrwd is None:
            parser.error("--dataset osm requires --hrag and --hrwd")
        graph = load_hrag_hrwd(args.hrag, args.hrwd)
    else:
        if args.dcsr is None:
            parser.error("--dataset dimacs requires --dcsr")
        graph = load_dcsr(args.dcsr)
    if args.objective is not None and args.objective != graph.objective:
        raise ValueError(
            f"objective mismatch: requested {args.objective!r}, graph metadata "
            f"declares {graph.objective!r}; refuse to mix objective semantics"
        )

    if args.analyze_only:
        topology = analyze_topology(graph.node_count, graph.offsets, graph.targets)
        print(_format_json({"dataset": graph.dataset_id, "objective": graph.objective, "topology": topology}), end="")
        return 0

    if args.output is None:
        parser.error("--output is required unless --analyze-only is set")
    payload = generate_queries(
        graph,
        query_count=args.queries,
        seed=args.seed,
        shares=args.shares,
        targets_per_source=args.targets_per_source,
        short_max=args.short_max,
        medium_max=args.medium_max,
        dataset_key=args.dataset_key,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(_format_json(payload), encoding="utf-8", newline="\n")
    print(
        f"Wrote provisional N2 query draft: {_display_path(args.output)} "
        f"({payload['query_count']} queries, counts={payload['category_counts']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
