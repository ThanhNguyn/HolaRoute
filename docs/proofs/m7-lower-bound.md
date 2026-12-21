# Cận dưới và độ khó (`M7`)

## 1. Mô hình bài toán
- **Bài toán trung tâm:** Single-Source / Point-to-Point Shortest Path có hướng với trọng số không âm trên đồ thị $G = (V, E)$, $|V| = n$, $|E| = m$.
- **Mô hình tính toán:** Comparison-based / RAM tiêu chuẩn; input dạng adjacency list (`RoutingGraph`).

## 2. Cận dưới lý thuyết & tối ưu tiệm cận
1. **Đọc input (SSSP tĩnh):** mọi thuật toán chính xác phải xét ít nhất $\Omega(n + m)$ trong trường hợp xấu nhất khi không có preprocessing (đối thủ có thể ẩn 1 cạnh shortcut có trọng số $0$ ở cạnh chưa đọc).
2. **Sắp xếp trong comparison model (Dijkstra):** Fredman & Tarjan (1987) / Thorup (1999) chỉ ra rằng nếu yêu cầu thứ tự cố định đỉnh theo khoảng cách thực tế trong mô hình so sánh, thao tác priority queue dẫn tới cận dưới $\Omega(n \log n + m)$ — Fibonacci heap đạt đúng cận này (với binary heap `heapq` của nhóm đạt $O((n+m)\log n)$).
3. **Phân biệt lý thuyết vs thực nghiệm:**
   - A*, Bidirectional Dijkstra, ALT và CH **không** làm giảm cận dưới worst-case $\Omega(n + m)$ nếu không giả định cấu trúc/preprocessing; CH trả trước thời gian preprocessing để giảm số đỉnh quét trung bình trên mạng đường thực tế (highway dimension nhỏ — Abraham et al., 2010).
   - Kết quả benchmark `N2` là bằng chứng thực nghiệm trên phân bố đồ thị cụ thể, **không** phải chứng minh lower-bound.

## 3. Liên hệ tới lựa chọn thuật toán của HolaRoute
| Thuật toán | Vai trò | Quan hệ cận dưới |
|---|---|---|
| Dijkstra (`T1`) | Oracle chuẩn | $O((n+m)\log n)$ với binary heap |
| A* / ALT (`T2`, `T3`) | Giảm expansion theo lower bound | Worst-case vẫn $\Omega(n+m)$, không sai tối ưu |
| CH (`T3`) | Tăng tốc query `N2` | Chuyển chi phí sang preprocessing |
| Yen (`T5`) | `k` tuyến loopless | $O(k \cdot n \cdot (n+m)\log n)$ |
| CSA (`T6`) | Earliest-arrival GTFS | Tuyến tính $O(|C|)$ theo số connection đã sort |

**Nguồn:** Fredman & Tarjan (1987), *Fibonacci heaps and their uses in improved network optimization algorithms*, JACM; Abraham et al. (2010), *Highway Dimension, Shortest Paths, and Provably Efficient Algorithms*, SODA.
