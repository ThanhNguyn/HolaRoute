# Bảng quyết định truy cập — Hòa Lạc (segment × direction × mode)

> **Trạng thái:** chốt access evidence theo fail-closed; **chưa có xác nhận từ ĐHQGHN/VNU hay cơ quan quản lý**. Toàn bộ 5.394 dòng giữ `unknown`; không có dòng `allowed`, `prohibited` hay `conditional`.
> **Ngày:** 18/12/2026
> **Đầu ra chính:** [`data/derived/access-decisions.csv`](../../data/derived/access-decisions.csv) — SHA-256 `AF51E3C1F333A8E6C4428A3CFAE85F6BB80F76E974EA3073F3C038E2E5374C75`; summary [`data/derived/access-decisions-summary.json`](../../data/derived/access-decisions-summary.json).
> **Nguồn:** `data/derived/roads-inventory.csv` (899 way, không sửa) + `data/raw/osm-hoa-lac-osm-api-map.xml` (SHA-256 `AF4756DB412EBC38FC1D208F5D1DD88AF170B3D3BE2103AA2BA09FBE643CA92A`) + `data/derived/barriers-inventory.csv` (1.704 barrier, SHA-256 `7282CFEE811413A274FEF359C1E41331139DB41E6D45878481F597469D6F9E54`).
> **Tái lập:** `python scripts/build_access_decisions.py`

## 1. Cấu trúc bảng và ánh xạ schema

Mỗi dòng là một ô `osm_way_id × mode × direction`; 899 way × 3 mode × 2 hướng = **5.394 dòng**. Enum dùng đúng `docs/architecture/schemas/gis.schema.json`:

| Cột | Ý nghĩa / enum |
|---|---|
| `osm_way_id` | OSM source ID của highway way (khóa truy nguyên về `roads-inventory.csv`) |
| `highway`, `lifecycle_status` | Lớp đường và phân loại vòng đời độc lập với access (`existing_osm_tagged`, `under_construction`, `proposed`, `unverified_lifecycle`) |
| `mode` | `foot` \| `motorcycle` \| `motorcar` |
| `direction` | `forward` (theo chiều geometry OSM) \| `backward` |
| `decision` | `allowed` \| `prohibited` \| `conditional` \| `unknown` (`accessState`) |
| `evidence_source` | Nguồn cụ thể cho từng dòng: XML snapshot + SHA-256, inventory, barrier inventory nếu có liên kết; ghi rõ `E2:none` |
| `reason_code` | Mã lý do fail-closed kèm cue OSM/barrier/lifecycle đã xét |
| `review_status` | `pending` \| `verified` \| `quarantined`; hiện toàn bộ `pending` |
| `evidence_status` | `osm_only` (enum `evidenceStatus`); chưa có nguồn E1/E2 làm thay đổi access |
| `review_priority` | `P1` (tag/barrier cụ thể hoặc mâu thuẫn lifecycle), `P2` (oneway, nhóm đường phi cơ giới, lifecycle bị loại), `P3` (mặc định) |
| `related_barrier_ids` | Barrier node/way không phải kerb có liên kết từ `barriers-inventory.csv` (kèm loại, quan hệ, priority) |
| `raw_tags_json` | Raw tags nguyên văn từ inventory |

Quy tắc áp dụng: không có bằng chứng E2 (văn bản/nội quy/id biển báo có ảnh + ngày + vị trí) → `unknown`; tag OSM `access/foot/motor_vehicle/motorcar/oneway/designated/destination/no` chỉ là cue E0, không phải kết luận pháp lý. Vòng đời `construction`/`proposed`/mâu thuẫn tag là loại trừ khỏi graph hiện trạng, không phải `prohibited`; các way này vẫn `unknown`.

## 2. Tóm tắt số lượng dòng

| Trạng thái | Số dòng | Tỷ lệ |
|---|---:|---:|
| `allowed` | 0 | 0% |
| `prohibited` | 0 | 0% |
| `conditional` | 0 | 0% |
| `unknown` | 5.394 | 100% |
| **Tổng** | **5.394** | **100%** |
| `review_status=pending` | 5.394 | 100% |

Theo mode (mỗi mode 1.798 dòng, đều `unknown`): `foot` 1.798; `motorcycle` 1.798; `motorcar` 1.798. Theo hướng (mỗi hướng 2.697 dòng, đều `unknown`): `forward` 2.697; `backward` 2.697.

Theo vòng đời: `existing_osm_tagged` 5.244 dòng (874 way); `under_construction` 66 (11 way); `proposed` 30 (5 way); `unverified_lifecycle` 54 (9 way).

Theo mã lý do:

| `reason_code` | Số dòng |
|---|---:|
| `NO_E2_EVIDENCE_DEFAULT_UNKNOWN` | 1.894 |
| `NO_E2_EVIDENCE_NON_MOTOR_HIGHWAY_CUE` | 1.968 |
| `NO_E2_EVIDENCE_ONEWAY_FORWARD_CUE` | 651 |
| `NO_E2_EVIDENCE_ONEWAY_BACKWARD_CUE` | 651 |
| `NO_E2_EVIDENCE_LIFECYCLE_EXCLUDED_CUE` | 96 |
| `NO_E2_EVIDENCE_LIFECYCLE_CONFLICT_CUE` | 54 |
| `NO_E2_EVIDENCE_BARRIER_CROSSING_CUE` | 36 |
| `NO_E2_EVIDENCE_FOOT_TAG_CUE` | 30 |
| `NO_E2_EVIDENCE_MOTORCAR_DESTINATION_CUE` | 8 |
| `NO_E2_EVIDENCE_MOTOR_VEHICLE_DESTINATION_CUE` | 4 |
| `NO_E2_EVIDENCE_MOTORCAR_NO_CUE` | 2 |

Theo ưu tiên rà soát: `P1` 134 dòng; `P2` 3.366 dòng; `P3` 1.894 dòng.

## 3. Barrier inventory đã đối chiếu

- `barriers-inventory.csv` có **1.704** đối tượng (20 node, 1.684 way): gate 12, lift_gate 6, bollard 1, block 1, kerb 1.679, fence 4, wall 1. Tất cả barrier giữ `access_status=unknown`; không có barrier nào tự chặn hay mở đường trong bảng quyết định.
- Chỉ **6 way trong inventory** có barrier node không phải kerb cắt ngang tuyến (đều P1): `640496776` (lift_gate `9840864491`), `1569589277` (bollard `12777639278`), `733919207`/`733919209` (gate `13430306192`/`13430306193`, `access=private`), `1569958280` (gate `14302097252`, `access=private`), `897389759` (gate `14305533006`, `access=permissive`). Các way này nhận `reason_code=NO_E2_EVIDENCE_BARRIER_CROSSING_CUE`, vẫn `unknown`.
- 2 way có fence chạy dọc (`1180134706`, `1581141799`) và 170 way có kerb cắt ngang được liên kết trong `related_barrier_ids`/báo cáo barrier; kerb không bị diễn giải thành cổng chặn.

## 4. Điểm ưu tiên xác minh thực địa tiếp theo

1. **P1 — tag access đặc thù trong inventory (cần VNU/đơn vị quản lý trả lời bằng văn bản):**
   - `foot=designated` (15 way, 30 dòng P1): `1565093189`, `1565093190`, `1565093192`, `1565093195`, `1569047695`, `1569047697`, `1569594563`, `1570242121`, `1570242122`, `1570243723`, `1570248736`, `1570323463`, `1570323467`, `1570327481`, `1570327483`.
   - `motorcar=no` (1 way): `954304507`.
   - `motorcar=destination` (4 way): `954304508`, `1055287669`, `1300477566`, `1581141799`.
   - `motor_vehicle=destination` (1 way): `954488282`.
2. **P1 — cổng/barrier đang cắt tuyến (5 node trong study polygon + 1 node ngoài polygon trên way inventory):** `12777639278` (bollard, way `1569589277`), `13430306192`, `13430306193`, `14302097252`, `14305533006` (gate, `access=private/permissive`), `9840864491` (lift_gate, way `640496776`). Cần xác minh trạng thái mở/khóa, giờ hoạt động, mode được qua, khe bollard và ảnh cổng.
3. **P1 — mâu thuẫn vòng đời 9 way "Tuyến Số 10"** (`highway=residential` đồng thời `proposed=service`): `1193924628`, `1570245407`, `1570245413`, `1570284300`, `1570284301`, `1570303157`, `1570303159`, `1570303196`, `1570303197`. Cần xác nhận đã đưa vào khai thác chưa; không đưa vào graph hiện trạng khi chưa có mốc bàn giao.
4. **P2 — `oneway=yes` 225 way (651 dòng hướng thuận + 651 dòng hướng ngược)** và **480 way `footway`/`cycleway`/`path`**: xác nhận chiều áp dụng cho từng mode và việc xe máy/ô tô có được phép đi vào đường dành riêng cho người đi bộ/xe đạp hay không (gồm 131 `cycleway` và 349 `footway`).
5. **P2 — 16 way bị loại theo vòng đời:** `construction` 11 way (`1109241087`, `1180134706`, `1188624810`, `1188624818`, `1188624820`, `1318794024`, `1364735061`, `1364735062`, `1364735070`, `1565093178`, `1570327495`) và `proposed` 5 way (`1193924626`, `1193924634`, `1193924635`, `1193924636`, `1193924637`). Cần ngày bàn giao/hoàn thành nếu có; trước đó vẫn loại khỏi graph.
6. **P1 — barrier ngoài inventory nhưng trong bbox (15 node, cần chốt có thuộc phạm vi không):** gate `8332978399`, `10678143892`, `10688428200`, `10688428201`, `14292022965`, `14292047909`, `14305522164`, `14305522165`; lift_gate `9844633821`, `14292026833`–`14292026836`; block `10678143848`; fence cắt ngang `1569626119` (cắt 2 way `construction` `1213862157`, `1213862160`); wall `1328161773`.
7. **Scope — 161 way ngoài study polygon trong bbox có tag xung đột:** Đường Số 3 `1569001131`/`1569001132` (`motorcycle=no`, `oneway=yes`) và `1569001133`/`1569001134` (`motorcar=no`, `oneway=yes`); Quốc lộ 21 `foot=no` (`966945616`, `1570537021`, `1570537023`, `498577972`) mâu thuẫn `foot=yes` (`966945617`, `975270328`, `1241374540`); residential `motorcar=no` (`954175967`, `954245095`, `954468858`, `954472106`, `957182895`); service/alley `motorcar=destination` (`896527959`, `897866290`, `897868041`, `954174161`, `957207340`, `1300477567`, `1300477568`). Cần chốt các way này có vào phạm vi sản phẩm không trước khi mở rộng bảng quyết định.
8. **Completeness:** snapshot PBF có **0** `entrance=*`; cần nguồn chính thức về cổng/lối vào và hành lang ngoài boundary trước khi coi danh sách là đầy đủ.

Mọi câu trả lời từ VNU/đơn vị quản lý (nếu có) phải được ghi thành bản ghi có `segment × direction × mode × time/condition`, `decision`, `reason_code`, `evidence_id`, nguồn, ngày truy cập và hiệu lực; chưa có các bản ghi đó thì bảng giữ `unknown` và không bật cạnh nào trong routing profile.
