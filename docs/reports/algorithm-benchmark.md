# Báo cáo benchmark thuật toán — Phase 8 (`N1`, `N2`, `R8`)

> **Ngày chạy N1/R8:** 25/12/2026 · **Commit đo:** `da66f06` (trên cơ sở `387b1a6`; raw N1 ghi `387b1a6+dirty` vì đo ngay trước khi commit hai file code/harness)  
> **Lệnh tái lập N1/R8:** `python benchmarks/run.py --size 25 --queries 10000 --seed 20261225 --warmup 50`  
> **Ngày chạy N2 (DIMACS, C++20):** 26/12/2026 · **Commit đo:** `fab58ab`  
> **Lệnh tái lập N2:** `python benchmarks/run_n2.py --queries 1000 --seed 20261225 --warmup 20 --repeats 3 --witness-settle-limit 200`  
> **Raw data:** [`benchmarks/results/summary.csv`](../../benchmarks/results/summary.csv), [`benchmarks/results/raw/n1-synthetic-25x25-summary.json`](../../benchmarks/results/raw/n1-synthetic-25x25-summary.json), [`n1-synthetic-25x25-queries.csv`](../../benchmarks/results/raw/n1-synthetic-25x25-queries.csv), [`r8-dijkstra-hotpath-before-after.json`](../../benchmarks/results/raw/r8-dijkstra-hotpath-before-after.json), [`n2-dimacs9-fla-summary.json`](../../benchmarks/results/raw/n2-dimacs9-fla-summary.json), [`n2-dimacs9-fla-queries.csv`](../../benchmarks/results/raw/n2-dimacs9-fla-queries.csv)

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
- **Bottleneck `ch` Python (không dùng để kết luận `N2`):** bản `ch` Python thuần chậm hơn Dijkstra `6.9×` (`0.15×`) và duyệt nhiều đỉnh hơn (`1337.0`), do chi phí `dict`/shortcut dày và thiếu cấu trúc CSR + witness-search pruning. Bản **C++20 CSR** cho `N2` quy mô `10^6` đỉnh đã được cài và đo riêng ở mục 4; bản Python vẫn giữ cho `N1`/hợp đồng `F4`.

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

## 4. Kết quả `N2` — DIMACS 9th FLA distance (C++20 Dijkstra & CH)

- **Dataset:** DIMACS 9th USA-road FLA distance `DCSR` (`1.070.376` nodes, `2.712.798` directed arcs; SHA-256 `396cee04…b4d17` khớp `data/processed/benchmarks/dimacs9-fla/manifest.json`; weights giữ nguyên số nguyên DIMACS, không suy diễn đơn vị). **Không trộn** với OSM Hà Nội city-wide hay Hòa Lạc.
- **Môi trường đo:** cùng máy N1 `Intel Core i5-1035G1`, `8` logical cores, `7.77 GB RAM`, `Windows 10 (10.0.19045)`; compiler `g++ 15.2.0` (MSYS2 UCRT), build `g++ -O3 -std=c++20 -Wall -Wextra -o build/n2_bench.exe engine/native/n2_bench.cpp -lpsapi`; harness Python `3.14.3`.
- **Query set cố định:** [`benchmarks/queries/n2-dimacs9-fla.json`](../../benchmarks/queries/n2-dimacs9-fla.json), `seed=20261225`, `1.000` cặp phân tầng theo khoảng cách Euclid trên tọa độ thô (`near=334`, `medium=333`, `far=333`; ngưỡng tọa độ thô `q33=1.693.035,73`, `q67=3.213.499,52`; không quy đổi CRS/đơn vị). BFS xuôi + ngược từ node 0 phủ đủ `1.070.376/1.070.376` đỉnh ⇒ đồ thị **liên thông mạnh**, không tồn tại cặp `unreachable` trong dataset này (đã kiểm, không bịa cặp unreachable).
- **Giao thức:** warm-up `20`, `3` lần lặp `× 1.000` truy vấn, không cắt timeout (mọi truy vấn đều được đo; outlier giữ nguyên trong raw), so khớp **chính xác số nguyên** với Dijkstra trước khi tính hiệu năng.

| Thuật toán | Preprocess (ms) | Median (ms) | IQR (ms) | P90 (ms) | P95 (ms) | Min (ms) | Max (ms) | Median popped | Mismatch | Speedup vs Dijkstra |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `dijkstra` | `0.00` | `130.3313` | `138.2943` | `239.3785` | `260.4627` | `0.0345` | `474.8815` | `512.218` | `0` | `1.00×` |
| `ch` (C++20) | **`140117.311`** | **`1.1269`** | `0.5856` | `1.8886` | `2.3586` | `0.2675` | `6.4009` | **`1.522,5`** | **`0`** | **`115.66×`** |

- **Correctness:** `3.000/3.000` dòng so sánh (`1.000 × 3` lần lặp) khớp cost tuyệt đối với Dijkstra, **`0` mismatch**; test `tests/test_n2_native_bench.py` cũng đối chiếu CH với Dijkstra/oracle trên đồ thị ngẫu nhiên không liên thông.
- **Tách giai đoạn & bộ nhớ:** `load_ms=64.313`; `CH preprocess=140.117 s` (`2.34 phút`); `index_bytes=83.842.988 B` (`79.96 MiB`, gồm `6.273.331` upward edges hai chiều); `peak RSS=466.54 MB`; `shortcuts=3.598.523`; `witness_searches=3.145.181`; `lazy_reinsertions=25.859`; `witness_settle_limit=200`.
- **Ngưỡng nguyên văn `N2` (DIMACS distance):**

| Điều kiện | Ngưỡng | Kết quả thật | Kết luận |
|---|---:|---:|---|
| CH preprocessing | `< 15 phút` | `2.34 phút` (`140.117 s`) | **Đạt** |
| Median CH query | `< 5 ms` | `1.1269 ms` | **Đạt** |
| Speedup vs Dijkstra một chiều | `≥ 100×` | `115.66×` | **Đạt** |

- **Biến thiên giữa 3 lần lặp:** median Dijkstra `133.9414 / 127.9738 / 128.5281 ms`; median CH `1.1955 / 1.0454 / 1.1568 ms`; speedup `112.038× / 122.416× / 111.107×` (IQR của median CH `0.075 ms`, Dijkstra `2.98 ms`). Speedup tổng thể nằm sát ngưỡng `100×`; không ổn định hóa hay xóa outlier.
- **Theo nhóm query:**

| Nhóm | Dijkstra median (ms) | CH median (ms) | Speedup | Dijkstra popped | CH popped |
|---|---:|---:|---:|---:|---:|
| `near` | `47.3837` | `0.9598` | **`49.37×`** | `197.122,5` | `1.330,5` |
| `medium` | `146.4920` | `1.1721` | `124.98×` | `569.085` | `1.554` |
| `far` | `214.4095` | `1.2442` | `172.33×` | `893.126` | `1.631` |

  - **Trường hợp chưa đạt theo nhóm:** nhóm `near` chỉ đạt `49.37×` (`< 100×`), vì Dijkstra một chiều dừng sớm trên cặp gần trong khi CH vẫn tốn ~`1.330` popped; ngưỡng tổng thể `≥ 100×` đạt được nhờ nhóm `medium`/`far`. Có `max CH = 6.4009 ms > 5 ms` ở outlier nhưng median `< 5 ms`; tất cả được giữ trong raw CSV.
- **Giới hạn & việc chưa chạy:**
  - **Đã chạy hoàn tất OSM Hà Nội city-wide của `N2` (26/12/2026, `i5-13420H` / `15.7 GB RAM` / `MSYS2 g++ -O3 -std=c++20`, chuyển `HRAG/HRWD → DCSR` bằng `scripts/convert_hrag_hrwd_to_dcsr.py`, `1.000 × 3` repeats):** `nodes=1.065.435`, `edges=2.256.523`, `load=38.374 ms`, **`CH preprocess=66.108 s` (`1.10 phút < 15 phút`)**, `Dijkstra median=116.6432 ms` (`IQR=235.5608 ms`, `p95=446.2079 ms`), **`CH median=0.7245 ms`** (`IQR=0.7043 ms`, `p95=2.6263 ms < 5 ms`), **`speedup=161.01× ≥ 100×`**, **`3.000/3.000`, `0` mismatch**, `index=65.566.724 B`, `peak RSS=421.31 MB` (`long=227.25×`, `medium=89.65×`, `short=23.25×`, `unreachable=564.37×`) — raw tại [`n2-osm-hanoi-distance-meta.json`](../../benchmarks/results/raw/n2-osm-hanoi-distance-meta.json) & [`n2-osm-hanoi-distance-queries.csv`](../../benchmarks/results/raw/n2-osm-hanoi-distance-queries.csv).
  - **Đã chạy bổ sung graph DIMACS travel-time (26/12/2026, máy `i5-13420H` / `15.7 GB RAM` / `MSYS2 g++ -O3 -std=c++20`, cùng `n2-dimacs9-fla.json` `1.000 × 3` repeats):** `load=65.155 ms`, `CH preprocess=56.349 s` (`0.94 phút` `< 15 phút`), `Dijkstra median=112.4356 ms` (`IQR=138.5175 ms`, `p95=276.9080 ms`), `CH median=0.3446 ms` (`IQR=0.3955 ms`, `p95=1.0007 ms` `< 5 ms`), **`speedup=326.28×`** (`≥ 100×`), **`0` mismatch**, `index=78.971.924 B`, `peak RSS=465.09 MB` — raw tại [`n2-dimacs9-fla-travel-time-meta.json`](../../benchmarks/results/raw/n2-dimacs9-fla-travel-time-meta.json) & [`n2-dimacs9-fla-travel-time-queries.csv`](../../benchmarks/results/raw/n2-dimacs9-fla-travel-time-queries.csv).
  - **Đã chạy bổ sung `N3` (OSRM CH đối chứng trên cùng `hanoi-citywide.osm.pbf`, 27/12/2026, Docker `ghcr.io/project-osrm/osrm-backend:latest`, profile `/opt/car.lua`, `1.000` cặp truy vấn cùng `n2-provisional-osm-hanoi-distance-draft.json`, `warmup=20`):**
    - `osrm-extract`: `906.579` nodes, `967.255` edges, **`815` turn restrictions**; `osrm-contract` (CH): **`64.412 s`** (`56.427 s` contraction, `3.443.556` edges, **`329.54 MiB`** peak RAM) — tương đương HolaRoute C++20 (`66.108 s`, `421.305 MB`).
    - Thời gian truy vấn: OSRM CH qua **HTTP Docker** `median=4.333 ms` (`IQR=12.598 ms`, `p90=25.035 ms`, `p95=27.777 ms`, `max=44.437 ms`); không so trực tiếp với HolaRoute C++20 `0.7245 ms` in-process do overhead HTTP/JSON.
    - Khả đạt & độ dài: `both_reachable=750`, `both_unreachable=70`, `n2_only=0`, `osrm_only=180` (do OSRM tự snap sang thành phần liên thông gần nhất). Trên `750` cặp chung: median chênh lệch **`2.122,97 m` (`8,28%`)**, `223/750` trong `±5%`, `45/750` trong `±1%`, `739` cặp OSRM dài hơn (tối ưu **duration** theo `car.lua` + `815` cấm rẽ), `8` cặp ngắn hơn (snap khác điểm).
    - Raw: [`n3-osrm-hanoi-summary.json`](../../benchmarks/results/raw/n3-osrm-hanoi-summary.json), [`n3-osrm-hanoi-queries.csv`](../../benchmarks/results/raw/n3-osrm-hanoi-queries.csv).
  - `N4` do Thành chạy riêng tại `benchmarks/run_n4.py` (`1.000/1.000`, xem journal/phase 8), không nằm trong harness này.

## 5. Lean 4 (`M6`) — chạy lại Phase 8
- **Lệnh:** `& "$HOME\.elan\bin\lean.exe" engine\lean\AStarConsistency.lean`
- **Kết quả:** `LEAN_EXIT=0` với `Lean 4.37.1` (`x86_64-w64-windows-gnu`, commit `6be762c4`); tệp không chứa `sorry`, `admit` hay custom `axiom`.
- Phạm vi chứng minh vẫn như Phase 4: `consistent_implies_admissible` và `reduced_cost_nonneg` trên `Nat`; phần heuristic `float`/Haversine được kiểm bằng test đối chiếu Dijkstra, không nằm trong Lean.

## 6. Kiểm chứng & hạng mục còn mở
- **Đã chạy lại:** `python -m mypy scripts engine api benchmarks` (0 lỗi/54 file); `pytest -q tests/test_n2_native_bench.py tests/routing tests/api` (**79 passed**); Lean 4 `LEAN_EXIT=0`; harness `N1` 10.000 truy vấn và `N2` DIMACS `1.000 × 3` truy vấn.
- **`N2`:** DIMACS 9th FLA distance **đạt đủ 3 ngưỡng nguyên văn** (`2.34 phút`, `1.1269 ms`, `115.66×`, `0` mismatch); **OSM Hà Nội city-wide chưa đo** nên `N2` còn mở một nửa, chưa đóng điều kiện.
- **`N3`** (OSRM đối chứng trên cùng snapshot OSM): **chưa chạy** — chưa có OSRM local.
- **`N4`:** đã chạy riêng bởi Thành (`benchmarks/run_n4.py`, `1.000/1.000` truy vấn lịch sử 2018, `reach_mismatch=0`, `oracle_mismatch=0`), không chạy lại trong harness Trí.
- **Hạ tầng đo:** `load_ms`, `peak_memory_mb`, `index_bytes` đã tách riêng cho `N2`; `N1` synthetic vẫn dùng số liệu Python hiện có; query set `N2` có phân tầng near/medium/far và bằng chứng không có cặp unreachable trên graph liên thông mạnh.
