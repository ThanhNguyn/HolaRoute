# Chính sách quyền đi (`access`) theo mode và hướng — Phase 3.3

> **Trạng thái:** Chốt quy tắc Phase 3 (3.3); dữ liệu bằng chứng access thực tế vẫn là blocker.
> **Phạm vi:** `engine/graph/access/policy.py` cho 3 mode độc lập `foot`, `motorcycle`, `motorcar`, mỗi mode xét `forward` và `backward` riêng.
> **Fixtures/tests:** `tests/fixtures/graph/access-cases.json`, `tests/test_phase3_access.py`.
> **Liên quan:** [`graph-model.md`](graph-model.md), [`docs/reports/access-rules-review.md`](../reports/access-rules-review.md), [`docs/reports/graph-build-report.md`](../reports/graph-build-report.md).

## 1. Nguyên tắc bất biến (fail-closed)

1. Mỗi mode được đánh giá độc lập; không suy quyền của mode này từ mode khác.
2. Mỗi hướng `forward`/`backward` có `AccessDecision` riêng; `oneway` chỉ loại đúng hướng bị cấm.
3. Thiếu bằng chứng hoặc tag không nhận diện được → giữ `unknown`; **không bao giờ** suy `unknown` thành `allowed`.
4. `conditional` không được dùng để định tuyến mặc định; bị loại khỏi profile và ghi cảnh báo `CONDITIONAL_TAG_UNSUPPORTED` (hoặc `*_CONDITIONAL`).
5. Barrier/gate thiếu bằng chứng hoặc thiếu entrance hợp lệ → `unknown` (hoặc `prohibited` với vật cản kín); không tự cho qua.
6. Đường không thuộc hiện trạng (`planned_2019`, `highway=construction|proposed|planned|abandoned|...`, `area=yes`) bị `prohibited` và bị loại khỏi graph canonical trước đó.
7. Mọi quyết định trả về kèm `reason_codes`, `evidence` (cặp tag–giá trị thô liên quan) và `trace` từng bước để giải thích/audit.

## 2. Thứ tự ưu tiên tag

Quy tắc cụ thể thắng quy tắc tổng quát. Tag đầu tiên khác rỗng được chọn và quyết định, không tiếp tục xét tag sau:

| Mode | Thứ tự tag |
|---|---|
| `foot` | `foot` → `access` |
| `motorcycle` | `motorcycle` → `motor_vehicle` → `vehicle` → `access` |
| `motorcar` | `motorcar` → `motor_vehicle` → `vehicle` → `access` |

Nếu không có tag access nào ở trên, dùng mặc định theo lớp `highway` (bảng dưới). Đây là diễn giải mô hình, **không phải bằng chứng pháp lý**; lớp đường lạ trả `unknown`.

| Giá trị tag access | Kết quả phân loại | Reason code ví dụ (tiền tố theo tag được chọn) |
|---|---|---|
| `yes`, `permissive`, `designated` | `allowed` | `FOOT_ALLOWED`, `MOTORCYCLE_ALLOWED`, `MOTOR_VEHICLE_ALLOWED`, `VEHICLE_ALLOWED`, `ACCESS_ALLOWED` |
| `no`, `private`, `agricultural`, `forestry`, `use_sidepath`, `dismount` | `prohibited` | `FOOT_PROHIBITED`, `ACCESS_PROHIBITED`, ... |
| `destination`, `delivery`, `customers`, `emergency`, `permit`, `restricted` | `conditional` | `<TAG>_CONDITIONAL` |
| Giá trị khác | `unknown` | `TAG_VALUE_UNRECOGNIZED` |

Mặc định theo `highway`:

- `motorway`, `motorway_link`: `foot=prohibited`, `motorcycle/motorcar=allowed`.
- Đường xe (`trunk`, `primary`, `secondary`, `tertiary`, `residential`, `service`, `track`, `unclassified`, `living_street`, `road`, các `*_link` tương ứng): cả 3 mode `allowed`.
- `pedestrian`, `footway`, `path`, `steps`, `bridleway`, `corridor`, `platform`: `foot=allowed`, `motorcycle/motorcar=prohibited`.
- `cycleway`: cả 3 mode `prohibited` theo mặc định (có thể override bằng tag rõ ràng, ví dụ `foot=yes`).
- Lớp khác / rỗng: `unknown` (`HIGHWAY_UNKNOWN`).

Sau bước chọn tag/mặc định, nếu state là `allowed` mà tồn tại tag điều kiện tương ứng (`foot:conditional`, `access:conditional` với foot; thêm `motorcycle:conditional`, `motor_vehicle:conditional`, `vehicle:conditional` với xe; tương tự cho `motorcar`) khác rỗng → hạ thành `conditional`, thêm `CONDITIONAL_TAG_UNSUPPORTED`. Profile định tuyến chỉ nhận `state == allowed`, nên điều kiện chưa hỗ trợ luôn bị loại cảnh báo.

## 3. Oneway và hướng

- `foot`: chỉ xét `oneway:foot` nếu có; **không** áp `oneway` của xe cho người đi bộ.
- `motorcycle`/`motorcar`: xét lần lượt `oneway:<mode>` → `oneway:motor_vehicle` → `oneway` → `junction=roundabout`.
- Giá trị: `yes|true|1` chỉ cho `forward`; `-1|reverse` chỉ cho `backward`; rỗng/`no|false|0` cho cả hai; giá trị khác → `unknown` với `ONEWAY_UNRECOGNIZED`.
- Hướng bị cấm từ `allowed`/`conditional` chuyển thành `prohibited` với `ONEWAY_BLOCKS_DIRECTION`; hướng được phép giữ nguyên state.
- `junction=roundabout` chỉ áp dụng khi không có tag `oneway*` rõ ràng, coi như `yes`.

## 4. Barrier, gate và entrance

`evaluate_barrier(barrier_tags, mode, direction, has_valid_entrance=...)`:

1. Tag access rõ ràng theo mode (`MODE_TAGS[mode]`) được ưu tiên: allowed → `BARRIER_TAG_ALLOWED`, prohibited → `BARRIER_TAG_PROHIBITED`, conditional → `BARRIER_TAG_CONDITIONAL`, giá trị lạ → `BARRIER_TAG_UNRECOGNIZED`.
2. Không có tag access rõ ràng thì xét `barrier`:
   - `wall`, `fence`, `hedge`: `prohibited` (`BARRIER_BLOCKS`).
   - `gate`, `lift_gate`, `swing_gate`, `sliding_gate`, `chain`: chỉ `allowed` khi `has_valid_entrance=True` (`BARRIER_ENTRANCE_ALLOWED`); thiếu entrance → `unknown` (`BARRIER_REQUIRES_ENTRANCE`).
   - `bollard`, `kerb`, `block`, `cycle_barrier`: `foot=allowed` (`BARRIER_FOOT_PASSABLE`), `motorcar=prohibited` (`BARRIER_BLOCKS`), `motorcycle=unknown` (`BARRIER_MODE_UNKNOWN`).
   - Thiếu `barrier` hoặc loại lạ: `unknown` (`BARRIER_UNKNOWN`).

`combine_barrier(access, barrier)` chỉ có thể **thu hẹp** quyền đi, không bao giờ mở thêm:

- barrier `allowed` → giữ quyết định đường.
- đường hoặc barrier `prohibited` → `prohibited`.
- còn lại nếu một bên `conditional` → `conditional`.
- barrier `unknown` + đường `allowed` → `unknown`; đường đã `unknown` giữ `unknown`.

Node barrier và way barrier đều được áp lên cả hai hướng của cạnh nối với node/way đó. `has_valid_entrance` chỉ `True` khi node nằm trong danh sách entrance đã xác minh.

## 5. Evidence gate và dữ liệu Hòa Lạc

`evaluate_way(tags, verified_access=False, ...)` mặc định gate mọi `allowed` thành `unknown` với reason bổ sung `EVIDENCE_UNVERIFIED`. Chỉ khi bằng chứng từng way đã được xác minh (truyền `verified_access=True` cho luồng đã duyệt) cạnh mới được vào profile định tuyến.

Trạng thái hiện tại của `data/derived/roads-inventory.csv`: **899/899 way có `access_status=unknown`, `provenance_status=osm_only`**. Do đó pipeline Phase 3 chạy fail-closed và cả 3 profile có **0 cạnh `allowed`**. Đây là trạng thái chặn bằng chứng, không phải kết luận đường bị cấm. Bảng diễn giải tag thuần trong báo cáo chỉ để tham khảo, không dùng để định tuyến.

## 6. Ma trận kiểm thử

`tests/fixtures/graph/access-cases.json` + `tests/test_phase3_access.py` kiểm:

- Đủ 3 mode × 2 hướng cho từng case tag.
- Thứ tự ưu tiên và xung đột tag (`access=no` + `foot=designated`, `access=yes` + `foot=no`, `motor_vehicle` thắng `vehicle`/`access`, tag mode thắng `motor_vehicle`).
- Oneway `yes`, `-1`, `no`, giá trị lạ, `oneway:foot`, `oneway:motor_vehicle`, roundabout.
- `conditional` bị loại kèm cảnh báo; giá trị access lạ → `unknown`.
- `construction`, `proposed`, `planned_2019`, `area=yes` bị loại.
- Barrier gate thiếu/có entrance, wall, bollard/cycle_barrier, barrier lạ/rỗng, tag access rõ ràng trên barrier.
- Evidence gate: `allowed` bị hạ `unknown`, `prohibited`/`conditional`/`unknown` giữ nguyên, chỉ `allowed` vào profile.
- Kết hợp barrier với quyết định đường ở mọi nhánh `combine_barrier`.
