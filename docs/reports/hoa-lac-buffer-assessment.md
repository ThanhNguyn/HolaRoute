# Đánh giá vùng buffer kết nối Hòa Lạc — HolaRoute (Phase 2)

> **Ngày:** 16/12/2026
> **Trạng thái:** **Đã extract, rà soát corridor và cập nhật buffer candidate — chưa chốt buffer cuối (`provisional_not_for_final_use`)**
> **Phạm vi:** extract từ PBF, đối chiếu topology và cập nhật buffer ứng viên; không sửa dữ liệu Phase 1 hay boundary VNU, không tạo boundary cuối.
> **Đầu ra:** `data/processed/osm/hoa-lac-bbox-extract.osm.pbf`, manifest `data/manifests/osm-hoa-lac-bbox-extract.json`, buffer ứng viên `data/boundary/hoa-lac-buffer-candidate.geojson`, script `scripts/assess_hoa_lac_buffer.py`.

## 0. Kết luận nhanh

- Có **47/899 way** trong inventory Phase 1 cắt đường biên VNU, tạo **55 điểm cắt** gom thành **27 vị trí** quanh chu vi; **852 way** nằm trọn trong core.
- KML VNU chỉ có **3 điểm cổng** (`Cổng số 3`, `Cổng số 4`, `Cổng số 5`). Không có placemark "trạm kiểm soát" nào trong lớp `Phạm vi khu đô thị, đường xanh, trạm kiểm soát` (`Trạm an ninh` là POI trong lớp `Công trình & Khu chức năng`, không phải cổng).
- Kết quả **snapshot API Phase 1** bên dưới là baseline lịch sử. Sau extract mới, script tìm được đường nối topology cho Cổng 3 và Cổng 4; 18 way từng bị đánh dấu đầu ngoài bbox đã được rà lại (14 có continuation trong extract, 3 còn cụt, 1 chỉ nối qua track).
- Lần đánh giá trên extract mới **trước rà soát**: **47 way cắt biên**, **56 way corridor**, buffer ứng viên **42,21 ha** (đệm ngang tham số 15 m), 17 thành phần hình học; điểm xa biên nhất **1.253 m**. Theo rà soát corridor (`docs/reports/hoa-lac-corridor-review.md`), buffer candidate hiện tại chỉ còn **10 way KEEP tạm thời** (Cổng 3: 4 way; Cổng 4: 6 way), **1,19 ha**, **2 thành phần** (mỗi nhóm 1 thành phần), điểm corridor xa biên nhất **182,7 m**; 46 way REVIEW không được đưa vào buffer. GeoJSON vẫn mang trạng thái `provisional_not_for_final_use` (chi tiết mục 7).
- Cổng 3 nối tới QL21 qua hai way mới `1569001130`, `1569960910`; Cổng 4 nối tới trục Làng Văn Hóa qua Đường Số 11. Cổng 5 có topology OSM từ Tuyến Số 1 qua `1581141799` tới Làng Văn Hóa, nhưng vị trí KML chưa chứng minh quyền ra/vào.
- Buffer **chưa thể chốt**: kết quả là topology OSM, không xác nhận đường hiện trạng/quyền lưu thông. Buffer candidate hiện tại chỉ gồm **10 way KEEP tạm thời** (Cổng 3, Cổng 4); **46 way REVIEW** (gồm `track` `898252085` và nhánh dài tới 1.253 m) không nằm trong buffer và vẫn cần rà soát/xác minh. Chi tiết ở mục 5.3, 6 và 7.

## 1. Nguồn & phương pháp

| Nguồn | Vai trò | Ghi chú |
|---|---|---|
| `data/boundary/hoa-lac-study-area.geojson` | Core VNU (RG 1000 ha, 1000,18 ha) | Giữ nguyên, không ghi đè |
| `data/derived/roads-inventory.csv` | 899 highway way Phase 1 | SHA-256 khớp manifest |
| `data/raw/osm-hoa-lac-osm-api-map.xml` | Snapshot OSM API Phase 1, bbox `[105.484228, 20.991172, 105.521789, 21.021979]` | Baseline cũ: 19.630 node / 4.253 way / 1.060 highway way |
| `data/raw/vnu-green-smart-campus-map.kml` | Lớp tham chiếu VNU (cổng, POI, tuyến bus) | Không phải bằng chứng pháp lý |
| `data/raw/vietnam-261214.osm.pbf` | Snapshot nguồn Geofabrik Vietnam, replication `2026-12-14T21:21:21Z` | Giữ nguyên, chỉ đọc |
| `data/processed/osm/hoa-lac-bbox-extract.osm.pbf` | Extract theo bbox mục 5.2 từ PBF nguồn | Input thực tế cho đánh giá cập nhật; Phase 1 không bị sửa |

Phương pháp:
1. Giao từng way inventory với chu vi core (Shapely) → way cắt biên.
2. Dựng đồ thị ngoài-core chỉ gồm way xe (`highway` không thuộc `footway/cycleway/path/steps/proposed/construction`), tìm đường đi ngắn nhất từ các node ngoài core tới node thuộc đường trục (`trunk/trunk_link/primary/secondary`) bằng node ID OSM dùng chung.
3. Đối chiếu điểm cổng KML với way gần nhất và khoảng cách tới đường biên (pyproj Geod).
4. Lệnh baseline: `python scripts/assess_hoa_lac_buffer.py --corridor-half-width-m 15`; sau extract, truyền XML đã convert bằng `--osm-xml` và nhãn nguồn `--source-label`. Bản cập nhật theo corridor review dùng thêm `--apply-corridor-review` (mục 7).

Không suy đoán quyền lưu thông từ tags; mọi kết nối chỉ là kết nối hình học/topology OSM.

## 2. Điểm kết nối theo snapshot API Phase 1 (baseline)

### 2.1. Cổng & mốc trong KML VNU

| Đối tượng KML | Tọa độ (lat, lon) | Vị trí so với core | Cách biên | Way OSM gần nhất | Trạng thái |
|---|---|---|---|---|---|
| `Cổng số 3` | 20.998553, 105.5218912 | **Ngoài** core 117 m | 117,1 m | `way/1569001131–1569001134` (Đường Số 3, tertiary) 9,9 m; footway `1569958643` 6,5 m | **Đã có bằng chứng cổng**; tuyến nối tới QL21 bị đứt trong snapshot (xem 4.1) |
| `Cổng số 4` | 20.9909543, 105.5178639 | **Ngoài** core 106 m | 106,3 m | `way/640496776` (Đường Số 11, residential) 4,9 m | **Đã có bằng chứng cổng**; tuyến tiếp theo bị snapshot cắt (xem 4.2) |
| `Cổng số 5` | 20.9930441, 105.4985337 | Trong core 92 m | 92,1 m | footway `1569974016/17/18` 5,7–8,3 m; `way/1569975304/1569975306` (Tuyến Số 1, tertiary) 13,1 m | **Ứng viên**: cổng nằm trên hoặc gần vành đai Tuyến Số 1, cách corridor cắt biên `1581141799` khoảng 92 m; chưa có bằng chứng cổng gắn trực tiếp với đường ra ngoài |
| `Trạm an ninh` | 20.9983191, 105.5167928 | Trong core | — | — | POI, **không phải cổng** |
| Trạm kiểm soát / lối ra vào khác | — | — | — | — | **Không có placemark** trong KML; không xác minh được |

Ghi chú KML: lớp `Phạm vi khu đô thị, đường xanh, trạm kiểm soát` chỉ chứa `Polygon_001` (boundary RG 1000 ha), `Polygon_002` ("Đường khu 2"), `Polygon_003` ("250.N HACH"), `Polyline_001` ("-8"); **không có điểm trạm kiểm soát**. Lớp tuyến bus có polyline đi sát khu vực cổng 3 (điểm đầu 105.520701, 20.998582) — chỉ là bằng chứng lưu thông nội khu, không xác nhận quyền lối vào.

### 2.2. Các way cắt biên (47 way, 27 vị trí)

| # | Vị trí cắt (lat, lon) | Way OSM (class) | Phân loại bằng chứng |
|---|---|---|---|
| 1 | 21.02197, 105.51460 | `952586031` residential | Chưa xác minh (điểm cụt `node/8816489567`, ngoài bbox) |
| 2 | 21.02196, 105.51875 & 21.02045, 105.51854 | `897393648` Ngõ 198 QL21A, `956686189`, `952579890` | **Đã có bằng chứng**: `897393648` → `node/8340744469` (`1241374540` QL21); `956686189` → `952579547` → `897393648`; `952579890` cụt (`node/8816702077`) |
| 3 | 21.02194, 105.50766 | `1055287669` residential | Chưa xác minh (chỉ nối `1212165123` inventory, nhánh cụt) |
| 4 | 21.02193, 105.51187 | `952584720` residential | Chưa xác minh (điểm cụt ngoài bbox) |
| 5 | 21.02181, 105.50553 | `1212165123` residential | Chưa xác minh (điểm cụt `node/7884264215`, ngoài bbox) |
| 6 | 21.02143, 105.50325 | `896262522` residential | Chưa xác minh (điểm cụt `node/8832447870`, ngoài bbox; nối `954304508` inventory) |
| 7 | 21.02083, 105.49948 | `954304508` residential | Chưa xác minh (chỉ nối `896262522` inventory, nhánh cụt) |
| 8 | 21.02045, 105.51854 | `952579890`, `956688689` residential | Chưa xác minh: `952579890` cụt tại `node/8816702077` (ngoài bbox); `956688689` cụt tại `node/8853931535` (trong bbox) |
| 9 | 21.01934, 105.49327 | `954296316` residential | Chưa xác minh (điểm cụt `node/8832378800`, trong bbox) |
| 10 | 21.01728, 105.48926 | `1092053804`, `1314324281` Tuyến Số 5 (tertiary); `1570300290` cycleway; `1570300293` footway | **Ứng viên**: Tuyến Số 5 nối qua `1364735076` (tertiary_link) tới `node/8830994157` (`898252085` track) nhưng không có đường đi ngoài-core tới trục trong đồ thị đã lọc |
| 11 | 21.01158–21.01270, 105.51692–105.51715 | `896500030`, `1072584016`, `1193924635` (proposed) residential | **Đã có bằng chứng**: `1072584016` → `node/8333707485` (QL21 `975270328`); `896500030` → `1300477569` → `node/12045699893` (QL21 `975270328`); `1193924635` proposed → `node/1905145332` (QL21) — *proposed không tính mở hiện trạng* |
| 12 | 21.01064, 105.48765 | `954119777` service | Chưa xác minh (điểm cụt `node/8830799308`, trong bbox) |
| 13 | 21.00840, 105.48783 | `952863373` service | Chưa xác minh (nối track `898252085` tại `node/8341838396`, ngoài bbox) |
| 14 | 21.00825, 105.51643 | `1364735061`, `1364735062` (construction); `1318794023` track | Chưa tính vào mạng hiện trạng: hai way construction chạm QL21 (`node/12638451380`, `12638451383`) |
| 15 | 21.00577, 105.48436 | `898252085` track | **Đã có bằng chứng (hạng track)**: → `node/8347640896` (Làng Văn Hóa `501175768`); ngoài core 2.278 m, xa biên tới 428 m |
| 16 | 21.00225, 105.51908 | `1300477566` service (Ngõ Nhà máy nước Hà Hoa Việt) | **Đã có bằng chứng**: → `node/8344370564` (QL21 `966945616`) |
| 17 | 20.99977, 105.48991 | `957752518`, `1073109944` residential | **Đã có bằng chứng**: `957752518` → `485079363` → `node/4778485559` (Làng Văn Hóa `1576300208`); `1073109944` → `957752518` → `1534211836` → `node/2516489812` (Làng Văn Hóa) |
| 18 | 20.99892, 105.49319 | `1574335971` residential | **Đã có bằng chứng**: → `957752518` → `485079363` → Làng Văn Hóa |
| 19 | 20.99861, 105.52072 | `1569589277` (Đường vào TTGD Quốc phòng), `1569609412` (Đường Số 3, tertiary), `1216158205`/`1289075474` cycleway, `1569958643`/`1569958645` footway | `1569589277` **đã có bằng chứng** → `733919206` → `node/6873485230` (QL21). **`1569609412` (Cổng 3): Ứng viên, đứt 75 m tới QL21** (mục 4.1). Foot/cycle chưa xác minh |
| 20 | 20.99677, 105.49366 | `1051440599` residential | **Đã có bằng chứng**: → `957180924` → `957180923` → `954470099` → `957752518` → `485079363` → Làng Văn Hóa |
| 21 | 20.99479, 105.49361 | `957752518` residential (điểm cắt thứ hai) | **Đã có bằng chứng** (cùng tuyến mục 17) |
| 22 | 20.99466, 105.52177 | `896414635` Ngõ 1 Cụm 1 Thôn 2 Thạch Hoà | Chưa xác minh (điểm cụt `node/1905145306`, ngoài bbox) |
| 23 | 20.99222, 105.49843 | `1581141799` unclassified; `1180134706` construction | **Đã có bằng chứng (ứng viên Cổng 5)**: → `node/10960900781` (Làng Văn Hóa `1569002548`); cách cổng 5 KML khoảng 92 m; `1180134706` construction không tính |
| 24 | 20.99185, 105.51715 | `640496776` Đường Số 11; footway `1570280663/1570280676`, cycleway `1570306257/1570306259` | **Cổng 4: Ứng viên, tuyến cụt ngoài bbox** (mục 4.2); foot/cycle chưa xác minh |
| 25 | 20.99128, 105.50937 | `896548431` residential | Chưa xác minh (điểm cụt `node/8334059176`, ngoài bbox) |
| 26 | 20.99119, 105.50633 | `1569059109` residential; `954246262` service | **Đã có bằng chứng** cho `1569059109`: → `node/1660068201` (Làng Văn Hóa); `954246262` cụt (`node/8831949310`, ngoài bbox) |
| 27 | 20.99117, 105.50481 | `1299902913` service | Chưa xác minh (nối `954246262`, cụt) |

(Tổng 47 way: residential 22, service 5, cycleway 5, footway 5, tertiary 3, construction 3, track 2, proposed 1, unclassified 1. Một số way cắt biên nhiều điểm nên xuất hiện ở nhiều cụm.)

## 3. Tuyến đường kết nối & buffer theo snapshot API Phase 1 (baseline)

### 3.1. Hành lang đã có bằng chứng tới đường trục (21 way, 13 inventory + 8 ngoài inventory)

| Way | Class | Trong inventory? | Điểm kết thúc ngoài core | Khoảng cách xa nhất từ biên |
|---|---|---|---|---|
| `897393648` | residential (Ngõ 198 QL21A) | Có | `node/8340744469` = QL21 `1241374540` | 177 m |
| `956686189` | residential | Có | → `952579547` → `897393648` → QL21 | 83 m |
| `952579547` | residential | Không | → `node/8340744469` (QL21) | 73 m |
| `1072584016` | residential | Có | `node/8333707485` = QL21 `975270328` | 178 m |
| `896500030` | residential | Có | → `1300477569` → `node/12045699893` (QL21) | 61 m |
| `1300477569` | residential | Không | → `node/12045699893` (QL21) | 177 m |
| `1300477566` | service | Có | `node/8344370564` = QL21 `966945616` | 177 m |
| `1569589277` | residential (Đường vào TTGD QP) | Có | → `node/8344370551` → `733919206` → `node/6873485230` (QL21) | 17 m |
| `733919206` | residential (Đường vào TTGD QP) | Không | → `node/6873485230` (QL21 `1242183438`) | 181 m |
| `1581141799` | unclassified | Có | `node/10960900781` = Làng Văn Hóa `1569002548` | 183 m |
| `1569059109` | residential | Có | `node/1660068201` = Làng Văn Hóa `1569002548` | 184 m |
| `957752518` | residential | Có | → `485079363` → `node/4778485559` (Làng Văn Hóa `1576300208`) | 263 m |
| `485079363` | service | Không | → `node/4778485559` | 357 m |
| `1073109944` | residential | Có | → `957752518` → `1534211836` → `node/2516489812` (Làng Văn Hóa) | 141 m |
| `1534211836` | residential | Không | → `node/2516489812` | 184 m |
| `1574335971` | residential | Có | → `957752518` → `485079363` → Làng Văn Hóa | 170 m |
| `1051440599` | residential | Có | → `957180924` → `957180923` → `954470099` → `957752518` → `485079363` → Làng Văn Hóa | 15 m |
| `957180924` / `957180923` / `954470099` | residential | Không | chuỗi tới `957752518` | 21 / 85 / 217 m |
| `898252085` | track | Có | `node/8347640896` = Làng Văn Hóa `501175768` | 428 m |

### 3.2. Cách xác định buffer (không dùng bán kính cố định)

- **Phạm vi dọc hành lang là dữ liệu thực tế**: lấy đúng hình học các way OSM từ điểm cắt biên tới **nút giao với đường trục đầu tiên** (node dùng chung với `trunk`/`trunk_link`). Điểm kết thúc buffer là nút giao đó, không phải bán kính.
- **Đệm ngang** `corridor_half_width_m = 15` (m) là **tham số cấu hình** (cờ `--corridor-half-width-m`), không phải kết quả phân tích: OSM không có tag `width` cho hầu hết các way này, nên bề rộng hành lang không thể suy ra từ dữ liệu; 15 m đủ phủ mặt đường + lề hai bên theo centreline và **không** phải ranh giới đất. Trong buffer candidate hiện tại, 15 m chỉ được ghi dưới `provisional_parameter` (mục 7). Khi có dữ liệu chỉ giới/quy hoạch, thay tham số này.
- Buffer được chiếu sang UTM 48N (EPSG:32648) để đệm theo mét, sau đó chuyển lại WGS84 và **trừ core** để không chồng lấn.
- **Kết quả baseline lịch sử theo snapshot API Phase 1** (không còn là nội dung file `data/boundary/hoa-lac-buffer-candidate.geojson` hiện tại; file hiện tại theo mục 7): 3 feature —
  - `core:vnu-study-area` — **bản sao nguyên trạng** polygon VNU (toạ độ khớp từng điểm; diện tích 1000,18 ha không đổi; không tính buffer vào diện tích VNU);
  - `buffer:candidate-corridors` — MultiPolygon 10 phần, **18,88 ha**, 21 way hành lang, điểm xa biên nhất 428 m; gắn `corridor_half_width_m`, danh sách way ID, trạng thái `provisional_not_for_final_use`;
  - `buffer:unverified-approaches` — MultiLineString hình học OSM thực của 2 nhánh chưa xác minh (Cổng 3, Cổng 4), **không nhập** vào buffer.

## 4. Khoảng thiếu theo snapshot API Phase 1 (đã được extract mới rà lại)

> Các kết luận trong mục 4 mô tả snapshot nhỏ Phase 1 trước extract; trạng thái mới được cập nhật tại mục 5.3.

### 4.1. Cổng 3 — thiếu đoạn nối ~75 m tới QL21

`way/1569609412` (Đường Số 3) cắt biên tại 20.99850, 105.520746, đi ra đông tới `node/14292026832` (105.5217982, 20.9985711) nối với 4 way `1569001131–1569001134`. Node này nằm ngoài bbox snapshot (bbox east = 105.521789), và **không nối node với QL21** `node/4920510562` (105.5225175, 20.9986348) — còn thiếu **75,1 m**. Đây là tuyến tiếp cận cổng 3 KML (cổng cách đầu đường 9,9 m). Way nối và các node của nó gần như chắc chắn nằm ngoài bbox nên không có trong payload; **chưa xác minh**.

### 4.2. Cổng 4 — thiếu đoạn tiếp theo phía nam

`way/640496776` (Đường Số 11) cắt biên tại 20.99185, 105.517149, ra ngoài tới `node/14305389778` (20.9907775, 105.5180674) — cách biên 128 m, nằm ngoài bbox (nam = 20.991172), bậc 1 (không nối way nào khác trong payload). Cổng 4 KML cách đầu way 4,9 m. Đường tiếp tục tới đâu (QL21 / nhánh `Đi Hòa Bình` `trunk_link` `498577972` hay Làng Văn Hóa) **chưa xác minh**.

### 4.3. Các nhánh chưa xác minh khác

- 18 way cắt biên có đầu ngoài cùng nằm **ngoài bbox** và không nối được tới đường trục trong payload (17 way bậc 1; `952863373` bậc 2 nhưng chỉ nối track inventory `898252085`): `640496776`, `896262522`, `896414635`, `896548431`, `952579890`, `952584720`, `952586031`, `952863373`, `954246262`, `1055287669`, `1212165123`, `1216158205`, `1289075474`, `1569958643`, `1569958645`, `1570280676`, `1570306257`, `1570306259`. Không thể phân biệt đường cụt thật hay bị snapshot cắt.
- Các way `construction`/`proposed` (`1364735061`, `1364735062`, `1180134706`, `1193924635`) chạm QL21/Làng Văn Hóa nhưng **không được tính** vào mạng hiện trạng.
- `Tuyến Số 5` (`1092053804`, `1314324281`), `952863373` chỉ nối được tới track `898252085` qua `node/8830994157` / `node/8341838396` — chưa xác nhận là lối vào xe hợp lệ.
- KML không có điểm trạm kiểm soát hay lối ra vào nào khác; **không** suy quyền lưu thông của bất kỳ cổng/corridor nào từ dữ liệu này.

## 5. Đối chiếu dữ liệu Phase 1 & đề xuất extract PBF bổ sung

### 5.1. Coverage 899 way Phase 1

- **852 way** nằm hoàn toàn trong core; **47 way** cắt biên (tổng ngoài core **13.906 m**, **612 node** nằm ngoài core).
- 47 way này đã bao phủ **các đoạn ngoài core** của chính chúng trong bbox snapshot, nhưng **không** bao gồm đường nối tiếp hay đường trục hoàn chỉnh.
- **34 way ngoài inventory** (mạng đường bbox chia sẻ node với các way cắt biên, 321 node) cần bổ sung để không cụt tại vùng chuyển tiếp; trong đó 8 way là mắt xích hành lang đã xác định (mục 3.1): `485079363`, `733919206`, `952579547`, `954470099`, `957180923`, `957180924`, `1300477569`, `1534211836`.
- Không kết luận dữ liệu Phase 1 sai: khác biệt/thiếu là do bbox API được đặt đúng bằng envelope boundary (không buffer) và cơ chế API không trả way không có node trong bbox.

### 5.2. Bbox extract từ `vietnam-261214.osm.pbf` (đã chạy)

- **Bbox đã extract** (minlon, minlat, maxlon, maxlat): `[105.4755, 20.9885, 105.5245, 21.0275]`. BBox bao vùng core, corridor và các đoạn tiếp nối mục tiêu; kết quả thực tế được ghi ở mục 5.3.
- **OSM IDs dự kiến cần có trước extract** (way; danh sách kiểm tra ban đầu, không phải danh sách đầy đủ của extract):
  - 47 way cắt biên: `640496776, 896262522, 896414635, 896500030, 896548431, 897393648, 898252085, 952579890, 952584720, 952586031, 952863373, 954119777, 954246262, 954296316, 954304508, 956686189, 956688689, 957752518, 1051440599, 1055287669, 1072584016, 1073109944, 1092053804, 1180134706, 1193924635, 1212165123, 1216158205, 1289075474, 1299902913, 1300477566, 1314324281, 1318794023, 1364735061, 1364735062, 1569059109, 1569589277, 1569609412, 1569958643, 1569958645, 1570280663, 1570280676, 1570300290, 1570300293, 1570306257, 1570306259, 1574335971, 1581141799`;
  - 34 way ngoài inventory dùng chung node: `485079363, 501175768, 733919206, 896498211, 896880716, 897861189, 952579547, 952866152, 954300504, 954304712, 954470099, 954472661, 957180922, 957180924, 957180925, 957182893, 957182896, 957186570, 966945616, 966945617, 975270328, 1051440600, 1075280460, 1241374540, 1300477569, 1364735076, 1534211836, 1569001131, 1569001132, 1569001133, 1569001134, 1569002548, 1569650839, 1570280662`;
  - way trục liên quan để kiểm tra nút giao: `1241374540, 975270328, 966945616, 966945617, 1242183438, 1570537021, 1570537023, 501175768, 1569002548, 1576300208, 498577972` (trunk_link `Đi Hòa Bình`), `1569056679/1534107167` (N12), `733916483/800878328` (N14).
- **Node then chốt cần kiểm tra**: nút giao trục `8340744469, 8333707485, 8344370564, 6873485230, 12045699893, 1660068201, 10960900781, 4778485559, 2516489812, 8347640896`; đầu bị cắt `14305389778` (Cổng 4), `14292026832` (Cổng 3); node QL21 mục tiêu `4920510562`; các đầu ngoài bbox của 18 way cụt liệt kê ở 4.3.
- Trạng thái sau extract và đánh giá lại được ghi ở mục 5.3; không sửa manifest Phase 1. Việc chấp thuận corridor IDs và chốt boundary vẫn đang chờ các quyết định/bằng chứng ở mục 6.

### 5.3. Kết quả sau extract và chạy lại đánh giá (16/12/2026)

- Extract `data/processed/osm/hoa-lac-bbox-extract.osm.pbf` theo bbox `[105.4755, 20.9885, 105.5245, 21.0275]` bằng Osmium Tool 1.19.1, strategy `smart`. Counts: **25.061 nodes / 5.001 ways / 77 relations**; SHA-256 `a847f6b21aa204f258752d1eedf7f6efe10adedd8030bf30fd83b6ce55be7500`. `osmium check-refs`: 0 node refs thiếu trong ways. 25/25 multipolygon relations complete; các relation khác vẫn có member refs ngoài extract, như dự kiến với strategy này.
- Đối chiếu CSV Phase 1: **899/899 IDs có mặt**, **0 mất**, **0 thay tags, node refs, geometry, version hoặc timestamp**. PBF nguồn không có `changeset/uid/user`; changeset Phase 1 không thể đối chiếu từ input này. Chi tiết checksum và validation ở `data/manifests/osm-hoa-lac-bbox-extract.json`.
- Chạy `scripts/assess_hoa_lac_buffer.py` trên XML tạm convert từ PBF bằng `osmium cat`, `--corridor-half-width-m 15`: **47 crossing ways**, **56 corridor ways**, **42,21 ha**, **17 thành phần**, xa biên nhất **1.253 m**. Danh sách corridor IDs trước rà soát đã được thay bằng bản cập nhật 10 KEEP ở mục 7; đây là ứng viên, không phải ranh giới cuối. Geometry core được copy khớp chính xác với VNU boundary. Hash GeoJSON trước rà soát: `f0c00309c64db43bf4d297f0f0cc314a10987ab5c87d2803d6aaf6b8f9970eb2`.
- Cổng 3: từ đầu cũ `14292026832`, đường đi topology tới QL21 node `4920510562` dài **78,4 m**, qua `1569001130`, `1569960910`, rồi `1242183438`; hai way đầu chưa có trong snapshot Phase 1. Cổng 4: từ `14305389778` tới trục Làng Văn Hóa tại `8333144540` dài **64,1 m**, qua `1570306256`, `1570281036`, `1570311895`, `1570311896`, `1551903470`. Hai lối này nằm trong **10 way KEEP tạm thời** của buffer candidate hiện tại (mục 7), nhưng chưa xác nhận quyền tiếp cận.
- Cổng 5: topology `Tuyến Số 1` (`1569975304/05`) → node `5677458775` → `1581141799` → node `10960900781` → `Đường Làng Văn Hóa` (`1569002548`) có trong extract. Điểm KML cách tuyến `1569975304` **13,1 m**, nút đầu corridor **52,8 m**; đây chưa phải xác minh cổng pháp lý hay quyền lưu thông.
- Rà 18 way cũ: **14** có continuation nối thêm trong extract; **3** vẫn có đầu cụt không có highway way khác (`896262522`, `1569958643`, `1569958645`); `952863373` chỉ nối tới `898252085` loại `track`. Một số way đã được nối nhưng còn đầu nhánh cụt khác; xem bảng chi tiết trong manifest extract.
- Sự tăng từ ứng viên cũ **21 way / 18,88 ha / 428 m** lên **56 way / 42,21 ha / 1.253 m** là do mở rộng snapshot và tìm được các tuyến tiếp nối, không phải buffer đã được duyệt. Đây là tập trung gian **trước rà soát**; sau corridor review, buffer candidate hiện tại chỉ còn **10 way KEEP / 1,19 ha / 182,7 m** (mục 7), 46 way REVIEW không được đưa vào. Thuật toán chỉ xét topology OSM và coi `track` là đường xe trong đồ thị khảo sát; không chứng minh thực địa, quyền đi, hoặc tuyến nào cần đưa vào phạm vi sản phẩm.

## 6. Kết luận

- **Buffer chưa thể chốt** làm phạm vi chính thức. Extract, đánh giá topology và corridor review đã chạy; buffer candidate hiện tại đã thu gọn còn **10 way KEEP tạm thời** (Cổng 3, Cổng 4), **1,19 ha**, 2 thành phần; phần còn thiếu là xác minh hiện trạng/quyền tiếp cận, bề rộng chính thức và quyết định cho 46 way REVIEW.
- **Đã xác minh ở mức topology**: tuyến nối Cổng 3 tới QL21, tuyến Cổng 4 tới trục Làng Văn Hóa; corridor `1581141799` (REVIEW) có liên kết node tới Tuyến Số 1 và Làng Văn Hóa. Không kết luận về quyền ra/vào, trạng thái thực địa hay tính pháp lý của cổng.
- **Hướng tiếp theo:** (1) xác minh 10 way KEEP tạm thời và tiếp tục rà soát 46 way REVIEW — gồm `track`, nhánh dài và các đoạn `proposed`/`construction` — mà không đưa vào buffer candidate hay đổi trạng thái REVIEW thành EXCLUDE; (2) xin/xác minh tài liệu VNU/quản lý đường về vị trí cổng và quyền tiếp cận; (3) xác nhận bề rộng/ranh hành lang hoặc giữ 15 m chỉ là `provisional_parameter`; (4) chỉ sau các quyết định đó mới cập nhật corridor set, tái tạo candidate, review hình học và lập boundary/manifest cuối riêng.
- **Còn chưa xác minh:** ba đầu cụt nêu tại mục 5.3 (có thể là cụt thật), tiếp cận hợp pháp/hiện trạng của mọi corridor, bề rộng thực tế và phạm vi có cần bao gồm 46 way REVIEW/hành lang xa tới 1.253 m hay không; 46 way này không nằm trong buffer candidate hiện tại.
- **Không thực hiện trong lượt này:** không chốt buffer, không tạo boundary cuối, không thay đổi manifest/snapshot Phase 1 hoặc boundary VNU.

## 7. Cập nhật buffer candidate theo corridor review (16/12/2026)

> **Trạng thái:** `provisional_not_for_final_use` — ứng viên kỹ thuật để thảo luận, **không** phải boundary cuối, **không** xác nhận quyền lưu thông hay tính pháp lý của cổng.

### 7.1. Phạm vi KEEP và nguồn hình học

- Chỉ dùng **10 OSM way KEEP tạm thời** đúng theo `docs/reports/hoa-lac-corridor-review.md`; không thêm way REVIEW nào:
  - **Cổng 3 (4 way):** `1569609412`, `1569001130`, `1569001131`, `1569960910`.
  - **Cổng 4 (6 way):** `640496776`, `1570306256`, `1570281036`, `1570311895`, `1570311896`, `1551903470`.
- Hình học lấy từ extract PBF đã xác minh `data/processed/osm/hoa-lac-bbox-extract.osm.pbf` (SHA-256 `a847f6b21aa204f258752d1eedf7f6efe10adedd8030bf30fd83b6ce55be7500` trong manifest `data/manifests/osm-hoa-lac-bbox-extract.json`), convert tạm sang OSM XML bằng `osmium cat`; không tự tạo hoặc sửa tọa độ đường. Chỉ phần ngoài VNU core được đệm và đưa vào buffer; core giữ nguyên, khớp chính xác `data/boundary/hoa-lac-study-area.geojson` (1.000,18 ha).
- Lệnh tái lập:
  `osmium cat data/processed/osm/hoa-lac-bbox-extract.osm.pbf -o <temp>/hoa-lac-extract.xml`
  `python scripts/assess_hoa_lac_buffer.py --apply-corridor-review --corridor-half-width-m 15 --osm-xml <temp>/hoa-lac-extract.xml --source-label "data/processed/osm/hoa-lac-bbox-extract.osm.pbf (converted to temporary OSM XML for assessment)"`

### 7.2. Kết quả buffer sau khi chạy

| Nhóm | Gate | Số way | Way IDs | Diện tích buffer (ha, UTM 48N) | Thành phần hình học | Điểm corridor xa biên core nhất |
|---|---|---|---|---|---|---|
| `gate3` | Cổng 3 | 4 | `1569609412`, `1569001130`, `1569001131`, `1569960910` | 0,55 | 1 (MultiPolygon) | 182,7 m |
| `gate4` | Cổng 4 | 6 | `640496776`, `1570306256`, `1570281036`, `1570311895`, `1570311896`, `1551903470` | 0,64 | 1 (MultiPolygon) | 180,8 m |
| **Tổng** | — | **10** | — | **1,19** | **2** | **182,7 m** |

- GeoJSON `data/boundary/hoa-lac-buffer-candidate.geojson` có 3 feature: `core:vnu-study-area`, `buffer:candidate-corridors-gate3`, `buffer:candidate-corridors-gate4`; các nhóm Cổng 3/Cổng 4 được giữ riêng để kiểm tra. Geometry hợp lệ, không rỗng; buffer không chồng lấn core. Hash GeoJSON sau cập nhật: `e3a655e557087a603a65a168e31586f526beb9887a7584ce44059c1b6d457028`.
- **Tham số bề rộng:** chỉ giữ dưới dạng `provisional_parameter` (`corridor_half_width_m = 15.0` m, status `provisional_parameter`), không phải bề rộng chính thức hay ranh giới đất; đây là tham số cấu hình đệm ngang centreline OSM trong EPSG:32648 và cần thay khi có dữ liệu chỉ giới/quy hoạch. Không có trường `corridor_half_width_m` cấp cao nhất như bề rộng đã chốt.

### 7.3. 46 way REVIEW không đưa vào buffer

Các way sau giữ nguyên trạng thái **REVIEW**, không nằm trong buffer candidate và không bị xóa khỏi extract, inventory hay dữ liệu mạng đa phương thức (danh sách cũng được ghi trong `excluded_review_way_ids` của GeoJSON):

`485079363`, `733919206`, `896404724`, `896414635`, `896500030`, `896548431`, `897393648`, `897495757`, `897511672`, `897512775`, `897528857`, `898252085`, `952553927`, `952579547`, `952584720`, `952586031`, `952586786`, `952707636`, `952863373`, `954246262`, `954446012`, `954467300`, `954470099`, `956686189`, `956688690`, `957180923`, `957180924`, `957752518`, `1016759173`, `1016759174`, `1051440599`, `1055287669`, `1072584016`, `1073109944`, `1092053804`, `1212165123`, `1299902913`, `1300477566`, `1300477569`, `1314324281`, `1364735076`, `1534211836`, `1569059109`, `1569589277`, `1574335971`, `1581141799`.

### 7.4. Kiểm tra và giới hạn

- Kiểm tra tự động trong `tests/test_hoa_lac_buffer_candidate.py`: chọn đúng 10 KEEP, loại đủ 46 way REVIEW, core khớp chính xác study area, geometry buffer hợp lệ/không rỗng/không chồng lấn core, provenance và trạng thái `provisional_not_for_final_use`, tham số 15 m chỉ là `provisional_parameter`.
- Không sửa dữ liệu Phase 1, OSM snapshot, manifest extract hay VNU boundary; không đổi trạng thái 46 way REVIEW thành EXCLUDE; không xác nhận quyền lưu thông/tính pháp lý của cổng; không chốt buffer và không tạo boundary cuối.
- **Chưa chạy/chưa kiểm tra:** chưa đối chiếu thực địa hoặc văn bản quản lý về vị trí cổng, hiện trạng đường và quyền tiếp cận; 15 m vẫn là tham số tạm, chưa có bề rộng chính thức.
