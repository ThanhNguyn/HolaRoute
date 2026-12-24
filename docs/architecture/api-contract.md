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
