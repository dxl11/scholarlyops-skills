#!/usr/bin/env python3
"""CLI: detect manual PPTX edits and refuse silent overwrite."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from rp_lib.common import sha256_file, write_json  # noqa: E402
from rp_lib.errors import ResearchPresentationError  # noqa: E402


def compare_versions(original: Path, user_file: Path, out_dir: Path) -> dict:
    """比较原始生成稿与用户文件。

    Args:
        original: 原始生成 PPTX。
        user_file: 用户可能已修改的 PPTX。
        out_dir: 新版本输出目录。

    Returns:
        冲突报告。不会覆盖 original 或 user_file。

    Raises:
        ResearchPresentationError: 文件缺失。
    """
    if not original.is_file() or not user_file.is_file():
        raise ResearchPresentationError(
            "Both original and user PPTX files must exist",
            code="EDIT_INPUT_MISSING",
        )
    original_hash = sha256_file(original)
    user_hash = sha256_file(user_file)
    changed = original_hash != user_hash
    out_dir.mkdir(parents=True, exist_ok=True)
    preserved_user = out_dir / "user_preserved.pptx"
    if preserved_user.exists():
        raise ResearchPresentationError(
            f"Refusing to overwrite existing file: {preserved_user}",
            code="OVERWRITE_REFUSED",
        )
    shutil.copy2(user_file, preserved_user)
    report = {
        "original": str(original),
        "user_file": str(user_file),
        "original_sha256": original_hash,
        "user_sha256": user_hash,
        "manual_edit_detected": changed,
        "merge_attempted": False,
        "merge_supported": False,
        "action": (
            "Manual edits detected. Original and user files were preserved. "
            "Write the updated deck as a new version; do not overwrite."
            if changed
            else "No hash difference detected. Still write updates as a new file."
        ),
        "preserved_user_copy": str(preserved_user),
    }
    report_path = out_dir / "edit_protection_report.json"
    write_json(report_path, report)
    report["report"] = str(report_path)
    return report


def main(argv: list[str] | None = None) -> int:
    """命令行入口。

    Args:
        argv: 参数列表。

    Returns:
        进程退出码。
    """
    parser = argparse.ArgumentParser(description="Protect manual PPTX edits")
    parser.add_argument("--original", required=True, type=Path)
    parser.add_argument("--user-file", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        report = compare_versions(args.original, args.user_file, args.out_dir)
    except ResearchPresentationError as exc:
        print(json.dumps(exc.to_dict(), ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
