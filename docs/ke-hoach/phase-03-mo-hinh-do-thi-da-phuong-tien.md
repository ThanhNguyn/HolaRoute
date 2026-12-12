# Phase 3 — Xây dựng mô hình đồ thị đa phương tiện

### Mục tiêu
Chuyển dữ liệu GIS đã chuẩn hóa thành đồ thị có hướng có trọng số; tạo hồ sơ mạng riêng cho từng phương tiện, giải thích được vì sao một cạnh hợp lệ hoặc không hợp lệ.

### 3.1. Thiết kế cấu trúc đồ thị
- Định nghĩa đỉnh là giao lộ, điểm nối và điểm tiếp cận.
- Định nghĩa cạnh là đoạn có hướng, có hình học, độ dài, loại đường và thông tin truy nguyên.
- Quy định cách nối các đoạn tại giao điểm và xử lý cầu vượt/hầm bằng thuộc tính tầng/kết cấu.
- Thiết kế cách tách cạnh tại điểm giao, điểm vào và điểm cần snap.
- Tránh nối nhầm hai đường chỉ vì chúng giao nhau trên mặt phẳng nhưng khác tầng.

### 3.2. Tạo đồ thị có hướng
- Chuyển đường hai chiều thành hai cung nếu quy tắc cho phép.
- Chuyển đường một chiều thành cung đúng hướng cho phương tiện chịu điều kiện đó.
- Xử lý ngoại lệ một chiều theo phương tiện nếu nguồn có khai báo.
- Lưu quan hệ cạnh nguồn và hướng di chuyển để giải thích kết quả.

### 3.3. Bộ quy tắc tiếp cận theo phương tiện
- Xây dựng bộ phân loại riêng cho đi bộ và xe máy.
- Xét đồng thời loại đường, `access`, thẻ phương tiện, điều kiện, chiều đường, rào chắn và trạng thái xác minh.
- Mỗi cạnh cần có kết quả `allowed`, `prohibited`, `conditional` hoặc `unknown`, kèm mã lý do.
- Không biến `unknown` thành `allowed` một cách âm thầm.
- Những đoạn có quyền đi lại phụ thuộc giờ hoặc điều kiện chỉ đưa vào khi có cách biểu diễn và kiểm tra phù hợp; nếu không thì cần loại khỏi tuyến chính hoặc cảnh báo rõ.

### 3.4. Hồ sơ trọng số
- Trọng số ngắn nhất: chiều dài đoạn đường tính từ hình học trong CRS phù hợp.
- Trọng số nhanh nhất: chiều dài chia cho tốc độ ước tính theo mô hình được công bố.
- Ghi rõ nguồn/giả định tốc độ, giới hạn và mức độ không chắc chắn; không dùng tốc độ ước tính để tuyên bố có giao thông thời gian thực.
- Xử lý các đoạn không có tốc độ phù hợp bằng quy tắc bảo thủ và có thể giải thích.
- Tách dữ liệu trọng số khỏi hình học và quyền tiếp cận để có thể thay đổi mô hình mà không tải lại OSM.

### 3.5. Chẩn đoán và trực quan hóa đồ thị
- Tính số đỉnh/cạnh, thành phần liên thông và bậc đỉnh.
- Tìm đỉnh/cạnh cô lập, đoạn quá ngắn/dài bất thường và cụm bị tách.
- Vẽ lớp kiểm tra các cạnh được phép, bị cấm và chưa rõ theo từng phương tiện.
- Lập danh sách lỗi cần sửa trong dữ liệu hoặc quy tắc.

### Đầu ra
- `src/graph/` hoặc gói tương đương chứa bộ dựng đồ thị.
- `docs/architecture/graph-model.md`
- `docs/reports/graph-diagnostics.md`
- Các tệp đồ thị theo phương tiện hoặc định dạng lưu trữ đã chọn.

### Tiêu chí hoàn thành Phase 3
- Đồ thị giữ được chiều lưu thông và phân biệt phương tiện.
- Mỗi cạnh truy nguyên được về dữ liệu nguồn.
- Bộ kiểm thử bao phủ các trường hợp một chiều, đường cấm, đường đi bộ, cổng, cầu vượt và dữ liệu thiếu.
- Có báo cáo liên thông và giải thích được các cụm không kết nối.
- Không còn lỗi topology nghiêm trọng chưa được phân loại.

### Phụ thuộc và phân công
- Bắt buộc sau Phase 2.
- Agent có thể triển khai bộ dựng đồ thị và unit test.
- Trợ lý rà soát logic tiếp cận, trường hợp biên và tính nhất quán với bằng chứng Phase 1.

---

> **Mã phase:** 03  
> **Trạng thái:** Chưa bắt đầu  
> **Nhánh chuẩn:** `plan/project-roadmap`  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày tách tài liệu:** 11/12/2026


---

## Phân rã công việc và cách thực thi

### Điều kiện đầu vào

Dữ liệu GIS đã chuẩn hóa của Phase 2, quy tắc tiếp cận đã rà soát và fixture kiểm thử nhỏ.

### Ma trận gói công việc

| Mã | Gói công việc | Cách triển khai cụ thể | Bằng chứng/đầu ra |
|---|---|---|---|
| 3.1 | **Thiết kế mô hình đồ thị** | Chốt node, edge, geometry, source IDs, direction, access state, reason codes và liên kết đến đối tượng nguồn. | Tài liệu graph model; schema đồ thị. |
| 3.2 | **Dựng topology và đồ thị có hướng** | Tách cạnh tại nút giao/điểm vào; xử lý bridge/tunnel/layer; sinh cung theo oneway và ngoại lệ phương tiện. | Graph builder; kiểm thử topology và chiều đường. |
| 3.3 | **Xây dựng hồ sơ tiếp cận theo phương tiện** | Tạo profile đi bộ và xe máy; xử lý thẻ tổng quát/thẻ cụ thể/conditional/barrier; lưu lý do giữ hoặc loại cạnh. | Access evaluator; test cases; báo cáo cạnh unknown. |
| 3.4 | **Tách hồ sơ trọng số** | Định nghĩa length cho ngắn nhất và estimated_time cho nhanh nhất; tách khỏi hình học và quyền tiếp cận. | Weight profiles; tài liệu giả định tốc độ và đơn vị. |
| 3.5 | **Chẩn đoán và trực quan hóa** | Tính thành phần liên thông, bậc đỉnh, cạnh cô lập và hiển thị trạng thái cạnh theo mode. | Graph diagnostics; bản đồ kiểm tra; danh sách lỗi topology. |

### Trình tự thực hiện

Định nghĩa node/edge → dựng topology và tách cạnh → áp dụng hướng → bộ lọc phương tiện → trọng số → chẩn đoán.

Thực hiện theo thứ tự trên. Chỉ chạy song song những việc không phụ thuộc chung một đầu ra chưa ổn định. Khi thay đổi schema, ranh giới, quy tắc access hoặc hợp đồng API, phải cập nhật tài liệu liên quan trước khi giao phần việc tiếp theo.

### Rủi ro và cách xử lý

1. Nối nhầm hai đường giao nhau ở cầu vượt/hầm khác tầng.
2. Tạo cạnh hai chiều cho đường một chiều.
3. Biến unknown thành allowed hoặc áp dụng sai thứ tự thẻ.
4. Tính trọng số trên CRS địa lý gây sai lệch.

### Hướng dẫn bàn giao cho tác nhân lập trình

Agent nhận schema Phase 2 và bảng access rules đã duyệt. Cần fixture nhỏ minh họa giao lộ, cầu vượt, barrier, oneway, foot-only và motor-vehicle restrictions.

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
