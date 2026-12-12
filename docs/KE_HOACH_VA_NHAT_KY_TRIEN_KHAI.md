# Kế hoạch tổng thể và nhật ký triển khai HolaRoute

> **Mục đích:** Tài liệu điều phối toàn bộ dự án từ khảo sát dữ liệu đến sản phẩm chạy được, kiểm thử, đánh giá và bàn giao. Đây là nguồn theo dõi tiến độ chính; sau mỗi phiên làm việc phải cập nhật trạng thái, bằng chứng và nhật ký tại đây.
>
> **Ngày cập nhật:** 11/12/2026  
> **Nhánh kế hoạch:** `plan/project-roadmap`  
> **Nhánh gốc:** `main`  
> **Phạm vi địa lý:** Toàn khu đô thị ĐHQGHN tại Hòa Lạc  
> **Trạng thái hiện tại:** Phase 0 đã khởi tạo; Phase 1 đang chờ hoàn tất khảo sát và kiểm chứng dữ liệu. Chưa có bộ dữ liệu GIS hoàn chỉnh hoặc bộ định tuyến chạy được.

---

## 1. Tầm nhìn và kết quả cần đạt

HolaRoute là ứng dụng web tìm đường trên bản đồ, dùng lý thuyết đồ thị để mô hình hóa mạng lưới giao thông tại khu đô thị ĐHQGHN ở Hòa Lạc. Hệ thống phải phân biệt được mạng đường theo phương tiện, quyền tiếp cận và chiều lưu thông; không chỉ vẽ một đường nối hai điểm.

**Sản phẩm mục tiêu của phiên bản đầu:**
- Chọn điểm đi và điểm đến trên bản đồ hoặc từ danh sách địa điểm đã xác minh.
- Chọn phương tiện độc lập với tiêu chí tối ưu.
- Hai phương tiện ưu tiên: đi bộ và xe máy; chỉ bật phương tiện khi dữ liệu vùng đó đủ tin cậy.
- Hai tiêu chí: ngắn nhất và nhanh nhất.
- Trả về tuyến đường, khoảng cách, thời gian ước tính, hướng dẫn từng chặng và cảnh báo về dữ liệu chưa chắc chắn.
- Cho phép xem căn cứ dữ liệu và lý do một đoạn đường được dùng hoặc bị loại khỏi tuyến.
- Có bộ kiểm thử tính đúng đắn và báo cáo đánh giá hiệu năng của thuật toán.

**Ngoài phạm vi cam kết của phiên bản đầu:** giao thông thời gian thực, dự báo ùn tắc, chỉ đường xe buýt theo thời gian biểu, chỉ đường ô tô/xe đạp trên toàn khu vực. Những chức năng này chỉ được mở khi có dữ liệu đủ tốt và được đưa vào một phase mở rộng riêng.

## 2. Các quyết định đã chốt

| Mã | Quyết định | Trạng thái |
|---|---|---|
| D-01 | Phạm vi nghiên cứu là **toàn khu đô thị ĐHQGHN tại Hòa Lạc**, không thu hẹp thành một vài tòa nhà hoặc một cụm trường. | Đã chốt |
| D-02 | Ranh giới nghiên cứu chính hướng tới khu đất ĐHQGHN khoảng 1.000 ha. Không tự động gộp khu tái định cư 113,7 ha vào mạng đường nội khu; chỉ bổ sung kết nối ngoài ranh giới khi cần cho lối ra/vào. | Đã chốt về phạm vi; hình học còn phải xác minh |
| D-03 | Bản đồ đô thị trên cổng VNU là nguồn tham chiếu cho **hiện trạng được VNU công bố**; vẫn cần kiểm tra ngày cập nhật và xác minh những đối tượng quan trọng. | Đã chốt |
| D-04 | Bản vẽ điều chỉnh quy hoạch ghi năm 2019 là lớp **quy hoạch/định hướng**, không phải bằng chứng đường đã xây dựng hoặc được phép lưu thông. | Đã chốt |
| D-05 | Phiên bản đầu ưu tiên **đi bộ** và **xe máy**, nhưng chỉ bật chế độ nào khi dữ liệu quyền tiếp cận đủ tin cậy. | Đã chốt |
| D-06 | Phương tiện và tiêu chí tối ưu là hai lựa chọn độc lập: **ngắn nhất** hoặc **nhanh nhất**. | Đã chốt |
| D-07 | Ô tô, xe đạp và xe buýt là phần mở rộng có điều kiện. Xe buýt cần dữ liệu tuyến, điểm dừng và lịch trình đáng tin cậy. | Đã chốt |
| D-08 | Dữ liệu OSM phải giữ thẻ gốc và nguồn gốc; mọi chỉnh sửa/bổ sung thủ công phải được đánh dấu riêng. | Đã chốt |
| D-09 | Chưa chọn thuật toán tăng tốc hoặc ngưỡng hiệu năng cuối cùng trước khi có dữ liệu và kết quả đo. | Đã chốt |

## 3. Nguyên tắc triển khai không được phá vỡ

1. **Không đoán dữ liệu địa lý.** Không tự vẽ tọa độ, ranh giới, đường, cổng, lối đi, POI hoặc tuyến xe buýt.
2. Mọi kết luận dữ liệu phải có nguồn, ngày truy cập, phạm vi và phương pháp kiểm tra.
3. Phân biệt rõ dữ liệu OSM, bản đồ hiện trạng VNU, nguồn độc lập và xác minh thực địa. Chúng không tương đương.
4. Không dùng đường trong quy hoạch 2019 làm đường hiện hữu nếu chưa có bằng chứng hiện trạng độc lập.
5. Không mặc định thiếu thẻ OSM nghĩa là được phép đi. Trạng thái mơ hồ phải là `unknown` hoặc `needs_review`.
6. Giữ thẻ OSM gốc bên cạnh mọi kết quả chuẩn hóa/suy luận quyền tiếp cận.
7. “Nhanh nhất” chỉ là thời gian **ước tính theo mô hình tốc độ đã công bố**, không được quảng cáo là thời gian thực khi chưa có dữ liệu giao thông trực tiếp.
8. Không triển khai tính năng chỉ để có giao diện. Mọi chức năng cần có dữ liệu, kiểm thử và tiêu chí nghiệm thu.
9. Không giao agent quyền tự quyết định những dữ kiện thực địa như cổng đang mở hay đường có cho xe máy đi.
10. Không đánh dấu phase hoàn thành chỉ vì đã viết code; phải có đầu ra và bằng chứng theo tiêu chí nghiệm thu.

## 4. Bản đồ lộ trình tổng thể

| Phase | Tên | Mục đích | Trạng thái |
|---|---|---|---|
| 0 | Khởi tạo và chốt yêu cầu | Chốt đề tài, phạm vi, yêu cầu, nguyên tắc và cấu trúc kho mã nguồn | Đã khởi tạo; cần rà soát |
| 1 | Khảo sát và xác minh dữ liệu Hòa Lạc | Xác định ranh giới, nguồn dữ liệu, độ bao phủ, quyền tiếp cận và tính khả thi | **Đang chờ thực hiện** |
| 2 | Xây dựng pipeline dữ liệu GIS | Tải, lưu phiên bản, làm sạch, chuẩn hóa và tái lập dữ liệu | Chưa bắt đầu |
| 3 | Xây dựng mô hình đồ thị đa phương tiện | Chuyển dữ liệu GIS thành đồ thị có hướng, lọc theo phương tiện và gán trọng số | Chưa bắt đầu |
| 4 | Phát triển và đánh giá thuật toán tìm đường | Xây dựng thuật toán cơ sở, thuật toán tăng tốc và kiểm chứng kết quả | Chưa bắt đầu |
| 5 | Xây dựng dịch vụ định tuyến | Đóng gói bộ máy định tuyến thành API ổn định | Chưa bắt đầu |
| 6 | Xây dựng giao diện bản đồ | Làm giao diện chọn điểm, phương tiện, tiêu chí và hiển thị tuyến | Chưa bắt đầu |
| 7 | Tích hợp và kiểm thử toàn hệ thống | Kiểm tra luồng người dùng, dữ liệu, API, giao diện và các trường hợp lỗi | Chưa bắt đầu |
| 8 | Đánh giá thực nghiệm và hoàn thiện học thuật | Đo hiệu năng, phân tích kết quả và hoàn thiện báo cáo môn học | Chưa bắt đầu |
| 9 | Đóng gói, triển khai và trình diễn | Tạo bản chạy ổn định, hướng dẫn, dữ liệu mẫu và kịch bản demo | Chưa bắt đầu |
| 10 | Mở rộng sau phiên bản đầu | Xem xét ô tô, xe đạp, xe buýt và dữ liệu giao thông động | Để sau; không chặn bản đầu |

**Thứ tự phụ thuộc chính:** Phase 0 → 1 → 2 → 3 → 4 → 5 và 6 → 7 → 8 → 9. Phase 5 và Phase 6 có thể phát triển song song sau khi hợp đồng API được chốt. Phase 10 không nằm trên đường găng của phiên bản đầu.

---

# PHẦN I — KẾ HOẠCH CHI TIẾT THEO PHASE

## Phase 0 — Khởi tạo và chốt yêu cầu

<badge color="success">Đã khởi tạo</badge>

### Mục tiêu
Biến ý tưởng đề tài thành yêu cầu có thể thực hiện và nghiệm thu; ngăn việc code trước khi hiểu đúng phạm vi và tiêu chí học thuật.

### 0.1. Chốt bài toán và phạm vi
- [x] Chọn tên dự án HolaRoute.
- [x] Chọn phạm vi địa lý: toàn khu đô thị ĐHQGHN tại Hòa Lạc.
- [x] Chọn định hướng định tuyến đa phương tiện.
- [x] Chốt phiên bản đầu ưu tiên đi bộ và xe máy.
- [x] Tách lựa chọn phương tiện khỏi tiêu chí ngắn nhất/nhanh nhất.
- [ ] Đối chiếu lại toàn bộ yêu cầu với đề bài và rubric chính thức của giảng viên.
- [ ] Chuyển các yêu cầu bắt buộc của môn học thành danh sách tiêu chí nghiệm thu riêng.

### 0.2. Chốt nguyên tắc dữ liệu và nghiên cứu
- [x] Phân biệt bản đồ hiện trạng VNU và bản đồ quy hoạch 2019.
- [x] Xác định OSM là nguồn hình học và thuộc tính đường chính cần kiểm tra.
- [x] Quy định không tự suy diễn quyền tiếp cận.
- [ ] Chốt chính sách ghi nguồn, phiên bản dữ liệu và lưu dữ liệu thô.
- [ ] Xác định các trường hợp cần hỏi người dùng để xác minh thực địa.

### 0.3. Chuẩn bị kho mã nguồn
- [x] Tạo repo `ThanhNguyn/HolaRoute`.
- [x] Có README mô tả mục tiêu và phạm vi.
- [x] Có tài liệu đặc tả định tuyến đa phương tiện.
- [x] Có tài liệu khảo sát sơ bộ bản đồ Hòa Lạc.
- [ ] Chốt cấu trúc thư mục sau khi thống nhất kiến trúc.
- [ ] Bổ sung quy tắc nhánh, PR, kiểm tra tự động và mẫu báo cáo lỗi.

### Đầu ra
- `README.md`
- `docs/dinh-tuyen-da-phuong-tien.md`
- `docs/khao-sat-ban-do-hoa-lac.md`
- `docs/KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md` (tài liệu này)

### Tiêu chí hoàn thành Phase 0
- Đề bài chính thức đã được đối chiếu, yêu cầu bắt buộc không bị bỏ sót.
- Phạm vi, phương tiện bản đầu và nguyên tắc dữ liệu được thống nhất.
- Có roadmap và tài liệu nguồn để người khác tiếp quản.
- Chưa cần triển khai sản phẩm ở phase này.

### Phụ thuộc và người thực hiện
- Trợ lý: tổng hợp và ghi tài liệu.
- Người dùng: cung cấp/đối chiếu đề bài chính thức nếu bản đang có chưa đầy đủ.
- Agent: có thể rà soát tài liệu và đề xuất thiếu sót; chưa giao xây dựng tính năng.

---

## Phase 1 — Khảo sát và xác minh dữ liệu Hòa Lạc

<badge color="warning">Phase hiện tại</badge>

### Mục tiêu
Trả lời được câu hỏi: **Dữ liệu hiện có có đủ để xây dựng một bộ định tuyến đáng tin cậy cho toàn khu đô thị ĐHQGHN Hòa Lạc hay không, và còn thiếu những gì?**

Không code bộ định tuyến hoặc làm giao diện hoàn chỉnh trước khi kết thúc phase này.

### 1.1. Xác định ranh giới nghiên cứu
- Kiểm tra đối tượng OSM được ghi nhận trong tài liệu khảo sát: [way/923220611](https://www.openstreetmap.org/way/923220611). Đây là đối tượng ứng viên, không mặc định là ranh giới chính thức.
- Lấy đầy đủ hình học và thẻ; xác định đối tượng là way khép kín hay loại hình học khác.
- Tìm nguồn ranh giới chính thức hoặc dữ liệu GIS công khai từ ĐHQGHN/cơ quan liên quan.
- Đối chiếu đường ranh với bản đồ hiện trạng VNU và bản vẽ quy hoạch; ghi rõ độ tin cậy của từng nguồn.
- Xác định vùng đệm bên ngoài để giữ kết nối với đường công cộng và các lối ra/vào.
- Không dùng tọa độ tâm hoặc ảnh bản đồ không định vị làm đa giác ranh giới.

**Đầu ra**
- `data/boundary/hoa-lac-study-area.geojson`
- `docs/evidence/boundary-sources.md`
- Bản đồ thể hiện ranh giới chính và vùng đệm.

**Nghiệm thu**
- Đa giác hợp lệ, có hệ tọa độ, nguồn, ngày truy xuất và phương pháp tạo.
- Nêu rõ phần nào chắc chắn, phần nào chỉ là ranh giới ước lượng cần xác nhận.
- Không tự tạo tọa độ để lấp khoảng trống.

### 1.2. Thu thập dữ liệu OSM gốc
- Thử truy vấn Overpass API theo đa giác nghiên cứu khi dịch vụ hoạt động ổn định.
- Nếu Overpass quá tải, dùng bản trích xuất OSM khu vực từ nguồn phù hợp rồi cắt theo ranh giới.
- Tải các đối tượng đường, đường đi bộ, lối mòn, cầu thang, rào chắn, cổng, lối vào, tòa nhà và POI.
- Lưu ID OSM, loại đối tượng, hình học và toàn bộ thẻ gốc.
- Ghi thời điểm lấy dữ liệu, truy vấn, nguồn tải, phiên bản hoặc dấu thời gian và mã băm.
- Thử lại bằng một nguồn khác khi dữ liệu tải về có dấu hiệu thiếu hoặc lỗi.

**Lớp cần thu thập**
- Đường: `highway=*`, gồm các loại đường nội bộ và lối đi bộ.
- Quyền tiếp cận: `access`, `foot`, `vehicle`, `motor_vehicle`, `motorcycle`, `bicycle` và thẻ điều kiện.
- Chiều đường: `oneway` và biến thể theo phương tiện.
- Vật cản/lối vào: `barrier`, `entrance`, cổng và chốt.
- Điều kiện bề mặt/kết cấu: `surface`, `smoothness`, `width`, `steps`, `bridge`, `tunnel`, `ford`.
- Tòa nhà và POI có ích cho việc chọn điểm đi/đến.

**Đầu ra**
- Bản dữ liệu gốc lưu ngoài Git nếu dung lượng lớn.
- `data/metadata/osm-snapshot.json`.
- Truy vấn hoặc script có thể chạy lại.

**Nghiệm thu**
- Có thể truy xuất lại đúng vùng và lớp dữ liệu.
- Tệp siêu dữ liệu đủ thông tin truy nguyên.
- Không commit tệp PBF lớn vào Git thông thường.

### 1.3. Kiểm kê đường và quyền tiếp cận theo phương tiện
- Lập danh mục tất cả loại đường và số đối tượng theo từng loại sau khi dữ liệu thực tế đã được tải.
- Phân loại quyền đi bộ và xe máy: `allowed`, `prohibited`, `conditional`, `unknown`.
- Phân tích độ ưu tiên của thẻ tổng quát và thẻ riêng theo phương tiện; không dùng một phép kiểm tra đơn giản trên `highway).
- Kiểm tra chiều đi và chiều ngược lại riêng biệt.
- Lập danh sách trường hợp có thẻ thiếu, mâu thuẫn hoặc không đủ ngữ nghĩa.
- Rà soát các cổng/rào chắn có thể làm đứt hành trình.
- Ghi lại căn cứ cho từng quyết định giữ, loại hoặc cần kiểm tra.

**Đầu ra**
- `data/derived/roads-inventory.csv`
- `docs/reports/access-rules-review.md`

**Nghiệm thu**
- Mỗi loại đường quan trọng có quy tắc diễn giải và ví dụ.
- Các trường hợp không chắc chắn không bị tự động coi là được đi.
- Có thể truy nguyên từng kết quả về thẻ gốc và nguồn.

### 1.4. Đối chiếu bản đồ VNU và bằng chứng hiện trạng
- Dùng [bản đồ đô thị ĐHQGHN tại Hòa Lạc](https://vnu.edu.vn/co-so-hoa-lac/hoc-tap-tai-co-so-hoa-lac/ban-do-do-thi-dhqghn-tai-hoa-lac) làm nguồn tham chiếu hiện trạng được VNU công bố.
- Ghi ngày truy cập, phiên bản/trạng thái hiển thị và các lớp thông tin quan sát được.
- Dùng [trang giới thiệu dự án và bản đồ quy hoạch](https://vnu.edu.vn/co-so-hoa-lac/gioi-thieu-ve-du-an) cho lớp quy hoạch.
- Bản vẽ quy hoạch ghi năm 2019 chỉ dùng để nhận diện định hướng, không tạo cạnh định tuyến hiện tại.
- Lập bảng các đối tượng có trên VNU nhưng thiếu trên OSM, có trên OSM nhưng chưa thấy trên VNU, hoặc khác nhau về vị trí/tên/kết nối.
- Xác định trường hợp nào cần hỏi người dùng hoặc kiểm tra tại thực địa.

**Trạng thái bằng chứng**
- `osm_only`: có trên OSM, chưa có bằng chứng khác.
- `vnu_current_map`: có trên bản đồ hiện trạng VNU, chưa kiểm tra ngoài thực địa.
- `independently_verified`: có nguồn hiện trạng độc lập xác nhận.
- `field_verified`: đã kiểm tra trực tiếp, có ngày và người kiểm tra.
- `planned_2019`: chỉ xuất hiện trong bản vẽ quy hoạch ghi năm 2019.
- `unknown`: chưa đủ bằng chứng.

**Đầu ra**
- `docs/reports/vnu-osm-differences.md`
- Bảng đối chiếu đường, cổng, POI và công trình quan trọng.

### 1.5. Kiểm tra sơ bộ tính liên thông và độ bao phủ
- Tạo đồ thị thử nghiệm từ hình học OSM để tìm lỗi kết nối; đây chỉ là công cụ kiểm tra dữ liệu, chưa phải bộ máy định tuyến chính thức.
- Kiểm tra giao lộ không nối, đoạn đường cụt bất thường, đường cắt nhau nhưng không có nút nối và các đoạn bị ngắt do vật cản.
- Tính các thành phần liên thông riêng cho đi bộ và xe máy sau khi áp dụng quy tắc tiếp cận sơ bộ.
- Chọn các điểm thử từ POI/lối vào đã xác minh, không tự đặt điểm thử.
- Phân biệt đứt kết nối do dữ liệu thiếu với đứt kết nối hợp lệ do hạn chế tiếp cận.

**Đầu ra**
- `docs/reports/routing-coverage.md`
- Danh sách điểm nghẽn dữ liệu và khu vực chưa thể định tuyến.

### 1.6. Báo cáo và cổng quyết định Phase 1
**Go** khi:
- Ranh giới và dữ liệu có nguồn gốc, thời điểm thu thập rõ.
- POI/lối vào cốt lõi có vị trí đủ tin cậy.
- Đã hiểu các lỗi hình học và đứt kết nối quan trọng.
- Có quy tắc quyền đi bộ và xe máy; trường hợp mơ hồ được đánh dấu.
- Có thể xác định ít nhất một tập hợp điểm thử hợp lệ để kiểm tra đường đi.

**Go có điều kiện** khi chỉ một phương tiện đủ dữ liệu: triển khai phương tiện đó trước và ghi rõ vùng/chế độ chưa hỗ trợ.

**No-Go** khi chưa có ranh giới đáng tin cậy, dữ liệu không truy nguyên được hoặc không thể phân biệt đường hiện hữu với đường quy hoạch ở các đoạn ảnh hưởng đến kết quả.

**Đầu ra cuối phase**
- `docs/reports/hoa-lac-data-audit.md`
- Quyết định Go/Go có điều kiện/No-Go, kèm lý do và việc cần giải quyết.

### Phân công Phase 1
- Trợ lý: nghiên cứu nguồn, thử lấy dữ liệu, lập bảng đối chiếu và cập nhật báo cáo.
- Người dùng: chỉ xác minh các câu hỏi thực địa mà dữ liệu trực tuyến không thể kết luận.
- Agent: có thể viết script thu thập/kiểm tra theo yêu cầu đã định nghĩa; không tự xác nhận quyền đi lại hoặc ranh giới.

---

## Phase 2 — Xây dựng pipeline dữ liệu GIS có thể tái lập

### Mục tiêu
Biến dữ liệu nguồn thành bộ dữ liệu chuẩn hóa có phiên bản, có thể tải lại và xử lý lặp lại. Mọi bước xử lý phải có thể kiểm tra và không phá hủy dữ liệu gốc.

### 2.1. Chốt cấu trúc dữ liệu và hệ tọa độ
- Chọn hệ tọa độ phù hợp cho tính chiều dài/diện tích tại khu vực nghiên cứu; lưu rõ CRS của dữ liệu nguồn và dữ liệu đầu ra.
- Xác định schema cho node, way, relation, POI, building, barrier và access point.
- Định nghĩa cách lưu hình học, ID nguồn, thẻ gốc, nguồn đối chiếu và trạng thái xác minh.
- Xác định khóa định danh ổn định để dữ liệu được cập nhật mà không tạo bản ghi trùng.

### 2.2. Xây dựng công cụ nhập và cắt dữ liệu
- Viết script tải dữ liệu theo ranh giới hoặc đọc bản trích xuất ngoại tuyến.
- Cắt dữ liệu theo ranh giới chính và vùng đệm; giữ các đoạn vượt ranh giới có vai trò kết nối.
- Xử lý đối tượng giao cắt ranh giới và giữ ID nguồn để truy vết.
- Có chế độ chạy lại, ghi log, xử lý lỗi mạng/nguồn và kiểm tra tính toàn vẹn tệp.

### 2.3. Chuẩn hóa và kiểm tra chất lượng
- Chuẩn hóa hình học không hợp lệ, hình học rỗng và CRS sai; không tự ý thay đổi ý nghĩa thẻ nguồn.
- Phát hiện đối tượng trùng, đoạn đường có chiều dài bất thường, tọa độ ngoài vùng và POI thiếu hình học.
- Tách dữ liệu nguồn, dữ liệu đã chuẩn hóa và dữ liệu đã được xác minh.
- Tạo báo cáo chất lượng: số bản ghi theo lớp, trường thiếu, loại hình học, đối tượng lỗi và sửa đổi đã thực hiện.

### 2.4. Quản lý phiên bản và nguồn gốc
- Mỗi lần thu thập tạo một snapshot có dấu thời gian và mã băm.
- Ghi nguồn dữ liệu, truy vấn, phiên bản công cụ, CRS, vùng cắt và các bước biến đổi.
- Có thể so sánh hai snapshot để nhận biết đường/POI mới, thay đổi thẻ hoặc đối tượng bị xóa.
- Dữ liệu lớn lưu ngoài Git; Git chỉ giữ script, schema, metadata, báo cáo và dữ liệu mẫu nhỏ.

### Đầu ra
- `scripts/fetch_osm.py`
- `scripts/process_osm.py`
- `schemas/road-feature.schema.json` (hoặc định dạng schema được chọn)
- `data/metadata/osm-snapshot.json`
- `docs/reports/data-quality-report.md`
- Bộ dữ liệu GIS đã chuẩn hóa và có phiên bản.

### Tiêu chí hoàn thành Phase 2
- Có thể dựng lại bộ dữ liệu từ snapshot và script đã ghi nhận.
- Chạy lại không tạo dữ liệu trùng ngoài dự kiến.
- Mọi đối tượng đã chuẩn hóa truy ngược được về đối tượng nguồn.
- Có báo cáo lỗi và chất lượng dữ liệu; không che giấu các trường thiếu.

### Phụ thuộc và phân công
- Bắt buộc sau Phase 1 có quyết định Go hoặc Go có điều kiện.
- Agent phù hợp để triển khai script, schema và kiểm thử tự động.
- Trợ lý rà soát thiết kế, đối chiếu kết quả và cập nhật nhật ký.
- Người dùng chỉ tham gia khi cần xác nhận đối tượng thực địa.

---

## Phase 3 — Xây dựng mô hình đồ thị đa phương tiện

### Mục tiêu
Chuyển dữ liệu GIS đã chuẩn hóa thành đồ thị có hướng có trọng số; tạo hồ sơ mạng riêng cho từng phương tiện, giải thích được vì sao một cạnh hợp lệ hoặc không hợp lệ.

### 3.1. Thiết kế cấu trúc đồ thị
- Định nghĩa đỉnh là giao lộ, điểm nối và điểm tiếp cận.
- Định nghĩa cạnh là đoạn có hướng, có hình học, độ dài, loại đường và thông tin truy nguyên.
- Quy định cách nối các đoạn tại giao điểm và xử lý cầu vượt/hầm bằng thuộc tính tầng/kết cấu.
- Thiết kế cách tách cạnh tại điểm giao, điểm vào và điểm cần snap.
- Tránh nối nhầm hai đường chỉ vì chúng giao nhau trên mặt phẳng nhưng khác tầng.

### 3.2. Tạo đồ thị có hướng
- Chuyển đường hai chiều thành hai cung nếu quy tắc cho phép.
- Chuyển đường một chiều thành cung đúng hướng cho phương tiện chịu điều kiện đó.
- Xử lý ngoại lệ một chiều theo phương tiện nếu nguồn có khai báo.
- Lưu quan hệ cạnh nguồn và hướng di chuyển để giải thích kết quả.

### 3.3. Bộ quy tắc tiếp cận theo phương tiện
- Xây dựng bộ phân loại riêng cho đi bộ và xe máy.
- Xét đồng thời loại đường, `access`, thẻ phương tiện, điều kiện, chiều đường, rào chắn và trạng thái xác minh.
- Mỗi cạnh cần có kết quả `allowed`, `prohibited`, `conditional` hoặc `unknown`, kèm mã lý do.
- Không biến `unknown` thành `allowed` một cách âm thầm.
- Những đoạn có quyền đi lại phụ thuộc giờ hoặc điều kiện chỉ đưa vào khi có cách biểu diễn và kiểm tra phù hợp; nếu không thì cần loại khỏi tuyến chính hoặc cảnh báo rõ.

### 3.4. Hồ sơ trọng số
- Trọng số ngắn nhất: chiều dài đoạn đường tính từ hình học trong CRS phù hợp.
- Trọng số nhanh nhất: chiều dài chia cho tốc độ ước tính theo mô hình được công bố.
- Ghi rõ nguồn/giả định tốc độ, giới hạn và mức độ không chắc chắn; không dùng tốc độ ước tính để tuyên bố có giao thông thời gian thực.
- Xử lý các đoạn không có tốc độ phù hợp bằng quy tắc bảo thủ và có thể giải thích.
- Tách dữ liệu trọng số khỏi hình học và quyền tiếp cận để có thể thay đổi mô hình mà không tải lại OSM.

### 3.5. Chẩn đoán và trực quan hóa đồ thị
- Tính số đỉnh/cạnh, thành phần liên thông và bậc đỉnh.
- Tìm đỉnh/cạnh cô lập, đoạn quá ngắn/dài bất thường và cụm bị tách.
- Vẽ lớp kiểm tra các cạnh được phép, bị cấm và chưa rõ theo từng phương tiện.
- Lập danh sách lỗi cần sửa trong dữ liệu hoặc quy tắc.

### Đầu ra
- `src/graph/` hoặc gói tương đương chứa bộ dựng đồ thị.
- `docs/architecture/graph-model.md`
- `docs/reports/graph-diagnostics.md`
- Các tệp đồ thị theo phương tiện hoặc định dạng lưu trữ đã chọn.

### Tiêu chí hoàn thành Phase 3
- Đồ thị giữ được chiều lưu thông và phân biệt phương tiện.
- Mỗi cạnh truy nguyên được về dữ liệu nguồn.
- Bộ kiểm thử bao phủ các trường hợp một chiều, đường cấm, đường đi bộ, cổng, cầu vượt và dữ liệu thiếu.
- Có báo cáo liên thông và giải thích được các cụm không kết nối.
- Không còn lỗi topology nghiêm trọng chưa được phân loại.

### Phụ thuộc và phân công
- Bắt buộc sau Phase 2.
- Agent có thể triển khai bộ dựng đồ thị và unit test.
- Trợ lý rà soát logic tiếp cận, trường hợp biên và tính nhất quán với bằng chứng Phase 1.

---

## Phase 4 — Phát triển và đánh giá thuật toán tìm đường

### Mục tiêu
Có thuật toán tìm đường đúng, giải thích được và đo được hiệu năng; so sánh thuật toán cơ sở với phương án tăng tốc dựa trên cùng dữ liệu và cùng bộ truy vấn.

### 4.1. Xác định bài toán và hợp đồng thuật toán
- Đầu vào: đồ thị theo phương tiện, nút nguồn, nút đích và tiêu chí tối ưu.
- Đầu ra: danh sách nút/cạnh, hình học tuyến, tổng trọng số, khoảng cách, thời gian ước tính và thống kê tìm kiếm.
- Định nghĩa xử lý khi không có đường đi, điểm đầu/cuối không thể snap hoặc vùng không hỗ trợ phương tiện.
- Định nghĩa cách tái dựng đường đi và kiểm tra tính hợp lệ của từng cạnh.

### 4.2. Thuật toán cơ sở
- Cài đặt Dijkstra làm mốc đúng đắn cho trọng số không âm.
- Cài đặt A* với heuristic phù hợp và chứng minh/kiểm tra tính không vượt quá chi phí thực tế.
- Có thể cài đặt tìm kiếm hai chiều nếu phù hợp để so sánh.
- Dùng cấu trúc dữ liệu phù hợp; đo số đỉnh/cạnh đã duyệt, thời gian truy vấn và bộ nhớ.
- Không chỉ dựa vào thư viện ngoài để thay thế phần thuật toán cốt lõi cần trình bày trong môn học.

### 4.3. Kiểm chứng tính đúng đắn
- Tạo đồ thị nhỏ có kết quả đúng biết trước.
- Kiểm tra đồ thị có đường, không có đường, điểm trùng, một chiều và trọng số bằng nhau.
- So sánh kết quả A* với Dijkstra trên cùng dữ liệu; mọi chênh lệch phải được điều tra.
- Kiểm tra tổng trọng số của đường trả về bằng tổng trọng số cạnh.
- Kiểm tra tuyến không chứa cạnh bị cấm hoặc trạng thái chưa được phép.

### 4.4. Thuật toán tăng tốc — chỉ chọn sau khi có số đo
- Đo hiệu năng thuật toán cơ sở trước.
- Đánh giá các lựa chọn như ALT (landmarks), bidirectional A* hoặc Contraction Hierarchies.
- Chỉ triển khai lựa chọn thực sự cải thiện hiệu năng trên dữ liệu và truy vấn đại diện.
- Ghi chi phí tiền xử lý, dung lượng chỉ mục, thời gian truy vấn và độ khó cập nhật khi OSM đổi.
- Giữ thuật toán cơ sở làm phương án đối chứng.

### 4.5. Hai tiêu chí tối ưu
- Ngắn nhất: tối thiểu hóa tổng chiều dài.
- Nhanh nhất: tối thiểu hóa tổng thời gian ước tính theo hồ sơ tốc độ.
- Cùng cặp điểm có thể cho hai tuyến khác nhau; kiểm tra ví dụ có thể tái lập.
- Không trộn hai tiêu chí thành một trọng số tùy ý nếu chưa có yêu cầu rõ ràng.

### Đầu ra
- `src/routing/` hoặc gói tương đương.
- `tests/routing/` gồm đồ thị mẫu và kiểm thử tính đúng đắn.
- `docs/architecture/routing-algorithms.md`
- `docs/reports/algorithm-benchmark-initial.md`

### Tiêu chí hoàn thành Phase 4
- Thuật toán trả về đường hợp lệ hoặc trạng thái không có đường rõ ràng.
- Kết quả A* được đối chiếu với thuật toán cơ sở.
- Có benchmark tái lập và phân tích độ phức tạp.
- Chọn được thuật toán mặc định và lý do chọn.
- Không có tuyên bố tăng tốc nếu chưa có kết quả đo hỗ trợ.

### Phụ thuộc và phân công
- Bắt buộc sau Phase 3.
- Agent có thể cài đặt thuật toán và kiểm thử.
- Trợ lý rà soát tính đúng đắn, thiết kế benchmark và diễn giải kết quả.
- Người dùng/nhóm cần hiểu và có khả năng giải thích thuật toán khi bảo vệ đề tài.

---

## Phase 5 — Xây dựng dịch vụ định tuyến (API)

### Mục tiêu
Đưa bộ máy định tuyến thành dịch vụ có hợp đồng API ổn định để giao diện có thể gọi mà không phụ thuộc vào cấu trúc nội bộ của thuật toán.

### 5.1. Thiết kế API
- Chốt công nghệ backend phù hợp với gói thuật toán và thư viện GIS đã chọn.
- Định nghĩa API lấy metadata dữ liệu, tìm kiếm POI và yêu cầu định tuyến.
- Thông tin định tuyến gồm điểm đầu/cuối, phương tiện, tiêu chí tối ưu và tùy chọn cần thiết.
- Phản hồi gồm tuyến, khoảng cách, thời gian ước tính, các chặng, cảnh báo, thuật toán và phiên bản dữ liệu.
- Chuẩn hóa mã lỗi cho đầu vào sai, không snap được, không có tuyến, phương tiện chưa hỗ trợ và lỗi dữ liệu.

### 5.2. Xử lý điểm trên bản đồ
- Tìm nút/cạnh gần điểm người dùng chọn trong bán kính cho phép.
- Không snap xuyên qua rào chắn hoặc sang đường khác tầng.
- Kiểm tra điểm snap có thuộc đồ thị của phương tiện đang chọn.
- Trả cảnh báo khi điểm người dùng nằm ngoài vùng hỗ trợ hoặc gần lối vào chưa xác minh.

### 5.3. Hiệu năng và vận hành
- Nạp đồ thị/ chỉ mục theo phiên bản; không đọc lại toàn bộ dữ liệu ở mỗi yêu cầu.
- Có giới hạn đầu vào và xử lý truy vấn quá lâu.
- Ghi log thời gian, trạng thái, phiên bản dữ liệu và mã lỗi; không ghi dữ liệu cá nhân không cần thiết.
- Có endpoint kiểm tra tình trạng dịch vụ và phiên bản dữ liệu.
- Không đưa thông tin bí mật vào log.

### 5.4. Kiểm thử API
- Unit test cho schema và xử lý đầu vào.
- Integration test với đồ thị nhỏ và bộ dữ liệu kiểm thử.
- Kiểm tra phản hồi lỗi và các trường hợp không có tuyến.
- Kiểm tra API không trả về đường đi vi phạm hồ sơ phương tiện.

### Đầu ra
- `backend/` hoặc cấu trúc backend đã chọn.
- Tài liệu OpenAPI/Swagger.
- `tests/api/`
- `docs/architecture/api-contract.md`

### Tiêu chí hoàn thành Phase 5
- Giao diện có thể gọi API theo hợp đồng thống nhất.
- Phản hồi có đủ hình học và dữ liệu hiển thị.
- Lỗi được phân biệt rõ, không trả tuyến giả khi không tìm thấy đường.
- Có kiểm thử tự động cho luồng thành công và lỗi.

### Phụ thuộc và phân công
- Cần Phase 4 có giao diện gọi nội bộ ổn định.
- Agent phù hợp để triển khai API và kiểm thử.
- Có thể bắt đầu dựng khung API sớm, nhưng không khóa hợp đồng trước khi mô hình đồ thị và kết quả thuật toán ổn định.

---

## Phase 6 — Xây dựng giao diện bản đồ

### Mục tiêu
Tạo giao diện web dễ dùng, ưu tiên bản đồ và giúp người dùng hiểu được vì sao tuyến đường được đề xuất.

### 6.1. Thiết kế luồng sử dụng
- Bản đồ là vùng hiển thị chính.
- Có điều khiển điểm đi, điểm đến, tìm kiếm địa điểm và chọn trực tiếp trên bản đồ.
- Chọn phương tiện riêng: đi bộ, xe máy.
- Chọn mục tiêu riêng: ngắn nhất, nhanh nhất.
- Có nút đổi điểm đi/đến và xóa hành trình.
- Không hiển thị hoặc cho chọn chế độ chưa được hỗ trợ như thể nó đang hoạt động.

### 6.2. Hiển thị tuyến và thông tin
- Vẽ tuyến và phân biệt điểm bắt đầu, kết thúc, điểm trung gian.
- Hiển thị khoảng cách, thời gian ước tính và các chặng rẽ.
- Hiển thị cảnh báo khi dữ liệu có đoạn chưa chắc chắn hoặc phương tiện không được hỗ trợ.
- Có chú giải bản đồ, POI và trạng thái tải dữ liệu.
- Cho phép xem tuyến thay thế nếu backend hỗ trợ và dữ liệu đủ tin cậy.

### 6.3. Trạng thái và khả năng sử dụng
- Thiết kế trạng thái đang tải, không tìm thấy tuyến, lỗi dịch vụ, ngoài vùng hỗ trợ và dữ liệu chưa sẵn sàng.
- Hỗ trợ màn hình nhỏ và thao tác cảm ứng.
- Không để panel che khuất bản đồ hoặc làm mất khả năng chọn điểm.
- Đảm bảo màu tuyến và nhãn dễ đọc, có phân biệt không chỉ dựa vào màu.

### 6.4. Kết nối API
- Viết lớp gọi API tách khỏi thành phần giao diện.
- Xử lý hủy yêu cầu cũ khi người dùng đổi điểm hoặc phương tiện.
- Đồng bộ URL/trạng thái nếu phù hợp để có thể chia sẻ kịch bản demo.
- Không đặt logic quyền tiếp cận hoặc thuật toán định tuyến trong frontend.

### Đầu ra
- `frontend/` hoặc cấu trúc giao diện đã chọn.
- Tài liệu luồng tương tác và ảnh chụp màn hình.
- Bộ kiểm thử thành phần/luồng giao diện.

### Tiêu chí hoàn thành Phase 6
- Người dùng có thể chọn điểm, phương tiện, tiêu chí và xem kết quả từ API.
- Các trạng thái lỗi/không hỗ trợ được thể hiện rõ.
- Không có dữ liệu demo giả được trình bày như tuyến thực tế.
- Giao diện hoạt động trên màn hình máy tính và điện thoại.

### Phụ thuộc và phân công
- Có thể thiết kế khung UI trong lúc Phase 5 hoàn thiện, nhưng tích hợp thật cần hợp đồng API ổn định.
- Agent giao diện có thể làm song song với agent backend sau khi thống nhất schema API.
- Trợ lý/người dùng duyệt demo và ảnh chụp trước khi mở rộng thiết kế.

---

## Phase 7 — Tích hợp và kiểm thử toàn hệ thống

### Mục tiêu
Chứng minh các thành phần hoạt động cùng nhau và kết quả tuyến có ý nghĩa trong khu vực thật, không chỉ qua unit test.

### 7.1. Kiểm thử tích hợp
- Luồng chọn POI → snap điểm → chọn phương tiện → chọn tiêu chí → gọi API → hiển thị tuyến.
- Luồng đổi điểm, đổi phương tiện và đổi tiêu chí.
- Luồng không có tuyến, điểm ngoài vùng, điểm gần rào chắn và chế độ chưa hỗ trợ.
- Luồng tải lại dữ liệu hoặc chuyển phiên bản snapshot.

### 7.2. Kiểm tra tuyến theo tình huống
- Xây dựng bộ cặp điểm thử từ POI/lối vào đã xác minh.
- Kiểm tra tuyến đi bộ không đi vào đường cấm đi bộ.
- Kiểm tra tuyến xe máy không đi qua đường đi bộ, đường cấm hoặc chiều ngược.
- Kiểm tra tuyến không cắt qua hồ, tòa nhà, khu vực rào chắn hoặc đoạn quy hoạch chưa xác minh.
- Kiểm tra điểm bắt đầu/kết thúc có thể tiếp cận được.

### 7.3. Kiểm tra hồi quy và độ bền
- Dùng bộ dữ liệu kiểm thử nhỏ cố định để phát hiện thay đổi ngoài ý muốn.
- Mỗi lỗi được tái hiện phải trở thành test case.
- Kiểm tra dữ liệu thiếu, thẻ lạ, hình học lỗi, graph rỗng và snapshot thay đổi.
- Kiểm tra giao diện khi backend chậm hoặc mất kết nối.

### 7.4. Rà soát bảo mật và chất lượng
- Kiểm tra đầu vào API, giới hạn truy vấn và phụ thuộc phần mềm.
- Không để token/secret hoặc dữ liệu cá nhân trong repo.
- Kiểm tra giấy phép dữ liệu và ghi công nguồn bản đồ.
- Kiểm tra khả năng cài đặt, chạy lại và khôi phục sau lỗi.

### Đầu ra
- `docs/reports/system-test-report.md`
- Bộ kiểm thử unit/integration/end-to-end.
- Danh sách lỗi, mức độ nghiêm trọng và trạng thái xử lý.

### Tiêu chí hoàn thành Phase 7
- Tất cả luồng chính có kiểm thử tự động hoặc kịch bản thủ công được ghi lại.
- Không còn lỗi nghiêm trọng khiến tuyến đi qua đường cấm hoặc dữ liệu quy hoạch.
- Mọi lỗi còn lại được công khai trong giới hạn sản phẩm.
- Có thể tái hiện kết quả trên snapshot đã cố định.

### Phụ thuộc và phân công
- Cần Phase 5 và Phase 6 tích hợp được.
- Agent có thể chạy test, sửa lỗi và bổ sung regression test.
- Người dùng/nhóm tham gia đánh giá trải nghiệm và xác minh một số tuyến quan trọng tại thực địa.

---

## Phase 8 — Đánh giá thực nghiệm và hoàn thiện học thuật

### Mục tiêu
Tạo bằng chứng khoa học/kỹ thuật về tính đúng đắn, chất lượng dữ liệu và hiệu năng; đáp ứng yêu cầu môn học thay vì chỉ trình diễn giao diện.

### 8.1. Thiết kế thí nghiệm
- Đối chiếu lại rubric và yêu cầu chính thức của đề tài.
- Chọn các bộ dữ liệu phù hợp với yêu cầu môn học, bao gồm dữ liệu Hòa Lạc và bộ dữ liệu quy mô lớn nếu đề bài yêu cầu.
- Nếu cần dữ liệu thành phố, lựa chọn Hà Nội hoặc TP. Hồ Chí Minh theo khả năng lấy và xử lý dữ liệu.
- Nếu rubric yêu cầu DIMACS hoặc bộ dữ liệu chuẩn khác, thu thập đúng phiên bản và điều kiện giấy phép.
- Tạo tập truy vấn cố định, có nguồn gốc điểm đầu/cuối và phân bố trường hợp ngắn/dài.

### 8.2. Chỉ số đo
- Thời gian tiền xử lý.
- Thời gian truy vấn trung vị và phân vị cao.
- Số đỉnh/cạnh được duyệt hoặc số lần mở rộng.
- Bộ nhớ sử dụng và dung lượng dữ liệu/chỉ mục.
- Chi phí cập nhật khi snapshot thay đổi.
- Tỷ lệ truy vấn tìm được tuyến trên tập điểm hợp lệ.
- Độ đúng của chi phí tuyến so với thuật toán cơ sở.

### 8.3. So sánh thuật toán
- So sánh Dijkstra, A* và thuật toán tăng tốc đã chọn trên cùng dữ liệu, cùng truy vấn và cùng môi trường.
- Tách thời gian tiền xử lý khỏi thời gian truy vấn.
- Chạy nhiều lần, mô tả cách xử lý ngoại lệ và sai số đo.
- Không chọn lọc kết quả có lợi; công bố cả trường hợp thuật toán không cải thiện.
- Giải thích đánh đổi giữa tốc độ truy vấn, bộ nhớ, chi phí tiền xử lý và khả năng cập nhật.

### 8.4. Phân tích hạn chế
- Độ đầy đủ của OSM và độ mới của dữ liệu.
- Khác biệt giữa bản đồ hiện trạng VNU và tình hình tại thời điểm sử dụng.
- Giả định tốc độ và giới hạn của thời gian ước tính.
- Các cổng/đường chưa xác minh và khu vực không hỗ trợ.
- Những yếu tố không có dữ liệu như ùn tắc thời gian thực hoặc lịch trình xe buýt.

### Đầu ra
- `docs/reports/benchmark-methodology.md`
- `docs/reports/algorithm-benchmark.md`
- Bảng dữ liệu và biểu đồ kết quả tái lập được.
- Báo cáo môn học, slide và kịch bản trả lời câu hỏi.

### Tiêu chí hoàn thành Phase 8
- Mọi số liệu có cách đo, môi trường, bộ dữ liệu và tập truy vấn rõ ràng.
- So sánh công bằng trên cùng điều kiện.
- Kết luận bám sát bằng chứng và nêu hạn chế.
- Các yêu cầu bắt buộc trong rubric được ánh xạ tới phần báo cáo hoặc chức năng tương ứng.

### Phụ thuộc và phân công
- Cần Phase 4 có thuật toán đo được và Phase 7 có hệ thống ổn định.
- Agent có thể chạy benchmark và tạo bảng/biểu đồ theo phương pháp đã chốt.
- Trợ lý rà soát phương pháp, diễn giải kết quả và tính nhất quán của báo cáo.
- Người dùng/nhóm chịu trách nhiệm hiểu và trình bày kết quả trong buổi bảo vệ.

---

## Phase 9 — Đóng gói, triển khai và trình diễn

### Mục tiêu
Đưa dự án về trạng thái có thể cài đặt, chạy lại và trình diễn ổn định trên một môi trường xác định.

### 9.1. Đóng gói
- Chốt phiên bản runtime và phụ thuộc.
- Cung cấp tệp cấu hình mẫu, không chứa bí mật.
- Tạo lệnh chạy local một cách thống nhất.
- Tạo dữ liệu demo nhỏ có giấy phép và nguồn rõ ràng.
- Có bước kiểm tra dữ liệu/đồ thị đã nạp trước khi chạy server.

### 9.2. Triển khai
- Chọn nơi triển khai phù hợp với ngân sách và yêu cầu trình diễn.
- Tách frontend, backend và lưu trữ dữ liệu nếu cần.
- Cấu hình giới hạn tài nguyên, log và kiểm tra tình trạng dịch vụ.
- Có phương án chạy local/offline nếu mạng hoặc dịch vụ triển khai gặp lỗi.
- Không đưa dữ liệu thô lớn lên dịch vụ công khai khi chưa kiểm tra giấy phép và dung lượng.

### 9.3. Tài liệu sử dụng và bảo trì
- Hướng dẫn cài đặt và chạy.
- Hướng dẫn cập nhật snapshot OSM.
- Hướng dẫn dựng lại graph và benchmark.
- Mô tả nguồn dữ liệu, giấy phép, giới hạn và phạm vi hỗ trợ.
- Hướng dẫn xử lý lỗi thường gặp.

### 9.4. Kịch bản demo
- Chọn một số cặp điểm có thể xác minh.
- Chuẩn bị tình huống so sánh đi bộ/xe máy và ngắn nhất/nhanh nhất nếu dữ liệu cho phép.
- Chuẩn bị một ví dụ không có đường hoặc phương tiện không hỗ trợ để chứng minh hệ thống xử lý đúng.
- Chuẩn bị ảnh/chụp màn hình và phương án demo dự phòng.

### Đầu ra
- Phiên bản phát hành hoặc bản triển khai.
- `docs/INSTALL.md` hoặc hướng dẫn cài đặt tương đương.
- `docs/USER_GUIDE.md`
- `docs/DEMO.md`
- Thẻ phát hành và ghi chú phiên bản.

### Tiêu chí hoàn thành Phase 9
- Người khác có thể làm theo hướng dẫn để chạy hệ thống.
- Kịch bản demo chạy được từ đầu đến cuối.
- Có phương án dự phòng khi dịch vụ ngoài không hoạt động.
- Nguồn dữ liệu và giới hạn được công bố.

### Phụ thuộc và phân công
- Cần Phase 7 và Phase 8 hoàn thành hoặc có ngoại lệ được ghi rõ.
- Agent có thể chuẩn bị đóng gói, CI và tài liệu vận hành.
- Người dùng/nhóm duyệt bản demo cuối và nội dung trình bày.

---

## Phase 10 — Mở rộng sau phiên bản đầu (không chặn phát hành)

### Mục tiêu
Mở rộng sản phẩm sau khi lõi đi bộ/xe máy ổn định và có dữ liệu đáng tin cậy.

### 10.1. Ô tô
- Kiểm kê quyền lưu thông ô tô, điểm đón trả, bãi đỗ và hạn chế theo loại phương tiện.
- Bổ sung hồ sơ đồ thị riêng và kiểm thử các đường cấm/đường nội bộ.
- Chỉ bật trong vùng đã xác minh.

### 10.2. Xe đạp
- Kiểm tra quyền đi xe đạp, đường ưu tiên, bề mặt, cầu thang và các đoạn không thể đạp.
- Xây dựng trọng số/ưu tiên phù hợp, không dùng lại nguyên xi trọng số xe máy.

### 10.3. Xe buýt và giao thông công cộng
- Tìm nguồn tuyến, điểm dừng, lịch trình và dữ liệu GTFS nếu có.
- Xác minh dữ liệu còn hiệu lực và độ đầy đủ trước khi triển khai.
- Mô hình hóa thời gian chờ, chuyển tuyến, thời gian đi bộ tới điểm dừng và khung giờ hoạt động.
- Không dựng tuyến xe buýt từ ký hiệu trên bản đồ nếu không có lịch trình/nguồn vận hành xác thực.

### 10.4. Giao thông động và tính năng nâng cao
- Chỉ tích hợp thời gian thực nếu có nguồn dữ liệu hợp pháp, ổn định và có độ phủ phù hợp.
- Có thể đánh giá tuyến thay thế, ràng buộc tiếp cận và hồ sơ cá nhân khi thật sự cần.
- Đo lợi ích trước khi thêm tính năng làm tăng độ phức tạp.

### Điều kiện bắt đầu Phase 10
- Phiên bản đầu đã phát hành hoặc đạt trạng thái ổn định.
- Có bằng chứng dữ liệu cho phương tiện/tính năng mới.
- Có mục tiêu, tiêu chí nghiệm thu và nguồn lực riêng; không làm chậm các phase bắt buộc.

---

# PHẦN II — QUẢN LÝ CÔNG VIỆC VÀ BÀN GIAO

## 5. Quy tắc trạng thái

Chỉ dùng các trạng thái sau để cập nhật bảng tiến độ:

- `Chưa bắt đầu`: chưa có công việc thực chất.
- `Đang làm`: đã bắt đầu và có người phụ trách.
- `Chờ đầu vào`: bị chặn bởi dữ liệu, quyết định hoặc quyền truy cập.
- `Cần xác minh`: đã có kết quả sơ bộ nhưng thiếu bằng chứng.
- `Hoàn thành`: đáp ứng toàn bộ tiêu chí nghiệm thu và có liên kết bằng chứng.
- `Không triển khai`: đã quyết định loại khỏi phạm vi; phải ghi lý do.

Không dùng “gần xong” thay cho tiêu chí hoàn thành.

## 6. Phân công mặc định

| Vai trò | Phần việc chính | Không được tự quyết |
|---|---|---|
| Trợ lý nghiên cứu/điều phối | Tìm nguồn, phân tích dữ liệu, viết đặc tả, kiểm tra tính nhất quán, lập kế hoạch và cập nhật nhật ký | Không được khẳng định dữ kiện thực địa nếu chưa có bằng chứng |
| Người dùng/nhóm dự án | Chốt lựa chọn sản phẩm, cung cấp đề bài/rubric, xác minh câu hỏi thực địa, duyệt demo và kết luận học thuật | Không phải tự làm các thao tác GIS/code nếu đã giao cho agent |
| Agent lập trình | Thực hiện task code có đầu vào, đầu ra, tiêu chí test; mở nhánh/PR và cập nhật tài liệu liên quan | Không tự đổi phạm vi, tự gán quyền đi lại, tự bịa dữ liệu hoặc tự merge thay đổi quan trọng khi chưa được duyệt |

## 7. Quy tắc giao việc cho agent

Mỗi lần giao agent phải có đủ:
1. **Bối cảnh:** phase và vấn đề cần giải quyết.
2. **Đầu vào:** tệp, schema, snapshot, tài liệu và phiên bản cụ thể.
3. **Phạm vi:** các đường dẫn/tính năng được phép sửa.
4. **Đầu ra:** tệp hoặc chức năng phải tạo.
5. **Tiêu chí nghiệm thu:** test, kết quả và bằng chứng phải cung cấp.
6. **Giới hạn:** những gì không được tự suy đoán hoặc thay đổi.
7. **Bàn giao:** cập nhật tài liệu phase, nhật ký và tạo PR để xem xét.

Không giao một câu lệnh chung chung như “làm HolaRoute hoàn chỉnh”. Chia theo task có thể kiểm tra, nhưng vẫn giữ mỗi task đủ lớn để agent xử lý trọn một chức năng.

## 8. Quy tắc Git và lưu trữ

- Không làm trực tiếp trên `main`.
- Dùng nhánh theo mục đích, ví dụ `plan/project-roadmap`, `data/osm-pipeline`, `feat/graph-builder`, `feat/routing-engine`.
- Công việc có ý nghĩa nên đưa qua PR; kiểm tra diff, test và kết quả trước khi merge.
- Không ghi đè thay đổi của người khác khi chưa fetch bản mới và kiểm tra lịch sử.
- Dữ liệu thô dung lượng lớn lưu ngoài Git; trong repo lưu script, metadata, schema, báo cáo, dữ liệu mẫu nhỏ và mã băm.
- Mọi thay đổi quyết định phạm vi/kiến trúc phải cập nhật mục quyết định và nhật ký.

## 9. Cấu trúc thư mục dự kiến

Cấu trúc dưới đây là định hướng; chỉ tạo thư mục khi phase tương ứng bắt đầu, tránh tạo hàng loạt tệp rỗng.

```text
docs/
  KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md
  khao-sat-ban-do-hoa-lac.md
  dinh-tuyen-da-phuong-tien.md
  architecture/
    graph-model.md
    routing-algorithms.md
    api-contract.md
  evidence/
    boundary-sources.md
  reports/
    hoa-lac-data-audit.md
    access-rules-review.md
    vnu-osm-differences.md
    data-quality-report.md
    graph-diagnostics.md
    routing-coverage.md
    algorithm-benchmark.md
    system-test-report.md
    benchmark-methodology.md
  INSTALL.md
  USER_GUIDE.md
  DEMO.md
data/
  boundary/
  raw/                 # Không commit dữ liệu lớn
  metadata/
  processed/
  derived/
scripts/
  fetch_osm.py
  process_osm.py
  audit_graph.py
backend/
frontend/
tests/
  fixtures/
  graph/
  routing/
  api/
  e2e/
```

## 10. Bảng tiến độ cấp dự án

| Phase | Trạng thái | Việc tiếp theo để chuyển phase |
|---|---|---|
| 0 — Khởi tạo và chốt yêu cầu | Đang rà soát | Đối chiếu đề bài/rubric chính thức, chốt tiêu chí môn học |
| 1 — Khảo sát và xác minh dữ liệu | **Chờ thực hiện** | Xác minh ranh giới, lấy snapshot OSM, đối chiếu VNU và ra quyết định Go/No-Go |
| 2 — Pipeline dữ liệu GIS | Chưa bắt đầu | Chỉ bắt đầu sau Phase 1 |
| 3 — Mô hình đồ thị | Chưa bắt đầu | Chỉ bắt đầu sau khi schema dữ liệu Phase 2 ổn định |
| 4 — Thuật toán tìm đường | Chưa bắt đầu | Chỉ bắt đầu khi đồ thị Phase 3 có test fixture |
| 5 — API | Chưa bắt đầu | Cần hợp đồng đầu vào/đầu ra của bộ máy định tuyến |
| 6 — Giao diện bản đồ | Chưa bắt đầu | Có thể dựng thiết kế sớm; tích hợp thật sau khi API ổn định |
| 7 — Tích hợp và kiểm thử | Chưa bắt đầu | Cần backend và frontend kết nối được |
| 8 — Đánh giá thực nghiệm | Chưa bắt đầu | Cần thuật toán ổn định và tập truy vấn cố định |
| 9 — Đóng gói và trình diễn | Chưa bắt đầu | Cần hệ thống qua kiểm thử và có báo cáo giới hạn |
| 10 — Mở rộng | Để sau | Có dữ liệu/nhu cầu mới và kế hoạch riêng |

## 11. Việc đang mở tại thời điểm cập nhật

- [ ] Đối chiếu yêu cầu trong đề bài chính thức với Phase 0.
- [ ] Xác minh hình học và thẻ của OSM `way/923220611`.
- [ ] Kiểm tra nguồn ranh giới GIS chính thức của ĐHQGHN.
- [ ] Chọn phương pháp tạo `hoa-lac-study-area.geojson`.
- [ ] Lấy bản chụp OSM và ghi snapshot metadata.
- [ ] Trích xuất đường, vật cản, lối vào và POI.
- [ ] Kiểm kê quyền đi bộ/xe máy.
- [ ] Đối chiếu khác biệt với bản đồ hiện trạng VNU.
- [ ] Kiểm tra liên thông theo phương tiện.
- [ ] Viết báo cáo Phase 1 và ra quyết định Go/Go có điều kiện/No-Go.

## 12. Nhật ký tiến độ

| Ngày | Phase | Thay đổi | Kết quả/bằng chứng |
|---|---|---|---|
| 11/12/2026 | 0 | Khởi tạo repo và tài liệu nền. | Có README, đặc tả đa phương tiện và ghi chú khảo sát sơ bộ. |
| 11/12/2026 | 0–1 | Tạo nhánh `plan/phase1-data-survey` từ `main`, lập bản kế hoạch ban đầu. | Có danh sách công việc khảo sát; chưa có dữ liệu GIS đã xác minh. |
| 11/12/2026 | Toàn dự án | Mở rộng kế hoạch thành roadmap nhiều phase và tạo nhánh `plan/project-roadmap`. | Có mục tiêu, công việc, đầu ra, tiêu chí nghiệm thu, phụ thuộc và phân công từ Phase 0 đến Phase 10. |

## 13. Cách cập nhật tài liệu sau mỗi phiên

1. Trước khi làm, đọc bảng tiến độ cấp dự án và phần chi tiết của phase đang hoạt động.
2. Khi bắt đầu task, cập nhật trạng thái và người phụ trách.
3. Khi hoàn thành task, thêm đường dẫn tới tệp, PR, commit, log hoặc báo cáo làm bằng chứng.
4. Nếu bị chặn, chuyển sang `Chờ đầu vào` hoặc `Cần xác minh`, ghi nguyên nhân và bước tiếp theo.
5. Sau mỗi phiên, cập nhật bảng tiến độ, việc đang mở và nhật ký.
6. Khi chuyển phase, ghi rõ tiêu chí nghiệm thu đã đạt và quyết định Go/No-Go.
7. Agent được giao việc phải cập nhật tài liệu trong nhánh/PR của task; người điều phối kiểm tra trước khi merge.

**Nguyên tắc ưu tiên:** hoàn thành đúng phase hiện tại trước khi mở rộng phạm vi. Roadmap này là kế hoạch làm việc có thể điều chỉnh theo bằng chứng, không phải lời hứa rằng mọi tính năng đều chắc chắn khả thi.
