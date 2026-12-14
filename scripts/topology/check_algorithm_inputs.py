#!/usr/bin/env python3
"""Kiểm tra điều kiện đầu vào và fixture tham chiếu cho T1-T6 (Phase 1).

Mỗi fixture trong ``tests/fixtures/routing/`` mô tả graph nhỏ, câu truy vấn và
kết quả mong đợi. Script này KHÔNG cài thuật toán của sản phẩm; nó chỉ:

1. kiểm tra tiền điều kiện của từng thuật toán (trọng số không âm, heuristic
   admissible/consistent, FIFO, thứ tự stop_times, rank/shortcut CH...);
2. tự tính lại lời giải tham chiếu bằng thư viện chuẩn (Dijkstra, A*, simple-path
   enumeration, earliest-arrival) và so với kết quả ghi trong fixture.

Nhờ vậy khi Phase 4 cài T1-T6, cùng bộ fixture này dùng làm oracle/unit test.

    python scripts/topology/check_algorithm_inputs.py
    python scripts/topology/check_algorithm_inputs.py --json docs/reports/t1-t6-fixtures.json
"""

from __future__ import annotations

import argparse
import heapq
import json
import math
import sys
from pathlib import Path
from typing import Any, Callable

EPS = 1e-9
INF = float("inf")


# ---------------------------------------------------------------------------
# Tiện ích graph
# ---------------------------------------------------------------------------


def build_adj(edges: list[dict[str, Any]], weight_key: str = "weight") -> dict[str, list[tuple[str, float]]]:
    adj: dict[str, list[tuple[str, float]]] = {}
    for e in edges:
        adj.setdefault(e["from"], []).append((e["to"], float(e[weight_key])))
        adj.setdefault(e["to"], [])
    return adj


def reverse_adj(adj: dict[str, list[tuple[str, float]]]) -> dict[str, list[tuple[str, float]]]:
    rev: dict[str, list[tuple[str, float]]] = {n: [] for n in adj}
    for u, nbrs in adj.items():
        for v, w in nbrs:
            rev.setdefault(v, []).append((u, w))
    return rev


def dijkstra(adj: dict[str, list[tuple[str, float]]], src: str) -> dict[str, float]:
    dist = {n: INF for n in adj}
    dist[src] = 0.0
    heap: list[tuple[float, str]] = [(0.0, src)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u] + EPS:
            continue
        for v, w in adj.get(u, []):
            nd = d + w
            if nd < dist.get(v, INF) - EPS:
                dist[v] = nd
                heapq.heappush(heap, (nd, v))
    return dist


def dijkstra_path(
    adj: dict[str, list[tuple[str, float]]], src: str, dst: str
) -> tuple[float, list[str]]:
    dist = {n: INF for n in adj}
    prev: dict[str, str | None] = {n: None for n in adj}
    dist[src] = 0.0
    heap: list[tuple[float, str]] = [(0.0, src)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u] + EPS:
            continue
        if u == dst:
            break
        for v, w in adj.get(u, []):
            nd = d + w
            if nd < dist.get(v, INF) - EPS:
                dist[v] = nd
                prev[v] = u
                heapq.heappush(heap, (nd, v))
    if dist[dst] == INF:
        return INF, []
    path: list[str] = []
    cur: str | None = dst
    while cur is not None:
        path.append(cur)
        cur = prev[cur]
    path.reverse()
    return dist[dst], path


def path_cost(adj: dict[str, list[tuple[str, float]]], path: list[str]) -> float:
    total = 0.0
    for a, b in zip(path, path[1:]):
        candidates = [w for v, w in adj.get(a, []) if v == b]
        if not candidates:
            return INF
        total += min(candidates)
    return total


def astar(
    adj: dict[str, list[tuple[str, float]]],
    src: str,
    dst: str,
    h: dict[str, float],
) -> tuple[float, list[str]]:
    g = {n: INF for n in adj}
    g[src] = 0.0
    prev: dict[str, str | None] = {n: None for n in adj}
    closed: set[str] = set()
    heap: list[tuple[float, float, str]] = [(h.get(src, 0.0), 0.0, src)]
    while heap:
        _f, d, u = heapq.heappop(heap)
        if u in closed:
            continue
        closed.add(u)
        if u == dst:
            break
        for v, w in adj.get(u, []):
            nd = d + w
            if nd < g[v] - EPS:
                g[v] = nd
                prev[v] = u
                heapq.heappush(heap, (nd + h.get(v, 0.0), nd, v))
    if g[dst] == INF:
        return INF, []
    path: list[str] = []
    cur: str | None = dst
    while cur is not None:
        path.append(cur)
        cur = prev[cur]
    path.reverse()
    return g[dst], path


# ---------------------------------------------------------------------------
# Kiểm tra từng fixture
# ---------------------------------------------------------------------------


class Checker:
    def __init__(self) -> None:
        self.failures: list[str] = []
        self.notes: list[str] = []

    def check(self, cond: bool, message: str) -> None:
        if not cond:
            self.failures.append(message)

    def close(self, a: float, b: float, tol: float = 1e-6) -> bool:
        return abs(a - b) <= tol


def check_t1(data: dict[str, Any]) -> Checker:
    c = Checker()
    adj = build_adj(data["edges"])
    for e in data["edges"]:
        c.check(e["weight"] >= 0, f"T1: cạnh {e['from']}->{e['to']} có trọng số âm")
    for q in data["queries"]:
        for node in (q["source"], q["target"]):
            c.check(node in adj, f"T1: node {node} không có trong graph")
        dist, path = dijkstra_path(adj, q["source"], q["target"])
        c.check(
            c.close(dist, q["expected_distance"]),
            f"T1: {q['source']}->{q['target']} tính được {dist}, "
            f"mong đợi {q['expected_distance']}",
        )
        c.check(
            path == q["expected_path"],
            f"T1: đường đi {path} khác mong đợi {q['expected_path']}",
        )
        c.check(
            c.close(path_cost(adj, path), q["expected_distance"]),
            f"T1: chi phí đường đi {path} không khớp expected_distance",
        )
        # Đường đi không được chứa đỉnh lặp.
        c.check(len(path) == len(set(path)), f"T1: đường đi {path} có đỉnh lặp")
    return c


def check_t2(data: dict[str, Any]) -> Checker:
    c = Checker()
    adj = build_adj(data["edges"])
    coord = data["nodes"]
    v_max = float(data["v_max"])
    for q in data["queries"]:
        target = q["target"]
        rev = reverse_adj(adj)
        true_dist = dijkstra(rev, target)
        h = {
            n: math.hypot(coord[n]["x"] - coord[target]["x"], coord[n]["y"] - coord[target]["y"])
            / v_max
            for n in adj
        }
        c.check(c.close(h.get(target, -1), 0.0), f"T2: h(goal) != 0 cho target {target}")
        for n in adj:
            if true_dist.get(n, INF) < INF:
                c.check(
                    h.get(n, 0.0) <= true_dist[n] + 1e-9,
                    f"T2: heuristic không admissible tại {n} (h={h.get(n)}, d={true_dist[n]})",
                )
        for e in data["edges"]:
            u, v, w = e["from"], e["to"], float(e["weight"])
            c.check(
                h.get(u, 0.0) <= w + h.get(v, 0.0) + 1e-9,
                f"T2: heuristic không consistent trên {u}->{v}",
            )
        dist, path = astar(adj, q["source"], target, h)
        c.check(
            c.close(dist, q["expected_distance"]),
            f"T2: A* {q['source']}->{target} = {dist}, mong đợi {q['expected_distance']}",
        )
        c.check(path == q["expected_path"], f"T2: A* trả {path}, mong đợi {q['expected_path']}")
    return c


def check_t3(data: dict[str, Any]) -> Checker:
    c = Checker()
    adj = build_adj(data["edges"])
    nodes = set(data["nodes"])
    for e in data["edges"]:
        c.check(e["weight"] >= 0, f"T3: cạnh {e['from']}->{e['to']} có trọng số âm")
    ranks = data["ranks"]
    c.check(set(ranks) == nodes, "T3: rank không phủ đúng tập node")
    c.check(
        len(set(ranks.values())) == len(ranks),
        "T3: rank bị trùng, không phải hoán vị",
    )
    for s in data["shortcuts"]:
        d = dijkstra(adj, s["from"]).get(s["to"], INF)
        c.check(
            c.close(d, s["weight"]),
            f"T3: shortcut {s['from']}->{s['to']} weight {s['weight']} "
            f"nhưng khoảng cách thật là {d}",
        )
    for q in data["queries"]:
        true_dist = dijkstra(adj, q["source"]).get(q["target"], INF)
        c.check(
            c.close(true_dist, q["expected_distance"]),
            f"T3: {q['source']}->{q['target']} = {true_dist}, "
            f"mong đợi {q['expected_distance']}",
        )
        for landmark in data["landmarks"]:
            to_landmark = dijkstra(reverse_adj(adj), landmark)
            d_v = to_landmark.get(q["source"], INF)
            d_t = to_landmark.get(q["target"], INF)
            if d_v < INF and d_t < INF:
                lb = abs(d_v - d_t)
                c.check(
                    lb <= true_dist + 1e-9,
                    f"T3: landmark {landmark} lower bound {lb} > khoảng cách thật {true_dist}",
                )
    return c


def eval_step(points: list[list[float]], t: float) -> float | None:
    """Hàm bậc thang: giá trị tại breakpoint cuối cùng <= t."""
    value = None
    for bp, val in points:
        if bp <= t + EPS:
            value = float(val)
        else:
            break
    return value


def check_fifo(points: list[list[float]], horizon: float) -> int:
    """Đếm số lần arrival(t) giảm khi t tăng (vi phạm FIFO)."""
    prev = None
    violations = 0
    t = 0.0
    while t <= horizon + EPS:
        tt = eval_step(points, t)
        if tt is not None:
            arrival = t + tt
            if prev is not None and arrival < prev - EPS:
                violations += 1
            prev = arrival
        t += 1.0
    return violations


def earliest_arrival_td(
    adj: dict[str, list[tuple[str, list[list[float]]]]],
    src: str,
    depart: float,
) -> dict[str, float]:
    best = {n: INF for n in adj}
    best[src] = depart
    heap: list[tuple[float, str]] = [(depart, src)]
    while heap:
        t, u = heapq.heappop(heap)
        if t > best[u] + EPS:
            continue
        for v, points in adj.get(u, []):
            tt = eval_step(points, t)
            if tt is None:
                continue
            arr = t + tt
            if arr < best.get(v, INF) - EPS:
                best[v] = arr
                heapq.heappush(heap, (arr, v))
    return best


def check_t4(data: dict[str, Any]) -> Checker:
    c = Checker()
    adj: dict[str, list[tuple[str, list[list[float]]]]] = {n: [] for n in data["nodes"]}
    max_break = 0.0
    for e in data["edges"]:
        points = e["travel_time"]
        c.check(all(tt >= 0 for _, tt in points), f"T4: travel time âm trên {e['from']}->{e['to']}")
        c.check(points[0][0] == 0, f"T4: hàm thời gian phải bắt đầu tại 0 trên {e['from']}->{e['to']}")
        max_break = max(max_break, max(bp for bp, _ in points))
        adj.setdefault(e["from"], []).append((e["to"], points))
        violations = check_fifo(points, horizon=max_break + 50)
        c.check(
            violations == 0,
            f"T4: FIFO bị vi phạm trên {e['from']}->{e['to']} ({violations} mẫu)",
        )
        # arrival(t) >= t
        t = 0.0
        while t <= max_break + 50:
            tt = eval_step(points, t)
            if tt is not None:
                c.check(t + tt >= t - EPS, f"T4: arrival < depart trên {e['from']}->{e['to']}")
            t += 5.0
    for e in data.get("fifo_violation_edges", []):
        c.check(e.get("expected_violation", False), "T4: fixture vi phạm FIFO phải đánh dấu expected_violation")
        violations = check_fifo(e["travel_time"], horizon=250)
        c.check(
            violations > 0,
            f"T4: không phát hiện vi phạm FIFO trên phản ví dụ {e['from']}->{e['to']}",
        )
    for q in data["queries"]:
        arr = earliest_arrival_td(adj, q["source"], float(q["depart"]))
        got = arr.get(q["target"], INF)
        c.check(
            c.close(got, q["expected_arrival"]),
            f"T4: depart {q['depart']} {q['source']}->{q['target']} = {got}, "
            f"mong đợi {q['expected_arrival']}",
        )
    return c


def enumerate_simple_paths(
    adj: dict[str, list[tuple[str, float]]], src: str, dst: str
) -> list[tuple[float, list[str]]]:
    results: list[tuple[float, list[str]]] = []

    def dfs(u: str, visited: set[str], path: list[str], cost: float) -> None:
        if u == dst:
            results.append((cost, list(path)))
            return
        for v, w in adj.get(u, []):
            if v in visited:
                continue
            visited.add(v)
            path.append(v)
            dfs(v, visited, path, cost + w)
            path.pop()
            visited.remove(v)

    dfs(src, {src}, [src], 0.0)
    results.sort(key=lambda x: (x[0], x[1]))
    return results


def check_t5(data: dict[str, Any]) -> Checker:
    c = Checker()
    adj = build_adj(data["edges"])
    k = int(data["k"])
    c.check(k >= 1, "T5: k phải >= 1")
    for e in data["edges"]:
        c.check(e["weight"] > 0, f"T5: cạnh {e['from']}->{e['to']} phải có trọng số > 0")
    for q in data["queries"]:
        all_paths = enumerate_simple_paths(adj, q["source"], q["target"])
        expected = q["expected_paths"]
        c.check(
            len(all_paths) >= len(expected),
            f"T5: graph chỉ có {len(all_paths)} đường đơn, cần {len(expected)}",
        )
        for idx, exp in enumerate(expected):
            c.check(
                idx < len(all_paths),
                f"T5: thiếu đường thứ {idx + 1}",
            )
            if idx >= len(all_paths):
                continue
            got_cost, got_path = all_paths[idx]
            c.check(
                got_path == exp["path"],
                f"T5: đường thứ {idx + 1} là {got_path}, mong đợi {exp['path']}",
            )
            c.check(
                c.close(got_cost, exp["cost"]),
                f"T5: chi phí đường thứ {idx + 1} là {got_cost}, mong đợi {exp['cost']}",
            )
            c.check(
                len(got_path) == len(set(got_path)),
                f"T5: đường {got_path} có đỉnh lặp",
            )
        costs = [all_paths[i][0] for i in range(min(k, len(all_paths)))]
        c.check(
            all(a <= b + EPS for a, b in zip(costs, costs[1:])),
            "T5: chi phí các đường không tăng dần",
        )
    return c


def check_t6(data: dict[str, Any]) -> Checker:
    c = Checker()
    stops = set(data["stops"])
    connections: dict[str, list[tuple[float, float, str]]] = {s: [] for s in stops}
    for trip in data["trips"]:
        times = trip["stop_times"]
        for st in times:
            c.check(st["stop"] in stops, f"T6: trip {trip['id']} dùng stop lạ {st['stop']}")
            c.check(st["arr"] >= 0 and st["dep"] >= 0, f"T6: thời gian âm trong trip {trip['id']}")
            c.check(st["dep"] >= st["arr"], f"T6: dep < arr tại {trip['id']}/{st['stop']}")
        for a, b in zip(times, times[1:]):
            c.check(
                b["arr"] >= a["dep"] - EPS,
                f"T6: thời gian không tăng dần trong trip {trip['id']} "
                f"({a['stop']}->{b['stop']})",
            )
            connections.setdefault(a["stop"], []).append(
                (float(a["dep"]), float(b["arr"]), b["stop"])
            )

    def earliest(src: str, depart: float) -> dict[str, float]:
        best = {s: INF for s in stops}
        best[src] = depart
        heap: list[tuple[float, str]] = [(depart, src)]
        while heap:
            t, u = heapq.heappop(heap)
            if t > best[u] + EPS:
                continue
            for dep, arr, v in connections.get(u, []):
                if dep < t - EPS:
                    continue
                if arr < best[v] - EPS:
                    best[v] = arr
                    heapq.heappush(heap, (arr, v))
        return best

    for q in data["queries"]:
        arr = earliest(q["source"], float(q["depart"]))
        got = arr.get(q["target"], INF)
        c.check(
            c.close(got, q["expected_arrival"]),
            f"T6: depart {q['depart']} {q['source']}->{q['target']} = {got}, "
            f"mong đợi {q['expected_arrival']}",
        )
    return c


CHECKS: dict[str, Callable[[dict[str, Any]], Checker]] = {
    "T1": check_t1,
    "T2": check_t2,
    "T3": check_t3,
    "T4": check_t4,
    "T5": check_t5,
    "T6": check_t6,
}


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Kiểm tra fixture đầu vào T1-T6.")
    parser.add_argument(
        "--fixtures",
        type=Path,
        default=Path("tests/fixtures/routing"),
        help="Thư mục chứa fixture JSON",
    )
    parser.add_argument("--json", type=Path, help="Ghi báo cáo JSON")
    args = parser.parse_args(argv)

    files = sorted(args.fixtures.glob("t?_*.json"))
    if not files:
        print(f"FAIL: không tìm thấy fixture trong {args.fixtures}")
        return 1

    report: dict[str, Any] = {"fixtures": [], "failed": 0}
    any_fail = False
    for path in files:
        with path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        name = data.get("fixture", path.stem)
        checker = CHECKS.get(name)
        if checker is None:
            print(f"SKIP {name}: không có hàm kiểm tra")
            continue
        result = checker(data)
        status = "PASS" if not result.failures else "FAIL"
        print(f"{status} {name}: {data.get('title', '')}")
        for msg in result.failures:
            print(f"  - {msg}")
        if result.failures:
            any_fail = True
            report["failed"] += 1
        report["fixtures"].append(
            {
                "file": str(path),
                "fixture": name,
                "title": data.get("title"),
                "status": status,
                "failures": result.failures,
            }
        )

    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Đã ghi: {args.json}")

    print(f"TỔNG: {len(files) - report['failed']}/{len(files)} fixture PASS")
    return 1 if any_fail else 0


if __name__ == "__main__":
    sys.exit(main())
