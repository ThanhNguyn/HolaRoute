from __future__ import annotations

from scripts.graph_diagnostics import analyze


def edge(
    way_id: str, start: str, end: str, *, oneway: str = "yes", part_id: int = 0
) -> dict[str, object]:
    return {
        "osm_id": f"way/{way_id}",
        "part_id": part_id,
        "from_node_id": start,
        "to_node_id": end,
        "highway": "residential",
        "length_m": 10.0,
        "tags": {"oneway": oneway},
    }


def diagnose(
    nodes: set[str], edges: list[dict[str, object]], decisions: dict[tuple[str, str, str], str]
) -> dict[str, object]:
    return analyze(nodes, edges, 0, 0, decisions, {"motorcar", "motorcycle", "foot"}, len(decisions))


def test_reports_multiple_components_and_isolated_nodes() -> None:
    result = diagnose(
        {"a", "b", "c", "d", "isolated"},
        [edge("1", "a", "b"), edge("2", "c", "d")],
        {},
    )

    structural = result["structural"]
    assert len(structural["components"]) == 3
    assert [len(component) for component in structural["components"]] == [2, 2, 1]
    assert structural["isolated_nodes"] == ["isolated"]


def test_graph_with_no_edges_keeps_all_nodes_as_isolates() -> None:
    result = diagnose({"a", "b"}, [], {})

    structural = result["structural"]
    assert structural["edges"] == 0
    assert structural["components"] == [{"a"}, {"b"}]
    assert structural["isolated_nodes"] == ["a", "b"]


def test_prohibited_edge_is_counted_but_not_eligible() -> None:
    result = diagnose(
        {"a", "b"}, [edge("1", "a", "b")], {("1", "motorcar", "forward"): "prohibited"}
    )

    mode = result["per_mode"]["motorcar"]
    assert mode["decisions"]["prohibited"] == 1
    assert mode["eligible_edges"] == 0
    assert mode["nodes"] == 0


def test_unknown_edge_is_not_allowed_and_conditional_is_counted_separately() -> None:
    result = diagnose(
        {"a", "b", "c"},
        [edge("1", "a", "b"), edge("2", "b", "c")],
        {
            ("1", "motorcar", "forward"): "unknown",
            ("2", "motorcar", "forward"): "conditional",
        },
    )

    mode = result["per_mode"]["motorcar"]
    assert mode["decisions"]["unknown"] == 1
    assert mode["decisions"]["conditional"] == 1
    assert mode["decisions"]["allowed"] == 0
    assert mode["eligible_edges"] == 0


def test_mode_decisions_are_independent() -> None:
    result = diagnose(
        {"a", "b"},
        [edge("1", "a", "b")],
        {
            ("1", "motorcar", "forward"): "allowed",
            ("1", "motorcycle", "forward"): "prohibited",
            ("1", "foot", "forward"): "unknown",
        },
    )

    assert result["per_mode"]["motorcar"]["eligible_edges"] == 1
    assert result["per_mode"]["motorcycle"]["eligible_edges"] == 0
    assert result["per_mode"]["foot"]["eligible_edges"] == 0
    assert result["per_mode"]["motorcycle"]["decisions"]["prohibited"] == 1
    assert result["per_mode"]["foot"]["decisions"]["unknown"] == 1


def test_distinct_node_ids_at_same_coordinate_remain_distinct() -> None:
    # Coordinates are deliberately absent from the analysis key: topology IDs define identity.
    result = diagnose({"node/at-0", "node/at-0-separate"}, [], {})

    structural = result["structural"]
    assert structural["nodes"] == 2
    assert structural["components"] == [{"node/at-0"}, {"node/at-0-separate"}]
