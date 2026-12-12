# Phân công công việc Phase 0

> Bảng phân công đề xuất để ba thành viên xác nhận. Chưa xem là phân công chính thức cho đến khi mọi người đồng ý.

## Phân công

| Người phụ trách | Việc cần làm | Kết quả cần bàn giao |
|---|---|---|
| **Nguyễn Tuấn Thành** (nhóm trưởng) | Điều phối Phase 0; hỏi giảng viên về Q3 (speed profile) và Q8 (phạm vi dữ liệu F1); phối hợp với Trí chuẩn bị Q5; rà soát tài liệu và tổng hợp quyết định cuối. | Ghi câu trả lời/ý kiến giảng viên; cập nhật quyết định Q3, Q5, Q8; tổng hợp Go/Go có điều kiện/No-Go và handoff Phase 1. |
| **Nguyễn Quang Thịnh** | Q1: đề xuất/chốt dataset OSM city-wide cho benchmark; Q2: tìm và kiểm tra feed GTFS; Q4: tập hợp nguồn xác minh quyền tiếp cận ô tô, xe máy, đi bộ tại Hòa Lạc. | Nêu lựa chọn và lý do; link nguồn/license/trạng thái kiểm tra GTFS; bảng nguồn bằng chứng access và phần còn chưa xác minh. |
| **Bùi Minh Trí** | Q5: nghiên cứu định lý T2 và phương án Lean 4; Q6: đề xuất cấu hình benchmark, đánh giá Python và phương án C++/Rust; rà soát T1–T6. | Đề xuất theorem/heuristic có căn cứ; cấu hình benchmark có thể tái lập; nhận xét tính khả thi và các điểm cần hỏi giảng viên. |
| **Cả nhóm** | Q7: thống nhất các điểm kiểm thử thực địa ở Hòa Lạc; xác nhận phân công, reviewer và workflow PR/R9; review chéo đề cương và tài liệu Phase 0. | Danh sách điểm kiểm thử và cách ghi nhận bằng chứng; xác nhận phân công; quyết định chung và checklist Phase 0 đã cập nhật. |

## Câu hỏi cần xử lý

| ID | Nội dung | Người phụ trách |
|---|---|---|
| Q1 | Chọn OSM city-wide cho benchmark N2 (Hà Nội là phương án đề xuất; TP.HCM dự phòng). | Nguyễn Quang Thịnh |
| Q2 | Chọn feed GTFS công khai; ưu tiên Việt Nam nếu license và dữ liệu đạt yêu cầu. | Nguyễn Quang Thịnh |
| Q3 | Xác nhận dùng peak-hour speed profile hay có yêu cầu traffic realtime. | Nguyễn Tuấn Thành hỏi giảng viên |
| Q4 | Xác định nguồn đáng tin cậy để kiểm tra access của ba phương tiện tại Hòa Lạc. | Nguyễn Quang Thịnh |
| Q5 | Chốt định lý T2/Lean 4 hoặc xin giảng viên chấp thuận phương án khác. | Bùi Minh Trí nghiên cứu; Thành phối hợp hỏi giảng viên |
| Q6 | Chốt cấu hình benchmark và phương án runtime Python/C++/Rust. | Bùi Minh Trí |
| Q7 | Chọn các cổng/điểm test thực địa và cách lưu bằng chứng. | Cả nhóm |
| Q8 | Xác nhận cách đáp ứng yêu cầu F1 về quy mô dữ liệu; không thay đổi phạm vi sản phẩm Hòa Lạc. | Thành hỏi giảng viên; Thịnh chuẩn bị phương án dữ liệu |

## Quy trình làm việc

1. Branch của PR #10 là branch tích hợp Phase 0: `docs/phase-0-remaining-work-2026-12-12`.
2. Mỗi người tạo branch riêng từ head mới nhất của branch tích hợp, chỉ sửa phần được giao.
3. Mở PR công việc **vào branch tích hợp của PR #10**, không mở thẳng vào `main`.
4. Một thành viên khác review trước khi merge PR công việc.
5. Sau khi các phần việc hoàn tất, cả nhóm rà soát và cập nhật checklist/decision log; PR #10 mới được đưa ra review để merge vào `main`.
6. Không tự ý đổi phạm vi Hòa Lạc hoặc biến phương án đang chờ xác nhận thành quyết định đã chốt.

## Checklist hoàn thành Phase 0

- [ ] Ba thành viên xác nhận bảng phân công và reviewer.
- [ ] Q1, Q2, Q6 có lựa chọn kèm căn cứ; Q3, Q5, Q8 có phản hồi giảng viên hoặc ghi rõ đang chờ.
- [ ] Q4 có danh sách nguồn bằng chứng và giới hạn dữ liệu.
- [ ] Q7 có danh sách điểm kiểm thử và cách ghi nhận.
- [ ] Đề cương, README, kế hoạch, tech stack và routing spec nhất quán.
- [ ] Decision log Go/Go có điều kiện/No-Go được nhóm xác nhận.
- [ ] Handoff Phase 1 rõ đầu vào và người phụ trách.

**Ranh giới Phase:** Phase 0 chỉ chốt kế hoạch, quyết định, phân công và quy trình. Tải/kiểm định OSM, DIMACS, GTFS và khảo sát access thực tế thuộc Phase 1.