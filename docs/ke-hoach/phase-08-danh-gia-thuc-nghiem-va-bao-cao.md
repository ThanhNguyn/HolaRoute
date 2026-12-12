# Phase 8 — Đánh giá thực nghiệm và hoàn thiện học thuật

### Mục tiêu
Tạo bằng chứng khoa học/kỹ thuật về tính đúng đắn, chất lượng dữ liệu và hiệu năng; đáp ứng yêu cầu môn học thay vì chỉ trình diễn giao diện.

### 8.1. Thiết kế thí nghiệm
- Đối chiếu lại rubric và yêu cầu chính thức của đề tài.
- Chọn các bộ dữ liệu phù hợp với yêu cầu môn học, bao gồm dữ liệu Hòa Lạc và bộ dữ liệu quy mô lớn nếu đề bài yêu cầu.
- Nếu cần dữ liệu thành phố, lựa chọn Hà Nội hoặc TP. Hồ Chí Minh theo khả năng lấy và xử lý dữ liệu.
- Nếu rubric yêu cầu DIMACS hoặc bộ dữ liệu chuẩn khác, thu thập đúng phiên bản và điều kiện giấy phép.
- Tạo tập truy vấn cố định, có nguồn gốc điểm đầu/cuối và phân bố trường hợp ngắn/dài.

### 8.2. Chỉ số đo
- Thời gian tiền xử lý.
- Thời gian truy vấn trung vị và phân vị cao.
- Số đỉnh/cạnh được duyệt hoặc số lần mở rộng.
- Bộ nhớ sử dụng và dung lượng dữ liệu/chỉ mục.
- Chi phí cập nhật khi snapshot thay đổi.
- Tỷ lệ truy vấn tìm được tuyến trên tập điểm hợp lệ.
- Độ đúng của chi phí tuyến so với thuật toán cơ sở.

### 8.3. So sánh thuật toán
- So sánh Dijkstra, A* và thuật toán tăng tốc đã chọn trên cùng dữ liệu, cùng truy vấn và cùng môi trường.
- Tách thời gian tiền xử lý khỏi thời gian truy vấn.
- Chạy nhiều lần, mô tả cách xử lý ngoại lệ và sai số đo.
- Không chọn lọc kết quả có lợi; công bố cả trường hợp thuật toán không cải thiện.
- Giải thích đánh đổi giữa tốc độ truy vấn, bộ nhớ, chi phí tiền xử lý và khả năng cập nhật.

### 8.4. Phân tích hạn chế
- Độ đầy đủ của OSM và độ mới của dữ liệu.
- Khác biệt giữa bản đồ hiện trạng VNU và tình hình tại thời điểm sử dụng.
- Giả định tốc độ và giới hạn của thời gian ước tính.
- Các cổng/đường chưa xác minh và khu vực không hỗ trợ.
- Những yếu tố không có dữ liệu như ùn tắc thời gian thực hoặc lịch trình xe buýt.

### Đầu ra
- `docs/reports/benchmark-methodology.md`
- `docs/reports/algorithm-benchmark.md`
- Bảng dữ liệu và biểu đồ kết quả tái lập được.
- Báo cáo môn học, slide và kịch bản trả lời câu hỏi.

### Tiêu chí hoàn thành Phase 8
- Mọi số liệu có cách đo, môi trường, bộ dữ liệu và tập truy vấn rõ ràng.
- So sánh công bằng trên cùng điều kiện.
- Kết luận bám sát bằng chứng và nêu hạn chế.
- Các yêu cầu bắt buộc trong rubric được ánh xạ tới phần báo cáo hoặc chức năng tương ứng.

### Phụ thuộc và phân công
- Cần Phase 4 có thuật toán đo được và Phase 7 có hệ thống ổn định.
- Agent có thể chạy benchmark và tạo bảng/biểu đồ theo phương pháp đã chốt.
- Trợ lý rà soát phương pháp, diễn giải kết quả và tính nhất quán của báo cáo.
- Người dùng/nhóm chịu trách nhiệm hiểu và trình bày kết quả trong buổi bảo vệ.

---

> **Mã phase:** 08  
> **Trạng thái:** Chưa bắt đầu  
> **Nhánh chuẩn:** `plan/project-roadmap`  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày tách tài liệu:** 11/12/2026


---

## Phân rã công việc và cách thực thi

### Điều kiện đầu vào

Thuật toán ổn định, hệ thống qua kiểm thử chính, rubric chính thức, dữ liệu/fixture có phiên bản và môi trường benchmark xác định.

### Ma trận gói công việc

| Mã | Gói công việc | Cách triển khai cụ thể | Bằng chứng/đầu ra |
|---|---|---|---|
| 8.1 | **Thiết kế thí nghiệm** | Ánh xạ rubric; chọn dataset Hòa Lạc và bộ dữ liệu quy mô lớn nếu bắt buộc; tạo truy vấn cố định và phân tầng độ khó. | Experiment plan; dataset manifest; query set. |
| 8.2 | **Xây công cụ đo** | Đo preprocess, median/p95 query latency, nodes/edges visited, memory, index size và success rate. | Benchmark harness; raw measurements; environment manifest. |
| 8.3 | **So sánh thuật toán** | Đối chiếu Dijkstra, A* và phương án tăng tốc trên cùng truy vấn/môi trường; tách preprocessing/query; chạy lặp. | Bảng/biểu đồ; phân tích đánh đổi; kết quả lặp. |
| 8.4 | **Phân tích hạn chế và viết báo cáo** | Nêu thiếu hụt OSM, cổng chưa xác minh, tốc độ giả định, không có traffic realtime/GTFS nếu thiếu. | Báo cáo; slide; danh sách câu hỏi bảo vệ. |

### Trình tự thực hiện

Ánh xạ rubric → đóng băng dataset/query → xây benchmark harness → chạy nhiều lần → phân tích → hoàn thiện báo cáo và slide.

Thực hiện theo thứ tự trên. Chỉ chạy song song những việc không phụ thuộc chung một đầu ra chưa ổn định. Khi thay đổi schema, ranh giới, quy tắc access hoặc hợp đồng API, phải cập nhật tài liệu liên quan trước khi giao phần việc tiếp theo.

### Rủi ro và cách xử lý

1. Benchmark không cùng dữ liệu/tham số khiến so sánh không công bằng.
2. Chỉ báo cáo kết quả tốt và bỏ các trường hợp thất bại.
3. Nhầm thời gian tiền xử lý với thời gian truy vấn.
4. Kết luận không khớp yêu cầu rubric.

### Hướng dẫn bàn giao cho tác nhân lập trình

Agent chỉ chạy benchmark theo kịch bản đã khóa, xuất dữ liệu máy đọc được và không tự viết kết luận học thuật từ một lần chạy. Mọi thay đổi môi trường phải được ghi lại.

Khi tạo yêu cầu cho agent, phải nêu rõ:
- Mã phase và mã gói công việc.
- Nhánh làm việc và đường dẫn được phép sửa.
- Phiên bản đầu vào/snapshot/schema/commit cụ thể.
- Tệp đầu ra cần tạo và tiêu chí kiểm thử.
- Những quyết định agent không được tự thay đổi.
- Yêu cầu cập nhật chính tài liệu phase này và nhật ký tổng thể trong PR.

### Danh sách kiểm tra trước khi đóng phase

- [ ] Tất cả gói công việc trong phase có trạng thái rõ ràng.
- [ ] Các đầu ra được tạo và liên kết từ tài liệu tổng thể.
- [ ] Tiêu chí nghiệm thu trong phần kế hoạch gốc đã được kiểm tra bằng bằng chứng.
- [ ] Các lỗi còn tồn tại được phân loại, có mức độ và hướng xử lý.
- [ ] Không có giả định chưa xác minh bị trình bày thành sự thật.
- [ ] Có quyết định Go / Go có điều kiện / No-Go và người chịu trách nhiệm.
- [ ] Cập nhật nhật ký và trạng thái phase ở tài liệu tổng thể.

### Nhật ký riêng của phase

| Ngày | Mã việc | Người thực hiện | Thay đổi | Bằng chứng/commit |
|---|---|---|---|---|
| 11/12/2026 | Khởi tạo tài liệu | Trợ lý | Tách nội dung phase từ roadmap tổng thể và bổ sung ma trận thực thi. | Nhánh `plan/project-roadmap` |
| — | — | — | — | — |

> **Trạng thái tại lúc tạo tài liệu:** Chưa bắt đầu. Tạo kế hoạch không đồng nghĩa với đã thực thi hoặc đã nghiệm thu công việc.
