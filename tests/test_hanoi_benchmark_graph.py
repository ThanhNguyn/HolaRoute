from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from pyproj import Transformer

from scripts import build_hanoi_benchmark_graph as builder


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _write_graphml(
    path: Path,
    *,
    crs: str = "epsg:4326",
    edgedefault: str = "directed",
    pbf_sha256: str,
) -> None:
    nodes = [
        (1001, 105.8000000, 21.0000000),
        (1002, 105.8001000, 21.0000000),
        (1003, 105.8000000, 21.0001000),
        (1004, 105.8001000, 21.0001000),
    ]
    # way 201: bidirectional path 1001->1002->1003
    # way 202: oneway path 1003->1001
    # way 203: bidirectional closed cycle 1001->1002->1003->1001
    #           (parallel arcs with way 201 on shared endpoint pairs)
    # way 204: bidirectional path 1003->1004
    edges = [
        (1001, 1002, 201, "False", "False"),
        (1002, 1003, 201, "False", "False"),
        (1002, 1001, 201, "True", "False"),
        (1003, 1002, 201, "True", "False"),
        (1003, 1001, 202, "False", "True"),
        (1001, 1002, 203, "False", "False"),
        (1002, 1003, 203, "False", "False"),
        (1003, 1001, 203, "False", "False"),
        (1002, 1001, 203, "True", "False"),
        (1003, 1002, 203, "True", "False"),
        (1001, 1003, 203, "True", "False"),
        (1003, 1004, 204, "False", "False"),
        (1004, 1003, 204, "True", "False"),
    ]
    lines = [
        "<?xml version='1.0' encoding='utf-8'?>",
        '<graphml xmlns="http://graphml.graphdrawing.org/xmlns">',
        '  <key id="d0" for="graph" attr.name="crs" attr.type="string" />',
        '  <key id="d1" for="graph" attr.name="source_id" attr.type="string" />',
        '  <key id="d2" for="graph" attr.name="source_pbf_sha256" attr.type="string" />',
        '  <key id="d3" for="graph" attr.name="network_type" attr.type="string" />',
        '  <key id="d4" for="graph" attr.name="simplified" attr.type="string" />',
        '  <key id="d5" for="graph" attr.name="retain_all" attr.type="string" />',
        '  <key id="d6" for="graph" attr.name="created_with" attr.type="string" />',
        '  <key id="d10" for="node" attr.name="x" attr.type="string" />',
        '  <key id="d11" for="node" attr.name="y" attr.type="string" />',
        '  <key id="d21" for="edge" attr.name="osmid" attr.type="string" />',
        '  <key id="d26" for="edge" attr.name="oneway" attr.type="string" />',
        '  <key id="d29" for="edge" attr.name="reversed" attr.type="string" />',
        '  <key id="d30" for="edge" attr.name="length" attr.type="string" />',
        f'  <graph edgedefault="{edgedefault}">',
    ]
    for node_id, lon, lat in nodes:
        lines.extend(
            [
                f'    <node id="{node_id}">',
                f'      <data key="d10">{lon}</data>',
                f'      <data key="d11">{lat}</data>',
                "    </node>",
            ]
        )
    for index, (source, target, way, reversed_value, oneway) in enumerate(edges):
        lines.extend(
            [
                f'    <edge source="{source}" target="{target}" id="{index}">',
                f'      <data key="d21">{way}</data>',
                f'      <data key="d26">{oneway}</data>',
                f'      <data key="d29">{reversed_value}</data>',
                '      <data key="d30">10.0</data>',
                "    </edge>",
            ]
        )
    lines.extend(
        [
            f'    <data key="d0">{crs}</data>',
            '    <data key="d1">test-source</data>',
            f'    <data key="d2">{pbf_sha256}</data>',
            '    <data key="d3">all</data>',
            '    <data key="d4">false</data>',
            '    <data key="d5">true</data>',
            '    <data key="d6">OSMnx 2.2.0</data>',
            "  </graph>",
            "</graphml>",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def _fixture(tmp_path: Path, *, crs: str = "epsg:4326", edgedefault: str = "directed") -> tuple[Path, Path, Path]:
    graphml = tmp_path / "source.graphml"
    pbf = tmp_path / "source.pbf"
    pbf.write_bytes(b"dummy-pbf-snapshot")
    pbf_sha = _sha256(pbf.read_bytes())
    _write_graphml(graphml, crs=crs, edgedefault=edgedefault, pbf_sha256=pbf_sha)
    graphml_bytes = graphml.read_bytes()
    graphml_sha = _sha256(graphml_bytes)
    manifest = {
        "source_id": "osm-hanoi-citywide-f1-n2",
        "source_snapshot": {
            "replication_timestamp_utc": "2026-12-14T21:21:21Z",
            "license": "ODbL 1.0",
            "attribution": "© OpenStreetMap contributors",
        },
        "output": {
            "local_file": str(pbf),
            "bytes": pbf.stat().st_size,
            "sha256": pbf_sha,
        },
        "graph_import": {
            "tool": "OSMnx",
            "tool_version": "2.2.0",
            "input": {"local_file": str(pbf), "sha256": pbf_sha},
            "output": {
                "local_file": str(graphml),
                "format": "GraphML",
                "bytes": len(graphml_bytes),
                "sha256": graphml_sha,
                "count": {
                    "nodes": 4,
                    "directed_edges": 13,
                    "unique_osm_ways": 4,
                },
            },
        },
    }
    manifest_path = tmp_path / "source-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    return graphml, pbf, manifest_path


def test_build_preserves_parallel_arcs_and_projected_distance_weights(tmp_path: Path) -> None:
    graphml, pbf, source_manifest = _fixture(tmp_path)
    output_dir = tmp_path / "out"
    manifest = builder.build_benchmark_graph(graphml, pbf, source_manifest, output_dir)

    graph = builder.read_adjacency(output_dir / builder.GRAPH_FILENAME)
    weights = builder.read_distance_weights(
        output_dir / builder.WEIGHTS_FILENAME, expected_count=len(graph.edges)
    )
    assert len(graph.node_ids) == 4
    assert len(graph.edges) == 13
    assert len(weights) == len(graph.edges) == manifest["distance_weight"]["count"]
    assert bool(np.all(np.isfinite(weights))) and bool(np.all(weights >= 0))
    assert manifest["validation"]["summary"] == "PASS"
    assert manifest["validation"]["source_parallel_directed_arcs"] == 5
    assert manifest["validation"]["output_parallel_directed_arcs"] == 5
    assert manifest["counts"] == {
        "nodes": 4,
        "directed_edges": 13,
        "unique_osm_ways": 4,
    }
    assert manifest["access_semantics"]["unknown_promoted_to_allowed"] is False
    assert manifest["distance_weight"]["travel_time_status"]["included"] is False
    assert (output_dir / builder.REPORT_FILENAME).is_file()

    # Parallel arcs between 1001 and 1002 from ways 201 and 203 are both present.
    arcs_1001_1002 = [
        edge
        for edge in graph.edges
        if edge.from_node == 1001 and edge.to_node == 1002
    ]
    assert sorted((edge.way_id, edge.direction, edge.segment) for edge in arcs_1001_1002) == [
        (201, 1, 0),
        (203, 1, 0),
    ]

    # Direction/segment mapping for the bidirectional path and its reverse arcs.
    by_key = {
        (edge.from_node, edge.to_node, edge.way_id, edge.direction, edge.segment)
        for edge in graph.edges
    }
    assert (1001, 1002, 201, 1, 0) in by_key
    assert (1002, 1001, 201, -1, 0) in by_key
    assert (1003, 1001, 202, 1, 0) in by_key
    # Closed cycle 203 segments are deterministic: start at smallest node (1001).
    assert (1001, 1002, 203, 1, 0) in by_key
    assert (1002, 1003, 203, 1, 1) in by_key
    assert (1003, 1001, 203, 1, 2) in by_key

    # Weights are EPSG:32648 projected lengths, aligned with CSR edge order.
    transformer = Transformer.from_crs("EPSG:4326", "EPSG:32648", always_xy=True)
    coords = {
        1001: transformer.transform(105.8000000, 21.0000000),
        1002: transformer.transform(105.8001000, 21.0000000),
        1003: transformer.transform(105.8000000, 21.0001000),
        1004: transformer.transform(105.8001000, 21.0001000),
    }
    for index, edge in enumerate(graph.edges):
        x1, y1 = coords[edge.from_node]
        x2, y2 = coords[edge.to_node]
        expected = round(((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5, 3)
        assert weights[index] == pytest.approx(expected)
        assert weights[index] != 10.0


def test_rebuild_is_byte_deterministic(tmp_path: Path) -> None:
    graphml, pbf, source_manifest = _fixture(tmp_path)
    output_dir = tmp_path / "out"
    builder.build_benchmark_graph(graphml, pbf, source_manifest, output_dir)
    names = [
        builder.GRAPH_FILENAME,
        builder.WEIGHTS_FILENAME,
        builder.MANIFEST_FILENAME,
        builder.REPORT_FILENAME,
    ]
    first = {name: (output_dir / name).read_bytes() for name in names}
    builder.build_benchmark_graph(graphml, pbf, source_manifest, output_dir)
    second = {name: (output_dir / name).read_bytes() for name in names}
    assert first == second


def test_rejects_invalid_crs_and_manifest_hash(tmp_path: Path) -> None:
    graphml, pbf, source_manifest = _fixture(tmp_path)
    builder.build_benchmark_graph(graphml, pbf, source_manifest, tmp_path / "ok")

    bad_crs_dir = tmp_path / "bad-crs"
    bad_crs_dir.mkdir()
    pbf2 = bad_crs_dir / "source.pbf"
    pbf2.write_bytes(pbf.read_bytes())
    graphml2 = bad_crs_dir / "source.graphml"
    _write_graphml(
        graphml2,
        crs="epsg:3857",
        pbf_sha256=_sha256(pbf2.read_bytes()),
    )
    manifest2 = json.loads(source_manifest.read_text(encoding="utf-8"))
    manifest2["output"]["local_file"] = str(pbf2)
    manifest2["graph_import"]["input"]["local_file"] = str(pbf2)
    manifest2["graph_import"]["output"]["local_file"] = str(graphml2)
    manifest2["graph_import"]["output"]["bytes"] = graphml2.stat().st_size
    manifest2["graph_import"]["output"]["sha256"] = _sha256(graphml2.read_bytes())
    manifest2_path = bad_crs_dir / "manifest.json"
    manifest2_path.write_text(json.dumps(manifest2), encoding="utf-8")
    with pytest.raises(ValueError, match="CRS"):
        builder.build_benchmark_graph(graphml2, pbf2, manifest2_path, bad_crs_dir / "out")

    tampered_manifest = json.loads(source_manifest.read_text(encoding="utf-8"))
    tampered_manifest["graph_import"]["output"]["sha256"] = "0" * 64
    tampered_path = tmp_path / "tampered.json"
    tampered_path.write_text(json.dumps(tampered_manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="SHA-256"):
        builder.build_benchmark_graph(graphml, pbf, tampered_path, tmp_path / "bad-out")


def test_rejects_undirected_graphml(tmp_path: Path) -> None:
    graphml, pbf, source_manifest = _fixture(tmp_path, edgedefault="undirected")
    with pytest.raises(ValueError, match="directed"):
        builder.build_benchmark_graph(graphml, pbf, source_manifest, tmp_path / "out")
