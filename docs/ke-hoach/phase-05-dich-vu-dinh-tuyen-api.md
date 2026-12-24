# Phase 5 — Xây dựng dịch vụ định tuyến API

> **Trạng thái:** Hoàn thành có điều kiện (`Go có điều kiện` sang Phase 6 — xem mục 4)  
> **Phạm vi:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày cập nhật:** 24/12/2026

## 1. Mục tiêu và kết quả cần đạt

Đóng gói engine thành API ổn định, có lỗi chuẩn hóa, snap điểm an toàn và vòng đời graph rõ.

## 2. Điều kiện đầu vào và phụ thuộc

Engine Phase 4 đã nghiệm thu có điều kiện (`0c15dc7`); có `engine/routing/`, hợp đồng [`algorithm-contract.md`](../architecture/algorithm-contract.md) và [`engine-api-contract.md`](../architecture/engine-api-contract.md). Lưu ý đầu vào: profile Hòa Lạc hiện có `0` cạnh `allowed` (`no_allowed_edges`, `EVIDENCE_UNVERIFIED`) cho tới khi có bằng chứng E2/VNU; API phải giữ fail-closed và không trả route giả.

Không được coi kế hoạch của phase trước là đầu ra đã nghiệm thu. Nếu đầu vào thiếu, chuyển task sang **Chờ đầu vào** hoặc **Cần xác minh** và ghi rõ phần việc bị ảnh hưởng.

## 3. Kế hoạch thao tác theo gói việc

### 5.1 — Khóa hợp đồng API

Request và response phải tách mode khỏi objective; mode bao gồm foot, motorcycle, motorcar. Contract chuẩn bị departure_time, avoid_area, alternatives và transit query theo các mục bắt buộc F3/F5/F6/F7.

**Mục đích:** Ổn định giao tiếp giữa engine và frontend.

**Các bước thực hiện**
1. Định nghĩa endpoint metadata, POI search, route, health và readiness.
2. Request route gồm origin/destination, mode, objective và options; thống nhất thứ tự tọa độ và CRS.
3. Response gồm request_id, status, geometry, distance_m, estimated_duration_s, steps, warnings, graph_version, algorithm và assumptions.
4. Chuẩn hóa invalid_coordinate, outside_coverage, unsupported_mode, no_route, snap_failed, graph_unavailable và invalid_objective.
5. Định nghĩa required/optional fields, enum, body limit, timeout và hành vi input không hợp lệ.
6. Lưu request/response fixture và duy trì OpenAPI đồng bộ implementation.
7. Chốt versioning và cách thay đổi tương thích.

**Đầu ra bắt buộc**
- `docs/architecture/api-contract.md`
- OpenAPI schema
- API fixtures

**Tiêu chí đạt**
- [ ] Mọi field có đơn vị/ý nghĩa.
- [ ] Mọi lỗi có mã.
- [ ] Không phơi cấu trúc nội bộ engine.
- [ ] Frontend mock được.

### 5.2 — Metadata và POI search

**Mục đích:** Cung cấp điểm đến truy nguồn được.

**Các bước thực hiện**
1. Metadata trả snapshot ID, ngày dữ liệu, coverage, mode khả dụng và giới hạn.
2. POI search hỗ trợ từ khóa, loại, limit và phân trang.
3. Chuẩn hóa dấu tiếng Việt cho tìm kiếm nhưng giữ tên gốc để hiển thị.
4. Trả ID ổn định, tên, tọa độ, loại, nguồn và evidence status.
5. Xử lý POI trùng tên bằng loại/vị trí; không tự chọn kết quả đầu.
6. Giới hạn query length và số kết quả; kiểm thử tên có dấu/không dấu và không có kết quả.

**Đầu ra bắt buộc**
- `/metadata`
- `/pois/search`
- `tests/api/test_poi_search.*`

**Tiêu chí đạt**
- [ ] POI truy nguồn được.
- [ ] Không trả POI ngoài coverage như hỗ trợ.
- [ ] Tìm kiếm có giới hạn.
- [ ] Trùng tên không chọn mơ hồ.

### 5.3 — Snap điểm vào graph

**Mục đích:** Không snap xuyên rào chắn hoặc sai tầng.

**Các bước thực hiện**
1. Chọn ứng viên không gian nhưng lọc theo mode, access và evidence trước khi tìm gần nhất.
2. Xét barrier, building, water, bridge/tunnel/layer và các access point.
3. Nếu snap giữa edge, dùng virtual node/temporary split hoặc cách đã được kiểm thử; không sửa graph gốc.
4. Đặt max snap distance có cấu hình; vượt ngưỡng trả snap_failed.
5. Không snap vào edge unknown khi policy không cho phép.
6. Response có raw coordinate, snapped coordinate, snap distance, edge/node và warning.
7. Test điểm trong tòa nhà, sát đường song song, bên kia rào, trên cầu và ngoài vùng.

**Đầu ra bắt buộc**
- Snap service
- `tests/api/test_snapping.*`
- Quy tắc snap

**Tiêu chí đạt**
- [ ] Không xuyên barrier/tầng.
- [ ] Mode filter trước candidate selection.
- [ ] Snap distance trả về.
- [ ] Không có candidate thì báo lỗi.

### 5.4 — Adapter engine và vòng đời graph

**Mục đích:** Đảm bảo graph nạp nhất quán và API vận hành ổn định.

**Các bước thực hiện**
1. Tạo adapter đổi API request sang engine input và engine output sang response.
2. Nạp graph theo manifest/version khi startup hoặc lazy-load một lần; chỉ readiness khi checksum hợp lệ.
3. Không đọc graph nặng ở mỗi request; cache theo version nếu cần.
4. Cập nhật graph theo kiểu load mới → validate → đổi tham chiếu nguyên tử.
5. Request đang chạy phải dùng một graph version nhất quán.
6. Áp timeout/concurrency limit; log request ID, mode, objective, graph version, algorithm, status và timing.
7. Không log secret; tách liveness khỏi readiness.

**Đầu ra bắt buộc**
- Routing service
- Runtime config
- `docs/operations/api-runtime.md`

**Tiêu chí đạt**
- [ ] Không nạp graph từng request.
- [ ] Response ghi graph version.
- [ ] Không nhận route khi chưa ready.
- [ ] Log đủ truy vết, không lộ bí mật.

### 5.5 — Kiểm thử API

**Mục đích:** Chặn input sai và lỗi khiến route bị trình bày sai.

**Các bước thực hiện**
1. Test mọi mode/objective hỗ trợ, no-route, outside coverage, snap failed và source=target.
2. Test JSON sai, enum lạ, NaN/Infinity, lat/lon đảo, body quá lớn và coordinate bất thường.
3. Test timeout, concurrency, cancel và graph reload.
4. Đo API latency tách snap, engine và serialization.
5. Rà CORS, rate limit nếu cần, dependency và exception handling.
6. Không trả stack trace/secret cho client; test không phụ thuộc OSM online.
7. Xuất report test và danh sách giới hạn.

**Đầu ra bắt buộc**
- `tests/api/`
- `docs/reports/api-test-report.md`
- OpenAPI examples

**Tiêu chí đạt**
- [ ] Success và error đều có test.
- [ ] No-route không bị thay bằng route giả.
- [ ] Input xấu bị từ chối sớm.
- [ ] Không lộ thông tin nội bộ.

### 5.6 — Hợp đồng API cho F3, F5, F6 và F7

**Các bước**
1. Request road routing nhận mode foot/motorcycle/motorcar; objective shortest/fastest độc lập với mode.
2. Nhận departure time/profile version cho F5; response thể hiện estimated duration và nguồn/giả định speed profile.
3. Nhận avoid-area polygon cho F3; validate CRS/geometry và loại bỏ cạnh/giao cắt thuộc vùng tránh theo quy tắc đã định nghĩa.
4. Nhận k và tiêu chí near-duplicate cho F6; trả danh sách route có rank, total distance/time và metadata so sánh.
5. Transit API nhận origin/destination/departure time và trả walk/bus legs, stop IDs, departure/arrival, waiting và transfers theo GTFS.
6. Metadata/error response phải nói rõ mode coverage, unsupported/unknown access, no route, no service và stale/invalid feed.

**Tiêu chí đạt**
- [ ] Contract cover đủ ba road modes.
- [ ] F5 departure time, F6 alternatives và F7 itinerary có schema/API riêng rõ ràng.
- [ ] Không trả kết quả giả lập như dữ liệu thực tế; estimated flag và provenance luôn hiện diện.

## 4. Cổng nghiệm thu phase

**Quyết định: `Go có điều kiện` sang Phase 6 (24/12/2026).**

- [x] `5.1`–`5.6`: hoàn tất `api/` (`main.py`, `schemas.py`, `snapping.py`), `data/derived/pois-catalogue.json` (87 POI thật từ `vnu-green-smart-campus-map.kml`), `docs/architecture/api-contract.md`, `docs/operations/api-runtime.md`, `docs/reports/api-test-report.md` và `tests/api/{test_api,test_snapping}.py`.
- [x] Kiểm chứng: `mypy scripts engine api` (0 lỗi / 42 file), `pytest tests/api --cov=api --cov-branch` (8 passed, **93% branch coverage**).
- [x] Điều kiện / giới hạn còn mở:
  1. Graph sản phẩm Hòa Lạc vẫn có `0` cạnh `allowed` (`5.394` dòng `unknown` fail-closed) chờ bằng chứng E2/VNU; `/route` trả `no_allowed_edges` trung thực.
  2. Chưa nạp GTFS 2018 vào runtime mặc định (trả `no_service`).
  3. CORS / kiểm thử tải concurrency sẽ rà khi tích hợp `web/` ở Phase 6–7.
- [x] File phase và kế hoạch tổng thể đã cập nhật; quyết định **Go có điều kiện** sang Phase 6.
