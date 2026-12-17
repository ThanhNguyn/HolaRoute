"""Node/edge model and invariants for the canonical directed road graph.

Design notes live in ``docs/architecture/graph-model.md``. Summary:

- A graph node is an intersection, endpoint, access point or connector. POIs and
  virtual snap points are separate collections and never routing nodes.
- Every source way segment produces two independent directed edges (``+1`` along
  the source way node order, ``-1`` against it). One-way restrictions live in the
  per-mode access decisions, not in a hidden edge attribute.
- Distances are measured in ``EPSG:32648`` (UTM 48N) and rounded to millimetres.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any, Mapping

from engine.graph.access.policy import AccessDecision, MODES

GRAPH_SCHEMA_VERSION = "phase3-graph-1"
ANALYSIS_CRS = "EPSG:32648"
NODE_KINDS = ("intersection", "endpoint", "access_point", "connector")
DIRECTIONS = (1, -1)
DEFAULT_SNAP_TOLERANCE_M = 0.5
DEFAULT_LENGTH_TOLERANCE_M = 1.0
EARTH_RADIUS_M = 6_371_000.0


class GraphInvariantError(ValueError):
    """Raised when a graph violates a Phase 3 model invariant."""


@dataclass(frozen=True, slots=True)
class Node:
    id: str
    lon: float
    lat: float
    kind: str
    layer: int
    source_ref: str
    evidence_status: str
    snappable: bool = True


@dataclass(frozen=True, slots=True)
class POI:
    """Point of interest kept outside the routing node set."""

    id: str
    lon: float
    lat: float
    name: str
    source_ref: str
    evidence_status: str


@dataclass(frozen=True, slots=True)
class VirtualSnapNode:
    """Snap candidate on an edge or node; never part of ``Graph.nodes``."""

    id: str
    lon: float
    lat: float
    target_id: str
    source_ref: str
    evidence_status: str


@dataclass(frozen=True, slots=True)
class Edge:
    id: str
    from_node: str
    to_node: str
    geometry: tuple[tuple[float, float], ...]
    source_way_ids: tuple[str, ...]
    direction: int
    layer: int
    length_m: float
    access: Mapping[str, AccessDecision]
    segment: int = 0
    evidence_status: str = "unknown"
    source_ref: str = ""

    def direction_label(self) -> str:
        return "forward" if self.direction == 1 else "backward"


@dataclass(slots=True)
class Graph:
    dataset_id: str
    snapshot_id: str
    crs: str = "EPSG:4326"
    nodes: dict[str, Node] = field(default_factory=dict)
    edges: dict[str, Edge] = field(default_factory=dict)
    pois: dict[str, POI] = field(default_factory=dict)
    virtual_snap_nodes: dict[str, VirtualSnapNode] = field(default_factory=dict)
    schema_version: str = GRAPH_SCHEMA_VERSION

    def validate(
        self,
        *,
        snap_tolerance_m: float = DEFAULT_SNAP_TOLERANCE_M,
        length_tolerance_m: float = DEFAULT_LENGTH_TOLERANCE_M,
    ) -> None:
        validate_graph(
            self, snap_tolerance_m=snap_tolerance_m, length_tolerance_m=length_tolerance_m
        )


@lru_cache(maxsize=1)
def _transformer() -> Any:
    from pyproj import Transformer

    return Transformer.from_crs("EPSG:4326", ANALYSIS_CRS, always_xy=True)


def utm_length_m(geometry: tuple[tuple[float, float], ...] | list[tuple[float, float]]) -> float:
    """Length in metres on EPSG:32648, rounded to millimetres."""
    transformer = _transformer()
    projected = [transformer.transform(lon, lat) for lon, lat in geometry]
    return round(
        sum(math.hypot(x2 - x1, y2 - y1) for (x1, y1), (x2, y2) in zip(projected, projected[1:])),
        3,
    )


def haversine_m(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    """Great-circle distance in metres (used for snap tolerance checks)."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = phi2 - phi1
    d_lon = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lon / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(min(1.0, math.sqrt(a)))


def validate_graph(
    graph: Graph,
    *,
    snap_tolerance_m: float = DEFAULT_SNAP_TOLERANCE_M,
    length_tolerance_m: float = DEFAULT_LENGTH_TOLERANCE_M,
) -> None:
    """Check every Phase 3 graph invariant; raise GraphInvariantError on failure."""
    if not graph.dataset_id.strip() or not graph.snapshot_id.strip():
        raise GraphInvariantError("dataset_id and snapshot_id must be non-empty")
    if graph.schema_version != GRAPH_SCHEMA_VERSION:
        raise GraphInvariantError(
            f"unsupported graph schema version {graph.schema_version!r}; expected {GRAPH_SCHEMA_VERSION!r}"
        )
    if graph.crs != "EPSG:4326":
        raise GraphInvariantError(f"graph CRS must be EPSG:4326, got {graph.crs!r}")

    for node_id, node in graph.nodes.items():
        _check_id(node_id, "node")
        if node.id != node_id:
            raise GraphInvariantError(f"node key {node_id!r} does not match node.id {node.id!r}")
        _check_lon_lat(node.lon, node.lat, f"node {node_id}")
        if node.kind not in NODE_KINDS:
            raise GraphInvariantError(f"node {node_id}: invalid kind {node.kind!r}")
        if not isinstance(node.layer, int) or isinstance(node.layer, bool):
            raise GraphInvariantError(f"node {node_id}: layer must be an integer")
        _check_source_ref(node.source_ref, f"node {node_id}")
        if not isinstance(node.evidence_status, str) or not node.evidence_status.strip():
            raise GraphInvariantError(f"node {node_id}: evidence_status is required")
        if not isinstance(node.snappable, bool):
            raise GraphInvariantError(f"node {node_id}: snappable must be bool")

    for poi_id, poi in graph.pois.items():
        _check_id(poi_id, "poi")
        if poi.id != poi_id:
            raise GraphInvariantError(f"POI key {poi_id!r} does not match id {poi.id!r}")
        _check_lon_lat(poi.lon, poi.lat, f"poi {poi_id}")
        _check_source_ref(poi.source_ref, f"poi {poi_id}")
        if poi_id in graph.nodes:
            raise GraphInvariantError(f"POI {poi_id} must not be a graph node")

    for snap_id, snap in graph.virtual_snap_nodes.items():
        _check_id(snap_id, "virtual snap node")
        if snap.id != snap_id:
            raise GraphInvariantError(f"snap key {snap_id!r} does not match id {snap.id!r}")
        _check_lon_lat(snap.lon, snap.lat, f"virtual snap {snap_id}")
        _check_source_ref(snap.source_ref, f"virtual snap {snap_id}")
        if snap_id in graph.nodes or snap_id in graph.pois:
            raise GraphInvariantError(f"virtual snap {snap_id} must not collide with node/POI")
        if snap.target_id not in graph.nodes and snap.target_id not in graph.edges:
            raise GraphInvariantError(f"virtual snap {snap_id}: unknown target {snap.target_id!r}")

    for edge_id, edge in graph.edges.items():
        _check_id(edge_id, "edge")
        if edge.id != edge_id:
            raise GraphInvariantError(f"edge key {edge_id!r} does not match edge.id {edge.id!r}")
        _validate_edge(graph, edge, snap_tolerance_m, length_tolerance_m)


def _validate_edge(
    graph: Graph, edge: Edge, snap_tolerance_m: float, length_tolerance_m: float
) -> None:
    if edge.from_node not in graph.nodes:
        raise GraphInvariantError(f"edge {edge.id}: unknown from_node {edge.from_node!r}")
    if edge.to_node not in graph.nodes:
        raise GraphInvariantError(f"edge {edge.id}: unknown to_node {edge.to_node!r}")
    if edge.from_node == edge.to_node:
        raise GraphInvariantError(f"edge {edge.id}: self-loop is not allowed")
    if edge.direction not in DIRECTIONS:
        raise GraphInvariantError(f"edge {edge.id}: direction must be +1 or -1")

    if not isinstance(edge.source_way_ids, tuple) or not edge.source_way_ids:
        raise GraphInvariantError(f"edge {edge.id}: source_way_ids is required")
    if not isinstance(edge.segment, int) or isinstance(edge.segment, bool) or edge.segment < 0:
        raise GraphInvariantError(f"edge {edge.id}: segment must be a non-negative integer")
    for source in edge.source_way_ids:
        _check_source_ref(source, f"edge {edge.id}.source_way_ids")
    _check_source_ref(edge.source_ref, f"edge {edge.id}.source_ref")

    if not isinstance(edge.geometry, tuple) or len(edge.geometry) < 2:
        raise GraphInvariantError(f"edge {edge.id}: geometry needs at least 2 positions")
    for index, point in enumerate(edge.geometry):
        if not isinstance(point, tuple) or len(point) != 2:
            raise GraphInvariantError(f"edge {edge.id}: geometry[{index}] must be (lon, lat)")
        _check_lon_lat(point[0], point[1], f"edge {edge.id} geometry[{index}]")

    start, end = graph.nodes[edge.from_node], graph.nodes[edge.to_node]
    start_gap = haversine_m(start.lon, start.lat, *edge.geometry[0])
    end_gap = haversine_m(end.lon, end.lat, *edge.geometry[-1])
    if start_gap > snap_tolerance_m:
        raise GraphInvariantError(
            f"edge {edge.id}: geometry start is {start_gap:.3f} m from node {start.id}"
        )
    if end_gap > snap_tolerance_m:
        raise GraphInvariantError(
            f"edge {edge.id}: geometry end is {end_gap:.3f} m from node {end.id}"
        )

    if not isinstance(edge.layer, int) or isinstance(edge.layer, bool):
        raise GraphInvariantError(f"edge {edge.id}: layer must be an integer")

    if (
        not isinstance(edge.length_m, (int, float))
        or isinstance(edge.length_m, bool)
        or not math.isfinite(edge.length_m)
        or edge.length_m < 0
    ):
        raise GraphInvariantError(f"edge {edge.id}: length_m must be finite and non-negative")
    measured = utm_length_m(edge.geometry)
    if abs(edge.length_m - measured) > length_tolerance_m:
        raise GraphInvariantError(
            f"edge {edge.id}: length_m {edge.length_m} differs from geometry length {measured}"
        )

    if set(edge.access.keys()) != set(MODES):
        raise GraphInvariantError(f"edge {edge.id}: access must cover exactly {MODES}")
    expected_direction = edge.direction_label()
    for mode, decision in edge.access.items():
        if not isinstance(decision, AccessDecision):
            raise GraphInvariantError(f"edge {edge.id}: access[{mode}] must be AccessDecision")
        if decision.mode != mode:
            raise GraphInvariantError(f"edge {edge.id}: access[{mode}] has mode {decision.mode}")
        if decision.direction != expected_direction:
            raise GraphInvariantError(
                f"edge {edge.id}: access[{mode}] direction {decision.direction} != edge {expected_direction}"
            )
        if not decision.reason_codes or not decision.reason_codes[0].strip():
            raise GraphInvariantError(f"edge {edge.id}: access[{mode}] needs a reason code")
        if decision.state not in ("allowed", "prohibited", "conditional", "unknown"):
            raise GraphInvariantError(f"edge {edge.id}: invalid access state {decision.state!r}")


def _check_id(value: str, label: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise GraphInvariantError(f"{label} id must be a non-empty string")


def _check_lon_lat(lon: Any, lat: Any, label: str) -> None:
    if (
        not isinstance(lon, (int, float))
        or isinstance(lon, bool)
        or not isinstance(lat, (int, float))
        or isinstance(lat, bool)
        or not math.isfinite(lon)
        or not math.isfinite(lat)
        or not -180.0 <= lon <= 180.0
        or not -90.0 <= lat <= 90.0
    ):
        raise GraphInvariantError(f"{label}: invalid lon/lat ({lon!r}, {lat!r})")


def _check_source_ref(value: Any, label: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise GraphInvariantError(f"{label}: source reference must be non-empty")
    prefix, sep, rest = value.partition(":")
    if not sep or not prefix or not rest.strip() or not prefix.replace("_", "").replace("-", "").isalnum():
        raise GraphInvariantError(f"{label}: invalid source reference {value!r}")
