"""Self-implemented T1-T5 routing algorithms matching Phase 4 contract."""

from __future__ import annotations

import heapq
import math
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Mapping, Sequence

from engine.graph.weights.model import (
    DEFAULT_TIME_PROFILES as _WEIGHT_TIME_PROFILES,
    TimeProfile,
    check_fifo as _check_profile_fifo,
)

from .types import (
    ASSUMPTION_LABEL,
    DEFAULT_MAX_OVERLAP,
    FASTEST_WARNING,
    VALID_MODES,
    VALID_OBJECTIVES,
    EdgeDetail,
    RouteItem,
    RouteRequest,
    RouteResult,
    RoutingEdge,
    RoutingGraph,
    SearchStats,
    SearchTrace,
    SearchTraceEvent,
    graph_from_package,
)

EARTH_RADIUS_M = 6_371_000.0
_VN_TZ = timezone(timedelta(hours=7))
DEFAULT_V_MAX_MPS = {"foot": 2.0, "motorcycle": 25.0, "motorcar": 35.0}
DEFAULT_TIME_PROFILES: dict[str, dict[str, Any]] = {
    mode: {
        "source": prof.source,
        "profile": prof,
        "factor": prof.factor_at,
    }
    for mode, prof in _WEIGHT_TIME_PROFILES.items()
}

Heuristic = Callable[[str, str], float]


def haversine_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    lon1, lat1 = math.radians(a[0]), math.radians(a[1])
    lon2, lat2 = math.radians(b[0]), math.radians(b[1])
    dlat, dlon = lat2 - lat1, lon2 - lon1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2.0 * EARTH_RADIUS_M * math.asin(min(1.0, math.sqrt(h)))


def _build_geometry(graph: RoutingGraph, nodes: Sequence[str], edges: Sequence[RoutingEdge]) -> dict[str, Any] | None:
    if not nodes:
        return None
    if not edges:
        if nodes[0] in graph.coords:
            lon, lat = graph.coords[nodes[0]]
            return {"type": "LineString", "coordinates": [[lon, lat], [lon, lat]]}
        return None
    coords: list[list[float]] = []
    for e in edges:
        if e.geometry:
            pts = [[p[0], p[1]] for p in e.geometry]
        elif e.from_node in graph.coords and e.to_node in graph.coords:
            pts = [[graph.coords[e.from_node][0], graph.coords[e.from_node][1]], [graph.coords[e.to_node][0], graph.coords[e.to_node][1]]]
        else:
            return None
        if not coords:
            coords.extend(pts)
        else:
            coords.extend(pts[1:] if coords[-1] == pts[0] else pts)
    return {"type": "LineString", "coordinates": coords}


def _make_route_item(
    graph: RoutingGraph,
    nodes: Sequence[str],
    edge_ids: Sequence[str],
    objective: str,
    cost_override: float | None = None,
) -> RouteItem:
    edges = [graph.edges[eid] for eid in edge_ids]
    dist_m = sum(e.length_m for e in edges)
    static_time_s = sum(e.time_s for e in edges)
    time_s = cost_override if (cost_override is not None and objective == "fastest") else static_time_s
    cost = cost_override if cost_override is not None else (dist_m if objective == "shortest" else static_time_s)
    details = tuple(
        EdgeDetail(
            edge_id=e.edge_id,
            from_node=e.from_node,
            to_node=e.to_node,
            source_ref=e.source_ref,
            source_way_ids=e.source_way_ids,
            direction=e.direction,
            layer=e.layer,
            access_state=e.access_state,
            reason_codes=e.reason_codes,
            evidence_status=e.evidence_status,
        )
        for e in edges
    )
    return RouteItem(
        nodes=tuple(nodes),
        edges=tuple(edge_ids),
        edge_details=details,
        cost=cost,
        cost_unit="m" if objective == "shortest" else "s",
        distance_m=dist_m,
        estimated_time_s=time_s,
        geometry=_build_geometry(graph, nodes, edges),
        objective=objective,
    )


def _reconstruct(prev_node: dict[str, str], prev_edge: dict[str, str], source: str, target: str) -> tuple[list[str], list[str]]:
    nodes = [target]
    edges: list[str] = []
    cur = target
    while cur != source:
        edges.append(prev_edge[cur])
        cur = prev_node[cur]
        nodes.append(cur)
    nodes.reverse()
    edges.reverse()
    return nodes, edges


def _trace(algorithm: str, objective: str, stats: SearchStats) -> SearchTrace:
    return SearchTrace(
        algorithm=algorithm,
        objective=objective,
        expanded=stats.expanded,
        settled=stats.settled,
    )


def _dijkstra_raw(
    graph: RoutingGraph,
    source: str,
    target: str | None,
    objective: str,
    *,
    banned_nodes: set[str] | None = None,
    banned_edges: set[str] | None = None,
    reverse: bool = False,
) -> tuple[dict[str, float], dict[str, str], dict[str, str], SearchStats]:
    t0 = time.perf_counter()
    dist: dict[str, float] = {source: 0.0}
    prev_node: dict[str, str] = {}
    prev_edge: dict[str, str] = {}
    settled: set[str] = set()
    heap: list[tuple[float, str]] = [(0.0, source)]
    popped = relaxed = 0
    adj = graph.incoming if reverse else graph.outgoing
    adj_get = adj.get
    phase = "backward" if reverse else "forward"
    expanded_events: list[SearchTraceEvent] = []
    settled_events: list[SearchTraceEvent] = []
    heappop = heapq.heappop
    heappush = heapq.heappush
    inf = math.inf
    event = SearchTraceEvent
    shortest = objective == "shortest"
    dist_get = dist.get
    prev_edge_get = prev_edge.get

    while heap:
        d, u = heappop(heap)
        popped += 1
        expanded_events.append(event(u, phase))
        if u in settled:
            continue
        settled.add(u)
        settled_events.append(event(u, phase))
        if target is not None and u == target:
            break
        for e in adj_get(u, ()):
            if banned_edges and e.edge_id in banned_edges:
                continue
            nxt = e.from_node if reverse else e.to_node
            if banned_nodes and nxt in banned_nodes:
                continue
            relaxed += 1
            nd = d + (e.length_m if shortest else e.time_s)
            cur = dist_get(nxt, inf)
            if nd < cur or (nd == cur and e.edge_id < prev_edge_get(nxt, "\uffff")):
                dist[nxt] = nd
                prev_node[nxt] = u
                prev_edge[nxt] = e.edge_id
                heappush(heap, (nd, nxt))

    elapsed = (time.perf_counter() - t0) * 1000.0
    return dist, prev_node, prev_edge, SearchStats(
        nodes_popped=popped,
        nodes_settled=len(settled),
        edges_relaxed=relaxed,
        elapsed_ms=elapsed,
        expanded=tuple(expanded_events),
        settled=tuple(settled_events),
    )


def _astar_raw(
    graph: RoutingGraph,
    source: str,
    target: str,
    objective: str,
    heuristic: Heuristic,
) -> tuple[list[str], list[str], float, SearchStats] | tuple[None, None, float, SearchStats]:
    t0 = time.perf_counter()
    g: dict[str, float] = {source: 0.0}
    prev_node: dict[str, str] = {}
    prev_edge: dict[str, str] = {}
    settled: set[str] = set()
    heap: list[tuple[float, float, str]] = [(heuristic(source, target), 0.0, source)]
    popped = relaxed = 0
    expanded_events: list[SearchTraceEvent] = []
    settled_events: list[SearchTraceEvent] = []

    while heap:
        _f, d, u = heapq.heappop(heap)
        popped += 1
        expanded_events.append(SearchTraceEvent(u, "forward"))
        if u in settled:
            continue
        settled.add(u)
        settled_events.append(SearchTraceEvent(u, "forward"))
        if u == target:
            nodes, edges = _reconstruct(prev_node, prev_edge, source, target)
            return nodes, edges, d, SearchStats(
                nodes_popped=popped,
                nodes_settled=len(settled),
                edges_relaxed=relaxed,
                elapsed_ms=(time.perf_counter() - t0) * 1000.0,
                expanded=tuple(expanded_events),
                settled=tuple(settled_events),
            )
        for e in graph.outgoing.get(u, ()):
            relaxed += 1
            nd = d + e.weight(objective)
            v = e.to_node
            if nd < g.get(v, math.inf) or (nd == g.get(v, math.inf) and e.edge_id < prev_edge.get(v, "\uffff")):
                g[v] = nd
                prev_node[v] = u
                prev_edge[v] = e.edge_id
                heapq.heappush(heap, (nd + heuristic(v, target), nd, v))

    return None, None, math.inf, SearchStats(
        nodes_popped=popped,
        nodes_settled=len(settled),
        edges_relaxed=relaxed,
        elapsed_ms=(time.perf_counter() - t0) * 1000.0,
        expanded=tuple(expanded_events),
        settled=tuple(settled_events),
    )


def _bidirectional_raw(
    graph: RoutingGraph, source: str, target: str, objective: str
) -> tuple[list[str] | None, list[str] | None, float, SearchStats]:
    t0 = time.perf_counter()
    df: dict[str, float] = {source: 0.0}
    db: dict[str, float] = {target: 0.0}
    pf_n: dict[str, str] = {}
    pf_e: dict[str, str] = {}
    pb_n: dict[str, str] = {}
    pb_e: dict[str, str] = {}
    sf: set[str] = set()
    sb: set[str] = set()
    hf: list[tuple[float, str]] = [(0.0, source)]
    hb: list[tuple[float, str]] = [(0.0, target)]
    best = math.inf
    meet: str | None = None
    f_pop = b_pop = relaxed = 0
    expanded_events: list[SearchTraceEvent] = []
    settled_events: list[SearchTraceEvent] = []

    while hf or hb:
        top_f = hf[0][0] if hf else math.inf
        top_b = hb[0][0] if hb else math.inf
        if top_f + top_b >= best:
            break
        if top_f <= top_b:
            d, u = heapq.heappop(hf)
            f_pop += 1
            expanded_events.append(SearchTraceEvent(u, "forward"))
            if u in sf:
                continue
            sf.add(u)
            settled_events.append(SearchTraceEvent(u, "forward"))
            if u in db and d + db[u] < best:
                best, meet = d + db[u], u
            for e in graph.outgoing.get(u, ()):
                relaxed += 1
                nd = d + e.weight(objective)
                v = e.to_node
                if nd < df.get(v, math.inf):
                    df[v], pf_n[v], pf_e[v] = nd, u, e.edge_id
                    heapq.heappush(hf, (nd, v))
                    if v in db and nd + db[v] < best:
                        best, meet = nd + db[v], v
        else:
            d, u = heapq.heappop(hb)
            b_pop += 1
            expanded_events.append(SearchTraceEvent(u, "backward"))
            if u in sb:
                continue
            sb.add(u)
            settled_events.append(SearchTraceEvent(u, "backward"))
            if u in df and df[u] + d < best:
                best, meet = df[u] + d, u
            for e in graph.incoming.get(u, ()):
                relaxed += 1
                nd = d + e.weight(objective)
                v = e.from_node
                if nd < db.get(v, math.inf):
                    db[v], pb_n[v], pb_e[v] = nd, u, e.edge_id
                    heapq.heappush(hb, (nd, v))
                    if v in df and df[v] + nd < best:
                        best, meet = df[v] + nd, v

    elapsed = (time.perf_counter() - t0) * 1000.0
    stats = SearchStats(
        nodes_popped=f_pop + b_pop,
        nodes_settled=len(sf) + len(sb),
        edges_relaxed=relaxed,
        elapsed_ms=elapsed,
        forward_popped=f_pop,
        backward_popped=b_pop,
        expanded=tuple(expanded_events),
        settled=tuple(settled_events),
    )
    if meet is None:
        return None, None, math.inf, stats
    fn, fe = _reconstruct(pf_n, pf_e, source, meet)
    bn: list[str] = []
    be: list[str] = []
    cur = meet
    while cur != target:
        be.append(pb_e[cur])
        cur = pb_n[cur]
        bn.append(cur)
    return fn + bn, fe + be, best, stats


@dataclass(frozen=True)
class ALTIndex:
    graph_version: str
    objective: str
    landmarks: tuple[str, ...]
    from_landmark: dict[str, dict[str, float]]
    to_landmark: dict[str, dict[str, float]]
    preprocessing_elapsed_ms: float


def build_alt_index(
    graph: RoutingGraph,
    objective: str,
    *,
    landmark_count: int = 4,
    landmarks: Sequence[str] | None = None,
) -> ALTIndex:
    t0 = time.perf_counter()
    if landmarks is not None:
        chosen = [n for n in landmarks if n in graph.outgoing]
    else:
        chosen = []
        if graph.nodes:
            chosen.append(graph.nodes[0])
            while len(chosen) < min(landmark_count, len(graph.nodes)):
                last_d, _, _, _ = _dijkstra_raw(graph, chosen[-1], None, objective)
                best_node = max(
                    (n for n in graph.nodes if n not in chosen),
                    key=lambda n: (last_d.get(n, -1.0), n),
                )
                chosen.append(best_node)
    from_l: dict[str, dict[str, float]] = {}
    to_l: dict[str, dict[str, float]] = {}
    for lm in chosen:
        from_l[lm], _, _, _ = _dijkstra_raw(graph, lm, None, objective, reverse=False)
        to_l[lm], _, _, _ = _dijkstra_raw(graph, lm, None, objective, reverse=True)
    return ALTIndex(
        graph_version=graph.graph_version,
        objective=objective,
        landmarks=tuple(chosen),
        from_landmark=from_l,
        to_landmark=to_l,
        preprocessing_elapsed_ms=(time.perf_counter() - t0) * 1000.0,
    )


def _alt_heuristic(idx: ALTIndex) -> Heuristic:
    def h(u: str, t: str) -> float:
        lb = 0.0
        for lm in idx.landmarks:
            d_lu = idx.from_landmark[lm].get(u)
            d_lt = idx.from_landmark[lm].get(t)
            if d_lu is not None and d_lt is not None:
                lb = max(lb, d_lt - d_lu)
            d_ul = idx.to_landmark[lm].get(u)
            d_tl = idx.to_landmark[lm].get(t)
            if d_ul is not None and d_tl is not None:
                lb = max(lb, d_ul - d_tl)
        return lb

    return h


@dataclass(frozen=True)
class CHIndex:
    graph_version: str
    objective: str
    rank: dict[str, int]
    up_out: dict[str, tuple[tuple[str, float, tuple[str, ...]], ...]]
    up_in: dict[str, tuple[tuple[str, float, tuple[str, ...]], ...]]
    preprocessing_elapsed_ms: float


def build_ch_index(graph: RoutingGraph, objective: str) -> CHIndex:
    """Simple exact Contraction Hierarchies index (degree ordering + shortcut unpacking)."""
    t0 = time.perf_counter()
    # Keep cheapest edge per (u, v) pair
    out_adj: dict[str, dict[str, tuple[float, tuple[str, ...]]]] = {n: {} for n in graph.nodes}
    in_adj: dict[str, dict[str, tuple[float, tuple[str, ...]]]] = {n: {} for n in graph.nodes}
    for e in graph.edges.values():
        w = e.weight(objective)
        cur = out_adj[e.from_node].get(e.to_node)
        if cur is None or w < cur[0]:
            out_adj[e.from_node][e.to_node] = (w, (e.edge_id,))
            in_adj[e.to_node][e.from_node] = (w, (e.edge_id,))

    order = sorted(graph.nodes, key=lambda n: (len(out_adj[n]) + len(in_adj[n]), n))
    rank = {n: i for i, n in enumerate(order)}
    contracted: set[str] = set()

    for v in order:
        contracted.add(v)
        preds = [(u, data) for u, data in in_adj[v].items() if u not in contracted and u != v]
        succs = [(w, data) for w, data in out_adj[v].items() if w not in contracted and w != v]
        for u, (d_uv, p_uv) in preds:
            for nxt, (d_vw, p_vw) in succs:
                if u == nxt:
                    continue
                cand = d_uv + d_vw
                existing = out_adj[u].get(nxt)
                if existing is None or cand < existing[0]:
                    out_adj[u][nxt] = (cand, p_uv + p_vw)
                    in_adj[nxt][u] = (cand, p_uv + p_vw)

    up_out: dict[str, tuple[tuple[str, float, tuple[str, ...]], ...]] = {
        u: tuple((w, wt, p) for w, (wt, p) in nbrs.items() if rank[w] > rank[u])
        for u, nbrs in out_adj.items()
    }
    up_in: dict[str, tuple[tuple[str, float, tuple[str, ...]], ...]] = {
        w: tuple((u, wt, p) for u, (wt, p) in nbrs.items() if rank[u] > rank[w])
        for w, nbrs in in_adj.items()
    }
    return CHIndex(
        graph_version=graph.graph_version,
        objective=objective,
        rank=rank,
        up_out=up_out,
        up_in=up_in,
        preprocessing_elapsed_ms=(time.perf_counter() - t0) * 1000.0,
    )


def _ch_query(
    ch: CHIndex, source: str, target: str
) -> tuple[list[str] | None, float, SearchStats]:
    t0 = time.perf_counter()
    df: dict[str, float] = {source: 0.0}
    db: dict[str, float] = {target: 0.0}
    pf: dict[str, tuple[str, tuple[str, ...]]] = {}
    pb: dict[str, tuple[str, tuple[str, ...]]] = {}
    hf: list[tuple[float, str]] = [(0.0, source)]
    hb: list[tuple[float, str]] = [(0.0, target)]
    sf: set[str] = set()
    sb: set[str] = set()
    best = math.inf
    meet: str | None = None
    f_pop = b_pop = relaxed = 0
    expanded_events: list[SearchTraceEvent] = []
    settled_events: list[SearchTraceEvent] = []

    while hf or hb:
        if hf:
            d, u = heapq.heappop(hf)
            f_pop += 1
            expanded_events.append(SearchTraceEvent(u, "forward"))
            if u not in sf:
                sf.add(u)
                settled_events.append(SearchTraceEvent(u, "forward"))
                if d <= best:
                    if u in db and d + db[u] < best:
                        best, meet = d + db[u], u
                    for w, wt, path in ch.up_out.get(u, ()):
                        relaxed += 1
                        nd = d + wt
                        if nd < df.get(w, math.inf):
                            df[w] = nd
                            pf[w] = (u, path)
                            heapq.heappush(hf, (nd, w))
                            if w in db and nd + db[w] < best:
                                best, meet = nd + db[w], w
        if hb:
            d, u = heapq.heappop(hb)
            b_pop += 1
            expanded_events.append(SearchTraceEvent(u, "backward"))
            if u not in sb:
                sb.add(u)
                settled_events.append(SearchTraceEvent(u, "backward"))
                if d <= best:
                    if u in df and df[u] + d < best:
                        best, meet = df[u] + d, u
                    for w, wt, path in ch.up_in.get(u, ()):
                        relaxed += 1
                        nd = d + wt
                        if nd < db.get(w, math.inf):
                            db[w] = nd
                            pb[w] = (u, path)
                            heapq.heappush(hb, (nd, w))
                            if w in df and df[w] + nd < best:
                                best, meet = df[w] + nd, w

    stats = SearchStats(
        nodes_popped=f_pop + b_pop,
        nodes_settled=len(sf) + len(sb),
        edges_relaxed=relaxed,
        elapsed_ms=(time.perf_counter() - t0) * 1000.0,
        forward_popped=f_pop,
        backward_popped=b_pop,
        preprocessing_elapsed_ms=ch.preprocessing_elapsed_ms,
        expanded=tuple(expanded_events),
        settled=tuple(settled_events),
    )
    if meet is None:
        return None, math.inf, stats

    f_edges: list[str] = []
    cur = meet
    while cur != source:
        prv, seg = pf[cur]
        f_edges = list(seg) + f_edges
        cur = prv
    b_edges: list[str] = []
    cur = meet
    while cur != target:
        nxt, seg = pb[cur]
        b_edges.extend(seg)
        cur = nxt
    return f_edges + b_edges, best, stats


def _edge_overlap_ratio(graph: RoutingGraph, a: Sequence[str], b: Sequence[str]) -> float:
    sa, sb = set(a), set(b)
    denom = min(sum(graph.edges[e].length_m for e in sa), sum(graph.edges[e].length_m for e in sb))
    if denom <= 0.0:
        return 0.0
    shared = sum(graph.edges[e].length_m for e in sa & sb)
    return shared / denom


def _yen_k_shortest(
    graph: RoutingGraph,
    source: str,
    target: str,
    objective: str,
    k: int,
    max_overlap: float | None = None,
    pool_factor: int = 3,
) -> tuple[list[tuple[list[str], list[str], float]], SearchStats]:
    t0 = time.perf_counter()
    dist0, pn0, pe0, st0 = _dijkstra_raw(graph, source, target, objective)
    if target not in dist0:
        return [], st0
    n0, e0 = _reconstruct(pn0, pe0, source, target)
    accepted: list[tuple[list[str], list[str], float]] = [(n0, e0, dist0[target])]
    pool: list[tuple[list[str], list[str], float]] = [(n0, e0, dist0[target])]
    candidates: list[tuple[float, tuple[str, ...], list[str], list[str]]] = []
    seen_paths: set[tuple[str, ...]] = {tuple(e0)}
    limit = max(k, k * pool_factor) if max_overlap is not None else k
    total_popped = st0.nodes_popped
    total_settled = st0.nodes_settled
    total_relaxed = st0.edges_relaxed
    all_expanded = list(st0.expanded)
    all_settled = list(st0.settled)

    while len(pool) < limit:
        prev_nodes, prev_edges, _ = pool[-1]
        for i in range(len(prev_edges)):
            spur_node = prev_nodes[i]
            root_nodes = prev_nodes[: i + 1]
            root_edges = prev_edges[:i]
            root_cost = sum(graph.edges[e].weight(objective) for e in root_edges)
            banned_edges = {
                pe[i] for pn, pe, _ in pool if pn[: i + 1] == root_nodes and len(pe) > i
            }
            banned_nodes = set(root_nodes[:-1])
            ds, pns, pes, st_spur = _dijkstra_raw(
                graph, spur_node, target, objective, banned_nodes=banned_nodes, banned_edges=banned_edges
            )
            total_popped += st_spur.nodes_popped
            total_settled += st_spur.nodes_settled
            total_relaxed += st_spur.edges_relaxed
            all_expanded.extend(st_spur.expanded)
            all_settled.extend(st_spur.settled)
            if target in ds:
                sn, se = _reconstruct(pns, pes, spur_node, target)
                total_edges = root_edges + se
                key = tuple(total_edges)
                if key not in seen_paths:
                    seen_paths.add(key)
                    heapq.heappush(candidates, (root_cost + ds[target], key, root_nodes[:-1] + sn, total_edges))
        if not candidates:
            break
        cost, _key, cand_n, cand_e = heapq.heappop(candidates)
        pool.append((cand_n, cand_e, cost))
        if max_overlap is None or all(_edge_overlap_ratio(graph, cand_e, acc_e) <= max_overlap for _, acc_e, _ in accepted):
            accepted.append((cand_n, cand_e, cost))
            if len(accepted) >= k:
                break

    stats = SearchStats(
        nodes_popped=total_popped,
        nodes_settled=total_settled,
        edges_relaxed=total_relaxed,
        elapsed_ms=(time.perf_counter() - t0) * 1000.0,
        expanded=tuple(all_expanded),
        settled=tuple(all_settled),
    )
    return accepted[:k], stats


def check_step_fifo(travel_time: Sequence[tuple[float, float]]) -> bool:
    """Verify arrival(t) = t + tau(t) is non-decreasing across piecewise-constant steps."""
    if not travel_time:
        return False
    pts = sorted(travel_time, key=lambda x: x[0])
    for i in range(len(pts)):
        if pts[i][1] < 0.0:
            return False
        if i > 0:
            t_prev, tau_prev = pts[i - 1]
            t_cur, tau_cur = pts[i]
            if (t_cur - t_prev) + (tau_cur - tau_prev) < -1e-9:
                return False
            # Also check right before step boundary t_cur^- against t_cur.
            if tau_cur < tau_prev - 1e-9:
                return False
    return True


def _eval_step(travel_time: Sequence[tuple[float, float]], depart: float) -> float:
    tau = travel_time[0][1]
    for t, val in travel_time:
        if t <= depart:
            tau = val
        else:
            break
    return tau


def time_dependent_search(
    graph: RoutingGraph,
    source: str,
    target: str,
    depart_sec: float,
    edge_travel_times: Mapping[str, Sequence[tuple[float, float]]] | None = None,
    time_factor: Callable[[float], float] | None = None,
    time_profile: TimeProfile | None = None,
) -> tuple[list[str] | None, list[str] | None, float, bool, SearchStats]:
    """Run T4 time-dependent Dijkstra; returns fifo_ok=False if any edge violates FIFO."""
    t0 = time.perf_counter()
    if edge_travel_times is not None:
        for _eid, steps in edge_travel_times.items():
            if not check_step_fifo(steps):
                return None, None, math.inf, False, SearchStats(elapsed_ms=(time.perf_counter() - t0) * 1000.0)
    if time_profile is not None:
        max_len = max((e.length_m for e in graph.edges.values()), default=0.0)
        if not _check_profile_fifo(time_profile, max_len).valid:
            return None, None, math.inf, False, SearchStats(elapsed_ms=(time.perf_counter() - t0) * 1000.0)
    elif time_factor is not None:
        max_time = max(
            (
                e.time_s
                for e in graph.edges.values()
                if edge_travel_times is None or e.edge_id not in edge_travel_times
            ),
            default=0.0,
        )
        if max_time > 0.0:
            prev_t = 0.0
            prev_arr = max_time * time_factor(0.0)
            for t in range(1, 86401, 60):
                cur_arr = t + max_time * time_factor(float(t))
                if cur_arr < prev_arr - 1e-6:
                    return None, None, math.inf, False, SearchStats(elapsed_ms=(time.perf_counter() - t0) * 1000.0)
                prev_t, prev_arr = float(t), cur_arr
            _ = prev_t

    arr: dict[str, float] = {source: depart_sec}
    prev_node: dict[str, str] = {}
    prev_edge: dict[str, str] = {}
    settled: set[str] = set()
    heap: list[tuple[float, str]] = [(depart_sec, source)]
    popped = relaxed = 0
    expanded_events: list[SearchTraceEvent] = []
    settled_events: list[SearchTraceEvent] = []

    while heap:
        cur_t, u = heapq.heappop(heap)
        popped += 1
        expanded_events.append(SearchTraceEvent(u, "forward"))
        if u in settled:
            continue
        settled.add(u)
        settled_events.append(SearchTraceEvent(u, "forward"))
        if u == target:
            nodes, edges = _reconstruct(prev_node, prev_edge, source, target)
            return nodes, edges, cur_t - depart_sec, True, SearchStats(
                nodes_popped=popped,
                nodes_settled=len(settled),
                edges_relaxed=relaxed,
                elapsed_ms=(time.perf_counter() - t0) * 1000.0,
                expanded=tuple(expanded_events),
                settled=tuple(settled_events),
            )
        for e in graph.outgoing.get(u, ()):
            relaxed += 1
            if edge_travel_times is not None and e.edge_id in edge_travel_times:
                dt = _eval_step(edge_travel_times[e.edge_id], cur_t)
            else:
                dt = e.time_s * (time_factor(cur_t) if time_factor else 1.0)
            nxt_t = cur_t + dt
            v = e.to_node
            if nxt_t < arr.get(v, math.inf):
                arr[v], prev_node[v], prev_edge[v] = nxt_t, u, e.edge_id
                heapq.heappush(heap, (nxt_t, v))

    return None, None, math.inf, True, SearchStats(
        nodes_popped=popped,
        nodes_settled=len(settled),
        edges_relaxed=relaxed,
        elapsed_ms=(time.perf_counter() - t0) * 1000.0,
        expanded=tuple(expanded_events),
        settled=tuple(settled_events),
    )


def _fail(
    graph: RoutingGraph,
    algorithm: str,
    status: str,
    reason: str,
    message: str,
    warnings: tuple[str, ...] = (),
    *,
    search_trace: SearchTrace | None = None,
) -> RouteResult:
    return RouteResult(
        status=status,
        reason=reason,
        message=message,
        algorithm=algorithm,
        graph_version=graph.graph_version,
        snapshot_id=graph.snapshot_id,
        warnings=warnings,
        search_trace=search_trace,
    )


def route(
    graph: RoutingGraph,
    request: RouteRequest,
    *,
    algorithm: str = "dijkstra",
    heuristic: Heuristic | None = None,
    alt_index: ALTIndex | None = None,
    ch_index: CHIndex | None = None,
) -> RouteResult:
    """Validate request and execute the selected routing algorithm per contract."""
    if request.mode == "transit":
        return _fail(graph, algorithm, "invalid_input", "transit_requires_transit_router", "use plan_transit_journey for transit")
    if request.mode is not None and request.mode not in VALID_MODES:
        return _fail(graph, algorithm, "invalid_input", "unsupported_mode", f"unsupported mode: {request.mode!r}")
    if graph.mode is not None and request.mode is not None and request.mode != graph.mode:
        return _fail(graph, algorithm, "invalid_input", "mode_mismatch", f"graph mode {graph.mode!r} != request {request.mode!r}")
    if request.objective not in VALID_OBJECTIVES:
        return _fail(graph, algorithm, "invalid_input", "unsupported_objective", f"unsupported objective: {request.objective!r}")
    if not isinstance(request.k, int) or isinstance(request.k, bool) or request.k < 1:
        return _fail(graph, algorithm, "invalid_input", "invalid_k", "k must be an integer >= 1")
    if algorithm not in {"dijkstra", "astar", "bidirectional", "alt", "ch", "yen", "time_dependent"}:
        return _fail(graph, algorithm, "invalid_input", "unsupported_algorithm", f"unsupported algorithm: {algorithm!r}")
    if request.k > 1 and algorithm not in {"dijkstra", "yen"}:
        return _fail(graph, algorithm, "invalid_input", "k_not_supported_for_algorithm", f"k>1 not supported for {algorithm}")
    if not graph.edges:
        return _fail(graph, algorithm, "no_allowed_edges", "EVIDENCE_UNVERIFIED", "graph has no allowed edges (fail-closed)")
    if request.source not in graph.outgoing:
        code = "source_outside_profile" if graph.mode is not None else "source_not_found"
        return _fail(graph, algorithm, "invalid_input", code, f"source {request.source!r} not in graph")
    if request.target not in graph.outgoing:
        code = "target_outside_profile" if graph.mode is not None else "target_not_found"
        return _fail(graph, algorithm, "invalid_input", code, f"target {request.target!r} not in graph")

    warnings: list[str] = []
    if request.objective == "fastest":
        warnings.append(FASTEST_WARNING)

    avoid_area = request.options.get("avoid_area")
    if isinstance(avoid_area, Mapping) and avoid_area.get("type") == "Polygon":
        coords_rings = avoid_area.get("coordinates")
        if isinstance(coords_rings, Sequence) and coords_rings and len(coords_rings[0]) >= 4:
            rings = [[(float(pt[0]), float(pt[1])) for pt in r] for r in coords_rings if len(r) >= 4]
            outer_ring = rings[0]
            hole_rings = rings[1:]

            def _point_in_ring(lon: float, lat: float, ring: Sequence[tuple[float, float]]) -> bool:
                inside = False
                n = len(ring)
                j = n - 1
                for i in range(n):
                    xi, yi = ring[i]
                    xj, yj = ring[j]
                    if ((yi > lat) != (yj > lat)) and (lon < (xj - xi) * (lat - yi) / ((yj - yi) or 1e-18) + xi):
                        inside = not inside
                    j = i
                return inside

            def _in_polygon(lon: float, lat: float) -> bool:
                if not _point_in_ring(lon, lat, outer_ring):
                    return False
                return not any(_point_in_ring(lon, lat, hole) for hole in hole_rings)

            def _orient(p: tuple[float, float], q: tuple[float, float], r: tuple[float, float]) -> float:
                return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

            def _on_seg(p: tuple[float, float], q: tuple[float, float], r: tuple[float, float]) -> bool:
                return (
                    min(p[0], r[0]) - 1e-12 <= q[0] <= max(p[0], r[0]) + 1e-12
                    and min(p[1], r[1]) - 1e-12 <= q[1] <= max(p[1], r[1]) + 1e-12
                )

            def _segments_intersect(
                a: tuple[float, float], b: tuple[float, float], c: tuple[float, float], d: tuple[float, float]
            ) -> bool:
                o1, o2 = _orient(a, b, c), _orient(a, b, d)
                o3, o4 = _orient(c, d, a), _orient(c, d, b)
                if (o1 > 0) != (o2 > 0) and (o3 > 0) != (o4 > 0):
                    return True
                if abs(o1) <= 1e-12 and _on_seg(a, c, b):
                    return True
                if abs(o2) <= 1e-12 and _on_seg(a, d, b):
                    return True
                if abs(o3) <= 1e-12 and _on_seg(c, a, d):
                    return True
                if abs(o4) <= 1e-12 and _on_seg(c, b, d):
                    return True
                return False

            def _edge_hits_polygon(edge: RoutingEdge) -> bool:
                pts: list[tuple[float, float]]
                if edge.geometry and len(edge.geometry) >= 2:
                    pts = [(float(p[0]), float(p[1])) for p in edge.geometry]
                else:
                    cu = graph.coords.get(edge.from_node)
                    cv = graph.coords.get(edge.to_node)
                    if cu is None or cv is None:
                        return False
                    pts = [cu, cv]
                for pt in pts:
                    if _in_polygon(pt[0], pt[1]):
                        return True
                for i in range(len(pts) - 1):
                    a, b = pts[i], pts[i + 1]
                    for ring in rings:
                        for j in range(len(ring) - 1):
                            if _segments_intersect(a, b, ring[j], ring[j + 1]):
                                return True
                return False

            kept_edges = {}
            removed = 0
            for eid, edge in graph.edges.items():
                if _edge_hits_polygon(edge):
                    removed += 1
                else:
                    kept_edges[eid] = edge
            if removed:
                out_map: dict[str, list[RoutingEdge]] = {nid: [] for nid in graph.nodes}
                in_map: dict[str, list[RoutingEdge]] = {nid: [] for nid in graph.nodes}
                for edge in kept_edges.values():
                    out_map.setdefault(edge.from_node, []).append(edge)
                    in_map.setdefault(edge.to_node, []).append(edge)
                graph = RoutingGraph(
                    dataset_id=graph.dataset_id,
                    snapshot_id=graph.snapshot_id,
                    nodes=graph.nodes,
                    edges=kept_edges,
                    outgoing={k: tuple(v) for k, v in out_map.items()},
                    incoming={k: tuple(v) for k, v in in_map.items()},
                    coords=graph.coords,
                    crs=graph.crs,
                    mode=graph.mode,
                )
                warnings.append(f"f3_avoid_area: excluded {removed} edges")

    effective_algo = "yen" if (request.k > 1 and algorithm == "dijkstra") else algorithm

    if request.source == request.target:
        item = _make_route_item(graph, (request.source,), (), request.objective, cost_override=0.0)
        return RouteResult(
            status="ok",
            reason="",
            message="",
            algorithm=effective_algo,
            graph_version=graph.graph_version,
            snapshot_id=graph.snapshot_id,
            routes=(item,),
            warnings=tuple(warnings),
            search_trace=_trace(effective_algo, request.objective, SearchStats()),
        )

    if effective_algo == "dijkstra":
        dist, pn, pe, stats = _dijkstra_raw(graph, request.source, request.target, request.objective)
        trace = _trace(effective_algo, request.objective, stats)
        if request.target not in dist:
            return _fail(graph, effective_algo, "no_route", "unreachable", "no directed path from source to target", tuple(warnings), search_trace=trace)
        n, e = _reconstruct(pn, pe, request.source, request.target)
        return RouteResult("ok", "", "", effective_algo, graph.graph_version, graph.snapshot_id, (_make_route_item(graph, n, e, request.objective),), stats, tuple(warnings), search_trace=trace)

    if effective_algo == "astar":
        h = heuristic
        if h is None:
            if graph.crs == "EPSG:4326" and graph.coords:
                vmax = float(request.options.get("v_max_mps", DEFAULT_V_MAX_MPS.get(graph.mode or "motorcar", 35.0)))
                if request.objective == "shortest":
                    h = lambda u, t: haversine_m(graph.coords[u], graph.coords[t]) if (u in graph.coords and t in graph.coords) else 0.0
                else:
                    h = lambda u, t: (haversine_m(graph.coords[u], graph.coords[t]) / vmax) if (vmax > 0 and u in graph.coords and t in graph.coords) else 0.0
            else:
                warnings.append("heuristic_fallback: missing EPSG:4326 coords; using h=0")
                h = lambda _u, _t: 0.0
        n_opt, e_opt, _cost, stats = _astar_raw(graph, request.source, request.target, request.objective, h)
        trace = _trace(effective_algo, request.objective, stats)
        if n_opt is None or e_opt is None:
            return _fail(graph, effective_algo, "no_route", "unreachable", "no directed path from source to target", tuple(warnings), search_trace=trace)
        return RouteResult("ok", "", "", effective_algo, graph.graph_version, graph.snapshot_id, (_make_route_item(graph, n_opt, e_opt, request.objective),), stats, tuple(warnings), search_trace=trace)

    if effective_algo == "bidirectional":
        n_opt, e_opt, _cost, stats = _bidirectional_raw(graph, request.source, request.target, request.objective)
        trace = _trace(effective_algo, request.objective, stats)
        if n_opt is None or e_opt is None:
            return _fail(graph, effective_algo, "no_route", "unreachable", "no directed path from source to target", tuple(warnings), search_trace=trace)
        return RouteResult("ok", "", "", effective_algo, graph.graph_version, graph.snapshot_id, (_make_route_item(graph, n_opt, e_opt, request.objective),), stats, tuple(warnings), search_trace=trace)

    if effective_algo == "alt":
        idx = alt_index if (alt_index and alt_index.graph_version == graph.graph_version and alt_index.objective == request.objective) else build_alt_index(graph, request.objective, landmark_count=int(request.options.get("landmark_count", 4)), landmarks=request.options.get("landmarks"))
        n_opt, e_opt, _cost, stats = _astar_raw(graph, request.source, request.target, request.objective, _alt_heuristic(idx))
        stats = SearchStats(
            stats.nodes_popped,
            stats.nodes_settled,
            stats.edges_relaxed,
            stats.elapsed_ms,
            0,
            0,
            idx.preprocessing_elapsed_ms,
            stats.expanded,
            stats.settled,
        )
        trace = _trace(effective_algo, request.objective, stats)
        if n_opt is None or e_opt is None:
            return _fail(graph, effective_algo, "no_route", "unreachable", "no directed path from source to target", tuple(warnings), search_trace=trace)
        return RouteResult("ok", "", "", effective_algo, graph.graph_version, graph.snapshot_id, (_make_route_item(graph, n_opt, e_opt, request.objective),), stats, tuple(warnings), search_trace=trace)

    if effective_algo == "ch":
        ch = ch_index if (ch_index and ch_index.graph_version == graph.graph_version and ch_index.objective == request.objective) else build_ch_index(graph, request.objective)
        edges, _cost, stats = _ch_query(ch, request.source, request.target)
        trace = _trace(effective_algo, request.objective, stats)
        if edges is None:
            return _fail(graph, effective_algo, "no_route", "unreachable", "no directed path from source to target", tuple(warnings), search_trace=trace)
        nodes = [request.source] + [graph.edges[eid].to_node for eid in edges]
        return RouteResult("ok", "", "", effective_algo, graph.graph_version, graph.snapshot_id, (_make_route_item(graph, nodes, edges, request.objective),), stats, tuple(warnings), search_trace=trace)

    if effective_algo == "yen":
        max_ov = request.options.get("max_overlap", DEFAULT_MAX_OVERLAP if request.k > 1 else None)
        if max_ov is not None:
            warnings.append(f"f6_overlap_filter: max_overlap={max_ov} (deterministic policy threshold)")
        paths, stats = _yen_k_shortest(graph, request.source, request.target, request.objective, request.k, max_overlap=max_ov, pool_factor=int(request.options.get("pool_factor", 3)))
        trace = _trace(effective_algo, request.objective, stats)
        if not paths:
            return _fail(graph, effective_algo, "no_route", "unreachable", "no directed path from source to target", tuple(warnings), search_trace=trace)
        if len(paths) < request.k:
            warnings.append(f"k_greater_than_available: requested k={request.k}, found {len(paths)}")
        items = tuple(_make_route_item(graph, pn, pe, request.objective) for pn, pe, _ in paths)
        return RouteResult("ok", "", "", effective_algo, graph.graph_version, graph.snapshot_id, items, stats, tuple(warnings), search_trace=trace)

    # time_dependent (T4)
    if request.objective != "fastest":
        return _fail(graph, effective_algo, "invalid_input", "objective_not_supported", "time_dependent requires objective='fastest'")
    if not request.departure_time:
        return _fail(graph, effective_algo, "invalid_input", "missing_departure_time", "time_dependent requires departure_time")
    try:
        dt = datetime.fromisoformat(request.departure_time)
    except ValueError:
        return _fail(graph, effective_algo, "invalid_input", "invalid_departure_time", f"bad ISO timestamp: {request.departure_time!r}")
    if dt.tzinfo is not None:
        dt = dt.astimezone(_VN_TZ)
    depart_sec = dt.hour * 3600.0 + dt.minute * 60.0 + dt.second + dt.microsecond / 1_000_000.0
    prof_key = graph.mode or "motorcar"
    prof = DEFAULT_TIME_PROFILES.get(prof_key, DEFAULT_TIME_PROFILES["motorcar"])
    warnings.append(f"time_profile:{prof_key} — {prof['source']}")
    warnings.append(ASSUMPTION_LABEL)
    n_opt, e_opt, travel_s, fifo_ok, stats = time_dependent_search(
        graph,
        request.source,
        request.target,
        depart_sec,
        edge_travel_times=request.options.get("edge_travel_times"),
        time_factor=prof["factor"],
        time_profile=prof.get("profile") if not request.options.get("edge_travel_times") else None,
    )
    trace = _trace(effective_algo, request.objective, stats)
    if not fifo_ok:
        return _fail(graph, effective_algo, "fifo_violation", "FIFO_VIOLATION", "edge travel time violates FIFO assumption", tuple(warnings), search_trace=trace)
    if n_opt is None or e_opt is None:
        return _fail(graph, effective_algo, "no_route", "unreachable", "no directed path from source to target", tuple(warnings), search_trace=trace)
    return RouteResult("ok", "", "", effective_algo, graph.graph_version, graph.snapshot_id, (_make_route_item(graph, n_opt, e_opt, request.objective, cost_override=travel_s),), stats, tuple(warnings), search_trace=trace)


def route_from_package(loaded: Any, request: RouteRequest, **kwargs: Any) -> RouteResult:
    mode = request.mode or "motorcar"
    graph = graph_from_package(loaded, mode)
    return route(graph, request, **kwargs)
