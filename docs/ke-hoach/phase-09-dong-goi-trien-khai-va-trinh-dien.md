# Phase 9 — Đóng gói, triển khai và trình diễn

> **Trạng thái:** Đang thực hiện  
> **Phạm vi:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày cập nhật:** 27/12/2026

## 1. Mục tiêu và kết quả cần đạt

Tạo phiên bản có thể cài đặt, chạy lại, triển khai và trình diễn ổn định trên môi trường xác định.

## 2. Điều kiện đầu vào và phụ thuộc

Phase 8 đã hợp nhất vào `main` (**PR #55**, `fee6c04`, `Go có điều kiện`). Đã đạt: `N1` (`50.000/50.000`), **`N2` trọn bộ cả 3 đồ thị C++20** (DIMACS `distance` `115.66×`, DIMACS `travel-time` `326.28×`, OSM Hà Nội `161.01×`, `0` mismatch), `N4` (`1.000/1.000` GTFS AM), `R8` (`21.68×` / `1.23×`), Lean 4 `M6` (`LEAN_EXIT=0`), bộ logo/favicon `HolaRoute`. Điều kiện mở: `N3` (OSRM) và `access=unknown` Hòa Lạc (`osm_heuristic_demo` chỉ dùng cho bản demo).

Không được coi kế hoạch của phase trước là đầu ra đã nghiệm thu. Nếu đầu vào thiếu, chuyển task sang **Chờ đầu vào** hoặc **Cần xác minh** và ghi rõ phần việc bị ảnh hưởng.

## 3. Kế hoạch thao tác theo gói việc

### 9.1 — Khóa phiên bản và đóng gói

**Mục đích:** Không phụ thuộc môi trường máy phát triển.

**Các bước thực hiện**
1. Chốt runtime, compiler, package manager, dependency versions và lockfiles.
2. Tách cấu hình mẫu khỏi secret; tạo `.env.example` an toàn, mô tả từng biến.
3. Liệt kê graph, manifest, POI index, map config và demo data phải có.
4. Tạo lệnh install, config validation, checksum verification, start services và health check.
5. Chuẩn bị dataset demo nhỏ có nguồn/license, không nhúng dữ liệu thô lớn không cần thiết.
6. Thử clone mới/container sạch; đảm bảo không dùng local files không khai báo.
7. Ghi app version, commit SHA và graph snapshot trong release metadata.

**Đầu ra bắt buộc**
- Lockfiles
- `.env.example`
- Dockerfile/compose nếu chọn
- `docs/INSTALL.md`
- Demo manifest

**Tiêu chí đạt**
- [ ] Cài đặt mới thành công.
- [ ] Không chứa secret.
- [ ] Graph checksum được xác minh.
- [ ] Có health check.

### 9.2 — Triển khai và phương án dự phòng

**Mục đích:** Có nơi chạy demo và cách phục hồi khi hosting/mạng lỗi.

**Các bước thực hiện**
1. Chọn hosting theo ngân sách, CPU/RAM/storage và khả năng chạy backend; ghi lý do.
2. Tách frontend/backend/data storage, cấu hình endpoint qua environment.
3. Thiết lập TLS/domain nếu public, health/readiness, logs, restart policy và resource limits.
4. Giới hạn CORS/request size/endpoint; không public raw graph nếu không cần.
5. Chuẩn bị local/offline fallback với graph snapshot đóng gói.
6. Thử từ máy khác: mở app, search POI, route, no-route, health và restart.
7. Viết runbook lỗi provider/mạng và rollback version.

**Đầu ra bắt buộc**
- Deployment config
- `docs/operations/deployment.md`
- `docs/operations/rollback-and-offline.md`
- Deployment test report

**Tiêu chí đạt**
- [ ] Health check hoạt động.
- [ ] Secret không vào frontend.
- [ ] Offline fallback có thể chạy.
- [ ] Route test ở môi trường đích.

### 9.3 — Tài liệu sử dụng và bảo trì

**Mục đích:** Cho phép người mới cài, dùng, cập nhật và xử lý lỗi.

**Các bước thực hiện**
1. Viết hướng dẫn cài theo môi trường, prerequisite, versions, storage và lệnh.
2. Viết user guide: chọn điểm, mode, objective, đọc distance/ETA/warning và hiểu coverage.
3. Viết quy trình update OSM: snapshot, manifest validation, diff, pipeline, audit, graph build và release.
4. Viết rollback app/graph; giữ bản đang chạy tới khi bản mới qua kiểm thử.
5. Liệt kê lỗi thường gặp: graph missing, checksum mismatch, API not ready, tile errors, POI not found, no-route.
6. Ghi attribution/license và cảnh báo tuân thủ biển báo/quy định tại thực địa.
7. Kiểm chứng mọi command trên môi trường sạch.

**Đầu ra bắt buộc**
- `docs/INSTALL.md`
- `docs/USER_GUIDE.md`
- `docs/operations/MAINTENANCE.md`
- `docs/operations/TROUBLESHOOTING.md`

**Tiêu chí đạt**
- [ ] Người mới làm theo không cần hỏi tác giả.
- [ ] Commands khớp release.
- [ ] Update/rollback được mô tả.
- [ ] Giới hạn được công bố.

### 9.4 — Diễn tập và phát hành

**Mục đích:** Khóa kịch bản demo và release có thể tái lập.

**Các bước thực hiện**
1. Chọn cặp điểm đã xác minh và route tái lập trên snapshot phát hành.
2. Chuẩn bị mode/objective comparison chỉ với chế độ đã nghiệm thu.
3. Chuẩn bị no-route/unsupported scenario để chứng minh xử lý giới hạn.
4. Diễn tập trên máy/mạng/màn hình dự kiến; ghi bước thao tác và thời gian tải.
5. Chuẩn bị screenshot/video và local fallback; phân biệt clip dự phòng với demo trực tiếp.
6. Khóa commit, graph snapshot, config và release notes.
7. Kiểm tra links, license, attribution, known limitations và rollback trước khi phát hành.

**Đầu ra bắt buộc**
- `docs/DEMO.md`
- Release tag/notes
- Rehearsal checklist
- Ảnh/video dự phòng

**Tiêu chí đạt**
- [ ] Demo end-to-end.
- [ ] Route có nguồn và status.
- [ ] Fallback hoạt động.
- [ ] Release gắn commit và snapshot.

### 9.5 — Audit hồ sơ nộp theo yêu cầu học phần

**Các bước**
1. Rà báo cáo PDF 25–40 trang theo cấu trúc Phụ lục A; có mô hình toán, chứng minh, độ phức tạp, Lean 4, thiết kế phần mềm, kiểm thử, thực nghiệm và hạn chế.
2. Khóa source Git, tag v1.0 và bản nén tại thời điểm nộp.
3. Xác nhận sản phẩm có URL truy cập được hoặc chạy bằng một lệnh trên máy sạch.
4. Chuẩn bị video demo tối đa 5 phút, thể hiện luồng chính và ít nhất một ca kiểm chứng tính đúng.
5. Chuẩn bị slide bảo vệ và bảng phân công có xác nhận của các thành viên.
6. Khai báo công cụ AI đã dùng, mục đích và phần nội dung chịu ảnh hưởng; nhóm chịu trách nhiệm hoàn toàn về code, proof và số liệu.
7. Kiểm tra attribution/license OSM/GTFS/DIMACS/OSRM và nguồn dữ liệu được dùng trong báo cáo/demo.

**Tiêu chí đạt**
- [ ] Có đủ mọi deliverable theo đề.
- [ ] Source/tag/artifact khớp với phiên bản demo.
- [ ] Hướng dẫn tái lập đã chạy trên môi trường sạch.

## 4. Cổng nghiệm thu phase

Chỉ phát hành khi hồ sơ học phần, source, demo và các bằng chứng M/R/F/T/N đã được kiểm tra. Không xem việc deploy thành công là thay thế nghiệm thu thuật toán hoặc benchmark.

Người khác cài theo hướng dẫn; demo chạy end-to-end; release gắn commit+graph snapshot; đủ báo cáo 25–40 trang, source/tag v1.0, sản phẩm chạy được, video ≤5 phút, slide, bảng phân công có xác nhận và khai báo AI.

Trước khi đóng phase:
- [ ] Các gói việc có trạng thái rõ ràng.
- [ ] Tất cả đầu ra cần thiết tồn tại và có link.
- [ ] Test/phương pháp kiểm tra đã chạy và có kết quả lưu lại.
- [ ] Các lỗi còn lại được phân loại theo mức độ/ảnh hưởng.
- [ ] Không có giả định chưa xác minh bị trình bày thành sự thật.
- [ ] File phase và kế hoạch tổng thể đã cập nhật.
- [ ] Có quyết định Go / Go có điều kiện / No-Go.
