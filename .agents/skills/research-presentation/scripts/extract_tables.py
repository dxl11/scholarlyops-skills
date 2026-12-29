#!/usr/bin/env python3
"""CLI: extract tables from CSV, XLSX, DOCX, Markdown, or text."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from rp_lib.errors import ResearchPresentationError  # noqa: E402
from rp_lib.office_extract import (  # noqa: E402
    extract_csv,
    extract_docx,
    extract_text_file,
    extract_xlsx,
)


def extract_tables(path: Path) -> dict:
    """按文件类型提取表格。

    Args:
        path: 输入文件。

    Returns:
        含 tables 的结果。

    Raises:
        ResearchPresentationError: 不支持的类型或解析失败。
    """
    suffix = path.suffix.lower()
    if suffix == ".csv":
        result = extract_csv(path)
    elif suffix == ".xlsx":
        result = extract_xlsx(path)
    elif suffix == ".docx":
        result = extract_docx(path)
    elif suffix in {".md", ".txt", ".markdown"}:
        result = extract_text_file(path)
    else:
        raise ResearchPresentationError(
            f"Table extraction does not support {suffix}",
            code="TABLE_TYPE_UNSUPPORTED",
        )
    return {
        "status": result.get("status"),
        "tables": result.get("tables", []),
        "message": result.get("message"),
    }


def main(argv: list[str] | None = None) -> int:
    """命令行入口。

    Args:
        argv: 参数列表。

    Returns:
        进程退出码。
    """
    parser = argparse.ArgumentParser(description="Extract tables")
    parser.add_argument("--input", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        result = extract_tables(args.input)
    except ResearchPresentationError as exc:
        print(json.dumps(exc.to_dict(), ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("tables") else 1


if __name__ == "__main__":
    raise SystemExit(main())
