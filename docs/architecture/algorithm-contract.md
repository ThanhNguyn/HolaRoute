# Hợp đồng gọi hàm & định dạng kết quả — Routing Engine (Phase 4)

> **Trạng thái:** Chốt cho engine Phase 4 (schema `phase4-routing-1`), dùng cho Phase 5 (API) và mọi caller nội bộ.
> **Ngày cập nhật:** 21/12/2026
> **Mã nguồn:** [`engine/routing/`](engine/routing/)
> **Chi tiết đầy đủ:** [`docs/architecture/algorithm-contract.md`](docs/architecture/algorithm-contract.md), [`docs/architecture/weight-objectives.md`](docs/architecture/weight-objectives.md)
> **Test hợp đồng:** [`tests/routing/test_contract.py`](tests/routing/test_contract.py)

## 1. Quy ước chung

- Mọi thứ import từ `engine.routing`; engine **không** phụ thuộc FastAPI/UI/DB.
- Hàm thuần, không sửa input; cùng input → cùng kết quả (tie-break tất định theo `(cost, node_id)` và thứ tự `edge_id`).
- Lỗi nghiệp vụ (request sai, node ngoài profile, graph rỗng, FIFO vi phạm) **trả về** `RouteResult` với `status` tương ứng, không ném exception. Chỉ dữ liệu graph hỏng khi dựng graph mới ném `GraphDataError`.
- Graph chỉ chứa cạnh `access_state == "allowed"`. Cạnh `unknown`/`conditional`/`prohibited` bị từ chối; không bao giờ suy `unknown` thành `allowed`.
- Không cộng/so sánh hai đại lượng: `shortest` tối ưu `length_m` (mét), `fastest` tối ưu `time_s` (giây).

## 2. Import và dựng graph

```python
from engine.routing import (
    RouteRequest,
    route,
    graph_from_weight_edges,
    graph_from_model_graph,
    graph_from_package,
    route_from_package,
    build_alt_index,
    build_ch_index,
    plan_transit_journey,
)
```

| Hàm | Chữ ký | Trả về |
|---|---|---|
| `graph_from_weight_edges` | `(*, dataset_id="fixture", snapshot_id="fixture-v1", nodes, edges, coords=None, crs="local", mode=None)` | `RoutingGraph` |
| `graph_from_model_graph` | `(source_graph, mode, *, way_tags=None, speed_profiles=None)` | `RoutingGraph` (chỉ cạnh `allowed`) |
| `graph_from_package` | `(loaded, mode)` | `RoutingGraph` (từ package `.hrag` đã nạp) |

- `nodes`: dãy `node_id`. `edges`: mỗi phần tử có `id`, `from`, `to`, `length_m`, `time_s` (tùy chọn metadata `source_ref`, `source_way_ids`, `direction`, `layer`, `access_state`, `reason_codes`, `evidence_status`, `geometry`). Fixture T1–T5 có thể dùng khóa `weight` vô hướng; giá trị này được sao vào **cả** `length_m` và `time_s` chỉ như quy ước fixture.
- `coords`: `{node_id: (lon, lat)}`; cần cho heuristic Haversine và `geometry` GeoJSON.
- `mode`: `None` (graph fixture chung) hoặc `"foot" | "motorcycle" | "motorcar"` (graph profile; request phải cùng mode).

## 3. Gọi truy vấn đường bộ

```python
result = route(
    graph,
    RouteRequest(
        source="A",
        target="C",
        mode="foot",
        objective="shortest",
        departure_time=None,
        k=1,
        options={},
    ),
    algorithm="dijkstra",
)
```

Chữ ký chính thức:

```python
route(
    graph: RoutingGraph,
    request: RouteRequest,
    *,
    algorithm: str = "dijkstra",
    heuristic: Heuristic | None = None,
    alt_index: ALTIndex | None = None,
    ch_index: CHIndex | None = None,
) -> RouteResult
```

| `algorithm` | Khi nào dùng | Ghi chú |
|---|---|---|
| `"dijkstra"` | Mặc định, oracle | `k > 1` được phép (tự chuyển sang Yen) |
| `"astar"` | Cần tăng tốc bằng heuristic | Heuristic truyền qua `heuristic=`; nếu `None` dùng Haversine đã kiểm chứng, không hợp lệ thì fallback `h=0` + warning |
| `"bidirectional"` | T3 | Không hỗ trợ `k > 1` |
| `"alt"` | T3 | Dựng index nếu chưa truyền `alt_index=`; `options`: `landmark_count` (mặc định 4), `landmarks` |
| `"ch"` | T3 | Dựng index nếu chưa truyền `ch_index=`; `options`: không bắt buộc |
| `"yen"` | T5, `k` tuyến loopless | `options`: `max_overlap` (bật lọc F6, mặc định ngưỡng 0.8), `pool_factor` |
| `"time_dependent"` | T4 | Bắt buộc `objective="fastest"` và `departure_time` ISO 8601; profile lấy từ `DEFAULT_TIME_PROFILES` |

- `request.k > 1` với `algorithm` không phải `dijkstra`/`yen` → `status="invalid_input"`, `reason="k_not_supported_for_algorithm"`.
- `options.v_max_mps` (dương, hữu hạn) dùng cho heuristic `fastest`.
- `alt_index`/`ch_index` chỉ được tái sử dụng khi cùng `graph` và cùng `objective`; nếu không, engine tự dựng lại.

### 3.1 Gọi qua package / tiện ích

```python
result = route_from_package(loaded_package, request, algorithm="dijkstra", ch_index=ch)
```

```python
alt = build_alt_index(graph, "shortest", landmark_count=4)
result = route(graph, request, algorithm="alt", alt_index=alt)

ch = build_ch_index(graph, "shortest")
result = route(graph, request, algorithm="ch", ch_index=ch)
```

- `SearchStats.preprocessing_elapsed_ms` ghi thời gian dựng index; thời gian query nằm ở `SearchStats.elapsed_ms`.
- Khi truyền index đã dựng sẵn, query không tính lại preprocessing.

## 4. Định dạng kết quả đường bộ (`RouteResult.to_dict()`)

```json
{
  "status": "ok",
  "reason": "",
  "message": "",
  "algorithm": "dijkstra",
  "graph_version": "demo@demo-v1",
  "snapshot_id": "demo-v1",
  "schema_version": "phase4-routing-1",
  "routes": [
    {
      "nodes": ["A", "B", "C"],
      "edges": ["ab", "bc"],
      "edge_details": [
        {
          "edge_id": "ab",
          "from_node": "A",
          "to_node": "B",
          "source_ref": "fixture:edge/ab",
          "source_way_ids": [],
          "direction": 1,
          "layer": 0,
          "access_state": "allowed",
          "reason_codes": [],
          "evidence_status": "fixture"
        },
        {
          "edge_id": "bc",
          "from_node": "B",
          "to_node": "C",
          "source_ref": "fixture:edge/bc",
          "source_way_ids": [],
          "direction": 1,
          "layer": 0,
          "access_state": "allowed",
          "reason_codes": [],
          "evidence_status": "fixture"
        }
      ],
      "cost": 200.0,
      "cost_unit": "m",
      "distance_m": 200.0,
      "estimated_time_s": 200.0,
      "geometry": {
        "type": "LineString",
        "coordinates": [[105.0, 21.0], [105.001, 21.0], [105.002, 21.0]]
      },
      "objective": "shortest"
    }
  ],
  "search_stats": {
    "nodes_popped": 3,
    "nodes_settled": 3,
    "edges_relaxed": 3,
    "elapsed_ms": 0.0238,
    "forward_popped": 0,
    "backward_popped": 0,
    "preprocessing_elapsed_ms": null
  },
  "warnings": []
}
```

| Trường | Kiểu | Ý nghĩa |
|---|---|---|
| `status` | string | `ok`, `no_route`, `no_allowed_edges`, `invalid_input`, `fifo_violation` |
| `reason` | string | Mã lý do (bảng §5); rỗng khi `ok` |
| `message` | string | Mô tả cho người đọc |
| `algorithm` | string | Thuật toán đã chạy (`"yen"` khi `k > 1` hoặc `algorithm="yen"`) |
| `graph_version` | string | `"{dataset_id}@{snapshot_id}"` |
| `snapshot_id`, `schema_version` | string | Truy nguyên snapshot/schema |
| `routes` | list | Tối đa `k` tuyến, sắp theo chi phí không giảm; rỗng nếu lỗi |
| `routes[].nodes` | list[string] | Dãy `node_id` liên tiếp |
| `routes[].edges` | list[string] | Dãy `edge_id` tương ứng từng bước |
| `routes[].edge_details` | list[object] | Metadata từng cạnh (nguồn, access, layer, evidence) |
| `routes[].cost`, `cost_unit` | number, `"m"`/`"s"` | Đại lượng được tối ưu theo `objective` |
| `routes[].distance_m` | number (m) | Tổng `length_m` của tuyến, **luôn có** |
| `routes[].estimated_time_s` | number (s) | Tổng `time_s` của tuyến, **luôn có** |
| `routes[].geometry` | object \| null | GeoJSON `LineString` `[lon, lat]`; `null` nếu thiếu tọa độ/geometry |
| `routes[].objective` | string | `shortest` hoặc `fastest` |
| `routes[].legs` | list | Chỉ xuất hiện khi có (đường bộ thường rỗng) |
| `search_stats` | object | `nodes_popped`, `nodes_settled`, `edges_relaxed`, `elapsed_ms`, `forward_popped`, `backward_popped`, `preprocessing_elapsed_ms` |
| `search_trace` | object \| null | Trace F4: `{algorithm, objective, expanded[], settled[]}`; mỗi event `{node_id, phase}` (API bổ sung `order`, `lon`, `lat`); `null` khi không chạy tìm kiếm |
| `warnings` | list[string] | Cảnh báo giả định/chính sách (xem §6) |

- `source == target` (node hợp lệ, graph không rỗng): `status="ok"`, một route `nodes=[source]`, `edges=[]`, `cost=0.0`, `distance_m=0.0`, `estimated_time_s=0.0`.
- Với `k > 1`, mỗi phần tử `routes` có cùng cấu trúc trên.
- Response trả về object dataclass (`RouteResult`); gọi `.to_dict()` để lấy JSON ở trên. Các field số trong JSON được làm tròn: `cost` 6 chữ số, `distance_m`/`estimated_time_s` 3 chữ số, `elapsed_ms` 6 chữ số.

## 5. Trạng thái và lý do

| `status` | Khi nào | `reason` điển hình |
|---|---|---|
| `ok` | Có ít nhất một tuyến | `""` |
| `no_route` | Graph hợp lệ nhưng không tìm thấy đường | `UNREACHABLE` |
| `no_allowed_edges` | Graph không có cạnh `allowed` | `EVIDENCE_UNVERIFIED` (graph profile Phase 3) hoặc `EMPTY_GRAPH` (graph fixture không gắn mode) |
| `invalid_input` | Request/graph/thuật toán/trọng số không hợp lệ | `unsupported_algorithm`, `invalid_request`, `invalid_source`, `invalid_target`, `unsupported_mode`, `unsupported_objective`, `invalid_k`, `invalid_departure_time`, `invalid_options`, `invalid_weight`, `source_not_found`, `target_not_found`, `source_outside_profile`, `target_outside_profile`, `mode_mismatch`, `missing_departure_time`, `objective_not_supported`, `k_not_supported_for_algorithm`, `transit_requires_transit_router` |
| `fifo_violation` | Time-dependent gặp cạnh/hàm thời gian vi phạm FIFO | `FIFO_VIOLATION` |

Quy tắc fail-closed:

- Profile Hòa Lạc hiện có `0` cạnh `allowed` → mọi query trả `no_allowed_edges` + `EVIDENCE_UNVERIFIED`, `routes=[]`.
- Node ngoài profile của graph có `mode` → `source_outside_profile` / `target_outside_profile`.
- Không có fallback sang cạnh `unknown`/`conditional` ở bất kỳ nhánh nào.

## 6. Warning và quy ước theo objective

- `objective="fastest"` luôn có `FASTEST_WARNING` (nêu rõ tốc độ là profile Phase 3 **chưa hiệu chuẩn**, không phải traffic realtime).
- `time_dependent` thêm `time_profile:<profile_id> — <source>` và `ASSUMPTION_LABEL`.
- `astar` có thể thêm `heuristic_fallback:<lý do>`.
- `yen` thêm `k_greater_than_available: requested k=..., found ...` nếu thiếu tuyến; thêm `f6_overlap_filter: max_overlap=... (deterministic policy threshold)` khi bật F6.
- `options.max_overlap` mặc định `0.8` (`DEFAULT_MAX_OVERLAP`), đo bằng `length_m` vật lý, tách biệt với điều kiện loopless.

## 7. Truy vấn transit (CSA — T6)

```python
journey = plan_transit_journey(
    network,
    source="S1",
    target="S3",
    departure_time="2026-01-01T07:00:00+07:00",
    service_date="2026-01-01",
    transfer_model=None,
    access_mode="stop",  # "stop" | "road"
)
```

- Có thể truyền `RouteRequest(source=..., target=..., departure_time=...)` thay cho keyword `source`/`target`/`departure_time`.
- Thiếu `source`/`target`/`departure_time` → ném `ValueError`; timezone lạ không hỗ trợ → lỗi `invalid_timezone`.
- `route()` đường bộ từ chối `mode="transit"` với `invalid_input` / `transit_requires_transit_router`.

Kết quả `TransitJourney.to_dict()`:

```json
{
  "found": true,
  "source": "S1",
  "target": "S3",
  "departure_sec": 25200.0,
  "arrival_sec": 25800.0,
  "travel_time_s": 600.0,
  "service_date": "2026-01-01",
  "stops": ["S1", "S2", "S3"],
  "legs": [
    {
      "kind": "connection",
      "from_stop": "S1",
      "to_stop": "S2",
      "departure_sec": 25200.0,
      "arrival_sec": 25500.0,
      "connection_id": "c1",
      "trip_id": "T1",
      "route_id": "R1",
      "walk_time_s": 0.0,
      "source_ref": ""
    }
  ],
  "search_stats": {
    "nodes_popped": 0,
    "nodes_settled": 0,
    "edges_relaxed": 0,
    "elapsed_ms": 0.1,
    "forward_popped": 0,
    "backward_popped": 0,
    "preprocessing_elapsed_ms": null
  }
}
```

- `legs[].kind`: `"connection" | "footpath" | "access" | "egress"`.
- Khi `found=false`: `arrival_sec=null`, `travel_time_s=null`, `stops=[]`, `legs=[]`.
- GTFS hiện có là dữ liệu lịch sử 2018 (không phải lịch 2026); CSA chỉ mô hình earliest-arrival theo timetable tĩnh.

## 8. Ví dụ chạy được

```python
from engine.routing import RouteRequest, graph_from_weight_edges, route

graph = graph_from_weight_edges(
    nodes=["A", "B", "C"],
    edges=[
        {"id": "ab", "from": "A", "to": "B", "length_m": 100.0, "time_s": 100.0},
        {"id": "bc", "from": "B", "to": "C", "length_m": 100.0, "time_s": 100.0},
        {"id": "ac", "from": "A", "to": "C", "length_m": 300.0, "time_s": 20.0},
    ],
    coords={"A": (105.0, 21.0), "B": (105.001, 21.0), "C": (105.002, 21.0)},
    crs="EPSG:4326",
    dataset_id="demo",
    snapshot_id="demo-v1",
)

shortest = route(graph, RouteRequest(source="A", target="C", objective="shortest"))
fastest = route(graph, RouteRequest(source="A", target="C", objective="fastest"))

assert shortest.status == "ok"
assert shortest.routes[0].cost == 200.0 and shortest.routes[0].cost_unit == "m"
assert shortest.routes[0].edges == ("ab", "bc")
assert fastest.routes[0].cost == 20.0 and fastest.routes[0].cost_unit == "s"
assert fastest.routes[0].edges == ("ac",)
assert fastest.routes[0].distance_m == 300.0
```

## 9. Kiểm tra hợp đồng

```bash
python -m pytest tests/routing/test_contract.py -q
python -m pytest tests/routing -q
python -m mypy scripts engine
python scripts/topology/check_algorithm_inputs.py
```

- `tests/routing/test_contract.py` khóa các trạng thái, đơn vị, tie-break, fail-closed access, geometry và objective fixture.
- Khi thay đổi schema/trạng thái/chữ ký, cập nhật đồng thời file này, `docs/architecture/algorithm-contract.md` và test hợp đồng.
