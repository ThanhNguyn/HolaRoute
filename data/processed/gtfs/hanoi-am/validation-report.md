# Hanoi GTFS AM normalized dataset — validation report

## Scope

- Historical World Bank Hanoi GTFS AM snapshot (2018 service dates); this is not current 2026 Hanoi transit service.
- Prepared as an N4 transit benchmark input only; no query set, CSA/RAPTOR changes, or benchmark runs are included.
- Optional tables absent from the source feed are recorded and not fabricated.

## Source verification

- Source manifest: `data/manifests/worldbank-hanoi-gtfs.json` (SHA-256 `4e8baa104f0e3afbd07846e3ac42ce1cffa01e72b36e74620e547c2c34d9eaee`).
- Source archive: `data/raw/gtfs/hanoi_gtfs_am.zip` (769151 bytes, SHA-256 `94830C2E6B9E1C02A3F6F5BF425FECE776DD654B3483609EF3F492FDB64C46B8`).
- SHA-256 matches manifest: `True`; byte size matches manifest: `True`.
- Source period: `AM`; license: CC BY 4.0; attribution: World Bank Data Catalog; Hanoi Bus GTFS.

## Counts

| Table / quantity | Source rows | Normalized rows |
|---|---:|---:|
| stops | 7,670 | 7,670 |
| routes | 224 | 224 |
| trips | 3,024 | 3,024 |
| stop_times | 100,117 | 100,117 |
| calendar | 1 | 1 |
| agency | 1 | 1 |
| connections (derived) | — | 97,093 |
| agencies | 1 | 1 |

## Validation checks

- `source_sha256_matches_manifest`: PASS
- `source_bytes_match_manifest`: PASS
- `counts_match_source_manifest`: PASS
- `counts_match_source_rows`: PASS
- `source_cells_preserved`: PASS
- `trip_and_stop_references_valid`: PASS
- `arrival_departure_seconds_valid`: PASS
- `calendar_service_dates_valid`: PASS
- `timezone_matches`: PASS
- `connections_complete_and_deterministic`: PASS
- `normalized_files_deterministic`: PASS
- `optional_tables_not_fabricated`: PASS
- `network_warning_free`: PASS

## Normalized outputs

| Artifact | Bytes | SHA-256 | Rows |
|---|---:|---|---:|
| `agency.txt` | 109 | `eca6559236f20f0c0764cf4ad0e6efd84aebe188977a3c2f97610af1d0ecdb06` | 1 |
| `calendar.txt` | 126 | `358c3692e7fb5c68ea65940c044f3ef2b6811fbdaab0301127014741ca738e0a` | 1 |
| `routes.txt` | 5665 | `0cf4ec4347d42c56d6c1a2f9814ed9fe0fa42197e5aecc49369a7cefba9a5261` | 224 |
| `stop_times.txt` | 5473271 | `7ceb25a1ca6d071254d8699cd22c101206ee80ba28ec9031f009c053916bb02d` | 100,117 |
| `stops.txt` | 375899 | `dc250a3da198ad30030b604fede6a447a51d492be627019e5fb7221a4a3d9417` | 7,670 |
| `trips.txt` | 79049 | `b65bdb1fe9e8495d3d2e9060f25567837fc710046cc9c8764aa778d8efb2042c` | 3,024 |

## Missing optional tables

- Present: none.
- Missing: `calendar_dates`, `shapes`, `transfers`. No substitute tables or inferred values were created.

## Timezone, calendar, and network

- Timezone: `Asia/Ho_Chi_Minh` (agency, manifest, and network agree).
- Service window: `20180101` to `20181231`; active service dates: 365 (2018 historical).
- Calendar services: 1; service exceptions: 0.
- Transit network stats: `{"calendars": 1, "connections": 97093, "routes": 224, "service_exceptions": 0, "stops": 7670, "transfers": 0, "trips": 3024}`.
- Connections complete and deterministic: `True`.
- Network warnings: [].

## Known gaps

- Historical 2018 snapshot (service window 2018-01-01 to 2018-12-31); not current Hanoi transit service.
- Optional tables absent from source and not fabricated: calendar_dates.txt, shapes.txt, transfers.txt.
- No shapes geometry, no calendar_dates exceptions, and no explicit transfers exist in the source AM feed.
- Upstream canonical validator reported warnings (0 errors) for the AM archive; see data/reports/gtfs-validator/am/report.json.
- Existing normalize_gtfs canonicalizes stop coordinates to at most 7 decimal places; all other source cells are preserved verbatim.
- AM timetable only; MD/PM archives remain separate and no N4 query set or benchmark was executed in this task.

Reproduce with: `python scripts/prepare_gtfs_hanoi_am.py`
