# Báo cáo kiểm thử API (Phase 5)

- **Nhánh:** `phase-5-thanh-api` (chưa commit/push)
- **Ngày chạy:** 21/12/2026
- **Lệnh kiểm tra:**
  - `.\.venv\Scripts\mypy.exe scripts engine api` → **`Success: no issues found in 41 source files`**
  - `.\.venv\Scripts\pytest.exe tests/api --cov=api --cov-branch --cov-report=term-missing -q` → **5 passed, 95% branch coverage** (`api/main.py`: 93%, `api/schemas.py`: 98%, `api/__init__.py`: 100%).

## 1. Các kịch bản đã kiểm thử (`tests/api/test_api.py`)
- `/health`, `/ready` (`200` khi nạp package thật `data/processed/graphs`, `503` khi thiếu thư mục graph) và `/metadata`.
- `/route` trên package Hòa Lạc thật: trả fail-closed `status="no_allowed_edges"`, `reason="EVIDENCE_UNVERIFIED"`, `routes=[]`.
- `/route` trên graph synthetic: tách `shortest` (`length_m`) vs `fastest` (`time_s`), `snap_failed` khi ngoài `max_snap_m`, từ chối tọa độ ngoài WGS84 (`422`), đo tách `snap_ms`/`engine_ms`/`total_ms`.
- `/pois/search`: tìm tiếng Việt có/không dấu, lọc `category`, phân trang `limit`/`offset`, chặn `limit > 50` (`422`).
- `/transit`: trả `status="no_service"` khi chưa nạp GTFS; trả hành trình đúng khi có `connections`.

## 2. Giới hạn còn mở
- Chưa nối danh mục POI thật từ Thịnh (`pois` mặc định rỗng khi khởi động `api.main:app`).
- Chưa nối module snap nâng cao từ Trí (xét barrier/tầng/building — gói `5.3`); hiện `_snap_to_nearest_node` mới snap tới node hợp lệ gần nhất trong `max_snap_m`.
- Chưa kiểm thử tải/concurrency và CORS (sẽ rà khi ghép `web/` ở Phase 6–7).
