# Kế hoạch tổng thể và nhật ký triển khai HolaRoute

> **Nguồn trạng thái chính của dự án.** Chi tiết thao tác của từng phase được lưu trong [bộ kế hoạch chi tiết](ke-hoach/README.md). Sau mỗi phiên, phải cập nhật file phase đang hoạt động và đồng bộ trạng thái ở đây.
>
> **Hồ sơ nguồn và công nghệ:** [Nguồn dữ liệu và tech stack](NGUON_DU_LIEU_VA_TECH_STACK.md). Các đề xuất stack chỉ thành quyết định sau review và thử nghiệm.  
> **Nhánh gốc:** `main`  
> **Phạm vi:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Ngày cập nhật:** 27/12/2026

## 1. Tầm nhìn

HolaRoute là ứng dụng web theo Đề tài 18 với phạm vi sản phẩm và khảo sát là toàn khu đô thị ĐHQGHN tại Hòa Lạc. Bản đầu triển khai đồng thời ô tô, xe máy và đi bộ theo F3; F5, F6 và F7 là bắt buộc. OSM Hòa Lạc phục vụ sản phẩm; OSM city-wide Hà Nội/TP.HCM và DIMACS là hai bộ benchmark bắt buộc theo N2. Q8 trong Phase 0 xác định có cần chạy thêm pipeline city-wide để chứng minh F1 hay không; GTFS công khai phục vụ F7/N4.

Xe đạp, hub labeling và CRP là hướng mở rộng; không đẩy ô tô, F5, F6 hoặc F7 sang Phase 10. Traffic realtime không được giả định nếu không có nguồn.

## 2. Quyết định đã chốt

> Nguồn chuẩn yêu cầu/phạm vi/câu hỏi mở: [Phase 0](ke-hoach/phase-00-khoi-tao-va-chot-yeu-cau.md).

| Mã | Quyết định | Trạng thái |
|---|---|---|
| D-01 | Phạm vi toàn khu đô thị ĐHQGHN tại Hòa Lạc. | Đã chốt |
| D-02 | Hình học boundary vẫn phải xác minh; khu tái định cư không tự động nhập mạng nội khu. | Đã có ranh giới sơ bộ (D-10); chờ dữ liệu GIS chính thức |
| D-03 | Bản đồ hiện trạng VNU là tham chiếu hiện trạng VNU công bố. | Đã chốt |
| D-04 | Bản vẽ quy hoạch 2019 là lớp định hướng, không chứng minh đường hiện hữu. | Đã chốt |
| D-05 | Bản đầu gồm đồng thời ô tô, xe máy và đi bộ theo F3; access profile được kiểm định riêng. | Đã chốt theo đề |
| D-06 | Mode và objective độc lập. | Đã chốt |
| D-07 | F5/F6/F7 và T1–T6 là bắt buộc; xe đạp/hub labeling/CRP mới là mở rộng. | Đã chốt theo đề |
| D-08 | Giữ raw OSM tags và source IDs; thay đổi thủ công phải đánh dấu. | Đã chốt |
| D-09 | T3 và các ngưỡng N2 là bắt buộc theo đề; benchmark dùng để đánh giá kết quả thực tế, chọn cấu hình/tối ưu và xác định khả năng đạt ngưỡng, không phải để quyết định bỏ thuật toán hoặc bỏ ngưỡng. | Đã chốt theo đề |
| D-10 | Ranh giới nghiên cứu chính là vòng “RG 1000 ha” từ bản đồ hiện trạng VNU (1.000,18 ha). OSM `way/923220611` (932,76 ha) chỉ là lớp ứng viên/đối chiếu; QH-02A 2019 (999,92 ha, không CRS) chỉ là lớp quy hoạch. | Đã chốt (Phase 1) |

## 3. Lộ trình và trạng thái

Xem bảng trạng thái chi tiết và checklist từng phase tại [Bộ kế hoạch triển khai chi tiết](ke-hoach/README.md).
- **Phase 0:** Hoàn thành (Go có điều kiện).
- **Phase 1:** Hoàn thành có điều kiện (`Go có điều kiện` sang Phase 2 — xem `docs/reports/hoa-lac-data-audit.md`).
- **Phase 2:** Hoàn thành có điều kiện (`Go có điều kiện` sang Phase 3 — xem `docs/ke-hoach/phase-02-pipeline-du-lieu-gis.md`).
- **Phase 3:** Hoàn thành có điều kiện (`Go có điều kiện` sang Phase 4 — xem `docs/ke-hoach/phase-03-mo-hinh-do-thi-da-phuong-tien.md`).
- **Phase 4:** Hoàn thành có điều kiện (`Go có điều kiện` sang Phase 5 — xem `docs/ke-hoach/phase-04-thuat-toan-tim-duong.md`).
- **Phase 5:** Hoàn thành có điều kiện (`Go có điều kiện` sang Phase 6 — xem `docs/ke-hoach/phase-05-dich-vu-dinh-tuyen-api.md`).
- **Phase 6:** Hoàn thành có điều kiện (`f0a9e48`, PR #45 — xem `docs/ke-hoach/phase-06-giao-dien-ban-do.md`).
- **Phase 7:** Hoàn thành có điều kiện (`8d800e9`, PR #51 — xem `docs/ke-hoach/phase-07-tich-hop-va-kiem-thu-he-thong.md`).
- **Phase 8:** Hoàn thành có điều kiện (`fee6c04`, PR #55 — xem `docs/ke-hoach/phase-08-danh-gia-thuc-nghiem-va-bao-cao.md`).
- **Phase 9:** Đang thực hiện (xem `docs/ke-hoach/phase-09-dong-goi-trien-khai-va-trinh-dien.md`). **Phase 10:** Mở rộng tùy chọn.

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

## 8. Quy trình làm việc và quy tắc Git

Git/PR/CI chỉ phục vụ yêu cầu `R9` và quản lý đóng góp của ba thành viên; không xây dựng quy trình contributor/open-source. Mọi thay đổi vào `main` đi qua PR có ít nhất một thành viên khác duyệt (Thành là reviewer chính cho phần của Thịnh và Trí; Thịnh hoặc Trí duyệt PR của Thành). Không làm trực tiếp trên `main`; dữ liệu raw lớn để ngoài Git.

## 9. Nhật ký tổng thể

| Ngày | Phase | Thay đổi | Bằng chứng |
|---|---|---|---|
| 11/12/2026 | 0 | Khởi tạo repo, README, spec định tuyến và khảo sát sơ bộ. | Tài liệu trong main |
| 12/12/2026 | Đồng bộ đề tài 18 | Rà soát và đồng bộ yêu cầu F/T/N, phạm vi ba mode và các phase theo PDF gốc. | PR #7 |
| 11/12/2026 | 0–10 | Mỗi phase có một file riêng với mục tiêu, task, output và nghiệm thu. | `docs/ke-hoach/` |
| 11/12/2026 | 0–10 | Mở rộng từng file thành hướng dẫn thực thi nhiều bước, checklist, risk và handoff agent. | Commit trên nhánh kế hoạch |
| 12/12/2026 | Research | Thêm hồ sơ nguồn dữ liệu/tech stack; cập nhật DIMACS, OSMnx/PBF, Pyrosm, GeoParquet, runtime graph, API/map/tile policy và benchmark strategy. | `docs/NGUON_DU_LIEU_VA_TECH_STACK.md` |
| 13/12/2026 | 1 | Đo/QA boundary sơ bộ; sửa và test road inventory 899 ways; rà soát snapshot bbox, access, GTFS và readiness N1–N4. Ghi rõ relation/bbox gaps, access unknown, GTFS 2018, OSM Hà Nội/DIMACS blockers; chưa đóng Phase 1. | `docs/reports/hoa-lac-data-audit.md`, `docs/reports/access-rules-review.md`, `data/manifests/osm-hoa-lac-snapshot.json`, tests và report đã lưu |
| 14/12/2026 | 1 | Tổng hợp đóng góp cả 3 thành viên (Thành, Thịnh, Trí) trên `phase-1`: đối chiếu KML–Overpass (`vnu-osm-differences.md`), audit topology 5.024 nodes/899 ways & 6/6 fixtures `T1–T6` (`routing-coverage.md`), gỡ 3 file `report.html` thừa, khóa `.gitattributes` `eol=lf` (khớp SHA-256 `066BD9C7...`) và chốt **Go có điều kiện sang Phase 2**. | `phase-1` (`3a77f43`), `docs/reports/hoa-lac-data-audit.md` |
| 16/12/2026 | 2 | Trí: 2.1 schema raw/normalized + CRS, fixture geometry lỗi/giao cắt/khác tầng; 2.5 module F1 adjacency nhị phân, GTFS normalizer, parser DIMACS và 13 test. | `docs/architecture/crs-and-geometry.md`, `docs/architecture/schemas/gis.schema.json`, `engine/formats/`, `tests/test_phase2_gis_formats.py` |
| 16/12/2026 | 2 | Thịnh: 2.2–2.4 tải/cắt OSM Hà Nội (`1.065.435` nodes / `2.256.523` edges), đánh giá buffer Hòa Lạc, `clip_study_area.py`, `validate_gis.py`, `compare_snapshots.py`, `build_graph_from_geojson.py`. | `scripts/`, `data/manifests/osm-hanoi-citywide.json`, `docs/reports/` |
| 17/12/2026 | 2 | Thành: tích hợp PR #26/#28/#30, sửa mypy/packaging (`osmium>=4.0`, macOS/Linux docs), thêm `docs/data-reproducibility.md`, kiểm tra `mypy scripts engine` (0 lỗi) + `pytest` (57 passed, 33 subtests passed) và chốt **Go có điều kiện sang Phase 3**. | `pyproject.toml`, `.github/workflows/ci.yml`, `docs/INSTALL.md`, `docs/data-reproducibility.md`, `docs/ke-hoach/phase-02-pipeline-du-lieu-gis.md` |
| 17/12/2026 | 3 | Khởi tạo nhánh `phase-3` từ `main` (`2211e2f`), đồng bộ đường dẫn `engine/graph/` và kích hoạt CI cho `phase-*`. | `docs/ke-hoach/phase-03-mo-hinh-do-thi-da-phuong-tien.md`, `.github/workflows/ci.yml` |
| 17/12/2026 | 3 | Trí: triển khai 3.1/3.3/3.4/3.6 trên nhánh `phase-3-tri-graph-core` — mô hình node/edge + bất biến, access policy 3 mode × 2 hướng có trace/evidence, weights length/time + F5 FIFO, đóng gói F1 `.hrag` + sidecar `.hrw` + manifest SHA-256, transit GTFS + transfer model. 68 test mới pass, branch coverage `engine/graph/` 99%, mypy 0 lỗi; pipeline 4960 node/10710 cạnh/16 way loại và 0 cạnh `allowed` do blocker access. Chưa đóng phase: thiếu 3.2/3.5, evidence access và GTFS thực tế. | `docs/ke-hoach/phase-03-mo-hinh-do-thi-da-phuong-tien.md`, `engine/graph/`, `data/processed/graphs/`, `docs/reports/graph-build-report.md`, `tests/test_phase3_*.py` |
| 20/12/2026 | 3 | Thịnh (PR #36) & Thành: hoàn tất `3.2`/`3.5` (`build_topology.py`, `extract_barrier_inventory.py`, `build_access_decisions.py`, `graph_diagnostics.py`, `5.394` dòng access `unknown` fail-closed), đồng bộ `main` (PR #37 submodule + DIMACS 404), chốt `docs/architecture/engine-api-contract.md`, kiểm tra gộp xanh (`mypy` 0 lỗi/34 file, `pytest` 100% pass) và chốt **Go có điều kiện sang Phase 4**. | PR #35, PR #36, `docs/architecture/engine-api-contract.md`, `docs/ke-hoach/phase-03-mo-hinh-do-thi-da-phuong-tien.md` |
| 20/12/2026 | 4 | Khởi tạo nhánh `phase-4` từ `main` (`7fc9361`), kích hoạt kế hoạch Phase 4 và đồng bộ đường dẫn `engine/routing/`. | `docs/ke-hoach/phase-04-thuat-toan-tim-duong.md` |
| 21/12/2026 | 4 | Merge PR #39 (`benchmark-readiness.md`); hoàn thiện `engine/routing/` (`T1–T6`), `docs/architecture/{algorithm-contract,weight-objectives}.md`, `docs/proofs/`, **Lean 4 `M6`** (`LEAN_EXIT=0`, không `sorry`), `tests/routing/test_contract.py` (8 passed, 88% branch coverage, `mypy` 0 lỗi/38 file); chốt **Go có điều kiện sang Phase 5** (còn blocker thực nghiệm `N2–N4`, C++20 và access E2). | PR #39, `engine/routing/`, `engine/lean/AStarConsistency.lean`, `docs/proofs/`, `tests/routing/` |
| 21/12/2026 | 5 | Khởi tạo nhánh `phase-5` từ `main` (`0c15dc7`) và kích hoạt kế hoạch Phase 5 (API `FastAPI`). | `docs/ke-hoach/phase-05-dich-vu-dinh-tuyen-api.md` |
| 24/12/2026 | 5 | Hoàn tất `api/` (6 endpoint + `api/snapping.py` 5.3 + `data/derived/pois-catalogue.json` 87 POI thật từ KML VNU), `mypy` 0 lỗi/42 file, `pytest tests/api` 8 passed/93% branch coverage; chốt **Go có điều kiện sang Phase 6**. | PR #42, `api/`, `data/derived/pois-catalogue.json`, `docs/reports/api-test-report.md` |
| 24/12/2026 | 6 | Khởi tạo nhánh `phase-6` từ `main` (`feb42a0`) và kích hoạt kế hoạch Phase 6 (giao diện bản đồ `web/`). | `docs/ke-hoach/phase-06-giao-dien-ban-do.md` |
| 24/12/2026 | 6 | Hợp nhất cả 4 PR (**#46** `web/` MapLibre `v6.23.1` + OpenFreeMap `bright` + 87/87 POI, **#47** nguồn 2026 + Overpass audit, **#48** `map-layer-readiness.md`, **#49** CORS dev + `F4` `search_trace`); `npm run build` pass, `mypy` 0 lỗi/42 file, `pytest tests/api tests/routing` 22 passed; chốt **Go có điều kiện sang Phase 7**. | PR #46, #47, #48, #49, `web/`, `docs/reports/ui-review.md` |
| 24/12/2026 | 6 | Trí: CORS allowlist dev local + field `search_trace` F4 (`expanded`/`settled`, tọa độ hoặc `null`) + schema OpenAPI; `mypy` 0 lỗi/42 file, `pytest tests/api tests/routing` 22 passed, coverage API 93% branch; review typed client nhánh `phase-6-thanh-web` (ghi 1 lỗi cao xử lý 503, thiếu type F4, lệch hợp đồng) và smoke HTTP thật CORS/fail-closed. Chưa chạy E2E trình duyệt; cần gộp CORS/F4 vào `web/` và bổ sung tọa độ node cho package khi mở access. | `api/main.py`, `api/schemas.py`, `engine/routing/`, `tests/api/test_api.py`, `docs/reports/phase-6-api-support-report.md` |
| 24/12/2026 | 7 | Merge PR #45 (`phase-6` -> `main`, `f0a9e48`, gồm `export_map_layers.py`, `osm-hoa-lac-enrichment.geojson`, 18 tuyến buýt `osm-hoa-lac-bus-routes.json`, fix `503`/type `search_trace`); khởi tạo nhánh `phase-7` và kích hoạt kế hoạch tích hợp & kiểm thử toàn hệ thống. | PR #45, `docs/ke-hoach/phase-07-tich-hop-va-kiem-thu-he-thong.md` |
| 24/12/2026 | 7 | Sửa 2 lỗi tích hợp thật (`transit.py` `from_stop_id`/`to_stop_id` đã test 97.093 connections `hanoi_gtfs_am`; `algorithms.py` `avoid_area` `F3`), thêm `HOLAROUTE_GTFS_DIR` vào `api/main.py`; hoàn tất `7.1–7.4` (`test-matrix.md`, `tests/e2e/test_system_integration.py`, 4 báo cáo `docs/reports/`). `pytest` **46/46 passed, 91% branch coverage**, `mypy` **0 lỗi / 44 file**. Chốt **Go có điều kiện sang Phase 8**. | PR #51, `tests/e2e/test_system_integration.py`, `docs/reports/system-test-report.md` |
| 24/12/2026 | 7 | Trí: hoàn tất gói `7.5` trên nhánh `phase-7-tri-core-tests` — thêm 55 test mới (`test_phase7_f3_f5_f6.py` 26, `test_phase7_transit.py` 22, `test_phase7_properties.py` 7) phủ matrix F3/F5/F6, GTFS `F7`/`N4` với CSA vs time-expanded oracle (fixture + synthetic + Hypothesis), property/differential cho `R3`; viết lại `engine/routing/transit.py` (fallback tz `Asia/Ho_Chi_Minh`, access/egress road legs, merge transfer rules `max`); CI thêm coverage `--cov-fail-under=85` + artifact `coverage-xml` + bước Lean 4. Kiểm chứng: **153 passed/388 subtests, branch coverage lõi 97%** (`transit.py` 100%), `mypy` 0 lỗi/44 file, `mutmut` 814 mutants **805 killed (98.9%)**, 9 equivalent survivors. Cập nhật `test-matrix.md` + 2 báo cáo coverage/mutation. Chưa chạy: Lean 4 local/CI, tải đồng thời, CVE, 4 file test GIS cũ (thiếu `networkx`/`geopandas`). | `docs/reports/coverage-report.md`, `docs/reports/mutation-test-report.md`, `tests/routing/test_phase7_*.py`, `.github/workflows/ci.yml` |
| 26/12/2026 | 8 | Hợp nhất đủ cả 4 PR vào `phase-8` (`f523f6f`): PR #56 (Thịnh: CSR `dimacs9-fla`, `osm-hanoi-citywide`, `gtfs/hanoi-am` + `n4-gtfs-am.json`), PR #57 (Thành: methodology/QA/report outline), PR #58/#59 (Trí: `N1` 50k raw `0` mismatch, `R8` `ALTIndex reuse 21.68×` + `Dijkstra hot-path 1.23×`, Lean 4 `M6` `LEAN_EXIT=0`). `mypy` 0 lỗi/52 file. Chốt **Go có điều kiện sang Phase 9** (còn mở: đo CH C++20 `N2`, OSRM `N3`, chạy `1.000` queries `N4`). | PR #55, #56, #57, #58, #59, `docs/reports/algorithm-benchmark.md` |
| 26/12/2026 | 8 | Chạy đủ **`N4` (1.000/1.000 queries)** trên `wb-hanoi-2018-am` (`7.670` stops, `97.093` connections) bằng `benchmarks/run_n4.py`: `found=500`, `unreachable=500`, **`reach_mismatch=0`**, **`oracle_mismatch=0`** vs time-expanded Dijkstra, `median=459.41 ms`, `IQR=27.99 ms`, `p95=1180.15 ms`, `load=1567.32 ms`. | `benchmarks/run_n4.py`, `benchmarks/results/raw/n4-gtfs-am-{summary.json,queries.csv}` |
| 25/12/2026 | 8 | Trí: follow-up `8.2/8.3/8.5` trên nhánh `phase-8-tri-followup` (`da66f06`) — tối ưu hot-path `_dijkstra_raw` (`1.23×` median trên 1.000 truy vấn × 3 lần lặp), mở rộng harness ghi raw từng truy vấn + lặp `R8` 3 lần + metadata máy, chạy lại `N1` 10.000 truy vấn (50.000 dòng, 0 mismatch), `R8` ALT reuse `21.68×`; chạy lại Lean 4 `M6` (`LEAN_EXIT=0`, Lean 4.37.1, không `sorry`/`axiom`); `mypy` 0 lỗi/46 file, `pytest tests/routing tests/api` 77 passed. **Chưa chạy `N2/N3/N4`** trong harness này và chưa đạt ngưỡng N2. | `benchmarks/run.py`, `engine/routing/algorithms.py`, `benchmarks/results/raw/`, `docs/reports/algorithm-benchmark.md` |
| 26/12/2026 | 8 | Trí: `N2` nửa **DIMACS 9th FLA distance** trên nhánh `phase-8-tri-n2` — engine C++20 `engine/native/n2_bench.cpp` (Dijkstra một chiều + CH lazy-priority/witness bounded), harness `benchmarks/run_n2.py`, query set cố định `seed=20261225` phân tầng Euclid thô (`near=334`, `medium=333`, `far=333`; graph liên thông mạnh nên không có cặp unreachable); `1.070.376` nodes / `2.712.798` arcs, `1.000` queries × `3` repeats, **`0` mismatch**; preprocess **`140.117 s` (`2.34 phút < 15 phút`)**, median CH **`1.1269 ms < 5 ms`**, speedup **`115.66× ≥ 100×`**; `index=79.96 MiB`, `peak RSS=466.54 MB`, `load=64.31 ms`; `mypy scripts engine api benchmarks` 0 lỗi/54 file, `pytest tests/test_n2_native_bench.py tests/routing tests/api` 79 passed. **Còn mở:** OSM Hà Nội city-wide chưa đo (thiếu `.hrag`/`.hrwd`, engine chỉ đọc DCSR), DIMACS travel-time chưa đo, `N3` OSRM chưa chạy. | `engine/native/n2_bench.cpp`, `benchmarks/run_n2.py`, `benchmarks/queries/n2-dimacs9-fla.json`, `benchmarks/results/raw/n2-dimacs9-fla-summary.json`, `benchmarks/results/raw/n2-dimacs9-fla-queries.csv`, `docs/reports/algorithm-benchmark.md` |
| 26/12/2026 | 8 | Kéo `codekhongdo/HolaRouteRaw` (`4577d31`, 396 MB LFS); biên dịch `build/n2_bench.exe` (`g++ -O3 -std=c++20`) và chạy **`N2` DIMACS 9th FLA `travel-time`** (`1.000 × 3` repeats, `seed=20261225`): CH preprocess **`56.349 s` (`0.94 phút < 15 phút`)**, Dijkstra median `112.4356 ms`, CH median **`0.3446 ms`** (`p95=1.0007 ms < 5 ms`), speedup **`326.28× ≥ 100×`**, **`0` mismatch**, `index=78.971.924 B`, `peak RSS=465.09 MB`. | `benchmarks/results/raw/n2-dimacs9-fla-travel-time-{meta.json,queries.csv}`, `docs/reports/algorithm-benchmark.md` |
| 26/12/2026 | 8 | Merge PR #62 (`convert_hrag_hrwd_to_dcsr.py`); chuyển `hanoi-citywide.{hrag,hrwd}` sang DCSR và chạy **`N2` OSM Hà Nội city-wide** (`1.065.435` nodes / `2.256.523` edges, `1.000 × 3` repeats): CH preprocess **`66.108 s` (`1.10 phút < 15 phút`)**, Dijkstra median `116.6432 ms`, CH median **`0.7245 ms`** (`p95=2.6263 ms < 5 ms`), speedup **`161.01× ≥ 100×`** (`long=227.25×`, `medium=89.65×`, `short=23.25×`, `unreachable=564.37×`), **`0` mismatch**, `peak RSS=421.31 MB`. **Hoàn tất trọn bộ `N2`!** | PR #62, `benchmarks/results/raw/n2-osm-hanoi-distance-{meta.json,queries.csv}`, `docs/reports/algorithm-benchmark.md` |
| 27/12/2026 | 9 | Merge PR #55 (`phase-8` -> `main`, `fee6c04`, gồm #56–#62 + logo/favicon `HolaRoute`); khởi tạo nhánh `phase-9` và kích hoạt kế hoạch đóng gói, triển khai và trình diễn (`Dockerfile`, demo `osm_heuristic_demo`, slide bảo vệ). | PR #55, `docs/ke-hoach/phase-09-dong-goi-trien-khai-va-trinh-dien.md` |

## 10. Cách cập nhật sau mỗi phiên

1. Đọc file phase hiện tại và kiểm tra đầu vào.
2. Khi bắt đầu task, cập nhật trạng thái/người phụ trách.
3. Khi xong, thêm link output/test/log/PR/commit.
4. Nếu bị chặn, ghi rõ lý do và bước tiếp theo.
5. Cập nhật cả file phase và bảng tổng thể.
6. Chỉ chuyển phase sau Go/Go có điều kiện/No-Go có bằng chứng.
