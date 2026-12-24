# Nguồn dữ liệu và quyết định công nghệ HolaRoute

> **Loại tài liệu:** Hồ sơ nghiên cứu và quyết định kỹ thuật (living document)  
 > **Phạm vi sản phẩm:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc; dữ liệu benchmark quy mô thành phố/quốc gia  
> **Ngày rà soát:** 13/12/2026
> **Trạng thái:** Đề xuất có căn cứ; các mục cần xác minh được giữ mở, chưa tự động trở thành dữ kiện hiện trạng.

## 1. Kết luận điều hành

Không nên thay toàn bộ stack chỉ vì có thư viện mới. Nên tách **pipeline GIS**, **lõi thuật toán học thuật**, **API** và **bản đồ web** thành các lớp độc lập:

| Lớp | Đề xuất hiện tại | Vai trò | Điều kiện / ghi chú |
|---|---|---|---|
| Thu thập OSM | Geofabrik Vietnam PBF cho snapshot; Overpass cho truy vấn nhỏ, có kiểm soát | Dữ liệu nguồn | Lưu ngày, URL, checksum, phạm vi và license; không dùng public Overpass như bulk-download service |
| GIS / tiền xử lý | Python ≥3.12; OSMnx 2.2.0; GeoPandas; Shapely; PyProj; Pyogrio | Trích xuất PBF, kiểm tra, chuẩn hóa và phân tích mạng | OSMnx 2.2.0 có `graph_from_pbf`; benchmark Pyrosm 0.23.0 out-of-core như phương án thay thế, chưa mặc định dùng |
| Lưu trữ dữ liệu | GeoParquet cho bảng lớn; GeoPackage cho QA/QGIS; GraphML cho trao đổi/debug; CSR/edge arrays cho runtime | Trao đổi, kiểm tra và chạy thuật toán | Không lấy GraphML làm định dạng runtime cho graph lớn; chưa cần PostGIS ở bản đầu |
| Lõi thuật toán | Nhóm tự cài Dijkstra, A*, bidirectional Dijkstra, ALT, CH, time-dependent Dijkstra, Yen và CSA; Python làm reference/verification, C++20 là native engine được chọn cho N2 | T1–T6 và benchmark | NetworkX/OSRM chỉ làm oracle/đối chứng; không thay implementation cần chứng minh |
| API | FastAPI + Pydantic; graph nạp một lần theo lifespan | API truy vấn và metadata | Không chạy CPU-bound routing dài trong event loop; dùng worker/process hoặc native core khi cần |
| Web | React + TypeScript + MapLibre GL JS | Bản đồ, lớp đường, route overlay, trạng thái dữ liệu | Chọn MapLibre nếu cần vector tiles/đồ thị nhiều lớp; Leaflet vẫn hợp lý nếu prototype nhỏ và đơn giản |
| Tile/data delivery | PMTiles tự host hoặc vector tiles từ nguồn có điều khoản rõ | Hiển thị nền/lớp dữ liệu | Không phụ thuộc tile server công cộng của OSM cho production; phải cấu hình attribution |
| Kiểm thử | pytest; kiểm thử oracle Dijkstra; property-based/randomized tests; benchmark cố định | Đúng đắn và hiệu năng | Đo riêng preprocessing, query, serialization và network latency |

**Phiên bản đã kiểm tra tại 12/12/2026:** OSMnx 2.2.0 được phát hành 18/11/2026 và PyPI công bố yêu cầu Python ≥3.12. Đây là căn cứ để chọn Python 3.12+ cho pipeline hiện tại, nhưng vẫn phải xác nhận môi trường nhóm trước khi pin lockfile. Không chốt patch versions của toàn bộ dependency hoặc benchmark targets khi chưa thử cài đặt/tích hợp trên máy nhóm.

## 2. Phân loại nguồn dữ liệu

### 2.1. Mạng đường và đối tượng địa lý

| Nguồn | Dùng cho | Độ tin cậy / freshness | Hạn chế và hành động |
|---|---|---|---|
| [OpenStreetMap](https://www.openstreetmap.org/) | Hình học đường, lối đi, giao lộ, barrier, POI và raw tags | Dữ liệu cộng đồng, có thể cập nhật thường xuyên nhưng độ đầy đủ không đồng đều | Không coi OSM là ground truth; lưu raw tags, element type/ID, version, timestamp, changeset nếu có |
| [Geofabrik Vietnam extract](https://download.geofabrik.de/asia/vietnam.html) | Snapshot PBF có thể tải và tái lập pipeline | Geofabrik công bố extract khu vực và daily updates | Chụp snapshot theo ngày; không gộp snapshot khác ngày vào cùng lần benchmark |
| [Overpass API](https://wiki.openstreetmap.org/wiki/Overpass_API) | Truy vấn chọn lọc theo polygon/tag để khảo sát khu Hòa Lạc | Phù hợp truy vấn có phạm vi, phụ thuộc tải máy chủ | Ghi endpoint, query, thời điểm; cache kết quả; tuân thủ giới hạn instance; không dùng để tải hàng loạt lặp lại |
| [VNU - Dự án hạ tầng kỹ thuật chung QG-HN02](https://vnu.edu.vn/co-so-hoa-lac/cac-du-an-thanh-phan/2-ha-tang-ky-thuat-chung-qg-hn02) | Đối chiếu tuyến đường, hạ tầng và tiến độ công trình | Nguồn chính thức của VNU; trang mô tả các tuyến có trạng thái hoàn thành/thi công theo nội dung công bố | Nội dung tiến độ có thể không phản ánh trạng thái tại ngày khảo sát; cần xác minh tại hiện trường hoặc nguồn mới hơn |
| [VNU - cập nhật hạ tầng Hòa Lạc năm học 2026-2027](https://vnu.edu.vn/dhqghn-day-nhanh-hoan-thien-ha-tang-giao-thong-co-so-vat-chat-tai-hoa-lac-phuc-vu-gan-20000-sinh-vien-nam-hoc-2026-2027-post39628.html) | Tín hiệu hiện trạng/cập nhật triển khai hạ tầng | Bài chính thức VNU, ghi cuộc họp ngày 01/04/2026 và chương trình xe đạp điện nội khu dùng thử 01–15/04/2026 | Không thay thế GIS geometry hoặc xác minh quyền access ô tô/xe máy/đi bộ theo từng đoạn |
| [Bản đồ quy hoạch VNU Hòa Lạc](https://vnu.edu.vn/ban-do-quy-hoach-tong-mat-bang-su-dung-dat-duoc-dieu-chinh-cuc-bo-quy-hoach-phan-khu-xay-dung-dhqghn-tai-hoa-lac-truoc-day-la-quy-hoach-chi-tiet-xay-dung-ti-le-1-2000-dhqghn-tai-hoa-lac-ban-do-do-trung-tam-quy-hoach-va-thiet-ke-do-thi-thuoc-vien-kien-truc-quoc-gia-bo-xay-dung-lap-post38452.html) | Lớp tham chiếu quy hoạch | Tài liệu quy hoạch được VNU công bố | Không chứng minh đường đã xây dựng, mở cổng hoặc cho phép lưu thông |

**Quy tắc ranh giới (cập nhật 13/12/2026):** ranh giới nghiên cứu tạm thời là vòng **“RG 1000 ha”** trên bản đồ hiện trạng được trang VNU nhúng, đo được **1.000,18 ha** (130 đỉnh duy nhất; 131 tọa độ gồm điểm đóng vòng; EPSG:4326; `data/boundary/hoa-lac-study-area.geojson`). Hình học đến từ Google My Maps do người dùng tạo, **không phải dữ liệu GIS pháp lý hay dữ liệu mở**; không có CRS/ngày số hóa chính thức. `way/923220611` trên OSM có **932,76 ha**, nhỏ hơn VNU **67,42 ha** về diện tích geodesic. Overlay UTM 48N có **72,75 ha chỉ thuộc VNU**, **5,38 ha chỉ thuộc OSM** và **926,70 ha giao nhau**; OSM chỉ là **`osm_campus_candidate`**, không dùng làm boundary duy nhất. Bản quy hoạch QH-02A năm 2019 ghi **999,92 ha** nhưng không có CRS, chỉ là lớp `planned_2019`. Khu tái định cư 113,7 ha tách riêng. Chi tiết và số đo: [docs/evidence/boundary-sources.md](evidence/boundary-sources.md).

**Quy tắc provenance/access:** tách `provenance_status` (nguồn và mức xác minh) khỏi `access_status` (quyền lưu thông). `osm_only` chỉ là ứng viên hình học/raw tags; `vnu_current_map` chỉ hỗ trợ đối chiếu vị trí/hình học. Hai trạng thái này không tự chứng minh quyền lưu thông. Lưu `access_status` theo segment × direction × mode × time/condition với `allowed`, `prohibited`, `conditional`, `unknown`. Chỉ đưa cạnh vào routing profile khi có evidence hiện hành và `access_status=allowed` cho đúng mode/chiều/điều kiện; `conditional` chỉ dùng khi đánh giá được điều kiện. Thiếu hoặc mâu thuẫn evidence thì `unknown` và fail-closed.

**Q4 — phương pháp access/restriction tại Hòa Lạc:** dùng OSM tags/element IDs để lập danh sách ứng viên, không xem OSM là ground truth. Đối chiếu với (1) quy định pháp luật và biển báo; (2) văn bản/xác nhận của đơn vị quản lý VNU; (3) bản đồ hiện trạng VNU để kiểm tra vị trí/hình học; và (4) khảo sát tại cổng/đoạn đường nếu được phép. Bản vẽ quy hoạch hoặc ảnh bản đồ không tự chứng minh quyền lưu thông. Nguồn pháp lý cần tra cứu phiên bản hiệu lực theo ngày kiểm tra tại [CSDL văn bản Chính phủ](https://vanban.chinhphu.vn/); nguồn chung không thay thế nội quy/access nội khu.

Tin VNU ngày **01/04/2026** ([bài về hạ tầng và vận hành tại Hòa Lạc](https://vnu.edu.vn/dhqghn-day-nhanh-hoan-thien-ha-tang-giao-thong-co-so-vat-chat-tai-hoa-lac-phuc-vu-gan-20000-sinh-vien-nam-hoc-2026-2027-post39628.html)) ghi nhận khoảng 500 xe đạp điện được triển khai và đợt dùng thử nội khu 01–15/04/2026. Đây chỉ là bằng chứng về chương trình xe đạp điện trong thời gian nêu trên, không chứng minh xe máy/ô tô được phép, không đại diện quyền đi bộ và không xác nhận mọi đường/cổng. Trang VNU [QG-HN02](https://vnu.edu.vn/co-so-hoa-lac/cac-du-an-thanh-phan/2-ha-tang-ky-thuat-chung-qg-hn02) mô tả hạ tầng/dự án và trạng thái triển khai lịch sử; không dùng làm xác nhận access hiện tại. Tài liệu VNU không nêu license mở rõ ràng: trích dẫn làm nguồn, không sao chép/tái phân phối geometry nếu chưa kiểm tra điều khoản.

Ghi kết luận theo \`segment × direction × mode × time/condition\`, tách \`foot\`, \`motorcycle\`, \`motorcar\`; lưu raw tags, source ID, ảnh/biên bản có ngày (nếu được phép), nguồn quyết định và lý do. Xác nhận với VNU/đơn vị quản lý và biển báo tại chỗ có ưu tiên cao hơn suy luận từ loại đường; quan sát thấy phương tiện đi qua không chứng minh quyền tiếp cận của công chúng. Trường hợp mâu thuẫn hoặc không có nguồn rõ giữ \`unknown\`, không thay đổi raw OSM và không đưa vào routing profile allowed. [OSM access key wiki](https://wiki.openstreetmap.org/wiki/Key:access) là tài liệu cộng đồng để diễn giải tags, không phải căn cứ pháp lý.

### 2.2. Xe buýt và GTFS

GTFS là yêu cầu bắt buộc F7/N4. Đề xuất ưu tiên feed Việt Nam khi license, freshness và service calendar phù hợp; nếu không, dùng feed mở thành phố khác. So sánh rà soát ngày **12/12/2026**:

| Feed | URL/trạng thái URL | Ngày dữ liệu/cập nhật được công bố | License | Đánh giá |
|---|---|---|---|---|
| World Bank — Hanoi GTFS | [Data Catalog](https://datacatalog.worldbank.org/search/dataset/0038236/hanoi-vietnam-general-transit-feed-specification-gtfs) và ba file AM/MD/PM truy cập được; đã tải, có manifest và SHA-256 tại `data/manifests/worldbank-hanoi-gtfs.json` | Catalog ghi Last Updated **12/06/2020**; Canonical Validator phát hiện service window **01/01/2018–31/12/2018** | **CC BY 4.0** được ghi trong catalog | Đã chạy Canonical GTFS Schedule Validator 9.0.1 cho cả ba archive; mỗi archive chạy xong, không có ERROR/FATAL nhưng có warnings. Xem `data/reports/gtfs-validator/{am,md,pm}/`; dữ liệu lịch sử, không trình bày như lịch đang vận hành. |
| TUMI Datahub — Hanoi | [Trang dataset](https://hub.tumidata.org/dataset/gtfs-hanoi); lần fetch trực tiếp trước đó lỗi transport, URL chưa xác minh hoạt động | Tài liệu nguồn hiện có ghi cập nhật **04/06/2024**; chưa xác nhận lại ở trang gốc | License chưa rõ; chưa đủ căn cứ tái sử dụng | Chưa chọn; cần truy cập trang/file và license trực tiếp. |
| MBTA | [Trang GTFS chính thức](https://www.mbta.com/developers/gtfs) công bố ZIP public và feed cập nhật nhiều lần/tháng | Lịch hiện hành theo trang publisher; chưa tải/validate ZIP trong lượt audit | MassDOT Developers License Agreement cấp quyền giới hạn, không độc quyền, có thể thu hồi; không xác minh được open license tương đương CC BY | Candidate để người phụ trách xem xét điều khoản; chưa thay World Bank/không đưa vào manifest. |
| TransLink | [Trang GTFS Static chính thức](https://www.translink.ca/about-us/doing-business-with-translink/app-developer-resources/gtfs/gtfs-data) nói publish hàng tuần; ngày publish khác ngày effective | Tần suất hàng tuần, chưa tải/validate feed | Terms yêu cầu cung cấp thông tin người dùng và có thể áp điều kiện; quyền giới hạn/có thể thu hồi | Chưa chọn do điều khoản cần xem xét/chấp thuận, không mặc định là open license. |
| TTC Toronto | [Danh mục Open Data](https://open.toronto.ca/dataset/ttc-routes-and-schedules/) | Trang dataset hiển thị **Retired** | Toronto Open Government Licence tồn tại ở cấp city, nhưng trang dataset retired không chứng minh feed hiện hành | Không dùng làm feed thay thế hiện hành. |
| Sở Xây dựng Hà Nội — dữ liệu mở | [Liên kết danh mục](https://soxaydung.hanoi.gov.vn/vi-vn/tin/du-lieu-mo/681729-712696-314575) trả **404** khi kiểm tra trước đó | Chưa xác minh | Chưa xác minh | Không coi mô tả tuyến/biểu đồ xe là GTFS; chỉ xét lại khi lấy được file, metadata và license. |

**Kết quả tải/validator (13/12/2026):** đã tải đủ ba gói AM/MD/PM; manifest/checksum ở `data/manifests/worldbank-hanoi-gtfs.json`, report JSON/HTML ở `data/reports/gtfs-validator/{am,md,pm}/`. MobilityData Canonical GTFS Schedule Validator **9.0.1** chạy thành công cho cả ba gói, không có ERROR/FATAL nhưng phát ra warnings. Từng gói có `agency/routes/trips/stop_times/stops/calendar`, thiếu `calendar_dates.txt` và `shapes.txt`; service window được validator nhận diện là **2018**, dù catalog ghi file cập nhật 2020. Do lịch đã cũ, đây chỉ là snapshot benchmark lịch sử; không tuyên bố lịch hiện hành hoặc N4/F7 đã sẵn sàng cho vận hành. Nếu cần service hiện tại hoặc feed không đạt mục đích sản phẩm, tìm feed công khai khác có license rõ và chạy validator; không hạ F7/N4 và không giả định GTFS bao phủ Hòa Lạc.

**Gate chọn feed (không phải gate loại bỏ F7):** tải đúng snapshot và lưu retrieved date/data date/license/URL/checksum; chạy Canonical GTFS Schedule Validator; kiểm tra \`agency.txt\`, \`routes.txt\`, \`trips.txt\`, \`stop_times.txt\`, \`stops.txt\`, \`calendar.txt\`/\`calendar_dates.txt\`, timezone, service dates và tọa độ. Lưu validator report. Nếu feed thiếu service, không hợp lệ hoặc license không rõ, chưa dùng làm bằng chứng N4/F7; tìm feed khác và ghi Blocked nếu chưa có.

### 2.3. Benchmark đồ thị

| Dataset | Quy mô / đặc điểm đã xác minh | Khuyến nghị |
|---|---|---|
| [DIMACS 9th - trang tải gốc](https://www.diag.uniroma1.it/~challenge9/download.shtml) *(HTTP 404 — Blocked; xem [bản lưu Wayback](https://web.archive.org/web/20120213151113/http://www.diag.uniroma1.it/challenge9/download.shtml))* | Trang tải của challenge 2005-2006; nêu 12 road networks, bản distance, travel-time và coordinates. FLA: 1,070,376 nodes, 2,712,798 arcs. Trang liệt kê ba file FLA riêng | **Benchmark weighted ưu tiên** (hiện `Blocked` do máy chủ gốc trả HTTP 404 — xem `data/manifests/dimacs-usa-road-d-fla.json`). Đây là dữ liệu lịch sử, không đại diện giao thông hiện tại; trang cảnh báo có gaps trên highway/bridge |
| [KONECT - dimacs9-FLA](https://www.konect.cc/networks/dimacs9-FLA/) | Mirror hiện hành, TSV 10,738,670 bytes; 1,070,376 nodes, 2,687,902 edges; directed nhưng **unweighted**, không multiple edges; trường timestamp của KONECT là 1991 | Dự phòng cho topology/unweighted shortest path. **Không thay thế DIMACS weighted**; không diễn giải timestamp 1991 thành ngày tải/cập nhật mirror |
| [SNAP roadNet-CA](https://snap.stanford.edu/data/roadNet-CA.html) | California road graph: 1,965,206 nodes, 2,766,607 edges, undirected; dataset không cung cấp trọng số route trong phần mô tả | Benchmark topology/unweighted bổ sung; không thay trực tiếp cho weighted directed road routing |
| [SNAP roadNet-PA](https://snap.stanford.edu/data/roadNet-PA.html) / [roadNet-TX](https://snap.stanford.edu/data/) | PA: 1,088,092 nodes, 1,541,898 edges; TX: 1,379,917 nodes, 1,921,660 edges; undirected | Dùng thêm cho scaling/topology tests nếu cần; không dùng thay weighted directed DIMACS |
| OSM Hà Nội hoặc TP.HCM | Geofabrik [Vietnam PBF](https://download.geofabrik.de/asia/vietnam.html) cung cấp extract cấp quốc gia, cập nhật hằng ngày. **Đã cắt Hà Nội city-wide (16/12/2026)** từ `data/raw/vietnam-261214.osm.pbf` theo boundary relation `1903516` (`name=Thành phố Hà Nội`, `admin_level=4`, `ISO3166-2=VN-HN`): output `data/processed/osm/hanoi-citywide.osm.pbf`; 2.533.617 nodes, 496.593 ways, 5.023 relations; SHA-256 `8f264e408b2c541e43f120489a0fbecbc046c1f81af3684a9996f9f78b00e3e85`. Manifest và giới hạn ở `data/manifests/osm-hanoi-citywide.json` | Chọn Hà Nội cho F1/N2. Geofabrik chỉ có PBF Việt Nam nên không gọi raw Vietnam PBF là dataset Hà Nội; boundary GeoJSON và manifest phải đi kèm output đã cắt |

**Kết luận lựa chọn:** ưu tiên benchmark weighted bằng DIMACS gốc. **Trạng thái kiểm tra 13/12/2026:** trang tải chính thức `https://www.diag.uniroma1.it/~challenge9/download.shtml` trả HTTP 404; cả ba URL file FLA được ghi trong hồ sơ (`USA-road-d.FLA.gr.gz`, `USA-road-t.FLA.gr.gz`, `USA-road-d.FLA.co.gz`) cũng trả HTTP 404. Không tải mirror thay thế vì KONECT FLA là unweighted, không tương đương DIMACS weighted. Manifest trạng thái Blocked: `data/manifests/dimacs-usa-road-d-fla.json`; chưa có binary hoặc SHA-256, không suy đoán license/data timestamp từ trang không truy cập được.

Khi tìm được nguồn weighted được phép truy cập, tải đủ distance, travel-time và coordinates; lưu SHA-256; kiểm tra header `p sp`, số dòng arc, node ID range, trọng số không âm, duplicate arcs và độ phủ tọa độ. Bảng DIMACS công bố 2,712,798 arcs còn KONECT ghi 2,687,902 edges; không tự đồng nhất hai con số.

### 2.4. Quy trình tái lập OSM Hà Nội city-wide

**Cập nhật 16/12/2026:** dùng `osmium-tool 1.19.1` (libosmium 2.23.1, cài từ `conda-forge` vào `data/raw/tools/osmium/env/`). Chuỗi lệnh dưới đây là cách tái lập trực tiếp; `scripts/fetch_osm.py` tự tìm relation duy nhất theo tags, xuất boundary GeoJSON, cắt PBF offline, validate và cập nhật manifest. Script chỉ dùng raw snapshot local đã khóa SHA-256, không tải `latest` thay thế ngoài ý muốn. **Phân vai:** Osmium là lớp tiền xử lý/cắt PBF; OSMnx 2.2.0 là lớp đọc PBF đã cắt để dựng graph ở Phase 2, không phải công cụ clip PBF (xem mục 4.1).

```powershell
# 1. Tìm boundary hành chính Hà Nội trong PBF (kiểm tra tags/relation ID trước khi dùng)
osmium tags-filter data/raw/vietnam-261214.osm.pbf r/boundary=administrative,admin_level=4 -o "$env:TEMP/vn-admin4.pbf" -O
osmium cat "$env:TEMP/vn-admin4.pbf" -f osm -o "$env:TEMP/vn-admin4.osm" -O
# Đối chiếu: relation 1903516 — name=Thành phố Hà Nội, name:en=Hà Nội,
# boundary=administrative, admin_level=4, ISO3166-2=VN-HN, wikidata=Q1858.

# 2. Chuyển riêng boundary relation từ PBF sang GeoJSON MultiPolygon hợp lệ
osmium getid -r -t data/raw/vietnam-261214.osm.pbf r1903516 -o "$env:TEMP/hanoi-rel.pbf" -O
osmium export "$env:TEMP/hanoi-rel.pbf" --geometry-types=polygon -f geojson -o data/boundary/hanoi-citywide-boundary.geojson -O

# 3. Cắt toàn bộ dữ liệu OSM theo polygon (mặc định complete_ways, không lọc highway=*)
osmium extract --polygon data/boundary/hanoi-citywide-boundary.geojson data/raw/vietnam-261214.osm.pbf -o data/processed/osm/hanoi-citywide.osm.pbf -O --fsync

# 4. Kiểm tra output
osmium fileinfo -e data/processed/osm/hanoi-citywide.osm.pbf
osmium check-refs data/processed/osm/hanoi-citywide.osm.pbf
```

Bản tương đương cho **macOS / Linux** (`brew install osmium-tool` hoặc `sudo apt-get install osmium-tool`):

```bash
TMP_DIR="${TMPDIR:-/tmp}"
osmium tags-filter data/raw/vietnam-261214.osm.pbf r/boundary=administrative,admin_level=4 -o "$TMP_DIR/vn-admin4.pbf" -O
osmium cat "$TMP_DIR/vn-admin4.pbf" -f osm -o "$TMP_DIR/vn-admin4.osm" -O

osmium getid -r -t data/raw/vietnam-261214.osm.pbf r1903516 -o "$TMP_DIR/hanoi-rel.pbf" -O
osmium export "$TMP_DIR/hanoi-rel.pbf" --geometry-types=polygon -f geojson -o data/boundary/hanoi-citywide-boundary.geojson -O

osmium extract --polygon data/boundary/hanoi-citywide-boundary.geojson data/raw/vietnam-261214.osm.pbf -o data/processed/osm/hanoi-citywide.osm.pbf -O --fsync
osmium fileinfo -e data/processed/osm/hanoi-citywide.osm.pbf
osmium check-refs data/processed/osm/hanoi-citywide.osm.pbf
```

- Input: `data/raw/vietnam-261214.osm.pbf` (PBF Việt Nam 335.709.472 bytes, replication timestamp `2026-12-14T21:21:21Z`; tên `vietnam-latest.osm.pbf` không có trong `data/raw/`), SHA-256 `b61c94ba2913d718c45e41ca277e36def350d280f29ce0337912601b9e8a33ae`.
- Boundary GeoJSON: `data/boundary/hanoi-citywide-boundary.geojson`, MultiPolygon hợp lệ (1 polygon, 0 lỗ, 5.537 đỉnh), SHA-256 `2e48e2ae6b2eae99c450033d8284f3949ed958a546f09a76f785727ca9b877b1`.
- Output: `data/processed/osm/hanoi-citywide.osm.pbf` (23.358.093 bytes, SHA-256 `8f264e408b2c541e43f120489a0fbecbc046c1f81af3684a9996f9f78b00e3e85`), 2.533.617 nodes / 496.593 ways / 5.023 relations; `osmium check-refs` báo `Nodes in ways missing: 0`.
- Giới hạn: chiến lược `complete_ways` giữ các node/way ngoài polygon để way reference-complete và không hoàn tất member của relation; chưa có buffer. Chi tiết ở `data/manifests/osm-hanoi-citywide.json`.
- **Import graph Hà Nội:** môi trường đã kiểm tra được tạo bằng `micromamba create -p data/raw/tools/osmnx/env -c conda-forge python=3.13 osmnx=2.2.0 pyosmium`; chạy `micromamba run -p data/raw/tools/osmnx/env python scripts/import_gis.py`. Dùng `network_type="all"`, `simplify=False`, `retain_all=True`; output `data/processed/osm/hanoi-citywide.graphml`: 1.065.435 nodes, 2.256.523 directed edges, 207.831 OSM ways; 828.454.695 bytes, SHA-256 `a08a2daf233358db0dbf1c18d017505fbf8cc2fc8c94f30a47902325d57e82d2` (hai lần chạy cho cùng hash). GraphML là intermediate (bị Git ignore), chưa phải compact CSR; preset OSMnx lọc ứng viên đường, không thay evaluator access của HolaRoute. Import giữ subset tags, không giữ version/timestamp/changeset từng object; raw PBF vẫn là nguồn chuẩn.

## 3. Chính sách tải, giấy phép và provenance

1. **OSM attribution:** ghi “© OpenStreetMap contributors” và liên kết copyright/ODbL tại nơi hiển thị bản đồ và trong tài liệu.
2. **ODbL:** kiểm tra nghĩa vụ khi phân phối database/derived database; không mặc định mọi dữ liệu kết hợp đều có cùng cách cấp phép. Lưu license của từng nguồn riêng.
3. **Public tile server:** tile raster chuẩn `tile.openstreetmap.org` cho phép bản đồ tương tác ở mức sử dụng hợp lý nhưng là dịch vụ best-effort, **không có SLA**. Phải dùng URL HTTPS đúng, attribution hiển thị, User-Agent/Referer phù hợp và cache theo policy; tuyệt đối không bulk-prefetch/scrape hoặc tạo chức năng offline từ tile server này. Nếu cần SLA, tải trước hoặc offline, dùng provider có điều khoản cho phép hoặc tự host.
4. **Overpass/Nominatim:** dùng đúng mục đích, giới hạn tốc độ, nhận diện ứng dụng, cache và không biến public endpoint thành dịch vụ backend tải liên tục.
5. **Mỗi snapshot phải có manifest:** `source_id`, `source_url`, `retrieved_at_utc`, `data_timestamp`, `bbox_or_boundary_id`, `query_or_extract`, `license`, `attribution`, `sha256`, `tool_versions`, `transform_steps`, `known_gaps`.
6. **Tách raw và derived:** raw OSM không bị ghi đè; mọi chỉnh sửa thủ công nằm ở overlay riêng, có người sửa, lý do, nguồn chứng minh và ngày xác minh.
7. **Không commit dữ liệu thô lớn:** lưu manifest, script tải/tiền xử lý và checksum trong Git; artifacts lớn để object storage hoặc release phù hợp.

Nguồn chính sách: [OSM Copyright](https://www.openstreetmap.org/copyright), [OSMF Tile Usage Policy](https://operations.osmfoundation.org/policies/tiles/), [OSMF Nominatim Usage Policy](https://operations.osmfoundation.org/policies/nominatim/), [OSMF API Usage Policy](https://operations.osmfoundation.org/policies/api/), [Geofabrik Downloads](https://www.geofabrik.de/en/data/download.html).

## 4. Đánh giá tech stack

### 4.1. GIS và graph ingestion

**Chọn OSMnx 2.2.0 làm lựa chọn mặc định ban đầu** cho pipeline và phân tích graph. Phiên bản này hỗ trợ đọc PBF trực tiếp bằng `graph_from_pbf`, bên cạnh `graph_from_polygon`, `features_from_polygon`, `graph_from_xml`, `project_graph`, `save_graphml`/`load_graphml` và `save_graph_geopackage`. Cần chú ý:

- `graph_from_pbf` phù hợp với snapshot PBF đã khóa; `graph_from_polygon` nhận polygon EPSG:4326 và truy vấn Overpass với network presets/custom filter. Không cần gọi public Overpass lại nếu PBF đã có.
- **Ranh giới công cụ (kiểm tra 16/12/2026):** `graph_from_pbf(filepath, *, network_type="all", simplify=True, retain_all=False)` chỉ đọc PBF để dựng graph, không nhận polygon và không xuất PBF. PBF đã tiền lọc bằng công cụ OSM bên ngoài (như `osmium extract`) có thể đọc với `network_type=None` để giữ mọi way, nhưng chỉ làm vậy khi PBF đã lọc đúng ứng viên đường; nếu không, các way không phải đường cũng có thể thành cạnh. Với PBF city-wide còn đầy đủ mọi object, dùng một network preset hoặc custom prefilter đã quyết định để dựng street graph. `graph_from_polygon`/`features_from_polygon` dùng Overpass, không thay thế bước clip PBF. Do đó Osmium cắt PBF Hà Nội rồi OSMnx dựng graph là đúng phân vai.
- `graph_from_pbf` cần optional Python binding `osmium` (cài kèm extra PBF). Import chỉ giữ node/way cần cho graph và các tags được cấu hình; OSM PBF gốc vẫn là nguồn chuẩn để giữ relations và metadata object.
- Preset/network filtering không thay thế access evaluator của HolaRoute. PBF filtering có giới hạn khi diễn giải access/Overpass QL và điều kiện phức tạp; lưu raw tags rồi áp dụng chính sách `foot`/`motorcycle`/`motorcar` riêng, fail-closed khi unknown.
- `retain_all` cần cân nhắc: giữ các thành phần rời rạc để audit coverage, không chỉ giữ largest component quá sớm.
- `add_edge_lengths` tính khoảng cách great-circle giữa node trên graph chưa project và chưa simplify; không chạy lại tùy tiện sau simplify rồi gọi đó là chiều dài theo geometry cong.
- Giữ `MultiDiGraph`, edge key và hướng; không ép thành graph đơn vô hướng làm mất parallel edges/oneway.
- Cấu hình `useful_tags_way`/node để giữ access, oneway, surface, highway, barrier và các tags cần thiết.
- Custom filter của Overpass/PBF là bước lấy ứng viên, không phải quy tắc pháp lý hoàn chỉnh cho xe máy/đi bộ. Xây access evaluator riêng cho foot, motorcycle và motorcar, có test theo thứ tự ưu tiên tags và trạng thái unknown.
- **Pyrosm 0.23.0** là ứng viên benchmark thay thế/đối chiếu cho PBF lớn: changelog có out-of-core reader và graph export tối ưu bộ nhớ. Tuy nhiên PyPI vẫn đánh dấu project ở mức Alpha; không thay OSMnx mặc định trước khi đo trên cùng PBF, profile và hardware.

Tài liệu: [OSMnx 2.2.0 stable reference](https://osmnx.readthedocs.io/en/stable/user-reference.html), [OSMnx 2.2.0 on PyPI](https://pypi.org/project/osmnx/2.2.0/), [Pyrosm changelog](https://pyrosm.readthedocs.io/en/stable/changelog.html), [Pyrosm on PyPI](https://pypi.org/project/pyrosm/).

### 4.2. Thuật toán và runtime

**Kiến trúc hai tầng được khuyến nghị:**

- Tầng kiểm chứng: tự cài toàn bộ T1–T6 bằng Python trên adjacency representation của dự án: Dijkstra, A*, bidirectional Dijkstra, ALT, CH, time-dependent Dijkstra, Yen và CSA. Dùng NetworkX/time-expanded Dijkstra làm oracle độc lập; không gọi hàm thư viện là implementation của nhóm.
- Tầng hiệu năng: Q6 chốt C++20 cho native engine N2, gồm Dijkstra một chiều làm baseline, ALT và CH. Python giữ vai trò pipeline, API và reference/verification. Không chuyển toàn bộ T1–T6 sang C++20 chỉ vì Q6; giữ graph schema và test vectors dùng chung.
- Runtime graph lớn nên cân nhắc compact adjacency/CSR hoặc edge arrays; NetworkX MultiDiGraph tiện phân tích nhưng tốn bộ nhớ đối với graph lớn.
- T3–T6 là yêu cầu bắt buộc, không phải các tối ưu tùy chọn: cài sau khi graph/access/weights ổn định nhưng phải hoàn thành trong baseline bài tập lớn. Đo preprocessing, memory, query latency, settled nodes, route cost và artifact size riêng.
- Native engine phục vụ N2 dùng C++20 + CMake; có thể dùng pybind11 nếu Python cần gọi engine, nhưng benchmark chạy qua native harness để loại overhead HTTP/API khỏi query latency. Rust không thuộc baseline đã chọn.

**Không dùng OSRM/Valhalla/GraphHopper làm lõi thay thế cho phần thuật toán cần chứng minh.** Có thể dùng làm đối chứng ngoài:

- [OSRM profiles](https://project-osrm.org/docs/v26.5.0/profiles) có profile Lua và quy trình preprocess theo profile; docs out-of-box tập trung car/bicycle/foot, profile xe máy cần tự thiết kế/kiểm chứng.
- [GraphHopper routing profiles](https://docs.graphhopper.com/guides/map-data-and-routing-profiles) mô tả profile `scooter` và custom models, nhưng khả năng dùng phụ thuộc gói/điều kiện sản phẩm; không coi motorcycle profile là mặc định miễn phí.
- [Valhalla](https://github.com/valhalla/valhalla) là lựa chọn đối chứng đáng xem cho costing đa phương tiện, nhưng cần kiểm tra chính xác costing, tag coverage và cách cấu hình cho motorbike trước khi chọn.

### 4.3. API

**FastAPI** phù hợp làm API layer, không phải nơi đặt thuật toán CPU-bound nặng trực tiếp trong async event loop.

- Pydantic model cho request/response và enum `mode`/`objective`.
- Dùng lifespan để nạp graph, spatial index và cấu hình một lần khi service khởi động; giải phóng khi shutdown.
- Tách routing service khỏi HTTP adapter để test thuật toán không cần chạy server.
- Endpoint trả cả `dataset_version`, `profile_version`, `algorithm`, `objective`, `distance_m`, `duration_s`, `estimated`, `warnings` và `provenance`.
- Khi có native engine hoặc CPU-heavy work, chạy trong worker/process phù hợp; đo cả cold start và warm query.
- Không dùng nhiều worker để nhân bản graph lớn nếu RAM chưa được đo.

Tài liệu: [FastAPI](https://fastapi.tiangolo.com/).

### 4.4. Bản đồ web

**Đề xuất MapLibre GL JS + React + TypeScript** nếu mục tiêu là bản đồ hiện đại, nhiều lớp dữ liệu và vector tiles:

- MapLibre GL JS là renderer WebGL cho vector tiles và GeoJSON.
- Route line, candidate roads, verified/unverified layers và algorithm exploration nên là các source/layer riêng.
- Với GeoJSON lớn, giảm dữ liệu, chia chunk hoặc chuyển sang vector tiles; không đẩy toàn bộ graph adjacency lên browser.
- [PMTiles](https://docs.protomaps.com/pmtiles/maplibre/) cho phép đọc archive vector tiles trực tiếp qua HTTP range requests; hữu ích khi muốn đóng gói một khu vực demo và tự host.
- Cần demo/screenshot trước khi chốt UI; nếu khu Hòa Lạc nhỏ và lớp dữ liệu ít, Leaflet vẫn có lợi thế đơn giản và nhẹ hơn.

**Không mặc định dùng tile.openstreetmap.org trong production.** Chọn basemap provider theo điều khoản, quota, attribution, CORS, update cadence và khả năng tự host. Tách basemap khỏi dữ liệu đường dùng để tính route.

Tài liệu: [MapLibre GL JS](https://maplibre.org/maplibre-gl-js/docs/), [PMTiles for MapLibre](https://docs.protomaps.com/pmtiles/maplibre/), [OpenFreeMap](https://openfreemap.org/).

### 4.5. Định dạng dữ liệu và database

- **GeoParquet:** ưu tiên cho bảng nodes/edges/features lớn và pipeline phân tích columnar; kèm schema version, CRS metadata và manifest.
- **GeoPackage:** dùng cho QA/trao đổi với QGIS và các lớp vector cần inspect thủ công.
- **GraphML:** dùng làm interchange/debug artifact nhỏ hoặc trung bình; không lấy XML GraphML làm định dạng runtime cho graph cỡ triệu cạnh.
- **CSR/compact edge arrays:** định dạng runtime ứng viên cho thuật toán hiệu năng; phải giữ ánh xạ tới OSM IDs, way IDs, edge keys và metadata để truy xuất route.
- **PostGIS:** chưa cần cho bản đầu nếu chỉ có một snapshot tĩnh và một người dùng. Chỉ thêm khi có nhiều người chỉnh sửa, truy vấn không gian đồng thời, nhiều dataset/boundary hoặc API spatial query; khi đó cần migration, index, backup và test.

## 5. Quyết định đề xuất theo mức ưu tiên

| Mã | Quyết định | Trạng thái |
|---|---|---|
| TS-01 | Python ≥3.12; OSMnx 2.2.0 là lựa chọn đã kiểm tra tại 12/12/2026 | Đề xuất; phải xác nhận môi trường nhóm và pin lockfile |
| TS-02 | OSMnx 2.2.0 làm pipeline mặc định; benchmark Pyrosm 0.23.0 out-of-core như phương án thay thế | Đề xuất; Pyrosm chưa là default |
| TS-03 | GeoParquet cho bảng lớn; GeoPackage cho QA; GraphML cho interchange; CSR/edge arrays cho runtime | Đề xuất; chưa thêm PostGIS |
| TS-04 | Tự cài toàn bộ T1–T6; NetworkX/time-expanded Dijkstra chỉ làm oracle/đối chiếu độc lập | Đề xuất |
| TS-05 | C++20 cho native engine N2; Python cho pipeline/API/reference; Rust không thuộc baseline hiện tại | Đã chốt kiến trúc ở Phase 0; triển khai ở Phase 4, benchmark ở Phase 8 |
| TS-06 | FastAPI + Pydantic cho API | Đề xuất |
| TS-07 | React + TypeScript + MapLibre GL JS; Leaflet là phương án prototype tối giản | Đề xuất, cần demo UI |
| TS-08 | PMTiles/vector tiles khi GeoJSON/renderer bắt đầu quá tải | Có điều kiện |
| TS-09 | F7/N4 walk–bus routing bằng GTFS công khai là bắt buộc; ưu tiên feed Việt Nam, nếu không có feed phù hợp thì chọn thành phố khác theo đề | Chưa chốt feed; phải khảo sát ở Phase 1 |
| TS-10 | OSRM/Valhalla/GraphHopper chỉ làm baseline đối chiếu ngoài | Đề xuất |

## 6. Quy trình đánh giá nguồn và cập nhật định kỳ

Mỗi lần cập nhật dữ liệu/công nghệ cần ghi:

1. Ngày kiểm tra và ngày xuất bản/cập nhật của nguồn.
2. Chủ thể xuất bản: cơ quan chính thức, maintainer, tổ chức dữ liệu hay cộng đồng.
3. Bằng chứng trực tiếp: tài liệu, API schema, release note, file dataset, changelog.
4. Trạng thái: `verified`, `partially_verified`, `stale`, `needs_field_check`, `not_found`.
5. Tác động đến quyết định hiện tại và migration cost.
6. Người duyệt và commit/PR cập nhật.

Không dùng bài tổng hợp SEO làm căn cứ duy nhất cho version/API/benchmark; luôn xác minh kết luận kỹ thuật bằng docs/release notes của maintainer và kiểm thử thực tế.

## 7. Giới hạn lần rà soát

- **Cập nhật 13/12/2026:** đã lưu OSM API map bbox cho Hòa Lạc và tạo `data/derived/roads-inventory.csv` (899 highway ways); raw-file và CSV SHA-256 ở `data/manifests/osm-hoa-lac-snapshot.json`. Bbox trùng envelope boundary, không có buffer; timestamp từng OSM object trải từ 2012 đến 11/12/2026, API không cung cấp timestamp snapshot nguyên tử. Theo mô tả OSM API v0.6 map, way cắt bbox mà không có node bên trong có thể không được trả và relation members không đầy đủ đệ quy; audit payload thấy 7.281 member refs vắng trong response. Snapshot này chưa bảo đảm phạm vi kết nối/relation; inventory chỉ là ứng viên hình học, access vẫn unknown.
- **Kiểm chứng tái lập GIS Phase 1 (15/12/2026):** `scripts/build_roads_inventory.py`, `kml_placemark_to_geojson.py`, `osm_way_to_geojson.py` và `compare_boundaries.py` chạy lại trên raw files hiện có; 899 ways/38 fields và các phép đo boundary giữ nguyên, access vẫn unknown. KML `RG 1000 ha` là `LineString` khép kín nên chuyển sang Polygon chỉ khi truyền tùy chọn explicit; OSM way dùng node trong snapshot, không ghép API live. Môi trường: Python 3.13.15, Shapely 2.2.0, pyproj 3.8.0, PROJ 9.8.1. Raw vẫn ngoài Git; xem [evidence boundary](evidence/boundary-sources.md) để biết lệnh và giới hạn tái lập checkout sạch.
- Đã tải ba gói World Bank GTFS AM/MD/PM, lập manifest/SHA-256 và chạy Canonical Validator 9.0.1; kết quả không có ERROR/FATAL nhưng có warnings và service chỉ trong năm 2018. Không đại diện lịch hiện hành.
- **Cập nhật OSM Hà Nội city-wide (16/12/2026):** đã cắt `data/processed/osm/hanoi-citywide.osm.pbf` từ raw Vietnam PBF theo boundary relation `1903516`; manifest `data/manifests/osm-hanoi-citywide.json` đã chuyển trạng thái `extracted`, kèm boundary GeoJSON, counts, lệnh extract, validation và SHA-256. Lưu ý input thực tế là `data/raw/vietnam-261214.osm.pbf` (không có `vietnam-latest.osm.pbf`) và extract dùng `complete_ways` không buffer.
- **Blocked:** trang tải DIMACS và ba URL FLA trả HTTP 404 nên chưa có file/checksum weighted; manifest trạng thái ở `data/manifests/dimacs-usa-road-d-fla.json`. Không thay bằng KONECT unweighted.
- Ranh giới VNU vẫn **chưa phải dữ liệu GIS chính thức**; PDF QH-02A 2019 chưa georeference; chưa chạy benchmark trên máy nhóm.

## 8. Tài liệu tham khảo kỹ thuật

### OSM và GIS
- [OpenStreetMap Copyright / ODbL](https://www.openstreetmap.org/copyright)
- [OSMF Tile Usage Policy](https://operations.osmfoundation.org/policies/tiles/)
- [OSMF Nominatim Usage Policy](https://operations.osmfoundation.org/policies/nominatim/)
- [OSMF API Usage Policy](https://operations.osmfoundation.org/policies/api/)
- [Overpass API / QL](https://wiki.openstreetmap.org/wiki/Overpass_API)
- [Geofabrik Vietnam](https://download.geofabrik.de/asia/vietnam.html)
- [OSMnx 2.2.0 stable documentation](https://osmnx.readthedocs.io/en/stable/user-reference.html)
- [OSMnx 2.2.0 PyPI release (18/11/2026)](https://pypi.org/project/osmnx/2.2.0/)
- [Pyrosm stable changelog](https://pyrosm.readthedocs.io/en/stable/changelog.html)
- [Pyrosm PyPI package](https://pypi.org/project/pyrosm/)
- [GeoPackage standard](https://www.ogc.org/standard/geopackage/)
- [GeoJSON RFC 7946](https://www.rfc-editor.org/rfc/rfc7946)

### Routing và thuật toán
- [OSRM profiles](https://project-osrm.org/docs/v26.5.0/profiles)
- [GraphHopper profiles](https://docs.graphhopper.com/guides/map-data-and-routing-profiles)
- [Valhalla](https://github.com/valhalla/valhalla)
- [DIMACS 9th - official landing page](https://www.diag.uniroma1.it/challenge9/) *(HTTP 404 khi kiểm tra 17/12/2026)*
- [DIMACS 9th - official download page](https://www.diag.uniroma1.it/~challenge9/download.shtml) *(HTTP 404 khi kiểm tra 13–17/12/2026)*
- [DIMACS 9th - archived download page](https://web.archive.org/web/20120213151113/http://www.diag.uniroma1.it/challenge9/download.shtml)
- [KONECT dimacs9-FLA mirror](https://www.konect.cc/networks/dimacs9-FLA/)
- [SNAP roadNet-CA](https://snap.stanford.edu/data/roadNet-CA.html)
- [SNAP roadNet-PA](https://snap.stanford.edu/data/roadNet-PA.html)
- [SNAP road networks index](https://snap.stanford.edu/data/)
- [DIMACS TIGER/Line networks](https://www.diag.uniroma1.it/challenge9/data/tiger/) *(HTTP 404 khi kiểm tra 17/12/2026)*
- [A* - Hart, Nilsson, Raphael (1968)](https://doi.org/10.1109/TSSC.1968.300136)

### API và bản đồ
- [FastAPI documentation](https://fastapi.tiangolo.com/)
- [MapLibre GL JS documentation](https://maplibre.org/maplibre-gl-js/docs/)
- [PMTiles for MapLibre](https://docs.protomaps.com/pmtiles/maplibre/)
- [OpenFreeMap](https://openfreemap.org/)

### Transit
- [Hanoi GTFS - World Bank Data Catalog](https://datacatalog.worldbank.org/search/dataset/0038236/hanoi-vietnam-general-transit-feed-specification-gtfs)
- [Hanoi GTFS - TUMI Datahub](https://hub.tumidata.org/dataset/gtfs-hanoi)
- [Sở Xây dựng Hà Nội - Dữ liệu mở](https://soxaydung.hanoi.gov.vn/vi-vn/tin/du-lieu-mo/681729-712696-314575)
- [GTFS Schedule Reference](https://gtfs.org/documentation/schedule/reference/)
- [MobilityData Canonical GTFS Schedule Validator](https://gtfs-validator.mobilitydata.org/)

## Cập nhật nguồn tham khảo (24/12/2026)

> **Lưu ý:** các mục dưới đây là ghi nhận rà soát web để đối chiếu và cập nhật báo cáo; **chưa** tải/kiểm tra license hoặc Canonical Validator nên chưa thay thế dữ liệu đang khóa trong `data/manifests/`.

- **VNU Hòa Lạc — xe buýt & nội khu 2026 (nguồn `vnu.edu.vn`, VinBus, Khu CNC Hòa Lạc):**
  - Hai tuyến buýt điện mới khai trương **01/03/2026**: **E06TC** (Bến xe Giáp Bát – Đại lộ Thăng Long – Hòa Lạc, **45,95 km**) và **E07TC** (Long Biên – Kim Mã – Liễu Giai – Nguyễn Chí Thanh – Đại lộ Thăng Long – Hòa Lạc, **47,05 km**; tăng tần suất ~20 phút/lượt từ 04–05/2026).
  - Các tuyến truyền thống kết nối Hòa Lạc: **71, 74, 107**; điểm đón/trả ghi nhận tại **Cổng số 3** (khu TT Giáo dục QPAN) và **Cổng số 4** (khu Nhà công vụ).
  - **Buýt điện nội khu** thử nghiệm **01–05/06/2026**; xe đưa đón cán bộ/giảng viên Xuân Thủy – Hòa Lạc cập nhật lịch từ **01/12/2026**. Điều này xác nhận thêm rằng **GTFS World Bank 2018** chỉ là benchmark lịch sử (`F7`/`N4`), chưa bao phủ mạng buýt 2026.
- **Nguồn dữ liệu mở, chính sách & bài báo gốc bổ sung:**
  - **Quyết định `5695/QĐ-UBND` (12/10/2026, Hà Nội):** ban hành danh mục dữ liệu mở (171 danh mục, gồm mạng lưới tuyến, biểu đồ xe, đường sắt đô thị, điểm dừng/nhà ga) — chưa xác minh URL tải trực tiếp hay định dạng.
  - **Overture Maps (`2026-12-16.0`, schema `v2.1.0`):** chuẩn GeoParquet 1.1, ứng viên đối chiếu lớp công trình/POI Hòa Lạc (dựng từ OSM, không thay thế kiểm định `access`).
  - **Ứng viên GTFS Hà Nội cần kiểm tra license/validator:** BusMaps (`busmaps.com/en/vietnam/Transport-Hanoi/hanoi-gtfs`, bản bên thứ ba ghi lịch `09/07/2026–31/12/2027`, cập nhật `11/12/2026`, cần mở `routes.txt` kiểm tra `E06TC`/`E07TC`), [Mobility Database](https://mobilitydatabase.org/) và repo nghiên cứu `LinhLTP/Uneven-Accessibility-Services` (nguồn gốc TUMI Data Hub).
  - **Bài báo gốc trích dẫn cho thuật toán:** Yen (1971), *Finding the K Shortest Loopless Paths in a Network*, Management Science 17(11) (`F6`/`T5`); Dibbelt, Pajor, Strasser, Wagner (2018), *Connection Scan Algorithm*, ACM JEA 23, Art. 1.7 / arXiv `1703.05997` (`F7`/`T6`).
  - **DIMACS 9th FLA (`24/12/2026`):** kiểm tra lại cả URL `http://www.diag.uniroma1.it//~challenge9/download.shtml`, `https://...` và file `USA-road-d.FLA.gr.gz` đều vẫn trả **HTTP 404**; giữ trạng thái `blocked_source_not_found`.
  - **MapLibre GL JS `v6.23.1`:** đã nâng trên nhánh `phase-6-thanh-web` (PR #46) vì bản `5.x` chỉ còn nhận backport bảo mật.
- **Kiểm tra live Overpass API (`24/12/2026`, HTTP `200`, bbox `[20.991172, 105.484228, 21.021979, 105.521789]`):**
  - Tổng **1.058** `way[highway]`; chỉ có **11** way sửa/thêm sau `2026-12-14T21:21:21Z` (đều ngày `2026-12-16T14:06:17Z`): **3** way `trunk` (`Đường Làng Văn Hóa`: `501175768`, `1569002548`, `1576300208`) và **8** way `construction` (`1594936413`, `1594936415`–`1594936421`, loại khỏi graph hiện trạng theo luật dự án).
  - **Kết luận:** mạng đường nội khu ĐHQGHN Hòa Lạc **không có thay đổi** kể từ snapshot `2026-12-14`; giữ nguyên bộ snapshot đã khóa SHA-256 để bảo toàn khả năng tái lập.

---

**Nguyên tắc cuối:** công nghệ tốt nhất cho HolaRoute là công nghệ đáp ứng được mục tiêu chứng minh thuật toán, bảo toàn dữ liệu và tái lập thí nghiệm. Không chọn stack chỉ vì đang thịnh hành; mọi nâng cấp phải có bằng chứng về tính cần thiết.
