# Kế hoạch tổng thể và nhật ký triển khai HolaRoute

> **Nguồn trạng thái chính của dự án.** Chi tiết thao tác của từng phase được lưu trong [bộ kế hoạch chi tiết](ke-hoach/README.md). Sau mỗi phiên, phải cập nhật file phase đang hoạt động và đồng bộ trạng thái ở đây.
>
> **Nhánh kế hoạch:** `plan/project-roadmap`  
> **Hồ sơ nguồn và công nghệ:** [Nguồn dữ liệu và tech stack](NGUON_DU_LIEU_VA_TECH_STACK.md). Các đề xuất stack chỉ thành quyết định sau review và thử nghiệm.  
> **Nhánh gốc:** `main`  
> **Phạm vi:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Ngày cập nhật:** 12/12/2026

## 1. Tầm nhìn

HolaRoute là ứng dụng web tìm đường dùng lý thuyết đồ thị để mô hình hóa mạng giao thông tại khu đô thị ĐHQGHN Hòa Lạc. Bản đầu ưu tiên đi bộ và xe máy khi dữ liệu đủ tin cậy; người dùng chọn phương tiện và mục tiêu ngắn nhất/nhanh nhất độc lập. Hệ thống trả tuyến, khoảng cách, thời gian ước tính, hướng dẫn nếu backend hỗ trợ và cảnh báo dữ liệu.

Ô tô, xe đạp, xe buýt và giao thông thời gian thực là phần mở rộng có điều kiện.

## 2. Quyết định đã chốt

| Mã | Quyết định | Trạng thái |
|---|---|---|
| D-01 | Phạm vi toàn khu đô thị ĐHQGHN tại Hòa Lạc. | Đã chốt |
| D-02 | Hình học boundary vẫn phải xác minh; khu tái định cư không tự động nhập mạng nội khu. | Đã chốt về phạm vi |
| D-03 | Bản đồ hiện trạng VNU là tham chiếu hiện trạng VNU công bố. | Đã chốt |
| D-04 | Bản vẽ quy hoạch 2019 là lớp định hướng, không chứng minh đường hiện hữu. | Đã chốt |
| D-05 | Bản đầu ưu tiên đi bộ và xe máy theo điều kiện dữ liệu. | Đã chốt |
| D-06 | Mode và objective độc lập. | Đã chốt |
| D-07 | Ô tô/xe đạp/xe buýt là mở rộng có điều kiện. | Đã chốt |
| D-08 | Giữ raw OSM tags và source IDs; thay đổi thủ công phải đánh dấu. | Đã chốt |
| D-09 | Không chọn thuật toán tăng tốc/ngưỡng hiệu năng cuối cùng trước benchmark. | Đã chốt |

## 3. Lộ trình và trạng thái

| Phase | Tài liệu | Trạng thái | Điều kiện chuyển |
|---:|---|---|---|
| 0 | [Khởi tạo và chốt yêu cầu](ke-hoach/phase-00-khoi-tao-va-chot-yeu-cau.md) | Đầu ra đã lập; chờ nhóm duyệt (đề xuất Go có điều kiện) | Xem cổng nghiệm thu trong file phase |
| 1 | [Khảo sát và xác minh dữ liệu Hòa Lạc](ke-hoach/phase-01-khao-sat-va-xac-minh-du-lieu-hoa-lac.md) | Phase hoạt động; chưa có bộ dữ liệu GIS đã xác minh | Xem cổng nghiệm thu trong file phase |
| 2 | [Xây dựng pipeline dữ liệu GIS có thể tái lập](ke-hoach/phase-02-pipeline-du-lieu-gis.md) | Chưa bắt đầu | Xem cổng nghiệm thu trong file phase |
| 3 | [Xây dựng mô hình đồ thị đa phương tiện](ke-hoach/phase-03-mo-hinh-do-thi-da-phuong-tien.md) | Chưa bắt đầu | Xem cổng nghiệm thu trong file phase |
| 4 | [Phát triển và đánh giá thuật toán tìm đường](ke-hoach/phase-04-thuat-toan-tim-duong.md) | Chưa bắt đầu | Xem cổng nghiệm thu trong file phase |
| 5 | [Xây dựng dịch vụ định tuyến API](ke-hoach/phase-05-dich-vu-dinh-tuyen-api.md) | Chưa bắt đầu | Xem cổng nghiệm thu trong file phase |
| 6 | [Xây dựng giao diện bản đồ](ke-hoach/phase-06-giao-dien-ban-do.md) | Chưa bắt đầu | Xem cổng nghiệm thu trong file phase |
| 7 | [Tích hợp và kiểm thử toàn hệ thống](ke-hoach/phase-07-tich-hop-va-kiem-thu-he-thong.md) | Chưa bắt đầu | Xem cổng nghiệm thu trong file phase |
| 8 | [Đánh giá thực nghiệm và hoàn thiện học thuật](ke-hoach/phase-08-danh-gia-thuc-nghiem-va-bao-cao.md) | Chưa bắt đầu | Xem cổng nghiệm thu trong file phase |
| 9 | [Đóng gói, triển khai và trình diễn](ke-hoach/phase-09-dong-goi-trien-khai-va-trinh-dien.md) | Chưa bắt đầu | Xem cổng nghiệm thu trong file phase |
| 10 | [Mở rộng sau phiên bản đầu](ke-hoach/phase-10-mo-rong-sau-phien-ban-dau.md) | Để sau — không chặn phát hành | Xem cổng nghiệm thu trong file phase |

## 4. Đường găng và quan hệ phụ thuộc

Phase 0 → 1 → 2 → 3 → 4 → 5 và 6 → 7 → 8 → 9. Phase 5 và 6 có thể làm song song sau khi API contract được chốt. Phase 10 không nằm trên đường găng phát hành.

## 5. Nguyên tắc không được phá vỡ

1. Không đoán tọa độ, ranh giới, đường, cổng, POI hoặc tuyến xe buýt.
2. Phân biệt OSM, bản đồ hiện trạng VNU, nguồn độc lập, xác minh thực địa và quy hoạch 2019.
3. Thiếu OSM tag không đồng nghĩa được phép đi; unknown không vào route mặc định.
4. Giữ raw tags và nguồn gốc.
5. Thời gian nhanh nhất là estimate theo mô hình tốc độ, không phải traffic realtime.
6. Chỉ bật mode khi data/access đủ tin cậy.
7. Không đóng phase nếu thiếu output/test/evidence.
8. Agent không được tự quyết định dữ kiện thực địa hoặc đổi phạm vi.
9. Thay đổi schema/API/access/boundary phải có decision record và review.

## 6. Quy tắc trạng thái

- Chưa bắt đầu: chưa có công việc thực chất.
- Đang làm: đã bắt đầu và có người phụ trách.
- Chờ đầu vào: thiếu data/quyết định/quyền.
- Cần xác minh: có kết quả sơ bộ nhưng chưa đủ evidence.
- Hoàn thành: đạt toàn bộ tiêu chí và có link bằng chứng.
- Không triển khai: loại khỏi phạm vi, có lý do.

## 7. Phân công

- Trợ lý nghiên cứu/điều phối: tìm nguồn, lập kế hoạch, rà soát bằng chứng và cập nhật nhật ký.
- Người dùng/nhóm: cung cấp rubric, xác minh câu hỏi thực địa, duyệt demo và quyết định phạm vi.
- Agent lập trình: code task có đầu vào/đầu ra/test trên branch riêng, cập nhật tài liệu và tạo PR.

## 8. Quy tắc Git và giao agent

Không làm trực tiếp trên main. Mỗi task agent phải nêu phase/task ID, bối cảnh, đầu vào/version, phạm vi file, output, test, giới hạn và hướng bàn giao. Không giao kiểu “làm toàn bộ HolaRoute”. Dữ liệu raw lớn để ngoài Git.

## 9. Việc đang mở

- [ ] Review và chốt các đề xuất kỹ thuật trong [hồ sơ nguồn và tech stack](NGUON_DU_LIEU_VA_TECH_STACK.md).
- [ ] Tải/kiểm định ba file DIMACS FLA và ghi SHA-256; trang chính thức đã truy cập được nhưng binary chưa xác minh.

- [ ] Đối chiếu rubric/đề bài chính thức theo Phase 0.
- [ ] Nhóm cung cấp đề bài PDF/rubric (SRC-001…004) và duyệt các quyết định D-10…D-15.
- [ ] Xác minh geometry của OSM way/923220611; đây chỉ là ứng viên boundary.
- [ ] Tìm nguồn boundary GIS chính thức.
- [ ] Tạo boundary GeoJSON có nguồn/CRS.
- [ ] Lấy OSM snapshot kèm metadata/checksum.
- [ ] Kiểm kê road/access/POI/barrier.
- [ ] Đối chiếu bản đồ hiện trạng VNU, giữ quy hoạch 2019 riêng.
- [ ] Audit connectivity và ra quyết định Phase 1.

## 10. Nhật ký tổng thể

| Ngày | Phase | Thay đổi | Bằng chứng |
|---|---|---|---|
| 11/12/2026 | 0 | Khởi tạo repo, README, spec định tuyến và khảo sát sơ bộ. | Tài liệu trong main |
| 11/12/2026 | 0–1 | Tạo nhánh kế hoạch ban đầu và roadmap tổng thể. | `plan/project-roadmap` |
| 11/12/2026 | 0–10 | Mỗi phase có một file riêng với mục tiêu, task, output và nghiệm thu. | `docs/ke-hoach/` |
| 11/12/2026 | 0–10 | Mở rộng từng file thành hướng dẫn thực thi nhiều bước, checklist, risk và handoff agent. | Commit trên nhánh kế hoạch |
| 12/12/2026 | Research | Thêm hồ sơ nguồn dữ liệu/tech stack; cập nhật DIMACS, OSMnx/PBF, Pyrosm, GeoParquet, runtime graph, API/map/tile policy và benchmark strategy. | `docs/NGUON_DU_LIEU_VA_TECH_STACK.md` |
| 12/12/2026 | 0 | Tạo đầu ra Phase 0: ma trận yêu cầu, câu hỏi mở, phạm vi/use case/nghiệm thu, danh mục nguồn, sổ bằng chứng, chính sách dữ liệu, quy trình đóng góp và biên bản. | `plan/phase-0-requirements`, `docs/reports/phase-00-review.md` |

## 11. Cách cập nhật sau mỗi phiên

1. Đọc file phase hiện tại và kiểm tra đầu vào.
2. Khi bắt đầu task, cập nhật trạng thái/người phụ trách.
3. Khi xong, thêm link output/test/log/PR/commit.
4. Nếu bị chặn, ghi rõ lý do và bước tiếp theo.
5. Cập nhật cả file phase và bảng tổng thể.
6. Chỉ chuyển phase sau Go/Go có điều kiện/No-Go có bằng chứng.
