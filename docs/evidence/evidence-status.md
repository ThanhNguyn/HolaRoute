# Sổ trạng thái bằng chứng

> **Phase:** 0 — Khởi tạo và chốt yêu cầu (task 0.3)
> **Trạng thái:** Sổ nháp; mọi mục chưa có bằng chứng đều được giữ ở mức thấp nhất
> **Ngày lập:** 12/12/2026

Mục đích: không biến giả định thành sự thật. Mỗi kết luận phải chỉ ra **nguồn, ngày, phương pháp, mức bằng chứng** và **phần còn thiếu**.

## 1. Mức bằng chứng

| Mức | Tên | Mô tả | Ví dụ |
|---:|---|---|---|
| E0 | Chưa có | Không có nguồn, chỉ là giả định/ghi nhớ | "Chắc là cổng 3 mở 24/7" |
| E1 | Nguồn sơ cấp | Văn bản/bản vẽ/trang chính thức của chủ thể | Thông báo VNU, PDF quy hoạch, element OSM |
| E2 | Nguồn thứ cấp | Tài liệu nội bộ tóm tắt/khảo sát lại nguồn sơ cấp | README, khảo sát Hòa Lạc |
| E3 | Kiểm tra độc lập | Hai nguồn độc lập khớp nhau, hoặc phân tích hình học có log | Đối chiếu OSM ↔ ảnh VNU có tọa độ |
| E4 | Thực địa | Ảnh/khảo sát có ngày, người, vị trí | Ảnh cổng kèm GPS/ngày |

Quy ước: **E1 không đủ để kết luận hiện trạng đang mở**; E4 mới là mức cao nhất cho access/cổng. Bản đồ VNU là E1 cho "VNU giới thiệu", không phải E4 cho "đang hoạt động".

### 1.1. Từ vựng trạng thái chuẩn

Từ 12/12/2026, bảy trạng thái sau là chuẩn dùng chung trong repo:

`field_verified`, `independently_verified`, `vnu_current_map`, `osm_only`, `under_construction`, `planned_2019`, `unknown`.

Ánh xạ từ tên cũ (đã ngừng dùng trong văn bản mới):

| Tên cũ | Thay bằng | Ghi chú |
|---|---|---|
| `existing_verified` | `field_verified` hoặc `independently_verified` | Phải ghi rõ là thực địa hay nguồn độc lập |
| `shown_on_current_map` | `vnu_current_map` | Không phải field verification |
| `planned` | `planned_2019` | Giữ năm bản vẽ để tránh nhầm |

## 2. Sổ kết luận hiện có

| Mã | Kết luận | Nguồn | Ngày | Mức | Trạng thái dự án | Phần còn thiếu / bước tiếp theo | Phase |
|---|---|---|---|---|---|---|---|
| EV-01 | Tồn tại đối tượng OSM `way/923220611` gắn với khuôn viên VNU Hòa Lạc, thẻ `amenity=university`, tâm tham khảo ~21.0057°N, 105.5035°E | Trang OSM/Mapcarta (theo khảo sát) | 11/12/2026 | E1 (chỉ danh tính đối tượng) | `osm_only` | Chưa tải geometry; chưa kiểm polygon khép kín/CRS/diện tích; chưa xác nhận bao phủ toàn khu | 1 |
| EV-02 | OSM `way/923220611` **có thể** dùng làm boundary ứng viên | Suy luận từ EV-01 | 11/12/2026 | E0/E2 | `unknown` | Không được dùng làm boundary chính thức trước khi kiểm hình học và đối chiếu VNU | 1 |
| EV-03 | VNU công bố bản đồ đô thị Hòa Lạc (ảnh JPG + Google My Maps) trên cổng thông tin | Trang VNU + bài ĐH Giáo dục | 13/08/2026 (đăng) | E1 (sự tồn tại) | `vnu_current_map` | Chưa lưu bản sao/ngày tải; chưa số hóa POI; chưa xác minh tọa độ | 1 |
| EV-04 | Bản đồ VNU hiển thị 12 điểm đến và tuyến xe buýt nội khu/71 | Ảnh bản đồ VNU (theo khảo sát) | 11/12/2026 | E1/E2 | `vnu_current_map` | Danh sách tên có thể đọc; tọa độ/kết nối/quyền tiếp cận **không** suy ra từ ảnh | 1 |
| EV-05 | Tồn tại bản vẽ quy hoạch tổng mặt bằng 1:5000, khung tên ghi 2019, diện tích 999,92 ha | PDF VNU (theo khảo sát) | Bản vẽ 2019; đăng 08/07/2025 | E1 (sự tồn tại + số liệu trên bản vẽ) | `planned_2019` | Chưa lưu PDF/checksum; chưa georeference; 999,92 ha **không** phải diện tích hiện trạng đo được | 1 |
| EV-06 | Khu đất ĐHQGHN khoảng 1.000 ha; tổng dự án 1.113,7 ha gồm 113,7 ha tái định cư | Tài liệu tổng quan dự án (theo khảo sát) | Chưa ghi | E2 | `vnu_current_map` (văn bản) | Cần bản gốc/ngày; không dùng để suy polygon | 1 |
| EV-07 | Bản đồ VNU/My Maps có cổng 3, 4, 5; bãi đỗ QPAN, Nhà điều hành tạm, Zone 3, Zone 4 | Ảnh/chú giải bản đồ (theo khảo sát) | 11/12/2026 | E2 | `vnu_current_map` | Chưa có tọa độ, giờ mở, quy định xe; cần xác minh thực địa | 1 |
| EV-08 | Có thông tin thử nghiệm xe buýt điện nội khu 01–05/06/2026 | Bài VNU | 01/06/2026 | E1 (sự kiện lịch sử) | `unknown` cho hiện tại | Không suy ra lịch hiện hành; cần xác nhận vận hành tháng 12/2026 | 1 |
| EV-09 | Chưa tìm thấy GTFS chính thức, mới, bao phủ xe buýt nội khu VNU | Khảo sát nguồn | 12/12/2026 | E2 (kết luận phủ định có giới hạn) | `unknown` | Ứng viên Hà Nội cũ/không rõ license; phải tải và validate trước khi kết luận cuối | 1 |
| EV-10 | DIMACS FLA có 1.070.376 nodes; trang liệt kê 2.712.798 arcs; KONECT ghi 2.687.902 edges | Trang DIMACS/KONECT (theo hồ sơ) | 12/12/2026 | E1/E2 | `needs_verification` | Chưa tải binary/checksum; không đồng nhất hai con số arc/edge | 4/8 |
| EV-11 | OSM Hòa Lạc **chưa** có thống kê số đoạn đường, tổng chiều dài, số giao lộ, số POI | Không có dữ liệu | — | E0 | `unknown` | Chạy snapshot + kiểm kê ở Phase 1; không đưa con số ước lượng | 1 |
| EV-12 | Chưa xác minh quyền đi bộ/xe máy/ô tô của từng đoạn trong campus | Không có dữ liệu | — | E0 | `unknown` | Access evaluator + đối chiếu VNU/thực địa ở Phase 1/3 | 1/3 |
| EV-13 | Chưa có kết quả đo hiệu năng, số truy vấn hay độ chính xác thuật toán | Không có mã/benchmark | — | E0 | `not_measured` | Phase 4/8; không trích số liệu từ đề bài như kết quả đạt | 4/8 |
| EV-14 | Chưa xác minh quyền tái sử dụng ảnh/bản đồ VNU và PDF quy hoạch | Chưa có văn bản | — | E0 | `license_unknown` | Hỏi nhóm/giảng viên hoặc chỉ dùng nội bộ, không phát hành lại | 1/9 |

## 3. Điều phải nói là "chưa biết"

Các mục sau **không được** điền số liệu hoặc kết luận cho tới khi có bằng chứng:

- Số đoạn đường, tổng chiều dài, số giao lộ, số thành phần liên thông trong campus.
- Tỷ lệ bao phủ OSM so với hiện trạng.
- Số tòa nhà/POI, vị trí và tình trạng lối vào.
- Trạng thái mở/đóng của từng cổng tại thời điểm sử dụng.
- Quyền đi bộ/xe máy/ô tô/xe đạp trên từng đoạn.
- Lịch chạy, số tuyến, điểm dừng hiện hành của xe buýt nội khu.
- Diện tích chính xác của polygon OSM và sai số so với bản vẽ 2019.
- Thời gian preprocessing/query thực tế và mức tăng tốc của CH/ALT.

## 4. Danh mục bằng chứng đang có trong repo

| Loại | Có trong repo? | Ghi chú |
|---|---|---|
| Văn bản yêu cầu/kế hoạch | Có | README, `docs/ke-hoach/`, các đặc tả |
| Ảnh chụp giao diện/dữ liệu | Không | Chưa có sản phẩm |
| Snapshot OSM/PBF | Không | Chưa tải |
| Manifest + checksum | Không | Sẽ tạo ở Phase 1/2 |
| GeoJSON boundary | Không | Phase 1 |
| Bản sao bản đồ VNU/PDF quy hoạch | Không | Chỉ có URL |
| Log benchmark | Không | Phase 4/8 |
| Báo cáo kiểm tra hình học/topology | Không | Phase 1 |

## 5. Quy tắc cập nhật

1. Không nâng mức bằng chứng mà không thêm nguồn/ngày/phương pháp vào dòng tương ứng.
2. Khi một kết luận bị bác bỏ, giữ dòng cũ với trạng thái `rejected` và ghi lý do; không xóa lịch sử.
3. `unknown` không được đổi thành `allowed` chỉ vì thiếu tag hoặc vì route "trông hợp lý".
4. `planned_2019` không được đổi thành hiện trạng nếu chỉ có bản vẽ 2019.
5. Mỗi lần đóng phase, rà lại sổ này và liệt kê các mục còn E0/E1.
