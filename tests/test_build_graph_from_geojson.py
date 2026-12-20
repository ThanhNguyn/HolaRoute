from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import networkx as nx
import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "build_graph_from_geojson.py"


def road_feature(
    osm_id: str,
    coordinates: list[list[float]],
    *,
    tags: dict[str, Any] | None = None,
    part_id: int = 0,
    zone: str = "core",
) -> dict[str, Any]:
    tags = tags or {"highway": "residential"}
    return {
        "type": "Feature",
        "properties": {
            "osm_id": osm_id,
            "part_id": part_id,
            "zone": zone,
            "highway": tags.get("highway", "residential"),
            "tags_json": json.dumps(tags, separators=(",", ":")),
            "is_clipped": False,
            "length_m": 100.0,
        },
        "geometry": {"type": "LineString", "coordinates": coordinates},
    }


@pytest.fixture
def write_geojson(tmp_path):
    def write(features: list[dict[str, Any]], crs: str = "EPSG:4326") -> Path:
        path = tmp_path / "roads.geojson"
        collection: dict[str, Any] = {
            "type": "FeatureCollection",
            "features": features,
        }
        if crs:
            collection["crs"] = {
                "type": "name",
                "properties": {"name": crs},
            }
        path.write_text(json.dumps(collection), encoding="utf-8")
        return path

    return write


def write_topology_nodes(
    tmp_path: Path,
    nodes: list[tuple[str, list[float], dict[str, Any]]],
) -> Path:
    path = tmp_path / "topology-nodes.geojson"
    collection = {
        "type": "FeatureCollection",
        "crs": {"type": "name", "properties": {"name": "EPSG:4326"}},
        "features": [
            {
                "type": "Feature",
                "properties": {"topology_node_id": node_id, **properties},
                "geometry": {"type": "Point", "coordinates": coordinates},
            }
            for node_id, coordinates, properties in nodes
        ],
    }
    path.write_text(json.dumps(collection), encoding="utf-8")
    return path


def run_builder(
    input_path: Path, tmp_path: Path, nodes_path: Path | None = None
) -> tuple[subprocess.CompletedProcess[str], Path, Path]:
    output = tmp_path / "roads.graphml"
    summary = tmp_path / "summary.json"
    command = [
        sys.executable,
        str(SCRIPT),
        "--input",
        str(input_path),
    ]
    if nodes_path is not None:
        command.extend(["--nodes", str(nodes_path)])
    command.extend(
        ["--output", str(output), "--summary", str(summary)]
    )
    result = subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return result, output, summary


def test_endpoint_snapping_connects_segments(write_geojson, tmp_path: Path) -> None:
    source = write_geojson(
        [
            road_feature("way/1", [[105.0, 21.0], [105.00100001, 21.0]]),
            road_feature("way/2", [[105.00100002, 21.0], [105.002, 21.0]]),
        ]
    )

    result, _, summary_path = run_builder(source, tmp_path)

    assert result.returncode == 0, result.stderr
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["nodes"] == 3
    assert summary["weakly_connected_components"] == 1


@pytest.mark.parametrize("oneway", [None, "no"])
def test_default_and_no_oneway_create_both_directions(
    oneway: str | None, write_geojson, tmp_path: Path
) -> None:
    tags = {"highway": "residential"}
    if oneway is not None:
        tags["oneway"] = oneway
    source = write_geojson(
        [road_feature("way/1", [[105.0, 21.0], [105.001, 21.0]], tags=tags)]
    )

    result, output, _ = run_builder(source, tmp_path)

    assert result.returncode == 0, result.stderr
    graph = nx.read_graphml(output)
    start = "105.0000000,21.0000000"
    end = "105.0010000,21.0000000"
    assert graph.number_of_edges() == 2
    assert graph.has_edge(start, end)
    assert graph.has_edge(end, start)


@pytest.mark.parametrize("oneway", ["yes", "true", "1"])
def test_forward_oneway_values_create_one_edge(
    oneway: str, write_geojson, tmp_path: Path
) -> None:
    source = write_geojson(
        [
            road_feature(
                "way/1",
                [[105.0, 21.0], [105.001, 21.0]],
                tags={"highway": "residential", "oneway": oneway},
            )
        ]
    )

    result, output, _ = run_builder(source, tmp_path)

    assert result.returncode == 0, result.stderr
    graph = nx.read_graphml(output)
    start = "105.0000000,21.0000000"
    end = "105.0010000,21.0000000"
    assert graph.number_of_edges() == 1
    assert graph.has_edge(start, end)
    assert not graph.has_edge(end, start)


def test_reverse_oneway_creates_reverse_edge(write_geojson, tmp_path: Path) -> None:
    source = write_geojson(
        [
            road_feature(
                "way/1",
                [[105.0, 21.0], [105.001, 21.0]],
                tags={"highway": "residential", "oneway": "-1"},
            )
        ]
    )

    result, output, _ = run_builder(source, tmp_path)

    assert result.returncode == 0, result.stderr
    graph = nx.read_graphml(output)
    start = "105.0000000,21.0000000"
    end = "105.0010000,21.0000000"
    assert graph.number_of_edges() == 1
    assert graph.has_edge(end, start)
    assert not graph.has_edge(start, end)


def test_graphml_roundtrip_preserves_provenance(write_geojson, tmp_path: Path) -> None:
    tags_json = json.dumps(
        {"highway": "service", "oneway": "no", "access": "unknown"},
        separators=(",", ":"),
    )
    feature = road_feature(
        "way/12345",
        [[105.0, 21.0], [105.001, 21.0]],
        tags=json.loads(tags_json),
        part_id=7,
        zone="buffer",
    )
    feature["properties"]["tags_json"] = tags_json
    source = write_geojson([feature])

    result, output, summary_path = run_builder(source, tmp_path)

    assert result.returncode == 0, result.stderr
    graph = nx.read_graphml(output)
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert graph.number_of_nodes() == summary["nodes"] == 2
    assert graph.number_of_edges() == summary["edges"] == 2
    _, _, edge = next(iter(graph.edges(data=True)))
    assert edge["osm_id"] == "way/12345"
    assert int(edge["part_id"]) == 7
    assert edge["zone"] == "buffer"
    assert edge["highway"] == "service"
    assert float(edge["length_m"]) == pytest.approx(100.0)
    assert edge["tags_json"] == tags_json
    assert "created_date" not in graph.graph
    assert all("created_date" not in attrs for _, _, attrs in graph.edges(data=True))
    assert "created_date" not in output.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("features", "crs", "error"),
    [
        (
            [
                {
                    **road_feature("way/1", [[105.0, 21.0], [105.001, 21.0]]),
                    "properties": {
                        key: value
                        for key, value in road_feature(
                            "way/1", [[105.0, 21.0], [105.001, 21.0]]
                        )["properties"].items()
                        if key != "highway"
                    },
                }
            ],
            "EPSG:4326",
            "missing required columns",
        ),
        (
            [road_feature("way/1", [[105.0, 21.0], [105.001, 21.0]])],
            "EPSG:3857",
            "Input CRS must be EPSG:4326",
        ),
    ],
)
def test_invalid_input_fails_clearly(
    features: list[dict[str, Any]],
    crs: str,
    error: str,
    write_geojson,
    tmp_path: Path,
) -> None:
    source = write_geojson(features, crs)

    result, _, _ = run_builder(source, tmp_path)

    assert result.returncode != 0
    assert error in result.stderr


def test_shared_topology_node_connects_edges(write_geojson, tmp_path: Path) -> None:
    first = road_feature(
        "way/1", [[105.0, 21.0], [105.001, 21.0]],
        tags={"highway": "residential", "oneway": "yes"},
    )
    first["properties"].update(from_node_id="start", to_node_id="shared")
    second = road_feature(
        "way/2", [[105.001, 21.0], [105.002, 21.0]],
        tags={"highway": "residential", "oneway": "yes"},
    )
    second["properties"].update(from_node_id="shared", to_node_id="end")
    source = write_geojson([first, second])
    nodes = write_topology_nodes(
        tmp_path,
        [
            ("start", [105.0, 21.0], {}),
            ("shared", [105.001, 21.0], {}),
            ("end", [105.002, 21.0], {}),
        ],
    )

    result, output, summary_path = run_builder(source, tmp_path, nodes)

    assert result.returncode == 0, result.stderr
    graph = nx.read_graphml(output)
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["node_identity_mode"] == "topology"
    assert graph.number_of_nodes() == 3
    assert graph.number_of_edges() == 2
    assert graph.has_edge("start", "shared")
    assert graph.has_edge("shared", "end")


def test_distinct_topology_ids_at_same_coordinate_stay_separate(write_geojson, tmp_path: Path) -> None:
    first = road_feature(
        "way/1", [[105.0, 21.0], [105.001, 21.0]],
        tags={"highway": "residential", "oneway": "yes"},
    )
    first["properties"].update(from_node_id="a", to_node_id="level-0")
    second = road_feature(
        "way/2", [[105.001, 21.0], [105.002, 21.0]],
        tags={"highway": "residential", "oneway": "yes"},
    )
    second["properties"].update(from_node_id="level-1", to_node_id="d")
    source = write_geojson([first, second])
    nodes = write_topology_nodes(
        tmp_path,
        [
            ("a", [105.0, 21.0], {"layer": "0"}),
            ("level-0", [105.001, 21.0], {"layer": "0"}),
            ("level-1", [105.001, 21.0], {"layer": "1"}),
            ("d", [105.002, 21.0], {"layer": "1"}),
        ],
    )

    result, output, _ = run_builder(source, tmp_path, nodes)

    assert result.returncode == 0, result.stderr
    graph = nx.read_graphml(output)
    assert graph.number_of_nodes() == 4
    assert graph.number_of_edges() == 2
    assert graph.nodes["level-0"]["layer"] == "0"
    assert graph.nodes["level-1"]["layer"] == "1"
    assert not graph.has_edge("level-0", "level-1")


def test_topology_ids_require_nodes_file(write_geojson, tmp_path: Path) -> None:
    feature = road_feature("way/1", [[105.0, 21.0], [105.001, 21.0]])
    feature["properties"].update(from_node_id="start", to_node_id="end")
    source = write_geojson([feature])

    result, _, _ = run_builder(source, tmp_path)

    assert result.returncode != 0
    assert "require a topology nodes GeoJSON via --nodes" in result.stderr


def test_topology_reference_missing_from_nodes_fails(write_geojson, tmp_path: Path) -> None:
    feature = road_feature("way/1", [[105.0, 21.0], [105.001, 21.0]])
    feature["properties"].update(from_node_id="missing", to_node_id="end")
    source = write_geojson([feature])
    nodes = write_topology_nodes(tmp_path, [("end", [105.001, 21.0], {})])

    result, _, _ = run_builder(source, tmp_path, nodes)

    assert result.returncode != 0
    assert "missing from nodes file" in result.stderr


def test_missing_topology_id_fails_without_legacy_fallback(write_geojson, tmp_path: Path) -> None:
    feature = road_feature("way/1", [[105.0, 21.0], [105.001, 21.0]])
    feature["properties"]["from_node_id"] = "start"
    source = write_geojson([feature])
    nodes = write_topology_nodes(tmp_path, [("start", [105.0, 21.0], {})])

    result, _, _ = run_builder(source, tmp_path, nodes)

    assert result.returncode != 0
    assert "requires both from_node_id and to_node_id" in result.stderr


def test_topology_endpoint_geometry_mismatch_fails(write_geojson, tmp_path: Path) -> None:
    feature = road_feature("way/1", [[105.0, 21.0], [105.001, 21.0]])
    feature["properties"].update(from_node_id="start", to_node_id="end")
    source = write_geojson([feature])
    nodes = write_topology_nodes(
        tmp_path,
        [("start", [105.0001, 21.0], {}), ("end", [105.001, 21.0], {})],
    )

    result, _, _ = run_builder(source, tmp_path, nodes)

    assert result.returncode != 0
    assert "node geometry differs from edge endpoint" in result.stderr
    assert "tolerance 0.100 m" in result.stderr


def test_duplicate_topology_id_with_conflicting_coordinates_fails(write_geojson, tmp_path: Path) -> None:
    feature = road_feature("way/1", [[105.0, 21.0], [105.001, 21.0]])
    feature["properties"].update(from_node_id="reused", to_node_id="end")
    source = write_geojson([feature])
    nodes = write_topology_nodes(
        tmp_path,
        [
            ("reused", [105.0, 21.0], {}),
            ("reused", [105.0005, 21.0], {}),
            ("end", [105.001, 21.0], {}),
        ],
    )

    result, _, _ = run_builder(source, tmp_path, nodes)

    assert result.returncode != 0
    assert "inconsistent coordinates in topology nodes" in result.stderr


def test_topology_mode_keeps_reverse_oneway_and_graphml_node_attributes(write_geojson, tmp_path: Path) -> None:
    feature = road_feature(
        "way/9",
        [[105.0, 21.0], [105.001, 21.0]],
        tags={"highway": "service", "oneway": "-1"},
    )
    feature["properties"].update(
        from_node_id="start", to_node_id="end", bridge="yes", tunnel="no", layer="2"
    )
    source = write_geojson([feature])
    nodes = write_topology_nodes(
        tmp_path,
        [
            ("start", [105.0, 21.0], {"osm_id": 100, "layer": "2"}),
            ("end", [105.001, 21.0], {"osm_id": 101, "layer": "2"}),
        ],
    )

    result, output, _ = run_builder(source, tmp_path, nodes)

    assert result.returncode == 0, result.stderr
    graph = nx.read_graphml(output)
    assert graph.has_edge("end", "start")
    assert not graph.has_edge("start", "end")
    assert graph.nodes["start"]["topology_node_id"] == "start"
    assert graph.nodes["start"]["osm_id"] == 100
    _, _, edge = next(iter(graph.edges(data=True)))
    assert edge["oneway"] == "-1"
    assert edge["osm_id"] == "way/9"
    assert edge["bridge"] == "yes"
    assert edge["tunnel"] == "no"
    assert edge["layer"] == "2"


def test_legacy_input_uses_coordinate_mode(write_geojson, tmp_path: Path) -> None:
    source = write_geojson([road_feature("way/1", [[105.0, 21.0], [105.001, 21.0]])])

    result, _, summary_path = run_builder(source, tmp_path)

    assert result.returncode == 0, result.stderr
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["node_identity_mode"] == "coordinate"
