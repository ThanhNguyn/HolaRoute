from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Callable

import pytest
from shapely.geometry import LineString

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.compare_snapshots import SnapshotWay, compare_snapshots

GEOM_TOL_M = 0.05


@pytest.fixture
def original_line() -> LineString:
    return LineString([(105.0, 21.0), (105.01, 21.0)])


@pytest.fixture
def way_factory() -> Callable[[dict[str, Any], LineString], SnapshotWay]:
    def make_way(tags: dict[str, Any], geometry: LineString) -> SnapshotWay:
        return SnapshotWay(tags=tags, orig_geom=geometry)

    return make_way


def compare_one(
    old_way: SnapshotWay | None, new_way: SnapshotWay | None
) -> dict[str, Any]:
    old = {"way/1": old_way} if old_way is not None else {}
    new = {"way/1": new_way} if new_way is not None else {}
    result = compare_snapshots(old, new, GEOM_TOL_M)
    assert len(result) == 1
    return result[0]


def test_unchanged_way(original_line: LineString, way_factory) -> None:
    way = way_factory({"highway": "residential"}, original_line)

    diff = compare_one(way, way_factory({"highway": "residential"}, original_line))

    assert diff["status"] == "unchanged"
    assert not diff["tags_changed"]
    assert not diff["geometry_changed"]


def test_way_only_in_new_snapshot(original_line: LineString, way_factory) -> None:
    diff = compare_one(None, way_factory({"highway": "residential"}, original_line))

    assert diff["status"] == "added"


def test_way_only_in_old_snapshot(original_line: LineString, way_factory) -> None:
    diff = compare_one(way_factory({"highway": "residential"}, original_line), None)

    assert diff["status"] == "removed"


def test_tag_add_remove_and_value_change(original_line: LineString, way_factory) -> None:
    old_way = way_factory(
        {"highway": "residential", "surface": "asphalt"}, original_line
    )
    new_way = way_factory(
        {"highway": "service", "name": "Oak Street"}, original_line
    )

    diff = compare_one(old_way, new_way)

    assert diff["status"] == "tags_changed"
    assert diff["tags_changed"]
    assert not diff["geometry_changed"]
    assert diff["added_keys"] == ["name"]
    assert diff["removed_keys"] == ["surface"]
    assert diff["changed_keys"] == {
        "highway": {"old": "residential", "new": "service"}
    }


def test_geometry_shift_over_tolerance(original_line: LineString, way_factory) -> None:
    shifted_line = LineString([(105.0, 21.0001), (105.01, 21.0001)])

    diff = compare_one(
        way_factory({"highway": "residential"}, original_line),
        way_factory({"highway": "residential"}, shifted_line),
    )

    assert diff["status"] == "geometry_changed"
    assert not diff["tags_changed"]
    assert diff["geometry_changed"]
    assert diff["geom_diff_m"] > GEOM_TOL_M


def test_geometry_shift_under_tolerance_is_unchanged(
    original_line: LineString, way_factory
) -> None:
    slightly_shifted = LineString([(105.0, 21.0000001), (105.01, 21.0000001)])

    diff = compare_one(
        way_factory({"highway": "residential"}, original_line),
        way_factory({"highway": "residential"}, slightly_shifted),
    )

    assert diff["status"] == "unchanged"
    assert not diff["tags_changed"]
    assert not diff["geometry_changed"]
    assert diff["geom_diff_m"] < GEOM_TOL_M
