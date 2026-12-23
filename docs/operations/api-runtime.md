# Vận hành HolaRoute API (Phase 5)

## 1. Khởi chạy cục bộ

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn api.main:app --reload --host 127.0.0.1 --port 8000
```

- Swagger UI: `http://127.0.0.1:8000/docs`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`

## 2. Cấu hình runtime

| Biến môi trường | Mặc định | Ý nghĩa |
|---|---|---|
| `HOLAROUTE_GRAPH_DIR` | `data/processed/graphs` | Thư mục chứa `manifest.json`, `.hrag` và `.hrw` |

- Graph được nạp **một lần** trong `lifespan` khi startup; `/ready` chỉ trả `200` khi `load_package` xác minh thành công schema, kích thước và SHA-256.
- Log mỗi request gồm `id`, `method`, `path`, `status`, `elapsed_ms`; không ghi secret hay stack trace trả về client.
