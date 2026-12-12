# Phase 5 — Xây dựng dịch vụ định tuyến API

> **Trạng thái:** Chưa bắt đầu  
> **Phạm vi:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày cập nhật:** 11/12/2026

## 1. Mục tiêu và kết quả cần đạt

Đóng gói engine thành API ổn định, có lỗi chuẩn hóa, snap điểm an toàn và vòng đời graph rõ.

## 2. Điều kiện đầu vào và phụ thuộc

Engine Phase 4 có interface ổn định; graph version và POI catalogue đã chốt.

Không được coi kế hoạch của phase trước là đầu ra đã nghiệm thu. Nếu đầu vào thiếu, chuyển task sang **Chờ đầu vào** hoặc **Cần xác minh** và ghi rõ phần việc bị ảnh hưởng.

## 3. Phạm vi và quyết định không được tự ý thay đổi

- Phạm vi địa lý vẫn là toàn khu đô thị ĐHQGHN tại Hòa Lạc.
- Bản đồ hiện trạng VNU và bản vẽ quy hoạch 2019 có vai trò khác nhau; quy hoạch không chứng minh đường đã tồn tại.
- Dữ liệu OSM phải giữ raw tags và source IDs.
- Dữ liệu access mơ hồ là `unknown`, không tự biến thành cho phép.
- Phải triển khai và kiểm thử cả ba mode ô tô, xe máy, đi bộ trong cùng bản đầu; chỉ đưa từng cạnh vào route khi access có evidence, unknown luôn bị loại khỏi routing mặc định và coverage gap phải được báo rõ.
- Thời gian nhanh nhất là ước tính theo mô hình tốc độ, không phải giao thông thời gian thực.
- Thay đổi ảnh hưởng phase khác phải được ghi decision record và review.

## 4. Kế hoạch thao tác theo gói việc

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

## 5. Trình tự thực hiện

1. **Khóa hợp đồng API** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
2. **Metadata và POI search** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
3. **Snap điểm vào graph** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
4. **Adapter engine và vòng đời graph** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
5. **Kiểm thử API** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
6. **Hoàn thiện contract F3/F5/F6/F7** — kiểm thử ba mode, departure time, avoid-area, k alternatives và transit itinerary.

Có thể chạy song song task chỉ khi chúng không cùng sửa một schema/file/nguồn dữ liệu chưa ổn định. Không chạy song song hai việc cùng ghi vào một đầu ra chung.

## 6. Cổng nghiệm thu phase

Frontend gọi được API; lỗi phân biệt rõ; response có geometry/metadata; không trả route giả hoặc route vi phạm access.

Trước khi đóng phase:
- [ ] Các gói việc có trạng thái rõ ràng.
- [ ] Tất cả đầu ra cần thiết tồn tại và có link.
- [ ] Test/phương pháp kiểm tra đã chạy và có kết quả lưu lại.
- [ ] Các lỗi còn lại được phân loại theo mức độ/ảnh hưởng.
- [ ] Không có giả định chưa xác minh bị trình bày thành sự thật.
- [ ] File phase và kế hoạch tổng thể đã cập nhật.
- [ ] Có quyết định Go / Go có điều kiện / No-Go.

## 7. Rủi ro trọng yếu và cách phản ứng

| Rủi ro | Dấu hiệu nhận biết | Cách xử lý |
|---|---|---|
| Thiếu đầu vào | Không có nguồn/snapshot/schema hợp lệ | Chuyển Chờ đầu vào; không tự tạo dữ liệu thay thế |
| Bằng chứng yếu | Có kết quả nhưng không có nguồn/tái lập | Chuyển Cần xác minh; bổ sung log, nguồn và phương pháp |
| Mâu thuẫn thiết kế | Các tài liệu hoặc module đưa ra quyết định khác nhau | Dừng task phụ thuộc; ghi decision record và cập nhật nơi liên quan |
| Lỗi nghiệm thu | Code chạy nhưng output/test không đạt | Không đánh dấu hoàn thành; tạo issue và regression test |
| Scope creep | Xuất hiện tính năng ngoài phạm vi phase | Đưa vào backlog/Phase 10 hoặc đề xuất điều chỉnh có review |

## 8. Phân công và bàn giao

| Vai trò | Trách nhiệm |
|---|---|
| Trợ lý nghiên cứu/điều phối | Chia task, nghiên cứu nguồn, rà soát đầu ra, đối chiếu test, cập nhật file phase và kế hoạch tổng thể |
| Người dùng/nhóm | Cung cấp rubric, trả lời câu hỏi thực địa cần thiết, duyệt demo/thiết kế và quyết định thay đổi phạm vi |
| Agent lập trình | Code trong phạm vi được giao, thêm test, lưu log, cập nhật tài liệu và tạo PR |

### Mẫu giao việc cho agent

Mỗi task agent phải có đủ:
1. **Bối cảnh:** phase, mã task và mục tiêu.
2. **Đầu vào:** đường dẫn, commit SHA, snapshot ID, schema/API version.
3. **Phạm vi sửa:** file/thư mục được phép thay đổi.
4. **Đầu ra:** file/module/report phải tạo.
5. **Kiểm thử:** command, fixture và kết quả mong đợi.
6. **Giới hạn:** điều không được tự suy đoán hoặc thay đổi.
7. **Bàn giao:** cập nhật file phase, nhật ký và PR; không tự merge thay đổi quan trọng.

### Gói bàn giao cho phase tiếp theo

- Danh sách tệp/PR/commit đã nghiệm thu.
- Phiên bản dữ liệu/schema/API/graph liên quan.
- Hướng dẫn tái tạo hoặc chạy test.
- Những giới hạn còn tồn tại và người phụ trách.
- Những giả định được phép dùng ở phase sau; ghi riêng các giả định bị cấm.


## 9. Nhật ký thực thi riêng

| Ngày | Task ID | Người làm | Trạng thái | Thay đổi | Bằng chứng/commit | Bước tiếp theo |
|---|---|---|---|---|---|---|
| 12/12/2026 | Đồng bộ đề tài 18 | Trợ lý | Đã cập nhật kế hoạch; phase chưa được nghiệm thu | Đồng bộ yêu cầu M/R/F/T/N và cổng nghiệm thu | PR #7 | Tiếp tục theo checklist và trạng thái dữ liệu thực tế |
| — | — | — | — | — | — | — |

**Lưu ý:** có kế hoạch không đồng nghĩa công việc đã được thực hiện hoặc nghiệm thu.
