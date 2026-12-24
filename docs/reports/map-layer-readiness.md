# Audit dữ liệu bản đồ — chuẩn bị Phase 6

> **Ngày audit:** 24/12/2026  
> **Phạm vi:** chỉ đọc và đối chiếu dữ liệu hiện có; **không** sửa dữ liệu nguồn, **không** tạo GeoJSON/script xuất dữ liệu, **không** sửa `api/`, `engine/`, `web/`.  
> **Phương pháp:** đọc JSON/CSV, đối chiếu tập ID, kiểm tra hình học/CRS bằng Shapely trên dữ liệu hiện có; đối chiếu kế hoạch [`phase-06-giao-dien-ban-do.md`](../ke-hoach/phase-06-giao-dien-ban-do.md), [`api-contract.md`](../architecture/api-contract.md), [`crs-and-geometry.md`](../architecture/crs-and-geometry.md), [`data-quality-report.md`](data-quality-report.md), [`access-decisions.md`](access-decisions.md).

## 1. Kết luận nhanh

- Dữ liệu đủ để dựng bản đồ Phase 6 ở mức **tham chiếu/phạm vi**: boundary core, buffer candidate có nhãn tạm tính, lớp đường, 87 POI, 1.704 barrier đều đọc được và có ID ổn định.
- **Không có đường nào được xác nhận quyền đi**: toàn bộ 5.394 dòng `access-decisions.csv` đều `decision=unknown`, `review_status=pending`, `evidence_status=osm_only`. API `/route` trên Hòa Lạc thật trả `no_allowed_edges` / `EVIDENCE_UNVERIFIED`. UI phải hiển thị đúng trạng thái này, không tô màu "được phép".
- **Không được coi buffer candidate là ranh giới chính thức**: buffer chỉ là corridor tạm tính 15 m quanh 10 way được review giữ lại (gate 3/gate 4), `status=provisional_not_for_final_use`, `final_boundary=false`, `access_rights_inferred=false`.
- Đối chiếu ID cần **chuẩn hóa tiền tố**: `hoa-lac-valid.geojson` và topology dùng `way/<id>`, còn `roads-inventory.csv` / `access-decisions.csv` dùng số `<id>` trần. Sau chuẩn hóa, 899 way của inventory/access khớp hoàn toàn với 899 way core trong valid; valid có thêm **24 way chỉ thuộc zone buffer** không có trong inventory/access.
- POI có thể chuyển thành GeoJSON **không cần nguồn thứ hai thủ công**: dùng trực tiếp `/pois/search` (phân trang 2 lần do `limit<=50`) hoặc sinh GeoJSON một chiều từ `pois-catalogue.json` bằng build/test, không sửa tay file GeoJSON.
- Tồn tại các điểm cần nhóm chốt trước khi frontend tích hợp: phạm vi lớp đường (core-only hay gồm 24 way buffer), cách hiển thị barrier ngoài study, cách giao POI, nhãn/attribution và quy ước ID.

---

## 2. Bảng kiểm kê nguồn dữ liệu

### 2.1. Boundary (`data/boundary/`)

| File | Feature / geometry | CRS | ID / khóa | Thuộc tính chính & nguồn gốc | Khả năng hiển thị web |
|---|---:|---|---|---|---|
| `hoa-lac-study-area.geojson` | 1 Polygon | WGS84 (GeoJSON không có member `crs`; `geometry_crs=EPSG:4326`) | Feature id `kml:Phạm vi khu đô thị, đường xanh, trạm kiểm soát:RG 1000 ha`; `boundary_role=study_area_primary` | `name`, `source` (Green & Smart Campus Map – ĐHQGHN Hòa Lạc / Google My Maps), `source_layer`, `source_placemark`, `source_url`, `kml_url`, `license`, `attribution`, `generated_at_utc`, `source_sha256`, `geometry_crs`, `area_ha_geodesic=1000.18`, `perimeter_km_geodesic=13.621`, `vertex_count=130` | **Dùng làm lớp core boundary chính** (phạm vi nghiên cứu). Cần attribution VNU; không phải ranh giới pháp lý/cadastral. |
| `hoa-lac-buffer-candidate.geojson` | 3 features: 1 Polygon (`core`), 2 MultiPolygon (`buffer_candidate` gate3/gate4) | WGS84 | Feature id `core:vnu-study-area`, `buffer:candidate-corridors-gate3`, `buffer:candidate-corridors-gate4`; `boundary_role` | Top-level: `status=provisional_not_for_final_use`, `generated_from`, `core_modified=false`, `final_boundary_created=false`, `provisional_parameter.corridor_half_width_m=15.0`, `keep_way_ids` 10 way, `excluded_review_way_ids` 46. Buffer feature: `gate`, `gate_group`, `status`, `definition`, `corridor_way_ids`, `corridor_way_count`, `area_ha_utm48n=0.55/0.64`, `core_overlap=false`, `access_rights_inferred=false`, `final_boundary=false` | **Chỉ dùng lớp buffer candidate riêng, nét đứt/hatch + chú thích "tạm tính, không phải ranh giới"**. Feature core là bản sao hình học y hệt study-area (kiểm tra `equals=True`); lọc `boundary_role` để tránh vẽ trùng hoặc hiểu nhầm. |
| `hoa-lac-boundary-comparison.geojson` | 5 features (3 Polygon, 2 MultiPolygon): `study_area_primary`, `osm_campus_candidate`, `primary_only`, `secondary_only`, `intersection` | WGS84 | Không có feature id; khóa `boundary_role` | `name`, `boundary_role`, `area_ha_utm` (72.75; 5.38; 926.7) | **Chẩn đoán/so sánh**, không đưa vào bộ lớp tối thiểu sản phẩm. Không dùng `osm_campus_candidate` thay core. |
| `hoa-lac-campus-osm-way-923220611.geojson` | 1 Polygon | WGS84 | Feature id `way/923220611`; `boundary_role=osm_campus_candidate` | Tags OSM (amenity, name, version, timestamp…), `boundary_role` | Ứng viên OSM, **không phải boundary chính thức**; không dùng làm core. Có thể để tài liệu đối chứng. |
| `hanoi-citywide-boundary.geojson` | 1 MultiPolygon (Hà Nội citywide) | WGS84 | Không feature id; properties OSM admin | `ISO3166-2`, `admin_level`, `boundary`, `name`… | Thuộc dataset khác (Hà Nội citywide, F1/N2). **Không trộn** vào bản đồ sản phẩm Hòa Lạc. |

### 2.2. Dữ liệu đã xử lý (`data/processed/`)

| File | Feature / geometry | CRS | ID / khóa | Thuộc tính chính & nguồn gốc | Khả năng hiển thị web |
|---|---:|---|---|---|---|
| `hoa-lac-valid.geojson` | **944 LineString** = **923 OSM way** (906 way 1 part; 14 way 2 part; 2 way 3 part; 1 way 4 part). `zone`: core 904 feature / buffer 40 feature. Tất cả 944 geometry `is_valid=True`, không rỗng; tổng `length_m=123,947.1 m` | `crs` member = `urn:ogc:def:crs:OGC:1.3:CRS84` (WGS84) | `osm_id` dạng `way/<id>`, `part_id` (int), phân biệt feature bằng `(osm_id, part_id, zone)` | `osm_id`, `part_id`, `zone`, `highway`, `tags_json` (object raw tags OSM), `orig_wkt` (WKT gốc trước clip), `inside_core`, `inside_buffer`, `is_clipped`, `length_m` (tính EPSG:32648). Nguồn: clip PBF `hoa-lac-bbox-extract.osm.pbf` theo study core + buffer candidate, QA PASS 944/0 warning/0 error | **Lớp đường chính để hiển thị**. Không có trường access trong file; mọi đường hiển thị trạng thái quyền đi `unknown` từ nguồn access. Có thể lọc/tô khác `zone=core` và `zone=buffer` (buffer là ngữ cảnh tạm tính). |
| `hoa-lac-topology-edges.geojson` | **1.768 LineString**; `zone`: core 1.716 / buffer 52; tổng `length_m` khớp valid = 123,947.1 m; 100% endpoint có node tương ứng | CRS84 | `osm_id` + `part_id` + `zone`; endpoint `from_node_id`, `to_node_id` | `osm_id`, `part_id`, `zone`, `highway`, `tags_json`, `is_clipped`, `length_m`, `from_node_id`, `to_node_id`. Sinh từ `build_topology.py` (tách tại giao cắt/điểm nối) | **Không bắt buộc cho bản đồ Phase 6 mặc định**; chỉ dùng khi cần debug topology hoặc trực quan hóa F4. Không thay valid cho lớp đường hiển thị. |
| `hoa-lac-topology-nodes.geojson` | **1.435 Point** | CRS84 | `topology_node_id` (chuỗi ổn định dạng coord/node@layer), 1.435 unique | `topology_node_id`, `osm_node_ids`, `osm_way_ids`, `barrier`, `bridge`, `tunnel`, `layer`. Thống kê: `barrier` khác rỗng 10 (lift_gate 5, gate 4, bollard 1); `bridge=yes` 50; `tunnel` rỗng toàn bộ; `layer=1` 56, còn lại 0 | **Không bắt buộc**; dữ liệu hỗ trợ debug. Không dùng thay `barriers-inventory.csv` vì inventory đầy đủ hơn (1.704 barrier). |

### 2.3. Dữ liệu dẫn xuất (`data/derived/`)

| File | Số lượng / cấu trúc | CRS / khóa | Thuộc tính chính & nguồn gốc | Khả năng hiển thị web |
|---|---|---|---|---|
| `pois-catalogue.json` | Top-level `source`, `count=87`, `items[87]`; mỗi item có 7 trường: `id`, `name`, `category`, `lon`, `lat`, `source`, `evidence_status` | WGS84 `(lon, lat)`; id `poi:vnu-001`…`poi:vnu-087` liên tục, 87 unique | Danh mục POI trích từ `vnu-green-smart-campus-map.kml` (VNU Green & Smart Campus Map). 87/87 `source=vnu-green-smart-campus-map.kml`, `evidence_status=vnu_current_map`. 5 category: Dịch vụ tiện ích 35; Các vị trí đón tiếp sinh viên nhập học 18; Tuyến Bus nội khu, điểm đón, bãi đỗ xe 16; Công trình & Khu chức năng 12; Thể chất, Thể thao 6 | **Lớp POI/point layer**. API `/pois/search` đã đọc trực tiếp file này và trả `POIItem` (8 trường gồm cả `lon/lat`). Có thể dựng GeoJSON client-side hoặc sinh tự động, không tạo file thủ công thứ hai. |
| `roads-inventory.csv` | 899 dòng = 899 `osm_way_id` unique (số trần) | WGS84 `geometry_wgs84` (JSON LineString); khóa `osm_way_id` | 39 cột: thông tin OSM (`version`, `timestamp`, `changeset`), tags giao thông (`highway`, `name`, `oneway`, `access`, `foot`, `motor_vehicle`, `motorcycle`, `motorcar`, các `*:conditional`, `surface`, `smoothness`, `width`, `maxspeed`, `service`, `construction`, `bridge`, `tunnel`, `layer`, `ford`), `node_ids`, `geometry_wgs84`, `geometry_complete` (true 899), `missing_node_count`, `selection_rule="OSM LineString intersects validated study Polygon"`, `provenance_status=osm_only` (899), `access_status=unknown` (899), `raw_tags_json`. Header có **UTF-8 BOM** (`\ufeffosm_way_id`) | Dùng để tra cứu/đối chiếu thuộc tính, **không parse CSV để vẽ bản đồ**; dùng geometry từ `hoa-lac-valid.geojson`. Lưu ý chỉ gồm 899 way core, không gồm 24 way buffer-only. |
| `access-decisions.csv` | 5.394 dòng = 899 way × 3 mode × 2 direction (mỗi way đúng 6 dòng) | Khóa `osm_way_id` (số trần); không có geometry | 13 cột: `osm_way_id`, `highway`, `lifecycle_status`, `mode` (`foot`/`motorcycle`/`motorcar`), `direction` (`forward`/`backward`), `decision`, `evidence_source`, `reason_code`, `review_status`, `evidence_status`, `review_priority`, `related_barrier_ids`, `raw_tags_json`. **Toàn bộ `decision=unknown`, `review_status=pending`, `evidence_status=osm_only`**. `review_priority`: P2 3.366; P3 1.894; P1 134. `lifecycle_status`: existing_osm_tagged 5.244; under_construction 66; proposed 30; unverified_lifecycle 54 | **Không phải lớp bản đồ riêng**; dùng làm trạng thái/join theo way nếu UI cần hiển thị chi tiết mode/hướng. `P1/P2/P3` chỉ là ưu tiên review, **không phải allowed/prohibited**. Không nối 24 way buffer-only vào file này. |
| `access-decisions-summary.json` | JSON tổng hợp; `row_count=5394`, `ways=899`, modes 3, directions 2, `decision_counts={"unknown":5394}`, `review_status_counts={"pending":5394}`, `by_mode` mỗi mode 1.798 unknown, `by_direction` mỗi hướng 2.697 unknown, `by_lifecycle`, `by_reason_code`, `by_review_priority`, `output_sha256` | Không geometry | Tóm tắt đúng số liệu CSV | Dùng cho badge/metadata trạng thái "access chưa xác minh"; không dùng làm dữ liệu không gian. |
| `barriers-inventory.csv` | **1.704 dòng**; `osm_type`: way 1.684, node 20; `barrier_type`: kerb 1.679, gate 12, lift_gate 6, fence 4, block 1, bollard 1, wall 1 | WGS84 `(lon, lat)`: node là tọa độ node; **way là centroid**, không có geometry đầy đủ; khóa `(osm_type, osm_id)` unique 1.704 | 30 cột gồm `osm_type`, `osm_id`, `barrier_type`, `raw_tags_json`, `version`, `timestamp_utc`, `lon`, `lat`, `node_count`, `length_m`, `in_study_polygon`, `containing_way_ids`, `related_highway_way_ids`, `nearest_highway_way_id`, `nearest_highway_distance_m`, `spatial_link_method`, `relation_class`, `crossing_or_longitudinal`, `relation_details_json`, `potential_impact_foot/motorcycle/motorcar`, `access_status`, `verification_status`, `field_verification_priority`, `notes`. **Toàn bộ `access_status=unknown`; 100% `verification_status=osm_tag_spatial_link_unverified`** | **Lớp điểm barrier có điều kiện** (point centroid cho way), hiển thị trạng thái chưa xác minh; không vẽ như rào chắn vật lý chính xác khi chưa có geometry line. |

---

## 3. Thống kê feature và đối chiếu ID

### 3.1. Đối chiếu OSM way ID giữa 3 nguồn chính

| Nguồn | Số way unique | Định dạng ID | Ghi chú |
|---|---:|---|---|
| `hoa-lac-valid.geojson` | 923 (từ 944 feature) | `way/<số>` | 906 way 1 part; 14 way 2 part; 2 way 3 part; 1 way 4 part; có 9 way xuất hiện ở cả `zone=core` và `zone=buffer` |
| `roads-inventory.csv` | 899 | `<số>` trần | 899/899 `geometry_complete=true`, `provenance_status=osm_only`, `access_status=unknown` |
| `access-decisions.csv` | 899 | `<số>` trần | Mỗi way 6 dòng = 3 mode × 2 hướng; 899 × 6 = 5.394 |

**Kết quả sau khi chuẩn hóa** (bỏ tiền tố `way/` ở `valid`):

| Quan hệ tập ID | Số lượng | Diễn giải |
|---|---:|---|
| `valid ∩ roads` | 899 | Toàn bộ 899 way inventory đều có trong valid |
| `roads \ valid` | **0** | Không có way nào trong inventory thiếu geometry ở valid |
| `valid \ roads` | **24** | 24 way chỉ có ở `zone=buffer` trong valid, không có trong inventory/access |
| `valid ∩ access` | 899 | Khớp đúng tập 899 way inventory |
| `access \ valid` | **0** | Không có way nào trong access thiếu geometry |
| `valid \ access` | **24** | Chính là 24 way buffer-only ở trên (không có dòng access) |
| `roads ∩ access` | 899 | Khớp 1-1 |

**Nếu so chuỗi thô không chuẩn hóa:** `valid` (`way/...`) vs `roads/access` (số trần) cho kết quả **0/923 giao** — đây là lỗi định dạng join, không phải thiếu dữ liệu. Frontend/script tương lai phải chuẩn hóa khóa trước khi join.

**24 way chỉ có trong valid (zone buffer), không có trong `roads-inventory.csv` và `access-decisions.csv`:**

```text
1213862157, 1213862160, 1241374528, 1242183438, 1551903470, 1569001130,
1569001131, 1569001132, 1569001133, 1569001134, 1569907114, 1569960905,
1569960906, 1569960910, 1570281036, 1570306250, 1570306256, 1570306273,
1570311895, 1570311896, 1570311897, 1570311898, 1570314316, 896412980
```

Phân bố highway của 24 way buffer-only: residential 12, tertiary 6, construction 3, footway 3, trunk 2, service 1. Trong đó **3 way `construction`** cần đặc biệt không hiển thị như đường hiện trạng được phép đi (theo luật dự án, `construction`/`proposed` không đưa vào đồ thị hiện trạng).

### 3.2. `zone` và `inside_core` / `inside_buffer`

- `zone=core`: 904 feature; `zone=buffer`: 40 feature (33 way, trong đó 24 way buffer-only + 9 way nằm cả hai zone).
- Quan hệ `zone × (inside_core, inside_buffer)` trên 944 feature:
  - `(core, True, False)`: 854
  - `(core, False, False)`: 50
  - `(buffer, False, True)`: 15
  - `(buffer, False, False)`: 25
- Nguyên nhân theo `scripts/clip_study_area.py`: `inside_core = orig_geom.within(core_geom)` và `inside_buffer = orig_geom.within(buffer_geom)` tính trên **geometry gốc đầy đủ của way**, còn `zone` là phần geometry đã clip giao với boundary tương ứng. Vì vậy nhiều feature đã clip vào zone vẫn có cờ `inside_* = false` do way gốc kéo dài ra ngoài. **Không dùng `inside_core`/`inside_buffer` để lọc membership của feature đã clip; dùng `zone`.**

### 3.3. POI — kiểm tra 87 điểm

- Số lượng: `count=87`, `len(items)=87`, ID `poi:vnu-001`…`poi:vnu-087` liên tục, không trùng, không thiếu trường bắt buộc.
- Tọa độ: 87/87 là số hợp lệ; `lon` 105.490228–105.5218912, `lat` 20.9909068–21.0049282; không có `null`/`(0,0)`.
- Phân bố category: Dịch vụ tiện ích 35; Các vị trí đón tiếp sinh viên nhập học 18; Tuyến Bus nội khu, điểm đón, bãi đỗ xe 16; Công trình & Khu chức năng 12; Thể chất, Thể thao 6. `category` là chuỗi tự do, chưa phải enum chuẩn hóa.
- Tên trùng là bản chất dữ liệu (10 POI cùng tên `BUS: 71, nội khu`; 17 `Cây bán hàng tự động`; 7 `Khu vực đỗ ô tô`…). Cần clustering/offset marker theo `id`, không gộp/xóa theo tên.
- **Trùng tọa độ tuyệt đối 1 cặp:** `poi:vnu-001` và `poi:vnu-052` cùng `(105.4918289, 21.0014572)`.
- Ngoài study polygon: 4 POI — `poi:vnu-023` (Cổng số 3), `poi:vnu-024` (Cổng số 4), `poi:vnu-041` (Cây bán hàng tự động), `poi:vnu-049` (Cây bán hàng tự động). Trong đó 3 điểm nằm trong buffer candidate corridor polygon (023, 024, 049); còn 041 nằm ngoài cả study lẫn buffer.
- **Khả năng chuyển thành GeoJSON không tạo nguồn thứ hai:** hoàn toàn khả thi. Có 2 cách, đều giữ `pois-catalogue.json` là nguồn duy nhất:
  1. **Ưu tiên:** frontend gọi `/pois/search?limit=50&offset=0` và `offset=50` (tối đa 50/trang, tổng 87) rồi dựng `FeatureCollection` Point trong bộ nhớ; hoặc backend/API bổ sung tham số/endpoint trả đủ nếu cần (không làm trong task này).
  2. Nếu cần file GeoJSON tĩnh cho web: sinh **một chiều lúc build/CI** từ `pois-catalogue.json` bằng script có test đối chiếu (87 feature, ID/tọa độ/thuộc tính khớp catalogue), ghi vào vị trí artifact sinh tự động, **cấm chỉnh tay** file GeoJSON. Không tạo file nguồn thứ hai.

### 3.4. Barrier — kiểm tra 1.704 bản ghi

| Tiêu chí | Kết quả |
|---|---|
| Tổng bản ghi | 1.704 (way 1.684; node 20); 0 trùng `(osm_type, osm_id)` |
| Tọa độ | 0 thiếu; lon 105.4891227–105.5273752; lat 20.9895499–21.0307052; **way chỉ có centroid**, node là tọa độ node |
| `in_study_polygon=true` | **1.597** (node + way giao study polygon); `false`: **107** (trong đó 33 centroid nằm trong buffer candidate polygon, 74 còn lại ngoài cả hai) |
| `access_status` | **unknown: 1.704 (100%)** |
| `verification_status` | **osm_tag_spatial_link_unverified: 1.704 (100%)** |
| `field_verification_priority` | P3 1.475; P2 207; **P1 22** (P1 trong study 5, ngoài study 17) |
| P1 theo loại/quan hệ | gate 12 (11 `crossing_on_highway` + 1 `not_on_highway`); lift_gate 6; block 1; bollard 1; fence 2 (1 `crossing`, 1 `near_adjacent_not_crossing`) |
| `relation_class` | longitudinal 1.478; crossing 136; near_adjacent_not_crossing 62; crossing_on_highway 18; endpoint_touch 8; not_on_highway 2 |
| Loại barrier | kerb 1.679 (chiếm 98,5%); các loại còn lại 25 (gate/lift_gate/fence/block/bollard/wall) |
| Liên kết highway | `related_highway_way_ids` có 1.038 tham chiếu nằm trong 899 way `roads-inventory`; 602 tham chiếu không nằm trong inventory (nhiều barrier ngoài study/buffer hoặc không thuộc mạng hiện trạng được inventory) |
| 12 way lệch centroid vs cờ `in_study_polygon` | Cờ `in_study_polygon=true` nhưng centroid nằm ngoài polygon: `way/1569907105`, `1569907117`, `1569907519`, `1569907520`, `1569958639`, `1569958648`, `1570280652`, `1570280653`, `1570280655`, `1570280664`, `1570280666`, `1570280672` (toàn bộ là kerb). Nguyên nhân: script tính `in_study_polygon` cho way bằng `study_proj.intersects(b_line)` trên geometry đầy đủ, nhưng CSV chỉ lưu centroid. **Không tính lại từ centroid và không loại các dòng này khỏi study.** |
| 33 barrier ngoài study nhưng centroid trong buffer candidate | Gồm 28 kerb + 5 `lift_gate`, trong đó **5 P1 lift_gate** (đều ngoài study), 4 P2, 24 P3. Đây là barrier gắn corridor buffer tạm tính; cần hiển thị ngữ cảnh riêng, không coi là barrier trong study chính thức. |

---

## 4. Các lỗi / mismatch cần chú ý

1. **Khác định dạng khóa OSM ID giữa các nguồn:** `valid`/topology dùng `way/<id>`, còn `roads-inventory`/`access-decisions`/`barriers` dùng số trần. Join thô cho 0 kết quả; phải chuẩn hóa ở lớp đọc (không sửa nguồn).
2. **24 way buffer-only chỉ có trong `hoa-lac-valid.geojson`:** không có trong `roads-inventory.csv` hay `access-decisions.csv`. Nếu frontend hiển thị toàn bộ valid, 24 way này vẫn phải mang trạng thái `access=unknown` (fail-closed), không suy ra `allowed`; đặc biệt 3 way `construction` không phải đường hiện trạng.
3. **Cần khóa ghép nhiều phần:** 944 feature / 923 way; dùng `(osm_id, part_id, zone)` cho feature/edge và `osm_id` chuẩn hóa cho join cấp way. 9 way trải cả hai zone; không gộp nhầm `zone`.
4. **Cờ `inside_core`/`inside_buffer` dễ gây lọc sai:** 75 feature (56 way) có cả hai cờ false dù đã clip vào zone vì way gốc vượt boundary. Dùng `zone` để phân biệt; không dùng cờ `inside_*` làm điều kiện hiển thị.
5. **Buffer candidate không phải ranh giới chính thức:** top-level và từng feature đều ghi `provisional_not_for_final_use` / `final_boundary=false` / `access_rights_inferred=false`. `hoa-lac-buffer-candidate.geojson` còn chứa bản sao core nên nếu nạp nguyên file phải lọc theo `boundary_role`. Không dùng buffer để quyết định "trong/ngoài coverage" hay quyền đi.
6. **Access toàn bộ `unknown`:** không có dòng `allowed/prohibited/conditional`. `review_priority=P1` ở access (134 dòng) và barrier (22 dòng) chỉ là **ưu tiên review**, không phải trạng thái cho phép/cấm. UI phải hiển thị `unknown/chưa xác minh` cho cả 3 mode; route chỉ vẽ từ response API, không nối marker bằng đường thẳng khi `no_allowed_edges`/`snap_failed`.
7. **Barrier way thiếu geometry dạng đường:** CSV chỉ có centroid + `length_m`/`node_count`; 12 way flagged in-study có centroid ngoài polygon; 33 barrier ngoài study nằm trong buffer candidate (có 5 P1 lift_gate). Không được hiển thị điểm centroid như vị trí chính xác của toàn bộ barrier way, không recompute `in_study_polygon` từ centroid, và không dùng barrier để kết luận cấm đường.
8. **POI lệch phạm vi/trùng điểm:** 4 POI ngoài study polygon (023, 024, 041, 049), 1 cặp trùng tọa độ (001/052), nhiều tên trùng; `/pois/search` giới hạn `limit<=50` nên lấy đủ 87 cần 2 trang. Không xóa/đổi ID POI để né trùng.
9. **CRS không đồng nhất cách khai báo, không đồng nhất phép đo:** boundary GeoJSON không có member `crs` (ngầm định WGS84 RFC 7946); valid/edges/nodes có `crs` CRS84; POI/barrier chỉ có `lon/lat`; CSV inventory có cột `geometry_wgs84`. Một số thuộc tính là diện tích UTM (`area_ha_utm48n`, `area_ha_utm`) hoặc `length_m` tính EPSG:32648 — chỉ là metadata, không trộn với tọa độ WGS84.
10. **Dữ liệu ngoài phạm vi dễ bị trộn:** `hanoi-citywide-boundary.geojson` là Hà Nội citywide (F1/N2), `hoa-lac-boundary-comparison.geojson` và `hoa-lac-campus-osm-way-923220611.geojson` là đối chứng/ứng viên — không đưa vào bộ lớp sản phẩm Hòa Lạc.
11. **`pois-catalogue.json` và `access-decisions-summary.json` không có CRS/geometry:** đây là catalogue/metadata, không phải GeoJSON; không tự thêm `crs` không cần thiết nhưng khi xuất GeoJSON phải dùng `[lon, lat]` WGS84.
12. **`roads-inventory.csv` có UTF-8 BOM ở header:** đọc CSV phải dùng `utf-8-sig` hoặc bỏ BOM, nếu không cột đầu thành `<BOM>osm_way_id` và join hỏng. (Không sửa dữ liệu nguồn trong task này.)

---

## 5. Đề xuất bộ lớp GeoJSON tối thiểu cần giao frontend

Nguyên tắc: **không tạo thêm nguồn dữ liệu thủ công**; tái sử dụng file hiện có khi đã đúng schema, chỉ sinh dẫn xuất một chiều từ nguồn chuẩn khi cần đổi cấu trúc (POI/barrier). Không đưa topology và file đối chứng vào bộ tối thiểu.

| # | Lớp đề xuất | Nguồn & cách có được | Hình học | Trường cần giữ tối thiểu | Cách biểu diễn trạng thái |
|---|---|---|---|---|---|
| 1 | **Core boundary** (`hoa-lac-core-boundary`) | Tái sử dụng trực tiếp `data/boundary/hoa-lac-study-area.geojson` (hoặc lọc feature `boundary_role=core` từ buffer-candidate — hình học giống hệt); không cần tạo file nguồn mới | Polygon | `boundary_role`, `name`, `source`, `attribution`, `license`, `geometry_crs`, `area_ha_geodesic` | Nét liền/viền rõ; legend "Phạm vi nghiên cứu (core, tham chiếu VNU)"; tooltip ghi rõ không phải ranh giới pháp lý. |
| 2 | **Buffer candidate** (`hoa-lac-buffer-candidate-corridors`) | Lọc 2 feature `boundary_role=buffer_candidate` từ `data/boundary/hoa-lac-buffer-candidate.geojson` (bỏ feature core để không trùng lớp 1); có thể lọc client-side | MultiPolygon (2 feature) | `boundary_role=buffer_candidate`, `gate`, `gate_group`, `status=provisional_not_for_final_use`, `final_boundary=false`, `access_rights_inferred=false`, `provisional_half_width_m=15`, `area_ha_utm48n`, `corridor_way_count`, `corridor_way_ids`, `source` | Nét đứt/hatch màu cảnh báo; legend "Hành lang ứng viên (tạm tính 15 m — không phải ranh giới chính thức)"; không dùng cho logic ngoài vùng/định tuyến; luôn có badge "tạm tính". |
| 3 | **Đường hiện có** (`hoa-lac-roads`) | Tái sử dụng `data/processed/hoa-lac-valid.geojson` (hoặc bản dẫn xuất giữ nguyên geometry+ID nếu cần bỏ `orig_wkt`/rút gọn payload); không sửa dữ liệu nguồn | LineString (944 feature, 923 way) | `osm_id` (`way/<id>`), `part_id`, `zone` (`core`/`buffer`), `highway`, `name` (chiết từ `tags_json.name` nếu cần), `length_m`, `is_clipped`, `tags_json` (khuyến nghị giữ để tra cứu raw tag) | Màu/độ đậm theo `zone`: core là lớp chính; `zone=buffer` style mờ/khác và chú thích "thuộc hành lang buffer tạm tính". Trạng thái quyền đi luôn `unknown` (từ access) — **không tô allowed/prohibited**; không vẽ route trừ khi API trả `routes`. `highway=construction/proposed` chỉ hiển thị như cue dữ liệu, không phải đường được phép đi. |
| 4 | **POI** (`hoa-lac-pois`) | Không tạo file thủ công. Ưu tiên frontend dựng FeatureCollection từ `/pois/search` (2 trang `limit=50`, `offset=0/50`); nếu cần GeoJSON tĩnh thì sinh lúc build từ `data/derived/pois-catalogue.json` kèm test khớp 87 item | Point (87 feature) | `id` (`poi:vnu-XXX`), `name`, `category`, `lon`, `lat`, `source`, `evidence_status` | `evidence_status=vnu_current_map` hiển thị là "nguồn bản đồ VNU hiện hành", không phải xác minh thực địa/quyền đi. Marker theo `category`, cluster/offset cho 17 `Cây bán hàng tự động` và cặp trùng tọa độ 001/052; 4 POI ngoài study có nhãn/kiểu riêng hoặc tùy chọn hiển thị theo quyết định nhóm. |
| 5 | **Barrier** (`hoa-lac-barriers`) | Sinh một chiều từ `data/derived/barriers-inventory.csv` (nếu giao static GeoJSON); không sửa CSV nguồn; **không có geometry line trong CSV** nên chỉ Point (node/centroid way) | Point (1.704 feature) | `barrier_id` (`node/<id>` hoặc `way/<id>`), `osm_type`, `osm_id`, `barrier_type`, `lon`, `lat`, `geometry_kind` (`node`/`way_centroid`), `in_study_polygon`, `relation_class`, `crossing_or_longitudinal`, `access_status`, `verification_status`, `field_verification_priority`, `potential_impact_foot/motorcycle/motorcar`, `related_highway_way_ids`, `node_count`, `length_m` | Luôn hiển thị trạng thái `access_status=unknown` / `verification_status=osm_tag_spatial_link_unverified` (icon cảnh báo "chưa xác minh"); `P1/P2/P3` chỉ là màu/ưu tiên kiểm chứng thực địa, **không phải cấm/cho phép**. Phân biệt `in_study_polygon=true/false`; cảnh báo way chỉ là centroid; 33 barrier trong buffer và 74 ngoài cả hai cần chế độ/lọc rõ ràng. |

**Không đưa vào bộ tối thiểu Phase 6:** `hoa-lac-topology-edges.geojson`, `hoa-lac-topology-nodes.geojson` (chỉ debug/F4 nếu cần), `hoa-lac-boundary-comparison.geojson`, `hoa-lac-campus-osm-way-923220611.geojson`, `hanoi-citywide-boundary.geojson`; `access-decisions.csv` không phải lớp GeoJSON (nếu cần hiển thị chi tiết mode/hướng, join theo `osm_way_id` đã chuẩn hóa hoặc dùng API; hiện tại mọi giá trị đều `unknown`).

---

## 6. Schema thuộc tính đề xuất chi tiết

Quy ước chung: mọi geometry dùng WGS84 `[lon, lat]` (RFC 7946 GeoJSON); `layer`/`schema_version` có thể thêm ở cấp collection metadata nếu nhóm muốn; không lưu tọa độ UTM trong GeoJSON web; không dùng số thứ tự dòng làm ID.

### 6.1. `hoa-lac-core-boundary`

| Trường | Kiểu | Nguồn / bắt buộc |
|---|---|---|
| `layer` | string `"core_boundary"` | Hằng số dẫn xuất |
| `boundary_role` | string `"study_area_primary"` (hoặc `"core"`) | `hoa-lac-study-area.geojson` |
| `name` | string | Nguồn |
| `source` | string | Nguồn |
| `attribution` | string | Nguồn |
| `license` | string | Nguồn (Google Maps/My Maps terms; VNU-published reference) |
| `geometry_crs` | string `"EPSG:4326"` | Nguồn |
| `area_ha_geodesic` | number | Nguồn (1000.18) |

### 6.2. `hoa-lac-buffer-candidate-corridors`

| Trường | Kiểu | Nguồn / bắt buộc |
|---|---|---|
| `layer` | string `"buffer_candidate"` | Hằng số |
| `boundary_role` | string `"buffer_candidate"` | Nguồn |
| `gate` | string | Nguồn (`Cổng 3`/`Cổng 4`) |
| `gate_group` | string | Nguồn (`gate3`/`gate4`) |
| `status` | string `"provisional_not_for_final_use"` | Nguồn, bắt buộc giữ nguyên |
| `provisional_half_width_m` | number `15.0` | `provisional_parameter.corridor_half_width_m` |
| `final_boundary` | boolean `false` | Nguồn |
| `access_rights_inferred` | boolean `false` | Nguồn |
| `corridor_way_count` | integer | Nguồn |
| `corridor_way_ids` | array[string] | Nguồn (tùy chọn nếu payload cần gọn) |
| `area_ha_utm48n` | number | Nguồn (metadata, không phải tọa độ) |
| `source` | string | Nguồn |

### 6.3. `hoa-lac-roads`

| Trường | Kiểu | Nguồn / bắt buộc |
|---|---|---|
| `layer` | string `"roads"` | Hằng số |
| `osm_id` | string `"way/<id>"` | `hoa-lac-valid.geojson` (giữ nguyên định dạng nguồn) |
| `part_id` | integer | Nguồn |
| `zone` | string `"core"` \| `"buffer"` | Nguồn |
| `highway` | string | Nguồn |
| `name` | string hoặc null | Dẫn xuất từ `tags_json.name` (không ghi đè raw tags) |
| `length_m` | number | Nguồn (EPSG:32648) |
| `is_clipped` | boolean | Nguồn |
| `tags_json` | object | Nguồn (raw tags OSM; có thể giữ nguyên hoặc chỉ giữ các key cue cần tooltip nếu chốt payload gọn) |

Không đưa `access_state=allowed` vào schema. Nếu cần trường trạng thái phục vụ UI, dùng giá trị fail-closed `"unknown"` và ghi rõ nguồn là `access-decisions.csv` (không suy diễn từ `highway`/`tags_json`).

### 6.4. `hoa-lac-pois`

| Trường | Kiểu | Nguồn / bắt buộc |
|---|---|---|
| `layer` | string `"pois"` | Hằng số |
| `id` | string `"poi:vnu-XXX"` | `pois-catalogue.json` |
| `name` | string | Nguồn |
| `category` | string | Nguồn (5 category hiện có) |
| `lon`, `lat` | number | Nguồn (giữ song song để khớp `POIItem` API) |
| `source` | string | Nguồn |
| `evidence_status` | string `"vnu_current_map"` | Nguồn |

### 6.5. `hoa-lac-barriers`

| Trường | Kiểu | Nguồn / bắt buộc |
|---|---|---|
| `layer` | string `"barriers"` | Hằng số |
| `barrier_id` | string `"node/<id>"` hoặc `"way/<id>"` | Ghép từ `osm_type` + `osm_id` |
| `osm_type` | string `"node"` \| `"way"` | Nguồn |
| `osm_id` | string | Nguồn |
| `barrier_type` | string | Nguồn |
| `geometry_kind` | string `"node"` \| `"way_centroid"` | Dẫn xuất từ `osm_type`; cảnh báo cho way |
| `lon`, `lat` | number | Nguồn |
| `in_study_polygon` | boolean | Nguồn (giữ nguyên flag đã tính từ geometry gốc; không tính lại từ centroid) |
| `relation_class` | string | Nguồn |
| `crossing_or_longitudinal` | string | Nguồn (có thể suy từ `relation_class`) |
| `access_status` | string `"unknown"` | Nguồn (bắt buộc hiển thị) |
| `verification_status` | string `"osm_tag_spatial_link_unverified"` | Nguồn |
| `field_verification_priority` | string `"P1"` \| `"P2"` \| `"P3"` | Nguồn (chỉ ưu tiên review) |
| `potential_impact_foot`, `potential_impact_motorcycle`, `potential_impact_motorcar` | string | Nguồn (mô tả bất định "may…unverified", không phải kết luận) |
| `related_highway_way_ids` | array[string] | Nguồn (tách từ chuỗi phẩy; có thể có ID ngoài inventory) |
| `node_count`, `length_m` | integer/number hoặc null | Nguồn (chỉ way; node để rỗng/null) |

Có thể bỏ các cột nặng `relation_details_json`, `notes`, `raw_tags_json` khỏi GeoJSON web nếu payload quá lớn; nếu giữ `raw_tags_json` thì chỉ để tooltip/evidence, không diễn giải thành quyền đi.

---

## 7. Các quyết định cần nhóm (Thành) xác nhận trước khi frontend tích hợp

1. **Boundary chuẩn hiển thị:** chốt `hoa-lac-study-area.geojson` là core boundary duy nhất của sản phẩm; không dùng `osm_campus_candidate`, không trộn `hanoi-citywide-boundary.geojson`. Cần chốt câu chữ UI ("phạm vi nghiên cứu", không phải "ranh giới chính thức") và attribution VNU/Google My Maps.
2. **Vai trò buffer candidate:** xác nhận buffer chỉ là lớp ngữ cảnh tạm tính, có hiển thị mặc định hay không (đề xuất: hiển thị tắt/hoặc style rất mờ + badge "tạm tính"), và **không** dùng buffer cho điều kiện trong/ngoài vùng, xác định coverage hay định tuyến. Lưu ý `MetadataResponse.coverage` hiện có chuỗi "provisional buffer candidate" — UI không được diễn giải thành boundary chính thức.
3. **Phạm vi lớp đường:** chốt có hiển thị cả 40 feature `zone=buffer` (trong đó 24 way buffer-only không có inventory/access) hay chỉ 899 way core / tách công tắc "lớp buffer tạm tính". Nếu hiển thị buffer-only, phải gắn nhãn rõ và giữ trạng thái access `unknown`.
4. **Cách thể hiện access:** xác nhận không tô màu đường theo `allowed/prohibited`; mọi mode/hướng hiển thị `unknown` (kèm thông báo E2/EVIDENCE_UNVERIFIED), và `P1/P2/P3` chỉ là ưu tiên review. Chốt có hiển thị panel access per-mode/hướng hay chỉ badge cảnh báo chung; route overlay chỉ lấy từ response API.
5. **Nguồn giao POI:** chốt frontend gọi `/pois/search` 2 trang rồi dựng GeoJSON client-side (khuyến nghị) hay cho phép sinh artifact GeoJSON một chiều từ `pois-catalogue.json` lúc build; nếu sinh file thì chốt vị trí/ownership và test chống lệch catalogue. Chốt cách xử lý 4 POI ngoài study và cặp trùng tọa độ 001/052 (không xóa/đổi ID).
6. **Phạm vi & cách hiển thị barrier:** chốt có đưa barrier vào bộ lớp mặc định không; nếu có, chốt lọc mặc định (tất cả 1.704 vs chỉ `in_study_polygon=true` 1.597 vs thêm 33 barrier trong buffer candidate). Phải thống nhất rằng way chỉ là centroid, 12 way lệch centroid/cờ, 5 P1 lift_gate ngoài study nằm trong buffer; P1 chỉ là ưu tiên kiểm chứng, không phải cấm đường.
7. **Định dạng ID và join:** chốt quy ước giữ `osm_id` là `way/<id>` trong layer đường (theo valid/topology) và chuẩn hóa về số trần khi join `roads-inventory`/`access-decisions`/`barriers` ở lớp đọc; không sửa file nguồn. Chốt khóa ghép feature là `(osm_id, part_id, zone)`.
8. **Artifact & ownership:** nếu cần thêm GeoJSON dẫn xuất (POI/barrier/lọc buffer), chốt ai tạo (Thịnh ở `scripts/`/`data/derived/` hay Thành ở pipeline web), vị trí lưu, có checksum/test tái lập, không commit file thủ công trùng nguồn, không đụng `data/raw`. Task audit này không tạo file nào ngoài báo cáo.
9. **Attribution & cảnh báo dữ liệu:** chốt nội dung attribution bắt buộc cho OSM/ODbL, VNU Green & Smart Campus Map và nguồn tile/provider; chốt cảnh báo "access unknown/unverified", "POI là nguồn VNU hiện hành, không phải xác minh thực địa", "ETA/thời gian là ước tính" theo yêu cầu Phase 6.

---

*Phần chưa chạy/kiểm tra:* task chỉ audit tĩnh dữ liệu hiện có; chưa render thử trên MapLibre/Leaflet, chưa kiểm tra tile/attribution thực tế, chưa tạo GeoJSON/script xuất dữ liệu và chưa chạy test UI (ngoài phạm vi task). Rủi ro còn lại: quyết định phạm vi lớp đường/barrier và cách giao POI ảnh hưởng trực tiếp đến payload và logic hiển thị Phase 6.
