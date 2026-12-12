# Ma trận nghiệm thu

> **Phase:** 0 — Khởi tạo và chốt yêu cầu (task 0.2, 0.5)
> **Trạng thái:** Nháp; **chưa có mục nào được nghiệm thu chính thức**
> **Ngày lập:** 12/12/2026

Ma trận này nối ba thứ: **yêu cầu** → **giai đoạn sở hữu** → **bằng chứng phải nộp**. Không dùng phần trăm hay ngưỡng tự đặt; ngưỡng định lượng chỉ lấy từ đề bài/rubric.

## 1. Cổng nghiệm thu Phase 0

| # | Tiêu chí | Bằng chứng | Trạng thái |
|---:|---|---|---|
| 1 | Mọi yêu cầu bắt buộc có mã và phase sở hữu | [assignment-traceability.md](assignment-traceability.md) | **Đạt một phần** — đã gán mã/phase, nhưng nguồn gốc chưa đối chiếu |
| 2 | Yêu cầu định lượng giữ nguyên điều kiện/đơn vị | Mục 4 của assignment-traceability | **Đạt** — 10^4, 10^6, 15 phút, 5 ms, 100 lần, 10^3 được chép nguyên |
| 3 | Không tự bịa ngưỡng nghiệm thu | Không có ngưỡng mới trong tài liệu requirements | **Đạt** |
| 4 | Câu chưa rõ có người phụ trách | [open-questions.md](open-questions.md) | **Đạt một phần** — có owner, chưa có câu trả lời |
| 5 | Phạm vi sản phẩm và use case rõ, có nhánh lỗi | [product-scope.md](product-scope.md), [use-cases.md](use-cases.md) | **Đạt (nháp)** |
| 6 | Mode và objective là hai lựa chọn độc lập | product-scope mục 5; use-cases UC-03 | **Đạt (nháp)** |
| 7 | Tính năng mở rộng không nằm trong tiêu chí phát hành đầu | product-scope mục 4.2, 9 | **Đạt (nháp)** |
| 8 | Hiện trạng và quy hoạch tách riêng | [../data-sources.md](../data-sources.md), [../policies/data-integrity.md](../policies/data-integrity.md) | **Đạt (nháp)** |
| 9 | Mọi kết luận dữ liệu có nguồn/ngày/phương pháp | [../evidence/evidence-status.md](../evidence/evidence-status.md) | **Đạt một phần** — nhiều mục `unknown`/`needs_verification` được giữ nguyên |
| 10 | Có chính sách truy nguyên và ghi công | [../policies/data-integrity.md](../policies/data-integrity.md) | **Đạt (nháp)** |
| 11 | Có thể tiếp quản công việc chỉ bằng repo | [CONTRIBUTING.md](../../CONTRIBUTING.md), mẫu issue/PR | **Đạt (nháp)** |
| 12 | Task giao agent đủ đầu vào/đầu ra/giới hạn | Mẫu trong CONTRIBUTING | **Đạt (nháp)** |
| 13 | Không bắt đầu graph engine chỉ vì có kế hoạch | Không có mã nguồn engine trong Phase 0 | **Đạt** |
| 14 | Có quyết định Go / Go có điều kiện / No-Go | [../reports/phase-00-review.md](../reports/phase-00-review.md) | **Đề xuất Go có điều kiện**, chờ nhóm duyệt |

## 2. Nghiệm thu sản phẩm theo yêu cầu

Trạng thái mặc định là `chưa kiểm` vì Phase 0 chưa viết mã. Cột "Chặn phát hành" cho biết mục nào không được phép thiếu khi demo.

| Mã | Tiêu chí nghiệm thu | Phase | Bằng chứng bắt buộc | Chặn phát hành | Trạng thái |
|---|---|---|---|---|---|
| REQ-F-001 | Snapshot OSM tái lập, có manifest/checksum; graph dựng được từ snapshot | 2, 3 | `data/metadata/osm-snapshot.json`, script, graph artifact | Có | `chưa kiểm` |
| REQ-F-002 | Chọn điểm/tìm kiếm, trả tuyến + chiều dài + thời gian ước tính | 5, 6 | E2E test + ảnh | Có | `chưa kiểm` |
| REQ-F-003 | Đi bộ và xe máy có tập cạnh riêng; tránh vùng hoạt động | 3, 4, 6 | Access tests + route audit + ảnh | Có | `chưa kiểm` |
| REQ-F-004 | Hiển thị vùng đỉnh đã duyệt khi so sánh thuật toán | 4, 6 | Ảnh + search stats | Không | `chưa kiểm` |
| REQ-F-005 | Định tuyến theo giờ khởi hành (nếu bắt buộc) | 4, 8 | Test FIFO + báo cáo | **Chờ Q-003/Q-015** | `chưa kiểm` |
| REQ-F-006 | `k` tuyến thay thế không lặp, lọc trùng | 4 | Test + fixture | **Chờ Q-003** | `chưa kiểm` |
| REQ-F-007 | Transit đi bộ + xe buýt (mở rộng) | 10 | GTFS validator + đối chiếu | Không | `ngoài bản đầu` |
| REQ-F-008 | mode × objective độc lập | 4, 5, 6 | Contract test + ảnh | Có | `chưa kiểm` |
| REQ-F-009 | Hiển thị trạng thái dữ liệu, không auto-hợp lệ hóa | 3, 6 | Route audit + ảnh | Có | `chưa kiểm` |
| REQ-ALG-001 | Dijkstra + chứng minh + độ phức tạp | 4 | Code + proof + fixture | Có | `chưa kiểm` |
| REQ-ALG-002 | A* + chứng minh heuristic + khớp Dijkstra | 4 | Code + proof + property test | Có | `chưa kiểm` |
| REQ-ALG-003 | Bidirectional/ALT/CH + chứng minh (nếu bắt buộc) | 4 | Code + proof + benchmark | **Chờ Q-003** | `chưa kiểm` |
| REQ-ALG-004 | Time-dependent Dijkstra + FIFO (nếu bắt buộc) | 4 | Code + proof + phản ví dụ | **Chờ Q-003** | `chưa kiểm` |
| REQ-ALG-005 | Yen k-shortest + chứng minh (nếu bắt buộc) | 4 | Code + proof + fixture | **Chờ Q-003** | `chưa kiểm` |
| REQ-ALG-006 | CSA/RAPTOR (mở rộng) | 10 | Code + proof + đối chiếu | Không | `ngoài bản đầu` |
| REQ-EVAL-001 | 10^4 truy vấn khớp Dijkstra; báo thời gian và số đỉnh | 8 | Benchmark log + bảng | Có | `chưa kiểm` |
| REQ-EVAL-002 | OSM thành phố + DIMACS ~10^6: <15 phút, <5 ms, ≥100× | 4, 8 | Harness + hardware + checksum | **Chờ Q-012/Q-013/Q-014** | `chưa kiểm` |
| REQ-EVAL-003 | So sánh OSRM cùng snapshot | 8 | Báo cáo đối chứng | **Chờ Q-002** | `chưa kiểm` |
| REQ-EVAL-004 | 10^3 truy vấn GTFS khớp Dijkstra mở rộng (mở rộng) | 10 | Benchmark + feed version | Không | `ngoài bản đầu` |
| REQ-PROD-001 | Ứng dụng web chạy được, bản đầu foot + motorcycle | 6, 9 | Demo + hướng dẫn chạy | Có | `chưa kiểm` |
| REQ-PROD-002 | Không có tổ hợp mode/objective ẩn | 5, 6 | UI + contract test | Có | `chưa kiểm` |
| REQ-PROD-003 | Kết quả có version/provenance/warnings | 5 | Schema + contract test | Có | `chưa kiểm` |
| REQ-DATA-001 | Manifest đầy đủ cho mọi snapshot | 1, 2 | `data/metadata/*.json` | Có | `chưa kiểm` |
| REQ-DATA-002 | Giữ raw tags/IDs; không ghi đè nguồn | 2 | Schema + test + review PR | Có | `chưa kiểm` |
| REQ-DATA-003 | Unknown fail-closed | 3 | Access tests + route audit | Có | `chưa kiểm` |
| REQ-DATA-004 | `planned_2019` không vào graph hiện trạng | 1, 3 | Lớp riêng + test | Có | `chưa kiểm` |
| REQ-DATA-005 | Không commit dữ liệu thô/artifact lớn | 0, 2 | `.gitignore` + review | Có | `đạt (0)` |
| REQ-REPORT-001 | Báo cáo/trình bày đúng mẫu học phần | 8, 9 | Báo cáo + slide | Có | **Chờ SRC-004** |

## 3. Nghiệm thu theo gói việc Phase 0

| Gói | Đầu ra | Trạng thái | Bằng chứng |
|---|---|---|---|
| 0.1 | `source-documents.md`, `assignment-traceability.md`, `open-questions.md` | **Đạt một phần** — thiếu đề bài/rubric gốc | Thư mục `docs/requirements/` |
| 0.2 | `product-scope.md`, `use-cases.md`, `acceptance-matrix.md` | **Đạt (nháp)** | Thư mục `docs/requirements/` |
| 0.3 | `data-sources.md`, `evidence-status.md`, `data-integrity.md` | **Đạt (nháp)** | `docs/data-sources.md`, `docs/evidence/`, `docs/policies/` |
| 0.4 | `CONTRIBUTING.md`, mẫu issue/PR, quy ước Git | **Đạt (nháp)** | `CONTRIBUTING.md`, `.github/` |
| 0.5 | `phase-00-review.md`, danh sách quyết định, đầu vào Phase 1 | **Đạt (nháp)** | `docs/reports/phase-00-review.md` |

## 4. Điều kiện để đổi trạng thái sang "Hoàn thành"

1. Nhóm duyệt toàn bộ tài liệu trên (hoặc ghi rõ mục sửa).
2. Nhận SRC-001…SRC-004, cập nhật `source-documents.md` và đối chiếu lại ma trận yêu cầu.
3. Trả lời hoặc chấp nhận treo có thời hạn các câu Q-001…Q-006.
4. Ghi quyết định Go/Go có điều kiện vào báo cáo Phase 0 và nhật ký tổng thể.
