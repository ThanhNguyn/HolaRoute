# Ma trận kiểm thử hệ thống — Phase 7 (`7.1`)

> **Snapshot cố định:** `hoa-lac@osm-hoa-lac-2026-12-13` (package), `hoa-lac-valid.geojson` (`2026-12-14`), `pois-catalogue.json` (`87` POI KML VNU), `worldbank-hanoi-gtfs` (`2018`, lịch sử).  
> **Ngày cập nhật:** 24/12/2026.  
> **Lưu ý:** Toàn bộ kiểm thử tự động bên dưới là **mô phỏng / unit / integration / E2E cục bộ**, **không** thay thế khảo sát thực địa (field verification).

| Mã yêu cầu | Nội dung | Loại test | File kiểm thử | Trạng thái |
|---|---|---|---|---|
| `F1` | Adjacency nhị phân `.hrag`/`.hrw`, schema & GIS | Unit / Integration | `tests/test_phase2_gis_formats.py`, `tests/test_phase3_packaging.py` | Pass (cần `networkx`/`geopandas` cho 4 file GIS cũ) |
| `F2` | Chọn điểm đi/đến, POI search (87 điểm), UI bản đồ | Integration / E2E UI | `tests/api/test_api.py`, `tests/e2e/test_system_integration.py`, browser check `http://127.0.0.1:5173/` | Pass |
| `F3` | 3 mode (`foot`, `motorcycle`, `motorcar`), `unknown` fail-closed, `avoid_area` | Unit / Integration / Property | `tests/test_phase3_access.py`, `tests/routing/test_phase7_f3_f5_f6.py`, `tests/routing/test_phase7_properties.py`, `tests/e2e/test_system_integration.py` | Pass (matrix 3 mode × objective × avoid_area, restriction/oneway/unknown fail-closed; Hòa Lạc thật vẫn `0` cạnh `allowed`) |
| `F4` | Trực quan hóa `search_trace` (`expanded`/`settled`) | Unit / Integration | `tests/routing/test_contract.py`, `tests/api/test_api.py`, `tests/e2e/test_system_integration.py` | Pass API; UI layer chờ Phase 7–8 |
| `F5` | Speed profile / time-dependent FIFO | Unit / Integration / Property / Oracle | `tests/test_phase3_weights.py`, `tests/routing/test_contract.py`, `tests/routing/test_phase7_f3_f5_f6.py`, `tests/routing/test_phase7_properties.py`, `tests/e2e/test_system_integration.py` | Pass (trước/trong/sau peak, FIFO, brute-force time-dependent oracle) |
| `F6` | Yen `k` tuyến thay thế (loopless, cost order) | Unit / Integration / Property | `tests/routing/test_contract.py`, `tests/routing/test_phase7_f3_f5_f6.py`, `tests/routing/test_phase7_properties.py`, `tests/e2e/test_system_integration.py` | Pass (`k=1/2/3/10`, loopless, cost order, không trùng, overlap filter) |
| `F7` | GTFS normalizer + CSA walk–bus (`TransitNetwork`) | Unit / Integration / Property / Oracle | `tests/test_phase3_transit.py`, `tests/routing/test_phase7_transit.py`, `tests/e2e/test_system_integration.py` | Pass (service date/exception, timezone, waiting, transfer/walk/access legs, `no_service`; đã sửa bug `from_stop_id`/`to_stop_id`, test thật 97.093 connections `hanoi_gtfs_am`) |
| `N4` | Đối chiếu tự động CSA vs time-expanded oracle | Unit / Property (`Hypothesis`) | `tests/routing/test_phase7_transit.py` | Pass (fixture GTFS + synthetic + 60 ví dụ Hypothesis; dữ liệu World Bank 2018 là lịch sử, không phải lịch 2026) |
| `T1–T6` | Hợp đồng Dijkstra/A*/Bidirectional/ALT/CH/Yen/CSA | Unit / Oracle | `tests/routing/test_contract.py` | Pass |
| `M6` | Lean 4 `AStarConsistency.lean` | Formal proof | `engine/lean/AStarConsistency.lean` | Pass (Phase 4 `LEAN_EXIT=0`, chưa chạy lại ở Phase 7) |
| `R2/R3` | Typing (`mypy`), branch coverage lõi & API, property/differential, mutation | Static / Coverage / Mutation | `mypy scripts engine api`, `pytest --cov-branch`, `tests/routing/test_phase7_properties.py`, `mutmut`, [`coverage-report.md`](../docs/reports/coverage-report.md), [`mutation-test-report.md`](../docs/reports/mutation-test-report.md) | Pass (`mypy` 0 lỗi / 44 file; branch coverage lõi **97%** ≥ 85%; mutation `engine/routing/transit.py` có báo cáo) |
| `R5` | License/attribution OSM ODbL, tách Google Maps | Audit | `docs/reports/security-and-licensing-review.md` | Pass |
| `R9` | CI GitHub + PR review nội bộ | CI / PR | `.github/workflows/ci.yml` (pytest + coverage `--cov-fail-under=85` + artifact `coverage-xml` + topology + mypy + Lean `AStarConsistency.lean`), PR #45 (merged), PR #51 | Pass CI trên `main`; bước coverage/Lean mới cần xác nhận trên CI sau khi mở PR |
| Map layers | Xuất `roads.geojson` (944), `barriers.geojson` (1.704), SHA-256 | Unit | `tests/test_export_map_layers.py` | Pass (`4/4`) |
| Resilience | Graph lỗi → `503`; GTFS lỗi → `no_service`; CORS không `*` | Integration | `tests/api/test_api.py`, `tests/e2e/test_system_integration.py` | Pass |
