# Phase 7 — Tích hợp và kiểm thử toàn hệ thống

> **Trạng thái:** Hoàn thành có điều kiện (`Go có điều kiện` sang Phase 8 — xem mục 4)  
> **Phạm vi:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày cập nhật:** 24/12/2026

## 1. Mục tiêu và kết quả cần đạt

Chứng minh các phần dữ liệu, graph, engine, API và UI hoạt động đúng cùng nhau trên snapshot cố định.

## 2. Điều kiện đầu vào và phụ thuộc

Phase 6 đã hợp nhất vào `main` (**PR #45**, `f0a9e48`, `Go có điều kiện`). API (`api/`), lõi (`engine/`), dữ liệu bản đồ (`data/derived/map-layers/`, `data/derived/osm-hoa-lac-enrichment.geojson`, `data/derived/osm-hoa-lac-bus-routes.json`, 87 POI KML) và UI (`web/`) đã kết nối end-to-end. Điều kiện mang sang Phase 7: 5.394 dòng `access-decisions.csv` vẫn giữ `unknown` (fail-closed) chờ bằng chứng E2/VNU; GTFS World Bank 2018 có sẵn tại `data/raw-repo/data/raw/gtfs/` nhưng chưa nạp vào runtime API; UI chưa nối lớp `avoid_area` (`F3`), `search_trace` (`F4`) và lớp OSM enrichment.

Không được coi kế hoạch của phase trước là đầu ra đã nghiệm thu. Nếu đầu vào thiếu, chuyển task sang **Chờ đầu vào** hoặc **Cần xác minh** và ghi rõ phần việc bị ảnh hưởng.

## 3. Kế hoạch thao tác theo gói việc

### 7.1 — Lập ma trận kiểm thử

**Mục đích:** Ánh xạ yêu cầu tới test có thể chạy lại.

**Các bước thực hiện**
1. Ánh xạ REQ/Use case sang test ID, priority và loại test.
2. Khóa snapshot, graph version, mode profiles, POI IDs và query pairs.
3. Bao phủ đủ ba mode bắt buộc foot/motorcycle/motorcar × shortest/fastest; mọi coverage gap phải có test/warning tương ứng.
4. Bao phủ success, no-route, outside coverage, unsupported, unknown access, snap fail, timeout và graph unavailable.
5. Phân biệt unit/integration/E2E/field verification.
6. Chốt môi trường và cách lưu logs/screenshots.
7. Rà soát test coverage trước khi bắt đầu chạy.

**Đầu ra bắt buộc**
- `tests/test-matrix.md`
- Fixture/graph version manifest
- Test run guide

**Tiêu chí đạt**
- [ ] Mọi yêu cầu bắt buộc có test/bằng chứng.
- [ ] Test cố định version.
- [ ] Mô phỏng không bị gọi là field verification.

### 7.2 — E2E từ UI tới engine

**Mục đích:** Xác nhận yêu cầu người dùng được xử lý nhất quán qua mọi lớp.

**Các bước thực hiện**
1. Khởi động UI/API/graph theo manifest và ghi commit/version.
2. Chọn POI/điểm đã xác minh; lưu ID ổn định.
3. Chọn mode/objective; kiểm tra request payload và response.
4. Đối chiếu edge sequence/geometry backend với tuyến trên map.
5. Đổi điểm, đảo nguồn/đích, mode và objective; xác nhận response cũ không còn được coi là kết quả mới.
6. Thử no-route/outside/unsupported và xác nhận không có fallback giả.
7. Lưu request/response/log/screenshot và bước tái hiện.

**Đầu ra bắt buộc**
- `tests/e2e/`
- `docs/reports/e2e-test-report.md`
- Bằng chứng log/ảnh

**Tiêu chí đạt**
- [ ] UI/API/engine thống nhất.
- [ ] Geometry trên map khớp response.
- [ ] Không có tuyến giả hoặc response stale.
- [ ] Có version truy nguyên.

### 7.3 — Audit từng route edge

**Mục đích:** Kiểm tra ý nghĩa và tính hợp lệ thực tế của tuyến.

**Các bước thực hiện**
1. Chọn tuyến đại diện qua các loại đường, cổng, barrier và POI quan trọng.
2. Với mỗi edge, kiểm tra mode access, oneway, evidence status, source ID và snapshot.
3. Đối chiếu cổng/đường quan trọng với bản đồ hiện trạng VNU; loại đường chỉ có trong quy hoạch 2019.
4. Kiểm tra snap point không nằm trong building, sai tầng hoặc bên kia rào.
5. Phân loại bug: source data, access rule, topology, snap, serialization hay UI rendering.
6. Không sửa raw data như thể nguồn đã đổi; mở issue cho chỉnh sửa thủ công có bằng chứng.
7. Mỗi lỗi tái hiện phải thành regression test.

**Đầu ra bắt buộc**
- `docs/reports/route-validity-audit.md`
- Route audit matrix
- Regression tests

**Tiêu chí đạt**
- [ ] Không còn lỗi nghiêm trọng route qua cạnh cấm.
- [ ] Không dùng đường quy hoạch chưa xác minh.
- [ ] Giới hạn chưa giải quyết được công khai.

### 7.4 — Regression, resilience và security review

**Mục đích:** Kiểm tra hệ thống khi dữ liệu thay đổi hoặc thành phần lỗi.

**Các bước thực hiện**
1. Chạy test suite trên mỗi PR, lưu artifact kết quả.
2. Thử snapshot mới, graph rebuild và diff route trước/sau.
3. Inject geometry lỗi, tag lạ, POI thiếu, graph rỗng, manifest sai checksum.
4. Thử API chậm/mất mạng; UI có timeout/retry và không treo.
5. Thử concurrent requests ở mức tải phù hợp và ghi rõ giới hạn môi trường.
6. Đảm bảo request đang chạy dùng một graph version nhất quán.
7. Rà secrets, dependencies, CORS, input limits, license và OSM attribution; bug fix phải bổ sung regression test.

**Đầu ra bắt buộc**
- Regression suite
- `docs/reports/system-test-report.md`
- `docs/reports/security-and-licensing-review.md`

**Tiêu chí đạt**
- [ ] Không xóa test để CI xanh.
- [ ] Dữ liệu lỗi bị chặn trước khi phục vụ.
- [ ] Không đổi graph giữa request.
- [ ] Không còn secret/lỗi nghiêm trọng.

### 7.5 — Kiểm thử bao phủ yêu cầu F3/F5/F6/F7 và R3/R9

**Các bước**
1. Thiết kế matrix ba road modes × shortest/fastest × departure-time cases × avoid-area.
2. Kiểm thử restriction/oneway/unknown cho từng mode; không route qua edge cấm hoặc unknown không được phép.
3. Test F5 tại trước/trong/sau giờ cao điểm; kiểm tra FIFO và time-dependent oracle.
4. Test Yen: loopless, k giới hạn, cost ordering, route duplication và overlap filter.
5. Test GTFS transit: service date, timezone, waiting, transfer, walking legs và no-service; đối chiếu time-expanded oracle.
6. R3: đạt branch coverage lõi tối thiểu 85%, differential/oracle tests, property-based tests và mutation test ít nhất một module lõi.
7. R9: CI chạy tests, coverage, static type và Lean; thay đổi vào main qua PR có ít nhất một thành viên khác review.

**Tiêu chí đạt**
- [x] Không có ca F3/F5/F6/F7 quan trọng bị thiếu test — `tests/routing/test_phase7_f3_f5_f6.py` (26), `tests/routing/test_phase7_transit.py` (22), `tests/routing/test_phase7_properties.py` (7), cập nhật [`tests/test-matrix.md`](../../tests/test-matrix.md).
- [x] N4 được test đối chiếu tự động — CSA vs time-expanded oracle (fixture GTFS, synthetic, 60 ví dụ Hypothesis) trong `tests/routing/test_phase7_transit.py`.
- [x] Coverage và mutation reports được lưu — [`docs/reports/coverage-report.md`](../reports/coverage-report.md) (branch **97%**, `transit.py` 100%, 153 passed/388 subtests) và [`docs/reports/mutation-test-report.md`](../reports/mutation-test-report.md) (`mutmut` `engine/routing/transit.py`: 814 mutants, **805 killed = 98.9%**, 9 equivalent survivors).
- [ ] CI evidence được gắn với commit — `.github/workflows/ci.yml` đã thêm coverage `--cov-fail-under=85` + artifact `coverage-xml` + bước Lean 4; chờ chạy thực tế trên PR/CI cho commit của nhánh `phase-7-tri-core-tests`.

## 4. Cổng nghiệm thu phase

**Quyết định: `Go có điều kiện` sang Phase 8 (24/12/2026).**

- [x] Đầu ra `7.1–7.4` đã tạo đủ: [`tests/test-matrix.md`](../../tests/test-matrix.md), [`tests/e2e/test_system_integration.py`](../../tests/e2e/test_system_integration.py), [`docs/reports/e2e-test-report.md`](../reports/e2e-test-report.md), [`docs/reports/route-validity-audit.md`](../reports/route-validity-audit.md), [`docs/reports/system-test-report.md`](../reports/system-test-report.md), [`docs/reports/security-and-licensing-review.md`](../reports/security-and-licensing-review.md).
- [x] Phát hiện & sửa 2 lỗi tích hợp thật: `engine/routing/transit.py` (`from_stop_id`/`to_stop_id`, kiểm chứng thật **97.093 connections** `hanoi_gtfs_am` trả `FOUND: True`) và `engine/routing/algorithms.py` (`avoid_area` `F3` ray-casting filter thuần stdlib). Thêm biến môi trường `HOLAROUTE_GTFS_DIR` trong `api/main.py`.
- [x] Kiểm chứng: `pytest tests/e2e tests/api tests/routing tests/test_phase3_transit.py tests/test_export_map_layers.py --cov=api --cov=engine/routing --cov-branch` → **46/46 passed, 91% branch coverage** (`R3` ≥ 85%); `mypy scripts engine api` → **0 lỗi / 44 file**.
- [ ] Điều kiện mở chuyển sang Phase 8:
  1. Đã chạy mutation testing (`mutmut`) và lưu báo cáo (`docs/reports/mutation-test-report.md`); **chưa** chạy tải đồng thời (`locust`/`k6`), chưa quét CVE (`pip-audit`/`npm audit`) và chưa chạy lại Lean 4 (`M6`) local/CI ở Phase 7 (CI mới cấu hình bước Lean).
  2. Chưa có E2E UI vẽ `avoid_area` (`F3`) và overlay `search_trace` (`F4`); chưa nạp `graph.coords` vào `graph_from_package`.
  3. 5.394 dòng `access-decisions.csv` vẫn giữ `unknown` (fail-closed) chờ E2/VNU; 4 file test GIS cũ cần `networkx`/`geopandas`.
