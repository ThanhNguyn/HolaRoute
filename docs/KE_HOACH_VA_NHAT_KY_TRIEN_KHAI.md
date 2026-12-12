# Kế hoạch tổng thể và nhật ký triển khai HolaRoute

> **Nguồn trạng thái chính của dự án.** Chi tiết thao tác của từng phase được lưu trong [bộ kế hoạch chi tiết](ke-hoach/README.md). Sau mỗi phiên, phải cập nhật file phase đang hoạt động và đồng bộ trạng thái ở đây.
>
> **Hồ sơ nguồn và công nghệ:** [Nguồn dữ liệu và tech stack](NGUON_DU_LIEU_VA_TECH_STACK.md). Các đề xuất stack chỉ thành quyết định sau review và thử nghiệm.  
> **Nhánh gốc:** `main`  
> **Phạm vi:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Ngày cập nhật:** 12/12/2026

## 1. Tầm nhìn

HolaRoute là ứng dụng web theo Đề tài 18 với phạm vi sản phẩm và khảo sát là toàn khu đô thị ĐHQGHN tại Hòa Lạc. Bản đầu triển khai đồng thời ô tô, xe máy và đi bộ theo F3; F5, F6 và F7 là bắt buộc. OSM Hòa Lạc phục vụ sản phẩm; OSM city-wide Hà Nội/TP.HCM và DIMACS là hai bộ benchmark bắt buộc theo N2. Q8 trong Phase 0 xác định có cần chạy thêm pipeline city-wide để chứng minh F1 hay không; GTFS công khai phục vụ F7/N4.

Xe đạp, hub labeling và CRP là hướng mở rộng; không đẩy ô tô, F5, F6 hoặc F7 sang Phase 10. Traffic realtime không được giả định nếu không có nguồn.

## 2. Quyết định đã chốt

> Nguồn chuẩn yêu cầu/phạm vi/câu hỏi mở: [Phase 0](ke-hoach/phase-00-khoi-tao-va-chot-yeu-cau.md).

| Mã | Quyết định | Trạng thái |
|---|---|---|
| D-01 | Phạm vi toàn khu đô thị ĐHQGHN tại Hòa Lạc. | Đã chốt |
| D-02 | Hình học boundary vẫn phải xác minh; khu tái định cư không tự động nhập mạng nội khu. | Đã chốt về phạm vi |
| D-03 | Bản đồ hiện trạng VNU là tham chiếu hiện trạng VNU công bố. | Đã chốt |
| D-04 | Bản vẽ quy hoạch 2019 là lớp định hướng, không chứng minh đường hiện hữu. | Đã chốt |
| D-05 | Bản đầu gồm đồng thời ô tô, xe máy và đi bộ theo F3; access profile được kiểm định riêng. | Đã chốt theo đề |
| D-06 | Mode và objective độc lập. | Đã chốt |
| D-07 | F5/F6/F7 và T1–T6 là bắt buộc; xe đạp/hub labeling/CRP mới là mở rộng. | Đã chốt theo đề |
| D-08 | Giữ raw OSM tags và source IDs; thay đổi thủ công phải đánh dấu. | Đã chốt |
| D-09 | T3 và các ngưỡng N2 là bắt buộc theo đề; benchmark dùng để đánh giá kết quả thực tế, chọn cấu hình/tối ưu và xác định khả năng đạt ngưỡng, không phải để quyết định bỏ thuật toán hoặc bỏ ngưỡng. | Đã chốt theo đề |
| D-10 | Thống nhất bộ trạng thái dữ liệu `osm_only`, `vnu_current_map`, `independently_verified`, `field_verified`, `under_construction`, `planned_2019`, `unknown` trong toàn repo. | Đề xuất, chờ nhóm duyệt |
| D-11 | Bảng phân công owner/reviewer ba thành viên theo Phase 0 Mục 4.0; PR vào main cần ít nhất một thành viên khác review. | Đề xuất, chờ nhóm xác nhận |
| D-12 | Dùng phương án Q1–Q8 trong Phase 0 Mục 6.1 làm mặc định làm việc; câu cần giảng viên xác nhận vẫn giữ mở. | Đề xuất, chờ chốt |
| D-13 | Chưa khóa/tuyên bố đạt N1–N4 khi chưa có benchmark thật; thay đổi ngưỡng phải có chấp thuận của giảng viên. | Đề xuất, chờ nhóm duyệt |
| D-14 | Quyết định Phase 0: **Go có điều kiện** — bắt đầu Phase 1, chưa tuyên bố hoàn thành sản phẩm/benchmark. | Đề xuất, chờ nhóm ký duyệt |

## 3. Lộ trình và trạng thái

| Phase | Tài liệu | Trạng thái | Điều kiện chuyển |
|---:|---|---|---|
| 0 | [Khởi tạo và chốt yêu cầu](ke-hoach/phase-00-khoi-tao-va-chot-yeu-cau.md) | Đang rà soát | Xem cổng nghiệm thu trong file phase |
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

## 8. Quy trình làm việc nội bộ

Git/PR/CI chỉ phục vụ yêu cầu R9 và quản lý đóng góp của ba thành viên; không xây dựng quy trình contributor/open-source. Mỗi yêu cầu có owner/reviewer; main nhận thay đổi qua PR có ít nhất một thành viên khác review. Quy trình này chỉ áp dụng nội bộ ba thành viên và được mô tả tại Phase 0.

## 9. Quy tắc Git và giao agent

Không làm trực tiếp trên main. Mỗi task agent phải nêu phase/task ID, bối cảnh, đầu vào/version, phạm vi file, output, test, giới hạn và hướng bàn giao. Không giao kiểu “làm toàn bộ HolaRoute”. Dữ liệu raw lớn để ngoài Git.

## 10. Việc đang mở

### Phase 0 — Chốt đề cương và tổ chức nhóm

- [x] Tạo đề cương GĐ1 dài 2–3 trang theo yêu cầu học phần, dựa trên ma trận và phạm vi đã chốt trong [Phase 0](ke-hoach/phase-00-khoi-tao-va-chot-yeu-cau.md). Bản nháp tại [đề cương GĐ1](de-cuong-giai-doan-1.md).
- [ ] Chốt tên ba thành viên, vai trò, owner/reviewer cho từng nhóm yêu cầu; không chỉ dừng ở vai trò chung. Đã có bảng đề xuất ở Phase 0 Mục 4.0, chờ nhóm xác nhận.
- [ ] Xử lý các câu hỏi Q1–Q8 trong Phase 0: chốt OSM city-wide benchmark riêng cho N2, GTFS, speed profile F5, nguồn xác minh access tại Hòa Lạc, định lý Lean 4 và benchmark runtime. Đã có phương án đề xuất ở Phase 0 Mục 6.1; Q3, Q5, Q8 cần giảng viên xác nhận.
- [ ] Review và chốt các đề xuất kỹ thuật trong [hồ sơ nguồn dữ liệu và tech stack](NGUON_DU_LIEU_VA_TECH_STACK.md).
- [ ] Lập decision log Go/Go có điều kiện/No-Go và handoff sang Phase 1. Đã có đề xuất Go có điều kiện ở Phase 0 Mục 8; chờ nhóm ký duyệt.

### Phase 1 — Dữ liệu và khảo sát thực tế (chưa nghiệm thu)

- [ ] Xác minh geometry/boundary Hòa Lạc và tìm nguồn GIS chính thức; `way/923220611` vẫn chỉ là ứng viên, chưa được coi là boundary đã xác minh.
- [ ] Tạo boundary GeoJSON có nguồn, CRS và checksum.
- [ ] Chốt và tải OSM snapshot cho toàn khu đô thị ĐHQGHN tại Hòa Lạc; tải thêm OSM city-wide Hà Nội/TP.HCM riêng làm benchmark N2; lưu metadata/checksum từng bộ.
- [ ] Tải/kiểm định DIMACS 9th weighted FLA files; xác minh đúng biến thể, license, ngày tải và SHA-256.
- [ ] Chọn GTFS công khai phù hợp F7/N4; validate service calendar, timezone, stops, trips và stop_times.
- [ ] Kiểm kê road/access/POI/barrier và restriction riêng cho ô tô, xe máy, đi bộ; giữ raw tags và unknown.
- [ ] Đối chiếu bản đồ hiện trạng VNU; giữ quy hoạch 2019 như lớp định hướng riêng.
- [ ] Audit connectivity, các cổng/lối nối và tuyến test; lưu bằng chứng và ra quyết định Phase 1.

Không tick các mục chỉ vì đã có mô tả trong plan. Chỉ tick khi có tài liệu đầu ra, quyết định hoặc dữ liệu/test evidence tương ứng.

## 11. Nhật ký tổng thể

| Ngày | Phase | Thay đổi | Bằng chứng |
|---|---|---|---|
| 11/12/2026 | 0 | Khởi tạo repo, README, spec định tuyến và khảo sát sơ bộ. | Tài liệu trong main |
| 12/12/2026 | Đồng bộ đề tài 18 | Rà soát và đồng bộ yêu cầu F/T/N, phạm vi ba mode và các phase theo PDF gốc. | PR #7 |
| 11/12/2026 | 0–10 | Mỗi phase có một file riêng với mục tiêu, task, output và nghiệm thu. | `docs/ke-hoach/` |
| 11/12/2026 | 0–10 | Mở rộng từng file thành hướng dẫn thực thi nhiều bước, checklist, risk và handoff agent. | Commit trên nhánh kế hoạch |
| 12/12/2026 | Research | Thêm hồ sơ nguồn dữ liệu/tech stack; cập nhật DIMACS, OSMnx/PBF, Pyrosm, GeoParquet, runtime graph, API/map/tile policy và benchmark strategy. | `docs/NGUON_DU_LIEU_VA_TECH_STACK.md` |
| 12/12/2026 | 0 | Thêm đề cương GĐ1, phân công đề xuất, phương án Q1–Q8, decision log Go có điều kiện; thống nhất từ vựng trạng thái dữ liệu và sửa mục trùng trong kế hoạch. | `docs/de-cuong-giai-doan-1.md`, Phase 0 Mục 4.0/6.1/8 |

## 12. Cách cập nhật sau mỗi phiên

1. Đọc file phase hiện tại và kiểm tra đầu vào.
2. Khi bắt đầu task, cập nhật trạng thái/người phụ trách.
3. Khi xong, thêm link output/test/log/PR/commit.
4. Nếu bị chặn, ghi rõ lý do và bước tiếp theo.
5. Cập nhật cả file phase và bảng tổng thể.
6. Chỉ chuyển phase sau Go/Go có điều kiện/No-Go có bằng chứng.
