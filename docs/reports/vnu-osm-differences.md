# Đối chiếu bản đồ hiện trạng VNU (2026) và OpenStreetMap — ĐHQGHN Hòa Lạc

> **Task:** Phase 1 — 1.4  
> **Người phụ trách:** Nguyễn Tuấn Thành (25112107)  
> **Trạng thái:** Đang thực hiện (chờ dữ liệu OSM Hòa Lạc snapshot để điền kết quả đối chiếu)  
> **Nguyên tắc dữ liệu:** Ưu tiên thông tin hiện trạng mới nhất năm 2026 từ cổng thông tin ĐHQGHN và bản đồ tương tác; bản vẽ quy hoạch 2019 chỉ là lớp tham chiếu lịch sử/định hướng, không đưa vào đồ thị hiện trạng nếu chưa có bằng chứng đã xây dựng năm 2026.

---

## 1. Nguồn hiện trạng 2026 đã ghi nhận

| Nguồn | Thời điểm công bố / truy cập | Vai trò | Trạng thái |
|---|---|---|---|
| [Bản đồ đô thị ĐHQGHN tại Hòa Lạc (cổng VNU)](https://vnu.edu.vn/co-so-hoa-lac/hoc-tap-tai-co-so-hoa-lac/ban-do-do-thi-dhqghn-tai-hoa-lac) | Đăng lại 13/08/2026 (`hoa-lac-map-2.jpg`) | Danh sách 12 cụm công trình/POI và tuyến nội khu | Đã có URL, chờ đối chiếu OSM |
| [Green & Smart Campus Map (Google My Maps)](https://www.google.com/maps/d/viewer?mid=1D9Eaubo9sK9_KCTOqSD4n2_5AbZkoV4) | Tham chiếu 2026 | Lớp điểm đón xe buýt, cổng 3/4/5, bãi đỗ xe, trạm an ninh | Chờ kiểm tra tọa độ / xuất KML |
| [Tin vận hành hạ tầng & xe buýt điện VNU](https://vnu.edu.vn/dhqghn-van-hanh-thu-nghiem-tuyen-xe-buyt-dien-noi-khu-tai-hoa-lac-tu-ngay-01-6-2026-post40032.html) | 01/06/2026 | Xác nhận các khu vực đang vận hành phục vụ sinh viên | Nguồn bổ sung |
| [Bản đồ quy hoạch 1:5000 (bản vẽ 2019, đăng 07/2025)](https://cdnportal.vnu.edu.vn/data/0/documents/2025/07/08/upload_2/qh02a-qh-tmb-sdd-dhqghn-1-5000-1a0-vnumedia-july2025.pdf) | Bản vẽ 2019 | Chỉ dùng nhận diện hạng mục quy hoạch chưa rõ hiện trạng | Tách lớp `planned_2019` |

---

## 2. Bảng đối chiếu 12 POI chuẩn & Cổng/Bãi đỗ xe (VNU 2026 vs OSM)

> Điền kết quả sau khi có snapshot OSM Hòa Lạc (ID OSM, tọa độ, sai lệch vị trí, phân loại: `vnu_current_map`, `osm_only`, `independently_verified`, `planned_2019`, `unknown`).

| STT | Tên địa điểm (VNU 2026) | OSM Element ID | Tên trên OSM | Trạng thái | Ghi chú sai khác (thiếu/lệch/lối vào) |
|---:|---|---|---|---|---|
| 01 | Trung tâm Giáo dục Quốc phòng và An ninh | — | — | `unknown` | Chờ snapshot OSM |
| 02 | Khu ký túc xá ĐHQGHN | — | — | `unknown` | Chờ snapshot OSM |
| 03 | Trung tâm Thư viện và Tri thức số (tạm) | — | — | `unknown` | Chờ snapshot OSM |
| 04 | Nhà khách ĐHQGHN | — | — | `unknown` | Chờ snapshot OSM |
| 05 | Khu VNC-02 | — | — | `unknown` | Chờ snapshot OSM |
| 06 | Công viên Tri thức số | — | — | `unknown` | Chờ snapshot OSM |
| 07 | Nhà điều hành (tạm) | — | — | `unknown` | Chờ snapshot OSM |
| 08 | Khu giảng đường HT1, 2, 3, 4 | — | — | `unknown` | Chờ snapshot OSM |
| 09 | Trung tâm Thư viện và Tri thức số | — | — | `unknown` | Chờ snapshot OSM |
| 10 | Nhà điều hành ĐHQGHN | — | — | `unknown` | Chờ snapshot OSM |
| 11 | Trường Đại học Công nghệ | — | — | `unknown` | Chờ snapshot OSM |
| 12 | Khu QG-04 | — | — | `unknown` | Chờ snapshot OSM |
| — | Cổng số 3, 4, 5 & Trạm an ninh | — | — | `unknown` | Chờ kiểm tra `barrier=gate` / `access` |
| — | Bãi đỗ xe (QPAN, Nhà điều hành tạm, Zone 3, Zone 4) | — | — | `unknown` | Chờ kiểm tra `amenity=parking` |

---

## 3. Đối chiếu mạng đường & hạng mục phát sinh 2026

- **Đoạn có trên VNU 2026 nhưng thiếu trên OSM:** *(chờ điền sau khi overlay)*
- **Đoạn có trên OSM nhưng chưa rõ trạng thái/thi công:** *(chờ điền)*
- **Đoạn chỉ nằm trong quy hoạch 2019 (chưa có bằng chứng 2026):** *(giữ ở lớp `planned_2019`, không đưa vào đồ thị định tuyến)*
