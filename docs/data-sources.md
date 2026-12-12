# Danh mục nguồn dữ liệu

> **Phase:** 0 — Khởi tạo và chốt yêu cầu (task 0.3)
> **Trạng thái:** Danh mục nháp; chưa có snapshot nào được tải và kiểm định trong repo
> **Ngày lập:** 12/12/2026
> **Nguồn nội bộ:** [Khảo sát Hòa Lạc](khao-sat-ban-do-hoa-lac.md), [Nguồn dữ liệu và tech stack](NGUON_DU_LIEU_VA_TECH_STACK.md)

Tài liệu này trả lời: **nguồn nào được dùng cho việc gì, tin được đến đâu, và cần lưu gì để truy nguyên**. Nó không thay thế manifest của từng snapshot.

## 1. Thứ tự ưu tiên nguồn

1. **Quyết định hành chính/vận hành có văn bản** (thông báo cổng, quy định tiếp cận, lịch xe buýt) — chỉ khi có nguồn và ngày.
2. **Kiểm tra thực địa có ảnh/người xác nhận** — mức bằng chứng cao nhất cho hiện trạng.
3. **Bản đồ hiện trạng VNU** — tham chiếu hiện trạng do VNU công bố, chưa phải field verification.
4. **OpenStreetMap** — nguồn hình học véc-tơ và raw tags chính, độ đầy đủ không đồng đều.
5. **Bản vẽ quy hoạch 2019** — chỉ là lớp định hướng, **không chứng minh đường tồn tại**.

Khi các nguồn mâu thuẫn: không tự chọn bên "có lợi cho route". Ghi trạng thái `unknown`/`needs_review`, mở câu hỏi và giữ nguyên từng lớp.

## 2. Danh mục nguồn

> Ngày truy cập dưới đây là ngày ghi nhận trong tài liệu nội bộ (11–12/12/2026). Phiên lập tài liệu này **không tải lại** dữ liệu; mọi mục chưa có checksum đều mang trạng thái tương ứng.

| Mã | Nguồn | Chủ thể phát hành | Dùng cho | Ngày truy cập | Ngày dữ liệu | Phạm vi | Giấy phép / điều kiện | Cách trích xuất | Trạng thái |
|---|---|---|---|---|---|---|---|---|---|
| DS-01 | [OpenStreetMap](https://www.openstreetmap.org/) element/way/923220611 | Cộng đồng OSM | Ứng viên boundary; hình học, tags, POI | 11/12/2026 | Chưa kiểm | Way đơn lẻ | ODbL; ghi công "© OpenStreetMap contributors" | API/Overpass/PBF; lưu raw tags + element ID/version/timestamp | `osm_only`, chưa tải geometry |
| DS-02 | [Geofabrik Vietnam extract](https://download.geofabrik.de/asia/vietnam.html) | Geofabrik | Snapshot PBF nền, tái lập pipeline | Chưa tải | Theo ngày file | Việt Nam | ODbL; điều kiện Geofabrik | Tải PBF theo ngày, cắt theo boundary, lưu SHA-256 | `not_downloaded` |
| DS-03 | [Overpass API](https://wiki.openstreetmap.org/wiki/Overpass_API) | OSM/instance công cộng | Truy vấn chọn lọc trong campus/buffer | Thử 11/12/2026, lỗi quá tải | Theo thời điểm truy vấn | Polygon/bbox | ODbL + chính sách instance | Query có timestamp/endpoint; cache; không dùng như bulk download | `failed`, cần chạy lại |
| DS-04 | [Bản đồ đô thị ĐHQGHN tại Hòa Lạc](https://vnu.edu.vn/co-so-hoa-lac/hoc-tap-tai-co-so-hoa-lac/ban-do-do-thi-dhqghn-tai-hoa-lac) (ảnh JPG) | ĐHQGHN | Tham chiếu hiện trạng, tên POI, tuyến được giới thiệu | 11/12/2026 | Trang đăng 13/08/2026 | Cụm công trình/campus | Chưa xác minh quyền tái sử dụng/phân phối | Lưu URL + ảnh gốc nếu được phép; số hóa overlay riêng | `vnu_current_map`, chưa có bản sao |
| DS-05 | [Green & Smart Campus Map — Google My Maps](https://www.google.com/maps/d/viewer?mid=1D9Eaubo9sK9_KCTOqSD4n2_5AbZkoV4) | Người dùng "bui cuong" (không phải văn bản quy hoạch) | Đối chiếu POI/cổng/bãi đỗ/bus nội khu | 11/12/2026 | Chưa rõ | Cụm công trình | Điều khoản Google Maps; không coi là nguồn pháp lý | Xuất KML/CSV nếu được; giữ ngày tải; không suy tọa độ từ ảnh | `vnu_current_map` (tham chiếu phụ), chưa xuất dữ liệu |
| DS-06 | [Bản đồ quy hoạch tổng mặt bằng 1:5000](https://cdnportal.vnu.edu.vn/data/0/documents/2025/07/08/upload_2/qh02a-qh-tmb-sdd-dhqghn-1-5000-1a0-vnumedia-july2025.pdf) | ĐHQGHN (bản vẽ 2019, đăng 08/07/2025) | Lớp quy hoạch/định hướng, diện tích tham khảo | 11/12/2026 | Bản vẽ ghi 2019 | 999,92 ha theo bản vẽ | Chưa xác minh quyền phân phối lại | Lưu PDF ngoài Git; nếu georeference thì tạo lớp `planned_2019` riêng | `planned_2019`, chưa tải/georeference |
| DS-07 | [VNU — Dự án hạ tầng kỹ thuật chung QG-HN02](https://vnu.edu.vn/co-so-hoa-lac/cac-du-an-thanh-phan/2-ha-tang-ky-thuat-chung-qg-hn02) | ĐHQGHN | Đối chiếu tuyến/hạ tầng/tiến độ | 11/12/2026 | Theo bài đăng | Các tuyến/hạng mục | Bản quyền VNU | Trích dẫn URL + ngày; không suy geometry | `vnu_current_map` (văn bản), chưa kiểm từng đoạn |
| DS-08 | [VNU — cập nhật hạ tầng 2026–2027](https://vnu.edu.vn/dhqghn-day-nhanh-hoan-thien-ha-tang-giao-thong-co-so-vat-chat-tai-hoa-lac-phuc-vu-gan-20000-sinh-vien-nam-hoc-2026-2027-post39628.html) | ĐHQGHN | Tín hiệu hiện trạng/tiến độ | 11/12/2026 | Cuộc họp 01/04/2026 | Toàn khu | Bản quyền VNU | Chỉ làm bằng chứng hoạt động, không thay GIS | `vnu_current_map` (văn bản) |
| DS-09 | [VNU — vận hành thử nghiệm xe buýt điện nội khu](https://vnu.edu.vn/dhqghn-van-hanh-thu-nghiem-tuyen-xe-buyt-dien-noi-khu-tai-hoa-lac-tu-ngay-01-6-2026-post40032.html) | ĐHQGHN | Lịch sử tuyến/điểm dừng | 11/12/2026 | Thử nghiệm 01–05/06/2026 | Nội khu | Bản quyền VNU | Không suy ra lịch hiện hành | `unknown` cho trạng thái hiện tại |
| DS-10 | [Hanoi GTFS — World Bank](https://datacatalog.worldbank.org/search/dataset/0038236/hanoi-vietnam-general-transit-feed-specification-gtfs) | World Bank | Ứng viên feed GTFS | 12/12/2026 (theo hồ sơ) | Cập nhật 12/06/2020 | Hà Nội | CC BY 4.0 (theo catalog) | Tải feed, chạy validator, kiểm tra ngày hiệu lực | `stale` — không dùng cho lịch hiện hành |
| DS-11 | [Hanoi GTFS — TUMI Datahub](https://hub.tumidata.org/dataset/gtfs-hanoi) | TUMI | Ứng viên feed GTFS | 12/12/2026 (theo hồ sơ) | Ghi 04/06/2024 | Hà Nội | License chưa rõ/có thể cũ | Tải + validator; không dùng trước khi xác minh | `needs_verification` |
| DS-12 | [Sở Xây dựng Hà Nội — dữ liệu mở](https://soxaydung.hanoi.gov.vn/vi-vn/tin/du-lieu-mo/681729-712696-314575) | Sở Xây dựng Hà Nội | Danh mục tuyến/biểu đồ/giá vé | Chưa mở tệp | Chưa rõ | Hà Nội | Chưa xác minh | Mở file đính kèm; không giả định là GTFS | `not_found`/chưa kiểm |
| DS-13 | [DIMACS 9th — USA-road-d/t.FLA](https://www.diag.uniroma1.it/~challenge9/download.shtml) | DIMACS | Benchmark weighted | Trang đọc được; binary chưa tải | Dữ liệu lịch sử 2005–2006 | Florida, 1.070.376 nodes | Điều kiện sử dụng của DIMACS | Tải đủ `.gr`, `.co`; lưu SHA-256; kiểm tra header/arc count | `needs_verification` |
| DS-14 | [KONECT dimacs9-FLA](https://www.konect.cc/networks/dimacs9-FLA/) | KONECT | Topology/unweighted bổ sung | 12/12/2026 (theo hồ sơ) | Timestamp 1991 (không phải ngày tải) | Florida | Theo KONECT | Không thay DIMACS weighted | `reference_only` |
| DS-15 | [SNAP roadNet-CA/PA/TX](https://snap.stanford.edu/data/) | SNAP | Topology/unweighted bổ sung | 12/12/2026 (theo hồ sơ) | Chưa rõ | CA/PA/TX | Theo SNAP | Không thay weighted directed DIMACS | `reference_only` |
| DS-16 | Nền bản đồ/tile (MapLibre + PMTiles hoặc provider có điều khoản) | Chưa chọn | Hiển thị nền, không dùng tính route | — | — | Khu vực demo | Phải có điều khoản cho phép + attribution | Tự host hoặc provider có SLA/quota; không scrape `tile.openstreetmap.org` | `not_selected` |

## 3. Trạng thái bằng chứng dùng chung

Các trạng thái dưới đây là bắt buộc khi gắn nhãn một đối tượng đường/công trình:

| Trạng thái | Ý nghĩa | Được vào graph mặc định? |
|---|---|---|
| `osm_only` | Chỉ có trong OSM, chưa đối chiếu nguồn hiện trạng | Không, trừ khi access rõ và được chấp nhận theo profile; vẫn gắn cảnh báo |
| `vnu_current_map` | Xuất hiện trên bản đồ hiện trạng VNU | Chỉ sau khi kiểm tra hình học và access; không tự động |
| `independently_verified` | Có nguồn độc lập thứ hai xác nhận | Có, nếu access hợp lệ |
| `field_verified` | Có ảnh/khảo sát thực địa có ngày/người | Có, nếu access hợp lệ |
| `planned_2019` | Chỉ có trên bản vẽ 2019 | **Không** |
| `unknown` | Không đủ bằng chứng | **Không** (fail-closed) |

Lưu ý: bản đồ VNU **không** phải `field_verified`. Bản vẽ 2019 **không** phải hiện trạng.

## 4. Manifest bắt buộc cho mỗi snapshot

Mỗi lần tải/trích xuất phải tạo một bản ghi (JSON hoặc YAML) với tối thiểu:

```text
source_id, source_url, retrieved_at_utc, data_timestamp,
bbox_or_boundary_id, query_or_extract, license, attribution,
sha256, tool_versions, transform_steps, feature_counts, known_gaps
```

Quy tắc:

- `retrieved_at_utc` là thời điểm tải, khác `data_timestamp` của dữ liệu.
- `sha256` tính trên tệp thô trước mọi biến đổi.
- `known_gaps` liệt kê vùng thiếu, lỗi tải, response bị cắt.
- Không ghi đè manifest cũ; tạo bản ghi mới khi cập nhật.

## 5. Lưu trữ và giấy phép

- Dữ liệu thô (PBF/OSM/GTFS/PDF lớn) để ngoài Git; repo giữ script, query, manifest, checksum và fixture nhỏ.
- Không commit ảnh/bản đồ VNU nếu chưa rõ quyền phân phối; có thể lưu ngoài Git và chỉ dẫn URL/ngày.
- OSM: hiển thị "© OpenStreetMap contributors" ở bản đồ và trong báo cáo; tuân thủ ODbL khi phân phối derived database.
- Không dùng tile server công cộng của OSM làm backend production/offline.
- Khi chưa xác minh license của một nguồn, đánh dấu `license_unknown` và không phát hành lại dữ liệu đó.

## 6. Việc còn thiếu

- [ ] Tải và băm SRC-001…SRC-004 (đề bài/rubric) — xem [requirements/source-documents.md](requirements/source-documents.md).
- [ ] Tải PBF Geofabrik, ghi ngày/checksum, cắt theo boundary Phase 1.
- [ ] Chạy lại Overpass với endpoint ổn định; lưu query/response/ngày.
- [ ] Lưu bản sao hoặc URL + ngày cho ảnh bản đồ VNU và PDF quy hoạch (theo quyền cho phép).
- [ ] Mở và validate các ứng viên GTFS; ghi rõ kết quả.
- [ ] Tải đủ 3 tệp DIMACS FLA; ghi SHA-256.
- [ ] Chọn basemap/tile provider có điều khoản rõ.
