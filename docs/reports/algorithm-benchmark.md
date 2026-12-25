# Báo cáo benchmark thuật toán — Phase 8 (`N1`, `R8`)

> **Ngày chạy:** 25/12/2026  
> **Commit đo:** `da66f06` (trên cơ sở `387b1a6`; raw N1 ghi `387b1a6+dirty` vì đo ngay trước khi commit hai file code/harness)  
> **Lệnh tái lập:** `python benchmarks/run.py --size 25 --queries 10000 --seed 20261225 --warmup 50`  
> **Raw data:** [`benchmarks/results/summary.csv`](../../benchmarks/results/summary.csv), [`benchmarks/results/raw/n1-synthetic-25x25-summary.json`](../../benchmarks/results/raw/n1-synthetic-25x25-summary.json), [`n1-synthetic-25x25-queries.csv`](../../benchmarks/results/raw/n1-synthetic-25x25-queries.csv), [`r8-dijkstra-hotpath-before-after.json`](../../benchmarks/results/raw/r8-dijkstra-hotpath-before-after.json)

## 1. Môi trường & dataset
- **Máy đo lần này:** `Intel(R) Core(TM) i5-1035G1 CPU @ 1.00GHz`, `8` logical cores, `7.77 GB RAM`, `Windows 10 (10.0.19045)`, `Python 3.14.3` (CPython). Theo methodology §1, môi trường khác máy khóa `i5-13420H` được ghi đầy đủ trong metadata raw; số liệu hai máy không so sánh trực tiếp.
- **Dataset:** `synthetic-grid-25x25` (`625` nodes, `2.400` directed edges, `seed=20261225`, `warmup=50`, `10.000` truy vấn/thuật toán).
- **Lưu ý minh bạch:** đây là **lưới tổng hợp** phục vụ kiểm chứng `N1` correctness + profiling `R8` trên engine Python thuần — **không** phải đồ thị Hòa Lạc thật (`access=unknown`) và **không** thay thế `N2` (OSM Hà Nội city-wide + DIMACS 9th FLA). Query set hiện là cặp ngẫu nhiên đều trên lưới liên thông, chưa phân tầng khoảng cách/unreachable như protocol §4.

## 2. Kết quả `N1` (10.000 truy vấn/thuật toán, 0 mismatch)

| Thuật toán | Preprocess (ms) | Median (ms) | IQR (ms) | P90 (ms) | P95 (ms) | Max (ms) | Median popped | Mismatch | Speedup vs Dijkstra |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `dijkstra` | `0.00` | `1.913` | `1.991` | `3.708` | `4.151` | `11.193` | `362.0` | `0` | `1.00×` |
| `astar` | `0.00` | `1.084` | `1.452` | `3.103` | `3.913` | `11.558` | `126.0` | `0` | **`1.77×`** |
| `bidirectional` | `0.00` | `1.759` | `1.956` | `3.749` | `4.332` | `17.472` | `232.0` | `0` | **`1.09×`** |
| `alt` | `18.56` | `1.524` | `2.471` | `5.489` | `6.757` | `29.706` | **`65.5`** | `0` | **`1.26×`** |
| `ch` | `1584.01` | `13.226` | `14.975` | `31.010` | `37.062` | `85.940` | `1337.0` | `0` | **`0.15×`** |

### Phân tích trung thực
- **Correctness (`N1`):** **50.000/50.000** dòng raw (`10.000 × 5` thuật toán) có `status=ok` và **`0` mismatch** so với Dijkstra (`tol = 1e-6`); từng truy vấn nằm trong [`n1-synthetic-25x25-queries.csv`](../../benchmarks/results/raw/n1-synthetic-25x25-queries.csv).
- **Tốc độ & đỉnh duyệt:** `astar` nhanh nhất theo median (`1.084 ms`, `1.77×`); `alt` giảm số đỉnh duyệt mạnh nhất (`65.5` so với `362.0`, giảm `5.5×`) nhưng chi phí tra landmark làm median chậm hơn `astar`.
- **Biến thiên lớn:** IQR xấp xỉ median trên laptop; raw giữ nguyên mọi outlier, không xóa. Phân vị chỉ mang tính tham khảo cho mẫu phần cứng này.
- **Bottleneck `ch` (chưa đạt ngưỡng `N2`):** bản `ch` Python thuần chậm hơn Dijkstra `6.9×` (`0.15×`) và duyệt nhiều đỉnh hơn (`1337.0`), do chi phí `dict`/shortcut dày và thiếu cấu trúc CSR + witness-search pruning. Cần cài lại ở **C++20 CSR** khi chạy `N2` quy mô `10^6` đỉnh.

## 3. Kết quả `R8` — tối ưu trước/sau & `cProfile`

### 3.1 Tái sử dụng `ALTIndex` (100 truy vấn × 3 lần lặp)
- **Trước (rebuild index mỗi query):** runs `4795.159 / 4829.304 / 4927.029 ms`, median **`4829.304 ms`**, IQR `65.935 ms`.
- **Sau (dùng lại index prebuilt):** runs `222.914 / 222.737 / 217.979 ms`, median **`222.737 ms`**, IQR `2.468 ms`.
- **Speedup median:** **`21.68×`**. Đây là tối ưu vòng đời index ở harness/API, không phải cải thiện thuật toán query.

### 3.2 Tối ưu hot-path Dijkstra (1000 truy vấn × 3 lần lặp, `seed=20261225`)
- **Trước (`387b1a6`):** runs `1082.146 / 1227.393 / 2514.657 ms`, median **`1227.393 ms`** (`1.2274 ms/query`).
- **Sau (`da66f06`: local hóa heap/dict và chọn trực tiếp `length_m`/`time_s` trong `_dijkstra_raw`):** runs `999.495 / 953.547 / 2221.562 ms`, median **`999.495 ms`** (`0.9995 ms/query`).
- **Speedup median:** **`1.23×`**; outlier được giữ nguyên trong raw. Hành vi trace và tie-break giữ nguyên, được kiểm bằng `pytest tests/routing`.
- **Top hotspot `cProfile` (200 truy vấn Dijkstra):**
  - Trước: `1.550 s`, `1.265.262` function calls; `_dijkstra_raw` `0.870 s` tottime; `RoutingEdge.weight` `251.107` calls (`0.068 s`); `dict.get` `485.949` calls (`0.211 s`).
  - Sau: `1.374 s`, `844.145` function calls; `_dijkstra_raw` `0.744 s` tottime; `dict.get` `315.939` calls (`0.147 s`); `RoutingEdge.weight` đã bị loại khỏi hot path. Lần chạy harness mới sau tối ưu ghi `1.240 s` / `844.145` calls.
  - Hotspot còn lại: cấp phát `SearchTraceEvent` (`140.374` calls, `0.207 s`) và heap ops; không bỏ trace vì hợp đồng F4 yêu cầu `search_trace` khớp `search_stats`.

## 4. Lean 4 (`M6`) — chạy lại Phase 8
- **Lệnh:** `& "$HOME\.elan\bin\lean.exe" engine\lean\AStarConsistency.lean`
- **Kết quả:** `LEAN_EXIT=0` với `Lean 4.37.1` (`x86_64-w64-windows-gnu`, commit `6be762c4`); tệp không chứa `sorry`, `admit` hay custom `axiom`.
- Phạm vi chứng minh vẫn như Phase 4: `consistent_implies_admissible` và `reduced_cost_nonneg` trên `Nat`; phần heuristic `float`/Haversine được kiểm bằng test đối chiếu Dijkstra, không nằm trong Lean.

## 5. Kiểm chứng & hạng mục còn mở
- **Đã chạy lại:** `python -m mypy scripts engine api benchmarks` (0 lỗi/46 file); `pytest -q tests/routing tests/api` (77 passed); Lean 4 `LEAN_EXIT=0`; harness `N1` 10.000 truy vấn.
- **`N2`** (OSM Hà Nội city-wide `1.06M` nodes + DIMACS 9th FLA): **chưa chạy**; ngưỡng nguyên văn `CH preprocessing < 15 min`, `median query < 5 ms`, `speedup ≥ 100×` **chưa đạt/không tuyên bố đạt** (kết quả `ch` hiện tại `0.15×` trên lưới tổng hợp).
- **`N3`** (OSRM đối chứng) và **`N4`** (`10^3` GTFS queries trên `hanoi_gtfs_am`): **chưa chạy** trong harness này.
- **Hạ tầng đo còn thiếu:** `peak_memory_mb`, `index_bytes`, `load_ms` tách riêng và query set phân tầng/unreachable sẽ bổ sung khi chạy N2/N4.
