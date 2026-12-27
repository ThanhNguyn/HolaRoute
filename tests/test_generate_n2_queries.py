from __future__ import annotations

import json
import struct
from pathlib import Path

import numpy as np
import pytest

from engine.formats.adjacency import DirectedEdge, write_adjacency
from scripts import generate_n2_queries as gen
from scripts.build_dimacs_benchmark_graph import CsrGraph, write_csr


def _cycle_edges(node_count: int, components: int = 1) -> list[tuple[int, int]]:
    component_size = node_count // components
    edges: list[tuple[int, int]] = []
    for node in range(node_count):
        base = (node // component_size) * component_size
        target = base + (node - base + 1) % component_size
        edges.append((node, target))
    return edges


def _write_dcsr_fixture(
    path: Path,
    *,
    node_count: int,
    kind: str,
    weight: int,
    components: int = 2,
) -> Path:
    edges = _cycle_edges(node_count, components)
    offsets = np.arange(node_count + 1, dtype=np.uint64)
    targets = np.array([target for _, target in edges], dtype=np.uint32)
    weights = np.full(node_count, weight, dtype=np.int64)
    metadata = {
        "dataset_id": f"fixture-dimacs-{kind}",
        "source_id": "fixture",
        "graph_kind": kind,
        "schema_version": "dimacs9-fla-csr-1",
        "node_id_mapping": "fixture",
    }
    write_csr(path, CsrGraph(metadata, offsets, targets, weights))
    return path


def _write_osm_fixture(tmp_path: Path, *, weight: float = 1.0) -> tuple[Path, Path]:
    node_count = 20
    node_ids = list(range(1, node_count + 1))
    edges: list[DirectedEdge] = []
    for node in range(1, node_count + 1):
        if node == 10:
            target = 1
        elif node == node_count:
            target = 11
        else:
            target = node + 1
        edges.append(DirectedEdge(node, target, way_id=node, direction=1, segment=0))
    metadata = {
        "dataset_id": "fixture-osm",
        "snapshot_id": "fixture",
        "schema_version": "benchmark-graph-1",
        "crs": "EPSG:4326",
    }
    hrag = tmp_path / "fixture.hrag"
    write_adjacency(hrag, node_ids, edges, metadata)
    hrwd = tmp_path / "fixture.hrwd"
    with hrwd.open("wb") as handle:
        handle.write(struct.pack("<4sHHQ", b"HRWD", 1, 0, node_count))
        handle.write(np.full(node_count, weight, dtype="<f8").tobytes())
    return hrag, hrwd


def _load_dimacs_fixture(tmp_path: Path, *, kind: str = "distance", weight: int = 1) -> gen.LoadedGraph:
    path = _write_dcsr_fixture(
        tmp_path / f"{kind}.dcsr", node_count=20, kind=kind, weight=weight
    )
    return gen.load_dcsr(path)


def test_dimacs_fixture_topology_and_unreachable_pair_counts(tmp_path: Path) -> None:
    graph = _load_dimacs_fixture(tmp_path)
    assert graph.node_count == 20
    assert graph.edge_count == 20
    topology = gen.analyze_topology(graph.node_count, graph.offsets, graph.targets)
    assert topology["directed"] is True
    assert topology["weak_component_count"] == 2
    assert topology["strong_component_count"] == 2
    assert topology["largest_strong_component_sizes"] == [10, 10]
    assert topology["ordered_distinct_pairs"] == 20 * 19
    assert topology["reachable_ordered_pairs"] == 2 * 10 * 9
    assert topology["unreachable_ordered_pairs"] == 200
    assert topology["unreachable_pairs_feasible"] is True


def test_generator_is_deterministic_and_uses_real_shortest_path_costs(
    tmp_path: Path,
) -> None:
    graph = _load_dimacs_fixture(tmp_path)
    payload = gen.generate_queries(
        graph,
        query_count=8,
        seed=gen.DEFAULT_SEED,
        shares=(0.25, 0.25, 0.25, 0.25),
        targets_per_source=2,
        short_max=2,
        medium_max=5,
    )
    assert payload["status"] == gen.PROVISIONAL_STATUS
    assert payload["protocol_locked"] is False
    assert payload["query_count"] == 8
    assert payload["category_counts"] == {
        "short": 2,
        "medium": 2,
        "long": 2,
        "unreachable": 2,
    }
    assert payload["reachability_counts"] == {"reachable": 6, "unreachable": 2}
    queries = payload["queries"]
    assert len({(q["source"], q["target"]) for q in queries}) == 8
    assert all(q["source"] != q["target"] for q in queries)
    assert all(0 <= q["source"] < 20 and 0 <= q["target"] < 20 for q in queries)

    distances_by_source: dict[int, list[int | float]] = {}
    for query in queries:
        source = query["source"]
        if source not in distances_by_source:
            distances_by_source[source] = gen.dijkstra(
                graph.offsets,
                graph.targets,
                graph.weights,
                source,
                weights_are_int=True,
            )
        actual = distances_by_source[source][query["target"]]
        if query["category"] == "unreachable":
            assert query["reachable"] is False
            assert query["reference_cost"] is None
            assert actual == gen.INF_INT
        else:
            assert query["reachable"] is True
            assert query["reference_cost"] == actual
            if query["category"] == "short":
                assert actual <= 2
            elif query["category"] == "medium":
                assert 2 < actual <= 5
            else:
                assert actual > 5

    second = gen.generate_queries(
        graph,
        query_count=8,
        seed=gen.DEFAULT_SEED,
        shares=(0.25, 0.25, 0.25, 0.25),
        targets_per_source=2,
        short_max=2,
        medium_max=5,
    )
    assert gen._format_json(payload) == gen._format_json(second)


def test_osm_fixture_loader_and_provisional_artifact_markers(tmp_path: Path) -> None:
    hrag, hrwd = _write_osm_fixture(tmp_path)
    graph = gen.load_hrag_hrwd(hrag, hrwd)
    assert graph.source_kind == "osm"
    assert graph.objective == "distance"
    assert graph.weight_unit == "metre"
    assert graph.node_ids == list(range(1, 21))
    payload = gen.generate_queries(
        graph,
        query_count=8,
        seed=gen.DEFAULT_SEED,
        shares=(0.25, 0.25, 0.25, 0.25),
        targets_per_source=2,
        short_max=2,
        medium_max=5,
    )
    assert payload["dataset"]["source_kind"] == "osm"
    assert payload["dataset"]["objective"] == "distance"
    assert payload["category_counts"]["unreachable"] == 2
    for query in payload["queries"]:
        assert query["source_node_id"] == query["source"] + 1
        assert query["target_node_id"] == query["target"] + 1
        assert query["id"].startswith(
            "n2-provisional-osm-hanoi-citywide-distance-"
        )
        assert "provisional" in query["id"]


def test_dimacs_distance_and_travel_time_are_not_mixed(tmp_path: Path) -> None:
    distance_path = _write_dcsr_fixture(
        tmp_path / "distance.dcsr", node_count=20, kind="distance", weight=1
    )
    travel_path = _write_dcsr_fixture(
        tmp_path / "travel.dcsr", node_count=20, kind="travel-time", weight=3
    )
    distance_graph = gen.load_dcsr(distance_path)
    travel_graph = gen.load_dcsr(travel_path)
    assert distance_graph.objective == "distance"
    assert travel_graph.objective == "travel_time"
    assert distance_graph.weights_sha256 != travel_graph.weights_sha256
    assert distance_graph.targets == travel_graph.targets

    distance_payload = gen.generate_queries(
        distance_graph,
        query_count=8,
        seed=gen.DEFAULT_SEED,
        shares=(0.25, 0.25, 0.25, 0.25),
        targets_per_source=2,
        short_max=2,
        medium_max=5,
    )
    travel_payload = gen.generate_queries(
        travel_graph,
        query_count=8,
        seed=gen.DEFAULT_SEED,
        shares=(0.25, 0.25, 0.25, 0.25),
        targets_per_source=2,
        short_max=6,
        medium_max=15,
    )
    assert distance_payload["dataset"]["objective"] == "distance"
    assert travel_payload["dataset"]["objective"] == "travel_time"
    assert distance_payload["queries"][0]["cost_unit"] == "unspecified_dimacs_integer_unit"
    assert travel_payload["queries"][0]["cost_unit"] == "dimacs_travel_time_integer_unit"
    assert all(
        q["reference_cost"] is None or q["reference_cost"] % 3 == 0
        for q in travel_payload["queries"]
        if q["reachable"]
    )
    with pytest.raises(ValueError, match="objective mismatch"):
        gen.main(
            [
                "--dataset",
                "dimacs",
                "--dcsr",
                str(distance_path),
                "--objective",
                "travel_time",
                "--analyze-only",
            ]
        )


def test_single_scc_refuses_fabricated_unreachable_and_reports_zero(
    tmp_path: Path,
) -> None:
    path = _write_dcsr_fixture(
        tmp_path / "single.dcsr",
        node_count=10,
        kind="distance",
        weight=1,
        components=1,
    )
    graph = gen.load_dcsr(path)
    topology = gen.analyze_topology(graph.node_count, graph.offsets, graph.targets)
    assert topology["strong_component_count"] == 1
    assert topology["unreachable_ordered_pairs"] == 0
    assert topology["unreachable_pairs_feasible"] is False

    with pytest.raises(ValueError, match="no unreachable ordered pairs"):
        gen.generate_queries(
            graph,
            query_count=6,
            seed=gen.DEFAULT_SEED,
            shares=(0.25, 0.25, 0.25, 0.25),
            targets_per_source=2,
            short_max=2,
            medium_max=5,
        )
    payload = gen.generate_queries(
        graph,
        query_count=6,
        seed=gen.DEFAULT_SEED,
        shares=(1 / 3, 1 / 3, 1 / 3, 0.0),
        targets_per_source=2,
        short_max=2,
        medium_max=5,
    )
    assert payload["category_counts"]["unreachable"] == 0
    assert payload["reachability_counts"] == {"reachable": 6, "unreachable": 0}
    assert any(
        "zero unreachable ordered pairs exist" in text
        for text in payload["limitations"]
    )


def test_cli_writes_provisional_json(tmp_path: Path) -> None:
    path = _write_dcsr_fixture(
        tmp_path / "cli.dcsr", node_count=20, kind="distance", weight=1
    )
    output = tmp_path / "draft.json"
    exit_code = gen.main(
        [
            "--dataset",
            "dimacs",
            "--dcsr",
            str(path),
            "--output",
            str(output),
            "--queries",
            "8",
            "--shares",
            "0.25,0.25,0.25,0.25",
            "--targets-per-source",
            "2",
            "--short-max",
            "2",
            "--medium-max",
            "5",
        ]
    )
    assert exit_code == 0
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["status"] == gen.PROVISIONAL_STATUS
    assert payload["query_count"] == 8
    assert payload["topology"]["unreachable_ordered_pairs"] == 200
    gen.validate_payload(payload)


def test_unreachable_fixture_validation_rejects_mislabel(
    tmp_path: Path,
) -> None:
    graph = _load_dimacs_fixture(tmp_path)
    payload = gen.generate_queries(
        graph,
        query_count=8,
        seed=gen.DEFAULT_SEED,
        shares=(0.25, 0.25, 0.25, 0.25),
        targets_per_source=2,
        short_max=2,
        medium_max=5,
    )
    broken = json.loads(gen._format_json(payload))
    for query in broken["queries"]:
        if query["category"] == "unreachable":
            query["reachable"] = True
            break
    with pytest.raises(ValueError, match="reachable flag disagrees"):
        gen.validate_payload(broken)


def test_validation_rejects_missing_required_field_with_extra_field(
    tmp_path: Path,
) -> None:
    graph = _load_dimacs_fixture(tmp_path)
    payload = gen.generate_queries(
        graph,
        query_count=8,
        seed=gen.DEFAULT_SEED,
        shares=(0.25, 0.25, 0.25, 0.25),
        targets_per_source=2,
        short_max=2,
        medium_max=5,
    )
    broken = json.loads(gen._format_json(payload))
    del broken["queries"][0]["source_node_id"]
    broken["queries"][0]["unexpected_field"] = True
    with pytest.raises(ValueError, match="missing required fields.*source_node_id"):
        gen.validate_payload(broken)
