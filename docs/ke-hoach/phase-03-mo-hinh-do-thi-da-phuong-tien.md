# Phase 3 — Xây dựng mô hình đồ thị đa phương tiện

> **Trạng thái:** Chưa bắt đầu  
> **Phạm vi:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày cập nhật:** 11/12/2026

## 1. Mục tiêu và kết quả cần đạt

Chuyển dữ liệu GIS thành đồ thị có hướng, phân tách mạng theo phương tiện và giữ khả năng giải thích mỗi cạnh.

## 2. Điều kiện đầu vào và phụ thuộc

GIS normalized đã nghiệm thu; access rule từ Phase 1; schema và CRS từ Phase 2.

Không được coi kế hoạch của phase trước là đầu ra đã nghiệm thu. Nếu đầu vào thiếu, chuyển task sang **Chờ đầu vào** hoặc **Cần xác minh** và ghi rõ phần việc bị ảnh hưởng.

## 3. Phạm vi và quyết định không được tự ý thay đổi

- Phạm vi địa lý vẫn là toàn khu đô thị ĐHQGHN tại Hòa Lạc.
- Bản đồ hiện trạng VNU và bản vẽ quy hoạch 2019 có vai trò khác nhau; quy hoạch không chứng minh đường đã tồn tại.
- Dữ liệu OSM phải giữ raw tags và source IDs.
- Dữ liệu access mơ hồ là `unknown`, không tự biến thành cho phép.
- Thiết kế và dựng đủ ba road profiles ô tô, xe máy, đi bộ trong cùng baseline; từng profile chỉ nhận cạnh có access evidence hợp lệ. Unknown luôn được giữ riêng.
- Thời gian nhanh nhất là ước tính theo mô hình tốc độ, không phải giao thông thời gian thực.
- Thay đổi ảnh hưởng phase khác phải được ghi decision record và review.

## 4. Kế hoạch thao tác theo gói việc

### 3.1 — Thiết kế node/edge model

**Mục đích:** Định nghĩa đơn vị cấu thành mạng đường và metadata.

**Các bước thực hiện**
1. Node là giao điểm hợp lệ, endpoint, access point hoặc điểm nối; edge là đoạn di chuyển liên tục giữa hai node.
2. Node có ID, tọa độ, loại, tầng/layer, source reference, evidence status và khả năng snap.
3. Edge có ID, from/to node, geometry, source way IDs, direction, length, access state theo mode và reason codes.
4. Cạnh hai chiều phải biểu diễn được hai hướng độc lập; không giấu oneway trong một thuộc tính mơ hồ.
5. Tách node graph với POI và virtual snap node.
6. Đặt bất biến: node tồn tại, geometry khớp node trong tolerance, weight không âm, source reference hợp lệ.
7. Tạo fixture minh họa đường một chiều, hai chiều, foot-only, barrier, cầu vượt và hầm.

**Đầu ra bắt buộc**
- `docs/architecture/graph-model.md`
- Node/edge schema
- Graph fixtures

**Tiêu chí đạt**
- [ ] Mọi edge truy về nguồn.
- [ ] Chiều biểu diễn rõ.
- [ ] POI không nhầm node.
- [ ] Bất biến có test.

### 3.2 — Dựng topology và tách edge

**Mục đích:** Tạo kết nối đúng mà không nối mọi giao cắt 2D.

**Các bước thực hiện**
1. Đọc đường đã qua Phase 2; loại planned_2019 khỏi graph hiện trạng.
2. Chuyển geometry về CRS phân tích và chọn tolerance nhận diện giao điểm có ghi lý do.
3. Tạo node tại endpoint và giao điểm hợp lệ; không nối chỉ vì hai line gần nhau.
4. Xét bridge/tunnel/layer để ngăn nối cầu vượt với đường mặt đất.
5. Tách line tại giao điểm, entrance/access point và nơi cần snap; giữ ID way nguồn và thứ tự tọa độ.
6. Không loại cul-de-sac chỉ vì degree=1; đánh giá theo POI/lối vào.
7. Phát hiện self-loop, node trùng, edge quá ngắn và geometry đảo chiều; xuất lớp QA.

**Đầu ra bắt buộc**
- `scripts/build_topology.py`
- Graph node/edge outputs
- `docs/reports/topology-audit.md`

**Tiêu chí đạt**
- [ ] Không nối nhầm khác tầng.
- [ ] Edge có node hợp lệ.
- [ ] Chiều dài sau tách giải thích được.
- [ ] Các lỗi topology được liệt kê.

### 3.3 — Sinh cung có hướng và access profiles

**Mục đích:** Tạo ba road graph profiles đi bộ/xe máy/ô tô độc lập và có thể giải thích, đồng thời mô hình transit graph riêng theo GTFS.

**Các bước thực hiện**
1. Chốt bảng quyết định theo highway, access, foot, vehicle, motor_vehicle, motorcycle, conditional, oneway và barrier.
2. Áp dụng thứ tự ưu tiên thẻ OSM đã review; không dùng whitelist highway đơn giản thay cho access logic.
3. Đánh giá hướng thuận/ngược độc lập; xử lý oneway và ngoại lệ mode.
4. Đánh giá foot, motorcycle và motorcar riêng; không suy từ vehicle=yes nếu có thẻ cụ thể hơn.
5. Conditional chỉ được đưa vào route nếu engine hỗ trợ thời điểm/điều kiện; nếu chưa thì loại khỏi tuyến mặc định và cảnh báo.
6. Barrier/gate chặn qua lại nếu không có entrance hợp lệ; unknown không vào tuyến mặc định.
7. Mỗi cạnh có decision trace, reason code và raw tag evidence.

**Đầu ra bắt buộc**
- `src/graph/access/`
- `docs/architecture/access-policy.md`
- Access fixtures/tests
- Báo cáo allowed/prohibited/conditional/unknown

**Tiêu chí đạt**
- [ ] Có test thẻ mâu thuẫn.
- [ ] Hai hướng được xét riêng.
- [ ] Cạnh cấm rõ không lọt profile.
- [ ] Mỗi quyết định có reason.

### 3.4 — Tính trọng số và lưu đồ thị

**Mục đích:** Tạo length/time cost tách biệt và graph có version.

**Các bước thực hiện**
1. Tính length trên CRS mét; ghi quy tắc làm tròn và sai số.
2. Tạo estimated time từ length/profile tốc độ có tài liệu; không gán tốc độ không có nguồn.
3. Tách length_weight và time_weight; objective chỉ chọn một loại chi phí.
4. Đảm bảo trọng số hữu hạn, không âm và đơn vị thống nhất.
5. Đóng gói graph theo snapshot, mode và weight profile; manifest ghi schema, counts, checksum.
6. Nạp graph đã lưu trong tiến trình mới và so sánh node/edge, direction, geometry và weights.
7. Xuất build report về cạnh được giữ/loại và lý do.

**Đầu ra bắt buộc**
- `src/graph/weights/`
- `data/processed/graphs/`
- Graph manifest
- `docs/reports/graph-build-report.md`

**Tiêu chí đạt**
- [ ] Shortest và fastest có cost riêng.
- [ ] Không có NaN/âm.
- [ ] Graph nạp lại tương đương.
- [ ] Có manifest truy nguyên.

### 3.5 — Chẩn đoán liên thông và QA graph

**Mục đích:** Xác định chất lượng graph trước khi cài thuật toán.

**Các bước thực hiện**
1. Kiểm tra ID/reference, geometry, length, adjacency và access states.
2. Tính node/edge count, degree, isolated nodes và connected components riêng cho foot, motorcycle và motorcar; transit feed có thống kê stops/trips/connections riêng.
3. Phân loại component rời do barrier, access cấm, dữ liệu thiếu hay topology lỗi.
4. Chọn test pairs từ POI/lối vào đã xác minh.
5. Vẽ layer allowed/prohibited/unknown/evidence và chú giải.
6. Cho phép tra source OSM ID, reason trace và danh sách cạnh kề.
7. Đóng issue topology theo severity, vị trí, mode, reproduction và quyết định.

**Đầu ra bắt buộc**
- `docs/reports/graph-diagnostics.md`
- `docs/reports/graph-connectivity.md`
- Bản đồ QA
- Issue list

**Tiêu chí đạt**
- [ ] Component quan trọng được giải thích.
- [ ] Không có lỗi topology nghiêm trọng chưa phân loại.
- [ ] Mỗi edge truy nguồn được.
- [ ] Nghiệm thu từng mode độc lập.


### 3.6 — Tích hợp trọng số phụ thuộc thời gian và mô hình transit

**Các bước**
1. Định nghĩa edge weight theo mode và objective: length, estimated travel time; lưu đơn vị và nguồn/giả định tốc độ.
2. Thiết kế speed profile theo departure time/khung giờ cao điểm cho F5; biểu diễn arrival function và kiểm tra FIFO trên từng edge.
3. Nếu edge profile vi phạm FIFO, không áp dụng time-dependent Dijkstra như thể giả thiết đúng; ghi cách xử lý/giới hạn.
4. Chuẩn hóa GTFS thành transit connections có departure/arrival, service date/timezone và liên kết đi bộ đến/từ stops.
5. Tạo walk–bus multimodal state/transfer model để Phase 4 triển khai CSA hoặc RAPTOR.
6. Giữ data provenance từ normalized edges/connections ngược về OSM/GTFS source.

**Đầu ra**
- Weight-profile schema.
- Time-dependent edge fixtures và FIFO report.
- Transit connection dataset và transfer model.

**Tiêu chí đạt**
- [ ] Mỗi road mode có access + weight profile riêng.
- [ ] F5 có departure-time representation và FIFO status.
- [ ] GTFS giữ được trips, stop_times, service calendar và transfers.
- [ ] Nguồn của từng edge/connection truy nguyên được.

## 5. Trình tự thực hiện

1. **Thiết kế node/edge model** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
2. **Dựng topology và tách edge** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
3. **Sinh cung có hướng và access profiles** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
4. **Tính trọng số và lưu đồ thị** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
5. **Chẩn đoán liên thông và QA graph** — chỉ chuyển bước khi đầu ra và checklist của bước trước đã được kiểm tra.
6. **Tích hợp time-dependent weights và transit model** — kiểm tra FIFO và bảo toàn GTFS connections/transfers.

Có thể chạy song song task chỉ khi chúng không cùng sửa một schema/file/nguồn dữ liệu chưa ổn định. Không chạy song song hai việc cùng ghi vào một đầu ra chung.

## 6. Cổng nghiệm thu phase

Cả ba road profiles có topology/chiều/access đúng, truy nguyên được nguồn; time-dependent weights có FIFO status; transit graph giữ đúng GTFS connections/transfers; tất cả qua graph/data invariants.

Trước khi đóng phase:
- [ ] Các gói việc có trạng thái rõ ràng.
- [ ] Tất cả đầu ra cần thiết tồn tại và có link.
- [ ] Test/phương pháp kiểm tra đã chạy và có kết quả lưu lại.
- [ ] Các lỗi còn lại được phân loại theo mức độ/ảnh hưởng.
- [ ] Không có giả định chưa xác minh bị trình bày thành sự thật.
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
| Người dùng/nhóm | Cung cấp rubric, trả lời câu hỏi thực địa cần thiết, duyệt demo/thiết kế và quyết định thay đổi phạm vi |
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
