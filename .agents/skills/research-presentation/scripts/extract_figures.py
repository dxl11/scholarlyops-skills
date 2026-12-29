#!/usr/bin/env python3
"""CLI: extract original figures from PDF, DOCX, or image files."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from rp_lib.errors import ResearchPresentationError  # noqa: E402
from rp_lib.office_extract import extract_docx, extract_image  # noqa: E402
from rp_lib.pdf_extract import extract_pdf  # noqa: E402


def extract_figures(path: Path, asset_dir: Path) -> dict:
    """按文件类型提取原始图片。

    Args:
        path: 输入文件。
        asset_dir: 图片输出目录。

    Returns:
        含 images 的结果字典。

    Raises:
        ResearchPresentationError: 不支持的类型或解析失败。
    """
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        result = extract_pdf(path, asset_dir)
    elif suffix == ".docx":
        result = extract_docx(path, asset_dir)
    elif suffix in {".png", ".jpg", ".jpeg", ".svg"}:
        result = extract_image(path)
    else:
        raise ResearchPresentationError(
            f"Figure extraction does not support {suffix}",
            code="FIGURE_TYPE_UNSUPPORTED",
        )
    return {
        "status": result.get("status"),
        "images": result.get("images", []),
        "message": result.get("message"),
        "origin_policy": "Extracted images are original_figure; pixels are not digitized.",
    }


def main(argv: list[str] | None = None) -> int:
    """命令行入口。

    Args:
        argv: 参数列表。

    Returns:
        进程退出码。
    """
    parser = argparse.ArgumentParser(description="Extract original figures")
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--asset-dir", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        result = extract_figures(args.input, args.asset_dir)
    except ResearchPresentationError as exc:
        print(json.dumps(exc.to_dict(), ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("images") else 1


if __name__ == "__main__":
    raise SystemExit(main())
