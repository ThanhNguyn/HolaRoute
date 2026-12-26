# Bộ kế hoạch triển khai chi tiết HolaRoute

> Mỗi phase có một tài liệu riêng, đủ để chuyển thành nhóm issue/task hoặc giao cho agent. Tài liệu gồm mục tiêu, phụ thuộc, quyết định, công việc tuần tự, đầu ra, tiêu chí nghiệm thu, rủi ro, phân công và nhật ký.
>
> **Nguồn yêu cầu/phạm vi/câu hỏi mở:** [Phase 0](phase-00-khoi-tao-va-chot-yeu-cau.md).  
> **Hồ sơ nguồn và công nghệ:** [Nguồn dữ liệu và tech stack](../NGUON_DU_LIEU_VA_TECH_STACK.md) — căn cứ đề xuất, các điểm chưa xác minh vẫn được giữ mở.  
> **Phạm vi:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Ngày cập nhật:** 24/12/2026

## Danh sách tài liệu

> Nguồn chuẩn về yêu cầu, phạm vi và câu hỏi còn mở: [Phase 0](phase-00-khoi-tao-va-chot-yeu-cau.md). Các tài liệu Phase bên dưới phải được đồng bộ với nguồn này.

| Phase | Nội dung | Trạng thái |
|---:|---|---|
| 0 | [Phase 0 — Khởi tạo và chốt yêu cầu](phase-00-khoi-tao-va-chot-yeu-cau.md) | Hoàn thành (Go có điều kiện) |
| 1 | [Phase 1 – Khảo sát và xác minh dữ liệu Hòa Lạc](phase-01-khao-sat-va-xac-minh-du-lieu-hoa-lac.md) | Hoàn thành có điều kiện (`Go có điều kiện` sang Phase 2; còn 4 điều kiện theo dõi tại `hoa-lac-data-audit.md`) |
| 2 | [Phase 2 — Xây dựng pipeline dữ liệu GIS có thể tái lập](phase-02-pipeline-du-lieu-gis.md) | Hoàn thành có điều kiện (`Go có điều kiện` sang Phase 3) |
| 3 | [Phase 3 — Xây dựng mô hình đồ thị đa phương tiện](phase-03-mo-hinh-do-thi-da-phuong-tien.md) | Hoàn thành có điều kiện (`Go có điều kiện` sang Phase 4) |
| 4 | [Phase 4 — Phát triển và đánh giá thuật toán tìm đường](phase-04-thuat-toan-tim-duong.md) | Hoàn thành có điều kiện (`Go có điều kiện` sang Phase 5) |
| 5 | [Phase 5 — Xây dựng dịch vụ định tuyến API](phase-05-dich-vu-dinh-tuyen-api.md) | Hoàn thành có điều kiện (`Go có điều kiện` sang Phase 6) |
| 6 | [Phase 6 — Xây dựng giao diện bản đồ](phase-06-giao-dien-ban-do.md) | Hoàn thành có điều kiện (`f0a9e48`, PR #45) |
| 7 | [Phase 7 — Tích hợp và kiểm thử toàn hệ thống](phase-07-tich-hop-va-kiem-thu-he-thong.md) | Hoàn thành có điều kiện (`8d800e9`, PR #51) |
| 8 | [Phase 8 — Đánh giá thực nghiệm và hoàn thiện học thuật](phase-08-danh-gia-thuc-nghiem-va-bao-cao.md) | Hoàn thành có điều kiện (`Go có điều kiện` sang Phase 9) |
| 9 | [Phase 9 — Đóng gói, triển khai và trình diễn](phase-09-dong-goi-trien-khai-va-trinh-dien.md) | Phase hoạt động (sẵn sàng bắt đầu) |
| 10 | [Phase 10 — Mở rộng sau phiên bản đầu](phase-10-mo-rong-sau-phien-ban-dau.md) | Để sau — không chặn phát hành |

## Quy tắc chung (áp dụng mọi phase)

- **Phạm vi cố định:** Sản phẩm tại ĐHQGHN Hòa Lạc; OSM Hà Nội và DIMACS 9th FLA dùng cho `F1/N2`.
- **Dữ liệu & access:** Giữ raw OSM tags/IDs; tách riêng quy hoạch 2019 khỏi hiện trạng; `unknown` access thì fail-closed (không tự động cho đi).
- **Ba mode + F5/F6/F7 bắt buộc ở bản đầu:** Ô tô, xe máy, đi bộ, time-dependent (FIFO), Yen `k` tuyến và GTFS walk–bus không được đẩy sang Phase 10.
- **Quy trình `R9`:** Làm việc trên branch, mọi thay đổi vào `main` qua PR có ≥ 1 thành viên khác duyệt (Thành review Thịnh/Trí; Thịnh/Trí review Thành). Chỉ đánh dấu hoàn thành khi có output/test/evidence thật.

## Đường găng

```text
Phase 0 -> 1 -> 2 -> 3 -> 4 -> 5 ---+
                                  +--> 7 -> 8 -> 9
                              6 ---+

Phase 10: chỉ dành cho hướng mở rộng không bắt buộc sau khi toàn bộ yêu cầu M/R/F/T/N đã hoàn thành.
```

Phase 5 và 6 có thể song song sau khi hợp đồng API được chốt; thiết kế UI có thể phác thảo sớm nhưng tích hợp thật cần API.

## Chuẩn nghiệm thu chung

- Có đầu ra cụ thể và đường dẫn rõ.
- Có test/phương pháp xác minh và kết quả lưu lại.
- Có version/commit/snapshot để tái lập.
- Có danh sách lỗi/giới hạn còn tồn tại.
- Không đổi dữ liệu nguồn hoặc quyết định access âm thầm.
- Agent làm trong nhánh riêng, cập nhật tài liệu và mở PR.
