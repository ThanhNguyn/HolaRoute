# Tách mục tiêu `shortest` và `fastest` (Phase 4.6)

- **`mode`** (`foot | motorcycle | motorcar`) xác định **tập cạnh hợp lệ** (`access_state == "allowed"`).
- **`objective`** (`shortest | fastest`) xác định **hàm chi phí** độc lập hoàn toàn với `mode`:
  - `shortest`: tối thiểu tổng `length_m` (đơn vị mét, tính trên `EPSG:32648`).
  - `fastest`: tối thiểu tổng `time_s` (đơn vị giây, ước tính từ speed profile Phase 3 — **chưa hiệu chuẩn**, không phải traffic realtime; response luôn kèm `FASTEST_WARNING`).
- Không cộng hay trộn mét và giây trong cùng một hàm chi phí; mỗi `RouteItem` luôn trả đồng thời cả `distance_m` và `estimated_time_s` để người dùng đối chiếu.
- `time_dependent` (`T4`/`F5`) chỉ chấp nhận `objective="fastest"` và kiểm tra điều kiện **FIFO** trước khi chạy; nếu vi phạm FIFO trả `status="fifo_violation"`, không trả tuyến sai.
