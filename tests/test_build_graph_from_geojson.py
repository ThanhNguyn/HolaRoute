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


def run_builder(input_path: Path, tmp_path: Path) -> tuple[subprocess.CompletedProcess[str], Path, Path]:
    output = tmp_path / "roads.graphml"
    summary = tmp_path / "summary.json"
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--input",
            str(input_path),
            "--output",
            str(output),
            "--summary",
            str(summary),
        ],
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
