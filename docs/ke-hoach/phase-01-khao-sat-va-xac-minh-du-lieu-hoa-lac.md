# Phase 1 — Khảo sát và xác minh dữ liệu Hòa Lạc

> **Trạng thái:** Phase hoạt động; chưa có bộ dữ liệu GIS đã xác minh  
> **Phương pháp bắt buộc:** online-only. Nhóm không đi thực địa; mọi kết luận phải dựa trên nguồn có thể truy cập trực tuyến và ghi rõ giới hạn. Không dùng `field_verified`, ảnh vệ tinh hay Street View để khẳng định quyền access/biển báo hiện hành.
> **Phạm vi:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày cập nhật:** 12/12/2026

## 1. Mục tiêu và kết quả cần đạt

Trả lời có bằng chứng liệu dữ liệu hiện có đủ để xây bộ định tuyến đáng tin cậy cho toàn khu đô thị ĐHQGHN Hòa Lạc hay không, và nếu chỉ đủ một phần thì phần nào có thể hỗ trợ.

## 2. Điều kiện đầu vào và phụ thuộc

Bản đồ hiện trạng VNU, bản vẽ quy hoạch 2019 (chỉ là lớp quy hoạch), dữ liệu OSM truy xuất được và các nguồn GIS chính thức nếu có.

Không được coi kế hoạch của phase trước là đầu ra đã nghiệm thu. Nếu đầu vào thiếu, chuyển task sang **Chờ đầu vào** hoặc **Cần xác minh** và ghi rõ phần việc bị ảnh hưởng.

## 3. Phạm vi và quyết định không được tự ý thay đổi

- Phạm vi địa lý vẫn là toàn khu đô thị ĐHQGHN tại Hòa Lạc.
- Bản đồ hiện trạng VNU và bản vẽ quy hoạch 2019 có vai trò khác nhau; quy hoạch không chứng minh đường đã tồn tại.
- Dữ liệu OSM phải giữ raw tags và source IDs.
- Dữ liệu access mơ hồ là `unknown`, không tự biến thành cho phép.
- Phải xây hồ sơ cho đủ ba mode ô tô, xe máy, đi bộ trong cùng bản đầu bằng dữ liệu online. Mode/đoạn nào thiếu evidence phải được ghi `unknown`/blocker hoặc giới hạn coverage có quyết định; không âm thầm loại mode khỏi phạm vi.
- Không tổ chức/ghi kế hoạch khảo sát thực địa. Không yêu cầu thành viên chụp ảnh tại chỗ, kiểm tra biển báo trực tiếp hoặc đến cổng.
- Phân loại bằng chứng: (A) văn bản/quy định chính thức truy cập online; (B) bản đồ/dữ liệu chính thức của VNU; (C) OSM tags/IDs; (D) ảnh vệ tinh/Street View có ngày; (E) nguồn cộng đồng/thứ cấp. Chỉ A hoặc xác nhận online rõ ràng từ đơn vị quản lý mới có thể hỗ trợ kết luận pháp lý về access; B/C/D/E chỉ bổ trợ, không tự chứng minh quyền lưu thông.
- Thời gian nhanh nhất là ước tính theo mô hình tốc độ, không phải giao thông thời gian thực.
- Thay đổi ảnh hưởng phase khác phải được ghi decision record và review.

## 4. Kế hoạch thao tác theo gói việc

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

**Tiêu chí đạt**
- [ ] Polygon có nguồn, CRS, ngày và phương pháp.
- [ ] Không dùng tọa độ ước lượng để lấp khoảng trống.
- [ ] Phân biệt boundary chính và buffer.
- [ ] Mọi bất định được ghi rõ.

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
- [ ] Có nguồn, thời gian, query và checksum.
- [ ] Dữ liệu bao phủ boundary/buffer dự kiến.
- [ ] Giữ raw tags và IDs.
- [ ] Không commit PBF lớn vào Git.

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
- `data/derived/roads-inventory.csv`
- `docs/reports/access-rules-review.md`
- Danh sách unknown/needs_review
- Bảng quy tắc access có ví dụ

**Tiêu chí đạt**
- [ ] Mỗi record còn raw tags và source ID.
- [ ] Foot, motorcycle và motorcar được xét riêng.
- [ ] Hai chiều được đánh giá riêng.
- [ ] Unknown không bị đổi thành allowed.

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
- `docs/reports/hoa-lac-data-audit.md`
- Quyết định Go/Go có điều kiện/No-Go
- Gói bàn giao dữ liệu sang Phase 2

**Tiêu chí đạt**
- [ ] Mỗi kết luận có bằng chứng.
- [ ] Mode/vùng được hỗ trợ ghi rõ.
- [ ] Không coi tạo kế hoạch là khảo sát hoàn tất.
- [ ] Unknown và giới hạn được công khai.


### 1.7 — Xác minh bộ dữ liệu city-wide, DIMACS và GTFS

**Mục đích:** Xác minh OSM Hòa Lạc cho sản phẩm. Sử dụng thêm OSM Hà Nội city-wide làm dataset benchmark N2 và chạy pipeline F1 bổ sung để đáp ứng yêu cầu dữ liệu cấp thành phố. Hai dataset có manifest và kết quả riêng; không thay đổi phạm vi sản phẩm Hòa Lạc.

**Các bước thực hiện**
1. Giữ OSM Hòa Lạc làm dataset sản phẩm và khóa snapshot riêng. Chọn OSM Hà Nội city-wide cho N2 và tái sử dụng cùng snapshot để chạy pipeline F1 bổ sung. Dùng Geofabrik Vietnam PBF, cắt theo boundary hành chính Hà Nội có nguồn và ngày xác minh. TP.HCM là phương án dự phòng nếu dữ liệu hoặc boundary Hà Nội không khả thi. Lưu manifest, checksum và kết quả riêng cho F1/N2.
2. Xác minh DIMACS 9th FLA weighted: distance, travel-time và coordinates; kiểm tra header, số node/arc, trọng số, ID range, tọa độ và SHA-256.
3. Audit GTFS theo feed công khai: ứng viên Hà Nội gồm World Bank Hanoi GTFS (ba gói AM/MD/PM, từng file cập nhật 12/06/2020, CC BY 4.0; dùng như snapshot lịch sử nếu phù hợp) và TUMI Hanoi (được ghi cập nhật 04/06/2024 nhưng license chưa rõ, chưa chọn cho tới khi kiểm tra được). Nếu không có feed Việt Nam đủ điều kiện, chọn feed mở thành phố khác đúng F7.
4. Kiểm tra agency/routes/trips/stop_times/stops/calendar/calendar_dates, timezone, service dates, tọa độ, license và freshness; chạy Canonical GTFS Schedule Validator. Feed World Bank không được trình bày như lịch đang vận hành; nếu lịch/giấy phép/validator không đạt mục đích sử dụng thì tìm feed khác, không tuyên bố N4/F7 đã đạt.
5. Ghi rõ GTFS phục vụ bộ transit benchmark riêng; không giả định feed đó bao phủ xe buýt nội khu Hòa Lạc.
6. Xác định nguồn hoặc giả định cho peak-hour speed profiles của F5; phân biệt profile mô hình với traffic realtime.
7. Nếu feed/DIMACS không tải được hoặc không hợp lệ, ghi Blocked và phương án; không đổi sang dataset không tương đương nhưng vẫn tuyên bố đạt N2/N4.

**Đầu ra bắt buộc**
- OSM Hòa Lạc snapshot manifest cho sản phẩm.
- OSM Hà Nội city-wide snapshot manifest và pipeline output làm bằng chứng F1 bổ sung.
- OSM city-wide benchmark manifest riêng cho N2.
- DIMACS FLA files + checksum/validation report.
- GTFS feed manifest + validator report.
- Báo cáo mức sẵn sàng của dữ liệu benchmark.

**Tiêu chí đạt**
- [ ] OSM Hòa Lạc được xác minh cho toàn bộ phạm vi sản phẩm.
- [ ] OSM Hà Nội city-wide có snapshot/boundary manifest; pipeline và compact adjacency phục vụ F1 được triển khai, nghiệm thu theo Phase 2.
- [ ] OSM city-wide benchmark N2 được lưu riêng, không làm thay đổi phạm vi Hòa Lạc.
- [ ] DIMACS đúng bản weighted và có checksum.
- [ ] GTFS có license, freshness, calendar và bảng lịch trình hợp lệ.
- [ ] Có quyết định Go/Blocked riêng cho N2 và N4.
- [ ] Không dùng sơ đồ tuyến thay GTFS hoặc KONECT unweighted thay DIMACS weighted.

## 5. Trình tự thực hiện

1. **Xác minh ranh giới nghiên cứu** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
2. **Thu thập snapshot OSM gốc** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
3. **Kiểm kê đường và quyền tiếp cận theo ba mode** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
4. **Đối chiếu bản đồ hiện trạng VNU và quy hoạch** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
5. **Audit topology và khả năng kết nối** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
6. **Xác minh bộ dữ liệu benchmark và transit** — khóa OSM city-wide/DIMACS riêng cho N2 và GTFS cho F7/N4; tiếp tục dùng OSM Hòa Lạc làm dữ liệu sản phẩm.
7. **Tổng hợp báo cáo và ra quyết định Go/No-Go** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.

Có thể chạy song song task chỉ khi chúng không cùng sửa một schema/file/nguồn dữ liệu chưa ổn định. Không chạy song song hai việc cùng ghi vào một đầu ra chung.

## 6. Cổng nghiệm thu phase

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

## 7. Rủi ro trọng yếu và cách phản ứng

| Rủi ro | Dấu hiệu nhận biết | Cách xử lý |
|---|---|---|
| Thiếu đầu vào | Không có nguồn/snapshot/schema hợp lệ | Chuyển Chờ đầu vào; không tự tạo dữ liệu thay thế |
| Bằng chứng yếu | Có kết quả nhưng không có nguồn/tái lập | Chuyển Cần xác minh; bổ sung log, nguồn và phương pháp |
| Mâu thuẫn thiết kế | Các tài liệu hoặc module đưa ra quyết định khác nhau | Dừng task phụ thuộc; ghi decision record và cập nhật nơi liên quan |
| Lỗi nghiệm thu | Code chạy nhưng output/test không đạt | Không đánh dấu hoàn thành; tạo issue và regression test |
| Scope creep | Xuất hiện tính năng ngoài phạm vi phase | Đưa vào backlog/Phase 10 hoặc đề xuất điều chỉnh có review |

## 8. Phân công và bàn giao

| Vai trò | Trách nhiệm |
|---|---|
| Trợ lý nghiên cứu/điều phối | Chia task, nghiên cứu nguồn, rà soát đầu ra, đối chiếu test, cập nhật file phase và kế hoạch tổng thể |
| Người dùng/nhóm | Cung cấp rubric, gửi yêu cầu xác nhận trực tuyến nếu cần, duyệt demo/thiết kế và quyết định thay đổi phạm vi |
| Agent lập trình | Code trong phạm vi được giao, thêm test, lưu log, cập nhật tài liệu và tạo PR |

### Mẫu giao việc cho agent

Mỗi task agent phải có đủ:
1. **Bối cảnh:** phase, mã task và mục tiêu.
2. **Đầu vào:** đường dẫn, commit SHA, snapshot ID, schema/API version.
3. **Phạm vi sửa:** file/thư mục được phép thay đổi.
4. **Đầu ra:** file/module/report phải tạo.
5. **Kiểm thử:** command, fixture và kết quả mong đợi.
6. **Giới hạn:** điều không được tự suy đoán hoặc thay đổi.
7. **Bàn giao:** cập nhật file phase, nhật ký và PR; không tự merge thay đổi quan trọng.

### Gói bàn giao cho phase tiếp theo

- Danh sách tệp/PR/commit đã nghiệm thu.
- Phiên bản dữ liệu/schema/API/graph liên quan.
- Hướng dẫn tái tạo hoặc chạy test.
- Những giới hạn còn tồn tại và người phụ trách.
- Những giả định được phép dùng ở phase sau; ghi riêng các giả định bị cấm.


## 9. Nhật ký thực thi riêng

| Ngày | Task ID | Người làm | Trạng thái | Thay đổi | Bằng chứng/commit | Bước tiếp theo |
|---|---|---|---|---|---|---|
| 12/12/2026 | Đồng bộ đề tài 18 | Trợ lý | Đã cập nhật kế hoạch; phase chưa được nghiệm thu | Đồng bộ yêu cầu M/R/F/T/N và cổng nghiệm thu | PR #7 | Tiếp tục theo checklist và trạng thái dữ liệu thực tế |
| — | — | — | — | — | — | — |

**Lưu ý:** có kế hoạch không đồng nghĩa công việc đã được thực hiện hoặc nghiệm thu.
