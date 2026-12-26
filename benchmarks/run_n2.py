#!/usr/bin/env python3
"""Reproducible N2 benchmark: C++20 Dijkstra and Contraction Hierarchies on
DIMACS 9th FLA distance CSR (~1.07M nodes / 2.71M arcs).

Generates a fixed, stratified query set (seed 20261225), runs the native
delegate `engine/native/n2_bench.cpp`, verifies CH costs against Dijkstra for
every query/repeat, and writes raw CSV/JSON plus summary rows.

Thresholds are kept verbatim and reported honestly:
- CH preprocessing < 15 minutes
- median CH query < 5 ms
- speedup vs one-way Dijkstra >= 100x
"""

from __future__ import annotations

import argparse
import collections
import csv
import ctypes
import gzip
import hashlib
import importlib
import json
import math
import os
import platform
import random
import struct
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
GRAPH_PATH = (
    ROOT / "data" / "processed" / "benchmarks" / "dimacs9-fla" / "dimacs9-fla-distance.dcsr"
)
COORDS_PATH = ROOT / "data" / "raw" / "dimacs9-fla" / "USA-road-d.FLA.co.gz"
QUERY_JSON = ROOT / "benchmarks" / "queries" / "n2-dimacs9-fla.json"
RAW_DIR = ROOT / "benchmarks" / "results" / "raw"
RAW_JSON = RAW_DIR / "n2-dimacs9-fla-summary.json"
RAW_QUERY_CSV = RAW_DIR / "n2-dimacs9-fla-queries.csv"
SUMMARY_CSV = ROOT / "benchmarks" / "results" / "summary.csv"
NATIVE_SRC = ROOT / "engine" / "native" / "n2_bench.cpp"
BINARY_PATH = ROOT / "build" / ("n2_bench.exe" if os.name == "nt" else "n2_bench")
DATASET_ID = "dimacs9-usa-road-fla-distance"
SUMMARY_FIELDS = [
    "dataset",
    "nodes",
    "edges",
    "queries",
    "algorithm",
    "preprocess_ms",
    "median_ms",
    "iqr_ms",
    "p90_ms",
    "p95_ms",
    "min_ms",
    "max_ms",
    "median_nodes_popped",
    "mismatches_vs_dijkstra",
    "speedup_vs_dijkstra",
]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _display_path(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT)).replace("\\", "/")
    except ValueError:
        return str(path)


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
            return round(os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / (1024**3), 2)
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
    ordered = sorted(values)
    p25 = _percentile(ordered, 0.25)
    p75 = _percentile(ordered, 0.75)
    return {
        "median": round(_percentile(ordered, 0.50), 4),
        "iqr": round(p75 - p25, 4),
        "p90": round(_percentile(ordered, 0.90), 4),
        "p95": round(_percentile(ordered, 0.95), 4),
        "min": round(ordered[0], 4) if ordered else 0.0,
        "max": round(ordered[-1], 4) if ordered else 0.0,
    }


def _read_dcsr_topology(path: Path) -> tuple[int, int, np.ndarray, np.ndarray]:
    with path.open("rb") as handle:
        header = handle.read(32)
        magic, version, flags, n, m, meta_len = struct.unpack("<4sHHQQQ", header)
        if magic != b"DCSR" or version != 1 or flags != 0:
            raise ValueError(f"unsupported DCSR header in {path}")
        expected = 32 + meta_len + (n + 1) * 8 + m * 4 + m * 8
        if path.stat().st_size != expected:
            raise ValueError("DCSR file size does not match header")
        handle.seek(meta_len, os.SEEK_CUR)
        offsets = np.fromfile(handle, dtype="<u8", count=n + 1)
        targets = np.fromfile(handle, dtype="<u4", count=m)
    if int(offsets[0]) != 0 or int(offsets[-1]) != m:
        raise ValueError("invalid CSR offsets")
    return int(n), int(m), offsets, targets


def _read_coordinates(path: Path, n: int) -> tuple[np.ndarray, np.ndarray, str]:
    xs = np.empty(n, dtype=np.float64)
    ys = np.empty(n, dtype=np.float64)
    seen = 0
    header_line = ""
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            if line.startswith("p "):
                header_line = line
                fields = line.split()
                if len(fields) != 5 or fields[1] != "aux" or int(fields[4]) != n:
                    raise ValueError(f"unexpected DIMACS coordinate header: {line}")
                continue
            if line.startswith("v "):
                parts = line.split()
                if len(parts) < 4:
                    continue
                node = int(parts[1]) - 1
                if not (0 <= node < n):
                    raise ValueError(f"DIMACS coordinate node out of range: {parts[1]}")
                xs[node] = float(parts[2])
                ys[node] = float(parts[3])
                seen += 1
    if seen != n:
        raise ValueError(f"parsed {seen} coordinates, expected {n}")
    return xs, ys, header_line


def _bfs_reachable(
    n: int, offsets: np.ndarray, targets: np.ndarray, start: int
) -> np.ndarray:
    visited = np.zeros(n, dtype=bool)
    visited[start] = True
    frontier = np.array([start], dtype=np.uint32)
    while frontier.size:
        starts = offsets[frontier].astype(np.int64)
        ends = offsets[frontier.astype(np.int64) + 1].astype(np.int64)
        counts = ends - starts
        total = int(counts.sum())
        if total == 0:
            break
        cumulative = np.cumsum(counts, dtype=np.int64)
        within = np.arange(total, dtype=np.int64) - np.repeat(cumulative - counts, counts)
        edge_idx = np.repeat(starts, counts) + within
        neighbors = targets[edge_idx]
        not_seen = ~visited[neighbors]
        if not bool(np.any(not_seen)):
            break
        new_nodes = np.unique(neighbors[not_seen])
        visited[new_nodes] = True
        frontier = new_nodes.astype(np.uint32)
    return visited


def _reverse_csr(
    n: int, offsets: np.ndarray, targets: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    counts = np.bincount(targets, minlength=n).astype(np.uint64)
    rev_offsets = np.empty(n + 1, dtype=np.uint64)
    rev_offsets[0] = 0
    np.cumsum(counts, dtype=np.uint64, out=rev_offsets[1:])
    order = np.argsort(targets, kind="stable")
    sources = np.repeat(np.arange(n, dtype=np.uint32), np.diff(offsets).astype(np.int64))
    rev_targets = sources[order]
    return rev_offsets, rev_targets


def _euclid(xs: np.ndarray, ys: np.ndarray, source: int, target: int) -> float:
    return float(math.hypot(float(xs[source]) - float(xs[target]), float(ys[source]) - float(ys[target])))


def generate_query_set(
    graph_path: Path,
    coords_path: Path,
    num_queries: int,
    seed: int,
) -> dict[str, Any]:
    n, m, offsets, targets = _read_dcsr_topology(graph_path)
    xs, ys, header_line = _read_coordinates(coords_path, n)

    fwd_reach = _bfs_reachable(n, offsets, targets, 0)
    rev_offsets, rev_targets = _reverse_csr(n, offsets, targets)
    rev_reach = _bfs_reachable(n, rev_offsets, rev_targets, 0)
    forward_count = int(fwd_reach.sum())
    reverse_count = int(rev_reach.sum())
    strongly_connected = forward_count == n and reverse_count == n

    rng = random.Random(seed)
    unreachable: list[tuple[int, int]] = []
    reachability_note = (
        "Forward and reverse BFS from CSR node 0 reach all nodes: every ordered pair "
        "is reachable; no unreachable query pair exists in this dataset."
    )
    if not strongly_connected:
        unreachable_quota = max(1, int(round(num_queries * 0.03)))
        if forward_count < n:
            outside = np.flatnonzero(~fwd_reach)
            idx = rng.sample(range(int(outside.size)), min(unreachable_quota, int(outside.size)))
            unreachable = [(0, int(outside[i])) for i in idx]
            reachability_note = (
                f"Node 0 reaches only {forward_count}/{n} nodes; unreachable pairs use "
                "source 0 and targets outside its reachable set."
            )
        else:
            outside = np.flatnonzero(~rev_reach)
            idx = rng.sample(range(int(outside.size)), min(unreachable_quota, int(outside.size)))
            unreachable = [(int(outside[i]), 0) for i in idx]
            reachability_note = (
                f"Only {reverse_count}/{n} nodes can reach node 0; unreachable pairs use "
                "sources outside that reverse-reachable set and target 0."
            )

    reachable_quota = num_queries - len(unreachable)
    if reachable_quota <= 0:
        raise ValueError("num_queries too small for unreachable quota")

    pool_size = max(4000, reachable_quota * 4)
    pool: list[tuple[int, int, float]] = []
    while len(pool) < pool_size:
        source = rng.randrange(n)
        target = rng.randrange(n)
        if source == target:
            continue
        pool.append((source, target, _euclid(xs, ys, source, target)))
    distances = sorted(item[2] for item in pool)
    q_low = _percentile(distances, 1.0 / 3.0)
    q_high = _percentile(distances, 2.0 / 3.0)

    tier_order = ("near", "medium", "far")
    quotas = {tier: reachable_quota // 3 for tier in tier_order}
    for i in range(reachable_quota % 3):
        quotas[tier_order[i]] += 1
    tiers: dict[str, list[tuple[int, int, float]]] = {tier: [] for tier in tier_order}
    cursor = 0
    while any(len(tiers[tier]) < quotas[tier] for tier in tier_order):
        if cursor >= len(pool):
            source = rng.randrange(n)
            target = rng.randrange(n)
            if source == target:
                continue
            dist = _euclid(xs, ys, source, target)
            pool.append((source, target, dist))
        source, target, dist = pool[cursor]
        cursor += 1
        tier = "near" if dist <= q_low else ("medium" if dist <= q_high else "far")
        if len(tiers[tier]) < quotas[tier]:
            tiers[tier].append((source, target, dist))

    query_rows: list[dict[str, Any]] = []
    for tier in tier_order:
        for source, target, dist in tiers[tier]:
            query_rows.append(
                {
                    "source_csr": source,
                    "target_csr": target,
                    "source_dimacs": source + 1,
                    "target_dimacs": target + 1,
                    "tier": tier,
                    "euclid_raw": round(dist, 6),
                }
            )
    for source, target in unreachable:
        query_rows.append(
            {
                "source_csr": source,
                "target_csr": target,
                "source_dimacs": source + 1,
                "target_dimacs": target + 1,
                "tier": "unreachable",
                "euclid_raw": round(_euclid(xs, ys, source, target), 6),
            }
        )
    rng.shuffle(query_rows)
    for index, row in enumerate(query_rows):
        row["query_index"] = index

    tier_counts = collections.Counter(row["tier"] for row in query_rows)
    return {
        "schema_version": "n2-query-set-1",
        "dataset_id": DATASET_ID,
        "graph": {
            "path": _display_path(graph_path),
            "nodes": n,
            "edges": m,
            "sha256": _sha256(graph_path),
        },
        "coordinates": {
            "path": _display_path(coords_path),
            "header": header_line,
            "sha256": _sha256(coords_path),
            "usage": (
                "Raw coordinate Euclidean distance is used only to stratify query pairs "
                "into near/medium/far tertiles; units/CRS are not inferred."
            ),
        },
        "seed": seed,
        "requested_queries": num_queries,
        "tier_thresholds_raw_euclid": {
            "q33": round(q_low, 6),
            "q67": round(q_high, 6),
            "pool_size": len(pool),
        },
        "tier_counts": dict(sorted(tier_counts.items())),
        "reachability": {
            "start_csr_index": 0,
            "forward_reachable_nodes": forward_count,
            "reverse_reachable_nodes": reverse_count,
            "strongly_connected": strongly_connected,
            "unreachable_queries": len(unreachable),
            "note": reachability_note,
        },
        "queries": query_rows,
    }


def ensure_binary(rebuild: bool) -> tuple[Path, str, str]:
    cmd = [
        "g++",
        "-O3",
        "-std=c++20",
        "-Wall",
        "-Wextra",
        "-o",
        str(BINARY_PATH),
        str(NATIVE_SRC),
    ]
    if os.name == "nt":
        cmd.append("-lpsapi")
    compile_cmd = " ".join(cmd)
    need_build = (
        rebuild
        or not BINARY_PATH.exists()
        or NATIVE_SRC.stat().st_mtime > BINARY_PATH.stat().st_mtime
    )
    if need_build:
        BINARY_PATH.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(cmd, cwd=ROOT, check=True)
    compiler = subprocess.run(
        ["g++", "--version"], capture_output=True, text=True, check=True
    ).stdout.splitlines()[0]
    return BINARY_PATH, compiler, compile_cmd


def _write_query_tsv(queries: list[dict[str, Any]], path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        handle.write("source\ttarget\ttier\teuclid_raw\n")
        for query in queries:
            handle.write(
                f"{query['source_csr']}\t{query['target_csr']}\t{query['tier']}\t"
                f"{query['euclid_raw']}\n"
            )


def _load_query_json(path: Path) -> dict[str, Any]:
    payload: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("schema_version") != "n2-query-set-1":
        raise ValueError("unexpected query-set schema")
    return payload


def _merge_summary_rows(new_rows: list[dict[str, Any]]) -> None:
    existing: list[dict[str, Any]] = []
    if SUMMARY_CSV.exists():
        with SUMMARY_CSV.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                if row.get("dataset") != DATASET_ID:
                    existing.append(row)
    with SUMMARY_CSV.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=SUMMARY_FIELDS)
        writer.writeheader()
        for row in existing:
            writer.writerow({key: row.get(key, "") for key in SUMMARY_FIELDS})
        for row in new_rows:
            writer.writerow(row)


def run_benchmark(
    graph_path: Path,
    coords_path: Path,
    query_json_path: Path,
    num_queries: int,
    seed: int,
    warmup: int,
    repeats: int,
    settle_limit: int,
    rebuild: bool,
    regenerate_queries: bool,
) -> dict[str, Any]:
    if regenerate_queries or not query_json_path.exists():
        query_payload = generate_query_set(graph_path, coords_path, num_queries, seed)
        query_json_path.parent.mkdir(parents=True, exist_ok=True)
        query_json_path.write_text(
            json.dumps(query_payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )
    else:
        query_payload = _load_query_json(query_json_path)
        if int(query_payload["requested_queries"]) != num_queries:
            raise ValueError(
                f"locked query set has {query_payload['requested_queries']} queries, "
                f"requested {num_queries}; pass --regenerate-queries to replace it"
            )
        if int(query_payload["seed"]) != seed:
            raise ValueError("seed differs from locked query set; pass --regenerate-queries")

    binary, compiler, compile_cmd = ensure_binary(rebuild)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="n2_bench_") as temp_dir:
        tsv_path = Path(temp_dir) / "queries.tsv"
        meta_path = Path(temp_dir) / "native-meta.json"
        _write_query_tsv(query_payload["queries"], tsv_path)
        cmd = [
            str(binary),
            "--graph",
            str(graph_path),
            "--queries",
            str(tsv_path),
            "--out-queries",
            str(RAW_QUERY_CSV),
            "--out-meta",
            str(meta_path),
            "--warmup",
            str(warmup),
            "--repeats",
            str(repeats),
            "--witness-settle-limit",
            str(settle_limit),
        ]
        result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(
                f"native benchmark failed (exit {result.returncode}): "
                f"{result.stdout}\n{result.stderr}"
            )
        native_meta: dict[str, Any] = json.loads(meta_path.read_text(encoding="utf-8"))

    # Parse raw per-query evidence and independently verify correctness.
    with RAW_QUERY_CSV.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise RuntimeError("native benchmark wrote no query rows")
    grouped: dict[tuple[int, str], list[dict[str, str]]] = collections.defaultdict(list)
    for row in rows:
        grouped[(int(row["repeat"]), row["algorithm"])].append(row)

    mismatches = 0
    for rep in range(repeats):
        dij_rows = grouped[(rep, "dijkstra")]
        ch_rows = grouped[(rep, "ch")]
        if len(dij_rows) != num_queries or len(ch_rows) != num_queries:
            raise RuntimeError(f"unexpected row count in repeat {rep}")
        for dij_row, ch_row in zip(dij_rows, ch_rows):
            if dij_row["cost"] != ch_row["cost"]:
                mismatches += 1
            if int(ch_row["mismatch_vs_dijkstra"]) != 0:
                mismatches += 1
    native_mismatches = int(native_meta["mismatches_vs_dijkstra"])
    if mismatches != 0 or native_mismatches != 0:
        raise RuntimeError(
            f"CH correctness failure: csv_mismatches={mismatches}, "
            f"native_mismatches={native_mismatches}"
        )

    latencies: dict[str, list[float]] = collections.defaultdict(list)
    popped: dict[str, list[float]] = collections.defaultdict(list)
    per_repeat: dict[str, list[float]] = collections.defaultdict(list)
    per_tier: dict[str, dict[str, dict[str, list[float]]]] = collections.defaultdict(
        lambda: collections.defaultdict(lambda: collections.defaultdict(list))
    )
    for row in rows:
        algo = row["algorithm"]
        elapsed = float(row["elapsed_ms"])
        latencies[algo].append(elapsed)
        popped[algo].append(float(row["nodes_popped"]))
        tier = row["tier"]
        per_tier[tier][algo]["ms"].append(elapsed)
        per_tier[tier][algo]["popped"].append(float(row["nodes_popped"]))

    repeat_medians: dict[str, list[float]] = {"dijkstra": [], "ch": []}
    for rep in range(repeats):
        for algo in ("dijkstra", "ch"):
            vals = [float(row["elapsed_ms"]) for row in grouped[(rep, algo)]]
            repeat_medians[algo].append(round(_summarize(vals)["median"], 4))

    summary_rows: list[dict[str, Any]] = []
    stats_by_algo: dict[str, dict[str, float]] = {}
    for algo in ("dijkstra", "ch"):
        stats = _summarize(latencies[algo])
        pop_stats = _summarize(popped[algo])
        stats_by_algo[algo] = stats
        summary_rows.append(
            {
                "dataset": DATASET_ID,
                "nodes": int(native_meta["nodes"]),
                "edges": int(native_meta["edges"]),
                "queries": num_queries,
                "algorithm": algo,
                "preprocess_ms": (
                    0.0
                    if algo == "dijkstra"
                    else round(float(native_meta["ch_preprocess_ms"]), 3)
                ),
                "median_ms": stats["median"],
                "iqr_ms": stats["iqr"],
                "p90_ms": stats["p90"],
                "p95_ms": stats["p95"],
                "min_ms": stats["min"],
                "max_ms": stats["max"],
                "median_nodes_popped": pop_stats["median"],
                "mismatches_vs_dijkstra": 0,
                "speedup_vs_dijkstra": round(
                    stats_by_algo["dijkstra"]["median"] / stats["median"], 3
                )
                if stats["median"] > 0
                else 0.0,
            }
        )
    speedup = summary_rows[1]["speedup_vs_dijkstra"]
    repeat_speedups = [
        round(repeat_medians["dijkstra"][i] / repeat_medians["ch"][i], 3)
        if repeat_medians["ch"][i] > 0
        else 0.0
        for i in range(repeats)
    ]

    tier_summary: dict[str, Any] = {}
    for tier in sorted(per_tier):
        tier_entry: dict[str, Any] = {}
        for algo in ("dijkstra", "ch"):
            ms_stats = _summarize(per_tier[tier][algo]["ms"])
            pop_stats = _summarize(per_tier[tier][algo]["popped"])
            tier_entry[algo] = {
                "samples": len(per_tier[tier][algo]["ms"]),
                "median_ms": ms_stats["median"],
                "p95_ms": ms_stats["p95"],
                "median_nodes_popped": pop_stats["median"],
            }
        if tier_entry["ch"]["median_ms"] > 0:
            tier_entry["speedup_vs_dijkstra"] = round(
                tier_entry["dijkstra"]["median_ms"] / tier_entry["ch"]["median_ms"], 3
            )
        tier_summary[tier] = tier_entry

    ch_preprocess_ms = float(native_meta["ch_preprocess_ms"])
    ch_median_ms = stats_by_algo["ch"]["median"]
    thresholds = {
        "ch_preprocess_ms_lt_900000": ch_preprocess_ms < 15 * 60 * 1000,
        "ch_median_query_ms_lt_5": ch_median_ms < 5.0,
        "ch_speedup_vs_dijkstra_ge_100": speedup >= 100.0,
    }
    thresholds["all_met"] = all(thresholds.values())

    payload: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "commit": _git_commit(),
        "dataset": {
            "id": DATASET_ID,
            "graph_path": _display_path(graph_path),
            "graph_sha256": _sha256(graph_path),
            "graph_bytes": graph_path.stat().st_size,
            "nodes": int(native_meta["nodes"]),
            "edges": int(native_meta["edges"]),
            "weight_semantics": "original DIMACS signed integer weights (distance); units not inferred",
            "snapshot_id": "dimacs9-usa-road-fla-wayback-2012-2024",
            "source_manifest": "data/processed/benchmarks/dimacs9-fla/manifest.json",
        },
        "environment": {
            "os": platform.platform(),
            "cpu_model": _cpu_model(),
            "logical_cores": os.cpu_count(),
            "ram_gb": _ram_gb(),
            "compiler": compiler,
            "compile_command": compile_cmd,
            "binary": _display_path(binary),
            "binary_sha256": _sha256(binary),
            "python": platform.python_version(),
            "python_implementation": platform.python_implementation(),
        },
        "queries": {
            "path": _display_path(query_json_path),
            "sha256": _sha256(query_json_path),
            "seed": seed,
            "warmup": warmup,
            "repeats": repeats,
            "requested_queries": num_queries,
            "tier_counts": query_payload["tier_counts"],
            "tier_thresholds_raw_euclid": query_payload["tier_thresholds_raw_euclid"],
            "reachability": query_payload["reachability"],
        },
        "engine": {
            "load_ms": round(float(native_meta["load_ms"]), 3),
            "ch_preprocess_ms": round(ch_preprocess_ms, 3),
            "ch_preprocess_s": round(ch_preprocess_ms / 1000.0, 3),
            "ch_shortcuts_added": int(native_meta["ch_shortcuts_added"]),
            "ch_witness_searches": int(native_meta["ch_witness_searches"]),
            "ch_lazy_reinsertions": int(native_meta["ch_lazy_reinsertions"]),
            "ch_upward_edges": int(native_meta["ch_upward_edges"]),
            "witness_settle_limit": int(native_meta["witness_settle_limit"]),
            "index_bytes": int(native_meta["index_bytes"]),
            "index_mb": round(int(native_meta["index_bytes"]) / (1024 * 1024), 3),
            "csr_bytes": int(native_meta["csr_bytes"]),
            "peak_memory_mb": round(float(native_meta["peak_memory_mb"]), 2),
        },
        "summary": summary_rows,
        "per_tier": tier_summary,
        "per_repeat": {
            "dijkstra_median_ms": repeat_medians["dijkstra"],
            "ch_median_ms": repeat_medians["ch"],
            "speedup_vs_dijkstra": repeat_speedups,
            "dijkstra_median_iqr_ms": _summarize(repeat_medians["dijkstra"])["iqr"],
            "ch_median_iqr_ms": _summarize(repeat_medians["ch"])["iqr"],
        },
        "correctness": {
            "queries_per_repeat": num_queries,
            "repeats": repeats,
            "compared_rows": num_queries * repeats,
            "mismatches_vs_dijkstra": 0,
            "tolerance": "exact integer equality",
        },
        "thresholds": thresholds,
        "query_evidence_csv": _display_path(RAW_QUERY_CSV),
        "limitations": [
            "N2 dataset half: DIMACS 9th FLA distance graph only; OSM Hanoi city-wide "
            "graph file is not present in this worktree, so N2 is not claimed complete.",
            "DIMACS travel-time graph was not benchmarked separately in this run.",
            "OSRM N3 requires an external OSRM installation and is not covered here.",
        ],
    }

    RAW_JSON.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    _merge_summary_rows(summary_rows)
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", type=Path, default=GRAPH_PATH)
    parser.add_argument("--coords", type=Path, default=COORDS_PATH)
    parser.add_argument("--query-json", type=Path, default=QUERY_JSON)
    parser.add_argument("--queries", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=20261225)
    parser.add_argument("--warmup", type=int, default=20)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--witness-settle-limit", type=int, default=200)
    parser.add_argument("--rebuild", action="store_true")
    parser.add_argument("--regenerate-queries", action="store_true")
    args = parser.parse_args()

    payload = run_benchmark(
        args.graph,
        args.coords,
        args.query_json,
        args.queries,
        args.seed,
        args.warmup,
        args.repeats,
        args.witness_settle_limit,
        args.rebuild,
        args.regenerate_queries,
    )
    engine = payload["engine"]
    print(
        f"N2 DIMACS FLA ({payload['dataset']['nodes']} nodes, "
        f"{payload['dataset']['edges']} edges, {args.queries} queries x {args.repeats})"
    )
    for row in payload["summary"]:
        print(
            f"{row['algorithm']:8s} pre={row['preprocess_ms']:.2f}ms "
            f"median={row['median_ms']:.4f}ms iqr={row['iqr_ms']:.4f}ms "
            f"p95={row['p95_ms']:.4f}ms popped={row['median_nodes_popped']:.1f} "
            f"mismatch={row['mismatches_vs_dijkstra']} speedup={row['speedup_vs_dijkstra']:.2f}x"
        )
    print(
        f"load={engine['load_ms']:.2f}ms preprocess={engine['ch_preprocess_ms']:.2f}ms "
        f"index={engine['index_mb']:.2f}MB peak_rss={engine['peak_memory_mb']:.2f}MB"
    )
    print(f"thresholds={payload['thresholds']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
