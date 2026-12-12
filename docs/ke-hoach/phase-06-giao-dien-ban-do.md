# Phase 6 — Xây dựng giao diện bản đồ

> **Trạng thái:** Chưa bắt đầu  
> **Phạm vi:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày cập nhật:** 11/12/2026

## 1. Mục tiêu và kết quả cần đạt

Tạo giao diện map-first, giúp người dùng chọn điểm/phương tiện/mục tiêu và hiểu rõ tuyến cùng giới hạn dữ liệu.

## 2. Điều kiện đầu vào và phụ thuộc

Luồng người dùng và thiết kế đã chốt; API contract Phase 5 ổn định cho tích hợp thật.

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

### 6.1 — Thiết kế luồng và bố cục

**Mục đích:** Chốt trải nghiệm trước khi làm component.

**Các bước thực hiện**
1. Thiết kế màn hình bản đồ chính với map viewport lớn và panel tìm đường.
2. Luồng điểm đi/đến gồm tìm POI, chọn trên bản đồ, đổi điểm, xóa và chọn lại.
3. Tách ba mode (đi bộ/xe máy/ô tô) khỏi objective (ngắn nhất/nhanh nhất).
4. Định nghĩa idle, thiếu điểm, loading, success, no-route, outside, unsupported, warning và network error.
5. Thiết kế riêng desktop panel và mobile bottom sheet/panel gọn.
6. Đặt thứ tự thông tin: điểm đi/đến, mode/objective, nút tìm, distance/ETA, directions, warnings.
7. Vẽ wireframe cho cả lỗi và thành công.

**Đầu ra bắt buộc**
- `docs/design/user-flow.md`
- Wireframe desktop/mobile
- Component map

**Tiêu chí đạt**
- [ ] Map là vùng chính.
- [ ] Mode/objective độc lập.
- [ ] Có wireframe cho trạng thái lỗi.

### 6.2 — Prototype và duyệt screenshot

**Mục đích:** Cho người dùng duyệt visual trước khi code lớn.

**Các bước thực hiện**
1. Tạo prototype tĩnh hoặc demo với dữ liệu minh họa có nhãn demo.
2. Chuẩn bị ảnh desktop mặc định, desktop có tuyến, mobile, no-route và warning/unsupported.
3. Kiểm tra phân cấp nội dung, khả năng đọc panel và mật độ trên bản đồ.
4. Chọn map provider/style sau khi kiểm tra điều khoản và attribution.
5. Gửi prototype/ảnh để người dùng duyệt bố cục, màu, thao tác và cách gọi tên chức năng.
6. Ghi biên bản duyệt và các điểm sửa.
7. Chỉ sau khi duyệt mới tạo nhánh triển khai UI; thay đổi lớn phải cập nhật screenshot baseline.

**Đầu ra bắt buộc**
- `docs/design/screenshots/`
- `docs/design/ui-decisions.md`
- Biên bản duyệt

**Tiêu chí đạt**
- [ ] Có ảnh cho trạng thái chính.
- [ ] Dữ liệu giả được gắn nhãn.
- [ ] Có quyết định duyệt trước khi code diện rộng.

### 6.3 — Dựng bản đồ/layers

**Mục đích:** Hiển thị đúng geometry từ dữ liệu và API.

**Các bước thực hiện**
1. Chọn Leaflet hoặc MapLibre dựa trên tile/vector needs, license, bundle và thiết bị.
2. Khởi tạo viewport theo boundary đã xác minh, không hardcode vùng phỏng đoán.
3. Tách layer nền, roads/POI, markers, route chính, alternative route và evidence state.
4. Hiển thị attribution OSM/tile provider theo quy định.
5. Xử lý pan/zoom/fit bounds/resize/touch và panel mở đóng.
6. Chỉ vẽ route từ API response; không nối marker bằng đường thẳng khi lỗi.
7. Giải quyết marker chồng lấn và POI sát nhau.

**Đầu ra bắt buộc**
- Map components
- Route/POI layers
- Attribution
- Map tests

**Tiêu chí đạt**
- [ ] Không vẽ route giả.
- [ ] Attribution nhìn thấy.
- [ ] Map hoạt động desktop/mobile.
- [ ] Layer có chú giải.

### 6.4 — Panel tìm đường và kết quả

**Mục đích:** Làm rõ lựa chọn và ý nghĩa số liệu.

**Các bước thực hiện**
1. Input điểm đi/đến có tìm kiếm, xóa, swap và chọn từ bản đồ.
2. Chỉ bật mode backend xác nhận khả dụng; mode khác hiển thị disabled kèm giải thích.
3. Đổi objective phải gửi request mới.
4. Hiển thị distance, estimated duration, units, assumptions và data version.
5. Directions chỉ hiển thị khi backend có dữ liệu; không tự bịa turn instructions.
6. Hiển thị warning cho snap xa, access chưa xác minh, ngoài vùng và mode hạn chế.
7. Thiết kế empty/loading/error/no-route/success với hành động khôi phục.

**Đầu ra bắt buộc**
- Route form
- Route summary
- Warnings/state components

**Tiêu chí đạt**
- [ ] Request phản ánh mode/objective.
- [ ] ETA có nhãn ước tính.
- [ ] Warning không bị giấu.
- [ ] Không tạo hướng dẫn giả.

### 6.5 — Kết nối API và hoàn thiện khả năng sử dụng

**Mục đích:** Đảm bảo thao tác UI không tạo race condition và dùng được mọi thiết bị.

**Các bước thực hiện**
1. Tạo typed API client dựa trên OpenAPI.
2. Hủy request cũ khi điểm/mode/objective thay đổi; response cũ không được ghi đè state mới.
3. Xử lý loading, retry, network error và giữ/xóa route cũ theo quy tắc UX.
4. Kiểm tra keyboard, focus, label, screen reader status và contrast.
5. Kiểm thử các viewport chính và thao tác touch/scroll.
6. Viết component test và E2E cho chọn điểm/tìm tuyến.
7. Kiểm tra performance render/map; tránh rerender toàn bộ map cho thay đổi text.

**Đầu ra bắt buộc**
- Typed API client
- `tests/ui/`
- `docs/reports/ui-review.md`
- Ảnh giao diện cuối

**Tiêu chí đạt**
- [ ] Request mới nhất quyết định state.
- [ ] API thật được tích hợp.
- [ ] Keyboard/mobile sử dụng được.
- [ ] Không lẫn demo và dữ liệu thật.


### 6.6 — UI cho ba mode, giờ khởi hành, route alternatives và transit

**Các bước**
1. Hiển thị ba lựa chọn ô tô, xe máy, đi bộ trong cùng bản đầu; trạng thái coverage được hiển thị nhưng không biến mode thành roadmap mở rộng.
2. Cho phép chọn shortest/fastest và departure time; giải thích ETA phụ thuộc speed profile (F5).
3. Cho phép khoanh vùng tránh trực tiếp trên bản đồ và chỉnh/xóa polygon (F3).
4. Hiển thị k tuyến thay thế, thứ hạng, khoảng cách/thời gian và thông tin near-duplicate (F6).
5. Hiển thị walk–bus itinerary gồm chặng đi bộ, điểm dừng, tuyến/chuyến, thời gian chờ và transfers (F7).
6. Có trạng thái loading/no-route/outside coverage/unknown access/no transit service/feed error.
7. UI trực quan hóa expanded/settled vertices theo thuật toán cho F4.

**Tiêu chí đạt**
- [ ] Cả ba road modes có thể chọn trong bản đầu.
- [ ] F5/F6/F7 hoạt động qua API thật, không phải dữ liệu tĩnh.
- [ ] Người dùng hiểu rõ thời gian là estimate nếu không có realtime feed.
- [ ] Có screenshot trạng thái thành công và lỗi.

## 5. Trình tự thực hiện

1. **Thiết kế luồng và bố cục** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
2. **Prototype và duyệt screenshot** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
3. **Dựng bản đồ/layers** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
4. **Panel tìm đường và kết quả** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
5. **Kết nối API và hoàn thiện khả năng sử dụng** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
6. **Hoàn thiện F3/F5/F6/F7 và search visualization** — tích hợp ba mode, giờ khởi hành, tuyến thay thế, transit transfers và F4.

Có thể chạy song song task chỉ khi chúng không cùng sửa một schema/file/nguồn dữ liệu chưa ổn định. Không chạy song song hai việc cùng ghi vào một đầu ra chung.

## 6. Cổng nghiệm thu phase

Có thể chọn điểm, mode, objective và xem kết quả thật; mọi trạng thái lỗi/không hỗ trợ thể hiện rõ trên desktop/mobile.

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
