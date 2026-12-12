# Kế hoạch chi tiết theo phase — HolaRoute

> Đây là mục lục của bộ kế hoạch chi tiết. Mỗi phase có một tệp riêng, gồm mục tiêu, phạm vi, điều kiện đầu vào, các gói việc, đầu ra, tiêu chí nghiệm thu, rủi ro, cách giao agent và nhật ký riêng.
>
> **Nhánh chuẩn:** `plan/project-roadmap`  
> **Phạm vi:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Cập nhật:** 11/12/2026

## Cách đọc bộ kế hoạch

- Phase 0 là phần khởi tạo/chốt yêu cầu; Phase 1–10 là 10 phase phát triển chính.
- Không hiểu trạng thái “có kế hoạch” là “đã làm xong”.
- Chỉ chuyển phase khi đạt tiêu chí nghiệm thu của phase trước, hoặc có quyết định Go có điều kiện được ghi lại.
- Mỗi phiên làm việc phải cập nhật cả tệp phase đang làm và [tài liệu điều phối tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md).

## Danh sách phase

| Phase | Tài liệu riêng | Trạng thái | Cổng chuyển tiếp |
|---:|---|---|---|
| 0 | [Phase 0 — Đối chiếu đề bài và phạm vi](phase-00-khoi-tao-va-chot-yeu-cau.md) | Đang rà soát | Không bắt đầu triển khai tính năng trước khi yêu cầu môn học, phạm vi và các nguyên tắc dữ liệu được ghi rõ. |
| 1 | [Phase 1 — Xác minh ranh giới nghiên cứu](phase-01-khao-sat-va-xac-minh-du-lieu-hoa-lac.md) | Giai đoạn đang hoạt động — chưa có bộ dữ liệu GIS đã xác minh | Chỉ chuyển sang Phase 2 khi có quyết định Go hoặc Go có điều kiện, snapshot có thể truy nguyên và các vùng/chế độ chưa xác minh được ghi rõ. |
| 2 | [Phase 2 — Thiết kế schema và hệ tọa độ](phase-02-pipeline-du-lieu-gis.md) | Chưa bắt đầu | Có thể dựng lại dữ liệu đã chuẩn hóa từ nguồn và cấu hình đã ghi nhận; không mất khả năng truy ngược về OSM. |
| 3 | [Phase 3 — Thiết kế mô hình đồ thị](phase-03-mo-hinh-do-thi-da-phuong-tien.md) | Chưa bắt đầu | Đồ thị có hướng theo từng phương tiện, truy nguyên được mọi cạnh, kiểm thử đúng chiều và không đưa cạnh bị cấm rõ ràng vào hồ sơ. |
| 4 | [Phase 4 — Chốt hợp đồng thuật toán](phase-04-thuat-toan-tim-duong.md) | Chưa bắt đầu | Thuật toán cơ sở trả kết quả đúng trên fixture; A* khớp Dijkstra; mọi kết quả có thể kiểm tra tổng trọng số và tính hợp lệ của cạnh. |
| 5 | [Phase 5 — Thiết kế hợp đồng API](phase-05-dich-vu-dinh-tuyen-api.md) | Chưa bắt đầu | Frontend có thể gọi API theo hợp đồng ổn định; lỗi đầu vào/không có tuyến/không hỗ trợ phân biệt rõ và không trả đường giả. |
| 6 | [Phase 6 — Thiết kế luồng sử dụng](phase-06-giao-dien-ban-do.md) | Chưa bắt đầu | Người dùng chọn điểm, phương tiện, tiêu chí và xem tuyến từ API; giao diện thể hiện rõ giới hạn dữ liệu và chạy tốt trên desktop/mobile. |
| 7 | [Phase 7 — Kiểm thử tích hợp end-to-end](phase-07-tich-hop-va-kiem-thu-he-thong.md) | Chưa bắt đầu | Các luồng chính có test; không còn lỗi nghiêm trọng làm tuyến đi qua đường cấm/quy hoạch; kết quả tái lập trên snapshot cố định. |
| 8 | [Phase 8 — Thiết kế thí nghiệm](phase-08-danh-gia-thuc-nghiem-va-bao-cao.md) | Chưa bắt đầu | Mọi số liệu có phương pháp đo, dữ liệu, phần cứng, truy vấn và mã thực thi rõ; kết luận không vượt quá bằng chứng. |
| 9 | [Phase 9 — Đóng gói và khóa phiên bản](phase-09-dong-goi-trien-khai-va-trinh-dien.md) | Chưa bắt đầu | Người khác làm theo hướng dẫn có thể cài/chạy; demo từ đầu đến cuối; có phương án dự phòng local/offline. |
| 10 | [Phase 10 — Mở rộng ô tô](phase-10-mo-rong-sau-phien-ban-dau.md) | Để sau — không chặn phát hành | Mỗi phần mở rộng có dữ liệu, tiêu chí nghiệm thu, kiểm thử riêng và không làm suy giảm độ tin cậy của đi bộ/xe máy bản đầu. |

## Phụ thuộc tổng thể

```text
Phase 0
   |
Phase 1
   |
Phase 2
   |
Phase 3
   |
Phase 4
   |
   +----------+
   |          |
Phase 5     Phase 6
   |          |
   +----+-----+
        |
     Phase 7
        |
     Phase 8
        |
     Phase 9

Phase 10: mở rộng sau bản đầu, không nằm trên đường găng phát hành.
```

Phase 5 và Phase 6 chỉ có thể triển khai song song khi hợp đồng API và luồng dữ liệu đã được chốt. Giao diện có thể làm bản phác thảo trước, nhưng tích hợp thật phụ thuộc API.

## Trạng thái dùng chung

| Trạng thái | Ý nghĩa |
|---|---|
| Chưa bắt đầu | Chưa có công việc thực chất |
| Đang làm | Đã bắt đầu và có người phụ trách |
| Chờ đầu vào | Bị chặn bởi dữ liệu/quyết định/quyền truy cập |
| Cần xác minh | Có kết quả sơ bộ nhưng thiếu bằng chứng |
| Hoàn thành | Đạt toàn bộ tiêu chí nghiệm thu và có bằng chứng |
| Không triển khai | Đã quyết định loại khỏi phạm vi và có lý do |

## Nguyên tắc không được phá vỡ

1. Không tự tạo tọa độ, ranh giới, đường, lối đi, cổng, POI hoặc tuyến xe buýt.
2. Bản đồ VNU là tham chiếu hiện trạng được VNU công bố; bản vẽ quy hoạch 2019 là lớp quy hoạch, không phải bằng chứng đường hiện hữu.
3. Thiếu thẻ OSM không đồng nghĩa được phép đi; trường hợp mơ hồ phải là `unknown` hoặc `needs_review`.
4. Giữ thẻ OSM gốc và nguồn gốc của dữ liệu đã chuẩn hóa.
5. “Nhanh nhất” là thời gian ước tính theo mô hình tốc độ đã công bố, không phải giao thông thời gian thực.
6. Chỉ bật phương tiện khi dữ liệu và quyền tiếp cận đủ tin cậy.
7. Không đánh dấu phase hoàn thành chỉ vì code đã chạy; phải có đầu ra, test và bằng chứng nghiệm thu.
8. Agent không được tự quyết định dữ kiện thực địa hoặc thay đổi phạm vi.

## Phân công mặc định

- **Trợ lý nghiên cứu/điều phối:** khảo sát nguồn, lập kế hoạch, rà soát logic, cập nhật tài liệu và bằng chứng.
- **Người dùng/nhóm dự án:** cung cấp rubric chính thức, xác minh câu hỏi thực địa không thể kết luận trực tuyến, duyệt demo và kết luận học thuật.
- **Agent lập trình:** code theo gói việc cụ thể, có đầu vào/đầu ra/test; làm trên nhánh riêng và tạo PR.

## Quy tắc giao agent

Mỗi yêu cầu agent phải kèm mã phase/task, bối cảnh, đầu vào và phiên bản, phạm vi tệp được sửa, đầu ra, test/tiêu chí nghiệm thu, giới hạn không được tự suy đoán và yêu cầu cập nhật tài liệu/PR. Không giao việc chung chung kiểu “làm HolaRoute hoàn chỉnh”.

## Nhật ký thay đổi bộ kế hoạch

| Ngày | Thay đổi | Kết quả |
|---|---|---|
| 11/12/2026 | Tách roadmap thành tài liệu riêng cho Phase 0–10. | Có 11 tệp phase độc lập, giữ nguyên lộ trình 10 phase phát triển và thêm Phase 0 chuẩn bị. |
