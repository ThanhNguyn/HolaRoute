#!/usr/bin/env python3
"""Validate the DIMACS 9th Challenge FLA files and refresh report + manifest.

All large files are streamed.  Parser checks run in a child process so the
large ``parse_gr``/``parse_co`` objects are released before the next file.
The script exits non-zero when any expected file fails validation.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

RAW_DIR = ROOT / "data" / "raw" / "dimacs9-fla"
REPORT_PATH = ROOT / "data" / "reports" / "dimacs9-fla-validation.json"
MANIFEST_PATH = ROOT / "data" / "manifests" / "dimacs-usa-road-d-fla.json"

EXPECTED_NODES = 1_070_376
EXPECTED_ARCS = 2_712_798
EXPECTED_GR_HEADER = f"p sp {EXPECTED_NODES} {EXPECTED_ARCS}"
EXPECTED_CO_HEADER = f"p aux sp co {EXPECTED_NODES}"

REPLAY = "https://web.archive.org/web/{ts}id_/{original}"
PROVENANCE = {
    "USA-road-d.FLA.gr.gz": {
        "role": "weighted distance graph",
        "kind": "gr",
        "original_url": (
            "http://www.diag.uniroma1.it/~challenge9/data/"
            "USA-road-d/USA-road-d.FLA.gr.gz"
        ),
        "wayback_timestamp": "20240912230823",
        "http_status": 200,
        "mimetype": "application/x-gzip",
        "host": "www.diag.uniroma1.it",
        "expected_role_counts": {"nodes": EXPECTED_NODES, "arcs": EXPECTED_ARCS},
    },
    "USA-road-t.FLA.gr.gz": {
        "role": "travel-time weighted graph",
        "kind": "gr",
        "original_url": (
            "http://www.diag.uniroma1.it/~challenge9/data/"
            "USA-road-t/USA-road-t.FLA.gr.gz"
        ),
        "wayback_timestamp": "20220819002737",
        "http_status": 200,
        "mimetype": "application/x-gzip",
        "host": "www.diag.uniroma1.it",
        "expected_role_counts": {"nodes": EXPECTED_NODES, "arcs": EXPECTED_ARCS},
    },
    "USA-road-d.FLA.co.gz": {
        "role": "coordinates",
        "kind": "co",
        "original_url": (
            "http://www.diag.uniroma1.it/~challenge9/data/"
            "USA-road-d/USA-road-d.FLA.co.gz"
        ),
        "wayback_timestamp": "20240913184322",
        "http_status": 200,
        "mimetype": "application/x-gzip",
        "host": "www.diag.uniroma1.it",
        "expected_role_counts": {"nodes": EXPECTED_NODES, "coordinates": EXPECTED_NODES},
    },
}

LICENSE = {
    "name": "Public domain (challenge9 data/software statement)",
    "statement": (
        "Unless otherwise stated, the files available at this page contain "
        "data/software in the public domain and can be freely downloaded."
    ),
    "source_url": "http://www.diag.uniroma1.it/~challenge9/download.shtml",
    "wayback_timestamp": "20240911150904",
    "source_capture_url": (
        "https://web.archive.org/web/20240911150904id_/"
        "http://www.diag.uniroma1.it/~challenge9/download.shtml"
    ),
    "note": (
        "The download page is marked last revised June 14, 2010 and gives no "
        "per-file license. The separate code package README applies GPL v2 to "
        "programs, not to the USA-road data files."
    ),
}

UNITS = {
    "verified_from_source": False,
    "coordinates": (
        "Not specified in challenge9 documentation. The format page describes "
        "X-Y coordinates in the plane and the download table labels Longitude/"
        "Latitude; no scale such as 10^-6 degrees is stated."
    ),
    "distance_weights": (
        "Not specified in challenge9 documentation. Described only as 'physical "
        "distance' and signed integers; stored unchanged as integers."
    ),
    "travel_time_weights": (
        "Not specified in challenge9 documentation. Described only as 'transit "
        "time' and signed integers; stored unchanged as integers."
    ),
    "sources": [
        {
            "url": "http://www.diag.uniroma1.it/~challenge9/format.shtml",
            "wayback_timestamp": "20240912163257",
        },
        {
            "url": "http://www.diag.uniroma1.it/~challenge9/download.shtml",
            "wayback_timestamp": "20240911150904",
        },
    ],
}

KNOWN_LIMITATIONS = [
    (
        "Only the Wayback Machine captures of the allowed host "
        "diag.uniroma1.it/~challenge9 were used; the live host returns 404."
    ),
    (
        "USA-road-t.FLA.gr.gz has only one capture on the allowed host "
        "(20220819002737). The replay stream is truncated: gzip fails with "
        "EOFError and parse_gr cannot complete, so the travel-time graph is not "
        "validated and the dataset cannot be marked READY."
    ),
    (
        "Wayback CDX 'length' is the compressed WARC record length, not the "
        "original HTTP payload length; validation uses actual replay bytes, "
        "response headers and SHA-256."
    ),
    (
        "Challenge9 documentation does not state coordinate, distance or "
        "travel-time units/scales; no unit conversion was applied."
    ),
    (
        "Duplicate/parallel ordered arcs are reported, not deleted or rewritten."
    ),
]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def _gzip_check(path: Path) -> dict[str, Any]:
    total = 0
    try:
        with gzip.open(path, "rb") as handle:
            while chunk := handle.read(1024 * 1024):
                total += len(chunk)
        return {
            "ok": True,
            "tool": "python gzip full-stream (equivalent to gzip -t; gzip CLI unavailable)",
            "decompressed_bytes": total,
            "error": None,
        }
    except Exception as error:  # noqa: BLE001 - record integrity failure
        return {
            "ok": False,
            "tool": "python gzip full-stream (equivalent to gzip -t; gzip CLI unavailable)",
            "decompressed_bytes": total,
            "error": f"{type(error).__name__}: {error}",
        }


def _duplicate_stats(
    keys: np.ndarray, weights: np.ndarray
) -> dict[str, Any]:
    count = int(keys.size)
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
    sorted_keys = np.sort(keys)
    boundaries = np.flatnonzero(sorted_keys[1:] != sorted_keys[:-1]) + 1
    starts = np.concatenate(([0], boundaries))
    counts = np.diff(np.concatenate((starts, [count])))
    unique_pairs = int(starts.size)
    duplicate_extra = count - unique_pairs
    multi = counts > 1
    multi_pairs = int(multi.sum())
    max_mult = int(counts.max())
    exact_extra = 0
    differing_weight = 0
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
        differing_weight = duplicate_extra - exact_extra
    return {
        "analysis_scope": "complete",
        "arcs_checked": count,
        "unique_ordered_pairs": unique_pairs,
        "duplicate_ordered_pair_arcs": duplicate_extra,
        "ordered_pairs_with_multiple_arcs": multi_pairs,
        "max_multiplicity": max_mult,
        "exact_duplicate_arcs": exact_extra,
        "parallel_arcs_differing_weight": differing_weight,
    }


def validate_gr_streaming(path: Path, expected_header: str) -> dict[str, Any]:
    header: str | None = None
    declared_nodes: int | None = None
    declared_arcs: int | None = None
    seen_header = False
    errors: list[str] = []
    stream_error: str | None = None
    line_count = 0
    comment_count = 0
    arc_count = 0
    node_min: int | None = None
    node_max: int | None = None
    nodes_in_range = True
    weights_non_negative = True
    weight_min: int | None = None
    weight_max: int | None = None
    weight_sum = 0
    zero_weight_arcs = 0
    keys: np.ndarray | None = None
    weights: np.ndarray | None = None
    capacity = 0

    try:
        with gzip.open(path, "rt", encoding="utf-8") as handle:
            for line_number, raw_line in enumerate(handle, start=1):
                line_count = line_number
                line = raw_line.strip()
                if not line:
                    continue
                if line.startswith("c"):
                    comment_count += 1
                    continue
                fields = line.split()
                if fields[0] == "p":
                    if seen_header:
                        errors.append(f"line {line_number}: duplicate header")
                        break
                    if len(fields) != 4 or fields[1] != "sp":
                        errors.append(f"line {line_number}: invalid header")
                        break
                    try:
                        declared_nodes = int(fields[2])
                        declared_arcs = int(fields[3])
                    except ValueError:
                        errors.append(f"line {line_number}: non-integer header")
                        break
                    if declared_nodes <= 0 or declared_arcs < 0:
                        errors.append(f"line {line_number}: non-positive header counts")
                        break
                    header = " ".join(fields)
                    seen_header = True
                    capacity = declared_arcs
                    keys = np.empty(capacity, dtype=np.uint64)
                    weights = np.empty(capacity, dtype=np.int64)
                elif fields[0] == "a":
                    if not seen_header or declared_nodes is None:
                        errors.append(f"line {line_number}: arc before header")
                        break
                    if len(fields) != 4:
                        errors.append(f"line {line_number}: invalid arc record")
                        break
                    try:
                        source = int(fields[1])
                        target = int(fields[2])
                        weight = int(fields[3])
                    except ValueError:
                        errors.append(f"line {line_number}: non-integer arc field")
                        break
                    if not (1 <= source <= declared_nodes and 1 <= target <= declared_nodes):
                        nodes_in_range = False
                        errors.append(f"line {line_number}: node outside 1..{declared_nodes}")
                        break
                    if weight < 0:
                        weights_non_negative = False
                        errors.append(f"line {line_number}: negative arc weight")
                        break
                    if arc_count >= capacity:
                        errors.append(f"line {line_number}: more arcs than header declares")
                        break
                    assert keys is not None and weights is not None
                    keys[arc_count] = source * (declared_nodes + 1) + target
                    weights[arc_count] = weight
                    arc_count += 1
                    weight_sum += weight
                    weight_min = weight if weight_min is None else min(weight_min, weight)
                    weight_max = weight if weight_max is None else max(weight_max, weight)
                    if weight == 0:
                        zero_weight_arcs += 1
                    node_min = source if node_min is None else min(node_min, source, target)
                    node_max = source if node_max is None else max(node_max, source, target)
                else:
                    errors.append(f"line {line_number}: unknown record {fields[0]!r}")
                    break
    except Exception as error:  # noqa: BLE001 - truncated gzip is expected for t.gr
        stream_error = f"{type(error).__name__}: {error}"

    if not seen_header and stream_error is None:
        errors.append("missing DIMACS header")

    complete_arcs = (
        seen_header
        and declared_arcs is not None
        and arc_count == declared_arcs
        and stream_error is None
        and not errors
    )
    if seen_header and declared_arcs is not None and arc_count != declared_arcs:
        errors.append(f"header declares {declared_arcs} arcs, streamed {arc_count}")
    if stream_error is not None:
        errors.append(f"gzip stream error: {stream_error}")
    if not nodes_in_range:
        errors.append("node IDs outside 1..node_count")
    if not weights_non_negative:
        errors.append("negative arc weight found")

    if keys is not None and weights is not None and arc_count > 0:
        dup_stats = _duplicate_stats(keys[:arc_count], weights[:arc_count])
        if not complete_arcs:
            dup_stats["analysis_scope"] = "partial_stream_before_failure"
    else:
        dup_stats = {
            "analysis_scope": "no_arcs_streamed",
            "arcs_checked": 0,
            "unique_ordered_pairs": 0,
            "duplicate_ordered_pair_arcs": 0,
            "ordered_pairs_with_multiple_arcs": 0,
            "max_multiplicity": 0,
            "exact_duplicate_arcs": 0,
            "parallel_arcs_differing_weight": 0,
        }

    del keys, weights
    return {
        "ok": complete_arcs and not errors,
        "header": header,
        "expected_header": expected_header,
        "header_matches": header == expected_header,
        "declared_nodes": declared_nodes,
        "declared_arcs": declared_arcs,
        "observed_arcs": arc_count,
        "arc_count_matches": declared_arcs is not None and arc_count == declared_arcs,
        "node_ids_in_range": nodes_in_range,
        "observed_node_min": node_min,
        "observed_node_max": node_max,
        "weights_non_negative": weights_non_negative,
        "weight_min": weight_min,
        "weight_max": weight_max,
        "weight_sum": weight_sum,
        "zero_weight_arcs": zero_weight_arcs,
        "comment_lines": comment_count,
        "lines_seen": line_count,
        "stream_error": stream_error,
        "errors": errors,
        "duplicate_arc_analysis": dup_stats,
    }


def validate_co_streaming(path: Path, expected_header: str) -> dict[str, Any]:
    header: str | None = None
    declared_nodes: int | None = None
    seen_header = False
    errors: list[str] = []
    stream_error: str | None = None
    line_count = 0
    comment_count = 0
    coord_count = 0
    seen: bytearray | None = None
    duplicate_ids = 0
    ids_out_of_range = 0
    non_finite_values = 0
    id_min: int | None = None
    id_max: int | None = None
    x_min: float | None = None
    x_max: float | None = None
    y_min: float | None = None
    y_max: float | None = None
    xs: list[float] = []
    ys: list[float] = []

    try:
        with gzip.open(path, "rt", encoding="utf-8") as handle:
            for line_number, raw_line in enumerate(handle, start=1):
                line_count = line_number
                line = raw_line.strip()
                if not line:
                    continue
                if line.startswith("c"):
                    comment_count += 1
                    continue
                fields = line.split()
                if fields[0] == "p":
                    if seen_header:
                        errors.append(f"line {line_number}: duplicate header")
                        break
                    if len(fields) != 5 or fields[1:4] != ["aux", "sp", "co"]:
                        errors.append(f"line {line_number}: invalid coordinate header")
                        break
                    try:
                        declared_nodes = int(fields[4])
                    except ValueError:
                        errors.append(f"line {line_number}: non-integer header count")
                        break
                    if declared_nodes <= 0:
                        errors.append(f"line {line_number}: non-positive node count")
                        break
                    header = " ".join(fields)
                    seen_header = True
                    seen = bytearray(declared_nodes + 1)
                elif fields[0] == "v":
                    if not seen_header or declared_nodes is None or seen is None:
                        errors.append(f"line {line_number}: coordinate before header")
                        break
                    if len(fields) != 4:
                        errors.append(f"line {line_number}: invalid coordinate record")
                        break
                    try:
                        node_id = int(fields[1])
                        x = float(fields[2])
                        y = float(fields[3])
                    except ValueError:
                        errors.append(f"line {line_number}: non-numeric coordinate field")
                        break
                    if not (1 <= node_id <= declared_nodes):
                        ids_out_of_range += 1
                        errors.append(f"line {line_number}: node outside 1..{declared_nodes}")
                        break
                    if seen[node_id]:
                        duplicate_ids += 1
                        errors.append(f"line {line_number}: duplicate node {node_id}")
                        break
                    if not (math.isfinite(x) and math.isfinite(y)):
                        non_finite_values += 1
                        errors.append(f"line {line_number}: non-finite coordinate")
                        break
                    seen[node_id] = 1
                    coord_count += 1
                    xs.append(x)
                    ys.append(y)
                    id_min = node_id if id_min is None else min(id_min, node_id)
                    id_max = node_id if id_max is None else max(id_max, node_id)
                    x_min = x if x_min is None else min(x_min, x)
                    x_max = x if x_max is None else max(x_max, x)
                    y_min = y if y_min is None else min(y_min, y)
                    y_max = y if y_max is None else max(y_max, y)
                else:
                    errors.append(f"line {line_number}: unknown record {fields[0]!r}")
                    break
    except Exception as error:  # noqa: BLE001
        stream_error = f"{type(error).__name__}: {error}"

    if not seen_header and stream_error is None:
        errors.append("missing DIMACS coordinate header")
    if seen_header and declared_nodes is not None and coord_count != declared_nodes:
        errors.append(
            f"header declares {declared_nodes} coordinates, streamed {coord_count}"
        )
    if stream_error is not None:
        errors.append(f"gzip stream error: {stream_error}")
    if duplicate_ids:
        errors.append(f"{duplicate_ids} duplicate coordinate node IDs")
    if ids_out_of_range:
        errors.append(f"{ids_out_of_range} node IDs outside 1..node_count")
    if non_finite_values:
        errors.append(f"{non_finite_values} non-finite coordinate values")

    missing_ids = 0
    if seen is not None and declared_nodes is not None:
        missing_ids = max(declared_nodes - sum(seen), 0)
    ok = (
        seen_header
        and declared_nodes is not None
        and coord_count == declared_nodes
        and stream_error is None
        and not errors
        and duplicate_ids == 0
        and ids_out_of_range == 0
        and non_finite_values == 0
    )
    return {
        "ok": ok,
        "header": header,
        "expected_header": expected_header,
        "header_matches": header == expected_header,
        "declared_nodes": declared_nodes,
        "observed_coordinates": coord_count,
        "coordinate_count_matches": (
            declared_nodes is not None and coord_count == declared_nodes
        ),
        "duplicate_node_ids": duplicate_ids,
        "missing_node_ids": missing_ids,
        "node_ids_out_of_range": ids_out_of_range,
        "node_id_min": id_min,
        "node_id_max": id_max,
        "non_finite_values": non_finite_values,
        "x_min": x_min,
        "x_max": x_max,
        "y_min": y_min,
        "y_max": y_max,
        "x_sum_fsum": math.fsum(xs) if xs else None,
        "y_sum_fsum": math.fsum(ys) if ys else None,
        "comment_lines": comment_count,
        "lines_seen": line_count,
        "stream_error": stream_error,
        "errors": errors,
    }


def _parser_check(kind: str, path: Path) -> dict[str, Any]:
    from engine.formats.dimacs import parse_co, parse_gr

    try:
        if kind == "gr":
            graph = parse_gr(path)
            weights = [arc.weight for arc in graph.arcs]
            return {
                "ok": True,
                "parser": "engine.formats.dimacs.parse_gr",
                "problem": graph.problem,
                "node_count": graph.node_count,
                "arc_count": graph.arc_count,
                "weight_min": min(weights) if weights else None,
                "weight_max": max(weights) if weights else None,
                "weight_sum": sum(weights),
                "zero_weight_arcs": sum(1 for weight in weights if weight == 0),
                "error": None,
            }
        coords = parse_co(path)
        xs = [item[1] for item in coords.coordinates]
        ys = [item[2] for item in coords.coordinates]
        return {
            "ok": True,
            "parser": "engine.formats.dimacs.parse_co",
            "node_count": coords.node_count,
            "coord_count": len(coords.coordinates),
            "node_id_min": coords.coordinates[0][0] if coords.coordinates else None,
            "node_id_max": coords.coordinates[-1][0] if coords.coordinates else None,
            "x_min": min(xs) if xs else None,
            "x_max": max(xs) if xs else None,
            "y_min": min(ys) if ys else None,
            "y_max": max(ys) if ys else None,
            "x_sum_fsum": math.fsum(xs) if xs else None,
            "y_sum_fsum": math.fsum(ys) if ys else None,
            "error": None,
        }
    except Exception as error:  # noqa: BLE001 - parser failure is validation evidence
        return {
            "ok": False,
            "parser": (
                "engine.formats.dimacs.parse_gr"
                if kind == "gr"
                else "engine.formats.dimacs.parse_co"
            ),
            "error": f"{type(error).__name__}: {error}",
        }


def _run_parser_check(kind: str, path: Path) -> dict[str, Any]:
    command = [
        sys.executable,
        str(Path(__file__).resolve()),
        "--parser-check",
        kind,
        str(path),
    ]
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=900,
            check=False,
        )
    except Exception as error:  # noqa: BLE001
        return {
            "ok": False,
            "parser": "subprocess",
            "error": f"{type(error).__name__}: {error}",
        }
    stdout = completed.stdout.strip()
    if stdout:
        try:
            result = json.loads(stdout.splitlines()[-1])
        except json.JSONDecodeError:
            result = None
        if isinstance(result, dict):
            result["child_exit_code"] = completed.returncode
            return result
    return {
        "ok": False,
        "parser": "subprocess",
        "error": (
            f"child exit {completed.returncode}; stdout={stdout[:200]!r}; "
            f"stderr={completed.stderr.strip()[:200]!r}"
        ),
    }


def _compare_parser(
    kind: str, streaming: dict[str, Any], parser: dict[str, Any]
) -> None:
    if not parser.get("ok"):
        return
    if kind == "gr":
        matches = {
            "node_count": parser.get("node_count") == streaming.get("declared_nodes"),
            "arc_count": parser.get("arc_count") == streaming.get("observed_arcs"),
            "weight_min": parser.get("weight_min") == streaming.get("weight_min"),
            "weight_max": parser.get("weight_max") == streaming.get("weight_max"),
            "weight_sum": parser.get("weight_sum") == streaming.get("weight_sum"),
            "zero_weight_arcs": (
                parser.get("zero_weight_arcs") == streaming.get("zero_weight_arcs")
            ),
        }
        parser["matches_streamed_evidence"] = matches
        parser["weights_preserved_as_integers"] = all(matches.values())
        if not all(matches.values()):
            parser["ok"] = False
            parser["error"] = "parsed weights/counts differ from streamed values"
    else:
        def close(left: Any, right: Any) -> bool:
            if left is None or right is None:
                return left is right
            return math.isclose(float(left), float(right), rel_tol=1e-12, abs_tol=1e-9)

        matches = {
            "node_count": parser.get("node_count") == streaming.get("declared_nodes"),
            "coord_count": (
                parser.get("coord_count") == streaming.get("observed_coordinates")
            ),
            "node_id_min": parser.get("node_id_min") == streaming.get("node_id_min"),
            "node_id_max": parser.get("node_id_max") == streaming.get("node_id_max"),
            "x_min": close(parser.get("x_min"), streaming.get("x_min")),
            "x_max": close(parser.get("x_max"), streaming.get("x_max")),
            "y_min": close(parser.get("y_min"), streaming.get("y_min")),
            "y_max": close(parser.get("y_max"), streaming.get("y_max")),
            "x_sum_fsum": close(
                parser.get("x_sum_fsum"), streaming.get("x_sum_fsum")
            ),
            "y_sum_fsum": close(
                parser.get("y_sum_fsum"), streaming.get("y_sum_fsum")
            ),
        }
        parser["matches_streamed_evidence"] = matches
        parser["coordinates_preserved"] = all(matches.values())
        if not all(matches.values()):
            parser["ok"] = False
            parser["error"] = "parsed coordinates differ from streamed values"


def validate_file(filename: str, raw_dir: Path) -> dict[str, Any]:
    meta = PROVENANCE[filename]
    kind = meta["kind"]
    path = raw_dir / filename
    capture_url = REPLAY.format(
        ts=meta["wayback_timestamp"], original=meta["original_url"]
    )
    entry: dict[str, Any] = {
        "role": meta["role"],
        "filename": filename,
        "local_file": str(path.relative_to(ROOT)).replace("\\", "/"),
        "original_url": meta["original_url"],
        "capture_url": capture_url,
        "wayback_timestamp": meta["wayback_timestamp"],
        "http_status": meta["http_status"],
        "mimetype": meta["mimetype"],
        "host": meta["host"],
        "expected_role_counts": meta["expected_role_counts"],
        "exists": path.is_file(),
    }
    if not path.is_file():
        entry.update(
            {
                "size_bytes": None,
                "sha256": None,
                "validation": {
                    "gzip": {"ok": False, "error": "file not found"},
                    "format": {"ok": False, "errors": ["file not found"]},
                    "parser": {"ok": False, "error": "file not found"},
                },
                "passed": False,
            }
        )
        return entry

    entry["size_bytes"] = path.stat().st_size
    entry["sha256"] = _sha256(path)
    gzip_result = _gzip_check(path)
    if kind == "gr":
        format_result = validate_gr_streaming(path, EXPECTED_GR_HEADER)
    else:
        format_result = validate_co_streaming(path, EXPECTED_CO_HEADER)
    parser_result = _run_parser_check(kind, path)
    _compare_parser(kind, format_result, parser_result)

    passed = bool(
        entry["exists"]
        and gzip_result["ok"]
        and format_result["ok"]
        and parser_result["ok"]
        and entry["sha256"]
    )
    entry["validation"] = {
        "gzip": gzip_result,
        "format": format_result,
        "parser": parser_result,
    }
    entry["passed"] = passed
    return entry


def build_outputs(raw_dir: Path) -> tuple[dict[str, Any], dict[str, Any], int]:
    files = [validate_file(name, raw_dir) for name in PROVENANCE]
    passed_count = sum(1 for item in files if item["passed"])
    total = len(files)
    if passed_count == total:
        status = "READY"
    elif passed_count > 0:
        status = "PARTIAL"
    else:
        status = "BLOCKED"

    failure_reasons: list[str] = []
    for item in files:
        if item["passed"]:
            continue
        gzip_v = item["validation"]["gzip"]
        fmt_v = item["validation"]["format"]
        parser_v = item["validation"]["parser"]
        reasons = []
        if not gzip_v.get("ok"):
            reasons.append(f"gzip: {gzip_v.get('error')}")
        if not fmt_v.get("ok"):
            reasons.append(
                "format: " + "; ".join(fmt_v.get("errors") or ["failed"])
            )
        if not parser_v.get("ok"):
            reasons.append(f"parser: {parser_v.get('error')}")
        failure_reasons.append(f"{item['filename']}: " + " | ".join(reasons))

    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    report = {
        "source_id": "dimacs9-usa-road-d-fla",
        "status": status,
        "validated_at_utc": now,
        "source_host": "diag.uniroma1.it/~challenge9",
        "retrieval_method": "Wayback Machine replay id_ (live host returns 404)",
        "expected": {
            "nodes": EXPECTED_NODES,
            "arcs": EXPECTED_ARCS,
            "gr_header": EXPECTED_GR_HEADER,
            "co_header": EXPECTED_CO_HEADER,
        },
        "files_passed": passed_count,
        "files_total": total,
        "files": files,
        "failure_reasons": failure_reasons,
        "license": LICENSE,
        "units": UNITS,
        "known_limitations": KNOWN_LIMITATIONS,
        "verdict": (
            "READY"
            if status == "READY"
            else "Not READY: weighted travel-time graph is truncated on allowed host"
            if any(f["filename"] == "USA-road-t.FLA.gr.gz" and not f["passed"] for f in files)
            else f"Not READY: {passed_count}/{total} files validated"
        ),
    }

    manifest = {
        "source_id": "dimacs9-usa-road-d-fla",
        "status": status,
        "source_url": "https://www.diag.uniroma1.it/~challenge9/download.shtml",
        "source_host": "diag.uniroma1.it/~challenge9",
        "retrieval_method": "Wayback Machine replay id_ (live host returns 404)",
        "retrieved_at_utc": now,
        "validated_at_utc": now,
        "data_timestamp": (
            "DIMACS 9th Challenge USA-road FLA files; Wayback captures "
            "2022-08-19 and 2024-09-12/13."
        ),
        "license": LICENSE,
        "attribution": "DIMACS 9th Implementation Challenge (Shortest Paths), USA-road FLA",
        "units": UNITS,
        "validation_report": str(REPORT_PATH.relative_to(ROOT)).replace("\\", "/"),
        "validation_script": "scripts/validate_dimacs_dataset.py",
        "files": files,
        "transform_steps": [],
        "failure_reasons": failure_reasons,
        "blocker": (
            None
            if status == "READY"
            else (
                "USA-road-t.FLA.gr.gz has only one Wayback capture on the allowed "
                "host (20220819002737) and that replay is truncated (gzip EOFError, "
                "parse_gr fails). Weighted travel-time graph is unavailable from "
                "the allowed source host; no substitute mirror was used."
            )
            if any(f["filename"] == "USA-road-t.FLA.gr.gz" and not f["passed"] for f in files)
            else "; ".join(failure_reasons)
        ),
        "known_limitations": KNOWN_LIMITATIONS,
        "known_gaps": [
            (
                "Do not mark DIMACS N2 READY or run weighted travel-time N2 "
                "experiments until a complete USA-road-t.FLA.gr.gz is obtained "
                "from an authorized source."
            ),
            (
                "Do not use KONECT dimacs9-FLA or SNAP/GitHub mirrors: they are "
                "outside the allowed source and KONECT is unweighted."
            ),
            (
                "Wayback captures at 2024 CDX lengths 14,450,736 (d.gr) and "
                "9,058,264 (d.co) correspond to actual replay payloads "
                "14,448,759 and 9,062,784 bytes; CDX length is WARC record size."
            ),
        ],
    }
    exit_code = 0 if status == "READY" else 1
    return report, manifest, exit_code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=RAW_DIR)
    parser.add_argument("--report", type=Path, default=REPORT_PATH)
    parser.add_argument("--manifest", type=Path, default=MANIFEST_PATH)
    parser.add_argument(
        "--parser-check",
        nargs=2,
        metavar=("KIND", "PATH"),
        help=argparse.SUPPRESS,
    )
    args = parser.parse_args(argv)
    if args.parser_check:
        kind, path = args.parser_check
        result = _parser_check(kind, Path(path))
        print(json.dumps(result, ensure_ascii=True, sort_keys=True))
        return 0 if result["ok"] else 1

    report, manifest, exit_code = build_outputs(args.raw_dir)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    args.manifest.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    summary = {
        "status": report["status"],
        "files": [
            {
                "filename": item["filename"],
                "passed": item["passed"],
                "size_bytes": item["size_bytes"],
                "sha256": item["sha256"],
                "gzip_ok": item["validation"]["gzip"]["ok"],
                "format_ok": item["validation"]["format"]["ok"],
                "parser_ok": item["validation"]["parser"]["ok"],
            }
            for item in report["files"]
        ],
        "failure_reasons": report["failure_reasons"],
        "report": str(args.report),
        "manifest": str(args.manifest),
        "exit_code": exit_code,
    }
    print(json.dumps(summary, indent=2))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
