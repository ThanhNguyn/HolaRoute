# Phase 9 — Đóng gói, triển khai và trình diễn

### Mục tiêu
Đưa dự án về trạng thái có thể cài đặt, chạy lại và trình diễn ổn định trên một môi trường xác định.

### 9.1. Đóng gói
- Chốt phiên bản runtime và phụ thuộc.
- Cung cấp tệp cấu hình mẫu, không chứa bí mật.
- Tạo lệnh chạy local một cách thống nhất.
- Tạo dữ liệu demo nhỏ có giấy phép và nguồn rõ ràng.
- Có bước kiểm tra dữ liệu/đồ thị đã nạp trước khi chạy server.

### 9.2. Triển khai
- Chọn nơi triển khai phù hợp với ngân sách và yêu cầu trình diễn.
- Tách frontend, backend và lưu trữ dữ liệu nếu cần.
- Cấu hình giới hạn tài nguyên, log và kiểm tra tình trạng dịch vụ.
- Có phương án chạy local/offline nếu mạng hoặc dịch vụ triển khai gặp lỗi.
- Không đưa dữ liệu thô lớn lên dịch vụ công khai khi chưa kiểm tra giấy phép và dung lượng.

### 9.3. Tài liệu sử dụng và bảo trì
- Hướng dẫn cài đặt và chạy.
- Hướng dẫn cập nhật snapshot OSM.
- Hướng dẫn dựng lại graph và benchmark.
- Mô tả nguồn dữ liệu, giấy phép, giới hạn và phạm vi hỗ trợ.
- Hướng dẫn xử lý lỗi thường gặp.

### 9.4. Kịch bản demo
- Chọn một số cặp điểm có thể xác minh.
- Chuẩn bị tình huống so sánh đi bộ/xe máy và ngắn nhất/nhanh nhất nếu dữ liệu cho phép.
- Chuẩn bị một ví dụ không có đường hoặc phương tiện không hỗ trợ để chứng minh hệ thống xử lý đúng.
- Chuẩn bị ảnh/chụp màn hình và phương án demo dự phòng.

### Đầu ra
- Phiên bản phát hành hoặc bản triển khai.
- `docs/INSTALL.md` hoặc hướng dẫn cài đặt tương đương.
- `docs/USER_GUIDE.md`
- `docs/DEMO.md`
- Thẻ phát hành và ghi chú phiên bản.

### Tiêu chí hoàn thành Phase 9
- Người khác có thể làm theo hướng dẫn để chạy hệ thống.
- Kịch bản demo chạy được từ đầu đến cuối.
- Có phương án dự phòng khi dịch vụ ngoài không hoạt động.
- Nguồn dữ liệu và giới hạn được công bố.

### Phụ thuộc và phân công
- Cần Phase 7 và Phase 8 hoàn thành hoặc có ngoại lệ được ghi rõ.
- Agent có thể chuẩn bị đóng gói, CI và tài liệu vận hành.
- Người dùng/nhóm duyệt bản demo cuối và nội dung trình bày.

---

> **Mã phase:** 09  
> **Trạng thái:** Chưa bắt đầu  
> **Nhánh chuẩn:** `plan/project-roadmap`  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày tách tài liệu:** 11/12/2026


---

## Phân rã công việc và cách thực thi

### Điều kiện đầu vào

Bản hệ thống tích hợp ổn định, test report, benchmark/report, dữ liệu demo có nguồn/giấy phép rõ và môi trường đích được chọn.

### Ma trận gói công việc

| Mã | Gói công việc | Cách triển khai cụ thể | Bằng chứng/đầu ra |
|---|---|---|---|
| 9.1 | **Đóng gói và khóa phiên bản** | Khóa runtime/dependencies; cấu hình mẫu; lệnh chạy local; kiểm tra graph đã nạp; dữ liệu demo nhỏ hợp lệ. | Release config; lockfiles; lệnh khởi động. |
| 9.2 | **Triển khai và phương án dự phòng** | Chọn môi trường theo chi phí; cấu hình frontend/backend; giới hạn tài nguyên; giữ phương án local/offline. | Deployment config; health check; runbook sự cố. |
| 9.3 | **Tài liệu sử dụng và bảo trì** | Viết cài đặt, chạy, cập nhật OSM snapshot, dựng graph, benchmark, license và troubleshooting. | INSTALL; USER_GUIDE; hướng dẫn bảo trì. |
| 9.4 | **Diễn tập kịch bản demo** | Chọn cặp điểm xác minh; demo mode/objective; ví dụ no-route/unsupported; chuẩn bị video/ảnh dự phòng. | DEMO.md; checklist diễn tập; release notes. |

### Trình tự thực hiện

Khóa phiên bản → đóng gói → cấu hình triển khai → kiểm thử cài mới → viết hướng dẫn → diễn tập demo.

Thực hiện theo thứ tự trên. Chỉ chạy song song những việc không phụ thuộc chung một đầu ra chưa ổn định. Khi thay đổi schema, ranh giới, quy tắc access hoặc hợp đồng API, phải cập nhật tài liệu liên quan trước khi giao phần việc tiếp theo.

### Rủi ro và cách xử lý

1. Thiếu dữ liệu lớn khi chạy bản phát hành.
2. Dịch vụ hosting/mạng ngoài không ổn định.
3. Hướng dẫn phụ thuộc máy phát triển ban đầu.
4. Demo dùng một tuyến chưa được xác minh.

### Hướng dẫn bàn giao cho tác nhân lập trình

Agent chuẩn bị đóng gói và tài liệu trong nhánh riêng; không thay đổi dữ liệu/thuật toán ở giai đoạn phát hành nếu không có bug được ghi nhận. Phải chứng minh cài mới trên môi trường sạch.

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
