# Phương pháp đánh giá thực nghiệm — Phase 8 (`8.1`)

> **Ngày chốt thiết kế:** 25/12/2026  
> **Nhánh:** `phase-8-thanh-report` (trỏ vào `phase-8` từ `main` `8d800e9`)  
> **Nguyên tắc:** khóa giao thức, seed và môi trường **trước** khi đo; không sửa ngưỡng `N1–N4` và không bịa số liệu khi chưa có raw CSV/JSON.

## 1. Môi trường chuẩn bị đo (khóa máy cục bộ của Thành)

| Thành phần | Giá trị đã xác minh |
|---|---|
| CPU | `13th Gen Intel(R) Core(TM) i5-13420H` |
| RAM | `15.7 GB` |
| OS | `Microsoft Windows 11 Enterprise` |
| Runtime | `Python 3.12.10` (`.venv`) |
| Commit gốc | `8d800e9` (sau khi merge PR #51 / Phase 7) |

*Lưu ý:* khi Thịnh/Trí chạy benchmark trên máy khác, phải ghi thêm hardware/OS/runtime/compiler (`g++`/`clang++` cho C++20 nếu có) riêng vào metadata của từng file raw.

## 2. Bộ dữ liệu & trạng thái sẵn sàng

| Mã | Dataset | Vai trò | Trạng thái / giới hạn |
|---|---|---|---|
| Sản phẩm | ĐHQGHN Hòa Lạc (`hoa-lac-study-area.geojson` `1.000,18 ha`, 899 way core, 87 POI KML, 48 điểm OSM enrichment) | Đánh giá địa phương (`F2–F6`) | `access-decisions.csv` 5.394 dòng vẫn `unknown` (fail-closed) chờ E2/VNU; `graph` snapshot `2026-12-13` vs `valid` `2026-12-14` |
| `N2` (1) | OSM Hà Nội city-wide (`data/manifests/osm-hanoi-citywide.json`) | Benchmark quy mô lớn (`1.065.435` nodes / `2.256.523` edges) | Đã cắt PBF; cần harness `benchmarks/run.*` |
| `N2` (2) | DIMACS 9th FLA (`data/manifests/dimacs-usa-road-d-fla.json`, `1.070.376` nodes / `2.712.798` arcs) | Benchmark bắt buộc ~10^6 đỉnh | URL gốc `diag.uniroma1.it` trả HTTP 404 (đã kiểm 24/12/2026); cần mirror hợp lệ có SHA-256 hoặc ghi nhận blocker nếu vẫn 404 |
| `N3` | OSRM trên cùng snapshot OSM Hà Nội | Đối chứng engine công nghiệp | Chưa cài/chạy OSRM local |
| `N4` / `F7` | World Bank Hanoi GTFS 2018 (`data/raw-repo/data/raw/gtfs/hanoi_gtfs_am/`, 7.670 stops, 97.093 connections) | Benchmark `10^3` truy vấn CSA vs time-expanded Dijkstra | Dữ liệu lịch sử 2018 (không phải lịch 2026); `engine/routing/transit.py` đã test pass trên `hanoi_gtfs_am` |

## 3. Ánh xạ yêu cầu / rubric → bằng chứng (`N1–N4`, `R8`)

| Tiêu chí | Định nghĩa đo / ngưỡng đề | Bằng chứng bắt buộc | Trạng thái |
|---|---|---|---|
| `N1` | ≥ `10^4` truy vấn ngẫu nhiên, seed cố định; mọi thuật toán shortest-path khớp cost với Dijkstra | Raw CSV/JSON, seed, tỉ lệ mismatch = `0`, median/IQR query time & đỉnh duyệt | Chờ chạy (Trí) |
| `N2` | OSM Hà Nội city-wide + DIMACS 9th FLA (~10^6 đỉnh); **ngưỡng nguyên văn:** CH preprocessing `< 15 phút`, median query `< 5 ms`, speedup `≥ 100×` so với Dijkstra 1 chiều | Raw CSV/JSON, kích thước index, tách riêng load/preprocess/query; ghi số thật dù không đạt | Chờ chạy (Thịnh/Trí) |
| `N3` | OSRM trên cùng snapshot OSM & query set | Bảng so route length, query time, preprocessing time + khác biệt profile/turn restrictions | Chờ chạy (Thịnh) |
| `N4` | ≥ `10^3` GTFS queries; CSA khớp time-expanded Dijkstra | Raw CSV/JSON đối chiếu `arrival_sec`, tỷ lệ khớp `100%`, query time | Chờ chạy (Thịnh/Trí) |
| `R8` | Lặp benchmark, median/IQR, hardware/software, profiler, ≥ 1 vòng tối ưu có số liệu trước/sau | Script `benchmarks/`, profiler output, bảng before/after | Chờ chạy (Trí) |

## 4. Giao thức đo cố định

1. **Seed cố định:** `seed = 20261225` cho sinh cặp `(source, target)` phân tầng theo khoảng cách (ngắn/vừa/xa) và gồm cả cặp `unreachable`.
2. **Tách giai đoạn:** luôn đo tách riêng `load_ms`, `preprocess_ms`, `query_ms`, `peak_memory_mb`, `index_bytes`.
3. **Warm-up & lặp:** warm-up trước khi đo; lặp tối thiểu `3` lần (ghi đủ `raw` không xóa outlier); báo `median`, `IQR`, `p90`, `p95`, `min`, `max`, số `timeout`.
4. **Kiểm correctness trước hiệu năng:** truy vấn nào lệch cost so với Dijkstra (tolerance `1e-6` với float) được ghi là **correctness failure**, không tính vào tốc độ.
5. **Không so sánh khập khiễng:** không so trực tiếp latency giữa đồ thị khác semantics (directed/undirected, weighted/unweighted, quy mô hoặc phân bố truy vấn).
6. **Cấu trúc lưu raw:** `benchmarks/results/raw/<dataset>-<algo>-<date>.{csv,json}` và bảng tổng hợp `benchmarks/results/summary.csv`.
