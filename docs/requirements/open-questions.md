# Câu hỏi còn mở

> **Phase:** 0 — Khởi tạo và chốt yêu cầu (task 0.1, 0.5)
> **Trạng thái:** Đang mở; chưa câu nào được coi là đã trả lời
> **Ngày lập:** 12/12/2026

Quy ước: mỗi câu ghi **hai cách hiểu có thể có**, **ảnh hưởng nếu chọn sai**, **người phụ trách** và **mức chặn**. Không tự chọn một cách hiểu rồi trình bày như sự thật.

## 1. Chặn việc chốt yêu cầu (Phase 0)

| Mã | Câu hỏi | Cách hiểu A | Cách hiểu B | Ảnh hưởng nếu chọn sai | Người phụ trách | Chặn |
|---|---|---|---|---|---|---|
| Q-001 | Đề bài gốc `DANH SÁCH BÀI TẬP LỚN.pdf` (Đề tài 18, trang 40–41) và rubric đang ở đâu? | Nhóm có tệp nhưng chưa đưa vào repo | Nhóm không có bản điện tử, chỉ có bản in/hướng dẫn miệng | Không thể xác nhận F1–F9/T1–T6/N1–N4, trọng số và mẫu báo cáo. Mọi kết luận hiện tại chỉ là nguồn thứ cấp. | Nhóm trưởng | **Có** |
| Q-002 | Trọng số điểm giữa sản phẩm, thuật toán/chứng minh, hiệu năng, báo cáo và demo là bao nhiêu? | Ưu tiên sản phẩm chạy được | Ưu tiên chứng minh thuật toán và benchmark | Thay đổi thứ tự ưu tiên Phase 4–9; có thể đầu tư sai vào UI hoặc ngược lại. | Nhóm + giảng viên | **Có** |
| Q-003 | T1–T6 là bắt buộc tất cả hay chỉ một tập con? Riêng T3 (bidirectional/ALT/CH), T4 (time-dependent), T5 (Yen), T6 (CSA/RAPTOR) có bắt buộc không? | Tất cả là bắt buộc | T1–T2 bắt buộc, phần còn lại là điểm cộng | Nếu hiểu sai, MVP có thể thiếu hạng mục chấm hoặc phình quá mức. | Nhóm + giảng viên | **Có** |
| Q-004 | Sản phẩm bắt buộc dùng công nghệ gì? | Bắt buộc Python/C++ + OSMnx + FastAPI + React + Leaflet theo gợi ý | Chỉ là gợi ý, được chọn stack tương đương | Ảnh hưởng Phase 2–6 và tiêu chí "đúng công nghệ" nếu rubric có quy định. | Nhóm + giảng viên | Không (đã có đề xuất, cần xác nhận) |
| Q-005 | Báo cáo có mẫu bắt buộc, giới hạn trang, định dạng trích dẫn không? | Có mẫu riêng của học phần | Không có mẫu, chỉ cần nội dung | Ảnh hưởng cấu trúc Phase 8 và thời gian hoàn thiện. | Nhóm | Không (chặn Phase 8) |
| Q-006 | Ngày bảo vệ/demo và thời lượng demo là bao nhiêu? | Có lịch cố định, cần khóa phạm vi sớm | Chưa có lịch | Ảnh hưởng mức cắt MVP và lịch benchmark. | Nhóm | Không (chặn Phase 9) |

## 2. Chặn phạm vi và dữ liệu (Phase 1–3)

| Mã | Câu hỏi | Cách hiểu A | Cách hiểu B | Ảnh hưởng nếu chọn sai | Người phụ trách | Chặn |
|---|---|---|---|---|---|---|
| Q-007 | Ranh giới chính thức của "toàn khu đô thị ĐHQGHN tại Hòa Lạc" lấy từ đâu? | OSM way/923220611 là boundary đủ dùng sau khi kiểm tra | Cần polygon GIS chính thức từ VNU/cơ quan quản lý | Nếu lấy sai, toàn bộ snapshot, access và benchmark lệch phạm vi. | Nhóm + Phase 1 | Phase 1 |
| Q-008 | Khu tái định cư 113,7 ha có nằm trong mạng định tuyến không? | Chỉ là vùng đệm/kết nối ngoài | Là phần của phạm vi nghiên cứu | Thay đổi polygon, số POI và bài toán biên. | Nhóm | Phase 1 |
| Q-009 | Bản đồ hiện trạng VNU (ảnh JPG + Google My Maps) có được phép số hóa và phân phối lại trong repo/báo cáo không? | Được dùng làm tham chiếu nội bộ, không phát hành lại | Cần xin phép trước khi số hóa/phân phối | Ảnh hưởng license, hình ảnh trong báo cáo và demo công khai. | Nhóm | Phase 1 |
| Q-010 | Quy tắc tiếp cận thực tế tại cổng 3/4/5 và các tuyến nội khu là gì (giờ mở, xe máy, ô tô, người ngoài)? | Áp dụng chính sách chung của campus | Mỗi cổng/tuyến có quy định riêng, cần xác minh thực địa | Route có thể đi qua cổng đóng hoặc cấm phương tiện. | Nhóm (khảo sát) | Phase 1 |
| Q-011 | Có bộ dữ liệu GTFS chính thức, còn hiệu lực cho xe buýt nội khu/VNU không? | Có, dùng được sau khi validate | Không có; transit chỉ là mở rộng/hiển thị tham khảo | Không nên đưa transit vào MVP nếu chưa có feed. | Nhóm + Phase 1 | Phase 10 |
| Q-012 | Chọn Hà Nội hay TP. Hồ Chí Minh cho benchmark OSM cấp thành phố? | Hà Nội (gần Hòa Lạc, cùng vùng dữ liệu) | TP. Hồ Chí Minh (theo gợi ý đề bài) | Ảnh hưởng kích thước graph, thời gian tải và so sánh OSRM. | Nhóm | Phase 4/8 |

## 3. Chặn kỹ thuật và nghiệm thu (Phase 4–8)

| Mã | Câu hỏi | Cách hiểu A | Cách hiểu B | Ảnh hưởng nếu chọn sai | Người phụ trách | Chặn |
|---|---|---|---|---|---|---|
| Q-013 | Phần cứng chuẩn để đo benchmark là máy nào? | Một máy cố định của nhóm, ghi cấu hình | Cho phép nhiều máy, mỗi kết quả ghi cấu hình riêng | Không so sánh được các lần đo; không tái lập được ngưỡng 15 phút/5 ms. | Nhóm | Phase 4/8 |
| Q-014 | "Nhanh hơn Dijkstra 100 lần" đo trên baseline nào? | Dijkstra một chiều trên cùng graph/ngôn ngữ | Dijkstra một chiều tối ưu (C++) | Có thể đạt/không đạt ngưỡng tùy baseline; phải công bố rõ. | Nhóm | Phase 8 |
| Q-015 | Thời gian "nhanh nhất" dùng bộ tốc độ nào và có cần mô hình theo giờ không? | Một bảng tốc độ tĩnh theo loại đường, ghi rõ là giả định | Cần hồ sơ tốc độ theo giờ cao điểm | Ảnh hưởng F5, T4 và cách gọi "thời gian ước tính". | Nhóm | Phase 4 |
| Q-016 | Điểm đánh giá "chứng minh" cần hình thức nào: văn bản trong báo cáo, slide, hay vấn đáp? | Chỉ cần trình bày trong báo cáo | Cần chứng minh trên bảng/vấn đáp trực tiếp | Ảnh hưởng cách chuẩn bị Phase 8–9. | Nhóm + giảng viên | Phase 8 |

## 4. Câu hỏi chuyển Phase 1

Các câu dưới đây không chặn Phase 0 nhưng phải được đưa vào checklist khảo sát:

- [ ] Cổng nào đang mở, giờ mở và ai được đi qua?
- [ ] Đoạn nào cho xe máy, đoạn nào chỉ đi bộ, đoạn nào đang thi công?
- [ ] Lối vào thực tế của HT1–HT4, thư viện, ký túc xá, nhà điều hành?
- [ ] Bãi đỗ xe nào đang dùng và lối vào tương ứng?
- [ ] Tuyến xe buýt điện nội khu còn chạy không, điểm dừng ở đâu?
- [ ] Có ảnh/tài liệu VNU mới hơn tháng 8/2026 về hiện trạng campus không?

## 5. Cách đóng câu hỏi

1. Ghi câu trả lời vào chính dòng tương ứng: nguồn, người trả lời, ngày.
2. Nếu câu trả lời làm đổi phạm vi/access/boundary, tạo decision record và cập nhật các file liên quan.
3. Chỉ xóa câu hỏi khỏi danh sách khi đã có bằng chứng lưu trong repo; nếu chỉ đổi trạng thái, giữ lại lịch sử.
