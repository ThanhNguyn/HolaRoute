# Kế hoạch tổng thể và nhật ký triển khai HolaRoute

> **Mục đích:** Đây là bảng điều phối và nguồn trạng thái chính của dự án. Chi tiết thao tác của từng phase được lưu thành từng tệp riêng trong [bộ kế hoạch theo phase](ke-hoach/README.md).
>
> **Ngày cập nhật:** 11/12/2026  
> **Nhánh kế hoạch chuẩn:** `plan/project-roadmap`  
> **Nhánh gốc:** `main`  
> **Phạm vi địa lý:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Trạng thái hiện tại:** Phase 0 đang rà soát; Phase 1 là công việc kế tiếp/cần thực thi. Chưa có bộ dữ liệu GIS hoàn chỉnh hoặc bộ định tuyến chạy được.

## 1. Tầm nhìn và kết quả cần đạt

HolaRoute là ứng dụng web tìm đường trên bản đồ, dùng lý thuyết đồ thị để mô hình hóa mạng lưới giao thông tại khu đô thị ĐHQGHN ở Hòa Lạc. Phiên bản đầu ưu tiên đi bộ và xe máy (chỉ bật khi dữ liệu quyền tiếp cận đủ tin cậy), cho phép chọn riêng phương tiện và tiêu chí tối ưu ngắn nhất/nhanh nhất. Kết quả cần có tuyến, khoảng cách, thời gian ước tính, chỉ dẫn từng chặng và cảnh báo về dữ liệu chưa chắc chắn.

Giao thông thời gian thực, ô tô, xe đạp và xe buýt là phần mở rộng có điều kiện, không được coi là tính năng đã có của bản đầu.

## 2. Các quyết định đã chốt

| Mã | Quyết định | Trạng thái |
|---|---|---|
| D-01 | Phạm vi nghiên cứu là toàn khu đô thị ĐHQGHN tại Hòa Lạc. | Đã chốt |
| D-02 | Ranh giới chính hướng tới khu đất ĐHQGHN khoảng 1.000 ha; hình học vẫn phải xác minh. Khu tái định cư 113,7 ha không tự động gộp vào mạng nội khu. | Đã chốt về phạm vi |
| D-03 | Bản đồ đô thị trên cổng VNU là nguồn tham chiếu hiện trạng được VNU công bố; cần ghi ngày truy cập và xác minh những đối tượng quan trọng. | Đã chốt |
| D-04 | Bản vẽ quy hoạch ghi năm 2019 là lớp quy hoạch/định hướng, không chứng minh đường đã xây dựng hoặc được phép lưu thông. | Đã chốt |
| D-05 | Bản đầu ưu tiên đi bộ và xe máy; mỗi chế độ chỉ bật khi dữ liệu đủ tin cậy. | Đã chốt |
| D-06 | Phương tiện và mục tiêu tối ưu là hai lựa chọn độc lập: ngắn nhất hoặc nhanh nhất. | Đã chốt |
| D-07 | Ô tô, xe đạp, xe buýt là phần mở rộng có điều kiện; xe buýt cần tuyến, điểm dừng và lịch trình đáng tin cậy. | Đã chốt |
| D-08 | Giữ thẻ OSM gốc và nguồn gốc; mọi chỉnh sửa thủ công phải được đánh dấu riêng. | Đã chốt |
| D-09 | Chưa chọn thuật toán tăng tốc/ngưỡng hiệu năng cuối cùng trước khi có số đo. | Đã chốt |

## 3. Lộ trình và trạng thái

| Phase | Tài liệu chi tiết | Trạng thái | Việc để chuyển tiếp |
|---:|---|---|---|
| 0 | [Khởi tạo và chốt yêu cầu](ke-hoach/phase-00-khoi-tao-va-chot-yeu-cau.md) | Đang rà soát | Đối chiếu đề bài/rubric và chốt yêu cầu bắt buộc |
| 1 | [Khảo sát và xác minh dữ liệu Hòa Lạc](ke-hoach/phase-01-khao-sat-va-xac-minh-du-lieu-hoa-lac.md) | Chờ thực hiện | Xác minh ranh giới, snapshot OSM, đối chiếu hiện trạng, báo cáo Go/No-Go |
| 2 | [Pipeline dữ liệu GIS](ke-hoach/phase-02-pipeline-du-lieu-gis.md) | Chưa bắt đầu | Chỉ sau Phase 1 Go/Go có điều kiện |
| 3 | [Mô hình đồ thị đa phương tiện](ke-hoach/phase-03-mo-hinh-do-thi-da-phuong-tien.md) | Chưa bắt đầu | Chỉ sau schema dữ liệu Phase 2 ổn định |
| 4 | [Thuật toán tìm đường](ke-hoach/phase-04-thuat-toan-tim-duong.md) | Chưa bắt đầu | Chỉ sau khi đồ thị Phase 3 được nghiệm thu |
| 5 | [Dịch vụ định tuyến API](ke-hoach/phase-05-dich-vu-dinh-tuyen-api.md) | Chưa bắt đầu | Cần hợp đồng engine Phase 4 ổn định |
| 6 | [Giao diện bản đồ](ke-hoach/phase-06-giao-dien-ban-do.md) | Chưa bắt đầu | Thiết kế có thể phác thảo sớm; tích hợp thật cần API |
| 7 | [Tích hợp và kiểm thử](ke-hoach/phase-07-tich-hop-va-kiem-thu-he-thong.md) | Chưa bắt đầu | Cần luồng backend/frontend kết nối được |
| 8 | [Đánh giá thực nghiệm và báo cáo](ke-hoach/phase-08-danh-gia-thuc-nghiem-va-bao-cao.md) | Chưa bắt đầu | Cần thuật toán ổn định và truy vấn cố định |
| 9 | [Đóng gói, triển khai và trình diễn](ke-hoach/phase-09-dong-goi-trien-khai-va-trinh-dien.md) | Chưa bắt đầu | Cần kiểm thử và báo cáo giới hạn |
| 10 | [Mở rộng sau phiên bản đầu](ke-hoach/phase-10-mo-rong-sau-phien-ban-dau.md) | Để sau | Có dữ liệu/nhu cầu mới; không chặn bản đầu |

**Đường găng:** Phase 0 → 1 → 2 → 3 → 4 → 5 và 6 → 7 → 8 → 9. Phase 5 và 6 có thể làm song song sau khi thống nhất hợp đồng API. Phase 10 không nằm trên đường găng phát hành.

## 4. Nguyên tắc triển khai

1. Không đoán dữ liệu địa lý hoặc dữ kiện thực địa.
2. Mọi kết luận dữ liệu có nguồn, ngày truy cập, phạm vi và phương pháp.
3. Phân biệt dữ liệu OSM, bản đồ hiện trạng VNU, nguồn độc lập và xác minh thực địa.
4. Không dùng đường trong quy hoạch 2019 làm đường hiện hữu nếu chưa có bằng chứng độc lập.
5. Không mặc định thiếu thẻ OSM là được phép đi; dữ liệu mơ hồ là `unknown`/`needs_review`.
6. Giữ thẻ gốc bên cạnh kết quả chuẩn hóa và suy luận.
7. Thời gian “nhanh nhất” là ước tính theo mô hình tốc độ, không phải traffic realtime.
8. Tính năng phải có dữ liệu, kiểm thử và tiêu chí nghiệm thu.
9. Agent không tự quyết định cổng đang mở, đường có cho xe máy đi hay phạm vi dự án.
10. Không hoàn thành phase chỉ dựa trên việc code chạy; phải có bằng chứng.

## 5. Quy tắc trạng thái

- `Chưa bắt đầu`: chưa có công việc thực chất.
- `Đang làm`: đã bắt đầu và có người phụ trách.
- `Chờ đầu vào`: bị chặn bởi dữ liệu/quyết định/quyền truy cập.
- `Cần xác minh`: có kết quả sơ bộ nhưng thiếu bằng chứng.
- `Hoàn thành`: đạt toàn bộ tiêu chí nghiệm thu và có liên kết bằng chứng.
- `Không triển khai`: đã loại khỏi phạm vi và có lý do.

Không dùng “gần xong” thay cho nghiệm thu.

## 6. Phân công mặc định

| Vai trò | Nhiệm vụ |
|---|---|
| Trợ lý nghiên cứu/điều phối | Tìm nguồn, phân tích, viết đặc tả/kế hoạch, rà soát bằng chứng và cập nhật nhật ký. |
| Người dùng/nhóm | Cung cấp rubric chính thức, xác minh câu hỏi thực địa, duyệt demo và kết luận học thuật. Không phải tự làm GIS/code nếu đã giao agent. |
| Agent lập trình | Code theo task có đầu vào/đầu ra/test, làm trên nhánh riêng, cập nhật tài liệu và tạo PR. Không tự đổi phạm vi hoặc bịa dữ liệu. |

## 7. Quy tắc Git và giao việc

- Không làm trực tiếp trên `main`; dùng nhánh theo mục đích và PR.
- Mỗi task agent phải có bối cảnh, phase/task ID, đầu vào/phiên bản, phạm vi tệp, đầu ra, test, giới hạn và yêu cầu bàn giao.
- Không ghi đè thay đổi khi chưa fetch bản mới và kiểm tra lịch sử.
- Dữ liệu thô lớn lưu ngoài Git; repo lưu script, metadata, schema, báo cáo và dữ liệu mẫu nhỏ.

## 8. Việc đang mở

- [ ] Đối chiếu đề bài chính thức/rubric với Phase 0.
- [ ] Xác minh hình học và thẻ của OSM `way/923220611` (đối tượng ứng viên, không mặc định là ranh giới).
- [ ] Tìm nguồn ranh giới GIS chính thức.
- [ ] Chốt phương pháp tạo `hoa-lac-study-area.geojson`.
- [ ] Lấy snapshot OSM và ghi metadata.
- [ ] Kiểm kê đường, vật cản, lối vào, POI và quyền đi bộ/xe máy.
- [ ] Đối chiếu với bản đồ hiện trạng VNU; giữ quy hoạch 2019 thành lớp riêng.
- [ ] Kiểm tra liên thông theo phương tiện và ra quyết định Phase 1.

## 9. Nhật ký tổng thể

| Ngày | Phase | Thay đổi | Kết quả/bằng chứng |
|---|---|---|---|
| 11/12/2026 | 0 | Khởi tạo repo và tài liệu nền. | Có README, đặc tả định tuyến và khảo sát sơ bộ. |
| 11/12/2026 | 0–1 | Tạo nhánh kế hoạch Phase 1. | Có kế hoạch khảo sát ban đầu; chưa có snapshot GIS đã xác minh. |
| 11/12/2026 | Toàn dự án | Tạo roadmap Phase 0–10 trên nhánh `plan/project-roadmap`. | Có lộ trình, đầu ra, tiêu chí nghiệm thu, phụ thuộc và phân công. |
| 11/12/2026 | Toàn dự án | Tách chi tiết Phase 0–10 thành 11 tài liệu riêng. | Mỗi phase có ma trận công việc, thứ tự thực thi, rủi ro, hướng dẫn bàn giao và nhật ký riêng. |

## 10. Cách cập nhật sau mỗi phiên

1. Đọc tài liệu tổng thể và file phase đang hoạt động.
2. Khi bắt đầu task, cập nhật trạng thái và người phụ trách trong file phase.
3. Khi xong, thêm link tới file, PR, commit, test log hoặc báo cáo.
4. Nếu bị chặn, dùng `Chờ đầu vào` hoặc `Cần xác minh`; ghi nguyên nhân.
5. Sau phiên làm việc, cập nhật cả file phase và bảng tổng thể này.
6. Chỉ chuyển phase khi đã kiểm tra cổng nghiệm thu và ghi quyết định Go/Go có điều kiện/No-Go.

**Ưu tiên hiện tại:** hoàn thành Phase 0 ở mức đối chiếu rubric, sau đó tập trung Phase 1. Không bắt đầu xây dựng bộ định tuyến trước khi có dữ liệu đủ tin cậy.
