# Hợp đồng API HolaRoute (Phase 5)

> Implementation: [`api/main.py`](../../api/main.py), [`api/schemas.py`](../../api/schemas.py). OpenAPI tự sinh tại `/openapi.json` và `/docs` khi chạy `uvicorn`.
> Khớp với [`engine-api-contract.md`](engine-api-contract.md) và [`algorithm-contract.md`](algorithm-contract.md).

## 1. Endpoints

| Method | Path | Mục đích |
|---|---|---|
| `GET` | `/health` | Liveness probe (`200 {"status": "ok"}`) |
| `GET` | `/ready` | Readiness probe (`200` khi đã nạp graph & checksum hợp lệ; `503` khi thiếu/lỗi) |
| `GET` | `/metadata` | Trả `dataset_id`, `snapshot_id`, `schema_version`, coverage từng mode (`foot`/`motorcycle`/`motorcar`), `pois_count`, `limitations` |
| `GET` | `/pois/search` | Tìm POI tiếng Việt (chuẩn hóa không dấu khi so khớp, giữ nguyên tên gốc), hỗ trợ `q`, `category`, `limit` (`1..50`), `offset` |
| `POST` | `/route` | Định tuyến đường bộ (`mode` độc lập `objective`, `k` `1..10`, `departure_time` cho `F5`, `max_overlap` cho `F6`, `avoid_area` Polygon) |
| `POST` | `/transit` | Hành trình xe buýt `CSA` (`F7`/`T6`); trả `status="no_service"` nếu chưa nạp GTFS |

## 2. Quy ước lỗi & fail-closed

- Input sai schema / tọa độ ngoài WGS84 / `NaN` / `Infinity` → `422 Unprocessable Entity`.
- Graph chưa nạp → `503` (`status="graph_unavailable"`).
- Profile có `0` cạnh `allowed` (trạng thái hiện tại của Hòa Lạc) → `200` với `status="no_allowed_edges"`, `reason="EVIDENCE_UNVERIFIED"`, `routes=[]` (**không** trả route giả).
- Không tìm thấy node trong `max_snap_m` → `200` với `status="snap_failed"`.
- Không lộ stack trace; mọi response có header `X-Request-ID`.

## 3. Trực quan hóa F4 (`search_trace`)

`POST /route` trả thêm field `search_trace` (cùng cấp với `search_stats`; không thay đổi cấu trúc `search_stats`):

| Trường | Kiểu | Ý nghĩa |
|---|---|---|
| `search_trace.algorithm` | string | Thuật toán đã chạy (`dijkstra`, `astar`, `bidirectional`, `alt`, `ch`, `yen`, `time_dependent`) |
| `search_trace.objective` | string | `shortest` hoặc `fastest` |
| `search_trace.expanded[]` | list[object] | Các đỉnh bị pop khỏi heap theo thứ tự (`len == search_stats.nodes_popped`; gồm cả bản trùng/stale của Dijkstra/A*) |
| `search_trace.settled[]` | list[object] | Các đỉnh được chốt (settled) lần đầu theo thứ tự (`len == search_stats.nodes_settled`) |
| `expanded[]` / `settled[]` phần tử | `{node_id, phase, order, lon, lat}` | `phase`: `forward`/`backward` (bidirectional, CH) hoặc `forward`; `order`: thứ tự trong danh sách; `lon`/`lat`: `null` nếu graph không có tọa độ cho node (không tự bịa tọa độ) |

- Với `yen`, trace phản ánh lượt Dijkstra đầu tiên (primary search) khớp với `search_stats`.
- `search_trace = null` khi chưa chạy tìm kiếm: `no_allowed_edges`, `snap_failed`, `invalid_input`, hoặc graph chưa nạp (`503`). `no_route` sau khi đã tìm kiếm vẫn giữ trace các đỉnh đã duyệt.
- OpenAPI tại `/openapi.json` có schema `SearchTraceResponse` / `SearchTraceVertex` để sinh typed client.

## 4. CORS cho dev local

- Mặc định chỉ allow `http://localhost:5173` và `http://127.0.0.1:5173` (Vite dev).
- Có thể cấu hình lại bằng biến môi trường `HOLAROUTE_CORS_ORIGINS` (danh sách origin phân tách bởi dấu phẩy) hoặc tham số `create_app(cors_origins=...)`; **cấm** wildcard `*` (raise `ValueError` khi khởi tạo app).
- `allow_methods=["GET", "POST"]`, `allow_headers=["Content-Type", "X-Request-ID"]`, `expose_headers=["X-Request-ID"]`, không dùng credentials; preflight `OPTIONS` cũng có `X-Request-ID`.
