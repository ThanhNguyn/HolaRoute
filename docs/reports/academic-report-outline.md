# Khung báo cáo học phần — HolaRoute (Phase 8, `8.4`)

> **Trạng thái:** Bản nháp khung — **các mục `[CHỜ SỐ LIỆU N1–N4 / R8]` để trống**, tuyệt đối chỉ điền sau khi có raw CSV/JSON từ Thịnh và Trí.  
> **Ngày cập nhật:** 25/12/2026

## 1. Đặt vấn đề & phạm vi
- Đề tài 18 (ViRoute — học phần Toán rời rạc, Trường ĐH Việt Nhật – ĐHQGHN).
- Sản phẩm: định tuyến đa phương tiện (đi bộ, xe máy, ô tô, xe buýt `F7`) cho toàn khu đô thị ĐHQGHN tại Hòa Lạc (`1.000,18 ha`).
- Benchmark quy mô lớn: OSM Hà Nội city-wide và DIMACS 9th FLA (`N2`), OSRM (`N3`), World Bank Hanoi GTFS 2018 (`N4`).

## 2. Cơ sở lý thuyết & mô hình đồ thị
- Đồ thị có hướng đa phương tiện (`engine/graph/`), bất biến tách lớp `zone=core`/`buffer`, đóng gói nhị phân `.hrag`/`.hrw` (`F1`).
- Thuật toán tự cài (`R1`): Dijkstra (`T1`), A* (`T2`), Bidirectional/ALT/CH (`T3`), Time-dependent FIFO (`T4`), Yen `k` tuyến (`T5`), CSA walk–bus (`T6`).
- Chứng minh `M1–M7` và hình thức hóa **Lean 4 (`M6`)** tại `engine/lean/AStarConsistency.lean` (không `sorry`).

## 3. Dữ liệu, giấy phép & pipeline tái lập
- Boundary chính: `hoa-lac-study-area.geojson` (`1.000,18 ha`, VNU KML); đối chứng `way/923220611` (`932,76 ha`, OSM).
- Lớp đường & barrier: `899` way core (`5.394` dòng `access-decisions.csv` fail-closed `unknown`), `944` feature `hoa-lac-valid.geojson`, `1.704` barrier (`osm_tag_spatial_link_unverified`).
- POI: `87` POI KML VNU (`pois-catalogue.json`) + `48` điểm enrichment & `18` relation `route=bus` từ OSM (`osm-hoa-lac-enrichment.geojson`, `osm-hoa-lac-bus-routes.json`, `ODbL 1.0`).
- Snapshot audit: `graph-snapshot-consistency-audit.md` (chênh lệch `osm-hoa-lac-2026-12-13` vs `valid` `2026-12-14`).

## 4. Kiến trúc hệ thống (API + Web)
- Backend `api/`: FastAPI, 6 endpoint, CORS allowlist cấu hình qua `HOLAROUTE_CORS_ORIGINS`, `HOLAROUTE_GTFS_DIR`, `F4` `search_trace`, snapping an toàn (`api/snapping.py`).
- Frontend `web/`: React 19 + TS + MapLibre GL JS `v6.23.1` + OpenFreeMap `bright` vector tiles (`© OpenStreetMap contributors`), hiển thị trung thực `no_allowed_edges` / `no_service`.

## 5. Kiểm thử & độ tin cậy (Phase 7)
- `pytest` (`tests/e2e`, `tests/api`, `tests/routing`, `tests/test_phase7_*`): **150/150 passed** (branch coverage lõi **97%**, `api/` + `engine/routing/` **91%** ≥ `R3` 85%).
- Mutation testing (`mutmut`, `engine/routing/transit.py`): **805/814 killed (98.9%)**, 9 equivalent survivors (`docs/reports/mutation-test-report.md`).
- Sửa 2 lỗi tích hợp thật: `transit.py` (`from_stop_id`/`to_stop_id` trên `97.093` connections GTFS AM) và `algorithms.py` (`avoid_area` `F3`).
- `mypy scripts engine api`: **0 lỗi / 45 file**.

## 6. Thực nghiệm `N1–N4` & tối ưu `R8`
- Thiết kế thí nghiệm & hardware: [`benchmark-methodology.md`](benchmark-methodology.md).
- **`N1` (≥ `10^4` queries khớp Dijkstra):** **ĐÃ CHẠY** trên `synthetic-grid-25x25` (`50.000/50.000` dòng raw, **`0` mismatch**, `seed=20261225`, máy `i5-1035G1` / `Python 3.14.3`): `astar` `1.77×` (`1.084 ms`), `bidirectional` `1.09×` (`1.759 ms`), `alt` `1.26×` (`1.524 ms`, `65.5` nodes popped), `ch` Python thuần `0.15×` (`13.226 ms`) — [`algorithm-benchmark.md`](algorithm-benchmark.md).
- **`N2` (OSM Hà Nội + DIMACS FLA, CH `< 15 min`, `< 5 ms`, `≥ 100×`):**
  - **DIMACS 9th FLA `distance` (`1.070.376` nodes / `2.712.798` edges, C++20):** **ĐẠT CẢ 3 NGƯỠNG** — CH preprocess `140.12 s` (`2.34 phút`), CH median `1.1269 ms` (`p95=2.3586 ms`), speedup **`115.66×`**, `3.000/3.000` **`0` mismatch** (`n2-dimacs9-fla-summary.json`).
  - **DIMACS 9th FLA `travel-time` (C++20, `i5-13420H`):** **ĐẠT CẢ 3 NGƯỠNG** — CH preprocess `56.35 s` (`0.94 phút`), CH median `0.3446 ms` (`p95=1.0007 ms`), speedup **`326.28×`**, `3.000/3.000` **`0` mismatch** (`n2-dimacs9-fla-travel-time-meta.json`).
  - **OSM Hà Nội city-wide (`1.065.435` nodes / `2.256.523` edges, C++20, `i5-13420H`):** **ĐẠT CẢ 3 NGƯỠNG** — CH preprocess `66.11 s` (`1.10 phút`), CH median `0.7245 ms` (`p95=2.6263 ms`), speedup **`161.01×`** (`long=227.25×`, `medium=89.65×`, `short=23.25×`, `unreachable=564.37×`), `3.000/3.000` **`0` mismatch** (`n2-osm-hanoi-distance-meta.json`).
- **`N3` (OSRM so sánh trên cùng OSM snapshot):** `[CHỜ MÔI TRƯỜNG OSRM / SỐ LIỆU RAW]`
- **`N4` (≥ `10^3` GTFS queries CSA vs time-expanded):** **ĐÃ ĐẠT (`1.000/1.000`)** trên World Bank Hanoi GTFS 2018 AM (`7.670` stops, `97.093` connections, `found=500`, `unreachable=500`, **`reach_mismatch=0`**, **`oracle_mismatch=0`** vs time-expanded Dijkstra): `median=459.41 ms`, `IQR=27.99 ms`, `p90=496.45 ms`, `p95=1180.15 ms`, `load=1567.32 ms` — [`n4-gtfs-am-summary.json`](../../benchmarks/results/raw/n4-gtfs-am-summary.json).
- **`R8` (median/IQR, profiler, before/after optimization):** **ĐÃ CHẠY** — tái sử dụng `ALTIndex` (`4829.304 → 222.737 ms`, **`21.68×`**) + tối ưu hot-path `_dijkstra_raw` (`1227.393 → 999.495 ms`, **`1.23×`**, `1.265.262 → 844.145` calls); **Lean 4 `M6`** chạy lại `LEAN_EXIT=0` (`Lean 4.37.1`, không `sorry`).

## 7. Hạn chế & hướng phát triển
- Toàn bộ `5.394` dòng `access` Hòa Lạc vẫn `unknown` (fail-closed) chờ khảo sát E2/VNU.
- Chưa có traffic realtime (`F5` là mô hình tốc độ tĩnh FIFO); GTFS là dữ liệu lịch sử 2018.
- UI chưa nối vẽ polygon `avoid_area` (`F3`), overlay `search_trace` (`F4`) và lớp `osm-hoa-lac-enrichment.geojson`.
- Chưa chạy quét CVE (`pip-audit`/`npm audit`) và load test đồng thời.

## 8. Kết luận
`[HOÀN THIỆN SAU KHI CÓ KẾT QUẢ MỤC 6]`
