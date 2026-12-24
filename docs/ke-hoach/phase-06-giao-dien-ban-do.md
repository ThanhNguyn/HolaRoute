# Phase 6 — Xây dựng giao diện bản đồ

> **Trạng thái:** Hoàn thành có điều kiện (`Go có điều kiện` sang Phase 7 — xem mục 5)  
> **Phạm vi:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày cập nhật:** 24/12/2026

## 1. Mục tiêu và kết quả cần đạt

Tạo giao diện map-first, giúp người dùng chọn điểm/phương tiện/mục tiêu và hiểu rõ tuyến cùng giới hạn dữ liệu.

## 2. Điều kiện đầu vào và phụ thuộc

API Phase 5 (`api/`, `FastAPI`, `api/snapping.py`, `data/derived/pois-catalogue.json` 87 POI thật) đã nghiệm thu có điều kiện (`feb42a0`). Lưu ý đầu vào: `/route` trên Hòa Lạc thật trả `no_allowed_edges` (`EVIDENCE_UNVERIFIED`) cho tới khi có bằng chứng E2/VNU và `/transit` trả `no_service` khi chưa nạp GTFS — UI phải hiển thị rõ các trạng thái này, không vẽ route giả.

Không được coi kế hoạch của phase trước là đầu ra đã nghiệm thu. Nếu đầu vào thiếu, chuyển task sang **Chờ đầu vào** hoặc **Cần xác minh** và ghi rõ phần việc bị ảnh hưởng.

## 3. Kế hoạch thao tác theo gói việc

### 6.1 — Thiết kế luồng và bố cục

**Mục đích:** Chốt trải nghiệm trước khi làm component.

**Các bước thực hiện**
1. Thiết kế màn hình bản đồ chính với map viewport lớn và panel tìm đường.
2. Luồng điểm đi/đến gồm tìm POI, chọn trên bản đồ, đổi điểm, xóa và chọn lại.
3. Tách ba mode (đi bộ/xe máy/ô tô) khỏi objective (ngắn nhất/nhanh nhất).
4. Định nghĩa idle, thiếu điểm, loading, success, no-route, outside, unsupported, warning và network error.
5. Thiết kế riêng desktop panel và mobile bottom sheet/panel gọn.
6. Đặt thứ tự thông tin: điểm đi/đến, mode/objective, nút tìm, distance/ETA, directions, warnings.
7. Vẽ wireframe cho cả lỗi và thành công.

**Đầu ra bắt buộc**
- `docs/design/user-flow.md`
- Wireframe desktop/mobile
- Component map

**Tiêu chí đạt**
- [ ] Map là vùng chính.
- [ ] Mode/objective độc lập.
- [ ] Có wireframe cho trạng thái lỗi.

### 6.2 — Prototype và duyệt screenshot

**Mục đích:** Cho người dùng duyệt visual trước khi code lớn.

**Các bước thực hiện**
1. Tạo prototype tĩnh hoặc demo với dữ liệu minh họa có nhãn demo.
2. Chuẩn bị ảnh desktop mặc định, desktop có tuyến, mobile, no-route và warning/unsupported.
3. Kiểm tra phân cấp nội dung, khả năng đọc panel và mật độ trên bản đồ.
4. Chọn map provider/style sau khi kiểm tra điều khoản và attribution.
5. Gửi prototype/ảnh để người dùng duyệt bố cục, màu, thao tác và cách gọi tên chức năng.
6. Ghi biên bản duyệt và các điểm sửa.
7. Chỉ sau khi duyệt mới tạo nhánh triển khai UI; thay đổi lớn phải cập nhật screenshot baseline.

**Đầu ra bắt buộc**
- `docs/design/screenshots/`
- `docs/design/ui-decisions.md`
- Biên bản duyệt

**Tiêu chí đạt**
- [ ] Có ảnh cho trạng thái chính.
- [ ] Dữ liệu giả được gắn nhãn.
- [ ] Có quyết định duyệt trước khi code diện rộng.

### 6.3 — Dựng bản đồ/layers

**Mục đích:** Hiển thị đúng geometry từ dữ liệu và API.

**Các bước thực hiện**
1. Chọn Leaflet hoặc MapLibre dựa trên tile/vector needs, license, bundle và thiết bị.
2. Khởi tạo viewport theo boundary đã xác minh, không hardcode vùng phỏng đoán.
3. Tách layer nền, roads/POI, markers, route chính, alternative route và evidence state.
4. Hiển thị attribution OSM/tile provider theo quy định.
5. Xử lý pan/zoom/fit bounds/resize/touch và panel mở đóng.
6. Chỉ vẽ route từ API response; không nối marker bằng đường thẳng khi lỗi.
7. Giải quyết marker chồng lấn và POI sát nhau.

**Đầu ra bắt buộc**
- Map components
- Route/POI layers
- Attribution
- Map tests

**Tiêu chí đạt**
- [ ] Không vẽ route giả.
- [ ] Attribution nhìn thấy.
- [ ] Map hoạt động desktop/mobile.
- [ ] Layer có chú giải.

### 6.4 — Panel tìm đường và kết quả

**Mục đích:** Làm rõ lựa chọn và ý nghĩa số liệu.

**Các bước thực hiện**
1. Input điểm đi/đến có tìm kiếm, xóa, swap và chọn từ bản đồ.
2. Chỉ bật mode backend xác nhận khả dụng; mode khác hiển thị disabled kèm giải thích.
3. Đổi objective phải gửi request mới.
4. Hiển thị distance, estimated duration, units, assumptions và data version.
5. Directions chỉ hiển thị khi backend có dữ liệu; không tự bịa turn instructions.
6. Hiển thị warning cho snap xa, access chưa xác minh, ngoài vùng và mode hạn chế.
7. Thiết kế empty/loading/error/no-route/success với hành động khôi phục.

**Đầu ra bắt buộc**
- Route form
- Route summary
- Warnings/state components

**Tiêu chí đạt**
- [ ] Request phản ánh mode/objective.
- [ ] ETA có nhãn ước tính.
- [ ] Warning không bị giấu.
- [ ] Không tạo hướng dẫn giả.

### 6.5 — Kết nối API và hoàn thiện khả năng sử dụng

**Mục đích:** Đảm bảo thao tác UI không tạo race condition và dùng được mọi thiết bị.

**Các bước thực hiện**
1. Tạo typed API client dựa trên OpenAPI.
2. Hủy request cũ khi điểm/mode/objective thay đổi; response cũ không được ghi đè state mới.
3. Xử lý loading, retry, network error và giữ/xóa route cũ theo quy tắc UX.
4. Kiểm tra keyboard, focus, label, screen reader status và contrast.
5. Kiểm thử các viewport chính và thao tác touch/scroll.
6. Viết component test và E2E cho chọn điểm/tìm tuyến.
7. Kiểm tra performance render/map; tránh rerender toàn bộ map cho thay đổi text.

**Đầu ra bắt buộc**
- Typed API client
- `tests/ui/`
- `docs/reports/ui-review.md`
- Ảnh giao diện cuối

**Tiêu chí đạt**
- [ ] Request mới nhất quyết định state.
- [ ] API thật được tích hợp.
- [ ] Keyboard/mobile sử dụng được.
- [ ] Không lẫn demo và dữ liệu thật.

### 6.6 — UI cho ba mode, giờ khởi hành, route alternatives và transit

**Các bước**
1. Hiển thị ba lựa chọn ô tô, xe máy, đi bộ trong cùng bản đầu; trạng thái coverage được hiển thị nhưng không biến mode thành roadmap mở rộng.
2. Cho phép chọn shortest/fastest và departure time; giải thích ETA phụ thuộc speed profile (F5).
3. Cho phép khoanh vùng tránh trực tiếp trên bản đồ và chỉnh/xóa polygon (F3).
4. Hiển thị k tuyến thay thế, thứ hạng, khoảng cách/thời gian và thông tin near-duplicate (F6).
5. Hiển thị walk–bus itinerary gồm chặng đi bộ, điểm dừng, tuyến/chuyến, thời gian chờ và transfers (F7).
6. Có trạng thái loading/no-route/outside coverage/unknown access/no transit service/feed error.
7. UI trực quan hóa expanded/settled vertices theo thuật toán cho F4.

**Tiêu chí đạt**
- [ ] Cả ba road modes có thể chọn trong bản đầu.
- [ ] F5/F6/F7 hoạt động qua API thật, không phải dữ liệu tĩnh.
- [ ] Người dùng hiểu rõ thời gian là estimate nếu không có realtime feed.
- [ ] Có screenshot trạng thái thành công và lỗi.

## 4. Phân công bổ sung API/review Phase 6 (Trí)

**Đầu ra:** hỗ trợ API CORS/F4 (`search_trace`) và review typed client.

- [x] CORS allowlist origin dev local, cấu hình qua `HOLAROUTE_CORS_ORIGINS`, cấm `*`, giữ `X-Request-ID` cho cả preflight.
- [x] `POST /route` trả `search_trace` (`expanded`/`settled`, có tọa độ hoặc `null`), OpenAPI schema cho typed client.
- [x] Review `web/src/api.ts` trên nhánh `phase-6-thanh-web` theo `docs/architecture/api-contract.md`.
- [ ] Đồng bộ CORS và bổ sung type/UI F4 vào `web/` sau khi gộp với nhánh web; chạy lại E2E trình duyệt.

Chi tiết kiểm chứng và phát hiện: [`docs/reports/phase-6-api-support-report.md`](../reports/phase-6-api-support-report.md).

## 5. Cổng nghiệm thu phase

**Quyết định: `Go có điều kiện` sang Phase 7 (24/12/2026).**

- [x] Đã hợp nhất đủ cả 4 PR vào `phase-6` (`ba694ef`): **PR #46** (`web/` React 19 + TS + MapLibre GL JS `v6.23.1` + OpenFreeMap `bright`, đủ 87/87 POI), **PR #47** (cập nhật nguồn 2026 + Overpass diff audit `24/12/2026`), **PR #48** ([`map-layer-readiness.md`](../reports/map-layer-readiness.md)), **PR #49** (CORS dev local cấu hình + `F4` `search_trace`).
- [x] Kiểm chứng: `cd web && npm run build` (0 lỗi TS, `✓ built in 6.65s`), `mypy scripts engine api` (0 lỗi / 42 file), `pytest tests/api tests/routing -q` (22 passed), kiểm tra trực tiếp trên trình duyệt thật desktop (`1280×800`) + mobile (`390×844`) với 0 console error.
- [x] Điều kiện / giới hạn còn mở:
  1. Dữ liệu `access` Hòa Lạc vẫn giữ `unknown` (5.394 dòng fail-closed) chờ bằng chứng E2/VNU; `/route` trả `no_allowed_edges` trung thực, không vẽ tuyến giả.
  2. Chưa có công cụ vẽ polygon `avoid_area` (`F3`) và lớp vẽ `search_trace` (`F4`) trên UI.
  3. Đối chiếu sơ đồ infographic VNU (`01–12`): còn thiếu 4 tên riêng trong KML (`01` TT Giáo dục QPAN, `03`/`09` TT Thư viện & Tri thức số tạm/chính, `12` Khu QG-04) — không lấy tọa độ từ Google Maps hay đoán từ ảnh vẽ.
  4. Bundle JS `dist` hiện `1.264 kB` do MapLibre GL JS (có thể code-split ở Phase 7–9).
- [x] File phase và kế hoạch tổng thể đã cập nhật; quyết định **Go có điều kiện** sang Phase 7.
