# Báo cáo kiểm thử toàn hệ thống — Phase 7 (`7.4`)

- **Ngày chạy:** 24/12/2026
- **Lệnh kiểm chứng:**
  - `.\.venv\Scripts\pytest.exe tests/e2e tests/api tests/routing tests/test_phase3_transit.py tests/test_export_map_layers.py --cov=api --cov=engine/routing --cov-branch --cov-report=term-missing -q`

## 1. Kết quả tổng hợp
- **Test pass:** **46/46 passed** (0 failed).
- **Tổng branch coverage (`api/` + `engine/routing/`):** **91%** (đạt ngưỡng `R3` ≥ 85%):
  - `api/main.py`: `93%`
  - `api/schemas.py`: `98%`
  - `api/snapping.py`: `87%`
  - `engine/routing/algorithms.py`: `91%`
  - `engine/routing/types.py`: `92%`
  - `engine/routing/transit.py`: `83%`

## 2. Resilience đã kiểm chứng
- Graph directory thiếu/lỗi → `/ready` trả `ready=false`, `/metadata` & `/route` trả HTTP `503` (client `web/src/api.ts` đã ném lỗi thay vì ép kiểu sai).
- `HOLAROUTE_GTFS_DIR` thiếu bảng bắt buộc → API log cảnh báo và degrade về `no_service` (không crash startup).
- Request đang chạy giữ nguyên một graph snapshot trong `app.state.runtime` suốt lifespan.

## 3. Hạn chế môi trường / chưa chạy
- 4 file test GIS cũ phụ thuộc `networkx`/`geopandas` chưa nằm trong `.venv` hiện tại.
- Chưa chạy benchmark tải đồng thời (`locust`/`k6`), chưa chạy mutation testing (`mutmut`) và chưa chạy lại Lean 4 (`M6`) ở Phase 7 (dự kiến hoàn tất ở Phase 8).
