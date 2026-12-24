# Báo cáo kiểm thử E2E — Phase 7 (`7.2`)

- **Ngày chạy:** 24/12/2026
- **Nhánh:** `phase-7` (sau PR #45 `f0a9e48`)
- **Snapshot:** `hoa-lac@osm-hoa-lac-2026-12-13` (package), `pois-catalogue.json` (`87` POI), `tests/fixtures/graph/gtfs` + `hanoi_gtfs_am` (97.093 connections).

## 1. Kết quả kiểm thử tự động (`tests/e2e/test_system_integration.py`)
- `test_real_hoa_lac_modes_fail_closed_and_87_pois`: **PASS** — cả 3 mode × 2 objective trên package Hòa Lạc thật trả `200`, `no_allowed_edges` / `EVIDENCE_UNVERIFIED`, `routes=[]`, `search_trace=null`; phân trang `/pois/search` đủ **87/87** POI.
- `test_synthetic_f3_f4_f5_f6_end_to_end`: **PASS** — `yen` (`k=2`, thứ tự chi phí + `search_trace` có `lon/lat`), `time_dependent` (`fastest`), và `avoid_area` (`F3`, loại cạnh qua `B`, định tuyến vòng qua `C`).
- `test_gtfs_fixture_loaded_into_api_transit`: **PASS** — `load_transit_network` nạp fixture GTFS đã chuẩn hóa và `/transit` trả `found=true`, `status="ok"`.
- `test_resilience_missing_graph_and_bad_gtfs_dir`: **PASS** — thiếu graph → `/ready` `false`, `/metadata` & `/route` trả `503`; `HOLAROUTE_GTFS_DIR` lỗi → degrade về `no_service` (không crash app).

## 2. Lỗi tích hợp thật phát hiện và đã sửa trong Phase 7
1. **`engine/routing/transit.py` (`F7`):** `_extract_connections` đọc `c.from_stop`/`c.to_stop`, trong khi `engine.graph.transit.model.TransitConnection` dùng `from_stop_id`/`to_stop_id` → đã sửa tương thích cả hai; kiểm chứng trên **World Bank Hanoi GTFS AM (97.093 connections)** trả `FOUND: True`, 2 chặng (`01_1_S1 -> 01_1_S2 -> 01_1_S3`), `592.56 ms`.
2. **`engine/routing/algorithms.py` (`F3`):** `api/main.py` đã truyền `opts["avoid_area"]`, nhưng engine chưa lọc → đã bổ sung ray-casting filter thuần stdlib (giữ nguyên graph gốc, thêm cảnh báo `f3_avoid_area: excluded N edges`).
3. **`api/main.py` (`F7`):** thêm biến môi trường `HOLAROUTE_GTFS_DIR` (hỗ trợ cả feed raw lẫn feed đã chuẩn hóa).

## 3. Kiểm chứng trình duyệt thật (`http://127.0.0.1:5173/`)
- OpenFreeMap `bright` + ranh giới `RG 1000 ha` + **87/87 POI**, 0 console error, 0 lỗi worker MapLibre v6.
- `/route` hiển thị đúng `no_allowed_edges` / `EVIDENCE_UNVERIFIED`; `/transit` hiển thị `no_service` khi chưa đặt `HOLAROUTE_GTFS_DIR`.

## 4. Hạn chế còn mở
- Chưa có E2E UI vẽ polygon `avoid_area` (`F3`) và overlay `search_trace` (`F4`) trên bản đồ.
- Chưa nạp `graph.coords` vào `graph_from_package` (mới kiểm chứng `search_trace` có tọa độ trên graph synthetic).
