# Phase 8 — Data & Benchmark Readiness (N2/N3/N4/R8)

| | |
|---|---|
| **Người thực hiện** | Nguyễn Quang Thịnh (Task 8 — dataset/benchmark readiness) |
| **Nhánh** | `thinh-phase-8` |
| **Commit khảo sát** | `28cdd774c4175d36d5fcccdc96786ae070cecd5c` (`chore(phase-8): activate phase 8 benchmark and academic evaluation plan`) |
| **Ngày khảo sát** | 25/12/2026 |
| **Phạm vi** | Kiểm tra dữ liệu thực nghiệm và môi trường cho N2 (OSM Hà Nội + DIMACS FLA), N3 (OSRM), N4 (GTFS Hà Nội 2018), R8 (hardware/runtime) |
| **Trạng thái** | Chỉ kiểm tra dữ liệu và môi trường; **chưa** viết harness, **chưa** chốt methodology/query seed, **chưa** chạy benchmark, **chưa** sửa raw/graph/access |

> Đây là báo cáo readiness, **không** phải tuyên bố N2/N3/N4 đạt. Không có file dữ liệu, graph, access decision hay manifest nào bị sửa trong lượt này.

## 1. Readiness matrix

| Mã | Dataset / hạng mục | Dữ liệu local | Có thể chạy benchmark? | Trạng thái |
|---|---|---|---|---|
| **N2a** | OSM Hà Nội city-wide (PBF + GraphML trung gian) | **Có**, checksum/size/count khớp manifest | Chưa: thiếu compact CSR có trọng số + query set đã khóa | **DATA READY, BENCHMARK NOT READY** |
| **N2b** | DIMACS 9th USA-road FLA weighted (`-d`, `-t`, `.co`) | **Không có file local** | Không | **BLOCKED** (site chính thức HTTP 404 từ ~05/11/2026; ứng viên Wayback official archive chưa được chấp thuận/tải/validate) |
| **N3** | OSRM trên cùng snapshot Hà Nội | Không có binary/Docker/WSL/compiler | Không | **BLOCKED** (môi trường), phương án khả thi đã ghi ở §4 |
| **N4** | GTFS Hà Nội AM/MD/PM (World Bank, lịch sử 2018) | **Có đủ 3 archive**, checksum khớp manifest, nạp được vào `normalize_gtfs` | Chưa: thiếu query set 1.000 truy vấn, service day/period đã khóa, CSA/oracle/harness | **DATA READY (historical), BENCHMARK NOT READY** |
| **R8** | Hardware/runtime/commit | Đã thu thập thực tế (§5) | Chưa khóa môi trường đo (thiếu C++20/CMake, OSRM, VM/container) | **RECORDED, CHƯA PHẢI MÔI TRƯỜNG BENCHMARK KHÓA** |

## 2. N2 — OSM Hà Nội và DIMACS 9th FLA

### 2.1. OSM Hà Nội city-wide (đã xác minh local)

Manifest nguồn: `data/manifests/osm-hanoi-citywide.json`.

| Artifact | Path | Bytes | SHA-256 (khớp manifest) | Count / metadata |
|---|---|---|---|---|
| Raw Vietnam PBF | `data/raw/vietnam-261214.osm.pbf` | 335.709.472 | `b61c94ba2913d718c45e41ca277e36def350d280f29ce0337912601b9e8a33ae` | 47.053.405 nodes / 4.823.133 ways / 28.148 relations; replication timestamp `2026-12-14T21:21:21Z`; bbox data `[100.6067931, 6.2183523, 114.6407887, 23.5024689]` |
| Hà Nội city-wide PBF | `data/processed/osm/hanoi-citywide.osm.pbf` | 23.358.093 | `8f264e408b2c541e43f120489a0fbebc046c1f81af3684a9996f9f78b00e3e85` | 2.533.617 nodes / 496.593 ways / 5.023 relations; bbox `[105.0270996, 20.2439886, 106.7530801, 21.6373892]`; osmium `check-refs` nodes missing = 0 |
| Hà Nội GraphML trung gian | `data/processed/osm/hanoi-citywide.graphml` | 828.454.695 | `a08a2daf233358db0dbf1c18d017505fbf8cc2fc8c94f30a47902325d57e82d2` | 1.065.435 nodes / 2.256.523 directed edges / 207.831 unique OSM ways; OSMnx 2.2.0 `graph_from_pbf`, `network_type=all`, `simplify=false`, `retain_all=true` |
| Boundary GeoJSON | `data/boundary/hanoi-citywide-boundary.geojson` | 139.568 | `2e48e2ae6b2eae99c450033d8284f3949ed958a546f09a76f785727ca9b877b1` | relation `1903516` (`Thành phố Hà Nội`, `admin_level=4`, `ISO3166-2=VN-HN`, `wikidata=Q1858`) |

Kiểm chứng chạy lại trong lượt này:
- SHA-256 của cả 4 file được tính lại từ đĩa và **khớp** manifest.
- `osmium fileinfo -e` trên 2 PBF xác nhận đúng counts/bbox/timestamp như trên.
- Đếm trực tiếp GraphML bằng streaming XML parser: **1.065.435 nodes / 2.256.523 edges**, khớp manifest.
- Nguồn: Geofabrik Vietnam (`https://download.geofabrik.de/asia/vietnam.html`), license **ODbL 1.0**, attribution `© OpenStreetMap contributors`.
- Script tái lập hiện có: `scripts/fetch_osm.py` (extract PBF + boundary), `scripts/import_gis.py` (OSMnx GraphML).

Ghi chú readiness:
- PBF là snapshot chung hợp lệ cho F1/N2/N3; GraphML là intermediate, **không** phải runtime format của HolaRoute.
- **Chưa có** compact CSR/adjacency có trọng số cho city-wide graph, chưa chốt profile/objective/access cho benchmark, chưa có query set. Theo giới hạn task này, không rebuild graph/map layers.
- Manifest có điểm dễ nhầm: top-level `status="extracted"`, `graph_import.status="imported"`; hiểu theo 2 lớp artifact, không mâu thuẫn kỹ thuật.

### 2.2. DIMACS 9th USA-road FLA weighted — BLOCKED

Manifest: `data/manifests/dimacs-usa-road-d-fla.json` (`status="blocked_source_not_found"`).

Kiểm tra local:
- Không tìm thấy file DIMACS nào trong `data/` (chỉ có manifest JSON; không có `*.gr.gz`, `*.co.gz`).
- Không có checksum local để kiểm.

Kiểm tra nguồn (25/12/2026, HTTP HEAD):
- `https://www.diag.uniroma1.it/~challenge9/download.shtml` → **404**
- `https://www.diag.uniroma1.it/~challenge9/` → **404**
- `http://www.diag.uniroma1.it/~challenge9/download.shtml` → **404**
- `https://users.diag.uniroma1.it/challenge9/download.shtml` → timeout
- `https://www.diag.uniroma1.it/~challenge9/data/USA-road-d/USA-road-d.FLA.gr.gz` → **404**
- `https://www.diag.uniroma1.it/~challenge9/data/USA-road-t/USA-road-t.FLA.gr.gz` → **404**
- `https://www.diag.uniroma1.it/~challenge9/data/USA-road-d/USA-road-d.FLA.co.gz` → **404**

Lưu ý metadata: URL travel-time trong manifest ghi `data/USA-road-d/USA-road-t.FLA.gr.gz`; theo trang gốc (bản lưu Wayback) đường dẫn chuẩn là `data/USA-road-t/USA-road-t.FLA.gr.gz`; URL cũ trong manifest chưa từng tồn tại theo CDX. Chỉ sửa manifest khi có nguồn xác nhận (lượt này chưa sửa manifest vì chưa có dữ liệu mới).

Kết quả tra cứu nguồn/mirror (research subagent + kiểm tra trực tiếp, 25/12/2026):
- **Nguyên nhân 404:** Wayback CDX cho thấy `download.shtml` còn trả 200 ở capture `2026-10-20`, bắt đầu trả 404 từ `2026-11-05` → trang chính thức mới bị gỡ, không phải URL sai. Các biến thể `dis.uniroma1.it`, `https://users.diag.uniroma1.it/challenge9/download.shtml` cũng lỗi/timeout.
- **Thông số gốc (từ trang download bản lưu 2026-10-20):** FLA = `1,070,376` nodes / `2,712,798` arcs; kích thước ghi trên trang: `USA-road-d.FLA.gr.gz` ~14 MB, `USA-road-t.FLA.gr.gz` ~14 MB, `USA-road-d.FLA.co.gz` ~8.6 MB; header kỳ vọng `p sp 1070376 2712798` và `p aux sp co 1070376`. Trang gốc cảnh báo dữ liệu có lỗi/gap ở highway và bridge — phải ghi nhận khi báo cáo.
- **License (nguyên văn từ trang download bản lưu):** *"Unless otherwise stated, the files available at this page contain data/software in the public domain and can be freely downloaded."* Dữ liệu nền là TIGER/Line (U.S. Census). Đây là license đọc từ snapshot, không phải từ site sống.
- **Nguồn duy nhất đã xác minh sự tồn tại:** Wayback Machine của chính host `diag.uniroma1.it` (status 200, `application/x-gzip` theo CDX):
  - `d.FLA.gr.gz`: capture `2024-09-12T23:08:23Z`, 14.450.736 B (khớp cỡ trang gốc).
  - `co.gz`: capture `2024-09-13T18:43:22Z`, 9.058.264 B (khớp cỡ trang gốc).
  - `t.FLA.gr.gz`: **chỉ có** capture `2022-08-19T00:27:37Z`, 12.171.986 B (nhỏ hơn kỳ vọng ~14 MB) → **nghi bị cắt ngắn**, chưa tải/`gzip -t` nên chưa kết luận.
  - URL dạng `https://web.archive.org/web/<timestamp>id_/http://www.diag.uniroma1.it/~challenge9/<đường dẫn chuẩn>`.
- Không tìm thấy mirror đại học/archive độc lập nào khác đã xác minh (`dimacs.rutgers.edu/archive/Challenges/9th/` 404; KIT không có raw; repo sinh viên `feathernox/...` chỉ dùng tham khảo header, không đủ tin cậy để tải chính thức).
- **Chưa tải byte thực của cả 3 file** trong lượt này → chưa có SHA-256, chưa `gzip -t`, chưa đếm `a`/`v`. Vì vậy trạng thái vẫn **BLOCKED**, cần nhóm/giảng viên chấp thuận "official Web Archive snapshot" là nguồn hợp lệ trước khi tải/validate/cập nhật manifest.

Yêu cầu bắt buộc khi có nguồn hợp lệ (chưa thỏa):
- Phải là **weighted** DIMACS 9th FLA: `USA-road-d.FLA.gr.gz` (distance), companion `USA-road-t.FLA.gr.gz` (travel-time), coordinates `USA-road-d.FLA.co.gz`.
- Không thay bằng KONECT `dimacs9-FLA` (unweighted) hay SNAP `roadNet-*` (không tương đương weighted/undirected).
- Khi có file: ghi SHA-256, kích thước, license/attribution, validate format `p sp <n> <m>`, số arc thực tế, node ID range, trọng số không âm, duplicate arcs, tọa độ bằng `engine/formats/dimacs.py` (`parse_gr`/`parse_co`) trước khi dùng.

Trạng thái: **BLOCKED** — không có nguồn hợp lệ/xác minh được trong lượt này; không tự tạo dữ liệu thay thế.

## 3. N4 — GTFS Hà Nội (World Bank, historical 2018)

Manifest: `data/manifests/worldbank-hanoi-gtfs.json`. Nguồn: World Bank Data Catalog, dataset `0038236` (Hanoi Bus GTFS), license **CC BY 4.0**, attribution `World Bank Data Catalog; Hanoi Bus GTFS`.

> **Cảnh báo bản chất dữ liệu:** Đây là feed **lịch sử năm 2018** (service window `2018-01-01` → `2018-12-31`, `service_id=FULLW`, chạy 7/7 ngày). **Không đại diện dịch vụ vận tải Hà Nội hiện tại (2026)**; mọi kết quả N4/F7 phải ghi rõ "historical snapshot".

### 3.1. Archive và checksum (kiểm lại local — khớp manifest)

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

Đã chạy thực tế trên cả 3 archive (vào thư mục tạm ngoài repo, đã xóa sau kiểm tra; **không** tạo output chuẩn hóa trong `data/processed/`):
- `engine.formats.gtfs.normalize_gtfs(zip, temp_dir)` → **thành công** cả AM/MD/PM; giữ nguyên bảng/cột, thêm `arrival_sec`/`departure_sec`.
- `engine.graph.transit.model.load_normalized_gtfs(temp_dir)` → OK.
- `build_transit_network(tables, feed_id=..., timezone="Asia/Ho_Chi_Minh")` → OK, `validate()` không báo lỗi.

| Period | Normalized rows | TransitNetwork stats |
|---|---|---|
| AM | 1 agency / 1 calendar / 224 routes / 7.670 stops / 3.024 trips / 100.117 stop_times | stops 7.670, routes 224, trips 3.024, connections **97.093**, calendars 1, service_exceptions 0, transfers 0 |
| MD | 1 / 1 / 224 / 7.670 / 6.713 / 224.166 | stops 7.670, routes 224, trips 6.713, connections **217.453**, calendars 1, exceptions 0, transfers 0 |
| PM | 1 / 1 / 224 / 7.670 / 3.301 / 110.323 | stops 7.670, routes 224, trips 3.301, connections **107.022**, calendars 1, exceptions 0, transfers 0 |

Kết luận N4: dữ liệu **nạp được** vào implementation hiện tại. Chưa đủ điều kiện chạy benchmark N4 vì còn thiếu: chọn period/service day lịch sử cụ thể, query set 1.000 truy vấn có seed, CSA/time-expanded Dijkstra oracle, và harness của Trí. Không viết lại CSA/RAPTOR/harness trong task này. Chưa xác minh coverage Hòa Lạc (không suy diễn từ kiểm tra hộp thô trước đó).

## 4. N3 — OSRM và R8 — Hardware / môi trường

### 4.1. Hiện trạng công cụ (kiểm tra local, 25/12/2026)

| Thành phần | Kết quả |
|---|---|
| `osrm-extract`, `osrm-routed`, `osrm-contract`, `osrm-partition`, `osrm-customize` | **Không có** trên PATH |
| Docker / Podman | **Không có** |
| WSL / WSL2 | `wsl.exe` có nhưng **WSL chưa cài** (`wsl.exe --install` required) |
| C++ toolchain (`g++`, `gcc`, `cl`, `cmake`, `make`) | **Không có** trên PATH |
| Node.js | v24.19.0 |
| Java | OpenJDK 21.0.12.1 (Temurin) |
| Python | 3.13.15; pip 26.2.1 |
| Python packages (liên quan) | osmnx 2.2.0, networkx 3.6.1, shapely 2.2.0, pytest 9.2.0, fastapi 0.165.0 |
| osmium-tool (local conda env) | 1.19.1 tại `data/raw/tools/osmium/env/Library/bin/osmium.exe` |

### 4.2. R8 — Thông số máy thực tế (không suy đoán)

| Hạng mục | Giá trị đo được |
|---|---|
| CPU | 11th Gen Intel(R) Core(TM) i7-1165G7 @ 2.80 GHz |
| Physical / logical cores | **4 / 8** (`NumberOfCores=4`, `NumberOfLogicalProcessors=8`, MaxClockSpeed 2803 MHz) |
| RAM | 25.485.004.800 bytes ≈ **23,74 GiB** (`Win32_ComputerSystem.TotalPhysicalMemory`) |
| OS | Microsoft Windows 11 Home Single Language, version `10.0.26200`, build 26200, 64-bit |
| Platform | `Windows-11-10.0.26200-SP0`, AMD64 |
| Disk | KIOXIA KBG40ZNV512G, 512 GB, **SSD / NVMe** (BusType NVMe) |
| Dung lượng trống | C: ~188,1 GiB trống (201.958.125.568 B); D: ~97,7 GiB trống (104.934.019.072 B) |
| Git commit | `28cdd774c4175d36d5fcccdc96786ae070cecd5c` (nhánh `thinh-phase-8`) |
| Working tree | Clean tại thời điểm khảo sát |
| Graph snapshots liên quan | Hà Nội city-wide PBF `8f264e40…e3e85`, GraphML `a08a2daf…7e82d2`, boundary GeoJSON `2e48e2ae…877b1`; Hòa Lạc product graph audited trong `data/derived/snapshot-audit/graph-gis-consistency.json` (PASS 30 / WARN 1 / FAIL 0, access toàn bộ `unknown`) |

Không có secrets/API key/dữ liệu cá nhân nào được đưa vào báo cáo này.

### 4.3. Đánh giá OSRM và phương án khả thi

- Môi trường hiện tại **không thể** chạy OSRM ngay: thiếu binary, container, WSL, compiler/CMake. Chưa cài/build pipeline lớn trong lượt này.
- Các bước OSRM cần (theo tài liệu chính thức `/project-osrm/osrm-backend`):
  - MLD: `osrm-extract -p profiles/<profile>.lua hanoi-citywide.osm.pbf` → `osrm-partition` → `osrm-customize` → `osrm-routed -a MLD`.
  - CH: `osrm-extract` → `osrm-partition` (optional) → `osrm-contract` → `osrm-routed -a CH`.
  - Profile built-in có `car`, `bicycle`, `foot`; **không có profile `motorcycle`** → muốn so N3 với xe máy phải tự viết profile Lua và khóa version/semantics.
- Khả năng build từ cùng snapshot: **khả thi về dữ liệu** (PBF `hanoi-citywide.osm.pbf` đã có, 23,4 MB), nhưng cần provision một trong các đường:
  1. **WSL2 Ubuntu + build OSRM từ source** (hoặc binary Linux được pin version chính thức) — khuyến nghị nếu giữ máy hiện tại; cần bật WSL2, cài dependency build (CMake, compiler C++17/20, Boost, TBB, Lua, v.v.), pin OSRM release/commit.
  2. **Docker Desktop / container runtime** — dễ tái lập và pin image digest hơn; cần dung lượng và quyền cài đặt.
  3. Build native Windows — khó tái lập hơn; không khuyến nghị.
- Dung lượng/RAM cần thiết (khuyến nghị lập kế hoạch, **chưa đo thực tế**): PBF đầu vào ~23 MB; `.osrm` trung gian/thành phẩm cho Hà Nội ước tính vài trăm MB đến ~1–2 GB tùy profile/CH/MLD; nên dự phòng **≥ 5 GB** đĩa cho build + nhiều profile + dữ liệu phụ; RAM dự phòng **≥ 4 GB** (máy có ~23,7 GiB, đủ về lý thuyết). Với OSRM build từ source, thêm vài GB cho toolchain/build cache.
- Blocker N3 còn lại: chưa chốt cặp mode công bằng (`motorcar` ↔ OSRM `car`, `foot` ↔ OSRM `foot`; `motorcycle` không có profile built-in), snapping/đơn vị, query set và routing engine HolaRoute trên cùng graph có trọng số.

## 5. Blocker, mức độ ảnh hưởng và hướng xử lý

| # | Blocker | Ảnh hưởng | Mức độ | Hướng xử lý |
|---|---|---|---|---|
| B1 | DIMACS 9th FLA weighted: site chính thức 404 từ ~05/11/2026; không có file local; chỉ có Wayback snapshot của chính host (chưa tải/validate, `t.FLA` nghi truncated) | Chặn **N2** (~10^6 đỉnh bắt buộc) | **Cao** | Xin chấp thuận của nhóm/giảng viên dùng Wayback official archive (hoặc nguồn gốc sống lại); tải đủ `d.FLA.gr.gz`/`t.FLA.gr.gz`/`d.FLA.co.gz`, chạy `gzip -t`, kiểm header `p sp 1070376 2712798`, đủ 2.712.798 arcs / 1.070.376 coords, `w ≥ 0`, SHA-256, license rồi mới cập nhật manifest. Không dùng KONECT/SNAP thay thế. |
| B2 | OSM city-wide chưa có compact CSR/weighted graph + profile/objective cho benchmark | Chặn N2 (OSM) và N3 (cùng graph) | **Cao** | Task riêng theo Phase 8.x: chuyển PBF/GraphML → CSR/`.hrag` + trọng số có manifest, tách khỏi graph Hòa Lạc; không suy `unknown`→`allowed`. |
| B3 | Môi trường thiếu OSRM/Docker/WSL/compiler C++20/CMake | Chặn **N3**, ảnh hưởng native N2 | **Cao** | Provision WSL2+toolchain hoặc container; pin version/commit; khóa môi trường đo vào manifest R8 trước khi benchmark. |
| B4 | GTFS N4 chưa normalize cố định/chưa chọn period–service day–query set 1.000; thiếu CSA/oracle/harness | Chặn **N4** | **Trung bình** | Chốt period + ngày lịch sử; tạo normalized GTFS có checksum; chốt semantics timezone/transfer/walk link; Trí cung cấp CSA/harness; Thành chốt methodology/seed. |
| B5 | Methodology (Task 8.1), warm-up/repeat/run order/timeout, query seed chưa khóa | Chặn mọi benchmark chính thức | **Cao** | Chờ output Task 8.1 của Thành + harness của Trí; không tự chốt protocol trong task này. |
| B6 | `engine/routing` contract có trong repo nhưng chưa có benchmark harness/query set và chưa có xác nhận harness đã dùng được cho N2/N4 | Chặn chạy số liệu | **Trung bình** | Phối hợp Trí (harness `benchmarks/run.*`), Thành (methodology); chỉ chạy sau khi khóa protocol. |
| B7 | Lệch metadata nhỏ: URL travel-time DIMACS trong manifest sai thư mục con; `validator_report_html` GTFS không có trên đĩa; manifest OSM có 2 lớp status | Không chặn kỹ thuật nhưng gây khó audit | **Thấp** | Sửa manifest/tài liệu khi có nguồn xác nhận; lượt này không sửa manifest. |

## 6. Dataset nào sẵn sàng / cần thêm điều kiện

- **Đã sẵn sàng về dữ liệu local:** OSM Hà Nội city-wide (PBF + GraphML + boundary, checksum/count khớp), GTFS Hà Nội 2018 AM/MD/PM (checksum khớp, validator 0 ERROR, nạp được normalize/build network).
- **Cần thêm điều kiện trước benchmark:**
  - N2 DIMACS: cần nguồn hợp lệ + 3 file weighted/coords + xác minh checksum/format/license. Hiện **BLOCKED**.
  - N2 OSM: cần compact CSR/weighted graph + query set + protocol đã khóa.
  - N3: cần môi trường OSRM (WSL2/container/build), profile pin version, cùng snapshot/query set.
  - N4: cần chọn period/service day lịch sử, normalized output + checksum, query set 1.000 truy vấn, CSA/harness.
- **Không có dataset nào được tuyên bố N2/N3/N4 đạt trong lượt này.**

## 7. Thông tin bàn giao cho Trí và Thành

### Cho Trí (benchmark harness / lõi)
- OSM city-wide sẵn dùng làm input: `data/processed/osm/hanoi-citywide.osm.pbf` (SHA-256 `8f264e40…e3e85`, 2.533.617 nodes / 496.593 ways / 5.023 relations) và GraphML trung gian `hanoi-citywide.graphml` (1.065.435 nodes / 2.256.523 directed edges, SHA-256 `a08a2daf…7e82d2`).
- DIMACS `engine/formats/dimacs.py` có `parse_gr`/`parse_co`; **chưa có file DIMACS local** — cần nguồn hợp lệ trước khi test parser trên dữ liệu thật. Ứng viên đã xác minh sự tồn tại: Wayback snapshot của host `diag.uniroma1.it` (`d.FLA` 2024-09-12, `co` 2024-09-13, `t.FLA` 2022-08-19 nghi truncated); cần chấp thuận trước khi tải. Header/arcs/weights/coords phải được validate theo Phase 8.2 bước 6.
- GTFS đã nạp được vào `normalize_gtfs` + `load_normalized_gtfs` + `build_transit_network` cho cả 3 archive; numbers connections AM 97.093 / MD 217.453 / PM 107.022; thiếu `calendar_dates`/`shapes`/`transfers`, feed chỉ lịch sử 2018.
- Chưa có query set/seed, warm-up/repeat, timeout — chờ chốt với methodology Task 8.1; không tự chạy benchmark chính thức trước khi khóa.
- Graph sản phẩm Hòa Lạc vẫn 0 cạnh `allowed` (access toàn bộ `unknown`); không dùng cho routing benchmark cho tới khi có bằng chứng access.

### Cho Thành (methodology / API / tổng hợp báo cáo)
- Trạng thái N2: OSM ready, **DIMACS BLOCKED**; không thể coi N2 đủ điều kiện chạy tới khi có DIMACS weighted hợp lệ.
- Trạng thái N3: **BLOCKED môi trường** (không OSRM/Docker/WSL/compiler); cần quyết định provision (WSL2 build hoặc container) và ngân sách dung lượng ~≥ 5 GB; OSRM không có profile motorcycle built-in.
- Trạng thái N4: dữ liệu lịch sử 2018 ready (3 archive, checksum khớp), nhưng cần chốt period/service day + query set + harness.
- R8 hardware/runtime đã ghi trong §4.2; cần khóa lại chính thức khi có môi trường benchmark cuối (CPU/RAM/OS/compiler/commit/graph snapshot).
- Đề nghị Task 8.1 chốt rõ protocol/seed/timeout/warm-up trước khi Trí chạy harness; báo cáo này **không** chốt thay các tham số đó.
- Metadata cần lưu ý khi tổng hợp báo cáo: GTFS phải ghi "historical 2018 snapshot, not current 2026 service"; DIMACS manifest hiện `blocked_source_not_found`, URL travel-time cần sửa thành `data/USA-road-t/USA-road-t.FLA.gr.gz` khi có nguồn xác nhận; `validator_report_html` GTFS không có trên đĩa.
- Nguồn DIMACS: site chính thức 404 từ ~05/11/2026 (còn 200 ở capture 2026-10-20); nguồn khả dụng duy nhất đã xác minh là official Wayback archive (d/co capture 2024 khớp cỡ; t.FLA capture 2022 nghi truncated). Cần quyết định chấp thuận nguồn trước khi tải/validate và bỏ `BLOCKED`.
