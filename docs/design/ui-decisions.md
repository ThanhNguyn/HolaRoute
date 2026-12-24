# Quyết định giao diện — HolaRoute (Phase 6.2)

- **Nguyên tắc thiết kế:** công cụ bản đồ ưu tiên độ rõ, tương phản cao và không trang trí thừa.
- **Bảng màu:** nền giấy `#f8f9fa` / `#ffffff`, biên `#dfe3e8`, chữ chính `#111827` / phụ `#4b5563` (tương phản ≥ 4.5:1), điểm nhấn duy nhất **VNU Green `#0f6b4b`**; cảnh báo amber `#78350f`/`#fef3c7`, lỗi `#991b1b`/`#fee2e2`, thông tin `#1e3a8a`/`#dbeafe`.
- **Typography:** `Be Vietnam Pro` hỗ trợ dấu tiếng Việt chuẩn, `tabular-nums` cho khoảng cách/thời gian/tọa độ, không dùng eyebrow/kicker trên tiêu đề.
- **Icon:** `lucide-react` đồng bộ nét stroke; không dùng emoji thay icon hệ thống.
- **Bản đồ & Attribution:** `MapLibre GL JS` (`v6.23.1`) + vector tiles **`OpenFreeMap` (`bright`)** (đầy đủ màu sắc/chi tiết đường, công trình, hồ nước, không rối mắt như `liberty`, sắc nét mọi zoom/HiDPI, không cần API key) kèm attribution `OpenFreeMap © OpenMapTiles · Data from OpenStreetMap` luôn hiển thị ở góc dưới phải (nếu cần offline/production riêng thì tự host PMTiles).
- **Responsive:** desktop docked rail `360px`; mobile `≤768px` chuyển thành bottom sheet thu/mở, chú giải chuyển lên góc trên trái để không che điều khiển.
