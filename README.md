<p>
  <img src="web/public/holaroute-logo.svg" alt="HolaRoute" height="52" />
</p>

# HolaRoute

**Nền tảng định tuyến đa phương tiện cho khu đô thị ĐHQGHN tại Hòa Lạc**

HolaRoute là sản phẩm bài tập lớn học phần **Toán rời rạc** (Trường Đại học Việt Nhật – ĐHQGHN), thực hiện **Đề tài 18 – ViRoute: Tìm đường đô thị trên dữ liệu OpenStreetMap** (mức độ ★★★★).

> **Trạng thái:** Đã hoàn tất **Phase 0** và **Phase 1** (**Go có điều kiện sang Phase 2**): đã chốt ranh giới `RG 1000 ha` (1.000,18 ha) vs OSM `way/923220611` (932,76 ha), đối chiếu KML–Overpass, inventory 899 ways (`access` giữ `unknown`), audit topology (24 T-junctions), kiểm định GTFS lịch sử 2018 (0 ERROR). Chi tiết điều kiện mở xem tại [hoa-lac-data-audit.md](docs/reports/hoa-lac-data-audit.md). Chưa có mã nguồn định tuyến lõi hoặc kết quả benchmark.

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

## 4. Tài liệu & Lộ trình

| Tài liệu | Nội dung |
|---|---|
| [Đề cương GĐ1](docs/de-cuong-giai-doan-1.md) | Phát biểu bài toán, mô hình toán sơ bộ, kiến trúc, dữ liệu, phân công |
| [Kế hoạch tổng thể & Nhật ký](docs/KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md) | Trạng thái các phase, quyết định đã chốt `D-01..D-09`, nhật ký |
| [Bộ kế hoạch chi tiết](docs/ke-hoach/README.md) | Checklist `Phase 0` → `Phase 10` |
| [Đặc tả định tuyến đa phương tiện](docs/dinh-tuyen-da-phuong-tien.md) | Quy tắc access 3 mode, trọng số, API contract dự kiến |
| [Khảo sát bản đồ Hòa Lạc](docs/khao-sat-ban-do-hoa-lac.md) | Đối chiếu OSM, bản đồ hiện trạng VNU và quy hoạch 2019 |
| [Hồ sơ ranh giới](docs/evidence/boundary-sources.md) | Nguồn, số đo, quy trình tái lập và phân biệt ranh giới |
| [Nguồn dữ liệu & Tech stack](docs/NGUON_DU_LIEU_VA_TECH_STACK.md) | Đánh giá OSMnx, DIMACS, GTFS, ODbL và chính sách tile |

---

## 5. Cấu trúc thư mục dự kiến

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
