# BÁO CÁO BÀI TẬP LỚN — HỌC PHẦN TOÁN RỜI RẠC

**Đề tài 18 (ViRoute):** Tìm đường đô thị đa phương tiện trên dữ liệu OpenStreetMap  
**Tên sản phẩm:** **HolaRoute** — Hệ thống định tuyến đa phương tiện khu đô thị ĐHQGHN tại Hòa Lạc  
**Trường:** Trường Đại học Việt Nhật – Đại học Quốc gia Hà Nội (Khoa Khoa học và Kỹ thuật máy tính)  
**Nhóm thực hiện:**
- Nguyễn Tuấn Thành (`25112107`) — Nhóm trưởng
- Nguyễn Quang Thịnh (`25112108`)
- Bùi Minh Trí (`25112116`)

**Ngày hoàn thiện báo cáo:** 27/12/2026 · **Phiên bản mã nguồn:** `v1.0` (nhánh `fix/demo-buffer-and-snap-200m`, commit `7101b51` + bản hoàn thiện báo cáo)  
**Triển khai trực tuyến:** Frontend (Vercel): `https://holaroute.vercel.app/` · Backend (Render, `Dockerfile.api`) · Repo: `https://github.com/ThanhNguyn/HolaRoute`

---

## Chương 1. Mở đầu

### 1.1 Bài toán thực tiễn và người dùng mục tiêu
Khu đô thị Đại học Quốc gia Hà Nội (ĐHQGHN) tại Hòa Lạc (`1.000,18 ha`) đang mở rộng nhanh với nhiều cụm giảng đường (`HT1`, `HT2/HT2A`, `HT3/HT3A`, `HT4`), trường thành viên (VJU, UET), khu thể thao, trung tâm QP&AN và mạng tuyến xe buýt nội khu/kết nối Hà Nội. Sinh viên, giảng viên và khách đến campus cần một công cụ định tuyến minh bạch cho phép:
- So sánh tuyến theo **độ dài (`shortest`)** và **thời gian ước tính (`fastest`)** giữa **3 phương tiện đường bộ** (`đi bộ`, `xe máy`, `ô tô`) và **đa phương thức đi bộ – xe buýt (`F7`)**.
- Hiểu rõ nguồn gốc dữ liệu, trạng thái xác minh quyền lưu thông (`access`), vùng tránh (`avoid_area`), tuyến thay thế (`k` tuyến không lặp) và các giả định thời gian.

### 1.2 Phạm vi và giới hạn sản phẩm
- **Địa bàn sản phẩm (`F2–F6`):** Khu đô thị ĐHQGHN tại Hòa Lạc (`hoa-lac-study-area.geojson`, `1.000,18 ha` — phạm vi nghiên cứu tham chiếu, không phải ranh giới pháp lý).
- **Benchmark quy mô lớn (`N2`, `N3`):** Tách riêng khỏi đồ thị sản phẩm Hòa Lạc, gồm **OSM Hà Nội city-wide** (`1.065.435` đỉnh / `2.256.523` cung) và **DIMACS 9th FLA** (`1.070.376` đỉnh / `2.712.798` cung).
- **Giao thông công cộng (`F7`, `N4`):** **World Bank Hanoi GTFS (2018, ca AM)** (`7.670` bến, `97.093` kết nối) — dữ liệu lịch sử công khai, không đại diện lịch 2026.
- **Hướng ngoài phạm vi bản đầu:** xe đạp, Hub Labeling và Customizable Route Planning (CRP) thuộc phần mở rộng.

### 1.3 Đóng góp của nhóm
1. Tự cài đặt đầy đủ lõi thuật toán `T1–T6` (`R1`) bằng Python và **C++20 CSR** cho `N2` quy mô `10^6` đỉnh; NetworkX chỉ dùng đối chứng.
2. Hình thức hóa **Lean 4 (`M6`)** định lý tính nhất quán kéo theo chấp nhận được và chi phí rút gọn không âm cho A* (`engine/lean/AStarConsistency.lean`, **không `sorry`**).
3. Pipeline GIS có manifest, SHA-256, giấy phép rõ ràng, quy tắc fail-closed cho `access` (cấm suy `unknown` thành `allowed`) và loại bỏ đường `construction`/`proposed`.
4. Ứng dụng web hoàn chỉnh (FastAPI + React 19 + MapLibre GL JS v6 + OpenFreeMap + lớp công trình bổ sung Overture `2026-12-16.0` + ảnh vệ tinh Esri đối chứng).
5. Hoàn thành trọn bộ benchmark **`N1`**, **`N2`** (DIMACS `distance`/`travel-time` & OSM Hà Nội đạt đủ 3 ngưỡng C++20), **`N3`** (OSRM CH trên cùng `hanoi-citywide.osm.pbf`, `1.000` cặp truy vấn), **`N4`** (`1.000/1.000` khớp oracle) và tối ưu `R8` có `cProfile`.

---

## Chương 2. Cơ sở toán học

Các khái niệm và định lý dựa trên Giáo trình Toán rời rạc (VNU-VJU, mục 4.2, 4.5, 4.5.6) và tài liệu gốc:
- **Đồ thị có hướng có trọng số:** $G = (V, E, w)$ với $w: E \to \mathbb{R}_{\ge 0}$. Độ dài đường đi $P = (v_0, e_1, v_1, \dots, e_k, v_k)$ là $w(P) = \sum_{i=1}^k w(e_i)$. Khoảng cách ngắn nhất $d(s, t) = \inf \{ w(P) \mid P: s \leadsto t \}$.
- **Dijkstra (1959):** Với $w(e) \ge 0$, thuật toán tham lam duy trì tập $S$ các đỉnh đã cố định thỏa bất biến $\text{dist}[u] = d(s, u)$ với mọi $u \in S$.
- **A* & hàm heuristic:** $h: V \to \mathbb{R}_{\ge 0}$ *chấp nhận được* (admissible) nếu $h(v) \le d(v, t)$, *nhất quán* (consistent) nếu $h(u) \le w(u, v) + h(v)$ và $h(t) = 0$.
- **ALT (Goldberg & Harrelson, 2005):** Dùng tập điểm mốc $L \subseteq V$ và bất đẳng thức tam giác $h_L(u, t) = \max_{\ell \in L} \max(d(\ell, t) - d(\ell, u),\ d(u, \ell) - d(t, \ell)) \le d(u, t)$.
- **Contraction Hierarchies (Geisberger et al., 2008):** Gán thứ tự tuyến tính $\text{rank}: V \to \{1, \dots, |V|\}$, lần lượt co rút đỉnh và chèn cung tắt khi không có đường nhân chứng (witness path) ngắn hơn qua đỉnh hạng cao hơn; đảm bảo tồn tại đường đi ngắn nhất dạng *lên rồi xuống* (up–down path).
- **Tính chất FIFO (T4):** Hàm thời gian di chuyển phụ thuộc thời điểm $w_e(\theta)$ thỏa FIFO nếu $\theta_1 \le \theta_2 \Rightarrow \theta_1 + w_e(\theta_1) \le \theta_2 + w_e(\theta_2)$.
- **Yen (1971):** Tìm $k$ đường đi ngắn nhất không lặp bằng cây nhánh (spur nodes) trên đường đi đã chấp nhận.
- **Connection Scan Algorithm — CSA (Dibbelt et al., 2018):** Quét tuyến tính dãy kết nối sắp tăng theo giờ khởi hành $c = (u, v, \theta_{\text{dep}}, \theta_{\text{arr}})$ kèm lan truyền đi bộ chuyển tuyến để tìm hành trình đến sớm nhất.

---

## Chương 3. Mô hình hóa (M1)

### 3.1 Phát biểu hình thức
- **Dữ liệu vào:** Đồ thị có hướng đa lớp $G_m = (V_m, E_m, w_{\text{len}}, w_{\text{time}, m})$ cho từng phương tiện $m \in \{\text{foot}, \text{motorcycle}, \text{motorcar}\}$; truy vấn $(s, t, m, \text{obj}, \theta_0, k, \Omega)$ với $\text{obj} \in \{\text{shortest}, \text{fastest}\}$, giờ đi $\theta_0$, số tuyến $k \ge 1$, vùng tránh $\Omega \subset \mathbb{R}^2$. Với transit (`F7`): mạng lịch trình $\mathcal{T} = (S, C, F)$ gồm tập bến $S$, kết nối $C$, liên kết đi bộ $F$.
- **Biến quyết định:** Dãy cung hợp lệ $P = (e_1, \dots, e_\ell)$ tạo thành đường đi đơn từ $s$ đến $t$.
- **Ràng buộc:** (1) Mọi cung $e \in P$ có $\text{access}(e, m) = \text{allowed}$; (2) Tôn trọng một chiều theo chế độ (`oneway`, `oneway:foot`, `oneway:motorcycle`, `oneway:motor_vehicle`); (3) $e$ không giao polygon vùng tránh $\Omega$; (4) Đường đi không lặp đỉnh (cho Yen `T5`); (5) Đường công trình `construction`/`proposed` bị loại từ bước tiền xử lý.
- **Hàm mục tiêu:**
  - `shortest`: $\min \sum_{e \in P} w_{\text{len}}(e)$ (mét, không trộn với giây).
  - `fastest`: $\min \sum_{e \in P} w_{\text{time}, m}(e)$ (giây) hoặc đến sớm nhất $\min \theta_{\text{arr}}(t)$ dưới mô hình `F5`/`F7`.

### 3.2 Bảng ánh xạ đối tượng thực tiễn ↔ toán học

| Thực tiễn | Đối tượng toán học | Lưu trữ trong repo |
|---|---|---|
| Giao lộ / điểm nối | Đỉnh $v \in V$ (tọa độ WGS84) | `hoa-lac-topology-nodes.geojson`, `.hrag` |
| Đoạn đường có hướng | Cung $e = (u, v) \in E$ | `hoa-lac-topology-edges.geojson`, `engine/graph/` |
| Chiều dài / thời gian | $w_{\text{len}}(e) \ge 0$, $w_{\text{time},m}(e) \ge 0$ | `engine/graph/weights/model.py` |
| Quyền đi theo phương tiện | Hàm $\text{access}(e, m) \in \{\text{allowed}, \text{prohibited}, \text{conditional}, \text{unknown}\}$ | `data/derived/access-decisions.csv` |
| Vùng tránh | Polygon $\Omega$ (outer ring + holes) | `avoid_area` trong `engine/routing/algorithms.py` |
| Chuyến xe buýt GTFS | Bộ kết nối $(u, v, \theta_{\text{dep}}, \theta_{\text{arr}})$ | `engine/graph/transit/model.py` |

### 3.3 Ví dụ nhỏ tính tay
Trên đồ thị 4 đỉnh $\{A, B, C, D\}$ với cung $AB (100\text{ m}), BD (100\text{ m}), AC (140\text{ m}), CD (140\text{ m})$ và cung tắt $AD$ có `access=unknown`:
1. Lọc `access=allowed` loại bỏ $AD$.
2. Dijkstra từ $A$: cố định $A(0) \to B(100) \to C(140) \to D(200)$, thu đường đi ngắn nhất $A \to B \to D$ ($200\text{ m}$).
3. Nếu $\Omega$ cắt cung $BD$, Yen/Dijkstra tìm lại trên đồ thị con không có $BD$, thu $A \to C \to D$ ($280\text{ m}$).

---

## Chương 4. Thuật toán, chứng minh & Lean 4 (M2, M3, M6, M7)

### 4.1 Tóm tắt các thuật toán tự cài (`R1`)

| Ký hiệu | Thuật toán | File chính | Độ phức tạp xấu nhất (`M3`) |
|---|---|---|---|
| `T1` | Dijkstra (binary heap) | `engine/routing/algorithms.py`, `engine/native/n2_bench.cpp` | $O((|V| + |E|)\log|V|)$, bộ nhớ $O(|V| + |E|)$ |
| `T2` | A* (Haversine / $v_{\max}$) | `engine/routing/algorithms.py` | Tương tự `T1`, giảm đỉnh duyệt khi $h$ nhất quán |
| `T3` | Bidirectional, ALT, CH | `engine/routing/algorithms.py`, `engine/native/n2_bench.cpp` | ALT query $O((|V|+|E|)\log|V|)$; CH tiền xử lý phụ thuộc thứ tự co rút & witness search |
| `T4` | Time-dependent Dijkstra (FIFO ramp) | `engine/routing/algorithms.py`, `engine/graph/weights/model.py` | $O((|V|+|E|)\log|V|)$ khi FIFO được bảo toàn |
| `T5` | Yen $k$-shortest loopless + overlap filter | `engine/routing/algorithms.py` | $O(k|V|(|E| + |V|\log|V|))$ |
| `T6` | CSA walk–bus + transfer types `3/4/5` | `engine/routing/transit.py` | $O(|C| + |F|\log|S|)$ khi $C$ đã sắp tăng theo giờ đi |

### 4.2 Tính đúng đắn (`M2`) & phản ví dụ FIFO (`T4`)
Chứng minh chi tiết lưu tại [`docs/proofs/dijkstra-correctness.md`](../proofs/dijkstra-correctness.md) và [`docs/proofs/astar-correctness.md`](../proofs/astar-correctness.md):
- **Dijkstra:** Quy nạp theo thứ tự cố định đỉnh; do $w(e) \ge 0$, không thể tồn tại đường qua đỉnh chưa cố định ngắn hơn đỉnh có nhãn nhỏ nhất trong hàng đợi.
- **A*:** Với $h$ nhất quán, chi phí rút gọn $w_h(u, v) = w(u, v) + h(v) - h(u) \ge 0$, đưa A* về Dijkstra trên $w_h$.
- **Phản ví dụ vi phạm FIFO (đã phát hiện và sửa ở bản audit 27/12/2026):** Với hàm bậc thang nhảy `1.35 → 1.0` tại `09:00:00`, một cạnh thời gian cơ sở $100\text{ s}$ có $\theta_1 = \text{09:00:00} \Rightarrow \text{arr} = \text{09:02:15}$ nhưng $\theta_2 = \text{09:00:01} \Rightarrow \text{arr} = \text{09:01:41} < \text{arr}(\theta_1)$. Bản cuối thay bằng mô hình **ramp tuyến tính liên tục** trong `engine/graph/weights/model.py` (`06:30→07:00`, `09:00→09:30`, `15:30→16:00`, `18:30→19:00`), kiểm FIFO giải tích và kiểm tra cả `time_factor` callback.

### 4.3 Cận dưới và độ khó (`M7`)
Chi tiết tại [`docs/proofs/m7-lower-bound.md`](../proofs/m7-lower-bound.md): với đồ thị tùy ý trọng số không âm, mọi thuật toán Dijkstra-kiểu so sánh có cận dưới sắp xếp/thăm $\Omega(|E| + |V|\log|V|)$ trong trường hợp xấu nhất; do đó Dijkstra binary heap đạt tối ưu tiệm cận đối với bài toán SSSP tổng quát (Fibonacci heap cải thiện số giảm khóa thành $O(|E| + |V|\log|V|)$ nhưng hằng số lớn trên đồ thị đường bộ thưa).

### 4.4 Kiểm chứng hình thức Lean 4 (`M6`)
- **Tệp:** `engine/lean/AStarConsistency.lean`
- **Kiểm tra:** `lean engine/lean/AStarConsistency.lean` → **`LEAN_EXIT=0`** trên `Lean 4.37.1` (chạy tự động trong GitHub Actions CI `.github/workflows/ci.yml`), **không chứa `sorry`, `admit` hay custom `axiom`**.
- **Định lý đã hình thức hóa:** `consistent_implies_admissible` và `reduced_cost_nonneg` trên số tự nhiên `Nat`.
- **Phạm vi giới hạn:** Phần heuristic dấu phẩy động (`float`/Haversine) được kiểm bằng kiểm thử thuộc tính đối chiếu Dijkstra, không nằm trong mô hình `Nat` của Lean.

---

## Chương 5. Thiết kế và cài đặt phần mềm (R2, R4, R5, R6, R7, R9)

### 5.1 Kiến trúc 3 lớp (`R2`)
1. **Lõi (`engine/`):** Đồ thị nhị phân (`.hrag`/`.hrw`/`.dcsr`), `engine/routing/` (Python `T1–T6`), `engine/native/n2_bench.cpp` (C++20 CSR cho `N2`), `engine/lean/` (`M6`).
2. **Dịch vụ (`api/`):** FastAPI (`api/main.py`, `api/schemas.py`, `api/snapping.py`, `api/demo_access.py`). Các endpoint: `/health`, `/ready`, `/metadata`, `/pois/search`, `/route`, `/transit`. Có `X-Request-ID`, CORS allowlist rõ ràng (`HOLAROUTE_CORS_ORIGINS`), **cache `ALTIndex`/`CHIndex` theo `(mode, objective)`**.
3. **Giao diện (`web/`):** React 19 + TypeScript + Vite + MapLibre GL JS `v6.23.1` + OpenFreeMap `bright` vector tiles. Lazy-load `MapView` giúp giảm **−81% JS ban đầu** (`1.264 → 244,65 kB`) và **−90% CSS** (`79 → 8,09 kB`).

### 5.2 Dữ liệu, nguồn & giấy phép (`R5`)

| Tập dữ liệu | Nguồn / Giấy phép | Quy mô & Ghi chú |
|---|---|---|
| Phạm vi nghiên cứu Hòa Lạc | VNU Green & Smart Campus KML | `1.000,18 ha` (`hoa-lac-study-area.geojson`), tham chiếu không pháp lý |
| Mạng đường Hòa Lạc | Geofabrik OSM Vietnam `261214` (`ODbL 1.0`) | `899` way core, `5.394` dòng `access-decisions.csv` (`unknown`), `1.704` barrier |
| POI Hòa Lạc | KML VNU + OSM Enrichment (`ODbL 1.0`) | `87` POI KML + `48` điểm OSM (`135` POI khi bật `HOLAROUTE_INCLUDE_OSM_ENRICHMENT=1`) |
| Công trình bổ sung | Overture Maps `2026-12-16.0` (CC BY 4.0 / ODbL) | `2.726` polygon phi-OSM trong vùng nghiên cứu (`2.036` Google Open Buildings + `690` Microsoft ML) |
| Ảnh vệ tinh đối chứng | Esri World Imagery (nút toggle trên map) | Chỉ hiển thị đối chứng kèm attribution, không cào/sao chép |
| DIMACS 9th FLA | Challenge 9 (`public domain`) | `1.070.376` đỉnh, `2.712.798` cung (`N2`) |
| OSM Hà Nội city-wide | Geofabrik OSM Vietnam (`ODbL 1.0`) | `1.065.435` đỉnh, `2.256.523` cung (`N2`) |
| GTFS Hà Nội 2018 AM | World Bank (`CC BY 4.0`) | `7.670` bến, `97.093` kết nối (`F7`/`N4` lịch sử) |

### 5.3 Các lỗi đã phát hiện & khắc phục qua audit ngày 27/12/2026
1. **F5 FIFO (`engine/routing/algorithms.py`):** Dùng `TimeProfile` ramp tuyến tính, chuẩn hóa múi giờ UTC+7, sửa `estimated_time_s` dùng `cost_override`, kiểm FIFO cho `time_factor`.
2. **Snapping (`api/snapping.py`):** Kiểm và trả `ep_dist` (khoảng cách thực tới đầu mút được chọn) thay vì `d_edge`.
3. **Avoid area (`engine/routing/algorithms.py`):** Kiểm giao đoạn thẳng–cạnh polygon (hỗ trợ holes) thay vì endpoint + midpoint.
4. **Yen (`engine/routing/algorithms.py`):** Cộng dồn `nodes_popped`, `nodes_settled`, `edges_relaxed` và trace events qua toàn bộ spur searches.
5. **Transit (`engine/routing/transit.py`, `api/main.py`):** Xử lý đúng `transfer_type=3/4/5`, cache connections đã sort, truyền `transfer_model`, map tên trạm → `stop_id`, trả `geometry` vẽ tuyến trên bản đồ.
6. **Frontend & CI:** Tự detect giờ/múi giờ máy user, bật `time_dependent` cho `Nhanh nhất`, giữ `poi.id` phân biệt điểm trùng tên kèm tọa độ, đổi legend chuẩn pháp lý, thêm job `web-build` vào `.github/workflows/ci.yml`, thêm nút **`Vệ tinh (Esri)`** và lớp Overture `2026-12-16.0`.

---

## Chương 6. Kiểm thử và thực nghiệm (R3, R8, M4, N1–N4)

### 6.1 Kiểm thử (`R3`)
- **Branch coverage lõi** ([`coverage-report.md`](coverage-report.md)): **97%** (`1.679` stmts, `578` branches) trên `engine/routing/`, `engine/graph/transit/`, `api/` — vượt xa ngưỡng `85%`.
- **Mutation testing** ([`mutation-test-report.md`](mutation-test-report.md)): `mutmut` trên `engine/routing/transit.py` đạt **805/814 killed (98,9%)**, `9` equivalent survivors.
- **Property-based testing (`Hypothesis`):** Kiểm bất biến Dijkstra vs Floyd–Warshall, tất cả thuật toán khớp Dijkstra, Yen loopless/ordering, không trộn đơn vị mét/giây, FIFO, CSA vs time-expanded oracle.
- **Kiểm tra sau bản sửa audit 27/12/2026:** `pytest tests/api/test_snapping.py tests/routing/test_contract.py tests/routing/test_phase7_f3_f5_f6.py` → **44/44 pass**; `mypy engine api` → **0 lỗi / 26 file**; `web` `npm run build` → **pass**.

### 6.2 Kết quả `N1` — Độ chính xác trên lưới tổng hợp (`50.000` lượt chạy, `0` mismatch)
Dataset `synthetic-grid-25x25` (`625` đỉnh, `2.400` cung, `seed=20261225`, `10.000` truy vấn/thuật toán, máy `i5-1035G1`, `Python 3.14.3`):

| Thuật toán | Preprocess (ms) | Median (ms) | IQR (ms) | Median popped | Mismatch | Speedup |
|---|---:|---:|---:|---:|---:|---:|
| `dijkstra` | `0.00` | `1.913` | `1.991` | `362.0` | `0` | `1.00×` |
| `astar` | `0.00` | `1.084` | `1.452` | `126.0` | `0` | **`1.77×`** |
| `bidirectional` | `0.00` | `1.759` | `1.956` | `232.0` | `0` | `1.09×` |
| `alt` | `18.56` | `1.524` | `2.471` | **`65.5`** | `0` | `1.26×` |
| `ch` (Python) | `1584.01` | `13.226` | `14.975` | `1337.0` | `0` | `0.15×` |

### 6.3 Kết quả `N2` — C++20 CSR quy mô `10^6` đỉnh (đạt cả 3 ngưỡng)
Ngưỡng bắt buộc: tiền xử lý CH **`< 15 phút`**, median CH **`< 5 ms`**, speedup **`≥ 100×`**, **`0` mismatch** so với Dijkstra một chiều (`1.000 × 3` lần lặp, `seed=20261225`):

| Bộ dữ liệu | Đỉnh / Cung | Máy đo | CH preprocess | CH median (ms) | Speedup | Mismatch | Kết luận |
|---|---:|---|---:|---:|---:|---:|---|
| DIMACS 9th FLA (`distance`) | `1.070.376` / `2.712.798` | `i5-1035G1` | `2.34 phút` (`140.12 s`) | `1.1269` (`p95=2.3586`) | **`115.66×`** | **`0`** | **Đạt** |
| DIMACS 9th FLA (`travel-time`) | `1.070.376` / `2.712.798` | `i5-13420H` | `0.94 phút` (`56.35 s`) | `0.3446` (`p95=1.0007`) | **`326.28×`** | **`0`** | **Đạt** |
| OSM Hà Nội city-wide (`distance`) | `1.065.435` / `2.256.523` | `i5-13420H` | `1.10 phút` (`66.11 s`) | `0.7245` (`p95=2.6263`) | **`161.01×`** | **`0`** | **Đạt** |

### 6.4 Kết quả `N3` (OSRM CH đối chứng) và `N4` (GTFS CSA)
- **`N3` (OSRM CH trên cùng `hanoi-citywide.osm.pbf`, `1.000` cặp truy vấn `N2`, `car.lua`):**

| Chỉ số | HolaRoute C++20 CH (`N2`) | OSRM CH (`N3`, `car.lua`) |
|---|---:|---:|
| Số đỉnh / cung | `1.065.435` / `2.256.523` | `906.579` / `967.255` (`3.443.556` contracted) |
| Cấm rẽ (turn restrictions) | `0` | **`815`** |
| Tiền xử lý CH | **`66.11 s`** (`421.3 MB` RAM) | **`64.41 s`** (`329.5 MiB` RAM) |
| Truy vấn median | **`0.7245 ms`** *(in-process)* | **`4.333 ms`** *(HTTP Docker, `p95=27.78 ms`)* |

  - **Độ khả đạt & giải thích khác biệt:** `750` cặp cả hai tìm thấy, `70` cặp cả hai không thấy, `0` cặp chỉ `N2` thấy, **`180` cặp chỉ OSRM thấy** (OSRM tự snap điểm vào thành phần liên thông gần nhất). Trên `750` cặp chung: median chênh **`2.122,97 m` (`8,28%`)**, `223/750` trong `±5%`, `45/750` trong `±1%`, `739` cặp OSRM dài hơn (tối ưu **duration** thay vì **distance**, kèm `815` cấm rẽ) và `8` cặp ngắn hơn (snap khác điểm). Raw: `benchmarks/results/raw/n3-osrm-hanoi-summary.json`.
- **`N4` (GTFS World Bank 2018 AM, `1.000` truy vấn):** `7.670` bến / `97.093` kết nối (`found=500`, `unreachable=500`), **`reach_mismatch=0`**, **`oracle_mismatch=0`** so với time-expanded Dijkstra; `median=459.41 ms`, `IQR=27.99 ms`, `p95=1180.15 ms`, `load=1567.32 ms`.

### 6.5 Tối ưu hiệu năng `R8` (trước / sau & `cProfile`)
- **Tái sử dụng `ALTIndex` (100 truy vấn × 3 lặp):** `4829.304 → 222.737 ms` (**`21.68×`**).
- **Tối ưu hot-path `_dijkstra_raw` (1.000 truy vấn × 3 lặp):** `1227.393 → 999.495 ms` (**`1.23×`**), giảm số lần gọi hàm từ `1.265.262 → 844.145`.
- **Chất lượng nghiệm (`M4`):** Toàn bộ `T1–T6` đều là thuật toán chính xác (gap = `0` so với Dijkstra/oracle trên mọi bộ kiểm thử; Yen xuất nghiệm không lặp có thứ tự chi phí tăng dần).

---

## Chương 7. Thảo luận (M5)

Phân tách minh bạch 3 loại kết quả:
- **(a) Mệnh đề đã chứng minh:** Tính đúng `T1–T6`, điều kiện FIFO tuyến tính, cận dưới `M7`, và **Lean 4 `M6`** (`consistent_implies_admissible`, `reduced_cost_nonneg`).
- **(b) Kết quả đo đạc tái lập được:** `N1` (`50.000` lượt), `N2` C++20 (DIMACS & OSM Hà Nội đều đạt `0` mismatch và vượt ngưỡng), `N3` OSRM CH (`1.000` lượt trên cùng PBF Hà Nội), `N4` (`1.000` lượt khớp oracle), `R8` (`21.68×` / `1.23×`), coverage `97%`, mutation `98,9%`.
- **(c) Nhận định cần kiểm chứng thêm / hạn chế thật:**
  - `5.394/5.394` dòng `access-decisions.csv` của Hòa Lạc vẫn giữ `unknown` (fail-closed) chờ khảo sát thực địa E2/VNU; bản demo trực tuyến dùng profile riêng `osm_heuristic_demo` có cảnh báo nổi bật.
  - Hai graph builder (`engine/graph/pipeline.py` và `api/demo_access.py`) chưa hợp nhất thành một canonical builder duy nhất.
  - Dữ liệu GTFS là lịch sử năm 2018; chưa có traffic realtime; chưa quét CVE/load test đồng thời; OSRM `N3` đo qua HTTP Docker (`car.lua`, tối ưu duration + cấm rẽ) nên không so trực tiếp độ trễ in-process với `N2`.
  - Khu `HT3/HT3A/HT4` hiện chưa có polygon tòa nhà trên cả OSM, OpenFreeMap, Overture `2026-12-16.0` lẫn ảnh vệ tinh Esri (ảnh mở cũ hơn thời điểm xây xong) — nhóm không sao chép từ Google Maps hay bịa hình học giả.

---

## Chương 8. Kết luận và hướng phát triển

HolaRoute đã hoàn thành đầy đủ chuỗi **bài toán thực tiễn → mô hình rời rạc → thuật toán tự cài có chứng minh + Lean 4 → sản phẩm web triển khai được → đánh giá thực nghiệm `N1/N2/N3/N4/R8`**. Trong thời gian tới:
1. Khảo sát thực địa E2/VNU để chuyển từng cung `way × mode × direction` từ `unknown` sang bằng chứng xác thực và hợp nhất về một graph builder canonical.
2. Bổ sung cấm rẽ (`turn restrictions`) vào lõi `engine/` cho sát OSRM, triển khai Hub Labeling / Customizable Route Planning (CRP) và dựng feed GTFS hiện hành (ví dụ tuyến E06TC/E07TC) có nguồn chính thức.
3. Đóng góp polygon các công trình mới (`HT3/HT4`…) lên OpenStreetMap khi có bản vẽ VNU hoặc ảnh vệ tinh mở mới hơn.

---

## Tài liệu tham khảo (IEEE)
1. E. W. Dijkstra, "A note on two problems in connexion with graphs," *Numerische Mathematik*, vol. 1, pp. 269–271, 1959.
2. P. E. Hart, N. J. Nilsson, and B. Raphael, "A formal basis for the heuristic determination of minimum cost paths," *IEEE Trans. Syst. Sci. Cybern.*, vol. 4, no. 2, pp. 100–107, 1968.
3. A. V. Goldberg and C. Harrelson, "Computing the shortest path: A* search meets graph theory," in *Proc. SODA*, 2005, pp. 156–165.
4. R. Geisberger, P. Sanders, D. Schultes, and D. Delling, "Contraction hierarchies: Faster and simpler hierarchical routing in road networks," in *Proc. WEA*, 2008, pp. 319–333.
5. J. Y. Yen, "Finding the K shortest loopless paths in a network," *Management Science*, vol. 17, no. 11, pp. 712–716, 1971.
6. J. Dibbelt, T. Pajor, B. Strasser, and D. Wagner, "Connection scan algorithm," *ACM J. Exp. Algorithmics*, vol. 23, no. 1.7, pp. 1–56, 2018.
7. L. de Moura and S. Ullrich, "The Lean 4 theorem prover and programming language," in *Proc. CADE-28*, LNCS 12699, 2021, pp. 625–635.
8. OpenStreetMap contributors, Geofabrik Vietnam extract `261214` (ODbL 1.0); Overture Maps Foundation `2026-12-16.0` (CC BY 4.0 / ODbL); World Bank Hanoi GTFS 2018 (CC BY 4.0); DIMACS 9th Implementation Challenge.

---

## Phụ lục A. Hướng dẫn sử dụng & tái lập
- **Chạy local nhanh:**
  ```bash
  # Backend (chế độ demo OSM heuristic)
  HOLAROUTE_ACCESS_PROFILE=osm_heuristic_demo HOLAROUTE_INCLUDE_OSM_ENRICHMENT=1 \
    uvicorn api.main:app --host 127.0.0.1 --port 8000
  # Frontend
  cd web && npm ci && npm run dev
  ```
- **Chạy kiểm thử & Lean 4:** `pytest`, `mypy engine api`, `lean engine/lean/AStarConsistency.lean`, `cd web && npm run build`.
- **Docker:** `docker compose up --build` (dùng `Dockerfile.api`, `Dockerfile.web`).
- **Video demo (≤ 5 phút):** `holaroute-demo.mp4` (`28,5 s`, `1280×720` H.264, `846 KB`, quay trực tiếp trên ứng dụng).

## Phụ lục B. Bảng phân công đóng góp (`R9`)

| Họ và tên | Mã SV | Phạm vi phụ trách | Chữ ký xác nhận |
|---|---|---|---|
| Nguyễn Tuấn Thành | `25112107` | Điều phối, kiến trúc `R2`, API & Web (`F2/F4/R6`), triển khai (`R4/R7`), GTFS `N4`, tổng hợp báo cáo | ……………………… |
| Nguyễn Quang Thịnh | `25112108` | Dữ liệu GIS/OSM, pipeline `F1`, `access` 3 mode (`F3`), speed profile (`F5`), nguồn/giấy phép (`R5`), dữ liệu `N2` | ……………………… |
| Bùi Minh Trí | `25112116` | Mô hình đồ thị, tự cài lõi `T1–T6` (Python + C++20 `N2`), chứng minh `M1–M7`, Lean 4 (`M6`), kiểm thử `R3`/`R8` | ……………………… |

## Phụ lục C. Khai báo sử dụng công cụ trí tuệ nhân tạo (mục 1.8)
- **Công cụ sử dụng:** Trợ lý AI lập trình/soạn thảo (Antigravity / Gemini) và rà soát kỹ thuật.
- **Mục đích:** Hỗ trợ gợi ý cấu trúc code, kiểm tra lỗi audit (F5 FIFO, snapping, transit, avoid area, CI), viết bài kiểm thử hồi quy, hỗ trợ định dạng tài liệu và tổng hợp số liệu từ artifact raw có sẵn trong repo.
- **Phần nội dung chịu ảnh hưởng:** Một số bản vá trong `engine/routing/`, `api/`, `web/src/`, `.github/workflows/ci.yml`, `tests/` và bản nháp báo cáo. Toàn bộ số liệu benchmark, kết quả kiểm thử và trạng thái Lean 4 đều được chạy thật từ mã nguồn và đối chiếu trực tiếp bởi nhóm; nhóm chịu trách nhiệm hoàn toàn về tính chính xác của chứng minh, mã nguồn và báo cáo nộp.
