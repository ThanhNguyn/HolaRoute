# Nguồn và xác minh ranh giới nghiên cứu Hòa Lạc

> **Trạng thái:** Đã có lớp ranh giới sơ bộ để dùng cho Phase 1; **chưa phải ranh giới GIS pháp lý** của ĐHQGHN.
> **Ngày kiểm tra:** 13/12/2026
> **Phạm vi:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc, khoảng 1.000 ha.
> **Liên quan:** [Khảo sát bản đồ Hòa Lạc](../khao-sat-ban-do-hoa-lac.md), [đối chiếu VNU–OSM](../reports/vnu-osm-differences.md).

## 1. Kết luận

1. Bản đồ hiện trạng VNU (tháng 8/2026) có lớp **“Phạm vi khu đô thị, đường xanh, trạm kiểm soát”**. Đối tượng `Polygon_001` / mô tả **“RG 1000 ha”** là một vòng khép kín có **130 đỉnh duy nhất** (131 vị trí tọa độ gồm điểm đóng vòng), diện tích geodesic **1.000,18 ha**, chu vi **13,621 km**.
2. Diện tích này khớp với bản quy hoạch QH-02A năm 2019 (**999,92 ha**) trong sai số **0,26 ha (0,026%)**. Đây là bằng chứng diện tích, **không phải** bằng chứng hình học từng đoạn.
3. `way/923220611` trên OSM có **61 đỉnh duy nhất** (62 vị trí tọa độ gồm điểm đóng vòng), diện tích geodesic **932,76 ha**, chu vi **12,67 km** — nhỏ hơn diện tích study area VNU **67,42 ha**. Không được hiểu đây là diện tích phần thiếu: overlay UTM 48N cho thấy **72,75 ha chỉ thuộc VNU**, **5,38 ha chỉ thuộc OSM** và **926,70 ha giao nhau**. Chênh lệch hình học tập trung chủ yếu ở phía bắc; diện tích riêng của dải này chưa được tính. Khoảng cách lớn nhất từ đỉnh VNU tới polygon OSM là **249,3 m**.
4. Vì vậy:
   - **Ranh giới nghiên cứu tạm thời:** polygon `RG 1000 ha` từ KML Google My Maps được trang VNU nhúng; không phải ranh giới GIS pháp lý.
   - **OSM `way/923220611`:** lớp ứng viên/đối chiếu riêng, không dùng làm boundary duy nhất.
   - **PDF QH-02A 2019:** lớp quy hoạch/định hướng, không phải hiện trạng và không có CRS.

## 2. Nguồn dữ liệu

| Nguồn | URL / file | Ngày lấy | Vai trò | Giấy phép / điều kiện |
|---|---|---|---|---|
| Bản đồ hiện trạng VNU | [Trang Đại học Giáo dục – ĐHQGHN](https://education.vnu.edu.vn/tin-tuc/tin-tuc-dai-hoc-quoc-gia-ha-noi/ban-do-khu-do-thi-dhqghn-tai-hoa-lac/) → [Google My Maps](https://www.google.com/maps/d/viewer?mid=1D9Eaubo9sK9_KCTOqSD4n2_5AbZkoV4) | 13/12/2026 | Ranh giới chính, POI, tuyến bus | Google Maps/My Maps Terms; không phải dữ liệu mở |
| KML xuất từ My Maps | `data/raw/vnu-green-smart-campus-map.kml` | 13/12/2026 | Nguồn hình học để tách `RG 1000 ha` | Như trên; lưu ngoài Git |
| OSM `way/923220611` | [openstreetmap.org](https://www.openstreetmap.org/way/923220611) · `data/raw/osm-way-923220611-full.xml` | 13/12/2026 | Polygon campus ứng viên | ODbL 1.0 |
| Quy hoạch QH-02A 2019 | [PDF trên CDN VNU](https://cdnportal.vnu.edu.vn/data/0/documents/2025/07/08/upload_2/qh02a-qh-tmb-sdd-dhqghn-1-5000-1a0-vnumedia-july2025.pdf) · `data/raw/qh02a-qh-tmb-sdd-dhqghn-1-5000-1a0-vnumedia-july2025.pdf` | 13/12/2026 | Lớp quy hoạch/định hướng | Tài liệu VNU công bố; chưa xác minh giấy phép mở |

Manifest và SHA-256:

- `data/manifests/vnu-campus-map-kml.json`
- `data/manifests/osm-way-923220611.json`
- `data/manifests/qh02a-2019-planning.json`

`retrieved_at_utc` trong manifest là lúc lấy snapshot nguồn; `generated_at_utc` trong GeoJSON là lúc chuyển đổi hình học.

## 3. Kết quả hình học

Đo bằng `pyproj.Geod` trên WGS84; chồng lớp bằng UTM 48N (EPSG:32648).

| Ranh giới | Đỉnh duy nhất | Diện tích (ha) | Chu vi (km) | Ghi chú |
|---|---:|---:|---:|---|
| `RG 1000 ha` (VNU current map) | 130 | **1.000,18** | 13,621 | Số đỉnh không tính điểm đóng vòng; dùng làm `study_area_primary` |
| OSM `way/923220611` | 61 | **932,76** | 12,67 | Số đỉnh không tính điểm đóng vòng; polygon hợp lệ, `osm_campus_candidate` |
| QH-02A 2019 (số liệu bản vẽ) | — | **999,92** | — | Không có CRS; không đo trực tiếp từ PDF |

Chênh lệch diện tích geodesic: **67,42 ha** (OSM nhỏ hơn ranh giới chính).

Chồng lớp UTM 48N:

| Chỉ số | Diện tích (ha) |
|---|---:|
| Phần giao nhau | 926,70 |
| Chỉ thuộc ranh giới VNU | 72,75 |
| Chỉ thuộc OSM | 5,38 |

### Vì sao diện tích geodesic và overlay UTM không khớp tuyệt đối?

Đây là hai phép đo trên hai mặt biểu diễn khác nhau, không phải mâu thuẫn hình học. Tính lại từ hai GeoJSON cho thấy:

| Phép đo | VNU (ha) | OSM (ha) |
|---|---:|---:|
| WGS84 geodesic trên ellipsoid | 1.000,183466 | 932,764317 |
| Diện tích phẳng sau chiếu EPSG:32648 | 999,451304 | 932,081490 |

Phép overlay UTM cho `primary_only=72,753107`, `secondary_only=5,383293`, `intersection=926,698197` ha; tổng mỗi polygon lần lượt là **999,451304** và **932,081490** ha, khớp với diện tích phẳng sau chiếu. Chênh lệch hai diện tích geodesic là **67,419149 ha**, còn `primary_only - secondary_only` trên mặt phẳng UTM là **67,369815 ha**; khác nhau **0,049334 ha**. Phép đo geodesic dùng ellipsoid và cạnh geodesic giữa các đỉnh; overlay dùng diện tích phẳng của các đỉnh đã chiếu sang UTM. Khác biệt gồm biến dạng tỷ lệ của phép chiếu và cách biểu diễn cạnh/diện tích; vì vậy không so trực tiếp hai tổng diện tích này như thể chúng cùng hệ đo. Số liệu trong manifest/bảng vẫn giữ nguyên, không ép cho khớp. Kiểm tra lại cho phần giải thích này dùng Shapely 2.2.0 và pyproj 3.8.0 / PROJ 9.8.1.

Khoảng cách đỉnh:

- Đỉnh ranh giới VNU tới polygon OSM: trung bình **45,2 m**, lớn nhất **249,3 m**.
- Đỉnh OSM tới polygon VNU: trung bình **2,6 m**, lớn nhất **74,7 m**.

Phần chênh lệch hình học tập trung chủ yếu ở **dải phía bắc** theo phép chồng lớp; diện tích riêng của dải này chưa được đo/tách bằng script hiện tại. Ngoài ra có các dải nhỏ ven biên. Vì vậy không thể coi OSM way là ranh giới đầy đủ của khu 1000 ha.

## 4. Phân biệt các loại ranh giới

| Mã | Vai trò | Dùng cho |
|---|---|---|
| `study_area_primary` | Ranh giới khu đô thị theo bản đồ hiện trạng VNU, ~1000 ha | Cắt dữ liệu, viewport, thống kê phạm vi |
| `osm_campus_candidate` | Polygon campus do OSM vẽ | Đối chiếu, phát hiện thiếu/sai hình học |
| `planned_2019` | Ranh giới lập quy hoạch QH-02A | Tham chiếu định hướng; không dùng làm cạnh hiện trạng |
| `resettlement_113_7ha` | Khu tái định cư | Không tự động nhập mạng nội khu |
| `buffer` | Dải đệm kết nối ngoài ranh giới | Chưa xác định; phụ thuộc cổng/lối ra vào |

## 5. Quy trình tái lập

**Cập nhật kiểm chứng 15/12/2026 trên branch `fix-phase-1`:** bốn script Phase 1 hiện có trong checkout và đã chạy với raw KML/OSM XML cùng boundary thật. `RG 1000 ha` trong KML nguồn có geometry kiểu `LineString`; phải truyền `--closed-linestring-as-polygon` để diễn giải công khai thành Polygon, không tự chuyển ngầm. OSM way được dựng từ tọa độ trong XML snapshot; mặc định không gọi OSM API. Các raw files có SHA-256 khớp manifest, nhưng `data/raw/` vẫn ngoài Git nên checkout sạch cần tải đúng bytes từ kho lưu trữ đã khóa mới tái lập được. Phiên bản môi trường kiểm chứng: Python 3.13.15, Shapely 2.2.0, pyproj 3.8.0, PROJ 9.8.1.

Lần chạy lại giữ nguyên toàn bộ số đo đã công bố. `roads-inventory.csv` vẫn 899 ways/38 fields và cùng SHA-256; hai polygon đầu vào giữ nguyên geometry. Comparison GeoJSON hiện có thêm feature `intersection` (trước đó chỉ xuất primary/secondary và hai phần difference); bốn geometry cũ không đổi. Không thay boundary chính hoặc selection rule.

| Artifact | SHA-256 trước | SHA-256 sau | So sánh |
|---|---|---|---|
| `roads-inventory.csv` | `066bd9c732b86e739d107be4765fc6d9307e6c98454351dedc95d1c67edf2952` | `066bd9c732b86e739d107be4765fc6d9307e6c98454351dedc95d1c67edf2952` | Bytes/schema/899 IDs không đổi |
| VNU study boundary | `46422ec5cf10f543ce2f303e730b47c325abaa6134e018159110214cc61a1e15` | `7a4a3799608f3a99c259c2b9f0e5ead334d4d4fe82cc0a2e183edce368f4816b` | Geometry giống; thêm khai báo source LineString → Polygon explicit và thời điểm tạo mới |
| OSM way boundary | `a2f8c117eb15c5907eb450afc7ccd1a70e38a357eee1948d04e317846871818e` | `7f1882a1651fcaf896c95270dfec7185895a0470417477ed9118bd50fbbfb7b2` | Geometry giống; thêm source XML SHA-256/node provenance và thời điểm tạo mới |
| Boundary comparison | `9bd45d75bed88371c356d594685c0e570151ff5b6252276cc553bde05156541f` | `489357a2da862eac375586c26554c8e63c3492e1618127e4651143f8703700f9` | Thêm geometry feature `intersection`; metric values không đổi |

```powershell
# 1. Tải KML hiện trạng (đã lưu trong data/raw, ngoài Git)
Invoke-WebRequest -Uri "https://www.google.com/maps/d/kml?mid=1D9Eaubo9sK9_KCTOqSD4n2_5AbZkoV4&forcekml=1" `
  -OutFile data/raw/vnu-green-smart-campus-map.kml

# 2. Tách ranh giới RG 1000 ha
python scripts/kml_placemark_to_geojson.py data/raw/vnu-green-smart-campus-map.kml `
  --folder "Phạm vi khu đô thị, đường xanh, trạm kiểm soát" `
  --placemark "RG 1000 ha" `
  --output data/boundary/hoa-lac-study-area.geojson `
  --name-output "Khu đô thị ĐHQGHN tại Hòa Lạc" `
  --role study_area_primary `
  --source-url "https://education.vnu.edu.vn/tin-tuc/tin-tuc-dai-hoc-quoc-gia-ha-noi/ban-do-khu-do-thi-dhqghn-tai-hoa-lac/" `
  --closed-linestring-as-polygon

# 3. Chuyển OSM XML snapshot có đủ node coordinates thành GeoJSON
python scripts/osm_way_to_geojson.py data/raw/osm-way-923220611-full.xml `
  --way-id 923220611 `
  --output data/boundary/hoa-lac-campus-osm-way-923220611.geojson `
  --role osm_campus_candidate

# 4. So sánh hai polygon
python scripts/compare_boundaries.py `
  --primary data/boundary/hoa-lac-study-area.geojson `
  --secondary data/boundary/hoa-lac-campus-osm-way-923220611.geojson `
  --output data/boundary/hoa-lac-boundary-comparison.geojson `
  --metrics data/manifests/hoa-lac-boundary-comparison.json

# 5. Tạo roads inventory từ raw snapshot (đầu ra mặc định: data/derived/roads-inventory.csv)
python scripts/build_roads_inventory.py
```

Lệnh KML cần tùy chọn explicit vì placemark nguồn là `LineString` đã khép kín; lệnh OSM way chỉ dùng node coordinates có trong XML snapshot. Nếu snapshot thiếu node, script dừng; chỉ `--fetch-missing-nodes` mới cho phép gọi live API và ghi rõ provenance bổ sung (không còn là lần dựng tái lập từ snapshot đơn lẻ).

## 6. Giới hạn

- `RG 1000 ha` nằm trong Google My Maps do người dùng tạo, dù được trang VNU nhúng. Không có metadata chính thức về CRS, ngày số hóa, tỷ lệ hoặc phương pháp.
- Chưa có file GIS chính thức của ĐHQGHN để thay thế. Nếu có, phải chạy lại đối chiếu và cập nhật quyết định boundary.
- PDF QH-02A không có CRS; chưa georeference nên chưa so khớp được từng đoạn ranh giới.
- Diện tích khớp không chứng minh hình học khớp. Cần kiểm tra thêm tại cổng, đường biên và các điểm tiếp giáp khi có dữ liệu tốt hơn.
- Không dùng ranh giới này làm bằng chứng quyền tiếp cận hoặc trạng thái mở/đóng cổng.

## 7. Tệp đầu ra

- `data/boundary/hoa-lac-study-area.geojson` — ranh giới chính.
- `data/boundary/hoa-lac-campus-osm-way-923220611.geojson` — polygon OSM ứng viên.
- `data/boundary/hoa-lac-boundary-comparison.geojson` — lớp chồng lấn.
- `data/manifests/hoa-lac-boundary-comparison.json` — số đo so sánh.
