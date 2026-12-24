# Báo cáo hỗ trợ API Phase 6 — CORS, F4 `search_trace` và review typed client

- **Nhánh:** `phase-6-tri-api-cors-f4` (tách từ `phase-6` tại `a5c4e21`)
- **Ngày kiểm tra:** 24/12/2026
- **Phạm vi:** phần việc API/review của Trí trong Phase 6; không sửa `web/` của Thành.

## 1. CORS cho dev local (`api/main.py`)

- Dùng `CORSMiddleware` với allowlist tường minh, mặc định `http://localhost:5173` và `http://127.0.0.1:5173`.
- Cấu hình qua `create_app(cors_origins=...)` hoặc biến môi trường `HOLAROUTE_CORS_ORIGINS` (phân tách bằng dấu phẩy); từ chối wildcard `*` bằng `ValueError`.
- `allow_methods=["GET", "POST"]`, `allow_headers=["Content-Type", "X-Request-ID"]`, `expose_headers=["X-Request-ID"]`, không dùng credentials.
- Middleware được đăng ký trước middleware `X-Request-ID` hiện có để cả preflight `OPTIONS` cũng có `X-Request-ID`.

## 2. Trực quan hóa F4 — `search_trace`

- `engine/routing/types.py`: thêm `SearchTraceEvent`, `SearchTrace`; `SearchStats` giữ nguyên các key `to_dict()` cũ và lưu thêm `expanded`/`settled`; `RouteResult.to_dict()` trả thêm `search_trace` (`null` khi chưa tìm kiếm).
- `engine/routing/algorithms.py`: ghi event cho `dijkstra`, `astar`, `bidirectional`, `alt`, `ch`, `yen` (lượt Dijkstra chính), `time_dependent`; `expanded` = mỗi lần pop heap (gồm stale), `settled` = đỉnh chốt lần đầu; `phase` là `forward`/`backward` với tìm kiếm hai phía.
- `api/schemas.py` + `api/main.py`: `POST /route` trả `search_trace` gồm `algorithm`, `objective`, `expanded[]`, `settled[]`; mỗi phần tử `{node_id, phase, order, lon, lat}`, tọa độ lấy từ `graph.coords` và giữ `null` nếu thiếu (không bịa tọa độ). OpenAPI có schema `SearchTraceResponse` / `SearchTraceVertex`.
- Trạng thái fail-closed giữ nguyên: Hòa Lạc thật vẫn trả `no_allowed_edges` / `EVIDENCE_UNVERIFIED`, `routes=[]`, `search_trace=null`.

## 3. Kết quả kiểm chứng

- `python -m mypy scripts engine api` → `Success: no issues found in 42 source files`.
- `python -m pytest tests/api tests/routing -q` → **22 passed**.
- `python -m pytest tests/api --cov=api --cov-branch --cov-report=term-missing -q` → **13 passed, 93% branch coverage** (`api/main.py` 93%, `api/schemas.py` 98%, `api/snapping.py` 87%).
- Smoke test HTTP thật bằng `uvicorn api.main:app` trên `127.0.0.1:8765`:
  - Preflight `OPTIONS /route` với `Origin: http://localhost:5173` → `200`, `Access-Control-Allow-Origin: http://localhost:5173`, `Access-Control-Allow-Methods: GET, POST`, có `X-Request-ID`.
  - `POST /route` với package Hòa Lạc thật → `200`, có `Access-Control-Allow-Origin`, `Access-Control-Expose-Headers: X-Request-ID`, `status=no_allowed_edges`, `reason=EVIDENCE_UNVERIFIED`, `routes=0`, `search_trace=null`.
- Test tự động bao phủ: CORS default/env/wildcard, preflight, origin bị chặn, `search_trace` cho shortest/fastest/yen/snap lỗi/real package, giữ trace khi `no_route`, khớp `len(expanded)==nodes_popped` và `len(settled)==nodes_settled` cho toàn bộ thuật toán, OpenAPI schema.
- **Chưa chạy toàn bộ `pytest -q`:** 4 file test GIS cũ lỗi collection do môi trường hiện tại thiếu `networkx`/`geopandas`; không liên quan các test API/routing đã chạy.

## 4. Review typed API client

Đối tượng review: `web/src/api.ts` trên nhánh `origin/phase-6-thanh-web` (`4bd1bce`), đối chiếu `docs/architecture/api-contract.md` và OpenAPI của nhánh này. Đây là review tĩnh + đối chiếu API integration test; nhánh hiện tại không chứa `web/` nên **chưa chạy browser E2E** với client.

| Hạng mục | Kết quả |
|---|---|
| `getMetadata` → `GET /metadata` | Khớp path; kiểu `MetadataResponse` khớp các trường API trả |
| `searchPOIs` → `GET /pois/search` | Khớp query `q`, `limit`, `offset` và response `POISearchResponse` |
| `postRoute` → `POST /route` | Khớp path và các field UI đang gửi (`origin`, `destination`, `mode`, `objective`, `algorithm`, `departure_time`, `k`) |
| `postTransit` → `POST /transit` | Khớp path và body UI đang gửi |

**Phát hiện cần xử lý (cho Thành):**

1. **[Cao] `fetchJSON` coi HTTP 503 là thành công** (`if (!res.ok && res.status !== 503) throw`). Khi graph chưa nạp, `/metadata` trả 503 `{"detail":"graph_unavailable"}` nhưng bị ép kiểu thành `MetadataResponse`; `App.tsx` gọi `metadata?.modes.find(...)` sẽ lỗi runtime vì không có `modes`. Nên ném lỗi cho mọi `!res.ok` (hoặc tách kiểu lỗi) và hiển thị trạng thái lỗi rõ ràng.
2. **[Trung bình] Thiếu kiểu F4 và UI layer:** `RouteAPIResponse` chưa có `search_trace`/`SearchTraceResponse`/`SearchTraceVertex`; bước 6.6.7 (UI trực quan hóa expanded/settled) chưa được nối. Cần bổ sung type theo OpenAPI mới và layer bản đồ.
3. **[Trung bình] Client viết tay chưa sinh từ OpenAPI** nên đã lệch chi tiết so với hợp đồng: `RouteItem` thiếu `edge_details`; journey/leg transit thiếu `source`, `target`, `departure_sec`, `service_date`, `search_stats`, `connection_id`, `walk_time_s`, `source_ref`; request route thiếu tùy chọn `max_overlap`, `avoid_area`, `max_snap_m`; `algorithm` để `string` thay vì union. Nên sinh bằng `openapi-typescript` từ `/openapi.json` hoặc đồng bộ type + test hợp đồng.
4. **[Thông tin — khi merge]** Nhánh `phase-6-thanh-web` đã thêm một `CORSMiddleware` hardcode trong `api/main.py`. Khi gộp PR cần giữ **một** khối CORS cấu hình được của nhánh này và bỏ khối trùng để không lặp middleware; giữ thứ tự trước middleware `X-Request-ID`.
5. **[Thông tin]** Vite dev proxy `/api` gọi backend cùng origin nên không kích hoạt CORS trên trình duyệt dev; CORS allowlist chủ yếu cho gọi trực tiếp/deploy tách domain.

## 5. Rủi ro còn lại / chưa kiểm tra

- Package thật hiện có `0` cạnh `allowed`, nên F4 mới được kiểm chứng bằng graph synthetic; trên Hòa Lạc thật `search_trace=null` là đúng fail-closed.
- `graph_from_package` hiện không nạp `graph.coords`, nên khi access được mở và có tuyến thật, `lon`/`lat` trong `search_trace` sẽ là `null` (đồng thời snapping cũng cần nguồn tọa độ). Cần bổ sung nạp tọa độ node từ package/artifact trước khi dùng F4 thực địa.
- Chưa có E2E trình duyệt giữa API nhánh này với `web/` của Thành; cần rebase/merge nhánh web, bổ sung `search_trace` vào client, rồi chạy kiểm thử UI F4.
- Môi trường local thiếu dependency GIS tùy chọn (`networkx`, `geopandas`) nên chưa chạy được toàn bộ test suite cũ.
