# Phase 10 — Mở rộng sau phiên bản đầu (không chặn phát hành)

### Mục tiêu
Mở rộng sản phẩm sau khi lõi đi bộ/xe máy ổn định và có dữ liệu đáng tin cậy.

### 10.1. Ô tô
- Kiểm kê quyền lưu thông ô tô, điểm đón trả, bãi đỗ và hạn chế theo loại phương tiện.
- Bổ sung hồ sơ đồ thị riêng và kiểm thử các đường cấm/đường nội bộ.
- Chỉ bật trong vùng đã xác minh.

### 10.2. Xe đạp
- Kiểm tra quyền đi xe đạp, đường ưu tiên, bề mặt, cầu thang và các đoạn không thể đạp.
- Xây dựng trọng số/ưu tiên phù hợp, không dùng lại nguyên xi trọng số xe máy.

### 10.3. Xe buýt và giao thông công cộng
- Tìm nguồn tuyến, điểm dừng, lịch trình và dữ liệu GTFS nếu có.
- Xác minh dữ liệu còn hiệu lực và độ đầy đủ trước khi triển khai.
- Mô hình hóa thời gian chờ, chuyển tuyến, thời gian đi bộ tới điểm dừng và khung giờ hoạt động.
- Không dựng tuyến xe buýt từ ký hiệu trên bản đồ nếu không có lịch trình/nguồn vận hành xác thực.

### 10.4. Giao thông động và tính năng nâng cao
- Chỉ tích hợp thời gian thực nếu có nguồn dữ liệu hợp pháp, ổn định và có độ phủ phù hợp.
- Có thể đánh giá tuyến thay thế, ràng buộc tiếp cận và hồ sơ cá nhân khi thật sự cần.
- Đo lợi ích trước khi thêm tính năng làm tăng độ phức tạp.

### Điều kiện bắt đầu Phase 10
- Phiên bản đầu đã phát hành hoặc đạt trạng thái ổn định.
- Có bằng chứng dữ liệu cho phương tiện/tính năng mới.
- Có mục tiêu, tiêu chí nghiệm thu và nguồn lực riêng; không làm chậm các phase bắt buộc.

---

> **Mã phase:** 10  
> **Trạng thái:** Để sau — không chặn phát hành  
> **Nhánh chuẩn:** `plan/project-roadmap`  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày tách tài liệu:** 11/12/2026


---

## Phân rã công việc và cách thực thi

### Điều kiện đầu vào

Phiên bản đầu đã phát hành hoặc ổn định; có nhu cầu thực tế và dữ liệu đáng tin cậy cho từng phương tiện/tính năng.

### Ma trận gói công việc

| Mã | Gói công việc | Cách triển khai cụ thể | Bằng chứng/đầu ra |
|---|---|---|---|
| 10.1 | **Mở rộng ô tô** | Kiểm tra access theo ô tô, đường nội bộ, điểm đón trả, bãi đỗ, rào chắn và hạn chế theo loại xe. | Báo cáo dữ liệu ô tô; profile graph; test suite riêng. |
| 10.2 | **Mở rộng xe đạp** | Kiểm tra đường xe đạp, bề mặt, dốc, cầu thang và đoạn phải dắt xe; xây trọng số phù hợp. | Profile xe đạp; rule tests; tuyến thử được xác minh. |
| 10.3 | **Xe buýt và giao thông công cộng** | Tìm tuyến, stop, trip, calendar và GTFS; xác minh hiệu lực; mô hình hóa đi bộ tới stop, chờ và chuyển tuyến. | GTFS audit; transit graph; CSA/RAPTOR hoặc thuật toán được chọn; tests. |
| 10.4 | **Giao thông động và tính năng nâng cao** | Chỉ tích hợp nguồn realtime hợp pháp/ổn định; đánh giá tuyến thay thế, thời gian phụ thuộc giờ và ràng buộc bổ sung. | Đề xuất kỹ thuật; SLA/coverage nguồn; benchmark và quyết định tiếp tục. |

### Trình tự thực hiện

Đánh giá nhu cầu → kiểm chứng nguồn dữ liệu → mô hình hóa riêng từng phương tiện → triển khai thử → đánh giá → bật có kiểm soát.

Thực hiện theo thứ tự trên. Chỉ chạy song song những việc không phụ thuộc chung một đầu ra chưa ổn định. Khi thay đổi schema, ranh giới, quy tắc access hoặc hợp đồng API, phải cập nhật tài liệu liên quan trước khi giao phần việc tiếp theo.

### Rủi ro và cách xử lý

1. Bật phương tiện khi chưa xác minh quyền đường/cổng.
2. Dựng GTFS từ biểu tượng bản đồ mà không có lịch trình vận hành.
3. Gọi dữ liệu ước tính là traffic thời gian thực.
4. Mở rộng quá sớm làm chậm sản phẩm cơ bản.

### Hướng dẫn bàn giao cho tác nhân lập trình

Không giao agent làm mọi tính năng nâng cao cùng lúc. Mỗi phương tiện/tính năng là một đề xuất riêng, phải có nguồn dữ liệu và Go/No-Go riêng trước khi code.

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

> **Trạng thái tại lúc tạo tài liệu:** Để sau — không chặn phát hành. Tạo kế hoạch không đồng nghĩa với đã thực thi hoặc đã nghiệm thu công việc.
