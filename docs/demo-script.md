# Kịch bản trình diễn bảo vệ — HolaRoute (5–7 phút)

## 1. Chuẩn bị trước giờ trình bày
1. Bật backend ở chế độ demo (nhắc rõ là **suy từ thẻ `highway=` OSM mặc định, chưa xác minh E2/VNU**):
   ```powershell
   $env:HOLAROUTE_ACCESS_PROFILE = "osm_heuristic_demo"
   $env:HOLAROUTE_GTFS_DIR = "data/processed/gtfs/hanoi-am"
   .\.venv\Scripts\uvicorn.exe api.main:app --host 127.0.0.1 --port 8000
   ```
2. Bật web frontend:
   ```powershell
   cd web; npm run dev
   ```
3. Mở sẵn 2 tab:
   - `http://127.0.0.1:5173/` (UI chính)
   - `docs/reports/algorithm-benchmark.md` (bảng số liệu thật `N1`, `N2`, `R8`, Lean 4)

## 2. Luồng demo (5 bước)
1. **Phạm vi & tính trung thực dữ liệu (1 phút):** chỉ vào ranh giới `RG 1000 ha` (1.000,18 ha), **87/87 POI KML VNU**, attribution `© OpenStreetMap contributors`, và banner màu vàng *"Chế độ demo (OSM highway default)"* (giải thích vì sao `access-decisions.csv` gốc vẫn giữ `5.394` dòng `unknown` fail-closed).
2. **Định tuyến 3 phương tiện & 2 mục tiêu (1.5 phút):** chọn **`HT1` → `Tiện ích Nhà Khách`** (`Đi bộ`, `Ngắn nhất` → **`867 m`, `10 phút (ước tính)`**), sau đó chuyển **`Xe máy`** / **`Ô tô`** và **`Nhanh nhất (ước tính)`** để minh họa mode và objective độc lập (`F3`, `F5`).
3. **Lõi thuật toán & kiểm chứng (1.5 phút):** trình bày kết quả thật **`N1`** (`50.000/50.000`, `0` mismatch), **`N4`** (`1.000/1.000` GTFS AM, `0` mismatch), **`R8`** (`21.68×` / `1.23×`) và **Lean 4 `M6`** (`LEAN_EXIT=0`, không `sorry`).
4. **Benchmark quy mô lớn `N2` C++20 (1.5 phút):** chiếu bảng 3 đồ thị `~10^6` đỉnh (`0` mismatch):
   - DIMACS FLA `distance`: `140.12 s` / `1.13 ms` / **`115.66×`**
   - DIMACS FLA `travel-time`: `56.35 s` / `0.34 ms` / **`326.28×`**
   - OSM Hà Nội city-wide: `66.11 s` / `0.72 ms` / **`161.01×`**
5. **Trung thực giới hạn (0.5 phút):** nêu rõ `access=unknown` chờ E2/VNU, GTFS 2018 lịch sử (chưa có timetable 2026), `N3` (OSRM) chưa chạy, không dùng dữ liệu Google Maps.

## 3. Phương án dự phòng
Nếu mạng yếu không tải được vector tiles OpenFreeMap, trình chiếu ngay ảnh chụp màn hình kiểm chứng đã lưu và mở trực tiếp JSON raw trong `benchmarks/results/raw/` + `tests/` (`pytest`).
