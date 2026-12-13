# Đối chiếu bản đồ hiện trạng VNU với OSM và quy hoạch 2019

> **Trạng thái:** Bản nháp có số đo ranh giới; đối chiếu POI/từng đoạn đường còn tiếp tục.
> **Ngày:** 13/12/2026
> **Phạm vi:** Khu đô thị ĐHQGHN tại Hòa Lạc.
> **Nguồn chính:** [bản đồ hiện trạng VNU](https://education.vnu.edu.vn/tin-tuc/tin-tuc-dai-hoc-quoc-gia-ha-noi/ban-do-khu-do-thi-dhqghn-tai-hoa-lac/), KML Google My Maps, OSM `way/923220611`, PDF QH-02A 2019.

## 1. Ranh giới

| Lớp | Nguồn | Diện tích | Vai trò |
|---|---|---:|---|
| `RG 1000 ha` | KML Google My Maps được trang VNU nhúng | 1.000,18 ha | Ranh giới nghiên cứu tạm thời (không phải GIS pháp lý) |
| OSM `way/923220611` | OpenStreetMap, version 19 | 932,76 ha | Ứng viên đối chiếu |
| QH-02A 2019 | PDF bản vẽ 1/5000 | 999,92 ha (số liệu bản vẽ) | Quy hoạch/định hướng |

**Kết luận:** Diện tích geodesic của OSM nhỏ hơn study area VNU **67,42 ha**; đây là chênh lệch diện tích hai polygon, không phải diện tích phần bị thiếu. Overlay UTM 48N cho thấy **72,75 ha chỉ thuộc VNU**, **5,38 ha chỉ thuộc OSM** và **926,70 ha giao nhau**. Geodesic đo trên ellipsoid/cạnh geodesic, còn overlay đo diện tích phẳng của các đỉnh đã chiếu EPSG:32648; phép tính lại cho chênh lệch `geodesic difference` và `primary_only - secondary_only` khoảng **0,0493 ha**, phù hợp với khác biệt phương pháp đo (biến dạng tỷ lệ và cách biểu diễn cạnh), không phải lỗi buộc phải cân bằng. Số liệu gốc không bị chỉnh; chi tiết phép tính ở [evidence](../evidence/boundary-sources.md). Chênh lệch hình học tập trung chủ yếu ở dải phía bắc theo hình học chồng lớp, nhưng chưa tính riêng diện tích dải này. Khoảng cách lớn nhất từ đỉnh VNU tới polygon OSM là **249,3 m**.

Chi tiết phương pháp và số đo: [Nguồn và xác minh ranh giới](../evidence/boundary-sources.md).

## 2. POI trên bản đồ hiện trạng

12 điểm trong lớp “Công trình & Khu chức năng” (toạ độ KML, EPSG:4326):

| Tên | Kinh độ | Vĩ độ | Ghi chú |
|---|---:|---:|---|
| HT2, HT2A | 105,5081024 | 20,9994513 | Đại học Giáo dục |
| HT1 | 105,5076464 | 20,9982940 | ĐH Quốc tế; Khoa học liên ngành và nghệ thuật |
| HT3, HT3A | 105,5057864 | 20,9992883 | ĐH Khoa học tự nhiên; ĐH Y Dược |
| HT4 | 105,5058722 | 20,9984350 | ĐH Luật |
| Nhà điều hành ĐHQGHN | 105,4998073 | 21,0049282 | Ban Giám đốc và các phòng ban |
| Trạm an ninh | 105,5167928 | 20,9983191 | |
| Cổng số 3 | 105,5218912 | 20,9985530 | |
| Cổng số 4 | 105,5178639 | 20,9909543 | |
| Cổng số 5 | 105,4985337 | 20,9930441 | |
| Trung tâm quản lý đô thị đại học | 105,5139485 | 20,9962222 | |
| Trạm Y tế | 105,5142879 | 20,9961459 | |
| VNC2 | 105,5133315 | 20,9938423 | Khu nghiên cứu, hợp tác ứng dụng |

Các điểm này là **lớp tham chiếu hiện trạng VNU**, chưa phải kết quả matching với OSM. Cần kiểm tra:
- tên và vị trí tương ứng trong OSM;
- lối vào thực tế của từng công trình;
- trạng thái hoạt động tại ngày khảo sát.

## 3. Các loại khác biệt đã xác định

| Loại | Bằng chứng | Xử lý |
|---|---|---|
| Khác biệt hình học | Chênh diện tích geodesic 67,42 ha; overlay có 72,75 ha chỉ thuộc VNU và 5,38 ha chỉ thuộc OSM | Giữ `osm_campus_candidate`; không dùng làm boundary duy nhất |
| Khác nguồn/phiên bản | `RG 1000 ha` là lớp Google My Maps; OSM là dữ liệu cộng đồng | Ghi provenance riêng, không ghi đè |
| Quy hoạch khác hiện trạng | QH-02A 2019 có nhiều lô đất/công trình dự kiến | Chỉ dùng lớp `planned_2019`; không thêm vào graph hiện trạng |
| Lớp quy hoạch khác năm | KML có “Quy hoạch sử dụng đất (Theo QĐ 878)” | Tách khỏi QH-02A 2019; chưa dùng làm ranh giới |
| POI chưa matching | 12 POI VNU chưa so khớp từng điểm với OSM | Giữ trạng thái `shown_on_current_map`; matching ở bước sau |

## 4. Quyết định tạm thời

1. Dùng `RG 1000 ha` làm **ranh giới nghiên cứu chính** cho việc cắt dữ liệu và viewport.
2. Giữ OSM `way/923220611` làm **lớp đối chiếu**, không thay thế ranh giới chính.
3. Không dùng PDF QH-02A 2019 làm ranh giới hiện trạng hoặc bằng chứng đường/cổng đang mở.
4. Khu tái định cư 113,7 ha vẫn tách riêng; chỉ xem xét khi mô hình hóa kết nối bên ngoài.
5. Buffer chưa chốt; phải xác định từ cổng/lối ra vào và đường công cộng kết nối.

## 5. Việc tiếp theo

- Matching 12 POI VNU với OSM (tên, khoảng cách, loại đối tượng).
- Kiểm tra các cổng 3/4/5 trong OSM: `barrier=gate`, `access`, `entrance`.
- Đối chiếu từng đoạn ranh giới bắc–nam với PDF QH-02A sau khi georeference có kiểm soát.
- Chỉnh sửa/ghi chú các tài liệu còn nói OSM là boundary đầy đủ.
