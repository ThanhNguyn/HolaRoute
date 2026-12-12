# Phase 5 — Xây dựng dịch vụ định tuyến (API)

### Mục tiêu
Đưa bộ máy định tuyến thành dịch vụ có hợp đồng API ổn định để giao diện có thể gọi mà không phụ thuộc vào cấu trúc nội bộ của thuật toán.

### 5.1. Thiết kế API
- Chốt công nghệ backend phù hợp với gói thuật toán và thư viện GIS đã chọn.
- Định nghĩa API lấy metadata dữ liệu, tìm kiếm POI và yêu cầu định tuyến.
- Thông tin định tuyến gồm điểm đầu/cuối, phương tiện, tiêu chí tối ưu và tùy chọn cần thiết.
- Phản hồi gồm tuyến, khoảng cách, thời gian ước tính, các chặng, cảnh báo, thuật toán và phiên bản dữ liệu.
- Chuẩn hóa mã lỗi cho đầu vào sai, không snap được, không có tuyến, phương tiện chưa hỗ trợ và lỗi dữ liệu.

### 5.2. Xử lý điểm trên bản đồ
- Tìm nút/cạnh gần điểm người dùng chọn trong bán kính cho phép.
- Không snap xuyên qua rào chắn hoặc sang đường khác tầng.
- Kiểm tra điểm snap có thuộc đồ thị của phương tiện đang chọn.
- Trả cảnh báo khi điểm người dùng nằm ngoài vùng hỗ trợ hoặc gần lối vào chưa xác minh.

### 5.3. Hiệu năng và vận hành
- Nạp đồ thị/ chỉ mục theo phiên bản; không đọc lại toàn bộ dữ liệu ở mỗi yêu cầu.
- Có giới hạn đầu vào và xử lý truy vấn quá lâu.
- Ghi log thời gian, trạng thái, phiên bản dữ liệu và mã lỗi; không ghi dữ liệu cá nhân không cần thiết.
- Có endpoint kiểm tra tình trạng dịch vụ và phiên bản dữ liệu.
- Không đưa thông tin bí mật vào log.

### 5.4. Kiểm thử API
- Unit test cho schema và xử lý đầu vào.
- Integration test với đồ thị nhỏ và bộ dữ liệu kiểm thử.
- Kiểm tra phản hồi lỗi và các trường hợp không có tuyến.
- Kiểm tra API không trả về đường đi vi phạm hồ sơ phương tiện.

### Đầu ra
- `backend/` hoặc cấu trúc backend đã chọn.
- Tài liệu OpenAPI/Swagger.
- `tests/api/`
- `docs/architecture/api-contract.md`

### Tiêu chí hoàn thành Phase 5
- Giao diện có thể gọi API theo hợp đồng thống nhất.
- Phản hồi có đủ hình học và dữ liệu hiển thị.
- Lỗi được phân biệt rõ, không trả tuyến giả khi không tìm thấy đường.
- Có kiểm thử tự động cho luồng thành công và lỗi.

### Phụ thuộc và phân công
- Cần Phase 4 có giao diện gọi nội bộ ổn định.
- Agent phù hợp để triển khai API và kiểm thử.
- Có thể bắt đầu dựng khung API sớm, nhưng không khóa hợp đồng trước khi mô hình đồ thị và kết quả thuật toán ổn định.

---

> **Mã phase:** 05  
> **Trạng thái:** Chưa bắt đầu  
> **Nhánh chuẩn:** `plan/project-roadmap`  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày tách tài liệu:** 11/12/2026


---

## Phân rã công việc và cách thực thi

### Điều kiện đầu vào

Giao diện bộ định tuyến đã ổn định ở Phase 4, schema graph, danh sách POI và các lỗi miền nghiệp vụ đã xác định.

### Ma trận gói công việc

| Mã | Gói công việc | Cách triển khai cụ thể | Bằng chứng/đầu ra |
|---|---|---|---|
| 5.1 | **Thiết kế hợp đồng API** | Định nghĩa endpoint metadata, tìm POI, route; request gồm mode/objective/origin/destination; response có geometry, distance, ETA và warning. | OpenAPI; ví dụ JSON; bảng mã lỗi. |
| 5.2 | **Xử lý điểm trên bản đồ** | Snap trong bán kính có cấu hình; chặn snap qua rào chắn/tầng khác; kiểm tra mode và cảnh báo ngoài vùng. | Snap service; test barrier/level/out-of-area. |
| 5.3 | **Hiệu năng và vận hành** | Nạp graph một lần theo phiên bản; log thời gian và snapshot ID; giới hạn input/timeouts; health/version endpoint. | Service config; log schema; hướng dẫn chạy. |
| 5.4 | **Kiểm thử API** | Test schema, success/error, no route, unsupported mode và route không hợp lệ; test tích hợp với graph fixture. | API tests; báo cáo coverage; hợp đồng được khóa. |

### Trình tự thực hiện

Thiết kế OpenAPI → API metadata/POI/route → snap và xác thực mode → nạp graph theo phiên bản → kiểm thử và đo tải.

Thực hiện theo thứ tự trên. Chỉ chạy song song những việc không phụ thuộc chung một đầu ra chưa ổn định. Khi thay đổi schema, ranh giới, quy tắc access hoặc hợp đồng API, phải cập nhật tài liệu liên quan trước khi giao phần việc tiếp theo.

### Rủi ro và cách xử lý

1. API làm lộ cấu trúc nội bộ không ổn định của engine.
2. Snap điểm xuyên barrier hoặc qua tầng khác.
3. Tải graph ở mỗi request gây chậm.
4. Trả thời gian ước tính như giao thông thời gian thực.

### Hướng dẫn bàn giao cho tác nhân lập trình

Agent backend nhận engine interface đã duyệt; phải bổ sung OpenAPI, test request/response, error cases và health/version endpoint. Không tự sửa thuật toán cốt lõi trong task API.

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
