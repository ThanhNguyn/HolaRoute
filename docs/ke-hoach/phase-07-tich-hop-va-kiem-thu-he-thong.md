# Phase 7 — Tích hợp và kiểm thử toàn hệ thống

> **Trạng thái:** Chưa bắt đầu  
> **Phạm vi:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày cập nhật:** 11/12/2026

## 1. Mục tiêu và kết quả cần đạt

Chứng minh các phần dữ liệu, graph, engine, API và UI hoạt động đúng cùng nhau trên snapshot cố định.

## 2. Điều kiện đầu vào và phụ thuộc

API và UI kết nối được; graph/snapshot/POI test set đã khóa.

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

### 7.1 — Lập ma trận kiểm thử

**Mục đích:** Ánh xạ yêu cầu tới test có thể chạy lại.

**Các bước thực hiện**
1. Ánh xạ REQ/Use case sang test ID, priority và loại test.
2. Khóa snapshot, graph version, mode profiles, POI IDs và query pairs.
3. Bao phủ đủ ba mode bắt buộc foot/motorcycle/motorcar × shortest/fastest; mọi coverage gap phải có test/warning tương ứng.
4. Bao phủ success, no-route, outside coverage, unsupported, unknown access, snap fail, timeout và graph unavailable.
5. Phân biệt unit/integration/E2E/field verification.
6. Chốt môi trường và cách lưu logs/screenshots.
7. Rà soát test coverage trước khi bắt đầu chạy.

**Đầu ra bắt buộc**
- `tests/test-matrix.md`
- Fixture/graph version manifest
- Test run guide

**Tiêu chí đạt**
- [ ] Mọi yêu cầu bắt buộc có test/bằng chứng.
- [ ] Test cố định version.
- [ ] Mô phỏng không bị gọi là field verification.

### 7.2 — E2E từ UI tới engine

**Mục đích:** Xác nhận yêu cầu người dùng được xử lý nhất quán qua mọi lớp.

**Các bước thực hiện**
1. Khởi động UI/API/graph theo manifest và ghi commit/version.
2. Chọn POI/điểm đã xác minh; lưu ID ổn định.
3. Chọn mode/objective; kiểm tra request payload và response.
4. Đối chiếu edge sequence/geometry backend với tuyến trên map.
5. Đổi điểm, đảo nguồn/đích, mode và objective; xác nhận response cũ không còn được coi là kết quả mới.
6. Thử no-route/outside/unsupported và xác nhận không có fallback giả.
7. Lưu request/response/log/screenshot và bước tái hiện.

**Đầu ra bắt buộc**
- `tests/e2e/`
- `docs/reports/e2e-test-report.md`
- Bằng chứng log/ảnh

**Tiêu chí đạt**
- [ ] UI/API/engine thống nhất.
- [ ] Geometry trên map khớp response.
- [ ] Không có tuyến giả hoặc response stale.
- [ ] Có version truy nguyên.

### 7.3 — Audit từng route edge

**Mục đích:** Kiểm tra ý nghĩa và tính hợp lệ thực tế của tuyến.

**Các bước thực hiện**
1. Chọn tuyến đại diện qua các loại đường, cổng, barrier và POI quan trọng.
2. Với mỗi edge, kiểm tra mode access, oneway, evidence status, source ID và snapshot.
3. Đối chiếu cổng/đường quan trọng với bản đồ hiện trạng VNU; loại đường chỉ có trong quy hoạch 2019.
4. Kiểm tra snap point không nằm trong building, sai tầng hoặc bên kia rào.
5. Phân loại bug: source data, access rule, topology, snap, serialization hay UI rendering.
6. Không sửa raw data như thể nguồn đã đổi; mở issue cho chỉnh sửa thủ công có bằng chứng.
7. Mỗi lỗi tái hiện phải thành regression test.

**Đầu ra bắt buộc**
- `docs/reports/route-validity-audit.md`
- Route audit matrix
- Regression tests

**Tiêu chí đạt**
- [ ] Không còn lỗi nghiêm trọng route qua cạnh cấm.
- [ ] Không dùng đường quy hoạch chưa xác minh.
- [ ] Giới hạn chưa giải quyết được công khai.

### 7.4 — Regression, resilience và security review

**Mục đích:** Kiểm tra hệ thống khi dữ liệu thay đổi hoặc thành phần lỗi.

**Các bước thực hiện**
1. Chạy test suite trên mỗi PR, lưu artifact kết quả.
2. Thử snapshot mới, graph rebuild và diff route trước/sau.
3. Inject geometry lỗi, tag lạ, POI thiếu, graph rỗng, manifest sai checksum.
4. Thử API chậm/mất mạng; UI có timeout/retry và không treo.
5. Thử concurrent requests ở mức tải phù hợp và ghi rõ giới hạn môi trường.
6. Đảm bảo request đang chạy dùng một graph version nhất quán.
7. Rà secrets, dependencies, CORS, input limits, license và OSM attribution; bug fix phải bổ sung regression test.

**Đầu ra bắt buộc**
- Regression suite
- `docs/reports/system-test-report.md`
- `docs/reports/security-and-licensing-review.md`

**Tiêu chí đạt**
- [ ] Không xóa test để CI xanh.
- [ ] Dữ liệu lỗi bị chặn trước khi phục vụ.
- [ ] Không đổi graph giữa request.
- [ ] Không còn secret/lỗi nghiêm trọng.


### 7.5 — Kiểm thử bao phủ yêu cầu F3/F5/F6/F7 và R3/R9

**Các bước**
1. Thiết kế matrix ba road modes × shortest/fastest × departure-time cases × avoid-area.
2. Kiểm thử restriction/oneway/unknown cho từng mode; không route qua edge cấm hoặc unknown không được phép.
3. Test F5 tại trước/trong/sau giờ cao điểm; kiểm tra FIFO và time-dependent oracle.
4. Test Yen: loopless, k giới hạn, cost ordering, route duplication và overlap filter.
5. Test GTFS transit: service date, timezone, waiting, transfer, walking legs và no-service; đối chiếu time-expanded oracle.
6. R3: đạt branch coverage lõi tối thiểu 85%, differential/oracle tests, property-based tests và mutation test ít nhất một module lõi.
7. R9: CI chạy tests, coverage, static type và Lean; thay đổi vào main qua PR có ít nhất một thành viên khác review.

**Tiêu chí đạt**
- [ ] Không có ca F3/F5/F6/F7 quan trọng bị thiếu test.
- [ ] N4 được test đối chiếu tự động.
- [ ] Coverage và mutation reports được lưu.
- [ ] CI evidence được gắn với commit.

## 5. Trình tự thực hiện

1. **Lập ma trận kiểm thử** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
2. **E2E từ UI tới engine** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
3. **Audit từng route edge** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
4. **Regression, resilience và security review** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
5. **Kiểm thử F3/F5/F6/F7 và R3/R9** — coverage ba mode, time-dependent, Yen, GTFS oracle, mutation và Lean CI.

Có thể chạy song song task chỉ khi chúng không cùng sửa một schema/file/nguồn dữ liệu chưa ổn định. Không chạy song song hai việc cùng ghi vào một đầu ra chung.

## 6. Cổng nghiệm thu phase

E2E cover ba road modes và F3/F5/F6/F7; R3 đạt branch coverage lõi tối thiểu 85%, differential/property/mutation tests; R9 có CI test/coverage/type/Lean và PR review nội bộ.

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
