"""Safe mode-aware point snapping for HolaRoute API (Phase 5, task 5.3)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import AbstractSet

from engine.routing import RoutingGraph, haversine_m


@dataclass(frozen=True)
class SnapResult:
    ok: bool
    raw_coord: tuple[float, float]
    snapped_coord: tuple[float, float] | None = None
    snap_distance_m: float | None = None
    node_id: str | None = None
    edge_id: str | None = None
    target_kind: str = "none"  # "node" | "edge" | "none"
    warning: str = ""
    reason: str = ""


def _project_point_on_segment(
    pt: tuple[float, float],
    a: tuple[float, float],
    b: tuple[float, float],
) -> tuple[float, float]:
    """Local equirectangular projection of WGS84 point `pt` onto segment `a`-`b`."""
    cos_lat = math.cos(math.radians((a[1] + b[1]) * 0.5))
    ax, ay = a[0] * cos_lat, a[1]
    bx, by = b[0] * cos_lat, b[1]
    px, py = pt[0] * cos_lat, pt[1]
    dx, dy = bx - ax, by - ay
    seg_len_sq = dx * dx + dy * dy
    if seg_len_sq <= 0.0:
        return a
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / seg_len_sq))
    return (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))


def snap_point_to_graph(
    graph: RoutingGraph,
    lon: float,
    lat: float,
    *,
    max_snap_m: float = 100.0,
    allowed_layer: int | None = None,
    blocked_nodes: AbstractSet[str] = frozenset(),
) -> SnapResult:
    """Snap (lon, lat) onto the closest allowed node/edge without mutating `graph`.

    Filters candidates by `access_state == "allowed"` (already enforced by
    `RoutingGraph`), optional `allowed_layer`, and `blocked_nodes` (barriers)
    before measuring distance.
    """
    raw = (lon, lat)
    if not graph.edges:
        return SnapResult(ok=False, raw_coord=raw, reason="no_allowed_edges")

    best_node: str | None = None
    best_edge: str | None = None
    best_coord: tuple[float, float] | None = None
    best_dist = math.inf
    best_kind = "none"

    for edge in graph.edges.values():
        if edge.access_state != "allowed":
            continue
        if allowed_layer is not None and edge.layer != allowed_layer:
            continue
        u_ok = edge.from_node not in blocked_nodes
        v_ok = edge.to_node not in blocked_nodes
        if not u_ok and not v_ok:
            continue

        a = graph.coords.get(edge.from_node)
        b = graph.coords.get(edge.to_node)
        if a is None or b is None:
            continue

        proj = _project_point_on_segment(raw, a, b)
        d_edge = haversine_m(raw, proj)

        # Pick the closest non-blocked endpoint of this allowed edge for routing.
        # Validate against `ep_dist` (real routing start/end distance), not `d_edge`.
        cand_u = (haversine_m(raw, a), edge.from_node) if u_ok else (math.inf, None)
        cand_v = (haversine_m(raw, b), edge.to_node) if v_ok else (math.inf, None)
        ep_dist, ep_node = cand_u if cand_u[0] <= cand_v[0] else cand_v
        if ep_node is None or ep_dist >= best_dist:
            continue

        best_dist = ep_dist
        best_coord = graph.coords[ep_node]
        best_edge = edge.edge_id
        best_node = ep_node
        best_kind = "node" if ep_dist <= d_edge + 1e-6 else "edge"

    if best_node is None or best_coord is None:
        return SnapResult(ok=False, raw_coord=raw, reason="no_nearby_allowed_candidate")
    if best_dist > max_snap_m:
        return SnapResult(
            ok=False,
            raw_coord=raw,
            snap_distance_m=best_dist,
            reason="exceeds_max_snap_distance",
        )

    warning = (
        f"virtual_snap_to_endpoint:{best_edge}->{best_node}"
        if best_kind == "edge"
        else ""
    )
    return SnapResult(
        ok=True,
        raw_coord=raw,
        snapped_coord=best_coord,
        snap_distance_m=best_dist,
        node_id=best_node,
        edge_id=best_edge,
        target_kind=best_kind,
        warning=warning,
    )
