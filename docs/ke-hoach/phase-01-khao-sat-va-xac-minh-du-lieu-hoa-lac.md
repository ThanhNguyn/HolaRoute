# Phase 1 — Khảo sát và xác minh dữ liệu Hòa Lạc

> **Trạng thái:** Hoàn thành có điều kiện (`Go có điều kiện` sang Phase 2 — xem [hoa-lac-data-audit.md](../../docs/reports/hoa-lac-data-audit.md))  
> **Phương pháp bắt buộc:** online-only. Nhóm không đi thực địa; mọi kết luận phải dựa trên nguồn có thể truy cập trực tuyến và ghi rõ giới hạn. Không dùng `field_verified`, ảnh vệ tinh hay Street View để khẳng định quyền access/biển báo hiện hành.
> **Phạm vi:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày cập nhật:** 13/12/2026

## 1. Mục tiêu và kết quả cần đạt

Trả lời có bằng chứng liệu dữ liệu hiện có đủ để xây bộ định tuyến đáng tin cậy cho toàn khu đô thị ĐHQGHN Hòa Lạc hay không, và nếu chỉ đủ một phần thì phần nào có thể hỗ trợ.

## 2. Điều kiện đầu vào và phụ thuộc

Bản đồ hiện trạng VNU, bản vẽ quy hoạch 2019 (chỉ là lớp quy hoạch), dữ liệu OSM truy xuất được và các nguồn GIS chính thức nếu có.

Không được coi kế hoạch của phase trước là đầu ra đã nghiệm thu. Nếu đầu vào thiếu, chuyển task sang **Chờ đầu vào** hoặc **Cần xác minh** và ghi rõ phần việc bị ảnh hưởng.

## 3. Kế hoạch thao tác theo gói việc

### 1.1 — Xác minh ranh giới nghiên cứu

**Mục đích:** Xác định polygon nghiên cứu bằng nguồn có thể truy nguyên; không dùng tâm hoặc bounding box thay cho boundary.

**Các bước thực hiện**
1. Truy xuất OSM way/923220611 như một đối tượng ứng viên; lưu geometry, tags, node references, relation liên quan và ngày truy cập.
2. Kiểm tra đối tượng là polygon khép kín, đúng loại và bao phủ toàn khu hay chỉ một phần; nếu sai thì loại khỏi vai trò boundary và ghi lý do.
3. Tìm bản đồ/GIS chính thức của ĐHQGHN hoặc cơ quan liên quan; ghi cơ quan, tỷ lệ, CRS, ngày văn bản, mục đích và điều kiện sử dụng.
4. Đối chiếu đường ranh với bản đồ hiện trạng VNU; đánh dấu đoạn có thể xác nhận, đoạn mơ hồ và đoạn không trùng.
5. Không dùng bản vẽ quy hoạch 2019 như ranh giới hiện trạng nếu văn bản không xác nhận; giữ thành lớp riêng.
6. Xác định buffer bên ngoài dựa trên cổng/lối ra vào và kết nối công cộng thực sự cần thiết, không chọn khoảng đệm tùy tiện.
7. Xuất GeoJSON, kiểm tra polygon valid/non-empty/self-intersection/CRS và lưu nguồn, phương pháp, ngày cùng độ tin cậy.

**Đầu ra bắt buộc**
- `data/boundary/hoa-lac-study-area.geojson`
- `docs/evidence/boundary-sources.md`
- Bản đồ ranh giới + buffer
- Báo cáo kiểm tra hình học

**Trạng thái 13/12/2026:** đã tách ranh giới nghiên cứu tạm thời **“RG 1000 ha”** (1.000,18 ha) từ KML bản đồ được trang VNU nhúng; đo OSM `way/923220611` (932,76 ha; nhỏ hơn VNU 67,42 ha theo diện tích geodesic). Overlay UTM 48N ghi riêng phần chỉ thuộc từng polygon và phần giao nhau trong manifest. Buffer và đối chiếu từng đoạn với QH-02A vẫn chờ dữ liệu/georeference.

**Tiêu chí đạt**
- [x] Polygon có nguồn, CRS, ngày và phương pháp (ranh giới chính + OSM).
- [x] Không dùng tọa độ ước lượng để lấp khoảng trống.
- [ ] Phân biệt boundary chính và buffer (đã tách boundary chính/OSM; **buffer chưa chốt**).
- [x] Mọi bất định được ghi rõ.

### 1.2 — Thu thập snapshot OSM gốc

**Mục đích:** Tạo bộ dữ liệu nền có thể tải lại và không mất raw tags.

**Các bước thực hiện**
1. Viết query theo boundary đã xác minh; không lấy bounding box tùy tiện làm vùng khảo sát chính thức.
2. Thu highway=* gồm cả road, service, footway, path, pedestrian, steps và các loại liên quan.
3. Thu node/way/relation cần cho barriers, gates, entrances, buildings, POIs và kết nối đường.
4. Giữ ID OSM, loại đối tượng, geometry, toàn bộ tags và quan hệ nguồn.
5. Ghi endpoint, query, timestamp, response status, thời điểm dữ liệu nếu có, số feature và SHA-256.
6. Nếu Overpass lỗi/quá tải, thử endpoint khác hoặc extract khu vực; ghi rõ nguồn và thời điểm thay thế.
7. Kiểm tra response bị cắt, thiếu khu vực hoặc lỗi hình học; không gọi snapshot hoàn thành nếu chưa xác nhận toàn vùng.
8. Đưa dữ liệu thô lớn ra ngoài Git; repo chỉ lưu query/script/manifest/checksum và fixture nhỏ.

**Đầu ra bắt buộc**
- Snapshot OSM gốc
- `data/metadata/osm-snapshot.json`
- Truy vấn/script có thể chạy lại
- Bảng số lượng đối tượng theo lớp

**Tiêu chí đạt**
- [x] Có nguồn, thời gian, query và checksum trong `data/manifests/osm-hoa-lac-snapshot.json` (raw XML chỉ có ở `data/raw/` local; chưa có immutable artifact).
- [ ] Dữ liệu bao phủ boundary/buffer dự kiến (bbox không có buffer; API map có thể bỏ way cắt bbox nếu không có node bên trong; relation members không đầy đủ).
- [x] Giữ raw tags và IDs trong snapshot/inventory.
- [x] Không commit PBF/raw snapshot lớn vào Git.

### 1.3 — Kiểm kê đường và quyền tiếp cận theo mode

**Mục đích:** Xác định cạnh nào có thể dùng cho đi bộ, xe máy và ô tô, theo từng chiều, mode và bằng chứng.

**Các bước thực hiện**
1. Kiểm tra highway, surface, smoothness, width, steps, incline, bridge, tunnel, layer, ford.
2. Kiểm tra access, foot, vehicle, motor_vehicle, motorcycle, bicycle và các tag conditional.
3. Kiểm tra oneway và ngoại lệ oneway theo phương tiện; đánh giá chiều thuận/ngược độc lập.
4. Kiểm tra barrier, gate, entrance và cách node/way rào chắn ảnh hưởng tới đường thông.
5. Phân loại riêng foot, motorcycle và motorcar thành allowed/prohibited/conditional/unknown, kèm reason code và tag evidence.
6. Không tự hiểu vehicle=yes là luôn cho xe máy khi có thẻ cụ thể hơn; không hiểu thiếu tag là được phép.
7. Đánh dấu các đoạn ảnh hưởng lớn: cổng duy nhất, nối giữa hai cụm, lối vào POI và đoạn có restriction mâu thuẫn cho cả ba mode.
8. Lập danh sách cần xác minh người/nguồn, không tự sửa raw OSM.
9. Với access/restriction chưa rõ, tìm văn bản/quy định công khai và yêu cầu xác nhận từ xa qua kênh liên hệ chính thức của VNU/đơn vị quản lý. Lập kết luận riêng cho từng segment, direction, foot/motorcycle/motorcar và điều kiện thời gian; lưu URL, cơ quan, ngày văn bản, ngày truy cập và phạm vi áp dụng. Nếu không có câu trả lời trực tuyến hoặc văn bản không đủ cụ thể, giữ `unknown`.
10. Không dùng bản đồ hiện trạng/quy hoạch làm bằng chứng quyền lưu thông; cũng không coi việc nhìn thấy một loại phương tiện đi qua là quyền access công khai. Mâu thuẫn hoặc không tiếp cận được bằng chứng thì `unknown`.

**Đầu ra bắt buộc**
- `data/derived/roads-inventory.csv` — đã tạo 899 highway ways từ OSM API bbox; raw tags/IDs được giữ, geometry đầy đủ trong các dòng hiện có; mọi access vẫn `unknown`.
- `docs/reports/access-rules-review.md` — báo cáo rà soát sơ bộ, quy tắc và danh sách needs_review.
- Danh sách unknown/needs_review — toàn bộ 899 inventory IDs còn `unknown` cho 3 mode × 2 hướng; tag candidates được liệt kê trong báo cáo.
- Bảng quy tắc access có ví dụ — có bảng diễn giải tag/case trong báo cáo; chưa thay thế evidence pháp lý.

**Trạng thái hiện tại:** inventory và báo cáo sơ bộ đã có; chưa có evidence quyền lưu thông theo segment × direction × mode, cũng chưa có xác nhận từ VNU/đơn vị quản lý. 899 way vẫn `unknown` ở cả hai hướng cho foot, motorcycle và motorcar. Task 1.3 **chưa hoàn thành**. Xem [`docs/reports/access-rules-review.md`](../reports/access-rules-review.md) và [`docs/reports/hoa-lac-data-audit.md`](../reports/hoa-lac-data-audit.md).

**Tiêu chí đạt**
- [x] Mỗi record trong road inventory còn raw tags và source ID.
- [ ] Foot, motorcycle và motorcar có kết luận riêng kèm evidence đáng tin cậy.
- [ ] Hai chiều được đánh giá riêng theo evidence.
- [x] Unknown không bị đổi thành allowed (inventory giữ unknown và test xác nhận).

### 1.4 — Đối chiếu bản đồ hiện trạng VNU và quy hoạch

**Mục đích:** Tìm khác biệt nguồn và không để đường quy hoạch lọt vào graph hiện trạng.

**Các bước thực hiện**
1. Ghi ngày truy cập bản đồ đô thị VNU, lớp/legend hiển thị, phần nào có thể xem và giới hạn quan sát.
2. Liệt kê đường, công trình, POI, cổng và tuyến xe buýt hiển thị; giữ tên theo nguồn.
3. Đối sánh OSM bằng geometry/tên/ID trong tolerance giải thích được, không dựa riêng vào tên gọi.
4. Phân loại: `osm_only`, `vnu_current_map`, `independently_verified_online`, `planned_2019` hoặc `unknown`. Không sử dụng `field_verified` trong dự án online-only.
5. Lập bảng đối tượng VNU thiếu OSM, OSM thiếu VNU, lệch vị trí/tên, khác trạng thái hoặc chỉ có trên quy hoạch.
6. Đường chỉ thấy trên bản vẽ 2019 nằm ở lớp planned_2019; không đưa vào network hiện trạng.
7. Với khác biệt quyết định route, mở issue và nêu nguồn bổ sung cần tìm.

**Đầu ra bắt buộc**
- `docs/reports/vnu-osm-differences.md`
- Bảng đối chiếu đường/cổng/POI/công trình
- Lớp quy hoạch riêng

**Trạng thái 13/12/2026:** đã có bản nháp đối chiếu ranh giới và 12 POI VNU; matching từng POI với OSM, kiểm tra cổng và đối chiếu đường còn tiếp tục.

**Tiêu chí đạt**
- [ ] Ngày và nguồn được ghi.
- [ ] Không coi bản đồ VNU là bằng chứng xác minh thực địa hoặc bằng chứng quyền access.
- [ ] Quy hoạch 2019 không dùng làm cạnh hiện trạng.
- [ ] Sai khác có kết luận hoặc trạng thái unknown.

### 1.5 — Audit topology và khả năng kết nối

**Mục đích:** Phát hiện đường mất kết nối, giao cắt sai tầng và cụm không thể định tuyến.

**Các bước thực hiện**
1. Dựng graph chẩn đoán từ geometry hợp lệ, chỉ để phân tích kết nối chứ chưa phải engine chính thức.
2. Kiểm tra endpoint gần nhau nhưng không nối, giao điểm không tạo node, line giao cắt khác tầng và đoạn bị ngắt bởi barrier.
3. Xét bridge/tunnel/layer để tránh nối cầu vượt hoặc hầm với đường mặt đất.
4. Tính connected components riêng cho foot, motorcycle và motorcar sau khi áp dụng access sơ bộ.
5. Chọn các cặp điểm thử từ POI/lối vào đã xác minh; không tự đặt tọa độ test.
6. Phân loại unreachable: thiếu OSM, access cấm, entrance chưa rõ, topology lỗi, POI sai vị trí hay component rời hợp lệ.
7. Không tự thêm đường nối để giảm component; tạo issue kèm bằng chứng và đề xuất xác minh.

**Đầu ra bắt buộc**
- `docs/reports/routing-coverage.md`
- Bản đồ topology QA
- Danh sách component và điểm nghẽn

**Tiêu chí đạt**
- [ ] Component chính có giải thích.
- [ ] Giao cắt khác tầng không bị nối nhầm.
- [ ] Không tự tạo cạnh nối.
- [ ] Có điểm thử từ nguồn đáng tin cậy.

### 1.6 — Tổng hợp báo cáo và ra quyết định Go/No-Go

**Mục đích:** Chốt mode/vùng nào có thể đưa sang pipeline và phần nào cần dữ liệu bổ sung.

**Các bước thực hiện**
1. Rà soát boundary, snapshot, access, VNU comparison, topology và POIs cùng một phiên bản dữ liệu.
2. Lập bảng tiêu chí Go/Go có điều kiện/No-Go; mỗi tiêu chí trỏ tới bằng chứng cụ thể.
3. Go khi boundary/snapshot truy nguyên được, POI/lối vào cốt lõi đủ tin cậy, topology hiểu được và access không còn suy đoán ở cạnh quyết định route.
4. Go có điều kiện khi đã hoàn tất access audit và coverage assessment riêng cho cả ba mode. Nếu một mode/khu vực thiếu evidence, phải ghi blocker, nguồn cần bổ sung, owner và kế hoạch xử lý hoặc xin chấp thuận rõ của giảng viên; Phase 1 không yêu cầu viết phần mềm routing trước Phase 3–4 và không được đổi phạm vi phát hành thành chỉ có một/hai mode.
5. No-Go khi không xác định được boundary, snapshot không tái lập hoặc không thể phân biệt đường hiện trạng với quy hoạch ở các kết nối quan trọng.
6. Không đặt phần trăm coverage tùy ý; nếu dùng chỉ số thì phải định nghĩa mẫu số và cách xác minh.
7. Đóng gói dữ liệu, report, câu hỏi cần gửi online cho đơn vị quản lý và danh sách phần còn unknown cho Phase 2.

**Đầu ra bắt buộc**
- [`docs/reports/hoa-lac-data-audit.md`](../reports/hoa-lac-data-audit.md) — readiness audit và blockers; chưa phải quyết định đóng phase.
- Quyết định Go/Go có điều kiện/No-Go — chưa ban hành vì các cổng boundary/snapshot/access/topology còn thiếu evidence.
- Gói bàn giao dữ liệu sang Phase 2 — chưa đủ điều kiện.

**Tiêu chí đạt**
- [ ] Mỗi kết luận có bằng chứng.
- [ ] Mode/vùng được hỗ trợ ghi rõ.
- [ ] Không coi tạo kế hoạch là khảo sát hoàn tất.
- [ ] Unknown và giới hạn được công khai.

### 1.7 — Xác minh bộ dữ liệu city-wide, DIMACS và GTFS

**Mục đích:** Xác minh OSM Hòa Lạc cho sản phẩm. Sử dụng thêm OSM Hà Nội city-wide làm dataset benchmark N2 và chạy pipeline F1 bổ sung để đáp ứng yêu cầu dữ liệu cấp thành phố. Hai dataset có manifest và kết quả riêng; không thay đổi phạm vi sản phẩm Hòa Lạc.

**Các bước thực hiện**
1. Giữ OSM Hòa Lạc làm dataset sản phẩm và khóa snapshot riêng. Chọn OSM Hà Nội city-wide cho F1/N2. Dùng một snapshot PBF và một manifest chung cho cùng dữ liệu Hà Nội, còn kết quả pipeline F1 và benchmark N2 lưu riêng. Dùng Geofabrik Vietnam PBF, cắt theo boundary hành chính Hà Nội có nguồn/ngày xác minh. TP.HCM là phương án dự phòng nếu Hà Nội không khả thi. **Cập nhật 16/12/2026 (Phase 2):** đã cắt city extract từ `data/raw/vietnam-261214.osm.pbf` theo boundary relation `1903516` (`admin_level=4`, `ISO3166-2=VN-HN`, `name=Thành phố Hà Nội`); output `data/processed/osm/hanoi-citywide.osm.pbf`, boundary GeoJSON `data/boundary/hanoi-citywide-boundary.geojson`, manifest `data/manifests/osm-hanoi-citywide.json` trạng thái `extracted`.
2. Xác minh DIMACS 9th FLA weighted: distance, travel-time và coordinates; kiểm tra header, số node/arc, trọng số, ID range, tọa độ và SHA-256. Trạng thái hiện tại: manifest `data/manifests/dimacs-usa-road-d-fla.json` là Blocked vì trang/file chính thức trả 404.
3. Audit GTFS theo feed công khai. World Bank Hanoi GTFS (ba gói AM/MD/PM, CC BY 4.0) hiện là snapshot lịch sử 2018, không dùng như lịch đang vận hành. Rà soát nguồn thay thế chính thức ngày 13/12/2026: MBTA công bố feed cập nhật nhiều lần/tháng nhưng điều khoản MassDOT giới hạn/có thể thu hồi; TransLink công bố feed hàng tuần nhưng yêu cầu thông tin người dùng và có thể áp điều kiện; trang TTC Toronto ghi dataset Retired. Chưa chọn feed nào làm thay thế vì chưa có feed vừa xác minh được service window vừa có license mở/phù hợp được nhóm chấp thuận; chi tiết ở `docs/reports/hoa-lac-data-audit.md`.
4. Kiểm tra agency/routes/trips/stop_times/stops/calendar/calendar_dates, timezone, service dates, tọa độ, license và freshness; chạy Canonical GTFS Schedule Validator. **Đã tải và validate** ba gói World Bank AM/MD/PM (manifest `data/manifests/worldbank-hanoi-gtfs.json`; report `data/reports/gtfs-validator/`): validator không báo ERROR/FATAL nhưng phát warnings; lịch chỉ có service dates năm 2018 và không active trong 7 ngày tiếp theo tại ngày validate 13/12/2026. Đây chỉ là input lịch sử có thể xem xét cho N4 correctness; không tuyên bố F7 hiện hành hoặc N4 benchmark đã đạt.
5. Ghi rõ GTFS phục vụ bộ transit benchmark riêng; không giả định feed đó bao phủ xe buýt nội khu Hòa Lạc.
6. Xác định nguồn hoặc giả định cho peak-hour speed profiles của F5; phân biệt profile mô hình với traffic realtime.
7. Nếu feed/DIMACS không tải được hoặc không hợp lệ, ghi Blocked và phương án; không đổi sang dataset không tương đương nhưng vẫn tuyên bố đạt N2/N4.

**Đầu ra bắt buộc**
- OSM Hòa Lạc snapshot manifest cho sản phẩm.
- Một OSM Hà Nội city-wide snapshot/manifest dùng chung cho F1 và N2; kết quả pipeline và benchmark lưu riêng, không sao chép cùng một raw snapshot.
- DIMACS FLA files + checksum/validation report.
- GTFS feed manifest + validator report.
- Báo cáo mức sẵn sàng của dữ liệu benchmark.

**Tiêu chí đạt**
- [ ] OSM Hòa Lạc được xác minh cho toàn bộ phạm vi sản phẩm.
- [ ] OSM Hà Nội city-wide có snapshot/boundary manifest; pipeline và compact adjacency phục vụ F1 được triển khai, nghiệm thu theo Phase 2. (16/12/2026: snapshot/boundary manifest đã có; pipeline/compact adjacency chưa làm.)
- [ ] OSM city-wide benchmark N2 được lưu riêng, không làm thay đổi phạm vi Hòa Lạc.
- [ ] DIMACS đúng bản weighted và có checksum.
- [ ] GTFS có license, freshness, calendar và bảng lịch trình hợp lệ.
- [ ] Có quyết định Go/Blocked riêng cho N2 và N4.
- [ ] Không dùng sơ đồ tuyến thay GTFS hoặc KONECT unweighted thay DIMACS weighted.

## 4. Cổng nghiệm thu phase

Chỉ chuyển Phase 2 khi boundary và OSM snapshot Hòa Lạc truy nguyên được; ba road profiles đã được khảo sát và có access evidence riêng; OSM Hòa Lạc có evidence đủ cho Phase 1; OSM city-wide/DIMACS có trạng thái benchmark N2 rõ; GTFS có trạng thái F7/N4 rõ. Mỗi dataset có owner và blocker riêng. Không bỏ qua N2/N4 chỉ vì dataset local đã đạt.

Trước khi đóng phase:
- [ ] Các gói việc có trạng thái rõ ràng.
- [ ] Tất cả đầu ra cần thiết tồn tại và có link.
- [ ] Test/phương pháp kiểm tra đã chạy và có kết quả lưu lại.
- [ ] Các lỗi còn lại được phân loại theo mức độ/ảnh hưởng.
- [ ] Không có giả định chưa xác minh bị trình bày thành sự thật.
- [ ] Không có task/tiêu chí nào yêu cầu đi thực địa; mọi điểm không thể xác minh online được giữ `unknown` và ghi tác động.
- [ ] File phase và kế hoạch tổng thể đã cập nhật.
- [ ] Có quyết định Go / Go có điều kiện / No-Go.
