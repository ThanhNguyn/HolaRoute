# Đối chiếu bản đồ hiện trạng VNU (2026) và OpenStreetMap — ĐHQGHN Hòa Lạc

> **Task:** Phase 1 — 1.4  
> **Người phụ trách:** Nguyễn Tuấn Thành (25112107)  
> **Trạng thái:** Đã hoàn thành đối chiếu giữa **Google My Maps KML** (Green & Smart Campus Map) và **OpenStreetMap Overpass API** (cùng ngày `13/12/2026`).  
> **Nguồn truy xuất:**  
> - Overpass API (`https://overpass-api.de/api/interpreter`, tâm `21.0057, 105.5035`, bán kính `1.800 m`): **307 đối tượng OSM**.  
> - Google My Maps KML (`mid=1D9Eaubo9sK9_KCTOqSD4n2_5AbZkoV4`, tải `4.699.267 bytes` ngày `13/12/2026`): 6 lớp hiện trạng/dịch vụ + 1 lớp quy hoạch (`QĐ 878`, tách riêng).

---

## 1. Nguồn & Ranh giới 2026 đã đối chiếu

- **So sánh ranh giới ([boundary-sources.md](../evidence/boundary-sources.md)):** Vòng `RG 1000 ha` từ Google My Maps có diện tích geodesic **1.000,18 ha**, còn OSM `way/923220611` (v19) là **932,76 ha** (nhỏ hơn 67,42 ha; overlay UTM 48N: 926,70 ha giao nhau, 72,75 ha chỉ thuộc VNU, 5,38 ha chỉ thuộc OSM; khoảng cách lớn nhất 249,3 m).

| Nguồn | Thời điểm | Vai trò | Trạng thái |
|---|---|---|---|
| [Bản đồ đô thị ĐHQGHN tại Hòa Lạc (VNU)](https://vnu.edu.vn/co-so-hoa-lac/hoc-tap-tai-co-so-hoa-lac/ban-do-do-thi-dhqghn-tai-hoa-lac) | Đăng lại 13/08/2026 | Danh sách 12 cụm công trình/POI chuẩn | Đã đối chiếu |
| [Green & Smart Campus Map (KML)](https://www.google.com/maps/d/viewer?mid=1D9Eaubo9sK9_KCTOqSD4n2_5AbZkoV4) | Tải KML 13/12/2026 | Tọa độ chuẩn các tòa nhà, cổng 3/4/5, bãi đỗ xe, trạm buýt | Đã trích xuất & đối chiếu |
| [OpenStreetMap (`way/923220611` + Overpass)](https://www.openstreetmap.org/way/923220611) | Truy vấn 13/12/2026 | Hình học véc-tơ, ID, tọa độ và tags hiện hành | Đã trích xuất 307 đối tượng |
| [Bản đồ quy hoạch 1:5000 (2019)](https://cdnportal.vnu.edu.vn/data/0/documents/2025/07/08/upload_2/qh02a-qh-tmb-sdd-dhqghn-1-5000-1a0-vnumedia-july2025.pdf) & lớp `QĐ 878` trong KML | Lớp quy hoạch | Tham chiếu định hướng phát triển | Tách riêng `planned`, không đưa vào đồ thị |

---

## 2. Bảng đối chiếu POI chuẩn, Cổng & Bãi đỗ xe (VNU KML vs OSM)

| Nhóm / Tên đối tượng (VNU 2026) | Tọa độ VNU KML | OSM Element ID | Tọa độ OSM | Trạng thái đối chiếu | Ghi chú sai khác |
|---|---|---|---|---|---|
| **01. TT Giáo dục QPAN** | Khu QPAN (`20.9992, 105.5189` bãi xe) | `node/13430306194` (+ D1–D5) | `21.0000, 105.5189` | `vnu_current_map` | Khớp vị trí; OSM có thêm dãy D1–D5 |
| **02. Khu KTX ĐHQGHN** | Điểm buýt KTX (`21.0033, 105.5151`) | `way/1582893945` (+ B1/B2/B4/C1/C4) | `21.0041, 105.5153` | `vnu_current_map` | Khớp vị trí |
| **04. Nhà khách ĐHQGHN** | `Tiện ích Nhà Khách` (`20.9960, 105.5143`) | `way/1078183544` | `20.9962, 105.5143` | `vnu_current_map` | Khớp (~20 m) |
| **05. VNC-02** | `VNC2` (`20.9938, 105.5133`) | — | — | `missing_in_osm` | Có trên KML, chưa có trên OSM |
| **07. Nhà điều hành (tạm) / TT QLĐT** | `TT QLĐT ĐH` (`20.9962, 105.5139`), `Trạm Y tế` (`20.9961, 105.5143`) | Gần `node/11534004852` (bus stop BQLDA) | `20.9957, 105.5137` | `missing_in_osm` | OSM mới có tên trạm buýt lân cận |
| **08a. HT1** | `HT1` (`20.9983, 105.5076`) | `relation/14349726` | `20.9983, 105.5076` | `vnu_current_map` | Khớp chính xác (< 5 m) |
| **08b. HT2, HT2A** | `HT2, HT2A` (`20.9995, 105.5081`) | `relation/14349727`, `way/1582893825` | `20.9994–20.9996, 105.5074–105.5079` | `vnu_current_map` | Khớp |
| **08c. HT3, HT3A** | `HT3, HT3A` (`20.9993, 105.5058`) | `way/1582893778` (*Zone 3 - ĐH KHTN*) | `20.9988, 105.5058` | `tag_mismatch` | OSM đang gắn `landuse=construction` cho Zone 3 |
| **08d. HT4** | `HT4` (`20.9984, 105.5059`) | — | — | `missing_in_osm` | Có trên KML, chưa có trên OSM |
| **10. Nhà điều hành ĐHQGHN** | `Nhà điều hành ĐHQGHN` (`21.0049, 105.4998`) | `way/1212165117` | `21.0045, 105.4994` | `under_construction` (OSM) | OSM gắn `landuse=construction`, lệch ~55 m |
| **11. Trường ĐH Công nghệ** | `Trường ĐH Công nghệ` (`20.9969, 105.4983`) | `way/1582893822` | `20.9965, 105.4977` | `vnu_current_map` | Khớp (~75 m) |
| **12. Khu QG-04 (VJU, UEB)** | `Trường ĐH Việt Nhật` (`21.0020, 105.4902`), `ĐH Kinh tế` (`21.0017, 105.4908`) | `way/1433296670` (*Hội trường*) + bus stop ĐHQGHN | `21.0016, 105.4906` | `missing_in_osm` (thiếu tên trường) | OSM mới có tòa *Hội trường* và 2 trạm buýt |
| **03, 06, 09 (Thư viện, CV Tri thức số)** | Có trong danh mục 12 POI VNU | — | — | `missing_in_osm` | Chưa có điểm riêng trên cả KML lẫn OSM |
| **Cổng số 3** | `Cổng số 3` (`20.9986, 105.5219`) | — | — | `missing_in_osm` | Có trên KML, chưa có `barrier=gate` tại đây |
| **Cổng số 4** | `Cổng số 4` (`20.9910, 105.5179`) | — | — | `missing_in_osm` | Có trên KML, chưa có `barrier=gate` tại đây |
| **Cổng số 5** | `Cổng số 5` (`20.9930, 105.4985`) | Gần `node/14302097252` (`20.9953, 105.4990`, `private`) | Lệch ~250 m | `unknown` | Cần Thịnh kiểm tra `access` cổng này |
| **Trạm an ninh** | `Trạm an ninh` (`20.9983, 105.5168`) | — | — | `missing_in_osm` | Chưa có trên OSM |
| **Bãi đỗ xe Zone 4** | `Bãi đỗ xe Zone 4` (`20.9992, 105.5086`) | `way/1433296685`, `way/1433296686` | `20.9987–20.9994, 105.5084–105.5087` | `vnu_current_map` | Khớp vị trí (OSM chưa gắn tên) |
| **Bãi đỗ xe QPAN, Nhà ĐH tạm, Zone 3** | QPAN (`20.9992, 105.5189`), ĐH tạm (`20.9976, 105.5090`), Zone 3 (`20.9995, 105.5052`) | — | — | `missing_in_osm` | Có trên KML, chưa có polygon `parking` trên OSM |

---

## 3. Tuyến buýt & đường thi công/quy hoạch ghi nhận (13/12/2026)

1. **Điểm dừng xe buýt trong KML (lớp *Tuyến Bus nội khu, điểm đón, bãi đỗ xe*):**
   - Ghi nhận **12 điểm dừng** `BUS: 71, nội khu` và `BUS: nội khu` dọc trục QG-04 → ĐH Công nghệ → HT1/HT2 → Nhà khách → KTX B-C (có tọa độ chi tiết trong KML để đối chiếu với trạm buýt trên OSM và kiểm chứng không nhầm với GTFS lịch trình).
2. **Đoạn đường đang thi công (`highway=construction`) trên OSM — loại khỏi đồ thị hiện trạng:**
   - `way/1109241087` (*Tuyến Số 09*), `way/1188624810`, `way/1188624818` (*Tuyến số 04*), `way/1364735070`, `way/1565093178` (*Tuyến số 1*), `way/1213862157`, `way/1213862158` (*Tuyến nối ĐLTL – cao tốc HL–HB*).
3. **Đoạn đường dự kiến (`highway=proposed`) trên OSM & lớp `QĐ 878` (662 đối tượng) trong KML — giữ riêng ở lớp quy hoạch:**
   - `way/1193924626` (*Tuyến số 16*), `way/1193924634`, `way/1193924636` (*Tuyến số 01*), `way/1193924635` (*Tuyến số 04*).
