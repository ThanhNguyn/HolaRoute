# Báo cáo Mutation Testing — Phase 7 (`7.5`, `R3`)

> **Ngày chạy:** 24/12/2026  
> **Môi trường:** Windows, Python 3.14.3, `mutmut 3.10.0` (`--max-children 4`, ~0.95–0.98 mutations/s)  
> **Module mục tiêu:** `engine/routing/transit.py` (CSA walk–bus `F7`/`N4`) — module lõi do Trí phụ trách, đã từng chứa bug tích hợp thật (`from_stop_id`/`to_stop_id`) nên được chọn làm mục tiêu mutation đầu tiên.  
> **Nhánh:** `phase-7-tri-core-tests` (base `origin/phase-7-thanh-e2e-integration` = `75e149a`)

## 1. Cấu hình (`pyproject.toml`)

```toml
[tool.mutmut]
source_paths = ["engine"]
only_mutate = ["engine/routing/transit.py"]
pytest_add_cli_args_test_selection = ["tests/routing/test_phase7_transit.py"]
```

Test selection dùng đúng bộ test transit (`tests/routing/test_phase7_transit.py`, 22 test) để giữ thời gian chạy hợp lý (~14 phút cho 814 mutants).

## 2. Lệnh chạy

```bash
mutmut run --max-children 4
mutmut results --all true
```

Lưu ý Windows: phải chạy qua console script `mutmut.exe`; `python -m mutmut` lỗi spawn multiprocessing (`AttributeError: module '__main__' has no attribute '_init_mutant_generation_worker'`).

## 3. Kết quả

| Chỉ số | Giá trị |
|---|---:|
| Tổng số mutants sinh ra | **814** |
| Killed | **805** (797 lần chạy toàn bộ + 8 lần chạy nhắm mục tiêu thứ 3) |
| Survived | **9** |
| Timeout | 0 |
| Skipped/suspicious | 0 |
| **Mutation score** | **98.9%** (805/814) |

Quá trình 3 lượt:
1. **Lượt 1** (bộ test ban đầu): 636 killed / 176 survived → xem survivor diff, phân loại.
2. **Lượt 2** (bổ sung 5 test normalization/stats/validation): 797 killed / 17 survived / 2 timeout.
3. **Lượt 3** (bổ sung test object-model thiếu attribute + zoneinfo dispatch, chạy nhắm 17 survivors): 8 killed thêm, còn **9 survived**.

## 4. 9 mutants còn sống — đều là mutant tương đương (equivalent)

Tất cả 9 survivor đều nằm vào nhóm **semantically equivalent** (đổi code nhưng hành vi không đổi), không phản ánh khoảng trống test thật:

| Mutant | Đổi thành | Lý do tương đương |
|---|---|---|
| `x__extract_walk_edges__mutmut_184` | `merged = False` → `merged = None` | `not merged` cho kết quả giống với `False` và `None` |
| `x__filter_active_connections__mutmut_16/18` | `c.get("service_id", "")` → `c.get("service_id", None)` / `c.get("service_id", )` | `None` được xử lý như `""` qua nhánh `if not service_id` ngay sau đó |
| `x__resolve_departure__mutmut_7/9/18` | `network.get/getattr(..., "")` → `..., None` / bỏ default | `str(None or "")` == `str("" or "")` == `""`; chỉ khác khi attribute tồn tại nhưng là `None`, mà khi đó fallback `""` vẫn phủ |
| `x_plan_transit_journey__mutmut_68/69/71` | `best_arr.get(u, math.inf)` → `.get(None, ...)`, `.get(u, None)`, `.get(u, )` | `dict.get` bỏ default → trả `None`, mà `None` chỉ có thể thỏa `cur_t > None` khi so sánh… không thực thi vì `u` luôn có trong `best_arr` khi pop từ heap (mọi node được set trước khi push) |

Kiểm chứng: cả 9 mutant đều cho cùng kết quả trên 22 test transit + oracle/time-expanded; quyết định ghi nhận là **known equivalent mutants**, không thêm test vô nghĩa để "giả" kill chúng.

## 5. Giới hạn

- Chỉ mutation-test **1 module lõi** (`engine/routing/transit.py`) — đúng yêu cầu tối thiểu `R3` "ít nhất một module lõi"; `algorithms.py` (600 stmts) là ứng viên kế tiếp cho Phase 8.
- Test selection giới hạn ở `test_phase7_transit.py`; chạy toàn suite cho từng mutant sẽ chậm hơn nhiều.
- Directory `mutants/` (artifact sinh ra) đã đưa vào `.gitignore`, không commit.
- Mutation score đo trên fixture/synthetic; không thay field verification.

## 6. Bằng chứng tái lập

- Meta: `mutants/engine/routing/transit.py.meta` (không commit; chạy lại để sinh).
- Lệnh chạy lại: `pip install -e ".[dev]"` rồi `mutmut run --max-children 4`.
