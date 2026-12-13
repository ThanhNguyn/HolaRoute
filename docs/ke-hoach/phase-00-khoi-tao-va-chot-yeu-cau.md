# Phase 0 — Khởi tạo và chốt yêu cầu

> **Trạng thái:** Đang thực hiện  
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
- [ ] Gán mỗi yêu cầu một Phase sở hữu, dependency, owner và bằng chứng nghiệm thu.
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
- [ ] Chọn thành phố OSM city-wide (Hà Nội hoặc TP.HCM) riêng cho benchmark N2; ghi tiêu chí chọn và tách khỏi OSM Hòa Lạc dùng cho sản phẩm/F1.
- [ ] Chốt bộ DIMACS 9th weighted road graph cần tải (ví dụ USA-road-d.FLA), nguồn tải và các file thành phần bắt buộc; việc xác minh nội dung và SHA-256 thuộc Phase 1.
- [ ] Chọn thành phố/feed GTFS công khai cho F7/N4; ưu tiên Việt Nam nếu feed phù hợp, nếu không chọn thành phố có GTFS mở khác theo đề.
- [x] Chốt checklist validate GTFS: agency, routes, trips, stop_times, stops, calendar/calendar_dates, timezone, service dates, tọa độ, license và freshness.
- [x] Chốt metadata manifest cho mọi snapshot: source URL/owner, retrieved date, data date, license, coverage, version, checksum và preprocessing record.
- [x] Chốt nguyên tắc bảo toàn raw OSM tags/source IDs; phân biệt existing, under construction, planned và unknown. Việc audit các tags/đường thực tế thuộc Phase 1.
- [x] Chốt F5 dùng departure-time/peak-hour speed profile theo mô hình có ghi rõ giả định; không gọi là traffic realtime nếu chưa có nguồn realtime được xác minh.

**Đầu ra Phase 0**
- Quyết định vai trò của từng dataset và tiêu chí chọn nguồn.
- Data acquisition/validation checklist được bàn giao cho Phase 1.
- Quy tắc provenance, license, versioning, checksum và giới hạn kết luận.

### 0.4 — Phân công nhóm và quy trình kỹ thuật nội bộ

Đây là quy trình làm việc giữa ba thành viên để đáp ứng bài tập lớn, đặc biệt R1–R4 và R9; không phải quy trình open-source.

- [ ] Chốt vai trò và bảng phân công của ba thành viên; mỗi yêu cầu có một owner chính và một người review khác.
- [ ] Lịch sử commit phải phản ánh đóng góp thực của từng người; đây cũng là căn cứ xác định điểm cá nhân.
- [ ] Làm việc trên branch; mọi thay đổi vào main đi qua PR có ít nhất một thành viên khác duyệt (R9).
- [ ] CI tự động chạy test, coverage, static type và kiểm tra Lean 4 (R9).
- [x] Kế hoạch test đáp ứng R3: branch coverage lõi tối thiểu 85%, oracle/exhaustive tests, property-based tests cho bất biến toán học và mutation test ít nhất một module lõi.
- [x] Dataset lớn không đưa tùy tiện vào Git; giữ script, manifest, license, checksum và hướng dẫn tái lập.
- [x] Không tạo CONTRIBUTING, contributor guide, community issue templates hay quy trình nhận đóng góp bên ngoài.

**Đầu ra:** Bảng phân công trong hồ sơ/README và cấu hình CI/PR nội bộ khi đến Phase 7; không cần file governance riêng.

### 0.5 — Review và nghiệm thu Phase 0

- [x] Review chéo ma trận M/R/F/T/N với PDF gốc.
- [ ] Kiểm tra README, kế hoạch tổng thể, tech stack, đặc tả định tuyến và từng file Phase không mâu thuẫn.
- [x] Kiểm tra ba mode cùng bản đầu; F5/F6/F7, T3–T6 và N4 không bị đẩy sang Phase 10.
- [ ] Chốt câu hỏi mở, owner, thời điểm cần xác nhận và phương án nếu bị chặn.
- [x] Chốt dependencies giữa Phase 1–9; Phase 10 chỉ dành cho phần thực sự tùy chọn.
- [ ] Tạo biên bản Go / Go có điều kiện / No-Go và handoff Phase 1.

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

## 4. Ma trận truy vết yêu cầu đề gốc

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

| Phase | Trách nhiệm chính | Yêu cầu gắn với phase |
|---|---|---|
| 0 | Đề cương, ma trận M/R/F/T/N, phạm vi, câu hỏi mở, phân công | M1, R2/R9 planning, toàn bộ traceability |
| 1 | Boundary Hòa Lạc, access evidence ba mode, OSM city-wide, DIMACS, GTFS readiness | F1/F3/F5/F7, N2/N4 inputs, R5 |
| 2 | GIS pipeline, normalized data, compact directed adjacency, manifests | F1, R4/R5 |
| 3 | Node/edge model, ba road profiles, weights theo thời gian, transit model | M1, F3/F5/F7, R2 |
| 4 | Dijkstra, A*, bidirectional, ALT, CH, time-dependent Dijkstra, Yen, CSA, proofs, Lean | T1–T6, M2/M3/M6/M7, R1 |
| 5 | Routing REST API cho road/transit, departure time, avoid-area và alternatives | F2/F3/F5/F6/F7, R2 |
| 6 | UI bản đồ, ba mode, giờ khởi hành, k routes, transit itinerary và search visualization | F2–F7, R6 |
| 7 | Integration/E2E, coverage, property/mutation, CI và Lean check | R3/R9, N1/N4 correctness |
| 8 | N1–N4, OSRM, performance, profiling và báo cáo | M3–M5, R8, N1–N4 |
| 9 | Báo cáo, source/tag, sản phẩm, video, slide, bảng phân công và khai báo AI | R4/R7, mục 1.6/1.8 |
| 10 | Chỉ làm hướng mở rộng không bắt buộc sau khi M/R/F/T/N đã hoàn tất | Hub labeling, CRP, xe đạp và cải tiến ngoài rubric |

## 6. Câu hỏi còn mở cần xử lý trong Phase 0

> Phạm vi sản phẩm/khảo sát **đã chốt là toàn khu đô thị ĐHQGHN tại Hòa Lạc**. Không mở lại quyết định này. Các câu hỏi dưới đây chỉ liên quan dataset benchmark, dữ liệu chức năng hoặc phương pháp đánh giá.

| ID | Câu hỏi | Tác động | Người phụ trách |
|---|---|---|---|
| Q1 | Chọn Hà Nội làm OSM city-wide baseline cho N2; TP.HCM là phương án dự phòng. | Khóa snapshot, xác minh boundary hành chính Hà Nội, cắt PBF và lưu manifest/checksum trong Phase 1. | Nguyễn Quang Thịnh |
| Q2 | Chọn World Bank Hanoi GTFS làm baseline lịch sử cho F7/N4; không coi là lịch hiện hành. | Kiểm tra license, service calendar, timezone, trips/stop_times và validator trong Phase 1; nếu không đạt thì tìm feed mở khác. | Nguyễn Quang Thịnh |
| Q3 | F5 sẽ dùng mô hình tốc độ theo giờ khởi hành như thế nào? | Chọn peak-hour speed profiles theo từng đoạn đường và từng mode; không bắt buộc traffic realtime. Khung giờ và tốc độ cụ thể phải được nghiên cứu/ghi nguồn ở Phase 1, không coi giả định là số liệu đo. | Nhóm trưởng — đã chọn phương án; chuyển xác minh dữ liệu sang Phase 1 |
| Q4 | Xác minh access hoàn toàn từ xa bằng OSM tags/IDs, văn bản công khai và xác nhận trực tuyến từ VNU/đơn vị quản lý nếu nhận được. | Không đi thực địa, không suy access từ ảnh/bản đồ; thiếu hoặc mâu thuẫn bằng chứng chính thức thì unknown/fail-closed. | Nguyễn Quang Thịnh |
| Q5 | Chọn định lý nào để hình thức hóa theo M6/Lean 4? | Chọn T2 — A* với heuristic khoảng cách đường tròn lớn chia vận tốc tối đa, đúng ứng viên đề gợi ý; không chọn định lý ngoài đề nên không cần xin phép riêng. Nhóm trưởng phối hợp phụ trách thuật toán chốt phát biểu và phạm vi chứng minh. | Nhóm trưởng + phụ trách thuật toán — chọn T2 |
| Q6 | Chốt C++20 cho native engine N2; Python giữ vai trò pipeline OSM, API và bản tham chiếu/kiểm chứng. | C++20 là lựa chọn công nghệ của nhóm; khóa hardware, tải/kiểm định dữ liệu và benchmark thực tế thuộc Phase 1/8. | Nhóm trưởng chốt lựa chọn; Bùi Minh Trí phụ trách review thiết kế benchmark và thuật toán |
| Q7 | Có thể xác định những cổng/POI/cặp điểm test nào từ bản đồ VNU, OSM và nguồn công khai trực tuyến? | Tạo acceptance fixtures có nguồn và tọa độ truy nguyên được; không yêu cầu đi thực địa. | Cả nhóm |
| Q8 | F1 ghi “OSM của một quận hoặc thành phố”: có nên chạy pipeline F1 trên OSM Hà Nội city-wide, đồng thời giữ Hòa Lạc làm dữ liệu sản phẩm? | Chọn OSM Hà Nội city-wide cho pipeline F1; đề xuất đồng bộ Q1/N2 để tái sử dụng cùng snapshot. Giữ dữ liệu, manifest và kết quả F1/N2 tách biệt; không đổi phạm vi sản phẩm Hòa Lạc. | Nhóm trưởng — chọn Hà Nội cho F1; phối hợp Thịnh đồng bộ Q1/N2 |



### Ghi nhận nghiên cứu Q1, Q2, Q4 của Nguyễn Quang Thịnh

**Trạng thái:** đây là nghiên cứu và baseline đề xuất để triển khai; không có nghĩa snapshot OSM/GTFS đã được tải hoặc kiểm chứng, hay quyền access tại từng tuyến đã được xác nhận. Những việc đó vẫn thuộc Phase 1.

- **Q1 — OSM Hà Nội city-wide:** Geofabrik Vietnam (https://download.geofabrik.de/asia/vietnam.html) là nguồn PBF cấp quốc gia, không phải city extract. Lần rà soát ngày 12/12/2026 ghi nhận \`vietnam-261211.osm.pbf\` (extract 11/12/2026) và PBF \`latest\` cập nhật hằng ngày; trang ghi license ODbL 1.0 và lưu ý extract không chứa username/user ID/changeset ID. Chọn Hà Nội vì cùng vùng với sản phẩm Hòa Lạc và thuận lợi đối chiếu/tái lập; Phase 1 phải khóa một snapshot cụ thể rồi cắt theo boundary hành chính có nguồn/ngày và buffer giải thích được. TP.HCM là phương án dự phòng. Chưa có phép đo graph để kết luận thành phố nào lớn hơn hoặc benchmark nhanh hơn.

- **Q2 — GTFS Hà Nội:** World Bank Data Catalog (https://datacatalog.worldbank.org/search/dataset/0038236/hanoi-vietnam-general-transit-feed-specification-gtfs) cung cấp ba gói AM/MD/PM; từng gói ghi Last Updated 12/06/2020, license CC BY 4.0; metadata catalog ghi cập nhật 19/01/2023. TUMI Hanoi (https://hub.tumidata.org/dataset/gtfs-hanoi) được ghi nhận cập nhật 04/06/2024 nhưng lần truy cập trực tiếp trong lượt rà soát lỗi transport và license chưa rõ. Vì vậy chọn World Bank làm baseline có license minh bạch hơn cho benchmark lịch sử, **không phải bằng chứng lịch xe hiện hành**. Phase 1 phải kiểm tra calendar/service dates, timezone, trips/stop_times và ngày phục vụ; nếu feed không phù hợp mục đích hoặc cần lịch hiện hành thì thay bằng feed mở khác có license rõ. Danh mục dữ liệu mở Sở Xây dựng Hà Nội (https://soxaydung.hanoi.gov.vn/vi-vn/tin/du-lieu-mo/681729-712696-314575) trả 404 khi rà soát; không coi danh mục này là GTFS trước khi lấy được file và xác minh.

- **Q4 — access tại Hòa Lạc:** trang VNU về QG-HN02 (https://vnu.edu.vn/co-so-hoa-lac/cac-du-an-thanh-phan/2-ha-tang-ky-thuat-chung-qg-hn02) mô tả hạ tầng/dự án và trạng thái thi công lịch sử, không xác nhận quyền đi tại từng đoạn hiện nay. Tin VNU ngày 01/04/2026 (https://vnu.edu.vn/dhqghn-day-nhanh-hoan-thien-ha-tang-giao-thong-co-so-vat-chat-tai-hoa-lac-phuc-vu-gan-20000-sinh-vien-nam-hoc-2026-2027-post39628.html) ghi nhận chương trình khoảng 500 xe đạp điện và dùng thử nội khu 01–15/04/2026; điều đó không xác nhận quyền xe máy/ô tô hoặc quyền đi trên toàn bộ đường. OSM access wiki (https://wiki.openstreetmap.org/wiki/Key:access) dùng để diễn giải tags, không phải căn cứ pháp lý hay ground truth. Phase 1 cần đối chiếu quy định pháp luật hiện hành trên CSDL văn bản Chính phủ (https://vanban.chinhphu.vn/) với biển báo tại chỗ và xin xác nhận bằng văn bản từ VNU/đơn vị quản lý; quy định chung không thay thế nội quy nội khu.

**Phương pháp Q4 — online-only:** lập hồ sơ theo segment × direction × mode (foot, motorcycle, motorcar) × time/condition; giữ raw OSM tags/IDs và phân loại allowed/prohibited/conditional/unknown kèm URL, cơ quan phát hành, ngày văn bản/ngày truy cập và phạm vi áp dụng. Ưu tiên văn bản pháp luật/công khai của VNU hoặc đơn vị quản lý; dùng OSM tags để xác định trạng thái dữ liệu, không coi wiki OSM là căn cứ pháp lý. Ảnh vệ tinh/Street View/bản đồ chỉ hỗ trợ nhận diện hình học, công trình, cổng hoặc dấu hiệu nhìn thấy được; không chứng minh quyền lưu thông, biển báo hiện hành hay giờ mở cổng. Không đi thực địa, không yêu cầu ảnh/biên bản tại chỗ. Nếu không có văn bản công khai đủ rõ hoặc xác nhận trực tuyến từ đơn vị quản lý, giữ `unknown`, không tự sửa raw OSM và không đưa cạnh vào profile được phép.

### Ghi nhận phần thuật toán của Bùi Minh Trí — Q5, Q6 và rà soát T1–T6

> **Trạng thái:** đây là quyết định/đề xuất thiết kế ở Phase 0. Chưa có benchmark thực tế, code thuật toán hay Lean proof được nghiệm thu. Các định nghĩa bên dưới là cách diễn giải ngắn để nhóm thống nhất cách hiểu, không thay thế phát biểu toán học và chứng minh ở Phase 4.

#### Q5 — M6/Lean 4: giữ T2, không đổi sang định lý khác

- **Lựa chọn của nhóm trưởng:** giữ T2 — tính nhất quán của heuristic A*. Đây là định lý được đề gốc gợi ý, nên nhóm không cần xin phép chỉ để chọn T2.
- **Trí cần phối hợp với Thành:** chốt phát biểu theorem, giả thiết và ranh giới phần sẽ hình thức hóa. Phải nói rõ graph có hướng/hữu hạn, trọng số không âm, heuristic tại đích bằng 0 và điều kiện nhất quán trên mọi cạnh hợp lệ.
- **Heuristic theo objective:**
  - Ngắn nhất: dùng khoảng cách đường chim bay từ đỉnh hiện tại tới đích làm cận dưới theo đơn vị mét.
  - Nhanh nhất: dùng khoảng cách đường chim bay chia cho vận tốc tối đa hợp lệ của mode đang xét; kết quả phải cùng đơn vị thời gian với trọng số cạnh.
  - Vận tốc tối đa phải là cận trên có căn cứ của mô hình tốc độ, không được lấy một con số thấp hơn tốc độ cạnh thực tế. Nếu Phase 1 chưa tìm được cận trên bảo vệ được, dùng heuristic 0 (tức Dijkstra) cho objective thời gian thay vì bịa tốc độ.
- **Điều kiện consistency cần kiểm tra:** với mọi cạnh có hướng u → v, phải có h(u) ≤ w(u,v) + h(v), và h(goal) = 0. Không dùng nguyên công thức chia vận tốc cho objective ngắn nhất.
- **Phạm vi chứng minh Lean được khuyến nghị:** hình thức hóa bổ đề tổng quát trên đồ thị hữu hạn: nếu h(goal)=0 và với mọi cạnh u→v có h(u)≤w(u,v)+h(v), thì h là lower bound của chi phí mọi đường từ u tới goal (cộng dồn bất đẳng thức theo đường đi). Dùng bổ đề đó trong lập luận A* tối ưu dưới các giả thiết đã nêu. Không cần biến việc tính Haversine/trigonometry thành mục tiêu Lean riêng; phần triển khai số học được kiểm tra bằng property tests và ràng buộc edge-cost.
- **Cách hiểu nhanh:** heuristic là “ước lượng phần chi phí còn lại”. Admissible nghĩa là không bao giờ đoán cao hơn chi phí tối ưu thật; consistent nghĩa là đi qua một cạnh không làm ước lượng giảm nhiều hơn chi phí cạnh đó. Consistency cùng h(goal)=0 giúp bảo đảm admissibility và cho phép A* dùng quy tắc dừng đúng.

**Câu hỏi cần giảng viên xác nhận về M6 (chưa hỏi):**

> Nếu nhóm giữ T2, việc dùng Lean 4 để hình thức hóa bổ đề “heuristic nhất quán ⇒ heuristic chấp nhận được” và dùng bổ đề đó trong chứng minh A* tối ưu có đáp ứng M6 không, hay giảng viên yêu cầu hình thức hóa toàn bộ định lý A* trả về đường đi tối ưu?

**Trả lời của giảng viên:** [để nhóm trưởng cập nhật sau khi hỏi]. Không hỏi xin đổi định lý; chỉ hỏi độ sâu Lean 4 mà rubric mong đợi.

#### Q6 — N2: chọn C++20 cho lõi benchmark, Python giữ vai trò pipeline/reference

- **Quyết định của nhóm:** dùng Python cho pipeline OSM, API và bản cài đặt tham chiếu/kiểm chứng; chốt C++20 cho native engine N2, tập trung vào Dijkstra một chiều làm baseline, ALT và CH. Không cần viết lại toàn bộ T1–T6 bằng C++20; giữ Python implementations làm reference/verification layer.
- **Lý do chọn C++20:** đây là ngôn ngữ native được chọn cho N2 theo hướng tech stack của nhóm và nằm trong lựa chọn công nghệ mà đề bài cho phép. Đây là quyết định kiến trúc, không phải kết luận rằng C++ luôn nhanh hơn Rust. Rust không thuộc baseline hiện tại; chỉ xem xét lại nếu xuất hiện blocker kỹ thuật/khả năng duy trì nghiêm trọng và nhóm có bằng chứng cho một quyết định mới.
- **Tích hợp:** C++20 + CMake; dùng pybind11 khi cần gọi native engine từ Python. Benchmark N2 chạy bằng harness native để không cộng thời gian HTTP/API hoặc overhead không thuộc thuật toán vào query latency.
- **Cách so sánh công bằng:** Dijkstra một chiều và CH phải chạy cùng ngôn ngữ, compiler, build mode, máy, graph snapshot, query set và số luồng. Cùng kiểm tra route cost; đo preprocessing tách khỏi query. Ghi số lần chạy, warm-up, median, IQR và p95; đồng thời ghi memory, index size và số đỉnh/cạnh đã duyệt.
- **Căn cứ dataset:** trang tải chính thức DIMACS 9th liệt kê FLA với 1,070,376 nodes và 2,712,798 arcs, có graph trọng số theo physical distance và travel time cùng file tọa độ; đây là cơ sở phù hợp với quy mô N2 khoảng 10^6 đỉnh. Trang DIMACS cũng cảnh báo dữ liệu có lỗi/gap ở highway và bridge, vì vậy FLA chỉ dùng benchmark thuật toán, không dùng làm ground truth bản đồ. Không thay bằng KONECT `dimacs9-FLA` vì mirror ghi số cạnh khác (2,687,902) và metadata unweighted; phải lấy đúng bộ weighted từ nguồn DIMACS chính thức.
- **Cấu hình máy:** không điền placeholder hoặc tự giả định CPU/RAM/OS ở Phase 0. Phase 1/8 ghi chính xác máy chạy, số nhân, RAM, OS, compiler/version và build flags trước khi benchmark.
- **Dataset và ngưỡng:** kiểm tra riêng OSM Hà Nội city-wide và DIMACS 9th weighted FLA cho N2; Hòa Lạc vẫn là graph sản phẩm, không thay thế benchmark. Ngưỡng của đề là CH preprocessing dưới 15 phút, median query dưới 5 ms và nhanh hơn Dijkstra một chiều ít nhất 100 lần. Đây là target cần đo, không phải kết quả đã đạt.

**Trạng thái Q6:** đã chốt C++20 cho native engine N2. Phase 0 chốt kiến trúc và phương pháp benchmark; việc khóa hardware, tải/kiểm định dataset, chạy benchmark và báo cáo số đo thuộc Phase 1/8. Trí phụ trách review kỹ thuật và triển khai các đầu việc thuật toán được phân công; không cần mở lại lựa chọn ngôn ngữ nếu chưa có blocker kèm bằng chứng.

#### Rà soát T1–T6 — cách hiểu và điểm kiểm chứng

| Mã | Cách hiểu nhanh của nhóm | Điểm Trí phải bảo đảm khi review/triển khai |
|---|---|---|
| **T1 — Dijkstra** | Tìm đường bằng cách luôn mở rộng đỉnh đang có tổng chi phí tạm thời nhỏ nhất; đây là chuẩn đối chiếu cho thuật toán đường bộ. | Trọng số không âm; dùng priority queue; chứng minh khi một đỉnh được cố định thì nhãn của nó là tối ưu; xử lý stale heap entries và no-path. |
| **T2 — A\*** | Giống Dijkstra nhưng ưu tiên đỉnh có g-score cộng ước lượng chi phí còn lại h-score. | Chứng minh heuristic đúng đơn vị, admissible/consistent theo objective; so sánh cost với Dijkstra. |
| **T3 — Bidirectional Dijkstra, ALT, CH** | Bidirectional Dijkstra tìm từ hai đầu; ALT dùng khoảng cách tới landmark để tạo cận dưới; CH rút gọn graph trước bằng shortcut để query nhanh hơn. | Đồ thị có hướng phải xử lý reverse edges đúng; ALT cần khoảng cách landmark theo cả chiều đi/đến; CH phải chứng minh shortcut bảo toàn shortest path và query dạng đi lên rồi đi xuống. |
| **T4 — Time-dependent Dijkstra** | Chi phí đi qua cạnh thay đổi theo thời điểm tới cạnh đó; thuật toán tính thời gian đến kế tiếp thay vì cộng một trọng số cố định. | Kiểm tra FIFO: rời một cạnh muộn hơn không được đến đầu kia sớm hơn. Nếu vi phạm FIFO, không được tuyên bố Dijkstra label-setting vẫn đúng. |
| **T5 — Yen k shortest loopless paths** | Tìm lần lượt k tuyến ngắn nhất không lặp đỉnh; mỗi tuyến mới được tạo từ phần đường chung và một nhánh thay thế. | Chứng minh loopless và thứ tự chi phí; lọc tuyến gần trùng là bước F6 riêng sau khi sinh k tuyến, không đồng nhất với điều kiện loopless. |
| **T6 — CSA** | Thuật toán tìm hành trình xe buýt đến sớm nhất dựa trên lịch chuyến và thời gian chuyển tuyến. | **Nhóm chọn CSA** cho bản đầu: sắp các connection theo giờ khởi hành rồi quét để cập nhật khả năng đến sớm nhất; đối chiếu với Dijkstra trên time-expanded graph. Chỉ tự cài CSA; không triển khai RAPTOR song song trong baseline.

**Kết luận review:** T1–T6 đều là yêu cầu bắt buộc của đề. Bảng này thống nhất cách hiểu và các điểm cần chứng minh/test; không đánh dấu thuật toán nào đã được cài xong. Quyết định thiết kế hiện tại của nhóm là giữ T2 cho M6, dùng C++20 cho native engine N2 và dùng CSA cho T6. Trí review giả thiết T2, kế hoạch benchmark và các điểm kiểm chứng T1–T6; không cần hỏi giảng viên để chọn lại thuật toán. Câu hỏi dành cho giảng viên chỉ còn là độ sâu Lean 4 cần hình thức hóa cho M6.

### Quyết định của nhóm trưởng cho Q3, Q5 và Q8

- **Q3 — F5: chọn peak-hour speed profiles, không bắt buộc realtime.** Mỗi đoạn đường có hồ sơ tốc độ phụ thuộc giờ khởi hành và tách theo ô tô, xe máy, đi bộ. Khung giờ nghiên cứu ban đầu là 06:30–09:00, 09:00–15:30 và 15:30–18:30; đây là các khoảng giả thuyết để nghiên cứu, không phải số liệu lưu lượng/tốc độ đã đo. Ưu tiên tìm nguồn công khai hoặc dữ liệu lịch sử từ xa; nếu thiếu dữ liệu, mọi hệ số mô phỏng phải được ghi rõ là giả định, không tự nhận là dữ liệu thực tế. Không dùng tốc độ ô tô cho xe máy/đi bộ; không áp hệ số giảm tốc tùy tiện cho đi bộ khi chưa có bằng chứng. Kiểm tra FIFO theo yêu cầu T4.
- **Q5 — M6/T2: chọn T2 — A*.** Hình thức hóa heuristic `h(v) = d_haversine(v, goal) / v_max` cho objective thời gian; chứng minh tính nhất quán, tính chấp nhận được và tính tối ưu của A* theo giả thiết của đề. Không mặc định dùng nguyên heuristic này cho objective ngắn nhất theo khoảng cách; objective đó cần heuristic/chi phí phù hợp riêng. Chọn T2 vì đây là ứng viên đề gợi ý, tránh phát sinh yêu cầu xin phép khi chọn định lý khác. Phát triển chứng minh và Lean 4 thuộc Phase 4.
- **Q8 — F1: chọn OSM Hà Nội city-wide.** Giữ OSM Hòa Lạc làm dữ liệu sản phẩm/khảo sát; chạy pipeline F1 thêm trên snapshot Hà Nội city-wide. Đề xuất dùng cùng snapshot cho N2 để tránh thu thập hai bộ city-wide trùng vai trò; Thịnh xác minh và đồng bộ lựa chọn này với Q1. Manifest và bằng chứng F1/N2 vẫn tách riêng, không trộn graph Hòa Lạc với graph benchmark.
- **Ranh giới Phase:** Phase 0 chỉ ghi quyết định và tiêu chí. Việc truy xuất/kiểm tra dữ liệu OSM, tìm dữ liệu tốc độ, xác minh license/coverage thuộc Phase 1; triển khai A* và chứng minh Lean thuộc Phase 4.
- **Trạng thái:** Q3 đã có phương án thiết kế; Q5 đã chọn T2 và cần thống nhất chi tiết với Trí; Q8 đã chọn hướng Hà Nội và cần đồng bộ Q1 với Thịnh. Nhóm làm việc online-only, không có bước khảo sát thực địa; dữ liệu không đủ bằng chứng từ xa phải giữ `unknown`. Các quyết định này không có nghĩa dữ liệu đã được tải/kiểm định hoặc thuật toán đã được triển khai.


## 7. Cổng nghiệm thu Phase 0

Phase 0 chỉ hoàn thành khi:
- [ ] Đề cương GĐ1 2–3 trang có bài toán, mô hình toán sơ bộ, kiến trúc, dữ liệu và phân công.
- [x] M1–M7 và R1–R9 đã được ánh xạ vào kế hoạch.
- [x] F1–F7, T1–T6, N1–N4 có Phase sở hữu và bằng chứng nghiệm thu.
- [x] Ba mode ô tô/xe máy/đi bộ cùng bản đầu được ghi nhất quán trong README, routing spec và phases.
- [x] F5/F6/F7 và T3–T6/N4 không bị xếp vào Phase 10.
- [x] Hòa Lạc, OSM city-wide, DIMACS và GTFS được phân biệt.
- [ ] Mọi câu hỏi mở có owner và bước xử lý.
- [ ] Bảng phân công ba thành viên và workflow R9 nội bộ đã thống nhất.
- [ ] README, kế hoạch tổng thể, tech stack, routing spec và từng Phase không mâu thuẫn.
- [ ] Có quyết định Go/Go có điều kiện/No-Go và handoff Phase 1.

## 8. Nguyên tắc cập nhật

1. Checklist chỉ được tick khi có output/test/evidence thật; có kế hoạch không đồng nghĩa hoàn thành.
2. File Phase là checklist công việc chi tiết; issue #6 là bảng theo dõi tổng hợp; README và kế hoạch tổng thể chỉ tóm lược quyết định, không tạo một bản requirement khác.
3. Khi đổi quyết định, cập nhật tài liệu nguồn và mọi tài liệu dẫn chiếu trong cùng PR.
4. Không chuyển yêu cầu bắt buộc sang Phase 10.
5. Ghi nguồn, ngày cập nhật và trạng thái xác minh; không biến assumption thành fact.

## 9. Nhật ký thực thi Phase 0

| Ngày | Task | Trạng thái | Evidence |
|---|---|---|---|
| 12/12/2026 | Đối chiếu PDF và đồng bộ baseline tài liệu | Hoàn thành | Đối chiếu mục 1.1–1.9 và Đề tài 18 tr. 40–41; PR #7 đã merge vào main. |
| 12/12/2026 | Rà soát và sửa các mâu thuẫn còn lại sau đồng bộ | Đang thực hiện — 27/43 mục đã có evidence; 16 mục còn mở | Còn lại: đề cương GĐ1; chốt Q1–Q8; phân công 3 thành viên và owner/reviewer; rà soát đồng bộ tài liệu; Go/No-Go và bàn giao Phase 1. Tải/kiểm định dữ liệu thuộc Phase 1. |
| 12/12/2026 | Nhóm trưởng đề xuất chốt Q3/Q5/Q8 | Có quyết định thiết kế; còn bước phối hợp Q1/Q5 với Thịnh/Trí và xác minh dữ liệu ở phase tương ứng | Q3: peak-hour profiles, không bắt buộc realtime; Q5: T2/A* cho Lean 4; Q8: OSM Hà Nội city-wide cho F1, đề xuất dùng chung snapshot N2; Hòa Lạc vẫn là phạm vi sản phẩm. |

