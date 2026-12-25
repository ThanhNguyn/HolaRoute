"""Download and verify the pinned World Bank Hanoi GTFS AM archive.

Reads the URL, byte size, and SHA-256 directly from
``data/manifests/worldbank-hanoi-gtfs.json`` so CI and local bootstrap share
one source of truth. After this succeeds, run
``python scripts/prepare_gtfs_hanoi_am.py`` to create normalized GTFS tables.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DEFAULT_SOURCE_MANIFEST = ROOT / "data/manifests/worldbank-hanoi-gtfs.json"
PERIOD = "AM"
DOWNLOAD_ATTEMPTS = 3
TIMEOUT_S = 60


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _manifest_entry(manifest_path: Path, period: str) -> dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = [
        entry for entry in manifest.get("files", []) if entry.get("period") == period
    ]
    if len(entries) != 1:
        raise ValueError(f"source manifest must contain exactly one {period} entry")
    return entries[0]


def _verify(path: Path, expected_bytes: int, expected_sha256: str) -> bool:
    return (
        path.is_file()
        and path.stat().st_size == expected_bytes
        and sha256_file(path).upper() == expected_sha256
    )


def bootstrap_hanoi_am(
    manifest_path: Path = DEFAULT_SOURCE_MANIFEST,
    period: str = PERIOD,
) -> Path:
    entry = _manifest_entry(manifest_path, period)
    url = str(entry.get("source_url", "")).strip()
    local_file = str(entry.get("local_file", "")).strip()
    expected_bytes = int(entry.get("bytes", -1))
    expected_sha256 = str(entry.get("sha256", "")).strip().upper()
    if not url or not local_file or expected_bytes < 0 or len(expected_sha256) != 64:
        raise ValueError(f"incomplete {period} source metadata in {manifest_path}")

    target = (ROOT / local_file).resolve()
    if _verify(target, expected_bytes, expected_sha256):
        print(f"GTFS {period} archive already verified: {target}")
        return target

    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    last_error: Exception | None = None
    for attempt in range(1, DOWNLOAD_ATTEMPTS + 1):
        try:
            print(
                f"Downloading GTFS {period} archive "
                f"(attempt {attempt}/{DOWNLOAD_ATTEMPTS}): {url}"
            )
            request = urllib.request.Request(
                url, headers={"User-Agent": "HolaRoute-CI/1.0"}
            )
            with (
                urllib.request.urlopen(request, timeout=TIMEOUT_S) as response,
                partial.open("wb") as handle,
            ):
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    handle.write(chunk)
            actual_bytes = partial.stat().st_size
            actual_sha256 = sha256_file(partial).upper()
            if actual_bytes != expected_bytes:
                raise ValueError(
                    f"byte size mismatch for {period}: "
                    f"expected {expected_bytes}, got {actual_bytes}"
                )
            if actual_sha256 != expected_sha256:
                raise ValueError(
                    f"SHA-256 mismatch for {period}: "
                    f"expected {expected_sha256}, got {actual_sha256}"
                )
            partial.replace(target)
            print(
                f"Verified GTFS {period} archive: {actual_bytes} bytes, "
                f"SHA-256 {actual_sha256}"
            )
            return target
        except Exception as error:  # noqa: BLE001 - retry network/checksum failures
            last_error = error
            partial.unlink(missing_ok=True)
            if attempt < DOWNLOAD_ATTEMPTS:
                time.sleep(2 * attempt)
    raise RuntimeError(f"failed to bootstrap GTFS {period}: {last_error}")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-manifest", type=Path, default=DEFAULT_SOURCE_MANIFEST)
    parser.add_argument("--period", default=PERIOD)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    bootstrap_hanoi_am(args.source_manifest, period=args.period)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
