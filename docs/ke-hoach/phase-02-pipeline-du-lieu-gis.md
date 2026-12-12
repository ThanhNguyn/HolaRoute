# Phase 2 — Xây dựng pipeline dữ liệu GIS có thể tái lập

### Mục tiêu
Biến dữ liệu nguồn thành bộ dữ liệu chuẩn hóa có phiên bản, có thể tải lại và xử lý lặp lại. Mọi bước xử lý phải có thể kiểm tra và không phá hủy dữ liệu gốc.

### 2.1. Chốt cấu trúc dữ liệu và hệ tọa độ
- Chọn hệ tọa độ phù hợp cho tính chiều dài/diện tích tại khu vực nghiên cứu; lưu rõ CRS của dữ liệu nguồn và dữ liệu đầu ra.
- Xác định schema cho node, way, relation, POI, building, barrier và access point.
- Định nghĩa cách lưu hình học, ID nguồn, thẻ gốc, nguồn đối chiếu và trạng thái xác minh.
- Xác định khóa định danh ổn định để dữ liệu được cập nhật mà không tạo bản ghi trùng.

### 2.2. Xây dựng công cụ nhập và cắt dữ liệu
- Viết script tải dữ liệu theo ranh giới hoặc đọc bản trích xuất ngoại tuyến.
- Cắt dữ liệu theo ranh giới chính và vùng đệm; giữ các đoạn vượt ranh giới có vai trò kết nối.
- Xử lý đối tượng giao cắt ranh giới và giữ ID nguồn để truy vết.
- Có chế độ chạy lại, ghi log, xử lý lỗi mạng/nguồn và kiểm tra tính toàn vẹn tệp.

### 2.3. Chuẩn hóa và kiểm tra chất lượng
- Chuẩn hóa hình học không hợp lệ, hình học rỗng và CRS sai; không tự ý thay đổi ý nghĩa thẻ nguồn.
- Phát hiện đối tượng trùng, đoạn đường có chiều dài bất thường, tọa độ ngoài vùng và POI thiếu hình học.
- Tách dữ liệu nguồn, dữ liệu đã chuẩn hóa và dữ liệu đã được xác minh.
- Tạo báo cáo chất lượng: số bản ghi theo lớp, trường thiếu, loại hình học, đối tượng lỗi và sửa đổi đã thực hiện.

### 2.4. Quản lý phiên bản và nguồn gốc
- Mỗi lần thu thập tạo một snapshot có dấu thời gian và mã băm.
- Ghi nguồn dữ liệu, truy vấn, phiên bản công cụ, CRS, vùng cắt và các bước biến đổi.
- Có thể so sánh hai snapshot để nhận biết đường/POI mới, thay đổi thẻ hoặc đối tượng bị xóa.
- Dữ liệu lớn lưu ngoài Git; Git chỉ giữ script, schema, metadata, báo cáo và dữ liệu mẫu nhỏ.

### Đầu ra
- `scripts/fetch_osm.py`
- `scripts/process_osm.py`
- `schemas/road-feature.schema.json` (hoặc định dạng schema được chọn)
- `data/metadata/osm-snapshot.json`
- `docs/reports/data-quality-report.md`
- Bộ dữ liệu GIS đã chuẩn hóa và có phiên bản.

### Tiêu chí hoàn thành Phase 2
- Có thể dựng lại bộ dữ liệu từ snapshot và script đã ghi nhận.
- Chạy lại không tạo dữ liệu trùng ngoài dự kiến.
- Mọi đối tượng đã chuẩn hóa truy ngược được về đối tượng nguồn.
- Có báo cáo lỗi và chất lượng dữ liệu; không che giấu các trường thiếu.

### Phụ thuộc và phân công
- Bắt buộc sau Phase 1 có quyết định Go hoặc Go có điều kiện.
- Agent phù hợp để triển khai script, schema và kiểm thử tự động.
- Trợ lý rà soát thiết kế, đối chiếu kết quả và cập nhật nhật ký.
- Người dùng chỉ tham gia khi cần xác nhận đối tượng thực địa.

---

> **Mã phase:** 02  
> **Trạng thái:** Chưa bắt đầu  
> **Nhánh chuẩn:** `plan/project-roadmap`  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày tách tài liệu:** 11/12/2026


---

## Phân rã công việc và cách thực thi

### Điều kiện đầu vào

Quyết định Go/Go có điều kiện của Phase 1, snapshot OSM có metadata, ranh giới đã chốt và danh mục lớp dữ liệu.

### Ma trận gói công việc

| Mã | Gói công việc | Cách triển khai cụ thể | Bằng chứng/đầu ra |
|---|---|---|---|
| 2.1 | **Thiết kế schema và hệ tọa độ** | Định nghĩa schema node/way/relation/POI/building/barrier/access point; ghi CRS nguồn/đầu ra và khóa định danh ổn định. | Schema máy đọc được; tài liệu CRS và quy tắc định danh. |
| 2.2 | **Xây dựng nhập liệu và cắt vùng** | Viết công cụ nhận snapshot hoặc tải dữ liệu, cắt theo ranh giới/vùng đệm, giữ các kết nối vượt ranh và xử lý lỗi nguồn. | Script nhập/cắt; log; dữ liệu đã phân vùng; kiểm tra chạy lại. |
| 2.3 | **Chuẩn hóa và kiểm tra chất lượng** | Phát hiện hình học rỗng/sai, bản ghi trùng, tọa độ ngoài vùng, độ dài bất thường và trường thiếu; giữ bản gốc bất biến. | Báo cáo chất lượng; dữ liệu chuẩn hóa; nhật ký biến đổi. |
| 2.4 | **Quản lý phiên bản và nguồn gốc** | Ghi snapshot ID, ngày lấy, truy vấn, công cụ, CRS, mã băm; so sánh snapshot để tìm thêm/sửa/xóa. | Manifest; công cụ so sánh; hướng dẫn tái lập. |

### Trình tự thực hiện

Thiết kế schema/CRS → nhập dữ liệu và cắt vùng → chuẩn hóa hình học → kiểm tra chất lượng → đóng gói snapshot và so sánh phiên bản.

Thực hiện theo thứ tự trên. Chỉ chạy song song những việc không phụ thuộc chung một đầu ra chưa ổn định. Khi thay đổi schema, ranh giới, quy tắc access hoặc hợp đồng API, phải cập nhật tài liệu liên quan trước khi giao phần việc tiếp theo.

### Rủi ro và cách xử lý

1. Chọn CRS không phù hợp làm sai độ dài/diện tích.
2. Làm sạch hình học nhưng vô tình đổi ý nghĩa dữ liệu gốc.
3. Chạy pipeline nhiều lần sinh trùng hoặc kết quả khác nhau.
4. Snapshot lớn bị commit nhầm vào Git.

### Hướng dẫn bàn giao cho tác nhân lập trình

Agent nhận một snapshot cố định và schema đã duyệt. Phải có lệnh chạy lại, log, kiểm thử idempotency và báo cáo chất lượng; không sửa dữ liệu nguồn bằng tay.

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
