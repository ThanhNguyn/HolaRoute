# CRS, geometry và định dạng dữ liệu Phase 2

> **Trạng thái:** Chốt cho Phase 2 (2.1, 2.5). Chưa thay thế việc nghiệm thu dữ liệu Phase 1.
> **Phạm vi:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc; OSM Hà Nội city-wide là dataset F1/N2 riêng.
> **Schema máy đọc:** [`docs/architecture/schemas/gis.schema.json`](schemas/gis.schema.json)
> **Fixture schema:** [`tests/fixtures/gis/schema-cases.json`](../../tests/fixtures/gis/schema-cases.json)

## 1. CRS và đơn vị

| Vai trò | CRS | Đơn vị | Ghi chú |
|---|---|---|---|
| Nguồn, lưu trữ GeoJSON | `EPSG:4326` (WGS84) | độ `(lon, lat)` | Giữ nguyên toạ độ nguồn; không thay bằng toạ độ đã chiếu |
| Phân tích hình học | `EPSG:32648` (UTM zone 48N) | mét, mét vuông | Dùng cho đo dài/diện tích, buffer, overlay, topology |
| Thời gian | UTC, ISO 8601 | giây | `timestamp` theo từng đối tượng; không thay bằng thời điểm chạy pipeline |
| Thời gian GTFS | giờ địa phương của feed | `HH:MM:SS`, có thể `>24:00:00` | Cộng thêm `arrival_sec`/`departure_sec` để tránh nhập nhằng |

- Không trộn toạ độ WGS84 với toạ độ UTM trong cùng một trường. Mọi artifact phải khai báo `geometry_crs` hoặc metadata `crs`.
- Chiều dài/diện tích chỉ công bố sau khi chiếu sang `EPSG:32648`; nếu dùng số đo geodesic phải ghi rõ phương pháp. Hai loại số đo không được so trực tiếp như cùng một hệ.
- Toạ độ phải hữu hạn; `lon ∈ [-180, 180]`, `lat ∈ [-90, 90]`. Không dùng toạ độ `0,0` để lấp dữ liệu thiếu.

## 2. Schema raw và normalized

Hai loại record tách biệt trong cùng schema JSON:

- `rawFeature`: `source_type`, `source_id`, `geometry`, `raw_tags`, `snapshot_id`, `timestamp`, `evidence_status`; relation có thêm `members`.
- `normalizedFeature`: thêm `feature_id`, `source_geometry`, `transform_steps`, `geometry_repaired`, `repair_method`, `geometry_crs`, `inside_core`, `inside_buffer`, `review_status`, `access`.

Quy tắc bắt buộc:

1. `source_id` là chuỗi có tiền tố nguồn, ví dụ `osm:way/923220611`, `osm:relation/123`, `vnu:...`; **không** đổi OSM ID sang số thực hay dùng số thứ tự dòng làm ID.
2. `feature_id` là khoá ổn định của feature normalized. Với đoạn đường tách từ một way, dùng dạng `osm:way/<id>#seg/<n>` hoặc `<source_id>#repair`; không dùng index tạm.
3. `raw_tags` giữ nguyên cặp key/value nguồn. Không ghi đè bằng giá trị đã chuẩn hoá; trường truy vấn được chuẩn hoá phải nằm ngoài `raw_tags`.
4. `source_geometry` giữ hình học gốc khi cắt/sửa. `transform_steps` liệt kê thao tác theo thứ tự; `geometry_repaired=true` chỉ khi `geometry` khác `source_geometry`; `repair_method` ghi phương pháp hoặc `null`.
5. Không xoá feature lỗi âm thầm: record không đạt schema hoặc hình học không sửa được phải vào `review_status=quarantined` và báo cáo riêng. Quarantine không phải dữ liệu sạch.
6. `evidence_status` dùng một trong `osm_only`, `vnu_current_map`, `independently_verified_online`, `planned_2019`, `unknown`. Đây là mức bằng chứng nguồn, không phải quyền lưu thông.
7. `review_status` dùng `pending`, `verified`, `quarantined`.
8. `access` tách theo ba mode và hai chiều: `foot`, `motorcycle`, `motorcar`, mỗi mode có `forward`/`backward` thuộc `allowed`, `prohibited`, `conditional`, `unknown`. Thiếu hoặc mâu thuẫn bằng chứng thì giữ `unknown`; **không** suy `unknown` thành `allowed`.
9. Đường `planned_2019`, `highway=construction`, `highway=proposed` không được đưa vào đồ thị hiện trạng. `inside_core`/`inside_buffer` chỉ mô tả vị trí, không thay đổi access.
10. Geometry hợp lệ về schema phải có toạ độ hữu hạn, LineString có ít nhất 2 vị trí phân biệt, không lặp đỉnh liên tiếp; Polygon phải đóng vòng, có ít nhất 3 đỉnh phân biệt, diện tích khác 0 và không tự cắt. Các lỗi này bị từ chối hoặc phải qua quy trình repair có log.

### Fixture schema

`tests/fixtures/gis/schema-cases.json` chứa các case hợp lệ/không hợp lệ cho: đường cắt boundary, relation có tag phức tạp, cầu/tunnel khác tầng, geometry được repair còn giữ bản gốc, LineString rỗng, ring không đóng, ring tự cắt, thiếu `raw_tags`, source ID dạng số thực, access ngoài enum và field lạ ngoài `raw_tags`. Test dùng schema này làm nguồn duy nhất.

## 3. Compact directed adjacency (F1)

Module: `engine/formats/adjacency.py`.

- Định dạng nhị phân little-endian, magic `HRAG`, version `1`. Header chứa `node_count`, `edge_count`, độ dài metadata JSON.
- Metadata bắt buộc: `dataset_id`, `snapshot_id`, `schema_version`, `crs`. Manifest của artifact phải ghi thêm SHA-256, counts và đường dẫn nguồn.
- CSR offsets `(node_count + 1) × uint64`; mỗi cạnh có target index `uint32`, OSM way ID `uint64`, hướng `int8` (`+1` cùng chiều node của way, `-1` ngược chiều) và segment index `uint32`.
- Node ID là OSM node ID `uint64`; edge ID là index của cạnh trong mảng đã sắp xếp. Thứ tự ghi xác định theo `(source, target, way_id, direction, segment)`, nên chạy lại cùng input cho cùng bytes.
- Không nhúng toàn bộ raw tags/access vào file nhị phân. Phase 3 join ngược về bảng normalized theo `way_id` để dựng ba profile độc lập; nhờ vậy `unknown` không bị biến thành `allowed` trong file graph.
- `edges_from_way` chỉ dùng tag `oneway` tường minh. Oneway ngầm theo `highway` (ví dụ motorway) thuộc Phase 3, không được tự suy trong bước đóng gói F1.

## 4. GTFS normalized

Module: `engine/formats/gtfs.py`; nhận zip hoặc thư mục `.txt`, xuất thư mục CSV UTF-8/LF.

- Bảng bắt buộc: `stops`, `routes`, `trips`, `stop_times`, `calendar`. Các bảng khác trong feed (`agency`, `calendar_dates`, ...) được giữ nếu có.
- Giữ toàn bộ cột nguồn; cột đã biết được kiểm tra/chuẩn hoá. `stop_times` thêm `arrival_sec`/`departure_sec` (giây, có thể > 86 400) nhưng vẫn giữ `arrival_time`/`departure_time` gốc.
- Kiểm tra khoá chính, tham chiếu `trips.route_id`, `trips.service_id`, `stop_times.trip_id`, `stop_times.stop_id`, thứ tự `stop_sequence`, thời gian không giảm trong trip và `departure >= arrival`.
- Không tuyên bố feed World Bank 2018 là lịch hiện hành; đây là input lịch sử F7/N4.

## 5. DIMACS weighted

Module: `engine/formats/dimacs.py`.

- `parse_gr` đọc `.gr`/`.gr.gz`: header `p sp <nodes> <arcs>`, cạnh `a <u> <v> <weight>`, node 1-based; giữ trọng số nguyên, không chuyển thành unweighted.
- `parse_co` đọc `.co`/`.co.gz`: header `p ... <nodes>`, dòng `v <node> <x> <y>`; từ chối file thiếu/trùng toạ độ.
- Đơn vị trọng số (distance/travel-time) phải lấy từ manifest nguồn, không suy từ tên file.

## 6. Giới hạn hiện tại

- OSM Hà Nội city-wide và DIMACS weighted vẫn `Blocked` trong manifest Phase 1; chưa có artifact thật để đóng gói graph city-wide/DIMACS.
- Dữ liệu GTFS thô nằm ngoài Git. Module đã kiểm thử trên cả ba feed World Bank AM/MD/PM (100.117/224.166/110.323 `stop_times`) nhưng dataset normalized không commit vào Git theo quy định dữ liệu lớn.
- Các module chỉ đóng gói/kiểm tra định dạng; việc cắt boundary, repair hình học và dựng normalized features thuộc 2.2–2.4.
