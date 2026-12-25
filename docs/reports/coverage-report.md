# Báo cáo Coverage lõi — Phase 7 (`7.5`, `R3`)

> **Ngày chạy:** 24/12/2026  
> **Môi trường:** Windows, Python 3.14.3, `pytest` + `pytest-cov` (branch coverage)  
> **Nhánh:** `phase-7-tri-core-tests` (base `origin/phase-7-thanh-e2e-integration` = `75e149a`)  
> **Lưu ý:** Đây là coverage trên **fixture tổng hợp** (Hòa Lạc thật hiện có `0` cạnh `allowed` do fail-closed `EVIDENCE_UNVERIFIED`); **không** phải field verification.

## 1. Lệnh chạy

```bash
python -m pytest tests/routing tests/api tests/e2e \
  tests/test_phase3_transit.py tests/test_phase3_weights.py tests/test_phase3_access.py \
  tests/test_phase3_graph_model.py tests/test_phase3_packaging.py \
  tests/test_export_map_layers.py \
  --cov=engine/routing --cov=engine/graph/transit --cov=api \
  --cov-branch --cov-report=term-missing -o addopts="" -q
```

Kết quả: **153 passed, 388 subtests passed** (1 cảnh báo deprecation của `starlette.testclient`).

## 2. Kết quả theo module (`--cov-branch`)

| Module | Stmts | Miss | Branch | BrPart | Cover | Missing |
|---|---:|---:|---:|---:|---:|---|
| `api/__init__.py` | 2 | 0 | 0 | 0 | 100% | — |
| `api/main.py` | 211 | 10 | 44 | 7 | 93% | 70, 83, 138, 146, 156, 185→192, 265–267, 275, 395 |
| `api/schemas.py` | 102 | 1 | 2 | 1 | 98% | 69 |
| `api/snapping.py` | 69 | 6 | 22 | 6 | 87% | 38, 70, 76, 81, 93, 102 |
| `engine/graph/transit/__init__.py` | 2 | 0 | 0 | 0 | 100% | — |
| `engine/graph/transit/model.py` | 319 | 0 | 134 | 0 | 100% | — |
| `engine/routing/__init__.py` | 4 | 0 | 0 | 0 | 100% | — |
| `engine/routing/algorithms.py` | 600 | 10 | 274 | 11 | 98% | 56, 59–60, 65, 270→314, 284, 299, 303, 357, 360→369, 488, 507 |
| `engine/routing/transit.py` | 190 | 0 | 76 | 0 | 100% | — |
| `engine/routing/types.py` | 180 | 8 | 26 | 8 | 92% | 215, 235, 237, 248, 250, 262, 301, 307 |
| **TOTAL** | **1679** | **35** | **578** | **33** | **97%** | — |

**Ngưỡng `R3`:** lõi định tuyến/transit + API đạt **97%** branch coverage, vượt ngưỡng **≥ 85%**. CI (`.github/workflows/ci.yml`) đặt `--cov-fail-under=85` cho đúng phạm vi này và upload `coverage.xml` làm artifact.

## 3. Phạm vi test bổ sung (`7.5`)

| File | Số test | Nội dung chính |
|---|---:|---|
| `tests/routing/test_phase7_f3_f5_f6.py` | 26 | Matrix 3 mode × objective × departure-time/avoid_area; restriction/oneway/unknown fail-closed; F5 trước/trong/sau peak + FIFO + time-dependent oracle; Yen `k`/loopless/ordering/overlap; lỗi biên |
| `tests/routing/test_phase7_transit.py` | 22 | GTFS service date/exception, timezone, waiting, transfer/walk links, access/egress road, validation, `no_service`, CSA vs time-expanded oracle (fixture + synthetic + Hypothesis 60 ví dụ), normalization/to_dict/stats, object-model attribution & zoneinfo dispatch |
| `tests/routing/test_phase7_properties.py` | 7 | Hypothesis Dijkstra vs Floyd–Warshall; mọi thuật toán khớp Dijkstra; Yen loopless/không trùng/thứ tự chi phí; không trộn đơn vị length/time; fail-closed access; FIFO; time-dependent oracle |

## 4. Khoảng trống và giới hạn

- Local thiếu `networkx`/`geopandas` nên **4 file test GIS cũ chưa collect được**; CI cài đủ dependency (`pip install -e ".[dev]"` kéo theo `osmnx`) và chạy toàn bộ `pytest`.
- Coverage đo trên fixture tổng hợp (`tests/fixtures/graph/gtfs/` và fixture trong test); **chưa** chạy trên dữ liệu Hòa Lạc thật vì access còn `unknown`.
- Mutation testing được lưu riêng tại [`mutation-test-report.md`](mutation-test-report.md).
- Chưa chạy tải đồng thời, quét CVE (`pip-audit`/`npm audit`) hoặc Lean 4 local ở Phase 7.
