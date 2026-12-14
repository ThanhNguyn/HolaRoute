# Tóm tắt audit topology (tự động)

> File này do `scripts/topology/audit_topology.py` sinh ra. Chỉ là bằng chứng kỹ thuật, không thay thế báo cáo `routing-coverage.md` và không thay thế xác minh access của con người.

- Nguồn: `data/derived/roads-inventory.csv (PR #22 Thịnh, chưa merge vào phase-1)`
- SHA-256: `066BD9C732B86E739D107BE4765FC6D9307E6C98454351DEDC95D1C67EDF2952` (550605 bytes)
- Ngày snapshot: **2026-12-13 (OSM API live; per-element timestamps)**
- Dung sai near-miss: **1.0 m**
- Node/way: **5024** / **899** (routable way: **883**)

## 1. Endpoint gần nhau nhưng không nối

Tổng: **0** cặp (hiển thị tối đa 0).

## 2. Đoạn cắt nhau / endpoint trên đoạn nhưng không tạo node

- Cắt nhau cùng tầng: **0**
- Endpoint nằm trên đoạn khác cùng tầng: **24**
- Khác tầng (bridge/tunnel/layer, không nối là đúng): **0**

| Kiểu | Way A | Way B | Layer | Khoảng cách (m) | Lat | Lon |
|---|---|---|---|---|---|---|
| endpoint_on_segment | 954125540 | 1570330311 | 0 | 0.92 | 21.0082291 | 105.4967641 |
| endpoint_on_segment | 954296316 | 954304507 | 0 | 1.0 | 21.0188545 | 105.4934354 |
| endpoint_on_segment | 1216158211 | 1569959249 | 0 | 0.47 | 20.9988401 | 105.5175619 |
| endpoint_on_segment | 1318794040 | 1364735073 | 0 | 0.57 | 21.0211065 | 105.5079552 |
| endpoint_on_segment | 1364735072 | 1364735073 | 0 | 0.8 | 21.0211365 | 105.5077013 |
| endpoint_on_segment | 1364735085 | 1570303320 | 0 | 0.64 | 20.9997363 | 105.5045269 |
| endpoint_on_segment | 1564583398 | 1569608048 | 0 | 0.51 | 20.9933579 | 105.5060801 |
| endpoint_on_segment | 1564583399 | 1569608050 | 0 | 0.79 | 20.9932103 | 105.5054996 |
| endpoint_on_segment | 1565093174 | 1570548379 | 0 | 0.68 | 21.0124811 | 105.5154037 |
| endpoint_on_segment | 1569592404 | 1569621069 | 0 | 0.97 | 20.9990432 | 105.4989513 |
| endpoint_on_segment | 1569621073 | 1569899988 | 0 | 0.87 | 20.9982478 | 105.4983409 |
| endpoint_on_segment | 1569621073 | 1569899993 | 0 | 0.87 | 20.9982447 | 105.4983418 |
| endpoint_on_segment | 1569622859 | 1569622861 | 0 | 0.62 | 20.9977966 | 105.514959 |
| endpoint_on_segment | 1569638348 | 1569638359 | 0 | 0.97 | 20.9937681 | 105.5021543 |
| endpoint_on_segment | 1569652007 | 1569905609 | 0 | 0.53 | 20.994834 | 105.5010383 |
| endpoint_on_segment | 1569655972 | 1569905617 | 0 | 0.34 | 20.9947658 | 105.5006506 |
| endpoint_on_segment | 1569655972 | 1569909239 | 0 | 0.3 | 20.9950643 | 105.4994496 |
| endpoint_on_segment | 1569903252 | 1570284294 | 0 | 0.37 | 21.0039791 | 105.5128602 |
| endpoint_on_segment | 1569903252 | 1570284295 | 0 | 0.67 | 21.0039791 | 105.5128602 |
| endpoint_on_segment | 1570242507 | 1570303184 | 0 | 0.97 | 21.0010712 | 105.5123753 |
| endpoint_on_segment | 1570245400 | 1570303186 | 0 | 0.37 | 21.0009706 | 105.5126678 |
| endpoint_on_segment | 1570245897 | 1570248610 | 0 | 0.93 | 20.9942547 | 105.5093742 |
| endpoint_on_segment | 1570280088 | 1570286847 | 0 | 0.44 | 21.0117484 | 105.4927639 |
| endpoint_on_segment | 1570312260 | 1570318602 | 0 | 0.81 | 21.0085291 | 105.4965078 |

## 3. Barrier trên way

Không phát hiện barrier node trên way routable.

## 4. Connected components theo mode

| Mode | Nodes | Edges | Components | Largest | Share | Isolated |
|---|---|---|---|---|---|---|
| foot | 4115 | 8736 | 12 | 3956 | 96.14% | 0 |
| motorcycle | 2436 | 4089 | 13 | 2291 | 94.05% | 1 |
| motorcar | 2350 | 3915 | 13 | 2205 | 93.83% | 1 |

### Cụm theo foot

| Hạng | Size | Main | Centroid (lat, lon) | Tên way mẫu |
|---|---|---|---|---|
| 0 | 3956 | True | 21.0052314, 105.5046402 | Cầu Số 11 - Tuyến 7, Tuyến Số 10, Tuyến Số 12, Tuyến Số 2, Vòng Xuyến Tuyến Số 12 |
| 1 | 36 | False | 21.0210882, 105.5184739 | Ngõ 198 Quốc Lộ 21A, way/952579890, way/956686189, way/956688689 |
| 2 | 31 | False | 21.010815, 105.5166742 | way/1072584016, way/1193924642, way/1527496082, way/896500030 |
| 3 | 28 | False | 20.9911566, 105.5057546 | way/1299902913, way/954246262 |
| 4 | 19 | False | 20.9951961, 105.522126 | Ngõ 1 Cụm 1 Thôn 2 Thạch Hoà |
| 5 | 10 | False | 21.0225871, 105.5140278 | way/952586031 |

### Cụm theo motorcycle

| Hạng | Size | Main | Centroid (lat, lon) | Tên way mẫu |
|---|---|---|---|---|
| 0 | 2291 | True | 21.0068591, 105.5030551 | Cầu Số 10, Cầu Số 11 - Tuyến 7, Cầu Số 9, Tuyến Số 09, Tuyến Số 10 |
| 1 | 36 | False | 21.0210882, 105.5184739 | Ngõ 198 Quốc Lộ 21A, way/952579890, way/956686189, way/956688689 |
| 2 | 28 | False | 20.9911566, 105.5057546 | way/1299902913, way/954246262 |
| 3 | 23 | False | 21.0111726, 105.5172477 | way/1072584016, way/1193924642, way/1527496082, way/896500030 |
| 4 | 19 | False | 20.9951961, 105.522126 | Ngõ 1 Cụm 1 Thôn 2 Thạch Hoà |
| 5 | 10 | False | 21.0225871, 105.5140278 | way/952586031 |

### Cụm theo motorcar

| Hạng | Size | Main | Centroid (lat, lon) | Tên way mẫu |
|---|---|---|---|---|
| 0 | 2205 | True | 21.0063884, 105.5032994 | Cầu Số 10, Cầu Số 11 - Tuyến 7, Cầu Số 9, Tuyến Số 09, Tuyến Số 10 |
| 1 | 36 | False | 21.0210882, 105.5184739 | Ngõ 198 Quốc Lộ 21A, way/952579890, way/956686189, way/956688689 |
| 2 | 28 | False | 20.9911566, 105.5057546 | way/1299902913, way/954246262 |
| 3 | 23 | False | 21.0111726, 105.5172477 | way/1072584016, way/1193924642, way/1527496082, way/896500030 |
| 4 | 19 | False | 20.9951961, 105.522126 | Ngõ 1 Cụm 1 Thôn 2 Thạch Hoà |
| 5 | 10 | False | 21.0225871, 105.5140278 | way/952586031 |

## 5. Ứng viên POI cho fixture T1–T6

Tổng POI ứng viên: **0** (cần review).

## 6. Cặp điểm ứng viên test

Chưa đủ POI để tạo cặp điểm test.
