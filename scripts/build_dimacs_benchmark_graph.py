#!/usr/bin/env python3
"""Build compact DIMACS 9th FLA CSR benchmark graphs for N2.

The distance and travel-time ``.gr.gz`` sources are parsed independently and
written as two self-contained little-endian CSR files with aligned ``int64``
integer weights, plus an explicit distance-to-travel-time arc mapping.  All
directed arcs are preserved, including parallel arcs and exact duplicates.
Weights and node IDs keep their original DIMACS meaning; no unit conversion,
CRS inference, query set, benchmark run, or harness integration is performed.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import platform
import struct
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TextIO

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

RAW_DIR = ROOT / "data" / "raw" / "dimacs9-fla"
DISTANCE_SOURCE = RAW_DIR / "USA-road-d.FLA.gr.gz"
TRAVEL_TIME_SOURCE = RAW_DIR / "USA-road-t.FLA.gr.gz"
COORDINATES_SOURCE = RAW_DIR / "USA-road-d.FLA.co.gz"
SOURCE_MANIFEST = ROOT / "data" / "manifests" / "dimacs-usa-road-d-fla.json"
SOURCE_REPORT = ROOT / "data" / "reports" / "dimacs9-fla-validation.json"
OUTPUT_DIR = ROOT / "data" / "processed" / "benchmarks" / "dimacs9-fla"

DISTANCE_FILENAME = "dimacs9-fla-distance.dcsr"
TRAVEL_TIME_FILENAME = "dimacs9-fla-travel-time.dcsr"
ARC_MAP_FILENAME = "dimacs9-fla-arc-map.dmap"
MANIFEST_FILENAME = "manifest.json"
REPORT_FILENAME = "validation-report.md"

DATASET_ID = "dimacs9-usa-road-fla-benchmark"
SNAPSHOT_ID = "dimacs9-usa-road-fla-wayback-2012-2024"
EXPECTED_SOURCE_ID = "dimacs9-usa-road-d-fla"

CSR_SCHEMA_VERSION = "dimacs9-fla-csr-1"
CSR_MAGIC = b"DCSR"
CSR_VERSION = 1
CSR_HEADER = struct.Struct("<4sHHQQQ")
CSR_METADATA_KEYS = (
    "dataset_id",
    "source_id",
    "graph_kind",
    "schema_version",
    "node_id_mapping",
)

MAP_SCHEMA_VERSION = "dimacs9-fla-arc-map-1"
MAP_MAGIC = b"DMAP"
MAP_VERSION = 1
MAP_HEADER = struct.Struct("<4sHHQQ")
MAP_METADATA_KEYS = (
    "dataset_id",
    "source_id",
    "schema_version",
    "direction",
)

INT64_MAX = 2**63 - 1
UINT32_MAX = 2**32 - 1


@dataclass(frozen=True, slots=True)
class ParsedDimacsGraph:
    node_count: int
    arc_count: int
    source_index: np.ndarray
    target_index: np.ndarray
    weights: np.ndarray


@dataclass(frozen=True, slots=True)
class CsrGraph:
    metadata: dict[str, Any]
    offsets: np.ndarray
    targets: np.ndarray
    weights: np.ndarray


@dataclass(frozen=True, slots=True)
class ArcMapping:
    metadata: dict[str, Any]
    mapped_edge: np.ndarray


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _open_text(path: Path) -> TextIO:
    if path.suffix == ".gz":
        return gzip.open(path, "rt", encoding="utf-8")
    return path.open("r", encoding="utf-8")


def _parse_int(token: str, line_number: int, field: str) -> int:
    try:
        return int(token)
    except (TypeError, ValueError) as error:
        raise ValueError(f"line {line_number}: {field} must be an integer") from error


def _positive_int(
    token: str, line_number: int, field: str, *, allow_zero: bool = False
) -> int:
    value = _parse_int(token, line_number, field)
    if value < 0 or (value == 0 and not allow_zero):
        qualifier = "non-negative" if allow_zero else "positive"
        raise ValueError(f"line {line_number}: {field} must be {qualifier}")
    return value


def parse_gr_arrays(path: Path) -> ParsedDimacsGraph:
    """Stream a DIMACS ``.gr``/``.gr.gz`` file into compact index arrays."""
    source = Path(path)
    node_count: int | None = None
    arc_count_declared: int | None = None
    source_index: np.ndarray | None = None
    target_index: np.ndarray | None = None
    weights: np.ndarray | None = None
    seen = 0
    try:
        with _open_text(source) as handle:
            for line_number, raw_line in enumerate(handle, start=1):
                line = raw_line.strip()
                if not line or line.startswith("c"):
                    continue
                fields = line.split()
                if fields[0] == "p":
                    if node_count is not None:
                        raise ValueError(f"line {line_number}: duplicate DIMACS header")
                    if len(fields) != 4 or fields[1] != "sp":
                        raise ValueError(
                            f"line {line_number}: expected 'p sp <nodes> <arcs>'"
                        )
                    node_count = _positive_int(fields[2], line_number, "node count")
                    arc_count_declared = _positive_int(
                        fields[3], line_number, "arc count", allow_zero=True
                    )
                    if node_count > UINT32_MAX:
                        raise ValueError(
                            f"line {line_number}: node count exceeds uint32 index capacity"
                        )
                    if arc_count_declared > UINT32_MAX:
                        raise ValueError(
                            f"line {line_number}: arc count exceeds uint32 edge-index capacity"
                        )
                    source_index = np.empty(arc_count_declared, dtype=np.uint32)
                    target_index = np.empty(arc_count_declared, dtype=np.uint32)
                    weights = np.empty(arc_count_declared, dtype=np.int64)
                elif fields[0] == "a":
                    if node_count is None or arc_count_declared is None:
                        raise ValueError(f"line {line_number}: arc before DIMACS header")
                    if len(fields) != 4:
                        raise ValueError(
                            f"line {line_number}: expected 'a <u> <v> <weight>'"
                        )
                    source_id = _positive_int(fields[1], line_number, "arc source")
                    target_id = _positive_int(fields[2], line_number, "arc target")
                    if source_id > node_count or target_id > node_count:
                        raise ValueError(
                            f"line {line_number}: arc node outside 1..{node_count}"
                        )
                    weight = _parse_int(fields[3], line_number, "arc weight")
                    if weight < 0:
                        raise ValueError(f"line {line_number}: negative arc weight")
                    if weight > INT64_MAX:
                        raise ValueError(
                            f"line {line_number}: arc weight exceeds int64 capacity"
                        )
                    if seen >= arc_count_declared:
                        raise ValueError(
                            f"line {line_number}: more arcs than header declares"
                        )
                    assert source_index is not None
                    assert target_index is not None
                    assert weights is not None
                    source_index[seen] = source_id - 1
                    target_index[seen] = target_id - 1
                    weights[seen] = weight
                    seen += 1
                else:
                    raise ValueError(
                        f"line {line_number}: unknown DIMACS record {fields[0]!r}"
                    )
    except (OSError, EOFError, gzip.BadGzipFile) as error:
        raise ValueError(f"{source.name}: gzip/text stream error: {error}") from error

    if node_count is None or arc_count_declared is None:
        raise ValueError(f"{source.name}: missing DIMACS header")
    if seen != arc_count_declared:
        raise ValueError(
            f"{source.name}: header declares {arc_count_declared} arcs, parsed {seen}"
        )
    assert source_index is not None
    assert target_index is not None
    assert weights is not None
    return ParsedDimacsGraph(
        node_count, arc_count_declared, source_index, target_index, weights
    )


def read_co_node_count(path: Path) -> int:
    """Read only the DIMACS coordinate header count; coordinates are not loaded."""
    source = Path(path)
    try:
        with _open_text(source) as handle:
            for line_number, raw_line in enumerate(handle, start=1):
                line = raw_line.strip()
                if not line or line.startswith("c"):
                    continue
                fields = line.split()
                if fields[0] != "p" or len(fields) != 5 or fields[1:4] != [
                    "aux",
                    "sp",
                    "co",
                ]:
                    raise ValueError(
                        f"{source.name}: line {line_number}: expected 'p aux sp co <nodes>'"
                    )
                return _positive_int(fields[4], line_number, "coordinate node count")
    except (OSError, EOFError, gzip.BadGzipFile) as error:
        raise ValueError(f"{source.name}: gzip/text stream error: {error}") from error
    raise ValueError(f"{source.name}: missing DIMACS coordinate header")


def _pair_keys(source_index: np.ndarray, target_index: np.ndarray, node_count: int) -> np.ndarray:
    base = np.uint64(node_count)
    return source_index.astype(np.uint64) * base + target_index.astype(np.uint64)


def _weight_stats(weights: np.ndarray) -> dict[str, int | None]:
    if weights.size == 0:
        return {"min": None, "max": None, "sum": 0, "zero_weight_arcs": 0}
    return {
        "min": int(weights.min()),
        "max": int(weights.max()),
        "sum": int(np.sum(weights, dtype=np.int64)),
        "zero_weight_arcs": int(np.count_nonzero(weights == 0)),
    }


def _duplicate_stats(
    source_index: np.ndarray,
    target_index: np.ndarray,
    weights: np.ndarray,
    node_count: int,
) -> dict[str, Any]:
    count = int(source_index.size)
    if count == 0:
        return {
            "analysis_scope": "empty",
            "arcs_checked": 0,
            "unique_ordered_pairs": 0,
            "duplicate_ordered_pair_arcs": 0,
            "ordered_pairs_with_multiple_arcs": 0,
            "max_multiplicity": 0,
            "exact_duplicate_arcs": 0,
            "parallel_arcs_differing_weight": 0,
        }
    keys = _pair_keys(source_index, target_index, node_count)
    sorted_keys = np.sort(keys)
    boundaries = np.flatnonzero(sorted_keys[1:] != sorted_keys[:-1]) + 1
    starts = np.concatenate((np.array([0], dtype=np.int64), boundaries))
    counts = np.diff(np.concatenate((starts, np.array([count], dtype=np.int64))))
    unique_pairs = int(starts.size)
    duplicate_extra = count - unique_pairs
    multi = counts > 1
    multi_pairs = int(multi.sum())
    max_mult = int(counts.max())
    exact_extra = 0
    if multi_pairs:
        duplicate_keys = sorted_keys[starts[multi]]
        mask = np.isin(keys, duplicate_keys)
        pair_keys = keys[mask]
        pair_weights = weights[mask]
        order = np.lexsort((pair_weights, pair_keys))
        sorted_w = pair_weights[order]
        sorted_k = pair_keys[order]
        same = (sorted_k[1:] == sorted_k[:-1]) & (sorted_w[1:] == sorted_w[:-1])
        exact_extra = int(same.sum())
    return {
        "analysis_scope": "complete",
        "arcs_checked": count,
        "unique_ordered_pairs": unique_pairs,
        "duplicate_ordered_pair_arcs": duplicate_extra,
        "ordered_pairs_with_multiple_arcs": multi_pairs,
        "max_multiplicity": max_mult,
        "exact_duplicate_arcs": exact_extra,
        "parallel_arcs_differing_weight": duplicate_extra - exact_extra,
    }


def _encode_metadata(metadata: dict[str, Any], required_keys: tuple[str, ...]) -> bytes:
    if not isinstance(metadata, dict):
        raise TypeError("metadata must be a dict")
    for key in required_keys:
        value = metadata.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"metadata.{key} must be a non-empty string")
    payload = {
        key: metadata[key]
        for key in sorted(metadata)
        if isinstance(key, str)
    }
    return json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def _decode_metadata(raw: bytes, required_keys: tuple[str, ...]) -> dict[str, Any]:
    try:
        metadata = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("invalid binary metadata") from error
    if not isinstance(metadata, dict):
        raise ValueError("binary metadata must be an object")
    for key in required_keys:
        if not isinstance(metadata.get(key), str) or not metadata[key].strip():
            raise ValueError(f"binary metadata.{key} is missing")
    return metadata


def build_csr_graph(
    parsed: ParsedDimacsGraph,
    *,
    dataset_id: str,
    source_id: str,
    graph_kind: str,
) -> CsrGraph:
    """Group arcs into CSR by source node while preserving source arc order."""
    node_count = parsed.node_count
    edge_count = parsed.arc_count
    order = np.argsort(parsed.source_index, kind="stable")
    sorted_sources = parsed.source_index[order]
    targets = parsed.target_index[order].astype(np.uint32, copy=False)
    weights = parsed.weights[order].astype(np.int64, copy=False)
    counts = np.bincount(sorted_sources, minlength=node_count)
    offsets = np.empty(node_count + 1, dtype=np.uint64)
    offsets[0] = 0
    np.cumsum(counts, dtype=np.uint64, out=offsets[1:])
    if int(offsets[-1]) != edge_count:
        raise ValueError("CSR offsets do not sum to source arc count")
    metadata = {
        "dataset_id": dataset_id,
        "source_id": source_id,
        "graph_kind": graph_kind,
        "schema_version": CSR_SCHEMA_VERSION,
        "node_id_mapping": (
            "dimacs_node_id = csr_node_index + 1; csr_node_index = dimacs_node_id - 1"
        ),
    }
    return CsrGraph(metadata, offsets, targets, weights)


def _validate_csr_arrays(
    offsets: np.ndarray,
    targets: np.ndarray,
    weights: np.ndarray,
    node_count: int,
    edge_count: int,
) -> None:
    if offsets.shape != (node_count + 1,):
        raise ValueError("CSR offsets length does not match node count + 1")
    if targets.shape != (edge_count,) or weights.shape != (edge_count,):
        raise ValueError("CSR edge array length does not match edge count")
    if int(offsets[0]) != 0 or int(offsets[-1]) != edge_count:
        raise ValueError("invalid CSR offset endpoints")
    if bool(np.any(offsets[1:] < offsets[:-1])):
        raise ValueError("CSR offsets are not monotonic")
    if edge_count and bool(np.any(targets >= node_count)):
        raise ValueError("CSR target index out of range")
    if edge_count and bool(np.any(weights < 0)):
        raise ValueError("CSR contains negative weights")


def write_csr(path: Path, graph: CsrGraph) -> None:
    node_count = int(graph.offsets.size - 1)
    edge_count = int(graph.targets.size)
    offsets = np.asarray(graph.offsets, dtype="<u8")
    targets = np.asarray(graph.targets, dtype="<u4")
    weights = np.asarray(graph.weights, dtype="<i8")
    _validate_csr_arrays(offsets, targets, weights, node_count, edge_count)
    meta_bytes = _encode_metadata(graph.metadata, CSR_METADATA_KEYS)
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("wb") as handle:
        handle.write(
            CSR_HEADER.pack(
                CSR_MAGIC,
                CSR_VERSION,
                0,
                node_count,
                edge_count,
                len(meta_bytes),
            )
        )
        handle.write(meta_bytes)
        handle.write(offsets.tobytes(order="C"))
        handle.write(targets.tobytes(order="C"))
        handle.write(weights.tobytes(order="C"))


def read_csr(path: Path) -> CsrGraph:
    source = Path(path)
    with source.open("rb") as handle:
        header = handle.read(CSR_HEADER.size)
        if len(header) != CSR_HEADER.size:
            raise ValueError("truncated CSR header")
        magic, version, flags, node_count, edge_count, meta_length = CSR_HEADER.unpack(
            header
        )
        if magic != CSR_MAGIC:
            raise ValueError("bad CSR magic")
        if version != CSR_VERSION or flags != 0:
            raise ValueError("unsupported CSR version/flags")
        if node_count > UINT32_MAX or edge_count > UINT32_MAX:
            raise ValueError("CSR counts exceed uint32 target/edge-index capacity")
        expected_size = (
            CSR_HEADER.size
            + meta_length
            + (node_count + 1) * 8
            + edge_count * 4
            + edge_count * 8
        )
        if source.stat().st_size != expected_size:
            raise ValueError("CSR file size does not match its header")
        metadata = _decode_metadata(handle.read(meta_length), CSR_METADATA_KEYS)
        offsets = np.frombuffer(handle.read((node_count + 1) * 8), dtype="<u8").astype(
            np.uint64, copy=True
        )
        targets = np.frombuffer(handle.read(edge_count * 4), dtype="<u4").astype(
            np.uint32, copy=True
        )
        weights = np.frombuffer(handle.read(edge_count * 8), dtype="<i8").astype(
            np.int64, copy=True
        )
    _validate_csr_arrays(offsets, targets, weights, node_count, edge_count)
    return CsrGraph(metadata, offsets, targets, weights)


def _csr_source_indices(graph: CsrGraph) -> np.ndarray:
    node_count = int(graph.offsets.size - 1)
    counts = np.diff(graph.offsets).astype(np.int64)
    return np.repeat(np.arange(node_count, dtype=np.uint32), counts)


def build_arc_mapping(
    distance: CsrGraph,
    travel_time: CsrGraph,
    *,
    dataset_id: str,
    source_id: str,
) -> tuple[ArcMapping, dict[str, Any]]:
    """Verify topology and pair parallel arcs by endpoint + source occurrence rank."""
    distance_nodes = int(distance.offsets.size - 1)
    travel_nodes = int(travel_time.offsets.size - 1)
    if distance_nodes != travel_nodes:
        raise ValueError(
            "blocker: distance and travel-time node counts differ "
            f"({distance_nodes} vs {travel_nodes})"
        )
    edge_count = int(distance.targets.size)
    if edge_count != int(travel_time.targets.size):
        raise ValueError(
            "blocker: distance and travel-time arc counts differ "
            f"({edge_count} vs {travel_time.targets.size})"
        )
    d_source = _csr_source_indices(distance)
    t_source = _csr_source_indices(travel_time)
    d_keys = _pair_keys(d_source, distance.targets, distance_nodes)
    t_keys = _pair_keys(t_source, travel_time.targets, distance_nodes)
    d_grouped_indices = np.argsort(d_keys, kind="stable")
    t_grouped_indices = np.argsort(t_keys, kind="stable")
    d_grouped_keys = d_keys[d_grouped_indices]
    t_grouped_keys = t_keys[t_grouped_indices]
    if not bool(np.array_equal(d_grouped_keys, t_grouped_keys)):
        mismatch = np.flatnonzero(d_grouped_keys != t_grouped_keys)
        rank = int(mismatch[0]) if mismatch.size else 0
        raise ValueError(
            "blocker: distance and travel-time topology mismatch; sorted ordered "
            f"endpoint-pair multisets differ at rank {rank} of {edge_count}"
        )
    mapping = np.empty(edge_count, dtype=np.uint32)
    mapping[d_grouped_indices] = t_grouped_indices.astype(np.uint32, copy=False)
    metadata = {
        "dataset_id": dataset_id,
        "source_id": source_id,
        "schema_version": MAP_SCHEMA_VERSION,
        "direction": "distance_csr_edge_index_to_travel_time_csr_edge_index",
    }
    stats = {
        "source_arc_endpoint_order_identical": False,
        "grouped_topology_keys_identical": True,
        "mapping_is_identity": bool(
            np.array_equal(mapping, np.arange(edge_count, dtype=np.uint32))
        ),
        "identity_mapped_edges": int(
            np.count_nonzero(mapping == np.arange(edge_count, dtype=np.uint32))
        ),
        "mapped_edges": edge_count,
    }
    return ArcMapping(metadata, mapping), stats


def write_arc_mapping(path: Path, mapping: ArcMapping) -> None:
    values = np.asarray(mapping.mapped_edge, dtype="<u4")
    if values.ndim != 1:
        raise ValueError("arc mapping must be a 1-D array")
    edge_count = int(values.size)
    meta_bytes = _encode_metadata(mapping.metadata, MAP_METADATA_KEYS)
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("wb") as handle:
        handle.write(
            MAP_HEADER.pack(MAP_MAGIC, MAP_VERSION, 0, edge_count, len(meta_bytes))
        )
        handle.write(meta_bytes)
        handle.write(values.tobytes(order="C"))


def read_arc_mapping(path: Path) -> ArcMapping:
    source = Path(path)
    with source.open("rb") as handle:
        header = handle.read(MAP_HEADER.size)
        if len(header) != MAP_HEADER.size:
            raise ValueError("truncated arc-map header")
        magic, version, flags, edge_count, meta_length = MAP_HEADER.unpack(header)
        if magic != MAP_MAGIC:
            raise ValueError("bad arc-map magic")
        if version != MAP_VERSION or flags != 0:
            raise ValueError("unsupported arc-map version/flags")
        if edge_count > UINT32_MAX:
            raise ValueError("arc-map count exceeds uint32 capacity")
        expected_size = MAP_HEADER.size + meta_length + edge_count * 4
        if source.stat().st_size != expected_size:
            raise ValueError("arc-map file size does not match its header")
        metadata = _decode_metadata(handle.read(meta_length), MAP_METADATA_KEYS)
        mapped = np.frombuffer(handle.read(edge_count * 4), dtype="<u4").astype(
            np.uint32, copy=True
        )
    if mapped.size and bool(np.any(mapped >= edge_count)):
        raise ValueError("arc-map value out of range")
    return ArcMapping(metadata, mapped)


def _load_json(path: Path, label: str) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError(f"invalid {label}: {path}: {error}") from error
    if not isinstance(payload, dict):
        raise ValueError(f"{label} must be a JSON object: {path}")
    return payload


def _find_entry(entries: list[dict[str, Any]], filename: str, label: str) -> dict[str, Any]:
    matches = [entry for entry in entries if entry.get("filename") == filename]
    if len(matches) != 1:
        raise ValueError(f"{label}: expected exactly one entry for {filename}")
    return matches[0]


def validate_source_files(
    source_manifest_path: Path,
    source_report_path: Path,
    distance_path: Path,
    travel_time_path: Path,
    coordinates_path: Path,
) -> dict[str, Any]:
    """Verify manifest/report provenance and source checksums before building."""
    manifest = _load_json(source_manifest_path, "source manifest")
    report = _load_json(source_report_path, "source validation report")
    if manifest.get("source_id") != EXPECTED_SOURCE_ID:
        raise ValueError("source manifest has unexpected source_id")
    if report.get("source_id") != EXPECTED_SOURCE_ID:
        raise ValueError("source validation report has unexpected source_id")
    if manifest.get("status") != "READY" or report.get("status") != "READY":
        raise ValueError("source manifest/report is not READY")
    if report.get("verdict") != "READY":
        raise ValueError("source validation report verdict is not READY")
    if report.get("files_passed") != 3 or report.get("files_total") != 3:
        raise ValueError("source validation report does not show 3/3 files passed")
    if manifest.get("failure_reasons") or report.get("failure_reasons"):
        raise ValueError("source manifest/report records failure reasons")
    expected = report.get("expected")
    manifest_files = manifest.get("files")
    report_files = report.get("files")
    if not isinstance(expected, dict) or not isinstance(manifest_files, list):
        raise ValueError("source manifest/report is missing expected/files")
    if not isinstance(report_files, list):
        raise ValueError("source validation report is missing files")
    expected_nodes = expected.get("nodes")
    expected_arcs = expected.get("arcs")
    if not isinstance(expected_nodes, int) or not isinstance(expected_arcs, int):
        raise ValueError("source validation report expected counts are invalid")

    requested = {
        "USA-road-d.FLA.gr.gz": distance_path,
        "USA-road-t.FLA.gr.gz": travel_time_path,
        "USA-road-d.FLA.co.gz": coordinates_path,
    }
    checked: dict[str, dict[str, Any]] = {}
    for filename, path in requested.items():
        if not path.is_file():
            raise FileNotFoundError(f"source file not found: {path}")
        manifest_entry = _find_entry(manifest_files, filename, "source manifest")
        report_entry = _find_entry(report_files, filename, "source validation report")
        if manifest_entry.get("passed") is not True or report_entry.get("passed") is not True:
            raise ValueError(f"source file is not marked passed: {filename}")
        size = path.stat().st_size
        digest = sha256_file(path)
        if manifest_entry.get("size_bytes") != size or manifest_entry.get("sha256") != digest:
            raise ValueError(f"source manifest size/SHA-256 mismatch: {filename}")
        if report_entry.get("size_bytes") != size or report_entry.get("sha256") != digest:
            raise ValueError(f"source validation report size/SHA-256 mismatch: {filename}")
        role_counts = manifest_entry.get("expected_role_counts")
        if not isinstance(role_counts, dict):
            raise ValueError(f"source manifest role counts missing: {filename}")
        if filename.endswith(".gr.gz"):
            if role_counts.get("nodes") != expected_nodes or role_counts.get("arcs") != expected_arcs:
                raise ValueError(f"source manifest counts disagree with report: {filename}")
        else:
            if role_counts.get("nodes") != expected_nodes or role_counts.get("coordinates") != expected_nodes:
                raise ValueError(f"source manifest coordinate counts disagree with report: {filename}")
        validation = report_entry.get("validation")
        if not isinstance(validation, dict):
            raise ValueError(f"source validation details missing: {filename}")
        parser = validation.get("parser")
        fmt = validation.get("format")
        gzip_check = validation.get("gzip")
        if not isinstance(parser, dict) or not isinstance(fmt, dict) or not isinstance(gzip_check, dict):
            raise ValueError(f"source validation fields missing: {filename}")
        if (
            parser.get("ok") is not True
            or fmt.get("ok") is not True
            or gzip_check.get("ok") is not True
        ):
            raise ValueError(f"source validation failed for {filename}")
        checked[filename] = {
            "filename": filename,
            "local_file": _display_path(path),
            "bytes": size,
            "sha256": digest,
            "role": manifest_entry.get("role"),
            "report_parser": parser,
            "report_format": fmt,
        }

    return {
        "manifest": manifest,
        "report": report,
        "manifest_path": source_manifest_path,
        "report_path": source_report_path,
        "files": checked,
        "expected_nodes": expected_nodes,
        "expected_arcs": expected_arcs,
    }


def _check_against_report(
    label: str,
    filename: str,
    parsed: ParsedDimacsGraph,
    weights_stats: dict[str, int | None],
    duplicates: dict[str, Any],
    checked: dict[str, Any],
    expected_nodes: int,
    expected_arcs: int,
) -> None:
    if parsed.node_count != expected_nodes or parsed.arc_count != expected_arcs:
        raise ValueError(
            f"{label}: parsed counts ({parsed.node_count}, {parsed.arc_count}) "
            f"disagree with report ({expected_nodes}, {expected_arcs})"
        )
    parser = checked["report_parser"]
    fmt = checked["report_format"]
    expected_parser = {
        "node_count": parsed.node_count,
        "arc_count": parsed.arc_count,
        "weight_min": weights_stats["min"],
        "weight_max": weights_stats["max"],
        "weight_sum": weights_stats["sum"],
        "zero_weight_arcs": weights_stats["zero_weight_arcs"],
    }
    for key, value in expected_parser.items():
        if parser.get(key) != value:
            raise ValueError(
                f"{label}: parsed {key}={value!r} disagrees with report parser value "
                f"{parser.get(key)!r}"
            )
    if fmt.get("header") != f"p sp {expected_nodes} {expected_arcs}":
        raise ValueError(f"{label}: report header does not match expected header")
    if fmt.get("declared_nodes") != expected_nodes or fmt.get("declared_arcs") != expected_arcs:
        raise ValueError(f"{label}: report declared counts do not match expected")
    for key, stats_key in (
        ("weight_min", "min"),
        ("weight_max", "max"),
        ("weight_sum", "sum"),
        ("zero_weight_arcs", "zero_weight_arcs"),
    ):
        if fmt.get(key) != weights_stats[stats_key]:
            raise ValueError(f"{label}: streamed {stats_key} disagrees with report format value")
    report_duplicates = fmt.get("duplicate_arc_analysis")
    if isinstance(report_duplicates, dict) and report_duplicates != duplicates:
        raise ValueError(f"{label}: duplicate-arc analysis disagrees with report")


def _display_path(path: Path) -> str:
    resolved = path.resolve()
    try:
        return resolved.relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return str(resolved)


def _write_report(path: Path, manifest: dict[str, Any]) -> None:
    source = manifest["source"]
    counts = manifest["counts"]
    validation = manifest["validation"]
    graphs = manifest["csr_graphs"]
    mapping = manifest["arc_mapping"]
    lines = [
        "# DIMACS 9th USA-road FLA benchmark graph — validation report",
        "",
        "## Scope",
        "",
        "- Compact N2 benchmark graph input derived from the validated DIMACS 9th USA-road FLA distance and travel-time files.",
        "- Separate from the OSM Hà Nội graph and the Hòa Lạc product graph; no OSM way/direction/segment semantics are fabricated.",
        "- Every directed arc is preserved, including parallel arcs and exact duplicates; no deduplication was performed.",
        "- Weights remain original DIMACS integers; no unit/scale conversion, CRS inference, query set, or benchmark was produced.",
        "",
        "## Source verification",
        "",
        f"- Source manifest: `{source['manifest']['local_file']}` (SHA-256 `{source['manifest']['sha256']}`).",
        f"- Source validation report: `{source['validation_report']['local_file']}` (SHA-256 `{source['validation_report']['sha256']}`).",
        f"- Distance source: `{source['files']['distance']['local_file']}` ({source['files']['distance']['bytes']} bytes, SHA-256 `{source['files']['distance']['sha256']}`).",
        f"- Travel-time source: `{source['files']['travel_time']['local_file']}` ({source['files']['travel_time']['bytes']} bytes, SHA-256 `{source['files']['travel_time']['sha256']}`).",
        f"- Coordinates source: `{source['files']['coordinates']['local_file']}` ({source['files']['coordinates']['bytes']} bytes, SHA-256 `{source['files']['coordinates']['sha256']}`); header count {manifest['input_validation']['coordinates']['header_node_count']:,}; not embedded in CSR.",
        f"- Counts match source manifest/report: {counts['nodes']:,} nodes and {counts['directed_arcs_per_graph']:,} directed arcs per graph.",
        "",
        "## Output artifacts",
        "",
        "| Artifact | Bytes | SHA-256 |",
        "|---|---:|---|",
    ]
    for artifact in manifest["outputs"]:
        lines.append(f"| `{artifact['path']}` | {artifact['bytes']} | `{artifact['sha256']}` |")
    lines.extend(
        [
            "",
            "## CSR format and node/arc mapping",
            "",
            f"- Format `{graphs['format']['name']}` (little-endian): header + UTF-8 JSON metadata + `offsets` uint64 `(N+1)` + `targets` uint32 `M` + `weights` int64 `M`.",
            f"- Edge order: arcs stably sorted by source node index, preserving original source arc order within each source node; edge ID is its CSR index `0..M-1`.",
            f"- Node mapping: DIMACS 1-based node ID `n` maps to CSR index `n - 1`; CSR index `i` maps to DIMACS node ID `i + 1` (all nodes `1..{counts['nodes']}`).",
            f"- Distance graph `{graphs['distance']['path']}`: {graphs['distance']['counts']['edges']:,} arcs; integer weights min {graphs['distance']['weights']['min']}, max {graphs['distance']['weights']['max']}, sum {graphs['distance']['weights']['sum']}, zero {graphs['distance']['weights']['zero_weight_arcs']}.",
            f"- Travel-time graph `{graphs['travel_time']['path']}`: {graphs['travel_time']['counts']['edges']:,} arcs; integer weights min {graphs['travel_time']['weights']['min']}, max {graphs['travel_time']['weights']['max']}, sum {graphs['travel_time']['weights']['sum']}, zero {graphs['travel_time']['weights']['zero_weight_arcs']}.",
            f"- Arc mapping `{mapping['path']}` (format `{mapping['format']}`): for distance CSR edge `i`, uint32 value `mapping[i]` is the travel-time CSR edge with the same ordered endpoint pair, paired by occurrence rank in original source arc order.",
            f"- Source global arc endpoint order identical: {mapping['source_arc_endpoint_order_identical']}; mapping is identity: {mapping['mapping_is_identity']} ({mapping['identity_mapped_edges']:,}/{mapping['mapped_edges']:,} edges).",
            "",
            "### Parallel/duplicate arc counts",
            "",
            "| Graph | Arcs | Unique ordered pairs | Duplicate extra arcs | Pairs with >1 arc | Max multiplicity | Exact duplicate arcs | Parallel differing weight |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
            f"| distance | {manifest['input_validation']['distance']['duplicate_arc_analysis']['arcs_checked']:,} | {manifest['input_validation']['distance']['duplicate_arc_analysis']['unique_ordered_pairs']:,} | {manifest['input_validation']['distance']['duplicate_arc_analysis']['duplicate_ordered_pair_arcs']:,} | {manifest['input_validation']['distance']['duplicate_arc_analysis']['ordered_pairs_with_multiple_arcs']:,} | {manifest['input_validation']['distance']['duplicate_arc_analysis']['max_multiplicity']} | {manifest['input_validation']['distance']['duplicate_arc_analysis']['exact_duplicate_arcs']:,} | {manifest['input_validation']['distance']['duplicate_arc_analysis']['parallel_arcs_differing_weight']:,} |",
            f"| travel-time | {manifest['input_validation']['travel_time']['duplicate_arc_analysis']['arcs_checked']:,} | {manifest['input_validation']['travel_time']['duplicate_arc_analysis']['unique_ordered_pairs']:,} | {manifest['input_validation']['travel_time']['duplicate_arc_analysis']['duplicate_ordered_pair_arcs']:,} | {manifest['input_validation']['travel_time']['duplicate_arc_analysis']['ordered_pairs_with_multiple_arcs']:,} | {manifest['input_validation']['travel_time']['duplicate_arc_analysis']['max_multiplicity']} | {manifest['input_validation']['travel_time']['duplicate_arc_analysis']['exact_duplicate_arcs']:,} | {manifest['input_validation']['travel_time']['duplicate_arc_analysis']['parallel_arcs_differing_weight']:,} |",
            "",
            "## Validation checks",
            "",
            f"- Round-trip CSR/map read/write check: {'PASS' if validation['round_trip'] else 'FAIL'}.",
            f"- Source node/arc count check: {'PASS' if validation['counts_match_source'] else 'FAIL'}.",
            f"- Weight preservation and alignment check: {'PASS' if validation['weights_preserved_aligned'] else 'FAIL'}.",
            f"- All-arc preservation (no deduplication) check: {'PASS' if validation['all_arcs_preserved'] else 'FAIL'}.",
            f"- Distance/travel-time topology equivalence check: {'PASS' if validation['topology_equivalent'] else 'FAIL'}.",
            f"- Arc mapping endpoint/bijection check: {'PASS' if validation['mapping_endpoints_match'] else 'FAIL'}.",
            f"- Summary: **{validation['summary']}**.",
            "",
            "## Limitations and not performed",
            "",
        ]
    )
    for blocker in manifest["blockers"]:
        lines.append(f"- {blocker}")
    lines.append("")
    lines.append("Reproduce with: `python scripts/build_dimacs_benchmark_graph.py`.")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def build_dimacs_benchmark_graph(
    distance_path: Path,
    travel_time_path: Path,
    coordinates_path: Path,
    source_manifest_path: Path,
    source_report_path: Path,
    output_dir: Path,
    *,
    dataset_id: str = DATASET_ID,
    snapshot_id: str = SNAPSHOT_ID,
) -> dict[str, Any]:
    for label, path in (
        ("distance .gr.gz", distance_path),
        ("travel-time .gr.gz", travel_time_path),
        ("coordinates .co.gz", coordinates_path),
        ("source manifest", source_manifest_path),
        ("source validation report", source_report_path),
    ):
        if not path.is_file():
            raise FileNotFoundError(f"{label} not found: {path}")

    source = validate_source_files(
        source_manifest_path,
        source_report_path,
        distance_path,
        travel_time_path,
        coordinates_path,
    )
    manifest_json = source["manifest"]
    report_json = source["report"]
    source_id = str(manifest_json["source_id"])
    source_files = source["files"]
    distance_meta = source_files[distance_path.name]
    travel_meta = source_files[travel_time_path.name]
    coords_meta = source_files[coordinates_path.name]

    distance_parsed = parse_gr_arrays(distance_path)
    travel_parsed = parse_gr_arrays(travel_time_path)
    coords_count = read_co_node_count(coordinates_path)
    if coords_count != source["expected_nodes"]:
        raise ValueError(
            f"coordinate header node count {coords_count} disagrees with report "
            f"{source['expected_nodes']}"
        )

    distance_stats = _weight_stats(distance_parsed.weights)
    travel_stats = _weight_stats(travel_parsed.weights)
    distance_dups = _duplicate_stats(
        distance_parsed.source_index,
        distance_parsed.target_index,
        distance_parsed.weights,
        distance_parsed.node_count,
    )
    travel_dups = _duplicate_stats(
        travel_parsed.source_index,
        travel_parsed.target_index,
        travel_parsed.weights,
        travel_parsed.node_count,
    )
    _check_against_report(
        "distance",
        distance_path.name,
        distance_parsed,
        distance_stats,
        distance_dups,
        distance_meta,
        source["expected_nodes"],
        source["expected_arcs"],
    )
    _check_against_report(
        "travel-time",
        travel_time_path.name,
        travel_parsed,
        travel_stats,
        travel_dups,
        travel_meta,
        source["expected_nodes"],
        source["expected_arcs"],
    )
    if distance_parsed.node_count != travel_parsed.node_count:
        raise ValueError("blocker: distance and travel-time node counts differ")
    if distance_parsed.arc_count != travel_parsed.arc_count:
        raise ValueError("blocker: distance and travel-time arc counts differ")
    source_order_identical = bool(
        np.array_equal(distance_parsed.source_index, travel_parsed.source_index)
        and np.array_equal(distance_parsed.target_index, travel_parsed.target_index)
    )

    distance_csr = build_csr_graph(
        distance_parsed,
        dataset_id=dataset_id,
        source_id=source_id,
        graph_kind="distance",
    )
    travel_csr = build_csr_graph(
        travel_parsed,
        dataset_id=dataset_id,
        source_id=source_id,
        graph_kind="travel-time",
    )
    arc_mapping, mapping_stats = build_arc_mapping(
        distance_csr,
        travel_csr,
        dataset_id=dataset_id,
        source_id=source_id,
    )
    mapping_stats["source_arc_endpoint_order_identical"] = source_order_identical
    mapping_stats["csr_topology_arrays_identical"] = bool(
        np.array_equal(distance_csr.offsets, travel_csr.offsets)
        and np.array_equal(distance_csr.targets, travel_csr.targets)
    )

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    distance_out = output_dir / DISTANCE_FILENAME
    travel_out = output_dir / TRAVEL_TIME_FILENAME
    map_out = output_dir / ARC_MAP_FILENAME
    report_out = output_dir / REPORT_FILENAME
    manifest_out = output_dir / MANIFEST_FILENAME
    write_csr(distance_out, distance_csr)
    write_csr(travel_out, travel_csr)
    write_arc_mapping(map_out, arc_mapping)

    loaded_distance = read_csr(distance_out)
    loaded_travel = read_csr(travel_out)
    loaded_map = read_arc_mapping(map_out)
    round_trip = (
        loaded_distance.metadata == distance_csr.metadata
        and loaded_travel.metadata == travel_csr.metadata
        and loaded_map.metadata == arc_mapping.metadata
        and bool(np.array_equal(loaded_distance.offsets, distance_csr.offsets))
        and bool(np.array_equal(loaded_distance.targets, distance_csr.targets))
        and bool(np.array_equal(loaded_distance.weights, distance_csr.weights))
        and bool(np.array_equal(loaded_travel.offsets, travel_csr.offsets))
        and bool(np.array_equal(loaded_travel.targets, travel_csr.targets))
        and bool(np.array_equal(loaded_travel.weights, travel_csr.weights))
        and bool(np.array_equal(loaded_map.mapped_edge, arc_mapping.mapped_edge))
    )
    if not round_trip:
        raise ValueError("round-trip CSR/arc-map verification failed")

    node_count = distance_parsed.node_count
    edge_count = distance_parsed.arc_count
    counts_match_source = (
        int(loaded_distance.offsets.size - 1) == node_count == int(loaded_travel.offsets.size - 1)
        and int(loaded_distance.targets.size) == edge_count == int(loaded_travel.targets.size)
        and node_count == source["expected_nodes"]
        and edge_count == source["expected_arcs"]
    )
    expected_d_order = np.argsort(distance_parsed.source_index, kind="stable")
    expected_t_order = np.argsort(travel_parsed.source_index, kind="stable")
    weights_preserved_aligned = bool(
        np.array_equal(
            loaded_distance.targets,
            distance_parsed.target_index[expected_d_order].astype(np.uint32),
        )
        and np.array_equal(
            loaded_distance.weights,
            distance_parsed.weights[expected_d_order].astype(np.int64),
        )
        and np.array_equal(
            loaded_travel.targets,
            travel_parsed.target_index[expected_t_order].astype(np.uint32),
        )
        and np.array_equal(
            loaded_travel.weights,
            travel_parsed.weights[expected_t_order].astype(np.int64),
        )
    )
    if not weights_preserved_aligned:
        raise ValueError("CSR weights are not aligned with the source arc order")

    reconstructed_distance = np.sort(
        _pair_keys(
            _csr_source_indices(loaded_distance),
            loaded_distance.targets,
            node_count,
        )
    )
    reconstructed_travel = np.sort(
        _pair_keys(
            _csr_source_indices(loaded_travel),
            loaded_travel.targets,
            node_count,
        )
    )
    expected_distance = np.sort(
        _pair_keys(
            distance_parsed.source_index,
            distance_parsed.target_index,
            node_count,
        )
    )
    expected_travel = np.sort(
        _pair_keys(
            travel_parsed.source_index,
            travel_parsed.target_index,
            node_count,
        )
    )
    all_arcs_preserved = bool(
        np.array_equal(reconstructed_distance, expected_distance)
        and np.array_equal(reconstructed_travel, expected_travel)
        and np.array_equal(
            np.sort(loaded_travel.weights),
            np.sort(travel_parsed.weights.astype(np.int64)),
        )
        and np.array_equal(
            np.sort(loaded_distance.weights),
            np.sort(distance_parsed.weights.astype(np.int64)),
        )
    )
    if not all_arcs_preserved:
        raise ValueError("CSR output does not preserve the complete source arc multiset")

    mapping_values = loaded_map.mapped_edge
    mapping_is_permutation = bool(
        np.array_equal(
            np.sort(mapping_values),
            np.arange(edge_count, dtype=np.uint32),
        )
    )
    d_sources = _csr_source_indices(loaded_distance)
    t_sources = _csr_source_indices(loaded_travel)
    mapping_endpoints_match = bool(
        mapping_values.size == edge_count
        and mapping_is_permutation
        and np.array_equal(d_sources, t_sources[mapping_values])
        and np.array_equal(loaded_distance.targets, loaded_travel.targets[mapping_values])
    )
    if not mapping_endpoints_match:
        raise ValueError("arc mapping does not preserve source/target endpoint pairs")

    distance_sha = sha256_file(distance_out)
    travel_sha = sha256_file(travel_out)
    map_sha = sha256_file(map_out)
    manifest_sha = sha256_file(source_manifest_path)
    report_source_sha = sha256_file(source_report_path)

    blockers = [
        "No official N2 query set, protocol, or benchmark run was produced; query distribution/protocol must be locked with methodology first.",
        "DIMACS weights are stored as original integers; challenge9 documentation does not verify units/scale (units.verified_from_source=false), so no conversion to metres or seconds was applied.",
        "Coordinates were verified by checksum/header count only and are not embedded; no CRS or coordinate scale was inferred.",
        "This format is a dedicated DIMACS CSR (`DCSR`) because HRAG requires OSM way_id/direction/segment semantics; HRAG was not reused and no OSM metadata was fabricated.",
        "No routing algorithm, CH/Dijkstra implementation, benchmark harness, or query-set integration was changed or performed in this task.",
        "Arc pairing for parallel arcs relies on occurrence order within identical ordered endpoint pairs in the source files; the real sources have identical global endpoint order, but DIMACS provides no independent arc IDs.",
    ]
    manifest: dict[str, Any] = {
        "manifest_schema_version": "dimacs9-fla-benchmark-graph-manifest-1",
        "status": "built-and-validated",
        "dataset_id": dataset_id,
        "snapshot_id": snapshot_id,
        "role": "N2 benchmark graph input (DIMACS 9th USA-road FLA); separate from OSM Hà Nội and Hòa Lạc product graphs",
        "source": {
            "manifest": {
                "local_file": _display_path(source_manifest_path),
                "bytes": source_manifest_path.stat().st_size,
                "sha256": manifest_sha,
                "source_id": manifest_json.get("source_id"),
                "status": manifest_json.get("status"),
                "validated_at_utc": manifest_json.get("validated_at_utc"),
            },
            "validation_report": {
                "local_file": _display_path(source_report_path),
                "bytes": source_report_path.stat().st_size,
                "sha256": report_source_sha,
                "status": report_json.get("status"),
                "verdict": report_json.get("verdict"),
                "files_passed": report_json.get("files_passed"),
                "files_total": report_json.get("files_total"),
            },
            "license": manifest_json.get("license"),
            "attribution": manifest_json.get("attribution"),
            "units": manifest_json.get("units"),
            "files": {
                "distance": {
                    "filename": distance_meta["filename"],
                    "local_file": distance_meta["local_file"],
                    "bytes": distance_meta["bytes"],
                    "sha256": distance_meta["sha256"],
                    "role": distance_meta["role"],
                },
                "travel_time": {
                    "filename": travel_meta["filename"],
                    "local_file": travel_meta["local_file"],
                    "bytes": travel_meta["bytes"],
                    "sha256": travel_meta["sha256"],
                    "role": travel_meta["role"],
                },
                "coordinates": {
                    "filename": coords_meta["filename"],
                    "local_file": coords_meta["local_file"],
                    "bytes": coords_meta["bytes"],
                    "sha256": coords_meta["sha256"],
                    "role": coords_meta["role"],
                    "embedded_in_output": False,
                    "usage": "checksum and header node-count metadata only; no coordinate table, CRS, or scale inferred",
                },
            },
        },
        "input_validation": {
            "distance": {
                "node_count": distance_parsed.node_count,
                "arc_count": distance_parsed.arc_count,
                "weight_min": distance_stats["min"],
                "weight_max": distance_stats["max"],
                "weight_sum": distance_stats["sum"],
                "zero_weight_arcs": distance_stats["zero_weight_arcs"],
                "duplicate_arc_analysis": distance_dups,
            },
            "travel_time": {
                "node_count": travel_parsed.node_count,
                "arc_count": travel_parsed.arc_count,
                "weight_min": travel_stats["min"],
                "weight_max": travel_stats["max"],
                "weight_sum": travel_stats["sum"],
                "zero_weight_arcs": travel_stats["zero_weight_arcs"],
                "duplicate_arc_analysis": travel_dups,
            },
            "coordinates": {
                "header_node_count": coords_count,
                "header_line": f"p aux sp co {coords_count}",
                "loaded_into_memory": False,
            },
            "matches_source_validation_report": True,
        },
        "counts": {
            "nodes": node_count,
            "directed_arcs_per_graph": edge_count,
            "graphs": 2,
            "total_directed_arc_records": edge_count * 2,
            "mapped_arc_pairs": int(loaded_map.mapped_edge.size),
        },
        "node_mapping": {
            "dimacs_node_id_min": 1,
            "dimacs_node_id_max": node_count,
            "csr_index_min": 0,
            "csr_index_max": node_count - 1,
            "node_id_to_csr_index": "dimacs_node_id - 1",
            "csr_index_to_node_id": "csr_index + 1",
            "all_dimacs_nodes_in_range": True,
            "formula_bijective_on_range": True,
        },
        "format": {
            "name": "DCSR v1 compact directed CSR with aligned int64 weights",
            "endianness": "little",
            "header": "<4sHHQQQ magic='DCSR', version=1, flags=0, node_count uint64, edge_count uint64, metadata_length uint64",
            "metadata": "UTF-8 canonical JSON",
            "arrays": [
                "offsets: uint64[node_count + 1]",
                "targets: uint32[edge_count]",
                "weights: int64[edge_count]",
            ],
            "node_index": "0-based dense CSR node index; DIMACS node IDs are 1..node_count",
            "edge_order": "stable sort by source node index preserving original source arc order within each source node",
            "parallel_arcs_policy": "preserve all directed arcs including parallel arcs and exact duplicates; no deduplication",
            "weights_semantics": "original DIMACS signed integer weights stored unchanged as int64; no unit conversion",
        },
        "csr_graphs": {
            "distance": {
                "path": DISTANCE_FILENAME,
                "local_file": _display_path(distance_out),
                "sha256": distance_sha,
                "bytes": distance_out.stat().st_size,
                "graph_kind": "distance",
                "schema_version": CSR_SCHEMA_VERSION,
                "counts": {"nodes": node_count, "edges": edge_count},
                "weights": {
                    "dtype": "int64",
                    "alignment": "entry i is the weight of CSR edge index i",
                    **distance_stats,
                },
            },
            "travel_time": {
                "path": TRAVEL_TIME_FILENAME,
                "local_file": _display_path(travel_out),
                "sha256": travel_sha,
                "bytes": travel_out.stat().st_size,
                "graph_kind": "travel-time",
                "schema_version": CSR_SCHEMA_VERSION,
                "counts": {"nodes": node_count, "edges": edge_count},
                "weights": {
                    "dtype": "int64",
                    "alignment": "entry i is the weight of CSR edge index i",
                    **travel_stats,
                },
            },
            "format": {
                "name": "DCSR v1 compact directed CSR with aligned int64 weights",
                "endianness": "little",
                "header": "<4sHHQQQ magic='DCSR', version=1, flags=0, node_count uint64, edge_count uint64, metadata_length uint64",
                "metadata": "UTF-8 canonical JSON",
                "arrays": [
                    "offsets: uint64[node_count + 1]",
                    "targets: uint32[edge_count]",
                    "weights: int64[edge_count]",
                ],
                "node_index": "0-based dense CSR node index; DIMACS node IDs are 1..node_count",
                "edge_order": "stable sort by source node index preserving original source arc order within each source node",
                "parallel_arcs_policy": "preserve all directed arcs including parallel arcs and exact duplicates; no deduplication",
                "weights_semantics": "original DIMACS signed integer weights stored unchanged as int64; no unit conversion",
            },
        },
        "arc_mapping": {
            "path": ARC_MAP_FILENAME,
            "local_file": _display_path(map_out),
            "sha256": map_sha,
            "bytes": map_out.stat().st_size,
            "format": "DMAP v1 little-endian (header + UTF-8 metadata + uint32[edge_count])",
            "schema_version": MAP_SCHEMA_VERSION,
            "direction": "distance_csr_edge_index_to_travel_time_csr_edge_index",
            "policy": "verify equal ordered endpoint-pair multiset; pair arcs per ordered endpoint pair by occurrence rank in original source arc order",
            **mapping_stats,
        },
        "validation": {
            "round_trip": round_trip,
            "counts_match_source": counts_match_source,
            "weights_preserved_aligned": weights_preserved_aligned,
            "all_arcs_preserved": all_arcs_preserved,
            "mapping_is_permutation": mapping_is_permutation,
            "mapping_endpoints_match": mapping_endpoints_match,
            "topology_equivalent": bool(
                mapping_stats["grouped_topology_keys_identical"]
                and mapping_stats["mapped_edges"] == edge_count
            ),
            "summary": "PASS"
            if (
                round_trip
                and counts_match_source
                and weights_preserved_aligned
                and all_arcs_preserved
                and mapping_endpoints_match
            )
            else "FAIL",
        },
        "blockers": blockers,
        "not_performed": [
            "No N2 query set or official benchmark run",
            "No benchmark performance numbers",
            "No routing algorithm or harness changes",
            "No changes to OSM graph, Hòa Lạc data, or source manifests/checksums",
        ],
        "tool_versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "csr_format": "DCSR v1 (scripts/build_dimacs_benchmark_graph.py)",
            "arc_map_format": "DMAP v1 (scripts/build_dimacs_benchmark_graph.py)",
        },
        "reproduce": {
            "script": "scripts/build_dimacs_benchmark_graph.py",
            "command": "python scripts/build_dimacs_benchmark_graph.py",
        },
    }
    manifest["outputs"] = [
        {
            "path": DISTANCE_FILENAME,
            "local_file": _display_path(distance_out),
            "role": "distance CSR graph with aligned int64 weights",
            "bytes": distance_out.stat().st_size,
            "sha256": distance_sha,
        },
        {
            "path": TRAVEL_TIME_FILENAME,
            "local_file": _display_path(travel_out),
            "role": "travel-time CSR graph with aligned int64 weights",
            "bytes": travel_out.stat().st_size,
            "sha256": travel_sha,
        },
        {
            "path": ARC_MAP_FILENAME,
            "local_file": _display_path(map_out),
            "role": "distance CSR edge -> travel-time CSR edge mapping",
            "bytes": map_out.stat().st_size,
            "sha256": map_sha,
        },
    ]
    _write_report(report_out, manifest)
    report_sha = sha256_file(report_out)
    manifest["outputs"].append(
        {
            "path": REPORT_FILENAME,
            "local_file": _display_path(report_out),
            "role": "validation report",
            "bytes": report_out.stat().st_size,
            "sha256": report_sha,
        }
    )
    manifest["validation_report"] = {
        "path": REPORT_FILENAME,
        "local_file": _display_path(report_out),
        "sha256": report_sha,
    }
    manifest_out.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return manifest


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--distance-gr", type=Path, default=DISTANCE_SOURCE)
    parser.add_argument("--travel-time-gr", type=Path, default=TRAVEL_TIME_SOURCE)
    parser.add_argument("--coordinates", type=Path, default=COORDINATES_SOURCE)
    parser.add_argument("--source-manifest", type=Path, default=SOURCE_MANIFEST)
    parser.add_argument("--source-report", type=Path, default=SOURCE_REPORT)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    parser.add_argument("--dataset-id", default=DATASET_ID)
    parser.add_argument("--snapshot-id", default=SNAPSHOT_ID)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    manifest = build_dimacs_benchmark_graph(
        args.distance_gr,
        args.travel_time_gr,
        args.coordinates,
        args.source_manifest,
        args.source_report,
        args.output_dir,
        dataset_id=args.dataset_id,
        snapshot_id=args.snapshot_id,
    )
    counts = manifest["counts"]
    print(
        f"Built DIMACS benchmark CSR: {counts['nodes']:,} nodes, "
        f"{counts['directed_arcs_per_graph']:,} arcs per graph (distance + travel-time), "
        f"mapping identity={manifest['arc_mapping']['mapping_is_identity']}"
    )
    for artifact in manifest["outputs"]:
        print(
            f"  {artifact['path']}: {artifact['bytes']} bytes, SHA-256 {artifact['sha256']}"
        )
    print(f"Manifest: {_display_path(Path(args.output_dir) / MANIFEST_FILENAME)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
