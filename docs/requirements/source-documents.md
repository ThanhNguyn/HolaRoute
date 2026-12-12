# Danh mục tài liệu nguồn của yêu cầu

> **Phase:** 0 — Khởi tạo và chốt yêu cầu (task 0.1)
> **Trạng thái:** Đã lập danh mục; **đề bài gốc và rubric chưa có trong repo**
> **Ngày lập:** 12/12/2026
> **Người lập:** Agent (nháp), chờ nhóm xác nhận

Tài liệu này là bằng chứng truy nguyên cho các yêu cầu trong [assignment-traceability.md](assignment-traceability.md). Mọi yêu cầu chỉ được coi là **đã xác minh với đề bài gốc** khi tài liệu tương ứng ở trạng thái `available` và có mã băm.

## 1. Trạng thái tài liệu

| Mã | Tài liệu | Người cung cấp | Trạng thái | Ngày nhận | Phiên bản / SHA-256 | Ghi chú |
|---|---|---|---|---|---|---|
| SRC-001 | *DANH SÁCH BÀI TẬP LỚN.pdf* — Đề tài 18 (ViRoute), trang in 40–41, học phần Toán rời rạc, ĐH Việt Nhật – ĐHQGHN | Giảng viên / nhóm | **Thiếu** (`missing`) | — | — | Chưa có tệp trong repo hoặc thư mục làm việc. Không được trích dẫn chi tiết ngoài phần README đã tóm tắt. |
| SRC-002 | Rubric chấm điểm học phần | Giảng viên | **Thiếu** (`missing`) | — | — | Cần để biết trọng số và mức bắt buộc của từng hạng mục. |
| SRC-003 | Thông báo/hướng dẫn của giảng viên (deadline, demo, mẫu báo cáo) | Giảng viên | **Thiếu** (`missing`) | — | — | Có thể nằm trong cùng tệp SRC-001; cần xác nhận. |
| SRC-004 | Mẫu báo cáo / yêu cầu trình bày | Giảng viên | **Thiếu** (`missing`) | — | — | Ảnh hưởng Phase 8–9. |
| SRC-005 | [README dự án HolaRoute](../../README.md) | Nhóm | Có (`available`) | 11/12/2026 | `783a865` | Nguồn thứ cấp: tóm tắt Đề tài 18 thành F1–F9, T1–T6, N1–N4. |
| SRC-006 | [Đặc tả định tuyến đa phương tiện](../dinh-tuyen-da-phuong-tien.md) | Nhóm | Có (`available`) | 11/12/2026 | `783a865` | Đặc tả thiết kế, chưa phải yêu cầu của đề bài. |
| SRC-007 | [Khảo sát dữ liệu bản đồ Hòa Lạc](../khao-sat-ban-do-hoa-lac.md) | Nhóm | Có (`available`) | 11/12/2026 | `783a865` | Khảo sát sơ bộ, chưa phải kiểm kê GIS. |
| SRC-008 | [Nguồn dữ liệu và tech stack](../NGUON_DU_LIEU_VA_TECH_STACK.md) | Nhóm | Có (`available`) | 12/12/2026 | `783a865` | Hồ sơ nghiên cứu; nhiều mục còn `needs_verification`. |
| SRC-009 | [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md) và [bộ kế hoạch phase](../ke-hoach/README.md) | Nhóm | Có (`available`) | 12/12/2026 | `783a865` | Kế hoạch, **không phải** đầu ra đã nghiệm thu. |
| SRC-010 | [Bản đồ đô thị ĐHQGHN tại Hòa Lạc](https://vnu.edu.vn/co-so-hoa-lac/hoc-tap-tai-co-so-hoa-lac/ban-do-do-thi-dhqghn-tai-hoa-lac) (ảnh JPG + Google My Maps) | ĐHQGHN | Có URL (`referenced`) | 11/12/2026 | Ảnh/trang web, chưa lưu bản sao | Nguồn tham chiếu hiện trạng VNU; chưa có dữ liệu tọa độ. |
| SRC-011 | [Bản đồ quy hoạch tổng mặt bằng 1:5000, bản vẽ ghi năm 2019](https://cdnportal.vnu.edu.vn/data/0/documents/2025/07/08/upload_2/qh02a-qh-tmb-sdd-dhqghn-1-5000-1a0-vnumedia-july2025.pdf) | ĐHQGHN | Có URL (`referenced`) | 11/12/2026 | PDF, chưa lưu bản sao/checksum | Chỉ là lớp quy hoạch, không phải hiện trạng. |

## 2. Quy tắc bổ sung tài liệu

1. Khi nhóm cung cấp SRC-001 đến SRC-004, lưu bản sao vào thư mục ngoài Git nếu không được phép phân phối; ghi đường dẫn nội bộ, ngày nhận và SHA-256 vào bảng trên.
2. Không chỉnh sửa tệp gốc của giảng viên. Mọi trích dẫn phải kèm số trang/số mục.
3. Không dùng bài tổng hợp, ghi chú cá nhân hoặc trí nhớ phiên làm việc thay cho tài liệu gốc.
4. Khi tài liệu gốc mâu thuẫn với README, tài liệu gốc thắng; ghi decision record và cập nhật lại yêu cầu/ma trận nghiệm thu.
5. Khi tài liệu chuyển từ `missing` sang `available`, cập nhật cột trạng thái, mã băm và đánh dấu lại các dòng trong `assignment-traceability.md` cần đối chiếu.

## 3. Việc còn thiếu của task 0.1

- [ ] Nhận và lưu SRC-001 (đề bài PDF), SRC-002 (rubric), SRC-003 (hướng dẫn), SRC-004 (mẫu báo cáo).
- [ ] Tính SHA-256 và ghi ngày nhận cho từng tệp.
- [ ] Đối chiếu từng dòng F1–F9, T1–T6, N1–N4 với nội dung gốc; sửa sai lệch.
- [ ] Xác nhận các mục đang đánh dấu `cần xác minh` trong [open-questions.md](open-questions.md).
