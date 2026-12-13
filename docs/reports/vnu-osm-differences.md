# Đối chiếu bản đồ hiện trạng VNU (2026) và OpenStreetMap — ĐHQGHN Hòa Lạc

> **Task:** Phase 1 — 1.4  
> **Người phụ trách:** Nguyễn Tuấn Thành (25112107)  
> **Trạng thái:** Đã hoàn thành đối chiếu sơ bộ từ Overpass API (13/12/2026); sẵn sàng đối chiếu tiếp khi có snapshot PBF chính thức của Thịnh.  
> **Phương pháp truy vấn OSM:** Overpass API (`https://overpass-api.de/api/interpreter`), ngày `13/12/2026`, tâm `way/923220611` (`21.0057, 105.5035`), bán kính `1.800 m` (tổng 307 đối tượng `name` / `barrier=gate` / `amenity=parking`).

---

## 1. Nguồn hiện trạng 2026 đã đối chiếu

| Nguồn | Thời điểm công bố | Vai trò | Trạng thái |
|---|---|---|---|
| [Bản đồ đô thị ĐHQGHN tại Hòa Lạc (VNU)](https://vnu.edu.vn/co-so-hoa-lac/hoc-tap-tai-co-so-hoa-lac/ban-do-do-thi-dhqghn-tai-hoa-lac) | Đăng lại 13/08/2026 (`hoa-lac-map-2.jpg`) | Danh sách 12 cụm công trình/POI chuẩn | Đã đối chiếu với OSM |
| [Green & Smart Campus Map (Google My Maps)](https://www.google.com/maps/d/viewer?mid=1D9Eaubo9sK9_KCTOqSD4n2_5AbZkoV4) | Tham chiếu 2026 | Lớp cổng 3/4/5, điểm dừng buýt, bãi đỗ xe | Đối chiếu tên/cụm; cần kiểm tra thêm tọa độ KML nếu xuất được |
| [OpenStreetMap (`way/923220611` + Overpass)](https://www.openstreetmap.org/way/923220611) | Truy vấn 13/12/2026 | Hình học véc-tơ, ID, tọa độ và tags hiện hành | Đã trích xuất 307 đối tượng |
| [Bản đồ quy hoạch 1:5000 (2019, đăng 07/2025)](https://cdnportal.vnu.edu.vn/data/0/documents/2025/07/08/upload_2/qh02a-qh-tmb-sdd-dhqghn-1-5000-1a0-vnumedia-july2025.pdf) | Bản vẽ 2019 | Lớp tham chiếu quy hoạch lịch sử | Tách riêng `planned_2019`, không đưa vào đồ thị hiện trạng |

---

## 2. Bảng đối chiếu 12 POI chuẩn & Cổng/Bãi đỗ xe (VNU 2026 vs OSM)

| STT | Tên địa điểm (VNU 2026) | OSM Element ID | Tọa độ tâm OSM | Tên & Tag chính trên OSM | Trạng thái đối chiếu | Ghi chú sai khác |
|---:|---|---|---|---|---|---|
| 01 | Trung tâm Giáo dục Quốc phòng và An ninh | `node/13430306194` (+ khu D1–D5) | `21.0000, 105.5189` | `amenity=school` — *Trung tâm Giáo dục Quốc phòng và An ninh* | `vnu_current_map` | Khớp; xung quanh có tòa `D1–D5` (`building=dormitory/retail`) |
| 02 | Khu ký túc xá ĐHQGHN | `way/1582893945` (+ B1, B2, B4, C1, C4) | `21.0041, 105.5153` | `landuse=residential` — *Khu ký túc xá B - C* | `vnu_current_map` | Khớp; có thêm trạm buýt `node/11534004845` gần KTX |
| 03 | Trung tâm Thư viện và Tri thức số (tạm) | — | — | Chưa có trên OSM | `missing_in_osm` | Cần gắn POI từ bản đồ VNU |
| 04 | Nhà khách ĐHQGHN | `way/1078183544` | `20.9962, 105.5143` | `building=yes` — *Nhà khách Đại học Quốc gia Hà Nội* | `vnu_current_map` | Khớp |
| 05 | Khu VNC-02 | — | — | Chưa có trên OSM | `missing_in_osm` | Cần đối chiếu vị trí từ bản đồ VNU |
| 06 | Công viên Tri thức số | — | — | Chưa có trên OSM | `missing_in_osm` | Chưa có polygon/POI trên OSM |
| 07 | Nhà điều hành (tạm) | — | — | Chưa có công trình; gần `node/11534004852` (bus stop BQLDA) | `missing_in_osm` | Chỉ có tên trạm buýt lân cận |
| 08 | Khu giảng đường HT1, 2, 3, 4 | `relation/14349726` (HT1), `relation/14349727` (HT2), `way/1582893825` (HT2A) | `20.9983–20.9996, 105.5074–105.5079` | `building=university` — *HT1, HT2, HT2A* | `vnu_current_map` (thiếu 1 phần) | Có HT1, HT2, HT2A và 2 bus stop HT1/HT2; **thiếu HT3, HT3A, HT4** trên OSM |
| 09 | Trung tâm Thư viện và Tri thức số | — | — | Chưa có trên OSM | `missing_in_osm` | Chưa được vẽ/gắn tên trên OSM |
| 10 | Nhà điều hành ĐHQGHN | `way/1212165117` | `21.0045, 105.4994` | `landuse=construction` — *Nhà điều hành trung tâm ĐHQGHN* | `under_construction` (trên OSM) | OSM đang gắn `construction`; cần đối chiếu trạng thái sử dụng 2026 |
| 11 | Trường Đại học Công nghệ | `way/1582893822` | `20.9965, 105.4977` | `amenity=university` — *Trường Đại học Công nghệ* | `vnu_current_map` | Khớp |
| 12 | Khu QG-04 | — | — | Chưa có trên OSM | `missing_in_osm` | Chưa thấy đối tượng QG-04 |
| — | Cổng số 3, 4, 5 & Trạm an ninh | `node/13430306192`, `13430306193`, `14302097252`, `14305533006` | `20.9953–21.0006, 105.4990–105.5193` | `barrier=gate` (3 node `access=private`, 1 node `access=permissive`, không có `name`) | `unknown` (thiếu tên cổng) | OSM có 4 gate nhưng không ghi tên Cổng 3/4/5; 3 gate đang gắn `access=private` |
| — | Bãi đỗ xe (QPAN, Nhà ĐH tạm, Zone 3, Zone 4) | `way/1433296685`, `way/1433296686` | `20.9987–20.9994, 105.5084–105.5087` | `amenity=parking` (không tên, cạnh HT1–HT2) | `osm_only` (thiếu tên) | Thiếu bãi đỗ xe QPAN, Nhà ĐH tạm, Zone 3, Zone 4 trên OSM |

---

## 3. Các đối tượng phát sinh & đường thi công/quy hoạch ghi nhận trên OSM (13/12/2026)

1. **Khu công trình mới trên OSM (`landuse=construction`):**
   - `way/1582893778` — *Zone 3 - Trường Đại học Khoa học tự nhiên* (`20.9988, 105.5058`)
   - `way/1460215269` — *Bệnh Viện Đại Học Y Dược - Đại Học Y Dược* (`21.0175, 105.5001`)
2. **Các đoạn đường đang thi công (`highway=construction`) — loại khỏi đồ thị định tuyến hiện trạng:**
   - `way/1109241087` (*Tuyến Số 09*), `way/1188624810`, `way/1188624818` (*Tuyến số 04*), `way/1364735070`, `way/1565093178` (*Tuyến số 1*), `way/1213862157`, `way/1213862158` (*Tuyến nối Đại lộ Thăng Long – cao tốc Hòa Lạc – Hòa Bình*).
3. **Các đoạn đường dự kiến (`highway=proposed`) — giữ riêng ở lớp quy hoạch (`planned`), tuyệt đối không đưa vào đồ thị:**
   - `way/1193924626` (*Tuyến số 16*), `way/1193924634`, `way/1193924636` (*Tuyến số 01*), `way/1193924635` (*Tuyến số 04*).

---

## 4. Kết luận cho Phase 1 / Phase 2

- **Mức độ bao phủ POI:** Đã xác định được **6/12 cụm POI chuẩn** trên OSM (`01, 02, 04, 08 [một phần], 10 [đang gắn construction], 11`), còn **6 cụm chưa có POI riêng** (`03, 05, 06, 07, 09, 12`) và các cổng chưa có tên `Cổng 3/4/5`.
- **Tác động đến định tuyến:** Cần giữ nguyên bộ lọc loại `highway=construction` và `highway=proposed`; các `barrier=gate` gắn `access=private` cần Thịnh đối chiếu quy định `access` ở Task 1.3 để không định tuyến nhầm qua cổng đóng.
