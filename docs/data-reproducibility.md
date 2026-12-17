# Khả năng tái lập dữ liệu — HolaRoute (Phase 2)

> Tài liệu đối chiếu cho mục **2.4** trong [Phase 2](ke-hoach/phase-02-pipeline-du-lieu-gis.md). Mọi checksum và số lượng dưới đây lấy trực tiếp từ `data/manifests/`.

## 1. Snapshot đầu vào & checksum đã khóa

| Nguồn | Vai trò | File / Artifact | SHA-256 | Trạng thái |
|---|---|---|---|---|
| Geofabrik Vietnam | Raw PBF nguồn (`2026-12-14T21:21:21Z`, seq `5000`) | `data/raw/vietnam-261214.osm.pbf` | `b61c94ba2913d718c45e41ca277e36def350d280f29ce0337912601b9e8a33ae` | Ngoài Git (`.gitignore`) |
| VNU Campus Map | Core boundary Hòa Lạc (`RG 1000 ha`) | `data/boundary/hoa-lac-study-area.geojson` | `68C4A83722287928A91530DF930AAF7D7BFB906FF641FDB8E89291BD24187F1C` | Trong Git |
| OSM Hòa Lạc (Phase 1) | Inventory đường hiện trạng (`899` ways) | `data/derived/roads-inventory.csv` | `066BD9C732B86E739D107BE4765FC6D9307E6C98454351DEDC95D1C67EDF2952` | Trong Git |
| OSM Hòa Lạc (Phase 2) | Bbox extract (`smart`, `25.061` nodes / `5.001` ways) | `data/processed/osm/hoa-lac-bbox-extract.osm.pbf` | `a847f6b21aa204f258752d1eedf7f6efe10adedd8030bf30fd83b6ce55be7500` | Ngoài Git (`*.osm.pbf`) |
| OSM Hà Nội (`F1/N2`) | Boundary hành chính `relation/1903516` | `data/boundary/hanoi-citywide-boundary.geojson` | `2e48e2ae6b2eae99c450033d8284f3949ed958a546f09a76f785727ca9b877b1` | Trong Git |
| OSM Hà Nội (`F1/N2`) | Extract `complete_ways` (`2.533.617` nodes / `496.593` ways) | `data/processed/osm/hanoi-citywide.osm.pbf` | `8f264e408b2c541e43f120489a0fbebc046c1f81af3684a9996f9f78b00e3e85` | Ngoài Git (`*.osm.pbf`) |
| World Bank GTFS (2018) | Transit timetable lịch sử (`F7/N4`) | `data/raw/gtfs/hanoi_gtfs_{am,md,pm}.zip` | Xem `data/manifests/worldbank-hanoi-gtfs.json` | Ngoài Git (`data/raw/`) |
| DIMACS 9th FLA | Benchmark `N2` | — | — | **Blocked** (HTTP 404) |

## 2. Quy trình tái tạo từ môi trường sạch

1. Cài đặt môi trường Python ≥ 3.12 và `osmium-tool` theo [INSTALL.md](INSTALL.md):
   ```bash
   python -m venv .venv
   # Windows: .\.venv\Scripts\Activate.ps1 | macOS/Linux: source .venv/bin/activate
   pip install -e ".[dev]"
   ```
2. Đặt `data/raw/vietnam-261214.osm.pbf` đúng SHA-256 ở bảng trên (không tải `latest` thay thế ngoài manifest).
3. Tái tạo **OSM Hà Nội city-wide (`F1/N2`)**:
   ```bash
   python scripts/fetch_osm.py
   python scripts/import_gis.py
   ```
4. Tái tạo **OSM Hòa Lạc (core + buffer candidate)**:
   ```bash
   python scripts/clip_study_area.py \
     --pbf data/processed/osm/hoa-lac-bbox-extract.osm.pbf \
     --core data/boundary/hoa-lac-study-area.geojson \
     --buffer data/boundary/hoa-lac-buffer-candidate.geojson \
     --output data/processed/hoa-lac-clipped.geojson

   python scripts/validate_gis.py \
     --input data/processed/hoa-lac-clipped.geojson \
     --summary data/processed/hoa-lac-clipped.geojson_summary.json \
     --core data/boundary/hoa-lac-study-area.geojson \
     --buffer data/boundary/hoa-lac-buffer-candidate.geojson \
     --output data/processed/hoa-lac-valid.geojson \
     --quarantine data/quarantine/quarantined_ways.geojson \
     --report docs/reports/data-quality-report.md

   python scripts/build_graph_from_geojson.py \
     --input data/processed/hoa-lac-valid.geojson \
     --output data/processed/hoa-lac.graphml
   ```
5. So sánh hai snapshot đã QA theo `osm_id`:
   ```bash
   python scripts/compare_snapshots.py --old <old.geojson> --new <new.geojson>
   ```
6. Kiểm tra schema, định dạng F1/GTFS/DIMACS, typecheck và unit test:
   ```bash
   mypy scripts engine
   pytest
   ```
