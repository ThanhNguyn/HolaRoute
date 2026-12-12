# Kế hoạch và nhật ký triển khai HolaRoute

> **Mục đích:** Đây là tài liệu theo dõi công việc dài hạn của dự án. Mỗi khi hoàn thành một việc, phải cập nhật trạng thái và nhật ký ở cuối tài liệu để tiến độ không bị thất lạc giữa các cuộc trò chuyện hoặc khi chuyển giao cho tác nhân lập trình.
>
> **Ngày khởi tạo:** 11/12/2026  
> **Nhánh theo dõi:** `plan/phase1-data-survey`  
> **Phạm vi nghiên cứu:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Trạng thái hiện tại:** Đang chuẩn bị khảo sát dữ liệu; chưa có kết quả kiểm kê GIS hoàn chỉnh.

## 1. Quyết định đã chốt

Các quyết định dưới đây là cơ sở làm việc. Chỉ thay đổi khi có lý do và phải ghi vào mục “Nhật ký quyết định”.

| Mã | Quyết định | Trạng thái |
|---|---|---|
| D-01 | Phạm vi khảo sát là **toàn khu đô thị ĐHQGHN tại Hòa Lạc**, không thu hẹp thành một vài tòa nhà hoặc một cụm trường. | Đã chốt |
| D-02 | Ranh giới nghiên cứu chính hướng tới khu đất ĐHQGHN khoảng 1.000 ha. Không tự động gộp khu tái định cư 113,7 ha vào mạng đường nội khu; các đường kết nối bên ngoài chỉ đưa vào khi cần để giữ lối ra/vào. | Đã chốt về phạm vi; hình học còn phải xác minh |
| D-03 | Bản đồ đô thị trên cổng VNU là nguồn tham chiếu cho **hiện trạng được VNU công bố**. Cần ghi ngày truy cập và kiểm tra thêm tình trạng thực tế của các đường, cổng và điểm đến. | Đã chốt |
| D-04 | Bản vẽ điều chỉnh quy hoạch ghi năm 2019 là lớp **quy hoạch/định hướng**, không phải bằng chứng đường đã xây dựng hoặc được phép lưu thông. | Đã chốt |
| D-05 | Phiên bản đầu ưu tiên hai chế độ: **đi bộ** và **xe máy**, nhưng chỉ bật chế độ nào khi dữ liệu quyền tiếp cận đủ tin cậy. | Đã chốt |
| D-06 | Phương tiện và tiêu chí tối ưu là hai lựa chọn độc lập: **ngắn nhất** hoặc **nhanh nhất**. | Đã chốt |
| D-07 | Ô tô, xe đạp và xe buýt là phần mở rộng có điều kiện. Xe buýt chỉ triển khai định tuyến khi tìm được dữ liệu tuyến, điểm dừng và lịch trình đủ tin cậy. | Đã chốt |

## 2. Quy tắc chống sai dữ liệu

1. Không tự vẽ hoặc đoán tọa độ, ranh giới, đường, cổng, lối đi, POI hay tuyến xe buýt.
2. Mọi kết luận về dữ liệu phải có nguồn, ngày truy cập, phạm vi và cách kiểm tra.
3. Phải lưu nguyên trạng các thẻ OSM trước khi suy ra quyền đi lại. Không xóa thẻ gốc khi chuẩn hóa.
4. Không mặc định thiếu thẻ nghĩa là được phép đi. Dữ liệu mơ hồ phải mang trạng thái `unknown` hoặc `needs_review`.
5. Không cho đồ thị định tuyến đi qua đường quy hoạch, đường đang thi công hoặc lối bị hạn chế nếu chưa có bằng chứng mở lưu thông.
6. Phân biệt rõ: “có trên OSM”, “có trên bản đồ VNU”, “được nguồn độc lập xác nhận”, và “đã kiểm chứng tại thực địa”. Bốn trạng thái này không tương đương.
7. Số liệu về số đường, chiều dài, số nút, số POI và độ bao phủ chỉ được công bố sau khi có dữ liệu đầu vào và quy trình tính có thể lặp lại.

## 3. Bảng tiến độ tổng thể

| Mã | Công việc | Trạng thái | Điều kiện hoàn thành |
|---|---|---|---|
| P1-01 | Chốt phạm vi khảo sát | **Hoàn thành** | Đã thống nhất toàn khu đô thị ĐHQGHN Hòa Lạc |
| P1-02 | Xác định và lưu đa giác ranh giới GIS | Chưa làm | Có GeoJSON kèm nguồn, ngày lấy, hệ tọa độ và ghi chú sai số |
| P1-03 | Thu thập bản chụp dữ liệu OSM | Đang chờ thực hiện | Có dữ liệu truy xuất được, thời điểm chụp và truy vấn/script tái lập |
| P1-04 | Trích xuất mạng đường, rào chắn và POI | Chưa làm | Có dữ liệu đã chuẩn hóa nhưng vẫn giữ thẻ OSM gốc |
| P1-05 | Đối chiếu với bản đồ hiện trạng VNU | Chưa làm | Có bảng sai khác; từng đối tượng có nguồn và trạng thái xác minh |
| P1-06 | Kiểm tra quyền tiếp cận theo phương tiện | Chưa làm | Có quy tắc phân loại đi bộ/xe máy và danh sách trường hợp chưa rõ |
| P1-07 | Kiểm tra cấu trúc liên thông của đồ thị | Chưa làm | Có thống kê thành phần liên thông, điểm đứt gãy và lý do |
| P1-08 | Chốt danh sách điểm đến và lối vào quan trọng | Chưa làm | POI có mã, tên, hình học, nguồn và trạng thái xác minh |
| P1-09 | Báo cáo đánh giá dữ liệu và quyết định Go/No-Go | Chưa làm | Báo cáo đủ bằng chứng để quyết định bắt đầu xây dựng bộ định tuyến |

**Lưu ý trạng thái:** Đã chốt phạm vi không có nghĩa là đã tạo xong tệp ranh giới. Đã tìm thấy đối tượng OSM tiềm năng cũng không có nghĩa là đã tải và xác minh được hình học.

## 4. Kế hoạch thực hiện giai đoạn 1

### P1-A — Chốt ranh giới GIS

**Việc cần làm**
- Kiểm tra đối tượng OSM được ghi nhận trong tài liệu khảo sát: [way/923220611](https://www.openstreetmap.org/way/923220611). Đây mới là đối tượng ứng viên, cần lấy hình học và xác minh loại đối tượng, tính khép kín, phạm vi và thẻ.
- Tìm nguồn ranh giới chính thức hoặc dữ liệu GIS của ĐHQGHN nếu công khai.
- Đối chiếu ranh giới với bản đồ hiện trạng VNU và bản vẽ quy hoạch; không lấy bản đồ quy hoạch thay cho ranh giới hiện trạng nếu không có xác nhận.
- Xác định vùng đệm bên ngoài sau khi biết chính xác các lối ra/vào và kết nối với đường công cộng.

**Đầu ra**
- `data/boundary/hoa-lac-study-area.geojson`
- `docs/evidence/boundary-sources.md`

**Điều kiện hoàn thành**
- Đa giác hợp lệ, có hệ tọa độ, nguồn và ngày thu thập.
- Nêu rõ phần nào là ranh giới chính, phần nào là vùng đệm.
- Ghi rõ mọi chỗ còn bất định; không thay bằng tọa độ tự ước lượng.

### P1-B — Thu thập bản chụp OSM

**Nguồn dự kiến**
- Overpass API để truy vấn theo ranh giới khi dịch vụ hoạt động ổn định.
- Geofabrik hoặc nguồn trích xuất OSM tương đương để lấy dữ liệu nền rồi cắt theo đa giác nếu Overpass quá tải.

**Lớp cần thu thập**
- Các way có `highway=*), kể cả `footway`, `path`, `pedestrian`, `steps`, `service`, `residential` và các loại đường liên quan.
- Node/way có `barrier=*), cổng, chốt, lối vào và điểm giao cắt.
- Các đối tượng POI, tòa nhà và lối vào có giá trị với việc định tuyến.
- Các thẻ gốc, mã đối tượng OSM và hình học.

**Đầu ra**
- Dữ liệu gốc lưu ngoài Git hoặc trong kho lưu trữ dữ liệu phù hợp.
- `data/metadata/osm-snapshot.json` ghi nguồn, thời điểm, truy vấn, phiên bản hoặc dấu thời gian dữ liệu, vùng cắt và mã băm tệp.
- `scripts/fetch_osm.py` hoặc truy vấn Overpass có thể chạy lại.

Không commit PBF lớn hoặc dữ liệu thô dung lượng lớn vào Git thông thường.

### P1-C — Kiểm kê thẻ và quyền tiếp cận

Giữ nguyên các thẻ, tối thiểu kiểm tra:

- Hình học và phân loại: `highway`, `name`, `surface`, `smoothness`, `width`, `lit`, `incline`, `tracktype`.
- Quyền tiếp cận: `access`, `foot`, `vehicle`, `motor_vehicle`, `motorcycle`, `bicycle`, `access:conditional` và các thẻ quyền tiếp cận có điều kiện liên quan.
- Chiều lưu thông: `oneway` và các thẻ một chiều riêng theo phương tiện nếu có.
- Vật cản và trạng thái: `barrier`, `entrance`, `construction`, `proposed`, `access=no/private/destination`.
- Kết cấu đặc biệt: `bridge`, `tunnel`, `layer`, `ford`, `steps`.

Bảng kiểm kê dự kiến có các trường: `osm_type`, `osm_id`, `geometry`, `highway`, `raw_tags`, `length_m`, `foot_status`, `motorcycle_status`, `oneway_status`, `verification_status`, `evidence`, `review_note`.

Các trạng thái suy luận quyền đi lại nên gồm `allowed`, `prohibited`, `conditional`, `unknown`. Mỗi kết quả phải kèm lý do và thẻ đã dùng để suy luận.

**Không suy ra rằng `motor_vehicle=yes` luôn giải quyết được mọi trường hợp xe máy; phải xét thứ tự ưu tiên và ngoại lệ của các thẻ cụ thể.** Trường hợp mơ hồ đưa vào danh sách cần rà soát.

### P1-D — Đối chiếu bản đồ VNU và bằng chứng hiện trạng

Nguồn hiện trạng chính: [Bản đồ đô thị ĐHQGHN tại Hòa Lạc](https://vnu.edu.vn/co-so-hoa-lac/hoc-tap-tai-co-so-hoa-lac/ban-do-do-thi-dhqghn-tai-hoa-lac).

Nguồn quy hoạch tham khảo: [Giới thiệu dự án và bản đồ quy hoạch của VNU](https://vnu.edu.vn/co-so-hoa-lac/gioi-thieu-ve-du-an).

Với mỗi đoạn đường, cổng, lối đi hoặc POI, ghi một trong các trạng thái:
- `osm_only`: có trên OSM nhưng chưa thấy bằng chứng độc lập khác.
- `vnu_current_map`: xuất hiện trên bản đồ hiện trạng VNU nhưng chưa kiểm tra ngoài thực tế.
- `independently_verified`: được nguồn hiện trạng độc lập xác nhận.
- `field_verified`: đã kiểm tra trực tiếp tại thực địa, có ngày và người kiểm tra.
- `planned_2019`: chỉ được nhận diện từ bản vẽ quy hoạch ghi năm 2019.
- `unknown`: chưa đủ bằng chứng để phân loại.

Không dùng `planned_2019` làm cạnh định tuyến hiện tại.

### P1-E — Kiểm tra cấu trúc đồ thị và khả năng định tuyến

Sau khi có dữ liệu đã phân loại:
- Tạo đồ thị đi bộ và đồ thị xe máy riêng.
- Kiểm tra các đoạn đường không nối vào mạng, các giao lộ bị tách sai và các lối vào thiếu kết nối.
- Tính thành phần liên thông theo từng phương tiện; ghi nhận nguyên nhân của từng cụm bị tách.
- Chạy thử giữa các POI đã xác minh, nhưng không tự đặt tọa độ cho điểm thử.
- Phân biệt lỗi dữ liệu, hạn chế tiếp cận hợp lệ và lỗi xử lý hình học.

**Đầu ra**
- `data/derived/roads-inventory.csv`
- `data/derived/pois-inventory.csv`
- `docs/reports/hoa-lac-data-audit.md`
- `docs/reports/routing-coverage.md`

### P1-F — Đánh giá Go/No-Go

Chỉ chuyển sang xây dựng bộ định tuyến khi:
- Ranh giới và dữ liệu có nguồn gốc, thời điểm thu thập rõ ràng.
- Các POI và lối vào cốt lõi đã có vị trí đủ tin cậy để thử nghiệm.
- Mạng đường đã được kiểm tra hình học và lỗi kết nối nghiêm trọng đã được hiểu.
- Quyền tiếp cận đi bộ và xe máy không bị suy đoán ở các đoạn quyết định tuyến.
- Các tuyến thử nghiệm không đi qua đường quy hoạch, đoạn chưa xác minh hoặc cổng chưa rõ trạng thái.
- Báo cáo nêu rõ giới hạn còn lại và các vùng/chế độ chưa thể hỗ trợ.

Không đặt ngưỡng phần trăm bao phủ tùy ý trước khi có dữ liệu tham chiếu đáng tin cậy. Nếu dữ liệu xe máy chưa đủ thì có thể quyết định chỉ triển khai đi bộ trước, thay vì hạ tiêu chuẩn xác minh.

## 5. Phân công: ai làm việc gì?

| Vai trò | Nhiệm vụ phù hợp |
|---|---|
| Trợ lý nghiên cứu | Tìm nguồn chính thức, truy vấn OSM, xây dựng phương pháp thu thập, đối chiếu dữ liệu có thể kiểm tra trực tuyến, cập nhật báo cáo và tài liệu này. |
| Người thực hiện dự án | Xác nhận những điều không thể biết chắc từ dữ liệu trực tuyến: tình trạng cổng tại thời điểm sử dụng, đường có cho xe máy đi thực tế không, các điểm đến hoặc lối đi bị thiếu. Không cần tự làm phần GIS nếu không muốn. |
| Tác nhân lập trình | Chỉ nhận việc code có phạm vi và tiêu chí kiểm thử rõ: viết bộ tải dữ liệu, chuẩn hóa dữ liệu, kiểm tra topology, xây dựng đồ thị và thuật toán. Không giao tác nhân tự bịa dữ liệu hoặc tự quyết định quyền tiếp cận. |

**Phân công mặc định:** Trợ lý làm khảo sát và ghi chép trước; người dùng chỉ được hỏi khi xuất hiện câu hỏi thực địa thiết yếu; tác nhân lập trình bắt đầu sau khi có dữ liệu đầu vào và tiêu chí nghiệm thu. Không cần người dùng tự triển khai toàn bộ kế hoạch.

## 6. Cấu trúc thư mục dự kiến

```text
docs/
  KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md
  khao-sat-ban-do-hoa-lac.md
  dinh-tuyen-da-phuong-tien.md
  evidence/
    boundary-sources.md
  reports/
    hoa-lac-data-audit.md
    routing-coverage.md
data/
  boundary/
    hoa-lac-study-area.geojson
  metadata/
    osm-snapshot.json
  derived/
    roads-inventory.csv
    pois-inventory.csv
scripts/
  fetch_osm.py
  process_osm.py
  audit_graph.py
```

Dữ liệu thô lớn không đưa vào Git thông thường. Nếu cần lưu lâu dài, dùng kho dữ liệu hoặc bản phát hành phù hợp và ghi mã băm trong tệp siêu dữ liệu.

## 7. Việc tiếp theo — danh sách hành động

- [ ] Xác minh hình học và thẻ của OSM `way/923220611`.
- [ ] Kiểm tra xem VNU hoặc cơ quan liên quan có cung cấp ranh giới GIS chính thức hay không.
- [ ] Chọn và ghi nhận phương pháp tạo `hoa-lac-study-area.geojson`.
- [ ] Lấy bản chụp OSM theo ranh giới và ghi dấu thời gian.
- [ ] Trích xuất đường, vật cản, điểm vào và POI.
- [ ] Lập kiểm kê quyền đi bộ và xe máy.
- [ ] Đối chiếu các khác biệt quan trọng với bản đồ hiện trạng VNU.
- [ ] Kiểm tra liên thông theo từng phương tiện.
- [ ] Viết báo cáo và ra quyết định Go/No-Go.

## 8. Nhật ký tiến độ

| Ngày | Thay đổi | Kết quả |
|---|---|---|
| 11/12/2026 | Tạo nhánh `plan/phase1-data-survey` từ `main`. | Có nhánh riêng để lập kế hoạch; không sửa trực tiếp `main`. |
| 11/12/2026 | Ghi tài liệu kế hoạch và bảng tiến độ. | Đã lưu quyết định, đầu việc, tiêu chí hoàn thành và phân công. |
| 11/12/2026 | Kiểm tra tài liệu hiện có trong kho mã nguồn. | Đã có đặc tả định tuyến và ghi chú khảo sát sơ bộ; chưa có đa giác GIS và chưa có bản chụp OSM đã xác minh. |

### Cách cập nhật tài liệu này

- Khi bắt đầu một việc: chuyển trạng thái sang “Đang làm”, ghi người phụ trách nếu cần.
- Khi hoàn thành: đánh dấu hoàn thành, thêm đường dẫn tới tệp/commit/báo cáo làm bằng chứng.
- Khi gặp trở ngại: ghi rõ lỗi, nguồn đã thử và bước thay thế; không đánh dấu hoàn thành chỉ vì đã lập kế hoạch.
- Sau mỗi phiên làm việc: cập nhật bảng tiến độ và thêm một dòng nhật ký.
- Khi giao cho tác nhân lập trình: giao đúng một nhóm đầu việc đã có đầu vào, đầu ra và tiêu chí nghiệm thu. Yêu cầu tác nhân cập nhật tài liệu này trong cùng nhánh hoặc PR của nó.
