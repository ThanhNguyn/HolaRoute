# Báo cáo kiểm tra giao diện — HolaRoute (Phase 6)

- **Nhánh:** `phase-6-thanh-web`
- **Ngày kiểm tra:** 24/12/2026
- **Build:** `cd web && npm run build` (`tsc --noEmit && vite build`) pass 0 lỗi TypeScript.
- **API check:** `mypy scripts engine api` (0 lỗi / 42 file), `pytest tests/api` (8 passed).

## 1. Kiểm chứng trên trình duyệt thật (`http://127.0.0.1:5173`)
- **Desktop (`1280×800`):** hiển thị tile OpenStreetMap kèm attribution `© OpenStreetMap contributors`, ranh giới `hoa-lac-study-area.geojson` (`RG 1000 ha`), POI KML VNU, metadata `osm-hoa-lac-2026-12-13 · 87 POI`; **0 console error**.
- **Tìm POI tiếng Việt & chọn điểm:** gõ `cong so 3` / `cong so 4` ra đúng `Cổng số 3` / `Cổng số 4`, gắn marker xanh/đỏ trên bản đồ.
- **Trạng thái fail-closed (`Đi bộ`):** bấm **Tìm đường** trả `status="no_allowed_edges"`, mã `EVIDENCE_UNVERIFIED`, **không vẽ đường thẳng giả** trên bản đồ.
- **Trạng thái `Xe buýt`:** trả `status="no_service"` (`GTFS World Bank Hà Nội 2018 chưa được nạp vào runtime.`).
- **Mobile (`390×844`):** panel thu gọn thành bottom sheet có nút thu/mở, bản đồ hiển thị phía trên, không tràn ngang.

## 2. Đã sửa sau kiểm tra
- Nạp đủ trang 2 của `/pois/search` (`offset=50`) để bản đồ và legend hiển thị đủ **87/87 POI** thay vì dừng ở 50.

## 3. Giới hạn còn mở
- Chưa có dữ liệu `access` xác minh E2/VNU nên chưa chụp được ảnh tuyến `ok` thật từ API Hòa Lạc.
- Chưa có công cụ vẽ polygon `avoid_area` (`F3`) trực tiếp trên bản đồ và trực quan hóa `expanded`/`settled` (`F4`).
- Đang dùng public raster tile OpenStreetMap cho dev; cần chuyển sang PMTiles/self-host nếu triển khai production.
