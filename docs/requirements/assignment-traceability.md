# Ma trận truy nguyên yêu cầu

> **Phase:** 0 — Khởi tạo và chốt yêu cầu (task 0.1)
> **Nguồn chính:** [README HolaRoute](../../README.md), mục 2, 6, 7, 8 — bản tóm tắt Đề tài 18
> **Trạng thái:** **Chưa đối chiếu đề bài gốc.** Đề bài PDF và rubric đang thiếu; xem [source-documents.md](source-documents.md)
> **Ngày lập:** 12/12/2026

## 1. Giới hạn của bảng này

README tóm tắt Đề tài 18 thành các mã F1–F9, T1–T6, N1–N4. Đó là **nguồn thứ cấp**. Cho tới khi nhận được `DANH SÁCH BÀI TẬP LỚN.pdf` và rubric:

- Không dòng nào được đánh dấu "đã xác minh với đề bài".
- Các con số được giữ nguyên như README ghi, không làm tròn, không đổi đơn vị.
- Mức bắt buộc (bắt buộc / khuyến nghị / tùy chọn) là **suy luận từ cách viết của README**, phải xác nhận lại với rubric.
- Không thêm ngưỡng nghiệm thu mới. Ngưỡng chỉ đến từ đề bài/rubric hoặc quyết định có ghi decision record.

Ký hiệu trạng thái xác minh:

| Ký hiệu | Nghĩa |
|---|---|
| `secondary` | Chỉ có trong README/đặc tả nội bộ, chưa đối chiếu tệp gốc |
| `confirmed` | Đã đối chiếu tệp gốc, có số trang/mục và mã băm |
| `conflict` | Tệp gốc và README mâu thuẫn, đã có decision record |
| `pending` | Cần giảng viên/nhóm trả lời trước khi chốt |

## 2. Yêu cầu chức năng (nguồn: README mục 6)

| Mã | Yêu cầu | Mức bắt buộc | Phase sở hữu | Cách chứng minh | Xác minh |
|---|---|---|---|---|---|
| REQ-F-001 | Tải và tiền xử lý OSM của một quận/thành phố; dựng danh sách kề có hướng, lưu dạng nhị phân gọn. | Bắt buộc (suy luận) | 2, 3 | Script pipeline + manifest snapshot + kiểm tra schema/CRS + artifact graph có checksum | `secondary` |
| REQ-F-002 | Chọn điểm đi/đến trên bản đồ hoặc tìm kiếm địa chỉ; hiển thị đường đi, độ dài, thời gian dự kiến. | Bắt buộc (suy luận) | 5, 6 | API contract + E2E test + ảnh giao diện | `secondary` |
| REQ-F-003 | Bản đầu cho chọn đi bộ hoặc xe máy, mỗi mode có tập cạnh và quy tắc tiếp cận riêng; hỗ trợ tránh khu vực người dùng khoanh. | Bắt buộc (suy luận) | 3, 4, 6 | Access profile tests + route audit + ảnh UI vùng tránh | `secondary` |
| REQ-F-004 | Trực quan hóa vùng đỉnh đã duyệt của từng thuật toán. | Bắt buộc (suy luận) | 4, 6 | Search-stats trong response + lớp bản đồ + ảnh so sánh | `secondary` |
| REQ-F-005 | Định tuyến theo giờ khởi hành với hồ sơ tốc độ thay đổi theo thời điểm, gồm giờ cao điểm. | Chưa rõ | 4, 8 | Test FIFO + benchmark theo khung giờ + báo cáo giả định tốc độ | `pending` |
| REQ-F-006 | Đề xuất `k` đường thay thế không lặp, lọc tuyến gần trùng. | Chưa rõ (có thể khuyến nghị) | 4 | Test Yen + kiểm tra không lặp + ngưỡng tương đồng có công bố | `pending` |
| REQ-F-007 | Mở rộng: hành trình đi bộ – xe buýt khi có GTFS đáng tin cậy; hiển thị chuyển tuyến. | Tùy chọn/mở rộng | 10 | GTFS validation + so sánh CSA/RAPTOR với Dijkstra mở rộng thời gian | `secondary` |
| REQ-F-008 | Chọn ngắn nhất hoặc nhanh nhất độc lập với phương tiện. | Bắt buộc (suy luận) | 4, 5, 6 | API enum `mode`/`objective` tách biệt + test cùng mode khác objective | `secondary` |
| REQ-F-009 | Hiển thị trạng thái dữ liệu đường (đã xác minh, chỉ trên bản đồ tham chiếu, đang thi công, chưa xác minh); không tự coi chưa xác minh là hợp lệ. | Bắt buộc (suy luận) | 3, 6 | Trường `data_status` trên edge/route + cảnh báo UI + test unknown không vào route mặc định | `secondary` |

## 3. Thuật toán và chứng minh (nguồn: README mục 7)

| Mã | Thuật toán / nhiệm vụ | Mức bắt buộc | Phase sở hữu | Cách chứng minh | Xác minh |
|---|---|---|---|---|---|
| REQ-ALG-001 | Dijkstra với hàng đợi ưu tiên; chứng minh bất biến nhãn đã cố định; độ phức tạp `O((|V| + |E|) log |V|)`. | Bắt buộc (suy luận) | 4 | Cài đặt + `docs/proofs/dijkstra-correctness.md` + fixture đáp án biết trước | `secondary` |
| REQ-ALG-002 | A* với heuristic khoảng cách đường tròn lớn chia vận tốc tối đa; chứng minh nhất quán → chấp nhận được; A* trả đường ngắn nhất. | Bắt buộc (suy luận) | 4 | Cài đặt + `docs/proofs/astar-correctness.md` + property test | `secondary` |
| REQ-ALG-003 | Dijkstra hai chiều; ALT với điểm mốc; Contraction Hierarchies; chứng minh cận dưới ALT và tính đúng CH. | Chưa rõ | 4 | Cài đặt + chứng minh + benchmark đối chiếu Dijkstra | `pending` |
| REQ-ALG-004 | Dijkstra phụ thuộc thời gian; chứng minh đúng dưới FIFO; phản ví dụ khi FIFO vi phạm. | Chưa rõ | 4 | Cài đặt + proof + test phản ví dụ | `pending` |
| REQ-ALG-005 | Yen tìm `k` đường đi ngắn nhất không lặp; chứng minh và phân tích `O(k|V|(|E| + |V| log |V|))`. | Chưa rõ | 4 | Cài đặt + proof + fixture | `pending` |
| REQ-ALG-006 | CSA hoặc RAPTOR cho truy vấn đến sớm nhất; chứng minh và đối chiếu Dijkstra trên đồ thị mở rộng thời gian. | Tùy chọn/mở rộng | 10 | Cài đặt + proof + đối chiếu 10^3 truy vấn GTFS | `secondary` |

## 4. Tiêu chí nghiệm thu và đánh giá (nguồn: README mục 8)

Các con số dưới đây là **mục tiêu của đề bài**, không phải kết quả đã đạt. Giữ nguyên đơn vị và điều kiện.

| Mã | Tiêu chí định lượng / điều kiện | Mức bắt buộc | Phase sở hữu | Cách chứng minh | Xác minh |
|---|---|---|---|---|---|
| REQ-EVAL-001 | Trên **10^4 truy vấn ngẫu nhiên**, mọi thuật toán trả cùng độ dài đường đi với Dijkstra; báo cáo thời gian truy vấn và số đỉnh đã duyệt. | Bắt buộc (suy luận) | 8 | Benchmark log máy đọc được + bảng tổng hợp + query set cố định | `secondary` |
| REQ-EVAL-002 | Trên OSM toàn thành phố (Hà Nội hoặc TP. Hồ Chí Minh) và DIMACS khoảng **10^6 đỉnh**: CH preprocessing **< 15 phút**, truy vấn trung vị **< 5 ms**, nhanh hơn Dijkstra một chiều **ít nhất 100 lần**. | Chưa rõ (đề bài lưu ý cần lõi C++/Rust) | 4, 8 | Benchmark harness + hardware/compiler/version + dataset checksum | `pending` |
| REQ-EVAL-003 | So sánh với OSRM trên cùng dữ liệu OSM: độ dài, thời gian truy vấn, thời gian tiền xử lý; giải thích khác biệt (hồ sơ phương tiện, cấm rẽ…). | Chưa rõ | 8 | Báo cáo đối chứng + cấu hình OSRM + cùng snapshot | `pending` |
| REQ-EVAL-004 | Trên **10^3 truy vấn GTFS**, CSA/RAPTOR trùng kết quả Dijkstra trên đồ thị mở rộng theo thời gian. | Tùy chọn/mở rộng | 10 | Benchmark + feed version + validator report | `secondary` |

## 5. Yêu cầu sản phẩm và dữ liệu (quyết định nội bộ, không phải điều kiện chấm)

Các mục này do nhóm đặt để bảo vệ tính trung thực của sản phẩm. Chúng **không được trình bày như yêu cầu của đề bài**.

| Mã | Yêu cầu | Phase sở hữu | Cách chứng minh |
|---|---|---|---|
| REQ-PROD-001 | Sản phẩm là ứng dụng web bản đồ tìm đường; bản đầu bật đi bộ và xe máy. | 6, 9 | Demo chạy được + ảnh/video + hướng dẫn chạy |
| REQ-PROD-002 | Người dùng chọn mode và objective độc lập; không có tổ hợp mặc định ẩn. | 5, 6 | UI + API contract + E2E test |
| REQ-PROD-003 | Kết quả trả kèm `dataset_version`, `profile_version`, `algorithm`, `objective`, `estimated`, `warnings`, `provenance`. | 5 | Response schema + contract test |
| REQ-DATA-001 | Mọi snapshot có manifest: nguồn, URL, thời điểm truy xuất, phạm vi, license, attribution, SHA-256, tool version, known gaps. | 1, 2 | `data/metadata/*.json` + checksum |
| REQ-DATA-002 | Giữ raw OSM tags, element type/ID, version/timestamp khi có; không ghi đè dữ liệu nguồn. | 2 | Snapshot gốc + schema + test round-trip |
| REQ-DATA-003 | Access mơ hồ là `unknown`, fail-closed; unknown không vào tuyến mặc định. | 3 | Access evaluator tests + route audit |
| REQ-DATA-004 | Đường chỉ có trên quy hoạch 2019 mang `planned_2019`, không vào graph hiện trạng. | 1, 3 | Lớp riêng + test loại trừ |
| REQ-DATA-005 | Không commit dữ liệu thô/artifact lớn vào Git; chỉ commit script, schema, manifest, báo cáo, fixture nhỏ. | 0, 2 | `.gitignore` + kích thước repo + review PR |
| REQ-REPORT-001 | Báo cáo và trình bày đáp ứng mẫu của học phần. | 8, 9 | Báo cáo + slide, đối chiếu SRC-004 (đang thiếu) |

## 6. Việc phải làm khi nhận đề bài gốc

- [ ] Đối chiếu từng mã REQ-F/ALG/EVAL với số trang, câu chữ gốc; sửa mô tả nếu lệch.
- [ ] Xác nhận cột "Mức bắt buộc"; đổi `pending` thành kết luận có căn cứ.
- [ ] Xác nhận các ngưỡng 10^4, 10^6, 15 phút, 5 ms, 100 lần, 10^3 còn đúng và đủ điều kiện kèm theo.
- [ ] Bổ sung yêu cầu báo cáo/thuyết trình từ rubric.
- [ ] Cập nhật [acceptance-matrix.md](acceptance-matrix.md) và [open-questions.md](open-questions.md).
