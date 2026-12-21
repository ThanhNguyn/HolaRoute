# Chứng minh tính đúng đắn — Dijkstra (`T1`)

## Giả thiết
- Đồ thị hữu hạn, có hướng $G = (V, E)$, hàm trọng số $w: E \to \mathbb{R}_{\ge 0}$.
- `dist[source] = 0`, mọi đỉnh khác $\infty$; min-heap bỏ qua mục stale.

## Bất biến vòng lặp
Mỗi lần một đỉnh $u$ được **cố định** (pop lần đầu vào `settled`), ta có:
$$\text{dist}[u] = \delta(s, u)$$
với $\delta(s, u)$ là khoảng cách ngắn nhất từ $s$ đến $u$.

## Chứng minh (phản chứng)
- Cơ sở: đỉnh đầu tiên là $s$ với $\text{dist}[s] = 0 = \delta(s, s)$ vì mọi cạnh $\ge 0$.
- Bước quy nạp: giả sử $u$ là đỉnh đầu tiên bị cố định sai ($\text{dist}[u] > \delta(s, u)$). Xét đường đi ngắn nhất $P$ từ $s$ tới $u$, gọi $e = (x, y)$ là cạnh đầu tiên trên $P$ đi từ `settled` sang $V \setminus \text{settled}$. Vì $x \in \text{settled}$ nên theo giả thiết quy nạp $\text{dist}[x] = \delta(s, x)$ và $e$ đã được relax, suy ra:
  $$\text{dist}[y] \le \delta(s, x) + w(x, y) = \delta(s, y) \le \delta(s, u) < \text{dist}[u]$$
  mâu thuẫn với việc heap chọn $u$ trước $y$.

## Độ phức tạp
- Thời gian: $O((|V| + |E|) \log |V|)$ với binary min-heap (`heapq`).
- Bộ nhớ: $O(|V| + |E|)$.
- Khớp code: `engine/routing/algorithms.py::_dijkstra_raw`.
