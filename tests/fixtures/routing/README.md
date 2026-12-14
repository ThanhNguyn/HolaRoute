# Fixture đầu vào cho T1–T6

Bộ fixture nhỏ, tự chứa, dùng làm **oracle/unit test ban đầu** cho Phase 4.
Mỗi file mô tả graph, truy vấn, kết quả mong đợi và tiền điều kiện của thuật
toán tương ứng.

| File | Thuật toán | Nội dung chính |
|---|---|---|
| `t1_dijkstra.json` | T1 — Dijkstra | Graph có hướng, 3 truy vấn, đường đi tối ưu |
| `t2_astar.json` | T2 — A* | Toạ độ 1D, heuristic `d/v_max`, kiểm tra admissible/consistent |
| `t3_hierarchical.json` | T3 — Bidirectional/ALT/CH | Rank, shortcut, landmark lower bound |
| `t4_time_dependent.json` | T4 — Time-dependent Dijkstra | Hàm bậc thang, FIFO, phản ví dụ FIFO |
| `t5_yen.json` | T5 — Yen k shortest | 3 đường không lặp, chi phí phân biệt |
| `t6_transit.json` | T6 — CSA/RAPTOR | Trip/stop_times, earliest arrival, chuyển tuyến |

## Chạy kiểm tra

```bash
python scripts/topology/check_algorithm_inputs.py
```

Kết quả mong đợi: `6/6 fixture PASS`.

## Quy ước

- Toạ độ T2 là 1D có chủ đích để heuristic `|x−x_goal|` thoả mãn cả
  admissible và consistent; không dùng làm dữ liệu địa lý.
- T3 là graph vô hướng (mỗi cạnh có hai chiều) để landmark/ALT có khoảng cách
  hữu hạn; shortcut phải khớp khoảng cách thật.
- T4 ghi rõ một cạnh **cố tình vi phạm FIFO** để kiểm tra phát hiện lỗi, không
  dùng cạnh đó trong truy vấn.
- T5 chọn trọng số không trùng để thứ tự k đường không mơ hồ.
- T6 dùng thời gian giây, không âm; chờ và chuyển tuyến được phép.

## Chưa có trong bộ fixture này

- Điểm test trên bản đồ Hòa Lạc (POI/lối vào đã xác minh) — chờ toạ độ từ
  nguồn VNU/khảo sát; xem `scripts/topology/README.md` mục `--pois`.
- Graph lớn N1–N4, OSRM, GTFS thật — thuộc Phase 7/8.
- Property-based/mutation test — bổ sung khi cài T1–T6.
