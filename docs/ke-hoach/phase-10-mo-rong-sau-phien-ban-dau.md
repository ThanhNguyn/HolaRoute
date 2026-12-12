# Phase 10 — Mở rộng sau phiên bản đầu

> **Trạng thái:** Để sau — không chặn phát hành  
> **Nhánh kế hoạch:** `plan/project-roadmap`  
> **Phạm vi:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày cập nhật:** 11/12/2026

## 1. Mục tiêu và kết quả cần đạt

Mở thêm phương tiện/tính năng chỉ khi có nhu cầu và dữ liệu tin cậy; không làm suy giảm độ tin cậy của đi bộ/xe máy bản đầu.

## 2. Điều kiện đầu vào và phụ thuộc

Bản đầu đã phát hành hoặc ổn định; có đề xuất cụ thể và nguồn dữ liệu cho tính năng mới.

Không được coi kế hoạch của phase trước là đầu ra đã nghiệm thu. Nếu đầu vào thiếu, chuyển task sang **Chờ đầu vào** hoặc **Cần xác minh** và ghi rõ phần việc bị ảnh hưởng.

## 3. Phạm vi và quyết định không được tự ý thay đổi

- Phạm vi địa lý vẫn là toàn khu đô thị ĐHQGHN tại Hòa Lạc.
- Bản đồ hiện trạng VNU và bản vẽ quy hoạch 2019 có vai trò khác nhau; quy hoạch không chứng minh đường đã tồn tại.
- Dữ liệu OSM phải giữ raw tags và source IDs.
- Dữ liệu access mơ hồ là `unknown`, không tự biến thành cho phép.
- Chỉ triển khai mode có dữ liệu và quyền tiếp cận đủ tin cậy.
- Thời gian nhanh nhất là ước tính theo mô hình tốc độ, không phải giao thông thời gian thực.
- Thay đổi ảnh hưởng phase khác phải được ghi decision record và review.

## 4. Kế hoạch thao tác theo gói việc

### 10.1 — Mở rộng ô tô

**Mục đích:** Tạo profile car riêng theo quyền truy cập thực tế.

**Các bước thực hiện**
1. Kiểm tra motorcar, motor_vehicle, vehicle, access, oneway, conditional, barriers và gates.
2. Xác minh cổng, đường nội bộ, điểm đón/trả và bãi đỗ từ nguồn hiện trạng.
3. Phân biệt đoạn đi xe máy được nhưng ô tô không được do restriction/biển báo/độ rộng.
4. Tạo car profile độc lập; không copy motorcycle profile rồi đổi tên.
5. Chỉ mô hình hóa đường hẹp/quay đầu khi có dữ liệu và quy tắc được giải thích.
6. Kiểm thử route qua cổng, one-way, đường cấm, bãi đỗ và ngoài vùng.

**Đầu ra bắt buộc**
- Car access audit
- Car graph profile
- Car route tests

**Tiêu chí đạt**
- [ ] Unknown không thành allowed.
- [ ] Access car tách motorcycle.
- [ ] Có tuyến thử được xác minh.

### 10.2 — Mở rộng xe đạp

**Mục đích:** Mô hình riêng cho đi xe, dắt xe và điều kiện bề mặt.

**Các bước thực hiện**
1. Kiểm tra bicycle, oneway:bicycle, cycleway, surface, smoothness, tracktype, incline, steps và barriers.
2. Phân loại được đạp, phải dắt, cấm và unknown.
3. Thiết kế weight riêng nếu dữ liệu dốc/bề mặt đủ; công bố giả định.
4. Không coi steps là edge đạp được; nếu hỗ trợ dắt xe thì biểu diễn cost/trạng thái riêng.
5. Xây bike graph và tests riêng; kiểm tra ngoại lệ một chiều theo xe đạp.
6. Thử các tuyến qua shared path, cầu thang, đường đất, dốc và footway.

**Đầu ra bắt buộc**
- Bike access audit
- Bike profile/weights
- Bike route tests

**Tiêu chí đạt**
- [ ] Không dùng profile xe máy.
- [ ] Trạng thái dắt xe rõ.
- [ ] Assumptions về bề mặt/dốc công khai.

### 10.3 — Audit GTFS và định tuyến xe buýt

**Mục đích:** Chỉ hỗ trợ khi có feed/lịch trình xác thực.

**Các bước thực hiện**
1. Tìm nguồn đơn vị vận hành hoặc GTFS; ghi owner, date, license và vùng phủ.
2. Kiểm tra agency/routes/trips/stop_times/stops/calendar/calendar_dates/shapes.
3. Kiểm tra foreign keys, timezone, service dates, qua nửa đêm, stop coordinates và trip references.
4. Xác minh tuyến/stop còn hoạt động và phục vụ Hòa Lạc; đánh dấu feed cũ.
5. Mô hình hóa đi bộ tới stop, chờ, lên xe, ride, transfer và đi bộ chặng cuối.
6. Chọn CSA/RAPTOR theo dạng truy vấn; đối chiếu với Dijkstra trên time-expanded graph nếu phù hợp.
7. Không dựng timetable từ biểu tượng bản đồ; thiếu nguồn thì giữ mode disabled.

**Đầu ra bắt buộc**
- `docs/reports/gtfs-audit.md`
- GTFS manifest/validation
- Transit graph + tests nếu đủ điều kiện
- Go/No-Go

**Tiêu chí đạt**
- [ ] Feed có hiệu lực và license.
- [ ] Stop/trip/time references hợp lệ.
- [ ] Kết quả khớp oracle.
- [ ] Không tự tạo lịch trình.

### 10.4 — Giao thông động và tính năng nâng cao

**Mục đích:** Đánh giá lợi ích trước khi tăng độ phức tạp/phụ thuộc ngoài.

**Các bước thực hiện**
1. Xác định nhu cầu cụ thể: speed by time, road closures, congestion, alternatives hoặc avoid areas.
2. Đánh giá nguồn theo license, coverage, frequency, latency, timestamp và SLA.
3. Thiết kế map matching tới graph edges, confidence và loại stale data.
4. Có fallback về estimated profile khi provider lỗi; UI phân biệt realtime và estimate.
5. Với time-dependent routing, kiểm tra FIFO; tạo phản ví dụ nếu điều kiện không thỏa.
6. Đo lợi ích so với chi phí, latency, privacy và dependency.
7. Thử nhỏ và lập decision record trước khi tích hợp toàn vùng.

**Đầu ra bắt buộc**
- Đề xuất kỹ thuật
- Source/SLA review
- Prototype + benchmark
- Decision record

**Tiêu chí đạt**
- [ ] Nguồn và license rõ.
- [ ] Realtime không nhầm estimate.
- [ ] Có stale data fallback.
- [ ] Lợi ích được đo.


## 5. Trình tự thực hiện

1. **Mở rộng ô tô** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
2. **Mở rộng xe đạp** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
3. **Audit GTFS và định tuyến xe buýt** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
4. **Giao thông động và tính năng nâng cao** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.

Có thể chạy song song task chỉ khi chúng không cùng sửa một schema/file/nguồn dữ liệu chưa ổn định. Không chạy song song hai việc cùng ghi vào một đầu ra chung.

## 6. Cổng nghiệm thu phase

Mỗi tính năng có audit dữ liệu, profile/logic riêng, tests và quyết định Go/No-Go riêng.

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
| 11/12/2026 | Khởi tạo | Trợ lý | Đã lập kế hoạch | Tách phase thành gói việc, checklist và cổng nghiệm thu | `plan/project-roadmap` | Bắt đầu theo trạng thái thật của phase |
| — | — | — | — | — | — | — |

**Lưu ý:** có kế hoạch không đồng nghĩa công việc đã được thực hiện hoặc nghiệm thu.
