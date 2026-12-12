# Phase 7 — Tích hợp và kiểm thử toàn hệ thống

### Mục tiêu
Chứng minh các thành phần hoạt động cùng nhau và kết quả tuyến có ý nghĩa trong khu vực thật, không chỉ qua unit test.

### 7.1. Kiểm thử tích hợp
- Luồng chọn POI → snap điểm → chọn phương tiện → chọn tiêu chí → gọi API → hiển thị tuyến.
- Luồng đổi điểm, đổi phương tiện và đổi tiêu chí.
- Luồng không có tuyến, điểm ngoài vùng, điểm gần rào chắn và chế độ chưa hỗ trợ.
- Luồng tải lại dữ liệu hoặc chuyển phiên bản snapshot.

### 7.2. Kiểm tra tuyến theo tình huống
- Xây dựng bộ cặp điểm thử từ POI/lối vào đã xác minh.
- Kiểm tra tuyến đi bộ không đi vào đường cấm đi bộ.
- Kiểm tra tuyến xe máy không đi qua đường đi bộ, đường cấm hoặc chiều ngược.
- Kiểm tra tuyến không cắt qua hồ, tòa nhà, khu vực rào chắn hoặc đoạn quy hoạch chưa xác minh.
- Kiểm tra điểm bắt đầu/kết thúc có thể tiếp cận được.

### 7.3. Kiểm tra hồi quy và độ bền
- Dùng bộ dữ liệu kiểm thử nhỏ cố định để phát hiện thay đổi ngoài ý muốn.
- Mỗi lỗi được tái hiện phải trở thành test case.
- Kiểm tra dữ liệu thiếu, thẻ lạ, hình học lỗi, graph rỗng và snapshot thay đổi.
- Kiểm tra giao diện khi backend chậm hoặc mất kết nối.

### 7.4. Rà soát bảo mật và chất lượng
- Kiểm tra đầu vào API, giới hạn truy vấn và phụ thuộc phần mềm.
- Không để token/secret hoặc dữ liệu cá nhân trong repo.
- Kiểm tra giấy phép dữ liệu và ghi công nguồn bản đồ.
- Kiểm tra khả năng cài đặt, chạy lại và khôi phục sau lỗi.

### Đầu ra
- `docs/reports/system-test-report.md`
- Bộ kiểm thử unit/integration/end-to-end.
- Danh sách lỗi, mức độ nghiêm trọng và trạng thái xử lý.

### Tiêu chí hoàn thành Phase 7
- Tất cả luồng chính có kiểm thử tự động hoặc kịch bản thủ công được ghi lại.
- Không còn lỗi nghiêm trọng khiến tuyến đi qua đường cấm hoặc dữ liệu quy hoạch.
- Mọi lỗi còn lại được công khai trong giới hạn sản phẩm.
- Có thể tái hiện kết quả trên snapshot đã cố định.

### Phụ thuộc và phân công
- Cần Phase 5 và Phase 6 tích hợp được.
- Agent có thể chạy test, sửa lỗi và bổ sung regression test.
- Người dùng/nhóm tham gia đánh giá trải nghiệm và xác minh một số tuyến quan trọng tại thực địa.

---

> **Mã phase:** 07  
> **Trạng thái:** Chưa bắt đầu  
> **Nhánh chuẩn:** `plan/project-roadmap`  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày tách tài liệu:** 11/12/2026


---

## Phân rã công việc và cách thực thi

### Điều kiện đầu vào

Backend và frontend có thể chạy cùng nhau, snapshot test cố định, tập POI và cặp điểm thử đã xác minh.

### Ma trận gói công việc

| Mã | Gói công việc | Cách triển khai cụ thể | Bằng chứng/đầu ra |
|---|---|---|---|
| 7.1 | **Kiểm thử tích hợp end-to-end** | Kiểm thử chọn POI → snap → mode/objective → API → route render; đổi điểm và xử lý no-route. | E2E flows; log test; video/ảnh khi cần. |
| 7.2 | **Rà soát tuyến theo tình huống** | Kiểm tra foot/motorcycle, oneway, barrier, building/water crossing, planned_2019 và điểm đầu/cuối. | Route audit matrix; bằng chứng từng case. |
| 7.3 | **Hồi quy và độ bền** | Khóa fixture; kiểm tra dữ liệu lỗi/thiếu, graph rỗng, snapshot mới, API chậm/mất mạng. | Regression suite; test timeout/retry; báo cáo. |
| 7.4 | **Bảo mật và chất lượng** | Rà soát API input, secret, dependencies, giấy phép dữ liệu, attribution và khả năng cài đặt lại. | Security checklist; dependency/licensing report. |

### Trình tự thực hiện

E2E luồng chính → audit tình huống tuyến → regression → kiểm thử lỗi/dữ liệu biên → rà soát bảo mật và giấy phép.

Thực hiện theo thứ tự trên. Chỉ chạy song song những việc không phụ thuộc chung một đầu ra chưa ổn định. Khi thay đổi schema, ranh giới, quy tắc access hoặc hợp đồng API, phải cập nhật tài liệu liên quan trước khi giao phần việc tiếp theo.

### Rủi ro và cách xử lý

1. Test chỉ kiểm tra API mà không xác thực ý nghĩa tuyến ngoài thực tế.
2. Snapshot đổi khiến kết quả test không tái lập.
3. Test fixture bỏ sót barrier, access và oneway.
4. Lộ secret hoặc vi phạm ghi công/giấy phép dữ liệu.

### Hướng dẫn bàn giao cho tác nhân lập trình

Agent nhận test matrix cụ thể, snapshot/version cố định và những tuyến cần xác minh. Mỗi lỗi tái hiện phải được chuyển thành regression test; không tự xóa test để làm CI xanh.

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
