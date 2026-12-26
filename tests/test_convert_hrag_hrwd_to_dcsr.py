from __future__ import annotations

import csv
import hashlib
import json
import os
import shutil
import struct
import subprocess
from pathlib import Path

import numpy as np
import pytest

from engine.formats.adjacency import DirectedEdge, write_adjacency
from scripts.convert_hrag_hrwd_to_dcsr import convert, validate_query_mapping

ROOT = Path(__file__).resolve().parents[1]
HRAG_META = {
    "dataset_id": "fixture-osm",
    "snapshot_id": "fixture-snapshot",
    "schema_version": "benchmark-graph-1",
    "crs": "EPSG:4326",
}


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_fixture(
    tmp_path: Path,
    node_ids: list[int],
    edges: list[tuple[int, int, int, int, int, float]],
    *,
    weight_override: list[float] | None = None,
    hrwd_count_override: int | None = None,
    weight_file_extra: bytes = b"",
) -> tuple[Path, Path]:
    """edges entries are (from_node_id, to_node_id, way_id, direction, segment, weight_m)."""
    index = {node_id: position for position, node_id in enumerate(sorted(node_ids))}
    ordered = sorted(
        edges, key=lambda e: (index[e[0]], index[e[1]], e[2], e[3], e[4])
    )
    directed = [
        DirectedEdge(from_node, to_node, way_id, direction, segment)
        for from_node, to_node, way_id, direction, segment, _ in ordered
    ]
    hrag = tmp_path / "fixture.hrag"
    write_adjacency(hrag, node_ids, directed, dict(HRAG_META))
    weights = (
        [weight for *_, weight in ordered] if weight_override is None else weight_override
    )
    values = np.asarray(weights, dtype="<f8")
    hrwd = tmp_path / "fixture.hrwd"
    with hrwd.open("wb") as handle:
        count = len(values) if hrwd_count_override is None else hrwd_count_override
        handle.write(struct.pack("<4sHHQ", b"HRWD", 1, 0, count))
        handle.write(values.tobytes())
        handle.write(weight_file_extra)
    return hrag, hrwd


def _read_dcsr(path: Path):
    with path.open("rb") as handle:
        header = handle.read(32)
        magic, version, flags, n, m, meta_len = struct.unpack("<4sHHQQQ", header)
        meta = json.loads(handle.read(meta_len).decode("utf-8"))
        offsets = np.frombuffer(handle.read((n + 1) * 8), dtype="<u8").copy()
        targets = np.frombuffer(handle.read(m * 4), dtype="<u4").copy()
        weights = np.frombuffer(handle.read(m * 8), dtype="<i8").copy()
    assert path.stat().st_size == 32 + meta_len + (n + 1) * 8 + m * 4 + m * 8
    return magic, version, flags, n, m, meta, offsets, targets, weights


def _sample_edges() -> tuple[list[int], list[tuple[int, int, int, int, int, float]]]:
    node_ids = [10, 20, 30, 500]
    return node_ids, [
        (10, 20, 1, 1, 0, 1.234),
        (20, 10, 1, -1, 0, 1.234),
        (10, 20, 2, 1, 0, 0.5),
        (20, 30, 3, 1, 0, 0.001),
    ]


def test_convert_preserves_directed_bidirectional_parallel_and_isolated(tmp_path: Path) -> None:
    node_ids, edges = _sample_edges()
    hrag, hrwd = _write_fixture(tmp_path, node_ids, edges)
    source_hashes = (_sha(hrag), _sha(hrwd))
    output = tmp_path / "out.dcsr"

    report = convert(hrag, hrwd, output)

    assert report["nodes"] == 4 and report["edges"] == 4
    magic, version, flags, n, m, meta, offsets, targets, weights = _read_dcsr(output)
    assert (magic, version, flags) == (b"DCSR", 1, 0)
    assert (n, m) == (4, 4)
    assert offsets.tolist() == [0, 2, 4, 4, 4]
    assert targets.tolist() == [1, 1, 0, 2]
    assert weights.tolist() == [1234, 500, 1234, 1]
    assert meta["weight_unit"] == "millimetre"
    assert meta["source_weight_unit"] == "metre"
    assert meta["weight_scale"] == 1000
    assert meta["dataset_id"] == "fixture-osm"
    assert meta["source_hrag_sha256"] == source_hashes[0]
    assert meta["source_hrwd_sha256"] == source_hashes[1]
    assert (_sha(hrag), _sha(hrwd)) == source_hashes


def test_single_node_with_no_edges_is_supported(tmp_path: Path) -> None:
    hrag, hrwd = _write_fixture(tmp_path, [7], [])
    output = tmp_path / "single.dcsr"
    convert(hrag, hrwd, output)
    _, _, _, n, m, _, offsets, targets, weights = _read_dcsr(output)
    assert (n, m) == (1, 0)
    assert offsets.tolist() == [0, 0]
    assert targets.tolist() == [] and weights.tolist() == []


def test_empty_graph_is_rejected_without_creating_output(tmp_path: Path) -> None:
    hrag, hrwd = _write_fixture(tmp_path, [], [])
    output = tmp_path / "empty.dcsr"
    with pytest.raises(ValueError, match="empty HRAG graph"):
        convert(hrag, hrwd, output)
    assert not output.exists()


@pytest.mark.parametrize(
    "bad_weight",
    [-1.0, 0.0004, 0.0015, float("nan"), float("inf"), 1e17],
)
def test_invalid_weights_are_rejected(tmp_path: Path, bad_weight: float) -> None:
    edges = [(1, 2, 1, 1, 0, 1.0)]
    hrag, hrwd = _write_fixture(tmp_path, [1, 2], edges, weight_override=[bad_weight])
    output = tmp_path / "bad.dcsr"
    with pytest.raises(ValueError):
        convert(hrag, hrwd, output)
    assert not output.exists()


@pytest.mark.parametrize("good_weight", [0.0, 0.001, 12.345, 1718.728])
def test_millimetre_grid_weights_are_exact(tmp_path: Path, good_weight: float) -> None:
    edges = [(1, 2, 1, 1, 0, good_weight)]
    hrag, hrwd = _write_fixture(tmp_path, [1, 2], edges)
    output = tmp_path / "good.dcsr"
    convert(hrag, hrwd, output)
    *_, weights = _read_dcsr(output)
    assert weights.tolist() == [int(round(good_weight * 1000))]


def test_weight_count_mismatch_is_rejected(tmp_path: Path) -> None:
    edges = [(1, 2, 1, 1, 0, 1.0)]
    hrag, hrwd = _write_fixture(tmp_path, [2, 1], edges, hrwd_count_override=2)
    # Node order in sorted node_ids is [1, 2], so the HRAG is valid; only HRWD count differs.
    with pytest.raises(ValueError, match="does not match HRAG edge count"):
        convert(hrag, hrwd, tmp_path / "mismatch.dcsr")
    assert not (tmp_path / "mismatch.dcsr").exists()


def test_extra_bytes_after_weights_and_bad_hrag_size_are_rejected(tmp_path: Path) -> None:
    edges = [(1, 2, 1, 1, 0, 1.0)]
    hrag, hrwd = _write_fixture(tmp_path, [1, 2], edges, weight_file_extra=b"\x00")
    with pytest.raises(ValueError, match="HRWD file size"):
        convert(hrag, hrwd, tmp_path / "extra.dcsr")

    hrag2, hrwd2 = _write_fixture(tmp_path, [1, 2], edges)
    original = hrag2.read_bytes()
    header = list(struct.unpack("<4sHHQQQ", original[:32]))
    header[3] += 1  # node_count claims one extra node
    hrag2.write_bytes(struct.pack("<4sHHQQQ", *header) + original[32:])
    with pytest.raises(ValueError, match="HRAG file size"):
        convert(hrag2, hrwd2, tmp_path / "badhrag.dcsr")


def test_refuses_to_overwrite_existing_output(tmp_path: Path) -> None:
    node_ids, edges = _sample_edges()
    hrag, hrwd = _write_fixture(tmp_path, node_ids, edges)
    output = tmp_path / "existing.dcsr"
    output.write_bytes(b"keep-me")
    with pytest.raises(FileExistsError):
        convert(hrag, hrwd, output)
    assert output.read_bytes() == b"keep-me"
    assert not list(tmp_path.glob("*.tmp"))


def test_query_mapping_validation(tmp_path: Path) -> None:
    node_ids, edges = _sample_edges()
    hrag, hrwd = _write_fixture(tmp_path, node_ids, edges)
    good_payload = {
        "artifact_schema_version": "n2-query-provisional-draft-1",
        "dataset": {"node_count": 4, "edge_count": 4},
        "queries": [
            {"source": 0, "target": 1, "source_node_id": 10, "target_node_id": 20},
            {"source": 2, "target": 3, "source_node_id": 30, "target_node_id": 500},
        ],
    }
    query_path = tmp_path / "queries.json"
    query_path.write_text(json.dumps(good_payload), encoding="utf-8")
    output = tmp_path / "with-queries.dcsr"
    report = convert(hrag, hrwd, output, query_json_path=query_path)
    assert report["queries_validated"]["queries"] == 2

    unknown = json.loads(json.dumps(good_payload))
    unknown["queries"][0]["target_node_id"] = 999
    with pytest.raises(ValueError, match="does not exist in HRAG node_ids"):
        validate_query_mapping(unknown, np.asarray(sorted(node_ids)), 4)

    mismatched = json.loads(json.dumps(good_payload))
    mismatched["queries"][0]["source_node_id"] = 20
    with pytest.raises(ValueError, match="maps to CSR index 1, not 0"):
        validate_query_mapping(mismatched, np.asarray(sorted(node_ids)), 4)

    out_of_range = json.loads(json.dumps(good_payload))
    out_of_range["queries"][0]["target"] = 4
    with pytest.raises(ValueError, match="out of range"):
        validate_query_mapping(out_of_range, np.asarray(sorted(node_ids)), 4)


def test_native_n2_binary_accepts_converted_fixture(tmp_path: Path) -> None:
    compiler = shutil.which("g++")
    if compiler is None:
        pytest.skip("g++ not available")
    node_ids, edges = _sample_edges()
    hrag, hrwd = _write_fixture(tmp_path, node_ids, edges)
    graph_path = tmp_path / "native.dcsr"
    convert(hrag, hrwd, graph_path)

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

    query_path = tmp_path / "queries.tsv"
    query_path.write_text(
        "source\ttarget\ttier\teuclid_raw\n"
        "0\t1\tall\t0\n"
        "0\t3\tunreachable\t0\n",
        encoding="utf-8",
    )
    out_csv = tmp_path / "out.csv"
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
    assert meta["nodes"] == 4 and meta["edges"] == 4
    assert meta["mismatches_vs_dijkstra"] == 0
    rows = list(csv.DictReader(out_csv.open("r", encoding="utf-8", newline="")))
    costs = {(r["source_csr"], r["target_csr"], r["algorithm"]): r["cost"] for r in rows}
    assert costs[("0", "1", "dijkstra")] == "500"
    assert costs[("0", "1", "ch")] == "500"
    assert costs[("0", "3", "dijkstra")] == "inf"
    assert costs[("0", "3", "ch")] == "inf"
