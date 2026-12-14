# Audit topology và độ phủ định tuyến — Phase 1 (mục 1.5)

| | |
|---|---|
| **Owner** | Bùi Minh Trí (25112116) |
| **Reviewer** | Nguyễn Tuấn Thành |
| **Ngày thực hiện** | 14/12/2026 |
| **Phạm vi** | Khu đô thị ĐHQGHN tại Hòa Lạc (study polygon Phase 1) |
| **Trạng thái** | Hoàn thành một phần — topology đã chạy trên inventory; barrier và điểm test bị chặn bởi dữ liệu |
| **Đầu ra liên quan** | `docs/reports/topology-audit.json`, `docs/reports/topology-audit-summary.md`, `scripts/topology/audit_topology.py`, `scripts/topology/check_algorithm_inputs.py`, `tests/fixtures/routing/` |

## 1. Kết luận nhanh

- Đã audit **899 way / 5.024 node** (883 way routable) trên `roads-inventory.csv`
  của Phase 1.
- **0** cặp endpoint gần nhau (≤ 1 m) nhưng chưa nối.
- **24** ứng viên **endpoint nằm trên đoạn đường khác nhưng không tạo node**
  (T-junction thiếu node, khoảng cách 0,3–1,0 m). Đây là các điểm có thể làm
  đứt tuyến; **chưa nối tự động**, cần xác minh.
- **0** cặp cắt nhau cùng tầng kiểu proper crossing; **0** cặp khác tầng bị
  đánh dấu sai (logic `bridge/tunnel/layer` đã được kiểm thử bằng dữ liệu
  synthetic).
- Connected components: **12** (foot), **13** (motorcycle), **13** (motorcar).
  Cụm lớn nhất chiếm **96,14%** (foot), **94,05%** (motorcycle), **93,83%**
  (motorcar). Các cụm còn lại nằm ngoài lõi khuôn viên, cần xác minh là rời
  hợp lệ hay lỗi topology.
- **Barrier chưa audit được**: `roads-inventory.csv` không chứa node barrier.
  Phải chạy lại trên `.osm` gốc (manifest ghi 11 barrier node trong payload).
- **POI/điểm test trên bản đồ chưa chốt được**: inventory không chứa POI và
  12 địa điểm VNU chưa có toạ độ đã xác minh. Không tự đặt toạ độ test.
- Bộ fixture thuật toán **T1–T6: 6/6 PASS** bằng checker độc lập.

## 2. Nguồn dữ liệu và provenance

| Thuộc tính | Giá trị |
|---|---|
| File đầu vào | `data/derived/roads-inventory.csv` (từ PR #22 của Thịnh; chưa merge vào `phase-1`) |
| SHA-256 | `066BD9C732B86E739D107BE4765FC6D9307E6C98454351DEDC95D1C67EDF2952` |
| Kích thước | 550.605 bytes, 899 dòng |
| Nguồn gốc | OSM API 0.6 `/map`, bbox `105.484228,20.991172,105.521789,21.021979`, truy xuất `2026-12-13T14:44:51Z` |
| License | ODbL 1.0, © OpenStreetMap contributors |
| Ngày dữ liệu | Không có snapshot nguyên tử; timestamp từng phần tử 2012-03-05 → 2026-12-11 |
| Manifest | `data/manifests/osm-hoa-lac-snapshot.json` (nhánh PR #22) |
| Access | Toàn bộ 899 dòng đang `access_status=unknown` |

**Giới hạn provenance:** đây là inventory dẫn xuất, không phải snapshot bất
biến được pin. Raw `.osm` không nằm trong Git (`data/raw/` bị ignore). Kết quả
audit dưới đây chỉ có giá trị với đúng SHA-256 ở trên; khi snapshot thay đổi
phải chạy lại và cập nhật báo cáo.

## 3. Phương pháp

1. Dựng **graph chẩn đoán** từ `node_ids` + `geometry_wgs84` của inventory,
   chỉ để phân tích kết nối; chưa phải engine định tuyến chính thức.
2. Xét riêng **foot / motorcycle / motorcar** theo tag `highway`, `access`,
   `foot`, `vehicle`, `motor_vehicle`, `motorcycle`, `motorcar`, `oneway`.
3. Vì inventory để access `unknown`, audit dùng **bảng mặc định theo tag OSM**
   làm giả định QA (ví dụ `footway` chỉ foot; `motorway` không foot). Đây
   **không phải** access pháp lý tại Hòa Lạc; access thật vẫn fail-closed.
4. Kiểm tra:
   - endpoint khác node nhưng cách nhau ≤ 1 m và chưa liên thông;
   - hai đoạn cắt nhau không share node (proper crossing);
   - endpoint nằm trên đoạn khác không tạo node (T-junction);
   - tách riêng cặp khác `layer`/`bridge`/`tunnel` để không nối nhầm;
   - barrier node trên way;
   - connected components vô hướng theo từng mode.
5. Không sửa OSM, không thêm cạnh nối, không “snap” endpoint. Mọi phát hiện là
   **ứng viên cần xác minh**.

Công cụ: `scripts/topology/audit_topology.py` (chỉ thư viện chuẩn Python).
Script có `--self-test` với dữ liệu synthetic cho near-miss, crossing cùng
tầng, crossing khác tầng, T-junction và barrier; self-test **PASS**.

## 4. Kết quả topology

### 4.1. Endpoint gần nhau nhưng không nối

- Dung sai 1 m: **0 cặp**.
- Kiểm tra bổ sung 3 m: **0 cặp**.
- Diễn giải: trong phạm vi inventory, không có hai node đầu mút nằm sát nhau
  mà bị tách rời. Đây là tín hiệu tốt nhưng không thay thế kiểm tra trên
  snapshot `.osm` đầy đủ.

### 4.2. Endpoint nằm trên đoạn khác / crossing thiếu node

| Loại | Số lượng |
|---|---|
| Proper crossing cùng tầng | 0 |
| Endpoint nằm trên đoạn khác cùng tầng (T-junction thiếu node) | **24** |
| Cặp khác tầng (bridge/tunnel/layer) | 0 |

24 ứng viên có khoảng cách 0,3–1,0 m, ví dụ:

| Way A | Way B | Endpoint node | Khoảng cách (m) | Vị trí (lat, lon) |
|---|---|---|---|---|
| 1216158211 | 1569959249 | 11268441604 | 0,47 | 20.9988401, 105.5175619 |
| 1569655972 | 1569909239 | 14299049805 | 0,30 | 20.9950643, 105.4994496 |
| 1569903252 | 1570284294 | 10116232848 | 0,37 | 21.0039791, 105.5128602 |
| 1570245400 | 1570303186 | 14305083411 | 0,37 | 21.0009706, 105.5126678 |
| 954296316 | 954304507 | 8832461754 | 1,00 | 21.0188545, 105.4934354 |

Danh sách đầy đủ nằm trong `topology-audit-summary.md` mục 2 và
`topology-audit.json` → `crossings.items`.

**Cách xử lý:** không tự nối. Từng điểm cần đối chiếu ảnh vệ tinh/bản đồ hiện
trạng để xác định (a) thiếu node giao lộ thật, (b) đường cụt hợp lệ (ngõ vào
nhà, lối đi bộ), hay (c) lệch hình học. Nếu là lỗi OSM, đề xuất sửa upstream;
nếu là đặc thù dữ liệu, ghi vào quyết định Phase 3 và không che giấu bằng
snapping tự động.

### 4.3. Barrier

**Chưa kết luận được.** `roads-inventory.csv` chỉ chứa way + node của way, không
chứa tag của node, nên không thấy barrier.

- Manifest ghi payload gốc có **11 barrier node**.
- Cần chạy lại `audit_topology.py` trên `data/raw/osm-hoa-lac-osm-api-map.xml`
  hoặc snapshot `.osm` đầy đủ để có kết quả barrier theo mode.
- Cho tới khi có kết quả đó, mọi kết luận “thông suốt” qua cổng/barrier phải
  giữ `unknown`.

### 4.4. Connected components

| Mode | Nodes | Edges | Components | Largest | Share | Isolated |
|---|---:|---:|---:|---:|---:|---:|
| foot | 4.115 | 8.736 | 12 | 3.956 | 96,14% | 0 |
| motorcycle | 2.436 | 4.089 | 13 | 2.291 | 94,05% | 1 |
| motorcar | 2.350 | 3.915 | 13 | 2.205 | 93,83% | 1 |

Các cụm đáng chú ý (motorcar):

| Hạng | Size | Centroid (lat, lon) | Tên way/địa danh mẫu |
|---:|---:|---|---|
| 0 | 2.205 | 21.00639, 105.50330 | Cầu Số 10, Cầu Số 11 – Tuyến 7, Tuyến Số 09, Tuyến Số 10 |
| 1 | 36 | 21.02109, 105.51847 | Ngõ 198 Quốc Lộ 21A |
| 2 | 28 | 20.99116, 105.50575 | way/1299902913, way/954246262 |
| 3 | 23 | 21.01117, 105.51725 | way/1072584016, way/1193924642, … |
| 4 | 19 | 20.99520, 105.52213 | Ngõ 1 Cụm 1 Thôn 2 Thạch Hoà |
| 5 | 10 | 21.02259, 105.51403 | way/952586031 |

Foot có thêm một cụm 31 node tại `21.01082, 105.51667` (khu vực phía đông);
motorcycle/motorcar chỉ còn 23 node vì một số đường không cho xe.

**Diễn giải:** cụm lớn nhất tập trung ở lõi khuôn viên và các tuyến nội khu.
Các cụm 19–36 node nằm ở rìa study polygon (Thạch Hòa, Ngõ 198 QL21A, phía
đông) — có thể là các khu dân cư/đường cụt hợp lệ **hoặc** thiếu kết nối với
lõi. Không có căn cứ để tự nối; cần đối chiếu bản đồ hiện trạng và xác minh
từng cụm.

`largest_share` chỉ là tỷ lệ node trong cụm lớn nhất, **không phải** chỉ số
“coverage đạt yêu cầu”. Đề không đặt ngưỡng phần trăm cho topology, nên báo
cáo không tự đặt ngưỡng.

### 4.5. Đánh giá tác động định tuyến

- 24 T-junction thiếu node có thể làm route phải đi vòng hoặc báo unreachable
  dù thực tế đường thông. Đây là rủi ro chính của snapshot hiện tại.
- 12–13 cụm rời khiến truy vấn giữa các cụm trả unreachable. Trước khi kết
  luận “không có đường”, phải phân loại: thiếu OSM, access cấm, entrance chưa
  rõ, topology lỗi, POI sai vị trí hay cụm rời hợp lệ (theo mục 1.5 bước 6).
- Chưa có barrier audit nên chưa loại trừ được route xuyên qua cổng/barrier bị
  chặn.

## 5. Fixture điểm test và điều kiện đầu vào T1–T6

### 5.1. Fixture thuật toán

| Fixture | Nội dung | Kết quả |
|---|---|---|
| T1 — Dijkstra | 5 node, 7 cạnh có hướng; 3 truy vấn | PASS |
| T2 — A* | Toạ độ 1D, `h = |x−x_goal|/v_max`; admissible + consistent | PASS |
| T3 — Bidirectional/ALT/CH | Rank, 2 shortcut, landmark `c`; kiểm tra LB | PASS |
| T4 — Time-dependent | Hàm bậc thang, FIFO, 1 phản ví dụ FIFO cố ý | PASS |
| T5 — Yen | k=3, 3 đường chi phí 3/4/6 | PASS |
| T6 — CSA/RAPTOR | 4 trip, 4 truy vấn chuyển tuyến | PASS |

Chạy lại:

```bash
python scripts/topology/check_algorithm_inputs.py
# TỔNG: 6/6 fixture PASS
```

Các tiền điều kiện được kiểm tra tự động gồm: trọng số không âm; `h(goal)=0`,
admissible, consistent; rank là hoán vị và shortcut khớp khoảng cách thật;
`arrival(t) ≥ t` và FIFO; k ≥ 1, đường không lặp/không trùng, chi phí không
giảm; `stop_times` tăng dần và `dep ≥ arr`.

### 5.2. Điểm test trên bản đồ Hòa Lạc

**Chưa hoàn tất.** Inventory không chứa POI/entrance, và 12 địa điểm trong
`docs/khao-sat-ban-do-hoa-lac.md` chưa có toạ độ đã xác minh. Theo mục 1.5,
không được tự đặt toạ độ test.

Đã chuẩn bị sẵn đường vào dữ liệu: `audit_topology.py --pois <file>.json`
nhận danh sách điểm có `lat/lon/source/verification_status`, tự tìm node gần
nhất trên từng mode và xuất cặp điểm + cùng component. Việc còn lại là điền
toạ độ từ nguồn VNU/khảo sát được phép.

## 6. Checklist tiêu chí đạt (mục 1.5)

- [x] Component chính có giải thích (bảng 4.4; lõi khuôn viên + tuyến nội khu).
- [x] Giao cắt khác tầng không bị nối nhầm (logic `layer/bridge/tunnel` đã
      kiểm thử; snapshot hiện tại không có cặp khác tầng nào bị đánh dấu sai).
- [x] Không tự tạo cạnh nối (script chỉ đọc; mọi phát hiện là ứng viên).
- [ ] Có điểm thử từ nguồn đáng tin cậy — **blocked**, chờ toạ độ POI đã xác minh.
- [ ] Barrier audit đầy đủ — **blocked**, chờ chạy trên `.osm` gốc.
- [ ] Xác minh thủ công 24 T-junction và 12–13 cụm rời — **pending**.

## 7. Cách tái lập

```bash
# 1) Self-test công cụ
python scripts/topology/audit_topology.py --self-test

# 2) Audit trên inventory (đúng SHA-256 trong báo cáo)
python scripts/topology/audit_topology.py \
    --input data/derived/roads-inventory.csv \
    --source-label "data/derived/roads-inventory.csv" \
    --snapshot-date 2026-12-13 \
    --tolerance 1.0 \
    --json docs/reports/topology-audit.json \
    --md docs/reports/topology-audit-summary.md

# 3) Audit đầy đủ khi có snapshot .osm (khuyến nghị, có barrier)
python scripts/topology/audit_topology.py \
    --input data/raw/hoa-lac.osm \
    --snapshot-date <ngày-snapshot> \
    --pois <poi-points.json> \
    --json docs/reports/topology-audit.json \
    --md docs/reports/topology-audit-summary.md

# 4) Kiểm tra fixture T1–T6
python scripts/topology/check_algorithm_inputs.py
```

Lưu ý: `data/derived/roads-inventory.csv` đang nằm ở nhánh PR #22; nếu nhánh
đó chưa merge, lấy file từ nhánh tương ứng trước khi chạy lại.

## 8. Việc tiếp theo

| Việc | Owner | Điều kiện hoàn thành |
|---|---|---|
| Chạy barrier audit trên `.osm` gốc | Trí | Có `topology-audit.json` với `barriers` khác rỗng và kết luận theo mode |
| Điền toạ độ 12 POI từ nguồn VNU/khảo sát | Trí + Thành | File `--pois` có `source` + `verification_status`; cặp điểm test có cùng component |
| Phân loại 24 T-junction | Trí | Mỗi điểm có kết luận: lỗi OSM / đường cụt hợp lệ / lệch hình học |
| Phân loại cụm rời | Trí + Thịnh | Mỗi cụm 19–36 node có kết luận và nguồn đối chiếu |
| Review báo cáo | Thành | Comment trên PR, không tự merge |

## 9. Tệp tham chiếu

- `scripts/topology/audit_topology.py` — công cụ audit + self-test.
- `scripts/topology/check_algorithm_inputs.py` — checker T1–T6.
- `scripts/topology/README.md` — hướng dẫn chạy và hạn chế.
- `tests/fixtures/routing/` — 6 fixture JSON + README quy ước.
- `docs/reports/topology-audit-summary.md` — tóm tắt tự động, có bảng đầy đủ.
- `docs/reports/topology-audit.json` — dữ liệu thô cho Phase 2/3/4.
- `data/manifests/osm-hoa-lac-snapshot.json` (PR #22) — provenance gốc.
