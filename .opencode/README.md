# HolaRoute — `research-assistant` subagent

## Vị trí và vai trò

- Định nghĩa: `.opencode/agents/research-assistant.md` (OpenCode V2 tự nạp theo project scope; không cần sửa `opencode.json`).
- `mode: subagent`: chỉ được Primary Agent gọi qua tool `subagent`, không dùng làm primary agent.
- Không đặt `model`: kế thừa model của session cha. Muốn model riêng thì thêm `model: provider/model` vào frontmatter.
- Vai trò: nghiên cứu read-only, tổng hợp bằng chứng, phát hiện mâu thuẫn/rủi ro và trả báo cáo theo cấu trúc `A–F`. Không sửa code, dữ liệu, cấu hình hay Git state.

## Cách gọi

Trong session của Primary Agent, yêu cầu bằng ngôn ngữ tự nhiên:

```text
Dùng subagent research-assistant để research: Vì sao HolaRoute dùng EPSG:32648 cho tính khoảng cách/diện tích?
```

Hoặc Primary Agent gọi trực tiếp tool `subagent`:

```js
subagent({
  agent: "research-assistant",
  description: "Research EPSG:32648",
  prompt: `Research: Vì sao HolaRoute dùng EPSG:32648 cho tính khoảng cách/diện tích?
Phạm vi: đọc AGENTS.md, tài liệu Phase 1/2, evidence và scripts liên quan CRS.
Yêu cầu: đối chiếu official docs/EPSG; kiểm tra một file qua GitHub MCP; phân biệt Fact/Assumption/Recommendation.
Trả báo cáo theo đúng A–F, kèm path:line, URL, ref/commit và ngày truy cập.`
})
```

- Subagent chạy nền trong child session với context mới; kết quả được gửi lại khi agent idle. Có thể follow-up cùng `sessionID` nhưng không dùng chung trí nhớ với session khác.
- Prompt tốt nên có: câu hỏi cần trả lời; tài liệu/phạm vi cần đọc; nguồn bắt buộc; mức chi tiết; phần cần bàn giao. Không cần nhắc lại format `A–F` vì đã nằm trong system prompt, nhưng có thể nhấn mạnh phạm vi.

## Tool và quyền

| Nhóm | Quyền |
|---|---|
| Đọc repo | `read`, `glob`, `grep`; đọc `*.env`, `*.env.*` bị **deny** |
| Nguồn ngoài | `webfetch`, `websearch` |
| GitHub MCP (read-only) | `get_file_contents`, `search_code`, `search_repositories`, `list_branches`, `list_commits`, `get_commit`, `search_commits`, `list_tags`, `get_tag`, `list_releases`, `get_latest_release`, `get_release_by_tag`, `list_issues`, `issue_read`, `search_issues`, `list_pull_requests`, `pull_request_read`, `search_pull_requests` |
| Context7 MCP | `resolve-library-id`, `query-docs` |
| Bị chặn | `edit`/`write`/`patch`, `shell`, `execute`, `subagent`, `question`, `skill`, `external_directory`, `generate_image`, toàn bộ tool GitHub ghi/xóa và mọi action không có trong allowlist |

- Luật đầu tiên là `deny *`, sau đó mới allow các tool đọc; tool MCP mới thêm sẽ bị chặn mặc định (fail-closed).
- `execute` bị chặn nên Code Mode bị tắt; tool GitHub/Context7 được expose trực tiếp và vẫn chịu allowlist trên. Không có đường vòng qua `fetch`, worktree hay shell.
- Quyền này là kiểm soát ở tầng tool của OpenCode, không phải sandbox OS. Subagent vẫn có thể đọc mọi file không phải `.env` trong workspace và gọi các URL công khai qua `webfetch`/`websearch`; không thể sửa file hoặc chạy lệnh.

## Giới hạn cần biết

- Không chạy được shell, test, benchmark hay lệnh Git; không đọc được thư mục local ngoài workspace. Việc tái lập số liệu benchmark phải do Primary Agent hoặc agent coding thực hiện.
- Không có quyền hỏi người dùng; thiếu dữ kiện sẽ được ghi là giả định hoặc "Chưa xác minh".
- GitHub/Context7 phụ thuộc MCP server và credential đang cấu hình. Nếu lỗi hoặc bị từ chối, subagent phải báo rõ trong báo cáo.
- Kết quả nghiên cứu chỉ là đầu vào; Primary Agent vẫn chịu trách nhiệm kiểm tra lại trước khi sửa code hoặc chốt quyết định.
