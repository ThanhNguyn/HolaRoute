# Phase 0 — Khởi tạo và chốt yêu cầu

> **Trạng thái:** Đã tạo đầu ra; **chờ nhóm duyệt** — đề xuất Go có điều kiện  
> **Nhánh thực hiện:** `plan/phase-0-requirements`  
> **Phạm vi:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Biên bản nghiệm thu:** [phase-00-review.md](../reports/phase-00-review.md)  
> **Ngày cập nhật:** 12/12/2026

## 1. Mục tiêu và kết quả cần đạt

Biến đề tài và mong muốn sản phẩm thành một bộ yêu cầu có mã, phạm vi, cách kiểm chứng và quy trình cộng tác rõ ràng. Phase này không nhằm tạo tính năng.

## 2. Điều kiện đầu vào và phụ thuộc

Đề bài PDF, hướng dẫn giảng viên, rubric nếu có, quyết định đã thống nhất, README và các tài liệu nền.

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

### 0.1 — Thu thập và đọc đề bài gốc

**Mục đích:** Đảm bảo kế hoạch bám đúng yêu cầu học phần thay vì dựa trên suy đoán.

**Các bước thực hiện**
1. Thu thập PDF đề tài, rubric, thông báo giảng viên, mẫu báo cáo, yêu cầu demo và phụ lục. Ghi tên tệp, ngày nhận, người cung cấp và phiên bản.
2. Đọc toàn bộ đề tài được giao, không chỉ tiêu đề. Tách các yêu cầu về chức năng, dữ liệu, thuật toán, chứng minh, hiệu năng, báo cáo và thuyết trình thành từng dòng.
3. Giữ nguyên các con số, đơn vị, điều kiện và từ ngữ bắt buộc. Không tự biến mục tiêu tham khảo thành điều kiện chấm.
4. Phân loại mỗi yêu cầu: bắt buộc, khuyến nghị, tùy chọn hoặc chưa rõ.
5. Gán mã ổn định như REQ-F-001, REQ-ALG-001, REQ-EVAL-001; tránh dùng số trang làm mã duy nhất.
6. Với từng yêu cầu, ghi cách chứng minh: tài liệu, mã nguồn, test tự động, log benchmark, ảnh giao diện hoặc phần trình bày.
7. Đưa các câu chưa rõ vào danh sách câu hỏi, ghi hai cách hiểu có thể có và ảnh hưởng nếu chọn sai.

**Đầu ra bắt buộc**
- `docs/requirements/assignment-traceability.md`
- `docs/requirements/open-questions.md`
- Bản sao hoặc mã băm đề bài/rubric

**Tiêu chí đạt**
- [ ] Mọi yêu cầu bắt buộc có mã và phase chịu trách nhiệm.
- [ ] Mọi yêu cầu định lượng giữ nguyên điều kiện và đơn vị.
- [ ] Không tự bịa ngưỡng nghiệm thu.
- [ ] Câu chưa rõ được đánh dấu chờ xác nhận.

### 0.2 — Chốt phạm vi sản phẩm và ca sử dụng

**Mục đích:** Định nghĩa bản đầu đủ nhỏ để hoàn thành nhưng đủ để giải quyết bài toán.

**Các bước thực hiện**
1. Viết mô tả sản phẩm: ai dùng, ở khu vực nào, cần giải quyết vấn đề gì, kết quả hệ thống trả về là gì.
2. Vẽ luồng chính từ chọn điểm đi/đến tới chọn phương tiện, chọn mục tiêu, yêu cầu định tuyến và đọc kết quả.
3. Chốt phạm vi địa lý là toàn khu đô thị ĐHQGHN Hòa Lạc; phân biệt vùng nghiên cứu, polygon GIS cuối cùng và buffer kết nối.
4. Chốt đi bộ và xe máy là hai mode ưu tiên; việc có lựa chọn trên UI không có nghĩa dữ liệu đã đủ để bật.
5. Tách ô tô, xe đạp, xe buýt, traffic realtime và dự báo ùn tắc thành phần mở rộng có điều kiện.
6. Tách mode khỏi objective: người dùng chọn phương tiện và chọn ngắn nhất/nhanh nhất độc lập.
7. Viết các tình huống ngoài phạm vi: điểm ngoài coverage, cổng không rõ, không có đường, mode chưa hỗ trợ, dữ liệu cũ và dịch vụ bản đồ lỗi.

**Đầu ra bắt buộc**
- `docs/requirements/product-scope.md`
- `docs/requirements/use-cases.md`
- `docs/requirements/acceptance-matrix.md`

**Tiêu chí đạt**
- [ ] Mọi use case có luồng thành công và ít nhất một nhánh lỗi phù hợp.
- [ ] Mode và objective là hai lựa chọn độc lập.
- [ ] Không tính tính năng mở rộng vào tiêu chí phát hành đầu.

### 0.3 — Chính sách dữ liệu và bằng chứng

**Mục đích:** Ngăn việc trộn dữ liệu OSM, hiện trạng VNU, quy hoạch và xác minh tại thực địa.

**Các bước thực hiện**
1. Lập danh mục nguồn: OSM cho hình học/thẻ; bản đồ đô thị VNU cho hiện trạng do VNU công bố; bản vẽ quy hoạch 2019 cho lớp quy hoạch; nguồn chính thức khác và kiểm tra thực địa.
2. Với từng nguồn, ghi chủ thể phát hành, URL, ngày truy cập, ngày dữ liệu nếu có, phạm vi, giấy phép và cách trích xuất.
3. Thống nhất trạng thái: osm_only, vnu_current_map, independently_verified, field_verified, planned_2019, unknown.
4. Giữ thẻ OSM gốc bên cạnh mọi kết quả chuẩn hóa; chỉnh sửa thủ công phải có người thực hiện, ngày, lý do và bằng chứng.
5. Thiếu thẻ không đồng nghĩa được phép đi; unknown không vào tuyến mặc định; planned_2019 không phải cạnh hiện trạng.
6. Chốt ghi công OSM, rà soát ODbL và điều kiện dùng bản đồ/tài liệu VNU.
7. Quy định dữ liệu lớn ở ngoài Git; repo giữ script, schema, manifest, báo cáo và fixture nhỏ.

**Đầu ra bắt buộc**
- `docs/data-sources.md`
- `docs/evidence/evidence-status.md`
- `docs/policies/data-integrity.md`

**Tiêu chí đạt**
- [ ] Hiện trạng và quy hoạch tách riêng.
- [ ] Mọi kết luận có nguồn/ngày/phương pháp.
- [ ] Có chính sách truy nguyên và ghi công trước khi xử lý.

### 0.4 — Chuẩn bị repo và quy trình cộng tác

**Mục đích:** Giữ các quyết định và công việc không bị trôi giữa người, agent và phiên làm việc.

**Các bước thực hiện**
1. Rà soát README, đặc tả đa phương tiện và khảo sát sơ bộ để tìm mâu thuẫn.
2. Chốt cấu trúc thư mục theo đầu ra thật; chỉ tạo thư mục khi phase bắt đầu, tránh nhiều file rỗng.
3. Quy định nhánh plan/*, data/*, feat/* và fix/*; không làm trực tiếp trên main.
4. Quy định PR phải có phase/task ID, mục đích, tệp đổi, test, snapshot/schema, ảnh demo nếu có và giới hạn còn lại.
5. Chuẩn bị mẫu task với bối cảnh, đầu vào/phiên bản, phạm vi cho phép sửa, đầu ra và tiêu chí nghiệm thu.
6. Quy định agent không tự đổi boundary, access policy, mode hoặc quyết định thực địa; phải cập nhật file phase và nhật ký.
7. Thiết lập kiểm tra tự động tối thiểu như Markdown lint/link check/test phù hợp; không thêm CI nặng chỉ để có badge.

**Đầu ra bắt buộc**
- `CONTRIBUTING.md` hoặc `docs/development/workflow.md`
- Mẫu issue/PR
- Quy ước Git, review và data storage

**Tiêu chí đạt**
- [ ] Có thể tiếp quản công việc chỉ bằng repo.
- [ ] Thay đổi quan trọng được review qua diff/PR.
- [ ] Task giao agent đủ đầu vào và tiêu chí.

### 0.5 — Nghiệm thu Phase 0

**Mục đích:** Khóa phần chuẩn bị trước khi chuyển sang khảo sát dữ liệu thực tế.

**Các bước thực hiện**
1. Đối chiếu từng yêu cầu bắt buộc với phase sở hữu và bằng chứng cần nộp.
2. Rà soát phạm vi Hòa Lạc, hai mode bản đầu, hai objective và phần mở rộng.
3. Rà soát vai trò của bản đồ hiện trạng VNU và bản vẽ quy hoạch 2019.
4. Chốt các câu hỏi còn mở, người chịu trách nhiệm và tác động tới kiến trúc.
5. Đọc chéo README, đặc tả và kế hoạch phase; thống nhất thuật ngữ.
6. Viết biên bản nghiệm thu, nêu rõ mục nào đã xong và mục nào tiếp tục chờ đầu vào.

**Đầu ra bắt buộc**
- `docs/reports/phase-00-review.md`
- Danh sách quyết định
- Danh sách đầu vào Phase 1

**Tiêu chí đạt**
- [ ] Không còn yêu cầu bắt buộc vô chủ.
- [ ] Điểm chờ xác minh có người phụ trách.
- [ ] Không bắt đầu graph engine chỉ vì repo đã có kế hoạch.


## 5. Trình tự thực hiện

1. **Thu thập và đọc đề bài gốc** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
2. **Chốt phạm vi sản phẩm và ca sử dụng** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
3. **Chính sách dữ liệu và bằng chứng** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
4. **Chuẩn bị repo và quy trình cộng tác** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
5. **Nghiệm thu Phase 0** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.

Có thể chạy song song task chỉ khi chúng không cùng sửa một schema/file/nguồn dữ liệu chưa ổn định. Không chạy song song hai việc cùng ghi vào một đầu ra chung.

## 6. Cổng nghiệm thu phase

Không còn yêu cầu bắt buộc vô chủ; phạm vi và quy tắc dữ liệu thống nhất; các điểm mơ hồ có người chịu trách nhiệm xác minh.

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
| 12/12/2026 | 0.1–0.5 | Agent | Đã tạo đầu ra; chờ nhóm duyệt | Tạo bộ requirements, phạm vi/use case, chính sách nguồn & bằng chứng, quy trình đóng góp và biên bản nghiệm thu | `plan/phase-0-requirements`; `python scripts/check_docs.py` đạt | Nhóm cung cấp SRC-001…004; duyệt D-10…D-15 |
| — | — | — | — | — | — | — |

**Lưu ý:** có kế hoạch không đồng nghĩa công việc đã được thực hiện hoặc nghiệm thu.
