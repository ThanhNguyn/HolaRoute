# Báo cáo benchmark thuật toán — Phase 8 (`N1`, `R8`)

> **Ngày chạy:** 25/12/2026  
> **Commit gốc:** `28cdd77` (`phase-8-tri-benchmarks` từ `phase-8`)  
> **Lệnh tái lập:** `python benchmarks/run.py --size 25 --queries 10000 --seed 20261225 --warmup 50`  
> **Raw data:** [`benchmarks/results/summary.csv`](../../benchmarks/results/summary.csv), [`benchmarks/results/raw/n1-synthetic-25x25-summary.json`](../../benchmarks/results/raw/n1-synthetic-25x25-summary.json)

## 1. Môi trường & dataset
- **Máy đo:** `Intel64 Family 6 Model 186 Stepping 2` (`i5-13420H`), `15.7 GB RAM`, `Windows 11 (10.0.26300)`, `Python 3.12.10`.
- **Dataset:** `synthetic-grid-25x25` (`625` nodes, `2.400` directed edges, `seed=20261225`, `warmup=50`, `10.000` truy vấn/thuật toán).
- **Lưu ý minh bạch:** đây là **lưới tổng hợp** phục vụ kiểm chứng `N1` correctness + profiling `R8` trên engine Python thuần — **không** phải đồ thị Hòa Lạc thật (`access=unknown`) và **không** thay thế `N2` (OSM Hà Nội city-wide + DIMACS 9th FLA).

## 2. Kết quả `N1` (10.000 truy vấn/thuật toán, 0 mismatch)

| Thuật toán | Preprocess (ms) | Median (ms) | IQR (ms) | P90 (ms) | P95 (ms) | Max (ms) | Median popped | Mismatch | Speedup vs Dijkstra |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `dijkstra` | `0.00` | `0.971` | `1.485` | `3.878` | `5.143` | `53.250` | `362.0` | `0` | `1.00×` |
| `astar` | `0.00` | `0.275` | `0.387` | `0.859` | `1.111` | `82.303` | `126.0` | `0` | **`3.53×`** |
| `bidirectional` | `0.00` | `0.459` | `0.542` | `1.024` | `1.226` | `5.558` | `232.0` | `0` | **`2.12×`** |
| `alt` | `42.51` | `0.359` | `0.614` | `1.346` | `1.682` | `5.617` | **`65.5`** | `0` | **`2.71×`** |
| `ch` | `2935.54` | `13.138` | `18.558` | `39.936` | `50.795` | `226.658` | `1337.0` | `0` | **`0.07×`** |

### Phân tích trung thực
- **Correctness (`N1`):** **50.000/50.000** lượt truy vấn (`10.000 × 5` thuật toán) có **`0` mismatch** so với Dijkstra (`tol = 1e-6`).
- **Tốc độ & đỉnh duyệt:** `alt` giảm số đỉnh duyệt mạnh nhất (`65.5` so với `362.0`, giảm `5.5×`), trong khi `astar` đạt median nhanh nhất (`0.275 ms`, `3.53×`).
- **Bottleneck `ch` (chưa đạt ngưỡng `N2`):** bản `ch` Python thuần hiện chậm hơn Dijkstra `13.5×` (`0.07×`) và duyệt nhiều đỉnh hơn (`1337.0`), do chi phí `dict`/shortcut dày và thiếu cấu trúc CSR + witness-search pruning. Cần cài lại ở **C++20 CSR** khi chạy `N2` quy mô `10^6` đỉnh.

## 3. Kết quả `R8` — tối ưu trước/sau & `cProfile`
- **Tối ưu tái sử dụng `ALTIndex` (100 truy vấn):**
  - Trước (rebuild index mỗi query): **`6702.153 ms`**
  - Sau (dùng lại index prebuilt): **`322.544 ms`**
  - Speedup: **`20.78×`**
- **Top hotspot `cProfile` (200 truy vấn Dijkstra, `1.628 s`):**
  1. `_dijkstra_raw` (`algorithms.py:138`): `0.909 s` internal / `1.568 s` cumtime
  2. `dict.get` (`485.949` calls): `0.234 s`
  3. Dataclass `__init__` (`140.374` calls — cấp phát `SearchTraceEvent`): `0.159 s`
  4. `RoutingEdge.weight` (`251.107` calls): `0.085 s`

## 4. Hạng mục còn mở (không che giấu)
- **`N2`** (OSM Hà Nội city-wide `1.06M` nodes + DIMACS 9th FLA — URL gốc vẫn HTTP 404): chưa chạy; ngưỡng `CH < 15 min`, `< 5 ms`, `≥ 100×` **chưa đạt**.
- **`N3`** (OSRM đối chứng) và **`N4`** (`10^3` GTFS queries trên `hanoi_gtfs_am`): chưa chạy đầy đủ trong harness này.
- Lean 4 (`M6`) chưa chạy lại local ở Phase 8.
