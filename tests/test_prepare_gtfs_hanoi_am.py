from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

import pytest

from scripts import prepare_gtfs_hanoi_am as prep

TABLES = {
    "agency.txt": (
        "agency_id,agency_name,agency_url,agency_timezone\n"
        "A,Hanoi Bus,https://example.org,Asia/Ho_Chi_Minh\n"
    ),
    "calendar.txt": (
        "service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,"
        "start_date,end_date\n"
        "FULLW,1,1,1,1,1,1,1,20180101,20181231\n"
    ),
    "routes.txt": (
        "route_id,agency_id,route_short_name,route_long_name,route_type\n"
        "R1,A,01,Route One,3\n"
    ),
    "trips.txt": (
        "route_id,service_id,trip_id,trip_headsign,direction_id\n"
        "R1,FULLW,T1,Outbound,0\n"
        "R1,FULLW,T2,Inbound,1\n"
    ),
    "stops.txt": (
        "stop_id,stop_name,stop_lat,stop_lon\n"
        "S1,Stop 1,21.00123456,105.50123456\n"
        "S2,Stop 2,21.002,105.503\n"
        "S3,Stop 3,21.003,105.504\n"
    ),
    "stop_times.txt": (
        "trip_id,arrival_time,departure_time,stop_id,stop_sequence\n"
        "T1,06:30:00,06:30:00,S1,1\n"
        "T1,06:34:27,06:34:27,S2,2\n"
        "T2,07:00:00,07:00:00,S2,1\n"
        "T2,07:05:00,07:05:00,S3,2\n"
    ),
}


def _fixture(tmp_path: Path) -> tuple[Path, Path]:
    archive_path = tmp_path / "hanoi_gtfs_am.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        for name, text in TABLES.items():
            archive.writestr(name, text)
    digest = hashlib.sha256(archive_path.read_bytes()).hexdigest().upper()
    manifest = {
        "source_id": "worldbank-hanoi-gtfs",
        "license": "CC BY 4.0",
        "attribution": "World Bank Data Catalog; Hanoi Bus GTFS",
        "timezone": "Asia/Ho_Chi_Minh",
        "files": [
            {
                "period": "AM",
                "source_url": "https://example.org/am.zip",
                "local_file": str(archive_path),
                "bytes": archive_path.stat().st_size,
                "sha256": digest,
                "validation": {
                    "counts": {
                        "stops": 3,
                        "routes": 1,
                        "trips": 2,
                        "agencies": 1,
                    },
                    "calendar_services": 1,
                    "shapes": 0,
                },
            }
        ],
    }
    manifest_path = tmp_path / "source-manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8", newline="\n")
    return archive_path, manifest_path


def test_prepare_normalizes_validates_and_records_missing_optional_tables(tmp_path: Path) -> None:
    archive_path, manifest_path = _fixture(tmp_path)
    output_dir = tmp_path / "out"
    manifest = prep.prepare_gtfs_hanoi_am(archive_path, manifest_path, output_dir)

    assert manifest["validation"]["summary"] == "PASS"
    assert manifest["timezone"] == "Asia/Ho_Chi_Minh"
    assert manifest["counts"]["stops"] == 3
    assert manifest["counts"]["routes"] == 1
    assert manifest["counts"]["trips"] == 2
    assert manifest["counts"]["stop_times"] == 4
    assert manifest["counts"]["connections"] == 2
    assert manifest["optional_tables"]["missing"] == ["calendar_dates", "shapes", "transfers"]
    assert manifest["optional_tables"]["fabricated_substitutes"] is False
    assert manifest["historical_snapshot"] is True
    assert manifest["service_window"]["active_dates"] == 365
    for table in ("calendar_dates", "shapes", "transfers"):
        assert not (output_dir / f"{table}.txt").exists()
    assert (output_dir / prep.REPORT_FILENAME).is_file()
    assert (output_dir / prep.MANIFEST_FILENAME).is_file()


def test_prepare_is_byte_deterministic(tmp_path: Path) -> None:
    archive_path, manifest_path = _fixture(tmp_path)
    output_dir = tmp_path / "out"
    prep.prepare_gtfs_hanoi_am(archive_path, manifest_path, output_dir)
    first = {path.name: path.read_bytes() for path in output_dir.iterdir()}
    prep.prepare_gtfs_hanoi_am(archive_path, manifest_path, output_dir)
    second = {path.name: path.read_bytes() for path in output_dir.iterdir()}
    assert first == second


def test_prepare_rejects_bad_source_checksum(tmp_path: Path) -> None:
    archive_path, manifest_path = _fixture(tmp_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["files"][0]["sha256"] = "0" * 64
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8", newline="\n")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        prep.prepare_gtfs_hanoi_am(archive_path, manifest_path, tmp_path / "out")
