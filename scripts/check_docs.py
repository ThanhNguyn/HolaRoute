#!/usr/bin/env python3
"""Kiểm tra tối thiểu cho tài liệu HolaRoute.

- Link Markdown tương đối phải trỏ tới tệp/thư mục tồn tại.
- Không chấp nhận đường dẫn tuyệt đối kiểu Windows trong tài liệu.
- Một số tài liệu bắt buộc của Phase 0 phải tồn tại.

Chỉ dùng thư viện chuẩn; không cần cài thêm gói.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent

SKIP_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    "dist",
    "build",
    "data",
}

LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
WINDOWS_ABS_RE = re.compile(r"\b[A-Za-z]:\\")

REQUIRED = [
    "README.md",
    "CONTRIBUTING.md",
    "docs/requirements/source-documents.md",
    "docs/requirements/assignment-traceability.md",
    "docs/requirements/open-questions.md",
    "docs/requirements/product-scope.md",
    "docs/requirements/use-cases.md",
    "docs/requirements/acceptance-matrix.md",
    "docs/data-sources.md",
    "docs/evidence/evidence-status.md",
    "docs/policies/data-integrity.md",
    "docs/reports/phase-00-review.md",
]


def iter_markdown() -> list[Path]:
    files: list[Path] = []
    for path in ROOT.rglob("*.md"):
        if any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts):
            continue
        files.append(path)
    return sorted(files)


def check_file(path: Path) -> list[str]:
    errors: list[str] = []
    text = path.read_text(encoding="utf-8")
    rel = path.relative_to(ROOT)

    for line_no, line in enumerate(text.splitlines(), start=1):
        if WINDOWS_ABS_RE.search(line):
            errors.append(f"{rel}:{line_no}: đường dẫn tuyệt đối Windows: {line.strip()}")

    for match in LINK_RE.finditer(text):
        raw = match.group(1).strip()
        if not raw or raw.startswith(("#", "http://", "https://", "mailto:", "tel:")):
            continue
        if raw.startswith("<") and raw.endswith(">"):
            raw = raw[1:-1]
        target = raw.split("#", 1)[0].split("?", 1)[0]
        if not target:
            continue
        target_path = (path.parent / unquote(target)).resolve()
        try:
            target_path.relative_to(ROOT)
        except ValueError:
            errors.append(f"{rel}: link trỏ ra ngoài repo: {raw}")
            continue
        if not target_path.exists():
            line_no = text[: match.start()].count("\n") + 1
            errors.append(f"{rel}:{line_no}: link không tồn tại: {raw}")
    return errors


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    errors: list[str] = []

    for required in REQUIRED:
        if not (ROOT / required).exists():
            errors.append(f"thiếu tài liệu bắt buộc: {required}")

    files = iter_markdown()
    for path in files:
        errors.extend(check_file(path))

    if errors:
        print("KHÔNG ĐẠT:")
        for error in errors:
            print(f"- {error}")
        return 1

    print(f"ĐẠT: đã kiểm tra {len(files)} tệp Markdown, không có lỗi.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
