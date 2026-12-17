# Phase 0 — Khởi tạo và chốt yêu cầu

> **Trạng thái:** Hoàn thành (Go có điều kiện — bàn giao sang Phase 1)  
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
- [x] Gán mỗi yêu cầu một Phase sở hữu, dependency, owner và bằng chứng nghiệm thu (xem [Đề cương GĐ1](../de-cuong-giai-doan-1.md#5-bảng-phân-công-nhóm-và-quy-trình-r9)).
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
- [x] Chọn thành phố OSM city-wide (Hà Nội; TP.HCM dự phòng) riêng cho benchmark N2 và pipeline F1 bổ sung; tách khỏi OSM Hòa Lạc dùng cho sản phẩm.
- [x] Chốt bộ DIMACS 9th weighted road graph (`USA-road-d.FLA.gr.gz`, `-t`, `-co`), nguồn tải chính thức; việc xác minh nội dung và SHA-256 thuộc Phase 1.
- [x] Chọn feed GTFS công khai cho F7/N4: World Bank Hanoi GTFS (snapshot lịch sử, CC BY 4.0); nếu validator/calendar không đạt sẽ thay bằng feed mở khác ở Phase 1.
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

- [x] Chốt vai trò và bảng phân công của ba thành viên ([Đề cương GĐ1](../de-cuong-giai-doan-1.md#5-bảng-phân-công-nhóm-và-quy-trình-r9)); Thành là reviewer chính cho phần của Thịnh và Trí, Thịnh/Trí review PR của Thành.
- [ ] Lịch sử commit phải phản ánh đóng góp thực của từng người; đây cũng là căn cứ xác định điểm cá nhân *(theo dõi xuyên suốt Phase 1–9)*.
- [x] Chốt quy trình làm việc trên branch; mọi thay đổi vào `main` đi qua PR có ít nhất một thành viên khác duyệt (R9).
- [ ] CI tự động chạy test, coverage, static type và kiểm tra Lean 4 (R9) *(dựng khi bắt đầu code ở Phase 4/7)*.
- [x] Kế hoạch test đáp ứng R3: branch coverage lõi tối thiểu 85%, oracle/exhaustive tests, property-based tests cho bất biến toán học và mutation test ít nhất một module lõi.
- [x] Dataset lớn không đưa tùy tiện vào Git; giữ script, manifest, license, checksum và hướng dẫn tái lập.
- [x] Không tạo CONTRIBUTING, contributor guide, community issue templates hay quy trình nhận đóng góp bên ngoài.

**Đầu ra:** Bảng phân công trong hồ sơ/README và cấu hình CI/PR nội bộ khi đến Phase 7; không cần file governance riêng.

### 0.5 — Review và nghiệm thu Phase 0

- [x] Review chéo ma trận M/R/F/T/N với PDF gốc.
- [x] Kiểm tra README, kế hoạch tổng thể, tech stack, đặc tả định tuyến và từng file Phase không mâu thuẫn.
- [x] Kiểm tra ba mode cùng bản đầu; F5/F6/F7, T3–T6 và N4 không bị đẩy sang Phase 10.
- [x] Chốt câu hỏi mở Q1–Q8, owner, phương án chuẩn và bước xử lý ở Phase 1.
- [x] Chốt dependencies giữa Phase 1–9; Phase 10 chỉ dành cho phần thực sự tùy chọn.
- [x] Tạo biên bản Go có điều kiện và handoff Phase 1.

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
| Q5 | Chọn định lý nào để hình thức hóa theo M6/Lean 4? | Giữ T2 — A* (ứng viên đề gợi ý). Chốt phương án chuẩn: formalize lemma `consistent heuristic ⇒ admissible` và dùng lemma này trong proof A* optimality trên đồ thị hữu hạn có hướng trọng số không âm (không còn `sorry`); mở rộng thêm nếu giảng viên yêu cầu. | Trí (owner), Thành (review) — đã chốt |
| Q6 | Chốt C++20 cho native engine N2; Python giữ vai trò pipeline OSM, API và bản tham chiếu/kiểm chứng. | C++20 là lựa chọn công nghệ của nhóm; khóa hardware, tải/kiểm định dữ liệu và benchmark thực tế thuộc Phase 1/8. | Nhóm trưởng — đã chốt và hoàn tất review thiết kế |
| Q7 | Có thể xác định những cổng/POI/cặp điểm test nào từ bản đồ VNU, OSM và nguồn công khai trực tuyến? | Tạo acceptance fixtures có nguồn và tọa độ truy nguyên được; không yêu cầu đi thực địa. | Cả nhóm |
| Q8 | F1 ghi “OSM của một quận hoặc thành phố”: có nên chạy pipeline F1 trên OSM Hà Nội city-wide, đồng thời giữ Hòa Lạc làm dữ liệu sản phẩm? | Chọn OSM Hà Nội city-wide cho pipeline F1; đề xuất đồng bộ Q1/N2 để tái sử dụng cùng snapshot. Giữ dữ liệu, manifest và kết quả F1/N2 tách biệt; không đổi phạm vi sản phẩm Hòa Lạc. | Nhóm trưởng — chọn Hà Nội cho F1; phối hợp Thịnh đồng bộ Q1/N2 |



### Ghi nhận nghiên cứu Q1, Q2, Q4 của Nguyễn Quang Thịnh

**Trạng thái:** đây là nghiên cứu và baseline đề xuất để triển khai; không có nghĩa snapshot OSM/GTFS đã được tải hoặc kiểm chứng, hay quyền access tại từng tuyến đã được xác nhận. Những việc đó vẫn thuộc Phase 1.

- **Q1 — OSM Hà Nội city-wide:** Geofabrik Vietnam (https://download.geofabrik.de/asia/vietnam.html) là nguồn PBF cấp quốc gia, không phải city extract. Lần rà soát ngày 12/12/2026 ghi nhận \`vietnam-261211.osm.pbf\` (extract 11/12/2026) và PBF \`latest\` cập nhật hằng ngày; trang ghi license ODbL 1.0 và lưu ý extract không chứa username/user ID/changeset ID. Chọn Hà Nội vì cùng vùng với sản phẩm Hòa Lạc và thuận lợi đối chiếu/tái lập; Phase 1 phải khóa một snapshot cụ thể rồi cắt theo boundary hành chính có nguồn/ngày và buffer giải thích được. TP.HCM là phương án dự phòng. Chưa có phép đo graph để kết luận thành phố nào lớn hơn hoặc benchmark nhanh hơn. **Cập nhật 16/12/2026 (Phase 2):** đã khóa snapshot `data/raw/vietnam-261214.osm.pbf` và cắt `data/processed/osm/hanoi-citywide.osm.pbf` theo boundary relation `1903516`; không dùng bbox và chưa thêm buffer (ghi rõ trong manifest `data/manifests/osm-hanoi-citywide.json`).

- **Q2 — GTFS Hà Nội:** World Bank Data Catalog (https://datacatalog.worldbank.org/search/dataset/0038236/hanoi-vietnam-general-transit-feed-specification-gtfs) cung cấp ba gói AM/MD/PM; từng gói ghi Last Updated 12/06/2020, license CC BY 4.0; metadata catalog ghi cập nhật 19/01/2023. TUMI Hanoi (https://hub.tumidata.org/dataset/gtfs-hanoi) được ghi nhận cập nhật 04/06/2024 nhưng lần truy cập trực tiếp trong lượt rà soát lỗi transport và license chưa rõ. Vì vậy chọn World Bank làm baseline có license minh bạch hơn cho benchmark lịch sử, **không phải bằng chứng lịch xe hiện hành**. Phase 1 phải kiểm tra calendar/service dates, timezone, trips/stop_times và ngày phục vụ; nếu feed không phù hợp mục đích hoặc cần lịch hiện hành thì thay bằng feed mở khác có license rõ. Danh mục dữ liệu mở Sở Xây dựng Hà Nội (https://soxaydung.hanoi.gov.vn/vi-vn/tin/du-lieu-mo/681729-712696-314575) trả 404 khi rà soát; không coi danh mục này là GTFS trước khi lấy được file và xác minh.

- **Q4 — access tại Hòa Lạc:** trang VNU về QG-HN02 (https://vnu.edu.vn/co-so-hoa-lac/cac-du-an-thanh-phan/2-ha-tang-ky-thuat-chung-qg-hn02) mô tả hạ tầng/dự án và trạng thái thi công lịch sử, không xác nhận quyền đi tại từng đoạn hiện nay. Tin VNU ngày 01/04/2026 (https://vnu.edu.vn/dhqghn-day-nhanh-hoan-thien-ha-tang-giao-thong-co-so-vat-chat-tai-hoa-lac-phuc-vu-gan-20000-sinh-vien-nam-hoc-2026-2027-post39628.html) ghi nhận chương trình khoảng 500 xe đạp điện và dùng thử nội khu 01–15/04/2026; điều đó không xác nhận quyền xe máy/ô tô hoặc quyền đi trên toàn bộ đường. OSM access wiki (https://wiki.openstreetmap.org/wiki/Key:access) dùng để diễn giải tags, không phải căn cứ pháp lý hay ground truth. Phase 1 cần đối chiếu quy định pháp luật hiện hành trên CSDL văn bản Chính phủ (https://vanban.chinhphu.vn/) với biển báo tại chỗ và xin xác nhận bằng văn bản từ VNU/đơn vị quản lý; quy định chung không thay thế nội quy nội khu.

**Phương pháp Q4 — online-only:** lập hồ sơ theo segment × direction × mode (foot, motorcycle, motorcar) × time/condition; giữ raw OSM tags/IDs và phân loại allowed/prohibited/conditional/unknown kèm URL, cơ quan phát hành, ngày văn bản/ngày truy cập và phạm vi áp dụng. Ưu tiên văn bản pháp luật/công khai của VNU hoặc đơn vị quản lý; dùng OSM tags để xác định trạng thái dữ liệu, không coi wiki OSM là căn cứ pháp lý. Ảnh vệ tinh/Street View/bản đồ chỉ hỗ trợ nhận diện hình học, công trình, cổng hoặc dấu hiệu nhìn thấy được; không chứng minh quyền lưu thông, biển báo hiện hành hay giờ mở cổng. Không đi thực địa, không yêu cầu ảnh/biên bản tại chỗ. Nếu không có văn bản công khai đủ rõ hoặc xác nhận trực tuyến từ đơn vị quản lý, giữ `unknown`, không tự sửa raw OSM và không đưa cạnh vào profile được phép.

### Review kỹ thuật T1–T6, Q5 và Q6

> **Trạng thái review:** đã review thiết kế và tài liệu Phase 0 bằng nguồn thuật toán công khai. Đây là review thiết kế, không phải nghiệm thu code, proof Lean, dữ liệu hay benchmark. Không cần chờ review riêng của Trí để đóng Phase 0; các đầu việc triển khai vẫn thuộc Phase 4/8.

#### Q5 — M6/Lean 4: giữ T2 (A*)

- **Quyết định:** giữ T2 — tính nhất quán của heuristic A*. Đây là ứng viên được đề gốc gợi ý; câu hỏi với giảng viên chỉ còn là độ sâu Lean 4 mà rubric yêu cầu, không phải xin đổi định lý.
- **Giả thiết theorem:** đồ thị hữu hạn, có hướng; edge cost không âm; h(goal)=0; với mọi cạnh có hướng u→v, h(u) ≤ w(u,v)+h(v). Cộng dồn bất đẳng thức dọc theo bất kỳ đường u→goal cho thấy h(u) không vượt quá cost của đường đó, do đó h là lower bound của shortest-path cost (admissible).
- **Shortest-distance objective:** dùng khoảng cách địa lý đường chim bay làm heuristic theo mét, chỉ khi mỗi edge length trong graph không nhỏ hơn khoảng cách địa lý giữa hai endpoint tương ứng. Với edge length lấy từ hình học đường, kiểm tra invariant này trên graph đã build; nếu không đảm bảo, dùng h=0 hoặc lower bound khác đã chứng minh.
- **Fastest-time objective:** dùng khoảng cách địa lý / v_max theo đúng đơn vị thời gian, chỉ khi v_max là cận trên của mọi tốc độ cạnh và mọi khung giờ trong model của mode đó, đồng thời edge travel time ≥ edge geometric length / v_max. Nếu không xác lập được cận trên có căn cứ, dùng h=0; không tự đặt tốc độ.
- **Time-dependent profiles:** heuristic cho fastest phải là lower bound hợp lệ trên mọi thời điểm khởi hành; không lấy một tốc độ trung bình/giờ cao điểm làm v_max. FIFO của edge arrival function vẫn phải được kiểm tra riêng ở T4.
- **Lean 4 scope đề xuất:** formalize lemma consistency ⇒ admissibility trên finite directed graph, sau đó dùng lemma trong proof A* optimality theo giả thiết của implementation. Không bắt Lean formalize Haversine/trigonometry; kiểm tra tính hợp lệ của heuristic triển khai bằng property tests trên graph snapshots. Nếu giảng viên yêu cầu full A* theorem trong Lean, mở rộng ở Phase 4.
- **Review verdict:** lựa chọn T2 hợp lý; heuristic distance/time cần giữ các điều kiện trên, không được ghi công thức như đúng vô điều kiện.

**Câu hỏi duy nhất cần giảng viên xác nhận về M6:**

> Lean 4 formalize lemma “consistent heuristic ⇒ admissible” và dùng lemma này trong proof A* optimality có đáp ứng M6 không, hay rubric yêu cầu formalize toàn bộ theorem A* trả về shortest path?

#### Q6 — N2: C++20 native engine, Python reference/pipeline

- **Quyết định:** Python cho OSM/GIS pipeline, API và reference/verification; C++20 + CMake cho native N2 engine. Native engine tối thiểu gồm one-way Dijkstra baseline, ALT và CH; không port toàn bộ T1–T6 sang C++ chỉ vì Q6. pybind11 chỉ thêm nếu cần gọi native engine từ Python.
- **Benchmark fairness:** Dijkstra/ALT/CH native phải dùng cùng compiler/version, build flags, máy, graph snapshot, objective/weights, query set, thread count và stopping semantics. So sánh route cost để xác nhận đúng; tách CH preprocessing khỏi query; ghi warm-up, số lần lặp, median/IQR/p95, memory, index size, settled nodes và relaxed edges. Chạy native harness, không tính HTTP/API overhead.
- **Dataset DIMACS:** dùng đúng weighted FLA từ trang DIMACS Challenge chính thức: 1,070,376 nodes, 2,712,798 arcs, có physical-distance graph, travel-time graph và coordinates. DIMACS cảnh báo dữ liệu có gaps/lỗi ở highway và bridge; chỉ dùng benchmark thuật toán, không dùng làm ground truth hiện trạng đường. Giữ OSM Hà Nội city-wide và OSM Hòa Lạc thành dataset riêng, có manifest/checksum riêng.
- **Ngưỡng:** CH preprocessing <15 phút, median query <5 ms và nhanh hơn one-way Dijkstra ít nhất 100 lần là target của đề cần đo, không phải kết quả đã đạt. Không cam kết đạt trước khi có hardware và query distribution.
- **Review verdict:** C++20 là quyết định kiến trúc khả thi; Phase 0 chỉ chốt thiết kế. Tải/kiểm định dataset ở Phase 1, triển khai và benchmark ở Phase 4/8.

#### Review T1–T6 — kết luận kỹ thuật và tiêu chí bàn giao

| Mã | Review verdict | Điều kiện bắt buộc khi triển khai ở Phase 4 |
|---|---|---|
| **T1 — Dijkstra** | **Đạt thiết kế.** Phù hợp làm baseline/oracle cho graph trọng số không âm. | Min-heap; stale-entry check; relax chỉ với weight ≥0; predecessor edge; dừng khi target được pop/finalize; test source=target, disconnected/no-path, zero-weight, parallel edges và tie. |
| **T2 — A\*** | **Đạt có điều kiện.** Consistency là điều kiện mạnh đủ để suy ra admissibility; heuristic phải có lower-bound proof theo từng objective. | Kiểm tra h(goal)=0 và h(u)≤w(u,v)+h(v) trên mọi directed edge trong fixtures/snapshot; goal chỉ kết thúc khi được pop theo f-score; so cost với Dijkstra. |
| **T3 — Bidirectional Dijkstra, ALT, CH** | **Đạt thiết kế, cần mô tả rõ chiều ngược.** Directed graph không được dùng công thức đối xứng như graph vô hướng. | Bidirectional Dijkstra chạy forward từ source và backward từ target trên reversed edges, dùng stopping condition chuẩn chứ không dừng ở lần gặp đầu. ALT lưu khoảng cách landmark→node và node→landmark; lower bound dùng cả hai bất đẳng thức tam giác có hướng. CH thêm shortcut khi witness path không tồn tại; query forward upward từ source và backward upward trên reversed graph từ target; unpack shortcut về original edges. |
| **T4 — Time-dependent Dijkstra** | **Đạt có điều kiện quan trọng.** FIFO phải được định nghĩa trên arrival-time function, không chỉ kiểm tra tốc độ trung bình. | Với edge e, A_e(t)=t+travel_time_e(t) phải không giảm theo t. Profile theo giờ và nội suy phải giữ FIFO; test sát ranh giới khung giờ và có phản ví dụ non-FIFO. Nếu profile không FIFO, không dùng label-setting Dijkstra để tuyên bố tối ưu. |
| **T5 — Yen k shortest loopless** | **Đạt thiết kế.** Loopless nghĩa là không lặp vertex trong từng path; khác với diversity/near-duplicate filtering của F6. | Tạo root/spur paths; loại root-prefix vertices khỏi spur search; loại cạnh tạo ra path đã accepted có cùng root; candidate min-heap có dedup và deterministic tie-break; kiểm tra thứ tự cost không giảm. |
| **T6 — CSA** | **Đạt lựa chọn thuật toán.** CSA phù hợp với timetable/earliest-arrival; không cần cài RAPTOR song song. | Sort connections theo departure time; xử lý service date/calendar exceptions, timezone và GTFS times vượt 24:00; transfer time và footpath closure phải được tính khi cập nhật labels; đối chiếu time-expanded Dijkstra với cùng semantics và fixtures. |

**Kết luận review:** không phát hiện blocker khiến phải đổi T1–T6, C++20 hoặc CSA. Các điều kiện có nêu ở cột cuối là acceptance criteria cho Phase 4, không phải việc phải code trong Phase 0. T4/FIFO và T2/heuristic là hai điểm dễ sai nhất, cần giữ đúng điều kiện trước khi triển khai.

**Nguồn kỹ thuật đã đối chiếu:**
- A*/ALT và landmark lower bounds trên directed graph: https://www.microsoft.com/en-us/research/publication/computing-the-shortest-path-a-search-meets-graph-theory/
- FIFO time-dependent shortest paths: https://people.csail.mit.edu/bdean/tdsp.pdf
- Yen k shortest loopless paths: https://doi.org/10.1287/mnsc.17.11.712
- CSA: https://arxiv.org/abs/1703.05997
- Contraction Hierarchies: https://doi.org/10.1287/trsc.1110.0401
- DIMACS 9th official weighted FLA datasets and known data limitations: https://diag.uniroma1.it/~challenge9/download.shtml

### Quyết định của nhóm trưởng cho Q3, Q5 và Q8

- **Q3 — F5: chọn peak-hour speed profiles, không bắt buộc realtime.** Mỗi đoạn đường có hồ sơ tốc độ tách theo ô tô, xe máy, đi bộ; khung 06:30–09:00, 09:00–15:30 và 15:30–18:30 chỉ là giả thuyết nghiên cứu, không phải số liệu đo. Ưu tiên nguồn công khai/dữ liệu lịch sử online; hệ số mô phỏng thiếu nguồn phải gắn nhãn giả định. Không dùng tốc độ ô tô cho xe máy/xe đạp/đi bộ. Quan trọng: profile phải được chuyển thành edge arrival-time function A_e(t)=t+τ_e(t) không giảm (FIFO). Không dùng bảng tốc độ hằng theo từng khung một cách máy móc nếu tạo ra việc khởi hành muộn hơn nhưng đến sớm hơn; phải thiết kế transition có kiểm chứng hoặc giữ profile ở trạng thái giả định chưa dùng cho time-dependent Dijkstra. Không có dữ liệu thì báo ETA là ước tính mô phỏng, không phải giao thông thực.
- **Q5 — M6/T2: chọn T2 — A*.** Giữ heuristic theo objective: shortest dùng khoảng cách địa lý làm lower bound khi edge-length invariant được bảo đảm; fastest có thể dùng khoảng cách địa lý / v_max chỉ khi v_max là cận trên có căn cứ cho mọi cạnh và khung giờ. Nếu không chứng minh được, dùng h=0. Formalize consistency ⇒ admissibility và proof A* theo phạm vi giảng viên xác nhận; thực hiện ở Phase 4.
- **Q8 — F1: chọn OSM Hà Nội city-wide.** Giữ OSM Hòa Lạc làm dữ liệu sản phẩm/khảo sát; chạy pipeline F1 thêm trên snapshot Hà Nội city-wide. Đề xuất dùng cùng snapshot cho N2 để tránh thu thập hai bộ city-wide trùng vai trò; Thịnh xác minh và đồng bộ lựa chọn này với Q1. Manifest và bằng chứng F1/N2 vẫn tách riêng, không trộn graph Hòa Lạc với graph benchmark.
- **Ranh giới Phase:** Phase 0 chỉ ghi quyết định và tiêu chí. Việc truy xuất/kiểm tra dữ liệu OSM, tìm dữ liệu tốc độ, xác minh license/coverage thuộc Phase 1; triển khai A* và chứng minh Lean thuộc Phase 4.
- **Trạng thái:** Q3 đã có phương án thiết kế; Q5 đã chọn T2, review kỹ thuật Phase 0 hoàn tất, chỉ còn hỏi giảng viên về độ sâu Lean; Q6 đã chốt C++20; Q8 đã chọn hướng Hà Nội và cần đồng bộ Q1 với Thịnh. Nhóm làm việc online-only, không có bước khảo sát thực địa; dữ liệu không đủ bằng chứng từ xa phải giữ `unknown`. Các quyết định này không có nghĩa dữ liệu đã được tải/kiểm định hoặc thuật toán đã được triển khai.


## 6.1. Chốt owner và phần việc còn lại sau review

> Cập nhật sau khi PR #14 được merge. Phần review thiết kế T1–T6 đã hoàn tất; không mở thêm task review trùng lặp.

| Người | Trạng thái Phase 0 | Việc còn lại |
|---|---|---|
| **Trí** | Không còn task review Phase 0 đang chờ. Review kỹ thuật T1–T6 đã được hoàn tất thay cho review độc lập. | Không cần làm thêm review T1–T6. Chỉ nhận task triển khai ở phase sau nếu được phân công. |
| **Thịnh** | Đã nghiên cứu và đề xuất baseline Q1 (OSM Hà Nội), Q2 (World Bank Hanoi GTFS lịch sử) và Q4 (phương pháp xác minh access online-only). | **Phase 1:** tải/kiểm định snapshot OSM Hòa Lạc & Hà Nội, DIMACS FLA, chạy GTFS validator và xác minh access từ nguồn online. |
| **Thành — nhóm trưởng** | Đã hoàn tất đề cương GĐ1, chốt Q1–Q8, bảng phân công 3 người, đồng bộ tài liệu và biên bản Go có điều kiện. | **Reviewer chính** cho các PR của Thịnh và Trí; điều phối API/Web ở Phase 5–6 và đóng gói/báo cáo cuối kỳ (`CLO5`). |

### Biên bản Go có điều kiện & Handoff Phase 1

- **Quyết định:** **Go có điều kiện** sang Phase 1 (ngày 13/12/2026).
- **Điều kiện chuyển tiếp:**
  1. Dữ liệu OSM Hòa Lạc, OSM Hà Nội (`F1/N2`), DIMACS 9th FLA (`N2`) và World Bank Hanoi GTFS (`F7/N4`) mới ở mức chốt nguồn/tiêu chí — **chưa** tải và kiểm định checksum/validator; việc này là đầu việc bắt buộc đầu tiên của Phase 1 (owner: Thịnh, review: Thành).
  2. Phạm vi Lean 4 (`M6`) chốt theo phương án chuẩn của đề cho `T2` (A* consistency ⇒ admissibility & optimality); nếu giảng viên có yêu cầu bổ sung khi duyệt đề cương sẽ cập nhật ở Phase 4.
  3. Nhóm làm việc online-only: mọi đoạn đường thiếu bằng chứng access chính thức giữ trạng thái `unknown` (fail-closed), không suy đoán.

## 7. Cổng nghiệm thu Phase 0

Phase 0 chỉ hoàn thành khi:
- [x] Đề cương GĐ1 2–3 trang có bài toán, mô hình toán sơ bộ, kiến trúc, dữ liệu và phân công ([de-cuong-giai-doan-1.md](../de-cuong-giai-doan-1.md)).
- [x] M1–M7 và R1–R9 đã được ánh xạ vào kế hoạch.
- [x] F1–F7, T1–T6, N1–N4 có Phase sở hữu và bằng chứng nghiệm thu.
- [x] Ba mode ô tô/xe máy/đi bộ cùng bản đầu được ghi nhất quán trong README, routing spec và phases.
- [x] F5/F6/F7 và T3–T6/N4 không bị xếp vào Phase 10.
- [x] Hòa Lạc, OSM city-wide, DIMACS và GTFS được phân biệt.
- [x] Mọi câu hỏi mở có owner và bước xử lý.
- [x] Bảng phân công ba thành viên và workflow R9 nội bộ đã thống nhất.
- [x] README, kế hoạch tổng thể, tech stack, routing spec và từng Phase không mâu thuẫn.
- [x] Có quyết định Go có điều kiện và handoff Phase 1.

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
| 13/12/2026 | Hoàn tất Phase 0 & handoff Phase 1 | Hoàn thành (Go có điều kiện) | Viết [Đề cương GĐ1](../de-cuong-giai-doan-1.md), chốt bảng owner/reviewer (Thành review Thịnh/Trí), chốt phương án chuẩn M6/Lean 4 cho T2, đồng bộ toàn bộ docs và lập biên bản Go có điều kiện sang Phase 1 (PR #15). |

