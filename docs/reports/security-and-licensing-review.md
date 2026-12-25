# Rà soát bảo mật và giấy phép — Phase 7 (`7.4`, `R5`)

- **Ngày rà soát:** 24/12/2026
- **Phạm vi:** `api/`, `web/`, `engine/`, `scripts/`, `data/manifests/`.

## 1. Bảo mật
- **CORS (`api/main.py`):** allowlist tường minh qua `HOLAROUTE_CORS_ORIGINS` (mặc định `localhost:5173`, `127.0.0.1:5173`); **cấm wildcard `*`** (`ValueError`), chỉ mở `GET`, `POST`, không bật `credentials`.
- **Input validation (`api/schemas.py`):** kiểm `lon`/`lat` hữu hạn trong `[-180,180]`/`[-90,90]`, giới hạn `k` (`1..10`), `max_snap_m` (`(0, 500]`), `max_overlap` (`[0, 1]`), độ dài chuỗi request.
- **Secrets:** không có API key/mật khẩu hardcode trong mã nguồn; `data/raw/` nằm ngoài Git; `web/.vite/` không commit.
- **Error handling:** `503` trả mã ngắn `graph_unavailable`, không lộ stack trace nội bộ ra client.

## 2. Giấy phép & attribution (`R5`)
- **OpenStreetMap (`data/boundary/`, `data/derived/osm-hoa-lac-*`, `data/processed/`):** `ODbL 1.0`, đã ghi `© OpenStreetMap contributors` trong manifest và giao diện bản đồ (`OpenFreeMap © OpenMapTiles Data from OpenStreetMap`).
- **World Bank Hanoi GTFS (2018):** `CC BY 4.0`, ghi rõ dữ liệu lịch sử (không phải lịch 2026).
- **VNU Green & Smart Campus Map KML (`pois-catalogue.json`, `hoa-lac-study-area.geojson`):** dùng làm tham chiếu phạm vi và 87 POI hiện hành.
- **Google Maps:** **không** cào/lưu tọa độ hay hình học vào repo (chỉ dùng đối chiếu bằng mắt khi khảo sát thực địa).

## 3. Rủi ro còn lại
- Chưa chạy quét dependency CVE (`pip-audit`/`npm audit`) và SAST tự động (`semgrep`/`codeql`) trong CI.
- Nên giữ `HOLAROUTE_GTFS_DIR` trỏ tới đường dẫn nội bộ tin cậy khi deploy.
