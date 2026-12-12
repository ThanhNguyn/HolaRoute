# Phase 1 — Khảo sát và xác minh dữ liệu Hòa Lạc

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

> **Mã phase:** 01  
> **Trạng thái:** Giai đoạn đang hoạt động — chưa có bộ dữ liệu GIS đã xác minh  
> **Nhánh chuẩn:** `plan/project-roadmap`  
> **Tài liệu điều phối:** [Kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md)  
> **Ngày tách tài liệu:** 11/12/2026


---

## Phân rã công việc và cách thực thi

### Điều kiện đầu vào

Tài liệu bản đồ hiện trạng VNU, bản vẽ quy hoạch 2019 (chỉ làm lớp quy hoạch), nguồn ranh giới GIS nếu có và dữ liệu OSM có thể truy xuất.

### Ma trận gói công việc

| Mã | Gói công việc | Cách triển khai cụ thể | Bằng chứng/đầu ra |
|---|---|---|---|
| 1.1 | **Xác minh ranh giới nghiên cứu** | Kiểm tra way/923220611 chỉ như đối tượng ứng viên; tìm nguồn chính thức, đối chiếu bản đồ VNU và tách ranh giới chính khỏi vùng đệm. | GeoJSON có nguồn/hệ tọa độ/ngày lấy; ghi chú độ tin cậy và vùng đệm. |
| 1.2 | **Thu thập snapshot OSM** | Truy vấn Overpass hoặc dùng bản trích xuất khu vực; lấy đường, lối đi, vật cản, cổng, tòa nhà và POI; lưu thẻ gốc và mã băm. | Snapshot tái lập; metadata truy vấn và nguồn; dữ liệu thô ngoài Git nếu lớn. |
| 1.3 | **Kiểm kê đường và quyền tiếp cận** | Phân loại foot/motorcycle thành allowed, prohibited, conditional, unknown; xét chiều đường, access, barrier và điều kiện. | CSV kiểm kê; tài liệu quy tắc và danh sách trường hợp cần xem xét. |
| 1.4 | **Đối chiếu bản đồ VNU** | So sánh OSM với bản đồ hiện trạng VNU; lưu riêng lớp planned_2019; ghi khác biệt về đường, cổng, POI và công trình. | Bảng sai khác có nguồn, ngày truy cập và trạng thái bằng chứng. |
| 1.5 | **Kiểm tra topology và độ bao phủ** | Phát hiện đường không nối, giao cắt sai tầng, điểm vào thiếu kết nối và thành phần liên thông theo phương tiện. | Báo cáo routing coverage; danh sách điểm đứt gãy có nguyên nhân. |
| 1.6 | **Ra quyết định Go/No-Go** | Tổng hợp ranh giới, chất lượng dữ liệu, quyền tiếp cận và tuyến thử; quyết định hỗ trợ đi bộ/xe máy theo mức độ bằng chứng. | Báo cáo data audit và quyết định Go/Go có điều kiện/No-Go. |

### Trình tự thực hiện

Ranh giới → snapshot OSM → kiểm kê thẻ và quyền tiếp cận → đối chiếu VNU → kiểm tra liên thông → báo cáo Go/No-Go.

Thực hiện theo thứ tự trên. Chỉ chạy song song những việc không phụ thuộc chung một đầu ra chưa ổn định. Khi thay đổi schema, ranh giới, quy tắc access hoặc hợp đồng API, phải cập nhật tài liệu liên quan trước khi giao phần việc tiếp theo.

### Rủi ro và cách xử lý

1. Đối tượng OSM ứng viên không phải ranh giới chính thức hoặc không khép kín.
2. Overpass quá tải hoặc dữ liệu trích xuất bị thiếu.
3. Bản đồ quy hoạch 2019 bị nhầm thành đường hiện trạng.
4. Thẻ OSM thiếu/mâu thuẫn khiến phân loại xe máy sai.

### Hướng dẫn bàn giao cho tác nhân lập trình

Agent có thể viết script tải/kiểm tra theo truy vấn đã chốt. Agent không được tự xác nhận ranh giới, tình trạng cổng hoặc quyền xe máy; mọi trường hợp thiếu bằng chứng phải giữ unknown/needs_review.

Khi tạo yêu cầu cho agent, phải nêu rõ:
- Mã phase và mã gói công việc.
- Nhánh làm việc và đường dẫn được phép sửa.
- Phiên bản đầu vào/snapshot/schema/commit cụ thể.
- Tệp đầu ra cần tạo và tiêu chí kiểm thử.
- Những quyết định agent không được tự thay đổi.
- Yêu cầu cập nhật chính tài liệu phase này và nhật ký tổng thể trong PR.

### Danh sách kiểm tra trước khi đóng phase

- [ ] Tất cả gói công việc trong phase có trạng thái rõ ràng.
- [ ] Các đầu ra được tạo và liên kết từ tài liệu tổng thể.
- [ ] Tiêu chí nghiệm thu trong phần kế hoạch gốc đã được kiểm tra bằng bằng chứng.
- [ ] Các lỗi còn tồn tại được phân loại, có mức độ và hướng xử lý.
- [ ] Không có giả định chưa xác minh bị trình bày thành sự thật.
- [ ] Có quyết định Go / Go có điều kiện / No-Go và người chịu trách nhiệm.
- [ ] Cập nhật nhật ký và trạng thái phase ở tài liệu tổng thể.

### Nhật ký riêng của phase

| Ngày | Mã việc | Người thực hiện | Thay đổi | Bằng chứng/commit |
|---|---|---|---|---|
| 11/12/2026 | Khởi tạo tài liệu | Trợ lý | Tách nội dung phase từ roadmap tổng thể và bổ sung ma trận thực thi. | Nhánh `plan/project-roadmap` |
| — | — | — | — | — |

> **Trạng thái tại lúc tạo tài liệu:** Giai đoạn đang hoạt động — chưa có bộ dữ liệu GIS đã xác minh. Tạo kế hoạch không đồng nghĩa với đã thực thi hoặc đã nghiệm thu công việc.
