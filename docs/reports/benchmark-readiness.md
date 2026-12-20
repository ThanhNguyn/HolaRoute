# Benchmark readiness — N2/N3/N4 (Phase 4)

| | |
|---|---|
| **Nhánh** | `phase-4-thinh` tại `3afbfe9` (`chore(phase-4): activate phase 4 plan and align engine/routing paths`) |
| **Ngày khảo sát** | 20/12/2026 |
| **Phạm vi** | Rà soát dữ liệu và engine hiện có để chuẩn bị benchmark N2, N3, N4 |
| **Trạng thái** | Khảo sát tĩnh + kiểm tra checksum/test; **chưa** dựng harness, **chưa** chạy benchmark, **chưa** sửa thuật toán/dataset |

> Tài liệu này chỉ ghi nhận hiện trạng và blocker. Không có schema mới nào được chốt ở đây; các đề xuất trường dữ liệu là tạm thời, chờ chốt `docs/architecture/algorithm-contract.md` của Phase 4 (mục 4.1).

## 1. Kết luận nhanh

| Mã | Trạng thái sẵn sàng | Tóm tắt |
|---|---|---|
| **N2** | **BLOCKED** | OSM Hà Nội city-wide đã có PBF + GraphML trung gian, nhưng **thiếu DIMACS 9th FLA weighted** (nguồn chính thức trả 404), **chưa có graph CSR có trọng số** cho engine, **chưa có implementation** Dijkstra/bidirectional/ALT/CH, **chưa có C++20/CMake/harness** và query set. |
| **N3** | **BLOCKED** | Có OSM city-wide snapshot để dùng chung, nhưng **chưa có OSRM** (không có binary/Docker/WSL), **chưa có routing engine HolaRoute**, chưa có profile/restrictions đối chiếu, query set, quy trình preprocessing hay report so sánh. |
| **N4** | **PARTIAL → BLOCKED cho benchmark** | Có đủ 3 archive GTFS World Bank Hà Nội 2018 (checksum khớp, validator 0 ERROR), nhưng là dữ liệu lịch sử; chưa có GTFS đã chuẩn hóa trong workspace, **chưa có CSA**, **chưa có time-expanded Dijkstra oracle**, chưa có query set/harness. |

Kiểm chứng đã chạy trong lượt này:

- `pytest -q`: 160 test được collect, chạy hoàn tất 100% không lỗi (không thay đổi code).
- `python scripts/topology/check_algorithm_inputs.py`: **6/6 fixture PASS** (chỉ là checker/oracle fixture, không phải implementation `T1–T6` của sản phẩm).
- SHA-256 của các file dữ liệu chính đều khớp manifest hiện có (chi tiết §2).

**Ngoài phạm vi N2–N4 nhưng là blocker vận hành:** graph sản phẩm Hòa Lạc hiện có **0 cạnh `allowed`** cho cả 3 mode, nên bất kỳ benchmark/demo nào gọi routing trên graph sản phẩm sẽ trả `no_allowed_edges`, không có tuyến để đo.

## 2. Dataset hiện có và còn thiếu

### 2.1. Bảng tổng hợp

| Dataset | Vai trò | File thực tế trên đĩa | Checksum / metadata | Trạng thái |
|---|---|---|---|---|
| **OSM Việt Nam** (Geofabrik) | Raw nguồn để cắt Hà Nội | `data/raw/vietnam-261214.osm.pbf` — 335.709.472 B; `47.053.405` nodes / `4.823.133` ways / `28.148` relations | SHA-256 `b61c94ba…e8a33ae` khớp manifest `data/manifests/osm-hanoi-citywide.json`; ODbL 1.0; timestamp tới `2026-12-14T20:33:31Z` | **Có** (ngoài Git, `.gitignore`) |
| **OSM Hà Nội city-wide** | `F1` + benchmark `N2`, đầu vào so sánh `N3` | `data/processed/osm/hanoi-citywide.osm.pbf` — 23.358.093 B; `2.533.617` nodes / `496.593` ways / `5.023` relations; boundary `relation/1903516` | SHA-256 `8f264e40…e3e85` khớp manifest; boundary GeoJSON SHA-256 `2e48e2ae…877b1`; `validation` osmium check pass, `nodes_in_ways_missing=0` | **Có** (extract; ngoài Git) |
| **OSM Hà Nội — graph trung gian** | Đầu vào tiềm năng cho N2/N3 | `data/processed/osm/hanoi-citywide.graphml` — 828.454.695 B; `1.065.435` nodes / `2.256.523` directed edges / `207.831` unique ways | SHA-256 `a08a2daf…7e82d2` khớp manifest (`graph_import.status=imported`); OSMnx 2.2.0, `graph_from_pbf`, `network_type=all`, `simplify=false`, `retain_all=true` | **Có** — nhưng là GraphML trung gian, **chưa phải compact CSR/runtime graph của HolaRoute** |
| **OSM Hòa Lạc** | Sản phẩm | `data/derived/roads-inventory.csv` (899 ways; SHA-256 `066bd9c7…df2952`); `data/processed/graphs/hoa-lac-candidate.hrag` (`4.960` nodes / `10.710` directed edges) | Khớp `data/processed/graphs/manifest.json`; cả 3 profile `.hrag` rỗng (0 cạnh), `.hrw` chỉ 12 B header; toàn bộ access `unknown` | **Có graph** nhưng **chưa routable** (fail-closed) |
| **DIMACS 9th USA-road FLA (weighted)** | Benchmark `N2` (cỡ ~10^6 đỉnh) | **Không có file local** — thiếu `USA-road-d.FLA.gr.gz`, `USA-road-t.FLA.gr.gz`, `USA-road-d.FLA.co.gz` | Manifest `data/manifests/dimacs-usa-road-d-fla.json`: `status=blocked_source_not_found`, `license=not_verified_from_reachable_source`, mọi `sha256=null`; kỳ vọng `1.070.376` nodes / `2.712.798` arcs | **THIẾU / BLOCKED** |
| **GTFS Hà Nội (World Bank, 2018)** | `F7` + benchmark `N4` (lịch sử) | `data/raw/gtfs/hanoi_gtfs_{am,md,pm}.zip` và thư mục giải nén `hanoi_gtfs_{am,md,pm}/` | 3 ZIP khớp SHA-256 manifest (`94830C2E…46B8`, `540375BC…0785`, `B71A8ADA…1249`); CC BY 4.0; timezone `Asia/Ho_Chi_Minh` | **Có** 3 archive; **không phải lịch hiện hành** |

### 2.2. Chi tiết OSM Hà Nội city-wide

- Manifest `data/manifests/osm-hanoi-citywide.json` có: `source_id`, `source_url`, snapshot nguồn, boundary id/tags/bbox, chiến lược cắt (`complete_ways`, không buffer), tool versions, `output` counts + SHA-256, `validation`, `known_gaps`, `graph_import` (phương pháp OSMnx, tham số, counts, output checksum, limitations).
- **Đã có:** PBF đã cắt (dùng được làm snapshot chung N3/N2), GraphML sơ bộ có thuộc tính OSM (`length`, `access`, `highway`, `oneway`, `maxspeed`, …).
- **Còn thiếu cho N2/N3:**
  - Compact adjacency + trọng số dạng `.hrag`/`.hrw` hoặc CSR cho native engine; hiện mới có GraphML 828 MB.
  - Weighted graph với semantics đã chốt (mode/objective, đơn vị, tie-break, access profile cho benchmark). `graph_import.limitations` tự ghi rõ đây là đường OSMnx `network_type=all`, không phải access evaluator 3 mode của HolaRoute, và GraphML không phải runtime format cuối.
- **Metadata:** khá đầy đủ; chỉ có điểm nhỏ là top-level `status="extracted"` trong khi `graph_import.status="imported"` (đọc theo 2 lớp, không mâu thuẫn nếu hiểu ngữ cảnh, nhưng dễ gây nhầm).

### 2.3. Chi tiết DIMACS 9th FLA

- Không có thư mục/file DIMACS nào trong `data/`.
- Kiểm tra lại ngày 20/12/2026: trang chính thức `https://www.diag.uniroma1.it/~challenge9/download.shtml` trả **404**; các biến thể `http`, không `www`, không `~` cũng 404; URL file distance `.../~challenge9/data/USA-road-d/USA-road-d.FLA.gr.gz` trả **404**.
- **Lỗi metadata phát hiện thêm:** manifest ghi URL test cho file travel-time là `.../~challenge9/data/USA-road-d/USA-road-t.FLA.gr.gz`. Đối chiếu bản lưu Wayback 2017 của trang DIMACS, ba đường dẫn chuẩn là `data/USA-road-d/USA-road-d.FLA.gr.gz`, `data/USA-road-t/USA-road-t.FLA.gr.gz`, `data/USA-road-d/USA-road-d.FLA.co.gz`. Như vậy URL travel-time trong manifest nhiều khả năng sai thư mục con (`USA-road-d` thay vì `USA-road-t`); cần sửa khi có nguồn chính thức hoạt động trở lại.
- **Không thay thế bằng:** KONECT `dimacs9-FLA` (unweighted) hay SNAP `roadNet-*` (không có weighted route / undirected) — manifest và đề cương đã ghi rõ không tương đương DIMACS weighted.

### 2.4. Chi tiết GTFS Hà Nội (World Bank)

- 3 gói AM/MD/PM là 3 archive riêng, không phải bản trùng:
  - `stops`: 7.670 (cả 3); `routes`: 224 (cả 3); `trips`: AM 3.024 / MD 6.713 / PM 3.301; `stop_times` (đếm trực tiếp): AM 100.117 / MD 224.166 / PM 110.323.
  - `calendar.txt`: service `FULLW`, chạy tất cả các ngày trong tuần, `20180101`–`20181231`.
  - Cả 3 archive đều **thiếu** `calendar_dates.txt`, `shapes.txt`, `transfers.txt` (các bảng optional trong model hiện tại).
  - Validator 9.0.1: exit code 0, **0 ERROR**, còn warning: AM 10 loại/19.782 lần; MD 8 loại/22.206 lần; PM 8 loại/18.651 lần.
  - Báo cáo JSON có tại `data/reports/gtfs-validator/{am,md,pm}/{report.json,system_errors.json}`. Manifest có trường `validator_report_html` trỏ `report.html` nhưng **file này không có trên đĩa/không tracked** (phù hợp quy ước không commit `report.html` sinh tự động; chỉ cần biết khi tái tạo).
- **Chưa có** thư mục GTFS đã chuẩn hóa (output của `engine.formats.gtfs.normalize_gtfs`) trong `data/processed/`.
- **Chưa xác minh coverage Hòa Lạc:** kiểm tra thô theo hộp `lat 21.005 ± 0.15`, `lon 105.510 ± 0.15` thấy 455 stop/archive, nhưng đây chỉ là kiểm tra hình học thô, không chứng minh feed phục vụ tuyến Hòa Lạc, không thay thế kiểm kê tuyến.
- **Bản chất dữ liệu:** lịch sử 2018, không đại diện vận tải Hà Nội 2026; mọi output N4/F7 phải ghi rõ "historical snapshot".

### 2.5. Checksum đã kiểm lại (20/12/2026)

Các file sau đọc hash thực tế và **khớp** giá trị trong manifest (rút gọn 16 ký tự đầu):

| File | Kết quả |
|---|---|
| `data/raw/vietnam-261214.osm.pbf` | `b61c94ba2913d718…` OK |
| `data/processed/osm/hanoi-citywide.osm.pbf` | `8f264e408b2c541e…` OK |
| `data/processed/osm/hanoi-citywide.graphml` | `a08a2daf233358db…` OK |
| `data/raw/gtfs/hanoi_gtfs_am.zip` | `94830c2e6b9e1c02…` OK |
| `data/raw/gtfs/hanoi_gtfs_md.zip` | `540375bc909a708d…` OK |
| `data/raw/gtfs/hanoi_gtfs_pm.zip` | `b71a8ada4eddf39b…` OK |
| `data/derived/roads-inventory.csv` | `066bd9c732b86e73…` OK |
| `data/processed/graphs/hoa-lac-{candidate,foot,motorcycle,motorcar}.hrag` + `.hrw` | tất cả OK (7/7 artifact) |

**Chưa có checksum cho:** DIMACS (chưa có file), GTFS đã chuẩn hóa (chưa tạo), graph city-wide compact của HolaRoute (chưa tạo).

## 3. Thuật toán và interface hiện có

### 3.1. Trạng thái thuật toán

| Thuật toán | Yêu cầu | Hiện trạng trong `engine/` | Ghi chú |
|---|---|---|---|
| Dijkstra | T1 (4.2) + oracle | **Chưa có implementation sản phẩm** | Chỉ có Dijkstra trong `scripts/topology/check_algorithm_inputs.py` để check fixture — script tự ghi rõ "KHÔNG cài thuật toán của sản phẩm". |
| A* | T2 (4.3) | **Chưa có** | Fixture `t2_astar.json` + oracle trong checker. |
| Bidirectional Dijkstra, ALT, CH | T3 (4.5, bắt buộc, không phải mở rộng) | **Chưa có** | Fixture `t3_hierarchical.json` mới kiểm tra rank/shortcut/lower bound của dữ liệu mẫu; chưa có code tìm kiếm. |
| Time-dependent Dijkstra | T4 (4.7) | **Chưa có** | Đã có `TimeProfile` + `check_fifo`/`fifo_limit_report` làm nền. |
| Yen k-shortest | T5 (4.8) | **Chưa có** | Fixture `t5_yen.json`. |
| CSA/RAPTOR | T6 (4.9) | **Chưa có** | Đã có `TransitNetwork`/`TransferModel` làm input; chưa có CSA. |
| Lean 4 `M6` | T2 theorem | **Chưa có** | Không có `docs/proofs/`, `lean` trong repo. |

- Không có thư mục `engine/routing/` (commit `3afbfe9` chỉ sửa tài liệu để "align engine/routing paths"; code chưa tồn tại).
- Không có `docs/architecture/algorithm-contract.md`, `docs/proofs/*`, `benchmarks/`, `api/`, `web/` trong repo hiện tại.
- `tests/fixtures/routing/t1..t6.json` và `scripts/topology/check_algorithm_inputs.py` là nền kiểm thử đầu vào; **không thể dùng làm engine benchmark**.

### 3.2. Cách nạp graph hiện tại

**A. Graph sản phẩm Hòa Lạc (Phase 3 package):**

```python
from engine.graph.packaging import load_package

pkg = load_package("data/processed/graphs")
# pkg.manifest -> dict manifest.json
# pkg.candidate -> AdjacencyGraph (toàn bộ cạnh)
# pkg.profiles["foot" | "motorcycle" | "motorcar"] -> ProfileData
#   .graph  -> AdjacencyGraph (cạnh allowed)
#   .weights -> tuple[(length_weight, time_weight), ...] theo đúng thứ tự .graph.edges
```

- `load_package` kiểm tra schema, tồn tại, kích thước, SHA-256, node/edge counts và số trọng số trước khi trả package.
- `AdjacencyGraph` (`engine/formats/adjacency.py`, format `HRAG` v1): CSR `offsets`, `node_ids` (OSM node ID), `edges` (`DirectedEdge(from_node, to_node, way_id, direction, segment)` với from/to là OSM node ID); `neighbors(node_id)` trả tuple `DirectedEdge`; thứ tự cạnh deterministic theo `(source index, target index, way_id, direction, segment)`.
- `.hrw` (`HRWG` v1): sidecar little-endian, mỗi cạnh một cặp `float64 (length_weight, time_weight)`; **file `.hrag` không chứa trọng số**, phải ghép cặp theo index với `.hrw`.
- Hiện trạng: `profiles[mode].graph.edges` rỗng (0 cạnh) vì toàn bộ access `unknown` → không có dữ liệu để benchmark route trên graph sản phẩm.

**B. OSM Hà Nội city-wide:**

- Chỉ có `data/processed/osm/hanoi-citywide.graphml` (OSMnx `MultiDiGraph`). Muốn đọc phải dùng `osmnx`/`networkx` 3.7; không có `load_package`, không có `.hrag/.hrw`, không có access profile 3 mode.
- Manifest đã ghi rõ GraphML là intermediate; cần chuyển sang CSR/adjacency + trọng số trước khi benchmark nghiêm túc.

**C. DIMACS:**

- `engine/formats/dimacs.py` có `parse_gr(path)` → `DimacsGraph(problem, node_count, arc_count, arcs=(DimacsArc(source, target, weight), ...))` (1-based node ID, weight integer giữ nguyên đơn vị gốc, validate header `p sp`, đủ số cung, node trong range, weight ≥ 0, hỗ trợ `.gz`).
- `parse_co(path)` → `DimacsCoordinates` để đọc tọa độ kèm.
- **Chưa có** conversion sang `AdjacencyGraph`/CSR trọng số dùng chung, chưa có loader nào gói DIMACS cho benchmark.

**D. GTFS:**

```python
from engine.formats.gtfs import normalize_gtfs
from engine.graph.transit.model import (
    load_normalized_gtfs, build_transit_network, build_transfer_model,
)

summary = normalize_gtfs("data/raw/gtfs/hanoi_gtfs_md.zip", "<output_dir>")
tables = load_normalized_gtfs("<output_dir>")
network = build_transit_network(tables, feed_id="worldbank-hanoi-gtfs-md", timezone="Asia/Ho_Chi_Minh")
model = build_transfer_model(network, road_nodes=..., max_walk_m=..., foot_speed_mps=...)
```

- `normalize_gtfs`: đọc zip hoặc thư mục, kiểm tra bảng/cột bắt buộc, thêm `arrival_sec`/`departure_sec`, ghi CSV `.txt` deterministic.
- `build_transit_network`: tạo `TransitNetwork` gồm `stops`, `connections` (giữ `trip_id`, `route_id`, `service_id`, `departure_sec`, `arrival_sec`, `source_refs`), `calendars`, `exceptions`, `transfers`, `trips`, `routes`, `warnings`; có `validate()`, `service_active_on(service_id, date)`, `stats()`.
- `build_transfer_model`: tạo `TransferModel` với `stop_walk_links` + `access_links` (hiện tính bằng haversine thẳng, `basis="straight_line_haversine"`), `transfer_duration_s`, `nearby_stops`.
- **Chưa có** hàm CSA/earliest-arrival; `TransitNetwork` mới là input cho Phase 4.

### 3.3. Trọng số và điều kiện FIFO hiện có

- `engine/graph/weights/model.py`:
  - `SPEED_PROFILES`: foot 4.5 km/h, motorcycle 30 km/h, motorcar 25 km/h — nhãn rõ là **giả định chưa hiệu chuẩn**, không phải traffic thực.
  - `compute_edge_weights(edge_id, length_m, mode, maxspeed_tag=...)` → `EdgeWeights(length_weight, time_weight, speed_kmh_used, speed_source, maxspeed_cap_kmh)`; `maxspeed` OSM chỉ cap xuống, không tăng; `objective_weight` chọn `length` cho `shortest`, `time` cho `fastest`.
  - `TimeProfile`: hệ số nhân tuyến tính từng đoạn, chu kỳ 24h; `travel_time_s`, `arrival_time_s`; `check_fifo`/`fifo_limit_report` kiểm giải tích `A(t)=t+τ(t)` không giảm (Δτ ≥ −Δspan).
- Đây là các khối dùng được ngay cho benchmark weights/F5, nhưng **chưa có code tìm đường nào dùng chúng**.

### 3.4. Interface benchmark có thể dùng / còn thiếu

**Dùng được ngay:**

- `AdjacencyGraph` + `DirectedEdge` + `HRAG`/`HRWG` sidecar (nếu tự dựng lớp graph có trọng số theo index).
- `DimacsGraph`/`DimacsArc`/`DimacsCoordinates` từ parser DIMACS.
- `TransitNetwork`/`TransitConnection`/`TransferModel` từ GTFS model.
- `TimeProfile`/`SpeedProfile`/`check_fifo`, `graph`/`weights` manifest.
- `tests/fixtures/routing/*.json` làm fixture đối chiếu ban đầu.

**Còn thiếu (phải có trước khi viết harness):**

- Implementation `T1–T6` + API routing thống nhất (input graph version, source, target, mode, objective, options; output status, path, cost, stats, algorithm) — hiện chưa có `algorithm-contract.md`.
- Schema/format query set và kết quả đo thống nhất (chỉ đề xuất tạm thời ở §5, chưa chốt).
- Loader/CSR cho graph city-wide + DIMACS; native engine C++20/CMake; benchmark harness `benchmarks/`.
- Công cụ ngoài: OSRM (N3), GTFS normalized directory (N4).

## 4. Blocker cần giải quyết

| # | Blocker | Ảnh hưởng | Đề xuất xử lý |
|---|---|---|---|
| B1 | **Chưa có implementation routing nào trong `engine/`** | Chặn N2, N3, N4 (và cả N1) | Ưu tiên Phase 4.1: chốt `docs/architecture/algorithm-contract.md` + contract tests; sau đó cài `T1–T6` (Python reference trước, C++20 native cho N2). Không dựng harness khi chưa có contract/API. |
| B2 | **Thiếu DIMACS 9th FLA weighted, nguồn 404, license chưa xác minh** | Chặn N2 (đề yêu cầu cả OSM city-wide **và** DIMACS ~10^6 đỉnh) | Giữ `blocked_source_not_found`; nhờ giảng viên/nhóm chỉ nguồn mirror/official archive được phép; tải đủ `.gr` (distance), `.gr` (travel-time), `.co` khi có nguồn, ghi SHA-256, validate header/arcs/range/weight ≥ 0/coords trước khi dùng. Sửa URL travel-time trong manifest khi xác minh lại. Không dùng KONECT/SNAP thay thế. |
| B3 | **OSM city-wide chưa có graph runtime có trọng số** | Chặn N2, N3 (cần cùng graph/weights cho Dijkstra/bidirectional/ALT/CH và so sánh OSRM) | Tạo bước chuyển PBF/GraphML → CSR/`.hrag` + weights có manifest, ghi rõ profile/weight semantics, tie-break, kiểm tra counts; tách khỏi dataset Hòa Lạc. Ghi nhận đây là **benchmark graph**, không tự suy `unknown` → `allowed`. |
| B4 | **Graph sản phẩm Hòa Lạc có 0 cạnh allowed** | Không chặn trực tiếp N2/N3/N4 (dùng city-wide/DIMACS/GTFS) nhưng chặn mọi benchmark/demo dùng graph sản phẩm | Giữ fail-closed; tách rõ benchmark profile (nếu được phép) khỏi graph sản phẩm; tiếp tục thu bằng chứng access theo kế hoạch Phase 1/3; không sửa access để benchmark dễ hơn. |
| B5 | **Chưa có benchmark harness, query set, methodology, raw result** | Chặn cả N2/N3/N4 | Làm Phase 8.1 trước: chốt `benchmark-methodology.md`, seed/query tiers, warm-up/repeat/timeout, raw output; sau đó mới viết `benchmarks/run.*`. Chưa chạy benchmark trong task này. |
| B6 | **Môi trường chưa đủ cho N2/N3:** không có `cmake`/`g++`/`cl`/`make`; không có `docker`/`osrm-routed`/`osrm-extract`; máy hiện tại Windows, 8 logical CPU, ~23,7 GB RAM (chưa phải môi trường benchmark khóa) | Chặn N2 (C++20 native) và N3 (OSRM) | Provision toolchain C++20/CMake + container/WSL/Linux cho OSRM; cài/pin phiên bản; khóa CPU/RAM/OS/compiler/commit vào manifest môi trường trước khi đo. |
| B7 | **GTFS N4 chưa sẵn sàng cho benchmark:** chưa normalize, thiếu `calendar_dates`/`shapes`/`transfers`, feed chỉ lịch sử 2018, 3 archive AM/MD/PM; chưa chọn phạm vi query | Chặn N4 | Chạy `normalize_gtfs` cho archive được chọn và lưu checksum output; chốt semantics service day/period, timezone, giờ >24:00, transfer/footpath; cài CSA + oracle time-expanded Dijkstra; nếu cần F7 hiện hành thì tìm feed mới có license rõ và validate lại. |
| B8 | **Lệch nhỏ metadata:** URL travel-time DIMACS sai thư mục con; `validator_report_html` trong manifest GTFS không tồn tại trên đĩa; manifest citywide có `status=extracted` và `graph_import.status=imported` | Không chặn kỹ thuật nhưng gây khó tái lập/audit | Sửa manifest/tài liệu ở task riêng khi có nguồn xác nhận; không tạo/sửa schema mới ở task này. |

## 5. Kế hoạch chuẩn bị cho từng N2, N3, N4

> Thứ tự ưu tiên chung: B1 (contract + thuật toán) → dữ liệu/CSR (B2/B3/B7) → môi trường (B6) → harness/query set (B5) → chạy và báo cáo.

### 5.1. N2 — benchmark quy mô lớn

**Điều kiện tiên quyết:**

1. Contract routing (Phase 4.1) + implementation Dijkstra, bidirectional Dijkstra, ALT, CH (Phase 4.2/4.5) trên Python reference; C++20 native cho Dijkstra/bidirectional/ALT/CH.
2. DIMACS 9th FLA weighted: giải quyết B2, tải đủ 3 file khi có nguồn được phép, lưu SHA-256 + manifest; validate bằng `engine/formats/dimacs.py` (sau khi bổ sung loader CSR).
3. OSM city-wide: build CSR/weighted graph từ `hanoi-citywide.osm.pbf` hoặc GraphML; chốt rõ graph/weights/profile dùng cho benchmark; giữ manifest riêng khỏi Hòa Lạc.
4. Query set cố định cho từng dataset: seed, phân tầng gần/xa, reachable/unreachable, component nhỏ/lớn; tách node/arc ID và đơn vị.
5. Môi trường đo khóa: CPU/RAM/OS/compiler/flags/commit; native harness chạy ngoài HTTP/API.

**Việc cần làm để đo:**

- Correctness trước hiệu năng: mọi thuật toán phải khớp cost với Dijkstra trên cùng graph/query; sai cost là fail.
- Đo riêng: graph load, CH/ALT preprocessing, query latency (warm-up + nhiều lần, median/p95), memory, index size, settled nodes/relaxed edges.
- Đối chiếu ngưỡng đề: CH preprocessing < 15 phút, median query < 5 ms, nhanh hơn Dijkstra một chiều ≥ 100× — **là mục tiêu cần đo**, chưa cam kết đạt.
- Ghi chú giới hạn DIMACS (dữ liệu lịch sử, cảnh báo gap highway/bridge) và khác biệt semantics OSM vs DIMACS; không so sánh trực tiếp latency giữa hai dataset khác semantics.

**Đầu ra dự kiến:** `docs/reports/algorithm-benchmark-initial.md` (Phase 4.5), `docs/reports/benchmark-methodology.md` (Phase 8.1), manifest dataset + query set, raw results; chưa tạo trong task này.

### 5.2. N3 — so sánh OSRM

**Điều kiện tiên quyết:**

1. Có routing engine HolaRoute trên **cùng** OSM snapshot (`data/processed/osm/hanoi-citywide.osm.pbf`, SHA-256 `8f264e40…e3e85`).
2. Provision OSRM (bản pin version, Linux container/WSL/VM) + `osrm-extract`/`osrm-partition`/`osrm-customize`/`osrm-contract`/`osrm-routed`; không có sẵn trong môi trường hiện tại.
3. Chốt cặp mode so sánh công bằng: ví dụ `motorcar` ↔ OSRM car, `foot` ↔ OSRM foot; **motorcycle không có profile OSRM built-in** nên phải tự xây profile hoặc ghi rõ không so sánh trực tiếp.
4. Cùng query set (OD pairs, seed) và cùng quy ước snapping/đơn vị; lưu raw response/route geometry.

**Việc cần làm để đo:**

- Chạy OSRM trên cùng snapshot, ghi preprocessing time (extract/contract hoặc MLD), query time, route length; chạy HolaRoute trên graph tương ứng, ghi preprocessing/query/route length.
- So sánh route length và query time theo cùng query set; phân tích khác biệt do profile tốc độ, turn restrictions/oneway, access tags, snapping, weight model — không kết luận "nhanh/chậm hơn" khi profile khác semantics.
- Ghi rõ license/attribution OSM + OSRM và giới hạn dữ liệu.

**Đầu ra dự kiến:** báo cáo so sánh N3 + raw results + manifest môi trường; nằm trong Phase 8.3.

### 5.3. N4 — benchmark GTFS

**Điều kiện tiên quyết:**

1. Chọn archive/period và service day lịch sử (2018) rõ ràng; nếu dùng cả AM/MD/PM thì định nghĩa cách chọn/ghép, không trộn lịch hiện hành.
2. Chạy `normalize_gtfs` cho archive đã chọn, lưu output + checksum; ghi rõ thiếu `calendar_dates`/`shapes`/`transfers`.
3. Cài CSA (T6) và **time-expanded Dijkstra oracle** dùng cùng semantics: service calendar, timezone, giờ > 24:00, transfer time, footpath (hiện model dùng haversine thẳng — phải ghi rõ giả định hoặc thay bằng walking network).
4. Query set ≥ 10^3 truy vấn có seed: stop/node nguồn–đích, departure time trong ngày dịch vụ; phân tầng chuyến trực tiếp/chuyển tuyến/không có service/cuối ngày.

**Việc cần làm để đo:**

- Chạy CSA và time-expanded Dijkstra trên cùng bộ query; so sánh earliest arrival + itinerary (chặng đi bộ, xe buýt, transfer); mọi mismatch phải phân loại nguyên nhân.
- Ghi rõ dữ liệu lịch sử 2018, không trình bày như lịch 2026; nếu muốn F7/demo hiện hành phải có feed mới được xác minh riêng.
- Ghi rõ coverage Hòa Lạc chỉ được kiểm tra thô, chưa xác minh tuyến; không suy diễn coverage từ 455 stop trong hộp.

**Đầu ra dự kiến:** `docs/reports/gtfs-benchmark.md` (hoặc mục trong báo cáo Phase 8) + query set + differential report; Phase 7/8.

### 5.4. Thứ tự task tiếp theo đề xuất

1. **Trí (Phase 4.1 + 4.2/4.5):** viết `docs/architecture/algorithm-contract.md` + contract tests; cài Dijkstra/bidirectional/ALT/CH (Python reference) và bộ test đối chiếu fixture; sau đó C++20 native + build.
2. **Thịnh + Thành:** chốt nguồn DIMACS weighted (B2), sửa metadata URL; provision toolchain/OSRM (B6); tạo CSR/weighted graph cho city-wide (B3) kèm manifest.
3. **Thịnh:** chạy `normalize_gtfs` cho archive GTFS được chọn, lưu checksum; chốt phạm vi query/historical day (B7).
4. **Thành/Trí:** viết `docs/reports/benchmark-methodology.md` (8.1) và harness sau khi có contract/engine; đưa B5 ra khỏi đường găng.

## 6. Giới hạn của lượt khảo sát

- Không tải, không thay thế, không sửa bất kỳ dataset, manifest hay thuật toán nào; không commit/push.
- Không dựng harness, không viết schema mới, không chạy benchmark chính thức, không cài OSRM/C++ toolchain.
- Các kết luận về hiệu năng/ngưỡng N2 chỉ là mục tiêu trong đề, **chưa có số đo** trong lượt này.
- Đã kiểm tra thực tế: checksum các file nêu ở §2.5; trạng thái HTTP của nguồn DIMACS (404); chạy `pytest` và `check_algorithm_inputs.py`; đọc manifest/engine/docs. Các số liệu không nêu nguồn khác đều lấy trực tiếp từ manifest/report trong repo.
