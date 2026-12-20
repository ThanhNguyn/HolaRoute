"""Package mode profile graphs as F1 adjacency + weights sidecar + manifest."""

from __future__ import annotations

import hashlib
import json
import math
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from engine.formats.adjacency import (
    AdjacencyGraph,
    DirectedEdge,
    read_adjacency,
    write_adjacency,
)
from engine.graph.access.policy import MODES
from engine.graph.model import GRAPH_SCHEMA_VERSION, Edge, Graph
from engine.graph.weights.model import (
    OBJECTIVES,
    SPEED_PROFILES,
    EdgeWeights,
    compute_edge_weights,
    default_time_profile,
    fifo_limit_report,
)

PACKAGE_SCHEMA_VERSION = "phase3-graph-package-1"
ACCESS_POLICY_VERSION = "access-policy-v1"
WEIGHTS_MAGIC = b"HRWG"
WEIGHTS_VERSION = 1
WEIGHTS_HEADER = struct.Struct("<4sHHI")
WEIGHTS_ENTRY = struct.Struct("<dd")


@dataclass(slots=True)
class ProfileData:
    mode: str
    graph: AdjacencyGraph
    weights: tuple[tuple[float, float], ...]


@dataclass(slots=True)
class LoadedPackage:
    manifest: dict[str, Any]
    candidate: AdjacencyGraph
    profiles: dict[str, ProfileData]


def package_graph(
    graph: Graph,
    output_dir: str | Path,
    *,
    dataset_slug: str,
    dropped_ways: Sequence[tuple[str, str]] = (),
    source_meta: Mapping[str, Any] | None = None,
    way_tags: Mapping[int, Mapping[str, str]] | None = None,
) -> dict[str, Any]:
    """Write candidate F1 graph, three mode profiles, weights sidecars and manifest."""
    graph.validate()
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    tags_by_way = way_tags or {}
    artifacts: list[dict[str, Any]] = []

    candidate_nodes = sorted(_node_int(node.source_ref) for node in graph.nodes.values())
    candidate_edges = sorted(
        (_directed_edge(edge) for edge in graph.edges.values()),
        key=_edge_sort_key,
    )
    candidate_path = destination / f"{dataset_slug}-candidate.hrag"
    candidate_meta = _metadata(graph, role="candidate")
    write_adjacency(candidate_path, candidate_nodes, candidate_edges, candidate_meta)
    candidate_loaded = read_adjacency(candidate_path)
    artifacts.append(
        {
            "kind": "candidate",
            "path": candidate_path.name,
            "sha256": _sha256(candidate_path),
            "bytes": candidate_path.stat().st_size,
            "nodes": len(candidate_loaded.node_ids),
            "edges": len(candidate_loaded.edges),
            "routable": False,
        }
    )

    modes: dict[str, Any] = {}
    for mode in MODES:
        allowed = sorted(
            (
                (edge, _directed_edge(edge))
                for edge in graph.edges.values()
                if edge.access[mode].state == "allowed"
            ),
            key=lambda item: _edge_sort_key(item[1]),
        )
        node_ids: set[int] = set()
        weighted_edges: list[tuple[DirectedEdge, EdgeWeights]] = []
        for edge, directed in allowed:
            node_ids.add(directed.from_node)
            node_ids.add(directed.to_node)
            way = tags_by_way.get(directed.way_id, {})
            weights = compute_edge_weights(
                edge.id, edge.length_m, mode, maxspeed_tag=way.get("maxspeed")
            )
            weighted_edges.append((directed, weights))
        weighted_edges.sort(key=lambda item: _edge_sort_key(item[0]))

        profile_path = destination / f"{dataset_slug}-{mode}.hrag"
        weights_path = destination / f"{dataset_slug}-{mode}.hrw"
        profile_meta = _metadata(graph, role="profile", mode=mode)
        write_adjacency(
            profile_path,
            sorted(node_ids),
            [directed for directed, _ in weighted_edges],
            profile_meta,
        )
        write_weights(
            weights_path,
            [(weights.length_weight, weights.time_weight) for _, weights in weighted_edges],
        )
        profile_loaded = read_adjacency(profile_path)
        loaded_weights = read_weights(weights_path)
        if len(profile_loaded.edges) != len(loaded_weights):
            raise ValueError("weights sidecar edge count does not match adjacency")
        artifacts.append(
            {
                "kind": "profile",
                "mode": mode,
                "objective": list(OBJECTIVES),
                "path": profile_path.name,
                "sha256": _sha256(profile_path),
                "bytes": profile_path.stat().st_size,
                "nodes": len(profile_loaded.node_ids),
                "edges": len(profile_loaded.edges),
                "weights_path": weights_path.name,
                "weights_sha256": _sha256(weights_path),
                "weights_bytes": weights_path.stat().st_size,
                "routable": bool(weighted_edges),
            }
        )

        states: dict[str, int] = {}
        reasons: dict[str, int] = {}
        for edge in graph.edges.values():
            decision = edge.access[mode]
            states[decision.state] = states.get(decision.state, 0) + 1
            if decision.reason_codes:
                reasons[decision.reason_codes[0]] = reasons.get(decision.reason_codes[0], 0) + 1
        all_lengths = [edge.length_m for edge in graph.edges.values()]
        time_profile = default_time_profile(mode)
        modes[mode] = {
            "profile_status": "routable" if weighted_edges else "no_allowed_edges",
            "allowed_edges": len(weighted_edges),
            "states": dict(sorted(states.items())),
            "reasons": dict(sorted(reasons.items())),
            "fifo": fifo_limit_report(time_profile, all_lengths),
            "speed_profile": {
                "profile_version": SPEED_PROFILES[mode].profile_version,
                "base_speed_kmh": SPEED_PROFILES[mode].base_speed_kmh,
                "source": SPEED_PROFILES[mode].source,
            },
            "time_profile": {
                "profile_id": time_profile.profile_id,
                "breakpoints": [
                    {"departure_sec": seconds, "travel_time_factor": factor}
                    for seconds, factor in time_profile.breakpoints
                ],
                "source": time_profile.source,
            },
        }

    manifest: dict[str, Any] = {
        "package_schema_version": PACKAGE_SCHEMA_VERSION,
        "graph_schema_version": GRAPH_SCHEMA_VERSION,
        "access_policy_version": ACCESS_POLICY_VERSION,
        "dataset_id": graph.dataset_id,
        "snapshot_id": graph.snapshot_id,
        "crs": graph.crs,
        "source": dict(source_meta or {}),
        "counts": {
            "nodes": len(graph.nodes),
            "directed_edges": len(graph.edges),
            "pois": len(graph.pois),
            "virtual_snap_nodes": len(graph.virtual_snap_nodes),
        },
        "dropped_source_ways": [
            {"source_ref": ref, "reason": reason} for ref, reason in dropped_ways
        ],
        "artifacts": artifacts,
        "modes": modes,
    }
    manifest_path = destination / "manifest.json"
    with manifest_path.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    return manifest


def load_package(output_dir: str | Path) -> LoadedPackage:
    """Reload a package, verifying artifact checksums, sizes and weights sidecars."""
    root = Path(output_dir)
    manifest_path = root / "manifest.json"
    with manifest_path.open(encoding="utf-8") as handle:
        manifest = json.load(handle)
    if manifest.get("package_schema_version") != PACKAGE_SCHEMA_VERSION:
        raise ValueError("unsupported package schema version")
    candidate: AdjacencyGraph | None = None
    profiles: dict[str, ProfileData] = {}
    for artifact in manifest.get("artifacts", []):
        path = root / artifact["path"]
        if not path.is_file():
            raise ValueError(f"missing artifact {artifact['path']}")
        if path.stat().st_size != artifact["bytes"]:
            raise ValueError(f"artifact size mismatch for {artifact['path']}")
        if _sha256(path) != artifact["sha256"]:
            raise ValueError(f"artifact checksum mismatch for {artifact['path']}")
        graph = read_adjacency(path)
        if len(graph.node_ids) != artifact["nodes"] or len(graph.edges) != artifact["edges"]:
            raise ValueError(f"artifact counts mismatch for {artifact['path']}")
        if artifact["kind"] == "candidate":
            candidate = graph
        elif artifact["kind"] == "profile":
            weights_path = root / artifact["weights_path"]
            if not weights_path.is_file():
                raise ValueError(f"missing weights artifact {artifact['weights_path']}")
            if weights_path.stat().st_size != artifact["weights_bytes"]:
                raise ValueError(f"weights size mismatch for {artifact['weights_path']}")
            if _sha256(weights_path) != artifact["weights_sha256"]:
                raise ValueError(f"weights checksum mismatch for {artifact['weights_path']}")
            weights = read_weights(weights_path)
            if len(weights) != len(graph.edges):
                raise ValueError(f"weights count mismatch for {artifact['mode']}")
            profiles[artifact["mode"]] = ProfileData(artifact["mode"], graph, weights)
    if candidate is None:
        raise ValueError("package has no candidate graph")
    return LoadedPackage(manifest=manifest, candidate=candidate, profiles=profiles)


def verify_reload(
    graph: Graph,
    loaded: LoadedPackage,
    *,
    way_tags: Mapping[int, Mapping[str, str]] | None = None,
) -> None:
    """Compare reloaded package against the in-memory canonical graph."""
    expected_nodes = sorted(_node_int(node.source_ref) for node in graph.nodes.values())
    if list(loaded.candidate.node_ids) != expected_nodes:
        raise ValueError("candidate node IDs differ after reload")
    expected_candidate = sorted(
        (_directed_edge(edge) for edge in graph.edges.values()), key=_edge_sort_key
    )
    if list(loaded.candidate.edges) != expected_candidate:
        raise ValueError("candidate edges differ after reload")
    tags_by_way = way_tags or {}
    for mode in MODES:
        profile = loaded.profiles.get(mode)
        if profile is None:
            raise ValueError(f"missing reloaded profile {mode}")
        allowed = sorted(
            (
                (edge, _directed_edge(edge))
                for edge in graph.edges.values()
                if edge.access[mode].state == "allowed"
            ),
            key=lambda item: _edge_sort_key(item[1]),
        )
        expected_edges = [directed for _, directed in allowed]
        if list(profile.graph.edges) != expected_edges:
            raise ValueError(f"{mode} profile edges differ after reload")
        expected_weights = []
        for edge, directed in allowed:
            way = tags_by_way.get(directed.way_id, {})
            weights = compute_edge_weights(
                edge.id, edge.length_m, mode, maxspeed_tag=way.get("maxspeed")
            )
            expected_weights.append((weights.length_weight, weights.time_weight))
        if list(profile.weights) != expected_weights:
            raise ValueError(f"{mode} profile weights differ after reload")


def write_weights(path: str | Path, entries: Iterable[tuple[float, float]]) -> None:
    values = list(entries)
    for length_weight, time_weight in values:
        if not _finite_non_negative(length_weight) or not _finite_non_negative(time_weight):
            raise ValueError("weights must be finite and non-negative")
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("wb") as handle:
        handle.write(WEIGHTS_HEADER.pack(WEIGHTS_MAGIC, WEIGHTS_VERSION, 0, len(values)))
        for length_weight, time_weight in values:
            handle.write(WEIGHTS_ENTRY.pack(length_weight, time_weight))


def read_weights(path: str | Path) -> tuple[tuple[float, float], ...]:
    source = Path(path)
    with source.open("rb") as handle:
        header = handle.read(WEIGHTS_HEADER.size)
        if len(header) != WEIGHTS_HEADER.size:
            raise ValueError("truncated weights header")
        magic, version, flags, count = WEIGHTS_HEADER.unpack(header)
        if magic != WEIGHTS_MAGIC:
            raise ValueError("bad weights magic")
        if version != WEIGHTS_VERSION or flags != 0:
            raise ValueError("unsupported weights header")
        expected = WEIGHTS_HEADER.size + count * WEIGHTS_ENTRY.size
        if source.stat().st_size != expected:
            raise ValueError("weights file size does not match header")
        entries: list[tuple[float, float]] = []
        for _ in range(count):
            raw = handle.read(WEIGHTS_ENTRY.size)
            length_weight, time_weight = WEIGHTS_ENTRY.unpack(raw)
            if not _finite_non_negative(length_weight) or not _finite_non_negative(time_weight):
                raise ValueError("weights file contains NaN, infinity or negative value")
            entries.append((length_weight, time_weight))
    return tuple(entries)


def _metadata(graph: Graph, *, role: str, mode: str | None = None) -> dict[str, Any]:
    metadata: dict[str, Any] = {
        "dataset_id": graph.dataset_id,
        "snapshot_id": graph.snapshot_id,
        "schema_version": graph.schema_version,
        "crs": graph.crs,
        "role": role,
        "access_policy_version": ACCESS_POLICY_VERSION,
    }
    if mode is not None:
        metadata["mode"] = mode
    return metadata


def _directed_edge(edge: Edge) -> DirectedEdge:
    if len(edge.source_way_ids) != 1:
        raise ValueError(f"edge {edge.id}: F1 packaging expects exactly one source way")
    return DirectedEdge(
        from_node=_node_int(edge.from_node),
        to_node=_node_int(edge.to_node),
        way_id=_way_int(edge.source_way_ids[0]),
        direction=edge.direction,
        segment=edge.segment,
    )


def _node_int(source_ref: str) -> int:
    prefix, sep, suffix = source_ref.partition(":node/")
    if not sep or prefix != "osm" or not suffix.isdigit():
        raise ValueError(f"F1 packaging only supports OSM node refs, got {source_ref!r}")
    value = int(suffix)
    if value <= 0:
        raise ValueError(f"invalid OSM node ID in {source_ref!r}")
    return value


def _way_int(source_ref: str) -> int:
    prefix, sep, suffix = source_ref.partition(":way/")
    if not sep or prefix != "osm" or not suffix.isdigit():
        raise ValueError(f"F1 packaging only supports OSM way refs, got {source_ref!r}")
    value = int(suffix)
    if value <= 0:
        raise ValueError(f"invalid OSM way ID in {source_ref!r}")
    return value


def _edge_sort_key(edge: DirectedEdge) -> tuple[int, int, int, int, int]:
    return (edge.from_node, edge.to_node, edge.way_id, edge.direction, edge.segment)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _finite_non_negative(value: float) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and value >= 0
    )
