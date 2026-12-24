# Kiểm tra nhất quán Graph/GIS snapshot (tự động)

> Sinh bởi `scripts/audit_graph_snapshot_consistency.py` (chỉ đọc, không rebuild).
> Tài liệu này là bản kiểm tra tự động; báo cáo điều tra chi tiết Task 1–2 vẫn ở
> `docs/reports/graph-snapshot-consistency-audit.md` và không bị ghi đè.
> Output deterministic: không chứa thời gian chạy hay giá trị ngẫu nhiên.

## Kết luận

- **Trạng thái toàn bộ:** `WARN`
- WARN: 1 khác biệt đã biết được giải thích; không có FAIL/NOT_CHECKED
- Quy tắc: `PASS` chỉ khi mọi kiểm tra quan trọng đã chạy và đạt; `FAIL` > `NOT_CHECKED` > `WARN` > `PASS`.

## Tổng hợp trạng thái

| Trạng thái | Số kiểm tra |
|---|---:|
| `PASS` | 30 |
| `WARN` | 1 |
| `FAIL` | 0 |
| `NOT_CHECKED` | 0 |

- Kiểm tra FAIL quan trọng: —
- Kiểm tra NOT_CHECKED quan trọng: —

## Chi tiết kiểm tra

| ID | Nhóm | Trạng thái | Quan trọng | Ghi chú |
|---|---|---|---|---|
| `required_inputs_present` | `provenance` | `PASS` | có | Đủ file đầu vào bắt buộc (không tính raw gitignored) |
| `manifest_reference_paths` | `provenance` | `PASS` | có | Các đường dẫn trong manifest khớp convention và tồn tại |
| `boundary_sha_snapshot_manifest` | `checksum` | `PASS` | có | Boundary core vs osm-hoa-lac-snapshot.json: SHA-256 matches manifest |
| `boundary_sha_kml_manifest` | `checksum` | `PASS` | có | Boundary core vs vnu-campus-map-kml.json: SHA-256 matches manifest |
| `inventory_sha_snapshot_manifest` | `checksum` | `PASS` | có | Inventory vs osm-hoa-lac-snapshot.json: SHA-256 matches manifest |
| `inventory_sha_graph_manifest` | `checksum` | `PASS` | có | Inventory vs graph manifest: SHA-256 matches manifest |
| `inventory_sha_map_manifest` | `checksum` | `PASS` | có | Inventory vs map-layer manifest: SHA-256 matches manifest |
| `valid_sha_map_manifest` | `checksum` | `PASS` | có | valid.geojson vs map-layer manifest: SHA-256 matches manifest |
| `access_sha_map_manifest` | `checksum` | `PASS` | có | access-decisions.csv vs map-layer manifest: SHA-256 matches manifest |
| `barriers_inventory_sha_map_manifest` | `checksum` | `PASS` | có | barriers-inventory.csv vs map-layer manifest: SHA-256 matches manifest |
| `roads_output_sha_map_manifest` | `checksum` | `PASS` | có | roads.geojson output vs map-layer manifest: SHA-256 matches manifest |
| `barriers_output_sha_map_manifest` | `checksum` | `PASS` | có | barriers.geojson output vs map-layer manifest: SHA-256 matches manifest |
| `roads_output_feature_count` | `checksum` | `PASS` | có | roads.geojson: feature count matches manifest (944) |
| `barriers_output_feature_count` | `checksum` | `PASS` | có | barriers.geojson: feature count matches manifest (1704) |
| `inventory_way_ids` | `id_scope` | `PASS` | có | Inventory có 899 way duy nhất, không trùng |
| `valid_geojson_way_ids_and_features` | `id_scope` | `PASS` | có | valid.geojson lệch kỳ vọng:  |
| `inventory_valid_overlap` | `id_scope` | `PASS` | có | Toàn bộ 899 way inventory có trong valid.geojson; 24 way còn lại là buffer-only |
| `buffer_only_ways` | `id_scope` | `PASS` | có | Có đúng 24 way buffer-only, chỉ xuất hiện ở zone buffer |
| `noncurrent_ways_excluded_from_graph` | `id_scope` | `PASS` | có | 16 way construction/proposed bị loại khỏi graph với reason HIGHWAY_NOT_CURRENT |
| `graph_scope_expected_from_manifest` | `id_scope` | `PASS` | có | Phạm vi graph dự kiến suy ra từ manifest/inventory: 883 way hiện trạng (899 inventory − 16 dropped_source_ways), không có buffer-only; chưa đọc/xác minh trực tiếp nội dung binary .hrag |
| `split_and_multizone_features` | `id_scope` | `PASS` | có | 17 way bị split thành nhiều part; 9 way xuất hiện cả core và buffer (944 feature ≠ 923 way) |
| `access_coverage` | `access` | `PASS` | có | 899 way inventory có đủ 5.394 quyết định = 899 × 3 mode × 2 direction |
| `access_fail_closed_unknown` | `access` | `PASS` | có | Không có unknown nào bị đổi thành allowed; no_decision không phải quyết định access |
| `buffer_only_no_decision_distinction` | `access` | `PASS` | có | 24 buffer-only way không có access record; 27 feature map là no_decision (không phải unknown) |
| `map_roads_access_propagation` | `access` | `PASS` | có | roads.geojson giữ nguyên quyết định access (917 feature records_joined, 27 no_decision) |
| `lineage_graph_source` | `lineage` | `PASS` | có | Graph dùng inventory từ OSM API XML 2026-12-13 (snapshot_id=osm-hoa-lac-2026-12-13) |
| `lineage_map_source` | `lineage` | `PASS` | có | GIS/map dựa PBF replication 2026-12-14T21:21:21Z (sequence 5000) |
| `lineage_cross_source` | `lineage` | `WARN` | có | Khác mốc nguồn đã biết: graph dùng XML API 2026-12-13, GIS/map dùng PBF replication 2026-12-14T21:21:21Z (seq 5000); không coi là cùng một snapshot nguyên tử; scope khác core/buffer (graph 883 way hiện trạng dự kiến suy ra từ manifest, chưa giải mã .hrag; map 923 way / 944 feature gồm 24 buffer-only) |
| `raw_xml_sha256` | `raw_source` | `PASS` | có | Raw OSM API XML: SHA-256 matches manifest |
| `raw_pbf_source_sha256` | `raw_source` | `PASS` | có | Raw PBF Vietnam nguồn: SHA-256 matches manifest |
| `raw_pbf_extract_sha256` | `raw_source` | `PASS` | có | PBF bbox extract: SHA-256 matches manifest |

## Phạm vi ID (không nhầm feature với OSM way)

| Tập | Giá trị |
|---|---:|
| Inventory rows | 899 |
| Inventory unique ways | 899 |
| Valid GeoJSON features | 944 |
| Valid GeoJSON unique ways | 923 |
| Buffer-only ways | 24 |
| Construction/proposed bị loại khỏi graph | 16 |
| Graph way hiện trạng (dự kiến, suy ra từ manifest) | 883 |
| Way bị split thành nhiều part | 17 |

Lưu ý mức độ xác minh graph: `inferred_from_manifest_inventory_minus_dropped_source_ways`; `binary_hrag_decoded=False`. 883 way là phạm vi dự kiến suy ra từ inventory − `dropped_source_ways`, **chưa xác minh trực tiếp nội dung binary `.hrag`**.

Zone feature counts: `buffer`=40, `core`=904

Buffer-only OSM way IDs (24):

`896412980, 1213862157, 1213862160, 1241374528, 1242183438, 1551903470, 1569001130, 1569001131, 1569001132, 1569001133, 1569001134, 1569907114, 1569960905, 1569960906, 1569960910, 1570281036, 1570306250, 1570306256, 1570306273, 1570311895, 1570311896, 1570311897, 1570311898, 1570314316`

Construction/proposed bị graph loại (16):

`1109241087, 1180134706, 1188624810, 1188624818, 1188624820, 1193924626, 1193924634, 1193924635, 1193924636, 1193924637, 1318794024, 1364735061, 1364735062, 1364735070, 1565093178, 1570327495`

Way bị split thành nhiều feature:

| OSM way ID | Số feature | Zone |
|---|---:|---|
| `640496776` | 2 | buffer, core |
| `952579890` | 2 | core |
| `957752518` | 2 | core |
| `1213862160` | 2 | buffer |
| `1216158205` | 2 | buffer, core |
| `1289075474` | 4 | buffer, core |
| `1318794023` | 2 | core |
| `1433296678` | 2 | core |
| `1446456740` | 2 | core |
| `1569609412` | 2 | buffer, core |
| `1569958643` | 3 | buffer, core |
| `1569958645` | 2 | buffer, core |
| `1570280676` | 2 | buffer, core |
| `1570306257` | 3 | buffer, core |
| `1570306259` | 2 | buffer, core |
| `1570311898` | 2 | buffer |
| `1570314316` | 2 | buffer |

## Access và fail-closed

- Tổng row access: 5394
- Số way inventory có access record: 899
- Phân bố decision: `unknown`=5394
- Inventory `access_status`: `unknown`=899
- Buffer-only way có access record: 0 (đúng fail-closed; map gắn `no_decision`, không phải `unknown`)
- Roads GeoJSON `access_record_status`: `no_decision`=27, `records_joined`=917

## Snapshot lineage (báo cáo riêng, không ép cùng snapshot ID)

| Thuộc tính | Giá trị |
|---|---|
| Graph XML API retrieved_at | `2026-12-13T14:44:51Z` |
| Graph snapshot ID | `osm-hoa-lac-2026-12-13` |
| PBF replication timestamp | `2026-12-14T21:21:21Z` |
| PBF replication sequence | `5000` |
| Boundary SHA-256 hiện tại | `7a4a3799608f3a99c259c2b9f0e5ead334d4d4fe82cc0a2e183edce368f4816b` |
| Cùng ngày lịch? | `False` |
| Tuyên bố cùng snapshot nguyên tử? | `False` |

Khác biệt scope: graph 883 way hiện trạng dự kiến (suy ra từ manifest, chưa giải mã .hrag) trên 899 way inventory; map 923 way / 944 feature gồm 24 way buffer-only.

## Nguồn raw (gitignored) và giới hạn

- Chế độ nguồn raw: `local_raw_files_available` (3/3 file có trên máy; 0 kiểm tra `NOT_CHECKED`).
- Tất cả raw XML/PBF có trên máy và đã được kiểm tra SHA-256 trực tiếp.
- Phân biệt lần chạy: có raw files → checksum raw được kiểm tra trực tiếp; clean checkout không có `data/raw` → raw checks `NOT_CHECKED` và kết luận toàn bộ không thể là `PASS`.

| Kiểm tra | Trạng thái | Ghi chú |
|---|---|---|
| `raw_xml_sha256` | `PASS` | Raw OSM API XML: SHA-256 matches manifest |
| `raw_pbf_source_sha256` | `PASS` | Raw PBF Vietnam nguồn: SHA-256 matches manifest |
| `raw_pbf_extract_sha256` | `PASS` | PBF bbox extract: SHA-256 matches manifest |

Không tự động hóa trong công cụ này (giữ ở báo cáo điều tra hoặc cần raw/tool ngoài):

- Đối chiếu từng object XML/PBF ↔ inventory (cần raw source; công cụ chỉ xác minh hash raw khi có file).
- Đọc trực tiếp header PBF bằng pyosmium để tái xác minh replication timestamp/sequence (hiện đọc từ manifest; raw PBF không có trong Git).
- Kiểm tra chi tiết nội dung geometry sau clip/split bằng shapely.
- Giải mã nhị phân `.hrag`: phạm vi 883 way hiện trạng chỉ được suy ra gián tiếp từ `roads-inventory.csv` − `dropped_source_ways`, chưa xác minh trực tiếp nội dung artifact graph.
- `docs/reports/route-validity-audit.md` (chưa tồn tại trong repo).

## Chạy lại

```bash
python scripts/audit_graph_snapshot_consistency.py
```

Hỗ trợ `--base-dir` và các cờ đường dẫn đầu vào/output (`--graph-manifest`, `--snapshot-manifest`, `--bbox-manifest`, `--kml-manifest`, `--map-manifest`, `--inventory`, `--access-decisions`, `--valid-geojson`, `--roads-geojson`, `--barriers-geojson`, `--boundary`, `--output-json`, `--output-md`).
