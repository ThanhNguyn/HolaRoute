# Phase 0 — Khởi tạo và chốt yêu cầu

> **Trạng thái:** Đang rà soát — đầu ra tài liệu đã đủ, chờ nhóm và giảng viên chốt Q1–Q8, duyệt phân công và quyết định Go có điều kiện.
> **Căn cứ:** PDF *Bộ đề bài tập lớn học phần Toán rời rạc*, mục 1.1–1.9 và Đề tài 18 — ViRoute, trang in 40–41.  
> **Phạm vi sản phẩm và khảo sát đã chốt:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc (VNU Hòa Lạc). Không có câu hỏi mở về việc chọn địa bàn này. OSM city-wide Hà Nội/TP.HCM và DIMACS bắt buộc cho N2; câu hỏi Q8 chỉ xác định dataset nào được dùng để chứng minh F1, không thay đổi phạm vi sản phẩm.  
> **Mục đích tài liệu:** Nguồn chuẩn duy nhất cho yêu cầu, phạm vi, câu hỏi mở và cổng nghiệm thu Phase 0–10.

## 1. Mục tiêu Phase 0

Chuyển đúng đề gốc thành một đề cương và kế hoạch có thể thực hiện, phân công và nghiệm thu. Đây là bài tập lớn học phần của nhóm 3 thành viên, không phải dự án cộng đồng open-source.

Phase 0 phải hoàn thành các đầu ra:
- Đề cương GĐ1 dài 2–3 trang: phát biểu bài toán, mô hình toán sơ bộ, kiến trúc phần mềm, kế hoạch dữ liệu và bảng phân công.
- Ma trận truy vết tất cả yêu cầu M1–M7, R1–R9, F1–F7, T1–T6, N1–N4.
- Phạm vi sản phẩm và các use case bắt buộc; cả ba mode ô tô, xe máy, đi bộ nằm trong cùng một bản đầu.
- Phân biệt Hòa Lạc demo, OSM city-wide, DIMACS 9th và GTFS.
- Phân công ba thành viên, quy trình Git/PR/CI nội bộ đáp ứng R9.
- Danh sách câu hỏi cần giảng viên/nhóm xác nhận, owner và tác động.
- Biên bản review Phase 0 và gói bàn giao Phase 1.

Không được coi việc viết kế hoạch là đã triển khai thuật toán, tải dữ liệu hoặc nghiệm thu chức năng.

## 2. Gói công việc

> **Cách đọc trạng thái:** Các ô đã tick xác nhận đầu ra tài liệu/quyết định lập kế hoạch đã có trong repository; không có nghĩa là dữ liệu GIS/GTFS/DIMACS đã tải và xác minh, chức năng đã code, CI đã chạy hay nhóm đã hoàn tất phân công. Các phần đó vẫn để trống cho tới khi có bằng chứng thực tế.

### 0.1 — Đọc đề gốc và lập ma trận truy vết

- [x] Đối chiếu mục 1.1–1.9: mục tiêu, CLO, quy định nhóm, M1–M7, R1–R9, hồ sơ nộp, liêm chính học thuật và cách đọc đề.
- [x] Đối chiếu toàn bộ F1–F7, T1–T6, N1–N4 ở Đề tài 18, trang in 40–41.
- [x] Gán mỗi yêu cầu một Phase sở hữu, dependency, owner và bằng chứng nghiệm thu. Ma trận ở Mục 4, phân công ở Mục 4.0, phụ thuộc giữa phase ở Mục 5.
- [x] Giữ nguyên các ngưỡng, đơn vị và điều kiện của đề; mọi đề xuất của nhóm phải được đánh dấu là đề xuất, không trộn với yêu cầu gốc.
- [x] Đưa các vấn đề chưa rõ vào mục 6 của tài liệu này, không tự điền giả định thành sự thật.

**Đầu ra:** Ma trận truy vết ở Mục 4; nội dung này là nguồn chuẩn, không tách thêm một bộ requirements khác.

### 0.2 — Chốt phạm vi sản phẩm và mô hình toán

- [x] Chốt mục tiêu sản phẩm: ứng dụng web bản đồ tìm đường trên dữ liệu OpenStreetMap, dựa trên đồ thị có hướng có trọng số.
- [x] Chốt cả ba mode ô tô, xe máy và đi bộ cùng thuộc một bản đầu theo F3; không chia thành các đợt phát hành theo phương tiện.
- [x] Mỗi mode có access/restriction, chiều lưu thông và speed/weight profile riêng; unknown không được tự động coi là allowed.
- [x] Chốt objective ngắn nhất và nhanh nhất độc lập với mode.
- [x] Đặc tả departure time/peak-hour profiles (F5), avoid-area (F3), k tuyến thay thế (F6), walk–bus GTFS (F7).
- [x] Mô tả trường hợp ngoài coverage, no-route, access unknown, vùng tránh không hợp lệ, GTFS không có chuyến và feed lỗi.
- [x] Đối chiếu mô hình đồ thị có hướng có trọng số, shortest path, A* heuristic, FIFO và earliest-arrival transit với đề.

**Đầu ra:** Đề cương 2–3 trang GĐ1 và mô tả phạm vi trong README/đặc tả định tuyến hiện có.

### 0.3 — Chốt nguồn, vai trò dataset và tiêu chí xác minh

**Ranh giới với Phase 1:** Phase 0 chỉ chốt dataset cần dùng, nguồn dự kiến, tiêu chí chọn và metadata bắt buộc. Việc tải snapshot, xác minh boundary, kiểm tra file, tính checksum, audit coverage/access và validate feed là công việc thực thi của Phase 1; không làm Phase 0 phụ thuộc vào việc hoàn tất khảo sát thực địa.

- [x] Chốt toàn khu đô thị ĐHQGHN tại Hòa Lạc là phạm vi sản phẩm/khảo sát/trình diễn; quy định phải phân biệt bản đồ hiện trạng VNU, OSM và quy hoạch 2019. Việc xác minh boundary, snapshot và access thực tế chuyển sang Phase 1.
- [ ] Chọn thành phố OSM city-wide (Hà Nội hoặc TP.HCM) riêng cho benchmark N2; ghi tiêu chí chọn và tách khỏi OSM Hòa Lạc dùng cho sản phẩm/F1. Phương án đề xuất ở Mục 6.1, chờ nhóm chốt.
- [ ] Chốt bộ DIMACS 9th weighted road graph cần tải (ví dụ USA-road-d.FLA), nguồn tải và các file thành phần bắt buộc; việc xác minh nội dung và SHA-256 thuộc Phase 1. Phương án đề xuất ở Mục 6.1, chờ nhóm chốt.
- [ ] Chọn thành phố/feed GTFS công khai cho F7/N4; ưu tiên Việt Nam nếu feed phù hợp, nếu không chọn thành phố có GTFS mở khác theo đề. Phương án đề xuất ở Mục 6.1, chờ kết quả validator của Phase 1.
- [x] Chốt checklist validate GTFS: agency, routes, trips, stop_times, stops, calendar/calendar_dates, timezone, service dates, tọa độ, license và freshness.
- [x] Chốt metadata manifest cho mọi snapshot: source URL/owner, retrieved date, data date, license, coverage, version, checksum và preprocessing record.
- [x] Chốt nguyên tắc bảo toàn raw OSM tags/source IDs; phân biệt hiện trạng đã xác minh, đang thi công, quy hoạch và unknown theo bộ trạng thái thống nhất ở Mục 3. Việc audit các tags/đường thực tế thuộc Phase 1.
- [x] Chốt F5 dùng departure-time/peak-hour speed profile theo mô hình có ghi rõ giả định; không gọi là traffic realtime nếu chưa có nguồn realtime được xác minh.

**Đầu ra Phase 0**
- Quyết định vai trò của từng dataset và tiêu chí chọn nguồn.
- Data acquisition/validation checklist được bàn giao cho Phase 1.
- Quy tắc provenance, license, versioning, checksum và giới hạn kết luận.

### 0.4 — Phân công nhóm và quy trình kỹ thuật nội bộ

Đây là quy trình làm việc giữa ba thành viên để đáp ứng bài tập lớn, đặc biệt R1–R4 và R9; không phải quy trình open-source.

- [x] Chốt vai trò và bảng phân công của ba thành viên; mỗi yêu cầu có một owner chính và một người review khác. Bảng đề xuất ở Mục 4.0 và `docs/de-cuong-giai-doan-1.md`; nhóm cần xác nhận trước khi coi là phân công chính thức.
- [ ] Lịch sử commit phải phản ánh đóng góp thực của từng người; đây cũng là căn cứ xác định điểm cá nhân. Chỉ kiểm tra được sau khi nhóm bắt đầu commit theo phân công.
- [x] Làm việc trên branch; mọi thay đổi vào main đi qua PR có ít nhất một thành viên khác duyệt (R9). Quy trình ghi tại Mục 4.0 và kế hoạch tổng thể.
- [ ] CI tự động chạy test, coverage, static type và kiểm tra Lean 4 (R9). Chưa có workflow CI trong repo; thực hiện ở Phase 7.
- [x] Kế hoạch test đáp ứng R3: branch coverage lõi tối thiểu 85%, oracle/exhaustive tests, property-based tests cho bất biến toán học và mutation test ít nhất một module lõi.
- [x] Dataset lớn không đưa tùy tiện vào Git; giữ script, manifest, license, checksum và hướng dẫn tái lập.
- [x] Không tạo CONTRIBUTING, contributor guide, community issue templates hay quy trình nhận đóng góp bên ngoài.

**Đầu ra:** Bảng phân công trong hồ sơ/README và cấu hình CI/PR nội bộ khi đến Phase 7; không cần file governance riêng.

### 0.5 — Review và nghiệm thu Phase 0

- [x] Review chéo ma trận M/R/F/T/N với PDF gốc.
- [x] Kiểm tra README, kế hoạch tổng thể, tech stack, đặc tả định tuyến và từng file Phase không mâu thuẫn. Đã sửa từ vựng trạng thái dữ liệu, đánh số mục trùng trong kế hoạch tổng thể và cây thư mục README; xem nhật ký Mục 10.
- [x] Kiểm tra ba mode cùng bản đầu; F5/F6/F7, T3–T6 và N4 không bị đẩy sang Phase 10.
- [x] Chốt câu hỏi mở, owner, thời điểm cần xác nhận và phương án nếu bị chặn. Danh sách và phương án đề xuất ở Mục 6 và 6.1.
- [x] Chốt dependencies giữa Phase 1–9; Phase 10 chỉ dành cho phần thực sự tùy chọn.
- [x] Tạo biên bản Go / Go có điều kiện / No-Go và handoff Phase 1. Quyết định đề xuất ở Mục 8; chờ chữ ký duyệt của nhóm.

**Đầu ra:** Phase 0 review/decision log ghi trong kế hoạch tổng thể và lịch sử PR; không tạo một hệ thống tài liệu trùng lặp.

## 3. Quyết định nền phải đồng bộ ở toàn repo

1. **Cả ba mode cùng bản đầu:** ô tô, xe máy, đi bộ theo F3. Không tách lộ trình phát hành theo mode.
2. **Access không được suy đoán:** mỗi profile có evaluator riêng; dữ liệu unknown không tự thành allowed. Nếu coverage một mode chưa đủ, đó là blocker/giới hạn phải xử lý công khai, không phải lý do âm thầm chuyển mode sang “mở rộng”.
3. **Objective độc lập mode:** ngắn nhất tối thiểu tổng chiều dài; nhanh nhất tối thiểu thời gian ước tính theo profile tốc độ.
4. **F5 bắt buộc:** route phụ thuộc giờ khởi hành với speed profiles theo thời điểm, gồm giờ cao điểm; kiểm tra FIFO. Không đồng nhất mô hình giờ cao điểm với traffic realtime.
5. **F6 bắt buộc:** Yen k đường đi ngắn nhất không lặp; lọc tuyến gần trùng theo tiêu chí được định nghĩa và kiểm thử.
6. **F7 bắt buộc:** walk–bus trên GTFS công khai; nếu không có feed phù hợp của thành phố Việt Nam, dùng thành phố khác có GTFS mở theo đề. Không mặc định Hòa Lạc có GTFS.
7. **Hòa Lạc và benchmark không thay thế nhau:** toàn khu đô thị ĐHQGHN tại Hòa Lạc là phạm vi sản phẩm/khảo sát. N2 bắt buộc OSM toàn thành phố Hà Nội hoặc TP.HCM và DIMACS 9th khoảng 10^6 đỉnh. Q8 xác định liệu OSM city-wide có cần đồng thời làm dataset xử lý F1 hay Hòa Lạc đã đáp ứng cách diễn đạt “một quận hoặc thành phố”; dù phương án nào, địa bàn sản phẩm vẫn là Hòa Lạc.
8. **Tự cài lõi:** thuật toán nêu trong T1–T6 do nhóm tự cài; NetworkX/OSRM hoặc implementation khác chỉ làm oracle/đối chứng theo R1.
9. **Phase 10 không chứa yêu cầu bắt buộc:** chỉ giữ hub labeling, CRP, xe đạp và các cải tiến ngoài M/R/F/T/N.
10. **Quy trình nhóm không phải open-source:** chỉ giữ Git/PR/CI nội bộ đúng R9.
11. **Một bộ trạng thái dữ liệu duy nhất:** dùng `osm_only`, `vnu_current_map`, `independently_verified`, `field_verified`, `under_construction`, `planned_2019`, `unknown` trong Phase 0, Phase 1, đặc tả định tuyến, tech stack và khảo sát.

## 4. Ma trận truy vết yêu cầu đề gốc

### 4.0. Phân công chủ sở hữu và review (đề xuất)

Bảng này là **đề xuất của agent**, chờ ba thành viên xác nhận. Tên và vai trò lấy từ README; mỗi nhóm yêu cầu có một owner chính và một reviewer khác để đáp ứng R9.

| Nhóm yêu cầu | Owner chính | Reviewer | Phase chính |
|---|---|---|---|
| M1–M7 (mô hình, chứng minh, độ phức tạp, Lean 4) | Bùi Minh Trí | Nguyễn Tuấn Thành | 0, 4, 7, 8 |
| R1–R5 (lõi tự cài, kiến trúc, kiểm thử, tái lập, dữ liệu) | Nguyễn Quang Thịnh | Bùi Minh Trí | 2, 3, 4, 7 |
| R6–R9 (UI, demo, benchmark, CI/PR) | Nguyễn Tuấn Thành | Nguyễn Quang Thịnh | 5–9 |
| F1–F3 (OSM, tìm điểm, ba mode/access) | Nguyễn Quang Thịnh | Nguyễn Tuấn Thành | 1–3, 6 |
| F4–F6 (search trace, time-dependent, k tuyến) | Nguyễn Tuấn Thành | Bùi Minh Trí | 4–6 |
| F7/N4 (GTFS, walk–bus) | Nguyễn Quang Thịnh | Bùi Minh Trí | 1–4, 7 |
| T1–T6 (thuật toán và chứng minh) | Bùi Minh Trí | Nguyễn Tuấn Thành | 4 |
| N1–N3 (đối chứng, benchmark, OSRM) | Bùi Minh Trí | Nguyễn Quang Thịnh | 7, 8 |

Quy ước review: owner mở PR, reviewer kiểm tra diff, test/evidence và ghi nhận; không tự merge thay đổi boundary/access/schema/mode khi chưa có decision record. Lịch sử commit là căn cứ đóng góp cá nhân.

### 4.1. Yêu cầu chung về toán học (M)

| Mã | Yêu cầu gốc cần đáp ứng | Phase chính | Bằng chứng |
|---|---|---|---|
| M1 | Xác định input, output, biến quyết định, ràng buộc và hàm mục tiêu bằng ký hiệu toán học; ánh xạ mỗi đối tượng thực tiễn sang đối tượng toán học. | 0, 3 | Đề cương, mô hình hình thức, bảng ánh xạ và ví dụ. |
| M2 | Chứng minh tính đúng thuật toán lõi bằng bất biến vòng lặp, quy nạp hoặc lập luận trao đổi; định lý trích dẫn có nguồn và đủ giả thiết. | 4 | Chứng minh T1–T6. |
| M3 | Phân tích độ phức tạp thời gian và bộ nhớ trường hợp xấu nhất; bài toán NP-khó phải nêu độ khó và hệ quả thiết kế. | 4, 8 | Phân tích tiệm cận và đối chiếu số liệu. |
| M4 | Với bài toán tối ưu, phân biệt nghiệm tối ưu đã chứng nhận và nghiệm khả thi tốt nhất; nếu dùng approximation/branch-and-bound/solver thì báo cáo LB, UB, gap, thời gian và điều kiện dừng. Với bài toán cực đại, đề cho gap = (UB − LB) / max(10^-9, |LB|); với bài toán cực tiểu thì đảo vai trò hai cận. | 4, 8 | Kết quả tối ưu/khả thi và điều kiện chứng nhận nếu áp dụng. |
| M5 | Phân biệt (a) mệnh đề đã chứng minh, (b) kết quả tính toán trên dữ liệu thử, (c) nhận định cần kiểm chứng thêm; không suy rộng dữ liệu minh họa. | 8, 9 | Báo cáo và slide. |
| M6 | Hình thức hóa ít nhất một định lý then chốt bằng Lean 4, gồm phát biểu và chứng minh, không còn sorry; T2 là ứng viên đề gợi ý. Chọn định lý khác cần giảng viên đồng ý; kiểm tra tự động trong CI. | 4, 7 | Tệp Lean và CI log. |
| M7 | Nêu cận dưới/độ khó của bài toán trung tâm và chứng minh ít nhất một kết quả, hoặc giải thích vì sao thuật toán cài đặt tối ưu tiệm cận. | 4 | Lập luận có nguồn và chứng minh. |

### 4.2. Yêu cầu chung về phần mềm (R)

| Mã | Yêu cầu gốc cần đáp ứng | Phase chính | Bằng chứng |
|---|---|---|---|
| R1 | Nhóm tự cài đặt các thuật toán trong đề; thư viện có sẵn chỉ dùng làm lời giải đối chứng hoặc thành phần ngoài lõi. | 4 | Source lõi và oracle tests. |
| R2 | Tách thư viện lõi, REST API và giao diện người dùng. | 3, 5, 6 | Sơ đồ kiến trúc và module. |
| R3 | Unit test lõi, branch coverage tối thiểu 85%; đối chứng với exhaustive/reference; property-based cho mọi bất biến M2; mutation test ít nhất một module lõi và báo cáo mutation score. | 7, 8 | Coverage, differential/property/mutation reports. |
| R4 | README cài đặt, dependency có phiên bản, script chạy lại toàn bộ thực nghiệm, seed cố định; Docker được khuyến khích. | 8, 9 | Hướng dẫn và lệnh tái lập. |
| R5 | Dữ liệu có nguồn, license và ngày truy cập; không thu thập/công bố dữ liệu cá nhân khi chưa đồng ý; dữ liệu nhạy cảm phải ẩn danh hoặc tổng hợp. | 1, 2, 8 | Dataset manifests và attribution. |
| R6 | Có UI cho người dùng cuối; xử lý input sai mà không dừng đột ngột; hiển thị kết quả kèm giải thích/trực quan hóa. | 6, 7 | Demo UI và test lỗi. |
| R7 | Sản phẩm truy cập được để demo hoặc chạy bằng một lệnh từ source. | 9 | URL/tệp cài đặt hoặc clean-run command. |
| R8 | Benchmark lặp đủ số lần, báo median/IQR, cấu hình máy, dùng profiler và có ít nhất một vòng tối ưu kèm số liệu trước/sau; phải đạt ngưỡng quy mô/thời gian của đề. | 8 | Raw data, profiler và before/after report. |
| R9 | CI tự chạy test, coverage, static type và Lean; mọi thay đổi vào main qua PR có ít nhất một thành viên khác review. | 7, 9 | Workflow, CI logs và lịch sử PR/review. |

R9 chỉ yêu cầu quy trình kỹ thuật nội bộ cho kho mã của nhóm. Không có yêu cầu mở dự án để nhận đóng góp bên ngoài.

### 4.3. Yêu cầu chức năng Đề tài 18 (F)

| Mã | Yêu cầu gốc | Phase chính | Bằng chứng |
|---|---|---|---|
| F1 | Tải và tiền xử lý OSM của một quận hoặc thành phố; xây danh sách kề có hướng; lưu dạng nhị phân gọn. | 1, 2, 3 | OSM snapshot, pipeline và compact directed adjacency. |
| F2 | Chọn điểm đi/đến trên bản đồ hoặc bằng tìm địa chỉ; hiển thị đường đi, độ dài, thời gian dự kiến. | 5, 6 | API/UI E2E. |
| F3 | Chọn ô tô, xe máy, đi bộ với quy tắc cấm và tốc độ khác nhau; tránh khu vực do người dùng khoanh vùng. | 1, 3, 5, 6, 7 | Ba profile cùng bản đầu; access/oneway/avoid-area tests. |
| F4 | Trực quan hóa vùng đỉnh đã duyệt của từng thuật toán. | 4, 6 | Search trace và UI layer. |
| F5 | Định tuyến theo giờ khởi hành với hồ sơ tốc độ giờ cao điểm. | 1, 3, 4, 5, 6 | Time-dependent weights, FIFO checks và departure-time queries. |
| F6 | Đề xuất k đường thay thế không lặp; lọc đường gần trùng. | 4, 5, 6, 7 | Yen implementation, uniqueness/overlap tests và UI. |
| F7 | Walk–bus routing trên GTFS công khai; ưu tiên thành phố Việt Nam nếu có, nếu không chọn thành phố có GTFS mở; hiển thị hành trình và các lần chuyển tuyến. | 1, 2, 3, 4, 5, 6, 7 | Feed validation, transit graph, CSA/RAPTOR và itinerary/transfer UI. |

**Quyết định F3:** ô tô, xe máy và đi bộ cùng thuộc một bản đầu; không tách phát hành theo mode. Dữ liệu access được đánh giá riêng theo từng mode. Thiếu evidence phải được ghi rõ, xử lý bằng nguồn bổ sung hoặc ghi nhận blocker/giới hạn có phê duyệt; không biến mode bắt buộc thành phần mở rộng.

**Phân biệt dataset:** Hòa Lạc là phạm vi sản phẩm/khảo sát; OSM city-wide Hà Nội/TP.HCM và DIMACS là hai bộ benchmark bắt buộc cho N2; việc dùng thêm OSM city-wide để chứng minh F1 đang được xác định tại Q8; GTFS là feed transit được chọn theo F7. Không dùng dataset này để tuyên bố đã đáp ứng dataset khác.

### 4.4. Yêu cầu thuật toán và chứng minh (T)

| Mã | Yêu cầu gốc | Phase chính | Bằng chứng |
|---|---|---|---|
| T1 | Dijkstra với priority queue; chứng minh bất biến mọi đỉnh đã cố định có nhãn bằng khoảng cách thật; phân tích O((|V|+|E|) log |V|). | 4 | Implementation, proof và tests. |
| T2 | A* với heuristic khoảng cách đường tròn lớn chia vận tốc tối đa; chứng minh heuristic nhất quán, nhất quán kéo theo chấp nhận được và A* nhất quán trả đường ngắn nhất. | 4 | Heuristic proof và tests. |
| T3 | Dijkstra hai chiều, ALT landmarks và Contraction Hierarchies; chứng minh ALT lower bound bằng bất đẳng thức tam giác và tính đúng CH query dạng lên rồi xuống trong graph có shortcut. | 4 | Implementation và proofs. |
| T4 | Time-dependent Dijkstra đúng dưới FIFO; nêu phản ví dụ khi FIFO bị vi phạm. | 4 | FIFO proof, counterexample và tests. |
| T5 | Yen k shortest loopless paths; chứng minh tính đúng và phân tích O(k|V|(|E|+|V| log |V|)). | 4 | Implementation, proof và complexity. |
| T6 | CSA hoặc RAPTOR cho earliest-arrival query; chứng minh tính đúng; đối chiếu với Dijkstra trên time-expanded graph. | 4 | Implementation, proof và differential tests. |

### 4.5. Dữ liệu và tiêu chí nghiệm thu (N)

| Mã | Ngưỡng gốc | Phase chính | Bằng chứng |
|---|---|---|---|
| N1 | Trên 10^4 truy vấn ngẫu nhiên, mọi thuật toán cho cùng độ dài đường đi với Dijkstra; báo query time và số đỉnh duyệt. | 7, 8 | Seeded query set và differential report. |
| N2 | OSM toàn thành phố Hà Nội hoặc TP.HCM và DIMACS 9th cỡ 10^6 đỉnh; CH preprocessing dưới 15 phút, median query dưới 5 ms, nhanh hơn Dijkstra một chiều ít nhất 100 lần. Đề lưu ý cần lõi C++ hoặc Rust. | 1, 2, 4, 8 | Dataset manifests và benchmark report. |
| N3 | So sánh OSRM trên cùng OSM data về route length, query time và preprocessing time; giải thích khác biệt về profile/restrictions. | 8 | OSRM comparison cùng snapshot/query set. |
| N4 | Trên 10^3 truy vấn GTFS, CSA/RAPTOR khớp Dijkstra trên time-expanded graph. | 7, 8 | GTFS query set và differential report. |

Không được hạ các ngưỡng trên hoặc ghi “đạt” nếu số đo không đạt. Trường hợp bị chặn phải báo số liệu thật, nguyên nhân và phương án; thay đổi đề chỉ khi giảng viên chấp thuận.

## 5. Phân rã và quan hệ giữa các Phase

| Phase | Trách nhiệm chính | Yêu cầu gắn với phase | Phụ thuộc |
|---|---|---|---|
| 0 | Đề cương, ma trận M/R/F/T/N, phạm vi, câu hỏi mở, phân công | M1, R2/R9 planning, toàn bộ traceability | — |
| 1 | Boundary Hòa Lạc, access evidence ba mode, OSM city-wide, DIMACS, GTFS readiness | F1/F3/F5/F7, N2/N4 inputs, R5 | Phase 0 duyệt phạm vi và nguồn |
| 2 | GIS pipeline, normalized data, compact directed adjacency, manifests | F1, R4/R5 | Phase 1 có snapshot và boundary đã xác minh |
| 3 | Node/edge model, ba road profiles, weights theo thời gian, transit model | M1, F3/F5/F7, R2 | Phase 2 có dữ liệu chuẩn hóa |
| 4 | Dijkstra, A*, bidirectional, ALT, CH, time-dependent Dijkstra, Yen, CSA/RAPTOR, proofs, Lean | T1–T6, M2/M3/M6/M7, R1 | Phase 3 có graph/profiles; dataset benchmark từ Phase 1 |
| 5 | Routing REST API cho road/transit, departure time, avoid-area và alternatives | F2/F3/F5/F6/F7, R2 | Phase 4 có thuật toán và contract dữ liệu |
| 6 | UI bản đồ, ba mode, giờ khởi hành, k routes, transit itinerary và search visualization | F2–F7, R6 | Phase 5 có API contract; có thể phác thảo sớm |
| 7 | Integration/E2E, coverage, property/mutation, CI và Lean check | R3/R9, N1/N4 correctness | Phase 4–6 có module để tích hợp |
| 8 | N1–N4, OSRM, performance, profiling và báo cáo | M3–M5, R8, N1–N4 | Phase 1 datasets và Phase 7 test harness |
| 9 | Báo cáo, source/tag, sản phẩm, video, slide, bảng phân công và khai báo AI | R4/R7, mục 1.6/1.8 | Phase 8 có kết quả thực nghiệm |
| 10 | Chỉ làm hướng mở rộng không bắt buộc sau khi M/R/F/T/N đã hoàn tất | Hub labeling, CRP, xe đạp và cải tiến ngoài rubric | Toàn bộ M/R/F/T/N đã nghiệm thu |

## 6. Câu hỏi còn mở cần xử lý trong Phase 0

> Phạm vi sản phẩm/khảo sát **đã chốt là toàn khu đô thị ĐHQGHN tại Hòa Lạc**. Không mở lại quyết định này. Các câu hỏi dưới đây chỉ liên quan dataset benchmark, dữ liệu chức năng hoặc phương pháp đánh giá.

| ID | Câu hỏi | Tác động | Người phụ trách |
|---|---|---|---|
| Q1 | Chọn OSM city-wide Hà Nội hay TP.HCM làm bộ benchmark riêng cho N2? | Khóa snapshot, nguồn và query set; không đổi phạm vi sản phẩm Hòa Lạc. | Phụ trách dữ liệu |
| Q2 | GTFS công khai nào có license/freshness/service calendar phù hợp? Ưu tiên Việt Nam; nếu không có, chọn thành phố GTFS mở khác. | Chọn dataset cho F7/N4; không mặc định feed bao phủ Hòa Lạc. | Phụ trách dữ liệu |
| Q3 | F5 dùng peak-hour speed profiles mô hình hóa hay giảng viên yêu cầu thêm nguồn traffic realtime? | Không được đánh đồng ETA estimate với realtime. | Nhóm trưởng hỏi giảng viên |
| Q4 | Những nguồn nào xác minh restriction/access cho ô tô, xe máy và đi bộ tại Hòa Lạc ngoài OSM/VNU? | Ảnh hưởng coverage F3 và tính hợp lệ của route. | Phụ trách dữ liệu |
| Q5 | Nhóm dùng T2 (ứng viên M6 đề gợi ý) hay muốn xin phép giảng viên chọn định lý khác? | Chọn khác T2 phải được giảng viên đồng ý theo mục 1.4 của đề. | Nhóm trưởng + phụ trách thuật toán |
| Q6 | Cấu hình benchmark và khả năng dùng C++/Rust cho N2? | Ảnh hưởng runtime và khả năng đạt ngưỡng CH. | Phụ trách thuật toán |
| Q7 | Các cổng/điểm test nào trong khu đô thị ĐHQGHN Hòa Lạc có thể xác minh thực địa? | Tạo acceptance fixtures có căn cứ cho sản phẩm. | Cả nhóm |
| Q8 | Với F1 ghi “OSM của một quận hoặc thành phố”, dataset toàn khu đô thị ĐHQGHN tại Hòa Lạc có được chấp nhận là phạm vi F1 không; hay cần chạy pipeline F1 trên dataset city-wide riêng? | Tránh để dataset sản phẩm Hòa Lạc bị hiểu là không đạt quy mô/loại vùng F1; không làm thay đổi địa bàn sản phẩm. | Nhóm trưởng hỏi giảng viên; phụ trách dữ liệu chuẩn bị phương án city-wide |

### 6.1. Phương án đề xuất (chưa chốt)

> Đây là **đề xuất của agent** để nhóm có phương án hành động. Không dòng nào được coi là quyết định đã chốt cho tới khi nhóm hoặc giảng viên xác nhận.

| ID | Phương án đề xuất | Owner | Thời điểm chốt | Nếu bị chặn |
|---|---|---|---|---|
| Q1 | Chọn OSM toàn thành phố Hà Nội cho N2: cùng vùng dữ liệu với Hòa Lạc, thuận lợi đối chiếu OSRM; TP.HCM là phương án dự phòng. | Nguyễn Quang Thịnh | Trước khi tải snapshot Phase 1 | Ghi rõ lý do nếu đổi sang TP.HCM; không đổi phạm vi sản phẩm |
| Q2 | Ưu tiên TUMI Hanoi GTFS (cập nhật 04/06/2024) nếu license rõ và validator đạt; nếu không, dùng feed GTFS mở của thành phố khác đã kiểm định. | Nguyễn Quang Thịnh | Phase 1, sau khi chạy validator | F7/N4 là blocker phải báo giảng viên; không chuyển sang Phase 10 |
| Q3 | Dùng peak-hour speed profile mô hình hóa, ghi rõ giả định; không gọi là traffic realtime. | Nguyễn Tuấn Thành | Trước Phase 4 | Nếu giảng viên yêu cầu realtime, ghi blocker và đề xuất nguồn dữ liệu thay thế |
| Q4 | Kết hợp OSM tags, bản đồ hiện trạng VNU và khảo sát thực địa; mọi trường hợp thiếu bằng chứng là `unknown` và fail-closed. | Nguyễn Quang Thịnh | Phase 1 | Ghi giới hạn coverage theo mode; không tự cho phép |
| Q5 | Dùng T2 (A* + heuristic khoảng cách lớn chia vận tốc tối đa) cho M6/Lean 4. | Bùi Minh Trí | Trước Phase 4 | Nếu đổi định lý, phải có đồng ý của giảng viên |
| Q6 | Benchmark trên một máy cố định, ghi cấu hình; Python làm baseline, C++20 cho hot path N2 nếu cần. | Bùi Minh Trí | Trước Phase 8 | Báo số đo thật, không hạ ngưỡng N2 |
| Q7 | Khảo sát thực địa tại Cổng 3, HT1–HT4, Nhà điều hành, Trung tâm Thông tin – Thư viện, ký túc xá và bãi đỗ xe trung tâm; lưu ảnh/ngày/người kiểm tra. | Cả nhóm | Phase 1 | Nếu không đi thực địa được, dùng nguồn tham chiếu có nhãn và giữ `unknown` |
| Q8 | Chạy pipeline F1 trên OSM Hòa Lạc cho sản phẩm và trên OSM Hà Nội city-wide cho quy mô F1 (tái dùng dataset N2); hỏi giảng viên xác nhận cách hiểu. | Nguyễn Tuấn Thành + Nguyễn Quang Thịnh | Trước Phase 2 | Nếu giảng viên yêu cầu city-wide là bắt buộc cho F1, dùng city-wide làm bằng chứng F1; sản phẩm vẫn ở Hòa Lạc |

## 7. Cổng nghiệm thu Phase 0

Phase 0 chỉ hoàn thành khi:
- [x] Đề cương GĐ1 2–3 trang có bài toán, mô hình toán sơ bộ, kiến trúc, dữ liệu và phân công. Xem [de-cuong-giai-doan-1.md](../de-cuong-giai-doan-1.md).
- [x] M1–M7 và R1–R9 đã được ánh xạ vào kế hoạch.
- [x] F1–F7, T1–T6, N1–N4 có Phase sở hữu và bằng chứng nghiệm thu.
- [x] Ba mode ô tô/xe máy/đi bộ cùng bản đầu được ghi nhất quán trong README, routing spec và phases.
- [x] F5/F6/F7 và T3–T6/N4 không bị xếp vào Phase 10.
- [x] Hòa Lạc, OSM city-wide, DIMACS và GTFS được phân biệt.
- [x] Mọi câu hỏi mở có owner và bước xử lý. Xem Mục 6.1.
- [ ] Bảng phân công ba thành viên và workflow R9 nội bộ đã thống nhất. Đã có bảng đề xuất ở Mục 4.0; chờ ba thành viên xác nhận.
- [x] README, kế hoạch tổng thể, tech stack, routing spec và từng Phase không mâu thuẫn. Đã sửa từ vựng trạng thái, đánh số mục và cây thư mục; xem Mục 10.
- [ ] Có quyết định Go/Go có điều kiện/No-Go và handoff Phase 1. Đã có đề xuất Go có điều kiện ở Mục 8; chờ nhóm ký duyệt.

## 8. Quyết định Phase 0 và Go/No-Go

### 8.1. Quyết định đề xuất

| Mã | Quyết định | Trạng thái | Căn cứ |
|---|---|---|---|
| D-10 | Dùng thống nhất bộ trạng thái dữ liệu `osm_only`, `vnu_current_map`, `independently_verified`, `field_verified`, `under_construction`, `planned_2019`, `unknown` trong toàn repo; ngừng dùng `existing_verified`/`shown_on_current_map` trong tài liệu mới. | Đề xuất, chờ nhóm duyệt | Mục 3, Phase 1 và tech stack |
| D-11 | Gán owner/reviewer theo Mục 4.0; mọi PR vào `main` cần ít nhất một thành viên khác review. | Đề xuất, chờ ba thành viên xác nhận | R9, Phase 0 0.4 |
| D-12 | Dùng các phương án Q1–Q8 ở Mục 6.1 làm mặc định làm việc cho tới khi có quyết định khác; các câu cần giảng viên xác nhận vẫn giữ trạng thái chờ. | Đề xuất, chờ nhóm/giảng viên chốt | Mục 6.1 |
| D-13 | Chưa khóa ngưỡng N1–N4 hoặc tuyên bố đạt hiệu năng khi chưa có benchmark thật; mọi thay đổi ngưỡng phải có chấp thuận của giảng viên. | Đề xuất, chờ nhóm duyệt | N1–N4, R8 |
| D-14 | Quyết định Phase 0: **Go có điều kiện** — được bắt đầu Phase 1, chưa được tuyên bố hoàn thành sản phẩm/benchmark. | Đề xuất, chờ nhóm ký duyệt | Mục 8.2 |

### 8.2. Điều kiện của Go có điều kiện

Được phép:

- Bắt đầu Phase 1: xác minh boundary, snapshot OSM Hòa Lạc và OSM city-wide, tải DIMACS, chọn/validate GTFS, kiểm kê access ba mode.
- Dùng đề cương, ma trận và quy trình trong PR này làm tài liệu làm việc.

Chưa được phép:

- Tuyên bố dữ liệu Hòa Lạc đã đủ cho cả ba mode trước kết quả Phase 1.
- Tuyên bố đạt N1–N4, đạt 15 phút/5 ms hoặc đã đối chiếu rubric khi chưa có log/benchmark.
- Bắt đầu Phase 2–4 hoặc viết engine khi Phase 1 chưa có Go.

Điều kiện chuyển sang "Hoàn thành":

1. Ba thành viên xác nhận bảng phân công và workflow R9.
2. Giảng viên trả lời các câu cần xác nhận (ít nhất Q3, Q5, Q8); nhóm chốt Q1, Q2, Q6.
3. Nhóm ký quyết định Go có điều kiện và handoff Phase 1.

### 8.3. Handoff Phase 1

- Đầu vào: [đề cương](../de-cuong-giai-doan-1.md), ma trận Mục 4, danh sách câu hỏi Mục 6.1.
- Việc đầu tiên: xác minh boundary và access; không dùng `way/923220611` như boundary chính thức.
- Không tuyên bố dữ liệu, coverage hoặc hiệu năng đã đạt trước khi có evidence.

## 9. Nguyên tắc cập nhật

1. Checklist chỉ được tick khi có output/test/evidence thật; có kế hoạch không đồng nghĩa hoàn thành.
2. File Phase là checklist công việc chi tiết; issue #6 là bảng theo dõi tổng hợp; README và kế hoạch tổng thể chỉ tóm lược quyết định, không tạo một bản requirement khác.
3. Khi đổi quyết định, cập nhật tài liệu nguồn và mọi tài liệu dẫn chiếu trong cùng PR.
4. Không chuyển yêu cầu bắt buộc sang Phase 10.
5. Ghi nguồn, ngày cập nhật và trạng thái xác minh; không biến assumption thành fact.

## 10. Nhật ký thực thi Phase 0

| Ngày | Task | Trạng thái | Evidence |
|---|---|---|---|
| 12/12/2026 | Đối chiếu PDF và đồng bộ baseline tài liệu | Hoàn thành | Đối chiếu mục 1.1–1.9 và Đề tài 18 tr. 40–41; PR #7 đã merge vào main. |
| 12/12/2026 | Tạo đề cương GĐ1, bảng phân công đề xuất, phương án Q1–Q8 và decision log | Hoàn thành bản nháp, chờ nhóm duyệt | `docs/de-cuong-giai-doan-1.md`; Mục 4.0, 6.1, 8 của file này. |
| 12/12/2026 | Rà soát và sửa mâu thuẫn tài liệu | Hoàn thành | Thống nhất từ vựng trạng thái dữ liệu trong tech stack, routing spec và khảo sát; sửa mục 8 trùng trong kế hoạch tổng thể; cập nhật cây thư mục README. |
| 12/12/2026 | Chốt Q1–Q8, phân công chính thức và Go/No-Go | Chờ nhóm và giảng viên | Còn lại: xác nhận Q3, Q5, Q8 với giảng viên; nhóm chốt Q1, Q2, Q6; ký Go có điều kiện. Tải/kiểm định dữ liệu thuộc Phase 1. |

