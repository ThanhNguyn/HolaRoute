# Báo cáo chất lượng dữ liệu GIS

- Input: `data\processed\hoa-lac-clipped.geojson`
- CRS đầu vào: `EPSG:4326`; CRS tính chiều dài: `EPSG:32648`
- Tổng feature: **1848**
- PASS: **1848** | WARNING: **0** | ERROR: **0**
- Feature quarantine: **0**
- Geometry sửa an toàn, lưu riêng dưới dạng WKT: **0**
- Issue cấp dataset: **1**

## Trạng thái theo zone

| Zone | PASS | WARNING | ERROR | Tổng |
|---|---:|---:|---:|---:|
| buffer | 944 | 0 | 0 | 944 |
| core | 904 | 0 | 0 | 904 |

## Trạng thái theo highway

| Highway | PASS | WARNING | ERROR | Tổng |
|---|---:|---:|---:|---:|
| construction | 25 | 0 | 0 | 25 |
| cycleway | 269 | 0 | 0 | 269 |
| footway | 705 | 0 | 0 | 705 |
| path | 24 | 0 | 0 | 24 |
| proposed | 10 | 0 | 0 | 10 |
| residential | 277 | 0 | 0 | 277 |
| service | 103 | 0 | 0 | 103 |
| tertiary | 371 | 0 | 0 | 371 |
| tertiary_link | 48 | 0 | 0 | 48 |
| track | 12 | 0 | 0 | 12 |
| trunk | 2 | 0 | 0 | 2 |
| unclassified | 2 | 0 | 0 | 2 |

## Chi tiết lỗi và cảnh báo theo nhóm

| Nhóm | Mức | Mã | Số lần | Ví dụ |
|---|---|---|---:|---|
| Spatial | WARNING | `buffer_core_overlap` | 1 | Buffer intersects Core over approximately 9994513.045 m²; review expected overlap |

## Giới hạn chưa xác minh

- `inside_core` và `inside_buffer` được giữ nguyên; chưa xác minh lại trên `orig_wkt`.
- Không suy luận quyền đi, tính pháp lý của cổng hoặc trạng thái hiện trường từ geometry.
- Sửa geometry chỉ loại bỏ điểm trùng liên tiếp giống hệt khi đường sau sửa hợp lệ và tương đương topo; geometry đầu vào không bị ghi đè.
- Geometry sửa được lưu ở `repaired_geometry_wkt`; chưa thay thế geometry active trong quarantine.
