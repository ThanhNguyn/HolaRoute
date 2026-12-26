from __future__ import annotations

import copy
import json
import shutil
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from engine.graph.transit.model import TransitNetwork, build_transit_network, load_normalized_gtfs
from engine.routing.transit import plan_transit_journey
from scripts import generate_n4_gtfs_queries as gen

ROOT = Path(__file__).resolve().parents[1]
NORMALIZED_DIR = ROOT / "data/processed/gtfs/hanoi-am"
QUERY_FILE = ROOT / "benchmarks/queries/n4-gtfs-am.json"
REQUIRED_QUERY_KEYS = {
    "id",
    "source",
    "target",
    "service_date",
    "departure_sec",
    "departure_time_local",
    "category",
    "reachable",
}


@pytest.fixture(scope="module")
def manifest() -> dict[str, Any]:
    return json.loads((NORMALIZED_DIR / "manifest.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def network(manifest: dict[str, Any]) -> TransitNetwork:
    tables = load_normalized_gtfs(NORMALIZED_DIR)
    return build_transit_network(
        tables,
        feed_id=str(manifest["network"]["feed_id"]),
        timezone=str(manifest["timezone"]),
    )


@pytest.fixture(scope="module")
def payload() -> dict[str, Any]:
    return json.loads(QUERY_FILE.read_text(encoding="utf-8"))


def test_query_manifest_metadata_and_validation(
    payload: dict[str, Any], manifest: dict[str, Any]
) -> None:
    assert payload["manifest_schema_version"] == gen.MANIFEST_SCHEMA_VERSION
    assert payload["seed"] == 20261225
    assert payload["timezone"] == "Asia/Ho_Chi_Minh"
    assert payload["historical_snapshot"] is True
    assert payload["source_sha256"] == manifest["source"]["sha256"]
    assert payload["source"]["sha256_matches_manifest"] is True
    assert payload["source"]["sha256"] == manifest["source"]["sha256"]
    source_archive = ROOT / manifest["source"]["local_file"]
    assert gen.sha256_file(source_archive) == manifest["source"]["sha256"].lower()

    fingerprint = gen.compute_dataset_fingerprint(manifest, NORMALIZED_DIR)
    assert payload["dataset_fingerprint"] == fingerprint
    assert (
        payload["dataset_fingerprint"]["schema_version"]
        == gen.DATASET_FINGERPRINT_SCHEMA_VERSION
    )
    fingerprint_inputs = payload["dataset_fingerprint"]["inputs"]
    assert fingerprint_inputs["dataset_schema_version"] == manifest["manifest_schema_version"]
    assert fingerprint_inputs["source_sha256"] == manifest["source"]["sha256"].lower()
    assert fingerprint_inputs["timezone"] == manifest["timezone"]
    assert fingerprint_inputs["service_window"] == manifest["service_window"]
    assert fingerprint_inputs["counts"] == manifest["counts"]
    expected_tables = sorted(
        entry["path"] for entry in manifest["outputs"] if entry["path"].endswith(".txt")
    )
    assert [table["path"] for table in fingerprint_inputs["normalized_tables"]] == expected_tables
    for table in fingerprint_inputs["normalized_tables"]:
        table_path = NORMALIZED_DIR / table["path"]
        assert table["sha256"] == gen.sha256_file(table_path)
        assert table["bytes"] == table_path.stat().st_size
    assert "manifest_sha256" not in payload["source"]
    assert "tool_versions" not in payload
    assert manifest["tool_versions"]["python"]

    window = payload["service_window"]
    assert window["start_date"] == "20180101"
    assert window["end_date"] == "20181231"
    assert window["historical_year"] == 2018
    assert window["active_dates"] == 365
    assert window["current_service"] is False

    queries = payload["queries"]
    assert payload["query_count"] == len(queries) >= 1000
    assert payload["unique_query_count"] == len(queries)
    assert payload["unique_endpoint_pairs"] == len(queries)
    assert sum(payload["category_counts"].values()) == len(queries)
    assert sum(item["count"] for item in payload["distribution"]) == len(queries)
    for item in payload["distribution"]:
        assert item["category"] in gen.CATEGORY_ORDER
        assert item["count"] == payload["category_counts"][item["category"]]
        assert item["share"] == pytest.approx(item["count"] / len(queries), abs=1e-6)
    reachable = payload["category_counts"]["direct"] + payload["category_counts"]["multi_leg"]
    assert payload["reachability_counts"] == {
        "reachable": reachable,
        "unreachable": len(queries) - reachable,
    }
    assert payload["validation"]["summary"] == "PASS"
    assert all(payload["validation"]["checks"].values())
    for query in queries:
        assert REQUIRED_QUERY_KEYS <= set(query)
        assert isinstance(query["departure_sec"], int)
        assert not isinstance(query["departure_sec"], bool)


def test_queries_unique_valid_and_within_windows(
    payload: dict[str, Any], network: TransitNetwork, manifest: dict[str, Any]
) -> None:
    queries = payload["queries"]
    gen.validate_queries(
        queries,
        network,
        manifest["service_window"],
        payload["timetable_window"],
        minimum_count=1000,
    )
    ids = [query["id"] for query in queries]
    assert len(ids) == len(set(ids)) == len(queries)
    tuples = [
        (q["source"], q["target"], q["service_date"], q["departure_sec"]) for q in queries
    ]
    assert len(tuples) == len(set(tuples))
    pairs = [(q["source"], q["target"]) for q in queries]
    assert len(pairs) == len(set(pairs))
    assert len({q["id"] for q in queries}) == len(queries)
    assert all(q["id"].startswith("n4-gtfs-am-") for q in queries)
    assert [q["id"] for q in queries] == sorted(q["id"] for q in queries)
    window = payload["timetable_window"]
    for query in queries:
        parsed = date.fromisoformat(query["service_date"])
        assert parsed.year == 2018
        assert 20180101 <= int(parsed.strftime("%Y%m%d")) <= 20181231
        assert query["source"] in network.stops
        assert query["target"] in network.stops
        assert query["source"] != query["target"]
        assert window["min_departure_sec"] <= query["departure_sec"] <= window["max_departure_sec"]
        assert query["departure_time_local"] == gen._format_local_time(query["departure_sec"])
        assert query["category"] in gen.CATEGORY_ORDER
        assert query["reachable"] is (query["category"] in gen.REACHABLE_CATEGORIES)


def test_distribution_is_honest_about_missing_transfers(
    payload: dict[str, Any], manifest: dict[str, Any], network: TransitNetwork
) -> None:
    counts = payload["category_counts"]
    assert counts["direct"] == 500
    assert counts["unreachable"] == 250
    assert counts["no_service_after_departure"] == 250
    assert counts["multi_leg"] == 0
    diagnostics = payload["network_diagnostics"]
    assert diagnostics["stops_shared_across_distinct_sequences"] == 0
    assert diagnostics["transfers"] == 0
    assert diagnostics["service_exceptions"] == 0
    assert diagnostics["multi_leg_without_fabricated_links_possible"] is False
    assert diagnostics["distinct_trip_stop_sequences"] > 0
    assert not network.transfers and not network.exceptions
    assert all(
        not (NORMALIZED_DIR / f"{table}.txt").exists()
        for table in ("calendar_dates", "shapes", "transfers")
    )
    assert manifest["optional_tables"]["fabricated_substitutes"] is False
    assert any("multi_leg count is 0" in text for text in payload["limitations"])
    assert all(query["category"] != "multi_leg" for query in payload["queries"])


def test_generator_is_byte_deterministic(tmp_path: Path) -> None:
    first = tmp_path / "first.json"
    second = tmp_path / "second.json"
    gen.generate_n4_gtfs_queries(NORMALIZED_DIR, first, seed=20261225, count=1000)
    gen.generate_n4_gtfs_queries(NORMALIZED_DIR, second, seed=20261225, count=1000)
    first_bytes = first.read_bytes()
    assert first_bytes == second.read_bytes()
    assert first_bytes == QUERY_FILE.read_bytes()
    assert b"\r\n" not in first_bytes


def test_engine_spot_check_categories(
    payload: dict[str, Any], network: TransitNetwork
) -> None:
    by_category: dict[str, dict[str, Any]] = {}
    for query in payload["queries"]:
        by_category.setdefault(query["category"], query)
    assert "direct" in by_category
    assert "unreachable" in by_category
    assert "no_service_after_departure" in by_category

    direct = by_category["direct"]
    direct_journey = plan_transit_journey(
        network,
        source=direct["source"],
        target=direct["target"],
        departure_time=direct["departure_sec"],
        service_date=direct["service_date"],
    )
    assert direct_journey.found is True
    connection_trips = {
        leg.trip_id for leg in direct_journey.legs if leg.kind == "connection"
    }
    assert len(connection_trips) == 1

    for category in ("unreachable", "no_service_after_departure"):
        query = by_category[category]
        journey = plan_transit_journey(
            network,
            source=query["source"],
            target=query["target"],
            departure_time=query["departure_sec"],
            service_date=query["service_date"],
        )
        assert journey.found is False

    if "multi_leg" in by_category:
        query = by_category["multi_leg"]
        journey = plan_transit_journey(
            network,
            source=query["source"],
            target=query["target"],
            departure_time=query["departure_sec"],
            service_date=query["service_date"],
        )
        assert journey.found is True
        connection_trips = {
            leg.trip_id for leg in journey.legs if leg.kind == "connection"
        }
        assert len(connection_trips) >= 2


def test_validation_rejects_bad_query_records(
    payload: dict[str, Any], network: TransitNetwork, manifest: dict[str, Any]
) -> None:
    base = copy.deepcopy(payload["queries"][0])
    window = payload["timetable_window"]
    service_window = manifest["service_window"]
    assert base["category"] == "direct"

    duplicate = copy.deepcopy(base)
    with pytest.raises(ValueError, match="duplicate query id"):
        gen.validate_queries([base, duplicate], network, service_window, window)

    unknown_source = copy.deepcopy(base)
    unknown_source["source"] = "DOES_NOT_EXIST"
    with pytest.raises(ValueError, match="unknown stop_id"):
        gen.validate_queries([unknown_source], network, service_window, window)

    unknown_target = copy.deepcopy(base)
    unknown_target["target"] = "DOES_NOT_EXIST"
    unknown_target["id"] = "n4-gtfs-am-test-unknown-target"
    with pytest.raises(ValueError, match="unknown stop_id"):
        gen.validate_queries([unknown_target], network, service_window, window)

    outside_window = copy.deepcopy(base)
    outside_window["id"] = "n4-gtfs-am-test-outside"
    outside_window["service_date"] = "2017-12-31"
    with pytest.raises(ValueError, match="outside service window"):
        gen.validate_queries([outside_window], network, service_window, window)

    negative_departure = copy.deepcopy(base)
    negative_departure["id"] = "n4-gtfs-am-test-negative"
    negative_departure["departure_sec"] = -1
    with pytest.raises(ValueError, match="invalid departure_sec"):
        gen.validate_queries([negative_departure], network, service_window, window)

    late_departure = copy.deepcopy(base)
    late_departure["id"] = "n4-gtfs-am-test-late"
    late_departure["departure_sec"] = 23 * 3600
    with pytest.raises(ValueError, match="invalid departure_sec"):
        gen.validate_queries([late_departure], network, service_window, window)

    bad_category = copy.deepcopy(base)
    bad_category["id"] = "n4-gtfs-am-test-category"
    bad_category["category"] = "not_a_category"
    with pytest.raises(ValueError, match="invalid category"):
        gen.validate_queries([bad_category], network, service_window, window)


def test_dataset_fingerprint_ignores_runtime_metadata_and_tracks_data(
    tmp_path: Path, manifest: dict[str, Any]
) -> None:
    baseline = gen.compute_dataset_fingerprint(manifest, NORMALIZED_DIR)

    runtime_changed = copy.deepcopy(manifest)
    runtime_changed["tool_versions"]["python"] = "9.99.99"
    runtime_changed["outputs"] = [
        {**entry, "sha256": "0" * 64}
        if entry["path"] == "validation-report.md"
        else entry
        for entry in runtime_changed["outputs"]
    ]
    assert gen.compute_dataset_fingerprint(runtime_changed, NORMALIZED_DIR) == baseline

    semantic_changed = copy.deepcopy(manifest)
    semantic_changed["counts"]["trips"] = int(manifest["counts"]["trips"]) + 1
    assert (
        gen.compute_dataset_fingerprint(semantic_changed, NORMALIZED_DIR)["sha256"]
        != baseline["sha256"]
    )

    tampered_dir = tmp_path / "gtfs"
    tampered_dir.mkdir()
    for entry in manifest["outputs"]:
        if entry["path"].endswith(".txt"):
            shutil.copy2(NORMALIZED_DIR / entry["path"], tampered_dir / entry["path"])
    (tampered_dir / "agency.txt").write_text("tampered\n", encoding="utf-8", newline="\n")
    with pytest.raises(ValueError, match="normalized table SHA-256 mismatch"):
        gen.compute_dataset_fingerprint(manifest, tampered_dir)


def test_source_checksum_validation(tmp_path: Path) -> None:
    archive = tmp_path / "feed.zip"
    archive.write_bytes(b"gtfs-fixture")
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text("{}\n", encoding="utf-8")
    good_manifest = {
        "source": {
            "local_file": str(archive),
            "bytes": archive.stat().st_size,
            "sha256": gen.sha256_file(archive),
        }
    }
    info = gen._verify_source_archive(good_manifest, manifest_path)
    assert info["sha256_matches_manifest"] is True
    assert "manifest_sha256" not in info
    bad_manifest = {
        "source": {
            "local_file": str(archive),
            "bytes": archive.stat().st_size,
            "sha256": "0" * 64,
        }
    }
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        gen._verify_source_archive(bad_manifest, manifest_path)
