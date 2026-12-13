# Đề cương Giai đoạn 1 — HolaRoute

> **Học phần:** Toán rời rạc (Discrete Mathematics) — Trường Đại học Việt Nhật, ĐHQGHN  
> **Đề tài:** Đề tài 18 – ViRoute: Tìm đường đô thị trên dữ liệu OpenStreetMap (Mức độ: ★★★★)  
> **Nhóm thực hiện:** Nguyễn Tuấn Thành (25112107 – Nhóm trưởng), Nguyễn Quang Thịnh (25112108), Bùi Minh Trí (25112116)  
> **Phạm vi sản phẩm:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc; dữ liệu thành phố Hà Nội và DIMACS 9th FLA dùng cho F1 và benchmark N2.

---

## 1. Phát biểu bài toán

Xây dựng ứng dụng web tìm đường đa phương tiện trên dữ liệu OpenStreetMap (OSM) cho khu đô thị ĐHQGHN tại Hòa Lạc, đồng thời đáp ứng đầy đủ các yêu cầu chức năng (`F1–F7`), thuật toán và chứng minh (`T1–T6`), toán học (`M1–M7`), phần mềm (`R1–R9`) và nghiệm thu (`N1–N4`) của Đề tài 18:

- **Sản phẩm:** Bản đầu hỗ trợ đồng thời **ô tô, xe máy, đi bộ** (`F3`, tách biệt với tiêu chí **ngắn nhất / nhanh nhất**), định tuyến theo giờ khởi hành với hồ sơ tốc độ giờ cao điểm (`F5`), đề xuất `k` tuyến thay thế không lặp (`F6`), hành trình kết hợp đi bộ – xe buýt trên dữ liệu GTFS công khai (`F7`), chọn vùng tránh (`F3`) và trực quan hóa vùng đỉnh đã duyệt (`F4`).
- **Lõi tự cài đặt:** Toàn bộ `T1–T6` (Dijkstra, A*, Dijkstra hai chiều, ALT, Contraction Hierarchies, Dijkstra phụ thuộc thời gian, Yen, CSA) do nhóm tự cài đặt (`R1`); NetworkX/OSRM chỉ dùng làm lời giải đối chứng.

---

## 2. Mô hình toán học sơ bộ

- **Đồ thị đường bộ:** Mỗi phương tiện $m \in \{\text{foot}, \text{motorcycle}, \text{motorcar}\}$ được mô hình hóa thành đồ thị có hướng có trọng số $G_m = (V_m, E_m, w_m)$, trong đó $V_m$ là tập giao lộ/điểm nối, $E_m$ chỉ gồm các cung có trạng thái quyền tiếp cận `allowed` cho phương tiện $m$ (các cạnh `unknown` không đưa vào tuyến mặc định).
- **Hàm mục tiêu (`M1`):** Với truy vấn $(s, t, m, c)$, tìm đường đi đơn $P$ từ $s$ đến $t$ cực tiểu $\sum_{e \in P} w_{m,c}(e)$, trong đó $c \in \{\text{distance}, \text{time}\}$.
- **Heuristic A* (`T2`, ứng viên Lean 4 `M6`):** Dùng khoảng cách đường tròn lớn $h_{\text{dist}}(v) = d_{\text{hav}}(v, t)$ cho tiêu chí ngắn nhất; $h_{\text{time}}(v) = d_{\text{hav}}(v, t) / v_{\max, m}$ cho tiêu chí nhanh nhất khi có cận trên vận tốc $v_{\max, m}$ hợp lệ (mặc định an toàn $h=0$ nếu thiếu cận trên). Chứng minh tính nhất quán $h(u) \le w(u,v) + h(v)$ kéo theo tính chấp nhận được và tính tối ưu của A*.
- **Phụ thuộc thời gian (`T4`):** Với hàm thời gian đi $w_e(\theta)$ theo giờ khởi hành $\theta$, áp đặt điều kiện FIFO: $\theta_1 \le \theta_2 \implies \theta_1 + w_e(\theta_1) \le \theta_2 + w_e(\theta_2)$.
- **Giao thông công cộng (`T6`):** Mỗi kết nối là bộ $(u_{\text{dep}}, u_{\text{arr}}, t_{\text{dep}}, t_{\text{arr}}, \text{trip})$, giải bài toán đến sớm nhất bằng **CSA** kết hợp đi bộ chuyển tuyến, đối chiếu với Dijkstra trên đồ thị mở rộng theo thời gian.

---

## 3. Kiến trúc phần mềm (`R2`)

Hệ thống tách ba lớp độc lập:

1. **Lớp lõi (`engine/`):**
   - Pipeline GIS (Python ≥ 3.12, OSMnx 2.2.0, GeoParquet/CSR) dựng đồ thị có hướng lưu nhị phân gọn (`F1`).
   - Lõi thuật toán (`T1–T6`): bản tham chiếu Python để kiểm chứng + **C++20** cho hot path (`T1–T3`) nhằm đạt ngưỡng `N2` (tiền xử lý CH < 15 phút, truy vấn trung vị < 5 ms, nhanh hơn Dijkstra ≥ 100×).
2. **Lớp dịch vụ (`api/`):** FastAPI + Pydantic, nạp graph một lần theo lifespan, cung cấp REST API cho 3 mode, tiêu chí, giờ khởi hành, avoid-area, `k` tuyến thay thế và hành trình GTFS.
3. **Lớp giao diện (`web/`):** React + TypeScript + MapLibre GL JS (hoặc Leaflet nếu tối giản), hiển thị bản đồ, chọn điểm, so sánh tuyến, cảnh báo dữ liệu `unknown`/ước tính và trực quan hóa đỉnh đã duyệt (`F4`).

---

## 4. Kế hoạch dữ liệu (`R5`, `N1–N4`)

| Bộ dữ liệu | Nguồn dự kiến & giấy phép | Vai trò |
|---|---|---|
| **OSM Hòa Lạc** | Geofabrik Vietnam PBF / Overpass (ODbL 1.0), đối chiếu bản đồ hiện trạng VNU (chỉ dùng quy hoạch 2019 làm lớp tham khảo, không đưa vào đồ thị hiện trạng) | Dữ liệu sản phẩm, khảo sát và demo chính (`F2–F6`) |
| **OSM Hà Nội (city-wide)** | Cắt từ Geofabrik Vietnam PBF theo ranh giới hành chính Hà Nội (ODbL 1.0) | Pipeline quy mô thành phố (`F1`) và benchmark `N2`, đối chứng OSRM (`N3`) — lưu manifest tách biệt với Hòa Lạc |
| **DIMACS 9th FLA** | Trang chính thức DIMACS 9th (`USA-road-d.FLA.gr.gz`, `-t`, `-co`) | Benchmark đồ thị có trọng số ~10⁶ đỉnh (`N2`) |
| **GTFS Hà Nội** | World Bank Data Catalog (CC BY 4.0, snapshot lịch sử 2020) hoặc feed mở thay thế nếu không đạt validator | Định tuyến đi bộ – xe buýt (`F7`) và đối chứng `N4` |

---

## 5. Bảng phân công nhóm và quy trình `R9`

Nhóm làm việc trên nhánh riêng; mọi thay đổi vào `main` đi qua Pull Request có ít nhất 1 thành viên khác duyệt (`R9`). Thành làm reviewer chính cho phần việc của Thịnh và Trí; Thịnh hoặc Trí review các PR do Thành làm owner.

| Thành viên | Vai trò chính | Đầu mục phụ trách (Owner) | Người duyệt (Reviewer) |
|---|---|---|---|
| **Nguyễn Tuấn Thành** *(25112107)* | Nhóm trưởng, kiến trúc, API/Web & điều phối | Phase 0/9, `R2/R4/R6/R7/R9`, `F2/F4`, API FastAPI (`api/`), UI bản đồ (`web/`), tổng hợp báo cáo `CLO5` | Thịnh hoặc Trí |
| **Nguyễn Quang Thịnh** *(25112108)* | Dữ liệu GIS, access & thực nghiệm | Phase 1/2/3/8 (phần dữ liệu), `R5/R8`, `F1/F3/F5` (dữ liệu & access 3 mode), GTFS (`F7`), `N1–N4` & đối chứng OSRM | Thành |
| **Bùi Minh Trí** *(25112116)* | Lõi thuật toán, chứng minh & kiểm thử | Phase 4/7 (lõi), `M1–M7` (chứng minh `T1–T6` & **Lean 4 `M6`**), cài đặt C++20/Python `T1–T6`, `R1/R3` (unit/property/mutation tests) | Thành |
