"""Compact directed adjacency (F1) with OSM source mapping.

Format (little-endian)::

    header   <4sHHQQQ   magic="HRAG", version=1, flags=0,
                         node_count, edge_count, metadata_length
    metadata JSON       dataset_id, snapshot_id, schema_version, crs
    offsets  <n+1>Q     CSR offsets into the edge arrays
    node_ids <n>Q       OSM node ID for each node index
    targets  <m>I       destination node index for each edge
    way_ids  <m>Q       source OSM way ID for each edge
    dirs     <m>b       +1 along way node order, -1 against it
    segments <m>I       zero-based segment index inside the source way

An edge ID is its index in the edge arrays; the writer sorts edges
deterministically by (source index, target index, way ID, direction, segment).
"""

from __future__ import annotations

import json
import struct
import sys
from array import array
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

MAGIC = b"HRAG"
VERSION = 1
HEADER = struct.Struct("<4sHHQQQ")
METADATA_KEYS = ("dataset_id", "snapshot_id", "schema_version", "crs")


@dataclass(frozen=True, slots=True)
class DirectedEdge:
    from_node: int
    to_node: int
    way_id: int
    direction: int = 1
    segment: int = 0


class AdjacencyGraph:
    def __init__(
        self,
        metadata: dict[str, Any],
        node_ids: tuple[int, ...],
        offsets: tuple[int, ...],
        edges: tuple[DirectedEdge, ...],
    ) -> None:
        self.metadata = metadata
        self.node_ids = node_ids
        self.offsets = offsets
        self.edges = edges
        self._index = {node_id: index for index, node_id in enumerate(node_ids)}

    def neighbors(self, node_id: int) -> tuple[DirectedEdge, ...]:
        try:
            index = self._index[node_id]
        except KeyError as error:
            raise KeyError(f"OSM node {node_id} is not in this graph") from error
        return self.edges[self.offsets[index] : self.offsets[index + 1]]


def write_adjacency(
    path: str | Path,
    nodes: Iterable[int],
    edges: Iterable[DirectedEdge],
    metadata: dict[str, Any],
) -> None:
    """Write a deterministic compact adjacency file."""
    meta_bytes = _encode_metadata(metadata)
    node_ids = tuple(sorted(_check_node_id(node) for node in nodes))
    if len(set(node_ids)) != len(node_ids):
        raise ValueError("duplicate OSM node IDs")
    if len(node_ids) > 0xFFFFFFFF:
        raise ValueError("graph exceeds uint32 node-index limit")
    index = {node_id: position for position, node_id in enumerate(node_ids)}

    checked: list[tuple[int, int, DirectedEdge]] = []
    seen: set[tuple[int, int, int, int, int]] = set()
    for edge in edges:
        if not isinstance(edge, DirectedEdge):
            raise TypeError("edges must be DirectedEdge instances")
        _check_edge(edge, index)
        key = (
            index[edge.from_node],
            index[edge.to_node],
            edge.way_id,
            edge.direction,
            edge.segment,
        )
        if key in seen:
            raise ValueError(f"duplicate edge {edge}")
        seen.add(key)
        checked.append((key[0], key[1], edge))
    checked.sort(key=lambda item: (item[0], item[1], item[2].way_id, item[2].direction, item[2].segment))

    counts = [0] * len(node_ids)
    for source_index, _, _ in checked:
        counts[source_index] += 1
    offsets = [0]
    for count in counts:
        offsets.append(offsets[-1] + count)

    targets = [index[edge.to_node] for _, _, edge in checked]
    way_ids = [edge.way_id for _, _, edge in checked]
    directions = [edge.direction for _, _, edge in checked]
    segments = [edge.segment for _, _, edge in checked]

    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("wb") as handle:
        handle.write(HEADER.pack(MAGIC, VERSION, 0, len(node_ids), len(checked), len(meta_bytes)))
        handle.write(meta_bytes)
        _write_array(handle, "Q", offsets)
        _write_array(handle, "Q", list(node_ids))
        _write_array(handle, "I", targets)
        _write_array(handle, "Q", way_ids)
        _write_array(handle, "b", directions)
        _write_array(handle, "I", segments)


def read_adjacency(path: str | Path) -> AdjacencyGraph:
    """Read and validate a compact adjacency file."""
    source = Path(path)
    with source.open("rb") as handle:
        header = handle.read(HEADER.size)
        if len(header) != HEADER.size:
            raise ValueError("truncated adjacency header")
        magic, version, flags, node_count, edge_count, meta_length = HEADER.unpack(header)
        if magic != MAGIC:
            raise ValueError("bad adjacency magic")
        if version != VERSION:
            raise ValueError(f"unsupported adjacency version {version}")
        if flags != 0:
            raise ValueError(f"unsupported adjacency flags {flags}")
        expected = (
            HEADER.size
            + meta_length
            + (node_count + 1) * 8
            + node_count * 8
            + edge_count * 4
            + edge_count * 8
            + edge_count
            + edge_count * 4
        )
        if source.stat().st_size != expected:
            raise ValueError("adjacency file size does not match its header")

        meta_bytes = handle.read(meta_length)
        metadata = _decode_metadata(meta_bytes)
        offsets = _read_array(handle, "Q", node_count + 1)
        node_ids = _read_array(handle, "Q", node_count)
        targets = _read_array(handle, "I", edge_count)
        way_ids = _read_array(handle, "Q", edge_count)
        directions = _read_array(handle, "b", edge_count)
        segments = _read_array(handle, "I", edge_count)

    if len(set(node_ids)) != len(node_ids):
        raise ValueError("duplicate OSM node IDs in adjacency file")
    if any(node_id <= 0 for node_id in node_ids):
        raise ValueError("invalid OSM node ID in adjacency file")
    if offsets[0] != 0 or offsets[-1] != edge_count:
        raise ValueError("invalid CSR offsets")
    if any(left > right for left, right in zip(offsets, offsets[1:])):
        raise ValueError("CSR offsets are not monotonic")
    if any(target >= node_count for target in targets):
        raise ValueError("edge target index is out of range")

    edges: list[DirectedEdge] = []
    for source_index in range(node_count):
        for edge_index in range(offsets[source_index], offsets[source_index + 1]):
            edge = DirectedEdge(
                node_ids[source_index],
                node_ids[targets[edge_index]],
                way_ids[edge_index],
                directions[edge_index],
                segments[edge_index],
            )
            if edge.from_node == edge.to_node:
                raise ValueError("self-loop in adjacency file")
            if edge.way_id <= 0 or edge.direction not in (-1, 1) or edge.segment < 0:
                raise ValueError("invalid edge source mapping in adjacency file")
            edges.append(edge)
    if len(edges) != edge_count:
        raise ValueError("edge count does not match CSR offsets")
    return AdjacencyGraph(metadata, tuple(node_ids), tuple(offsets), tuple(edges))


def edges_from_way(
    node_ids: Iterable[int], way_id: int, oneway: str | None = None
) -> list[DirectedEdge]:
    """Expand one OSM way into directed segment edges.

    Only an explicit ``oneway`` tag is used here. Implicit oneway rules by
    highway class belong to Phase 3, not to the F1 packer.
    """
    ids = [_check_node_id(node) for node in node_ids]
    if len(ids) < 2:
        raise ValueError("a way needs at least 2 nodes")
    if any(start == end for start, end in zip(ids, ids[1:])):
        raise ValueError("a way repeats consecutive OSM node IDs")
    _check_way_id(way_id)
    value = (oneway or "").strip().lower()
    directions: tuple[int, ...]
    if value in {"", "no", "false", "0"}:
        directions = (1, -1)
    elif value in {"yes", "true", "1"}:
        directions = (1,)
    elif value in {"-1", "reverse"}:
        directions = (-1,)
    else:
        raise ValueError(f"unsupported explicit oneway value {oneway!r}")

    edges: list[DirectedEdge] = []
    for segment, (start, end) in enumerate(zip(ids, ids[1:])):
        for direction in directions:
            edges.append(
                DirectedEdge(
                    start if direction == 1 else end,
                    end if direction == 1 else start,
                    way_id,
                    direction,
                    segment,
                )
            )
    return edges


def _encode_metadata(metadata: dict[str, Any]) -> bytes:
    if not isinstance(metadata, dict):
        raise TypeError("metadata must be a dict")
    for key in METADATA_KEYS:
        value = metadata.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"metadata.{key} must be a non-empty string")
    return json.dumps(metadata, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _decode_metadata(raw: bytes) -> dict[str, Any]:
    try:
        metadata = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("invalid adjacency metadata") from error
    if not isinstance(metadata, dict):
        raise ValueError("adjacency metadata must be an object")
    for key in METADATA_KEYS:
        if not isinstance(metadata.get(key), str) or not metadata[key].strip():
            raise ValueError(f"adjacency metadata.{key} is missing")
    return metadata


def _check_node_id(value: Any) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ValueError(f"OSM node ID must be a positive integer, got {value!r}")
    return value


def _check_way_id(value: Any) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ValueError(f"OSM way ID must be a positive integer, got {value!r}")
    return value


def _check_edge(edge: DirectedEdge, index: dict[int, int]) -> None:
    _check_node_id(edge.from_node)
    _check_node_id(edge.to_node)
    _check_way_id(edge.way_id)
    if edge.from_node not in index or edge.to_node not in index:
        raise ValueError(f"edge references unknown OSM node: {edge}")
    if edge.from_node == edge.to_node:
        raise ValueError(f"self-loop is not allowed: {edge}")
    if (
        not isinstance(edge.direction, int)
        or isinstance(edge.direction, bool)
        or edge.direction not in (-1, 1)
    ):
        raise ValueError(f"edge direction must be +1 or -1: {edge}")
    if not isinstance(edge.segment, int) or isinstance(edge.segment, bool) or edge.segment < 0:
        raise ValueError(f"edge segment must be a non-negative integer: {edge}")


def _write_array(handle: Any, typecode: str, values: list[int]) -> None:
    data = array(typecode, values)
    if sys.byteorder != "little":
        data.byteswap()
    handle.write(data.tobytes())


def _read_array(handle: Any, typecode: str, count: int) -> tuple[int, ...]:
    width = array(typecode).itemsize
    raw = handle.read(count * width)
    if len(raw) != count * width:
        raise ValueError("truncated adjacency array")
    values = array(typecode)
    values.frombytes(raw)
    if sys.byteorder != "little":
        values.byteswap()
    return tuple(values)
