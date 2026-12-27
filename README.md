<p>
  <img src="web/public/holaroute-logo.svg" alt="HolaRoute" height="52" />
</p>

# HolaRoute

**Nền tảng định tuyến đa phương tiện cho khu đô thị ĐHQGHN tại Hòa Lạc**

HolaRoute là sản phẩm bài tập lớn học phần **Toán rời rạc** (Trường Đại học Việt Nhật – ĐHQGHN), thực hiện **Đề tài 18 – ViRoute: Tìm đường đô thị trên dữ liệu OpenStreetMap** (mức độ ★★★★).

> **Trạng thái (27/12/2026 — `v1.0`):** Đã hoàn thành **Phase 0–9** (`main` @ `c082e6f`, PR #70 merged, CI #248 xanh). **Live:** [https://holaroute.vercel.app/](https://holaroute.vercel.app/) (`135 POI`, lớp công trình Overture `2026-12-16.0`, ảnh nền **`Vệ tinh (Esri)`**). Đã đạt trọn bộ **`N1`** (`50.000/50.000`), **`N2` 3 đồ thị C++20** (DIMACS `distance` `115.66×`, `travel-time` `326.28×`, OSM Hà Nội `161.01×`, `0` mismatch), **`N3` OSRM CH** (`1.000` cặp cùng PBF, `osrm-contract 64.41 s`, `median 4.333 ms` HTTP), **`N4`** (`1.000/1.000` GTFS AM), **`R8`** (`21.68×` / `1.23×`), **Lean 4 `M6`** (`LEAN_EXIT=0`, không `sorry`). Giới hạn mở: `access` Hòa Lạc giữ `unknown` fail-closed (`5.394` dòng) chờ E2/VNU; `/transit` live để `no_service` do Docker image chưa chứa GTFS.

**Demo & Báo cáo cuối kỳ:** [Xem video demo HD (`29,3 s`)](https://holaroute.vercel.app/demo.mp4) · [Báo cáo PDF (`HolaRoute-BaoCao-CuoiKy.pdf`)](docs/reports/HolaRoute-BaoCao-CuoiKy.pdf) · [Báo cáo Markdown](docs/reports/final-report.md)

[![Demo HolaRoute trên bản live](docs/media/holaroute-demo.gif)](https://holaroute.vercel.app/demo.mp4)
*Bấm vào ảnh động để mở video MP4 HD trực tiếp trên trình duyệt (không cần tải về).*

---

## 1. Thành viên & Phân công (`R9`)

| Thành viên | Mã SV | Vai trò | Phụ trách chính | Reviewer |
|---|---:|---|---|---|
| **Nguyễn Tuấn Thành** | 25112107 | Nhóm trưởng | Điều phối, API/Web (`api/`, `web/`), `R2/R4/R6/R7/R9`, báo cáo `CLO5` | Thịnh hoặc Trí |
| **Nguyễn Quang Thịnh** | 25112108 | Thành viên | Dữ liệu GIS/OSM, access 3 mode, GTFS (`F7`), benchmark `N1–N4` | Thành |
| **Bùi Minh Trí** | 25112116 | Thành viên | Lõi thuật toán `T1–T6` (C++20/Python), chứng minh `M1–M7`, **Lean 4 (`M6`)**, tests `R3` | Thành |

Chi tiết đề cương và ma trận phân công xem tại [Đề cương Giai đoạn 1](docs/de-cuong-giai-doan-1.md).

---

## 2. Phạm vi & Yêu cầu cốt lõi

- **Địa bàn sản phẩm:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc (`F2–F6`).
- **Dữ liệu thành phố & benchmark:** OSM Hà Nội (`F1` bổ sung + `N2/N3`) và DIMACS 9th `USA-road-d.FLA` (`N2`), lưu tách biệt với dữ liệu Hòa Lạc.
- **Ba phương tiện bắt buộc ở bản đầu (`F3`):** **Đi bộ, Xe máy, Ô tô** (độc lập với tiêu chí **Ngắn nhất / Nhanh nhất**). `unknown` access không đưa vào tuyến mặc định. Xe đạp là phần mở rộng (Phase 10).
- **Chức năng bắt buộc:** `F1` (OSM → đồ thị có hướng nhị phân gọn), `F4` (trực quan hóa đỉnh đã duyệt), `F5` (định tuyến theo giờ khởi hành, thỏa FIFO), `F6` (`k` tuyến thay thế không lặp), `F7` (đi bộ – xe buýt trên GTFS công khai).
- **Thuật toán tự cài (`R1`, `T1–T6`):** Dijkstra, A* (ứng viên Lean 4 `M6`), Dijkstra hai chiều, ALT, Contraction Hierarchies (C++20 cho `N2`), Dijkstra phụ thuộc thời gian, Yen và CSA. NetworkX/OSRM chỉ dùng để đối chứng.

---

## 3. Kiến trúc & Công nghệ dự kiến (`R2`)

```text
React + TypeScript + MapLibre/Leaflet (web/)
                  │ HTTP / JSON
            FastAPI + Pydantic (api/)
                  │
    ┌─────────────┼─────────────┐
    ▼             ▼             ▼
GIS Pipeline   Lõi định tuyến  GTFS Transit
(Python/OSMnx) (Python + C++20)(CSA)
```

- **Lớp dữ liệu/GIS:** Python ≥ 3.12, OSMnx 2.2.0, GeoParquet/CSR.
- **Lớp lõi:** Python (tham chiếu/kiểm thử) + C++20 (hot path `T1–T3` cho `N2`); Lean 4 cho `M6`.
- **Kiểm thử & CI (`R3`, `R9`):** `pytest`, Hypothesis, mutation testing, branch coverage lõi ≥ 85%, GitHub Actions; mọi thay đổi vào `main` qua PR có ≥ 1 thành viên khác duyệt.

---

## 4. Kết quả thực nghiệm nổi bật (`N1`, `N2`, `N4`, `R8`, `M6`)

| Hạng mục | Quy mô / Thiết lập | Kết quả thật | Mismatch |
|---|---|---|---:|
| **`N1`** (Python engine) | `synthetic-grid-25x25`, `10.000 × 5` thuật toán | `astar` `1.77×`, `alt` `65.5` popped (`1.26×`), `bidirectional` `1.09×` | `0` |
| **`N2` DIMACS FLA `distance`** | `1.070.376` nodes / `2.712.798` edges (C++20) | Preprocess `140.12 s` / median `1.1269 ms` / **`115.66×`** | `0` |
| **`N2` DIMACS FLA `travel-time`** | `1.070.376` nodes / `2.712.798` edges (C++20) | Preprocess `56.35 s` / median `0.3446 ms` / **`326.28×`** | `0` |
| **`N2` OSM Hà Nội city-wide** | `1.065.435` nodes / `2.256.523` edges (C++20) | Preprocess `66.11 s` / median `0.7245 ms` / **`161.01×`** | `0` |
| **`N3` OSRM CH (`car.lua`)** | `hanoi-citywide.osm.pbf`, `1.000` cặp cùng `N2` | Contract `64.41 s` / HTTP `4.333 ms` / `815` cấm rẽ / median chênh `8.28%` | — |
| **`N4` GTFS Hà Nội AM (2018)** | `7.670` stops / `97.093` connections (`1.000` queries) | CSA vs time-expanded oracle, median `459.41 ms` | `0` |
| **`R8` & `M6`** | `ALTIndex` reuse / `_dijkstra_raw` / Lean `4.37.1` | `21.68×` / `1.23×` / `LEAN_EXIT=0` (không `sorry`) | — |

Chi tiết raw CSV/JSON xem tại [algorithm-benchmark.md](docs/reports/algorithm-benchmark.md) và `benchmarks/results/raw/`.

---

## 5. Chạy nhanh (local hoặc Docker)

### Chạy bằng Docker Compose (1 lệnh)
```bash
cp .env.example .env
# Mặc định fail_closed; để trình diễn tuyến minh họa Hòa Lạc đặt HOLAROUTE_ACCESS_PROFILE=osm_heuristic_demo
docker compose up --build
```
Mở `http://localhost:8080` (API tại `http://localhost:8000/health`).

### Deploy cloud (Vercel + Render)
1. **Backend (Render):** New → **Blueprint** → chọn repo này (dùng [render.yaml](render.yaml) & `Dockerfile.api`). Đặt `HOLAROUTE_CORS_ORIGINS=https://<ten-app>.vercel.app` (không dùng `*`).
2. **Frontend (Vercel):** Import repo → **Root Directory:** `web` → đặt biến môi trường `VITE_API_BASE_URL=https://<ten-service>.onrender.com` → Deploy.
*(Lưu ý: gói Render free ngủ sau 15 phút không truy cập; mở `/health` trước khi trình bày 1–2 phút.)*

### Chạy local (Windows PowerShell)
```powershell
# Terminal 1 — API (thêm $env:HOLAROUTE_ACCESS_PROFILE="osm_heuristic_demo" nếu demo tuyến)
.\.venv\Scripts\uvicorn.exe api.main:app --host 127.0.0.1 --port 8000

# Terminal 2 — Web
cd web; npm run dev
```
Mở **`http://127.0.0.1:5173/`**.

---

## 6. Tài liệu & Lộ trình

| Tài liệu | Nội dung |
|---|---|
| [Báo cáo cuối kỳ (PDF)](docs/reports/HolaRoute-BaoCao-CuoiKy.pdf) | Bản PDF nộp bài chuẩn Phụ lục A (Chương 1–8, IEEE, Phụ lục A–C) |
| [Video demo (xem trực tiếp)](https://holaroute.vercel.app/demo.mp4) | Demo bản live `1280×720` (`29,3 s`): `135 POI`, tuyến `HT1 → HT3, HT3A`, F5, `Vệ tinh (Esri)` (không cần tải về) |
| [Kịch bản trình diễn](docs/demo-script.md) | Hướng dẫn demo 5–7 phút khi bảo vệ |
| [Báo cáo benchmark](docs/reports/algorithm-benchmark.md) | Chi tiết `N1`, `N2` (3 đồ thị C++20), `R8`, Lean 4 `M6` |
| [Hỏi đáp bảo vệ](docs/reports/defense-qa.md) | Boundary, `access` fail-closed, A*, ODbL/Google Maps |
| [Khung báo cáo học phần](docs/reports/academic-report-outline.md) | Dàn ý tổng hợp số liệu Phase 0–8 |
| [Kế hoạch tổng thể & Nhật ký](docs/KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md) | Trạng thái `Phase 0` → `Phase 10`, nhật ký triển khai |

---

## 7. Cấu trúc thư mục

```text
HolaRoute/
├── README.md
├── docs/          # Đề cương, kế hoạch, đặc tả và báo cáo
├── data/          # raw/ (ngoài Git), processed/, manifests/
├── engine/        # Lõi thuật toán Python/C++20 và Lean 4
├── api/           # Dịch vụ FastAPI
├── web/           # Giao diện bản đồ React + TypeScript
└── tests/         # Unit, property, differential, mutation & E2E tests
```
