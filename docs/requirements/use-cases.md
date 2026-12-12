# Ca sử dụng

> **Phase:** 0 — Khởi tạo và chốt yêu cầu (task 0.2)
> **Trạng thái:** Nháp; mọi ca dưới đây là **hành vi mong đợi**, chưa phải tính năng đã chạy
> **Ngày lập:** 12/12/2026
> **Liên quan:** [product-scope.md](product-scope.md), [acceptance-matrix.md](acceptance-matrix.md)

Mỗi ca sử dụng có **luồng thành công** và **ít nhất một nhánh lỗi**. Ca đánh dấu `[mở rộng]` không thuộc bản đầu.

## UC-01 — Tìm tuyến đi bộ ngắn nhất

- **Tác nhân:** Sinh viên/cán bộ trong campus.
- **Tiền điều kiện:** Dữ liệu đi bộ đã qua Phase 1; điểm đi/đến snap được.
- **Luồng chính:**
  1. Người dùng chọn điểm đi và điểm đến trên bản đồ hoặc tìm theo tên.
  2. Chọn phương tiện `foot`, tiêu chí `shortest`.
  3. Hệ thống kiểm tra coverage và access của hai điểm.
  4. Chạy Dijkstra/A* trên đồ thị đi bộ.
  5. Trả tuyến, chiều dài, thời gian ước tính, cảnh báo.
  6. UI vẽ tuyến và hiển thị kết quả.
- **Nhánh lỗi:**
  - E1: Điểm ngoài coverage → `out_of_coverage`, không tự snap sang điểm xa.
  - E2: Không có đường đi bộ liên tục → `no_path`, gợi ý kiểm tra lại điểm/cổng.
  - E3: Tuyến chứa cạnh access `unknown` → cảnh báo rõ, không im lặng coi là hợp lệ.
- **Hậu điều kiện:** Có tuyến hoặc trạng thái lỗi; không thay đổi dữ liệu nguồn.
- **Yêu cầu:** REQ-F-002, REQ-F-008, REQ-DATA-003.
- **Bằng chứng:** E2E test + ảnh UI + route audit.

## UC-02 — Tìm tuyến xe máy nhanh nhất

- **Tác nhân:** Người đi xe máy vào campus.
- **Tiền điều kiện:** Đồ thị xe máy được bật; có bảng tốc độ ước tính có nguồn.
- **Luồng chính:**
  1. Chọn điểm đi/đến.
  2. Chọn `motorcycle`, `fastest`.
  3. Hệ thống lọc cạnh theo access xe máy, chiều đường, cổng.
  4. Chạy thuật toán với trọng số thời gian.
  5. Trả tuyến, thời gian ước tính, cảnh báo cổng/đoạn hạn chế.
- **Nhánh lỗi:**
  - E1: Mode xe máy chưa đủ dữ liệu tại khu vực → `unsupported_mode` kèm lý do.
  - E2: Tuyến buộc đi qua cổng đang đóng/unknown → cảnh báo, không tuyên bố "đang mở".
  - E3: Không có tuyến hợp lệ → `no_path`.
- **Hậu điều kiện:** Tuyến chỉ chứa cạnh được phép theo profile.
- **Yêu cầu:** REQ-F-003, REQ-F-008, REQ-DATA-003.
- **Bằng chứng:** Access profile tests + route audit + ảnh UI.

## UC-03 — So sánh ngắn nhất và nhanh nhất trên cùng phương tiện

- **Tác nhân:** Người dùng muốn chọn giữa quãng ngắn và nhanh.
- **Tiền điều kiện:** Cùng một graph/profile version.
- **Luồng chính:**
  1. Chọn cùng điểm đi/đến và mode.
  2. Chạy lần lượt `shortest` và `fastest`.
  3. Hiển thị hai tuyến/chi phí để so sánh.
  4. Nêu rõ tuyến nào ngắn hơn, tuyến nào nhanh hơn.
- **Nhánh lỗi:**
  - E1: Hai tiêu chí cho cùng tuyến → hiển thị "trùng tuyến", không gây hiểu nhầm là lỗi.
  - E2: Một tiêu chí không có tuyến → hiển thị trạng thái riêng cho tiêu chí đó.
- **Yêu cầu:** REQ-F-008.
- **Bằng chứng:** Test so sánh + ảnh UI.

## UC-04 — Tránh một khu vực người dùng khoanh

- **Tác nhân:** Người dùng muốn tránh đoạn đang thi công/khu vực không mong muốn.
- **Tiền điều kiện:** UI cho phép vẽ vùng tránh; engine nhận danh sách cạnh/đa giác loại trừ.
- **Luồng chính:**
  1. Chọn điểm đi/đến như UC-01/UC-02.
  2. Khoanh vùng cần tránh.
  3. Hệ thống loại các cạnh giao vùng tránh.
  4. Trả tuyến thay thế hoặc thông báo không thể đi.
- **Nhánh lỗi:**
  - E1: Vùng tránh cắt toàn bộ tuyến → `no_path` kèm gợi ý thu nhỏ vùng.
  - E2: Vùng tránh không giao cạnh nào → tuyến không đổi, có thông báo.
  - E3: Vùng tránh bao trùm điểm đi/đến → `invalid_input`.
- **Yêu cầu:** REQ-F-003.
- **Bằng chứng:** Test loại trừ cạnh + ảnh UI.

## UC-05 — Yêu cầu mode/khu vực chưa hỗ trợ

- **Tác nhân:** Người dùng chọn ô tô/xe đạp/xe buýt hoặc mode bị tắt.
- **Tiền điều kiện:** UI có hiển thị các mode mở rộng ở trạng thái chưa khả dụng.
- **Luồng chính:**
  1. Người dùng chọn mode chưa bật.
  2. UI hiển thị "Chưa hỗ trợ" và điều kiện cần có.
  3. Không gửi truy vấn định tuyến hoặc API trả `unsupported_mode`.
- **Nhánh lỗi:**
  - E1: API vẫn nhận mode lạ → trả `invalid_input`, không fallback sang đi bộ.
  - E2: Dữ liệu mode có nhưng khu vực thiếu → `unsupported_mode` theo khu vực.
- **Yêu cầu:** REQ-F-003, REQ-PROD-002.
- **Bằng chứng:** Contract test + ảnh trạng thái UI.

## UC-06 — Không có tuyến / đồ thị bị ngắt

- **Tác nhân:** Người dùng chọn hai điểm thuộc hai component rời.
- **Tiền điều kiện:** Đã audit topology (Phase 1.5).
- **Luồng chính:**
  1. Gửi truy vấn hợp lệ.
  2. Thuật toán kết thúc không tìm thấy đường.
  3. API trả `no_path` kèm lý do phân loại (thiếu dữ liệu, access, entrance, topology).
  4. UI hướng dẫn kiểm tra lại điểm hoặc báo lỗi dữ liệu.
- **Nhánh lỗi:**
  - E1: Nguồn và đích trùng nhau → trả tuyến rỗng hợp lệ, không lỗi.
  - E2: Graph rỗng/lỗi tải → `service_unavailable`, không crash UI.
- **Yêu cầu:** REQ-F-002, REQ-DATA-003.
- **Bằng chứng:** Test no-path + test source=target + ảnh UI.

## UC-07 — Cảnh báo đoạn đường chưa xác minh

- **Tác nhân:** Người dùng xem tuyến có cạnh `unknown`/`planned_2019`/đang thi công.
- **Tiền điều kiện:** Edge mang `data_status` và lý do.
- **Luồng chính:**
  1. Người dùng mở chi tiết tuyến.
  2. UI đánh dấu đoạn chưa xác minh/bị hạn chế.
  3. Hiển thị nguồn, ngày dữ liệu và khuyến nghị kiểm tra thực tế.
- **Nhánh lỗi:**
  - E1: Không có metadata trạng thái → coi là lỗi dữ liệu, không hiển thị như đã xác minh.
  - E2: Đoạn `planned_2019` lọt vào route → chặn phát hành, tạo regression test.
- **Yêu cầu:** REQ-F-009, REQ-DATA-004.
- **Bằng chứng:** Route audit + ảnh UI + test loại trừ planned.

## UC-08 — Điểm nằm ngoài vùng dữ liệu hoặc tọa độ không hợp lệ

- **Tác nhân:** Người dùng nhập/chọn điểm ngoài Hòa Lạc hoặc tọa độ sai.
- **Tiền điều kiện:** API có validate tọa độ và coverage.
- **Luồng chính:**
  1. Nhận tọa độ.
  2. Kiểm tra định dạng, biên và khoảng cách tới graph.
  3. Trả lỗi có mã và thông điệp rõ.
- **Nhánh lỗi:**
  - E1: Tọa độ ngoài Việt Nam → `invalid_input`.
  - E2: Trong Việt Nam nhưng ngoài coverage → `out_of_coverage`.
  - E3: Snap quá xa ngưỡng → `out_of_coverage`, không tự kéo vào đường gần nhất.
- **Yêu cầu:** REQ-F-002, REQ-PROD-003.
- **Bằng chứng:** API tests biên + ảnh thông báo.

## UC-09 — Xem trạng thái dữ liệu và nguồn

- **Tác nhân:** Người dùng/giảng viên kiểm chứng độ tin cậy.
- **Tiền điều kiện:** Response và UI có provenance.
- **Luồng chính:**
  1. Mở panel chi tiết dữ liệu.
  2. Xem dataset version, ngày snapshot, nguồn, license/attribution, known gaps.
  3. Xem trạng thái từng đoạn trong tuyến.
- **Nhánh lỗi:**
  - E1: Thiếu provenance → chặn phát hành, không hiển thị "đã xác minh".
  - E2: Version lệch giữa UI/API → cảnh báo và yêu cầu tải lại.
- **Yêu cầu:** REQ-PROD-003, REQ-DATA-001.
- **Bằng chứng:** Response schema + ảnh panel + manifest.

## UC-10 — Trực quan hóa vùng tìm kiếm của thuật toán

- **Tác nhân:** Giảng viên/nhóm muốn so sánh cách tìm.
- **Tiền điều kiện:** Engine trả `search_stats` và danh sách node đã duyệt (hoặc mẫu).
- **Luồng chính:**
  1. Chạy cùng một truy vấn với Dijkstra và A*.
  2. Hiển thị vùng đỉnh đã duyệt bằng lớp bản đồ.
  3. So sánh số đỉnh và thời gian, kèm điều kiện đo.
- **Nhánh lỗi:**
  - E1: Dữ liệu duyệt quá lớn → lấy mẫu/tổng hợp, ghi rõ cách giảm.
  - E2: Hai thuật toán cho chi phí khác nhau → chặn demo, mở issue lỗi.
- **Yêu cầu:** REQ-F-004, REQ-ALG-002.
- **Bằng chứng:** Ảnh so sánh + log benchmark.

## UC-11 — `[mở rộng]` Hành trình đi bộ + xe buýt

- **Tác nhân:** Người dùng muốn đi tuyến nội khu kết hợp xe buýt.
- **Tiền điều kiện:** Có GTFS hiện hành đã validate; Phase 10 được mở.
- **Luồng chính:** Chọn điểm đi/đến, mode transit → tìm hành trình đến sớm nhất, hiển thị chuyển tuyến.
- **Nhánh lỗi:** Feed hết hạn/thiếu `stop_times` → chỉ hiển thị tuyến tham khảo, không tính giờ.
- **Yêu cầu:** REQ-F-007, REQ-ALG-006.
- **Bằng chứng:** Validator report + đối chiếu 10^3 truy vấn.
