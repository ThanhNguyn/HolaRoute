# Chính sách toàn vẹn dữ liệu

> **Phase:** 0 — Khởi tạo và chốt yêu cầu (task 0.3)
> **Trạng thái:** Nháp; áp dụng từ Phase 1
> **Ngày lập:** 12/12/2026

Chính sách này ràng buộc mọi người và agent làm việc trên dữ liệu HolaRoute. Mục tiêu: **không làm mất nguồn gốc, không tự cho phép đường chưa xác minh, không trộn quy hoạch với hiện trạng**.

## 1. Nguyên tắc gốc

1. **Không đoán**: tọa độ, ranh giới, cổng, POI, chiều đường, quyền tiếp cận, lịch xe buýt.
2. **Không ghi đè nguồn**: dữ liệu tải về là bất biến; mọi sửa đổi nằm ở lớp overlay riêng.
3. **Fail-closed**: thiếu tag/không chắc chắn → `unknown` → không vào tuyến mặc định.
4. **Tách lớp**: OSM, bản đồ VNU, quy hoạch 2019, xác minh độc lập, thực địa là các lớp riêng.
5. **Truy nguyên**: mọi kết luận phải trả lời được "ai, khi nào, từ nguồn nào, bằng phương pháp gì".
6. **Không tự nâng cấp trạng thái**: `osm_only` không tự thành `field_verified`.

## 2. Phân lớp dữ liệu

| Lớp | Nội dung | Được sửa? | Được vào routing? |
|---|---|---|---|
| `raw/` | PBF, OSM XML, GTFS gốc, PDF/ảnh nguồn | Không | Không trực tiếp |
| `derived/` | Bảng chuẩn hóa, inventory, graph | Chỉ qua script có version | Có, nếu qua kiểm tra |
| `overlay/` | Chỉnh sửa thủ công có chứng cứ | Có, có audit trail | Chỉ sau review |
| `planned/` | Số hóa quy hoạch 2019 | Có | **Không** |
| `reference/` | Ảnh/chú giải VNU, tài liệu văn bản | Không sửa | Không trực tiếp |

Quy ước thư mục (tạo khi phase tương ứng bắt đầu, không tạo hàng loạt thư mục rỗng):

```text
data/
├── raw/            # ngoài Git
├── metadata/       # manifest, checksum (commit)
├── derived/        # bảng/GeoParquet nhỏ hoặc manifest (commit có chọn lọc)
├── overlay/        # chỉnh sửa thủ công + audit (commit)
├── planned/        # lớp quy hoạch 2019 (commit nếu được phép)
└── fixtures/       # mẫu nhỏ để test (commit)
```

## 3. Manifest và truy nguyên

Mỗi snapshot phải có manifest với:

```text
source_id, source_url, retrieved_at_utc, data_timestamp,
bbox_or_boundary_id, query_or_extract, license, attribution,
sha256, tool_versions, transform_steps, feature_counts, known_gaps
```

- `sha256` tính trên tệp thô **trước** khi cắt/chuyển đổi.
- `retrieved_at_utc` ≠ `data_timestamp`.
- `license` không rõ thì ghi `license_unknown` và không phát hành lại.
- Manifest cũ không bị ghi đè; tạo bản ghi mới.

## 4. Trạng thái đối tượng và quy tắc sử dụng

| Trạng thái | Điều kiện gán | Routing mặc định |
|---|---|---|
| `field_verified` | Ảnh/khảo sát có ngày, người, vị trí; access rõ | Có, nếu profile cho phép |
| `independently_verified` | Ít nhất hai nguồn độc lập khớp | Có, nếu access rõ |
| `vnu_current_map` | Có trên bản đồ hiện trạng VNU, chưa kiểm độc lập | Chỉ sau khi kiểm hình học + access |
| `osm_only` | Chỉ có trong OSM | Chỉ khi access rõ và được profile chấp nhận; luôn cảnh báo |
| `under_construction` | Có nguồn nói đang thi công/hạn chế | Không, trừ khi có xác nhận mở |
| `planned_2019` | Chỉ có trên bản vẽ 2019 | **Không** |
| `unknown` | Không đủ bằng chứng | **Không** |

Không có trạng thái "mặc định là được phép". Một cạnh chỉ được đưa vào graph chính thức khi qua **access evaluator** và có trạng thái đủ điều kiện.

## 5. Chính sách quyền tiếp cận

Thứ tự xét (chi tiết và bảng truth-table sẽ chốt ở Phase 3, có test):

1. Quy định riêng theo phương tiện (`foot`, `motorcycle`).
2. Quy định phương tiện chung (`vehicle`, `motor_vehicle`).
3. Quy định tổng quát (`access`).
4. Loại đường và thuộc tính vật lý (`highway`, `steps`, `surface`, `barrier`).
5. Quy định có điều kiện (`*:conditional`) — nếu không đánh giá được thì `unknown`.

Quy tắc bắt buộc:

- `foot` và `motorcycle` được đánh giá **độc lập**, kể cả hai chiều.
- `vehicle=yes` không đè thẻ cụ thể hơn như `motorcycle=no`.
- Thiếu tag không đồng nghĩa `yes`.
- `private`, `destination`, `no`, `permit`… phải có ngữ nghĩa riêng; chưa rõ → `unknown`.
- Barrier/cổng chặn đường phải được xét ở cấp node và way.
- Mọi quyết định access phải lưu `<tag nguồn, rule, kết quả, lý do>` để audit.

## 6. Chỉnh sửa thủ công

Chỉ được sửa qua overlay, không sửa raw. Mỗi bản ghi overlay tối thiểu:

| Trường | Bắt buộc | Ghi chú |
|---|---|---|
| `overlay_id` | Có | Mã ổn định |
| `target_type`, `target_id` | Có | OSM node/way/relation hoặc feature ID |
| `field`, `old_value`, `new_value` | Có | Giữ cả giá trị cũ |
| `reason` | Có | Vì sao sửa |
| `evidence_type`, `evidence_url/path` | Có | Ảnh, văn bản, ngày |
| `verified_by`, `verified_at` | Có | Người và ngày |
| `status` | Có | `proposed`, `reviewed`, `applied`, `rejected` |
| `reviewer`, `reviewed_at` | Có khi `reviewed/applied` | Bắt buộc trước khi dùng |

Không có ngoại lệ cho "sửa nhanh để route chạy". Nếu route sai vì thiếu dữ liệu, ghi issue và để trạng thái `unknown`.

## 7. Quy hoạch 2019

- Chỉ dùng làm lớp tham chiếu định hướng và đối chiếu.
- Không tạo cạnh, không gán access, không xác định lối vào từ bản vẽ.
- Nếu georeference, lưu riêng trong `data/planned/` và ghi rõ phương pháp, sai số, người thực hiện.
- Mọi đối tượng chỉ có trong lớp này mang `planned_2019` và bị loại khỏi graph hiện trạng.

## 8. Git và dung lượng

- Không commit PBF, OSM XML lớn, GTFS lớn, GraphML lớn, ảnh/bản đồ nguồn chưa rõ license.
- Commit: script, query, schema, manifest, checksum, báo cáo, fixture nhỏ, GeoJSON boundary nhỏ.
- Ngưỡng cảnh báo: tệp > 5 MB phải giải trình trong PR; > 20 MB phải có phê duyệt của nhóm.
- Không dùng Git LFS cho dữ liệu nguồn khi chưa có quyết định phân phối.

## 9. Ghi công và giấy phép

- OSM: "© OpenStreetMap contributors", liên kết ODbL ở bản đồ và báo cáo.
- VNU: chỉ dùng nội bộ nếu chưa có văn bản cho phép; ghi nguồn/ngày/URL.
- GTFS: giữ license gốc; không phân phối lại nếu license không rõ.
- DIMACS/SNAP/KONECT: giữ citation và điều kiện của từng bộ.

## 10. Review và decision record

Các thay đổi sau **bắt buộc** có decision record và review:

- Ranh giới nghiên cứu/buffer.
- Schema node/edge, CRS, đơn vị.
- Quy tắc access hoặc thay đổi kết quả access hàng loạt.
- Thêm/bớt mode, objective.
- Đổi phiên bản snapshot/graph dùng cho benchmark.
- Bất kỳ chỉnh sửa thủ công ảnh hưởng tới tuyến.

Mẫu decision record tối thiểu: `mã, ngày, người đề xuất, bối cảnh, các lựa chọn, quyết định, hệ quả, bằng chứng, người duyệt`.

## 11. Việc bị cấm

- Tự thêm cạnh nối để giảm số component.
- Tự đổi `unknown` thành `allowed`.
- Dùng ảnh bản đồ làm dữ liệu tọa độ.
- Gọi kế hoạch/đặc tả là kết quả đã kiểm chứng.
- Trình bày thời gian ước tính như giao thông thực tế.
- Commit dữ liệu thô lớn hoặc tệp không rõ license.
