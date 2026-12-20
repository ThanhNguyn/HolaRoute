# Hợp đồng `engine/` ↔ `api/` (Phase 3 → Phase 4–5)

> Ngắn gọn cho Phase 4–5 bám chung một interface. Schema gốc: [`graph-model.md`](graph-model.md) và [`access-policy.md`](access-policy.md).

## 1. Tham số truy vấn chuẩn

| Trường | Kiểu / enum | Ghi chú |
|---|---|---|
| `origin`, `destination` | `{lon, lat}` (`EPSG:4326`) | Snap vào `VirtualSnapNode` (không sửa `Graph.nodes`) |
| `mode` | `foot \| motorcycle \| motorcar \| transit` | `transit` dùng `engine/graph/transit/` (GTFS `F7` tách riêng khỏi road graph) |
| `objective` | `shortest \| fastest` | `shortest` → `length_weight` (m); `fastest` → `time_weight` (s, ước tính mô hình, không phải traffic realtime) |
| `departure_time` | ISO 8601 (tùy chọn) | Bắt buộc khi bật `F5` (time-dependent) hoặc `transit`; nếu `FifoReport` có vi phạm thì từ chối chạy time-dependent Dijkstra |
| `k` | `int ≥ 1` (mặc định `1`) | `k > 1` dùng Yen (`F6`/`T5`) |

## 2. Đầu ra tuyến & trạng thái fail-closed

| Trường | Kiểu | Ý nghĩa |
|---|---|---|
| `status` | `ok \| no_route \| no_allowed_edges \| invalid_input \| fifo_violation` | Không fallback âm thầm sang `unknown` hay `conditional` |
| `snapshot_id`, `schema_version` | `string` | Lấy từ `data/processed/graphs/manifest.json` |
| `routes[]` | danh sách | Mỗi tuyến gồm `distance_m`, `estimated_time_s`, `geometry` (GeoJSON `LineString`, `EPSG:4326`), `edges[]` |
| `edges[]` | danh sách | Truy nguyên nguồn: `edge_id`, `source_way_ids`, `direction` (`+1/-1`), `layer`, `access_state`, `reason_codes`, `evidence_status` |
| `warnings[]` | danh sách chuỗi | Ví dụ: tốc độ chưa hiệu chuẩn, GTFS 2018 là dữ liệu lịch sử |

## 3. Artifact nạp runtime (`api/` lifespan)

- Nạp một lần qua `engine.graph.packaging.load_package("data/processed/graphs")`:
  - `hoa-lac-candidate.hrag` (inspect/QA/chẩn đoán)
  - `hoa-lac-{foot,motorcycle,motorcar}.hrag` + sidecar `.hrw` (`length_weight`, `time_weight`)
  - `manifest.json` (kiểm tra schema, kích thước, SHA-256 trước khi phục vụ)
- Nếu profile có `0` cạnh `allowed` (trạng thái hiện tại do `access_status=unknown`), API phải trả `status="no_allowed_edges"` kèm lý do `EVIDENCE_UNVERIFIED`, **không** tự suy `unknown` → `allowed`.
