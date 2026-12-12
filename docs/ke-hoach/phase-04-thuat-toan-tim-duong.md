# Phase 4 — Phát triển và đánh giá thuật toán tìm đường

### Mục tiêu
Có thuật toán tìm đường đúng, giải thích được và đo được hiệu năng; so sánh thuật toán cơ sở với phương án tăng tốc dựa trên cùng dữ liệu và cùng bộ truy vấn.

### 4.1. Xác định bài toán và hợp đồng thuật toán
- Đầu vào: đồ thị theo phương tiện, nút nguồn, nút đích và tiêu chí tối ưu.
- Đầu ra: danh sách nút/cạnh, hình học tuyến, tổng trọng số, khoảng cách, thời gian ước tính và thống kê tìm kiếm.
- Định nghĩa xử lý khi không có đường đi, điểm đầu/cuối không thể snap hoặc vùng không hỗ trợ phương tiện.
- Định nghĩa cách tái dựng đường đi và kiểm tra tính hợp lệ của từng cạnh.

### 4.2. Thuật toán cơ sở
- Cài đặt Dijkstra làm mốc đúng đắn cho trọng số không âm.
- Cài đặt A* với heuristic phù hợp và chứng minh/kiểm tra tính không vượt quá chi phí thực tế.
- Có thể cài đặt tìm kiếm hai chiều nếu phù hợp để so sánh.
- Dùng cấu trúc dữ liệu phù hợp; đo số đỉnh/cạnh đã duyệt, thời gian truy vấn và bộ nhớ.
- Không chỉ dựa vào thư viện ngoài để thay thế phần thuật toán cốt lõi cần trình bày trong môn học.

### 4.3. Kiểm chứng tính đúng đắn
- Tạo đồ thị nhỏ có kết quả đúng biết trước.
- Kiểm tra đồ thị có đường, không có đường, điểm trùng, một chiều và trọng số bằng nhau.
- So sánh kết quả A* với Dijkstra trên cùng dữ liệu; mọi chênh lệch phải được điều tra.
- Kiểm tra tổng trọng số của đường trả về bằng tổng trọng số cạnh.
- Kiểm tra tuyến không chứa cạnh bị cấm hoặc trạng thái chưa được phép.

### 4.4. Thuật toán tăng tốc — chỉ chọn sau khi có số đo
- Đo hiệu năng thuật toán cơ sở trước.
- Đánh giá các lựa chọn như ALT (landmarks), bidirectional A* hoặc Contraction Hierarchies.
- Chỉ triển khai lựa chọn thực sự cải thiện hiệu năng trên dữ liệu và truy vấn đại diện.
- Ghi chi phí tiền xử lý, dung lượng chỉ mục, thời gian truy vấn và độ khó cập nhật khi OSM đổi.
- Giữ thuật toán cơ sở làm phương án đối chứng.

### 4.5. Hai tiêu chí tối ưu
- Ngắn nhất: tối thiểu hóa tổng chiều dài.
- Nhanh nhất: tối thiểu hóa tổng thời gian ước tính theo hồ sơ tốc độ.
- Cùng cặp điểm có thể cho hai tuyến khác nhau; kiểm tra ví dụ có thể tái lập.
- Không trộn hai tiêu chí thành một trọng số tùy ý nếu chưa có yêu cầu rõ ràng.

### Đầu ra
- `src/routing/` hoặc gói tương đương.
- `tests/routing/` gồm đồ thị mẫu và kiểm thử tính đúng đắn.
- `docs/architecture/routing-algorithms.md`
- `docs/reports/algorithm-benchmark-initial.md`

### Tiêu chí hoàn thành Phase 4
- Thuật toán trả về đường hợp lệ hoặc trạng thái không có đường rõ ràng.
- Kết quả A* được đối chiếu với thuật toán cơ sở.
- Có benchmark tái lập và phân tích độ phức tạp.
- Chọn được thuật toán mặc định và lý do chọn.
- Không có tuyên bố tăng tốc nếu chưa có kết quả đo hỗ trợ.

### Phụ thuộc và phân công
- Bắt buộc sau Phase 3.
- Agent có thể cài đặt thuật toán và kiểm thử.
- Trợ lý rà soát tính đúng đắn, thiết kế benchmark và diễn giải kết quả.
- Người dùng/nhóm cần hiểu và có khả năng giải thích thuật toán khi bảo vệ đề tài.

---

> **Mã phase:** 04  
> **Trạng thái:** Chưa bắt đầu  
> **Nhánh chuẩn:** `plan/project-roadmap`  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày tách tài liệu:** 11/12/2026


---

## Phân rã công việc và cách thực thi

### Điều kiện đầu vào

Đồ thị đã nghiệm thu của Phase 3, bộ fixture cố định và hợp đồng kết quả thuật toán.

### Ma trận gói công việc

| Mã | Gói công việc | Cách triển khai cụ thể | Bằng chứng/đầu ra |
|---|---|---|---|
| 4.1 | **Chốt hợp đồng thuật toán** | Định nghĩa đầu vào/đầu ra, no-path, snap lỗi, thống kê tìm kiếm và cách tái dựng/kiểm tra tuyến. | Interface; schema kết quả; mã lỗi chuẩn. |
| 4.2 | **Cài thuật toán cơ sở** | Dùng Dijkstra làm chuẩn với trọng số không âm; cài A* với heuristic phù hợp đơn vị và cận dưới được chứng minh. | Dijkstra/A*; unit tests; thống kê số đỉnh mở rộng. |
| 4.3 | **Kiểm chứng tính đúng đắn** | Tạo đồ thị mẫu; thử đường một chiều, nhiều đường bằng chi phí, không có đường, điểm trùng; so sánh với Dijkstra. | Bộ test; lập luận chứng minh; báo cáo sai khác. |
| 4.4 | **Đánh giá tăng tốc** | Đo trước; lựa chọn bidirectional, ALT hoặc CH chỉ khi có cải thiện thực tế; tính chi phí tiền xử lý và bộ nhớ. | Benchmark so sánh; quyết định thuật toán mặc định. |
| 4.5 | **Tách mục tiêu tối ưu** | Kiểm tra riêng ngắn nhất theo chiều dài và nhanh nhất theo thời gian ước tính; nêu giả định tốc độ. | Test phân biệt hai mục tiêu; ví dụ tái lập. |

### Trình tự thực hiện

Chốt hợp đồng → Dijkstra tham chiếu → A* → kiểm thử/chứng minh → benchmark cơ sở → chọn tăng tốc nếu có bằng chứng.

Thực hiện theo thứ tự trên. Chỉ chạy song song những việc không phụ thuộc chung một đầu ra chưa ổn định. Khi thay đổi schema, ranh giới, quy tắc access hoặc hợp đồng API, phải cập nhật tài liệu liên quan trước khi giao phần việc tiếp theo.

### Rủi ro và cách xử lý

1. Heuristic A* không admissible/consistent làm sai tuyến.
2. Trọng số âm hoặc đơn vị không thống nhất.
3. So sánh thuật toán trên bộ truy vấn khác nhau.
4. Tối ưu hóa trước khi có benchmark cơ sở.

### Hướng dẫn bàn giao cho tác nhân lập trình

Agent phải tách thuật toán khỏi thư viện GIS/UI, cung cấp test đồ thị nhỏ, giải thích độ phức tạp và đối chiếu mọi thuật toán mới với Dijkstra.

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
