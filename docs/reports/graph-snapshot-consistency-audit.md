# Audit tính nhất quán snapshot Graph và GIS — Hòa Lạc

> **Phạm vi:** Task 1 audit read-only trên dữ liệu/manifest/code hiện có; Task 2 (cùng ngày) chỉ reconcile checksum boundary và provenance trong manifest/tài liệu/test, không rebuild artifact.
> **Ngày audit:** 2026-12-24.
> **Nguồn đối chiếu:** `data/processed/graphs/manifest.json`, `data/manifests/osm-hoa-lac-snapshot.json`, `data/manifests/osm-hoa-lac-bbox-extract.json`, `data/derived/roads-inventory.csv`, `data/derived/access-decisions.csv`, `data/processed/hoa-lac-valid.geojson`, `data/derived/map-layers/manifest.json`, `docs/reports/data-quality-report.md`, `docs/reports/graph-build-report.md`, cùng script lineage.
> **Lưu ý thiếu file bắt buộc:** `docs/reports/route-validity-audit.md` **không tồn tại** trong repo tại thời điểm audit; tên này chỉ xuất hiện như đầu ra tương lai trong `docs/ke-hoach/phase-07-tich-hop-va-kiem-thu-he-thong.md`. Không có nội dung để đọc/đối chiếu.

## 1. Kết luận điều hành

- **Không phát hiện mismatch nội dung (tag, version, timestamp, node refs, geometry, độ dài) trên 899 way chung** giữa inventory và PBF extract. Cả hai nguồn đều cho cùng 899 OSM way với cùng version/timestamp/tags/node refs/tọa độ; GeoJSON `valid` cũng khớp hoàn toàn tags và `orig_wkt` với inventory, phần geometry sau clip/split khớp chính xác phép giao với boundary.
- **Khác biệt thực sự là phạm vi (scope) và thời điểm trích xuất**, không phải nội dung 899 way chung:
  - Graph package chỉ dùng **899 way inventory** (sau khi loại 16 way `construction`/`proposed` còn **883 way**), snapshot id ghi `osm-hoa-lac-2026-12-13` (hard-code trong `engine/graph/pipeline.py`).
  - Map layer (`hoa-lac-valid.geojson` → `roads.geojson`) có **923 way duy nhất / 944 feature**: 899 way inventory + **24 way buffer-only** chỉ có trong PBF extract/buffer candidate; trong đó 9 way inventory bị tách thành cả core và buffer.
  - **40 way trên map không có trong graph**: 24 way buffer-only + 16 way `construction`/`proposed` bị graph loại đúng theo chính sách `HIGHWAY_NOT_CURRENT`.
- **Hai artifact chưa thể coi là cùng một baseline snapshot duy nhất:** graph gắn nhãn snapshot API 2026-12-13; map được sinh từ PBF extract replication 2026-12-14T21:21:21Z (seq 5000) + buffer candidate provisional. Tuy nhiên, với 899 way chung, nội dung được chứng minh tương đương từng object.
- **Chưa đủ căn cứ để tự chọn canonical snapshot mới** trong audit này. Đề xuất để Thịnh review: lấy PBF extract `2026-12-14T21:21:21Z` (seq 5000) làm nguồn chuẩn nếu muốn một baseline duy nhất cho cả core + buffer, đồng thời chốt rõ scope graph có bao gồm 24 way buffer-only hay không. Không có thay đổi dữ liệu nào được thực hiện trong Task 1.

## 2. Bảng nguồn, thời điểm và lineage

Phân biệt rõ: **thời điểm tải API**, **replication timestamp của PBF**, **timestamp từng OSM object**, và **thời điểm chạy xử lý**.

| Nguồn / artifact | Định danh | Thời điểm tải / replication | Timestamp OSM object | File nguồn | SHA-256 | Quy mô | Script sinh |
|---|---|---|---|---|---|---|---|
| OSM API map response (Phase 1) | `source_id=osm-hoa-lac-study-area` (manifest `osm-hoa-lac-snapshot.json`); không có snapshot timestamp đơn nhất | `retrieved_at_utc=2026-12-13T14:44:51Z` | Toàn response: `2012-03-05T04:46:13Z` → `2026-12-11T10:16:51Z`. Node/way max `2026-12-05T08:32:33Z`; relation max `2026-12-11T10:16:51Z`. 899 inventory way: `2021-06-14T04:05:06Z` → `2026-12-05T08:32:33Z` | `data/raw/osm-hoa-lac-osm-api-map.xml` (5,810,591 B) | `af4756db412ebc38fc1d208f5d1dd88af170b3d3be2103aa2ba09fbe643ca92a` | 19,630 node; 4,253 way; 61 relation; 1,060 highway way trong bbox; 899 highway way giao core polygon | Nguồn cho `scripts/build_roads_inventory.py` |
| Roads inventory (Phase 1) | 899 row, không có cột snapshot_id trong CSV | Sinh từ XML trên | Kế thừa per-object timestamp của XML | `data/derived/roads-inventory.csv` (550,605 B) | `066bd9c732b86e739d107be4765fc6d9307e6c98454351dedc95d1c67edf2952` | 899 way duy nhất; 38 cột; `geometry_complete=true`, `missing_node_count=0`; tất cả `access_status=unknown` | `scripts/build_roads_inventory.py`; đã đối chiếu độc lập lại 899/899 row với XML |
| Geofabrik Vietnam PBF | Nguồn gốc PBF | `osmosis_replication_timestamp=2026-12-14T21:21:21Z`; sequence `5000` (đọc trực tiếp header bằng pyosmium) | — | `data/raw/vietnam-261214.osm.pbf` (335,709,472 B, ngoài Git) | `b61c94ba2913d718c45e41ca277e36def350d280f29ce0337912601b9e8a33ae` | PBF toàn Vietnam | Input cho `osmium extract` |
| Bbox extract Hòa Lạc | `source_id=osm-hoa-lac-bbox-extract`; `status=extracted_verified_for_phase2_connectivity_check_buffer_not_final` | Kế thừa replication `2026-12-14T21:21:21Z`, seq 5000 từ PBF nguồn | Extract: `2012-03-05T04:46:13Z` → `2026-12-11T10:16:51Z` (đọc lại bằng pyosmium). Way max `2026-12-05T08:32:33Z` | `data/processed/osm/hoa-lac-bbox-extract.osm.pbf` (257,424 B) | `a847f6b21aa204f258752d1eedf7f6efe10adedd8030bf30fd83b6ce55be7500` | 25,061 node; 5,001 way; 77 relation; 1,328 highway way; bbox yêu cầu `[105.4755,20.9885,105.5245,21.0275]` | `osmium extract` 1.19.1, strategy `smart` |
| Valid GeoJSON | `name=hoa-lac-valid`; không có snapshot_id/version fields trong properties | PBF extract 2026-12-14; clip chạy `2026-12-17T07:52:17Z` | Không lưu version/timestamp trên feature; kế thừa gián tiếp qua PBF/node refs | `data/processed/hoa-lac-valid.geojson` (721,077 B) | `8e637b8a0c7c8eba5b14fdb34ec0051e2b905241068e73746df8713590110df1` | 944 feature; 923 way duy nhất; core 904 feature / buffer 40 feature; 75 feature từ 56 way bị clip; 4 đoạn ngắn bị lọc | `scripts/clip_study_area.py` → `scripts/validate_gis.py` |
| Boundary core | `hoa-lac-study-area.geojson` | Không phải snapshot OSM; trích từ Google My Maps/VNU KML | — | `data/boundary/hoa-lac-study-area.geojson` (11,857 B) | `7a4a3799608f3a99c259c2b9f0e5ead334d4d4fe82cc0a2e183edce368f4816b` | 1 Polygon core | `scripts/kml_placemark_to_geojson.py` (theo manifest VNU KML) |
| Boundary buffer candidate | `provisional_not_for_final_use` | Dùng cho clip ngày 2026-12-17 | — | `data/boundary/hoa-lac-buffer-candidate.geojson` (22,341 B) | `e3a655e557087a603a65a168e31586f526beb9887a7584ce44059c1b6d457028` | Core + 2 buffer component (Cổng 3, Cổng 4) | Sinh từ review corridor (`clip_study_area.py` nhận 3 role boundary) |
| Access decisions | Không có cột snapshot_id | Sinh từ inventory + barrier inventory | Kế thừa inventory | `data/derived/access-decisions.csv` (1,960,398 B) | `af51e3c1f333a8e6c4428a3cfae85f6bb80f76e974ea3073f3c038e2e5374c75` | 5,394 row = 899 way × 3 mode × 2 direction; **tất cả `decision=unknown`** | `scripts/build_access_decisions.py` |
| Map layers manifest | Không có snapshot_id; chỉ có hash file nguồn/output | — | — | `data/derived/map-layers/manifest.json` (3,141 B) | `e93388e38c96910c54731ac95dc71f86911a865e5212b820c92b0f8d465c6f9a` | 944 road feature; 1,704 barrier feature | `scripts/export_map_layers.py`; `roads.geojson` SHA `e730f9ff...` khớp manifest |
| Graph package | `snapshot_id=osm-hoa-lac-2026-12-13` (hard-code tại `engine/graph/pipeline.py:32`) | Không ghi replication timestamp; suy ra từ inventory XML API 2026-12-13 | Kế thừa inventory | `data/processed/graphs/manifest.json` (9,165 B) | Manifest tự thân không ghi hash; các artifact con khớp hash (mục 4) | 4,960 node; 10,710 directed edge; 883 way hiện trạng (899 − 16 way `HIGHWAY_NOT_CURRENT`); 0 POI; 0 snap node | `python -m engine.graph.pipeline` |

### 2.1. Lineage và các điểm cần lưu ý

1. **Inventory và graph cùng nhánh XML API:** `osm-hoa-lac-osm-api-map.xml` → `roads-inventory.csv` → `engine.graph.pipeline` → `manifest.json` + `.hrag`/`.hrw`. Graph manifest chỉ khóa `inventory_sha256` và `inventory_rows`, không khóa hash XML hay boundary.
2. **Map và `valid.geojson` đi nhánh PBF:** `vietnam-261214.osm.pbf` (replication 2026-12-14) → `hoa-lac-bbox-extract.osm.pbf` → `clip_study_area.py` → `validate_gis.py` → `hoa-lac-valid.geojson` → `export_map_layers.py` → `roads.geojson` + manifest. Map manifest khóa hash `valid.geojson`, `roads-inventory.csv`, `access-decisions.csv`, nhưng **không ghi snapshot_id hay hash PBF/XML nguồn**.
3. **Kiểm chứng độc lập nội dung nguồn:** parse lại XML API và PBF extract bằng script audit:
   - XML → inventory: 899/899 khớp `version`, `timestamp`, toàn bộ tags (`raw_tags_json`), `node_ids`, `geometry_wgs84`; cột `highway`/`name` cũng khớp raw tags. Không có node ref thiếu.
   - PBF extract → inventory: 899/899 khớp `version`, `timestamp`, tags, node refs, tọa độ. Khác biệt duy nhất là PBF không lưu metadata `changeset`/`uid`/`user` (PBF trả changeset rỗng/0), nên không thể đối chiếu `changeset` từ PBF; không phải khác biệt dữ liệu way.
4. **Checksum boundary trong manifest Phase 1 (đã reconcile ở Task 2):** `osm-hoa-lac-snapshot.json` từng ghi `boundary_sha256=68c4a837...` nhưng file boundary hiện tại có SHA `7a4a3799...` (đúng như `data-quality-report.md` ghi). `68c4a837...` khớp phiên bản boundary cũ ở commit `459b06f` khi hash với CRLF; boundary hiện tại (từ `e16fec1`) là LF và hash `7a4a3799...`. Kiểm tra Task 2 xác nhận geometry/tọa độ hai phiên bản giống hệt nhau; khác biệt chỉ là metadata properties và line-ending chuẩn hóa. Manifest `osm-hoa-lac-snapshot.json` và `docs/data-reproducibility.md` đã cập nhật sang `7A4A3799...F4816B`; chi tiết ở mục 5.1.1.
5. **Thời điểm xử lý không phải thời điểm dữ liệu:** `clip_study_area.py` chạy 2026-12-17; PBF có replication 2026-12-14; API tải 2026-12-13. Không được gộp các mốc này thành một "snapshot date".

## 3. Đối chiếu tập OSM way ID

Chuẩn hóa `way/<id>` → `<id>` trước khi so sánh.

| Tập | Số way unique | Số feature | Ghi chú |
|---|---:|---:|---|
| Inventory (`roads-inventory.csv`) | 899 | — | 899 way duy nhất, không trùng |
| Valid GeoJSON (`hoa-lac-valid.geojson`) | 923 | 944 | Core: 904 feature / 899 way; buffer: 40 feature / 33 way |
| Giao nhau inventory ∩ valid | **899** | — | Tất cả inventory way đều có mặt trong valid GeoJSON |
| Chỉ có trong inventory | **0** | — | Không thiếu way nào ở valid GeoJSON |
| Chỉ có trong valid GeoJSON | **24** | 27 | Toàn bộ là buffer-only, chỉ nằm ở zone `buffer` |
| Core-only vs buffer-only | core 899 way; buffer 33 way (9 inventory + 24 buffer-only) | core 904; buffer 40 | 9 way inventory xuất hiện ở cả core và buffer |
| Map layer roads (`roads.geojson`) | 923 | 944 | Giữ nguyên scope valid GeoJSON; 917 feature join access record, 27 feature `no_decision` |
| Graph package | 883 way (suy ra từ inventory − 16 dropped) | 10,710 cạnh có hướng | Không có 24 buffer-only; không có 16 way `construction`/`proposed` |

### 3.1. 24 way buffer-only (chỉ có trong valid GeoJSON / map, không có trong inventory và graph)

`896412980, 1213862157, 1213862160, 1241374528, 1242183438, 1551903470, 1569001130, 1569001131, 1569001132, 1569001133, 1569001134, 1569907114, 1569960905, 1569960906, 1569960910, 1570281036, 1570306250, 1570306256, 1570306273, 1570311895, 1570311896, 1570311897, 1570311898, 1570314316`

- Phân bố highway: residential 12, tertiary 6, construction 3, footway 3, trunk 2, service 1.
- 3 way bị tách 2 part trong buffer: `1213862160`, `1570311898`, `1570314316` (27 feature từ 24 way).
- 8/24 way có mặt trong XML API (`896412980`, `1213862157`, `1213862160`, `1242183438`, `1569001131`, `1569001132`, `1569001133`, `1569001134`) nhưng không được chọn vì không giao core polygon; 16/24 chỉ có trong PBF extract (ngoài bbox API hoặc mới hơn).
- 24 way này **không có access record** trong `access-decisions.csv` (map gắn `no_decision`), không được xóa theo ràng buộc Task 1.

### 3.2. Way bị tách thành nhiều part / nhiều zone

Tổng cộng **17 way** có >1 feature (tạo 21 feature chênh lệch so với 923 way → 944 feature):

| Nhóm | Số way | OSM way ID | Chi tiết |
|---|---:|---|---|
| Xuất hiện cả core và buffer | 9 | `640496776, 1216158205, 1289075474, 1569609412, 1569958643, 1569958645, 1570280676, 1570306257, 1570306259` | 4 way có 3–4 part: `1289075474` (core + 3 buffer), `1569958643` (core + 2 buffer), `1570306257` (core + 2 buffer); còn lại 2 part |
| Core-only bị tách | 5 | `1318794023, 1433296678, 1446456740, 952579890, 957752518` | `1318794023`, `952579890`, `957752518` bị clip (`is_clipped=true`); `1433296678`, `1446456740` có `is_clipped=false` nhưng bị tách 2 part do geometry tự chạm/trùng đỉnh, union 2 part khớp tuyệt đối geometry gốc |
| Buffer-only bị tách | 3 | `1213862160, 1570311898, 1570314316` | Mỗi way 2 part, `is_clipped=true` |

- Tổng số way bị clip: **56 way**, sinh **75 feature** bị đánh dấu `is_clipped=true`; 4 đoạn ngắn < 0.01 m bị lọc (không lưu ID trong summary/report hiện có).
- 2 way `1433296678`, `1446456740` không phải mismatch dữ liệu nhưng là điểm cần lưu ý khi thống kê theo `is_clipped`: chúng bị tách part dù không cắt boundary.

Danh sách 56 way bị clip:
`640496776, 896262522, 896412980, 896414635, 896500030, 896548431, 897393648, 898252085, 952579890, 952584720, 952586031, 952863373, 954119777, 954246262, 954296316, 954304508, 956686189, 956688689, 957752518, 1051440599, 1055287669, 1072584016, 1073109944, 1092053804, 1180134706, 1193924635, 1212165123, 1213862157, 1213862160, 1216158205, 1241374528, 1242183438, 1289075474, 1299902913, 1300477566, 1314324281, 1318794023, 1364735061, 1364735062, 1569059109, 1569589277, 1569609412, 1569958643, 1569958645, 1569960910, 1570280663, 1570280676, 1570300290, 1570300293, 1570306250, 1570306257, 1570306259, 1570311898, 1570314316, 1574335971, 1581141799`

## 4. Đối chiếu nội dung dữ liệu (899 way chung)

| Trường / khía cạnh | Kết quả inventory ↔ XML | Kết quả inventory ↔ PBF extract | Kết quả inventory ↔ valid GeoJSON | Kết luận |
|---|---|---|---|---|
| `highway`, `name`, raw tags | 899/899 khớp raw XML tags; cột `highway`/`name` khớp `raw_tags_json` | 899/899 khớp toàn bộ tags | 899/899 `tags_json` khớp `raw_tags_json` inventory; property `highway` khớp | **Nhất quán 100%** |
| OSM `version`, `timestamp` | 899/899 khớp | 899/899 khớp `version` và `timestamp` | GeoJSON không lưu version/timestamp → không so trực tiếp | **Nhất quán** qua chuỗi inventory ↔ PBF; giới hạn ở GeoJSON không mang metadata |
| `changeset` | 899/899 khớp XML | PBF không có changeset (metadata bị bỏ) → không so được | Không có | **Không xác minh được từ PBF**; XML xác nhận |
| Geometry gốc | 899/899 `geometry_wgs84` khớp toàn bộ node refs + tọa độ XML | 899/899 tọa độ way khớp từng vertex, node refs khớp | 899/899 `orig_wkt` khớp từng đỉnh `geometry_wgs84` inventory (sai khác ≤ 1e-12°) | **Nhất quán 100%** trước clip |
| Geometry sau clip/split | — | — | Với từng way: `union(feature geometries) = orig ∩ (core ∪ buffer)` sai khác chiều dài < 1e-8; từng zone `core`/`buffer` khớp `orig ∩ zone`; part_id liên tục 0..n−1 | **Nhất quán**; khác biệt chỉ do clip/split có chủ đích |
| Chiều dài | — | — | `length_m` từng feature khớp chiều dài UTM EPSG:32648 tự tính lại, sai khác làm tròn ≤ 1 mm (max 0.0 m ở độ chính xác in); tổng chiều dài feature 123.947 km | **Nhất quán** |
| Node refs đầy đủ | 899/899 đủ, `missing_node_count=0` | 899/899 node refs khớp; `osmium check-refs` manifest báo 0 node thiếu trong way | GeoJSON không lưu node refs, chỉ có tọa độ | **Nhất quán** phía nguồn |
| Số cạnh / node graph | — | — | Graph counts tự dựng lại từ 883 way inventory: 4,960 unique node, 5,355 segment × 2 = 10,710 directed edge, khớp manifest | **Nhất quán** với inventory phạm vi hiện trạng |

### 4.1. Bảng mismatch / khác biệt cụ thể

Không có mismatch nội dung nào trên 899 way chung. Các khác biệt phạm vi và policy:

| Loại | OSM way ID | Nguồn có | Nguồn không có | Phân loại |
|---|---|---|---|---|
| Buffer-only (không thuộc core, chỉ vào map) | 24 ID tại mục 3.1 | PBF extract, valid GeoJSON, map roads | Inventory XML, graph package, access-decisions | Khác phạm vi có chủ đích (buffer provisional); **chưa phải mismatch nội dung** |
| `construction` (11) + `proposed` (5) bị graph loại hiện trạng | `1109241087, 1180134706, 1188624810, 1188624818, 1188624820, 1193924626, 1193924634, 1193924635, 1193924636, 1193924637, 1318794024, 1364735061, 1364735062, 1364735070, 1565093178, 1570327495` | Inventory, valid GeoJSON, map roads (hiển thị để audit) | Graph package (`dropped_source_ways`, reason `HIGHWAY_NOT_CURRENT`) | Khác policy hiển thị vs định tuyến; đúng quy tắc fail-closed |
| Clip tạo nhiều feature / nhiều zone | 17 way tại mục 3.2 (56 way clip tại mục 3.2) | Valid GeoJSON, map roads (dạng part) | Inventory (1 row/way, geometry đầy đủ) | Xử lý hình học có chủ đích, đã chứng minh bảo toàn geometry |
| Boundary hash stale trong manifest | Không áp dụng way ID | File boundary thực tế `7a4a3799...` | Giá trị cũ `68c4a837...` trong `osm-hoa-lac-snapshot.json` | Đã cập nhật ở Task 2 sang `7a4a3799...`; lỗi provenance/checksum, không phải mismatch OSM way |
| Graph snapshot_id vs map lineage | Không áp dụng way ID | Graph ghi `osm-hoa-lac-2026-12-13` | Map dựa PBF replication `2026-12-14T21:21:21Z` | Chưa có snapshot_id thống nhất giữa graph và map manifest |

## 5. Kiểm tra SHA-256, manifest và graph package

### 5.1. Checksum artifact

| Artifact / giá trị manifest | Kỳ vọng | Thực tế | Kết quả |
|---|---|---|---|
| `roads-inventory.csv` ↔ snapshot manifest | `066bd9c7...f2952` | `066bd9c7...f2952` | PASS |
| `roads-inventory.csv` ↔ graph manifest `inventory_sha256` | `066bd9c7...f2952` | khớp file hiện tại | PASS |
| `roads-inventory.csv` ↔ map manifest `roads_inventory_csv` | `066bd9c7...f2952` | khớp | PASS |
| `hoa-lac-osm-api-map.xml` ↔ snapshot manifest | `af4756db...ca92a` | khớp | PASS |
| Boundary core ↔ snapshot manifest (trước Task 2) | `68c4a837...87f1c` | file hiện tại `7a4a3799...f4816b` (khớp `data-quality-report.md`) | **FAIL (stale hash; khớp bản cũ CRLF commit `459b06f`)** |
| Boundary core ↔ snapshot manifest (sau Task 2) | `7a4a3799...f4816b` | file hiện tại `7a4a3799...f4816b` | **PASS** |
| PBF extract ↔ bbox-extract manifest output | `a847f6b2...be7500` | khớp | PASS |
| PBF Vietnam nguồn ↔ bbox-extract manifest input | `b61c94ba...8a33ae` | khớp | PASS |
| `valid.geojson` ↔ map manifest `valid_geojson` | `8e637b8a...110df1` | khớp | PASS |
| `access-decisions.csv` ↔ map manifest | `af51e3c1...74c75` | khớp | PASS |
| `barriers-inventory.csv` ↔ map manifest | `7282cfee...9e54` | khớp | PASS |
| `roads.geojson` (map output) | `e730f9ff...90e59` | khớp; 944 feature | PASS |
| `barriers.geojson` (map output) | `2815add2...1cad` | khớp; 1,704 feature | PASS |
| Graph candidate `hoa-lac-candidate.hrag` | `f111c103...658e2`, 261,647 B, 4,960 node / 10,710 edge | khớp hash, byte, counts | PASS |
| Graph profile `foot` `.hrag` + `.hrw` | `161eaf94...24138` / `e413c619...c195b` | khớp hash, byte; 0/0 node/edge | PASS |
| Graph profile `motorcycle` `.hrag` + `.hrw` | `aca13cc7...a9766` / `e413c619...c195b` | khớp hash, byte; 0/0 | PASS |
| Graph profile `motorcar` `.hrag` + `.hrw` | `496c875b...f02de` / `e413c619...c195b` | khớp hash, byte; 0/0 | PASS |
| Manifest `osm-hoa-lac-bbox-extract.json` ↔ data-quality-report | `36c387fe...303de` | khớp | PASS |

### 5.1.1. Reconcile checksum boundary (Task 2)

- **Giá trị trước:** `68C4A83722287928A91530DF930AAF7D7BFB906FF641FDB8E89291BD24187F1C` trong `data/manifests/osm-hoa-lac-snapshot.json` và `docs/data-reproducibility.md`.
- **Giá trị sau:** `7A4A3799608F3A99C259C2B9F0E5EAD334D4D4FE82CC0A2E183EDCE368F4816B` (SHA-256 thực tế của `data/boundary/hoa-lac-study-area.geojson` hiện tại, 11,857 B, LF, 561 dòng).
- **Đối chiếu lịch sử:**
  - Commit `459b06f`: raw SHA-256 `46422ec5cf10f543ce2f303e730b47c325abaa6134e018159110214cc61a1e15` (11,725 B, LF, 559 dòng). Nếu chuyển sang CRLF thì SHA-256 là `68c4a83722287928a91530df930aaf7d7bfb906ff641fdb8e89291bd24187f1c` — đúng hash cũ trong manifest. Vậy hash cũ là hash của bản cũ với biểu diễn CRLF, không phải hash file hiện tại.
  - Commit `e16fec1` (và hiện tại): raw SHA-256 `7a4a3799608f3a99c259c2b9f0e5ead334d4d4fe82cc0a2e183edce368f4816b`, LF; nếu chuyển sang CRLF sẽ là `b7b6c07c280810e284190337f0a2796f0312747ad153e153ddcf428b850e5faa`.
- **So sánh geometry/tọa độ:** `features[0].geometry` của `459b06f` và hiện tại giống hệt nhau (`Polygon`, 1 ring, 131 tọa độ; SHA-256 của mảng tọa độ JSON là `7ea41dc15d9a8860d749ace04393d166bde34f13d2565a73f4bf8dbcf2e45e51` ở cả hai). Khác biệt duy nhất giữa hai file là properties: thêm `source_geometry_type` và `geometry_conversion`, và đổi `generated_at_utc`; ngoài ra khác line-ending khi so hash cũ. **Không có thay đổi geometry.**
- **Lý do cập nhật:** đồng bộ trường checksum với bytes hiện có trong Git và loại bỏ hash CRLF không còn đại diện cho artifact; giữ nguyên các hash lịch sử (`46422ec5...`, `68c4a837...`) khi chúng mô tả đúng phiên bản cũ.
- **Kiểm tra tự động:** `tests/test_boundary_provenance.py` xác minh `boundary_sha256` trong manifest snapshot và `output_sha256` trong manifest VNU KML khớp SHA-256 file boundary hiện tại.

### 5.2. Graph package và quan hệ với nguồn

- `snapshot_id=osm-hoa-lac-2026-12-13` khớp **ngày tải** XML API (2026-12-13), nhưng không phải replication timestamp của PBF (2026-12-14) và bản thân snapshot là nhãn hard-code, không suy ra từ metadata file. Trong phạm vi 899 way chung, nội dung hai nguồn đã được chứng minh tương đương; nhãn graph chưa phản ánh nguồn PBF/map baseline.
- Graph source ghi `inventory_rows=899`, `inventory_sha256` khớp file; `evidence_gate=verified_access=False` và toàn bộ access decision là `unknown` (5,394/5,394 row trong `access-decisions.csv`).
- Graph loại đúng 16 way `HIGHWAY_NOT_CURRENT` = 11 `construction` + 5 `proposed`; 883 way còn lại sinh 4,960 node / 10,710 directed edge đúng như manifest.
- Profile modes:
  - `foot`: allowed 0; states `prohibited=1,974`, `unknown=8,736`; `profile_status=no_allowed_edges`, routable false.
  - `motorcycle`: allowed 0; states `conditional=22`, `prohibited=6,621`, `unknown=4,067`.
  - `motorcar`: allowed 0; states `conditional=122`, `prohibited=6,795`, `unknown=3,793`.
  - FIFO: 10,710 edge checked, 0 vi phạm cho cả 3 mode.
- Quan hệ với map: graph **883 way** ⊂ map **923 way**; map có thêm 40 way (24 buffer-only + 16 noncurrent graph bỏ). Vì vậy không thể nói graph và map layer là cùng một tập dữ liệu, nhưng trên 899 way inventory gốc chúng cùng nội dung nguồn.
- Barrier layer không nằm trong phạm vi đối chiếu sâu của Task 1; chỉ xác nhận hash/feature count khớp manifest.

## 6. Phân loại vấn đề

| Phân loại | Kết quả |
|---|---|
| **Cùng snapshot, nhất quán** | Inventory ↔ XML API 899/899 (version/timestamp/tags/node refs/geometry); graph ↔ inventory về hash, rows, counts (883 way hiện trạng); map ↔ valid GeoJSON ↔ inventory tags/orig geometry + access hash |
| **Khác thời điểm nhưng dữ liệu đã được chứng minh tương đương** | 899 way inventory từ API 2026-12-13 vs PBF extract replication 2026-12-14: trùng khớp hoàn toàn version/timestamp/tags/node refs/tọa độ (chỉ thiếu changeset metadata ở PBF) |
| **Khác geometry/tag/version** | **Không có** trên 899 way chung. Khác geometry trên map chỉ do clip/split có chủ đích và đã chứng minh bảo toàn tuyệt đối |
| **Thiếu nguồn để đối chiếu** | (1) `route-validity-audit.md` chưa tồn tại; (2) PBF thiếu changeset/uid/user; (3) GeoJSON không mang version/timestamp/node refs (phải đối chiếu qua PBF/inventory); (4) 4 đoạn ngắn bị lọc không có ID trong output; (5) chưa giải mã toàn bộ nội dung nhị phân `.hrag` ngoài hash/counts tái tính từ inventory |
| **Chưa đủ căn cứ chọn canonical snapshot** | Có: graph và map đang dùng hai mốc nguồn/nhãn khác nhau; map có 24 way buffer-only ngoài graph; manifest boundary có hash stale; graph/map manifest chưa ghi snapshot_id/lineage thống nhất. Cần Thịnh review scope buffer và quyết định canonical |

## 7. Đề xuất canonical snapshot (chưa thực thi)

**Đề xuất chờ Thịnh review, không tự ý chọn hay rebuild trong Task 1:**

1. **Ứng viên tự nhiên cho baseline core + buffer:** `hoa-lac-bbox-extract.osm.pbf` sinh từ `vietnam-261214.osm.pbf` replication `2026-12-14T21:21:21Z`, sequence `5000`, SHA `a847f6b2...be7500`. Lý do: chứa đủ 899 way inventory với nội dung giống hệt + 24 way buffer-only + 429 highway way ngoài inventory; map hiện tại đã dựa trên file này. Nếu chọn hướng này, cần chốt scope graph: (a) giữ graph chỉ core 899/883 way và ghi rõ map buffer là layer phụ lưu nguồn riêng, hoặc (b) mở rộng inventory/graph sang 923 way (hoặc tập buffer được duyệt) với access vẫn fail-closed `unknown`.
2. **Phương án bảo thủ nếu muốn giữ nguyên graph Phase 3:** giữ XML API `2026-12-13T14:44:51Z` làm baseline cho 899 way inventory/graph, nhưng phải ghi rõ trong manifest map rằng map dùng thêm PBF extract 2026-12-14 cho 24 way buffer-only; không dùng một nhãn `snapshot_id` chung cho cả hai khi chưa thống nhất. Cần sửa boundary hash stale trong `osm-hoa-lac-snapshot.json` và `docs/data-reproducibility.md`.
3. Dù chọn phương án nào, nên bổ sung `snapshot_id`/nguồn PBF-XML + replication timestamp + boundary hash chuẩn hóa vào map manifest và graph manifest, tránh hard-code ngày trong `engine/graph/pipeline.py`.

## 8. Artifact có thể phải rebuild và phụ thuộc

> Danh sách dự phòng nếu Thịnh chốt đổi canonical/bổ sung 24 way buffer vào graph hoặc sửa manifest. Task 1 không rebuild bất kỳ artifact nào.

| Artifact | Khi nào cần rebuild | Phụ thuộc / kéo theo |
|---|---|---|
| `data/manifests/osm-hoa-lac-snapshot.json` | Sửa `boundary_sha256` stale (`68c4...` → hash boundary canonical) và ghi rõ snapshot/replication | `docs/data-reproducibility.md`; kiểm tra lại manifest tham chiếu boundary |
| `data/derived/roads-inventory.csv` | Nếu chọn PBF extract làm canonical và/hoặc mở rộng inventory sang 24 buffer-only (923 way) | `access-decisions.csv` (thêm record cho 24 way, vẫn `unknown`), map layers, graph pipeline, docs/reports liên quan |
| `data/derived/access-decisions.csv` | Nếu inventory thay đổi hoặc cần record cho 24 buffer-only | `data/derived/map-layers/roads.geojson` + `manifest.json`; giữ fail-closed unknown |
| `data/processed/hoa-lac-valid.geojson` | Chỉ khi boundary/PBF/clip thay đổi; hiện tại khớp PBF extract + boundary và không có mismatch nội dung | `data-quality-report.md`, validation, map layers |
| `data/derived/map-layers/roads.geojson` + `manifest.json` | Nếu valid GeoJSON/access/inventory đổi hoặc cần ghi snapshot provenance | API/Web map layer dùng output này; manifest hash phải cập nhật |
| `data/processed/graphs/manifest.json` + `hoa-lac-candidate.hrag` + `hoa-lac-foot.hrag/.hrw`, `hoa-lac-motorcycle.hrag/.hrw`, `hoa-lac-motorcar.hrag/.hrw` | Nếu inventory/snapshot_id/scope thay đổi (kể cả thêm 24 buffer-only hoặc đổi canonical id) | `docs/reports/graph-build-report.md`, test/fixture graph, API graph loader |
| `docs/reports/graph-build-report.md` | Regenerate cùng graph package | Trích dẫn hash/counts mới |
| `docs/reports/data-quality-report.md` | Nếu rebuild clip/valid GeoJSON | Manifest/báo cáo QA |
| `docs/data-reproducibility.md` | Đồng bộ checksum boundary/snapshot canonical | Tài liệu phase |
| `docs/reports/route-validity-audit.md` | Chưa tồn tại; sẽ là artifact Phase 7 cần tạo sau khi chốt baseline | Route audit matrix, regression tests |

## 9. Các điểm chưa thể xác minh / rủi ro còn lại

1. `docs/reports/route-validity-audit.md` không có trong repo → không thể đối chiếu các kết luận route validity trước đó.
2. Không có một snapshot ID nguyên tử cho XML API; chỉ có thời điểm tải và timestamp từng object. Không thể chứng minh XML API và PBF Geofabrik phản ánh cùng một trạng thái database OSM tại một thời điểm, ngoài việc 899 way được chọn khớp hoàn toàn từng thuộc tính.
3. PBF extract thiếu metadata `changeset`, `uid`, `user`; không thể xác minh `changeset` của inventory từ PBF (chỉ xác minh từ XML). `osmium check-refs` với relation báo thiếu member ngoài bbox ở relation không phải multipolygon (theo manifest), không ảnh hưởng trực tiếp 899 way đã kiểm nhưng là giới hạn của extract.
4. GeoJSON không lưu `version`, `timestamp`, `node_ids`; việc tương đương version/timestamp dựa vào chuỗi chứng minh inventory ↔ PBF extract và tags/`orig_wkt` ↔ GeoJSON, không phải trường trực tiếp trong GeoJSON.
5. 4 đoạn ngắn bị lọc khi clip không có danh sách way ID trong summary/report hiện có; không thể audit từng đoạn nếu không chạy lại clip vào thư mục tạm.
6. Buffer candidate vẫn là `provisional_not_for_final_use`; 24 way buffer-only chưa được xác minh access/field, chưa có access record, không được suy luận `allowed`.
7. Chưa giải mã chi tiết toàn bộ edge-level bên trong `.hrag`; audit mới xác nhận hash/kích thước/counts manifest và tái tính counts node/edge từ inventory. Các test reload/verify của pipeline không được chạy lại trong Task 1.
8. Manifest graph ghi `snapshot_id=osm-hoa-lac-2026-12-13` nhưng `engine/graph/pipeline.py` hard-code giá trị này; nếu đổi canonical phải sửa code và rebuild, không chỉ sửa JSON.
9. Không audit sâu barrier inventory/layer và API/Web tiêu thụ graph/map; chỉ xác nhận checksum, counts và việc map `roads.geojson` khớp scope valid GeoJSON.
