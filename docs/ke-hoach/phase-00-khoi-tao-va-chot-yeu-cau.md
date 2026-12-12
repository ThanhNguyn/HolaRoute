# Phase 0 — Khởi tạo và chốt yêu cầu

### Mục tiêu
Biến ý tưởng đề tài thành yêu cầu có thể thực hiện và nghiệm thu; ngăn việc code trước khi hiểu đúng phạm vi và tiêu chí học thuật.

### 0.1. Chốt bài toán và phạm vi
- [x] Chọn tên dự án HolaRoute.
- [x] Chọn phạm vi địa lý: toàn khu đô thị ĐHQGHN tại Hòa Lạc.
- [x] Chọn định hướng định tuyến đa phương tiện.
- [x] Chốt phiên bản đầu ưu tiên đi bộ và xe máy.
- [x] Tách lựa chọn phương tiện khỏi tiêu chí ngắn nhất/nhanh nhất.
- [ ] Đối chiếu lại toàn bộ yêu cầu với đề bài và rubric chính thức của giảng viên.
- [ ] Chuyển các yêu cầu bắt buộc của môn học thành danh sách tiêu chí nghiệm thu riêng.

### 0.2. Chốt nguyên tắc dữ liệu và nghiên cứu
- [x] Phân biệt bản đồ hiện trạng VNU và bản đồ quy hoạch 2019.
- [x] Xác định OSM là nguồn hình học và thuộc tính đường chính cần kiểm tra.
- [x] Quy định không tự suy diễn quyền tiếp cận.
- [ ] Chốt chính sách ghi nguồn, phiên bản dữ liệu và lưu dữ liệu thô.
- [ ] Xác định các trường hợp cần hỏi người dùng để xác minh thực địa.

### 0.3. Chuẩn bị kho mã nguồn
- [x] Tạo repo `ThanhNguyn/HolaRoute`.
- [x] Có README mô tả mục tiêu và phạm vi.
- [x] Có tài liệu đặc tả định tuyến đa phương tiện.
- [x] Có tài liệu khảo sát sơ bộ bản đồ Hòa Lạc.
- [ ] Chốt cấu trúc thư mục sau khi thống nhất kiến trúc.
- [ ] Bổ sung quy tắc nhánh, PR, kiểm tra tự động và mẫu báo cáo lỗi.

### Đầu ra
- `README.md`
- `docs/dinh-tuyen-da-phuong-tien.md`
- `docs/khao-sat-ban-do-hoa-lac.md`
- `docs/KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md` (tài liệu này)

### Tiêu chí hoàn thành Phase 0
- Đề bài chính thức đã được đối chiếu, yêu cầu bắt buộc không bị bỏ sót.
- Phạm vi, phương tiện bản đầu và nguyên tắc dữ liệu được thống nhất.
- Có roadmap và tài liệu nguồn để người khác tiếp quản.
- Chưa cần triển khai sản phẩm ở phase này.

### Phụ thuộc và người thực hiện
- Trợ lý: tổng hợp và ghi tài liệu.
- Người dùng: cung cấp/đối chiếu đề bài chính thức nếu bản đang có chưa đầy đủ.
- Agent: có thể rà soát tài liệu và đề xuất thiếu sót; chưa giao xây dựng tính năng.

---

> **Mã phase:** 00  
> **Trạng thái:** Đang rà soát  
> **Nhánh chuẩn:** `plan/project-roadmap`  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày tách tài liệu:** 11/12/2026


---

## Phân rã công việc và cách thực thi

### Điều kiện đầu vào

Đề bài chính thức, rubric/tiêu chí chấm, quyết định phạm vi hiện tại và các tài liệu nền của repo.

### Ma trận gói công việc

| Mã | Gói công việc | Cách triển khai cụ thể | Bằng chứng/đầu ra |
|---|---|---|---|
| 0.1 | **Đối chiếu đề bài và phạm vi** | Lập bảng ánh xạ từng yêu cầu đề bài → phase → sản phẩm bàn giao → cách chứng minh; đánh dấu yêu cầu chưa rõ để hỏi giảng viên/nhóm. | Bảng truy vết yêu cầu; danh sách quyết định đã chốt. |
| 0.2 | **Chốt chính sách dữ liệu và nghiên cứu** | Ghi nguồn dữ liệu, ngày truy xuất, giấy phép, quy tắc phân biệt hiện trạng/quy hoạch và cách xử lý dữ kiện chưa xác minh. | Quy tắc dữ liệu; danh sách câu hỏi thực địa. |
| 0.3 | **Chuẩn bị kho mã nguồn và cộng tác** | Chốt cấu trúc thư mục vừa đủ, nhánh/PR, kiểm tra tự động, mẫu issue và quy tắc cập nhật kế hoạch. | Quy ước cộng tác; repo đủ tài liệu nền; kiểm tra CI cơ bản nếu phù hợp. |

### Trình tự thực hiện

Đối chiếu đề bài → khóa phạm vi → hoàn thiện chính sách dữ liệu → chuẩn hóa repo và quy tắc cộng tác.

Thực hiện theo thứ tự trên. Chỉ chạy song song những việc không phụ thuộc chung một đầu ra chưa ổn định. Khi thay đổi schema, ranh giới, quy tắc access hoặc hợp đồng API, phải cập nhật tài liệu liên quan trước khi giao phần việc tiếp theo.

### Rủi ro và cách xử lý

1. Thiếu rubric khiến nhóm làm nhiều tính năng nhưng bỏ sót yêu cầu bắt buộc.
2. Mở rộng phương tiện quá sớm làm tăng khối lượng dữ liệu và kiểm thử.
3. Các quyết định nằm trong hội thoại nhưng không được lưu vào repo.

### Hướng dẫn bàn giao cho tác nhân lập trình

Agent chỉ rà soát tài liệu, kiểm tra tính nhất quán và đề xuất thiếu sót. Không giao agent viết bộ định tuyến, tự đổi phạm vi hoặc tạo dữ liệu.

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

> **Trạng thái tại lúc tạo tài liệu:** Đang rà soát. Tạo kế hoạch không đồng nghĩa với đã thực thi hoặc đã nghiệm thu công việc.
