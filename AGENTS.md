# AGENTS.md — Luật làm việc cho AI Agent tại HolaRoute

> Đọc file này **trước mọi tác vụ**. Mặc định bật **`ponytail`** ([`ThanhNguyxnOrg/agent-skills`](https://github.com/ThanhNguyxnOrg/agent-skills)) để code/docs gọn nhất và không sinh slop.

---

## 1. Bản đồ repo (đọc đúng chỗ, không sửa nhầm)

- **Nguồn chuẩn yêu cầu & phạm vi:** [`docs/de-cuong-giai-doan-1.md`](docs/de-cuong-giai-doan-1.md) và [`docs/ke-hoach/phase-00-khoi-tao-va-chot-yeu-cau.md`](docs/ke-hoach/phase-00-khoi-tao-va-chot-yeu-cau.md).
- **Trạng thái & tiến độ:** [`docs/KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md`](docs/KE_HOACH_VA_NHAT_KY_TRIEN_KHAI.md) và [`docs/ke-hoach/README.md`](docs/ke-hoach/README.md).
- **Đặc tả kỹ thuật:** [`docs/dinh-tuyen-da-phuong-tien.md`](docs/dinh-tuyen-da-phuong-tien.md) (quy tắc 3 mode, trọng số, API) và [`docs/NGUON_DU_LIEU_VA_TECH_STACK.md`](docs/NGUON_DU_LIEU_VA_TECH_STACK.md) (stack & nguồn dữ liệu).
- **Bằng chứng Phase 1:** `data/manifests/*.json`, `data/derived/roads-inventory.csv` (SHA-256 chuẩn LF), `docs/reports/` (`vnu-osm-differences.md`, `access-rules-review.md`, `routing-coverage.md`, `hoa-lac-data-audit.md`).

---

## 2. Luật chống loạn (đặc thù HolaRoute)

1. **Không nhầm địa bàn & vai trò dữ liệu:**
   - **ĐHQGHN Hòa Lạc** = sản phẩm & demo (`F2–F6`).
   - **OSM Hà Nội** = `F1` city-wide + benchmark `N2/N3` (lưu tách biệt, không trộn với Hòa Lạc).
   - **DIMACS 9th FLA** = benchmark `N2` (~10⁶ đỉnh có trọng số). **World Bank Hanoi GTFS (2018)** = lịch sử cho `F7/N4` (phải ghi rõ không phải lịch 2026).
   - **Quy hoạch 2019 / `QĐ 878` / `highway=construction` / `highway=proposed`:** tách riêng, **cấm** đưa vào đồ thị định tuyến hiện trạng.
2. **Không cắt bớt phạm vi bắt buộc:** Cả 3 mode (**đi bộ, xe máy, ô tô**) + `F5` (time-dependent FIFO) + `F6` (Yen `k` tuyến) + `F7` (GTFS walk–bus) + `T1–T6` + Lean 4 (`M6`, định lý `T2` A*) đều bắt buộc ở bản đầu. Chỉ xe đạp, Hub Labeling, CRP thuộc Phase 10.
3. **Fail-closed với `access`:** Thiếu bằng chứng thì giữ `unknown`; **cấm** tự suy diễn `unknown` thành `allowed`.
4. **Lõi tự cài (`R1`):** `T1–T6` phải tự cài trong `engine/` (Python tham chiếu + C++20 cho `N2`); NetworkX/OSRM chỉ dùng đối chứng.
5. **Đúng phân công & Git (`R9`):** Thịnh (dữ liệu/GIS/GTFS/N1–N4), Trí (lõi `T1–T6`/Lean 4/`R3`), Thành (nhóm trưởng, `api/`/`web/`/báo cáo & reviewer chính). Làm trên nhánh con dùng dấu gạch ngang (vd `phase-2-ten-task`, **không** dùng `phase-2/...` nếu nhánh `phase-2` tồn tại); không sửa file thuộc task người khác nếu không được giao.

---

## 3. Luật chống slop (`/ponytail` + `ThanhNguyxnOrg/agent-skills`)

- **Ngắn nhất giải quyết trọn bài:** Không thêm abstraction, wrapper, config, hay tạo file `.md` mới trùng nội dung đã có ở file khác.
- **Không phình code/rác:** Không viết script nghìn dòng cho việc nhỏ; **cấm** commit `data/raw/`, `*.pbf`, `*.gr.gz`, hay file `report.html` sinh tự động; giữ `eol=lf` cho `.csv/.json/.geojson` (`.gitattributes`).
- **Trung thực tuyệt đối (`verification-before-completion`):** Thiếu dữ liệu ghi `unknown`/`blocked`; chỉ đánh `[x]` hoặc báo "xong/pass" sau khi đã chạy lệnh kiểm chứng (`pytest`, `audit_topology.py`, SHA-256) trên bản sửa cuối.
- **Skills theo việc:** Lõi `T1–T6` (`test-driven-development`, `incremental-implementation`), sửa lỗi (`diagnosing-bugs`), tối ưu C++20 (`performance-optimization`), API (`security-and-hardening`), UI (`frontend-ui-engineering`, `impeccable`, `webapp-testing`), review PR (`code-review`).
- **Chốt cuối mỗi lượt:** Ghi 1–2 dòng nêu rõ phần chưa chạy/chưa kiểm tra và rủi ro còn lại.
