# Phase 10 — Hướng mở rộng sau khi hoàn thành yêu cầu bắt buộc

> **Trạng thái:** Không bắt buộc; không nằm trên đường găng nghiệm thu đề tài.  
> **Điều kiện vào:** Toàn bộ M1–M7, R1–R9, F1–F7, T1–T6 và N1–N4 đã hoàn thành hoặc có ngoại lệ được giảng viên chấp thuận.  
> **Nguồn chuẩn:** [Phase 0 — Ma trận truy vết và phạm vi](phase-00-khoi-tao-va-chot-yeu-cau.md).

## 1. Mục tiêu và kết quả cần đạt

Chỉ triển khai các hướng mở rộng ngoài yêu cầu bắt buộc của Đề tài 18. Phase này không phải nơi trì hoãn các chức năng hoặc thuật toán bắt buộc.

Các hướng từ đề gốc gồm:
- Hub labeling bằng nhãn mốc có cắt tỉa (pruned landmark labeling), nghiên cứu truy vấn cỡ microsecond và đánh đổi bộ nhớ.
- Customizable Route Planning (CRP), nghiên cứu cập nhật trọng số theo tình trạng giao thông trong vài giây mà không tiền xử lý lại toàn bộ.

Xe đạp và các cải tiến sản phẩm khác là phần bổ sung của nhóm, không phải yêu cầu F/T/N.

## 2. Điều kiện đầu vào và phụ thuộc

- Bản đầu đã có ô tô, xe máy, đi bộ cùng một release theo F3.
- F5 time-dependent routing, F6 Yen k alternatives và F7 GTFS walk–bus đã hoàn thành.
- T1–T6 đã có implementation, proofs/tests; M6 Lean 4 đã được kiểm tra tự động.
- N1–N4 và R8 có báo cáo tái lập; R3/R9 có bằng chứng.
- Hồ sơ nộp, demo và slide theo mục 1.6 đã sẵn sàng.

Không bắt đầu Phase 10 để bù cho bất kỳ yêu cầu bắt buộc nào còn thiếu.

## 3. Phạm vi và quyết định không được tự ý thay đổi

- Không chuyển ô tô, xe máy, đi bộ, F5, F6, F7 hoặc T1–T6 sang Phase 10.
- Không giảm ngưỡng N1–N4 để lấy thời gian làm hướng mở rộng.
- Không coi traffic realtime là điều kiện thay thế cho F5 speed profile theo giờ.
- Giữ dataset, query set, hardware và baseline cố định khi so sánh cải tiến.
- Mọi cải tiến phải có decision record, số đo trước/sau và mô tả chi phí vận hành.

## 4. Kế hoạch thao tác theo gói việc

### 10.1 — Mở rộng xe đạp (tùy chọn của nhóm)

**Mục đích:** Bổ sung một profile xe đạp riêng mà không làm ảnh hưởng ba profile bắt buộc.

**Các bước thực hiện**
1. Kiểm tra bicycle, oneway:bicycle, cycleway, surface, smoothness, tracktype, incline, steps và barriers.
2. Phân loại được đạp, phải dắt, cấm và unknown.
3. Thiết kế weight riêng nếu dữ liệu dốc/bề mặt đủ; công bố giả định.
4. Không coi steps là edge đạp được; nếu hỗ trợ dắt xe thì biểu diễn cost/trạng thái riêng.
5. Xây bike graph và tests riêng; kiểm tra ngoại lệ một chiều theo xe đạp.
6. Thử các tuyến qua shared path, cầu thang, đường đất, dốc và footway.

**Đầu ra**
- Bike access profile và weight profile.
- Bộ tests riêng.
- Báo cáo coverage/unknown cho bike.

**Tiêu chí đạt**
- [ ] Không dùng profile xe máy thay cho xe đạp.
- [ ] Trạng thái dắt xe được phân biệt.
- [ ] Giả định về bề mặt/dốc được công khai.
- [ ] Ba profile bắt buộc không bị ảnh hưởng.

### 10.2 — Hub labeling

**Mục đích:** Nghiên cứu phương pháp nhãn mốc có cắt tỉa để giảm query latency so với CH/ALT.

**Các bước thực hiện**
1. Chọn dataset và query workload đã dùng trong Phase 8; khóa graph snapshot và weight semantics.
2. Nghiên cứu phương pháp pruned landmark labeling và cách xây nhãn cho directed weighted graph.
3. Cài đặt prototype và kiểm tra exact distance/path answers với Dijkstra.
4. Đo preprocessing time, label size/memory, median/IQR query latency và tốc độ truy vấn.
5. Đối chiếu với Dijkstra, ALT và CH trên cùng hardware/query set.
6. Phân tích rõ lợi ích truy vấn và chi phí lưu trữ/cập nhật.

**Đầu ra**
- Prototype hub labeling.
- Correctness tests.
- Benchmark và memory trade-off report.

**Tiêu chí đạt**
- [ ] Kết quả đúng so với Dijkstra.
- [ ] Có số liệu query latency và memory.
- [ ] Không dùng kết quả microsecond nếu phép đo không đủ độ phân giải/tái lập.

### 10.3 — Customizable Route Planning (CRP)

**Mục đích:** Nghiên cứu cập nhật trọng số mà không preprocessing lại toàn bộ khi traffic weights thay đổi.

**Các bước thực hiện**
1. Xác định nguồn dữ liệu/giả định cho các metric thay đổi; không tự gọi dữ liệu mô phỏng là realtime.
2. Chọn graph partition và metric customization strategy.
3. Cài prototype và kiểm tra exactness với Dijkstra trên các metric khác nhau.
4. Đo thời gian customization, query latency, bộ nhớ và mức thay đổi route.
5. So sánh với CH/ALT và time-dependent baseline của Phase 4.
6. Đánh giá khả năng cập nhật trong vài giây và giới hạn của dữ liệu đầu vào.

**Đầu ra**
- CRP prototype.
- Metric update fixtures.
- Benchmark customization/query.

**Tiêu chí đạt**
- [ ] Kết quả route đúng với oracle.
- [ ] Có số liệu preprocessing/customization/query/memory riêng.
- [ ] Phân biệt rõ input realtime và speed profile mô hình.

### 10.4 — Giao thông realtime và cải tiến ngoài rubric (nếu có)

**Mục đích:** Thử tích hợp dữ liệu vận hành trực tiếp chỉ khi nguồn hợp lệ và có lợi ích đo được. Đây là mở rộng, không thay thế F5.

**Các bước thực hiện**
1. Xác định nguồn cụ thể: speed by time, road closures hoặc congestion; ghi owner, license, coverage, frequency, latency, timestamp và SLA.
2. Đánh giá độ tin cậy và độ mới của feed; quy định stale-data threshold.
3. Thiết kế map matching tới graph edges, confidence và cơ chế phát hiện dữ liệu cũ.
4. Có fallback về F5 estimated speed profiles khi provider lỗi; UI phải phân biệt realtime và estimate.
5. Đo lợi ích, latency, privacy và chi phí phụ thuộc provider.
6. Thử trên phạm vi nhỏ và lập decision record trước khi tích hợp toàn vùng.

**Đầu ra**
- Feed evaluation/permission record.
- Map-matching prototype nếu feed hợp lệ.
- Stale-data/fallback tests.
- Before/after report.

**Tiêu chí đạt**
- [ ] Nguồn và license rõ.
- [ ] Realtime không bị nhầm với estimate.
- [ ] Có stale-data fallback.
- [ ] Lợi ích được đo.

## 5. Trình tự thực hiện

1. Mở rộng xe đạp nếu nhóm chọn làm.
2. Hub labeling.
3. Customizable Route Planning.
4. Giao thông realtime/cải tiến khác nếu nguồn và thời gian cho phép.

Các mục có thể được bỏ qua mà không ảnh hưởng việc hoàn thành bài tập lớn.

## 6. Cổng nghiệm thu phase

Chỉ đóng Phase 10 khi từng hướng mở rộng đã có implementation/test/report và không làm suy giảm kết quả của baseline bắt buộc.

Trước khi kết thúc:
- [ ] Các hướng đã làm có decision record và link bằng chứng.
- [ ] Benchmark dùng điều kiện so sánh công bằng.
- [ ] Không thay đổi hoặc làm sai lệch kết quả N1–N4.
- [ ] Hồ sơ chính của bài tập lớn vẫn tái lập được.

## 7. Rủi ro trọng yếu và cách phản ứng

| Rủi ro | Dấu hiệu | Cách xử lý |
|---|---|---|
| Lấn át yêu cầu bắt buộc | Phase 10 bắt đầu khi N/M/F/T còn thiếu | Dừng mở rộng, quay lại phase còn thiếu. |
| Dữ liệu realtime không có license/freshness | Feed không rõ nguồn hoặc cũ | Không tích hợp; giữ profile estimate. |
| Benchmark không công bằng | Khác snapshot/query/hardware | Chạy lại cùng điều kiện và ghi manifest. |
| Chi phí bộ nhớ quá cao | Hub labels vượt giới hạn | Báo trade-off; không thay baseline. |

## 8. Phân công và bàn giao

Vai trò owner/reviewer do nhóm phân công theo năng lực. Mỗi hướng mở rộng phải có owner, reviewer, test, benchmark và evidence; không ảnh hưởng lịch sử đóng góp của các thành viên.

## 9. Nhật ký thực thi riêng

| Ngày | Task | Người làm | Trạng thái | Evidence |
|---|---|---|---|---|
| — | — | — | Chưa bắt đầu | — |
