# Câu hỏi & trả lời bảo vệ (Defense Q&A) — Phase 8 (`8.4`)

> **Ngày cập nhật:** 25/12/2026  
> **Nguyên tắc:** chỉ khẳng định điều có bằng chứng trong repo; nói thẳng mọi giới hạn dữ liệu và benchmark.

## 1. Boundary & dữ liệu Hòa Lạc
- **Vì sao dùng ranh giới `hoa-lac-study-area.geojson` (1.000,18 ha) thay vì OSM `way/923220611` (932,76 ha)?**  
  Ranh giới chính (`RG 1000 ha`) lấy từ bản đồ hiện trạng *Green & Smart Campus Map* do ĐHQGHN công bố; `way/923220611` (OSM, version 19) nhỏ hơn 67,42 ha chủ yếu ở phía bắc nên chỉ dùng làm lớp đối chứng. Cả hai đều không phải ranh giới địa chính pháp lý.
- **Có trộn đường quy hoạch 2019 (`QĐ 878` / `QH-02A`) vào đồ thị hiện trạng không?**  
  Không. Các way `highway=construction`/`proposed` (11 `construction`, 5 `proposed` trong 899 way core; 3 `construction` ở buffer-only) bị tách khỏi đồ thị hiện trạng theo quy tắc `AGENTS.md`.
- **Vì sao không lấy tọa độ 4 điểm thiếu (`01`, `03`, `09`, `12`) từ Google Maps hoặc ảnh infographic VNU?**  
  Google Maps ToS cấm trích xuất/lưu trữ tọa độ để tạo dataset riêng và xung đột giấy phép `ODbL 1.0` (`R5`). Ảnh infographic mang tính minh họa sơ đồ nên không được đoán tọa độ. Điểm `01` (*TT Giáo dục QPAN*) đã lấy hợp pháp từ OSM `node/13430306194` trong `osm-hoa-lac-enrichment.geojson`.

## 2. Quyền lưu thông (`access`) fail-closed
- **Vì sao API `/route` trên Hòa Lạc thật trả `no_allowed_edges`?**  
  Vì `roads-inventory.csv` có `access=` trống 899/899, `motorcycle=` trống 899/899, `foot=` chỉ 15/899 `designated`; chưa có bằng chứng thực địa E2/VNU. Theo nguyên tắc fail-closed (`5.394/5.394` dòng `unknown`), hệ thống từ chối vẽ tuyến giả thay vì tự suy `allowed`.
- **Làm sao chứng minh hệ thống chạy đúng cả `F3–F7` khi Hòa Lạc còn `unknown`?**  
  Kiểm thử tích hợp (`tests/e2e/test_system_integration.py`, `tests/routing/test_phase7_*.py`) chạy trên đồ thị synthetic có nhãn rõ ràng và feed **GTFS World Bank Hà Nội 2018** (`97.093` connections). Toàn bộ test đạt `97%` branch coverage lõi (`transit.py` `100%`, mutation score `98.9%` = `805/814`).

## 3. Thuật toán, chứng minh & Lean 4
- **Heuristic của A* đảm bảo tối ưu bằng điều kiện gì?**  
  Admissible và consistent ($h(u) \le w(u,v) + h(v)$). Định lý tính đúng đắn (`M6`) được hình thức hóa trong `engine/lean/AStarConsistency.lean` (đã qua `LEAN_EXIT=0`, không `sorry` ở Phase 4).
- **ETA `fastest` có phải giao thông thời gian thực không?**  
  Không. Hệ số theo giờ (`F5`) là mô hình tĩnh tuân thủ FIFO, không phải realtime traffic; UI luôn ghi nhãn ước tính.
- **Dữ liệu xe buýt (`F7`) dùng lịch năm nào?**  
  Benchmark `F7/N4` dùng **World Bank Hanoi GTFS 2018** (`CC BY 4.0`, lịch sử). Thông tin các tuyến mới 2026 (`E06TC`, `E07TC`, `71`...) đã ghi nhận cấu trúc `route=bus` từ OSM trong `data/derived/osm-hoa-lac-bus-routes.json` (chưa có timetable giờ chạy từng chuyến chuẩn GTFS).

## 4. Công bằng benchmark & giấy phép
- **Nếu CH không đạt ngưỡng `N2` (`< 15 phút` preprocess, `< 5 ms` query, `≥ 100×` speedup) thì xử lý sao?**  
  Ghi nguyên số liệu thật, chỉ ra bottleneck (Python vs C++20, cấu trúc CSR/memory, cache) và giữ nguyên ngưỡng đề; tuyệt đối không hạ ngưỡng hay bỏ bộ dữ liệu.
- **Đã đảm bảo tuân thủ bản quyền và bảo mật chưa?**  
  Có: OSM `ODbL 1.0` (`© OpenStreetMap contributors` trên bản đồ & manifest), GTFS `CC BY 4.0`, CORS allowlist cấm wildcard `*`, giới hạn input hữu hạn trên `api/schemas.py`, không lưu secrets/raw data trong Git (`docs/reports/security-and-licensing-review.md`).
