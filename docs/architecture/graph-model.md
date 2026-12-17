# Mô hình đồ thị đa phương tiện (Phase 3)

> **Trạng thái:** Triển khai Phase 3 (3.1, 3.3, 3.4) — phần Trí; chờ nghiệm thu cùng 3.2/3.5.
> **Phạm vi:** Mạng đường hiện trạng khu đô thị ĐHQGHN tại Hòa Lạc; không trộn với OSM Hà Nội city-wide, DIMACS hay GTFS.
> **Mã nguồn:** `engine/graph/model.py`, `engine/graph/build.py`, `engine/graph/access/policy.py`, `engine/graph/weights/model.py`, `engine/graph/transit/model.py`, `engine/graph/packaging.py`.
> **Fixture:** `tests/fixtures/graph/model-cases.json`, `tests/fixtures/graph/access-cases.json`, `tests/fixtures/graph/weights-cases.json`, `tests/fixtures/graph/gtfs/`.

## 1. Node, POI và virtual snap node

| Thực thể | Vai trò | Có trong `Graph.nodes`? | Khoá/ID ví dụ |
|---|---|---|---|
| `Node` | Giao cắt hợp lệ, endpoint, access point hoặc connector | Có | `osm:node/123` |
| `POI` | Điểm quan tâm (thư viện, cổng, toà nhà) | **Không** — nằm trong `Graph.pois` | `poi:library` |
| `VirtualSnapNode` | Điểm snap ảo trên cạnh/node để nối POI/điểm bắt đầu; không phải nút đường | **Không** — nằm trong `Graph.virtual_snap_nodes` | `snap:way-1002-mid` |

Quy tắc:

1. `Node` có `id`, `(lon, lat)` WGS84, `kind` ∈ `intersection | endpoint | access_point | connector`, `layer` (số nguyên), `source_ref`, `evidence_status`, `snappable`.
2. `kind` được suy xác định từ dữ liệu nguồn: node thuộc từ >1 way là `intersection`; node nằm trong `barrier_nodes` là `access_point`; node đầu/cuối way là `endpoint`; còn lại là `connector`.
3. POI và virtual snap node có toạ độ + `source_ref` riêng, không được trùng ID với node/POI khác. `VirtualSnapNode.target_id` phải trỏ tới node hoặc edge đã tồn tại.
4. Toạ độ lưu `EPSG:4326`; mọi phép đo dài dùng `EPSG:32648` (UTM 48N), đơn vị mét, làm tròn milimét. Không trộn toạ độ WGS84 với UTM trong cùng trường.

## 2. Edge có hướng và thuộc tính

Mỗi đoạn giữa hai OSM node liên tiếp của một way nguồn sinh **hai cạnh có hướng độc lập**:

- `direction=+1` (forward): đi theo thứ tự node của way.
- `direction=-1` (backward): đi ngược thứ tự node; geometry bị đảo tương ứng.

Không dùng một cạnh vô hướng kèm cờ `oneway`; mọi hạn chế phương tiện/chiều nằm trong `edge.access[mode][direction]`. Nhờ vậy lỗi hoặc bằng chứng thiếu chỉ ảnh hưởng đúng mode × chiều đó.

Trường của `Edge`:

| Trường | Ý nghĩa |
|---|---|
| `id` | Khoá ổn định từ nguồn, ví dụ `osm:way/1001#seg/0:f` (f/b cho +1/-1) |
| `from_node`, `to_node` | Node đầu/cuối, bắt buộc tồn tại, khác nhau (không self-loop) |
| `geometry` | Chuỗi `(lon, lat)` WGS84 ≥ 2 điểm, điểm đầu tiên/cuối khớp node theo tolerance |
| `source_way_ids` | Tuple ID way nguồn (`osm:way/<id>`); đóng gói F1 hiện yêu cầu đúng 1 way/cạnh |
| `source_ref` | Tham chiếu đoạn nguồn `osm:way/<id>#seg/<n>` |
| `direction` | `+1` hoặc `-1` |
| `segment` | Chỉ số đoạn không âm trong way nguồn |
| `layer` | Tầng giao thông của **cạnh** (`bridge`/`layer` dương, `tunnel` âm) |
| `length_m` | Chiều dài UTM, hữu hạn, không âm, khớp geometry trong tolerance |
| `access` | Ánh xạ đủ 3 mode `foot`, `motorcycle`, `motorcar` → `AccessDecision` |
| `evidence_status` | Mức bằng chứng nguồn (`osm_only`, `unknown`, ...) |

Ghi chú tầng: `layer` của cạnh là nguồn chuẩn (dùng cho cầu vượt/hầm). `Node.layer` chỉ là giá trị tiện dụng = tầng lớn nhất trong các way tới node, nên node chung giữa đường dẫn và cầu không bị coi là lỗi khi lệch tầng. Cầu vượt và hầm không tự nối với đường bên dưới nếu không có node chung; việc tách/cắt giao cắt hình học thuộc 3.2 (`scripts/build_topology.py`).

## 3. Bất biến và kiểm tra (`validate_graph`)

`Graph.validate()` chạy các kiểm tra sau và ném `GraphInvariantError` nếu vi phạm:

1. `dataset_id` và `snapshot_id` không rỗng; `crs == "EPSG:4326"`; `schema_version` hợp lệ.
2. Mọi khoá dict khớp `id` của phần tử; ID/source_ref có tiền tố nguồn hợp lệ (`<prefix>:<rest>`), toạ độ hữu hạn trong miền WGS84.
3. Node kind/layer/snappable đúng kiểu; POI/virtual snap không trùng node hoặc trùng nhau; virtual snap trỏ tới node/edge tồn tại.
4. Mỗi cạnh: hai đầu tồn tại và khác nhau; `direction ∈ {+1, -1}`; `segment` nguyên không âm; `source_way_ids` không rỗng và đúng kiểu; geometry tuple ≥ 2 điểm hợp lệ.
5. Khoảng cách great-circle (haversine) từ node tới điểm đầu/cuối geometry ≤ `snap_tolerance_m` (mặc định **0.5 m**).
6. `length_m` hữu hạn, không âm và lệch chiều dài geometry UTM ≤ `length_tolerance_m` (mặc định **1.0 m**).
7. `access` phủ đúng 3 mode; mỗi `AccessDecision` đúng mode, đúng hướng của cạnh, có reason code đầu tiên không rỗng và state thuộc `allowed | prohibited | conditional | unknown`.
8. Way không thuộc hiện trạng (`construction`, `proposed`, `planned`, `abandoned`, `area=yes`, `provenance_status=planned_2019`, ...) bị loại trước khi dựng graph và ghi vào `dropped_ways` của kết quả build.

Fixture `model-cases.json` bao phủ: oneway, twoway, foot-only, barrier, overpass (`layer=1`), tunnel (`layer=-1`), way bị loại do construction/planned_2019/proposed, POI và virtual snap tách riêng.

## 4. Dựng graph từ inventory

`engine.graph.build.load_inventory_ways` đọc `data/derived/roads-inventory.csv`:

- `node_ids` và `geometry_wgs84` phải cùng độ dài và khớp 1:1 từng đỉnh.
- `raw_tags_json` được giữ nguyên làm bằng chứng; cột tag phẳng chỉ bổ sung khi raw tags chưa có, không ghi đè.
- `provenance_status` được đưa vào tags để policy loại `planned_2019`.
- `build_graph(..., verified_access=False)` là mặc định fail-closed: không có bằng chứng xác minh thì `allowed` bị hạ thành `unknown` (`EVIDENCE_UNVERIFIED`).

Output canonical của Phase 3 hiện dựng trực tiếp từ chuỗi node của way nguồn (chưa tách giao cắt hình học/cầu vượt/hầm). Khi 3.2 bàn giao topology đã tách, cùng mô hình `SourceWay`/`Edge` được tái sử dụng với `source_way_ids` ghi way gốc.

## 5. Trọng số tách biệt và F5

Module `engine/graph/weights/model.py`:

- `length_weight` = mét (UTM) — dùng cho mục tiêu `shortest`.
- `time_weight` = giây ước tính — dùng cho mục tiêu `fastest`.
- `compute_edge_weights` áp tốc độ nền theo mode (giả định chưa hiệu chuẩn, xem tài liệu access/weights) và cap theo `maxspeed` OSM nếu parse được; mọi trọng số phải hữu hạn, không âm.
- `TimeProfile` mô tả hệ số nhân thời gian đi theo thời điểm khởi hành (tuyến tính từng đoạn, chu kỳ 24h). `check_fifo` kiểm giải tích `A(t)=t+τ(t)` không giảm trên từng đoạn thẳng: `Δτ ≥ -Δspan`. Vi phạm được trả trong `FifoReport` và **không được dùng** cho time-dependent Dijkstra.
- Các tốc độ/hệ số là giả định mô hình, không phải số đo hay giao thông thời gian thực.

## 6. Đóng gói artifact (F1 + sidecar)

`engine.graph.packaging.package_graph` ghi vào `data/processed/graphs/`:

1. `hoa-lac-candidate.hrag`: toàn bộ node/cạnh canonical (F1 adjacency).
2. `hoa-lac-{foot,motorcycle,motorcar}.hrag`: profile chỉ gồm cạnh có `access[mode].state == allowed`.
3. `hoa-lac-{foot,motorcycle,motorcar}.hrw`: sidecar nhị phân little-endian `HRWG` version 1, mỗi cạnh một cặp `(length_weight, time_weight)` `float64` theo đúng thứ tự cạnh F1.
4. `manifest.json`: schema, dataset/snapshot, nguồn + SHA-256 inventory, counts, SHA-256/kích thước từng artifact và sidecar, danh sách way bị loại kèm lý do, thống kê access, speed/F5 profile và FIFO report.

`load_package` kiểm tra schema, tồn tại, kích thước, SHA-256, counts và số trọng số; `verify_reload` đối chiếu lại node/cạnh/hướng/nguồn/trọng số với graph trong bộ nhớ.

## 7. Transit model (F7)

`engine/graph/transit/model.py` tách khỏi graph đường:

- Đọc thư mục GTFS đã chuẩn hoá (`engine.formats.gtfs.normalize_gtfs`, các bảng `.txt`): `stops`, `routes`, `trips`, `stop_times`, `calendar`, tùy chọn `agency`, `calendar_dates`, `transfers`.
- Sắp `stop_times` theo `stop_sequence`, tạo `TransitConnection` `from_stop → to_stop` với `departure_sec`/`arrival_sec`, giữ `trip_id`, `route_id`, `service_id`, `source_refs`.
- `service_active_on` áp weekday + khoảng `start_date..end_date` của `calendar` và ngoại lệ `calendar_dates` (type 1 thêm, type 2 bỏ).
- `build_transfer_model` tạo walk link stop–stop và road node–stop trong bán kính `max_walk_m`; hiện dùng khoảng cách thẳng haversine với tốc độ đi bộ giả định, cần thay bằng đường đi thực tế khi tích hợp.
- GTFS World Bank Hà Nội 2018 là dữ liệu lịch sử, không phải lịch 2026; model được kiểm bằng fixture GTFS nhỏ trong `tests/fixtures/graph/gtfs/`.

## 8. Giới hạn đã biết

- Toàn bộ 899 way trong `roads-inventory.csv` có `access_status=unknown` → profile định tuyến hiện rỗng (0 cạnh) cho cả 3 mode; cần bằng chứng xác minh theo way × mode × chiều.
- Chưa có tách giao cắt hình học/cầu vượt/hầm (3.2) và chưa có dữ liệu barrier/entrance thực địa trong inventory.
- Tốc độ nền và hệ số F5 chưa hiệu chuẩn.
- Walk link GTFS đang là khoảng cách thẳng; GTFS hiện hành chưa có trong workspace.
