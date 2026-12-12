# Phase 8 — Đánh giá thực nghiệm và hoàn thiện học thuật

> **Trạng thái:** Chưa bắt đầu  
> **Nhánh kế hoạch:** `plan/project-roadmap`  
> **Phạm vi:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày cập nhật:** 12/12/2026

## 1. Mục tiêu và kết quả cần đạt

Tạo kết quả có thể tái lập về tính đúng đắn, chất lượng dữ liệu và hiệu năng; đáp ứng rubric và bảo vệ được về mặt học thuật.

## 2. Điều kiện đầu vào và phụ thuộc

Thuật toán ổn định, hệ thống qua test chính, rubric và snapshot/query set rõ.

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

### 8.1 — Ánh xạ rubric và thiết kế thí nghiệm

**Mục đích:** Đo đúng điều học phần yêu cầu.

**Các bước thực hiện**
1. Đối chiếu rubric với requirement traceability và xác định thí nghiệm/bằng chứng cho mỗi tiêu chí.
2. Tách câu hỏi: correctness, query speed, preprocessing, memory, data quality và ứng dụng Hòa Lạc.
3. Chọn Hòa Lạc làm dataset địa phương. Dùng DIMACS 9th FLA weighted làm benchmark chuẩn ngoài nếu kiểm định đủ distance/travel-time/coordinates; KONECT FLA và SNAP roadNet chỉ làm bộ topology/unweighted bổ sung. Chỉ thêm Hà Nội/TP.HCM nếu rubric hoặc câu hỏi nghiên cứu yêu cầu.
4. Tạo query set có seed, chia nhóm theo khoảng cách, component, reachable/unreachable, mode/objective.
5. Khóa CPU/RAM/OS/runtime/compiler/commit/graph snapshot và tham số.
6. Viết protocol warm-up, repeat count, run order, outlier handling, timeout và raw output trước khi đo.
7. Định nghĩa giả thuyết kiểm tra; không viết kết luận trước.

**Đầu ra bắt buộc**
- `docs/reports/benchmark-methodology.md`
- Dataset manifest
- Query set cố định

**Tiêu chí đạt**
- [ ] Mỗi rubric item có bằng chứng.
- [ ] Query set tái tạo được.
- [ ] Môi trường/protocol khóa trước benchmark.

### 8.2 — Xây benchmark harness và xác minh correctness

**Mục đích:** Thu raw measurements có cấu trúc và không tính nhầm kết quả sai.

**Các bước thực hiện**
1. Tạo lệnh thống nhất cho từng algorithm và graph version.
2. Đo riêng graph loading, preprocessing/index building và query latency; công bố rõ graph format (NetworkX/CSR), directedness, weights và cách chuyển đổi.
3. Mỗi query lưu source/target/mode/objective/algorithm/status/cost/nodes/edges/time/memory.
4. Đối chiếu cost với Dijkstra trước khi tính hiệu năng; kết quả sai là correctness failure.
5. Chạy warm-up và nhiều vòng; giữ raw samples.
6. Với DIMACS, kiểm tra header `p sp`, số dòng arc thực tế, node ID range, trọng số không âm, duplicate arcs, tọa độ và SHA-256 trước khi chạy.
7. Không so sánh trực tiếp latency giữa các dataset nếu semantics (directed/undirected, weighted/unweighted), graph size hoặc query distributions khác nhau.
8. Tính median/p90/p95/min/max và số timeout; diễn giải phân vị thận trọng khi mẫu nhỏ.
9. Kiểm tra query missing/duplicate, dữ liệu output và manifest môi trường.

**Đầu ra bắt buộc**
- `benchmarks/run.*`
- `benchmarks/results/raw/`
- `benchmarks/results/summary.csv`
- Correctness report

**Tiêu chí đạt**
- [ ] Raw data được giữ.
- [ ] Mọi phép đo có version metadata.
- [ ] Query sai không được tính thành công.
- [ ] Preprocess/query tách riêng.

### 8.3 — So sánh và phân tích thống kê

**Mục đích:** Đưa ra kết luận công bằng về algorithm.

**Các bước thực hiện**
1. So sánh Dijkstra/A* và phương án tăng tốc trên cùng graph/query/mode/objective/hardware.
2. Trình bày latency distribution, node/edge visited, preprocessing, memory và index size.
3. Tính speedup với mẫu số rõ; nói rõ cách xử lý timeout/no-path.
4. Phân tích theo nhóm query để tránh trung bình che các trường hợp xấu.
5. Kiểm tra biến thiên lần chạy; tìm ảnh hưởng cache, tải nền, GC/JIT và cold start.
6. Chỉ so sánh OSRM khi dữ liệu, profile, snapping và điều kiện có thể đối chiếu; nêu khác biệt.
7. Báo cả trường hợp algorithm không cải thiện; không chọn lọc số liệu có lợi.

**Đầu ra bắt buộc**
- `docs/reports/algorithm-benchmark.md`
- Biểu đồ/bảng kết quả
- Script phân tích và raw data

**Tiêu chí đạt**
- [ ] Cùng điều kiện so sánh.
- [ ] Có biến thiên và giới hạn.
- [ ] Kết luận hỗ trợ bởi raw data.
- [ ] Không tuyên bố tăng tốc thiếu bằng chứng.

### 8.4 — Báo cáo và bảo vệ

**Mục đích:** Chuyển kỹ thuật thành báo cáo học thuật và trình bày có luận cứ.

**Các bước thực hiện**
1. Dựng cấu trúc theo rubric: vấn đề, lý thuyết, dữ liệu, graph, thuật toán, chứng minh, thực nghiệm, kết quả, hạn chế, kết luận.
2. Mô tả nguồn, snapshot date, boundary, license và xác minh đường/cổng/POI.
3. Đảm bảo giả mã và chứng minh khớp với implementation và giả định.
4. Mọi bảng/biểu đồ có đơn vị, sample count, environment và graph/query version.
5. Nêu hạn chế về OSM coverage, cổng chưa xác minh, speed assumptions, traffic realtime/GTFS nếu thiếu.
6. Slide ưu tiên đóng góp toán học, graph model, thuật toán, evidence và demo; tránh chỉ khoe UI.
7. Chuẩn bị câu hỏi về boundary, access, heuristic, complexity, benchmark fairness và license.
8. Đối chiếu con số giữa report, slide và demo.

**Đầu ra bắt buộc**
- Báo cáo học phần
- Slide
- `docs/reports/defense-qa.md`
- Rubric-to-evidence table

**Tiêu chí đạt**
- [ ] Mọi số liệu truy raw.
- [ ] Chứng minh khớp code.
- [ ] Không phóng đại realtime/coverage.
- [ ] Nhóm giải thích được đóng góp/giới hạn.


## 5. Trình tự thực hiện

1. **Ánh xạ rubric và thiết kế thí nghiệm** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
2. **Xây benchmark harness và xác minh correctness** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
3. **So sánh và phân tích thống kê** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
4. **Báo cáo và bảo vệ** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.

Có thể chạy song song task chỉ khi chúng không cùng sửa một schema/file/nguồn dữ liệu chưa ổn định. Không chạy song song hai việc cùng ghi vào một đầu ra chung.

## 6. Cổng nghiệm thu phase

Mọi số liệu truy nguyên được tới code, dữ liệu, query và môi trường; kết luận không vượt quá bằng chứng.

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
