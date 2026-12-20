# Rà soát tags và thiết kế access policy — Hòa Lạc

> **Trạng thái:** thiết kế policy + rà soát sơ bộ dữ liệu OSM; **chưa xác minh quyền lưu thông**. Ma trận dưới đây chỉ là thứ tự rà soát (cue), không dùng để bật route cho bất kỳ mode nào.  
> **Ngày rà soát ban đầu:** 13/12/2026 — **Cập nhật Phase 3:** 18/12/2026  
> **Snapshot được đọc:** `data/raw/osm-hoa-lac-osm-api-map.xml`, SHA-256 `AF4756DB412EBC38FC1D208F5D1DD88AF170B3D3BE2103AA2BA09FBE643CA92A`  
> **Nguồn quy tắc tag:** OSM Wiki là quy ước gắn thẻ cộng đồng, không phải văn bản pháp luật hoặc xác nhận của ĐHQGHN. Xem [Key:access](https://wiki.openstreetmap.org/wiki/Key:access), [Key:oneway](https://wiki.openstreetmap.org/wiki/Key:oneway), [Key:barrier](https://wiki.openstreetmap.org/wiki/Key:barrier), [Key:entrance](https://wiki.openstreetmap.org/wiki/Key:entrance), [OSM API v0.6](https://wiki.openstreetmap.org/wiki/API_v0.6) và [Access restrictions (default tables)](https://wiki.openstreetmap.org/wiki/OSM_tags_for_routing/Access_restrictions).  
> **Phạm vi dữ liệu:** bbox của API map trùng envelope boundary chính, không có buffer. Inventory 899 way là các way cắt study polygon; toàn payload có 1.060 way `highway=*`. Đây là kết quả rà soát payload hiện có, không phải kiểm kê đầy đủ khuôn viên.

## Kết luận

- Inventory có **899 highway ways** cắt boundary, giữ OSM way ID, node IDs, version/timestamp/changeset và raw tags. `access_status=unknown` ở cả 899 dòng.
- Access chưa được đánh giá đủ cho **foot, motorcycle, motorcar × hai hướng**. Danh sách cần giữ `unknown` hiện là toàn bộ **899 way IDs** trong [`roads-inventory.csv`](../../data/derived/roads-inventory.csv), tương đương **5.394 ô segment × direction × mode**; đây không phải 5.394 kết luận cấm/cho phép.
- **161 way `highway=*`** trong bbox nhưng ngoài study polygon (không có trong inventory) chứa các tag xung đột quan trọng (`motorcycle=no`, `motorcar=no`, `foot=no`/`yes`, `motorcar=destination`) — phải vào danh sách xác minh trước khi chốt phạm vi.
- Chưa có văn bản/nội quy truy cập hiện hành áp dụng theo đoạn, chiều và mode, xác nhận từ VNU/đơn vị quản lý, hoặc hồ sơ evidence trực tuyến tương đương. Vì vậy không gán `allowed`, `prohibited` hay `conditional` cho segment nào.
- `highway=construction` (11 way trong inventory, 15 trong payload) và `highway=proposed` (5/5) bị **loại trừ cứng** khỏi đồ thị hiện trạng (không phải kết luận access).
- **Phân loại vòng đời (mục 5):** trong 899 way inventory: **874** way mang lớp `highway=*` hiện hữu theo tag OSM (chưa xác minh hiện trạng 2026), **11** `construction`, **5** `proposed`, **9** `residential` kèm `proposed=service` mâu thuẫn (chưa xác minh). Toàn payload 1.060 way: **1.031** hiện hữu theo tag OSM, **15** `construction` (11 inventory + 4 ngoài polygon), **5** `proposed`, **9** mâu thuẫn. Lớp quy hoạch 2019 (`planned_2019`) không khớp được với từng OSM way do PDF không có CRS và lớp KML QĐ 878 là lớp riêng; không được coi là bằng chứng hiện trạng 2026. Các nhóm `construction`/`proposed`/`planned_2019`/tag mâu thuẫn không vào graph hiện trạng; access vẫn `unknown`.

## 1. Quy tắc diễn giải sơ bộ

| Tag/nhóm | Cách dùng trong bước rà soát | Không được kết luận |
|---|---|---|
| `access` | Hạn chế tổng quát; đọc cùng các tag cụ thể hơn và raw tags trên đúng element. | Thiếu tag không có nghĩa được đi; `yes` trên OSM không thay thế xác nhận quy định hiện hành. |
| `foot` | Ứng viên restriction/permission riêng cho người đi bộ; xét độc lập với phương tiện cơ giới. | Không suy ra quyền đi bộ từ `vehicle`, `motor_vehicle`, hoặc từ việc đường có `highway=footway/path`. |
| `vehicle` | Tag cho một nhóm phương tiện; giữ riêng với tag tổng quát và từng mode. | `vehicle=yes` không tự chứng minh motorcycle và motorcar đều được phép trong phạm vi nghiên cứu này. |
| `motor_vehicle` | Ứng viên áp dụng cho nhóm phương tiện cơ giới; kiểm tra tag cụ thể cho motorcycle/motorcar và điều kiện. | Không đồng nhất với quyền của riêng xe máy hoặc riêng ô tô. |
| `motorcycle`, `motorcar` | Tag đặc thù mode; ghi nhận riêng và đối chiếu với tag tổng quát, barrier và nguồn quản lý. | Không xem tag OSM tự nó là bằng chứng pháp lý hoặc bằng chứng còn hiệu lực. |
| `oneway` và biến thể theo mode | Cần tách hướng thuận/ngược, đọc biến thể theo mode nếu có và giữ geometry direction/source. | Không áp một kết luận one-way cho cả ba mode khi chưa xác định semantics/evidence; thiếu tag không chứng minh hai hướng đều được phép. |
| `*:conditional` | Cần giải mã điều kiện và khoảng thời gian, rồi đối chiếu nguồn có hiệu lực. | Không chuyển thành `conditional` dùng được nếu chưa hiểu/kiểm chứng điều kiện. |
| `barrier=*`, `entrance=*` | Kiểm tra như node/way riêng; barrier có thể chặn hoặc điều kiện hóa lối qua, entrance cần xác minh vị trí/chức năng. Cần nối barrier với các segment chịu ảnh hưởng trước khi đánh giá. | Không coi `gate`/`entrance` hiện diện là lối công cộng, đang mở, hoặc cho phép một mode cụ thể. |

Đây là cách sàng lọc tags cho công việc tiếp theo, không phải bộ access evaluator đã triển khai. Bất kỳ quy tắc routing nào sau này cần được nhóm review, có test cho thứ tự ưu tiên, điều kiện thời gian, hai hướng và barrier.

## 2. Thiết kế access policy (Phase 3)

### 2.1 Nguyên tắc bắt buộc

1. **Tách hai trục:** `access_status` (`allowed | prohibited | conditional | unknown`) độc lập với `provenance_status` (`osm_only | vnu_map_only | official_regulation | …`). OSM tags và bản đồ KML chỉ nâng provenance hình học, không nâng access.
2. **Mặc định `unknown`** cho mọi segment × direction × mode. Thiếu bằng chứng hoặc mâu thuẫn → `unknown`; **cấm** suy `unknown` thành `allowed`.
3. **Loại trừ cứng:** `highway=construction`, `highway=proposed`, quy hoạch `planned_2019` / QH-02A 2019 / QĐ 878 không vào đồ thị hiện trạng, bất kể access. (Đây là tài liệu quy hoạch Hòa Lạc 2019, hoàn toàn khác quy chuẩn báo hiệu đường bộ QCVN 41:2024/BGTVT.)
4. **Thứ tự ưu tiên tag OSM khi rà soát cue** (không tự động cấp quyền): `access` → `vehicle` → `motor_vehicle` → `motorcycle` / `motorcar` → default theo `highway=*` → barrier/entrance liên quan → `*:conditional` (chỉ khi hiểu điều kiện và chứng minh hiệu lực). Tag cụ thể hơn ghi đè tag tổng quát hơn; không suy ngược giữa các mode.
5. **`oneway` theo từng mode**, ưu tiên `oneway:<mode>` nếu có; tách hướng thuận/ngược; thiếu tag không chứng minh hai hướng đều được đi.
6. **`conditional`** chỉ dùng khi đã giải mã điều kiện, thời gian và có nguồn hiệu lực. Snapshot có 0 tag conditional nên chưa có gì để bật.
7. Chỉ đưa cạnh vào routing profile khi có evidence hiện hành và `access_status=allowed` đúng mode/chiều/điều kiện; `unknown` thì cạnh không tồn tại trong profile mode đó.

### 2.2 Phân tầng bằng chứng (không đổi `access_status` trong inventory)

| Tầng | Nội dung | Dùng làm gì | Không được dùng làm gì |
|---|---|---|---|
| **E0 – OSM tag/default** | `highway`, `foot`, `motor_vehicle`, `motorcar`, `motorcycle`, `oneway`, `barrier`… | cue xếp hàng rà soát; default router khi rà soát | không bao giờ chứng minh `allowed`/`prohibited` |
| **E1 – Bản đồ/quy hoạch VNU** | KML `vnu-green-smart-campus-map`, boundary, QH-02A, QĐ 878 | đối chiếu vị trí, hình học, nhận diện tuyến/cổng/bãi đỗ | không phải quyền lưu thông; không dùng bật cạnh |
| **E2 – Văn bản/nội quy có hiệu lực** | Văn bản ĐHQGHN/đơn vị quản lý; biển báo/vạch kẻ có ảnh + ngày + vị trí; quyết định phân loại đường; phản hồi chính thức | căn cứ duy nhất để gán `allowed`/`prohibited`/`conditional` kèm `segment × direction × mode × time/condition`, reason code, nguồn, ngày truy cập, phạm vi hiệu lực | ảnh chụp xe đang chạy, quan sát thực địa, bản đồ quy hoạch không đủ |
| **E3 – Thiếu/mâu thuẫn/không truy nguyên** | không có văn bản, hết hiệu lực, tag trái ngược | giữ `unknown`, fail-closed | không được gán `allowed` |

### 2.3 Ma trận đề xuất (cue OSM → kết luận hiện tại)

Cột "OSM default cue" là fallback routing toàn cầu trên wiki OSM (foot / motorcycle / motorcar; `designated` coi là ưu tiên cho mode đó), **chỉ để xếp thứ tự rà soát**. Cột "Kết luận hiện tại" giữ `unknown` cho toàn bộ mode/hướng.

| `highway` | Số way (inventory / toàn payload) | OSM default cue F / MC / CAR | Đề xuất xử lý | Kết luận hiện tại |
|---|---:|---|---|---|
| `tertiary`, `tertiary_link` | 182+24 / 195+25 | yes / yes / yes | Ứng viên đường xe cơ giới chính; xin xác nhận đường công cộng hay nội bộ; giữ tách theo `oneway` | `unknown` |
| `residential` | 130 / 210 | yes / yes / yes | Ứng viên đường khu vực; đọc kỹ `motorcar=no/destination` (3 way trong inventory, 5 way ngoài) | `unknown` |
| `unclassified` | 1 / 1 | yes / yes / yes | Cùng nhóm residential; way 1581141799 có `motorcar=destination` | `unknown` |
| `service` (alley/driveway) | 49 / 72 | không có default toàn cầu đủ tin cậy; nhiều router coi `yes`, alley/driveway thường hạn chế | `service=alley` (954488282 `motor_vehicle=destination`; 1300477566 `motorcar=destination`) phải xác minh lối vào/chủ sở hữu | `unknown` |
| `track` | 5 / 13 | yes / yes / yes (wiki cảnh báo thực tế phụ thuộc sở hữu đất) | Cần xác minh có thuộc khuôn viên/quản lý không | `unknown` |
| `path` | 12 / 13 | yes / no / no | Ứng viên lối bộ hành/đường mòn; không tự suy `no` thành `prohibited` | `unknown` |
| `footway` | 349 / 373 | designated / no / no | Ứng viên lối đi bộ; 9 way `foot=designated` trong inventory; không suy `prohibited` cho xe máy/ô tô khi chưa có xác nhận VNU/biển báo | `unknown` |
| `cycleway` | 131 / 131 | no / no / no (bicycle=designated) | Ứng viên đường dành cho xe đạp; 6 way `foot=designated`; cần VNU trả lời về xe máy/ô tô trên thực tế | `unknown` |
| `construction` | 11 / 15 | loại trừ cứng | Không đưa vào đồ thị hiện trạng; nếu có bằng chứng hoàn thành thì tạo object mới | **excluded** (không phải access) |
| `proposed` | 5 / 5 | loại trừ cứng | Như trên (các way "Tuyến số 01/04/16" chưa tồn tại) | **excluded** |
| `trunk`, `trunk_link` (chỉ ngoài polygon) | 0 / 10+1 | yes / yes / yes | Không thuộc sản phẩm Hòa Lạc; dùng cho F1/nền Hà Nội; `foot=no`/`yes` mâu thuẫn trên Quốc lộ 21 | `unknown` |

`highway=pedestrian` và `highway=steps` không xuất hiện trong payload (0), chưa có hàng trong ma trận; phải bổ sung rule trước khi route nếu dữ liệu mới xuất hiện.

## 3. Kết quả tag trong 899 highway ways

| Tag | Số way | Giá trị / OSM IDs |
|---|---:|---|
| `access` | 0 | Không có |
| `vehicle` | 0 | Không có |
| `foot` | 15 | `designated`: `1565093189`, `1565093190`, `1565093192`, `1565093195`, `1569047695`, `1569047697`, `1569594563`, `1570242121`, `1570242122`, `1570243723`, `1570248736`, `1570323463`, `1570323467`, `1570327481`, `1570327483` |
| `motor_vehicle` | 1 | `destination`: `954488282` |
| `motorcycle` | 0 | Không có trên 899 way được chọn |
| `motorcar` | 5 | `no`: `954304507`; `destination`: `954304508`, `1055287669`, `1300477566`, `1581141799` |
| `oneway` | 228 | `yes`: 225; `no`: 3. IDs/tag đầy đủ tra bằng cột `oneway` và `osm_way_id` trong CSV; raw tags cũng được lưu trong `raw_tags_json`. |
| Các conditional được yêu cầu | 0 | Không có `access:conditional`, `foot:conditional`, `vehicle:conditional`, `motor_vehicle:conditional`, `motorcycle:conditional` hoặc `motorcar:conditional` trong 899 way. |

Các dòng có tag khác rỗng vẫn mang `access_status=unknown`; `destination`, `designated`, `yes/no` chưa được coi là quyết định pháp lý.

### Phân bố giá trị `highway` trong inventory (899 way)

| `highway` | Số way | `oneway=yes` | Tag access liên quan |
|---|---:|---:|---|
| `footway` | 349 | 0 | `foot=designated` 9 |
| `tertiary` | 182 | 147 | – |
| `cycleway` | 131 | 0 | `foot=designated` 6 |
| `residential` | 130 | 53 (`no`: 3) | `motorcar=no` 1; `motorcar=destination` 2 |
| `service` | 49 | 4 | `motor_vehicle=destination` 1; `motorcar=destination` 1; `service=alley` 2 |
| `tertiary_link` | 24 | 17 | – |
| `path` | 12 | 0 | – |
| `construction` | 11 | 4 | – |
| `proposed` | 5 | 0 | – |
| `track` | 5 | 0 | – |
| `unclassified` | 1 | 0 | `motorcar=destination` 1 |

Bối cảnh khác trong inventory: 25 way có `bridge`, 0 `tunnel`, 0 `ford`; `maxspeed` 40 (3), 50 (188), 60 (120), trống (588); 213 way có `name`, trong đó 199 way dạng "Tuyến/Đường Số/Cầu/Vòng xuyến" (ứng viên đường nội bộ ĐHQGHN); 686 way không tên.

## 4. Kiểm kê mở rộng: toàn payload bbox (1.060 way `highway=*`)

161 way nằm trong bbox nhưng ngoài study polygon (không có trong inventory):

| `highway` | Số way |
|---|---:|
| `residential` | 80 |
| `footway` | 24 |
| `service` | 23 |
| `trunk` | 10 |
| `tertiary` | 9 |
| `track` | 8 |
| `construction` | 4 |
| `trunk_link` | 1 |
| `tertiary_link` | 1 |
| `path` | 1 |

Các way/tag xung đột ngoài inventory cần đưa vào rà soát (không được bỏ qua khi chốt phạm vi):

| Way ID | `highway` | Tag access liên quan | Ghi chú |
|---|---|---|---|
| `1569001131`, `1569001132` | `tertiary` | `motorcycle=no`, `oneway=yes` | Tên "Đường Số 3", `maxspeed=40` |
| `1569001133`, `1569001134` | `tertiary` | `motorcar=no`, `oneway=yes` | Tên "Đường Số 3", `maxspeed=40` |
| `954175967` | `residential` | `motorcar=no` | Quốc Lộ 21 |
| `954245095`, `954468858`, `954472106`, `957182895` | `residential` | `motorcar=no` | – |
| `896527959`, `897866290`, `897868041`, `954174161`, `957207340`, `1300477567`, `1300477568` | `service` (alley) | `motorcar=destination` | Ngõ trong thôn/khu dân cư |
| `966945616`, `1570537021`, `1570537023`, `498577972` | `trunk` / `trunk_link` | `foot=no` | Quốc lộ 21 – Đường Hồ Chí Minh / Đi Hòa Bình |
| `966945617`, `975270328`, `1241374540` | `trunk` | `foot=yes` | Cùng tuyến Quốc lộ 21 — mâu thuẫn với `foot=no` |

Lưu ý: toàn payload có 22 way `foot` (`designated` 15, `no` 4, `yes` 3), 19 way `motorcar` (`destination` 11, `no` 8), 2 way `motorcycle=no`, 1 way `motor_vehicle=destination`, 0 `access`, 0 `vehicle`; không có tag conditional.

## 5. Phân loại vòng đời đường (lifecycle) và đối chiếu tài liệu 2019

> **Nguyên tắc:** lifecycle **độc lập** với access. Việc `construction`/`proposed`/`planned_2019` không được vào đồ thị hiện trạng là loại trừ theo vòng đời, **không phải** kết luận cấm mode (`prohibited`). Các way này vẫn có `access_status=unknown` và không được chuyển thành `prohibited` hay `allowed`. Không tạo thêm OSM way, không suy đoán trạng thái ngoài raw tag/snapshot và tài liệu đã có trong repo.

### 5.1 Nguồn đã đọc và giới hạn

- **OSM:** `data/raw/osm-hoa-lac-osm-api-map.xml` — manifest `data/manifests/osm-hoa-lac-snapshot.json` (SHA-256 XML `AF4756DB412EBC38FC1D208F5D1DD88AF170B3D3BE2103AA2BA09FBE643CA92A`; 1.060 way `highway=*` trong bbox, 899 way giao study polygon). Raw tags trong bảng dưới đây lấy nguyên từ XML, kèm `version`/`timestamp` của từng way; manifest ghi rõ đây là OSM API map response không có một snapshot timestamp chung.
- **Quy hoạch 2019:** `data/manifests/qh02a-2019-planning.json` — bản vẽ **QH-02A, tỷ lệ 1/5000, ghi năm 2019**, diện tích 999,92 ha, PDF 1 trang, **không có CRS/tọa độ địa lý**, chưa georeference; manifest ghi mục đích *"Planning/land-use reference only. Not evidence that a road or building exists or is open."* và known gap *"không thể chồng lớp trực tiếp với OSM nếu chưa georeference"*.
- **KML VNU:** `data/manifests/vnu-campus-map-kml.json` — lớp *"Quy hoạch sử dụng đất (Theo QĐ 878)"* có 662 đối tượng, là lớp **riêng**, không đồng nhất với QH-02A 2019; KML do người dùng tạo trên Google My Maps, không phải dữ liệu GIS pháp lý, không có CRS/ngày số hóa chính thức.
- **Hệ quả đối chiếu:** repo **không có** phép georeference/overlay giữa PDF QH-02A 2019 (hoặc lớp KML QĐ 878) với từng way OSM. Vì vậy không có OSM way ID nào được gán `planned_2019` từ đối chiếu hình học trong báo cáo này; **không bịa ID hoặc ghép tên tuyến**. Mọi đối tượng quy hoạch 2019 giữ `planned_2019` (hoặc `unknown`) và không phải bằng chứng hiện trạng năm 2026; ngược lại, OSM 2026 cũng chỉ là dữ liệu cộng đồng, không tự chứng minh hiện trạng.

### 5.2 Bảng tổng hợp phân loại

| Nhóm lifecycle | Số way inventory (899) | Số way toàn payload (1.060) | Tiêu chí / nguồn | Vào graph hiện trạng? | Access |
|---|---:|---:|---|---|---|
| Hiện hữu theo tag OSM (`existing_osm_tagged`) | 874 | 1.031 | `highway` thuộc lớp đường hiện có, không có tag lifecycle mâu thuẫn; chỉ có bằng chứng `osm_only`, **chưa** phải `existing_verified` | Không tự động; chỉ vào routing sau khi có nguồn hiện trạng độc lập + access `allowed` (hiện access `unknown` nên chưa bật) | `unknown` |
| Đang thi công (`under_construction`) | 11 | 15 (11 inventory + 4 ngoài polygon) | `highway=construction` trong OSM snapshot | **Không** — loại trừ cứng theo lifecycle | `unknown` |
| Proposed (`proposed`) | 5 | 5 | `highway=proposed` trong OSM snapshot | **Không** — loại trừ cứng theo lifecycle | `unknown` |
| Planned 2019 (`planned_2019`) | 0 khớp OSM | 0 khớp OSM | QH-02A 2019 chưa georeference; KML QĐ 878 là lớp quy hoạch riêng | **Không** — loại trừ cứng theo lifecycle | Không có access; không đánh giá |
| Chưa xác minh / mâu thuẫn tag (`unverified_lifecycle`) | 9 | 9 | `highway=residential` đồng thời `proposed=service` (Tuyến Số 10) | **Không tự đưa vào**; chờ xác minh lifecycle | `unknown` |
| **Tổng** | **899** | **1.060** | | | |

Ghi chú: 4 way `construction` ngoài polygon vẫn nằm trong payload bbox nên được kiểm kê ở đây (không có trong `roads-inventory.csv`); 9 way `residential` + `proposed=service` đã nằm trong 899 way inventory nhưng không còn được tính là hiện hữu chắc chắn cho tới khi xác minh.

### 5.3 Bảng phân loại chi tiết — `highway=construction` (15 way toàn payload)

Tất cả đều là `under_construction` theo raw tag OSM; **loại khỏi graph hiện trạng**, không phải kết luận cấm xe. Trạng thái xác minh: `osm_tag_only_unverified` (chưa xác minh thực địa, chưa xác minh đã hoàn thành/đang mở).

| OSM way ID | Raw tags (nguyên văn XML) | Nguồn (version · timestamp · vị trí) | Lý do phân loại | Trạng thái xác minh |
|---|---|---|---|---|
| `1109241087` | `{"construction":"residential","highway":"construction","name":"Tuyến Số 09"}` | `osm-hoa-lac-osm-api-map.xml` v10 · `2026-10-21T06:40:58Z` · inventory | `highway=construction` → đang thi công; không vào graph hiện trạng | `osm_tag_only_unverified` |
| `1180134706` | `{"highway":"construction","surface":"unpaved"}` | `osm-hoa-lac-osm-api-map.xml` v4 · `2026-10-19T08:00:48Z` · inventory (giao biên) | `highway=construction`; không có `construction=*` cụ thể | `osm_tag_only_unverified` |
| `1188624810` | `{"construction":"residential","highway":"construction","name":"Tuyến số 04"}` | `osm-hoa-lac-osm-api-map.xml` v3 · `2025-03-05T11:25:52Z` · inventory | `highway=construction` → đang thi công | `osm_tag_only_unverified` |
| `1188624818` | `{"construction":"residential","highway":"construction","name":"Tuyến số 04"}` | `osm-hoa-lac-osm-api-map.xml` v3 · `2025-03-05T11:25:52Z` · inventory | `highway=construction` → đang thi công | `osm_tag_only_unverified` |
| `1188624820` | `{"bridge":"yes","construction":"residential","highway":"construction","layer":"1"}` | `osm-hoa-lac-osm-api-map.xml` v3 · `2025-03-05T11:25:52Z` · inventory | `highway=construction` (cầu, `bridge=yes`) → đang thi công; không vào graph hiện trạng | `osm_tag_only_unverified` |
| `1213862157` | `{"construction":"motorway","highway":"construction","name":"Tuyến nối Đại lộ Thăng Long với cao tốc Hòa Lạc - Hòa Bình","oneway":"yes","proposed":"motorway","ref":"CT.03"}` | `osm-hoa-lac-osm-api-map.xml` v4 · `2024-01-10T08:19:59Z` · ngoài polygon (trong bbox payload) | `highway=construction` → đang thi công; có thêm `proposed=motorway` là lớp mục tiêu, không phải hiện hữu | `osm_tag_only_unverified` |
| `1213862158` | `{"construction":"motorway","highway":"construction","name":"Tuyến nối Đại lộ Thăng Long với cao tốc Hòa Lạc - Hòa Bình","oneway":"yes","proposed":"motorway","ref":"CT.03"}` | `osm-hoa-lac-osm-api-map.xml` v4 · `2025-03-03T13:44:01Z` · ngoài polygon (trong bbox payload) | `highway=construction` → đang thi công; có thêm `proposed=motorway` | `osm_tag_only_unverified` |
| `1213862159` | `{"construction":"primary","highway":"construction","oneway":"yes","proposed":"primary"}` | `osm-hoa-lac-osm-api-map.xml` v4 · `2025-03-03T13:44:01Z` · ngoài polygon (trong bbox payload) | `highway=construction` → đang thi công; có thêm `proposed=primary` | `osm_tag_only_unverified` |
| `1213862160` | `{"construction":"primary","highway":"construction","oneway":"yes","proposed":"primary"}` | `osm-hoa-lac-osm-api-map.xml` v4 · `2025-03-03T13:44:01Z` · ngoài polygon (trong bbox payload) | `highway=construction` → đang thi công; có thêm `proposed=primary` | `osm_tag_only_unverified` |
| `1318794024` | `{"construction":"residential","highway":"construction"}` | `osm-hoa-lac-osm-api-map.xml` v5 · `2026-10-19T08:16:52Z` · inventory | `highway=construction` → đang thi công | `osm_tag_only_unverified` |
| `1364735061` | `{"construction":"tertiary","highway":"construction","oneway":"yes"}` | `osm-hoa-lac-osm-api-map.xml` v1 · `2025-03-05T11:25:52Z` · inventory (giao biên) | `highway=construction` → đang thi công | `osm_tag_only_unverified` |
| `1364735062` | `{"construction":"tertiary","highway":"construction","oneway":"yes"}` | `osm-hoa-lac-osm-api-map.xml` v1 · `2025-03-05T11:25:52Z` · inventory (giao biên) | `highway=construction` → đang thi công | `osm_tag_only_unverified` |
| `1364735070` | `{"construction":"tertiary","highway":"construction","name":"Tuyến số 1","oneway":"yes"}` | `osm-hoa-lac-osm-api-map.xml` v3 · `2026-10-05T07:07:17Z` · inventory | `highway=construction` → đang thi công | `osm_tag_only_unverified` |
| `1565093178` | `{"construction":"tertiary","highway":"construction","name":"Tuyến số 1","oneway":"yes"}` | `osm-hoa-lac-osm-api-map.xml` v1 · `2026-10-05T07:07:17Z` · inventory | `highway=construction` → đang thi công | `osm_tag_only_unverified` |
| `1570327495` | `{"construction":"residential","highway":"construction","surface":"asphalt"}` | `osm-hoa-lac-osm-api-map.xml` v1 · `2026-10-21T10:10:59Z` · inventory | `highway=construction` → đang thi công | `osm_tag_only_unverified` |

### 5.4 Bảng phân loại chi tiết — `highway=proposed` (5 way, toàn bộ trong inventory)

Tất cả đều là `proposed` theo OSM; **loại khỏi graph hiện trạng**, không phải kết luận cấm xe. Trạng thái xác minh: `osm_tag_only_unverified`.

| OSM way ID | Raw tags (nguyên văn XML) | Nguồn (version · timestamp · vị trí) | Lý do phân loại | Trạng thái xác minh |
|---|---|---|---|---|
| `1193924626` | `{"highway":"proposed","name":"Tuyến số 16","proposed":"service"}` | `osm-hoa-lac-osm-api-map.xml` v1 · `2023-08-02T08:45:44Z` · inventory | `highway=proposed` → proposed/planned; không vào graph hiện trạng | `osm_tag_only_unverified` |
| `1193924634` | `{"highway":"proposed","name":"Tuyến số 01","proposed":"service"}` | `osm-hoa-lac-osm-api-map.xml` v1 · `2023-08-02T08:45:44Z` · inventory | `highway=proposed` → proposed/planned | `osm_tag_only_unverified` |
| `1193924635` | `{"highway":"proposed","name":"Tuyến số 04","proposed":"service"}` | `osm-hoa-lac-osm-api-map.xml` v1 · `2023-08-02T08:45:44Z` · inventory (giao biên) | `highway=proposed` → proposed/planned | `osm_tag_only_unverified` |
| `1193924636` | `{"highway":"proposed","name":"Tuyến số 01","proposed":"service"}` | `osm-hoa-lac-osm-api-map.xml` v1 · `2023-08-02T08:45:44Z` · inventory | `highway=proposed` → proposed/planned | `osm_tag_only_unverified` |
| `1193924637` | `{"highway":"proposed","proposed":"service"}` | `osm-hoa-lac-osm-api-map.xml` v1 · `2023-08-02T08:45:44Z` · inventory | `highway=proposed` → proposed/planned | `osm_tag_only_unverified` |

### 5.5 Bảng phân loại chi tiết — tag lifecycle mâu thuẫn (9 way, `unverified_lifecycle`)

9 way cùng tên **Tuyến Số 10** có `highway=residential` (hàm ý đường hiện hữu) nhưng đồng thời `proposed=service` (hàm ý proposed). Không đủ cơ sở chọn một trạng thái; theo fail-closed, xếp **chưa xác minh / mâu thuẫn tag**, không tự nhập graph hiện trạng, không đổi access thành `prohibited` hay `allowed`. Trạng thái xác minh: `conflicting_osm_tags_unverified`.

| OSM way ID | Raw tags (nguyên văn XML) | Nguồn (version · timestamp · vị trí) | Lý do phân loại | Trạng thái xác minh |
|---|---|---|---|---|
| `1193924628` | `{"highway":"residential","lanes":"2","maxspeed":"50","name":"Tuyến Số 10","proposed":"service","surface":"asphalt"}` | `osm-hoa-lac-osm-api-map.xml` v14 · `2026-10-21T08:10:19Z` · inventory | `highway=residential` vs `proposed=service` mâu thuẫn lifecycle | `conflicting_osm_tags_unverified` |
| `1570245407` | `{"highway":"residential","lanes":"2","maxspeed":"50","name":"Tuyến Số 10","proposed":"service","surface":"asphalt"}` | `osm-hoa-lac-osm-api-map.xml` v2 · `2026-10-21T07:05:29Z` · inventory | `highway=residential` vs `proposed=service` mâu thuẫn lifecycle | `conflicting_osm_tags_unverified` |
| `1570245413` | `{"highway":"residential","lanes":"2","maxspeed":"50","name":"Tuyến Số 10","proposed":"service","surface":"asphalt"}` | `osm-hoa-lac-osm-api-map.xml` v1 · `2026-10-21T03:36:43Z` · inventory | `highway=residential` vs `proposed=service` mâu thuẫn lifecycle | `conflicting_osm_tags_unverified` |
| `1570284300` | `{"highway":"residential","maxspeed":"50","name":"Tuyến Số 10","oneway":"yes","proposed":"service","surface":"asphalt"}` | `osm-hoa-lac-osm-api-map.xml` v3 · `2026-10-21T08:10:19Z` · inventory | `highway=residential` vs `proposed=service` mâu thuẫn lifecycle | `conflicting_osm_tags_unverified` |
| `1570284301` | `{"highway":"residential","maxspeed":"50","name":"Tuyến Số 10","oneway":"yes","proposed":"service","surface":"asphalt"}` | `osm-hoa-lac-osm-api-map.xml` v4 · `2026-10-21T08:10:19Z` · inventory | `highway=residential` vs `proposed=service` mâu thuẫn lifecycle | `conflicting_osm_tags_unverified` |
| `1570303157` | `{"highway":"residential","maxspeed":"50","name":"Tuyến Số 10","oneway":"yes","proposed":"service","surface":"asphalt"}` | `osm-hoa-lac-osm-api-map.xml` v1 · `2026-10-21T08:10:19Z` · inventory | `highway=residential` vs `proposed=service` mâu thuẫn lifecycle | `conflicting_osm_tags_unverified` |
| `1570303159` | `{"highway":"residential","maxspeed":"50","name":"Tuyến Số 10","oneway":"yes","proposed":"service","surface":"asphalt"}` | `osm-hoa-lac-osm-api-map.xml` v1 · `2026-10-21T08:10:19Z` · inventory | `highway=residential` vs `proposed=service` mâu thuẫn lifecycle | `conflicting_osm_tags_unverified` |
| `1570303196` | `{"highway":"residential","lanes":"2","maxspeed":"50","name":"Tuyến Số 10","proposed":"service","surface":"asphalt"}` | `osm-hoa-lac-osm-api-map.xml` v1 · `2026-10-21T08:10:19Z` · inventory | `highway=residential` vs `proposed=service` mâu thuẫn lifecycle | `conflicting_osm_tags_unverified` |
| `1570303197` | `{"highway":"residential","lanes":"2","maxspeed":"50","name":"Tuyến Số 10","proposed":"service","surface":"asphalt","turn:lanes":"through\|left;right"}` | `osm-hoa-lac-osm-api-map.xml` v2 · `2026-10-21T08:12:33Z` · inventory | `highway=residential` vs `proposed=service` mâu thuẫn lifecycle | `conflicting_osm_tags_unverified` |

### 5.6 Đối chiếu tài liệu 2019 và quy tắc graph

- **Không đồng nhất quy hoạch 2019 với hiện trạng 2026:** QH-02A 2019 là lớp định hướng phát triển, PDF không CRS nên chưa thể chồng lớp từng đoạn với OSM. Lớp "Quy hoạch sử dụng đất (Theo QĐ 878)" trong KML (662 đối tượng) cũng là lớp riêng, do người dùng tạo, không đồng nhất với QH-02A 2019. Vì vậy báo cáo ghi **0 OSM way ID** gán `planned_2019` từ đối chiếu hình học; không suy ra way nào là hiện hữu hay đang thi công chỉ vì trùng tên "Tuyến số ..." với bản vẽ (chưa có bằng chứng trùng khớp).
- **Quy tắc loại trừ graph:** `highway=construction` (15 way payload), `highway=proposed` (5 way payload), mọi đối tượng `planned_2019` và 9 way mâu thuẫn lifecycle **không được dùng làm cạnh đồ thị hiện trạng**. Đây là loại trừ lifecycle; không thay đổi `access_status=unknown` trong inventory và không tạo kết luận `prohibited`.
- **Đường hiện hữu theo tag OSM (874 inventory / 1.031 payload):** vẫn là `osm_only` + `access_status=unknown`; chưa phải `existing_verified`. Chỉ sau khi có nguồn hiện trạng độc lập và evidence access hợp lệ mới được đưa vào routing profile; nếu `construction`/`proposed` sau này có xác nhận hoàn thành/khai thác thì phải tạo bản ghi bằng chứng mới kèm ngày, không tự lật trạng thái cũ.

## 6. Đối chiếu pháp luật Việt Nam và OSM semantics

- **OSM:** `access=*` mô tả quyền pháp lý theo quy ước cộng đồng và hierarchy `access → vehicle → motor_vehicle → motorcycle/motorcar`; default theo `highway=*` chỉ là fallback của router (wiki OSM tự cảnh báo không phải luật quốc gia và có thể bị overrule bởi biển báo/quy định địa phương). `footway/cycleway` là mô tả hạ tầng, không xác nhận "đường dành riêng" theo pháp luật Việt Nam.
- **Luật số 36/2024/QH15 – Luật Trật tự, an toàn giao thông đường bộ** (hiệu lực 01/01/2025, thay Luật GTĐB 2008) và **Luật Đường bộ 35/2024/QH15**: người đi bộ đi trên vỉa hè/đường dành riêng; xe cơ giới đi trên phần đường dành cho xe cơ giới; quy tắc đường cao tốc (cấm người đi bộ, xe thô sơ, xe mô tô/xe gắn máy trừ phương tiện quản lý, bảo trì).
- **QCVN 41:2024/BGTVT (Báo hiệu đường bộ)**, ban hành kèm Thông tư 51/2024/TT-BGTVT, hiệu lực từ 01/01/2025, đã thay thế QCVN 41:2019/BGTVT — chưa đối chiếu số điều/khoản và mã biển báo với bản gốc: biển cấm theo mode, biển hiệu lệnh "đường dành riêng cho người đi bộ/xe đạp", vạch kẻ, biển phụ; hiệu lực biển báo là căn cứ trực tiếp theo đoạn. **Không nhầm QCVN 41 (quy chuẩn báo hiệu, bản 2019 đã hết hiệu lực từ 01/01/2025) với tài liệu quy hoạch Hòa Lạc 2019 (`planned_2019`, QH-02A 2019, QĐ 878).**
- **Nghị định 168/2024/NĐ-CP** (xử phạt trật tự ATGT đường bộ, hiệu lực 01/01/2025): chỉ tham chiếu mức độ bị cấm, không dùng làm nguồn cấp quyền.

| Nhóm đường / mode | Pháp luật VN | Đối chiếu OSM | Kết luận cho Hòa Lạc |
|---|---|---|---|
| Đường cao tốc: foot, motorcycle, motorcar | Cấm người đi bộ, xe thô sơ, xe mô tô, xe gắn máy; ô tô đủ điều kiện kỹ thuật mới được vào | Default OSM trên `trunk` không phản ánh luật VN | Không có đường cao tốc trong polygon; `trunk` Quốc lộ 21 **không** được tự coi là đường cao tốc — cần xác định phân loại đường |
| Đường đô thị/khu vực (`tertiary`, `residential`, `unclassified`): foot | Được đi trên vỉa hè/đường dành riêng; nơi không có vỉa hè đi sát mép | yes | Ứng viên `allowed` sau khi xác nhận là đường công cộng và không có biển cấm; hiện `unknown` |
| Cùng nhóm: motorcycle, motorcar | Được đi trên lòng đường trừ khi biển cấm/đường dành riêng; xe máy không bị cấm mặc định | yes | Ứng viên `allowed` sau xác nhận; các way `motorcar=no/destination`, `motorcycle=no`, `motor_vehicle=destination` giữ `unknown` |
| `footway`, `path`, `cycleway`: foot | Đi trên đường dành cho người đi bộ | designated / yes / no (`cycleway`) | Ứng viên `allowed` cho foot; `cycleway` foot `unknown` nếu không có `foot=designated`/biển |
| `footway`, `path`, `cycleway`: motorcycle, motorcar | Không được đi vào đường dành riêng cho người đi bộ/xe đạp nếu có biển/đường dành riêng; nhưng thực tế phụ thuộc thành phần đường và nội quy VNU | no / no / no | **Không** tự gán `prohibited`: cần VNU xác nhận 349 footway/131 cycleway là "đường dành riêng" hay đường nội bộ dùng chung; hiện `unknown` |
| `service` (alley/driveway), `track` | Quyền đi phụ thuộc chủ sở hữu/đường nội bộ | track yes; service không rõ | `unknown`; `service=alley` và các way `destination` là ứng viên hạn chế |
| Toàn bộ đường khuôn viên ĐHQGHN | Đường nội bộ do ĐHQGHN/BQL quản lý theo nội quy (phải xin văn bản) | không có trong luật | `unknown` cho tới khi có nội quy/quyết định có phạm vi, ngày hiệu lực |

> Các tên luật/hiệu lực nêu trên là khung đối chiếu; môi trường rà soát không tải được toàn văn văn bản nên **số điều/khoản (Luật 36/2024/QH15, Luật Đường bộ 35/2024/QH15, NĐ 168/2024/NĐ-CP) và mã biển báo/ký hiệu cụ thể theo QCVN 41:2024/BGTVT + Thông tư 51/2024/TT-BGTVT phải được kiểm tra bản gốc** trước khi trích dẫn chính thức; báo cáo không tự đưa số điều hay mã biển khi chưa xác minh. Policy fail-closed của dự án không phụ thuộc các số điều này; toàn bộ 899 way inventory vẫn `access_status=unknown`.

## 7. Barrier, entrance và các lớp liên quan trong payload bbox

- **11 barrier nodes:** `barrier=gate` (`13430306192`, `13430306193`, `14292022965`, `14302097252`, `14305533006`); `barrier=lift_gate` (`9840864491`, `14292026833`, `14292026834`, `14292026835`, `14292026836`); `barrier=bollard` (`12777639278`). Chưa chứng minh node nào nằm trên tuyến/lối công cộng hoặc đang mở.
- **1.656 way có `barrier=*`:** 1.653 `kerb`, 3 `fence`. Phần lớn là kerb; không được diễn giải toàn bộ là cổng chặn đường. IDs và raw tags có trong OSM XML.
- **0 element có `entrance=*`** trong payload. Do bbox/response có giới hạn, con số này không chứng minh khu vực không có entrance.
- **1.060 highway ways** trong raw payload, gồm road/service/footway/path/cycleway/track/construction/proposed; `highway=steps` là **0**. Không có steps được xác nhận trong snapshot này; cần lấy snapshot đủ phạm vi trước khi kết luận về thực địa.
- Raw payload có **508 way mang `building=*`**, các POI/bus-stop node gồm 20 `highway=bus_stop`, 27 `public_transport=*`, 6 `amenity=*` và 3 `tourism=*` (các loại tag có thể trùng trên cùng element). Chưa có kiểm tra đối sánh lối vào công trình, quyền tiếp cận POI hay completeness.
- Có **61 relation**. Payload có route relations, nhưng **7.281 member references** trỏ tới node/way/relation không nằm trong payload. Đây là giới hạn đã quan sát của trích xuất bbox; relation không được coi là đầy đủ để dựng tuyến/quan hệ. Highway ways trong bbox không có node reference thiếu.

API OSM v0.6 `/map` mô tả rằng way chỉ được trả khi tham chiếu ít nhất một node trong bbox; way cắt bbox mà không có node bên trong có thể bị bỏ qua. Relation được trả theo tham chiếu nhưng không bảo đảm tải toàn bộ members đệ quy. Vì vậy số đếm trên chỉ mô tả **payload nhận được**, không phải số lượng thật trên khuôn viên.

## 8. Danh sách needs_review và evidence còn thiếu

1. **Toàn bộ 899 OSM way IDs × 2 hướng × 3 mode:** vẫn `unknown`. Dùng CSV inventory làm danh sách segment có geometry, source ID và tags; chưa có bảng evidence quản lý theo từng ô.
2. **Ưu tiên tag-specific trong inventory:** 15 way `foot=designated`; 1 way `motor_vehicle=destination`; 1 way `motorcar=no`; 4 way `motorcar=destination`; 228 way có `oneway`. Tất cả vẫn `unknown` cho tới khi kiểm tra nguồn hiện hành và tác động theo mode/hướng.
3. **161 way ngoài polygon trong bbox:** đặc biệt 2 way `motorcycle=no` và 2 way `motorcar=no` trên Đường Số 3, 5 way `motorcar=no` trên residential, 7 way `motorcar=destination` trên service/alley, và mâu thuẫn `foot=no`/`yes` trên Quốc lộ 21. Cần chốt các way này có thuộc phạm vi nghiên cứu không.
4. **Ưu tiên barrier:** 11 node gate/lift_gate/bollard ở trên; cần xác minh trạng thái, điều kiện đi qua, đối tượng được phép và các cạnh bị chia/cắt. Barrier `kerb`/`fence` cần phân loại riêng, không áp dụng như gate.
5. **Cần tìm entrance và vùng ngoài boundary:** snapshot hiện không có `entrance=*`, không có buffer và có thể bỏ đường cắt bbox. Cần nguồn chính thức về cổng/lối vào và hành lang kết nối trước khi lập danh sách đầy đủ.
6. **Nguồn để xin:** văn bản/nội quy hoặc xác nhận có ngày từ ĐHQGHN/VNU hay đơn vị quản lý cụ thể, phạm vi áp dụng rõ; nếu không công khai, thành viên dự án cần gửi câu hỏi chính thức và lưu phản hồi/URL/ngày. Bản đồ hiện trạng, bản quy hoạch, ảnh, hoặc việc nhìn thấy xe đi qua không đủ làm bằng chứng quyền lưu thông.

### 8.1 Câu hỏi cần xác minh từ VNU / đơn vị quản lý

1. **Phân loại pháp lý hạ tầng:** các "Tuyến Số 1..16", "Đường Số 3/6/12", "Đường Vào Trung tâm Giáo dục Quốc phòng", "Cầu Số 2/9/10/11", "Ngo 198 Quốc Lộ 21A" — tuyến nào là đường công cộng, tuyến nào nội bộ ĐHQGHN; có văn bản/quyết định nào? (213 way có tên, 199 way dạng nội bộ.)
2. **Đường Số 3** (`tertiary`, oneway; `motorcycle=no` ở `1569001131`/`1569001132`, `motorcar=no` ở `1569001133`/`1569001134`): quy định thật là cấm xe máy, cấm ô tô, hay chỉ cấm theo chiều/giờ? Xác nhận các way này có thuộc ranh giới không.
3. **349 `footway` + 131 `cycleway`** (gồm 15 way `foot=designated` và 15 way `bicycle=designated`): đây có phải "đường dành riêng cho người đi bộ/xe đạp" không? Xe máy/ô tô có được đi vào (nội bộ, giao hàng, khẩn cấp)?
4. **Cổng/barrier:** 11 node gate/lift_gate/bollard — cổng nào đang hoạt động, giờ mở/đóng, mode được qua, có kiểm soát vé/đăng ký xe; ảnh toàn bộ trạm gác/cổng (kể cả cổng ngoài bbox).
5. **`service=alley` / `destination`:** `954488282`, `1300477566` (Ngõ Nhà máy nước Hà Hoa Việt), `954304508`, `1055287669`, `1581141799` và các way ngoài polygon — đường tư nhân hay công cộng, có barie/giờ cấm, "destination" áp cho loại xe nào?
6. **`motorcar=no` trên residential:** `954304507` (inventory), `954175967` (Quốc Lộ 21), `954245095`, `954468858`, `954472106`, `957182895` (ngoài polygon) — lý do cấm ô tô, có biển báo hiện hành không?
7. **`track`, `path`** (17 way trong inventory): có thuộc ranh giới quản lý ĐHQGHN không; quyền đi từng mode?
8. **Quốc lộ 21 – Đường Hồ Chí Minh (`trunk`):** xác nhận phân loại đường, biển `foot=no`/`yes` mâu thuẫn ở các way ngoài polygon, có phải đường cao tốc không, hiệu lực từng đoạn.
9. **Quy hoạch/tạm thời:** xác nhận 16 way trong inventory (`construction` 11 + `proposed` 5; gồm Tuyến số 01, 04, 09, 16), 4 way `construction` ngoài polygon trong payload (CT.03) và 9 way "Tuyến Số 10" có `highway=residential` + `proposed=service` mâu thuẫn chưa đưa vào khai thác; nếu có bàn giao giai đoạn thì cung cấp mốc thời gian.
10. **Nội quy hiện hành:** văn bản quy định giao thông nội bộ/hoạt động trong khu đô thị ĐHQGHN Hòa Lạc (tốc độ, giờ cấm xe, tuyến cấm xe tải/xe máy), kèm ngày ban hành, hiệu lực và bản đồ phạm vi.

Mỗi câu trả lời phải được ghi thành bản ghi `segment/way ID × mode × direction × time/condition`, `status`, `reason_code`, `evidence_id`, nguồn, ngày truy cập, hiệu lực; thiếu hoặc mâu thuẫn → giữ `unknown`.

### Việc cần người phụ trách làm

- Xin VNU/đơn vị quản lý xác nhận các quy tắc theo foot, motorcycle, motorcar, giờ/điều kiện, chiều, barrier/gates và lối vào; yêu cầu chỉ rõ văn bản/phạm vi áp dụng.
- Khi có nguồn, ghi từng kết luận thành `segment × direction × mode × time/condition`, gồm URL/cơ quan, ngày truy cập, phạm vi hiệu lực, tag evidence, reason code và trạng thái review. Mâu thuẫn hoặc không truy nguyên được thì vẫn `unknown`.
- Không đổi `access_status` trong inventory và không bật cạnh cho route mặc định trước khi được review.
