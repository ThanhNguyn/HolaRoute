#!/usr/bin/env python3
"""Reproducible N1 & R8 benchmark harness (synthetic grid, pure Python engine).

Outputs:
- benchmarks/results/summary.csv
- benchmarks/results/raw/n1-synthetic-25x25-summary.json

Clearly labeled as a synthetic grid benchmark (NOT real Hoa Lac access=unknown
and NOT N2 city-wide OSM Hanoi / DIMACS FLA).
"""

from __future__ import annotations

import argparse
import cProfile
import csv
import ctypes
import importlib
import io
import json
import math
import os
import platform
import pstats
import random
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.routing import (  # noqa: E402
    RouteRequest,
    RoutingGraph,
    build_alt_index,
    build_ch_index,
    graph_from_weight_edges,
    route,
)

RESULTS_DIR = ROOT / "benchmarks" / "results"
RAW_DIR = RESULTS_DIR / "raw"
SUMMARY_CSV = RESULTS_DIR / "summary.csv"
RAW_JSON = RAW_DIR / "n1-synthetic-25x25-summary.json"
QUERY_CSV = RAW_DIR / "n1-synthetic-25x25-queries.csv"
TOL = 1e-6


def _git_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True
        ).strip()
    except Exception:  # noqa: BLE001
        return "unknown"


def _cpu_model() -> str:
    if platform.system() == "Windows":
        try:
            winreg = importlib.import_module("winreg")
            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"HARDWARE\DESCRIPTION\System\CentralProcessor\0",
            ) as key:
                return str(winreg.QueryValueEx(key, "ProcessorNameString")[0]).strip()
        except Exception:  # noqa: BLE001
            pass
    return platform.processor() or "unknown"


def _ram_gb() -> float | None:
    try:
        if sys.platform != "win32":
            pages = os.sysconf("SC_PHYS_PAGES")
            size = os.sysconf("SC_PAGE_SIZE")
            return round(pages * size / (1024**3), 2)
        windll = getattr(ctypes, "windll", None)
        if windll is None:
            return None

        class _MemoryStatusEx(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        status = _MemoryStatusEx()
        status.dwLength = ctypes.sizeof(_MemoryStatusEx)
        if windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return round(status.ullTotalPhys / (1024**3), 2)
    except Exception:  # noqa: BLE001
        return None
    return None


def build_synthetic_grid(size: int, seed: int) -> RoutingGraph:
    rng = random.Random(seed)
    nodes: list[str] = []
    coords: dict[str, tuple[float, float]] = {}
    edges: list[dict[str, Any]] = []
    step_m = 100.0

    for r in range(size):
        for c in range(size):
            nid = f"n_{r}_{c}"
            nodes.append(nid)
            coords[nid] = (c * step_m, r * step_m)

    edge_idx = 0
    for r in range(size):
        for c in range(size):
            u = f"n_{r}_{c}"
            for dr, dc in ((0, 1), (1, 0)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < size and 0 <= nc < size:
                    v = f"n_{nr}_{nc}"
                    # Keep edge weight >= Euclidean distance so A* heuristic stays admissible.
                    w_uv = step_m * (1.0 + rng.random() * 0.6)
                    w_vu = step_m * (1.0 + rng.random() * 0.6)
                    edges.append({"id": f"e{edge_idx}", "from": u, "to": v, "length_m": w_uv, "time_s": w_uv / 10.0})
                    edge_idx += 1
                    edges.append({"id": f"e{edge_idx}", "from": v, "to": u, "length_m": w_vu, "time_s": w_vu / 10.0})
                    edge_idx += 1

    return graph_from_weight_edges(
        dataset_id=f"synthetic-grid-{size}x{size}",
        snapshot_id=f"seed-{seed}",
        nodes=nodes,
        edges=edges,
        coords=coords,
        crs="local-meters",
        mode="foot",
    )


def _percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    pos = (len(sorted_vals) - 1) * pct
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return sorted_vals[lo]
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)


def _summarize(values: list[float]) -> dict[str, float]:
    s = sorted(values)
    p25 = _percentile(s, 0.25)
    p75 = _percentile(s, 0.75)
    return {
        "median": round(_percentile(s, 0.50), 4),
        "iqr": round(p75 - p25, 4),
        "p90": round(_percentile(s, 0.90), 4),
        "p95": round(_percentile(s, 0.95), 4),
        "min": round(s[0], 4) if s else 0.0,
        "max": round(s[-1], 4) if s else 0.0,
    }


def _euclidean_heuristic(graph: RoutingGraph) -> Any:
    coords = graph.coords

    def _h(node_id: str, target_id: str) -> float:
        x, y = coords[node_id]
        tx, ty = coords[target_id]
        return math.hypot(tx - x, ty - y)

    return _h


def run_benchmark(size: int, num_queries: int, seed: int, warmup: int) -> dict[str, Any]:
    t_build0 = time.perf_counter()
    graph = build_synthetic_grid(size, seed)
    build_ms = round((time.perf_counter() - t_build0) * 1000.0, 3)

    rng = random.Random(seed + 1)
    pairs = [(rng.choice(graph.nodes), rng.choice(graph.nodes)) for _ in range(num_queries)]
    warmup_pairs = pairs[: min(warmup, len(pairs))]

    # Separate preprocessing timings
    alt_idx = build_alt_index(graph, "shortest", landmark_count=4)
    ch_idx = build_ch_index(graph, "shortest")
    preprocess_ms = {
        "dijkstra": 0.0,
        "astar": 0.0,
        "bidirectional": 0.0,
        "alt": round(alt_idx.preprocessing_elapsed_ms, 3),
        "ch": round(ch_idx.preprocessing_elapsed_ms, 3),
    }

    # Baseline Dijkstra costs for strict N1 correctness checking
    baseline_costs: list[float] = []
    for src, dst in warmup_pairs:
        route(graph, RouteRequest(source=src, target=dst, mode="foot", objective="shortest"), algorithm="dijkstra")

    algos = ("dijkstra", "astar", "bidirectional", "alt", "ch")
    summary_rows: list[dict[str, Any]] = []
    query_rows: list[dict[str, Any]] = []
    dijkstra_median = 0.0

    astar_h = _euclidean_heuristic(graph)
    for algo in algos:
        for src, dst in warmup_pairs:
            h = astar_h if algo == "astar" else None
            route(
                graph,
                RouteRequest(source=src, target=dst, mode="foot", objective="shortest"),
                algorithm=algo,
                heuristic=h,
                alt_index=alt_idx if algo == "alt" else None,
                ch_index=ch_idx if algo == "ch" else None,
            )

        latencies: list[float] = []
        popped_list: list[float] = []
        mismatches = 0
        for idx, (src, dst) in enumerate(pairs):
            h = astar_h if algo == "astar" else None
            t0 = time.perf_counter()
            res = route(
                graph,
                RouteRequest(source=src, target=dst, mode="foot", objective="shortest"),
                algorithm=algo,
                heuristic=h,
                alt_index=alt_idx if algo == "alt" else None,
                ch_index=ch_idx if algo == "ch" else None,
            )
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            latencies.append(elapsed_ms)
            popped_list.append(float(res.search_stats.nodes_popped))
            cost = res.routes[0].cost if res.routes else math.inf
            if algo == "dijkstra":
                baseline_costs.append(cost)
                is_mismatch = False
            else:
                is_mismatch = abs(cost - baseline_costs[idx]) > TOL
                if is_mismatch:
                    mismatches += 1
            query_rows.append(
                {
                    "algorithm": algo,
                    "source": src,
                    "target": dst,
                    "mode": "foot",
                    "objective": "shortest",
                    "status": res.status,
                    "cost": cost,
                    "nodes_popped": res.search_stats.nodes_popped,
                    "nodes_settled": res.search_stats.nodes_settled,
                    "edges_relaxed": res.search_stats.edges_relaxed,
                    "elapsed_ms": round(elapsed_ms, 4),
                    "mismatch_vs_dijkstra": int(is_mismatch),
                }
            )

        lat_stats = _summarize(latencies)
        pop_stats = _summarize(popped_list)
        if algo == "dijkstra":
            dijkstra_median = lat_stats["median"]
        speedup = round(dijkstra_median / lat_stats["median"], 3) if lat_stats["median"] > 0 else 0.0
        summary_rows.append(
            {
                "dataset": graph.dataset_id,
                "nodes": len(graph.nodes),
                "edges": len(graph.edges),
                "queries": num_queries,
                "algorithm": algo,
                "preprocess_ms": preprocess_ms[algo],
                "median_ms": lat_stats["median"],
                "iqr_ms": lat_stats["iqr"],
                "p90_ms": lat_stats["p90"],
                "p95_ms": lat_stats["p95"],
                "min_ms": lat_stats["min"],
                "max_ms": lat_stats["max"],
                "median_nodes_popped": pop_stats["median"],
                "mismatches_vs_dijkstra": mismatches,
                "speedup_vs_dijkstra": speedup,
            }
        )

    # R8 before/after: rebuilding ALT index per query vs reusing prebuilt ALT index (100 queries x 3 repeats)
    sample_pairs = pairs[:100]
    before_runs: list[float] = []
    after_runs: list[float] = []
    for _ in range(3):
        t_before0 = time.perf_counter()
        for src, dst in sample_pairs:
            tmp_alt = build_alt_index(graph, "shortest", landmark_count=4)
            route(graph, RouteRequest(source=src, target=dst, mode="foot", objective="shortest"), algorithm="alt", alt_index=tmp_alt)
        before_runs.append(round((time.perf_counter() - t_before0) * 1000.0, 3))

        t_after0 = time.perf_counter()
        for src, dst in sample_pairs:
            route(graph, RouteRequest(source=src, target=dst, mode="foot", objective="shortest"), algorithm="alt", alt_index=alt_idx)
        after_runs.append(round((time.perf_counter() - t_after0) * 1000.0, 3))
    before_stats = _summarize(before_runs)
    after_stats = _summarize(after_runs)
    before_median = before_stats["median"]
    after_median = after_stats["median"]

    # cProfile snapshot on 200 Dijkstra queries
    profiler = cProfile.Profile()
    profiler.enable()
    for src, dst in pairs[:200]:
        route(graph, RouteRequest(source=src, target=dst, mode="foot", objective="shortest"), algorithm="dijkstra")
    profiler.disable()
    buf = io.StringIO()
    pstats.Stats(profiler, stream=buf).sort_stats("tottime").print_stats(8)
    profile_top = [line.rstrip() for line in buf.getvalue().splitlines() if line.strip()][:12]

    payload: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "commit": _git_commit(),
        "seed": seed,
        "warmup": warmup,
        "environment": {
            "os": platform.platform(),
            "processor": platform.processor(),
            "cpu_model": _cpu_model(),
            "logical_cores": os.cpu_count(),
            "ram_gb": _ram_gb(),
            "python": platform.python_version(),
            "python_implementation": platform.python_implementation(),
        },
        "dataset": {
            "id": graph.dataset_id,
            "kind": "synthetic_grid",
            "nodes": len(graph.nodes),
            "edges": len(graph.edges),
            "build_ms": build_ms,
        },
        "summary": summary_rows,
        "query_evidence_csv": str(QUERY_CSV.relative_to(ROOT)).replace("\\", "/"),
        "r8_alt_index_reuse_100_queries": {
            "repeats": 3,
            "queries_per_repeat": len(sample_pairs),
            "before_rebuild_per_query_runs_ms": before_runs,
            "after_reuse_prebuilt_runs_ms": after_runs,
            "before_rebuild_per_query_median_ms": before_median,
            "after_reuse_prebuilt_median_ms": after_median,
            "before_iqr_ms": before_stats["iqr"],
            "after_iqr_ms": after_stats["iqr"],
            "speedup": round(before_median / after_median, 2) if after_median > 0 else 0.0,
        },
        "cprofile_dijkstra_200_queries_top": profile_top,
    }

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    RAW_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    fieldnames = list(summary_rows[0].keys())
    with SUMMARY_CSV.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(summary_rows)
    with QUERY_CSV.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(query_rows[0].keys()))
        writer.writeheader()
        writer.writerows(query_rows)
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=25)
    parser.add_argument("--queries", type=int, default=10000)
    parser.add_argument("--seed", type=int, default=20261225)
    parser.add_argument("--warmup", type=int, default=50)
    args = parser.parse_args()

    payload = run_benchmark(args.size, args.queries, args.seed, args.warmup)
    for row in payload["summary"]:
        print(
            f"{row['algorithm']:14s} pre={row['preprocess_ms']:8.2f}ms "
            f"med={row['median_ms']:6.3f}ms iqr={row['iqr_ms']:6.3f}ms "
            f"pop={row['median_nodes_popped']:6.1f} mismatch={row['mismatches_vs_dijkstra']} "
            f"speedup={row['speedup_vs_dijkstra']:5.2f}x"
        )
    r8 = payload["r8_alt_index_reuse_100_queries"]
    print(
        f"R8 ALT reuse (100q x 3): {r8['before_rebuild_per_query_median_ms']}ms -> "
        f"{r8['after_reuse_prebuilt_median_ms']}ms ({r8['speedup']}x)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
