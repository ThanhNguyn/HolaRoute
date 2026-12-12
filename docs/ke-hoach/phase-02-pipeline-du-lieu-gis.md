# Phase 2 — Xây dựng pipeline dữ liệu GIS có thể tái lập

> **Trạng thái:** Chưa bắt đầu  
> **Nhánh kế hoạch:** `plan/project-roadmap`  
> **Phạm vi:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày cập nhật:** 12/12/2026

## 1. Mục tiêu và kết quả cần đạt

Chuyển snapshot đầu vào thành dữ liệu GIS chuẩn hóa, có phiên bản, có kiểm tra chất lượng và có thể tái tạo từ đầu.

## 2. Điều kiện đầu vào và phụ thuộc

Phase 1 đã Go/Go có điều kiện; boundary và OSM snapshot được khóa; danh mục lớp dữ liệu có nguồn.

Không được coi kế hoạch của phase trước là đầu ra đã nghiệm thu. Nếu đầu vào thiếu, chuyển task sang **Chờ đầu vào** hoặc **Cần xác minh** và ghi rõ phần việc bị ảnh hưởng.

## 3. Phạm vi và quyết định không được tự ý thay đổi

- Phạm vi địa lý vẫn là toàn khu đô thị ĐHQGHN tại Hòa Lạc.
- Bản đồ hiện trạng VNU và bản vẽ quy hoạch 2019 có vai trò khác nhau; quy hoạch không chứng minh đường đã tồn tại.
- Dữ liệu OSM phải giữ raw tags và source IDs.
- Dữ liệu access mơ hồ là `unknown`, không tự biến thành cho phép.
- Chỉ triển khai mode có dữ liệu và quyền tiếp cận đủ tin cậy.
- Thời gian nhanh nhất là ước tính theo mô hình tốc độ, không phải giao thông thời gian thực.
- Thay đổi ảnh hưởng phase khác phải được ghi decision record và review.

## 4. Kế hoạch thao tác theo gói việc

### 2.1 — Thiết kế schema và CRS

**Mục đích:** Chốt cấu trúc dữ liệu trước khi viết pipeline.

**Các bước thực hiện**
1. Liệt kê lớp thực tế: boundary, nodes, ways, relations, road segments, POIs, buildings, barriers, entrances và metadata.
2. Chốt CRS nguồn và CRS phân tích; giữ nguồn WGS84 nhưng dùng CRS chiếu phù hợp Hòa Lạc cho đo mét/diện tích.
3. Định nghĩa schema raw và normalized tách biệt; trường tối thiểu gồm source_type, source_id, geometry, raw_tags, snapshot_id, timestamp và evidence_status.
4. Định nghĩa enum access/evidence/review status, kiểu ID, đơn vị, nullability và khóa ổn định.
5. Không đổi OSM ID thành kiểu số dấu phẩy động; không dùng index dòng làm ID lâu dài.
6. Với geometry cắt/sửa, giữ reference tới geometry gốc và quy trình biến đổi.
7. Tạo fixture nhỏ chứa đối tượng giao cắt ranh giới, relation, tag phức tạp và geometry lỗi.

**Đầu ra bắt buộc**
- Schema JSON
- `docs/architecture/crs-and-geometry.md`
- Fixture schema

**Tiêu chí đạt**
- [ ] CRS/đơn vị rõ ràng.
- [ ] Raw tags không bị ghi đè.
- [ ] Mọi feature normalized truy nguyên về source.
- [ ] Schema từ chối dữ liệu sai.

### 2.2 — Nhập và cắt dữ liệu

**Mục đích:** Tự động hóa việc đọc snapshot và giữ vùng đệm kết nối.

**Stack tham chiếu:** Python ≥3.12 + OSMnx 2.2.0 (đề xuất tại 12/12/2026). OSMnx hỗ trợ `graph_from_pbf` để đọc snapshot PBF; Pyrosm 0.23.0 out-of-core chỉ là phương án benchmark, chưa mặc định thay OSMnx. Giữ raw PBF bất biến và manifest nguồn trước mọi biến đổi.

**Các bước bổ sung**
- [ ] Benchmark OSMnx `graph_from_pbf` và Pyrosm out-of-core trên cùng một PBF/boundary/hardware trước khi chọn parser.
- [ ] Kiểm tra parser có giữ đủ metadata/tags cần thiết (OSM IDs, version, timestamp, changeset, access, oneway, barrier); không suy access từ filter tải dữ liệu.
- [ ] Xuất GeoParquet cho bảng lớn, GeoPackage cho QA/QGIS; GraphML chỉ dùng interchange/debug, không mặc định làm runtime graph.

**Các bước thực hiện**
1. Chốt định dạng input: Overpass JSON, PBF hoặc extract đã được Phase 1 xác nhận.
2. Thiết kế cấu hình input/boundary/buffer/output/CRS/layers và chế độ dry-run.
3. Kiểm tra boundary valid/non-empty, CRS và hash trước khi đọc dữ liệu.
4. Cắt riêng vùng lõi và buffer; thêm cờ inside_core/inside_buffer để giữ vai trò từng feature.
5. Line vượt ranh được cắt cho phân tích nhưng vẫn giữ source ID và geometry gốc.
6. Nếu tự tải qua mạng, có timeout/retry có giới hạn, log và chế độ offline từ file đã tải.
7. Chạy hai lần cùng input vào thư mục khác nhau để so sánh tính xác định.

**Đầu ra bắt buộc**
- `scripts/fetch_osm.py`
- `scripts/import_gis.py`
- `scripts/clip_study_area.py`
- Tệp cấu hình mẫu

**Tiêu chí đạt**
- [ ] Pipeline chạy lại không sinh duplicate ngoài dự kiến.
- [ ] PBF import có báo cáo tags/metadata bị mất và lý do.
- [ ] Không mất source ID.
- [ ] Boundary sai làm pipeline dừng sớm.
- [ ] Có chế độ offline.

### 2.3 — Chuẩn hóa geometry và chất lượng

**Mục đích:** Phát hiện, ghi lại và cách ly dữ liệu lỗi thay vì che giấu.

**Các bước thực hiện**
1. Kiểm tra geometry rỗng/invalid, sai loại, tọa độ ngoài vùng, geometry lặp và feature ngoài buffer.
2. Phát hiện chiều dài bằng 0, quá ngắn/dài, điểm trùng liên tiếp và đường trùng hình học.
3. Kiểm tra POI/building thiếu tọa độ, tên hoặc loại; không tự suy tên hoặc tọa độ.
4. Chuẩn hóa kiểu chuỗi/trường truy vấn nhưng giữ nguyên raw values.
5. Với geometry sửa được, lưu bản gốc, phương pháp, geometry sau sửa và cờ geometry_repaired.
6. Phân biệt duplicate theo source ID với đường song song/khác tầng có vẻ gần nhau.
7. Đưa dữ liệu lỗi nghiêm trọng vào quarantine và lập báo cáo theo lớp.

**Đầu ra bắt buộc**
- `scripts/validate_gis.py`
- `data/processed/`
- `data/quarantine/`
- `docs/reports/data-quality-report.md`

**Tiêu chí đạt**
- [ ] Số lượng input/output giải thích được.
- [ ] Mọi sửa hình học có log.
- [ ] Không có feature bị xóa âm thầm.
- [ ] Quarantine không được xem là dữ liệu sạch.

### 2.4 — Manifest, versioning và snapshot diff

**Mục đích:** Làm cho dữ liệu định tuyến có thể tái lập và cập nhật.

**Các bước thực hiện**
1. Đặt snapshot ID bất biến theo nguồn/thời gian; không dùng latest làm định danh duy nhất.
2. Manifest ghi URL/file, query, timestamp, boundary hash, CRS, tool version, params, counts và SHA-256.
3. Manifest normalized trỏ tới raw snapshot và version script.
4. Viết diff theo source ID với added/removed/tags_changed/geometry_changed.
5. Không xóa lịch sử khi đối tượng biến mất trong snapshot mới.
6. Đưa script/schema/metadata vào Git, dữ liệu lớn vào storage/artifact phù hợp.
7. Thử tái tạo từ môi trường/thư mục sạch và so sánh checksum, feature count, geometry.

**Đầu ra bắt buộc**
- `data/manifests/<snapshot-id>.json`
- `scripts/compare_snapshots.py`
- `docs/data-reproducibility.md`

**Tiêu chí đạt**
- [ ] Có thể truy nguồn từ bất kỳ feature nào.
- [ ] Snapshot cũ được giữ.
- [ ] Checksum/count kiểm chứng được.
- [ ] Tái tạo không cần file ngoài không khai báo.


## 5. Trình tự thực hiện

1. **Thiết kế schema và CRS** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
2. **Nhập và cắt dữ liệu** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
3. **Chuẩn hóa geometry và chất lượng** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
4. **Manifest, versioning và snapshot diff** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.

Có thể chạy song song task chỉ khi chúng không cùng sửa một schema/file/nguồn dữ liệu chưa ổn định. Không chạy song song hai việc cùng ghi vào một đầu ra chung.

## 6. Cổng nghiệm thu phase

Từ snapshot và cấu hình đã ghi nhận có thể dựng lại kết quả tương đương; mọi feature vẫn truy nguyên được về nguồn.

Trước khi đóng phase:
- [ ] Các gói việc có trạng thái rõ ràng.
- [ ] Tất cả đầu ra cần thiết tồn tại và có link.
- [ ] Test/phương pháp kiểm tra đã chạy và có kết quả lưu lại.
- [ ] Các lỗi còn lại được phân loại theo mức độ/ảnh hưởng.
- [ ] Không có giả định chưa xác minh bị trình bày thành sự thật.
- [ ] File phase và kế hoạch tổng thể đã cập nhật.
- [ ] Có quyết định Go / Go có điều kiện / No-Go.

## 7. Rủi ro trọng yếu và cách phản ứng

| Rủi ro | Dấu hiệu nhận biết | Cách xử lý |
|---|---|---|
| Thiếu đầu vào | Không có nguồn/snapshot/schema hợp lệ | Chuyển Chờ đầu vào; không tự tạo dữ liệu thay thế |
| Bằng chứng yếu | Có kết quả nhưng không có nguồn/tái lập | Chuyển Cần xác minh; bổ sung log, nguồn và phương pháp |
| Mâu thuẫn thiết kế | Các tài liệu hoặc module đưa ra quyết định khác nhau | Dừng task phụ thuộc; ghi decision record và cập nhật nơi liên quan |
| Lỗi nghiệm thu | Code chạy nhưng output/test không đạt | Không đánh dấu hoàn thành; tạo issue và regression test |
| Scope creep | Xuất hiện tính năng ngoài phạm vi phase | Đưa vào backlog/Phase 10 hoặc đề xuất điều chỉnh có review |

## 8. Phân công và bàn giao

| Vai trò | Trách nhiệm |
|---|---|
| Trợ lý nghiên cứu/điều phối | Chia task, nghiên cứu nguồn, rà soát đầu ra, đối chiếu test, cập nhật file phase và kế hoạch tổng thể |
| Người dùng/nhóm | Cung cấp rubric, trả lời câu hỏi thực địa cần thiết, duyệt demo/thiết kế và quyết định thay đổi phạm vi |
| Agent lập trình | Code trong phạm vi được giao, thêm test, lưu log, cập nhật tài liệu và tạo PR |

### Mẫu giao việc cho agent

Mỗi task agent phải có đủ:
1. **Bối cảnh:** phase, mã task và mục tiêu.
2. **Đầu vào:** đường dẫn, commit SHA, snapshot ID, schema/API version.
3. **Phạm vi sửa:** file/thư mục được phép thay đổi.
4. **Đầu ra:** file/module/report phải tạo.
5. **Kiểm thử:** command, fixture và kết quả mong đợi.
6. **Giới hạn:** điều không được tự suy đoán hoặc thay đổi.
7. **Bàn giao:** cập nhật file phase, nhật ký và PR; không tự merge thay đổi quan trọng.

### Gói bàn giao cho phase tiếp theo

- Danh sách tệp/PR/commit đã nghiệm thu.
- Phiên bản dữ liệu/schema/API/graph liên quan.
- Hướng dẫn tái tạo hoặc chạy test.
- Những giới hạn còn tồn tại và người phụ trách.
- Những giả định được phép dùng ở phase sau; ghi riêng các giả định bị cấm.

## 9. Nhật ký thực thi riêng

| Ngày | Task ID | Người làm | Trạng thái | Thay đổi | Bằng chứng/commit | Bước tiếp theo |
|---|---|---|---|---|---|---|
| 11/12/2026 | Khởi tạo | Trợ lý | Đã lập kế hoạch | Tách phase thành gói việc, checklist và cổng nghiệm thu | `plan/project-roadmap` | Bắt đầu theo trạng thái thật của phase |
| — | — | — | — | — | — | — |

**Lưu ý:** có kế hoạch không đồng nghĩa công việc đã được thực hiện hoặc nghiệm thu.
