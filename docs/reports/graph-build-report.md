# Báo cáo build graph — Phase 3 (Hòa Lạc)

> **Nguồn sinh:** `python -m engine.graph.pipeline` (tự động từ `data/derived/roads-inventory.csv`).  
> **Phạm vi:** phần Trí — 3.1, 3.3, 3.4, 3.6 (mô hình đồ thị, access policy, weights, đóng gói, transit model).  
> **Cảnh báo dữ liệu:** mọi tốc độ/thời gian là **giả định mô hình chưa hiệu chuẩn**, không phải số đo hay traffic realtime.  
> **Cảnh báo access:** inventory hiện có `access_status=unknown` cho toàn bộ 899 way; pipeline fail-closed nên **0 cạnh được đưa vào profile định tuyến**. Đây là trạng thái chặn dữ liệu, không phải kết luận đường bị cấm.

## 1. Đầu vào và nguyên tắc dựng

- File nguồn: `data/derived/roads-inventory.csv` (SHA-256 `066bd9c732b86e739d107be4765fc6d9307e6c98454351dedc95d1c67edf2952`, 899 way).
- Chỉ giữ way thuộc hiện trạng: loại `highway=construction/proposed/planned/abandoned/...`, `area=yes`, `provenance_status=planned_2019`.
- Mỗi đoạn giữa hai OSM node liên tiếp sinh **2 cạnh có hướng độc lập** (`+1` và `-1`); oneway/access nằm trong quyết định theo từng mode và hướng, không ẩn trong thuộc tính edge.
- Length tính trên `EPSG:32648` (UTM 48N), làm tròn tới milimét; geometry kiểm khớp node trong tolerance 0.5 m.
- Graph hiện dùng chuỗi node của way nguồn; tách giao cắt hình học/cầu vượt/hầm là deliverable 3.2 của Thịnh (`scripts/build_topology.py`) và chưa được gộp vào pipeline này.

## 2. Kết quả topology và lọc hiện trạng

- Node canonical: **4960**; cạnh có hướng: **10710**; POI (tách khỏi node): **0**; virtual snap node: **0**.
- Way bị loại khỏi graph hiện trạng: **16** HIGHWAY_NOT_CURRENT=16
- Phân bố layer của cạnh: layer 0: 10630 cạnh, layer 1: 80 cạnh

## 3. Access policy — allowed / prohibited / conditional / unknown

Quy tắc ưu tiên (cụ thể thắng tổng quát): `foot` → `access`; `motorcycle`/`motorcar` → tag riêng mode → `motor_vehicle` → `vehicle` → `access` → mặc định theo `highway`; sau đó xét `*:conditional`, `oneway`/`oneway:<mode>`/`junction=roundabout` và barrier. Chi tiết ở `docs/architecture/access-policy.md`.

### 3.1. Kết quả trên graph đã áp evidence gate (dùng cho profile định tuyến)

Tất cả dòng inventory có `access_status=unknown` nên `verified_access=False`: quyết định `allowed` theo tag bị hạ thành `unknown` với reason `EVIDENCE_UNVERIFIED`. Chỉ cạnh có `state=allowed` mới vào profile.

| Mode | allowed | prohibited | conditional | unknown | allowed_edges vào profile |
|---|---:|---:|---:|---:|---:|
| foot | 0 | 1974 | 0 | 8736 | 0 |
| motorcycle | 0 | 6621 | 22 | 4067 | 0 |
| motorcar | 0 | 6795 | 122 | 3793 | 0 |

### 3.2. Lý do hàng đầu trên cạnh canonical (đã gate)

| Mode | Top reason codes (số cạnh) |
|---|---|
| foot | `EVIDENCE_UNVERIFIED`=8736, `HIGHWAY_DEFAULT_PROHIBITED`=1974 |
| motorcycle | `HIGHWAY_DEFAULT_PROHIBITED`=5666, `EVIDENCE_UNVERIFIED`=4067, `ONEWAY_BLOCKS_DIRECTION`=955, `MOTOR_VEHICLE_CONDITIONAL`=22 |
| motorcar | `HIGHWAY_DEFAULT_PROHIBITED`=5666, `EVIDENCE_UNVERIFIED`=3793, `ONEWAY_BLOCKS_DIRECTION`=955, `MOTORCAR_PROHIBITED`=174, `MOTORCAR_CONDITIONAL`=100, `MOTOR_VEHICLE_CONDITIONAL`=22 |

### 3.3. Diễn giải tag thuần (chỉ tham khảo, KHÔNG phải quyền lưu thông và KHÔNG dùng định tuyến)

Bảng dưới bỏ evidence gate để thấy policy sẽ xếp loại ra sao nếu các way được xác minh; số đếm theo đoạn × hướng.

| Mode | allowed | prohibited | conditional | unknown | Top reason đầu tiên |
|---|---:|---:|---:|---:|---|
| foot | 8736 | 2134 | 0 | 0 | `HIGHWAY_DEFAULT_ALLOWED`=8692, `HIGHWAY_DEFAULT_PROHIBITED`=1974, `HIGHWAY_NOT_CURRENT`=160, `FOOT_ALLOWED`=44 |
| motorcycle | 4067 | 6781 | 22 | 0 | `HIGHWAY_DEFAULT_PROHIBITED`=5666, `HIGHWAY_DEFAULT_ALLOWED`=4067, `ONEWAY_BLOCKS_DIRECTION`=955, `HIGHWAY_NOT_CURRENT`=160 |
| motorcar | 3793 | 6955 | 122 | 0 | `HIGHWAY_DEFAULT_PROHIBITED`=5666, `HIGHWAY_DEFAULT_ALLOWED`=3793, `ONEWAY_BLOCKS_DIRECTION`=955, `MOTORCAR_PROHIBITED`=174 |

## 4. Artifact đã đóng gói (F1 adjacency + weights sidecar + manifest)

- Package schema: `phase3-graph-package-1`; graph schema: `phase3-graph-1`; access policy: `access-policy-v1`.
- Manifest: `data/processed/graphs/manifest.json`.

| Artifact | Vai trò | Nodes | Edges | Bytes | SHA-256 |
|---|---|---:|---:|---:|---|
| `hoa-lac-candidate.hrag` | candidate | 4960 | 10710 | 261647 | `f111c10305d1d843a8efed77b12c8c3324f9f32239fee75d8ce82e9a279658e2` |
| `hoa-lac-foot.hrag` | profile | 0 | 0 | 229 | `161eaf946f54d469d95c5c92fb9e3f0ad46ce032bc545f80d6606d3c7bb24138` |
| `hoa-lac-motorcycle.hrag` | profile | 0 | 0 | 235 | `aca13cc73da76337b92c9a9bb20897ba47c193fa365e343d68296d7af7ca9766` |
| `hoa-lac-motorcar.hrag` | profile | 0 | 0 | 233 | `496c875bf8f30f6d5d58b82621cca4be4c3be5ec3e8e0cdcaaaec8507aef02de` |

- Profile `foot`: trạng thái `no_allowed_edges`, 0 cạnh được phép.
- Profile `motorcycle`: trạng thái `no_allowed_edges`, 0 cạnh được phép.
- Profile `motorcar`: trạng thái `no_allowed_edges`, 0 cạnh được phép.

### 4.1. Trọng số, speed/time profile và FIFO (F5)

| Mode | Speed nền (km/h) | Nguồn/giả định | FIFO edges checked | FIFO violations | Giới hạn base time (s) |
|---|---:|---|---:|---:|---:|
| foot | 4.5 | HolaRoute phase-3 model assumption v1 — uncalibrated planning value; not measured speed and not real-time traffic | 10710 | 0 | không giới hạn |
| motorcycle | 30.0 | HolaRoute phase-3 model assumption v1 — uncalibrated planning value; not measured speed and not real-time traffic | 10710 | 0 | 5142.857 |
| motorcar | 25.0 | HolaRoute phase-3 model assumption v1 — uncalibrated planning value; not measured speed and not real-time traffic | 10710 | 0 | 5142.857 |

- `shortest` dùng `length_weight` (m); `fastest` dùng `time_weight` (s) từ speed profile có cap `maxspeed` OSM nếu parse được. Hai trọng số lưu riêng trong sidecar `.hrw`.
- F5 dùng travel-time factor tuyến tính theo thời điểm khởi hành (giả định khung 06:30–09:00, 15:30–18:30; không phải đo lường); FIFO được kiểm giải tích trên từng đoạn tuyến tính, không lấy mẫu rời rạc.
- Profile `foot` giữ factor phẳng 1.0; `motorcycle`/`motorcar` factor cao điểm 1.35 với ramps 30 phút.

### 4.2. Nạp lại và đối chiếu

- Pipeline gọi `load_package` + `verify_reload` trên thư mục vừa ghi: checksum, kích thước, thứ tự node/cạnh, hướng, source mapping và từng trọng số `(length_weight, time_weight)` khớp bản trong bộ nhớ (PASS).

## 5. Transit model (F7)

- Module `engine/graph/transit/`: đọc GTFS đã chuẩn hoá, sinh connections theo `stop_times` đã sort `stop_sequence`, giữ `service_id`/calendar/calendar_dates/timezone, transfers và walk links stop–stop / road node–stop (khoảng cách thẳng, giả định; ghi rõ giới hạn).
- Không đóng gói artifact GTFS Hòa Lạc/Hà Nội tại bước này vì zip thô World Bank 2018 không nằm trong workspace và bản thân feed là lịch sử 2018, không phải lịch hiện hành; model được kiểm bằng fixture GTFS trong test.

## 6. Hạn chế và việc còn lại

1. **Blocker access (high):** toàn bộ 899 way trong inventory vẫn `access_status=unknown`; cần evidence đã xác minh theo way × mode × direction trước khi bật route. Khi có, truyền `verified_access` theo bản ghi đã duyệt (hiện evaluator nhận cờ tổng; cần mở rộng theo từng way/direction ở bước tích hợp evidence).
2. **Topology 3.2 (high):** pipeline chưa tách tại giao cắt hình học/cầu vượt/hầm; các crossing không chung OSM node chưa nối; barrier node/entrance không có trong CSV inventory. Chờ `scripts/build_topology.py` của Thịnh để đầu vào canonical đầy đủ.
3. **Tốc độ (medium):** speed/F5 factors là giả định chưa hiệu chuẩn; cần số liệu khảo sát/nguồn trước khi công bố ETA.
4. **Transit (medium):** GTFS hiện có là lịch sử 2018 và chưa có zip trong workspace; walk links đang là khoảng cách thẳng, cần thay bằng đường đi bộ thực tế khi tích hợp.
5. **Barrier/conditional:** barrier/conditional được evaluator xử lý fail-closed (không vào default route) và đã test bằng fixture; dữ liệu hiện trường chưa có để áp dụng.

## 7. Kiểm thử và tái lập

```bash
python -m engine.graph.pipeline
pytest tests/test_phase3_graph_model.py tests/test_phase3_access.py tests/test_phase3_weights.py tests/test_phase3_transit.py tests/test_phase3_packaging.py
```

Fixtures: `tests/fixtures/graph/model-cases.json`, `tests/fixtures/graph/access-cases.json`, `tests/fixtures/graph/weights-cases.json`, `tests/fixtures/graph/gtfs/`.
