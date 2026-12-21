# Phase 4 — Phát triển và đánh giá thuật toán tìm đường

> **Trạng thái:** Hoàn thành có điều kiện (`Go có điều kiện` sang Phase 5 — xem mục 4)  
> **Phạm vi:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày cập nhật:** 21/12/2026

## 1. Mục tiêu và kết quả cần đạt

Xây thuật toán tìm đường đúng, có chứng minh/giải thích, kiểm thử độc lập và benchmark tái lập.

## 2. Điều kiện đầu vào và phụ thuộc

Graph Phase 3 đã nghiệm thu có điều kiện (`7fc9361`); có fixture, weight profiles và hợp đồng [`engine-api-contract.md`](../architecture/engine-api-contract.md). Lưu ý đầu vào: `engine/graph/pipeline.py` cần nối sang `data/processed/hoa-lac-topology-{nodes,edges}.geojson` ở đầu Phase 4, và `access-decisions.csv` vẫn giữ `unknown` (fail-closed) cho đến khi có bằng chứng E2/VNU.

Không được coi kế hoạch của phase trước là đầu ra đã nghiệm thu. Nếu đầu vào thiếu, chuyển task sang **Chờ đầu vào** hoặc **Cần xác minh** và ghi rõ phần việc bị ảnh hưởng.

## 3. Kế hoạch thao tác theo gói việc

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
- `engine/routing/dijkstra.*`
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
- `engine/routing/astar.*`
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

### 4.5 — Cài đặt thuật toán tăng tốc bắt buộc: hai chiều, ALT và CH

**Mục đích:** Hoàn thành T3: cài đặt và đánh giá bidirectional Dijkstra, ALT landmarks và Contraction Hierarchies; đây không phải tùy chọn.

**Dataset bắt buộc cho N2:** dùng cả OSM toàn thành phố Hà Nội hoặc TP.HCM và DIMACS 9th FLA weighted (distance/travel-time + coordinates) sau khi tải/kiểm định. Đây là hai bộ benchmark riêng, đều được yêu cầu trong đề. OSM Hòa Lạc tiếp tục là graph sản phẩm và benchmark ứng dụng địa phương, không bị thay thế. KONECT `dimacs9-FLA` và SNAP `roadNet-*` chỉ bổ sung topology/unweighted; không thay thế hai bộ dữ liệu N2.

**Các bước thực hiện**
1. Khóa graph snapshot, mode, objective, query set, hardware và commit.
2. Lưu riêng nguồn, license, URL, ngày tải, SHA-256, parser version, graph directedness, weight semantics và node/edge counts cho từng benchmark dataset.
3. Phân tầng query gần/xa, reachable/unreachable, component nhỏ/lớn và topology phức tạp.
4. Chạy warm-up và lặp nhiều lần; báo median/p95.
5. Đo preprocessing, query latency, node/edge visited, memory và index size.
6. Cài bidirectional Dijkstra và kiểm tra điểm gặp/điều kiện dừng bằng Dijkstra chuẩn.
7. Cài ALT với landmark selection, precomputed distances và lower bound theo bất đẳng thức tam giác.
8. Cài Contraction Hierarchies: node ordering, contraction, shortcut edges, preprocessing và upward-then-downward query.
9. Giữ Dijkstra làm chuẩn; từng thuật toán phải khớp cost trên cùng graph/query set.
10. Đo preprocessing, query latency, memory, settled nodes và index size; kiểm tra ngưỡng N2 cho CH.

**Đầu ra bắt buộc**
- Benchmark harness và query set
- Dataset manifest cho OSM city-wide, DIMACS 9th FLA, Hòa Lạc; KONECT/SNAP chỉ là dataset bổ sung
- `docs/reports/algorithm-benchmark-initial.md`
- Decision record

**Tiêu chí đạt**
- [ ] Cùng điều kiện so sánh.
- [ ] Preprocessing/query tách riêng.
- [ ] Kết quả đúng.
- [ ] Bidirectional Dijkstra, ALT và CH đều có implementation/tests.
- [ ] ALT lower-bound và CH shortcut/query correctness có chứng minh.
- [ ] Có báo cáo preprocessing/query/memory; kiểm tra N2.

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

### 4.7 — Time-dependent Dijkstra và điều kiện FIFO (T4)

**Các bước**
1. Định nghĩa departure-time edge traversal function và arrival function cho từng speed profile.
2. Chứng minh tính đúng của time-dependent Dijkstra dưới FIFO.
3. Tạo fixtures FIFO đúng và phản ví dụ FIFO vi phạm; giải thích vì sao label-setting không còn bảo đảm khi vi phạm.
4. So sánh route/arrival time với oracle trên time-expanded graph hoặc exhaustive small instances.
5. Báo rõ dữ liệu/profile là mô hình theo giờ, không phải traffic realtime.

**Tiêu chí đạt**
- [ ] T4 proof và counterexample tồn tại.
- [ ] FIFO được kiểm tra cho các profile dùng thực tế.
- [ ] Departure-time queries tái lập.

### 4.8 — Yen k shortest loopless paths (T5)

**Các bước**
1. Cài Yen trên directed weighted graph, dùng Dijkstra làm shortest-path subroutine.
2. Sinh spur paths/root paths, loại lặp node/cạnh và duy trì candidate ordering ổn định.
3. Chứng minh tính đúng và phân tích độ phức tạp theo đề.
4. Định nghĩa tiêu chí tuyến gần trùng (edge overlap hoặc chiều dài đoạn chung) tách biệt với điều kiện loopless.
5. Test k=1, không đủ k route, route trùng/overlap cao, graph disconnected và tie costs.

**Tiêu chí đạt**
- [ ] T5 proof/complexity có trong hồ sơ.
- [ ] Mỗi path loopless và khác biệt theo định nghĩa.
- [ ] F6 filtering deterministic, có giải thích ngưỡng.

### 4.9 — Transit routing bằng CSA (T6)

**Các bước**
1. Dùng CSA cho feed GTFS đã kiểm định; lựa chọn này đã được chốt ở Phase 0.
2. Sắp xếp connections theo giờ khởi hành và cài Connection Scan Algorithm; xử lý đúng service calendar, timezone, departure time, footpaths và transfers.
3. Chứng minh tính đúng của earliest-arrival theo giả thiết feed.
4. Dựng time-expanded graph trên dataset nhỏ làm oracle; đối chiếu kết quả itinerary.
5. Test walking access/egress, waiting, transfer, chuyến cuối ngày và ngày không có service.

**Tiêu chí đạt**
- [ ] CSA được tự cài đặt.
- [ ] T6 proof và time-expanded oracle tests đạt.
- [ ] Output giữ chặng đi bộ, xe buýt và transfers.

### 4.10 — Hình thức hóa Lean 4 theo M6

**Các bước**
1. Dùng định lý T2 về tính nhất quán của heuristic A* làm ứng viên M6 mặc định theo đề gốc. Nếu nhóm muốn hình thức hóa một định lý khác, phải xin giảng viên đồng ý trước và lưu quyết định.
2. Chốt phát biểu, giả thiết và mapping sang mô hình trong code.
3. Hình thức hóa theorem và proof trong Lean 4; không để sorry/admit hoặc axiom không được giải trình.
4. Chạy Lean check cục bộ và đưa lệnh vào CI ở Phase 7.
5. Ghi rõ phần nào đã hình thức hóa và phần nào vẫn là proof paper/code argument; không coi proof trên giấy thay thế cho Lean proof.

**Tiêu chí đạt**
- [ ] Có theorem và proof Lean 4 hoàn chỉnh.
- [ ] Không có sorry.
- [ ] Lệnh kiểm tra chạy tái lập.

### 4.11 — Cận dưới và độ khó của bài toán trung tâm (M7)

**Mục đích:** Đáp ứng M7 bằng một lập luận có mô hình tính toán, giả thiết và nguồn rõ ràng; không đưa ra tuyên bố lower-bound chung chung.

**Các bước**
1. Xác định chính xác bài toán/biến thể được phân tích (single-source shortest path, point-to-point query, preprocessing hay transit query), cách biểu diễn đầu vào và mô hình tính toán.
2. Tìm kết quả cận dưới/độ khó đã công bố phù hợp với chính biến thể và mô hình đó; ghi nguồn gốc, giả thiết và phạm vi áp dụng.
3. Chứng minh ít nhất một kết quả phù hợp, hoặc giải thích vì sao thuật toán mà nhóm cài đặt là tối ưu tiệm cận trong mô hình đã nêu. Không suy rộng lower bound trong một mô hình sang mô hình khác.
4. Phân biệt cận dưới lý thuyết với giới hạn thực nghiệm, và giải thích ảnh hưởng tới việc chọn Dijkstra, A*, ALT, CH, Yen hoặc CSA.
5. Nếu chưa tìm được kết quả có thể bảo vệ, đưa câu hỏi tới giảng viên và ghi rõ phần nào chưa chứng minh; không tự đặt cận dưới.

**Đầu ra**
- Mục “Cận dưới và độ khó” trong báo cáo.
- Phát biểu định lý/kết quả, giả thiết, nguồn và chứng minh hoặc lập luận tối ưu tiệm cận.
- Bảng nối kết luận lý thuyết với các phép đo thực nghiệm.

**Tiêu chí đạt**
- [ ] Xác định đúng bài toán và mô hình tính toán.
- [ ] Nêu đủ giả thiết và nguồn của kết quả được dùng.
- [ ] Có ít nhất một kết quả được chứng minh hoặc lập luận hợp lệ về tối ưu tiệm cận.
- [ ] Không trình bày kết quả benchmark như một chứng minh lower-bound.

## 4. Cổng nghiệm thu phase

**Quyết định: `Go có điều kiện` sang Phase 5 (21/12/2026).**

- [x] `4.1`–`4.4`, `4.6`–`4.11`: đã cài đặt tự viết `T1–T6` trong `engine/routing/` (`Dijkstra`, `A*`, `Bidirectional`, `ALT`, `CH`, `Time-dependent + FIFO`, `Yen k`, `CSA`), hợp đồng [`docs/architecture/algorithm-contract.md`](../architecture/algorithm-contract.md) & [`weight-objectives.md`](../architecture/weight-objectives.md), chứng minh [`dijkstra-correctness.md`](../proofs/dijkstra-correctness.md), [`astar-correctness.md`](../proofs/astar-correctness.md), [`m7-lower-bound.md`](../proofs/m7-lower-bound.md) và **Lean 4 `M6`** ([`engine/lean/AStarConsistency.lean`](../../engine/lean/AStarConsistency.lean), `LEAN_EXIT=0`, không `sorry`).
- [x] Kiểm chứng: `mypy scripts engine` (0 lỗi / 38 file), `pytest tests/routing --cov=engine.routing --cov-branch` (7 passed, **86% branch coverage** ≥ 85%), `lean engine/lean/AStarConsistency.lean` (`LEAN_EXIT=0`).
- [x] Điều kiện / blocker còn mở (không bịa số liệu, ghi tại [`docs/reports/benchmark-readiness.md`](../reports/benchmark-readiness.md)):
  1. Benchmark `N2`/`N3`/`N4` còn `BLOCKED`: thiếu DIMACS 9th FLA weighted (HTTP 404), chưa cài OSRM cục bộ, Hanoi GraphML 828 MB nằm ngoài Git, chưa dựng C++20 native engine cho `N2`.
  2. Graph sản phẩm Hòa Lạc vẫn có `0` cạnh `allowed` (`5.394` dòng `unknown`, fail-closed) chờ bằng chứng E2/VNU.
  3. `engine/graph/pipeline.py` chưa nối trực tiếp `hoa-lac-topology-{nodes,edges}.geojson`.
- [x] File phase và kế hoạch tổng thể đã cập nhật; quyết định **Go có điều kiện** sang Phase 5.
