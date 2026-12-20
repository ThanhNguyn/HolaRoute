# Báo cáo chất lượng dữ liệu GIS

## Nguồn và lần chạy

- PBF đầu vào: `data/processed/osm/hoa-lac-bbox-extract.osm.pbf` — SHA-256 `a847f6b21aa204f258752d1eedf7f6efe10adedd8030bf30fd83b6ce55be7500`.
- Manifest: `data/manifests/osm-hoa-lac-bbox-extract.json` — SHA-256 `36c387fe00ddb7ec9f26fffda262be7064245f8b4bf9ffd4ec11dcb7c16303de`.
- Boundary Core gốc dùng kiểm tra không gian: `data/boundary/hoa-lac-study-area.geojson` — SHA-256 `7a4a3799608f3a99c259c2b9f0e5ead334d4d4fe82cc0a2e183edce368f4816b`.
- Buffer candidate dùng để clip và kiểm tra: `data/boundary/hoa-lac-buffer-candidate.geojson` — SHA-256 `e3a655e557087a603a65a168e31586f526beb9887a7584ce44059c1b6d457028`. File chứa feature Core và hai vùng Buffer; script clip nhận cả ba role.
- Chạy `clip_study_area.py`: 2026-12-17 07:52:17 UTC; mặc định lọc đoạn ngắn hơn `0.01 m`. Output clip và summary được ghi vào thư mục tạm, không ghi đè dữ liệu trong repo.
- CRS output: `EPSG:4326`; CRS tính chiều dài: `EPSG:32648`.

## Kết quả clip và kiểm định

- Highway ways đọc từ PBF: **1.328**; ways lỗi bị bỏ qua: **0**.
- Tổng feature sau clip: **944** — Core **904**, Buffer **40**.
- Clipped ways: **56**; clipped features: **75**; đoạn ngắn bị lọc: **4**.
- Summary khớp tổng feature và số theo zone khi validator đối chiếu.
- Trạng thái feature: **PASS 944 | WARNING 0 | ERROR 0**.
- Feature quarantine: **0**; geometry sửa an toàn: **0**; issue cấp dataset: **0**.
- Không phát hiện lỗi hoặc cảnh báo; validator kết thúc với mã **0**, 944 feature được giữ lại.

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

## Lỗi và cảnh báo

Không có lỗi/cảnh báo theo feature hoặc cấp dataset (`ERROR=0`, `WARNING=0`). Không có feature nào phải quarantine; không có geometry nào được sửa.

## Lệnh tái lập

Đặt `QA_TMP` thành một thư mục tạm có thể ghi. Hai lệnh dưới đây dùng các nguồn đầu vào và boundary như lần chạy này, đồng thời giữ output QA ngoài repo:

```bash
python scripts/clip_study_area.py \
  --pbf data/processed/osm/hoa-lac-bbox-extract.osm.pbf \
  --boundary data/boundary/hoa-lac-buffer-candidate.geojson \
  --output "$QA_TMP/hoa-lac-clipped.geojson" \
  --summary "$QA_TMP/hoa-lac-clipped-summary.json"

python scripts/validate_gis.py \
  --input "$QA_TMP/hoa-lac-clipped.geojson" \
  --summary "$QA_TMP/hoa-lac-clipped-summary.json" \
  --core data/boundary/hoa-lac-study-area.geojson \
  --buffer data/boundary/hoa-lac-buffer-candidate.geojson \
  --output "$QA_TMP/hoa-lac-valid.geojson" \
  --quarantine "$QA_TMP/quarantined-ways.geojson" \
  --report "$QA_TMP/data-quality-report.md"
```

## Giới hạn chưa xác minh

- Kiểm tra không gian xác nhận feature có giao cắt boundary tương ứng; không chứng minh feature nằm hoàn toàn bên trong, hoặc cổng/đường được phép sử dụng ngoài thực địa.
- `inside_core` và `inside_buffer` được giữ nguyên từ bước clip, chưa được kiểm định lại từ `orig_wkt`.
- Buffer candidate vẫn mang trạng thái `provisional_not_for_final_use`; không phải ranh giới pháp lý hay phê duyệt hành lang.
- Không suy luận quyền đi từ OSM tags hoặc geometry; quyền truy cập, trạng thái hiện trường và tính pháp lý của cổng chưa được xác minh.
- QA này chỉ kiểm tra dữ liệu hình học/thuộc tính, CRS, chiều dài, tính duy nhất, summary và giao cắt boundary; không xác nhận tính đầy đủ của mạng đường ngoài phạm vi extract.
