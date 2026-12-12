# Đặc tả định tuyến đa phương tiện

> **Dự án:** HolaRoute  
> **Khu vực:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Trạng thái:** Đặc tả thiết kế, chưa phải tính năng đã triển khai  
> **Bản đầu theo đề:** Ô tô, xe máy và đi bộ cùng được triển khai. Xe buýt là yêu cầu F7 qua GTFS công khai; xe đạp là phần mở rộng.

## 1. Mục tiêu và nguyên tắc sản phẩm

HolaRoute phải chọn tuyến theo phương tiện thực tế. Hệ thống không được lấy một mạng đường chung rồi chỉ thay biểu tượng phương tiện.

Hai lựa chọn phải độc lập:

- **Phương tiện:** đi bộ, xe máy hoặc ô tô cho road routing; walk–bus là hành trình đa phương thức theo F7. Xe đạp là phần mở rộng.
- **Tiêu chí tối ưu:** ngắn nhất hoặc nhanh nhất.

Ví dụ “xe máy + nhanh nhất” khác “xe máy + ngắn nhất”. Cùng một cặp điểm có thể có hai kết quả khác nhau.

## 2. Phạm vi theo phiên bản

| Phương tiện | Phiên bản đầu | Điều kiện để mở |
|---|---|---|
| Đi bộ | Bắt buộc trong bản đầu | Có dữ liệu lối đi, lối nối, quyền đi bộ và lối vào được xác minh |
| Xe máy | Bắt buộc trong bản đầu | Có dữ liệu quyền lưu thông xe máy, chiều đường, cổng và các đoạn hạn chế |
| Ô tô | Bắt buộc trong bản đầu | Xác minh access, restriction, cổng và điểm đón trả |
| Xe đạp | Chưa bật | Xác minh quyền đi xe đạp, chiều đường và các đoạn không thể đạp xe |
| Xe buýt | Bắt buộc theo F7 | Có GTFS công khai hợp lệ; ưu tiên thành phố Việt Nam, nếu không chọn thành phố có GTFS mở |

Cả ba mode vẫn là phạm vi của cùng một bản đầu. Nếu coverage một khu vực/mode thiếu evidence, API/UI phải cảnh báo/giới hạn rõ và kế hoạch nghiệm thu phải xử lý blocker; không tự ý loại mode khỏi phạm vi hoặc biến unknown thành allowed.

## 3. Mô hình đồ thị

### 3.1. Đồ thị đường nền

Biểu diễn mạng đường nguồn bằng đồ thị có hướng:

`G=(V,E)`

- `V`: giao lộ, điểm nối và điểm tiếp cận.
- `E`: cung có hướng đại diện cho đoạn đường có thể di chuyển.

Mỗi cạnh phải giữ hình học, chiều dài, thẻ OSM gốc, nguồn đối chiếu, trạng thái xác minh và các thông tin hạn chế. Không xóa cạnh khỏi dữ liệu nguồn chỉ vì một hồ sơ phương tiện không dùng được cạnh đó.

### 3.2. Đồ thị theo phương tiện

Với mỗi phương tiện `m`, tạo đồ thị con:

`G_m=(V_m,E_m,w_m)`

- `V_m`: các đỉnh thuộc mạng có thể tiếp cận theo phương tiện đó.
- `E_m`: tập cạnh hợp lệ cho phương tiện đó.
- `w_m`: trọng số cạnh theo tiêu chí tối ưu.

Ba road profiles bắt buộc trong cùng bản đầu là `foot`, `motorcycle` và `motorcar`. Transit là mô hình đa phương thức walk–bus riêng theo F7/GTFS. Chỉ `bicycle` là phần mở rộng.

### 3.3. Bộ lọc quyền tiếp cận

Bộ lọc cần xem xét ít nhất:

- Loại đường: `highway=*`.
- Quyền tiếp cận tổng quát: `access=*`.
- Quyền đi bộ: `foot=*`.
- Quyền phương tiện: `vehicle=*`, `motor_vehicle=*`, `motorcycle=*`, `bicycle=*`.
- Quy định một chiều: `oneway=*` và thẻ một chiều riêng theo phương tiện khi có.
- Rào chắn, cổng, cầu thang, đường đang thi công, bề mặt và độ phù hợp của lối đi khi có dữ liệu.

Quy tắc xử lý:

1. Thẻ dành riêng cho phương tiện phải được xét cùng thẻ tổng quát; không chỉ kiểm tra `highway`.
2. Phải phân biệt chiều đi và chiều ngược lại. Đường một chiều có thể chỉ tạo một cung đối với phương tiện chịu quy định đó.
3. `footway`, `pedestrian`, `steps` và `path` không mặc nhiên cho phép xe máy hoặc ô tô.
4. Đường xe cơ giới không mặc nhiên cho phép người đi bộ.
5. Các giá trị như `no`, `private`, `destination` hoặc quy định có điều kiện cần được xử lý theo ngữ nghĩa riêng. Nếu chưa rõ, đánh dấu cần xác minh thay vì tự cho phép.
6. Dữ liệu thiếu không đồng nghĩa với được phép. Cần có trạng thái `unknown` hoặc `needs_review` và chính sách rõ ràng cho từng hồ sơ.
7. Lưu lý do mỗi cạnh được cho phép, bị loại hoặc cần xác minh cùng thẻ nguồn đã dùng.

### 3.4. Trạng thái dữ liệu

| Trạng thái | Ý nghĩa | Được dùng định tuyến? |
|---|---|---|
| `osm_only` | Chỉ có trong OSM, chưa đối chiếu nguồn hiện trạng khác | Được dùng cho hình học nếu access rõ; không được tuyên bố đã xác minh hiện trạng |
| `vnu_current_map` | Có trên bản đồ hiện trạng VNU nhưng chưa kiểm chứng đầy đủ | Chỉ sau khi kiểm tra hình học và quyền tiếp cận |
| `independently_verified` | Có nguồn hiện trạng độc lập xác nhận | Có, nếu quyền tiếp cận hợp lệ |
| `field_verified` | Đã kiểm tra thực địa | Có, nếu quyền tiếp cận hợp lệ |
| `under_construction` | Đang thi công hoặc bị hạn chế | Không, trừ khi có xác nhận mở lưu thông |
| `planned_2019` | Chỉ xuất hiện trong bản quy hoạch ghi năm 2019 | Không |
| `unknown` | Chưa đủ bằng chứng | Không tự động đưa vào đồ thị chính thức |

Bản đồ VNU là nguồn tham chiếu ưu tiên để nhận diện địa điểm và tuyến được giới thiệu phục vụ học tập/di chuyển. OSM là nguồn hình học véc-tơ để kiểm tra vị trí và kết nối. Bản quy hoạch 2019 chỉ là lớp định hướng, không phải bằng chứng hiện trạng.

## 4. Trọng số và tiêu chí tìm đường

### 4.1. Ngắn nhất

Với cạnh `e` có chiều dài `d(e)`:

`w_(m,distance)(e)=d(e)`

Tổng chiều dài tuyến:

`D(P)=Σ d(e)`

### 4.2. Nhanh nhất

Khi có tốc độ ước tính `v_m(e)`:

`w_(m,time)(e)=d(e)/v_m(e)`

Tổng thời gian ước tính:

`T(P)=Σ w_(m,time)(e)`

Mọi tốc độ mặc định phải có cấu hình tập trung, đơn vị nhất quán và nguồn hoặc giả định được công bố. Nếu chưa có dữ liệu tốc độ đáng tin cậy, giao diện phải ghi rõ thời gian chưa được xác minh, không tạo cảm giác chính xác giả. Không được gọi thời gian ước tính là thời gian giao thông trực tiếp.

### 4.3. Thuật toán bắt buộc T1–T6

Nhóm tự cài Dijkstra (T1), A* (T2), bidirectional Dijkstra, ALT và CH (T3), time-dependent Dijkstra dưới FIFO (T4), Yen k shortest loopless paths (T5) và một trong CSA/RAPTOR cho transit (T6). Dijkstra là oracle cho road shortest paths; time-expanded Dijkstra là oracle transit. NetworkX/OSRM chỉ được dùng đối chứng theo R1.

Dijkstra là phương án đối chiếu chuẩn cho trọng số không âm. A* phải dùng heuristic phù hợp với tiêu chí:

- Tối ưu khoảng cách: khoảng cách đường chim bay là cận dưới của quãng đường thực tế.
- Tối ưu thời gian: có thể dùng khoảng cách đường chim bay chia cho vận tốc tối đa hợp lệ đã xác định cho hồ sơ đó.

Cần chứng minh heuristic chấp nhận được; nếu yêu cầu A* tối ưu với cách đóng đỉnh đang dùng, cần chứng minh tính nhất quán. Không chọn vận tốc tối đa tùy tiện làm heuristic vượt chi phí thực tế.

Dijkstra hai chiều, ALT và Contraction Hierarchies được triển khai sau khi Dijkstra/A* trên từng hồ sơ đã được kiểm chứng.

### 4.4. Time-dependent routing, k alternatives và transit

**F5 — giờ khởi hành:** Mỗi edge có profile tốc độ theo thời điểm; query nhận departure time. Arrival function phải được kiểm tra FIFO trước khi dùng time-dependent Dijkstra. Nếu FIFO không đúng thì phải thể hiện giới hạn và không tuyên bố tính đúng theo T4.

**F6 — tuyến thay thế:** Yen sinh k đường đi không lặp trên directed weighted graph. Lọc near-duplicate là bước sau khi sinh route; tiêu chí overlap phải được định nghĩa, deterministic và hiển thị được lý do loại tuyến.

**F7 — walk–bus:** Sử dụng GTFS công khai đã kiểm định. Transit query trả các legs đi bộ/xe buýt, stop, trip, departure/arrival, waiting và transfer. Chọn CSA hoặc RAPTOR; kết quả phải đối chiếu với Dijkstra trên time-expanded graph theo T6/N4.

## 5. Giao diện người dùng

### 5.1. Bố cục trang bản đồ

- Bản đồ chiếm phần lớn màn hình.
- Bảng điều khiển có hai ô điểm đi và điểm đến.
- Dãy chọn phương tiện nằm ngay dưới hai ô địa điểm.
- Tiếp theo là lựa chọn “Ngắn nhất” và “Nhanh nhất”.
- Kết quả hiển thị chiều dài, thời gian ước tính, phương tiện, trạng thái dữ liệu và hướng dẫn từng đoạn.
- Cả ba road modes là lựa chọn của bản đầu; nếu một vùng/mode có coverage thiếu evidence, hiển thị cảnh báo/giới hạn chính xác và không trả route qua edge unknown.

### 5.2. Nút chọn phương tiện

Bản đầu triển khai đồng thời **Đi bộ, Xe máy và Ô tô**. Walk–bus là chức năng bắt buộc F7, dùng GTFS công khai đã kiểm định. Chỉ xe đạp thuộc phần mở rộng ngoài yêu cầu.

### 5.3. Kết quả định tuyến

Mỗi kết quả nên có:

- Phương tiện và tiêu chí tối ưu.
- Tổng chiều dài.
- Thời gian ước tính nếu có cơ sở.
- Các bước rẽ hoặc điểm trung gian.
- Cảnh báo đoạn chưa xác minh hoặc bị hạn chế.
- Nguồn dữ liệu và thời điểm cập nhật khi người dùng mở chi tiết.

Không tuyên bố “an toàn nhất”, “nhanh nhất theo thời gian thực” hoặc “đường đang mở” nếu không có dữ liệu đủ để chứng minh.

## 6. Luồng xử lý truy vấn

1. Người dùng chọn điểm đi và điểm đến.
2. Người dùng chọn phương tiện.
3. Người dùng chọn ngắn nhất hoặc nhanh nhất.
4. Hệ thống kiểm tra khả năng tiếp cận hai điểm.
5. Bộ lọc lấy đồ thị con tương ứng.
6. Thuật toán chạy trên đồ thị con.
7. Hệ thống kiểm tra lại từng cạnh trong tuyến được trả về.
8. Giao diện hiển thị tuyến, chiều dài, thời gian ước tính và cảnh báo dữ liệu.

## 7. Giao diện lập trình ứng dụng dự kiến

Ví dụ yêu cầu:

```json
{
  "origin": {"lat": 21.0, "lon": 105.5},
  "destination": {"lat": 21.01, "lon": 105.51},
  "mode": "motorcycle",
  "objective": "fastest"
}
```

Ví dụ phản hồi minh họa, chưa phải kết quả tính toán:

```json
{
  "status": "ok",
  "mode": "motorcycle",
  "objective": "fastest",
  "distance_m": null,
  "duration_s": null,
  "estimated": true,
  "route": [],
  "warnings": ["Đây là cấu trúc minh họa, chưa phải kết quả thực tế."]
}
```

## 8. Kiểm thử bắt buộc

- Không có cạnh bị cấm rõ ràng trong tuyến trả về cho phương tiện tương ứng.
- Không đi ngược chiều đường một chiều.
- Không đưa lối đi bộ/cầu thang vào tuyến xe máy nếu không có quyền lưu thông được xác nhận.
- Không đưa đường quy hoạch chưa xây dựng vào đồ thị hiện trạng.
- Không tự động dùng đường OSM có quyền tiếp cận chưa rõ.
- Mọi tuyến phải liên tục về mặt đồ thị và nối đúng điểm đi/đến.
- Mọi road algorithm T1–T5 phải đối chiếu cost với Dijkstra trên cùng graph/mode/objective.
- Time-dependent FIFO tests phải đạt; Yen routes phải loopless và theo đúng ordering.
- CSA/RAPTOR phải khớp time-expanded Dijkstra trên GTFS queries.
- Tuyến ngắn nhất và nhanh nhất có thể khác nhau khi trọng số khác nhau.
- Kiểm thử trường hợp không có tuyến, điểm ngoài mạng, cổng đóng và đường bị loại.
- Cùng phiên bản dữ liệu và tham số phải cho kết quả có thể tái lập.

## 9. Kế hoạch triển khai

| Bước | Công việc | Đầu ra |
|---|---|---|
| 1 | Kiểm kê OSM và đối chiếu hiện trạng VNU | Bảng thuộc tính, trạng thái và nguồn của các đoạn đường |
| 2 | Chuẩn hóa mạng đường nền | Đồ thị có hướng cùng dữ liệu nguồn |
| 3 | Xây dựng ba hồ sơ đi bộ, xe máy và ô tô | Ba road graphs và bộ test độc lập |
| 4 | Tích hợp time-dependent weights và GTFS transit model | FIFO profile và transit connections |
| 5 | Cài T1–T6 và proof/Lean 4 | Lõi thuật toán đầy đủ và hồ sơ chứng minh |
| 6 | Routing API cho ba mode, departure time, avoid-area, k routes và transit | API contract/response và tests |
| 7 | UI cho F2–F7 và trực quan hóa F4 | Bản đồ tìm đường hoàn chỉnh |
| 8 | Tích hợp, N1–N4 và R3/R8/R9 | Test, benchmark và CI reports |

## 10. Những điều không được giả định

- Không mặc định mọi đường OSM đều đang mở cho mọi phương tiện.
- Không mặc định bản đồ VNU mô tả đầy đủ quyền đi bộ/xe máy/ô tô của từng đoạn; phải kiểm chứng ba profile riêng.
- Không mặc định bản đồ quy hoạch 2019 phản ánh đường hiện hữu.
- Không mặc định có dữ liệu ùn tắc thời gian thực.
- Không lấy tốc độ ước tính làm tốc độ đo được.
- Không khẳng định xe buýt có lịch trình đầy đủ chỉ từ sơ đồ tuyến.

---

**Quyết định thiết kế:** Bản đầu triển khai đồng thời ô tô, xe máy và đi bộ theo F3; F5, F6 và F7 cũng bắt buộc. Mỗi profile được kiểm định riêng; dữ liệu unknown không phải allowed. Xe đạp, hub labeling và CRP là hướng mở rộng sau nghiệm thu.
