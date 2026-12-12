# HolaRoute

**Nền tảng định tuyến đa phương tiện cho khu đô thị ĐHQGHN tại Hòa Lạc**

HolaRoute là nền tảng tìm đường dựa trên lý thuyết đồ thị, được xây dựng theo định hướng của **Đề tài 18 – ViRoute: Tìm đường đô thị trên dữ liệu OpenStreetMap** trong học phần Toán rời rạc tại Trường Đại học Việt Nhật – ĐHQGHN. Hệ thống tìm tuyến phù hợp với từng phương tiện, thay vì dùng một mạng đường và một quy tắc duy nhất cho mọi cách di chuyển.

Dự án lấy **toàn khu đô thị ĐHQGHN tại Hòa Lạc làm phạm vi sản phẩm, khảo sát và trình diễn chính**, đồng thời sử dụng dữ liệu mạng lưới đường quy mô thành phố và các bộ dữ liệu chuẩn để đánh giá thuật toán.

> **Trạng thái dự án:** Giai đoạn khởi tạo và đặc tả. Mức độ bao phủ dữ liệu, các thuật toán định tuyến và kết quả đo kiểm chưa được xác minh hoặc triển khai trong kho mã nguồn này.

<p align="center">
  <strong>Dữ liệu bản đồ → Đồ thị có hướng có trọng số → Thuật toán định tuyến → Trực quan hóa lộ trình</strong>
</p>

## 1. Mục tiêu dự án

HolaRoute hướng đến việc chuyển các khái niệm cốt lõi của lý thuyết đồ thị thành một hệ thống tìm đường có thể sử dụng và quan sát trực tiếp trên bản đồ.

- Mô hình hóa mạng lưới đường bộ và đường đi bộ thực tế thành đồ thị có hướng, có trọng số.
- Tìm đường giữa hai điểm được chọn trên bản đồ hoặc nhập qua tìm kiếm địa chỉ.
- So sánh các thuật toán tìm đường ngắn nhất cơ bản với các thuật toán tăng tốc dựa trên tiền xử lý.
- Xây dựng định tuyến riêng theo từng phương tiện, xét loại đường, chiều lưu thông và quyền tiếp cận.
- **Bản đầu triển khai đồng thời cả ô tô, xe máy và đi bộ** theo F3; mỗi mode có access/restriction và speed profile riêng. Không chia các mode thành nhiều đợt phát hành.
- F5 (time-dependent), F6 (k tuyến thay thế) và F7 (walk–bus GTFS) đều là yêu cầu bắt buộc, không phải phần mở rộng.
- Tách lựa chọn phương tiện khỏi tiêu chí tối ưu: cùng một phương tiện có thể tìm tuyến ngắn nhất hoặc nhanh nhất.
- Hỗ trợ khu vực hạn chế, tuyến đường thay thế và hồ sơ giao thông theo thời điểm khi có dữ liệu đủ tin cậy.
- Trực quan hóa các đỉnh đã được thuật toán duyệt; đánh giá tính đúng đắn, thời gian tiền xử lý, độ trễ truy vấn và khối lượng tìm kiếm.

Phạm vi địa lý của sản phẩm và khảo sát là **toàn khu đô thị ĐHQGHN tại Hòa Lạc**. Đây là phạm vi phù hợp để kiểm tra tương tác bản đồ và quá trình xây dựng đồ thị. Tuy nhiên, dữ liệu khuôn viên không thay thế được các bộ dữ liệu Hà Nội/TP. Hồ Chí Minh và DIMACS quy mô lớn trong yêu cầu đánh giá của đề tài.

## 2. Phạm vi đề tài học phần

Dự án được xây dựng dựa trên **Đề tài 18 – ViRoute: Tìm đường đô thị trên dữ liệu OpenStreetMap**, Nhóm D (Lý thuyết đồ thị), trong tài liệu *DANH SÁCH BÀI TẬP LỚN.pdf*, trang in 40–41.

| Hạng mục | Yêu cầu trong đề tài |
|---|---|
| Sản phẩm | Ứng dụng web bản đồ tìm đường |
| Nội dung giáo trình | Bài toán đường đi ngắn nhất; định tuyến trên bản đồ Việt Nam; biểu diễn đồ thị |
| Quy mô nhóm | 3–4 sinh viên |
| Mức độ | ★★★★ – Rất khó |
| Công nghệ lõi gợi ý | Python hoặc C++ |
| Công cụ xử lý dữ liệu gợi ý | OSMnx |
| API gợi ý | FastAPI |
| Giao diện gợi ý | React + Leaflet |

Đề tài yêu cầu phát triển dịch vụ tìm đường cho một thành phố Việt Nam từ dữ liệu OpenStreetMap, triển khai các thuật toán từ cơ bản đến tăng tốc, đồng thời xét đến đường một chiều, loại phương tiện và tình trạng ùn tắc thay đổi theo giờ.

Tài liệu thiết kế chi tiết cho ba chế độ bắt buộc ô tô, xe máy và đi bộ nằm tại [Đặc tả định tuyến đa phương tiện](docs/dinh-tuyen-da-phuong-tien.md).

## 3. Thành viên nhóm

| Vai trò | Họ và tên | Mã sinh viên |
|---|---|---|
| Nhóm trưởng | Nguyễn Tuấn Thành | 25112107 |
| Thành viên | Nguyễn Quang Thịnh | 25112108 |
| Thành viên | Bùi Minh Trí | 25112116 |

## 4. Chiến lược khu vực và dữ liệu

### 4.1. Khu vực trình diễn chính: VNU Hòa Lạc

Trước khi triển khai thuật toán định tuyến hoặc hoàn thiện giao diện, cần kiểm tra mức độ bao phủ dữ liệu OpenStreetMap trong ranh giới khuôn viên đã chọn.

Việc kiểm tra cần xác định dữ liệu có đầy đủ và sử dụng được cho các thành phần sau hay không:

- Đường đi bộ, lối đi, cầu thang và các kết nối dành cho người đi bộ.
- Đường dành cho xe máy, gồm chiều lưu thông và quyền tiếp cận riêng.
- Đường dành cho ô tô, gồm hạn chế phương tiện, cổng và quyền tiếp cận riêng.
- Xe đạp là hướng mở rộng, không thuộc F3 của đề gốc.
- Các giao lộ và tính liên thông của cấu trúc đồ thị.
- Tòa nhà, lối vào và các địa điểm quan tâm có liên quan.
- Các thuộc tính đường và quyền tiếp cận cần thiết để xây dựng hồ sơ cho từng loại phương tiện.

OpenStreetMap là nguồn dữ liệu chính cho hình học và thuộc tính của mạng lưới đường. Bản đồ khuôn viên, tài liệu quy hoạch tổng thể và thông tin giao thông nội bộ của VNU có thể được dùng làm tài liệu tham khảo bổ sung, nhưng không được tự ý thay thế cấu trúc kết nối trong OSM mà không ghi nhận nguồn và lý do chỉnh sửa.

**Lưu ý:** Không mặc định dữ liệu đã bao phủ đầy đủ. Các đoạn đường còn thiếu, lối đi bị đứt kết nối, lối vào hoặc thẻ dữ liệu không đầy đủ cần được ghi lại. Mọi đối tượng được bổ sung hoặc chỉnh sửa thủ công phải truy xuất được nguồn và phân biệt rõ với dữ liệu OSM gốc.

### 4.2. Dữ liệu đánh giá quy mô thành phố

Ngoài phần trình diễn tại khuôn viên, yêu cầu của đề tài cần các đồ thị lớn hơn để đo hiệu năng:

- Đồ thị OpenStreetMap của toàn thành phố **Hà Nội hoặc TP. Hồ Chí Minh**.
- Đồ thị đường bộ thuộc **DIMACS 9th Implementation Challenge**, quy mô khoảng **10^6 đỉnh**, ví dụ `USA-road-d.FLA`.

Các bộ dữ liệu city-wide và DIMACS này chỉ phục vụ đánh giá hiệu năng/tiền xử lý theo N2. Phạm vi dữ liệu và sản phẩm chính vẫn là toàn khu đô thị ĐHQGHN tại Hòa Lạc.

### 4.3. Giao thông công cộng

Định tuyến xe buýt kết hợp đi bộ là **yêu cầu bắt buộc F7**. Nhóm phải tìm và kiểm định GTFS công khai: ưu tiên thành phố Việt Nam nếu có feed phù hợp; nếu không, chọn một thành phố có GTFS mở khác theo đúng đề. Không mặc định có GTFS nội khu Hòa Lạc; sơ đồ tuyến hoặc ảnh bản đồ không thay thế được feed lịch trình.

Có thể nghiên cứu sơ đồ tuyến xe buýt điện nội khu VNU hoặc các tài liệu giao thông của trường làm nguồn tham khảo bổ sung. Tuy nhiên, một sơ đồ tuyến không tự động trở thành bộ dữ liệu GTFS: cần số hóa và kiểm tra tọa độ điểm dừng, chuyến xe, giờ dừng, giờ khởi hành và quan hệ giữa các tuyến trước khi sử dụng cho định tuyến theo lịch trình.

### 4.4. Truy xuất nguồn gốc dữ liệu

Với mỗi bộ dữ liệu, cần lưu lại:

- Nguồn dữ liệu và ngày tải xuống/truy vấn.
- Phạm vi địa lý và ranh giới trích xuất.
- Giấy phép và yêu cầu ghi công nguồn.
- Các thẻ OSM và quy tắc lọc dùng để xây dựng từng hồ sơ phương tiện.
- Các bước tiền xử lý và thống kê đồ thị.
- Những phần còn thiếu, chỉnh sửa thủ công và giới hạn của dữ liệu.

Cần ghi công OpenStreetMap và tuân thủ các nghĩa vụ liên quan theo ODbL. Không đưa các tệp dữ liệu thô dung lượng lớn hoặc tệp đồ thị được sinh ra vào Git khi chưa xác định cách phân phối phù hợp; thay vào đó, cần mô tả quy trình tải và tiền xử lý có thể tái lập.

## 5. Mô hình toán học

Mạng đường nền được biểu diễn bằng đồ thị có hướng `G = (V, E)`. `V` là tập giao lộ, điểm nối và điểm tiếp cận; `E` là các cung biểu diễn đoạn đường có hướng.

Với mỗi phương tiện `m`, tạo một đồ thị con hợp lệ:

`G_m = (V_m, E_m, w_m)`

- `E_m`: chỉ gồm các cung được phép sử dụng bởi phương tiện `m` theo dữ liệu và quy tắc tiếp cận đã xác minh.
- `w_m(e)`: trọng số cạnh theo phương tiện và tiêu chí tối ưu đang chọn.

Với truy vấn `(s, t, m, c)`, trong đó `m` là phương tiện và `c` là tiêu chí tối ưu, hệ thống tìm đường đi `P` có tổng trọng số nhỏ nhất. Hai tiêu chí cơ bản là **ngắn nhất** (trọng số là chiều dài) và **nhanh nhất** (trọng số là thời gian ước tính). Tốc độ dùng để ước tính phải có nguồn hoặc giả định được công bố; khi chưa có dữ liệu giao thông trực tiếp, không được gọi đó là thời gian giao thông thực tế.

Trong định tuyến phụ thuộc thời gian, thời gian đi trên cung là `w_e(θ)`, với `θ` là thời điểm khởi hành. Điều kiện FIFO được viết như sau:

`θ₁ ≤ θ₂  ⇒  θ₁ + w_e(θ₁) ≤ θ₂ + w_e(θ₂)`

Đối với giao thông công cộng, một kết nối được biểu diễn bởi điểm dừng đi, điểm dừng đến, giờ khởi hành và giờ đến thuộc một chuyến xe. Mục tiêu là tìm hành trình đến sớm nhất, có xét thời gian đi bộ và thời gian chuyển tuyến.

## 6. Yêu cầu chức năng

Các mã F1–F7 dưới đây là yêu cầu gốc của Đề tài 18. G1/G2 là yêu cầu bổ sung do nhóm đề xuất, không phải mã F trong PDF.

| Mã | Yêu cầu |
|---|---|
| F1 | Tải và tiền xử lý dữ liệu OSM của một quận hoặc thành phố; xây dựng danh sách kề có hướng và lưu dưới dạng nhị phân gọn. |
| F2 | Chọn điểm đi, điểm đến trên bản đồ hoặc tìm kiếm địa chỉ; hiển thị đường đi, độ dài và thời gian dự kiến. |
| F3 | Bản đầu hỗ trợ đồng thời ô tô, xe máy và đi bộ; mỗi mode có tập cạnh hợp lệ, quy tắc access và tốc độ riêng. Hỗ trợ tránh vùng do người dùng khoanh. |
| F4 | Trực quan hóa vùng đỉnh đã được duyệt bởi từng thuật toán để so sánh cách thức tìm kiếm. |
| F5 | Định tuyến theo giờ khởi hành với hồ sơ tốc độ thay đổi theo thời điểm, bao gồm giờ cao điểm. |
| F6 | Đề xuất `k` đường đi thay thế không lặp và lọc bỏ những tuyến gần như trùng nhau. |
| F7 | Hỗ trợ hành trình kết hợp đi bộ – xe buýt trên GTFS công khai; ưu tiên thành phố Việt Nam nếu có, nếu không chọn thành phố có GTFS mở; hiển thị hành trình và chuyển tuyến. |
| G1 — Bổ sung của nhóm | Cho phép chọn tiêu chí tìm đường ngắn nhất hoặc nhanh nhất độc lập với phương tiện. |
| G2 — Bổ sung của nhóm | Hiển thị trạng thái dữ liệu đường: đã xác minh, chỉ có trên bản đồ tham chiếu, đang thi công hoặc chưa xác minh; không tự động coi dữ liệu chưa xác minh là đường hợp lệ. |

### 6.1. Phạm vi phương tiện theo phiên bản

| Phương tiện | Phiên bản đầu | Định hướng mở rộng | Điều kiện dữ liệu |
|---|---|---|---|
| Đi bộ | Có | Tiếp tục hoàn thiện | Cần đường đi bộ, lối nối, cầu thang, quyền đi bộ và điểm vào thực tế |
| Xe máy | Có | Tiếp tục hoàn thiện | Cần xác minh quyền lưu thông xe máy, chiều đường, cổng và các đoạn hạn chế |
| Ô tô | Có trong bản đầu | Không tách đợt phát hành | Cần xác minh access, cổng và restriction; unknown không được coi là allowed |
| Xe đạp | Chưa bật | Giai đoạn sau | Cần xác minh đường cho xe đạp, chiều đường và lối không thể đi xe |
| Xe buýt | Bắt buộc theo F7 | Cùng bản nộp; dùng GTFS công khai phù hợp | Ưu tiên feed Việt Nam; nếu không có thì chọn thành phố khác theo đề |

**Phương tiện không đồng nghĩa với tiêu chí tối ưu.** Ví dụ, người dùng có thể chọn xe máy rồi chọn ngắn nhất hoặc nhanh nhất. Đây là hai lựa chọn độc lập.

### 6.2. Nguyên tắc xác định cạnh hợp lệ

- Bộ lọc phương tiện phải xét thẻ đường và quyền tiếp cận tương ứng; không chỉ dựa vào tên loại đường.
- Quy tắc một chiều phải được áp dụng theo từng phương tiện khi dữ liệu có quy định riêng.
- Đường đi bộ không tự động được dùng cho xe máy hoặc ô tô. Đường xe cơ giới cũng không mặc nhiên là đường đi bộ hợp lệ.
- Các giá trị hạn chế như `no`, `private`, `destination` hoặc quy định có điều kiện cần được xử lý theo ngữ nghĩa riêng; trường hợp chưa rõ phải đánh dấu cần xác minh.
- Đường chỉ có trong bản đồ quy hoạch năm 2019 không được đưa vào đồ thị hiện trạng. Đường OSM chưa kiểm chứng quyền tiếp cận cũng không được tự động coi là hợp lệ.
- Tốc độ mặc định chỉ là giả định tính toán, phải cấu hình được và ghi rõ trong kết quả; không đại diện cho tình trạng giao thông trực tiếp.

## 7. Thuật toán và yêu cầu chứng minh

Phần cài đặt thuật toán và lập luận chứng minh tính đúng đắn là nội dung trọng tâm của bài tập lớn. Việc sử dụng một bộ định tuyến có sẵn làm phần cài đặt thay thế cho các thuật toán lõi sẽ không đáp ứng mục tiêu đó.

| Mã | Thuật toán / nhiệm vụ | Yêu cầu lập luận |
|---|---|---|
| T1 | Dijkstra sử dụng hàng đợi ưu tiên | Chứng minh bất biến: mọi đỉnh đã được cố định đều có nhãn bằng khoảng cách ngắn nhất thực sự; phân tích độ phức tạp `O((|V| + |E|) log |V|)`. |
| T2 | A* với khoảng cách đường tròn lớn chia cho vận tốc tối đa | Chứng minh tính nhất quán của hàm heuristic, tính nhất quán kéo theo tính chấp nhận được, và A* với heuristic nhất quán trả về đường đi ngắn nhất. |
| T3 | Dijkstra hai chiều, ALT với các điểm mốc và Contraction Hierarchies (CH) | Chứng minh cận dưới ALT bằng bất đẳng thức tam giác; chứng minh tính đúng của truy vấn; giải thích tính chất đường đi ngắn nhất dạng đi lên rồi đi xuống trong hệ phân cấp CH có các cạnh tắt. |
| T4 | Dijkstra phụ thuộc thời gian | Chứng minh tính đúng dưới điều kiện FIFO và đưa ra phản ví dụ khi FIFO bị vi phạm. |
| T5 | Thuật toán Yen tìm `k` đường đi ngắn nhất không lặp | Chứng minh tính đúng và phân tích độ phức tạp `O(k|V|(|E| + |V| log |V|))`. |
| T6 | Connection Scan Algorithm (CSA) hoặc RAPTOR cho truy vấn đến sớm nhất | Chứng minh tính đúng và đối chiếu với Dijkstra trên đồ thị mở rộng theo thời gian. |

Các thuật toán cần có khả năng kiểm thử độc lập và dùng chung một giao diện kết quả định tuyến cùng thông tin đo đạc.

## 8. Tiêu chí nghiệm thu và đánh giá hiệu năng

Đây là các mục tiêu được nêu trong đề bài, **không phải kết quả mà kho mã nguồn đã đạt được**.

| Mã | Tiêu chí |
|---|---|
| N1 | Trên **10^4 truy vấn ngẫu nhiên**, mọi thuật toán phải trả về cùng độ dài đường đi với Dijkstra. Báo cáo thời gian truy vấn và số đỉnh đã duyệt. |
| N2 | Trên đồ thị OSM toàn thành phố (Hà Nội hoặc TP. Hồ Chí Minh) và đồ thị DIMACS cỡ khoảng **10^6 đỉnh**, thời gian tiền xử lý CH dưới **15 phút**, thời gian truy vấn trung vị dưới **5 ms**, và nhanh hơn Dijkstra một chiều ít nhất **100 lần**. Tài liệu đề bài lưu ý mục tiêu này cần lõi C++ hoặc Rust. |
| N3 | So sánh với OSRM trên cùng dữ liệu OSM về độ dài đường đi, thời gian truy vấn và thời gian tiền xử lý; giải thích khác biệt, chẳng hạn hồ sơ phương tiện và quy tắc cấm rẽ. |
| N4 | Trên **10^3 truy vấn GTFS**, kết quả CSA/RAPTOR phải trùng với Dijkstra trên đồ thị mở rộng theo thời gian. |

Báo cáo hiệu năng cần nêu rõ phần cứng, phiên bản trình biên dịch hoặc môi trường chạy, phiên bản dữ liệu, kích thước đồ thị, tham số tiền xử lý, cách tạo truy vấn, quy trình làm nóng và việc thời gian đo có bao gồm độ trễ API/mạng hay không. Không so sánh trực tiếp các số liệu đo trong điều kiện khác nhau nếu không giải thích sự khác biệt.

## 9. Kiến trúc hệ thống đề xuất

Kiến trúc theo mô-đun giúp tách phần xử lý đồ thị khỏi giao diện bản đồ.

```text
                    ┌──────────────────────────┐
                    │    Giao diện React       │
                    │ bản đồ · tìm kiếm · tùy  │
                    │ chọn · lớp lộ trình      │
                    └────────────┬─────────────┘
                                 │ HTTP / JSON
                    ┌────────────▼─────────────┐
                    │        FastAPI           │
                    │ định tuyến · đồ thị      │
                    │ · thông tin dữ liệu      │
                    └────────────┬─────────────┘
                                 │
              ┌──────────────────┼──────────────────┐
              │                  │                  │
     ┌────────▼────────┐ ┌───────▼────────┐ ┌──────▼─────────┐
     │ Xây dựng đồ thị │ │ Bộ máy định    │ │ Bộ máy giao    │
     │ OSM → đồ thị    │ │ tuyến          │ │ thông công cộng│
     │ hồ sơ · chỉ mục │ │ Dijkstra, A*,  │ │ GTFS, CSA hoặc │
     │                 │ │ ALT, CH, Yen   │ │ RAPTOR         │
     └────────┬────────┘ └───────┬────────┘ └──────┬─────────┘
              │                  │                  │
     ┌────────▼──────────────────▼──────────────────▼─────────┐
     │       Dữ liệu OSM · tệp đồ thị · bộ dữ liệu GTFS       │
     └────────────────────────────────────────────────────────┘
```

### Công nghệ dự kiến

| Lớp | Công nghệ dự kiến | Vai trò |
|---|---|---|
| Giao diện | React + TypeScript | Tương tác bản đồ, điều khiển tìm đường, so sánh và trực quan hóa |
| Hiển thị bản đồ | Leaflet (theo gợi ý đề tài) hoặc MapLibre GL | Hiển thị bản đồ nền và các lớp đường đi |
| API | FastAPI | Điểm cuối định tuyến, kiểm tra dữ liệu đầu vào và thông tin bộ dữ liệu |
| Công cụ xử lý đồ thị ban đầu | OSMnx, GeoPandas, Shapely | Trích xuất OSM, xử lý hình học và các phép toán không gian |
| Lõi định tuyến | Ban đầu có thể dùng Python; C++ hoặc Rust cho phần cần hiệu năng cao | Cài đặt thuật toán độc lập và có thể đo kiểm |
| Lưu trữ | Tệp đồ thị nhị phân gọn; có thể bổ sung PostgreSQL/PostGIS | Nạp đồ thị hiệu quả và lưu siêu dữ liệu không gian |
| Kiểm thử | pytest, kiểm thử dựa trên thuộc tính, kiểm thử giao diện | Kiểm tra tính đúng đắn, trường hợp biên, API và giao diện |
| Tích hợp liên tục | GitHub Actions | Kiểm tra mã nguồn, chạy kiểm thử và xác minh khả năng tái lập |

Đây là các lựa chọn công nghệ dự kiến, không có nghĩa các thành phần trên đã tồn tại trong kho mã nguồn. Thư viện có thể hỗ trợ xử lý dữ liệu và xây dựng phương án đối chứng; các thuật toán lõi cùng phần chứng minh của bài tập cần được thể hiện rõ là phần HolaRoute tự triển khai.

## 10. Lộ trình phát triển và nghiệm thu

> Lộ trình này đồng bộ với các file Phase trong [docs/ke-hoach](docs/ke-hoach/README.md) và ma trận gốc tại [Phase 0](docs/ke-hoach/phase-00-khoi-tao-va-chot-yeu-cau.md). Toàn bộ F1–F7, T1–T6 và N1–N4 là bắt buộc.

### Phase 0 — Khởi tạo và chốt yêu cầu
- Lập đề cương GĐ1 2–3 trang và ma trận M1–M7/R1–R9/F1–F7/T1–T6/N1–N4.
- Chốt phạm vi ba mode cùng bản đầu, dataset, kiến trúc, nhóm và câu hỏi cần giảng viên xác nhận.
- **Nghiệm thu:** Phase 0 review và handoff Phase 1.

### Phase 1 — Khảo sát và xác minh dữ liệu
- Xác minh boundary/snapshot Hòa Lạc; kiểm kê access riêng cho ô tô, xe máy, đi bộ.
- Tải/kiểm định OSM snapshot của toàn khu đô thị ĐHQGHN tại Hòa Lạc cho sản phẩm/F1; chọn thêm OSM city-wide Hà Nội hoặc TP.HCM và DIMACS 9th weighted riêng cho benchmark N2.
- Chọn GTFS công khai cho F7/N4; ưu tiên Việt Nam, nếu không có feed phù hợp thì chọn thành phố có GTFS mở khác.
- **Nghiệm thu:** dữ liệu và giới hạn có provenance; cả 3 profile có access audit; trạng thái N2/N4 rõ ràng.

### Phase 2 — Pipeline dữ liệu GIS
- Xây pipeline tái lập, schema/CRS, quality checks, snapshot/versioning.
- Xuất directed adjacency dạng nhị phân gọn theo F1; giữ GTFS và DIMACS theo schema/dataset riêng.
- **Nghiệm thu:** chạy lại được từ raw inputs, giữ source IDs/checksums.

### Phase 3 — Mô hình đồ thị đa phương tiện
- Dựng ba road profiles: foot, motorcycle, motorcar; giữ restriction/oneway riêng.
- Định nghĩa length/time weights, departure-time/peak-hour profiles và FIFO status.
- Chuẩn hóa GTFS transit connections và transfer model.
- **Nghiệm thu:** graph invariants, profile QA và transit/time-dependent model hợp lệ.

### Phase 4 — Thuật toán và chứng minh
- Hoàn thành T1 Dijkstra, T2 A*, T3 bidirectional Dijkstra/ALT/CH, T4 time-dependent Dijkstra, T5 Yen, T6 CSA hoặc RAPTOR.
- Chứng minh tính đúng, độ phức tạp và cài đặt ít nhất một theorem Lean 4 theo M6 không có sorry.
- **Nghiệm thu:** mọi T1–T6 có implementation, proof/test và oracle comparison.

### Phase 5 — Routing API
- Cung cấp ba road modes, objectives, departure time, avoid-area, k alternatives và walk–bus GTFS itinerary.
- **Nghiệm thu:** contract/error handling/metadata đầy đủ; không route qua edge cấm hoặc unknown.

### Phase 6 — Giao diện bản đồ
- Chọn điểm, mode, objective, giờ khởi hành; khoanh vùng tránh; xem k tuyến và hành trình xe buýt/chuyển tuyến.
- Trực quan hóa các đỉnh đã duyệt theo F4.
- **Nghiệm thu:** UI gọi API thật, có trạng thái dữ liệu và cảnh báo.

### Phase 7 — Tích hợp và kiểm thử
- E2E cho F3/F5/F6/F7; test access/oneway/avoid-area, FIFO, Yen và transit.
- Đạt R3 (85% branch coverage lõi, differential/property/mutation tests) và R9 (CI test/coverage/type/Lean, PR review nội bộ).
- **Nghiệm thu:** test reports và CI evidence gắn commit.

### Phase 8 — Đánh giá thực nghiệm
- N1: ít nhất 10^4 routing queries so với Dijkstra.
- N2: city-wide OSM + DIMACS; CH preprocessing <15 phút, median query <5 ms và speedup ≥100× so với Dijkstra một chiều.
- N3: so sánh OSRM trên cùng OSM data.
- N4: ít nhất 10^3 GTFS queries so với time-expanded Dijkstra.
- R8: median/IQR, hardware, profiler và ít nhất một vòng tối ưu trước/sau.
- **Nghiệm thu:** báo cáo tái lập, không hạ ngưỡng khi không đạt.

### Phase 9 — Đóng gói, báo cáo và bảo vệ
- Báo cáo PDF 25–40 trang; source Git + tag v1.0; sản phẩm chạy được; video demo tối đa 5 phút; slide; bảng phân công có xác nhận; khai báo AI.
- **Nghiệm thu:** hồ sơ hoàn chỉnh theo mục 1.6/1.8 và demo chạy được.

### Phase 10 — Hướng mở rộng không bắt buộc
- Chỉ sau khi M/R/F/T/N đã hoàn tất: hub labeling, CRP, xe đạp, realtime feed/cải tiến ngoài rubric.
- Không chuyển ô tô, F5, F6, F7 hoặc T1–T6 sang Phase 10.

## 11. Chiến lược kiểm thử

- **Bất biến đồ thị:** Tham chiếu đỉnh/cạnh hợp lệ, đúng chiều di chuyển, trọng số tĩnh không âm, không tạo thành phần mất liên thông ngoài dự kiến do lỗi phân tích dữ liệu.
- **Tính đúng của thuật toán:** So sánh chi phí đường đi giữa Dijkstra, A*, Dijkstra hai chiều, ALT và CH trên cùng bộ truy vấn.
- **Kiểm thử heuristic:** Xác minh các giả định nhất quán/chấp nhận được của A* cho hồ sơ phương tiện và đơn vị đo đã chọn.
- **Kiểm thử phụ thuộc thời gian:** Kiểm tra hồ sơ FIFO và đưa vào trường hợp phản ví dụ cố ý không thỏa FIFO.
- **Đường đi thay thế:** Kiểm tra tính không lặp, tính hợp lệ của đường đi, thứ tự kết quả và bộ lọc độ tương đồng.
- **Kiểm thử giao thông công cộng:** Kiểm tra các tham chiếu trong GTFS và đối chiếu CSA/RAPTOR với Dijkstra trên đồ thị mở rộng theo thời gian.
- **Kiểm thử theo phương tiện:** Mỗi hồ sơ chỉ chứa cạnh hợp lệ; kiểm tra riêng quyền đi bộ, xe máy, ô tô, chiều đường, cổng và đường bị hạn chế.
- **Kiểm thử tiêu chí:** Với cùng phương tiện, so sánh riêng tuyến ngắn nhất và nhanh nhất; kiểm tra đơn vị và giả định tốc độ.
- **Kiểm thử tích hợp:** Lược đồ API, tọa độ không hợp lệ, điểm đến không thể tới, khu vực hạn chế và quyền tiếp cận theo hồ sơ phương tiện.
- **Khả năng tái lập:** Bộ truy vấn có tính xác định và kết quả đo kiểm ở định dạng máy có thể đọc.

## 12. Cấu trúc thư mục dự kiến

Cấu trúc dưới đây là định hướng ban đầu và có thể được điều chỉnh khi bắt đầu triển khai.

```text
HolaRoute/
├── README.md
├── docs/
│   ├── de-cuong-giai-doan-1.md
│   ├── dinh-tuyen-da-phuong-tien.md
│   ├── NGUON_DU_LIEU_VA_TECH_STACK.md
│   ├── khao-sat-ban-do-hoa-lac.md
│   └── ke-hoach/             # Phase 0–10, nguồn chuẩn yêu cầu/phạm vi
├── data/
│   ├── raw/                 # dữ liệu tải về; thông thường không commit
│   ├── processed/           # dữ liệu đồ thị đã xử lý; thông thường không commit
│   └── manifests/
├── engine/
│   ├── graph/
│   ├── shortest_path/
│   ├── preprocessing/
│   ├── time_dependent/
│   └── transit/
├── api/
├── web/
├── benchmarks/
├── tests/
└── scripts/
```

## 13. Sử dụng dữ liệu có trách nhiệm

- Ghi công OpenStreetMap hiển thị rõ ràng khi sử dụng dữ liệu OSM trên bản đồ.
- Tuân thủ ODbL và các điều khoản giấy phép/quy định phân phối của từng nguồn dữ liệu.
- Không đưa dữ liệu thô hoặc dữ liệu đã sinh có dung lượng lớn vào Git nếu chưa phù hợp; ưu tiên tài liệu hóa quy trình tải và tạo dữ liệu.
- Không trình bày thời gian di chuyển ước tính hoặc kết quả định tuyến thử nghiệm như chỉ dẫn dẫn đường có tính chính thức.
- Ghi rõ dữ liệu tổng hợp, dữ liệu đã chỉnh sửa thủ công hoặc dữ liệu chưa đầy đủ; không trình bày chúng như dữ liệu nguồn nguyên bản.

## 14. Tài liệu tham khảo

1. **Tài liệu học phần:** *DANH SÁCH BÀI TẬP LỚN.pdf*, học phần Toán rời rạc, Trường Đại học Việt Nhật – ĐHQGHN — Đề tài 18, trang in 40–41.
2. **OpenStreetMap:** https://www.openstreetmap.org/
3. **OSMnx:** https://osmnx.readthedocs.io/
4. **DIMACS 9th Implementation Challenge:** https://www.diag.uniroma1.it/challenge9/
5. **OSRM:** https://project-osrm.org/
6. **Tài liệu GTFS:** https://gtfs.org/documentation/overview/
7. Geisberger và cộng sự (2008), *Contraction Hierarchies: Faster and Simpler Hierarchical Routing in Road Networks*.
8. Delling, Pajor và Werneck (2015), *Round-Based Public Transit Routing*.
9. Dibbelt và cộng sự (2018), *Connection Scan Algorithm*.
10. Yen (1971), *Finding the K Shortest Loopless Paths in a Network*.

---

**HolaRoute hướng đến việc làm cho thuật toán có thể quan sát và kiểm chứng:** bản đồ là giao diện tương tác, còn mô hình đồ thị, chứng minh tính đúng đắn và đánh giá hiệu năng có thể tái lập mới là trọng tâm của dự án.
