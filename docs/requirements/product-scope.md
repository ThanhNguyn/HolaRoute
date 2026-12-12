# Phạm vi sản phẩm

> **Phase:** 0 — Khởi tạo và chốt yêu cầu (task 0.2)
> **Trạng thái:** Nháp đã chốt theo các quyết định D-01…D-09; chờ nhóm duyệt
> **Ngày lập:** 12/12/2026
> **Nguồn:** [README](../../README.md), [đặc tả định tuyến](../dinh-tuyen-da-phuong-tien.md), [kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)

## 1. Mô tả sản phẩm

HolaRoute là **ứng dụng web bản đồ tìm đường** cho khu đô thị ĐHQGHN tại Hòa Lạc. Người dùng chọn điểm đi, điểm đến, phương tiện và tiêu chí tối ưu; hệ thống trả về tuyến trên bản đồ kèm chiều dài, thời gian ước tính, cảnh báo trạng thái dữ liệu và thông tin nguồn.

Sản phẩm không phải ứng dụng chỉ đường thương mại và không đưa ra chỉ dẫn giao thông thời gian thực.

## 2. Người dùng và nhu cầu

| Nhóm người dùng | Nhu cầu chính | Điều cần thấy |
|---|---|---|
| Sinh viên, cán bộ trong campus | Đi bộ giữa giảng đường, ký túc xá, thư viện, nhà điều hành | Tuyến đi bộ liên tục, chiều dài, thời gian ước tính, lối vào công trình |
| Người đi xe máy trong/đến campus | Tìm tuyến xe máy hợp lệ qua cổng, tránh đoạn cấm/đang thi công | Tuyến theo đúng chiều, cảnh báo cổng/đoạn chưa xác minh |
| Khách tham quan, phụ huynh | Tìm đường tới một điểm đến cụ thể | Tìm kiếm địa điểm, tuyến rõ ràng, ghi chú dữ liệu |
| Nhóm phát triển và giảng viên | Kiểm chứng thuật toán, dữ liệu và giới hạn | Trạng thái dữ liệu, thống kê tìm kiếm, báo cáo và demo |

## 3. Phạm vi địa lý

- **Vùng nghiên cứu chính:** toàn khu đô thị ĐHQGHN tại Hòa Lạc (D-01), không chỉ cụm giảng đường.
- **Ranh giới hình học:** chưa chốt. OSM `way/923220611` chỉ là ứng viên; phải xác minh polygon, CRS, diện tích và nguồn ở Phase 1.
- **Buffer kết nối:** chưa chốt độ rộng; xác định theo cổng/lối ra vào và kết nối công cộng thực tế.
- **Khu tái định cư 113,7 ha:** không tự động gộp vào mạng nội khu (D-02).
- **Ngoài phạm vi:** toàn Hà Nội/TP.HCM và DIMACS chỉ dùng cho benchmark thuật toán, không phải vùng demo sản phẩm.

## 4. Phạm vi chức năng phiên bản đầu

### 4.1. Trong phạm vi

| Nhóm | Nội dung | Yêu cầu liên quan |
|---|---|---|
| Tìm kiếm điểm | Chọn trên bản đồ hoặc tìm theo tên/địa chỉ trong vùng dữ liệu | REQ-F-002 |
| Phương tiện | Đi bộ và xe máy, mỗi mode có đồ thị con và quy tắc access riêng | REQ-F-003, REQ-DATA-003 |
| Tiêu chí | Ngắn nhất và nhanh nhất, độc lập với mode | REQ-F-008 |
| Kết quả | Tuyến, chiều dài, thời gian ước tính, cảnh báo dữ liệu, nguồn/phiên bản | REQ-PROD-003 |
| Trạng thái dữ liệu | Hiển thị đã xác minh / chỉ trên bản đồ tham chiếu / đang thi công / chưa xác minh | REQ-F-009 |
| Tránh khu vực | Người dùng khoanh vùng cần tránh | REQ-F-003 |
| Trực quan thuật toán | Hiển thị vùng đỉnh đã duyệt và thống kê tìm kiếm | REQ-F-004 |
| Thuật toán lõi | Dijkstra và A* tự cài, có chứng minh và test đối chiếu | REQ-ALG-001, REQ-ALG-002 |

### 4.2. Ngoài phạm vi phiên bản đầu

| Nội dung | Lý do | Điều kiện mở |
|---|---|---|
| Ô tô | Chưa xác minh đường/cổng/hạn chế và bãi đỗ | Phase 10, sau khi access được kiểm chứng |
| Xe đạp | Chưa xác minh quyền đi và chiều đường | Phase 10 |
| Xe buýt/GTFS | Chưa có feed hiện hành đủ tin cậy | Phase 10, sau khi validate GTFS |
| Giao thông thời gian thực | Không có nguồn dữ liệu trực tiếp | Không thuộc đề tài |
| Dự báo ùn tắc | Không có dữ liệu lịch sử/đủ mẫu | Ngoài phạm vi học phần |
| Chỉ đường an toàn nhất | Không có mô hình an toàn | Không tuyên bố |
| Ứng dụng mobile native | Đề bài yêu cầu ứng dụng web | Phase 10 nếu cần |
| Chỉnh sửa OSM trực tiếp | Rủi ro phá dữ liệu nguồn | Không làm; mọi chỉnh sửa là overlay |

## 5. Phương tiện và tiêu chí

Hai chiều lựa chọn **độc lập** (D-06):

```text
mode      ∈ {foot, motorcycle}          # bản đầu
objective ∈ {shortest, fastest}         # luôn chọn được với mỗi mode
```

- `fastest` là **thời gian ước tính theo mô hình tốc độ**, không phải giao thông trực tiếp.
- Tốc độ mặc định phải cấu hình tập trung, có nguồn hoặc giả định công bố.
- Nếu một mode/khu vực chưa đủ dữ liệu, UI hiển thị "Chưa hỗ trợ ở khu vực này"; không giả lập kết quả.

## 6. Hợp đồng kết quả tối thiểu

Mỗi kết quả định tuyến phải cho phép kiểm chứng:

| Trường | Ý nghĩa |
|---|---|
| `status` | `ok`, `no_path`, `out_of_coverage`, `unsupported_mode`, `invalid_input` |
| `mode`, `objective` | Lựa chọn thực tế đã dùng |
| `distance_m`, `duration_s` | Chiều dài; thời gian ước tính, kèm `estimated` |
| `route` | Chuỗi cạnh/đỉnh có hình học, đủ để vẽ và audit |
| `search_stats` | Số đỉnh duyệt, số cạnh relax, thời gian (tách preprocessing/query) |
| `dataset_version`, `profile_version`, `algorithm` | Phiên bản dữ liệu/hồ sơ/thuật toán |
| `warnings` | Đoạn unknown, đang thi công, ngoài vùng, dữ liệu cũ |
| `provenance` | Nguồn, ngày snapshot, license/attribution |

## 7. Tình huống ngoài luồng bắt buộc xử lý

1. Điểm nằm ngoài vùng dữ liệu.
2. Điểm không snap được vào graph.
3. Không có đường đi trong profile đã chọn.
4. Mode bị tắt hoặc khu vực chưa hỗ trợ mode đó.
5. Cổng/đoạn đường bị đóng hoặc access `unknown`.
6. Dịch vụ API hoặc tile bản đồ lỗi.
7. Dữ liệu cũ hơn ngày công bố/ngưỡng cảnh báo.
8. Người dùng khoanh vùng tránh làm mất toàn bộ tuyến.

## 8. Ràng buộc và giả định được phép

- Đề bài gợi ý Python/C++, OSMnx, FastAPI, React + Leaflet; stack cuối cùng chưa khóa.
- Dữ liệu OSM là nguồn hình học chính; VNU là tham chiếu hiện trạng; quy hoạch 2019 là lớp định hướng.
- Bản đầu ưu tiên đi bộ và xe máy; chưa có kết luận dữ liệu đủ cho cả hai.
- Nhóm 3–4 sinh viên; thời gian học phần có hạn.
- Không có dữ liệu traffic realtime, GTFS hiện hành hay bản đồ GIS chính thức đã xác minh.

## 9. Tiêu chí phát hành bản đầu (chưa khóa ngưỡng)

Bản đầu chỉ được coi là phát hành khi:

- [ ] Boundary và snapshot có nguồn/ngày/checksum.
- [ ] Access evaluator fail-closed; route audit không có cạnh bị cấm rõ ràng.
- [ ] Dijkstra và A* khớp nhau trên cùng truy vấn.
- [ ] UI xử lý đủ 8 tình huống ngoài luồng ở mục 7.
- [ ] Kết quả trả đủ trường ở mục 6.
- [ ] Báo cáo/benchmark đạt các mục tương ứng trong [acceptance-matrix.md](acceptance-matrix.md).

## 10. Điều không được tuyên bố

- Không gọi thời gian ước tính là thời gian thực.
- Không gọi dữ liệu OSM/VNU/quy hoạch là "đã xác minh thực địa" nếu chưa có khảo sát.
- Không trình bày kế hoạch, đặc tả hoặc giao diện mẫu như tính năng đã hoạt động.
- Không mở mode mới chỉ vì bản đồ có vẽ đường.
