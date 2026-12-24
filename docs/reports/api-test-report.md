# Báo cáo kiểm thử API (Phase 5)

- **Nhánh:** `phase-5-thanh-api` (PR #42 → `phase-5`)
- **Ngày chạy:** 24/12/2026
- **Lệnh kiểm tra:**
  - `.\.venv\Scripts\mypy.exe scripts engine api` → **`Success: no issues found in 42 source files`**
  - `.\.venv\Scripts\pytest.exe tests/api --cov=api --cov-branch --cov-report=term-missing -q` → **8 passed, 93% branch coverage** (`api/main.py`: 94%, `api/schemas.py`: 98%, `api/snapping.py`: 87%, `api/__init__.py`: 100%).

## 1. Các kịch bản đã kiểm thử (`tests/api/test_api.py`, `tests/api/test_snapping.py`)
- `/health`, `/ready` (`200` khi nạp package thật `data/processed/graphs`, `503` khi thiếu thư mục graph) và `/metadata`.
- `/route` trên package Hòa Lạc thật: trả fail-closed `status="no_allowed_edges"`, `reason="EVIDENCE_UNVERIFIED"`, `routes=[]`.
- `/route` trên graph synthetic: tách `shortest` (`length_m`) vs `fastest` (`time_s`), `snap_failed` khi ngoài `max_snap_m`, từ chối tọa độ ngoài WGS84 (`422`), đo tách `snap_ms`/`engine_ms`/`total_ms`.
- `api/snapping.py` (`5.3`): chiếu điểm vào cạnh ảo không sửa graph gốc, lọc `access_state=="allowed"`, lọc `allowed_layer`, né `blocked_nodes` (barrier), từ chối cạnh `unknown` và graph rỗng.
- `/pois/search`: nạp mặc định **87 POI thật** từ `data/derived/pois-catalogue.json` (trích từ `vnu-green-smart-campus-map.kml`), tìm tiếng Việt có/không dấu, lọc `category`, phân trang `limit`/`offset`, chặn `limit > 50` (`422`).
- `/transit`: trả `status="no_service"` khi chưa nạp GTFS; trả hành trình đúng khi có `connections`.

## 2. Giới hạn còn mở
- Chưa có dữ liệu `access` xác minh E2/VNU nên `/route` trên Hòa Lạc thật trả `no_allowed_edges` (fail-closed đúng thiết kế).
- Chưa nối GTFS World Bank Hà Nội 2018 vào runtime mặc định (zip nằm ngoài Git trong `data/raw/gtfs`).
- Chưa kiểm thử tải/concurrency và CORS (rà khi ghép `web/` ở Phase 6–7).
