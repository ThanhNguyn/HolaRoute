#!/usr/bin/env python3
"""Convert an OSM HRAG v1 graph + HRWD v1 distance sidecar into a native DCSR file.

The native N2 engine (``engine/native/n2_bench.cpp``) loads only ``DCSR`` with
``int64`` weights, while the OSM benchmark graph stores topology in ``HRAG`` and
length weights in ``HRWD`` (``float64`` metres, rounded to 0.001 m by
``scripts/build_hanoi_benchmark_graph.py``).  This adapter preserves every node,
directed arc, parallel arc and CSR edge index 1:1, and converts each weight to
integer millimetres only when the stored ``float64`` is exactly the nearest
IEEE-754 value of ``k / 1000`` (no silent rounding).  Any weight that is not on
that exact millimetre grid is rejected.

Node indices are unchanged: DCSR node index ``i`` is HRAG node index ``i`` (the
index into HRAG's sorted ``node_ids`` table).  Source artifacts are read-only and
existing outputs are never overwritten.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
import tempfile
from pathlib import Path
from typing import Any, Sequence

import numpy as np

HRAG_HEADER = struct.Struct("<4sHHQQQ")
HRWD_HEADER = struct.Struct("<4sHHQ")
DCSR_HEADER = struct.Struct("<4sHHQQQ")

HRAG_MAGIC = b"HRAG"
HRWD_MAGIC = b"HRWD"
DCSR_MAGIC = b"DCSR"
UINT32_MAX = 2**32 - 1
INT64_MAX = 2**63 - 1
DCSR_INF = INT64_MAX // 4
WEIGHT_SCALE = 1000
DCSR_SCHEMA_VERSION = "osm-hanoi-dcsr-adapter-1"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_hrag(
    path: Path,
) -> tuple[dict[str, Any], np.ndarray, np.ndarray, np.ndarray, int]:
    with path.open("rb") as handle:
        header = handle.read(HRAG_HEADER.size)
        if len(header) != HRAG_HEADER.size:
            raise ValueError("truncated HRAG header")
        magic, version, flags, node_count, edge_count, meta_len = HRAG_HEADER.unpack(header)
        if magic != HRAG_MAGIC:
            raise ValueError("bad HRAG magic")
        if version != 1 or flags != 0:
            raise ValueError(f"unsupported HRAG version/flags: {version}/{flags}")
        if node_count > UINT32_MAX or edge_count > UINT32_MAX:
            raise ValueError("HRAG node/edge count exceeds uint32 range")
        expected_size = (
            HRAG_HEADER.size
            + meta_len
            + (node_count + 1) * 8
            + node_count * 8
            + edge_count * 4
            + edge_count * 8
            + edge_count
            + edge_count * 4
        )
        if path.stat().st_size != expected_size:
            raise ValueError("HRAG file size does not match its header")
        meta_bytes = handle.read(meta_len)
        try:
            metadata = json.loads(meta_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ValueError("invalid HRAG metadata JSON") from error
        if not isinstance(metadata, dict):
            raise ValueError("HRAG metadata must be a JSON object")
        for key in ("dataset_id", "snapshot_id", "schema_version", "crs"):
            if not isinstance(metadata.get(key), str) or not metadata[key].strip():
                raise ValueError(f"HRAG metadata.{key} is missing or not a string")
        if metadata["schema_version"] != "benchmark-graph-1":
            raise ValueError(f"unexpected HRAG schema_version: {metadata['schema_version']!r}")

        def read_array(dtype: str, count: int) -> np.ndarray:
            raw = handle.read(count * np.dtype(dtype).itemsize)
            if len(raw) != count * np.dtype(dtype).itemsize:
                raise ValueError("truncated HRAG array")
            return np.frombuffer(raw, dtype=dtype).copy()

        offsets = read_array("<u8", node_count + 1)
        node_ids = read_array("<u8", node_count)
        targets = read_array("<u4", edge_count)
        way_ids = read_array("<u8", edge_count)
        directions = read_array("<i1", edge_count)
        segments = read_array("<u4", edge_count)
        if handle.read(1):
            raise ValueError("trailing bytes after HRAG arrays")

    if offsets.shape != (node_count + 1,):
        raise ValueError("HRAG offsets length does not match node count + 1")
    if int(offsets[0]) != 0 or int(offsets[-1]) != edge_count:
        raise ValueError("invalid HRAG offset endpoints")
    if edge_count and bool(np.any(offsets[1:] < offsets[:-1])):
        raise ValueError("HRAG offsets are not monotonic")
    if node_ids.size and (int(node_ids.min()) <= 0 or bool(np.any(node_ids[1:] <= node_ids[:-1]))):
        raise ValueError("HRAG node_ids must be positive and strictly increasing")
    if edge_count and bool(np.any(targets >= node_count)):
        raise ValueError("HRAG edge target index is out of range")
    if edge_count and bool(np.any(way_ids == 0)):
        raise ValueError("HRAG contains an invalid way_id")
    if edge_count and bool(np.any((directions != 1) & (directions != -1))):
        raise ValueError("HRAG direction must be +1 or -1")
    if edge_count:
        source_of_edge = np.repeat(
            np.arange(node_count, dtype=np.uint64), np.diff(offsets).astype(np.int64)
        )
        if bool(np.any(source_of_edge == targets)):
            raise ValueError("HRAG contains a self-loop")
    return metadata, offsets, node_ids, targets, edge_count


def _read_hrwd(path: Path, expected_count: int) -> np.ndarray:
    with path.open("rb") as handle:
        header = handle.read(HRWD_HEADER.size)
        if len(header) != HRWD_HEADER.size:
            raise ValueError("truncated HRWD header")
        magic, version, flags, count = HRWD_HEADER.unpack(header)
        if magic != HRWD_MAGIC:
            raise ValueError("bad HRWD magic")
        if version != 1 or flags != 0:
            raise ValueError(f"unsupported HRWD version/flags: {version}/{flags}")
        if count != expected_count:
            raise ValueError(
                f"HRWD weight count {count} does not match HRAG edge count {expected_count}"
            )
        expected_size = HRWD_HEADER.size + count * 8
        if path.stat().st_size != expected_size:
            raise ValueError("HRWD file size does not match its header")
        raw = handle.read(count * 8)
        if len(raw) != count * 8:
            raise ValueError("truncated HRWD weights")
        if handle.read(1):
            raise ValueError("trailing bytes after HRWD weights")
    weights = np.frombuffer(raw, dtype="<f8").copy()
    if weights.shape != (count,):
        raise ValueError("HRWD weight array length does not match edge count")
    if count and not bool(np.all(np.isfinite(weights))):
        raise ValueError("HRWD contains non-finite weights")
    if count and bool(np.any(weights < 0)):
        raise ValueError("HRWD contains negative weights")
    return weights


def _weights_to_millimetres(weights: np.ndarray) -> np.ndarray:
    """Return int64 millimetres; reject any value that is not exactly on the grid."""
    if weights.size == 0:
        return np.empty(0, dtype="<i8")
    scaled = weights.astype(np.float64) * float(WEIGHT_SCALE)
    if not bool(np.all(np.isfinite(scaled))):
        raise ValueError("HRWD weight overflows while scaling to millimetres")
    rounded = np.rint(scaled)
    if bool(np.any(rounded < 0)) or bool(np.any(rounded > float(INT64_MAX))):
        raise ValueError("HRWD weight is outside the int64 millimetre range")
    millimetres = rounded.astype("<i8")
    restored = millimetres.astype(np.float64) / float(WEIGHT_SCALE)
    if not bool(np.array_equal(restored, weights.astype(np.float64))):
        bad = int(np.flatnonzero(restored != weights.astype(np.float64))[0])
        raise ValueError(
            "HRWD weight is not exactly representable as integer millimetres: "
            f"edge {bad} has {float(weights[bad])!r}"
        )
    return millimetres


def _lookup_node_index(node_ids: np.ndarray, node_id: Any, field: str) -> int:
    if not isinstance(node_id, int) or isinstance(node_id, bool) or node_id <= 0:
        raise ValueError(f"query {field} must be a positive integer node ID")
    pos = int(np.searchsorted(node_ids, node_id))
    if pos >= node_ids.size or int(node_ids[pos]) != node_id:
        raise ValueError(f"query {field} {node_id} does not exist in HRAG node_ids")
    return pos


def validate_query_mapping(payload: dict[str, Any], node_ids: np.ndarray, edge_count: int) -> None:
    """Verify query CSR indices and node IDs match the HRAG/DCSR node table."""
    if not isinstance(payload, dict):
        raise ValueError("query payload must be a JSON object")
    dataset = payload.get("dataset")
    if isinstance(dataset, dict):
        if "node_count" in dataset and int(dataset["node_count"]) != int(node_ids.size):
            raise ValueError("query dataset node_count does not match HRAG node count")
        if "edge_count" in dataset and int(dataset["edge_count"]) != edge_count:
            raise ValueError("query dataset edge_count does not match HRAG edge count")
    queries = payload.get("queries")
    if not isinstance(queries, list) or not queries:
        raise ValueError("query payload has no queries")
    node_count = int(node_ids.size)
    for index, query in enumerate(queries):
        if not isinstance(query, dict):
            raise ValueError(f"query {index} is not an object")
        if "source_csr" in query or "target_csr" in query:
            source, target = query.get("source_csr"), query.get("target_csr")
            label = "csr"
        else:
            source, target = query.get("source"), query.get("target")
            label = "index"
        for name, value in (("source", source), ("target", target)):
            if not isinstance(value, int) or isinstance(value, bool):
                raise ValueError(f"query {index} {name} {label} must be an integer")
            if not (0 <= value < node_count):
                raise ValueError(f"query {index} {name} {label} {value} is out of range")
        if source == target:
            raise ValueError(f"query {index} has identical source and target")
        for name, value in (("source", source), ("target", target)):
            id_field = f"{name}_node_id"
            if id_field in query:
                node_id = query[id_field]
                mapped = _lookup_node_index(node_ids, node_id, id_field)
                if mapped != value:
                    raise ValueError(
                        f"query {index} {id_field} {node_id} maps to CSR index {mapped}, "
                        f"not {value}"
                    )


def _build_metadata(
    hrag_meta: dict[str, Any],
    hrag_sha: str,
    hrwd_sha: str,
) -> dict[str, Any]:
    return {
        "dataset_id": hrag_meta["dataset_id"],
        "snapshot_id": hrag_meta["snapshot_id"],
        "schema_version": DCSR_SCHEMA_VERSION,
        "graph_kind": "distance",
        "node_id_mapping": (
            "dcsr_node_index == hrag_node_index into the sorted HRAG node_ids table; "
            "OSM node IDs remain in the source HRAG"
        ),
        "weight_unit": "millimetre",
        "source_weight_unit": "metre",
        "weight_scale": WEIGHT_SCALE,
        "source_format": "HRAG v1 + HRWD v1",
        "source_hrag_sha256": hrag_sha,
        "source_hrwd_sha256": hrwd_sha,
    }


def _read_dcsr_arrays(path: Path) -> tuple[int, int, dict[str, Any], np.ndarray, np.ndarray, np.ndarray]:
    with path.open("rb") as handle:
        header = handle.read(DCSR_HEADER.size)
        if len(header) != DCSR_HEADER.size:
            raise ValueError("truncated DCSR header")
        magic, version, flags, n, m, meta_len = DCSR_HEADER.unpack(header)
        if magic != DCSR_MAGIC or version != 1 or flags != 0:
            raise ValueError("invalid DCSR header")
        expected = DCSR_HEADER.size + meta_len + (n + 1) * 8 + m * 4 + m * 8
        if path.stat().st_size != expected:
            raise ValueError("DCSR file size does not match header")
        metadata = json.loads(handle.read(meta_len).decode("utf-8"))
        raw_offsets = handle.read((n + 1) * 8)
        raw_targets = handle.read(m * 4)
        raw_weights = handle.read(m * 8)
        if handle.read(1) or len(raw_offsets) != (n + 1) * 8 or len(raw_targets) != m * 4 or len(raw_weights) != m * 8:
            raise ValueError("truncated DCSR arrays")
    offsets = np.frombuffer(raw_offsets, dtype="<u8").copy()
    targets = np.frombuffer(raw_targets, dtype="<u4").copy()
    weights = np.frombuffer(raw_weights, dtype="<i8").copy()
    if n == 0:
        raise ValueError("DCSR must have at least one node")
    if int(offsets[0]) != 0 or int(offsets[-1]) != m or (m and bool(np.any(offsets[1:] < offsets[:-1]))):
        raise ValueError("invalid DCSR offsets")
    if m and bool(np.any(targets >= n)):
        raise ValueError("DCSR target out of range")
    if m and bool(np.any(weights < 0)):
        raise ValueError("negative DCSR weight")
    return n, m, metadata, offsets, targets, weights


def convert(
    hrag_path: Path,
    hrwd_path: Path,
    output_path: Path,
    *,
    query_json_path: Path | None = None,
) -> dict[str, Any]:
    """Validate HRAG+HRWD and write a new DCSR; never overwrite output_path."""
    hrag_path = Path(hrag_path)
    hrwd_path = Path(hrwd_path)
    output_path = Path(output_path)
    if output_path.exists():
        raise FileExistsError(f"refusing to overwrite existing output: {output_path}")
    for label, path in (("HRAG", hrag_path), ("HRWD", hrwd_path)):
        if not path.is_file():
            raise FileNotFoundError(f"{label} not found: {path}")

    hrag_meta, offsets, node_ids, targets, edge_count = _read_hrag(hrag_path)
    node_count = int(node_ids.size)
    if node_count == 0:
        raise ValueError(
            "empty HRAG graph (0 nodes) cannot be represented as native DCSR: "
            "n2_bench.cpp requires node_count >= 1"
        )
    weights_metres = _read_hrwd(hrwd_path, edge_count)
    weights_mm = _weights_to_millimetres(weights_metres)

    if edge_count:
        max_route_cost = (node_count - 1) * int(weights_mm.max())
        if max_route_cost >= DCSR_INF:
            raise ValueError(
                "worst-case simple-path cost in millimetres reaches the native "
                "engine INF threshold; conversion would break reachability"
            )

    query_summary: dict[str, Any] | None = None
    if query_json_path is not None:
        query_path = Path(query_json_path)
        query_payload = json.loads(query_path.read_text(encoding="utf-8"))
        validate_query_mapping(query_payload, node_ids, edge_count)
        query_summary = {
            "path": query_path.as_posix(),
            "queries": len(query_payload["queries"]),
            "sha256": _sha256(query_path),
        }

    hrag_sha = _sha256(hrag_path)
    hrwd_sha = _sha256(hrwd_path)
    metadata = _build_metadata(hrag_meta, hrag_sha, hrwd_sha)
    meta_bytes = json.dumps(metadata, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{output_path.name}.", suffix=".tmp", dir=output_path.parent)
    temp_path = Path(temp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(
                DCSR_HEADER.pack(
                    DCSR_MAGIC, 1, 0, node_count, edge_count, len(meta_bytes)
                )
            )
            handle.write(meta_bytes)
            handle.write(offsets.astype("<u8").tobytes(order="C"))
            handle.write(targets.astype("<u4").tobytes(order="C"))
            handle.write(weights_mm.astype("<i8").tobytes(order="C"))
        # Re-read with the same checks as the native loader before publishing.
        n, m, read_meta, read_offsets, read_targets, read_weights = _read_dcsr_arrays(temp_path)
        if (
            n != node_count
            or m != edge_count
            or read_meta != metadata
            or not np.array_equal(read_offsets, offsets)
            or not np.array_equal(read_targets, targets)
            or not np.array_equal(read_weights, weights_mm)
        ):
            raise ValueError("DCSR round-trip validation failed")
        if output_path.exists():
            raise FileExistsError(f"refusing to overwrite existing output: {output_path}")
        os.replace(temp_path, output_path)
    finally:
        if temp_path.exists():
            temp_path.unlink()

    return {
        "output": output_path.as_posix(),
        "dataset_id": hrag_meta["dataset_id"],
        "snapshot_id": hrag_meta["snapshot_id"],
        "nodes": node_count,
        "edges": edge_count,
        "weight_unit": "millimetre",
        "source_weight_unit": "metre",
        "weight_scale": WEIGHT_SCALE,
        "output_sha256": _sha256(output_path),
        "output_bytes": output_path.stat().st_size,
        "source_hrag_sha256": hrag_sha,
        "source_hrwd_sha256": hrwd_sha,
        "queries_validated": query_summary,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hrag", type=Path, required=True, help="input HRAG v1 graph")
    parser.add_argument("--hrwd", type=Path, required=True, help="input HRWD v1 distance weights")
    parser.add_argument("--output", type=Path, required=True, help="new DCSR output path")
    parser.add_argument(
        "--query-json",
        type=Path,
        help="optional query JSON whose CSR indices/node IDs are validated (read-only)",
    )
    args = parser.parse_args(argv)
    report = convert(
        args.hrag,
        args.hrwd,
        args.output,
        query_json_path=args.query_json,
    )
    print(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
