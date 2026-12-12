# Biên bản nghiệm thu Phase 0

> **Phase:** 0 — Khởi tạo và chốt yêu cầu (task 0.5)
> **Ngày lập:** 12/12/2026
> **Người lập:** Agent (nháp), chờ nhóm duyệt
> **Nhánh:** `plan/phase-0-requirements`
> **Quyết định đề xuất:** **Go có điều kiện** — được bắt đầu Phase 1, chưa được khóa tiêu chí học phần

## 1. Tóm tắt

Phase 0 đã tạo bộ tài liệu yêu cầu, phạm vi, use case, chính sách dữ liệu và quy trình cộng tác. Tất cả đầu ra bắt buộc đều tồn tại trong repo và có link. Tuy nhiên **đề bài gốc và rubric chưa có**, nên:

- Các yêu cầu F1–F9, T1–T6, N1–N4 mới ở mức **nguồn thứ cấp**, chưa đối chiếu tệp gốc.
- Mức bắt buộc của T3–T6 và các ngưỡng hiệu năng vẫn là câu hỏi mở.
- Chưa có dữ liệu GIS, snapshot hay mã nguồn nào được tạo trong Phase 0.

Không có graph engine nào được bắt đầu. Không có dữ liệu nào bị tải, sửa hoặc trình bày như đã xác minh.

## 2. Đầu ra và trạng thái

| Gói | Đầu ra | Đường dẫn | Trạng thái |
|---|---|---|---|
| 0.1 | Danh mục tài liệu nguồn | [docs/requirements/source-documents.md](../requirements/source-documents.md) | Có; SRC-001…004 thiếu |
| 0.1 | Ma trận truy nguyên yêu cầu | [docs/requirements/assignment-traceability.md](../requirements/assignment-traceability.md) | Có; chưa đối chiếu đề bài gốc |
| 0.1 | Câu hỏi mở | [docs/requirements/open-questions.md](../requirements/open-questions.md) | Có; 16 câu, có owner |
| 0.2 | Phạm vi sản phẩm | [docs/requirements/product-scope.md](../requirements/product-scope.md) | Có (nháp) |
| 0.2 | Ca sử dụng | [docs/requirements/use-cases.md](../requirements/use-cases.md) | Có (nháp); 11 UC, có nhánh lỗi |
| 0.2 | Ma trận nghiệm thu | [docs/requirements/acceptance-matrix.md](../requirements/acceptance-matrix.md) | Có (nháp) |
| 0.3 | Danh mục nguồn dữ liệu | [docs/data-sources.md](../data-sources.md) | Có (nháp); chưa có snapshot |
| 0.3 | Sổ trạng thái bằng chứng | [docs/evidence/evidence-status.md](../evidence/evidence-status.md) | Có (nháp) |
| 0.3 | Chính sách toàn vẹn dữ liệu | [docs/policies/data-integrity.md](../policies/data-integrity.md) | Có (nháp) |
| 0.4 | Hướng dẫn đóng góp | [CONTRIBUTING.md](../../CONTRIBUTING.md) | Có (nháp) |
| 0.4 | Mẫu issue/PR | [.github/ISSUE_TEMPLATE/task.md](../../.github/ISSUE_TEMPLATE/task.md), [.github/pull_request_template.md](../../.github/pull_request_template.md) | Có |
| 0.4 | Kiểm tra tài liệu tối thiểu | [scripts/check_docs.py](../../scripts/check_docs.py), [.github/workflows/docs-check.yml](../../.github/workflows/docs-check.yml) | Có; đã chạy |
| 0.4 | Chính sách Git/dữ liệu | [.gitignore](../../.gitignore), CONTRIBUTING mục 2–6 | Có |
| 0.5 | Biên bản này | `docs/reports/phase-00-review.md` | Có (nháp) |

## 3. Kiểm tra cổng nghiệm thu

| # | Tiêu chí | Kết quả | Ghi chú |
|---:|---|---|---|
| 1 | Các gói việc có trạng thái rõ ràng | **Đạt** | Bảng mục 2 |
| 2 | Tất cả đầu ra cần thiết tồn tại và có link | **Đạt** | Trừ đề bài/rubric gốc là đầu vào, không phải đầu ra |
| 3 | Test/phương pháp kiểm tra đã chạy, có kết quả | **Đạt** | `python scripts/check_docs.py` — xem mục 7 |
| 4 | Lỗi còn lại được phân loại | **Đạt** | Mục 5, 6 |
| 5 | Không có giả định chưa xác minh bị trình bày như sự thật | **Đạt một phần** | Đã đánh dấu `secondary`/`unknown`; vẫn phải đối chiếu đề bài gốc |
| 6 | File phase và kế hoạch tổng thể đã cập nhật | **Đạt** | Cập nhật cùng commit |
| 7 | Có quyết định Go / Go có điều kiện / No-Go | **Đề xuất Go có điều kiện** | Chờ nhóm duyệt |
| 8 | Không còn yêu cầu bắt buộc vô chủ | **Đạt một phần** | Mọi REQ có phase; nhưng mức bắt buộc của T3–T6 chưa chốt |
| 9 | Điểm chờ xác minh có người phụ trách | **Đạt** | Q-001…Q-016 có owner, phần lớn là nhóm |
| 10 | Không bắt đầu graph engine chỉ vì có kế hoạch | **Đạt** | Không có mã nguồn engine |

## 4. Quyết định trong Phase 0

| Mã | Quyết định | Trạng thái | Căn cứ |
|---|---|---|---|
| D-10 | Dùng mã yêu cầu ổn định `REQ-F-*`, `REQ-ALG-*`, `REQ-EVAL-*`, `REQ-DATA-*`, `REQ-PROD-*` trong mọi tài liệu. | Đề xuất, chờ duyệt | Task 0.1 yêu cầu mã ổn định |
| D-11 | Phân mức bằng chứng E0–E4 và trạng thái `osm_only`/`vnu_current_map`/`independently_verified`/`field_verified`/`planned_2019`/`unknown` là từ vựng bắt buộc. | Đề xuất, chờ duyệt | Task 0.3 |
| D-12 | Phase 0 dùng nhánh `plan/*`; PR phải có phase/task, test, bằng chứng và giới hạn; không tự merge thay đổi boundary/access/schema/mode. | Đề xuất, chờ duyệt | Task 0.4 |
| D-13 | Chưa khóa ngưỡng hiệu năng/acceptance ngoài các con số đã nêu trong README; mọi bổ sung phải có decision record. | Đề xuất, chờ duyệt | D-09, task 0.5 |
| D-14 | Quyết định Phase 0: **Go có điều kiện**. | **Chờ nhóm duyệt** | Mục 5 |
| D-15 | Thống nhất từ vựng trạng thái dữ liệu: `field_verified`, `independently_verified`, `vnu_current_map`, `osm_only`, `under_construction`, `planned_2019`, `unknown`; ngừng dùng `existing_verified`/`shown_on_current_map` trong tài liệu mới. | Đề xuất, chờ duyệt | Task 0.5, rà soát chéo |

Các quyết định D-01…D-09 trong [kế hoạch tổng thể](../KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md) vẫn giữ nguyên, không thay đổi.

### 4.1. Rà soát chéo tài liệu

| Vấn đề | Tài liệu | Cách xử lý |
|---|---|---|
| README nói "khu vực ưu tiên giai đoạn đầu là khuôn viên VNU", trong khi D-01 chốt phạm vi toàn khu đô thị | [README](../../README.md) | Đã sửa README: phạm vi nghiên cứu là toàn khu đô thị; khuôn viên là khu trình diễn chính. D-01 giữ nguyên. |
| README liệt kê `docs/project-scope.md` trong cấu trúc dự kiến | [README](../../README.md) mục 12 | Đã cập nhật cây thư mục theo đầu ra thật (`docs/requirements/`, `docs/evidence/`, `docs/policies/`, `docs/reports/`). |
| Hai bộ từ vựng trạng thái dữ liệu | đặc tả định tuyến, tech stack, khảo sát | Đã chuyển sang bộ chuẩn tại [evidence-status.md](../evidence/evidence-status.md) mục 1.1; ghi D-15. |
| "Giai đoạn 0" trong README (khảo sát khả thi dữ liệu) khác "Phase 0" trong roadmap (yêu cầu) | README mục 10 vs `docs/ke-hoach/` | Không phải mâu thuẫn phạm vi: README "Giai đoạn 0" tương ứng Phase 1 của roadmap. Giữ nguyên cách gọi lịch sử, ánh xạ khi trích dẫn. |
| README mục 2 ghi nhóm 3–4 sinh viên; bảng thành viên có 3 người | README mục 3 | Không mâu thuẫn; 3 người nằm trong khoảng cho phép. |

## 5. Điều kiện của quyết định Go có điều kiện

Được phép:

- Bắt đầu Phase 1: xác minh boundary, snapshot OSM, kiểm kê access, đối chiếu VNU, audit topology.
- Dùng các tài liệu Phase 0 làm quy trình làm việc.

**Chưa được phép:**

- Khóa phạm vi chấm điểm, mức bắt buộc của T3–T6, hoặc báo cáo là "đã đối chiếu rubric".
- Tuyên bố dữ liệu Hòa Lạc đủ cho đi bộ/xe máy trước kết quả Phase 1.
- Bắt đầu Phase 2–4 hoặc viết engine khi Phase 1 chưa có Go.

Điều kiện để chuyển sang trạng thái "Hoàn thành":

1. Nhóm cung cấp SRC-001…SRC-004 (đề bài, rubric, hướng dẫn, mẫu báo cáo).
2. Đối chiếu lại `assignment-traceability.md`; đóng hoặc chấp nhận treo Q-001…Q-006.
3. Nhóm duyệt D-10…D-14 và ký biên bản này.

## 6. Rủi ro còn lại

| Rủi ro | Mức | Ảnh hưởng | Cách xử lý | Owner |
|---|---|---|---|---|
| Thiếu đề bài/rubric | Cao | Sai mức bắt buộc, sai trọng số, thiếu hạng mục chấm | Nhận tệp, đối chiếu, cập nhật ma trận | Nhóm trưởng |
| Yêu cầu T3–T6 chưa rõ | Cao | MVP có thể thiếu hoặc phình | Trả lời Q-003 trước Phase 4 | Nhóm + giảng viên |
| Boundary chưa xác minh | Cao | Toàn bộ snapshot/coverage sai phạm vi | Phase 1.1, không dùng way/923220611 khi chưa kiểm | Phase 1 |
| License VNU/ảnh bản đồ chưa rõ | Trung bình | Không được phát hành lại | Chỉ dùng nội bộ; xin phép nếu cần | Nhóm |
| Kỳ vọng "traffic realtime" | Trung bình | Tuyên bố quá mức | Giữ nhãn "ước tính"; nêu giới hạn trong UI/báo cáo | Nhóm |
| Benchmark vượt máy nhóm | Trung bình | Không đạt 15 phút/5 ms | Đo trước, ghi cấu hình, báo cáo trung thực | Phase 4/8 |

## 7. Bằng chứng kiểm tra

| Kiểm tra | Cách chạy | Kết quả |
|---|---|---|
| Link Markdown nội bộ | `python scripts/check_docs.py` | Đạt — xem log khi chạy |
| Đường dẫn tuyệt đối Windows | cùng script | Đạt |
| Tài liệu bắt buộc Phase 0 | cùng script | Đạt |
| Không có dữ liệu thô trong Git | `git status`, `.gitignore` | Đạt — Phase 0 không tạo dữ liệu |

## 8. Bàn giao Phase 1

### 8.1. Đầu vào đã có

- Quy trình và chính sách dữ liệu: [data-integrity.md](../policies/data-integrity.md).
- Danh mục nguồn và URL: [data-sources.md](../data-sources.md).
- Sổ bằng chứng và các mục `unknown`: [evidence-status.md](../evidence/evidence-status.md).
- Ứng viên boundary: OSM `way/923220611` — **chưa xác minh**.
- Nguồn tham chiếu VNU và bản vẽ 2019 — **chưa tải/kiểm định**.

### 8.2. Giả định được phép dùng

- Phạm vi địa lý là toàn khu ĐHQGHN Hòa Lạc (D-01).
- Đi bộ và xe máy là mode ưu tiên, nhưng chỉ bật khi dữ liệu đủ (D-05).
- Mode và objective độc lập (D-06).
- Quy hoạch 2019 không phải hiện trạng (D-04).
- Thời gian nhanh nhất là ước tính (nguyên tắc 5).

### 8.3. Giả định bị cấm

- OSM `way/923220611` là boundary chính thức.
- Bản đồ VNU là field verification.
- Thiếu tag OSM nghĩa là được đi.
- Đường trên bản vẽ 2019 đang tồn tại.
- Có GTFS hiện hành cho xe buýt nội khu.
- Đã có kết quả benchmark/độ phủ dữ liệu.

### 8.4. Việc đầu tiên của Phase 1

1. Task 1.1 — tải và kiểm hình học `way/923220611`; tìm nguồn boundary chính thức.
2. Task 1.2 — snapshot OSM theo boundary đã xác minh, có manifest/checksum.
3. Ghi mọi kết quả vào `docs/evidence/boundary-sources.md` và `data/metadata/`.

## 9. Chữ ký duyệt (chưa có)

| Vai trò | Tên | Quyết định | Ngày |
|---|---|---|---|
| Nhóm trưởng | Nguyễn Tuấn Thành | Chưa duyệt | — |
| Thành viên | Nguyễn Quang Thịnh | Chưa duyệt | — |
| Thành viên | Bùi Minh Trí | Chưa duyệt | — |
| Giảng viên (nếu cần) | — | — | — |

> Biên bản này là **đề xuất của agent**, không phải nghiệm thu chính thức. Chỉ có hiệu lực khi nhóm điền mục 9 và cập nhật trạng thái Phase 0.
