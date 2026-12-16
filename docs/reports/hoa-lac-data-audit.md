# Báo cáo tổng hợp & readiness dữ liệu Phase 1 — ĐHQGHN Hòa Lạc

> **Ngày tổng hợp:** 14/12/2026  
> **Nhánh tổng hợp:** `phase-1` (tổng hợp đóng góp của Thành, Thịnh, Trí)  
> **Trạng thái:** **Go có điều kiện sang Phase 2** — đã hoàn tất ranh giới sơ bộ (1.1), inventory 899 ways (1.2/1.3), đối chiếu VNU–OSM (1.4), audit topology (1.5) và kiểm định GTFS lịch sử (1.7). Các đầu vào cần xử lý tiếp khi dựng pipeline/benchmark được chuyển thành điều kiện theo dõi ở Phase 2 và Phase 8.

## Tóm tắt quyết định

- **Chưa đủ căn cứ nghiệm thu/đóng Phase 1.** Boundary sơ bộ và road inventory có kiểm tra kỹ thuật; nhưng nguồn boundary không phải GIS pháp lý, OSM bbox không bao phủ vùng kết nối/buffer, raw snapshot chưa được lưu ở nơi bất biến và access chưa có xác nhận theo mode/hướng.
- Không có sửa đổi road inventory vì kiểm tra lại không phát hiện lỗi mới. Không thay đổi access status: 899/899 ways tiếp tục `unknown`.
- World Bank Hanoi GTFS có thể dùng như **snapshot lịch sử cho kiểm thử thuật toán** sau khi đóng băng artifacts; không đáp ứng dữ liệu lịch hiện hành cho F7. Chưa xác minh được một feed thay thế có nguồn, license, snapshot và service window phù hợp để chọn ngay.
- **Cập nhật 16/12/2026 (Phase 2, chỉ Hà Nội):** OSM Hà Nội đã được cắt từ Vietnam PBF theo relation `1903516` và import thành graph đường sơ bộ bằng OSMnx (`1.065.435` nodes / `2.256.523` directed edges / `207.831` ways; GraphML trung gian bị ignore). Script, checksum và giới hạn ở `scripts/fetch_osm.py`, `scripts/import_gis.py` và manifest `data/manifests/osm-hanoi-citywide.json`. DIMACS weighted FLA vẫn blocked; chưa có pipeline CSR, OSRM hoặc benchmark N1–N4 (Phase 8).

## A. Đầu việc đã làm và bằng chứng

### Boundary

- `data/boundary/hoa-lac-study-area.geojson` là vòng “RG 1000 ha” trích từ Google My Maps được trang VNU nhúng; manifest `data/manifests/vnu-campus-map-kml.json` ghi rõ người tạo, URL, thời điểm tải, checksum và hạn chế license/provenance.
- Kiểm tra hình học bằng Shapely trên GeoJSON hiện có: boundary chính và polygon OSM đều `Polygon`, không rỗng, `is_valid=true`. Đây chỉ là hợp lệ hình học, không xác nhận ranh giới hành chính/pháp lý.
- Đối chiếu VNU–OSM và chênh lệch cách đo đã được ghi tại `docs/evidence/boundary-sources.md`, `docs/reports/vnu-osm-differences.md` và các manifest. Không thay đổi diện tích hay tự chọn OSM polygon làm ranh giới chính.
- **Buffer chưa xác định và chưa tạo.** Chưa có danh sách cổng/lối vào được phép, điểm nối giao thông công cộng hoặc hành lang ngoài boundary cần giữ; vì vậy không có căn cứ chọn khoảng cách buffer.

### OSM và road inventory

- Inventory `data/derived/roads-inventory.csv`: **899 highway ways**, 38 cột, không có geometry thiếu, SHA-256 (LF) `066BD9C732B86E739D107BE4765FC6D9307E6C98454351DEDC95D1C67EDF2952` khớp manifest. Script `scripts/build_roads_inventory.py` đã chạy lại trên raw XML; kết quả giữ nguyên checksum, IDs, 38 fields và 899 `access_status=unknown`.
- Raw snapshot hiện có: **19.630 nodes, 4.253 ways, 61 relations**, 5.810.591 bytes; SHA-256 `AF4756DB412EBC38FC1D208F5D1DD88AF170B3D3BE2103AA2BA09FBE643CA92A` khớp manifest.
- Có **1.060 highway ways** trong API bbox; inventory có **899 ways** intersect boundary. Kiểm tra highway node refs: thiếu **0**; duplicate node/way IDs: **0**. Kết quả line–polygon intersection trước đây đã đối chiếu với Shapely trên đủ 1.060 highway ways, không có sai khác.
- CSV có **38 cột**, 899 ID duy nhất, không geometry thiếu. So với CSV tại commit `1d45fa1` trên cùng branch trước khi sửa rule chọn way: cùng 899 IDs; không có ID thêm/bớt và các trường ngoài `selection_rule` không đổi. Counts trong CSV: `construction=11`, `cycleway=131`, `footway=349`, `path=12`, `proposed=5`, `residential=130`, `service=49`, `tertiary=182`, `tertiary_link=24`, `track=5`, `unclassified=1`.
- SHA-256 CSV `066BD9C732B86E739D107BE4765FC6D9307E6C98454351DEDC95D1C67EDF2952`, khớp manifest sau lần chạy lại ngày 15/12/2026. Bộ `tests/test_phase1_gis_scripts.py` có **12/12 tests pass**, bao gồm roads crossing, missing refs, duplicate IDs, KML ambiguity/geometry, OSM snapshot-only assembly và boundary overlay; đây là bộ test hiện có trong checkout này.
- Manifest `data/manifests/osm-hoa-lac-snapshot.json` được bổ sung coverage audit và giới hạn đã xác nhận. Báo cáo chi tiết tag/gate/entrance/access nằm trong [`access-rules-review.md`](access-rules-review.md).

### GTFS

- Ba ZIP World Bank AM/MD/PM hiện có, SHA-256 khớp `data/manifests/worldbank-hanoi-gtfs.json`; license trong manifest là CC BY 4.0, timezone `Asia/Ho_Chi_Minh`.
- Cả ba có `agency/routes/trips/stop_times/stops/calendar`; 224 routes và 7.670 stops mỗi gói; lịch service chỉ **01/01/2018–31/12/2018**. AM/MD/PM lần lượt có 3.024/6.713/3.301 trips và 100.117/224.166/110.323 stop_times. Stop coordinates nằm trong phạm vi WGS84.
- Canonical GTFS Schedule Validator **9.0.1** đã chạy cho cả ba ZIP và có report JSON/HTML trong `data/reports/gtfs-validator/`. Manifest ghi 0 ERROR/FATAL; có warning: AM 10 loại/19.782 lượt, MD 8 loại/22.206 lượt, PM 8 loại/18.651 lượt. Validator ghi calendar hết hạn và không có dịch vụ trong 7 ngày tiếp theo tại ngày validate 13/12/2026; cảnh báo về tốc độ chuyến/stop, duplicate trips (AM), stop không có stop_time và trường khuyến nghị còn thiếu.
- `calendar_dates.txt` vắng nhưng `calendar.txt` có mặt; theo [GTFS Schedule Reference (revision 27/04/2026)](https://raw.githubusercontent.com/google/transit/master/gtfs/spec/en/reference.md), `calendar_dates` không bắt buộc nếu service dates đã được định nghĩa đầy đủ bằng `calendar.txt`. `shapes.txt` vắng, `trips.shape_id` đều rỗng và không có continuous pickup/drop-off fields ở `routes.txt`/`stop_times.txt`; do đó chưa thấy căn cứ nói đây là file bắt buộc có điều kiện cho feed này. Tuy vậy thiếu hình học tuyến ảnh hưởng hiển thị/đối sánh không gian. `feed_info.txt` cũng thiếu (validator phát hiện file khuyến nghị), cần giữ trong ghi chú chất lượng.
- Phân biệt mục đích: feed 2018 có thể hỗ trợ **N4 algorithmic test trên lịch lịch sử** nếu harness hỗ trợ đúng service date/timezone; nó không phải lịch đang chạy và không đủ để tuyên bố F7 sẵn sàng cho người dùng hiện tại.

### PR và đối chiếu repository

- `README.md`, hai tài liệu kế hoạch, hồ sơ tech stack, các manifest, báo cáo, script và test liên quan đã được đọc/đối chiếu. PR #20 đang mở; reviewer yêu cầu là `ThanhNguyn`, chưa có review hoặc check run tại thời điểm lấy dữ liệu.
- Bốn script Phase 1 (`build_roads_inventory.py`, `kml_placemark_to_geojson.py`, `osm_way_to_geojson.py`, `compare_boundaries.py`) hiện có và đã chạy với raw KML/OSM XML thật cùng hai boundary. Lần chạy giữ nguyên geodesic/UTM values và geometry đầu vào; comparison GeoJSON được bổ sung feature `intersection`. Raw nằm trong `data/raw/` bị ignore, nên khả năng tái lập từ checkout sạch vẫn phụ thuộc việc lấy đúng bytes theo SHA-256 manifest; URL OSM/KML là live và không thay thế snapshot đã khóa.

## B. Thiếu hoặc blocked

### Boundary và snapshot OSM

1. **Boundary chuẩn:** KML là Google My Maps do người dùng tạo, không phải GIS pháp lý hay dữ liệu mở; thiếu ngày số hóa/CRS chính thức. Cần VNU/cơ quan liên quan cung cấp hoặc xác nhận boundary GIS, ngày/tỷ lệ/CRS và điều kiện sử dụng.
2. **Buffer và kết nối:** bbox tải hiện tại trùng envelope boundary, không có buffer. Chưa thể xác định vùng kết nối ngoài ranh giới nếu chưa biết entrances/cổng công cộng và tuyến tiếp cận thực sự cần cho sản phẩm.
3. **API bbox có nguy cơ bỏ sót:** [OSM API v0.6 `GET /map`](https://wiki.openstreetmap.org/wiki/API_v0.6#Retrieving_map_data_by_bounding_box:_GET_/api/0.6/map) có thể không trả way cắt bbox nếu way không có node nào bên trong; relation không được lấy đầy đủ members đệ quy. Kiểm tra payload hiện tại thấy **7.281 relation-member references** trỏ tới elements không có trong payload. Bởi vậy không thể tuyên bố snapshot bao phủ toàn boundary/buffer, các tuyến nối ngoài khuôn viên hoặc relation đầy đủ. Highway node refs trong phần payload có được vẫn đủ.
4. **Lớp cần thiết chưa được kiểm kê đầy đủ:** raw payload có 0 `highway=steps`, 0 `entrance=*`, 11 barrier nodes, 1.656 way mang `barrier=*` (1.653 kerb, 3 fence), 508 building ways và POI/bus-stop nodes; nhưng các số này chỉ nói về payload bbox, không chứng minh độ phủ. Cần truy vấn PBF/Overpass theo polygon có buffer đã duyệt hoặc extract snapshot đầy đủ, kèm validation/IDs/raw tags/relations.
5. **Tái lập artifact:** raw XML ở `data/raw/` bị ignore, chỉ manifest/checksum nằm trong Git. URL API là dữ liệu live, không pin được snapshot nguyên tử; OSM objects có timestamp riêng. Chưa có immutable/versioned object storage hay release artifact được cấu hình. Nên lưu nguyên bytes thu được trong bucket/versioned object store có retention/Object Lock theo `sha256` hoặc release artifact có policy chống thay thế/xóa; manifest lưu artifact URI, hash, byte size, retrieved time và cách kiểm tra. Không đưa raw snapshot lớn vào Git. Người dùng/nhóm cần cấp/quyết định nơi lưu và quyền truy cập; agent không có endpoint/quyền storage nên chưa tải lên.

### Access audit

- Báo cáo quy tắc và danh sách ưu tiên đã được tạo, nhưng **chưa có bằng chứng quyền lưu thông** theo `segment × direction × mode × time/condition`.
- Cần phản hồi chính thức hoặc nội quy hiện hành từ VNU/đơn vị quản lý, bao gồm từng nhóm phương tiện, hướng, giờ, visitor/service restrictions, gate/barrier và entrance. Nếu không có nguồn công khai, thành viên dự án cần gửi yêu cầu xác nhận chính thức. Không dùng bản đồ hiện trạng/quy hoạch, ảnh, hoặc việc xe đi qua làm chứng cứ pháp lý.
- Giữ `unknown` cho đến khi có bằng chứng; không bật routing profile.

### GTFS F7/N4: rà soát feed thay thế

- GTFS Schedule Reference chính thức (bản ngày 27/04/2026) khuyến nghị dataset có lịch hiện tại/tương lai, active ít nhất 7 ngày tới và lý tưởng 30 ngày; feed 2018 không đạt mục tiêu lịch hiện hành.
- Các nguồn chính thức kiểm tra trực tiếp ngày 13/12/2026:
  - [MBTA GTFS](https://www.mbta.com/developers/gtfs): trang chính thức nói feed được cập nhật nhiều lần/tháng và có ZIP tải công khai. Tuy nhiên [MassDOT Developers License Agreement](https://cdn.mbta.com/sites/default/files/2023-08/mbta-massdot-develop-license-agreement.pdf) chỉ cấp quyền có giới hạn, không độc quyền, có thể thu hồi; tài liệu trên trang ghi ngày cập nhật 13/11/2009. Điều khoản MBTA cũng có giới hạn sử dụng nội dung. Chưa thể coi đây là feed “open license” tương đương CC BY hoặc chọn làm phương án thay thế nếu nhóm chưa review/chấp nhận điều khoản. ZIP chưa được tải/validator kiểm tra; không coi candidate là dataset đã xác minh.
  - [TransLink GTFS Static](https://www.translink.ca/about-us/doing-business-with-translink/app-developer-resources/gtfs/gtfs-data): trang nói feed phát hành hàng tuần và nêu rõ ngày publish không phải ngày hiệu lực. Terms yêu cầu cung cấp thông tin người dùng/mục đích, cho phép TransLink đặt điều kiện; quyền cấp có giới hạn và có thể thu hồi. Không phải license mở không điều kiện; chưa chọn/tải.
  - [Toronto TTC Routes and Schedules](https://open.toronto.ca/dataset/ttc-routes-and-schedules/): trang dataset trả nội dung **Retired**, nên không phải feed hiện hành.
- Web search integration trả lỗi HTTP 402 trong lượt rà soát; đã dùng trang chính thức truy cập trực tiếp. Kết quả: **chưa xác minh được nguồn thay thế phù hợp cả license, feed hiện hành, URL và snapshot**. Cần tiếp tục tìm hoặc xin quyết định/điều khoản từ nhà cung cấp. Không chọn feed chỉ vì có GTFS endpoint công khai.

### OSM Hà Nội city-wide và DIMACS

- `data/manifests/osm-hanoi-citywide.json`: **`extracted` (16/12/2026)**. Raw input `data/raw/vietnam-261214.osm.pbf` (replication timestamp `2026-12-14T21:21:21Z`, SHA-256 `b61c94ba...33ae`) — không có `vietnam-latest.osm.pbf` trong checkout. Boundary lấy từ chính PBF: relation `1903516` (`name=Thành phố Hà Nội`, `name:en=Hà Nội`, `boundary=administrative`, `admin_level=4`, `ISO3166-2=VN-HN`, `wikidata=Q1858`), chuyển thành GeoJSON MultiPolygon hợp lệ bằng `osmium getid -r -t` + `osmium export`; output `data/processed/osm/hanoi-citywide.osm.pbf` (2.533.617 nodes / 496.593 ways / 5.023 relations, SHA-256 `8f264e40...3e85`) bằng `osmium extract --polygon` (mặc định `complete_ways`, không lọc `highway=*`, không buffer). `osmium fileinfo -e` và `osmium check-refs` pass (`Nodes in ways missing: 0`). Vẫn không gọi raw Vietnam PBF là dataset Hà Nội, và không dùng extract này thay boundary Hòa Lạc.
- `data/manifests/dimacs-usa-road-d-fla.json`: `blocked_source_not_found`; manifest ghi trang DIMACS chính thức và ba URL FLA trả 404 ngày 13/12/2026; chưa có weighted distance, travel-time, coordinates hoặc checksum. KONECT FLA là unweighted, không thay DIMACS weighted.

### Benchmark N1–N4

- Chưa có routing engine/harness/query set/kết quả trong checkout; không có benchmark được chạy trong lượt này.
- N1 (10⁴ queries, so với Dijkstra): **Phase 8**, chưa bắt đầu.
- N2 (OSM city-wide + DIMACS FLA weighted; CH preprocess <15 phút, median query <5 ms, speedup ≥100×): **input PARTIAL/BLOCKED** — OSM Hà Nội city-wide đã có extract (16/12/2026), còn thiếu DIMACS weighted FLA; benchmark thuộc Phase 8.
- N3 (OSRM trên cùng OSM snapshot/query set): **Phase 8**, chưa bắt đầu; chưa có snapshot phù hợp/harness.
- N4 (≥10³ GTFS queries, CSA/RAPTOR đối chiếu time-expanded Dijkstra): **input PARTIAL** vì có lịch 2018; benchmark Phase 8 chưa bắt đầu. Dùng lịch này chỉ cho test lịch sử, ghi rõ service day.
- Không triển khai N1–N4 trước Phase 8 và không đổi ngưỡng rubric. Công việc Phase 1 hiện tại là khóa inputs/provenance và ghi blocker.

## C. Kiểm tra đã chạy và giới hạn

### Đã chạy trong lượt rà soát

- `python -m compileall scripts` — hoàn tất; compile cả bốn script mục tiêu và scripts/topology.
- `python -m unittest discover -s tests -v` — **12 tests pass, 0 fail**; trước khi thêm bộ này, checkout không có test Python nào được discover.
- `python scripts/build_roads_inventory.py` — tạo lại **899** ways/38 fields; SHA-256 CSV không đổi (`066BD9…2952`), toàn bộ `access_status=unknown`; duplicate IDs/missing highway geometry: 0.
- Chạy `kml_placemark_to_geojson.py` với `--closed-linestring-as-polygon` trên raw KML thật; output vẫn Polygon EPSG:4326, area 1.000,18 ha, 130 vertices. Chạy `osm_way_to_geojson.py` trên XML snapshot way/923220611; không fetch live nodes, output 932,76 ha/61 vertices.
- Chạy `compare_boundaries.py` trên hai boundary thật; geodesic, UTM 48N và vertex distances trùng các số đã công bố. So với artifact cũ: 4 geometry đầu không đổi, output mới thêm `intersection` feature; metrics không đổi.
- Raw KML, OSM way XML và OSM map XML có SHA-256 trùng manifest. Môi trường thực chạy: Python 3.13.15, Shapely 2.2.0, pyproj 3.8.0, PROJ 9.8.1.
- Kiểm tra 3 GTFS ZIP bằng `zipfile`/`csv`: filenames, row counts, service dates, timezone, stop coordinate bounds và các fields liên quan continuous pickup/drop-off; đối chiếu các report Validator 9.0.1 đã lưu.
- `git diff --check` — không có whitespace errors; có cảnh báo Git về chuyển LF→CRLF cho một số file Windows, không phải lỗi nội dung.

### Giới hạn chưa kiểm thử được

- Không thể xác nhận completeness OSM bên ngoài bbox, relation completeness, entrances/steps thực tế, buffer hay access pháp lý từ dữ liệu local.
- Chưa chạy lại GTFS Validator trong lượt này; sử dụng báo cáo 9.0.1 đã có và kiểm tra lại ZIP/hash/structured contents. Không tải feed thay thế.
- Đã chạy import OSMnx sơ bộ cho OSM Hà Nội ngày 16/12/2026 và tạo GraphML trung gian. Chưa tạo compact CSR/pipeline F1, chưa chạy DIMACS parser, OSRM, N1–N4 hoặc benchmark hiệu năng; các phần đó vẫn thuộc Phase 2/8.
- Không tạo/tải immutable artifact vì repo chưa cấu hình nơi lưu và credentials/quyết định retention không được cung cấp.

## D. Trạng thái nghiệm thu

| Task | Trạng thái | Căn cứ / việc còn lại |
|---|---|---|
| 1.1 Boundary | **PARTIAL** | Polygon hợp lệ hình học, provenance/so sánh có ghi; chưa là boundary GIS chính thức, buffer chưa có căn cứ. |
| 1.2 OSM snapshot | **PARTIAL** | Hash/query/IDs/raw tags và road extract có; bbox có thể bỏ way crossing và relation members, chưa bao phủ buffer, snapshot chưa lưu bất biến. |
| 1.3 Access 3 mode | **PARTIAL** | Có báo cáo rule/needs_review; toàn bộ 899 × 2 hướng × 3 mode unknown, chưa có xác nhận VNU/nguồn pháp lý. |
| 1.4 VNU–OSM differences | **DONE (sơ bộ từ nguồn online)** | Thành đã đối chiếu KML Google My Maps với 307 đối tượng Overpass API (`vnu-osm-differences.md`); ghi nhận HT3 đang gắn `construction`, thiếu Cổng 3/4/5 & một số POI trên OSM. |
| 1.5 Topology | **DONE trên inventory (thiếu barrier/POI)** | Trí đã chạy `scripts/topology/audit_topology.py` trên 899 ways / 5.024 nodes (`routing-coverage.md`): 0 near-miss ≤ 1 m, 24 T-junction thiếu node, 12/13/13 components; 6/6 fixtures `T1–T6` PASS (`check_algorithm_inputs.py`). Còn thiếu audit barrier trên raw `.osm`. |
| 1.6 Phase 1 synthesis | **DONE (`Go có điều kiện`)** | Tổng hợp đủ đóng góp 3 thành viên trên `phase-1`; mở đường sang Phase 2 với 4 điều kiện theo dõi bên dưới. |
| 1.7 OSM city-wide/DIMACS/GTFS | **PARTIAL (`Go có điều kiện`)** | OSM Hà Nội city-wide đã cắt & validate (`data/processed/osm/hanoi-citywide.osm.pbf`, manifest `extracted`, 16/12/2026); GTFS World Bank 2018 đạt `0 ERROR` Validator 9.0.1 (đủ cho N4 và F7 lịch sử, ghi rõ giới hạn trên UI); DIMACS `diag.uniroma1.it` timeout/404 (thử lại ở Phase 8 hoặc xin giảng viên nguồn weighted thay thế). |
| Road inventory regression | **DONE** | 4 kiểm thử roads pass trong suite 12 tests Phase 1; 899 IDs ổn định, 38 cột, checksum và geometry kiểm chứng được; chỉ xác nhận dataset bbox thu được, không xác nhận completeness vùng. |
| GTFS historical archive | **DONE cho việc lưu/validate snapshot lịch sử** | 3 ZIP có checksum và Validator 9.0.1 report; **không đồng nghĩa** F7 current hoặc N4 benchmark đã đạt. |
| F7 / N4 GTFS readiness | **READY (snapshot lịch sử 2018)** | 3 ZIP CC BY 4.0 đạt `0 ERROR` Validator 9.0.1; đủ cho CSA vs Dijkstra (`N4`) và demo `F7` (ghi rõ không phải lịch 2026). |
| N1 | **NOT STARTED** | Benchmark thuộc Phase 8. |
| N2 | **BLOCKED (thiếu DIMACS)** | OSM city-wide đã có (16/12/2026); còn thiếu DIMACS weighted và benchmark thuộc Phase 8. |
| N3 | **NOT STARTED** | Chưa có OSRM comparison trên cùng snapshot/query set; Phase 8. |
| N4 | **PARTIAL** | Có GTFS lịch sử làm input khả dụng; chưa có query set/harness/CSA-vs-time-expanded run; Phase 8. |
| Phase 2 GIS pipeline và Phase 8 benchmark | **IN PROGRESS (Hà Nội-only import đã chạy)** | OSM Hà Nội đã có extract và graph GraphML sơ bộ; chưa có Hòa Lạc pipeline, compact CSR, DIMACS/OSRM hoặc benchmark. |

## Việc người dùng/nhóm cần làm tiếp theo

1. Xin boundary GIS hoặc văn bản xác nhận phạm vi từ VNU/cơ quan có thẩm quyền; cung cấp thông tin nguồn/CRS/ngày/license. Cùng người quản lý xác định các lối vào công cộng/điểm nối cần đưa vào phạm vi để quyết định buffer, không chọn khoảng cách tùy ý.
2. Chốt storage bất biến (bucket/versioned object storage hoặc release artifact có retention), cấp quyền tải lên/đọc; sau đó đưa **đúng** raw XML theo SHA-256 hiện có vào storage và cập nhật URI/retention trong manifest. Không thay raw bằng lần gọi live API khác.
3. Yêu cầu VNU/đơn vị quản lý xác nhận bằng văn bản quyền đi theo foot/motorcycle/motorcar, hướng, điều kiện thời gian, gates/barriers và entrances; lưu câu hỏi/trả lời, ngày, phạm vi. Nếu không có phản hồi, giữ unknown.
4. Tìm/đề xuất GTFS feed thay thế có service window phù hợp, quyền sử dụng rõ, URL/download snapshot và checksum; nếu muốn dùng MBTA/TransLink thì người phụ trách cần xem xét/chấp thuận điều khoản trước khi tải và phân phối. Sau đó validate và lưu report.
5. Đã khóa boundary Hà Nội (`relation 1903516`) và snapshot PBF cho F1/N2 ngày 16/12/2026; còn tìm nguồn được phép tải DIMACS weighted FLA hoặc xin quyết định nguồn thay thế đúng rubric. Không thay bằng unweighted graph.
6. Giữ N1–N4 và topology/routing runs cho Phase 8; chỉ bắt đầu khi code, dataset, query set và protocol đã khóa.
