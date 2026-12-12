# Đặc tả định tuyến đa phương tiện

> **Dự án:** HolaRoute  
> **Khu vực:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Trạng thái:** Đặc tả thiết kế, chưa phải tính năng đã triển khai  
> **Phiên bản đầu:** Đi bộ và xe máy. Ô tô, xe đạp, xe buýt là các phần mở rộng có điều kiện.

## 1. Mục tiêu và nguyên tắc sản phẩm

HolaRoute phải chọn tuyến theo phương tiện thực tế. Hệ thống không được lấy một mạng đường chung rồi chỉ thay biểu tượng phương tiện.

Hai lựa chọn phải độc lập:

- **Phương tiện:** đi bộ, xe máy, ô tô, xe đạp hoặc xe buýt.
- **Tiêu chí tối ưu:** ngắn nhất hoặc nhanh nhất.

Ví dụ “xe máy + nhanh nhất” khác “xe máy + ngắn nhất”. Cùng một cặp điểm có thể có hai kết quả khác nhau.

## 2. Phạm vi theo phiên bản

| Phương tiện | Phiên bản đầu | Điều kiện để mở |
|---|---|---|
| Đi bộ | Ưu tiên | Có dữ liệu lối đi, lối nối, quyền đi bộ và lối vào được xác minh |
| Xe máy | Ưu tiên nếu đủ dữ liệu | Có dữ liệu quyền lưu thông xe máy, chiều đường, cổng và các đoạn hạn chế |
| Ô tô | Chưa bật | Xác minh đường cho ô tô, cổng, điểm đón trả và bãi đỗ |
| Xe đạp | Chưa bật | Xác minh quyền đi xe đạp, chiều đường và các đoạn không thể đạp xe |
| Xe buýt | Chưa bật | Có tuyến, điểm dừng, lịch trình/chuyến xe và dữ liệu chuyển tuyến đáng tin cậy |

Nếu dữ liệu của một phương tiện chưa đủ tin cậy ở một khu vực, giao diện phải báo chưa hỗ trợ tại khu vực đó. Không được mở chế độ chỉ vì bản đồ có vẽ đường.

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

Hai hồ sơ ban đầu là `foot` và `motorcycle`. Các hồ sơ `car`, `bicycle` và `transit` chỉ bổ sung sau khi xác minh dữ liệu.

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
| `field_verified` | Có ảnh/khảo sát thực địa kèm ngày, người, vị trí | Có, nếu quyền tiếp cận hợp lệ |
| `independently_verified` | Có ít nhất hai nguồn độc lập xác nhận | Có, nếu quyền tiếp cận hợp lệ |
| `vnu_current_map` | Có trên bản đồ VNU nhưng chưa kiểm chứng độc lập | Chỉ sau khi kiểm tra hình học và quyền tiếp cận |
| `osm_only` | Chỉ có trong OSM, chưa đối chiếu nguồn hiện trạng | Chỉ khi access rõ và profile chấp nhận; luôn cảnh báo |
| `under_construction` | Đang thi công hoặc bị hạn chế | Không, trừ khi có xác nhận mở lưu thông |
| `planned_2019` | Chỉ xuất hiện trong bản quy hoạch ghi năm 2019 | Không |
| `unknown` | Chưa đủ bằng chứng | Không tự động đưa vào đồ thị chính thức |

Từ vựng trạng thái chuẩn được định nghĩa tại [chính sách toàn vẹn dữ liệu](policies/data-integrity.md). Các tên cũ như `existing_verified`/`shown_on_current_map` không còn dùng trong tài liệu mới.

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

### 4.3. Thuật toán

Dijkstra là phương án đối chiếu chuẩn cho trọng số không âm. A* phải dùng heuristic phù hợp với tiêu chí:

- Tối ưu khoảng cách: khoảng cách đường chim bay là cận dưới của quãng đường thực tế.
- Tối ưu thời gian: có thể dùng khoảng cách đường chim bay chia cho vận tốc tối đa hợp lệ đã xác định cho hồ sơ đó.

Cần chứng minh heuristic chấp nhận được; nếu yêu cầu A* tối ưu với cách đóng đỉnh đang dùng, cần chứng minh tính nhất quán. Không chọn vận tốc tối đa tùy tiện làm heuristic vượt chi phí thực tế.

Dijkstra hai chiều, ALT và Contraction Hierarchies được triển khai sau khi Dijkstra/A* trên từng hồ sơ đã được kiểm chứng.

## 5. Giao diện người dùng

### 5.1. Bố cục trang bản đồ

- Bản đồ chiếm phần lớn màn hình.
- Bảng điều khiển có hai ô điểm đi và điểm đến.
- Dãy chọn phương tiện nằm ngay dưới hai ô địa điểm.
- Tiếp theo là lựa chọn “Ngắn nhất” và “Nhanh nhất”.
- Kết quả hiển thị chiều dài, thời gian ước tính, phương tiện, trạng thái dữ liệu và hướng dẫn từng đoạn.
- Khi chưa có hồ sơ phương tiện đáng tin cậy, hiển thị “Chưa hỗ trợ ở khu vực này”, không giả lập kết quả.

### 5.2. Nút chọn phương tiện

Phiên bản đầu bật hai lựa chọn: **Đi bộ** và **Xe máy**. Ô tô, xe đạp và xe buýt có thể xuất hiện trong phần giới thiệu lộ trình phát triển nhưng phải ở trạng thái chưa khả dụng.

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
- Dijkstra và A* phải trả cùng chi phí tối ưu trên cùng đồ thị, phương tiện và tiêu chí.
- Tuyến ngắn nhất và nhanh nhất có thể khác nhau khi trọng số khác nhau.
- Kiểm thử trường hợp không có tuyến, điểm ngoài mạng, cổng đóng và đường bị loại.
- Cùng phiên bản dữ liệu và tham số phải cho kết quả có thể tái lập.

## 9. Kế hoạch triển khai

| Bước | Công việc | Đầu ra |
|---|---|---|
| 1 | Kiểm kê OSM và đối chiếu hiện trạng VNU | Bảng thuộc tính, trạng thái và nguồn của các đoạn đường |
| 2 | Chuẩn hóa mạng đường nền | Đồ thị có hướng cùng dữ liệu nguồn |
| 3 | Xây dựng hồ sơ đi bộ | Đồ thị đi bộ và bộ kiểm thử |
| 4 | Xây dựng hồ sơ xe máy | Đồ thị xe máy và bộ kiểm thử |
| 5 | Cài đặt Dijkstra và A* cho hai tiêu chí | Bộ máy tìm đường có thể đối chiếu |
| 6 | Tạo giao diện chọn phương tiện/tiêu chí | Bản đồ tìm đường phiên bản đầu |
| 7 | Bổ sung thuật toán tăng tốc và đánh giá | Báo cáo tính đúng và hiệu năng |
| 8 | Mở rộng ô tô, xe đạp, xe buýt khi đủ dữ liệu | Các hồ sơ phương tiện bổ sung |

## 10. Những điều không được giả định

- Không mặc định mọi đường OSM đều đang mở cho mọi phương tiện.
- Không mặc định bản đồ VNU mô tả đầy đủ quyền đi bộ/xe máy/ô tô của từng đoạn.
- Không mặc định bản đồ quy hoạch 2019 phản ánh đường hiện hữu.
- Không mặc định có dữ liệu ùn tắc thời gian thực.
- Không lấy tốc độ ước tính làm tốc độ đo được.
- Không khẳng định xe buýt có lịch trình đầy đủ chỉ từ sơ đồ tuyến.

---

**Quyết định thiết kế:** Phiên bản đầu của HolaRoute ưu tiên định tuyến có kiểm chứng cho đi bộ và xe máy, với hai tiêu chí độc lập là ngắn nhất và nhanh nhất. Kiến trúc được chuẩn bị để mở rộng ô tô, xe đạp và xe buýt khi dữ liệu đủ tin cậy.
