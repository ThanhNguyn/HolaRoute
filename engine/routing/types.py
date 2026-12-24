"""Core data structures and graph loaders for HolaRoute routing (Phase 4)."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

SCHEMA_VERSION = "phase4-routing-1"
DEFAULT_MAX_OVERLAP = 0.8
VALID_MODES = frozenset({"foot", "motorcycle", "motorcar"})
VALID_OBJECTIVES = frozenset({"shortest", "fastest"})
FASTEST_WARNING = (
    "FASTEST_WARNING: thời gian ước tính theo speed profile Phase 3 chưa hiệu chuẩn, "
    "không phải traffic realtime."
)
ASSUMPTION_LABEL = (
    "model_assumption: hệ số nhân theo khung giờ là giả định mô hình, không phải số đo."
)


class GraphDataError(ValueError):
    """Raised when constructing a RoutingGraph from malformed data."""


@dataclass(frozen=True)
class RoutingEdge:
    edge_id: str
    from_node: str
    to_node: str
    length_m: float
    time_s: float
    source_ref: str = ""
    source_way_ids: tuple[str, ...] = ()
    direction: int = 1
    layer: int = 0
    access_state: str = "allowed"
    reason_codes: tuple[str, ...] = ()
    evidence_status: str = "fixture"
    geometry: tuple[tuple[float, float], ...] = ()

    def weight(self, objective: str) -> float:
        return self.length_m if objective == "shortest" else self.time_s


@dataclass
class RoutingGraph:
    dataset_id: str
    snapshot_id: str
    nodes: tuple[str, ...]
    edges: dict[str, RoutingEdge]
    outgoing: dict[str, tuple[RoutingEdge, ...]]
    incoming: dict[str, tuple[RoutingEdge, ...]]
    coords: dict[str, tuple[float, float]] = field(default_factory=dict)
    crs: str = "local"
    mode: str | None = None

    @property
    def graph_version(self) -> str:
        return f"{self.dataset_id}@{self.snapshot_id}"


@dataclass(frozen=True)
class RouteRequest:
    source: str
    target: str
    mode: str | None = None
    objective: str = "shortest"
    departure_time: str | None = None
    k: int = 1
    options: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class EdgeDetail:
    edge_id: str
    from_node: str
    to_node: str
    source_ref: str
    source_way_ids: tuple[str, ...]
    direction: int
    layer: int
    access_state: str
    reason_codes: tuple[str, ...]
    evidence_status: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "edge_id": self.edge_id,
            "from_node": self.from_node,
            "to_node": self.to_node,
            "source_ref": self.source_ref,
            "source_way_ids": list(self.source_way_ids),
            "direction": self.direction,
            "layer": self.layer,
            "access_state": self.access_state,
            "reason_codes": list(self.reason_codes),
            "evidence_status": self.evidence_status,
        }


@dataclass(frozen=True)
class RouteItem:
    nodes: tuple[str, ...]
    edges: tuple[str, ...]
    edge_details: tuple[EdgeDetail, ...]
    cost: float
    cost_unit: str
    distance_m: float
    estimated_time_s: float
    geometry: dict[str, Any] | None
    objective: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "nodes": list(self.nodes),
            "edges": list(self.edges),
            "edge_details": [d.to_dict() for d in self.edge_details],
            "cost": self.cost,
            "cost_unit": self.cost_unit,
            "distance_m": self.distance_m,
            "estimated_time_s": self.estimated_time_s,
            "geometry": self.geometry,
            "objective": self.objective,
        }


@dataclass(frozen=True)
class SearchTraceEvent:
    """One vertex expanded (popped) or settled during a search (F4)."""

    node_id: str
    phase: str = "forward"

    def to_dict(self) -> dict[str, Any]:
        return {"node_id": self.node_id, "phase": self.phase}


@dataclass(frozen=True)
class SearchTrace:
    """Ordered search events for F4 visualization; coordinates added by API layer."""

    algorithm: str
    objective: str
    expanded: tuple[SearchTraceEvent, ...] = ()
    settled: tuple[SearchTraceEvent, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "algorithm": self.algorithm,
            "objective": self.objective,
            "expanded": [event.to_dict() for event in self.expanded],
            "settled": [event.to_dict() for event in self.settled],
        }


@dataclass(frozen=True)
class SearchStats:
    nodes_popped: int = 0
    nodes_settled: int = 0
    edges_relaxed: int = 0
    elapsed_ms: float = 0.0
    forward_popped: int = 0
    backward_popped: int = 0
    preprocessing_elapsed_ms: float | None = None
    expanded: tuple[SearchTraceEvent, ...] = ()
    settled: tuple[SearchTraceEvent, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        # Keep the Phase 4 benchmark/stats schema stable; F4 trace is exposed
        # separately through RouteResult.search_trace.
        return {
            "nodes_popped": self.nodes_popped,
            "nodes_settled": self.nodes_settled,
            "edges_relaxed": self.edges_relaxed,
            "elapsed_ms": self.elapsed_ms,
            "forward_popped": self.forward_popped,
            "backward_popped": self.backward_popped,
            "preprocessing_elapsed_ms": self.preprocessing_elapsed_ms,
        }


@dataclass(frozen=True)
class RouteResult:
    status: str
    reason: str
    message: str
    algorithm: str
    graph_version: str
    snapshot_id: str
    routes: tuple[RouteItem, ...] = ()
    search_stats: SearchStats = field(default_factory=SearchStats)
    warnings: tuple[str, ...] = ()
    schema_version: str = SCHEMA_VERSION
    search_trace: SearchTrace | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "reason": self.reason,
            "message": self.message,
            "algorithm": self.algorithm,
            "graph_version": self.graph_version,
            "snapshot_id": self.snapshot_id,
            "schema_version": self.schema_version,
            "routes": [r.to_dict() for r in self.routes],
            "search_stats": self.search_stats.to_dict(),
            "search_trace": self.search_trace.to_dict() if self.search_trace is not None else None,
            "warnings": list(self.warnings),
        }


def _check_non_negative_finite(val: float, name: str) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise GraphDataError(f"{name} must be numeric, got {val!r}")
    out = float(val)
    if not math.isfinite(out) or out < 0.0:
        raise GraphDataError(f"{name} must be finite and >= 0, got {val!r}")
    return out


def graph_from_weight_edges(
    *,
    dataset_id: str = "fixture",
    snapshot_id: str = "fixture-v1",
    nodes: Sequence[str],
    edges: Sequence[Mapping[str, Any]],
    coords: Mapping[str, tuple[float, float]] | None = None,
    crs: str = "local",
    mode: str | None = None,
) -> RoutingGraph:
    """Build a directed RoutingGraph keeping only edges with access_state == 'allowed'."""
    node_set = set(nodes)
    if len(node_set) != len(nodes):
        raise GraphDataError("duplicate node IDs")
    if mode is not None and mode not in VALID_MODES:
        raise GraphDataError(f"unsupported mode: {mode!r}")

    edge_map: dict[str, RoutingEdge] = {}
    out_buckets: dict[str, list[RoutingEdge]] = {n: [] for n in nodes}
    in_buckets: dict[str, list[RoutingEdge]] = {n: [] for n in nodes}

    for idx, raw in enumerate(edges):
        eid = str(raw.get("id") or f"e{idx}")
        u = str(raw["from"])
        v = str(raw["to"])
        if u not in node_set or v not in node_set:
            raise GraphDataError(f"edge {eid}: endpoint {u!r}->{v!r} missing from nodes")
        if eid in edge_map:
            raise GraphDataError(f"duplicate edge id: {eid!r}")
        access_state = str(raw.get("access_state", "allowed"))
        if access_state != "allowed":
            # Fail-closed: never admit unknown/conditional/prohibited edges into RoutingGraph.
            continue
        if "length_m" in raw or "time_s" in raw:
            length_m = _check_non_negative_finite(raw["length_m"], f"{eid}.length_m")
            time_s = _check_non_negative_finite(raw["time_s"], f"{eid}.time_s")
        elif "weight" in raw:
            w = _check_non_negative_finite(raw["weight"], f"{eid}.weight")
            length_m, time_s = w, w
        else:
            raise GraphDataError(f"edge {eid}: missing length_m/time_s or weight")

        geom_raw = raw.get("geometry") or ()
        geom = tuple((float(p[0]), float(p[1])) for p in geom_raw)
        edge = RoutingEdge(
            edge_id=eid,
            from_node=u,
            to_node=v,
            length_m=length_m,
            time_s=time_s,
            source_ref=str(raw.get("source_ref", f"fixture:edge/{eid}")),
            source_way_ids=tuple(str(w) for w in raw.get("source_way_ids", ())),
            direction=int(raw.get("direction", 1)),
            layer=int(raw.get("layer", 0)),
            access_state="allowed",
            reason_codes=tuple(str(c) for c in raw.get("reason_codes", ())),
            evidence_status=str(raw.get("evidence_status", "fixture")),
            geometry=geom,
        )
        edge_map[eid] = edge
        out_buckets[u].append(edge)
        in_buckets[v].append(edge)

    return RoutingGraph(
        dataset_id=dataset_id,
        snapshot_id=snapshot_id,
        nodes=tuple(sorted(nodes)),
        edges=edge_map,
        outgoing={n: tuple(sorted(es, key=lambda e: e.edge_id)) for n, es in out_buckets.items()},
        incoming={n: tuple(sorted(es, key=lambda e: e.edge_id)) for n, es in in_buckets.items()},
        coords=dict(coords) if coords else {},
        crs=crs,
        mode=mode,
    )


def graph_from_package(loaded: Any, mode: str) -> RoutingGraph:
    """Build a fail-closed RoutingGraph from a LoadedPackage."""
    if mode not in VALID_MODES:
        raise GraphDataError(f"unsupported mode: {mode!r}")
    manifest = getattr(loaded, "manifest", {})
    dataset_id = str(manifest.get("dataset_id", "hoa-lac"))
    snapshot_id = str(manifest.get("snapshot_id", "unknown"))
    profiles = getattr(loaded, "profiles", {})
    if mode not in profiles:
        return graph_from_weight_edges(
            dataset_id=dataset_id, snapshot_id=snapshot_id, nodes=(), edges=(), mode=mode, crs="EPSG:4326"
        )
    profile = profiles[mode]
    adj = profile.graph
    weights = profile.weights
    nodes = [f"osm:node/{n}" for n in adj.node_ids]
    raw_edges: list[dict[str, Any]] = []
    for idx, edge in enumerate(adj.edges):
        length_m, time_s = weights[idx]
        dir_suffix = "f" if edge.direction >= 0 else "b"
        raw_edges.append(
            {
                "id": f"osm:way/{edge.way_id}#seg/{edge.segment}:{dir_suffix}",
                "from": f"osm:node/{edge.from_node}",
                "to": f"osm:node/{edge.to_node}",
                "length_m": float(length_m),
                "time_s": float(time_s),
                "source_ref": f"osm:way/{edge.way_id}#seg/{edge.segment}",
                "source_way_ids": (f"osm:way/{edge.way_id}",),
                "direction": int(edge.direction),
                "access_state": "allowed",
                "evidence_status": "verified_package",
            }
        )
    return graph_from_weight_edges(
        dataset_id=dataset_id,
        snapshot_id=snapshot_id,
        nodes=nodes,
        edges=raw_edges,
        mode=mode,
        crs="EPSG:4326",
    )
