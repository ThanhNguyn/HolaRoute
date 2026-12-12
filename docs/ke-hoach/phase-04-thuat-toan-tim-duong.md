# Phase 4 — Phát triển và đánh giá thuật toán tìm đường

> **Trạng thái:** Chưa bắt đầu  
> **Nhánh kế hoạch:** `plan/project-roadmap`  
> **Phạm vi:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày cập nhật:** 12/12/2026

## 1. Mục tiêu và kết quả cần đạt

Xây thuật toán tìm đường đúng, có chứng minh/giải thích, kiểm thử độc lập và benchmark tái lập.

## 2. Điều kiện đầu vào và phụ thuộc

Graph Phase 3 đã nghiệm thu; có fixture và weight profiles cố định.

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

### 4.1 — Hợp đồng thuật toán và định nghĩa bài toán

**Mục đích:** Tách engine thuật toán khỏi GIS/API/UI.

**Các bước thực hiện**
1. Định nghĩa graph interface: lấy neighbor có hướng, edge weight theo mode/objective và metadata.
2. Input gồm graph version, source, target, mode, objective và options.
3. Output gồm status, node/edge sequence, geometry, tổng length, estimated time, search stats, algorithm và graph version.
4. Định nghĩa source=target, node không tồn tại, node ngoài profile, no-path, graph rỗng và dữ liệu trọng số lỗi.
5. Chốt tie-breaking để cùng input tái lập khi có nhiều tuyến đồng cost.
6. Tách thời gian query khỏi graph load và preprocessing.
7. Viết contract tests trước khi cài thuật toán.

**Đầu ra bắt buộc**
- `docs/architecture/algorithm-contract.md`
- Routing interface
- Contract tests

**Tiêu chí đạt**
- [ ] Engine không phụ thuộc frontend/API.
- [ ] Mọi trạng thái được định nghĩa.
- [ ] Cùng input tái lập.
- [ ] Metric có đơn vị.

### 4.2 — Cài Dijkstra làm chuẩn

**Mục đích:** Tạo oracle để đối chiếu mọi thuật toán khác.

**Các bước thực hiện**
1. Dùng min-heap; dist[source]=0, node khác vô cùng.
2. Lưu predecessor node và predecessor edge để tái dựng path.
3. Bỏ heap entry stale; chỉ cố định node theo điều kiện Dijkstra.
4. Relax edge với weight không âm; cập nhật dist/predecessor khi tốt hơn.
5. Dừng khi target được cố định; heap rỗng thì no-path.
6. Xử lý source=target thành path rỗng cost=0.
7. Đếm nodes popped/settled, edges relaxed và elapsed; viết fixture có đáp án biết trước.

**Đầu ra bắt buộc**
- `src/routing/dijkstra.*`
- `tests/routing/test_dijkstra.*`
- Giả mã và phân tích độ phức tạp

**Tiêu chí đạt**
- [ ] Tất cả fixtures đúng.
- [ ] Cost bằng tổng edge weights.
- [ ] No-path/source=target đúng.
- [ ] Dijkstra giữ vai trò oracle.

### 4.3 — Cài A* và kiểm tra heuristic

**Mục đích:** Tăng tốc nhưng không hy sinh tối ưu.

**Các bước thực hiện**
1. Chọn heuristic phù hợp: khoảng cách hình học cho length; time dùng cận dưới khoảng cách chia vận tốc tối đa có căn cứ.
2. Đảm bảo heuristic và weight dùng cùng CRS/đơn vị.
3. Chứng minh admissibility; nếu dùng consistency, kiểm tra h(u) ≤ w(u,v)+h(v).
4. Cài f=g+h, g-score, predecessor và xử lý heap entry cũ.
5. Kiểm tra heuristic trên fixtures và graph snapshot; ghi các giả định để heuristic hợp lệ.
6. So sánh A* với Dijkstra trên cùng queries; sai cost là lỗi chặn.
7. Đo node expansions lẫn wall-clock vì ít node không đảm bảo nhanh hơn.

**Đầu ra bắt buộc**
- `src/routing/astar.*`
- `docs/proofs/astar-correctness.md`
- A* tests

**Tiêu chí đạt**
- [ ] A* khớp Dijkstra về cost.
- [ ] Heuristic có căn cứ toán học.
- [ ] Không trộn đơn vị.
- [ ] Không tuyên bố tăng tốc khi chưa đo.

### 4.4 — Chứng minh, property tests và regression

**Mục đích:** Đảm bảo lập luận toán học khớp code thật.

**Các bước thực hiện**
1. Phát biểu giả định graph hữu hạn, có hướng và trọng số không âm.
2. Chứng minh Dijkstra bằng bất biến tập node được cố định.
3. Chứng minh A* dựa trên điều kiện heuristic thực sự thỏa; phân biệt admissible và consistent.
4. Tạo graph nhỏ ngẫu nhiên để so sánh với Dijkstra/brute-force.
5. Kiểm tra path là chuỗi cạnh liên tiếp, cost tính lại đúng, chiều đúng và không có cạnh ngoài profile.
6. Bổ sung case tie, nhiều path tối ưu, disconnected, node bậc cao và số lớn.
7. Mọi bug tái hiện được trở thành regression fixture.

**Đầu ra bắt buộc**
- `docs/proofs/dijkstra-correctness.md`
- `docs/proofs/astar-correctness.md`
- Property tests
- Regression fixtures

**Tiêu chí đạt**
- [ ] Chứng minh khớp giả định triển khai.
- [ ] Mọi thuật toán có oracle đối chiếu.
- [ ] Bug cũ có test.
- [ ] Case biên không bị bỏ qua.

### 4.5 — Benchmark và chọn tăng tốc

**Mục đích:** Chỉ thêm thuật toán phức tạp khi có số đo chứng minh nhu cầu.

**Dataset tham chiếu:** dùng DIMACS 9th FLA weighted (distance/travel-time + coordinates) làm benchmark ngoài chính nếu tải và kiểm định đủ file. KONECT `dimacs9-FLA` và SNAP `roadNet-*` chỉ bổ sung topology/unweighted; không thay thế weighted DIMACS. Dataset Hòa Lạc là benchmark ứng dụng địa phương, không thay thế benchmark chuẩn độc lập.

**Các bước thực hiện**
1. Khóa graph snapshot, mode, objective, query set, hardware và commit.
2. Lưu riêng nguồn, license, URL, ngày tải, SHA-256, parser version, graph directedness, weight semantics và node/edge counts cho từng benchmark dataset.
3. Phân tầng query gần/xa, reachable/unreachable, component nhỏ/lớn và topology phức tạp.
4. Chạy warm-up và lặp nhiều lần; báo median/p95.
5. Đo preprocessing, query latency, node/edge visited, memory và index size.
6. Đánh giá bidirectional, ALT landmarks hoặc CH theo lợi ích và chi phí cập nhật.
7. Giữ Dijkstra làm chuẩn; mọi thuật toán mới phải khớp cost trên cùng query set.
8. Ra quyết định có/không triển khai kèm số đo; không thêm thuật toán chỉ để tăng số lượng.

**Đầu ra bắt buộc**
- Benchmark harness và query set
- Dataset manifest cho DIMACS/KONECT/SNAP và Hòa Lạc
- `docs/reports/algorithm-benchmark-initial.md`
- Decision record

**Tiêu chí đạt**
- [ ] Cùng điều kiện so sánh.
- [ ] Preprocessing/query tách riêng.
- [ ] Kết quả đúng.
- [ ] Có lý do chọn hoặc không chọn.

### 4.6 — Tách ngắn nhất và nhanh nhất

**Mục đích:** Đảm bảo objective không bị nhập nhằng với mode.

**Các bước thực hiện**
1. Shortest tối thiểu tổng length; fastest tối thiểu tổng estimated time.
2. Kiểm tra đơn vị mét/giây và không cộng hai đại lượng.
3. Tạo fixture có tuyến ngắn nhưng chậm và tuyến dài hơn nhưng nhanh theo mô hình.
4. Profile tốc độ có nguồn/giả định, không quảng cáo traffic realtime.
5. Response luôn có distance và estimated duration, nhưng objective quyết định loại cost tối ưu.
6. Test cho phép cùng điểm có thể ra cùng hoặc khác tuyến khi đổi objective.

**Đầu ra bắt buộc**
- `docs/architecture/weight-objectives.md`
- Objective fixtures
- Objective tests

**Tiêu chí đạt**
- [ ] Mode độc lập objective.
- [ ] Fastest ghi rõ estimate.
- [ ] Kết quả có cả distance và ETA.


## 5. Trình tự thực hiện

1. **Hợp đồng thuật toán và định nghĩa bài toán** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
2. **Cài Dijkstra làm chuẩn** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
3. **Cài A* và kiểm tra heuristic** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
4. **Chứng minh, property tests và regression** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
5. **Benchmark và chọn tăng tốc** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
6. **Tách ngắn nhất và nhanh nhất** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.

Có thể chạy song song task chỉ khi chúng không cùng sửa một schema/file/nguồn dữ liệu chưa ổn định. Không chạy song song hai việc cùng ghi vào một đầu ra chung.

## 6. Cổng nghiệm thu phase

Dijkstra/A* trả kết quả đúng, A* khớp Dijkstra về cost, path hợp lệ và có benchmark cơ sở.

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
