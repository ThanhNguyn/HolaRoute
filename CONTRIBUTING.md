# Đóng góp cho HolaRoute

> **Áp dụng từ:** Phase 0 (12/12/2026)
> **Phạm vi:** tài liệu, dữ liệu, mã nguồn và báo cáo
> **Liên quan:** [Kế hoạch tổng thể](docs/KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md), [Chính sách dữ liệu](docs/policies/data-integrity.md)

Tài liệu này đủ để một người mới tiếp quản công việc chỉ bằng repo. Khi có mâu thuẫn, [kế hoạch tổng thể](docs/KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md) và quyết định đã chốt được ưu tiên; mọi thay đổi phạm vi phải có decision record.

## 1. Trước khi bắt đầu

1. Đọc `README.md`, kế hoạch tổng thể và file phase đang hoạt động.
2. Kiểm tra đầu vào của task: dữ liệu/snapshot/schema/quyết định đã có chưa.
3. Nếu thiếu đầu vào, chuyển task sang **Chờ đầu vào** hoặc **Cần xác minh**; không tự tạo dữ liệu thay thế.
4. Không làm trực tiếp trên `main`.

## 2. Nhánh

| Tiền tố | Dùng cho | Ví dụ |
|---|---|---|
| `plan/` | kế hoạch, tài liệu yêu cầu, quy trình | `plan/phase-0-requirements` |
| `data/` | snapshot, pipeline, kiểm kê dữ liệu | `data/osm-snapshot-20261212` |
| `feat/` | tính năng mã nguồn | `feat/dijkstra-engine` |
| `fix/` | sửa lỗi | `fix/access-oneway` |

Quy ước:

- Tên ngắn, có phase/task khi có thể: `feat/phase-4-astar`.
- Không gộp nhiều phase vào một nhánh.
- Không force-push lên nhánh người khác.
- Xóa nhánh sau khi merge.

## 3. Commit

Định dạng:

```text
<type>(<scope>): <mô tả ngắn>

<body: vì sao, ảnh hưởng, giới hạn>
<refs: phase/task ID, issue>
```

`type` hợp lệ: `docs`, `data`, `feat`, `fix`, `test`, `chore`, `bench`.
`scope` ví dụ: `phase-0`, `requirements`, `boundary`, `access`, `routing`, `api`, `web`.

Quy tắc:

- Một commit một mục đích; không trộn dữ liệu lớn với sửa mã.
- Không commit tệp tạm, khóa môi trường cá nhân, dữ liệu thô lớn.
- Ghi rõ nếu commit thay đổi schema/access/boundary.

## 4. Pull request

Mỗi PR phải có đủ:

- [ ] **Phase/task ID** và mục đích.
- [ ] **Tệp thay đổi** chính.
- [ ] **Cách kiểm tra**: lệnh chạy, fixture, kết quả mong đợi.
- [ ] **Snapshot/schema/API version** liên quan (nếu có).
- [ ] **Ảnh demo** hoặc log (nếu là UI/benchmark).
- [ ] **Giới hạn còn lại** và việc tiếp theo.
- [ ] Không có dữ liệu nguồn bị ghi đè; mọi chỉnh sửa thủ công có overlay/audit.
- [ ] Đã cập nhật file phase và nhật ký tổng thể.

Quy tắc review:

- Thay đổi thường: 1 người review.
- Thay đổi ảnh hưởng boundary, access, schema, mode, benchmark: ít nhất 1 reviewer + decision record.
- Không tự merge thay đổi quan trọng khi chưa được duyệt.
- Không merge nếu còn checklist nghiệm thu chưa đạt hoặc test chưa chạy.

## 5. Giao việc cho agent

Mỗi task phải có đủ 7 mục, không giao kiểu "làm toàn bộ HolaRoute":

```text
1. Bối cảnh: phase, task ID, mục tiêu
2. Đầu vào: đường dẫn, commit SHA, snapshot ID, schema/API version
3. Phạm vi sửa: file/thư mục được phép thay đổi
4. Đầu ra: file/module/report phải tạo
5. Kiểm thử: command, fixture, kết quả mong đợi
6. Giới hạn: điều không được tự suy đoán hoặc thay đổi
7. Bàn giao: cập nhật file phase, nhật ký, PR; không tự merge
```

Agent **không được** tự:

- Đổi boundary, buffer, CRS hoặc schema.
- Đổi quy tắc access hoặc biến `unknown` thành `allowed`.
- Bật mode mới, đổi phạm vi, thêm ngưỡng nghiệm thu.
- Sửa/xóa dữ liệu nguồn hoặc commit dữ liệu lớn.
- Tuyên bố hoàn thành khi thiếu test/bằng chứng.

## 6. Dữ liệu

- Raw lớn để ngoài Git; repo giữ script/query/manifest/checksum/fixture nhỏ.
- Manifest bắt buộc theo [chính sách dữ liệu](docs/policies/data-integrity.md).
- Tệp > 5 MB phải giải trình trong PR; > 20 MB cần nhóm duyệt.
- Không commit ảnh/bản đồ/PDF chưa rõ quyền phân phối.
- Mọi chỉnh sửa thủ công nằm ở `data/overlay/` với audit trail.

## 7. Tài liệu

- Viết tiếng Việt, giữ thuật ngữ kỹ thuật gốc khi cần (`snapshot`, `access`, `boundary`).
- Đầu tài liệu có block trạng thái: phase/task, trạng thái, ngày, nguồn.
- Dùng đường dẫn tương đối cho link nội bộ.
- Không trình bày kế hoạch/đặc tả như kết quả đã kiểm chứng.
- Số liệu phải kèm đơn vị, điều kiện, nguồn và ngày.
- Cập nhật `docs/NGUON_DU_LIEU_VA_TECH_STACK.md` khi thêm nguồn/công nghệ mới.

## 8. Kiểm tra tối thiểu

Chạy trước khi mở PR:

```bash
python scripts/check_docs.py
```

Script kiểm tra:

- Link tương đối trong Markdown có trỏ tới tệp tồn tại.
- Không có đường dẫn tuyệt đối kiểu ổ đĩa Windows.
- Các tài liệu bắt buộc của phase hiện có vẫn tồn tại.

Không thêm CI nặng chỉ để có badge. Nếu thêm workflow, phải chạy nhanh, ổn định và không cần secret.

## 9. Definition of Done

Một task chỉ được đánh dấu hoàn thành khi:

- [ ] Đầu ra tồn tại đúng đường dẫn và được link từ file phase.
- [ ] Có test/phương pháp kiểm tra và kết quả lưu lại.
- [ ] Có version/commit/snapshot để tái lập.
- [ ] Giới hạn/lỗi còn lại được ghi rõ.
- [ ] Không có giả định chưa xác minh bị viết như sự thật.
- [ ] File phase, nhật ký tổng thể và (nếu cần) decision record đã cập nhật.

## 10. Câu hỏi và báo lỗi

- Câu hỏi về yêu cầu: mở issue theo mẫu task, gắn nhãn `question`.
- Lỗi dữ liệu: ghi element ID, snapshot, ngày, mô tả, bằng chứng; **không tự sửa raw**.
- Mâu thuẫn tài liệu: dừng task phụ thuộc, tạo decision record, cập nhật nơi liên quan.
