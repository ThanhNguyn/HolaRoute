# Rà soát tags và bằng chứng access — Hòa Lạc

> **Trạng thái:** rà soát sơ bộ dữ liệu OSM; **chưa xác minh quyền lưu thông**. Không dùng tài liệu này để bật route cho bất kỳ mode nào.  
> **Ngày rà soát:** 13/12/2026  
> **Snapshot được đọc:** `data/raw/osm-hoa-lac-osm-api-map.xml`, SHA-256 `AF4756DB412EBC38FC1D208F5D1DD88AF170B3D3BE2103AA2BA09FBE643CA92A`  
> **Nguồn quy tắc tag:** OSM Wiki là quy ước gắn thẻ cộng đồng, không phải văn bản pháp luật hoặc xác nhận của ĐHQGHN. Xem [Key:access](https://wiki.openstreetmap.org/wiki/Key:access), [Key:oneway](https://wiki.openstreetmap.org/wiki/Key:oneway), [Key:barrier](https://wiki.openstreetmap.org/wiki/Key:barrier), [Key:entrance](https://wiki.openstreetmap.org/wiki/Key:entrance) và [OSM API v0.6](https://wiki.openstreetmap.org/wiki/API_v0.6).  
> **Phạm vi dữ liệu:** bbox của API map trùng envelope boundary chính, không có buffer. Đây là kết quả rà soát payload hiện có, không phải kiểm kê đầy đủ khuôn viên.

## Kết luận

- Inventory có **899 highway ways** cắt boundary, giữ OSM way ID, node IDs, version/timestamp/changeset và raw tags. `access_status=unknown` ở cả 899 dòng.
- Access chưa được đánh giá đủ cho **foot, motorcycle, motorcar × hai hướng**. Danh sách cần giữ `unknown` hiện là toàn bộ **899 way IDs** trong [`roads-inventory.csv`](../../data/derived/roads-inventory.csv), tương đương **5.394 ô segment × direction × mode**; đây không phải 5.394 kết luận cấm/cho phép.
- Chưa có văn bản/nội quy truy cập hiện hành áp dụng theo đoạn, chiều và mode, xác nhận từ VNU/đơn vị quản lý, hoặc hồ sơ evidence trực tuyến tương đương. Vì vậy không gán `allowed`, `prohibited` hay `conditional` cho segment nào.
- Các OSM tags dưới đây chỉ là **needs_review cues** để ưu tiên tìm bằng chứng. Không nâng trạng thái access dựa riêng vào chúng.

## Quy tắc diễn giải sơ bộ

| Tag/nhóm | Cách dùng trong bước rà soát | Không được kết luận |
|---|---|---|
| `access` | Hạn chế tổng quát; đọc cùng các tag cụ thể hơn và raw tags trên đúng element. | Thiếu tag không có nghĩa được đi; `yes` trên OSM không thay thế xác nhận quy định hiện hành. |
| `foot` | Ứng viên restriction/permission riêng cho người đi bộ; xét độc lập với phương tiện cơ giới. | Không suy ra quyền đi bộ từ `vehicle`, `motor_vehicle`, hoặc từ việc đường có `highway=footway/path`. |
| `vehicle` | Tag cho một nhóm phương tiện; giữ riêng với tag tổng quát và từng mode. | `vehicle=yes` không tự chứng minh motorcycle và motorcar đều được phép trong phạm vi nghiên cứu này. |
| `motor_vehicle` | Ứng viên áp dụng cho nhóm phương tiện cơ giới; kiểm tra tag cụ thể cho motorcycle/motorcar và điều kiện. | Không đồng nhất với quyền của riêng xe máy hoặc riêng ô tô. |
| `motorcycle`, `motorcar` | Tag đặc thù mode; ghi nhận riêng và đối chiếu với tag tổng quát, barrier và nguồn quản lý. | Không xem tag OSM tự nó là bằng chứng pháp lý hoặc bằng chứng còn hiệu lực. |
| `oneway` và biến thể theo mode | Cần tách hướng thuận/ngược, đọc biến thể theo mode nếu có và giữ geometry direction/source. | Không áp một kết luận one-way cho cả ba mode khi chưa xác định semantics/evidence; thiếu tag không chứng minh hai hướng đều được phép. |
| `*:conditional` | Cần giải mã điều kiện và khoảng thời gian, rồi đối chiếu nguồn có hiệu lực. | Không chuyển thành `conditional` dùng được nếu chưa hiểu/kiểm chứng điều kiện. |
| `barrier=*`, `entrance=*` | Kiểm tra như node/way riêng; barrier có thể chặn hoặc điều kiện hóa lối qua, entrance cần xác minh vị trí/chức năng. Cần nối barrier với các segment chịu ảnh hưởng trước khi đánh giá. | Không coi `gate`/`entrance` hiện diện là lối công cộng, đang mở, hoặc cho phép một mode cụ thể. |

Đây là cách sàng lọc tags cho công việc tiếp theo, không phải bộ access evaluator đã triển khai. Bất kỳ quy tắc routing nào sau này cần được nhóm review, có test cho thứ tự ưu tiên, điều kiện thời gian, hai hướng và barrier.

## Kết quả tag trong 899 highway ways

| Tag | Số way | Giá trị / OSM IDs |
|---|---:|---|
| `access` | 0 | Không có |
| `vehicle` | 0 | Không có |
| `foot` | 15 | `designated`: `1565093189`, `1565093190`, `1565093192`, `1565093195`, `1569047695`, `1569047697`, `1569594563`, `1570242121`, `1570242122`, `1570243723`, `1570248736`, `1570323463`, `1570323467`, `1570327481`, `1570327483` |
| `motor_vehicle` | 1 | `destination`: `954488282` |
| `motorcycle` | 0 | Không có trên 899 way được chọn |
| `motorcar` | 5 | `no`: `954304507`; `destination`: `954304508`, `1055287669`, `1300477566`, `1581141799` |
| `oneway` | 228 | `yes`: 225; `no`: 3. IDs/tag đầy đủ tra bằng cột `oneway` và `osm_way_id` trong CSV; raw tags cũng được lưu trong `raw_tags_json`. |
| Các conditional được yêu cầu | 0 | Không có `access:conditional`, `foot:conditional`, `vehicle:conditional`, `motor_vehicle:conditional`, `motorcycle:conditional` hoặc `motorcar:conditional` trong 899 way. |

Các dòng có tag khác rỗng vẫn mang `access_status=unknown`; `destination`, `designated`, `yes/no` chưa được coi là quyết định pháp lý.

## Barrier, entrance và các lớp liên quan trong payload bbox

- **11 barrier nodes:** `barrier=gate` (`13430306192`, `13430306193`, `14292022965`, `14302097252`, `14305533006`); `barrier=lift_gate` (`9840864491`, `14292026833`, `14292026834`, `14292026835`, `14292026836`); `barrier=bollard` (`12777639278`). Chưa chứng minh node nào nằm trên tuyến/lối công cộng hoặc đang mở.
- **1.656 way có `barrier=*`:** 1.653 `kerb`, 3 `fence`. Phần lớn là kerb; không được diễn giải toàn bộ là cổng chặn đường. IDs và raw tags có trong OSM XML.
- **0 element có `entrance=*`** trong payload. Do bbox/response có giới hạn, con số này không chứng minh khu vực không có entrance.
- **1.060 highway ways** trong raw payload, gồm road/service/footway/path/cycleway/track/construction/proposed; `highway=steps` là **0**. Không có steps được xác nhận trong snapshot này; cần lấy snapshot đủ phạm vi trước khi kết luận về thực địa.
- Raw payload có **508 way mang `building=*`**, các POI/bus-stop node gồm 20 `highway=bus_stop`, 27 `public_transport=*`, 6 `amenity=*` và 3 `tourism=*` (các loại tag có thể trùng trên cùng element). Chưa có kiểm tra đối sánh lối vào công trình, quyền tiếp cận POI hay completeness.
- Có **61 relation**. Payload có route relations, nhưng **7.281 member references** trỏ tới node/way/relation không nằm trong payload. Đây là giới hạn đã quan sát của trích xuất bbox; relation không được coi là đầy đủ để dựng tuyến/quan hệ. Highway ways trong bbox không có node reference thiếu.

API OSM v0.6 `/map` mô tả rằng way chỉ được trả khi tham chiếu ít nhất một node trong bbox; way cắt bbox mà không có node bên trong có thể bị bỏ qua. Relation được trả theo tham chiếu nhưng không bảo đảm tải toàn bộ members đệ quy. Vì vậy số đếm trên chỉ mô tả **payload nhận được**, không phải số lượng thật trên khuôn viên.

## Danh sách needs_review và evidence còn thiếu

1. **Toàn bộ 899 OSM way IDs × 2 hướng × 3 mode:** vẫn `unknown`. Dùng CSV inventory làm danh sách segment có geometry, source ID và tags; chưa có bảng evidence quản lý theo từng ô.
2. **Ưu tiên tag-specific:** 15 way có `foot=designated`; 1 way `motor_vehicle=destination`; 1 way `motorcar=no`; 4 way `motorcar=destination`; 228 way có `oneway`. Tất cả vẫn unknown cho tới khi kiểm tra nguồn hiện hành và tác động theo mode/hướng.
3. **Ưu tiên barrier:** 11 node gate/lift_gate/bollard ở trên; cần xác minh trạng thái, điều kiện đi qua, đối tượng được phép và các cạnh bị chia/cắt. Barrier `kerb`/`fence` cần phân loại riêng, không áp dụng như gate.
4. **Cần tìm entrance và vùng ngoài boundary:** snapshot hiện không có `entrance=*`, không có buffer và có thể bỏ đường cắt bbox. Cần nguồn chính thức về cổng/lối vào và hành lang kết nối trước khi lập danh sách đầy đủ.
5. **Nguồn để xin:** văn bản/nội quy hoặc xác nhận có ngày từ ĐHQGHN/VNU hay đơn vị quản lý cụ thể, phạm vi áp dụng rõ; nếu không công khai, thành viên dự án cần gửi câu hỏi chính thức và lưu phản hồi/URL/ngày. Bản đồ hiện trạng, bản quy hoạch, ảnh, hoặc việc nhìn thấy xe đi qua không đủ làm bằng chứng quyền lưu thông.

### Việc cần người phụ trách làm

- Xin VNU/đơn vị quản lý xác nhận các quy tắc theo foot, motorcycle, motorcar, giờ/điều kiện, chiều, barrier/gates và lối vào; yêu cầu chỉ rõ văn bản/phạm vi áp dụng.
- Khi có nguồn, ghi từng kết luận thành `segment × direction × mode × time/condition`, gồm URL/cơ quan, ngày truy cập, phạm vi hiệu lực, tag evidence, reason code và trạng thái review. Mâu thuẫn hoặc không truy nguyên được thì vẫn `unknown`.
- Không đổi `access_status` trong inventory và không bật cạnh cho route mặc định trước khi được review.
