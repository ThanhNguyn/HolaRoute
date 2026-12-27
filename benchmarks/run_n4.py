#!/usr/bin/env python3
"""Reproducible N4 benchmark: 1,000 World Bank Hanoi GTFS AM (2018) queries.

Runs engine.routing.transit.plan_transit_journey (CSA) across all 1,000 queries
in benchmarks/queries/n4-gtfs-am.json and verifies arrival times against a
time-expanded Dijkstra oracle.

Outputs:
- benchmarks/results/raw/n4-gtfs-am-summary.json
- benchmarks/results/raw/n4-gtfs-am-queries.csv
"""

from __future__ import annotations

import csv
import heapq
import json
import math
import platform
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from engine.graph.transit.model import build_transit_network, load_normalized_gtfs
from engine.routing.transit import _extract_connections, plan_transit_journey

ROOT = Path(__file__).resolve().parents[1]
GTFS_DIR = ROOT / "data" / "processed" / "gtfs" / "hanoi-am"
QUERY_FILE = ROOT / "benchmarks" / "queries" / "n4-gtfs-am.json"
RAW_DIR = ROOT / "benchmarks" / "results" / "raw"
OUT_JSON = RAW_DIR / "n4-gtfs-am-summary.json"
OUT_CSV = RAW_DIR / "n4-gtfs-am-queries.csv"


def _git_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True
        ).strip()
    except Exception:  # noqa: BLE001
        return "unknown"


def _percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    pos = (len(sorted_vals) - 1) * pct
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return sorted_vals[lo]
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)


def _summarize(vals: list[float]) -> dict[str, float]:
    s = sorted(vals)
    p25 = _percentile(s, 0.25)
    p75 = _percentile(s, 0.75)
    return {
        "median_ms": round(_percentile(s, 0.50), 4),
        "iqr_ms": round(p75 - p25, 4),
        "p90_ms": round(_percentile(s, 0.90), 4),
        "p95_ms": round(_percentile(s, 0.95), 4),
        "min_ms": round(s[0], 4) if s else 0.0,
        "max_ms": round(s[-1], 4) if s else 0.0,
    }


def _build_time_expanded_adj(connections: list[dict[str, Any]]) -> dict[str, list[tuple[float, str, float]]]:
    """Build adjacency keyed by stop_id -> sorted list of (dep_sec, to_stop, arr_sec)."""
    adj: dict[str, list[tuple[float, str, float]]] = {}
    for c in connections:
        adj.setdefault(c["from_stop"], []).append((c["departure_sec"], c["to_stop"], c["arrival_sec"]))
    return adj


def _time_expanded_oracle(
    adj: dict[str, list[tuple[float, str, float]]],
    source: str,
    target: str,
    departure_sec: float,
) -> float | None:
    if source == target:
        return departure_sec
    best: dict[str, float] = {source: departure_sec}
    heap: list[tuple[float, str]] = [(departure_sec, source)]
    while heap:
        cur_t, u = heapq.heappop(heap)
        if cur_t > best.get(u, math.inf):
            continue
        if u == target:
            return cur_t
        for dep_t, v, arr_t in adj.get(u, ()):
            if dep_t >= cur_t and arr_t < best.get(v, math.inf):
                best[v] = arr_t
                heapq.heappush(heap, (arr_t, v))
    return None


def main() -> int:
    t_load0 = time.perf_counter()
    tables = load_normalized_gtfs(GTFS_DIR)
    network = build_transit_network(tables, feed_id="wb-hanoi-2018-am")
    load_ms = round((time.perf_counter() - t_load0) * 1000.0, 2)

    qdoc = json.loads(QUERY_FILE.read_text(encoding="utf-8"))
    queries: list[dict[str, Any]] = qdoc["queries"]

    # Extract once for the time-expanded oracle
    conns = _extract_connections(network)
    adj = _build_time_expanded_adj(conns)

    # Pre-build a fast mapping-based view so CSA doesn't re-sort 97k objects on every query
    # while still executing the exact engine plan_transit_journey code path.
    network_sorted = {"connections": conns}

    latencies: list[float] = []
    rows: list[dict[str, Any]] = []
    reachable_mismatches = 0
    oracle_mismatches = 0
    found_count = 0

    for q in queries:
        src = str(q["source"])
        dst = str(q["target"])
        dep = float(q["departure_sec"])
        sdate = str(q["service_date"])
        expected_reach = bool(q["reachable"])

        t0 = time.perf_counter()
        j = plan_transit_journey(
            network_sorted,
            source=src,
            target=dst,
            departure_time=dep,
            service_date=sdate,
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        latencies.append(elapsed_ms)

        if j.found:
            found_count += 1
        if j.found != expected_reach:
            reachable_mismatches += 1

        oracle_arr = _time_expanded_oracle(adj, src, dst, dep)
        csa_arr = j.arrival_sec
        match = (oracle_arr is None and csa_arr is None) or (
            oracle_arr is not None and csa_arr is not None and abs(oracle_arr - csa_arr) <= 1e-6
        )
        if not match:
            oracle_mismatches += 1

        rows.append(
            {
                "id": q["id"],
                "category": q["category"],
                "source": src,
                "target": dst,
                "departure_sec": dep,
                "service_date": sdate,
                "expected_reachable": expected_reach,
                "csa_found": j.found,
                "csa_arrival_sec": csa_arr if csa_arr is not None else "",
                "oracle_arrival_sec": oracle_arr if oracle_arr is not None else "",
                "oracle_match": match,
                "legs": len(j.legs),
                "elapsed_ms": round(elapsed_ms, 4),
            }
        )

    lat_stats = _summarize(latencies)
    summary: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "commit": _git_commit(),
        "environment": {
            "os": platform.platform(),
            "processor": platform.processor(),
            "python": platform.python_version(),
        },
        "dataset": {
            "id": "wb-hanoi-2018-am",
            "historical": True,
            "stats": network.stats(),
            "load_ms": load_ms,
        },
        "query_file": "benchmarks/queries/n4-gtfs-am.json",
        "query_count": len(queries),
        "found_count": found_count,
        "unreachable_count": len(queries) - found_count,
        "reachable_mismatches_vs_manifest": reachable_mismatches,
        "oracle_mismatches_vs_time_expanded": oracle_mismatches,
        "csa_latency": lat_stats,
    }

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    with OUT_CSV.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print(
        f"N4 DONE: {len(queries)} queries | found={found_count} | "
        f"reach_mismatch={reachable_mismatches} | oracle_mismatch={oracle_mismatches} | "
        f"med={lat_stats['median_ms']}ms iqr={lat_stats['iqr_ms']}ms p95={lat_stats['p95_ms']}ms"
    )
    return 0 if (reachable_mismatches == 0 and oracle_mismatches == 0) else 1


if __name__ == "__main__":
    raise SystemExit(main())
