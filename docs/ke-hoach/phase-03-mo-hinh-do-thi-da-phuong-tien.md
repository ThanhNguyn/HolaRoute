# Phase 3 — Xây dựng mô hình đồ thị đa phương tiện

> **Trạng thái:** Hoàn thành có điều kiện (`Go có điều kiện` sang Phase 4 — xem mục 4)  
> **Phạm vi:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày cập nhật:** 20/12/2026

## 1. Mục tiêu và kết quả cần đạt

Chuyển dữ liệu GIS thành đồ thị có hướng, phân tách mạng theo phương tiện và giữ khả năng giải thích mỗi cạnh.

## 2. Điều kiện đầu vào và phụ thuộc

GIS normalized/scripts đã nghiệm thu có điều kiện từ Phase 2 (`2211e2f`); access rule từ Phase 1; schema và CRS từ Phase 2. Đầu vào còn theo dõi từ Phase 2 (`docs/reports/data-quality-report.md` trên PBF Hòa Lạc thật và chốt buffer/cổng từ `hoa-lac-buffer-candidate.geojson`) được xử lý ngay tại gói 3.2 và 3.3.

Không được coi kế hoạch của phase trước là đầu ra đã nghiệm thu. Nếu đầu vào thiếu, chuyển task sang **Chờ đầu vào** hoặc **Cần xác minh** và ghi rõ phần việc bị ảnh hưởng.

## 3. Kế hoạch thao tác theo gói việc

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
- [x] Mọi edge truy về nguồn.
- [x] Chiều biểu diễn rõ.
- [x] POI không nhầm node.
- [x] Bất biến có test.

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
- `docs/reports/topology-audit.md` (index); generated output: `docs/reports/topology-audit-auto.md`; manual review: `docs/reports/topology-audit-review.md`

**Tiêu chí đạt**
- [x] Không nối nhầm khác tầng (`scripts/build_topology.py` xét `bridge`/`tunnel`/`layer`).
- [x] Edge có node hợp lệ (`0` invalid node/edge features trên 1.435 node / 1.768 edge).
- [x] Chiều dài sau tách giải thích được (`docs/reports/topology-audit-auto.md`).
- [x] Các lỗi topology được liệt kê (`topology-audit-auto.md`, `topology-audit-review.md`, `topology-candidate-review.csv`).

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
- `engine/graph/access/`
- `docs/architecture/access-policy.md`
- Access fixtures/tests
- Báo cáo allowed/prohibited/conditional/unknown

**Tiêu chí đạt**
- [x] Có test thẻ mâu thuẫn.
- [x] Hai hướng được xét riêng.
- [x] Cạnh cấm rõ không lọt profile.
- [x] Mỗi quyết định có reason.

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
- `engine/graph/weights/`
- `data/processed/graphs/`
- Graph manifest
- `docs/reports/graph-build-report.md`

**Tiêu chí đạt**
- [x] Shortest và fastest có cost riêng.
- [x] Không có NaN/âm.
- [x] Graph nạp lại tương đương.
- [x] Có manifest truy nguyên.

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
- [x] Component quan trọng được giải thích (62 weakly connected components trong `docs/reports/graph-diagnostics.md`).
- [x] Không có lỗi topology nghiêm trọng chưa phân loại (0 invalid features; các self-loop/parallel/missing decision đã liệt kê rõ).
- [x] Mỗi edge truy nguồn được (`osm_id` / `source_way_ids`).
- [x] Nghiệm thu từng mode độc lập (3 mode road tách riêng; `pedestrian_bus` ghi rõ unsupported trong evaluator hiện tại).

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
- [x] Mỗi road mode có access + weight profile riêng.
- [x] F5 có departure-time representation và FIFO status.
- [x] GTFS giữ được trips, stop_times, service calendar và transfers.
- [x] Nguồn của từng edge/connection truy nguyên được.

## 4. Cổng nghiệm thu phase

**Quyết định: `Go có điều kiện` sang Phase 4 (20/12/2026).**

Trước khi đóng phase:
- [x] Các gói việc có trạng thái rõ ràng (`3.1`–`3.6` đã hợp nhất qua PR #35 và PR #36; hợp đồng `engine/` ↔ `api/` chốt tại [`docs/architecture/engine-api-contract.md`](../architecture/engine-api-contract.md)).
- [x] Tất cả đầu ra cốt lõi tồn tại và có link (`engine/graph/`, `scripts/build_topology.py`, `scripts/graph_diagnostics.py`, `scripts/build_access_decisions.py`, `scripts/extract_barrier_inventory.py`, `data/processed/graphs/`, `docs/reports/`).
- [x] Test/kiểm tra đã chạy trên bản gộp `phase-3` (`77bc446`): `mypy scripts engine` (0 lỗi trên 34 file), `pytest -q` (100% pass), `audit_topology.py --self-test` (PASS), `check_algorithm_inputs.py` (6/6 fixture PASS), branch coverage `engine/graph/` đạt 99%.
- [x] Các điều kiện/giới hạn còn lại được phân loại rõ:
  1. `engine/graph/pipeline.py` hiện đang đọc `roads-inventory.csv` (4.960 node), chưa nối trực tiếp `hoa-lac-topology-{nodes,edges}.geojson` (1.435 node / 1.768 edge) của `scripts/build_topology.py`.
  2. Toàn bộ `5.394/5.394` dòng trong `data/derived/access-decisions.csv` vẫn `unknown` (fail-closed) chờ bằng chứng E2/VNU; 3 profile `.hrag` hiện có `0` cạnh `allowed`.
  3. GTFS hiện dùng dữ liệu lịch sử 2018 (đã kiểm bằng fixture trong test) và tốc độ/F5 là giả định chưa hiệu chuẩn.
  4. `docs/reports/graph-connectivity.md` chưa tách file riêng vì thống kê liên thông đã nằm trong `docs/reports/graph-diagnostics.md`.
- [x] Không có giả định chưa xác minh bị trình bày thành sự thật.
- [x] File phase và kế hoạch tổng thể đã cập nhật.
- [x] Có quyết định **Go có điều kiện** sang Phase 4.

## 5. Ghi chú triển khai phần Trí (17/12/2026)

- **Đầu ra đã có:** `docs/architecture/graph-model.md`, `docs/architecture/access-policy.md`, `engine/graph/{model,build,packaging,pipeline}.py`, `engine/graph/access/`, `engine/graph/weights/`, `engine/graph/transit/`, `data/processed/graphs/` (4 `.hrag` + 3 `.hrw` + `manifest.json`), `docs/reports/graph-build-report.md`, fixtures `tests/fixtures/graph/` và 5 file test `tests/test_phase3_*.py`.
- **Đã kiểm chứng:** `python -m engine.graph.pipeline` sinh 4960 node / 10710 cạnh có hướng / loại 16 way ngoài hiện trạng; 0 cạnh `allowed` trong cả 3 profile do evidence gate; `reload_verified=true`. `python -m pytest tests/test_phase3_*.py --cov=engine.graph --cov-branch` → 68 passed, branch coverage 99% (ngưỡng 85%). `python -m mypy scripts engine` → 0 lỗi.
- **Chưa kiểm chứng / blocker:** (1) toàn bộ 899/899 way có `access_status=unknown`, nên profile định tuyến rỗng — đây là fail-closed do thiếu bằng chứng, không phải kết luận cấm đường; (2) chưa có `scripts/build_topology.py`/3.2 (tách giao cắt hình học, cầu vượt/hầm, barrier/entrance thực địa); (3) 3.5 chưa làm; (4) GTFS mới kiểm bằng fixture chuẩn hoá trong test, chưa có feed hiện hành; walk link đang là khoảng cách thẳng; (5) tốc độ/F5 là giả định chưa hiệu chuẩn; (6) full `pytest` cục bộ chưa collect được do thiếu `networkx`/`geopandas` (không ảnh hưởng 5 file test Phase 3).
- **Cổng phase:** đã tổng hợp cùng phần Thịnh (PR #36) và hợp đồng `engine-api-contract.md` → **Go có điều kiện sang Phase 4** (20/12/2026).
