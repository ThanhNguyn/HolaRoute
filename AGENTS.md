# AGENTS.md — Luật làm việc cho AI Agent (HolaRoute)

> Áp dụng cho **toàn bộ dự án HolaRoute (Phase 0–10)**. Mặc định bật **`ponytail`** ([`ThanhNguyxnOrg/agent-skills`](https://github.com/ThanhNguyxnOrg/agent-skills)) để code/docs gọn nhất và chống AI slop.

---

## 1. Bản đồ repo & nguồn chuẩn

- **Đề cương & ma trận yêu cầu:** [`docs/de-cuong-giai-doan-1.md`](docs/de-cuong-giai-doan-1.md), [`docs/ke-hoach/phase-00-khoi-tao-va-chot-yeu-cau.md`](docs/ke-hoach/phase-00-khoi-tao-va-chot-yeu-cau.md).
- **Trạng thái & checklist từng phase:** [`docs/KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md`](docs/KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md), [`docs/ke-hoach/README.md`](docs/ke-hoach/README.md) (`phase-01..10`).
- **Đặc tả & tech stack:** [`docs/dinh-tuyen-da-phuong-tien.md`](docs/dinh-tuyen-da-phuong-tien.md), [`docs/NGUON_DU_LIEU_VA_TECH_STACK.md`](docs/NGUON_DU_LIEU_VA_TECH_STACK.md).
- **Cấu trúc mã nguồn:** `data/` (manifests, boundary, derived; `raw/` ngoài Git), `scripts/` (GIS/QA), `engine/` (lõi Python/C++20 + Lean 4), `api/` (FastAPI), `web/` (React + TS), `tests/` (unit/property/mutation/E2E), `benchmarks/` (`N1–N4`, `R8`).

---

## 2. Phân công cố định toàn dự án (`R9`)

Mỗi agent chỉ sửa file thuộc task được giao; **không** tự ý sửa đè phần của thành viên khác.

| Thành viên | Phụ trách xuyên suốt dự án | Thư mục / Phạm vi chính | Reviewer |
|---|---|---|---|
| **Nguyễn Tuấn Thành** *(25112107 – Nhóm trưởng)* | Điều phối, kiến trúc `R2`, API & Web (`F2/F4/R6`), đóng gói/triển khai (`R4/R7`), báo cáo & bảo vệ (`CLO5`) | `api/`, `web/`, `docs/de-cuong*`, `docs/reports/` (tổng hợp), `Dockerfile`/README | Thịnh hoặc Trí |
| **Nguyễn Quang Thịnh** *(25112108)* | Dữ liệu GIS/OSM, pipeline `F1`, `access` 3 mode (`F3`), speed profile (`F5`), GTFS (`F7`), nguồn/giấy phép (`R5`), thực nghiệm & OSRM (`N1–N4`, `R8`) | `data/`, `scripts/`, `benchmarks/` | Thành |
| **Bùi Minh Trí** *(25112116)* | Mô hình đồ thị, tự cài lõi `T1–T6` (`R1`: Python + C++20 cho `N2`), chứng minh `M1–M7`, **Lean 4 (`M6`, định lý `T2` A*)**, kiểm thử lõi (`R3` ≥ 85% branch coverage, property/mutation) | `engine/`, `tests/`, `docs/proofs/` | Thành |

- **Quy tắc nhánh Git:** Nếu nhánh tổng hợp `phase-N` tồn tại, nhánh con đặt tên bằng gạch ngang (`phase-N-ten-task`, **không** dùng `phase-N/...`). Mọi PR vào `main` cần ≥ 1 thành viên khác duyệt (`R9`).

---

## 3. Luật bất biến toàn dự án (chống loạn)

1. **Tách bạch địa bàn & dữ liệu:** ĐHQGHN Hòa Lạc = sản phẩm (`F2–F6`); OSM Hà Nội = `F1` city-wide + `N2/N3`; DIMACS 9th FLA = `N2`; World Bank Hanoi GTFS (2018) = `F7/N4` lịch sử (ghi rõ không phải lịch 2026). Không trộn chung manifest/graph giữa các bộ dữ liệu.
2. **Đủ phạm vi bắt buộc:** Cả 3 mode (**đi bộ, xe máy, ô tô**) + `F5` (FIFO) + `F6` (Yen `k` tuyến) + `F7` (CSA walk–bus) + `T1–T6` + Lean 4 (`M6`) đều bắt buộc ở bản đầu. Chỉ xe đạp, Hub Labeling, CRP thuộc Phase 10.
3. **Dữ liệu & quyền đi (`access`):** Thiếu bằng chứng thì giữ `unknown` (fail-closed); **cấm** suy `unknown` thành `allowed`. Đường `planned_2019` / `QĐ 878` / `highway=construction` / `highway=proposed` **cấm** đưa vào đồ thị hiện trạng.
4. **Lõi tự cài (`R1`):** `T1–T6` do nhóm tự cài trong `engine/`; NetworkX/OSRM chỉ dùng làm oracle đối chứng.

---

## 4. Luật chống slop (`/ponytail` + `ThanhNguyxnOrg/agent-skills`)

- **Ngắn nhất giải quyết trọn bài (`ponytail`):** Không thêm wrapper, abstraction, config hay file `.md` mới khi chưa được yêu cầu; không viết script nghìn dòng cho việc nhỏ; không commit `data/raw/`, `*.pbf`, `*.gr.gz` hay `report.html` sinh tự động; giữ `eol=lf` cho `.csv/.json/.geojson` (`.gitattributes`).
- **Trung thực kiểm chứng (`verification-before-completion`):** Không bịa số liệu/benchmark; chỉ đánh `[x]` hoặc báo "pass" sau khi đã chạy lệnh kiểm tra thật trên bản sửa cuối.
- **Skills theo tầng:** Lõi `engine/` (`test-driven-development`, `incremental-implementation`), sửa lỗi (`diagnosing-bugs`), tối ưu C++20/CH (`performance-optimization`), API `api/` (`security-and-hardening`), UI `web/` (`frontend-ui-engineering`, `impeccable`, `webapp-testing`), review PR (`code-review`, `code-review-and-quality`).
- **Chốt cuối mỗi lượt:** Ghi 1–2 dòng nêu rõ phần chưa chạy/chưa kiểm tra và rủi ro còn lại.
