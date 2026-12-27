# Phase 8 — Data & Benchmark Readiness (N2/N3/N4/R8)

| | |
|---|---|
| **Người thực hiện** | Nguyễn Quang Thịnh (Task 8 — dataset/benchmark readiness; cập nhật Task 7 N2 query-set readiness ngày 26/12/2026) |
| **Nhánh** | `thinh-phase-8-n2-queries` (tách từ `origin/phase-8`) |
| **Commit khảo sát** | `9d3f7106f749e0e1d67e36b149976f728f42f018` (`feat(web): add HolaRoute brand logo, favicons, and README mark`) |
| **Ngày khảo sát** | 26/12/2026 (cập nhật Task 7; khảo sát gốc 25/12/2026) |
| **Phạm vi** | Kiểm tra dữ liệu thực nghiệm và môi trường cho N2 (OSM Hà Nội + DIMACS FLA), N3 (OSRM), N4 (GTFS Hà Nội 2018), R8 (hardware/runtime) |
| **Trạng thái** | Task 1–4, Task 6 (DIMACS CSR distance/travel-time + arc map) hoàn tất; Task 7 có topology analysis + query generator/draft provisional cho N2 (chưa phải query set chính thức); **N4 đã benchmark PASS** (`1.000` queries, `0` oracle mismatch); **N3 vẫn BLOCKED môi trường**; **N2 chưa chạy benchmark chính thức** và methodology/protocol N2 chưa khóa |

> Đây là báo cáo readiness, **không** phải tuyên bố N2/N3/N4 đạt. Lượt cập nhật này chỉ sửa tài liệu trạng thái; không sửa dữ liệu, graph, access decision, manifest hay benchmark harness và không cài thêm runtime.

## 1. Readiness matrix

| Mã | Dataset / hạng mục | Dữ liệu local | Có thể chạy benchmark? | Trạng thái |
|---|---|---|---|---|
| **N2a** | OSM Hà Nội city-wide (PBF + GraphML + compact CSR) | **Có**, checksum/size/count khớp; đã build + validate `hanoi-citywide.hrag` (1.065.435 nodes / 2.256.523 directed edges) và `.hrwd` distance (metres); có 1 draft query provisional Task 7 | Chưa: thiếu travel-time weights/profile semantics, query set chính thức, C++20/CMake/engine/harness N2 | **GRAPH (DISTANCE) + PROVISIONAL QUERY DRAFT READY, BENCHMARK NOT READY** |
| **N2b** | DIMACS 9th USA-road FLA weighted (`-d`, `-t`, `.co`) | **Có đủ 3 file local** (Wayback official replay), checksum/gzip/format/parser PASS, `status=READY`, 3/3 file; **Task 6 xong**: DCSR distance + travel-time + DMAP arc map `built-and-validated`; có 2 draft query provisional Task 7 | Chưa: chốt objective/đơn vị, query set chính thức, engine/harness N2; DIMACS là 1 SCC nên không tồn tại cặp unreachable | **DATA + CSR (DISTANCE/TRAVEL-TIME) + PROVISIONAL QUERY DRAFT READY, BENCHMARK NOT READY** |
| **N3** | OSRM trên cùng snapshot Hà Nội | Snapshot OSM city-wide sẵn sàng; **không có OSRM binary/Docker/Podman/WSL/compiler/CMake** | Không: chưa provision runtime, chưa pin/verify image/source, chưa smoke test | **BLOCKED (ENVIRONMENT)** — hướng dẫn §4.3 |
| **N4** | GTFS Hà Nội AM (World Bank, lịch sử 2018) | **Có** 3 archive checksum khớp; AM đã normalize cố định + manifest PASS; query set 1.000 truy vấn seed `20261225` + dataset fingerprint ổn định; benchmark raw/summary PASS | Đã chạy `benchmarks/run_n4.py`: `1.000` queries, `found=500`, `unreachable=500`, `0` oracle mismatch | **BENCHMARK PASS (1.000 queries, 0 oracle mismatch)** |
| **R8** | Hardware/runtime/commit | Đã thu thập thực tế (§4.2) | Chưa khóa môi trường đo (thiếu C++20/CMake, OSRM, WSL/container; virtualization firmware chưa bật) | **RECORDED, CHƯA PHẢI MÔI TRƯỜNG BENCHMARK KHÓA** |

## 2. N2 — OSM Hà Nội và DIMACS 9th FLA

### 2.1. OSM Hà Nội city-wide (đã xác minh local)

Manifest nguồn: `data/manifests/osm-hanoi-citywide.json`.

| Artifact | Path | Bytes | SHA-256 (khớp manifest) | Count / metadata |
|---|---|---|---|---|
| Raw Vietnam PBF | `data/raw/vietnam-261214.osm.pbf` | 335.709.472 | `b61c94ba2913d718c45e41ca277e36def350d280f29ce0337912601b9e8a33ae` | 47.053.405 nodes / 4.823.133 ways / 28.148 relations; replication timestamp `2026-12-14T21:21:21Z`; bbox data `[100.6067931, 6.2183523, 114.6407887, 23.5024689]` |
| Hà Nội city-wide PBF | `data/processed/osm/hanoi-citywide.osm.pbf` | 23.358.093 | `8f264e408b2c541e43f120489a0fbebc046c1f81af3684a9996f9f78b00e3e85` | 2.533.617 nodes / 496.593 ways / 5.023 relations; bbox `[105.0270996, 20.2439886, 106.7530801, 21.6373892]`; osmium `check-refs` nodes missing = 0 |
| Hà Nội GraphML trung gian | `data/processed/osm/hanoi-citywide.graphml` | 828.454.695 | `a08a2daf233358db0dbf1c18d017505fbf8cc2fc8c94f30a47902325d57e82d2` | 1.065.435 nodes / 2.256.523 directed edges / 207.831 unique OSM ways; OSMnx 2.2.0 `graph_from_pbf`, `network_type=all`, `simplify=false`, `retain_all=true` |
| Boundary GeoJSON | `data/boundary/hanoi-citywide-boundary.geojson` | 139.568 | `2e48e2ae6b2eae99c450033d8284f3949ed958a546f09a76f785727ca9b877b1` | relation `1903516` (`Thành phố Hà Nội`, `admin_level=4`, `ISO3166-2=VN-HN`, `wikidata=Q1858`) |

Kiểm chứng đã thực hiện (25/12/2026; PBF/GraphML và output graph kiểm lại 26/12/2026):
- SHA-256 của cả 4 file được tính lại từ đĩa và **khớp** manifest.
- `osmium fileinfo -e` trên 2 PBF xác nhận đúng counts/bbox/timestamp như trên.
- Đếm trực tiếp GraphML bằng streaming XML parser: **1.065.435 nodes / 2.256.523 edges**, khớp manifest.
- Nguồn: Geofabrik Vietnam (`https://download.geofabrik.de/asia/vietnam.html`), license **ODbL 1.0**, attribution `© OpenStreetMap contributors`.
- Script tái lập hiện có: `scripts/fetch_osm.py` (extract PBF + boundary), `scripts/import_gis.py` (OSMnx GraphML).

Ghi chú readiness:
- PBF là snapshot chung hợp lệ cho F1/N2/N3; GraphML là intermediate, **không** phải runtime format của HolaRoute.
- **Đã hoàn tất bước graph benchmark N2 OSM (commit `3071d14`)**: `scripts/build_hanoi_benchmark_graph.py` tạo `data/processed/benchmarks/osm-hanoi-citywide/manifest.json` (`status="built-and-validated"`, `validation.summary="PASS"`), cùng:
  - `hanoi-citywide.hrag` — 55.408.037 B, SHA-256 `6d31ad506ac3ac237bc5320c90970ff91117ffaa562398a5a902d46d4e2147c8`; compact directed CSR, 1.065.435 nodes / 2.256.523 edges; round-trip/count/mapping/parallel-arcs PASS.
  - `hanoi-citywide-distance.hrwd` — 18.052.200 B, SHA-256 `7d826d7bffd9dfe6df04caf17ea49bc110a12d9750c2a7c536e224a0b5f08d3a`; 2.256.523 trọng số float64 (mét, EPSG:32648, chord giữa endpoint), căn 1:1 theo CSR edge; finite/non-negative PASS; min 0,01 / max 1718,728 / mean 28,975 / sum 65.383.783,086.
  - Cả 3 output (`hrag`, `hrwd`, `validation-report.md`) và checksum PBF/GraphML đã tính lại trên đĩa ngày 26/12/2026 và khớp manifest.
- **Chưa có** travel-time weights cho OSM (cố ý bỏ trống: chưa chốt mode/speed profile hoặc objective), chưa có query set chính thức (chỉ có draft provisional Task 7 ở §2.3), chưa chạy benchmark N2, chưa có C++20/CMake/harness N2. Access không được suy diễn (`access_decisions_applied=false`, `unknown_promoted_to_allowed=false`); graph này tách khỏi graph sản phẩm Hòa Lạc.
- Manifest nguồn OSM có 2 lớp status (`status="extracted"`, `graph_import.status="imported"`), hiểu theo từng lớp artifact, không mâu thuẫn kỹ thuật.

### 2.2. DIMACS 9th USA-road FLA weighted — READY (dữ liệu + CSR), N2 CHƯA CHẠY

Manifest: `data/manifests/dimacs-usa-road-d-fla.json` (`status="READY"`, `validated_at_utc="2026-12-25T08:50:56Z"`).
Validation report: `data/reports/dimacs9-fla-validation.json` (`files_passed=3`, `files_total=3`, `verdict="READY"`), tạo bởi `scripts/validate_dimacs_dataset.py`.

Nguồn: Wayback Machine replay `id_` của host chính thức `diag.uniroma1.it/~challenge9` và legacy `www.dis.uniroma1.it/~challenge9` (live host trả 404). License theo trang download được lưu: *"Unless otherwise stated, the files available at this page contain data/software in the public domain and can be freely downloaded."* (trang không ghi license riêng cho từng file; GPL v2 của code package chỉ áp dụng cho programs, không áp dụng cho data files).

| File local (`data/raw/dimacs9-fla/`) | Bytes | SHA-256 (khớp manifest) | Wayback capture | Validation |
|---|---|---|---|---|
| `USA-road-d.FLA.gr.gz` | 14.448.759 | `a42e4e71e3d46eaf9a1d33270aa69d52207b75521525774bde1ac4c8fe804d47` | `20240912230823` | `p sp 1070376 2712798`; 2.712.798 arcs; node 1..1.070.376; weight 1..214.013, sum 5.543.504.208, non-negative, 0 zero; gzip OK (55.645.528 B); `parse_gr` OK |
| `USA-road-t.FLA.gr.gz` | 14.807.799 | `a316684184e78276c40828cdb2b5c098b315a9eb2f71a8f02e6220973af87658` | `20120209230100` (legacy host) | `p sp 1070376 2712798`; 2.712.798 arcs; node 1..1.070.376; weight 1..535.032, sum 13.125.118.208, non-negative, 0 zero; gzip OK (56.703.854 B); `parse_gr` OK |
| `USA-road-d.FLA.co.gz` | 9.062.784 | `d81d48c37a02b7e92bc658de0c8c6b18bb81f8ce381f9ed5665b4f6d0cded131` | `20240913184322` | `p aux sp co 1070376`; 1.070.376 coordinates; gzip OK (29.930.001 B); `parse_co` OK |

- Checksum cả 3 file đã tính lại trên đĩa ngày 26/12/2026 và khớp manifest; file raw nằm ngoài Git theo `.gitignore` (`data/raw/`).
- Capture `diag.uniroma1.it` của `t.FLA.gr.gz` (2022-08-19) bị cắt ngắn (gzip EOFError, 2.257.022/2.712.798 arcs), nên travel-time graph được lấy từ capture legacy host `20120209230100` đã validate đủ 2.712.798 arcs.
- Hạn chế đã ghi trong manifest/report: challenge9 docs không quy định đơn vị/scale cho coordinates, distance, travel-time → giữ nguyên integer gốc, không tự quy đổi (`units.verified_from_source=false`); duplicate/parallel ordered arcs được báo cáo, không xóa/sửa; không dùng KONECT `dimacs9-FLA` (unweighted) hay SNAP/mirror thay thế.
- **Task 6 hoàn tất (`a9eefc7`, commit đã có trên `phase-8`) — compact CSR + arc map đã build/validate PASS:**
  - `data/processed/benchmarks/dimacs9-fla/dimacs9-fla-distance.dcsr` — 41.116.862 B, SHA-256 `396cee049ab6c6fed682ea0d3dd7657864fa568a1aab2480aae6f03fc93b4d17`; 1.070.376 nodes / 2.712.798 directed arcs, weights `int64` gốc (min 1, max 214.013, sum 5.543.504.208, 0 zero arcs).
  - `dimacs9-fla-travel-time.dcsr` — 41.116.865 B, SHA-256 `8dffc3803359243877ae70862d9834e819aafc7198d3a77e5104773a6d831337`; cùng topology, weights `int64` gốc (min 1, max 535.032, sum 13.125.118.208, 0 zero arcs).
  - `dimacs9-fla-arc-map.dmap` — 10.851.409 B, SHA-256 `ebc4e09e83157e01d08c6cd326b8cc6b4c7845da5fc10ff9d624020146eaaf18`; mapping 1:1 2.712.798 arcs distance→travel-time (`mapping_is_identity=true`, `csr_topology_arrays_identical=true`, parallel/duplicate arcs giữ nguyên).
  - Manifest `data/processed/benchmarks/dimacs9-fla/manifest.json` (`status="built-and-validated"`, `validation.summary="PASS"`, `blockers=[]`, `not_performed` ghi rõ chưa tạo query set chính thức/chưa chạy benchmark).
- **Còn thiếu cho N2 benchmark (không nằm trong Task 5/6/7):** chốt objective/semantics đơn vị chính thức, query set/protocol chính thức (Task 7 chỉ có draft provisional), C++20/CMake/engine/harness N2; **chưa có kết quả benchmark N2 nào được chạy trên `phase-8`**.

### 2.3. N2 query-set readiness — topology + draft provisional (Task 7, 26/12/2026)

> Đây là phân tích readiness và **draft provisional**, không phải query set chính thức và không phải kết quả benchmark N2. Không sửa harness/CH/Dijkstra của Trí, không sửa `benchmark-methodology.md`, không thay đổi dữ liệu/checksum/OSM/DIMACS/GTFS.

**a) Topology hai graph** (tính trực tiếp từ dense CSR/HRAG bằng `python scripts/generate_n2_queries.py ... --analyze-only`, kiểm chứng lại 26/12/2026):

| Graph | Nodes | Directed edges | Weak components | SCC | Largest SCC | Ordered distinct pairs | Reachable ordered pairs | Unreachable ordered pairs | Unreachable feasible? |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| OSM Hà Nội city-wide (HRAG + distance HRWD) | 1.065.435 | 2.256.523 | 357 (giant 1.054.965) | 1.774 | 1.053.508 (98,8806%) | 1.135.150.673.790 | 1.111.356.141.011 | 23.794.532.779 (2,0962%) | **Có** |
| DIMACS 9th FLA (DCSR distance) | 1.070.376 | 2.712.798 | 1 | 1 | 1.070.376 (100%) | 1.145.703.711.000 | 1.145.703.711.000 | 0 (0%) | **Không (single SCC)** |
| DIMACS 9th FLA (DCSR travel-time) | 1.070.376 | 2.712.798 | 1 | 1 | 1.070.376 (100%) | 1.145.703.711.000 | 1.145.703.711.000 | 0 (0%) | **Không (single SCC)** |

- OSM có nhiều witness unreachable thật: khác weak component hoặc cùng weak component nhưng không đi tới được theo chiều mũi tên (SCC condensation). Generator chỉ nhận cặp unreachable khi full SSSP từ source cho `dist[target]=∞`.
- DIMACS distance/travel-time có topology giống hệt nhau (cùng offsets/targets; arc map 1:1) và toàn bộ graph là **một SCC**: mọi cặp node phân biệt đều reachable theo chiều mũi tên, **không tồn tại cặp unreachable**; không được bịa hoặc dùng cặp ngoài graph để lấp quota unreachable.

**b) Khoảng trống của methodology (`docs/reports/benchmark-methodology.md` §4)**
- Đã có: seed `20261225`, nguyên tắc phân tầng ngắn/vừa/xa + gồm cặp unreachable, tolerance correctness `1e-6`, tách `load/preprocess/query`, warm-up/repeat tối thiểu 3.
- Chưa được methodology xác định: (1) **số truy vấn N2** (chỉ có N1 ≥ `10^4`, N4 ≥ `10^3`); (2) **tỷ lệ từng nhóm** short/medium/long/unreachable; (3) **ngưỡng/định nghĩa** short/medium/long theo shortest-path cost thực tế (OSM dùng mét; DIMACS là integer gốc chưa rõ đơn vị/scale); (4) **cách xử lý DIMACS không có unreachable**; (5) OSM chỉ có distance weights hay sẽ chốt mode/speed profile để có travel-time; (6) DIMACS chọn objective distance hay travel-time (hoặc cả hai) cho báo cáo chính; (7) quy tắc lấy mẫu (số source, số target/source, cấm self-pair, có cho cặp đảo `(u,v)`/`(v,u)` không).

**c) Đề xuất mặc định provisional (chờ Thành xác nhận — chưa phải protocol chính thức)**
- `1.000` queries cho mỗi cặp `(dataset, objective)`, seed `20261225`; OSM distance chia `25%/25%/25%/25%` short/medium/long/unreachable.
- DIMACS tách **2 artifact riêng** cho distance và travel-time (không trộn objective); chia `34%/33%/33%/0%` cho short/medium/long/unreachable do graph là 1 SCC — ghi rõ `unreachable=0` là giới hạn topology, không bịa.
- Phân nhóm theo **shortest-path cost thực tế** (full Dijkstra, không dùng hop count): đề xuất dùng tertile P33/P66 của phân phối cost reachable lấy từ calibration cố định (8 source × 2.000 probe) theo từng graph/objective; short ≤ P33 < medium ≤ P66 < long. Giá trị draft hiện tại: OSM `short_max=19682.497 m`, `medium_max=36707.737 m`; DIMACS distance `2.010.181 / 4.246.135`; DIMACS travel-time `2.526.468 / 4.985.461` (đơn vị DIMACS chưa được nguồn quy định nên không quy đổi).
- Lấy mẫu: 40 source (seed cố định), mỗi source thu candidate theo từng nhóm rồi chọn quota; cặp `(source,target)` unique, không self-pair; lưu `source/target` là CSR index 0-based **và** node ID gốc (`source_node_id/target_node_id`). Mọi thuật toán trên cùng graph phải đọc cùng một artifact cố định.
- **Câu hỏi cần Thành xác nhận:** (i) chốt query count N2 (`1.000` hay khác); (ii) tỷ lệ nhóm cho OSM và DIMACS; (iii) dùng tertile cost thực tế hay ngưỡng tuyệt đối/đơn vị nào; (iv) chấp nhận DIMACS `unreachable=0` + ghi limitation hay đổi phạm vi/định nghĩa; (v) OSM chỉ distance hay chốt thêm mode/speed profile; (vi) DIMACS chọn objective nào cho báo cáo chính (distance/travel-time/cả hai); (vii) có cấm cặp đảo hoặc trùng source không.

**d) Artifact Task 7 (provisional)**
- Generator: `scripts/generate_n2_queries.py` (đọc HRAG/HRWD hoặc DCSR, phân tích topology, Dijkstra thật để gán cost, từ chối bịa unreachable trên single-SCC, tách dataset/objective). Test fixture nhỏ: `tests/test_generate_n2_queries.py`.
- Draft artifact (tất cả có `status="PROVISIONAL_DRAFT_NOT_OFFICIAL"`, `protocol_locked=false`, ghi `dataset/objective/graph_sha256/weights_sha256/topology/distance_bands/sampling/limitations`):
  - `benchmarks/queries/n2-provisional-osm-hanoi-distance-draft.json` — 1.000 queries, `short=250/medium=250/long=250/unreachable=250`, graph SHA `6d31ad50…47c8`, weights SHA `7d826d7b…8d3a`.
  - `benchmarks/queries/n2-provisional-dimacs9-fla-distance-draft.json` — 1.000 queries, `340/330/330/0`, graph/weights SHA `396cee04…4d17`.
  - `benchmarks/queries/n2-provisional-dimacs9-fla-travel-time-draft.json` — 1.000 queries, `340/330/330/0`, graph/weights SHA `8dffc380…337`.
- Kiểm chứng local: `validate_payload` PASS cho cả 3 draft; spot-check lại reference cost/unreachable bằng Dijkstra độc lập trên source đầu tiên cho cả 3 draft; `pytest tests/test_generate_n2_queries.py` PASS. Chưa chạy benchmark N2 chính thức và chưa tích hợp vào harness N2.

## 3. N4 — GTFS Hà Nội (World Bank, historical 2018)

Manifest: `data/manifests/worldbank-hanoi-gtfs.json`. Nguồn: World Bank Data Catalog, dataset `0038236` (Hanoi Bus GTFS), license **CC BY 4.0**, attribution `World Bank Data Catalog; Hanoi Bus GTFS`.

> **Cảnh báo bản chất dữ liệu:** Đây là feed **lịch sử năm 2018** (service window `2018-01-01` → `2018-12-31`, `service_id=FULLW`, chạy 7/7 ngày). **Không đại diện dịch vụ vận tải Hà Nội hiện tại (2026)**; mọi kết quả N4/F7 phải ghi rõ "historical snapshot".

### 3.1. Archive và checksum (kiểm lại local — khớp manifest)

> Kiểm tra lại 26/12/2026: checksum/kích thước cả 3 archive (AM/MD/PM) khớp manifest nguồn.

| Period | Path | Bytes | SHA-256 | Stops | Routes | Trips | Stop_times | Agency/Calendar |
|---|---|---|---|---|---|---|---|---|
| AM | `data/raw/gtfs/hanoi_gtfs_am.zip` | 769.151 | `94830c2e6b9e1c02a3f6f5bf425fece776dd654b3483609ef3f492fdb64c46b8` | 7.670 | 224 | 3.024 | 100.117 | 1 / 1 |
| MD | `data/raw/gtfs/hanoi_gtfs_md.zip` | 1.580.517 | `540375bc909a708d4d1428a8f3f1ae1ebd0a1bdc8c77cf069b4ae3cf68510785` | 7.670 | 224 | 6.713 | 224.166 | 1 / 1 |
| PM | `data/raw/gtfs/hanoi_gtfs_pm.zip` | 863.814 | `b71a8ada4eddf39bee3b36e0cd657bcb12564a2c0d4d047d6a992d7231e11249` | 7.670 | 224 | 3.301 | 110.323 | 1 / 1 |

- Timezone: `Asia/Ho_Chi_Minh` (`agency.txt`: `HGTFS`, `Hanoi Bus GTFS`, `https://www.arup.com/`).
- Cả 3 archive gồm 6 bảng: `agency.txt`, `calendar.txt`, `routes.txt`, `stop_times.txt`, `stops.txt`, `trips.txt`.
- **Thiếu file** (optional/không có trong feed): `calendar_dates.txt`, `shapes.txt`, `transfers.txt`, `feed_info.txt`.
- Không có `shapes` (`Shapes: 0`, `Blocks: 0` theo validator).
- Khoảng giờ `stop_times` (quan sát trực tiếp): AM 06:30–11:35; MD 09:30–18:59; PM 16:20–22:04; không có giờ `>=24:00`.
- Đây là 3 archive riêng (AM/MD/PM), không phải bản trùng.

### 3.2. Warning từ MobilityData GTFS Validator 9.0.1

Nguồn: `data/reports/gtfs-validator/{am,md,pm}/report.json` (exit code 0, **0 ERROR/FATAL**). `report.html` được manifest nhắc tới nhưng không có trên đĩa (đúng quy ước không commit report HTML sinh tự động).

| Period | Warning types | Warning occurrences | Warning codes (số lần) |
|---|---|---|---|
| AM | 10 | 19.782 | `duplicate_trips` 268; `expired_calendar` 1; `fast_travel_between_consecutive_stops` 119; `fast_travel_between_far_stops` 10; `missing_recommended_field` 3.248; `missing_recommended_file` 2; `mixed_case_recommended_field` 46; `stop_without_stop_time` 1.175; `stops_too_close` 14.912; `trip_coverage_not_active_for_next7_days` 1 |
| MD | 8 | 22.206 | `expired_calendar` 1; `fast_travel_between_consecutive_stops` 285; `fast_travel_between_far_stops` 22; `missing_recommended_field` 6.937; `missing_recommended_file` 2; `mixed_case_recommended_field` 46; `stops_too_close` 14.912; `trip_coverage_not_active_for_next7_days` 1 |
| PM | 8 | 18.651 | `expired_calendar` 1; `fast_travel_between_consecutive_stops` 152; `fast_travel_between_far_stops` 12; `missing_recommended_field` 3.525; `missing_recommended_file` 2; `mixed_case_recommended_field` 46; `stops_too_close` 14.912; `trip_coverage_not_active_for_next7_days` 1 |

Các trường thiếu trên thực tế (kiểm AM; cấu trúc cột giống nhau cho MD/PM):
- `stops.txt`: `stop_desc`, `zone_id`, `stop_url` trống toàn bộ.
- `routes.txt`: `agency_id`, `route_short_name`, `route_desc`, `route_url`, `route_color`, `route_text_color` trống toàn bộ.
- `trips.txt`: `trip_headsign`, `direction_id`, `block_id`, `shape_id` trống toàn bộ.
- `stop_times.txt`: `stop_headsign`, `pickup_type`, `drop_off_type`, `shape_dist_traveled` trống toàn bộ.
- `missing_recommended_file`: `feed_info.txt`, `shapes.txt`.

### 3.3. Khả năng nạp vào implementation GTFS hiện tại

Trước khi tạo artifact chuẩn hóa cố định, đã kiểm chứng thực tế trên cả 3 archive trong thư mục tạm ngoài repo (đã xóa sau kiểm tra):
- `engine.formats.gtfs.normalize_gtfs(zip, temp_dir)` → **thành công** cả AM/MD/PM; giữ nguyên bảng/cột, thêm `arrival_sec`/`departure_sec`.
- `engine.graph.transit.model.load_normalized_gtfs(temp_dir)` → OK.
- `build_transit_network(tables, feed_id=..., timezone="Asia/Ho_Chi_Minh")` → OK, `validate()` không báo lỗi.

| Period | Normalized rows | TransitNetwork stats |
|---|---|---|
| AM | 1 agency / 1 calendar / 224 routes / 7.670 stops / 3.024 trips / 100.117 stop_times | stops 7.670, routes 224, trips 3.024, connections **97.093**, calendars 1, service_exceptions 0, transfers 0 |
| MD | 1 / 1 / 224 / 7.670 / 6.713 / 224.166 | stops 7.670, routes 224, trips 6.713, connections **217.453**, calendars 1, exceptions 0, transfers 0 |
| PM | 1 / 1 / 224 / 7.670 / 3.301 / 110.323 | stops 7.670, routes 224, trips 3.301, connections **107.022**, calendars 1, exceptions 0, transfers 0 |

### 3.4. Artifact N4 đã chuẩn bị (Task 2–4, cập nhật 26/12/2026)

**a) Normalized GTFS AM cố định**
- Manifest: `data/processed/gtfs/hanoi-am/manifest.json` (`manifest_schema_version="gtfs-hanoi-am-normalized-manifest-1"`, `status="normalized-and-validated"`, `dataset_id="worldbank-hanoi-gtfs-am-normalized"`; report `data/processed/gtfs/hanoi-am/validation-report.md`).
- Nguồn: `data/raw/gtfs/hanoi_gtfs_am.zip` — 769.151 B, SHA-256 `94830C2E6B9E1C02A3F6F5BF425FECE776DD654B3483609EF3F492FDB64C46B8`, khớp manifest nguồn; timezone `Asia/Ho_Chi_Minh`; service window `20180101`–`20181231` (365 ngày, historical 2018).
- Counts: stops 7.670; routes 224; trips 3.024; stop_times 100.117; agencies 1; calendar_services 1; connections 97.093; calendar_dates 0; shapes 0; transfers 0; service_exceptions 0.
- Bảng normalized (file `.txt` ngoài Git theo `.gitignore`; đã tính lại checksum trên đĩa 26/12/2026 khớp manifest):

| Output | Bytes | SHA-256 | Rows |
|---|---:|---|---:|
| `agency.txt` | 109 | `eca6559236f20f0c0764cf4ad0e6efd84aebe188977a3c2f97610af1d0ecdb06` | 1 |
| `calendar.txt` | 126 | `358c3692e7fb5c68ea65940c044f3ef2b6811fbdaab0301127014741ca738e0a` | 1 |
| `routes.txt` | 5.665 | `0cf4ec4347d42c56d6c1a2f9814ed9fe0fa42197e5aecc49369a7cefba9a5261` | 224 |
| `stop_times.txt` | 5.473.271 | `7ceb25a1ca6d071254d8699cd22c101206ee80ba28ec9031f009c053916bb02d` | 100.117 |
| `stops.txt` | 375.899 | `dc250a3da198ad30030b604fede6a447a51d492be627019e5fb7221a4a3d9417` | 7.670 |
| `trips.txt` | 79.049 | `b65bdb1fe9e8495d3d2e9060f25567837fc710046cc9c8764aa778d8efb2042c` | 3.024 |

- `validation.summary="PASS"` (toàn bộ 13 check gồm source/counts/cells/references/times/calendar/timezone/connections/determinism/optional tables/network); tái lập bằng `python scripts/bootstrap_gtfs_hanoi_am.py` → `python scripts/prepare_gtfs_hanoi_am.py`.

**b) Query set N4**
- Artifact: `benchmarks/queries/n4-gtfs-am.json` (`manifest_schema_version="n4-gtfs-queries-1"`), sinh bởi `scripts/generate_n4_gtfs_queries.py`.
- 1.000 truy vấn duy nhất (1.000 endpoint pair duy nhất), seed `20261225`, AM timetable window `23400`–`41635` sec (max arrival `41700`), service date trong 2018, timezone `Asia/Ho_Chi_Minh`.
- Phân bố: `direct=500`, `multi_leg=0`, `unreachable=250`, `no_service_after_departure=250`; reachable=500, unreachable=500.
- `multi_leg=0` được ghi rõ trong `limitations`: feed không có transfer/walk links và không có stop nào dùng chung giữa các trip stop sequence khác nhau, nên nếu không bịa liên kết thì không có cặp reachable nào cần 2 trip; quota được chuyển sang `direct`. Không tạo transfer/exception giả (`no_fabricated_transfers_or_exceptions=true`).
- `dataset_fingerprint`: schema `n4-gtfs-dataset-fingerprint-1`, SHA-256 `4acd1c4c15e14b631c3b7782756b8e125dc9db3047af49f88ee8995182b42a74`; tính từ source ZIP SHA-256, checksum thực tế của 6 bảng normalized `.txt`, manifest schema version, service window, timezone và counts; **loại trừ** metadata runtime (`tool_versions.python`) và hash toàn bộ file manifest để deterministic xuyên Python version. Manifest normalized vẫn giữ `tool_versions` (kể cả Python) để audit.
- `validation.summary="PASS"`: 12 check (seed cố định, source checksum khớp manifest, fingerprint tính được, service window 2018, timezone, ≥1.000 query, unique, stop tồn tại, active dates, departure window, category valid, không fabricated transfer/exception). Output JSON LF/UTF-8, byte-deterministic; parser/validator không sửa 1.000 queries hay seed.
- Kiểm chứng 25–26/12/2026: `pytest tests/test_n4_gtfs_queries.py -q -rs` → **8 passed** (không skip); `pytest tests --ignore=tests/api --ignore=tests/e2e -q` → PASS; `mypy scripts engine api` → 50 files no issues; topology `audit_topology.py --self-test` → PASS, `check_algorithm_inputs.py` → 6/6 fixture PASS; CI PR #56 (`run 51817940026`, head `2d1a9eb`) → job `test` PASS. Local `.venv` thiếu `fastapi` nên `tests/api`/`tests/e2e` không collect local; local không có `lean` (CI cài elan).
- CI workflow `.github/workflows/ci.yml` chạy `bootstrap_gtfs_hanoi_am.py` → `prepare_gtfs_hanoi_am.py` trước pytest; raw ZIP và normalized `.txt` vẫn ngoài Git.

Kết luận N4: dữ liệu AM **đã được normalize cố định + validate**, query set 1.000 truy vấn/seed/dataset fingerprint đã có, và **benchmark N4 đã PASS** (`1.000/1.000` queries, `found=500`, `unreachable=500`, `reach_mismatch=0`, **`oracle_mismatches_vs_time_expanded=0`**) bằng `benchmarks/run_n4.py`; raw summary `benchmarks/results/raw/n4-gtfs-am-summary.json`, raw query CSV `benchmarks/results/raw/n4-gtfs-am-queries.csv` (`csa_latency` median `459.4055 ms`, IQR `27.9881 ms`, p95 `1180.1511 ms`). Vẫn giữ caveat: đây là feed lịch sử 2018 (không phải dịch vụ Hà Nội 2026), `multi_leg=0` do feed không có transfers/walk/shared stops, và chưa xác minh coverage Hòa Lạc (không suy diễn từ kiểm tra hộp thô trước đó). Không viết lại CSA/RAPTOR/harness trong task này.

## 4. N3 — OSRM và R8 — Hardware / môi trường

### 4.1. Hiện trạng công cụ (kiểm tra local, 26/12/2026)

| Thành phần | Kết quả kiểm tra thực tế |
|---|---|
| `osrm-extract`, `osrm-routed`, `osrm-contract`, `osrm-partition`, `osrm-customize`, `osrm-datastore` | **Không có** trên PATH (`Get-Command` MISSING) |
| Docker / Podman | **Không có** (`docker`, `podman` không nhận diện được) |
| WSL / WSL2 | `wsl.exe` có tại `C:\windows\system32\wsl.exe` nhưng **WSL chưa cài** (`wsl --status`/`wsl --version`: "The Windows Subsystem for Linux is not installed"; exit 1) |
| C++ toolchain | `g++`, `gcc`, `clang++`, `cl`, `cmake`, `make`, `ninja` đều **không có** trên PATH |
| Node.js | v24.19.0 |
| Java | OpenJDK 21.0.12.1 (Temurin) |
| Python | 3.13.15 (`C:\thinh_py\python.exe` và `.venv`); pip 26.2.1 |
| Python packages | `.venv`: osmnx 2.2.0, networkx 3.7, shapely 2.2.0, pytest 9.2.0; `fastapi` 0.165.0 chỉ có ở base `C:\thinh_py` (`.venv` thiếu `fastapi` nên `tests/api`/`tests/e2e` không collect local) |
| osmium-tool (local conda env) | 1.19.1 (libosmium 2.23.1) tại `data/raw/tools/osmium/env/Library/bin/osmium.exe` |
| Git / winget | Git 2.55.0.windows.5; winget 1.30.320 |
| Lean 4 | `lean`/`lake` **không có** local (CI cài elan); không liên quan N3 |
| Ảo hóa phần cứng | `Win32_Processor.VirtualizationFirmwareEnabled = False` — cần bật trong BIOS/UEFI trước khi dùng WSL2/Docker Desktop (chưa thay đổi cấu hình) |

### 4.2. R8 — Thông số máy thực tế (không suy đoán)

| Hạng mục | Giá trị đo được |
|---|---|
| CPU | 11th Gen Intel(R) Core(TM) i7-1165G7 @ 2.80 GHz |
| Physical / logical cores | **4 / 8** (`NumberOfCores=4`, `NumberOfLogicalProcessors=8`, MaxClockSpeed 2803 MHz) |
| RAM | 25.485.004.800 bytes ≈ **23,74 GiB** (`Win32_ComputerSystem.TotalPhysicalMemory`) |
| OS | Microsoft Windows 11 Home Single Language, version `10.0.26200`, build 26200, 64-bit |
| Platform | `Windows-11-10.0.26200-SP0`, AMD64 |
| Disk | KIOXIA KBG40ZNV512G, 512 GB, **SSD / NVMe** (BusType NVMe) |
| Dung lượng trống (26/12/2026) | C: ~**187,34 GiB** trống; D: ~**97,53 GiB** trống |
| Git commit | `2d1a9eb15edeedafbba1ca4cc24e49753225ba0c` (nhánh `thinh-phase-8`) |
| Working tree | Clean tại thời điểm kiểm tra (trước khi cập nhật báo cáo này) |
| Graph/dataset snapshots liên quan | OSM city-wide PBF `8f264e40…e3e85` (23.358.093 B); benchmark graph HRAG `6d31ad50…47c8` (55.408.037 B) + HRWD `7d826d7b…8d3a` (18.052.200 B); GTFS AM normalized dataset fingerprint `4acd1c4c…2a74`; Hòa Lạc product graph/access không đổi (audit PASS 30 / WARN 1 / FAIL 0, access toàn bộ `unknown`) |

Không có secrets/API key/dữ liệu cá nhân nào được đưa vào báo cáo này.

### 4.3. Đánh giá OSRM, blocker và hướng dẫn cài đặt cụ thể

**Trạng thái N3: BLOCKED (môi trường).** Chưa có OSRM nào được cài/pin chính thức, chưa có `osrm-routed`, chưa có preprocessing time và **chưa chạy smoke test**.

- Môi trường hiện tại **không thể** chạy OSRM ngay: thiếu binary OSRM, Docker/Podman, WSL2, compiler C++20/CMake; ảo hóa firmware đang báo `False`. Task 5 **không** tự cài WSL/Docker/OSRM và không thay đổi cấu hình hệ thống.
- Dữ liệu nguồn dùng chung cho N3 (không đổi): `data/processed/osm/hanoi-citywide.osm.pbf` — 23.358.093 B, SHA-256 `8f264e408b2c541e43f120489a0fbebc046c1f81af3684a9996f9f78b00e3e85` (khớp manifest `data/manifests/osm-hanoi-citywide.json`, SHA-256 `49b011b001512e6efb38be4b6f8d0aa0a94dd4df82353345e2eaea71d7f84243`; replication timestamp `2026-12-14T21:21:21Z`; license ODbL 1.0, attribution `© OpenStreetMap contributors`). Checksum PBF đã kiểm lại 26/12/2026. N3 phải dùng đúng snapshot này và query set chung khi được khóa; không dùng graph sản phẩm Hòa Lạc.
- Profile: OSRM built-in có `car`, `bicycle`, `foot`; **không có profile `motorcycle`**. OSRM `car` là profile ô tô, **không được tự nhận tương đương xe máy**. Chỉ so sánh công bằng khi khóa rõ cặp mode (`motorcar` ↔ OSRM `car`, `foot` ↔ OSRM `foot`) kèm khác biệt semantics/restriction; nếu muốn đối chiếu `motorcycle` phải tự viết/pin Lua profile hoặc ghi rõ không so sánh trực tiếp.
- Version OSRM ghi nhận tại thời điểm kiểm tra 26/12/2026 để pin khi provision (GitHub API; **chưa tải/cài/chưa xác minh binary local**): release mới nhất `v26.11.0` (publish `2026-11-01T09:07:14Z`, `https://github.com/Project-OSRM/osrm-backend/releases/tag/v26.11.0`). Asset Windows của release chỉ có `node_osrm-v26.11.0-8-win32-x64-Release.tar.gz` (Node binding), không có CLI `osrm-routed`. Khi provision phải pin tag/commit hoặc image digest và ghi lại vào manifest N3/R8.
- Dung lượng/RAM dự phòng (chưa đo thực tế `.osrm`): PBF ~23,4 MB; dự phòng **≥ 5 GB** đĩa cho build + nhiều profile + dữ liệu phụ và **≥ 4 GB** RAM (máy có ~23,7 GiB, C/D còn trống nhiều).

**Hướng dẫn cài đặt cụ thể (chưa thực hiện; cần người có quyền admin quyết định provision):**

1. **Docker Desktop (khuyến nghị nếu bật được ảo hóa — dễ pin image digest):**
   - Điều kiện: bật virtualization (VT-x/AMD-V) trong BIOS/UEFI (hiện WMI báo `False`), quyền admin, reboot; Docker Desktop dùng WSL2 hoặc Hyper-V backend.
   - Cài Docker Desktop từ nguồn chính thức (ví dụ kiểm tra gói bằng `winget search docker`, sau đó `winget install -e --id Docker.DockerDesktop`), mở Docker Desktop, xác nhận `docker version`.
   - Pull và ghi digest (GHCR tại thời điểm kiểm tra 26/12/2026 có tag `v26.11.0-debian`/`v26.11.0-amd64-debian`, không có tag trống `v26.11.0`; pin tag cụ thể và ghi digest sau khi pull):
     ```powershell
     docker pull ghcr.io/project-osrm/osrm-backend:v26.11.0-debian
     docker image inspect --format "{{index .RepoDigests 0}}" ghcr.io/project-osrm/osrm-backend:v26.11.0-debian
     ```
   - Copy PBF vào thư mục làm việc ngoài Git (`data/raw/osrm/hanoi-citywide/`, đã bị `.gitignore` bỏ qua) và chạy MLD cho `car`:
     ```powershell
     mkdir data\raw\osrm\hanoi-citywide
     copy data\processed\osm\hanoi-citywide.osm.pbf data\raw\osrm\hanoi-citywide\hanoi-citywide.osm.pbf
     docker run --rm -v "D:/HolaRoute/data/raw/osrm/hanoi-citywide:/data" ghcr.io/project-osrm/osrm-backend:v26.11.0-debian osrm-extract -p /opt/car.lua /data/hanoi-citywide.osm.pbf
     docker run --rm -v "D:/HolaRoute/data/raw/osrm/hanoi-citywide:/data" ghcr.io/project-osrm/osrm-backend:v26.11.0-debian osrm-partition /data/hanoi-citywide.osrm
     docker run --rm -v "D:/HolaRoute/data/raw/osrm/hanoi-citywide:/data" ghcr.io/project-osrm/osrm-backend:v26.11.0-debian osrm-customize /data/hanoi-citywide.osrm
     docker run --rm -p 5000:5000 -v "D:/HolaRoute/data/raw/osrm/hanoi-citywide:/data" ghcr.io/project-osrm/osrm-backend:v26.11.0-debian osrm-routed --algorithm mld /data/hanoi-citywide.osrm
     ```
   - Profile `foot`: chạy lại `osrm-extract -p /opt/foot.lua ...` → `osrm-partition` → `osrm-customize` (dùng thư mục riêng để không ghi đè file `car`), rồi `osrm-routed --algorithm mld` và gọi route service `/route/v1/foot/...`. CH thay `osrm-partition` + `osrm-customize` bằng `osrm-contract ...` và `osrm-routed --algorithm ch`.
   - Smoke test ví dụ (**chưa chạy**): `curl "http://localhost:5000/route/v1/driving/105.8412,21.0285;105.8342,21.0278?overview=false"`. Khi chạy thật phải lưu command, `osrm-routed --version`, image digest, profile, thời gian preprocessing thực và HTTP code/distance/duration/route result.

2. **WSL2 Ubuntu + build OSRM từ source (theo README v26.11.0):**
   - `wsl --install -d Ubuntu-24.04` (admin + reboot; cần virtualization trong BIOS/UEFI); xác nhận `wsl -l -v` hiển thị VERSION 2.
   - Trong Ubuntu:
     ```bash
     sudo apt update && sudo apt install -y build-essential git cmake ninja-build pkg-config autoconf automake libtool curl zip unzip tar
     git clone https://github.com/microsoft/vcpkg.git ~/vcpkg && ~/vcpkg/bootstrap-vcpkg.sh
     export VCPKG_ROOT=~/vcpkg
     git clone --depth 1 --branch v26.11.0 https://github.com/Project-OSRM/osrm-backend.git ~/osrm-backend
     cd ~/osrm-backend && cmake --preset ci-linux && cmake --build --preset ci-linux && sudo cmake --install build
     ```
   - Copy PBF từ `/mnt/d/HolaRoute/data/processed/osm/hanoi-citywide.osm.pbf` sang thư mục làm việc ngoài Git, chạy `osrm-extract -p profiles/car.lua ...` → `osrm-partition` → `osrm-customize` → `osrm-routed --algorithm mld`, rồi ghi version/commit, profile checksum, preprocessing time và kết quả smoke test như phương án 1. (`foot` dùng `profiles/foot.lua`; không có profile `motorcycle`.)

3. **Native Windows:** không khuyến nghị; release `v26.11.0` không cung cấp CLI `osrm-routed` cho Windows (chỉ có asset `node_osrm`), muốn build phải tự provision C++20/CMake/vcpkg và khó tái lập.

- **Smoke test N3: CHƯA CHẠY** do không có runtime; do đó báo cáo này **không** ghi version OSRM đã cài, command đã chạy, preprocessing time hay route result nào. Không tạo số liệu giả. Chỉ sau khi provision runtime, chạy smoke test và khóa môi trường R8 + query set chung mới được bắt đầu benchmark N3 chính thức (chưa chạy).

## 5. Blocker, mức độ ảnh hưởng và hướng xử lý

| # | Blocker | Ảnh hưởng | Mức độ | Hướng xử lý |
|---|---|---|---|---|
| B1 | ~~DIMACS thiếu file local / nguồn bị chặn~~ **ĐÃ GIẢI QUYẾT (25/12/2026)**: đủ 3 file Wayback official replay, checksum/gzip/header/parser PASS, `files_passed=3/3`, `status=READY` | Không còn chặn dữ liệu N2 | **Đã xử lý** | Giữ nguyên manifest/report + raw ngoài Git; không dùng KONECT/SNAP. Lưu ý units chưa xác định từ nguồn, parallel arcs không bị xóa. |
| B2 | N2 runtime/benchmark: OSM đã có CSR + distance HRWD nhưng chưa có travel-time weights/profile/objective; DIMACS **đã có DCSR distance + travel-time + arc map (Task 6)**; cả hai có draft query provisional Task 7 nhưng **chưa có query set/protocol chính thức** và chưa có C++20/CMake/engine/harness N2 trên `phase-8` | Chặn **benchmark N2** (không chặn dữ liệu/CSR/draft đã READY) | **Cao** | Chốt profile/objective + travel-time semantics cho OSM, objective chính cho DIMACS; Thành chốt query count/shares/bands/DIMACS-unreachable từ câu hỏi §2.3(c); build/merge C++20+harness N2 sau khi protocol khóa. Không trộn dataset/objective. |
| B3 | Môi trường N3 thiếu OSRM/Docker/WSL/compiler C++20/CMake; `VirtualizationFirmwareEnabled=False`; chưa pin/verify runtime OSRM | Chặn **N3** (và ảnh hưởng native N2) | **Cao** | Provision theo hướng dẫn §4.3 (Docker Desktop hoặc WSL2 + build v26.11.0); bật ảo hóa nếu cần; ghi version/digest/profile/commit và khóa môi trường R8 trước benchmark. Chưa thực hiện trong Task 5. |
| B4 | ~~N4 benchmark chưa chạy~~ **ĐÃ GIẢI QUYẾT (26/12/2026)**: `benchmarks/run_n4.py` PASS `1.000/1.000` queries, `found=500`, `unreachable=500`, `reach_mismatch=0`, `oracle_mismatches_vs_time_expanded=0`; caveat còn lại chỉ là historical 2018 và `multi_leg=0` | Không còn chặn kết quả N4 | **Đã xử lý** | Giữ raw `n4-gtfs-am-summary.json` / `n4-gtfs-am-queries.csv`; mọi báo cáo vẫn ghi rõ feed lịch sử 2018, không tạo transfer giả, `multi_leg=0`. |
| B5 | Methodology/protocol dùng chung còn thiếu quyết định N2 (query count, tỷ lệ nhóm, ngưỡng short/medium/long, xử lý DIMACS `unreachable=0`, objective OSM/DIMACS); N3 chưa có runtime/profile; các tham số warm-up/repeat/run order/timeout chưa khóa đầy đủ | Chặn benchmark chính thức N2/N3 (N4 đã có runner/raw PASS) | **Cao** | Thành trả lời 7 câu hỏi §2.3(c) và cập nhật `benchmark-methodology.md`; không tự biến mặc định provisional thành protocol. |
| B6 | Harness hiện có N1 (`benchmarks/run.py`) và N4 (`benchmarks/run_n4.py`); chưa có runner N2/N3 tích hợp trên `phase-8`; chưa có kết quả benchmark N2/N3 | Chặn số liệu chính thức N2/N3 (N4 đã PASS) | **Trung bình** | Phối hợp Trí tích hợp generator/artifact N2 vào harness N2 sau khi protocol khóa; không sửa harness/CH/Dijkstra của Trí trong task này; chỉ chạy N2/N3 sau khi protocol và runtime N3 được khóa. |
| B7 | Metadata/caveat cần ghi khi báo cáo: DIMACS units/scale chưa được nguồn quy định (`units.verified_from_source=false`), parallel arcs giữ nguyên; OSM manifest nguồn có 2 lớp status (`extracted`/`imported`); GTFS là lịch sử 2018 và `multi_leg=0`; normalized manifest chứa `tool_versions` còn query dùng dataset fingerprint ổn định | Không chặn kỹ thuật nhưng dễ gây hiểu sai/khó audit | **Thấp** | Ghi kèm mọi báo cáo; không sửa/xóa dữ liệu gốc hoặc thay đổi query semantics để che caveat. |

## 6. Dataset nào sẵn sàng / cần thêm điều kiện

- **Đã sẵn sàng về dữ liệu/artifact local (kiểm chứng 26/12/2026):**
  - OSM Hà Nội city-wide: PBF + GraphML + boundary checksum khớp; compact benchmark graph `hanoi-citywide.hrag` + distance `hanoi-citywide-distance.hrwd` đã build/validate PASS (`manifest status=built-and-validated`), tách khỏi Hòa Lạc.
  - DIMACS 9th USA-road FLA weighted: đủ 3 file (`d`, `t`, `co`), `files_passed=3/3`, `status=READY`, checksum/parser PASS, raw ngoài Git; **Task 6**: DCSR distance/travel-time + arc map `status="built-and-validated"`, validation PASS, topology arrays giống hệt, map identity 2.712.798 arcs.
  - N2 query draft provisional (Task 7): generator + test fixture + 3 draft JSON (`osm-distance`, `dimacs-distance`, `dimacs-travel-time`), mỗi draft 1.000 queries seed `20261225`, tách theo dataset/objective, `status="PROVISIONAL_DRAFT_NOT_OFFICIAL"`, `protocol_locked=false`; **không phải query set chính thức**.
  - GTFS Hà Nội 2018: 3 archive checksum khớp; AM normalized cố định + validation PASS; query set 1.000 seed `20261225` + dataset fingerprint `4acd1c4c…2a74` + validation PASS; **N4 benchmark PASS** (`1.000/1.000`, `0` oracle mismatch, `found=500`, `unreachable=500`, historical 2018, `multi_leg=0`).
- **Cần thêm điều kiện trước benchmark chính thức:**
  - N2 OSM: chốt mode/speed profile + travel-time weights (hoặc objective distance-only rõ ràng), Thành chốt query count/shares/thresholds, query set chính thức, C++20/CMake/engine/harness; **chưa chạy benchmark N2**.
  - N2 DIMACS: CSR đã có; chốt objective/đơn vị chính thức, cách xử lý `unreachable=0` (1 SCC), query set chính thức, C++20/CMake/engine/harness; **chưa chạy benchmark N2 trên `phase-8`**.
  - N3: provision runtime OSRM (Docker/WSL2), pin version/digest/profile, chạy smoke test, cùng snapshot + query set/protocol; **BLOCKED môi trường, chưa chạy benchmark N3**.
  - N4: không còn điều kiện benchmark; giữ caveat historical 2018 và `multi_leg=0` khi báo cáo.
- **Không có kết quả benchmark N2/N3 nào trong báo cáo này; N4 đã có kết quả PASS `1.000/1.000` nhưng chưa có benchmark N2/N3 và không tuyên bố đạt ngưỡng N2 khi chưa đo.**

## 7. Thông tin bàn giao cho Trí và Thành

### Cho Trí (benchmark harness / lõi)
- OSM city-wide: input `data/processed/osm/hanoi-citywide.osm.pbf` (SHA-256 `8f264e408b2c541e43f120489a0fbebc046c1f81af3684a9996f9f78b00e3e85`, 2.533.617 nodes / 496.593 ways / 5.023 relations) + GraphML `data/processed/osm/hanoi-citywide.graphml` (SHA-256 `a08a2daf233358db0dbf1c18d017505fbf8cc2fc8c94f30a47902325d57e82d2`); benchmark graph đã validate: `data/processed/benchmarks/osm-hanoi-citywide/hanoi-citywide.hrag` (SHA-256 `6d31ad50…47c8`; 1.065.435 nodes / 2.256.523 edges) + `hanoi-citywide-distance.hrwd` (SHA-256 `7d826d7b…8d3a`). Chưa có travel-time weights.
- DIMACS đã READY trong `data/raw/dimacs9-fla/` (ngoài Git): `USA-road-d.FLA.gr.gz` SHA-256 `a42e4e71…4d47`; `USA-road-t.FLA.gr.gz` SHA-256 `a3166841…7658`; `USA-road-d.FLA.co.gz` SHA-256 `d81d48c3…d131`; manifest `data/manifests/dimacs-usa-road-d-fla.json` + report `data/reports/dimacs9-fla-validation.json` (`files_passed=3/3`). **Task 6 đã có CSR benchmark**: `data/processed/benchmarks/dimacs9-fla/` gồm `dimacs9-fla-distance.dcsr` (SHA `396cee04…4d17`), `dimacs9-fla-travel-time.dcsr` (SHA `8dffc380…337`), `dimacs9-fla-arc-map.dmap` (SHA `ebc4e09e…a18`), manifest `built-and-validated`; topology 1.070.376 nodes / 2.712.798 arcs, 1 SCC (không có unreachable pairs). `engine/formats/dimacs.py` `parse_gr`/`parse_co` đã validate trên dữ liệu thật.
- N2 query generator/artifact (Task 7, provisional): `scripts/generate_n2_queries.py`, test `tests/test_generate_n2_queries.py`; draft `benchmarks/queries/n2-provisional-osm-hanoi-distance-draft.json` (1000, 250/250/250/250), `n2-provisional-dimacs9-fla-distance-draft.json` (1000, 340/330/330/0), `n2-provisional-dimacs9-fla-travel-time-draft.json` (1000, 340/330/330/0). Mọi draft có `status=PROVISIONAL_DRAFT_NOT_OFFICIAL`, `protocol_locked=false`, lưu `graph_sha256/weights_sha256/topology/distance_bands`; dùng cùng cặp source-target cho mọi thuật toán trong cùng artifact; không trộn OSM/DIMACS hoặc distance/travel-time. Chờ Thành chốt 7 câu hỏi §2.3(c) trước khi coi là query set chính thức.
- GTFS: `data/raw/gtfs/hanoi_gtfs_am.zip` (769.151 B, SHA-256 `94830C2E…64C46B8`) → normalized AM `data/processed/gtfs/hanoi-am/manifest.json` (`normalized-and-validated`, 6 bảng `.txt` ngoài Git, validation PASS, counts stops 7.670 / routes 224 / trips 3.024 / stop_times 100.117 / connections 97.093). Query set `benchmarks/queries/n4-gtfs-am.json`: 1.000 truy vấn, seed `20261225`, dataset fingerprint `n4-gtfs-dataset-fingerprint-1` = `4acd1c4c15e14b631c3b7782756b8e125dc9db3047af49f88ee8995182b42a74`; `multi_leg=0` đã ghi trong limitations (feed không có transfers/walk/shared stops). **N4 benchmark PASS**: `benchmarks/run_n4.py` → `benchmarks/results/raw/n4-gtfs-am-summary.json` (`1000` queries, `found=500`, `unreachable=500`, `reach_mismatch=0`, `oracle_mismatches_vs_time_expanded=0`) + raw query CSV.
- Chưa có protocol chính thức N2/N3/N4 (warm-up/repeat/timeout/order) — chờ chốt với methodology Task 8.1; không sửa harness N1 và không tự chạy benchmark chính thức trước khi khóa.
- Graph sản phẩm Hòa Lạc vẫn 0 cạnh `allowed` (access toàn bộ `unknown`); không dùng cho routing benchmark cho tới khi có bằng chứng access.

### Cho Thành (methodology / API / tổng hợp báo cáo)
- Trạng thái N2 (cập nhật Task 6–7): OSM graph distance CSR/HRWD đã build/validate PASS; DIMACS **READY + CSR distance/travel-time + arc map** (`Task 6`, `built-and-validated`, 1 SCC); có 3 draft query provisional Task 7 (không chính thức); nhưng **chưa chạy benchmark N2** — còn thiếu profile/objective semantics, methodology chốt query count/shares/thresholds/DIMACS-unreachable (7 câu hỏi §2.3(c)) và toolchain C++20/CMake/harness N2.
- Trạng thái N3: **BLOCKED môi trường** — không có OSRM/Docker/WSL/compiler/CMake; `VirtualizationFirmwareEnabled=False`; hướng dẫn cài đặt cụ thể ở §4.3; chưa pin/chạy smoke test, chưa có preprocessing time/kết quả route; OSRM không có profile `motorcycle` built-in (không tự nhận `car` tương đương xe máy).
- Trạng thái N4: AM historical 2018 đã normalize cố định + query set 1.000/seed/fingerprint READY; **benchmark N4 PASS** bằng `benchmarks/run_n4.py` (`1.000/1.000` queries, `found=500`, `unreachable=500`, `0` oracle mismatch, median `459.41 ms`); caveat historical 2018, `multi_leg=0`.
- R8 hardware/runtime đã ghi trong §4.2 (commit `2d1a9eb`, C/D còn trống; chưa khóa môi trường benchmark cuối vì thiếu toolchain/OSRM/WSL/container).
- Đề nghị Task 8.1 chốt rõ protocol/seed/timeout/warm-up/order trước khi Trí chạy harness; báo cáo này **không** chốt thay các tham số đó.
- Metadata cần lưu ý khi tổng hợp báo cáo: GTFS phải ghi "historical 2018 snapshot, not current 2026 service" và `multi_leg=0`; DIMACS manifest hiện `status=READY`, nguồn là official Wayback archive, đơn vị/scale chưa được tài liệu nguồn quy định, parallel arcs được giữ nguyên; OSM manifest nguồn có 2 lớp status (`extracted`/`imported`); query artifact dùng dataset fingerprint ổn định thay cho hash manifest runtime.
- Kiểm chứng CI/local (cập nhật Task 7, 26/12/2026): CI PR #56 (`run 51817940026`, head `2d1a9eb`) job `test` PASS; local `pytest tests/test_n4_gtfs_queries.py -q -rs` 8 passed, `pytest tests/test_generate_n2_queries.py -q` 7 passed, `pytest tests --ignore=tests/api --ignore=tests/e2e -q` PASS, `mypy scripts engine api benchmarks/run.py benchmarks/run_n4.py` 54 files sạch, topology self-test PASS + 6/6 fixture PASS; 3 draft N2 đã `validate_payload` + spot-check Dijkstra độc lập; `.venv` local thiếu `fastapi` và không có `lean` (CI cài `.[dev]` và elan).
