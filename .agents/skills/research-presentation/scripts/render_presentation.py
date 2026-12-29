#!/usr/bin/env python3
"""CLI: optional LibreOffice render of a PPTX. Never claims success if skipped."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from rp_lib.common import which_tool, write_json  # noqa: E402
from rp_lib.errors import ResearchPresentationError  # noqa: E402


def render_pptx(pptx_path: Path, out_dir: Path) -> dict:
    """尝试用 LibreOffice 将 PPTX 转为 PDF。

    Args:
        pptx_path: 输入 PPTX。
        out_dir: 输出目录。

    Returns:
        渲染状态。LibreOffice 缺失时 status 为 not_executed。
    """
    soffice = which_tool(["soffice", "libreoffice"])
    if not soffice:
        return {
            "status": "not_executed",
            "reason": "LIBREOFFICE_UNAVAILABLE",
            "message": "LibreOffice was not found. PPTX render QA was not executed.",
        }
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        proc = subprocess.run(
            [
                soffice,
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                str(out_dir),
                str(pptx_path),
            ],
            capture_output=True,
            timeout=120,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise ResearchPresentationError(
            "LibreOffice conversion timed out",
            code="RENDER_TIMEOUT",
        ) from exc
    except OSError as exc:
        raise ResearchPresentationError(
            "LibreOffice conversion failed to start",
            code="RENDER_START_FAILED",
            details={"error": str(exc)},
        ) from exc
    pdf_path = out_dir / (pptx_path.stem + ".pdf")
    if proc.returncode != 0 or not pdf_path.exists():
        return {
            "status": "failed",
            "reason": "LIBREOFFICE_FAILED",
            "stderr": proc.stderr.decode("utf-8", errors="replace")[-1000:],
        }
    return {"status": "rendered_pdf", "pdf": str(pdf_path)}


def main(argv: list[str] | None = None) -> int:
    """命令行入口。

    Args:
        argv: 参数列表。

    Returns:
        进程退出码。
    """
    parser = argparse.ArgumentParser(description="Render PPTX with LibreOffice if available")
    parser.add_argument("--pptx", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--report", type=Path, default=None)
    args = parser.parse_args(argv)
    try:
        result = render_pptx(args.pptx, args.out_dir)
        if args.report:
            write_json(args.report, result)
        else:
            print(json.dumps(result, ensure_ascii=False, indent=2))
    except ResearchPresentationError as exc:
        print(json.dumps(exc.to_dict(), ensure_ascii=False, indent=2))
        return 2
    return 0 if result.get("status") in {"rendered_pdf", "not_executed"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
