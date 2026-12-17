"""Minimal, validated parsers for weighted DIMACS 9 shortest-path files.

DIMACS weights are kept as integers with their original units; this module never
converts a weighted graph into an unweighted one.
"""

from __future__ import annotations

import gzip
import math
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO


@dataclass(frozen=True, slots=True)
class DimacsArc:
    source: int
    target: int
    weight: int


@dataclass(frozen=True, slots=True)
class DimacsGraph:
    problem: str
    node_count: int
    arc_count: int
    arcs: tuple[DimacsArc, ...]


@dataclass(frozen=True, slots=True)
class DimacsCoordinates:
    node_count: int
    coordinates: tuple[tuple[int, float, float], ...]


def parse_gr(path: str | Path) -> DimacsGraph:
    """Parse a DIMACS ``.gr``/``.gr.gz`` weighted graph (1-based node IDs)."""
    header: tuple[str, int, int] | None = None
    arcs: list[DimacsArc] = []
    with _open_text(path) as handle:
        for line_number, line in enumerate(handle, start=1):
            line = line.strip()
            if not line or line.startswith("c"):
                continue
            fields = line.split()
            if fields[0] == "p":
                if header is not None:
                    raise ValueError(f"line {line_number}: duplicate DIMACS header")
                if len(fields) != 4 or fields[1] != "sp":
                    raise ValueError(f"line {line_number}: expected 'p sp <nodes> <arcs>'")
                node_count = _positive_int(fields[2], line_number, "node count")
                arc_count = _positive_int(fields[3], line_number, "arc count", allow_zero=True)
                header = ("sp", node_count, arc_count)
            elif fields[0] == "a":
                if header is None:
                    raise ValueError(f"line {line_number}: arc before DIMACS header")
                if len(fields) != 4:
                    raise ValueError(f"line {line_number}: expected 'a <u> <v> <weight>'")
                source = _positive_int(fields[1], line_number, "arc source")
                target = _positive_int(fields[2], line_number, "arc target")
                if source > header[1] or target > header[1]:
                    raise ValueError(f"line {line_number}: arc node outside 1..{header[1]}")
                weight = _int(fields[3], line_number, "arc weight")
                if weight < 0:
                    raise ValueError(f"line {line_number}: negative arc weight")
                arcs.append(DimacsArc(source, target, weight))
            else:
                raise ValueError(f"line {line_number}: unknown DIMACS record {fields[0]!r}")

    if header is None:
        raise ValueError("missing DIMACS header")
    if len(arcs) != header[2]:
        raise ValueError(f"header declares {header[2]} arcs, parsed {len(arcs)}")
    return DimacsGraph(header[0], header[1], header[2], tuple(arcs))


def parse_co(path: str | Path) -> DimacsCoordinates:
    """Parse a DIMACS ``.co``/``.co.gz`` coordinate file (1-based node IDs)."""
    node_count: int | None = None
    coordinates: dict[int, tuple[float, float]] = {}
    with _open_text(path) as handle:
        for line_number, line in enumerate(handle, start=1):
            line = line.strip()
            if not line or line.startswith("c"):
                continue
            fields = line.split()
            if fields[0] == "p":
                if node_count is not None:
                    raise ValueError(f"line {line_number}: duplicate DIMACS coordinate header")
                node_count = _positive_int(fields[-1], line_number, "coordinate node count")
            elif fields[0] == "v":
                if node_count is None:
                    raise ValueError(f"line {line_number}: coordinate before DIMACS header")
                if len(fields) != 4:
                    raise ValueError(f"line {line_number}: expected 'v <node> <x> <y>'")
                node_id = _positive_int(fields[1], line_number, "coordinate node")
                if node_id > node_count:
                    raise ValueError(f"line {line_number}: node outside 1..{node_count}")
                if node_id in coordinates:
                    raise ValueError(f"line {line_number}: duplicate coordinate for node {node_id}")
                x = _float(fields[2], line_number, "coordinate x")
                y = _float(fields[3], line_number, "coordinate y")
                coordinates[node_id] = (x, y)
            else:
                raise ValueError(f"line {line_number}: unknown DIMACS coordinate record {fields[0]!r}")

    if node_count is None:
        raise ValueError("missing DIMACS coordinate header")
    if len(coordinates) != node_count:
        raise ValueError(f"header declares {node_count} coordinates, parsed {len(coordinates)}")
    return DimacsCoordinates(
        node_count,
        tuple((node_id, x, y) for node_id, (x, y) in sorted(coordinates.items())),
    )


def _open_text(path: str | Path) -> TextIO:
    source = Path(path)
    if source.suffix == ".gz":
        return gzip.open(source, "rt", encoding="utf-8")
    return source.open("r", encoding="utf-8")


def _positive_int(value: str, line: int, field: str, allow_zero: bool = False) -> int:
    number = _int(value, line, field)
    if number < 0 or (number == 0 and not allow_zero):
        raise ValueError(f"line {line}: {field} must be {'non-negative' if allow_zero else 'positive'}")
    return number


def _int(value: str, line: int, field: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"line {line}: {field} must be an integer") from error


def _float(value: str, line: int, field: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"line {line}: {field} must be a number") from error
    if not math.isfinite(number):
        raise ValueError(f"line {line}: {field} must be finite")
    return number
