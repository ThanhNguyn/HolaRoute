# Chứng minh tính đúng đắn — A* (`T2`) & liên kết Lean 4 (`M6`)

## Giả thiết
- Đồ thị có hướng $G = (V, E)$, trọng số $w(u, v) \ge 0$.
- Heuristic $h: V \to \mathbb{R}_{\ge 0}$ có $h(t) = 0$ và **consistent** (tam giác):
  $$h(u) \le w(u, v) + h(v) \quad \forall (u, v) \in E$$
- Đơn vị nhất quán: `shortest` dùng Haversine (m) cho tọa độ WGS84; `fastest` dùng `haversine_m / v_max_mps` (s).

## Kết quả chính
1. **Consistency $\Rightarrow$ Admissibility:** theo quy nạp trên chiều dài đường đi $P$ từ $u$ tới $t$:
   $$h(u) \le \text{cost}(P)$$
   **Đã hình thức hóa trong Lean 4 (không `sorry`):** [`engine/lean/AStarConsistency.lean`](../../engine/lean/AStarConsistency.lean) (`consistent_implies_admissible`, `reduced_cost_nonneg`).
2. **Tối ưu của A*:** đặt trọng số rút gọn $w'(u, v) = w(u, v) + h(v) - h(u) \ge 0$. Thứ tự pop $f(u) = g(u) + h(u) = g'(u) + h(s)$ giống hệt Dijkstra chạy trên $w'$, do đó khi $t$ được cố định thì $g(t) = \delta(s, t)$.

## Khớp code
- `engine/routing/algorithms.py::_astar_raw` và `haversine_m`.
- Giới hạn: phần số thực dấu phẩy động (`float`) và fallback `h = 0` khi thiếu tọa độ được kiểm bằng test so sánh oracle Dijkstra (`tests/routing/test_algorithms.py`), không thuộc phần hình thức hóa Lean 4 trên `Nat`.
