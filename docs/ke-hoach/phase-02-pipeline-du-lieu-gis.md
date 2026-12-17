# Phase 2 — Xây dựng pipeline dữ liệu GIS có thể tái lập

> **Trạng thái:** Hoàn thành có điều kiện (`Go có điều kiện` sang Phase 3 — xem mục 4)  
> **Phạm vi:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày cập nhật:** 17/12/2026

## 1. Mục tiêu và kết quả cần đạt

Chuyển snapshot đầu vào thành dữ liệu GIS chuẩn hóa, có phiên bản, có kiểm tra chất lượng và có thể tái tạo từ đầu.

## 2. Điều kiện đầu vào và phụ thuộc

Phase 1 đã Go/Go có điều kiện; boundary và OSM snapshot được khóa; danh mục lớp dữ liệu có nguồn.

Không được coi kế hoạch của phase trước là đầu ra đã nghiệm thu. Nếu đầu vào thiếu, chuyển task sang **Chờ đầu vào** hoặc **Cần xác minh** và ghi rõ phần việc bị ảnh hưởng.

## 3. Kế hoạch thao tác theo gói việc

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
- [`docs/architecture/schemas/gis.schema.json`](../architecture/schemas/gis.schema.json)
- [`docs/architecture/crs-and-geometry.md`](../architecture/crs-and-geometry.md)
- Fixture schema: [`tests/fixtures/gis/schema-cases.json`](../../tests/fixtures/gis/schema-cases.json) + validator [`engine/formats/gis.py`](../../engine/formats/gis.py)

**Tiêu chí đạt**
- [x] CRS/đơn vị rõ ràng.
- [x] Raw tags không bị ghi đè.
- [x] Mọi feature normalized truy nguyên về source.
- [x] Schema từ chối dữ liệu sai.

### 2.2 — Nhập và cắt dữ liệu

**Mục đích:** Tự động hóa việc đọc snapshot và giữ vùng đệm kết nối.

**Stack tham chiếu:** Python ≥3.12 + OSMnx 2.2.0 (đề xuất tại 12/12/2026). OSMnx hỗ trợ `graph_from_pbf` để đọc snapshot PBF; Pyrosm 0.23.0 out-of-core chỉ là phương án benchmark, chưa mặc định thay OSMnx. Giữ raw PBF bất biến và manifest nguồn trước mọi biến đổi.

**Phân vai công cụ (16/12/2026):** `osmium extract` là lớp cắt PBF theo polygon, giữ toàn bộ object/tag OSM; OSMnx 2.2.0 `graph_from_pbf(filepath, *, network_type="all", simplify=True, retain_all=False)` là lớp đọc PBF đã cắt để dựng graph, không nhận polygon và không xuất PBF. `network_type=None` giữ mọi way nên chỉ dùng sau khi đã tiền lọc đúng ứng viên đường; nếu không, các way không phải đường cũng có thể thành cạnh. `graph_from_polygon`/`features_from_polygon` của OSMnx gọi Overpass, không phải clip PBF cục bộ. Vì vậy không cần cắt lại PBF Hà Nội bằng OSMnx.

**Cập nhật 16/12/2026 — OSM Hà Nội city-wide (phạm vi hẹp, chưa làm pipeline chung):**
- Đã cắt `data/processed/osm/hanoi-citywide.osm.pbf` từ `data/raw/vietnam-261214.osm.pbf` bằng `osmium extract --polygon` (chiến lược mặc định `complete_ways`, không lọc `highway=*`, không buffer).
- Boundary lấy từ chính PBF: relation `1903516` (`name=Thành phố Hà Nội`, `name:en=Hà Nội`, `boundary=administrative`, `admin_level=4`, `ISO3166-2=VN-HN`, `wikidata=Q1858`), chuyển PBF → GeoJSON bằng `osmium getid -r -t` + `osmium export --geometry-types=polygon -f geojson`; output `data/boundary/hanoi-citywide-boundary.geojson` là MultiPolygon hợp lệ (1 polygon, 0 lỗ, 5.537 đỉnh).
- Output: 2.533.617 nodes / 496.593 ways / 5.023 relations; `osmium fileinfo -e` và `osmium check-refs` pass (`Nodes in ways missing: 0`); SHA-256 input/output/boundary, lệnh tái lập và giới hạn `complete_ways` ghi tại `data/manifests/osm-hanoi-citywide.json` và `docs/NGUON_DU_LIEU_VA_TECH_STACK.md` mục 2.4.
- Đã script hóa bước Hà Nội bằng `scripts/fetch_osm.py` (offline, xác minh snapshot, tìm boundary duy nhất theo tags, extract, validate và cập nhật manifest) và `scripts/import_gis.py` (OSMnx → directed street graph GraphML, giữ OSM node/way IDs và nhóm tags cần thiết). Chạy bằng `python scripts/fetch_osm.py` và `micromamba run -p data/raw/tools/osmnx/env python scripts/import_gis.py`. Kết quả graph: 1.065.435 nodes / 2.256.523 directed edges / 207.831 OSM ways; GraphML 828.454.695 bytes bị Git ignore; chạy lại 2 lần cho cùng SHA-256, counts/hash ở manifest.
- Graph này là bước import đường bộ ban đầu, không phải toàn bộ object PBF hoặc compact CSR. OSMnx chỉ lưu selected tags, không giữ version/timestamp/changeset của từng OSM object; PBF là nguồn chuẩn. `network_type="all"` áp dụng bộ lọc mặc định của OSMnx, không phải evaluator access ba mode; chưa suy quyền đi.
- Sau bước Hà Nội: đã bổ sung `scripts/clip_study_area.py`, `scripts/validate_gis.py`, `scripts/compare_snapshots.py` và `scripts/build_graph_from_geojson.py` (kèm unit test); phần còn mở là benchmark OSMnx vs Pyrosm, xuất `docs/reports/data-quality-report.md` từ dữ liệu Hòa Lạc thật và chốt buffer/access cuối ở Phase 3.

**Cập nhật 16/12/2026 — Hòa Lạc extract và buffer candidate (chưa chốt buffer cuối):**
- Đã extract `data/processed/osm/hoa-lac-bbox-extract.osm.pbf` từ `data/raw/vietnam-261214.osm.pbf` (bbox `[105.4755, 20.9885, 105.5245, 21.0275]`, strategy `smart`), manifest `data/manifests/osm-hoa-lac-bbox-extract.json`; không sửa dữ liệu Phase 1 hay boundary VNU.
- Đã rà soát 56 corridor ways (`docs/reports/hoa-lac-corridor-review.md`): **10 KEEP tạm thời** (Cổng 3, Cổng 4) và **46 REVIEW**. Cập nhật `data/boundary/hoa-lac-buffer-candidate.geojson` chỉ còn 10 KEEP way, 1,19 ha, 2 thành phần (mỗi cổng 1 thành phần), xa core nhất 182,7 m; tham số 15 m chỉ là `provisional_parameter`; trạng thái `provisional_not_for_final_use`.
- 46 way REVIEW không đưa vào buffer, vẫn giữ trong extract/inventory/mạng đa phương thức và không đổi trạng thái thành EXCLUDE. Chi tiết, lệnh tái lập và giới hạn ở `docs/reports/hoa-lac-buffer-assessment.md` mục 7.
- Các script pipeline (`scripts/clip_study_area.py`, `scripts/validate_gis.py`, `scripts/compare_snapshots.py`, `scripts/build_graph_from_geojson.py`) đã được cài và kiểm thử qua unit test; chưa có `docs/reports/data-quality-report.md` từ lần chạy thật trên `hoa-lac-bbox-extract.osm.pbf` (do file PBF nằm ngoài Git) và chưa chốt buffer/access cuối (chuyển theo dõi sang Phase 3).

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
- [x] Pipeline chạy lại không sinh duplicate ngoài dự kiến (xác minh trên Hà Nội `fetch_osm.py`/`import_gis.py` trùng SHA-256 và unit test `clip_study_area.py`).
- [x] PBF import có báo cáo tags/metadata bị mất và lý do (ghi tại mục 2.2 và `data/manifests/osm-hanoi-citywide.json`).
- [x] Không mất source ID (`osm_id`, `tags_json`, `orig_wkt` được bảo toàn).
- [x] Boundary sai làm pipeline dừng sớm (kiểm tra trong `fetch_osm.py` và `clip_study_area.py`).
- [x] Có chế độ offline (toàn bộ `fetch_osm.py`, `import_gis.py`, `clip_study_area.py` đọc file local).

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
- [x] Số lượng input/output giải thích được (`validate_gis.py` xuất summary + đối chiếu count).
- [x] Mọi sửa/cách ly hình học có log (`quarantined_ways.geojson` + issue codes trong `validate_gis.py`).
- [x] Không có feature bị xóa âm thầm (tách lỗi ra quarantine thay vì drop âm thầm).
- [x] Quarantine không được xem là dữ liệu sạch (tách file riêng; cần chạy trên `hoa-lac-bbox-extract.osm.pbf` để commit `docs/reports/data-quality-report.md`).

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
- [x] Có thể truy nguồn từ bất kỳ feature nào (`osm_id`, `tags_json`, `orig_wkt`, manifest).
- [x] Snapshot cũ được giữ (`data/manifests/*.json`, không ghi đè Phase 1).
- [x] Checksum/count kiểm chứng được (`docs/data-reproducibility.md`, `data/manifests/`).
- [x] Tái tạo không cần file ngoài không khai báo (mọi input ngoài Git đều khai báo SHA-256 trong manifest; trừ `dimacs9-usa-road-d-fla` đang `Blocked` HTTP 404).

### 2.5 — Đóng gói graph đường bộ, GTFS và benchmark theo đúng vai trò

**Các bước**
1. Tạo directed adjacency/compact binary representation theo F1 cho OSM Hòa Lạc và OSM city-wide đã chọn; lưu mapping về OSM node/way/edge IDs.
2. Không trộn graph đường bộ với transit timetable: GTFS được chuẩn hóa thành dataset transit riêng gồm stops, routes, trips, stop_times và calendar.
3. Giữ thuộc tính access cho foot, motorcycle, motorcar; giữ one-way/restrictions và source tags để Phase 3 dựng profile độc lập.
4. Giữ nguyên dữ liệu weighted DIMACS; tạo parser/manifest tách biệt, không chuyển thành unweighted graph.
5. Version tất cả output bằng snapshot ID, schema version và checksum; script có thể chạy lại từ raw sources.

**Đầu ra**
- Compact directed adjacency cho OSM: module [`engine/formats/adjacency.py`](../../engine/formats/adjacency.py); artifact graph chỉ tạo sau khi có normalized features từ 2.2–2.4.
- GTFS normalized dataset riêng: module [`engine/formats/gtfs.py`](../../engine/formats/gtfs.py); không commit dữ liệu lớn.
- DIMACS validated dataset riêng: parser [`engine/formats/dimacs.py`](../../engine/formats/dimacs.py); dataset vẫn `Blocked`.
- Test: [`tests/test_phase2_gis_formats.py`](../../tests/test_phase2_gis_formats.py).

**Tiêu chí đạt**
- [x] Cả Hòa Lạc và city-wide OSM được nhận diện riêng (tách manifest, boundary và script).
- [x] Binary graph bảo toàn hướng và source mapping.
- [x] GTFS không bị mất lịch trình khi normalize.
- [x] DIMACS giữ đúng trọng số và đơn vị.
- [ ] Ba road profiles có dữ liệu/tag đầu vào riêng (raw access tags đã giữ trong graph/inventory; evaluator 3 mode làm ở Phase 3).

**Trạng thái 17/12/2026:** 2.1 đã có schema JSON, tài liệu CRS/geometry và fixture hợp lệ/lỗi. 2.5 đã có module adjacency nhị phân, GTFS normalizer và parser DIMACS với unit test; GTFS World Bank AM/MD/PM chạy thử giữ đủ 100.117/224.166/110.323 dòng `stop_times`. OSM Hà Nội city-wide đã extract và import thành công (`1.065.435` nodes / `2.256.523` edges); chỉ còn `dimacs9-usa-road-d-fla` ở trạng thái `Blocked` (HTTP 404) và bước đóng gói artifact adjacency nhị phân từ feature chuẩn hóa 2.2–2.3 chuyển sang đầu Phase 3. Chi tiết: [`docs/architecture/crs-and-geometry.md`](../architecture/crs-and-geometry.md).

## 4. Cổng nghiệm thu phase

**Quyết định: `Go có điều kiện` sang Phase 3 (17/12/2026).**

Trước khi đóng phase:
- [x] Các gói việc có trạng thái rõ ràng (`2.1`–`2.5` đã cài đặt script/module và tài liệu tái lập `docs/data-reproducibility.md`).
- [x] Tất cả đầu ra mã nguồn, manifest và schema cần thiết tồn tại (`scripts/`, `engine/formats/`, `data/manifests/`, `docs/INSTALL.md`, `.github/workflows/ci.yml`).
- [x] Test/kiểm tra đã chạy trên bản cuối (`mypy scripts engine`: 0 lỗi trên 19 file; `pytest`: 57 passed, 33 subtests passed).
- [x] Các lỗi/giới hạn còn lại được phân loại rõ:
  1. `docs/reports/data-quality-report.md` và `data/processed/`/`data/quarantine/` cho Hòa Lạc cần chạy `clip_study_area.py` + `validate_gis.py` trên máy có `hoa-lac-bbox-extract.osm.pbf` (ngoài Git) để lưu báo cáo QA thật.
  2. `hoa-lac-buffer-candidate.geojson` giữ `provisional_not_for_final_use`; access 3 mode và cổng kiểm soát chốt ở Phase 3.
  3. `dimacs9-usa-road-d-fla` vẫn `Blocked` (HTTP 404) và benchmark OSMnx vs Pyrosm chuyển theo dõi sang Phase 3–4 (`N2`).
- [x] Không có giả định chưa xác minh bị trình bày thành sự thật.
- [x] File phase và kế hoạch tổng thể đã cập nhật.
- [x] Có quyết định **Go có điều kiện** sang Phase 3.
