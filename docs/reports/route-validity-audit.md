# Audit tính hợp lệ dữ liệu định tuyến — Hòa Lạc (Phase 7.3 / Task 4)

> **Phạm vi:** Task 4 (audit tĩnh dữ liệu nguồn + kiểm tra route execution có điều kiện) và bổ sung regression tests Task 5 (§9), không sửa nguồn dữ liệu/graph/map/engine/API/UI.
> **Đầu ra kèm theo:** [`route-audit-matrix.csv`](route-audit-matrix.csv) — 372 dòng, 31 way mẫu.
> **Nguyên tắc:** Không giả lập route thành công, không tạo edge/route ID, không suy luận access từ OSM tags/geometry, không coi `unknown` là `allowed` hoặc `prohibited`.

## 1. Mục tiêu và phạm vi audit

Audit chọn mẫu way/edge quan trọng để kiểm tra tính nhất quán và hợp lệ của dữ liệu đầu vào định tuyến theo các chiều:

- Highway class trong inventory: `residential`, `tertiary`, `tertiary_link`, `service`, `footway`, `cycleway`, `path`, `track`, `unclassified`, `construction`, `proposed`; bổ sung `trunk` chỉ có ở buffer map.
- Ba mode: `foot`, `motorcycle`, `motorcar`.
- Hai chiều: `forward` (`direction=+1` trong candidate graph), `backward` (`direction=-1`).
- Oneway: `yes`, `no`, thiếu tag.
- Lifecycle: `existing_osm_tagged`, `under_construction`, `proposed`, `unverified_lifecycle`; buffer-only không có field lifecycle (`unknown`).
- Barrier/cổng: gate, lift_gate, bollard, fence crossing/longitudinal; barrier rows đều `access_status=unknown`, `verification_status=osm_tag_spatial_link_unverified`.
- Access evidence: `unknown` + `osm_only` + `E2:none`; trường hợp không có access record (buffer-only, map gắn `no_decision`); không có evidence E2 đã xác minh nào trong dữ liệu hiện tại.
- Core/buffer và snapshot/source: way core trong inventory/graph; way bị tách nhiều feature core+buffer (`640496776`); way buffer-only chỉ có trong map/valid GeoJSON; way bị loại khỏi graph (`HIGHWAY_NOT_CURRENT`).

**Phạm vi không thực hiện:** không sửa raw data/inventory/access decisions/boundary/graph package, không cấp E2 evidence, không rebuild graph/map layers, không sửa engine/API/UI, không kiểm thử UI rendering.

## 2. Nguồn dữ liệu, graph version và snapshot lineage

| Thành phần | Giá trị thực tế |
|---|---|
| Inventory | `data/derived/roads-inventory.csv` — 899 way, 38 cột, SHA-256 `066bd9c7...f2952` |
| Access decisions | `data/derived/access-decisions.csv` — 5.394 dòng = 899 way × 3 mode × 2 direction; **5.394/5.394 `decision=unknown`, `evidence_status=osm_only`, `review_status=pending`, nguồn `E0:osm-hoa-lac-osm-api-map.xml@sha256:AF4756...;roads-inventory.csv;E2:none`** |
| Barriers | `data/derived/barriers-inventory.csv` — 1.704 dòng; toàn bộ `access_status=unknown`, `verification_status=osm_tag_spatial_link_unverified` |
| Valid GeoJSON / map roads | `data/processed/hoa-lac-valid.geojson` (944 feature, 923 way) / `data/derived/map-layers/roads.geojson` (944 feature); 24 way buffer-only không có inventory/access record, map gắn `access_record_status=no_decision` |
| Graph package | `data/processed/graphs/manifest.json`: `package_schema_version=phase3-graph-package-1`, `graph_schema_version=phase3-graph-1`, `access_policy_version=access-policy-v1` |
| Graph snapshot ID | `osm-hoa-lac-2026-12-13` (nguồn inventory từ OSM API map XML `retrieved_at_utc=2026-12-13T14:44:51Z`) |
| Graph artifacts | Candidate `hoa-lac-candidate.hrag`: 4.960 node, 10.710 directed edge (5.355 `+1` và 5.355 `-1`), `routable=false`. Ba profile `foot`/`motorcycle`/`motorcar`: **0 node, 0 edge**, `.hrw` 12 byte, `routable=false`, `profile_status=no_allowed_edges`, `allowed_edges=0` |
| Manifest mode states | `foot`: `prohibited=1974`, `unknown=8736`; `motorcycle`: `conditional=22`, `prohibited=6621`, `unknown=4067`; `motorcar`: `conditional=122`, `prohibited=6795`, `unknown=3793`. Không mode nào có trạng thái `allowed` |
| Evidence gate | `verified_access=False (fail-closed; inventory access_status=unknown)` |
| Map lineage | Valid GeoJSON/map roads đi nhánh PBF `vietnam-261214.osm.pbf` replication `2026-12-14T21:21:21Z`, sequence `5000`; **không cùng snapshot nguyên tử với graph API 2026-12-13** |
| Edge ID | Đọc trực tiếp `hoa-lac-candidate.hrag` bằng `engine.formats.adjacency.read_adjacency`; `edge_id` là index 0-based trong mảng edge của candidate. Profile `.hrag` không chứa edge nên không có edge ID profile riêng |

Cách xác định chiều: `engine/graph/model.py` quy định `direction_label()` là `forward` khi `direction == 1`, `backward` khi `direction == -1`.

## 3. Tiêu chí chọn mẫu và lý do chọn từng nhóm

Chọn **31 way** theo chủ đích (không ngẫu nhiên), mỗi way audit đủ 3 mode × 2 direction × 2 loại kiểm tra (`static_data`, `route_execution`) = **372 dòng**. Lý do chọn từng way nằm ở cột `selection_reason` trong CSV; nhóm mẫu ở cột `sample_group`.

| Nhóm | Số way | Way đại diện | Lý do chọn |
|---|---:|---|---|
| Highway hiện trạng trong graph | 20 | `595787135` (residential), `595787146` (tertiary), `957752517` (tertiary_link), `1433296682` (service), `1569594563` (footway), `1565093189` (cycleway), `897393415` (path), `897822239` (track), `1581141799` (unclassified) | Bao phủ đủ 11 highway class của inventory, gồm cả nhóm không cơ giới và nhóm `unclassified` duy nhất |
| Oneway | 31 (9 `yes`, 2 `no`, 20 thiếu tag) | `595787146`, `957752517`, `1216158208`, `1433296682` (`yes`); `595787168`, `1242183438` (`no`); `595787135` (thiếu tag) | Đối chiếu ảnh hưởng oneway lên `forward`/`backward`; `1216158208` có nhiều edge để kiểm tra ánh xạ edge ID |
| Access tag cue E0 | 7 | `954304507` (`motorcar=no`), `954304508` (`motorcar=destination`), `954488282` (`motor_vehicle=destination`), `1569594563`/`1565093189` (`foot=designated`), `1581141799` (`motorcar=destination`) | Kiểm tra cue OSM không bị biến thành `allowed`/`prohibited`; decision vẫn phải `unknown` |
| Barrier/cổng | 11 way có barrier khác kerb | `640496776` (lift_gate), `733919207`/`897389759`/`1569958280` (gate), `1569589277` (bollard), `1581141799`/`1180134706` (fence longitudinal), `1213862157` (fence crossing+longitudinal) | Kiểm tra barrier crossing/longitudinal gần tuyến và quan hệ với topology/access |
| Lifecycle | 4 way inventory bị loại + 1 way lifecycle chưa rõ | `1109241087`, `1364735061`, `1180134706` (`under_construction`), `1193924626` (`proposed`), `1570303196` (`unverified_lifecycle`) | Kiểm tra đường không hiện trạng bị loại khỏi graph; kiểm tra trường hợp lifecycle xung đột tag (`proposed=service`) vẫn có mặt trong graph |
| Core/buffer/split | 1 way multizone + 7 way buffer-only | `640496776` (core+buffer, 2 feature); `896412980`, `1213862157`, `1242183438`, `1569001131`, `1569001133`, `1570306250`, `1570314316` | Kiểm tra khác biệt scope graph (core/inventory) với map (gồm buffer); buffer-only không có access record và không có edge |

Tổng hợp cấu trúc mẫu: 24 way thuộc inventory (20 way có trong candidate graph, 4 way bị loại `HIGHWAY_NOT_CURRENT`) + 7 way buffer-only. Theo zone: 23 way `core`, 1 way `core+buffer`, 7 way `buffer`.

## 4. Kết quả theo mode, chiều, lifecycle, oneway và barrier

### 4.1. Kết quả tổng hợp

| Check type | Số dòng | Kết quả `status` |
|---|---:|---|
| `static_data` | 186 (31 way × 3 mode × 2 direction) | `pass_static_only` = 186 |
| `route_execution` | 186 (31 way × 3 mode × 2 direction) | `blocked_no_allowed_edges` = 186 |
| **Tổng** | **372** | Không có `fail_static`, không có case nào `allowed` |

`pass_static_only` chỉ có nghĩa: bản ghi access/metadata/edge tồn tại và nhất quán với nguồn tương ứng. **Không có nghĩa tuyến hợp lệ.**

### 4.2. Theo mode và chiều

| Mode | Static `pass_static_only` | Route execution `blocked_no_allowed_edges` | Tổng dòng |
|---|---:|---:|---:|
| `foot` | 62 | 62 | 124 |
| `motorcycle` | 62 | 62 | 124 |
| `motorcar` | 62 | 62 | 124 |
| **Tổng** | **186** | **186** | **372** |

Theo chiều (trên toàn bộ 372 dòng): `forward` = 186, `backward` = 186; trong đó mỗi check type có 93 `forward` và 93 `backward`.

### 4.3. Theo lifecycle (186 dòng static)

| `lifecycle` (giá trị thực tế từ nguồn) | Số way | Số dòng static | Diễn giải |
|---|---:|---:|---|
| `existing_osm_tagged` | 19 | 114 | Có trong candidate graph; access vẫn `unknown`/`osm_only` |
| `under_construction` | 3 | 18 | Bị loại khỏi graph theo `dropped_source_ways` lý do `HIGHWAY_NOT_CURRENT`; không có edge |
| `proposed` | 1 | 6 | Bị loại khỏi graph theo `HIGHWAY_NOT_CURRENT`; không có edge |
| `unverified_lifecycle` | 1 (`1570303196`) | 6 | Vẫn có trong candidate graph nhưng access reason là `NO_E2_EVIDENCE_LIFECYCLE_CONFLICT_CUE`; không được coi là allowed |
| `unknown` | 7 (buffer-only) | 42 | Map `lifecycle_status=null`; không có access record; map gắn `no_decision` |

### 4.4. Theo oneway

| `oneway` (giá trị thực tế; blank = thiếu tag) | Số way trong mẫu | Số dòng static | Ghi chú |
|---|---:|---:|---|
| `yes` | 9 | 54 | Có đủ way construction/tertiary/residential/service; cả `forward` và `backward` vẫn chỉ `unknown` trong access decisions; oneway chỉ là cue trong build_access_decisions |
| `no` | 2 | 12 | `595787168` (residential), `1242183438` (buffer-only trunk) |
| blank | 20 | 120 | Không có tag oneway; không suy luận quyền đi từ việc thiếu tag |
| **Tổng** | **31** | **186** | |

### 4.5. Theo barrier

- 19/31 way mẫu có ít nhất một barrier row liên quan trong `barriers-inventory.csv` (gồm kerb); 11 way có barrier không phải kerb: gate 4 way, lift_gate 3 way, bollard 1 way, fence 3 way.
- 8 way có barrier `crossing_on_highway` (gate/lift_gate/bollard) trên tuyến: `640496776`, `733919207`, `897389759`, `1569958280`, `1569589277`, `1569001131`, `1569001133`, `1570306250`.
- Tất cả barrier rows có `access_status=unknown`, `verification_status=osm_tag_spatial_link_unverified`; các raw tag `access=private`/`access=permissive` trên gate chỉ được ghi chú là cue, không phải bằng chứng.
- Với các way core có barrier crossing trong candidate graph (`640496776`, `733919207`, `897389759`, `1569958280`, `1569589277`), barrier node là vertex thực trong candidate graph và way đã được tách segment tại node barrier. Tuy nhiên access decision vẫn `unknown`; không thể kết luận barrier có chặn hay không.
- Các barrier của way buffer-only (`1569001131`, `1569001133`, `1570306250`) không có node trong candidate graph vì way không thuộc graph.

## 5. Các trường hợp access/evidence không đủ căn cứ

- 24/31 way mẫu thuộc inventory: 144 dòng static có `access_decision=unknown`, `evidence_status=osm_only`, `evidence_source_id` kết thúc bằng `E2:none` (48 dòng có thêm hash barriers-inventory). Không có dòng nào `allowed`, `prohibited` hoặc `conditional`.
- 7/31 way mẫu buffer-only: 42 dòng static không có record trong `access-decisions.csv`; `access_decision=no_decision` (lấy từ map manifest/roads.geojson), `evidence_status=not_checked`, `evidence_source_id=not_checked`. Không được diễn giải `no_decision` là allowed.
- Toàn bộ 5.394 dòng `access-decisions.csv` là `unknown`, `review_status=pending`, `E2:none`; không tồn tại evidence E2 đã xác minh trong nguồn hiện tại. Vì vậy không có trường hợp "evidence đã xác minh" để đưa vào matrix; cột `evidence_status` chỉ có `osm_only` hoặc `not_checked`.
- Các reason code thực tế xuất hiện trong 186 dòng static: `NO_E2_EVIDENCE_DEFAULT_UNKNOWN`, `NO_E2_EVIDENCE_ONEWAY_FORWARD_CUE`, `NO_E2_EVIDENCE_ONEWAY_BACKWARD_CUE`, `NO_E2_EVIDENCE_NON_MOTOR_HIGHWAY_CUE`, `NO_E2_EVIDENCE_FOOT_TAG_CUE`, `NO_E2_EVIDENCE_MOTORCAR_NO_CUE`, `NO_E2_EVIDENCE_MOTORCAR_DESTINATION_CUE`, `NO_E2_EVIDENCE_MOTOR_VEHICLE_DESTINATION_CUE`, `NO_E2_EVIDENCE_LIFECYCLE_EXCLUDED_CUE`, `NO_E2_EVIDENCE_LIFECYCLE_CONFLICT_CUE`, `NO_E2_EVIDENCE_BARRIER_CROSSING_CUE`, và `no_access_decision_row_buffer_only` cho buffer-only.
- Tag OSM như `motorcar=no`, `motorcar=destination`, `foot=designated`, barrier `access=private/permissive` chỉ là cue E0; audit xác nhận chúng không làm thay đổi decision khỏi `unknown`.

## 6. Các kiểm tra route thực tế bị `blocked_no_allowed_edges`

- **Tất cả 186 dòng `check_type=route_execution` có `actual_result=blocked_no_allowed_edges` và `status=blocked_no_allowed_edges`**: 62 dòng cho mỗi mode `foot`, `motorcycle`, `motorcar`; 93 `forward`, 93 `backward`.
- Nguyên nhân từ manifest graph: cả ba profile có `profile_status=no_allowed_edges`, `allowed_edges=0`, artifact profile `.hrag` có 0 node/0 edge. Do đó không thể thực thi bất kỳ tuyến thực tế nào và không thể xác nhận tính hợp lệ của một tuyến.
- Trong 186 dòng route execution:
  - 120 dòng tương ứng 20 way có candidate edge thật (20 × 6 = 120; `edge_id` lấy từ candidate `.hrag`).
  - 24 dòng tương ứng 4 way inventory bị loại khỏi graph (4 × 6 = 24; `way_in_candidate_graph=false`, không có `edge_id`).
  - 42 dòng tương ứng 7 way buffer-only (7 × 6 = 42; `way_in_candidate_graph=false`, không có `edge_id`).
- Không có route nào được giả lập, không có route ID/edge ID nào bị tự sinh. Với way không có edge trong candidate, cột `edge_id` để trống và ghi rõ lý do trong `notes`.

## 7. Phân loại phát hiện

| Nhóm | Bằng chứng trong audit | Kết luận |
|---|---|---|
| Source data | 24 way inventory có access row đầy đủ; 20 way có trong candidate graph khớp `way_id`/`direction`/`segment`; 4 way bị loại đúng danh sách `dropped_source_ways` (`HIGHWAY_NOT_CURRENT`). Way `1570303196` có `lifecycle_status=unverified_lifecycle`, raw tag `proposed=service`, vẫn nằm trong candidate graph. | Không phát hiện mismatch ID/field ở mẫu. Rủi ro source/lifecycle cần review: way `unverified_lifecycle` vẫn có edge trong graph (access vẫn `unknown`, không có route vì 0 allowed edges). |
| Access rule | 5.394/5.394 `unknown`; cue `motorcar=no/destination`, `foot=designated`, barrier private/permissive không bị đổi thành allowed/prohibited. | Không phát hiện vi phạm fail-closed ở dữ liệu access; tuy nhiên chưa có bằng chứng E2 nên không thể xác nhận access thực tế. |
| Topology | Candidate graph 4.960 node/10.710 edge; 20 way mẫu có đủ cả `+1` và `-1`; barrier crossing core là vertex và chia segment; buffer-only và way bị drop không có edge. | Không phát hiện lỗi topology trong phạm vi mẫu. Chưa thể kiểm tra tính kết nối của tuyến thực tế vì không có allowed edge. |
| Snap / lineage | Graph snapshot `osm-hoa-lac-2026-12-13` (API 2026-12-13) khác nhánh map PBF `2026-12-14T21:21:21Z` seq 5000; 24 way buffer-only chỉ có ở map; không có snapshot ID chung. | Đây là khác biệt lineage đã biết từ audit snapshot trước, không phải lỗi mới; đã ghi rõ trong cột `lineage` của từng dòng. |
| Serialization | Candidate `.hrag` đọc được bằng `read_adjacency`; edge ID/direction/way_id/segment khớp khi đối chiếu trong validation; profile `.hrag` 0 edge và `.hrw` 12 byte khớp manifest. | Không phát hiện lỗi serialization trong mẫu. |
| UI rendering | Không kiểm tra UI/API trong Task 4. | `not_checked` — ngoài phạm vi Task 4. |

## 8. Giới hạn chưa thể xác minh và đề xuất xử lý tiếp

1. **Không thể xác nhận tính hợp lệ của bất kỳ tuyến thực tế nào:** cả 3 profile graph đều `no_allowed_edges` (`allowed_edges=0`); 5.394 access decisions đều `unknown`; không có E2 evidence. `pass_static_only` không được dùng để kết luận route hợp lệ.
2. **Chưa có bằng chứng thực địa/E2:** cần bổ sung evidence E2/VNU theo từng way × mode × direction trước khi có allowed edge; không tự suy luận từ OSM tags/barrier tags/geometry.
3. **Barrier chưa được xác minh:** 1.704 barrier rows đều `access_status=unknown`, `osm_tag_spatial_link_unverified`; cần xác minh các gate/lift_gate/bollard/fence trọng yếu (đặc biệt 8 way crossing trong mẫu).
4. **Snapshot/source chưa thống nhất:** cần chốt canonical snapshot cho graph (API 2026-12-13) và map/buffer (PBF 2026-12-14) theo đề xuất của audit snapshot trước; chưa sửa manifest/rebuild trong Task 4.
5. **Buffer-only ngoài graph/inventory/access:** 7 way buffer-only mẫu (và tổng 24 way buffer-only) không có access record, map gắn `no_decision`; cần quyết định scope buffer và quy trình access riêng, không suy luận allowed.
6. **Per-edge access state không được expose trong profile artifact:** manifest chỉ có aggregate states; profile `.hrag` 0 edge. Audit chỉ xác minh được access decision ở cấp way×mode×direction và edge tồn tại ở candidate graph, chưa xác minh được state per-edge trong graph engine.
7. **Regression tests cho Task 5:** đã bổ sung ở [`tests/test_data_regression.py`](../../tests/test_data_regression.py) và [`tests/test_graph_snapshot_consistency.py`](../../tests/test_graph_snapshot_consistency.py); xem chi tiết §9.

### Kiểm tra đã chạy

| Kiểm tra | Kết quả |
|---|---|
| Sinh matrix 372 dòng từ nguồn thực tế, đọc candidate `.hrag` bằng `engine.formats.adjacency.read_adjacency` | 31 way, 372 case_id duy nhất, 186 static + 186 route_execution |
| Validation chéo CSV ↔ inventory/access/valid GeoJSON/barriers/candidate `.hrag` (Python inline) | `errors=0`; mọi `edge_id` khớp đúng `way_id` và chiều; không có `allowed`/`prohibited`; tất cả highway class inventory có mặt; tất cả 31 way đủ 12 tổ hợp (3 mode × 2 direction × 2 check_type); file LF, không CRLF |
| Đối chiếu thống kê CSV với báo cáo | static: `foot/motorcycle/motorcar` = 62/62/62; route blocked = 62/62/62 (tổng 186); direction 93/93 mỗi check type |
| `python -m pytest tests/test_graph_snapshot_consistency.py -q` | `17 passed` (Task 4 baseline; sau Task 5: 23 test trong file, tổng 47 passed khi chạy cùng `test_data_regression.py`) |
| `git status --short` | Task 4 chỉ có file mới trong `docs/reports/`; Task 5 chỉ thêm/sửa test + cập nhật báo cáo này |

## 9. Regression tests (Task 5)

Bổ sung 17 test trong `tests/test_data_regression.py` (gồm 8 ca parametrized cho geometry) và 6 test trong `tests/test_graph_snapshot_consistency.py`, không sửa mã nguồn sản xuất hay dữ liệu nguồn. Các test kiểm tra trực tiếp hành vi production (`build_roads`, `validate_gis`, `clip_study_area`, graph builder/engine, `audit_graph_snapshot_consistency`) trên dữ liệu thật hoặc fixture tạm:

| Nhóm | Nội dung kiểm tra | Test tiêu biểu |
|---|---|---|
| A. Snapshot/provenance | Inventory đổi nhưng manifest chưa cập nhật → fail cả 3 checksum inventory; manifest trỏ sai file/path; boundary checksum lệch giữa snapshot và KML manifest; lệch version inventory giữa map và graph manifest; `snapshot_id` graph lệch → fail lineage; raw content đổi → fail checksum nhưng khác ngày API/PBF vẫn là `WARN`, không claim single atomic snapshot | `test_inventory_change_without_manifest_update_fails_all_inventory_checks`, `test_manifest_reference_wrong_file_or_wrong_path_fails`, `test_boundary_checksum_disagreement_between_manifests_fails`, `test_inventory_version_mismatch_between_map_and_graph_manifest_fails`, `test_graph_snapshot_id_mismatch_fails_lineage_not_warn`, `test_raw_content_mismatch_fails_checksums_but_date_difference_stays_warn` |
| B. ID join/data integrity | Join prefix `way/` giữ đúng `osm_id`/`osm_way_id`; reject `osm:way/`, `way/abc`, thiếu prefix; thiếu access record → `no_decision` (khác `unknown`, kể cả way buffer-only); record thiếu slot hoặc trùng `way×mode×direction` bị reject; way không có inventory → `inventory_matched=False`; orphan access bị reject; trùng feature key `(osm_id, part_id, zone)` bị reject trong khi nhiều part của cùng way vẫn là 1 unique way | `test_way_prefix_joins_valid_access_and_inventory`, `test_namespaced_and_malformed_way_ids_are_rejected`, `test_missing_access_record_stays_no_decision_and_incomplete_record_fails`, `test_duplicate_access_and_inventory_rows_are_rejected`, `test_way_without_inventory_is_not_matched_and_orphan_access_is_rejected`, `test_duplicate_feature_key_rejected_while_split_parts_stay_one_way`, `test_buffer_only_without_access_record_gets_no_decision` |
| C. Geometry/topology data validation | Reject geometry thiếu/rỗng/sai kiểu/ít điểm/`NaN`/`Infinity`/ngoài WGS84/trùng điểm liền kề; `clip_way` tách core+buffer và multi-part cùng zone với `osm_id`, `part_id`, `zone`, `orig_wkt`, `inside_core`, `inside_buffer`, `is_clipped` ổn định; nhiều feature cùng OSM way vẫn tách part/edge identity; hai way cắt nhau không có endpoint chung vẫn rời nhau (không tạo node/connection giả) | `test_validate_gis_reports_missing_malformed_and_invalid_coordinates`, `test_export_map_layers_rejects_malformed_geometry`, `test_clip_way_multizone_keeps_source_provenance`, `test_clip_way_multipart_same_zone_keeps_identity_and_distinct_part_ids`, `test_clip_way_inside_core_is_not_clipped`, `test_graph_feature_parts_and_edges_are_distinct_identities`, `test_crossing_features_without_shared_endpoint_stay_disconnected` |
| D. Lifecycle/graph inclusion | Trên inventory thật: 16 way `construction`/`proposed` bị loại khỏi graph với `HIGHWAY_NOT_CURRENT`, 883 way hiện trạng còn trong candidate và khớp manifest; rebuild access decisions thật ra byte-identical, toàn bộ `unknown`/`osm_only`/`pending`, barrier crossing vẫn `unknown`; cả 3 profile thật có `allowed_edges=0`, không có trạng thái `allowed`, route trả `no_allowed_edges`/`EVIDENCE_UNVERIFIED` | `test_real_inventory_graph_excludes_construction_and_proposed_and_matches_manifest`, `test_real_access_decisions_rebuild_is_byte_identical_and_fail_closed`, `test_real_graph_profiles_have_no_allowed_edges_and_route_fails_closed` |

### Kiểm tra đã chạy (Task 5)

| Lệnh | Kết quả |
|---|---|
| `python -m pytest tests/test_data_regression.py tests/test_graph_snapshot_consistency.py -q` | `47 passed` (1 warning shapely khi tạo fixture `NaN` trong test, không phải lỗi sản xuất) |
| `python -m pytest -q` | `235 passed` toàn bộ test suite |
| `python -m pytest --collect-only -q` | 235 test được thu thập |

**Giới hạn còn lại:** các test không chạy lại pipeline rebuild graph/map từ raw OSM; không xác minh evidence E2/VNU; không giải quyết khác biệt snapshot API 2026-12-13 và PBF 2026-12-14; warning shapely đến từ fixture test.
