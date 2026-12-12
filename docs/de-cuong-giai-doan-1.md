# Đề cương Giai đoạn 1 — HolaRoute

> **Học phần:** Toán rời rạc — Đề tài 18: *ViRoute — Tìm đường đô thị trên dữ liệu OpenStreetMap*
> **Nhóm:** D — 3 thành viên
> **Phạm vi sản phẩm, khảo sát và trình diễn:** toàn khu đô thị ĐHQGHN tại Hòa Lạc
> **Ngày lập:** 12/12/2026
> **Trạng thái:** Bản nháp để nhóm duyệt. Chưa có dữ liệu GIS, mã nguồn định tuyến hoặc kết quả benchmark nào được tải, chạy hay nghiệm thu trong tài liệu này.

## 1. Phát biểu bài toán

Xây dựng ứng dụng web bản đồ tìm đường cho khu đô thị ĐHQGHN tại Hòa Lạc trên dữ liệu OpenStreetMap (OSM). Với một truy vấn gồm điểm đi, điểm đến, phương tiện và tiêu chí tối ưu, hệ thống trả về tuyến đường, tổng chiều dài, thời gian ước tính, các bước đi và cảnh báo về độ tin cậy của dữ liệu.

Ba phương tiện ô tô, xe máy và đi bộ cùng thuộc bản đầu theo F3. Hệ thống cũng hỗ trợ tránh vùng người dùng khoanh, định tuyến theo giờ khởi hành (F5), tối đa `k` tuyến thay thế không lặp (F6) và hành trình đi bộ – xe buýt trên GTFS công khai (F7).

**Đầu vào:** ảnh đồ thị có hướng có trọng số của mạng đường, hồ sơ tiếp cận theo phương tiện, thời điểm khởi hành, vùng tránh và tham số `k`.

**Đầu ra:** một hoặc nhiều tuyến hợp lệ, mỗi tuyến gồm chuỗi cạnh, tổng trọng số, thời gian ước tính, số đỉnh đã duyệt, trạng thái dữ liệu của từng cạnh và metadata phiên bản dữ liệu/hồ sơ/thuật toán.

**Ngoài phạm vi bản đầu:** giao thông thời gian thực, dự báo ùn tắc, xe đạp, hub labeling và CRP. Các hướng này chỉ triển khai sau khi hoàn tất M/R/F/T/N.

## 2. Mô hình toán sơ bộ

Mạng đường là đồ thị có hướng `G = (V, E)`. Mỗi phương tiện `m ∈ {foot, motorcycle, motorcar}` có đồ thị con hợp lệ `G_m = (V_m, E_m, w_m)`; cạnh chỉ được đưa vào `G_m` khi quyền tiếp cận đã rõ và không rơi vào trạng thái `unknown`.

Với cạnh `e = (u, v)` có chiều dài `d(e) > 0` và tốc độ ước tính `v_m(e) > 0`:

- Ngắn nhất: `w_m(e) = d(e)`, cực tiểu `D(P) = Σ_e d(e)`.
- Nhanh nhất: `w_m(e) = d(e) / v_m(e)`, cực tiểu `T(P) = Σ_e w_m(e)`.
- Phụ thuộc thời gian: `w_m(e, θ)` là thời gian đi cạnh khi khởi hành lúc `θ`; arrival function phải thỏa FIFO trước khi dùng time-dependent Dijkstra.
- Tuyến thay thế: Yen sinh `k` đường đi không lặp theo trọng số đã chọn; lọc tuyến gần trùng bằng tiêu chí overlap xác định trước.
- Transit: walk–bus trên GTFS, tối thiểu thời điểm đến; CSA hoặc RAPTOR được đối chiếu với Dijkstra trên đồ thị mở rộng theo thời gian.

**Ánh xạ M1:**

| Đối tượng thực tiễn | Đối tượng toán học |
|---|---|
| Giao lộ, điểm nối, lối vào | Đỉnh `v ∈ V` |
| Đoạn đường có hướng | Cung `e = (u, v) ∈ E` |
| Loại phương tiện và quyền đi | Hồ sơ `m`, đồ thị con `G_m` |
| Chiều dài, tốc độ, thời gian | Trọng số `d(e)`, `v_m(e)`, `w_m(e, θ)` |
| Vùng tránh | Tập đỉnh/cung bị loại khỏi lần tìm kiếm |
| Truy vấn người dùng | Bộ `(s, t, m, objective, θ, avoid, k)` |

**Ràng buộc:** trọng số không âm; tôn trọng oneway và access; không dùng cạnh `unknown` trong tuyến mặc định; chỉ so sánh kết quả giữa các thuật toán trên cùng đồ thị, cùng bộ truy vấn và cùng đơn vị.

## 3. Kiến trúc phần mềm

Thiết kế tách lớp theo R2:

1. **Pipeline dữ liệu GIS:** tải snapshot, giữ raw OSM tags/source IDs, chuẩn hóa hình học, phân loại trạng thái, xuất adjacency/CSR và manifest.
2. **Thư viện lõi:** tự cài T1–T6 (Dijkstra, A*, bidirectional Dijkstra, ALT, CH, time-dependent Dijkstra, Yen, CSA/RAPTOR); NetworkX/OSRM chỉ làm oracle/đối chứng.
3. **Dịch vụ API:** FastAPI + Pydantic, nạp graph một lần theo lifespan, trả metadata và cảnh báo dữ liệu.
4. **Giao diện web:** React + TypeScript + MapLibre GL JS; hiển thị ba mode, objective, giờ khởi hành, `k` tuyến, hành trình transit và lớp trực quan hóa vùng đỉnh đã duyệt.
5. **Kiểm thử và benchmark:** pytest, oracle/differential tests, property-based tests, mutation test, benchmark có seed và cấu hình máy.

## 4. Kế hoạch dữ liệu

| Dataset | Vai trò | Phase xử lý | Ghi chú bắt buộc |
|---|---|---|---|
| OSM toàn khu đô thị ĐHQGHN Hòa Lạc | Sản phẩm, khảo sát, trình diễn, pipeline F1 | 1–3 | Boundary chưa xác minh; `way/923220611` chỉ là ứng viên |
| OSM toàn thành phố Hà Nội hoặc TP.HCM | Benchmark N2 và phương án chứng minh quy mô F1 (Q8) | 1–2 | Snapshot riêng, không trộn với dữ liệu Hòa Lạc |
| DIMACS 9th weighted (ví dụ `USA-road-d.FLA`) | Benchmark CH/N2 | 1–2, 8 | Tải đủ bộ file, lưu SHA-256 và kiểm tra header |
| GTFS công khai | F7/N4 walk–bus | 1–2 | Phải qua validator; không mặc định có GTFS nội khu Hòa Lạc |
| Bản đồ hiện trạng VNU, quy hoạch 2019 | Đối chiếu hiện trạng và lớp định hướng | 1 | Quy hoạch không chứng minh đường đã tồn tại |

Mọi snapshot có manifest gồm nguồn, URL, ngày truy cập, ngày dữ liệu, license, coverage, phiên bản, checksum và các bước tiền xử lý. Từ vựng trạng thái thống nhất: `osm_only`, `vnu_current_map`, `independently_verified`, `field_verified`, `under_construction`, `planned_2019`, `unknown`.

## 5. Kế hoạch thực hiện

| Giai đoạn | Nội dung chính | Yêu cầu |
|---|---|---|
| 0 | Đề cương, ma trận truy vết, phạm vi, câu hỏi mở, phân công | M1, R2/R9 planning |
| 1 | Boundary, OSM Hòa Lạc, OSM city-wide, DIMACS, GTFS, access audit | F1/F3/F5/F7, N2/N4 inputs, R5 |
| 2 | Pipeline GIS, dữ liệu chuẩn hóa, adjacency có hướng, manifest | F1, R4/R5 |
| 3 | Mô hình đỉnh/cạnh, ba hồ sơ, trọng số theo thời gian, transit | M1, F3/F5/F7, R2 |
| 4 | T1–T6, chứng minh, Lean 4 cho T2, phân tích độ phức tạp | M2/M3/M6/M7, R1 |
| 5 | API định tuyến road/transit, departure time, avoid-area, alternatives | F2/F3/F5/F6/F7 |
| 6 | UI bản đồ, ba mode, giờ khởi hành, `k` tuyến, transit, search trace | F2–F7, R6 |
| 7 | Integration/E2E, coverage ≥85%, property/mutation, CI và Lean check | R3/R9 |
| 8 | N1–N4, OSRM comparison, profiling, báo cáo học thuật | M3–M5, R8 |
| 9 | Đóng gói, demo, báo cáo, slide, phân công và khai báo AI | R4/R7 |
| 10 | Chỉ hướng mở rộng không bắt buộc sau khi M/R/F/T/N hoàn tất | Xe đạp, hub labeling, CRP |

## 6. Phân công đề xuất

Bảng dưới đây là **đề xuất**, chờ ba thành viên xác nhận. Mỗi nhóm yêu cầu có một owner chính và một reviewer khác.

| Thành viên | Vai trò | Owner chính | Reviewer |
|---|---|---|---|
| Nguyễn Tuấn Thành | Nhóm trưởng, điều phối | F2, F4, F6, R2, R6, R7, R9; đề cương/báo cáo | Nhóm dữ liệu và thuật toán |
| Nguyễn Quang Thịnh | Dữ liệu và GIS | F1, F3, F5, F7, N2/N4 datasets, R5; pipeline Phase 1–2 | Nhóm thuật toán và UI |
| Bùi Minh Trí | Thuật toán và benchmark | T1–T6, M2/M3/M6/M7, R1, R3, R8 | Nhóm dữ liệu và UI |

Nguyên tắc review: mọi thay đổi vào `main` đi qua PR có ít nhất một thành viên khác duyệt; lịch sử commit phản ánh đóng góp thực; không tự merge thay đổi boundary/access/schema/mode.

## 7. Rủi ro và câu hỏi mở

| Rủi ro / câu hỏi | Ảnh hưởng | Hướng xử lý |
|---|---|---|
| Boundary Hòa Lạc chưa xác minh | Toàn bộ snapshot và coverage lệch phạm vi | Xác minh ở Phase 1; không dùng `way/923220611` như boundary chính thức |
| Access ba mode thiếu bằng chứng | Tuyến có thể đi qua cổng đóng hoặc đường cấm | Audit Phase 1; fail-closed với `unknown`; ghi blocker công khai |
| Chưa chọn được GTFS phù hợp | F7/N4 bị chặn | Chạy validator, ưu tiên feed Việt Nam; fallback thành phố có GTFS mở |
| N2 vượt năng lực Python | Không đạt 15 phút/5 ms | Đo trước; chuyển hot path sang C++20 nếu cần; báo cáo số thật |
| Q1–Q8 chưa được giảng viên/nhóm chốt | Có thể hiểu sai phạm vi dữ liệu hoặc mức bắt buộc | Theo dõi trong Phase 0; không tuyên bố đã đáp ứng khi chưa chốt |

## 8. Cổng nghiệm thu Giai đoạn 1

- [ ] Đề cương được nhóm duyệt và nộp đúng hạn học phần.
- [ ] Ma trận M1–M7, R1–R9, F1–F7, T1–T6, N1–N4 có owner, phase và bằng chứng.
- [ ] Ba mode cùng bản đầu; F5/F6/F7 và T3–T6/N4 không bị đẩy sang Phase 10.
- [ ] Q1–Q8 có quyết định hoặc phương án dự phòng, owner và thời điểm chốt.
- [ ] Có quyết định Go/Go có điều kiện/No-Go và bàn giao Phase 1.

> Tài liệu này chỉ là kế hoạch. Không tick mục nào nếu chưa có đầu ra, quyết định hoặc bằng chứng tương ứng.
