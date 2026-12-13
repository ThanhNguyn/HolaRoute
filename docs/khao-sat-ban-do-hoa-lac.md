# Khảo sát dữ liệu bản đồ ĐHQGHN Hòa Lạc

> **Trạng thái:** Đã đo và đối chiếu ranh giới sơ bộ; chưa phải kết quả kiểm kê GIS hoàn chỉnh.  
> **Ngày lập:** 11/12/2026 — **cập nhật:** 13/12/2026  
> **Phạm vi đã chọn:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc, khoảng 1.000 ha.  
> **Mục tiêu:** Xác định nguồn dữ liệu, ranh giới nghiên cứu, các lớp đối tượng cần đối chiếu và những phần chưa thể xác minh trước khi xây dựng đồ thị định tuyến của HolaRoute.

## 1. Kết luận sơ bộ

1. Đã tải đầy đủ hình học **`way/923220611` trên OpenStreetMap** (`amenity=university`, version 19, 61 đỉnh duy nhất; 62 vị trí tọa độ gồm điểm đóng vòng). Polygon hợp lệ, diện tích geodesic **932,76 ha**, chu vi **12,67 km**. Đây là polygon campus do OSM vẽ, **không phủ đủ** study area khoảng 1.000 ha.
2. Đã xuất KML của **bản đồ đô thị ĐHQGHN tại Hòa Lạc** (Google My Maps được trang VNU nhúng). Lớp “Phạm vi khu đô thị, đường xanh, trạm kiểm soát” có vòng **“RG 1000 ha”**: 130 đỉnh duy nhất, khép kín, diện tích **1.000,18 ha**, chu vi **13,621 km**. Đây là **ranh giới nghiên cứu tạm thời**; chưa phải dữ liệu GIS chính thức/pháp lý.
3. Đã đọc **bản đồ quy hoạch tổng mặt bằng sử dụng đất QH-02A, tỷ lệ 1/5000, ghi năm 2019**; tổng diện tích quy hoạch **999,92 ha**. Bản vẽ không kèm CRS, là **lớp quy hoạch/định hướng**, không phải hiện trạng và chưa thể chồng lớp trực tiếp.
4. Đã tải OSM XML qua một bbox nhỏ bao quanh study area ngày 13/12/2026 (`data/raw/osm-hoa-lac-osm-api-map.xml`; manifest/SHA-256 tại `data/manifests/osm-hoa-lac-snapshot.json`) và tạo `data/derived/roads-inventory.csv` với **899 highway ways**. CSV giữ raw tags, OSM IDs, node IDs và hình học WGS84; **mọi access_status vẫn là unknown**. Lọc đường theo node nằm trong polygon nên có thể bỏ sót way băng qua ranh giới mà không có node bên trong; chưa xác minh quyền lưu thông hoặc độ phủ đầy đủ.
5. Đã chồng lớp hình học OSM với ranh giới 1000 ha: OSM có diện tích geodesic nhỏ hơn **67,42 ha**. Overlay UTM 48N cho thấy **72,75 ha chỉ thuộc VNU**, **5,38 ha chỉ thuộc OSM** và **926,70 ha giao nhau**; vì vậy chênh lệch diện tích không đồng nghĩa phần thiếu. Chênh lệch tập trung chủ yếu ở **dải phía bắc** theo hình học chồng lớp, nhưng chưa tính riêng diện tích dải này. Khoảng cách lớn nhất từ đỉnh VNU tới polygon OSM là **249,3 m**. Chưa chồng lớp trực tiếp với PDF 2019 vì PDF không có tọa độ địa lý.

**Kết luận:** Dùng vòng **“RG 1000 ha”** từ bản đồ hiện trạng VNU làm ranh giới nghiên cứu chính; giữ **OSM `way/923220611`** làm lớp ứng viên/đối chiếu riêng. Bản quy hoạch 2019 chỉ là lớp định hướng, tuyệt đối không dùng một mình để khẳng định một con đường hay công trình đang tồn tại hoặc đang mở.

## 2. Chốt ranh giới nghiên cứu

Cần phân biệt ba phạm vi thường bị gọi lẫn là “Hòa Lạc”:

| Phạm vi | Diện tích trong tài liệu | Cách HolaRoute sử dụng |
|---|---:|---|
| Khu đất ĐHQGHN trong dự án tổng thể | Khoảng 1.000 ha | Phạm vi nghiên cứu chính |
| Khu tái định cư trong dự án | 113,7 ha | Không gộp vào mạng đường nội khu; chỉ đưa vào nếu cần mô hình hóa kết nối bên ngoài |
| Tổng diện tích dự án đầu tư nêu trong tài liệu tổng quan | 1.113,7 ha | Không dùng toàn bộ làm ranh giới đồ thị campus |

Tài liệu tổng quan dự án của ĐHQGHN nêu quy mô sử dụng đất 1.113,7 ha, gồm 1.000 ha khu vực dự án ĐHQGHN và 113,7 ha khu tái định cư. Trong phần cơ cấu thành phần, 1.000 ha khu ĐHQGHN được tách thành 887,9 ha các dự án thành phần thuộc ĐHQGHN và 112,1 ha các cơ sở nghiên cứu cao cấp.

Bản đồ quy hoạch tổng mặt bằng tỷ lệ 1:5000 có tổng diện tích quy hoạch **999,92 ha**. Vòng “RG 1000 ha” trên bản đồ hiện trạng VNU đo được **1.000,18 ha** (geodesic), khớp với số liệu quy hoạch trong sai số **0,26 ha (0,026%)**. Đây là bằng chứng diện tích, chưa phải bằng chứng hình học từng đoạn; vẫn phải kiểm tra tại cổng và đường biên.

### 2.1. Ranh giới chính và polygon OSM

**Ranh giới chính — “RG 1000 ha” (bản đồ hiện trạng VNU):**

- Nguồn: lớp “Phạm vi khu đô thị, đường xanh, trạm kiểm soát” trong [Green & Smart Campus Map](https://www.google.com/maps/d/viewer?mid=1D9Eaubo9sK9_KCTOqSD4n2_5AbZkoV4).
- Hình học: vòng khép kín 130 đỉnh duy nhất; diện tích geodesic **1.000,18 ha**; chu vi **13,621 km**; CRS EPSG:4326.
- Đầu ra: `data/boundary/hoa-lac-study-area.geojson`.
- Giới hạn: Google My Maps do người dùng tạo, không phải dữ liệu GIS pháp lý; không có metadata chính thức về ngày số hóa/CRS.

**Polygon OSM — `way/923220611`:**

- Đối tượng: [OpenStreetMap way/923220611](https://www.openstreetmap.org/way/923220611), version 19, changeset 192282873, timestamp `2026-11-21T19:48:14Z`.
- Tên: Vietnam National University – Hoa Lac Campus; thẻ chính `amenity=university`.
- Hình học: 61 đỉnh duy nhất, polygon hợp lệ; diện tích geodesic **932,76 ha**; chu vi **12,67 km**; CRS EPSG:4326.
- Đầu ra: `data/boundary/hoa-lac-campus-osm-way-923220611.geojson`.
- Khoảng cách từ các đỉnh VNU tới polygon OSM: trung bình **45,2 m**, lớn nhất **249,3 m**. Đây là khoảng cách từ các đỉnh lấy mẫu tới phần diện tích polygon, không phải khoảng cách biên-đến-biên.

**Kết luận:** OSM không phải ranh giới đầy đủ của khu 1000 ha và không được dùng làm boundary duy nhất. Số đo chi tiết và cách tái lập tại [hồ sơ ranh giới](evidence/boundary-sources.md).

### 2.2. Ranh giới ngoài khuôn viên

Tài liệu tổng quan quy hoạch mô tả khu đất tại huyện Thạch Thất, Hà Nội, với các phía giáp hoặc hướng tới Quốc lộ 21, núi Thằn Lằn, đường Láng – Hòa Lạc kéo dài và khu vực đường băng sân bay Hòa Lạc. Đây là mô tả định hướng theo tài liệu quy hoạch, không phải tọa độ ranh giới GIS đủ để cắt dữ liệu.

Đối với định tuyến, lấy vòng “RG 1000 ha” làm vùng chính và bổ sung một dải đệm bên ngoài để giữ các nút kết nối với đường công cộng. Độ rộng dải đệm sẽ được quyết định sau khi kiểm tra các lối ra/vào; chưa cố định con số ở giai đoạn này. Khu tái định cư 113,7 ha vẫn tách riêng, không tự động nhập mạng nội khu.

## 3. Nguồn quy hoạch và bản đồ vận hành

### 3.1. Lớp quy hoạch/định hướng: bản đồ tổng mặt bằng tỷ lệ 1:5000 (bản vẽ ghi năm 2019)

Nguồn chính thức: [Trang VNU – Bản đồ quy hoạch tổng mặt bằng sử dụng đất](https://vnu.edu.vn/co-so-hoa-lac/gioi-thieu-ve-du-an)

Tệp PDF: [Tải bản đồ quy hoạch tỷ lệ 1:5000](https://cdnportal.vnu.edu.vn/data/0/documents/2025/07/08/upload_2/qh02a-qh-tmb-sdd-dhqghn-1-5000-1a0-vnumedia-july2025.pdf)

Thông tin cần lưu ý:

- Trang VNU mô tả đây là bản đồ quy hoạch tổng mặt bằng sử dụng đất được điều chỉnh cục bộ quy hoạch phân khu xây dựng ĐHQGHN tại Hòa Lạc.
- VNU đăng liên kết PDF vào ngày 08/07/2025; ngày đăng liên kết không phải năm lập bản vẽ.
- Khung tên bản vẽ: **QH-02A**, tỷ lệ **1:5000**, năm **2019**, cơ quan phê duyệt Bộ Xây dựng; tổng diện tích quy hoạch **999,92 ha**.
- PDF có 1 trang, tạo bởi AutoCAD 2022 (ngày tạo 07/07/2025), **không kèm CRS hoặc tọa độ địa lý**. Không thể chồng lớp trực tiếp với OSM nếu chưa georeference.
- **Vai trò trong HolaRoute:** chỉ dùng để tham khảo định hướng phát triển, cấu trúc phân khu và nhận diện những hạng mục quy hoạch. Đường/công trình xuất hiện trên bản này phải mang trạng thái `planned_2019` hoặc `unknown` cho tới khi có nguồn hiện trạng độc lập xác nhận.
- Không dùng riêng bản vẽ năm 2019 để tạo cạnh đồ thị có thể đi qua, để gán lối vào, để xác định quyền tiếp cận hoặc để kết luận công trình đang hoạt động.
- Bản vẽ thể hiện ranh giới lập quy hoạch, mạng đường/quỹ đất giao thông dự kiến, các khu chức năng, hồ/mặt nước, cây xanh, công viên và kết nối dự kiến với các tuyến đường bên ngoài.
- Diện tích 999,92 ha khớp với vòng “RG 1000 ha” của bản đồ hiện trạng VNU trong sai số 0,26 ha; đây là bằng chứng diện tích, không phải xác nhận từng đoạn ranh giới.

#### 3.1.1. Bảng diện tích theo bản vẽ

| Nhóm sử dụng đất | Diện tích (ha) | Tỷ lệ |
|---|---:|---:|
| Đất khu trung tâm | 58,82 | 5,88% |
| Đất các khoa/trường đại học | 386,79 | 38,68% |
| Đất khu ký túc xá sinh viên | 88,80 | 8,88% |
| Đất viện, trung tâm nghiên cứu | 124,01 | 12,40% |
| Đất khu nhà công vụ | 26,70 | 2,67% |
| Đất cây xanh công viên | 139,10 | 13,91% |
| Đất trung tâm thể dục thể thao | 40,60 | 4,06% |
| Đất giao thông | 129,10 | 12,91% |
| Đất mặt hồ | 6,00 | 0,60% |
| **Tổng** | **999,92** | **100,00%** |

Các nhóm đất này là phân loại quy hoạch, không phải số liệu về công trình đã xây dựng hoặc đang hoạt động. Không được đưa toàn bộ các tuyến đường quy hoạch vào đồ thị định tuyến như đường hiện hữu khi chưa xác minh tình trạng thực tế.

### 3.2. Nguồn tham chiếu hiện trạng: bản đồ đô thị trên cổng thông tin VNU

- Trang chính thức: [Bản đồ đô thị ĐHQGHN tại Hòa Lạc](https://vnu.edu.vn/co-so-hoa-lac/hoc-tap-tai-co-so-hoa-lac/ban-do-do-thi-dhqghn-tai-hoa-lac).
- Trang đăng lại có ghi nguồn “Đại học Quốc gia Hà Nội” và ngày 13/08/2026: [Bản đồ Khu đô thị ĐHQGHN tại Hòa Lạc](https://education.vnu.edu.vn/tin-tuc/tin-tuc-dai-hoc-quoc-gia-ha-noi/ban-do-khu-do-thi-dhqghn-tai-hoa-lac/).
- Bản đồ hiển thị/nhúng: [Green & Smart Campus Map – Google My Maps](https://www.google.com/maps/d/viewer?mid=1D9Eaubo9sK9_KCTOqSD4n2_5AbZkoV4).
- Đã xuất KML gốc ngày 13/12/2026: `data/raw/vnu-green-smart-campus-map.kml`, SHA-256 `53038e01…f1d3ae`; manifest `data/manifests/vnu-campus-map-kml.json`.

KML có 7 lớp: ranh giới/đường xanh/trạm kiểm soát (29), bus nội khu/điểm đón/bãi đỗ (25), công trình & khu chức năng (12), quy hoạch sử dụng đất theo QĐ 878 (662), dịch vụ tiện ích (35), thể chất/thể thao (6), vị trí đón tiếp sinh viên (39).

**Thứ tự ưu tiên dữ liệu:** đây là lớp tham chiếu chính cho những gì ĐHQGHN đang giới thiệu để học tập và di chuyển tại Hòa Lạc. Khi có mâu thuẫn, không lấy bản quy hoạch 2019 để ghi đè trạng thái trên bản đồ vận hành mới hơn. Tuy nhiên, các nhãn và tuyến trên bản đồ vẫn cần được kiểm tra ngày cập nhật, tọa độ và khả năng tiếp cận thực tế; bản đồ trực tuyến không tự động bảo đảm mọi thông tin đều còn đúng tại thời điểm sử dụng.

### 3.3. Bản đồ “Green & Smart Campus Map” (lớp tương tác chi tiết)

- Trang đăng tải: [Bản đồ Khu đô thị ĐHQGHN tại Hòa Lạc – Trường Đại học Giáo dục](https://education.vnu.edu.vn/tin-tuc/tin-tuc-dai-hoc-quoc-gia-ha-noi/ban-do-khu-do-thi-dhqghn-tai-hoa-lac/)
- Bản đồ tương tác: [Mở Google My Maps](https://www.google.com/maps/d/viewer?mid=1D9Eaubo9sK9_KCTOqSD4n2_5AbZkoV4)

Bản đồ có các nhóm lớp/đối tượng đọc được từ chú giải:

| Lớp | Ví dụ đối tượng/nhãn |
|---|---|
| Phạm vi khu đô thị, đường xanh, trạm kiểm soát | Các vùng/đường thể hiện phạm vi và tuyến nội khu |
| Tuyến xe buýt nội khu, điểm đón, bãi đỗ xe | Các nhãn “BUS: 71, nội khu”, “BUS: nội khu”; bãi đỗ xe QPAN, Nhà điều hành tạm, Zone 3, Zone 4 và các điểm khác |
| Công trình và khu chức năng | HT1, HT2/HT2A, HT3/HT3A, HT4, Nhà điều hành ĐHQGHN, Trạm an ninh, Trạm Y tế, VNC2 |
| Cổng/khu kiểm soát | Cổng số 3, Cổng số 4, Cổng số 5 |
| Quy hoạch sử dụng đất | Lớp được ghi “Theo QĐ 878” — tách khỏi QH-02A 2019 |

**Đánh giá nguồn:** Đây là bản đồ tham chiếu POI và tổ chức vận hành rất hữu ích, nhưng trang bản đồ tương tác ghi tên người tạo là “bui cuong”. Không coi các lớp do người dùng tạo là văn bản quy hoạch có giá trị pháp lý. KML đã được xuất và lưu ngoài Git; tuy nhiên lớp “Quy hoạch sử dụng đất (Theo QĐ 878)” là lớp riêng, **không đồng nhất** với bản quy hoạch QH-02A năm 2019. Cần đối chiếu các vị trí với tài liệu chính thức và dữ liệu hiện trạng.

#### 3.2.1. Bản đồ đô thị ĐHQGHN tại Hòa Lạc trên cổng thông tin VNU

- **Trang chính thức:** [Bản đồ đô thị ĐHQGHN tại Hòa Lạc](https://vnu.edu.vn/co-so-hoa-lac/hoc-tap-tai-co-so-hoa-lac/ban-do-do-thi-dhqghn-tai-hoa-lac).
- **Ảnh bản đồ được nhúng:** [Mở ảnh bản đồ gốc](https://cdnportal.vnu.edu.vn/data/0/images/2026/08/13/upload_2/hoa-lac-map-2.jpg?dpi=150&quality=100&w=1920).
- **Bản đồ tương tác đi kèm:** [Green & Smart Campus Map – Google My Maps](https://www.google.com/maps/d/viewer?mid=1D9Eaubo9sK9_KCTOqSD4n2_5AbZkoV4).

Bản đồ trên trang VNU là nguồn tham chiếu trực tiếp cho việc học tập và di chuyển tại Hòa Lạc. Bản đồ thể hiện cụm công trình, đường nội khu, các tuyến xe buýt và 12 điểm được đánh số:

| Số | Tên địa điểm trên bản đồ |
|---:|---|
| 01 | Trung tâm Giáo dục Quốc phòng và An ninh |
| 02 | Khu ký túc xá ĐHQGHN |
| 03 | Trung tâm Thư viện và Tri thức số (tạm) |
| 04 | Nhà khách ĐHQGHN |
| 05 | Khu VNC-02 |
| 06 | Công viên Tri thức số |
| 07 | Nhà điều hành (tạm) |
| 08 | Khu giảng đường HT1, 2, 3, 4 |
| 09 | Trung tâm Thư viện và Tri thức số |
| 10 | Nhà điều hành |
| 11 | Trường Đại học Công nghệ |
| 12 | Khu QG-04 |

Chú giải bản đồ có thể hiện hai chiều tuyến xe buýt nội khu và tuyến xe buýt 71. Các đường và biểu tượng trên ảnh là dữ liệu tham chiếu trực quan, không phải dữ liệu GIS có tọa độ. Không được tự suy ra tọa độ chính xác, kết nối giao lộ, chiều dài đường, quyền tiếp cận hoặc lịch chạy chỉ từ ảnh.

Lưu ý: **12 điểm đánh số trên ảnh** và **12 placemark trong lớp “Công trình & Khu chức năng” của KML** là hai danh sách khác nhau, không đồng nhất. Lớp KML gồm: HT2/HT2A, HT1, HT3/HT3A, HT4, Nhà điều hành ĐHQGHN, Trạm an ninh, Cổng số 3, Cổng số 4, Cổng số 5, Trung tâm quản lý đô thị đại học, Trạm Y tế, VNC2. Toạ độ và đối chiếu OSM từng điểm nằm trong [báo cáo đối chiếu](reports/vnu-osm-differences.md).

**Cách sử dụng trong HolaRoute:**

1. Dùng 12 địa điểm làm danh sách POI chuẩn ban đầu để đối chiếu tên và vị trí trên OSM.
2. Số hóa riêng các tuyến xe buýt và điểm dừng sau khi xác định được tọa độ từ bản đồ tương tác hoặc nguồn đáng tin cậy khác.
3. Giữ ảnh gốc, URL, ngày truy cập và thông tin nguồn trong hồ sơ dữ liệu.
4. Đã xuất KML gốc của Google My Maps ngày 13/12/2026; lưu `data/raw/vnu-green-smart-campus-map.kml` và manifest SHA-256. Dùng KML để tách ranh giới, POI, tuyến bus thay vì suy đoán từ ảnh.
5. Không dùng riêng ảnh này để xác định ranh giới toàn khu đô thị khoảng 1.000 ha; ranh giới chính lấy từ lớp “RG 1000 ha” trong KML.

**Đánh giá:** Ưu tiên trang VNU này làm nguồn tham chiếu cho tên địa điểm, cụm công trình và cách tổ chức tuyến xe buýt được giới thiệu. Bản đồ quy hoạch 1:5000 tiếp tục là nguồn tham chiếu cho cấu trúc quy hoạch dài hạn; OSM là nguồn hình học véc-tơ cần kiểm kê và xác minh. KML đã xuất được; giới hạn còn lại là lớp do người dùng tạo, không có CRS/ngày số hóa chính thức.

### 3.4. Thông tin giao thông nội khu

Bài viết của ĐHQGHN ngày 01/06/2026 thông tin về việc vận hành thử nghiệm xe buýt điện nội khu từ 01/06 đến 05/06/2026. Nội dung công bố khi đó nêu hai lộ trình thử nghiệm, kết nối các khu vực trọng điểm như bãi đỗ xe trung tâm tại Cổng 3, Công viên trung tâm, Nhà điều hành, Trung tâm Thông tin – Thư viện, Trường Đại học Công nghệ, ký túc xá và Trung tâm Giáo dục Quốc phòng và An ninh.

Đây là thông tin lịch sử về giai đoạn thử nghiệm, không chứng minh rằng lịch chạy, số tuyến, điểm dừng hoặc tình trạng hoạt động tháng 6/2026 vẫn giữ nguyên vào tháng 12/2026. Bản đồ My Maps có ký hiệu xe buýt nội khu, nhưng cần kiểm tra lại tọa độ và tên điểm dừng.

## 4. Đối chiếu theo lớp dữ liệu

| Lớp cần kiểm tra | Bản đồ VNU (tham chiếu hiện trạng) | OpenStreetMap (hình học véc-tơ) | Quy hoạch 2019 (định hướng) | Kết luận hiện tại |
|---|---|---|---|---|
| Ranh giới khu đô thị | Lớp “RG 1000 ha”: 130 đỉnh duy nhất, 1.000,18 ha, chu vi 13,621 km | `way/923220611`: 61 đỉnh duy nhất (62 tọa độ gồm điểm đóng vòng), 932,76 ha, chu vi 12,67 km; nhỏ hơn VNU 67,42 ha về diện tích geodesic | Ranh giới quy hoạch QH-02A, diện tích ghi 999,92 ha; không có CRS | Dùng “RG 1000 ha” làm `study_area_primary`; OSM chỉ là `osm_campus_candidate` |
| Đường ô tô/nội khu | Ưu tiên đối chiếu các tuyến được vẽ trên bản đồ VNU và thông tin phân luồng mới | Inventory có 899 highway ways, gồm `residential`, `tertiary`, `service`, `cycleway`, `footway`, `construction`, `proposed`…; lọc theo node nằm trong polygon. Chưa matching từng way với VNU | Có mạng đường/quỹ đất giao thông theo quy hoạch | OSM chỉ là ứng viên hình học; chỉ đưa đường đã xác minh hiện hữu và được phép đi vào đồ thị |
| Đường đi bộ | Dùng bản đồ VNU và kiểm tra hiện trạng trực tuyến để nhận diện lối | Inventory có 349 `footway`, 12 `path`; access còn `unknown`. Lọc theo node có thể bỏ sót đường cắt ranh giới không có node bên trong | Có thể thể hiện các kết nối/quỹ đất theo định hướng | Không giả định mọi đường quy hoạch đều có lối đi bộ hiện tại |
| Tòa nhà | Ưu tiên tên và điểm đến được thể hiện trên bản đồ VNU | Chưa đếm `building=*` hoặc kiểm tra tên/cửa vào | Có thể thể hiện các lô/công trình dự kiến | Tách công trình đang sử dụng với công trình chỉ nằm trong quy hoạch |
| Cổng và kiểm soát | Dùng bản đồ và thông báo vận hành mới để xác định cổng | Chưa kiểm tra `barrier=gate`, `entrance=*`, `access=*` | Không dùng làm bằng chứng về trạng thái mở cổng | Trạng thái cổng phải có nguồn hiện trạng |
| Bến/tuyến xe buýt | Nguồn tham chiếu ban đầu cho tuyến và điểm được giới thiệu | Chưa kiểm tra `public_transport=*`, `highway=bus_stop` | Không dùng quy hoạch đất để suy ra tuyến xe | Cần tọa độ, lịch chạy và xác nhận vận hành |
| Bãi đỗ xe | Đối chiếu các điểm bãi đỗ xe được đánh dấu | Chưa kiểm tra `amenity=parking` | Có thể có khu đất giao thông/đỗ xe dự kiến | Xác minh điểm vào và khả năng sử dụng |
| Cây xanh, hồ | Dùng làm mốc thực địa/địa danh nếu có thể nhận diện | Chưa kiểm tra `leisure=park`, `natural=water`, `water=*` | Thể hiện phân khu cây xanh và mặt nước theo quy hoạch | Chỉ dùng lớp quy hoạch như tham chiếu không gian dài hạn |

### 4.1. Các loại sai khác cần phân loại

Không phải mọi sai khác giữa OSM và bản đồ quy hoạch đều là lỗi dữ liệu. Cần phân biệt:

1. **Thiếu trong OSM:** một đoạn đường/tòa nhà/cổng có thật nhưng chưa được vẽ.
2. **Khác thời điểm:** quy hoạch thể hiện công trình dự kiến; hiện trạng chưa xây hoặc chưa mở.
3. **Khác chức năng:** đường kỹ thuật, đường công trường hoặc đường hạn chế không mặc nhiên là đường công cộng.
4. **Khác hình học:** OSM có đường nhưng lệch vị trí, chưa nối đúng giao lộ hoặc thiếu lối vào.
5. **Khác thẻ:** hình học đã có nhưng thiếu `oneway`, `access`, `foot`, `motor_vehicle`, `surface`, `width` hoặc loại đường phù hợp.
6. **Thay đổi vận hành:** cổng hoặc đoạn đường có thể mở/đóng theo thi công, an ninh hoặc lịch hoạt động.

## 5. Những điều chưa được xác minh

Các thông tin dưới đây không được suy diễn từ bản đồ quy hoạch hoặc nhãn điểm đến:

- Số lượng thực tế các đoạn đường OSM, tổng chiều dài và số giao lộ.
- Tỷ lệ chiều dài đường OSM trùng với mạng đường hiện trạng.
- Số lượng và vị trí tòa nhà, lối vào chính xác.
- Trạng thái mở/đóng hiện tại của từng cổng.
- Đường nào cho phép ô tô, xe máy, xe đạp hoặc người đi bộ.
- Tình trạng đường đang thi công hoặc đường chỉ dành cho nhân viên/dịch vụ.
- Lộ trình, giờ chạy và tần suất xe buýt nội khu hiện tại.
- Có hay không bộ dữ liệu GTFS chính thức, công khai và cập nhật.
- Hình học từng đoạn ranh giới có khớp với PDF QH-02A hay không (PDF chưa georeference).
- Tên/vị trí POI VNU khớp với đối tượng OSM nào; khoảng cách và loại đối tượng.

Đã hoàn tất trong lượt cập nhật này: tải OSM API map bbox cho khu vực Hòa Lạc, tạo roads inventory gồm 899 highway ways (SHA-256 ở manifest), kiểm tra polygon ranh giới, đo diện tích OSM/VNU, xuất KML và chồng lớp hai ranh giới. Inventory là ứng viên hình học từ OSM; access và mức xác minh hiện trạng vẫn `unknown`.

## 6. Quy trình hoàn thiện đối chiếu GIS

### Bước 1 — Lấy hình học ranh giới — **đã hoàn tất một phần**

- Đã tải đầy đủ `way/923220611`, xác minh polygon khép kín/hợp lệ và đo diện tích geodesic: 932,76 ha.
- Đã tách ranh giới “RG 1000 ha” từ KML bản đồ hiện trạng VNU: 1.000,18 ha.
- Phát hiện khác biệt hình học giữa OSM và study area VNU: chênh diện tích geodesic 67,42 ha; overlay UTM 48N có 72,75 ha chỉ thuộc VNU và 5,38 ha chỉ thuộc OSM. **Không tự sửa polygon OSM để ép khớp diện tích.**
- Việc còn lại: đối chiếu từng đoạn với PDF QH-02A sau khi georeference có kiểm soát, và xác định buffer/cổng.

### Bước 2 — Lấy dữ liệu OSM hiện hành

Lấy toàn bộ đối tượng trong ranh giới campus và vùng đệm kết nối. Tối thiểu cần các nhóm thẻ:

- Mạng đường: `highway=*`, `oneway=*`, `access=*`, `foot=*`, `motor_vehicle=*`, `surface=*`, `service=*`, `construction=*`.
- Tòa nhà: `building=*`, `name=*`, `entrance=*`.
- Cổng và rào chắn: `barrier=*`, `access=*`.
- POI: `amenity=*`, `office=*`, `shop=*`, `leisure=*), `tourism=*`.
- Giao thông công cộng: `public_transport=*`, `highway=bus_stop`, `route=bus`, `network=*).
- Không gian xanh và mặt nước: `leisure=park`, `landuse=grass`, `natural=water`, `water=*).

Truy vấn mẫu để chạy trên Overpass Turbo sau khi dịch vụ hoạt động:

```overpass
[out:json][timeout:120];
way(923220611)->.boundary;
.boundary map_to_area -> .campus;
(
  way(area.campus)["highway"];
  way(area.campus)["building"];
  nwr(area.campus)["amenity"];
  nwr(area.campus)["public_transport"];
  nwr(area.campus)["leisure"];
  nwr(area.campus)["shop"];
  nwr(area.campus)["office"];
);
out center tags;
```

Truy vấn này là bước thu thập ban đầu; cần kiểm tra cú pháp và phạm vi sau khi lấy được kết quả. Muốn kiểm tra đầy đủ hình học đường, lối đi, ranh giới và quan hệ, cần xuất thêm hình học thay vì chỉ lấy tâm và thẻ.

### Bước 3 — Chuẩn hóa riêng lớp hiện trạng và lớp quy hoạch

- Đã lưu KML bản đồ VNU (`data/raw/`) và manifest; tách lớp ranh giới/POI/tuyến bus. Tiếp tục số hóa/kiểm tra các tuyến và điểm đang được giới thiệu để học tập/di chuyển.
- Lấy hình học véc-tơ từ OSM để kiểm tra vị trí, kết nối và thẻ của đường/POI.
- Lưu PDF quy hoạch 2019 thành một lớp riêng; nếu hiệu chỉnh địa lý trong QGIS thì ghi rõ đây là lớp quy hoạch.
- Không dùng đường/quỹ đất trong bản quy hoạch 2019 để bổ sung vào mạng đường hiện trạng nếu chưa có xác nhận độc lập.
- Mỗi đối tượng cần có trường phân loại thời gian/trạng thái: `existing_verified`, `shown_on_current_map`, `planned_2019`, `under_construction`, `unknown`.
- Chỉ các cạnh `existing_verified` hoặc được nguồn vận hành hiện hành xác nhận và kiểm tra quyền tiếp cận mới được đưa vào đồ thị định tuyến chính thức.

### Bước 4 — Đối chiếu và đo mức độ bao phủ

Các phép đo dự kiến:

- Tỷ lệ chiều dài đường OSM khớp với đường hiện trạng đã xác minh.
- Số đoạn quy hoạch chưa có đường hiện trạng tương ứng.
- Số đoạn OSM nằm ngoài hành lang/quỹ đạo đường được đối chiếu.
- Số giao lộ không kết nối hoặc các thành phần đồ thị bị tách.
- Số tòa nhà/POI có trong bản đồ vận hành nhưng chưa có đối tượng OSM tương ứng.
- Sai lệch vị trí của cổng, lối vào và bến xe buýt.
- Tỷ lệ đối tượng có đủ thẻ cần thiết cho từng hồ sơ phương tiện.

Kết quả phải kèm ngày dữ liệu, hệ tọa độ, quy tắc ghép đối tượng và ngưỡng sai số không gian.

### Bước 5 — Kiểm tra hiện trạng

Các đối tượng ảnh hưởng trực tiếp tới khả năng đi lại cần được xác minh bằng thông báo vận hành gần thời điểm thu thập, ảnh hiện trạng hoặc khảo sát tại chỗ:

- Cổng ra/vào và quy định tiếp cận.
- Đường mới mở, đường đang thi công hoặc bị chặn.
- Lối đi bộ và đường nối giữa các khối giảng đường.
- Lối vào thực tế của tòa nhà, thư viện, ký túc xá và bãi xe.
- Điểm dừng xe buýt và lịch chạy đang áp dụng.

## 7. Những khu vực và đối tượng nên ưu tiên kiểm tra

Các tên sau được ghi nhận trong bản đồ quy hoạch hoặc bản đồ Green & Smart; danh sách này dùng để tạo bộ điểm kiểm thử, không phải xác nhận toàn bộ đang mở cửa:

- Các khối giảng đường HT1, HT2/HT2A, HT3/HT3A, HT4.
- Nhà điều hành ĐHQGHN.
- Trung tâm Thông tin – Thư viện.
- Các khu ký túc xá.
- Trung tâm Giáo dục Quốc phòng và An ninh.
- Trường Đại học Công nghệ và các khu trường thành viên.
- Trạm Y tế.
- Các điểm bãi đỗ xe QPAN, Nhà điều hành tạm, Zone 3, Zone 4.
- Cổng số 3, 4, 5 và các trạm an ninh.
- Các hồ và công viên làm mốc không gian.

## 8. Ảnh hưởng đến thiết kế HolaRoute

Từ kết quả sơ bộ, nên xây dựng bộ dữ liệu theo các lớp độc lập:

1. **Ranh giới nghiên cứu:** đa giác khu ĐHQGHN khoảng 1.000 ha và vùng đệm kết nối.
2. **Mạng đường ô tô/xe máy:** chỉ đưa các đoạn có hiện trạng và quyền tiếp cận được xác minh vào hồ sơ phù hợp.
3. **Mạng đi bộ:** có đường đi bộ, lối nối giữa công trình, cầu/thang và lối vào.
4. **POI và công trình:** tòa nhà, cổng, thư viện, ký túc xá, nhà điều hành, trạm y tế, bãi đỗ xe, khu dịch vụ.
5. **Ràng buộc tiếp cận:** cổng, giờ mở, cấm phương tiện, vùng hạn chế và trạng thái thi công.
6. **Giao thông công cộng:** điểm dừng, tuyến, lịch trình; chỉ triển khai định tuyến theo lịch khi có dữ liệu đủ tin cậy.

Nên lưu riêng dữ liệu OSM gốc, dữ liệu quy hoạch đã số hóa và lớp hiệu chỉnh có xác minh. Không ghi đè dữ liệu nguồn bằng các điều chỉnh thủ công không có lịch sử.

> Quy tắc định tuyến đa phương tiện (ô tô, xe máy, đi bộ, xe buýt F7, tiêu chí tối ưu và xử lý `unknown`) xem tại [Đặc tả định tuyến đa phương tiện](dinh-tuyen-da-phuong-tien.md).

## 9. Nguồn tham khảo

1. ĐHQGHN, [Bản đồ đô thị ĐHQGHN tại Hòa Lạc – trang tham chiếu học tập/di chuyển](https://vnu.edu.vn/co-so-hoa-lac/hoc-tap-tai-co-so-hoa-lac/ban-do-do-thi-dhqghn-tai-hoa-lac), nguồn tham chiếu hiện trạng ưu tiên trong phạm vi khảo sát.
2. ĐHQGHN, [Bản đồ quy hoạch tổng mặt bằng sử dụng đất](https://vnu.edu.vn/co-so-hoa-lac/gioi-thieu-ve-du-an) và [PDF bản đồ tỷ lệ 1:5000](https://cdnportal.vnu.edu.vn/data/0/documents/2025/07/08/upload_2/qh02a-qh-tmb-sdd-dhqghn-1-5000-1a0-vnumedia-july2025.pdf), bản vẽ ghi năm 2019; chỉ dùng làm lớp quy hoạch/định hướng.
3. ĐHQGHN, [Giới thiệu chung về dự án đầu tư xây dựng ĐHQGHN tại Hòa Lạc](https://dip.vnu.edu.vn/du-an-khu-do-thi-dhqghn/gioi-thieu-chung-ve-du-an-dau-tu-xay-dung-dhqghn-tai-hoa-lac.html).
4. Trường Đại học Giáo dục – ĐHQGHN, [Bản đồ Khu đô thị ĐHQGHN tại Hòa Lạc](https://education.vnu.edu.vn/tin-tuc/tin-tuc-dai-hoc-quoc-gia-ha-noi/ban-do-khu-do-thi-dhqghn-tai-hoa-lac/).
5. [Green & Smart Campus Map – ĐHQGHN Hòa Lạc (Google My Maps)](https://www.google.com/maps/d/viewer?mid=1D9Eaubo9sK9_KCTOqSD4n2_5AbZkoV4); KML xuất ngày 13/12/2026, lưu `data/raw/vnu-green-smart-campus-map.kml`.
6. OpenStreetMap, [Vietnam National University – Hoa Lac Campus, way 923220611](https://www.openstreetmap.org/way/923220611); hình học đầy đủ lưu `data/raw/osm-way-923220611-full.xml`.
7. ĐHQGHN, [Vận hành thử nghiệm tuyến xe buýt điện nội khu tại Hòa Lạc từ ngày 01/06/2026](https://vnu.edu.vn/dhqghn-van-hanh-thu-nghiem-tuyen-xe-buyt-dien-noi-khu-tai-hoa-lac-tu-ngay-01-6-2026-post40032.html).
8. Trung tâm Quản lý đô thị đại học, [Sẵn sàng vận hành hệ thống xe buýt điện nội khu](https://cmc.vnu.edu.vn/trung-tam-quan-ly-do-thi-dai-hoc-san-sang-van-hanh-he-thong-xe-buyt-dien-noi-khu-phuc-vu-sinh-vien-tai-hoa-lac.html), đăng ngày 31/05/2026.
9. Trường Đại học Ngoại ngữ – ĐHQGHN, [Hội nghị triển khai chủ trương đưa sinh viên QH.2027 lên học tập tại Hòa Lạc](https://ulis.vnu.edu.vn/hoi-nghi-trien-khai-chu-truong-dua-sinh-vien-qh-2027-len-hoc-tap-tai-hoa-lac/), đăng ngày 08/12/2026.

---

**Thứ tự nguồn đã chốt:** (1) bản đồ đô thị trên cổng VNU và thông tin vận hành mới nhất để mô hình hóa hiện trạng — ranh giới chính là vòng “RG 1000 ha”, 1.000,18 ha; (2) OSM làm nguồn hình học véc-tơ cần kiểm kê và xác minh — `way/923220611` chỉ 932,76 ha, nhỏ hơn VNU 67,42 ha về diện tích geodesic; (3) bản quy hoạch QH-02A ghi năm 2019 (999,92 ha, không CRS) chỉ làm lớp định hướng để so sánh, không dùng làm hiện trạng. Báo cáo này đã đo ranh giới nhưng chưa phải kết quả kiểm kê đường/POI đầy đủ của OpenStreetMap.
