#!/usr/bin/env python3
"""CLI: L3/L4 structural and layout QA."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from rp_lib.common import read_json  # noqa: E402
from rp_lib.errors import ResearchPresentationError  # noqa: E402
from rp_lib.qa import audit_layout_json, audit_structure, inspect_pptx  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    """命令行入口。

    Args:
        argv: 参数列表。

    Returns:
        进程退出码。
    """
    parser = argparse.ArgumentParser(description="Layout and structure QA")
    parser.add_argument("--presentation", required=True, type=Path)
    parser.add_argument("--pptx", type=Path, default=None)
    args = parser.parse_args(argv)
    try:
        presentation = read_json(args.presentation)
        payload = {
            "L3": audit_structure(presentation),
            "L4_estimate": audit_layout_json(presentation),
            "visual_render_executed": False,
            "note": "JSON layout checks are estimates. Rendered visual QA requires LibreOffice.",
        }
        if args.pptx:
            payload["pptx"] = inspect_pptx(args.pptx)
    except ResearchPresentationError as exc:
        print(json.dumps(exc.to_dict(), ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
