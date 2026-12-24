# Luồng người dùng & bố cục — HolaRoute (Phase 6.1)

## 1. Mục tiêu màn hình (`Operate` mode)
- **Map-first:** bản đồ khu đô thị ĐHQGHN Hòa Lạc (`RG 1000 ha`) chiếm toàn bộ viewport; panel tìm đường nằm bên trái (desktop `360px`) hoặc bottom sheet có thể thu gọn (mobile `≤768px`).
- **Tách độc lập:** `mode` (`Đi bộ`, `Xe máy`, `Ô tô`, `Xe buýt`) tách hoàn toàn khỏi `objective` (`Ngắn nhất`, `Nhanh nhất (ước tính)`).

## 2. Luồng thao tác chính
1. Mở app → tự gọi `GET /metadata` và `GET /pois/search?limit=50` (hiển thị 87 POI thật từ KML VNU + ranh giới `hoa-lac-study-area.geojson`).
2. Chọn điểm đi / điểm đến bằng: (a) gõ tìm POI tiếng Việt có/không dấu, (b) click marker POI trên bản đồ, hoặc (c) bấm nút chọn tọa độ trên bản đồ. Hỗ trợ xóa và đổi chiều.
3. Mở rộng tùy chọn khi cần `departure_time` (`F5`/`F7`) hoặc `k` tuyến thay thế (`F6`, `1–5`).
4. Bấm **Tìm đường** → hủy request cũ bằng `AbortController` nếu người dùng đổi truy vấn → gọi `POST /route` hoặc `POST /transit`.

## 3. Các trạng thái bắt buộc
- `idle` / thiếu điểm: nút **Tìm đường** ở trạng thái `disabled`.
- `loading`: khung skeleton và nhãn `Đang tính tuyến...`.
- `no_allowed_edges` (`EVIDENCE_UNVERIFIED`): banner vàng cảnh báo rõ dữ liệu Hòa Lạc đang giữ `unknown` (fail-closed), **không vẽ đường thẳng giả**.
- `no_service` (tab `Xe buýt`): banner xanh thông báo GTFS 2018 chưa nạp.
- `snap_failed` / `no_route` / lỗi mạng: banner rõ mã lỗi và nút **Thử lại**.
- `ok`: vẽ GeoJSON `LineString` từ API (`#0f6b4b` tuyến chính, `#64748b` tuyến thay thế), hiện khoảng cách (`tabular-nums`), thời gian ước tính và danh sách `warnings`.
