# Báo cáo chất lượng dữ liệu GIS

- Input: `data\processed\hoa-lac-clipped.geojson`
- CRS đầu vào: `EPSG:4326`; CRS tính chiều dài: `EPSG:32648`
- Tổng feature: **944**
- PASS: **944** | WARNING: **0** | ERROR: **0**
- Feature quarantine: **0**
- Geometry sửa an toàn, lưu riêng dưới dạng WKT: **0**
- Issue cấp dataset: **0**

## Trạng thái theo zone

| Zone | PASS | WARNING | ERROR | Tổng |
|---|---:|---:|---:|---:|
| buffer | 40 | 0 | 0 | 40 |
| core | 904 | 0 | 0 | 904 |

## Trạng thái theo highway

| Highway | PASS | WARNING | ERROR | Tổng |
|---|---:|---:|---:|---:|
| construction | 14 | 0 | 0 | 14 |
| cycleway | 138 | 0 | 0 | 138 |
| footway | 356 | 0 | 0 | 356 |
| path | 12 | 0 | 0 | 12 |
| proposed | 5 | 0 | 0 | 5 |
| residential | 145 | 0 | 0 | 145 |
| service | 52 | 0 | 0 | 52 |
| tertiary | 189 | 0 | 0 | 189 |
| tertiary_link | 24 | 0 | 0 | 24 |
| track | 6 | 0 | 0 | 6 |
| trunk | 2 | 0 | 0 | 2 |
| unclassified | 1 | 0 | 0 | 1 |

## Chi tiết lỗi và cảnh báo theo nhóm

| Nhóm | Mức | Mã | Số lần | Ví dụ |
|---|---|---|---:|---|
| _(none)_ | INFO | — | 0 | Không phát hiện issue. |

## Giới hạn chưa xác minh

- `inside_core` và `inside_buffer` được giữ nguyên; chưa xác minh lại trên `orig_wkt`.
- Không suy luận quyền đi, tính pháp lý của cổng hoặc trạng thái hiện trường từ geometry.
- Sửa geometry chỉ loại bỏ điểm trùng liên tiếp giống hệt khi đường sau sửa hợp lệ và tương đương topo; geometry đầu vào không bị ghi đè.
- Geometry sửa được lưu ở `repaired_geometry_wkt`; chưa thay thế geometry active trong quarantine.
