# HolaRoute

**Hệ thống tìm đường và tối ưu hóa lộ trình thông minh cho khuôn viên VNU Hòa Lạc**

HolaRoute là dự án định tuyến dựa trên lý thuyết đồ thị, được xây dựng theo định hướng của **Đề tài 18 – ViRoute: Tìm đường đô thị trên dữ liệu OpenStreetMap** trong học phần Toán rời rạc tại Trường Đại học Việt Nhật – ĐHQGHN.

Dự án lấy **khuôn viên VNU Hòa Lạc làm khu vực trình diễn và thử nghiệm tương tác chính**, đồng thời sử dụng dữ liệu mạng lưới đường quy mô thành phố và các bộ dữ liệu chuẩn để đánh giá thuật toán.

> **Trạng thái dự án:** Giai đoạn khởi tạo và đặc tả. Mức độ bao phủ dữ liệu, các thuật toán định tuyến và kết quả đo kiểm chưa được xác minh hoặc triển khai trong kho mã nguồn này.

<p align="center">
  <strong>Dữ liệu bản đồ → Đồ thị có hướng có trọng số → Thuật toán định tuyến → Trực quan hóa lộ trình</strong>
</p>

## 1. Mục tiêu dự án

HolaRoute hướng đến việc chuyển các khái niệm cốt lõi của lý thuyết đồ thị thành một hệ thống tìm đường có thể sử dụng và quan sát trực tiếp trên bản đồ.

- Mô hình hóa mạng lưới đường bộ và đường đi bộ thực tế thành đồ thị có hướng, có trọng số.
- Tìm đường giữa hai điểm được chọn trên bản đồ hoặc nhập qua tìm kiếm địa chỉ.
- So sánh các thuật toán tìm đường ngắn nhất cơ bản với các thuật toán tăng tốc dựa trên tiền xử lý.
- Hỗ trợ nhiều loại phương tiện, khu vực hạn chế, hồ sơ giao thông theo giờ khởi hành, các tuyến đường thay thế và hành trình giao thông công cộng.
- Trực quan hóa các đỉnh đã được thuật toán duyệt; đánh giá tính đúng đắn, thời gian tiền xử lý, độ trễ truy vấn và khối lượng tìm kiếm.

Khu vực địa lý được ưu tiên trong giai đoạn đầu là **khuôn viên VNU Hòa Lạc**. Đây là phạm vi phù hợp để kiểm tra tương tác bản đồ và quá trình xây dựng đồ thị. Tuy nhiên, dữ liệu khuôn viên không thay thế được các bộ dữ liệu Hà Nội/TP. Hồ Chí Minh và DIMACS quy mô lớn trong yêu cầu đánh giá của đề tài.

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

## 3. Chiến lược khu vực và dữ liệu

### 3.1. Khu vực trình diễn chính: VNU Hòa Lạc

Trước khi triển khai thuật toán định tuyến hoặc hoàn thiện giao diện, cần kiểm tra mức độ bao phủ dữ liệu OpenStreetMap trong ranh giới khuôn viên đã chọn.

Việc kiểm tra cần xác định dữ liệu có đầy đủ và sử dụng được cho các thành phần sau hay không:

- Đường dành cho ô tô và thuộc tính xác định chiều lưu thông.
- Đường đi bộ, lối đi dành cho người đi bộ và các kết nối giữa chúng.
- Các giao lộ và tính liên thông của cấu trúc đồ thị.
- Tòa nhà, lối vào và các địa điểm quan tâm có liên quan.
- Các thuộc tính đường và quyền tiếp cận cần thiết để xây dựng hồ sơ cho từng loại phương tiện.

OpenStreetMap là nguồn dữ liệu chính cho hình học và thuộc tính của mạng lưới đường. Bản đồ khuôn viên, tài liệu quy hoạch tổng thể và thông tin giao thông nội bộ của VNU có thể được dùng làm tài liệu tham khảo bổ sung, nhưng không được tự ý thay thế cấu trúc kết nối trong OSM mà không ghi nhận nguồn và lý do chỉnh sửa.

**Lưu ý:** Không mặc định dữ liệu đã bao phủ đầy đủ. Các đoạn đường còn thiếu, lối đi bị đứt kết nối, lối vào hoặc thẻ dữ liệu không đầy đủ cần được ghi lại. Mọi đối tượng được bổ sung hoặc chỉnh sửa thủ công phải truy xuất được nguồn và phân biệt rõ với dữ liệu OSM gốc.

### 3.2. Dữ liệu đánh giá quy mô thành phố

Ngoài phần trình diễn tại khuôn viên, yêu cầu của đề tài cần các đồ thị lớn hơn để đo hiệu năng:

- Đồ thị OpenStreetMap của toàn thành phố **Hà Nội hoặc TP. Hồ Chí Minh**.
- Đồ thị đường bộ thuộc **DIMACS 9th Implementation Challenge**, quy mô khoảng **10^6 đỉnh**, ví dụ `USA-road-d.FLA`.

Các bộ dữ liệu này phục vụ đánh giá hiệu năng và thời gian tiền xử lý. Khuôn viên VNU Hòa Lạc vẫn là khu vực trình diễn chính của sản phẩm.

### 3.3. Giao thông công cộng

Mục tiêu là hỗ trợ hành trình kết hợp đi bộ và xe buýt bằng dữ liệu GTFS công khai. Trước tiên cần kiểm tra xem có nguồn GTFS mở phù hợp cho thành phố tại Việt Nam hay không. Nếu không có, đề tài cho phép sử dụng một thành phố khác có dữ liệu GTFS mở.

Có thể nghiên cứu sơ đồ tuyến xe buýt điện nội khu VNU hoặc các tài liệu giao thông của trường làm nguồn tham khảo bổ sung. Tuy nhiên, một sơ đồ tuyến không tự động trở thành bộ dữ liệu GTFS: cần số hóa và kiểm tra tọa độ điểm dừng, chuyến xe, giờ dừng, giờ khởi hành và quan hệ giữa các tuyến trước khi sử dụng cho định tuyến theo lịch trình.

### 3.4. Truy xuất nguồn gốc dữ liệu

Với mỗi bộ dữ liệu, cần lưu lại:

- Nguồn dữ liệu và ngày tải xuống/truy vấn.
- Phạm vi địa lý và ranh giới trích xuất.
- Giấy phép và yêu cầu ghi công nguồn.
- Các thẻ OSM và quy tắc lọc dùng để xây dựng từng hồ sơ phương tiện.
- Các bước tiền xử lý và thống kê đồ thị.
- Những phần còn thiếu, chỉnh sửa thủ công và giới hạn của dữ liệu.

Cần ghi công OpenStreetMap và tuân thủ các nghĩa vụ liên quan theo ODbL. Không đưa các tệp dữ liệu thô dung lượng lớn hoặc tệp đồ thị được sinh ra vào Git khi chưa xác định cách phân phối phù hợp; thay vào đó, cần mô tả quy trình tải và tiền xử lý có thể tái lập.

## 4. Mô hình toán học

Mô hình hóa mạng lưới đường thành đồ thị có hướng, có trọng số:

`G = (V, E, w)`

- `V`: tập đỉnh, biểu diễn các giao lộ hoặc trạng thái định tuyến.
- `E`: tập cung có hướng, biểu diễn các đoạn đường hoặc lối đi; chiều cung thể hiện quy định đường một chiều và hướng di chuyển được phép.
- `w(e)`: trọng số của cung, chẳng hạn độ dài hoặc thời gian di chuyển.

Với truy vấn `(s, t)`, cần tìm đường đi `P` tối thiểu hóa:

`w(P) = Σ(e ∈ P) w(e)`

Trong định tuyến phụ thuộc thời gian, thời gian đi trên cung là `w_e(θ)`, với `θ` là thời điểm khởi hành. Điều kiện FIFO được viết như sau:

`θ₁ ≤ θ₂  ⇒  θ₁ + w_e(θ₁) ≤ θ₂ + w_e(θ₂)`

Đối với giao thông công cộng, một kết nối được biểu diễn bởi điểm dừng đi, điểm dừng đến, giờ khởi hành và giờ đến thuộc một chuyến xe. Mục tiêu là tìm hành trình đến sớm nhất, có xét thời gian đi bộ và thời gian chuyển tuyến.

## 5. Yêu cầu chức năng

| Mã | Yêu cầu |
|---|---|
| F1 | Tải và tiền xử lý dữ liệu OSM của một quận hoặc thành phố; xây dựng danh sách kề có hướng và lưu dưới dạng nhị phân gọn. |
| F2 | Chọn điểm đi, điểm đến trên bản đồ hoặc tìm kiếm địa chỉ; hiển thị đường đi, độ dài và thời gian dự kiến. |
| F3 | Cho phép chọn phương tiện (ô tô, xe máy, đi bộ) với quy tắc tiếp cận và tốc độ khác nhau; hỗ trợ tránh một khu vực do người dùng khoanh vùng. |
| F4 | Trực quan hóa vùng đỉnh đã được duyệt bởi từng thuật toán để so sánh cách thức tìm kiếm. |
| F5 | Định tuyến theo giờ khởi hành với hồ sơ tốc độ thay đổi theo thời điểm, bao gồm giờ cao điểm. |
| F6 | Đề xuất `k` đường đi thay thế không lặp và lọc bỏ những tuyến gần như trùng nhau. |
| F7 | Hỗ trợ định tuyến đa phương thức đi bộ – xe buýt bằng dữ liệu GTFS công khai; hiển thị hành trình và các lần chuyển tuyến. |

## 6. Thuật toán và yêu cầu chứng minh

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

## 7. Tiêu chí nghiệm thu và đánh giá hiệu năng

Đây là các mục tiêu được nêu trong đề bài, **không phải kết quả mà kho mã nguồn đã đạt được**.

| Mã | Tiêu chí |
|---|---|
| N1 | Trên **10^4 truy vấn ngẫu nhiên**, mọi thuật toán phải trả về cùng độ dài đường đi với Dijkstra. Báo cáo thời gian truy vấn và số đỉnh đã duyệt. |
| N2 | Trên đồ thị OSM toàn thành phố (Hà Nội hoặc TP. Hồ Chí Minh) và đồ thị DIMACS cỡ khoảng **10^6 đỉnh**, thời gian tiền xử lý CH dưới **15 phút**, thời gian truy vấn trung vị dưới **5 ms**, và nhanh hơn Dijkstra một chiều ít nhất **100 lần**. Tài liệu đề bài lưu ý mục tiêu này cần lõi C++ hoặc Rust. |
| N3 | So sánh với OSRM trên cùng dữ liệu OSM về độ dài đường đi, thời gian truy vấn và thời gian tiền xử lý; giải thích khác biệt, chẳng hạn hồ sơ phương tiện và quy tắc cấm rẽ. |
| N4 | Trên **10^3 truy vấn GTFS**, kết quả CSA/RAPTOR phải trùng với Dijkstra trên đồ thị mở rộng theo thời gian. |

Báo cáo hiệu năng cần nêu rõ phần cứng, phiên bản trình biên dịch hoặc môi trường chạy, phiên bản dữ liệu, kích thước đồ thị, tham số tiền xử lý, cách tạo truy vấn, quy trình làm nóng và việc thời gian đo có bao gồm độ trễ API/mạng hay không. Không so sánh trực tiếp các số liệu đo trong điều kiện khác nhau nếu không giải thích sự khác biệt.

## 8. Kiến trúc hệ thống đề xuất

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
     ┌────────▼──────────────────▼──────────────────▼────────┐
     │       Dữ liệu OSM · tệp đồ thị · bộ dữ liệu GTFS        │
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

## 9. Lộ trình phát triển

### Giai đoạn 0 — Đánh giá tính khả thi của dữ liệu

- Xác định ranh giới khu vực nghiên cứu tại VNU Hòa Lạc.
- Truy vấn một vùng dữ liệu OSM nhỏ và kiểm tra thẻ dữ liệu, tính liên thông và mức độ bao phủ đường/lối đi.
- Ghi lại các phần thiếu và xác định phạm vi có thể trình diễn đáng tin cậy.
- Xác định nguồn dữ liệu OSM cấp thành phố, DIMACS và GTFS phục vụ đánh giá.

**Điều kiện hoàn thành:** Có báo cáo mức độ bao phủ dữ liệu và kế hoạch thu thập dữ liệu có thể tái lập.

### Giai đoạn 1 — Xây dựng đồ thị

- Phân tích các nút và tuyến đường OSM.
- Xây dựng cung có hướng, tính liên thông tại giao lộ và thuộc tính cạnh.
- Triển khai bộ lọc theo hồ sơ phương tiện và cơ chế lưu đồ thị nhị phân gọn.
- Bổ sung thống kê đồ thị và các bước kiểm tra dữ liệu.

**Điều kiện hoàn thành:** Có đồ thị khuôn viên đã được kiểm tra và tài liệu về nguồn gốc dữ liệu.

### Giai đoạn 2 — Định tuyến cơ bản và bản đồ tương tác

- Cài đặt Dijkstra và A*.
- Bổ sung tính toán độ dài/thời gian lộ trình và khôi phục đường đi.
- Xây dựng chức năng chọn điểm đi/đến và hiển thị đường đi trên bản đồ.
- Cung cấp thông tin các đỉnh đã duyệt để trực quan hóa.

**Điều kiện hoàn thành:** Có thể tìm đường trong khuôn viên một cách tái lập và có kiểm thử đối chiếu với phương án chuẩn.

### Giai đoạn 3 — Tăng tốc tìm đường ngắn nhất

- Cài đặt Dijkstra hai chiều và ALT với các điểm mốc.
- Xây dựng bước tiền xử lý và truy vấn Contraction Hierarchies.
- Đo thời gian tiền xử lý, độ trễ truy vấn và số đỉnh được duyệt.

**Điều kiện hoàn thành:** Kết quả đúng khớp với Dijkstra và có báo cáo đo kiểm.

### Giai đoạn 4 — Trọng số động và các tuyến thay thế

- Bổ sung hồ sơ theo giờ khởi hành và kiểm tra điều kiện FIFO.
- Cài đặt Yen để tìm `k` đường đi ngắn nhất không lặp.
- Bổ sung lọc độ tương đồng giữa các tuyến và chức năng tránh khu vực.

**Điều kiện hoàn thành:** Có kiểm thử cho các trường hợp biên của định tuyến phụ thuộc thời gian và tính đúng của các tuyến thay thế.

### Giai đoạn 5 — Định tuyến giao thông công cộng

- Phân tích và kiểm tra các bảng dữ liệu GTFS.
- Cài đặt CSA hoặc RAPTOR.
- Đối chiếu hành trình đến sớm nhất với phương án Dijkstra trên đồ thị mở rộng theo thời gian.

**Điều kiện hoàn thành:** Có kết quả truy vấn GTFS khớp với phương án đối chiếu và có trực quan hóa hành trình/chuyển tuyến.

### Giai đoạn 6 — Đánh giá quy mô và hoàn thiện sản phẩm

- Chạy bộ đo kiểm trên dữ liệu OSM toàn thành phố và DIMACS.
- So sánh với OSRM trên cùng bộ dữ liệu OSM.
- Tài liệu hóa phần cứng, phương pháp, kết quả và giới hạn.
- Hoàn thiện giao diện bản đồ và chuẩn bị nội dung trình diễn bài tập lớn.

**Điều kiện hoàn thành:** Các tiêu chí của đề tài được chứng minh bằng bằng chứng có thể tái lập hoặc được báo cáo rõ là chưa đạt, kèm nguyên nhân.

## 10. Chiến lược kiểm thử

- **Bất biến đồ thị:** Tham chiếu đỉnh/cạnh hợp lệ, đúng chiều di chuyển, trọng số tĩnh không âm, không tạo thành phần mất liên thông ngoài dự kiến do lỗi phân tích dữ liệu.
- **Tính đúng của thuật toán:** So sánh chi phí đường đi giữa Dijkstra, A*, Dijkstra hai chiều, ALT và CH trên cùng bộ truy vấn.
- **Kiểm thử heuristic:** Xác minh các giả định nhất quán/chấp nhận được của A* cho hồ sơ phương tiện và đơn vị đo đã chọn.
- **Kiểm thử phụ thuộc thời gian:** Kiểm tra hồ sơ FIFO và đưa vào trường hợp phản ví dụ cố ý không thỏa FIFO.
- **Đường đi thay thế:** Kiểm tra tính không lặp, tính hợp lệ của đường đi, thứ tự kết quả và bộ lọc độ tương đồng.
- **Kiểm thử giao thông công cộng:** Kiểm tra các tham chiếu trong GTFS và đối chiếu CSA/RAPTOR với Dijkstra trên đồ thị mở rộng theo thời gian.
- **Kiểm thử tích hợp:** Lược đồ API, tọa độ không hợp lệ, điểm đến không thể tới, khu vực hạn chế và quyền tiếp cận theo hồ sơ phương tiện.
- **Khả năng tái lập:** Bộ truy vấn có tính xác định và kết quả đo kiểm ở định dạng máy có thể đọc.

## 11. Cấu trúc thư mục dự kiến

Cấu trúc dưới đây là định hướng ban đầu và có thể được điều chỉnh khi bắt đầu triển khai.

```text
HolaRoute/
├── README.md
├── docs/
│   ├── project-scope.md
│   ├── data-sources.md
│   ├── graph-model.md
│   ├── algorithm-proofs/
│   └── benchmark-methodology.md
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

## 12. Sử dụng dữ liệu có trách nhiệm

- Ghi công OpenStreetMap hiển thị rõ ràng khi sử dụng dữ liệu OSM trên bản đồ.
- Tuân thủ ODbL và các điều khoản giấy phép/quy định phân phối của từng nguồn dữ liệu.
- Không đưa dữ liệu thô hoặc dữ liệu đã sinh có dung lượng lớn vào Git nếu chưa phù hợp; ưu tiên tài liệu hóa quy trình tải và tạo dữ liệu.
- Không trình bày thời gian di chuyển ước tính hoặc kết quả định tuyến thử nghiệm như chỉ dẫn dẫn đường có tính chính thức.
- Ghi rõ dữ liệu tổng hợp, dữ liệu đã chỉnh sửa thủ công hoặc dữ liệu chưa đầy đủ; không trình bày chúng như dữ liệu nguồn nguyên bản.

## 13. Tài liệu tham khảo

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
