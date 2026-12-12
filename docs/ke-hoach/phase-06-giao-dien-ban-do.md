# Phase 6 — Xây dựng giao diện bản đồ

### Mục tiêu
Tạo giao diện web dễ dùng, ưu tiên bản đồ và giúp người dùng hiểu được vì sao tuyến đường được đề xuất.

### 6.1. Thiết kế luồng sử dụng
- Bản đồ là vùng hiển thị chính.
- Có điều khiển điểm đi, điểm đến, tìm kiếm địa điểm và chọn trực tiếp trên bản đồ.
- Chọn phương tiện riêng: đi bộ, xe máy.
- Chọn mục tiêu riêng: ngắn nhất, nhanh nhất.
- Có nút đổi điểm đi/đến và xóa hành trình.
- Không hiển thị hoặc cho chọn chế độ chưa được hỗ trợ như thể nó đang hoạt động.

### 6.2. Hiển thị tuyến và thông tin
- Vẽ tuyến và phân biệt điểm bắt đầu, kết thúc, điểm trung gian.
- Hiển thị khoảng cách, thời gian ước tính và các chặng rẽ.
- Hiển thị cảnh báo khi dữ liệu có đoạn chưa chắc chắn hoặc phương tiện không được hỗ trợ.
- Có chú giải bản đồ, POI và trạng thái tải dữ liệu.
- Cho phép xem tuyến thay thế nếu backend hỗ trợ và dữ liệu đủ tin cậy.

### 6.3. Trạng thái và khả năng sử dụng
- Thiết kế trạng thái đang tải, không tìm thấy tuyến, lỗi dịch vụ, ngoài vùng hỗ trợ và dữ liệu chưa sẵn sàng.
- Hỗ trợ màn hình nhỏ và thao tác cảm ứng.
- Không để panel che khuất bản đồ hoặc làm mất khả năng chọn điểm.
- Đảm bảo màu tuyến và nhãn dễ đọc, có phân biệt không chỉ dựa vào màu.

### 6.4. Kết nối API
- Viết lớp gọi API tách khỏi thành phần giao diện.
- Xử lý hủy yêu cầu cũ khi người dùng đổi điểm hoặc phương tiện.
- Đồng bộ URL/trạng thái nếu phù hợp để có thể chia sẻ kịch bản demo.
- Không đặt logic quyền tiếp cận hoặc thuật toán định tuyến trong frontend.

### Đầu ra
- `frontend/` hoặc cấu trúc giao diện đã chọn.
- Tài liệu luồng tương tác và ảnh chụp màn hình.
- Bộ kiểm thử thành phần/luồng giao diện.

### Tiêu chí hoàn thành Phase 6
- Người dùng có thể chọn điểm, phương tiện, tiêu chí và xem kết quả từ API.
- Các trạng thái lỗi/không hỗ trợ được thể hiện rõ.
- Không có dữ liệu demo giả được trình bày như tuyến thực tế.
- Giao diện hoạt động trên màn hình máy tính và điện thoại.

### Phụ thuộc và phân công
- Có thể thiết kế khung UI trong lúc Phase 5 hoàn thiện, nhưng tích hợp thật cần hợp đồng API ổn định.
- Agent giao diện có thể làm song song với agent backend sau khi thống nhất schema API.
- Trợ lý/người dùng duyệt demo và ảnh chụp trước khi mở rộng thiết kế.

---

> **Mã phase:** 06  
> **Trạng thái:** Chưa bắt đầu  
> **Nhánh chuẩn:** `plan/project-roadmap`  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày tách tài liệu:** 11/12/2026


---

## Phân rã công việc và cách thực thi

### Điều kiện đầu vào

Luồng người dùng đã thống nhất, mock/demo giao diện được duyệt, hợp đồng API Phase 5 và style bản đồ/POI.

### Ma trận gói công việc

| Mã | Gói công việc | Cách triển khai cụ thể | Bằng chứng/đầu ra |
|---|---|---|---|
| 6.1 | **Thiết kế luồng sử dụng** | Thiết kế bản đồ làm vùng chính; điểm đi/đến, tìm kiếm, chọn trên bản đồ, đổi điểm và xóa hành trình. | Luồng UX; wireframe; ảnh demo để duyệt. |
| 6.2 | **Hiển thị tuyến và thông tin** | Vẽ tuyến, marker, chặng rẽ, khoảng cách, ETA, cảnh báo, POI và chú giải dữ liệu. | Map layers; route panel; legend. |
| 6.3 | **Trạng thái và khả năng sử dụng** | Thiết kế loading/no route/error/out-of-area/unsupported; responsive; cảm ứng; khả năng đọc và không dựa riêng vào màu. | Bộ trạng thái UI; kiểm tra desktop/mobile. |
| 6.4 | **Kết nối API** | Tách lớp client; hủy request cũ; đồng bộ trạng thái chọn; không đặt graph logic ở frontend. | API client; integration tests; bản demo hoàn chỉnh. |

### Trình tự thực hiện

Phác luồng → dựng demo/screenshot → duyệt → triển khai bản đồ và panel → kết nối API → kiểm thử responsive/accessibility.

Thực hiện theo thứ tự trên. Chỉ chạy song song những việc không phụ thuộc chung một đầu ra chưa ổn định. Khi thay đổi schema, ranh giới, quy tắc access hoặc hợp đồng API, phải cập nhật tài liệu liên quan trước khi giao phần việc tiếp theo.

### Rủi ro và cách xử lý

1. Giao diện gây hiểu nhầm xe buýt/ô tô đã hỗ trợ trong khi chưa có dữ liệu.
2. Thông tin ETA thiếu giả định bị hiểu là thời gian thực.
3. Panel che bản đồ hoặc thao tác chọn điểm khó trên điện thoại.
4. UI tự chứa logic lọc đường thay vì dùng engine.

### Hướng dẫn bàn giao cho tác nhân lập trình

Trước khi làm giao diện hoàn chỉnh, tạo bản demo/screenshot để người dùng duyệt. Sau khi duyệt mới triển khai theo nhánh riêng; frontend chỉ hiển thị trạng thái do API trả về, không tự suy luận quyền đi lại.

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
