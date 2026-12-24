# Ma trận kiểm thử hệ thống — Phase 7 (`7.1`)

> **Snapshot cố định:** `hoa-lac@osm-hoa-lac-2026-12-13` (package), `hoa-lac-valid.geojson` (`2026-12-14`), `pois-catalogue.json` (`87` POI KML VNU), `worldbank-hanoi-gtfs` (`2018`, lịch sử).  
> **Ngày cập nhật:** 24/12/2026.  
> **Lưu ý:** Toàn bộ kiểm thử tự động bên dưới là **mô phỏng / unit / integration / E2E cục bộ**, **không** thay thế khảo sát thực địa (field verification).

| Mã yêu cầu | Nội dung | Loại test | File kiểm thử | Trạng thái |
|---|---|---|---|---|
| `F1` | Adjacency nhị phân `.hrag`/`.hrw`, schema & GIS | Unit / Integration | `tests/test_phase2_gis_formats.py`, `tests/test_phase3_packaging.py` | Pass (cần `networkx`/`geopandas` cho 4 file GIS cũ) |
| `F2` | Chọn điểm đi/đến, POI search (87 điểm), UI bản đồ | Integration / E2E UI | `tests/api/test_api.py`, `tests/e2e/test_system_integration.py`, browser check `http://127.0.0.1:5173/` | Pass |
| `F3` | 3 mode (`foot`, `motorcycle`, `motorcar`), `unknown` fail-closed, `avoid_area` | Unit / Integration | `tests/test_phase3_access.py`, `tests/e2e/test_system_integration.py` | Pass (Hòa Lạc thật vẫn `0` cạnh `allowed`) |
| `F4` | Trực quan hóa `search_trace` (`expanded`/`settled`) | Unit / Integration | `tests/routing/test_contract.py`, `tests/api/test_api.py`, `tests/e2e/test_system_integration.py` | Pass API; UI layer chờ Phase 7–8 |
| `F5` | Speed profile / time-dependent FIFO | Unit / Integration | `tests/test_phase3_weights.py`, `tests/routing/test_contract.py`, `tests/e2e/test_system_integration.py` | Pass |
| `F6` | Yen `k` tuyến thay thế (loopless, cost order) | Unit / Integration | `tests/routing/test_contract.py`, `tests/e2e/test_system_integration.py` | Pass |
| `F7` | GTFS normalizer + CSA walk–bus (`TransitNetwork`) | Unit / Integration | `tests/test_phase3_transit.py`, `tests/e2e/test_system_integration.py` | Pass (đã sửa bug `from_stop_id`/`to_stop_id`, test thật 97.093 connections `hanoi_gtfs_am`) |
| `T1–T6` | Hợp đồng Dijkstra/A*/Bidirectional/ALT/CH/Yen/CSA | Unit / Oracle | `tests/routing/test_contract.py` | Pass |
| `M6` | Lean 4 `AStarConsistency.lean` | Formal proof | `engine/lean/AStarConsistency.lean` | Pass (Phase 4 `LEAN_EXIT=0`, chưa chạy lại ở Phase 7) |
| `R2/R3` | Typing (`mypy`), branch coverage lõi & API | Static / Coverage | `mypy scripts engine api`, `pytest --cov-branch` | Pass (`mypy` 0 lỗi / 44 file; `api/` ≥ 85%) |
| `R5` | License/attribution OSM ODbL, tách Google Maps | Audit | `docs/reports/security-and-licensing-review.md` | Pass |
| `R9` | CI GitHub + PR review nội bộ | CI / PR | `.github/workflows/ci.yml`, PR #45 (merged), PR #51 | Pass CI trên `main` |
| Map layers | Xuất `roads.geojson` (944), `barriers.geojson` (1.704), SHA-256 | Unit | `tests/test_export_map_layers.py` | Pass (`4/4`) |
| Resilience | Graph lỗi → `503`; GTFS lỗi → `no_service`; CORS không `*` | Integration | `tests/api/test_api.py`, `tests/e2e/test_system_integration.py` | Pass |
