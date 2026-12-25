from __future__ import annotations

import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from scripts import build_dimacs_benchmark_graph as builder

NODE_COUNT = 5
DISTANCE_ARCS = [
    (1, 2, 10),
    (1, 2, 20),
    (1, 2, 10),
    (1, 3, 5),
    (2, 1, 4),
    (2, 4, 7),
    (4, 5, 3),
]
TRAVEL_ARCS = [
    (2, 4, 700),
    (1, 3, 500),
    (1, 2, 300),
    (2, 1, 400),
    (1, 2, 100),
    (4, 5, 300),
    (1, 2, 200),
]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _weight_stats(arcs: list[tuple[int, int, int]]) -> dict[str, int]:
    weights = [weight for _, _, weight in arcs]
    return {
        "weight_min": min(weights) if weights else None,
        "weight_max": max(weights) if weights else None,
        "weight_sum": sum(weights),
        "zero_weight_arcs": sum(1 for weight in weights if weight == 0),
    }


def _duplicate_stats(arcs: list[tuple[int, int, int]]) -> dict[str, Any]:
    pair_counts = Counter((source, target) for source, target, _ in arcs)
    count = len(arcs)
    unique_pairs = len(pair_counts)
    duplicate_extra = count - unique_pairs
    exact_extra = sum(occurrences - 1 for occurrences in Counter(arcs).values())
    return {
        "analysis_scope": "complete",
        "arcs_checked": count,
        "unique_ordered_pairs": unique_pairs,
        "duplicate_ordered_pair_arcs": duplicate_extra,
        "ordered_pairs_with_multiple_arcs": sum(
            1 for occurrences in pair_counts.values() if occurrences > 1
        ),
        "max_multiplicity": max(pair_counts.values()) if pair_counts else 0,
        "exact_duplicate_arcs": exact_extra,
        "parallel_arcs_differing_weight": duplicate_extra - exact_extra,
    }


def _gr_text(node_count: int, arcs: list[tuple[int, int, int]]) -> str:
    lines = ["c fixture DIMACS graph", f"p sp {node_count} {len(arcs)}"]
    lines.extend(f"a {source} {target} {weight}" for source, target, weight in arcs)
    return "\n".join(lines) + "\n"


def _fixture(
    tmp_path: Path,
    *,
    distance_arcs: list[tuple[int, int, int]] = DISTANCE_ARCS,
    travel_arcs: list[tuple[int, int, int]] = TRAVEL_ARCS,
) -> tuple[Path, Path, Path, Path, Path]:
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    distance_path = source_dir / "USA-road-d.FLA.gr.gz"
    travel_path = source_dir / "USA-road-t.FLA.gr.gz"
    coords_path = source_dir / "USA-road-d.FLA.co.gz"

    distance_bytes = gzip.compress(
        _gr_text(NODE_COUNT, distance_arcs).encode("utf-8"), mtime=0
    )
    travel_bytes = gzip.compress(
        _gr_text(NODE_COUNT, travel_arcs).encode("utf-8"), mtime=0
    )
    coords_lines = ["c fixture coordinates", f"p aux sp co {NODE_COUNT}"]
    coords_lines.extend(
        f"v {node_id} 100.0 200.0" for node_id in range(1, NODE_COUNT + 1)
    )
    coords_bytes = gzip.compress(
        ("\n".join(coords_lines) + "\n").encode("utf-8"), mtime=0
    )
    distance_path.write_bytes(distance_bytes)
    travel_path.write_bytes(travel_bytes)
    coords_path.write_bytes(coords_bytes)

    gr_entries: list[tuple[str, str, Path, bytes]] = [
        ("weighted distance graph", "distance", distance_path, distance_bytes),
        ("travel-time weighted graph", "travel_time", travel_path, travel_bytes),
    ]
    manifest_files: list[dict[str, Any]] = []
    report_files: list[dict[str, Any]] = []
    for role, key, path, data in gr_entries:
        arcs = distance_arcs if key == "distance" else travel_arcs
        stats = _weight_stats(arcs)
        duplicates = _duplicate_stats(arcs)
        digest = _sha256(data)
        manifest_files.append(
            {
                "role": role,
                "filename": path.name,
                "local_file": str(path),
                "size_bytes": len(data),
                "sha256": digest,
                "expected_role_counts": {
                    "nodes": NODE_COUNT,
                    "arcs": len(arcs),
                },
                "passed": True,
            }
        )
        report_files.append(
            {
                "role": role,
                "filename": path.name,
                "size_bytes": len(data),
                "sha256": digest,
                "passed": True,
                "validation": {
                    "gzip": {"ok": True},
                    "format": {
                        "ok": True,
                        "header": f"p sp {NODE_COUNT} {len(arcs)}",
                        "declared_nodes": NODE_COUNT,
                        "declared_arcs": len(arcs),
                        **stats,
                        "duplicate_arc_analysis": duplicates,
                    },
                    "parser": {
                        "ok": True,
                        "node_count": NODE_COUNT,
                        "arc_count": len(arcs),
                        **stats,
                    },
                },
            }
        )
    coords_digest = _sha256(coords_bytes)
    manifest_files.append(
        {
            "role": "coordinates",
            "filename": coords_path.name,
            "local_file": str(coords_path),
            "size_bytes": len(coords_bytes),
            "sha256": coords_digest,
            "expected_role_counts": {
                "nodes": NODE_COUNT,
                "coordinates": NODE_COUNT,
            },
            "passed": True,
        }
    )
    report_files.append(
        {
            "role": "coordinates",
            "filename": coords_path.name,
            "size_bytes": len(coords_bytes),
            "sha256": coords_digest,
            "passed": True,
            "validation": {
                "gzip": {"ok": True},
                "format": {"ok": True},
                "parser": {"ok": True},
            },
        }
    )
    source_manifest = {
        "source_id": builder.EXPECTED_SOURCE_ID,
        "status": "READY",
        "validated_at_utc": "2026-12-25T00:00:00Z",
        "license": {"name": "fixture public domain"},
        "attribution": "fixture",
        "units": {"verified_from_source": False},
        "files": manifest_files,
        "failure_reasons": [],
    }
    source_report = {
        "source_id": builder.EXPECTED_SOURCE_ID,
        "status": "READY",
        "verdict": "READY",
        "files_passed": 3,
        "files_total": 3,
        "expected": {
            "nodes": NODE_COUNT,
            "arcs": len(distance_arcs),
        },
        "files": report_files,
        "failure_reasons": [],
    }
    manifest_path = tmp_path / "source-manifest.json"
    report_path = tmp_path / "source-report.json"
    manifest_path.write_text(
        json.dumps(source_manifest, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    report_path.write_text(
        json.dumps(source_report, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return distance_path, travel_path, coords_path, manifest_path, report_path


def _csr_sources(graph: builder.CsrGraph) -> list[int]:
    sources: list[int] = []
    offsets = graph.offsets
    for source_index in range(len(offsets) - 1):
        sources.extend([source_index] * int(offsets[source_index + 1] - offsets[source_index]))
    return sources


def test_build_preserves_parallel_arcs_weights_and_mapping(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    output_dir = tmp_path / "out"
    manifest = builder.build_dimacs_benchmark_graph(*paths, output_dir)

    distance = builder.read_csr(output_dir / builder.DISTANCE_FILENAME)
    travel = builder.read_csr(output_dir / builder.TRAVEL_TIME_FILENAME)
    mapping = builder.read_arc_mapping(output_dir / builder.ARC_MAP_FILENAME)

    assert manifest["status"] == "built-and-validated"
    assert manifest["validation"]["summary"] == "PASS"
    assert all(
        manifest["validation"][key]
        for key in (
            "round_trip",
            "counts_match_source",
            "weights_preserved_aligned",
            "all_arcs_preserved",
            "mapping_is_permutation",
            "mapping_endpoints_match",
            "topology_equivalent",
        )
    )
    assert manifest["counts"]["nodes"] == NODE_COUNT
    assert manifest["counts"]["directed_arcs_per_graph"] == len(DISTANCE_ARCS)
    assert manifest["counts"]["total_directed_arc_records"] == 2 * len(DISTANCE_ARCS)

    # CSR dtypes, offsets, targets and aligned int64 weights (0-based node indices).
    assert distance.offsets.dtype == np.uint64
    assert distance.targets.dtype == np.uint32
    assert distance.weights.dtype == np.int64
    assert distance.offsets.tolist() == [0, 4, 6, 6, 7, 7]
    assert distance.targets.tolist() == [1, 1, 1, 2, 0, 3, 4]
    assert distance.weights.tolist() == [10, 20, 10, 5, 4, 7, 3]

    assert travel.offsets.tolist() == [0, 4, 6, 6, 7, 7]
    assert travel.targets.tolist() == [2, 1, 1, 1, 3, 0, 4]
    assert travel.weights.tolist() == [500, 300, 100, 200, 700, 400, 300]

    # Node ID round-trip: DIMACS node 1..N <-> CSR index 0..N-1.
    for node_id in range(1, NODE_COUNT + 1):
        crs_index = node_id - 1
        assert crs_index + 1 == node_id
        assert manifest["node_mapping"]["node_id_to_csr_index"] == "dimacs_node_id - 1"
        assert manifest["node_mapping"]["csr_index_to_node_id"] == "csr_index + 1"

    # Parallel arcs and exact duplicates are all present, in stable CSR order.
    assert manifest["input_validation"]["distance"]["duplicate_arc_analysis"] == {
        "analysis_scope": "complete",
        "arcs_checked": 7,
        "unique_ordered_pairs": 5,
        "duplicate_ordered_pair_arcs": 2,
        "ordered_pairs_with_multiple_arcs": 1,
        "max_multiplicity": 3,
        "exact_duplicate_arcs": 1,
        "parallel_arcs_differing_weight": 1,
    }
    assert manifest["input_validation"]["travel_time"]["duplicate_arc_analysis"][
        "exact_duplicate_arcs"
    ] == 0
    assert manifest["input_validation"]["travel_time"]["duplicate_arc_analysis"][
        "parallel_arcs_differing_weight"
    ] == 2
    assert manifest["csr_graphs"]["distance"]["weights"]["sum"] == 59
    assert manifest["csr_graphs"]["travel_time"]["weights"]["sum"] == 2500
    assert manifest["source"]["units"]["verified_from_source"] is False

    # Non-identity mapping: source arc order differs, yet endpoint pairs align.
    assert mapping.mapped_edge.tolist() == [1, 2, 3, 0, 5, 4, 6]
    assert manifest["arc_mapping"]["source_arc_endpoint_order_identical"] is False
    assert manifest["arc_mapping"]["mapping_is_identity"] is False
    assert manifest["arc_mapping"]["csr_topology_arrays_identical"] is False
    assert manifest["arc_mapping"]["identity_mapped_edges"] == 1
    distance_sources = _csr_sources(distance)
    travel_sources = _csr_sources(travel)
    for distance_edge, travel_edge in enumerate(mapping.mapped_edge.tolist()):
        assert distance_sources[distance_edge] == travel_sources[travel_edge]
        assert distance.targets[distance_edge] == travel.targets[travel_edge]
    assert sorted(mapping.mapped_edge.tolist()) == list(range(len(DISTANCE_ARCS)))
    assert (output_dir / builder.REPORT_FILENAME).read_text(encoding="utf-8").count(
        "**PASS**"
    ) == 1


def test_rebuild_is_byte_deterministic(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    output_dir = tmp_path / "out"
    builder.build_dimacs_benchmark_graph(*paths, output_dir)
    names = [
        builder.DISTANCE_FILENAME,
        builder.TRAVEL_TIME_FILENAME,
        builder.ARC_MAP_FILENAME,
        builder.MANIFEST_FILENAME,
        builder.REPORT_FILENAME,
    ]
    first = {name: (output_dir / name).read_bytes() for name in names}
    builder.build_dimacs_benchmark_graph(*paths, output_dir)
    second = {name: (output_dir / name).read_bytes() for name in names}
    assert first == second


def test_rejects_topology_mismatch_without_writing_outputs(tmp_path: Path) -> None:
    travel_arcs = [*TRAVEL_ARCS[:-1], (1, 3, 200)]  # one 1->2 arc replaced by 1->3
    paths = _fixture(tmp_path, travel_arcs=travel_arcs)
    output_dir = tmp_path / "out"
    with pytest.raises(ValueError, match="topology mismatch"):
        builder.build_dimacs_benchmark_graph(*paths, output_dir)
    assert not output_dir.exists()


def test_rejects_source_checksum_mismatch(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    manifest_path = paths[3]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["files"][0]["sha256"] = "0" * 64
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        builder.build_dimacs_benchmark_graph(*paths, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_reader_rejects_corrupted_csr_and_arc_map(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    output_dir = tmp_path / "out"
    builder.build_dimacs_benchmark_graph(*paths, output_dir)

    csr_path = output_dir / builder.DISTANCE_FILENAME
    truncated = tmp_path / "truncated.dcsr"
    truncated.write_bytes(csr_path.read_bytes()[:-1])
    with pytest.raises(ValueError, match="size"):
        builder.read_csr(truncated)

    map_path = output_dir / builder.ARC_MAP_FILENAME
    bad_map = tmp_path / "bad.dmap"
    raw = bytearray(map_path.read_bytes())
    raw[-4:] = (999).to_bytes(4, "little", signed=False)
    bad_map.write_bytes(bytes(raw))
    with pytest.raises(ValueError, match="out of range"):
        builder.read_arc_mapping(bad_map)
