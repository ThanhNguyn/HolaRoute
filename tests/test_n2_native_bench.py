from __future__ import annotations

import csv
import gzip
import heapq
import json
import os
import random
import shutil
import struct
import subprocess
from pathlib import Path

import numpy as np
import pytest

from benchmarks import run_n2

ROOT = Path(__file__).resolve().parents[1]


def _write_dcsr(path: Path, n: int, edges: list[tuple[int, int, int]]) -> None:
    meta = json.dumps(
        {
            "dataset_id": "test",
            "graph_kind": "test",
            "node_id_mapping": "test",
            "schema_version": "test",
            "source_id": "test",
        },
        separators=(",", ":"),
    ).encode("utf-8")
    ordered = sorted(edges, key=lambda e: e[0])
    offsets = [0] * (n + 1)
    for source, _, _ in ordered:
        offsets[source + 1] += 1
    for i in range(n):
        offsets[i + 1] += offsets[i]
    targets = [edge[1] for edge in ordered]
    weights = [edge[2] for edge in ordered]
    with path.open("wb") as handle:
        handle.write(
            struct.pack("<4sHHQQQ", b"DCSR", 1, 0, n, len(ordered), len(meta))
        )
        handle.write(meta)
        handle.write(struct.pack(f"<{n + 1}Q", *offsets))
        handle.write(struct.pack(f"<{len(targets)}I", *targets))
        handle.write(struct.pack(f"<{len(weights)}q", *weights))


def _oracle(
    n: int,
    edges: list[tuple[int, int, int]],
    source: int,
    target: int,
) -> int | None:
    adjacency: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    for u, v, w in edges:
        adjacency[u].append((v, w))
    dist = [10**18] * n
    dist[source] = 0
    queue: list[tuple[int, int]] = [(0, source)]
    while queue:
        d, u = heapq.heappop(queue)
        if d != dist[u]:
            continue
        if u == target:
            return d
        for v, w in adjacency[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                heapq.heappush(queue, (nd, v))
    return None


def test_native_ch_matches_dijkstra_on_disconnected_random_graph(
    tmp_path: Path,
) -> None:
    compiler = shutil.which("g++")
    if compiler is None:
        pytest.skip("g++ not available")
    rng = random.Random(7)
    n = 40
    edges: list[tuple[int, int, int]] = []
    for _ in range(130):
        u = rng.randrange(n)
        v = rng.randrange(n)
        if u == v:
            continue
        # Node group 0..29 and 30..39 stay disconnected to exercise unreachable.
        if (u < 30) != (v < 30):
            continue
        edges.append((u, v, rng.randint(1, 500)))

    graph_path = tmp_path / "tiny.dcsr"
    _write_dcsr(graph_path, n, edges)
    queries = [(rng.randrange(n), rng.randrange(n)) for _ in range(40)]
    query_path = tmp_path / "queries.tsv"
    query_path.write_text(
        "source\ttarget\ttier\teuclid_raw\n"
        + "\n".join(f"{s}\t{t}\tall\t0" for s, t in queries)
        + "\n",
        encoding="utf-8",
    )
    binary = tmp_path / ("n2_bench.exe" if os.name == "nt" else "n2_bench")
    cmd = [
        compiler,
        "-O3",
        "-std=c++20",
        "-o",
        str(binary),
        str(ROOT / "engine" / "native" / "n2_bench.cpp"),
    ]
    if os.name == "nt":
        cmd.append("-lpsapi")
    subprocess.run(cmd, check=True)
    out_csv = tmp_path / "q.csv"
    out_meta = tmp_path / "meta.json"
    result = subprocess.run(
        [
            str(binary),
            "--graph",
            str(graph_path),
            "--queries",
            str(query_path),
            "--out-queries",
            str(out_csv),
            "--out-meta",
            str(out_meta),
            "--warmup",
            "0",
            "--repeats",
            "1",
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    meta = json.loads(out_meta.read_text(encoding="utf-8"))
    assert meta["mismatches_vs_dijkstra"] == 0
    rows = list(csv.DictReader(out_csv.open("r", encoding="utf-8", newline="")))
    dijkstra = {int(r["source_csr"]) * n + int(r["target_csr"]): r for r in rows if r["algorithm"] == "dijkstra"}
    ch = {int(r["source_csr"]) * n + int(r["target_csr"]): r for r in rows if r["algorithm"] == "ch"}
    for source, target in set(queries):
        key = source * n + target
        expected = _oracle(n, edges, source, target)
        d_cost = None if dijkstra[key]["cost"] == "inf" else int(dijkstra[key]["cost"])
        c_cost = None if ch[key]["cost"] == "inf" else int(ch[key]["cost"])
        assert d_cost == expected
        assert c_cost == expected
        assert ch[key]["mismatch_vs_dijkstra"] == "0"


def test_generate_query_set_stratified_and_unreachable(tmp_path: Path) -> None:
    n = 6
    edges: list[tuple[int, int, int]] = []
    # Node 0 is isolated; nodes 1..5 form a tiny connected component.
    for u in range(1, n):
        for v in range(1, n):
            if u != v:
                edges.append((u, v, 10 * abs(u - v)))
    graph_path = tmp_path / "toy.dcsr"
    _write_dcsr(graph_path, n, edges)
    coords_path = tmp_path / "toy.co.gz"
    with gzip.open(coords_path, "wt", encoding="utf-8") as handle:
        handle.write(f"p aux sp co {n}\n")
        for node in range(n):
            handle.write(f"v {node + 1} {node * 10} {node * 5}\n")

    first = run_n2.generate_query_set(graph_path, coords_path, 9, 20261225)
    second = run_n2.generate_query_set(graph_path, coords_path, 9, 20261225)
    assert first == second
    assert first["reachability"]["strongly_connected"] is False
    assert first["tier_counts"].get("unreachable", 0) >= 1
    assert sum(first["tier_counts"].values()) == 9
    assert len(first["queries"]) == 9
    assert set(first["tier_counts"]) >= {"near", "medium", "far", "unreachable"}
    for query in first["queries"]:
        assert 0 <= query["source_csr"] < n
        assert 0 <= query["target_csr"] < n
        assert query["source_dimacs"] == query["source_csr"] + 1
        assert query["target_dimacs"] == query["target_csr"] + 1
