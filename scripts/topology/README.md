# Scripts audit topology — Phase 1 (mục 1.5)

Thư mục này chứa công cụ phục vụ nhiệm vụ Phase 1 của Trí:

- `audit_topology.py` — audit topology trên snapshot OSM Hòa Lạc (near-miss,
  crossing/T-junction, barrier, connected components theo 3 mode, ứng viên POI).
- `check_algorithm_inputs.py` — kiểm tra điều kiện đầu vào + oracle cho fixture
  `T1–T6` trước khi cài thuật toán ở Phase 4.

Cả hai script chỉ dùng thư viện chuẩn Python ≥ 3.12, không cần OSMnx/GeoPandas.
Đây là công cụ QA: **không sửa OSM, không tự thêm cạnh nối, không coi OSM là
ground truth access**.

## 1. `audit_topology.py`

### Đầu vào

| Định dạng | Ghi chú |
|---|---|
| `.osm` / `.xml` | OSM XML (khuyến nghị, đầy đủ node/tag barrier) |
| `.json` | Kết quả Overpass (`{"elements": [...]}`) |
| `.csv` | `data/derived/roads-inventory.csv` của Phase 1 (có `node_ids` + `geometry_wgs84`) |

PBF cần chuyển trước:

```bash
osmium cat data/raw/hoa-lac.osm.pbf -o data/raw/hoa-lac.osm
```

### Chạy

```bash
# Tự kiểm tra logic bằng dữ liệu synthetic
python scripts/topology/audit_topology.py --self-test

# Audit trên snapshot OSM đầy đủ (khuyến nghị)
python scripts/topology/audit_topology.py \
    --input data/raw/hoa-lac.osm \
    --source-label "data/raw/hoa-lac.osm" \
    --snapshot-date 2026-12-14 \
    --json docs/reports/topology-audit.json \
    --md docs/reports/topology-audit-summary.md

# Audit tạm trên roads-inventory.csv (không có barrier node)
python scripts/topology/audit_topology.py \
    --input data/derived/roads-inventory.csv \
    --source-label "data/derived/roads-inventory.csv" \
    --snapshot-date 2026-12-13 \
    --json docs/reports/topology-audit.json \
    --md docs/reports/topology-audit-summary.md

# Kèm danh sách POI/điểm test đã xác minh
python scripts/topology/audit_topology.py \
    --input data/raw/hoa-lac.osm \
    --pois tests/fixtures/routing/poi-points.json
```

### Các phép kiểm tra

| Kiểm tra | Cách làm | Ý nghĩa |
|---|---|---|
| Near-miss endpoint | Endpoint khác node, cách nhau ≤ `--tolerance` (mặc định 1 m), chưa liên thông | Ứng viên thiếu node nối |
| Proper crossing | Hai đoạn khác way cắt nhau, không share node | Thiếu node giao lộ |
| Endpoint-on-segment | Endpoint nằm trên đoạn khác nhưng không tạo node | T-junction thiếu node |
| Khác tầng | `layer`/`bridge`/`tunnel` khác nhau | Không nối là đúng; tách khỏi cảnh báo |
| Barrier | Node `barrier=*` nằm trên way + access tag | Cảnh báo chặn theo mode |
| Components | BFS vô hướng riêng foot/motorcycle/motorcar | Cụm rời, isolated node |
| POI/fixture | POI OSM + POI ngoài (`--pois`), cặp điểm + cùng component | Ứng viên điểm test T1–T6 |

### Access trong audit

Khi snapshot chưa có access đã xác minh, script dùng bảng `DEFAULT_ACCESS`
theo tag `highway` của OSM làm **giả định QA** (ví dụ `footway` chỉ cho foot,
`motorway` không cho foot). Đây không phải access pháp lý tại Hòa Lạc. Mọi kết
luận access vẫn thuộc `docs/reports/access-rules-review.md` và phải giữ
`unknown` nếu thiếu bằng chứng.

### Định dạng `--pois`

```json
{
  "points": [
    {
      "id": "vnu-ht1",
      "label": "Khu giảng đường HT1",
      "lat": 21.0057,
      "lon": 105.5035,
      "source": "VNU current map",
      "verification_status": "independently_verified_online"
    }
  ]
}
```

Không tự suy ra toạ độ từ ảnh bản đồ. Chỉ đưa điểm vào file này khi có nguồn
và trạng thái xác minh ghi rõ.

### Hạn chế đã biết

- `roads-inventory.csv` không chứa node barrier và POI, nên audit trên CSV
  không kết luận được về barrier/POI; phải chạy lại trên `.osm` gốc.
- CSV chỉ chứa các way cắt vùng study polygon; đường nối ra ngoài vùng có thể
  không xuất hiện, nên near-miss/crossing chỉ phản ánh phạm vi inventory.
- Connected components tính trên graph **vô hướng**. Chưa kết luận được
  reachability có hướng (oneway, access một chiều); việc đó thuộc Phase 3/4.
- Không có ngưỡng coverage phần trăm tùy ý. `largest_share` chỉ là tỷ lệ node
  trong cụm lớn nhất, không phải "độ phủ đạt yêu cầu".

## 2. `check_algorithm_inputs.py`

```bash
python scripts/topology/check_algorithm_inputs.py
python scripts/topology/check_algorithm_inputs.py --json docs/reports/t1-t6-fixtures.json
```

Script đọc `tests/fixtures/routing/t?_*.json`, kiểm tra tiền điều kiện và tự
tính lại lời giải tham chiếu:

| Fixture | Kiểm tra |
|---|---|
| T1 | Trọng số ≥ 0, Dijkstra khớp khoảng cách/đường đi, không lặp đỉnh |
| T2 | `h(goal)=0`, admissible, consistent, A* khớp Dijkstra |
| T3 | Rank là hoán vị, shortcut khớp khoảng cách thật, landmark LB ≤ khoảng cách thật |
| T4 | `arrival(t) ≥ t`, FIFO đơn điệu, phát hiện phản ví dụ FIFO, earliest arrival |
| T5 | k ≥ 1, trọng số > 0, đường không lặp/không trùng, chi phí không giảm |
| T6 | `stop_times` tăng dần, `dep ≥ arr`, earliest arrival khớp CSA |

Đây là oracle ban đầu cho Phase 4; khi cài T1–T6, dùng cùng fixture để so sánh
kết quả và bổ sung property/mutation test theo R3.
