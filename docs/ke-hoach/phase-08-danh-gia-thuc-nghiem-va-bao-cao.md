# Phase 8 — Đánh giá thực nghiệm và hoàn thiện học thuật

> **Trạng thái:** Hoàn thành có điều kiện (`Go có điều kiện` sang Phase 9 — xem mục 4)  
> **Phạm vi:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày cập nhật:** 26/12/2026

## 1. Mục tiêu và kết quả cần đạt

Tạo kết quả có thể tái lập về tính đúng đắn, chất lượng dữ liệu và hiệu năng; đáp ứng rubric và bảo vệ được về mặt học thuật.

## 2. Điều kiện đầu vào và phụ thuộc

Phase 7 đã hợp nhất vào `main` (**PR #51**, `8d800e9`, `APPROVED`, `Go có điều kiện`). Gồm đủ: tích hợp GTFS `HOLAROUTE_GTFS_DIR`, `avoid_area` (`F3`), E2E (`tests/e2e/test_system_integration.py`), audit snapshot graph↔GIS của Thịnh (`route-validity-audit.md`, `graph-snapshot-consistency-audit.md`, `data/derived/snapshot-audit/`), và bộ `7.5` (`R3`) của Trí (`97%` branch coverage lõi, `mutmut` `98.9%` trên `transit.py`). Lưu ý đầu vào: `access-decisions.csv` vẫn giữ `unknown` (fail-closed), DIMACS 9th FLA URL gốc HTTP 404 (cần ghi rõ hoặc dùng mirror hợp lệ nếu có), OSRM chưa cài local.

Không được coi kế hoạch của phase trước là đầu ra đã nghiệm thu. Nếu đầu vào thiếu, chuyển task sang **Chờ đầu vào** hoặc **Cần xác minh** và ghi rõ phần việc bị ảnh hưởng.

## 3. Kế hoạch thao tác theo gói việc

### 8.1 — Ánh xạ rubric và thiết kế thí nghiệm

**Mục đích:** Đo đúng điều học phần yêu cầu.

**Các bước thực hiện**
1. Đối chiếu rubric với requirement traceability và xác định thí nghiệm/bằng chứng cho mỗi tiêu chí.
2. Tách câu hỏi: correctness, query speed, preprocessing, memory, data quality và ứng dụng Hòa Lạc.
3. Dùng OSM toàn khu đô thị ĐHQGHN tại Hòa Lạc làm dataset sản phẩm/đánh giá địa phương. Đồng thời bắt buộc chuẩn bị OSM toàn thành phố Hà Nội hoặc TP.HCM **và** DIMACS 9th cỡ khoảng 10^6 đỉnh cho N2; đây là yêu cầu ghi trực tiếp trong rubric, không phải lựa chọn bổ sung. Dùng DIMACS 9th FLA weighted với distance/travel-time/coordinates sau khi xác minh; KONECT FLA và SNAP roadNet chỉ là bộ topology/unweighted bổ sung, không thay thế dữ liệu bắt buộc.
4. Tạo query set có seed, chia nhóm theo khoảng cách, component, reachable/unreachable, mode/objective.
5. Khóa CPU/RAM/OS/runtime/compiler/commit/graph snapshot và tham số.
6. Viết protocol warm-up, repeat count, run order, outlier handling, timeout và raw output trước khi đo.
7. Định nghĩa giả thuyết kiểm tra; không viết kết luận trước.

**Đầu ra bắt buộc**
- OSM Hòa Lạc snapshot manifest cho sản phẩm/đánh giá địa phương.
- OSM city-wide Hà Nội hoặc TP.HCM + DIMACS 9th FLA manifests bắt buộc cho N2.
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
1. So sánh Dijkstra, A*, bidirectional Dijkstra, ALT và CH trên cùng static graph/query/mode/objective/hardware; đánh giá time-dependent Dijkstra và Yen bằng bộ kiểm chứng phù hợp với semantics của chúng.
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

### 8.5 — Chạy đủ bộ nghiệm thu N1–N4 và R8

**Các bước**
1. N1: tạo ít nhất 10^4 truy vấn ngẫu nhiên với seed cố định; tất cả thuật toán shortest-path phải khớp cost với Dijkstra; lưu query time và số đỉnh duyệt.
2. N2: benchmark OSM city-wide Hà Nội hoặc TP.HCM và DIMACS 9th khoảng 10^6 đỉnh; đo CH preprocessing, median query và speedup so với Dijkstra một chiều.
3. Giữ ngưỡng nguyên văn đề: preprocessing CH <15 phút, median query <5 ms, speedup ≥100×. Nếu không đạt, ghi số liệu thật, phân tích bottleneck và không tuyên bố đạt.
4. N3: chạy OSRM trên cùng OSM snapshot/query set; so route length, query time, preprocessing time và giải thích profile/restrictions khác nhau.
5. N4: chạy ít nhất 10^3 GTFS queries; CSA/RAPTOR phải khớp time-expanded Dijkstra.
6. R8: lặp benchmark; báo median/IQR, hardware/software, profiler, và ít nhất một vòng tối ưu có số liệu trước/sau.
7. Đính kèm raw CSV/JSON, command, commit, dataset snapshot, config và seed.

**Tiêu chí đạt**
- [ ] N1–N4 có kết quả tái lập và bằng chứng đầy đủ.
- [ ] Không thay đổi ngưỡng hoặc bỏ dataset khi kết quả không đạt.
- [ ] R8 có profiler và before/after optimization report.

## 4. Cổng nghiệm thu phase

**Quyết định: `Go có điều kiện` sang Phase 9 (26/12/2026).**

- [x] Đã hợp nhất đủ cả 4 PR vào `phase-8` (`f523f6f`):
  - **PR #56** (Thịnh): chuẩn bị & validate đủ 3 dataset thực nghiệm (**`DIMACS 9th FLA`**, **`OSM Hà Nội city-wide`**, **`GTFS Hà Nội AM`** + `benchmarks/queries/n4-gtfs-am.json`).
  - **PR #57** (Thành): `benchmark-methodology.md`, `defense-qa.md`, `academic-report-outline.md`.
  - **PR #58 & #59** (Trí): `benchmarks/run.py`, `N1` (`50.000/50.000` raw queries, `0` mismatch), `R8` (`ALTIndex reuse 21.68×`, `Dijkstra hot-path 1.23×`, `cProfile`), **Lean 4 `M6` (`LEAN_EXIT=0`, `Lean 4.37.1`, không `sorry`)**.
- [x] Kiểm chứng trên `phase-8` (`f523f6f`): `mypy scripts engine api benchmarks/run.py` (**0 lỗi / 52 file**), CI GitHub xanh ở tất cả PR #56/#57/#58/#59.
- [ ] Điều kiện mở (KHÔNG tuyên bố đạt ngưỡng trước khi đo xong):
  1. **`N2`:** **DIMACS 9th FLA distance ĐẠT đủ 3 ngưỡng nguyên văn** bằng engine C++20 `engine/native/n2_bench.cpp` (`1.070.376` nodes / `2.712.798` arcs; `seed=20261225`; `1.000` queries × `3` repeats; `0` mismatch; preprocess `140.117 s ≈ 2.34 phút < 15 phút`; median CH `1.1269 ms < 5 ms`; speedup `115.66× ≥ 100×` — nhóm `near` chỉ `49.37×`, `max=6.4009 ms`). **Còn mở:** OSM Hà Nội city-wide chưa chạy vì thiếu binary `hanoi-citywide.hrag`/`.hrwd` và engine C++ hiện chỉ đọc `DCSR`. Xem `benchmarks/results/raw/n2-dimacs9-fla-summary.json`, `docs/reports/algorithm-benchmark.md` §4.
  2. **`N3`:** chưa cài/chạy OSRM đối chứng.
  3. **`N4`:** **ĐÃ ĐẠT (`1.000/1.000`)** trên `wb-hanoi-2018-am` (`97.093` connections, `found=500`, `unreachable=500`, `reach_mismatch=0`, `oracle_mismatch=0`, `median=459.41 ms`, `IQR=27.99 ms`, `p95=1180.15 ms`) — xem `benchmarks/results/raw/n4-gtfs-am-summary.json`.
  4. **`5.394` dòng `access-decisions.csv`** vẫn giữ `unknown` (fail-closed) chờ E2/VNU.
