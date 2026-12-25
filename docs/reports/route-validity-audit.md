# Audit tính hợp lệ tuyến đường — Phase 7 (`7.3`)

- **Ngày audit:** 24/12/2026
- **Nguồn đối chiếu:** `data/derived/roads-inventory.csv` (899 way core), `data/derived/access-decisions.csv` (5.394 dòng), `data/derived/map-layers/{roads,barriers}.geojson`, `data/boundary/hoa-lac-study-area.geojson`.

## 1. Kết quả audit trên dữ liệu Hòa Lạc thật
- **Không có cạnh cấm hay đường quy hoạch bị định tuyến sai:** toàn bộ `5.394` dòng `access-decisions.csv` giữ `decision=unknown` (fail-closed) → `0` cạnh `allowed` cho cả 3 mode.
- **Đường `construction` / `proposed`:** trong 899 way core có `11` way `construction` và `5` way `proposed`; trong 24 way buffer-only có `3` way `construction` (gắn `no_decision`). Không đưa vào đồ thị hiện trạng.
- **Thẻ quyền lưu thông OSM (`roads-inventory.csv`):** `access=` trống 899/899; `motorcycle=` trống 899/899; `motorcar=` có 4 `destination` và 1 `no`; `foot=` có 15 `designated`. Thiếu bằng chứng thực địa nên chưa suy ra `allowed`.
- **Barrier (`barriers-inventory.csv`):** 1.704 bản ghi (`1.684` way centroid + `20` node), `100%` `access_status=unknown` và `osm_tag_spatial_link_unverified`.

## 2. Phân loại vấn đề & bước tiếp theo
- **Dữ liệu nguồn (cần Thịnh/E2):** thu thập bằng chứng quyền đi thực địa (hoặc quyết định dùng bảng OSM default Việt Nam do cả nhóm duyệt) và đồng bộ snapshot graph (`osm-hoa-lac-2026-12-13` vs `hoa-lac-valid.geojson` `2026-12-14`).
- **Tích hợp lõi:** đã kiểm thử `avoid_area` (`F3`) trên graph synthetic qua API (`tests/e2e/test_system_integration.py`).
- **Giới hạn công khai:** audit này là **audit tĩnh dữ liệu**, không phải khảo sát thực địa.
