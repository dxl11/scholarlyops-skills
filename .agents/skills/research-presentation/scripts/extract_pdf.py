#!/usr/bin/env python3
"""CLI: extract text, images, and PDF kind from a PDF file."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from rp_lib.errors import ResearchPresentationError  # noqa: E402
from rp_lib.pdf_extract import extract_pdf  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    """命令行入口。

    Args:
        argv: 参数列表。

    Returns:
        进程退出码。
    """
    parser = argparse.ArgumentParser(description="Extract PDF text and images")
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--asset-dir", type=Path, default=None)
    args = parser.parse_args(argv)
    try:
        result = extract_pdf(args.input, args.asset_dir)
    except ResearchPresentationError as exc:
        print(json.dumps(exc.to_dict(), ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("status") in {"parsed", "partial"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
