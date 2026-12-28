#!/usr/bin/env python3
"""Audit / Revise / Verify workflow entry for defensive-writing-audit.

Audit detects only. Revise writes a new document. Verify compares original and
revised texts. None of these modes overwrite the original manuscript.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

MAX_BYTES = 2_000_000


class WorkflowError(Exception):
    """工作流统一异常。"""


def skill_root() -> Path:
    """返回本 Skill 根目录。

    Returns:
        Skill 根路径。
    """
    return Path(__file__).resolve().parents[1]


def read_text_file(path: Path) -> str:
    """读取文本文件。

    Args:
        path: 输入路径。

    Returns:
        文件全文。

    Raises:
        WorkflowError: 文件缺失、过大或无法读取。
    """
    try:
        if not path.is_file():
            raise WorkflowError(f"missing_file:{path}")
        size = path.stat().st_size
        if size > MAX_BYTES:
            raise WorkflowError(f"file_too_large:{path}:{size}")
        return path.read_text(encoding="utf-8-sig")
    except WorkflowError:
        raise
    except OSError as exc:
        raise WorkflowError(f"read_failed:{path}:{exc}") from exc


def write_text_file(path: Path, text: str) -> None:
    """写入新文件。

    Args:
        path: 输出路径。
        text: 待写入文本。

    Raises:
        WorkflowError: 无法写入。
    """
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    except OSError as exc:
        raise WorkflowError(f"write_failed:{path}:{exc}") from exc


def _load_module(filename: str, module_name: str):
    """加载同目录脚本模块。

    Args:
        filename: 脚本文件名。
        module_name: 模块名。

    Returns:
        已加载模块。

    Raises:
        WorkflowError: 模块无法加载。
    """
    path = Path(__file__).resolve().parent / filename
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise WorkflowError(f"module_missing:{path}")
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as exc:
        raise WorkflowError(f"module_load_failed:{path}:{exc}") from exc
    return module


def ensure_not_overwrite(original: Path, *outputs: Path | None) -> None:
    """确保输出不会覆盖原稿。

    Args:
        original: 原稿路径。
        outputs: 候选输出路径。

    Raises:
        WorkflowError: 任一输出与原稿相同。
    """
    try:
        source = original.resolve()
        for item in outputs:
            if item is not None and item.resolve() == source:
                raise WorkflowError("overwrite_forbidden")
    except WorkflowError:
        raise
    except OSError as exc:
        raise WorkflowError(f"path_resolve_failed:{exc}") from exc


def run_audit(text: str, root: Path | None = None, semantic_mode: str = "heuristic") -> dict[str, Any]:
    """执行只检测不修改的 Audit。

    Args:
        text: 原文。
        root: Skill 根目录。
        semantic_mode: 上下文层模式。

    Returns:
        审计报告。

    Raises:
        WorkflowError: 检测失败。
    """
    detect = _load_module("detect_defensive_writing.py", "detect_defensive_writing")
    try:
        report = detect.detect_text(
            text,
            detect.load_rulebook(root or skill_root()),
            semantic_mode=semantic_mode,
        )
    except Exception as exc:
        raise WorkflowError(f"audit_failed:{exc}") from exc
    report["mode"] = "Audit"
    report["revision_summary"]["applied"] = False
    report["revised_document"] = text
    return report


def run_revise(text: str, root: Path | None = None, semantic_mode: str = "heuristic") -> dict[str, Any]:
    """执行保守 Revise。

    Args:
        text: 原文。
        root: Skill 根目录。
        semantic_mode: 上下文层模式。

    Returns:
        修订报告。

    Raises:
        WorkflowError: 修订失败。
    """
    revise = _load_module("revise_text.py", "revise_text")
    detect = _load_module("detect_defensive_writing.py", "detect_defensive_writing")
    try:
        report = revise.revise_text(
            text,
            detect.load_rulebook(root or skill_root()),
            semantic_mode=semantic_mode,
        )
    except Exception as exc:
        raise WorkflowError(f"revise_failed:{exc}") from exc
    report["mode"] = "Revise"
    return report


def render_markdown_report(report: dict[str, Any]) -> str:
    """把结构化报告渲染为 Markdown，不改变 JSON 契约。

    Args:
        report: Audit / Revise / Verify / Reviewer Response 报告。

    Returns:
        Markdown 文本。
    """
    mode = str(report.get("mode") or "Audit")
    lines = [
        f"# Defensive Writing Audit Report ({mode})",
        "",
        "## Limits",
        "",
    ]
    for item in report.get("limits", []):
        lines.append(f"- {item}")
    if mode == "Verify" or report.get("semantic_model_check") == "NOT_EXECUTED":
        lines.extend(
            [
                "",
                "## Verification",
                "",
                f"- Overall status: {report.get('status')}",
                f"- Rule-level status: {report.get('rule_level_status', report.get('verification', {}).get('rule_level_status'))}",
                f"- Semantic model check: {report.get('semantic_model_check', 'NOT_EXECUTED')}",
            ]
        )
    summary = report.get("document_summary") or {}
    if summary:
        lines.extend(
            [
                "",
                "## Summary",
                "",
                f"- Total findings: {summary.get('total_findings', 0)}",
                f"- High-risk findings: {summary.get('high_risk', 0)}",
                f"- Moderate-risk findings: {summary.get('moderate_risk', 0)}",
                f"- Low-risk findings: {summary.get('low_risk', 0)}",
                f"- Protected expressions: {summary.get('protected_findings', 0)}",
            ]
        )
    findings = report.get("findings") or []
    if findings:
        lines.extend(["", "## Findings", ""])
        for item in findings:
            lines.extend(
                [
                    f"### {item.get('id')}",
                    "",
                    f"- Category: {item.get('category')}",
                    f"- Original: {item.get('original_text')}",
                    f"- Matched: {item.get('matched_expression')}",
                    f"- Protection: {item.get('protection_status')}",
                    f"- Recommendation: {item.get('recommendation')}",
                    f"- Confidence note: heuristic score, not a calibrated probability.",
                    "",
                ]
            )
    if report.get("revised_document") and mode in {"Revise", "Audit"}:
        lines.extend(["## Revised document", "", str(report.get("revised_document")), ""])
    lines.append("Scores are writing-review aids, not paper quality or AI-generation probability.")
    return "\n".join(lines).rstrip() + "\n"


def run_reviewer_response(
    text: str,
    root: Path | None = None,
    semantic_mode: str = "heuristic",
) -> dict[str, Any]:
    """审查审稿回复中的过度防御措辞，不自动改写。

    Args:
        text: 审稿回复文本。
        root: Skill 根目录。
        semantic_mode: 上下文层模式。

    Returns:
        带 Reviewer Response 标记的审计报告。

    Raises:
        WorkflowError: 检测失败。
    """
    report = run_audit(text, root, semantic_mode)
    report["mode"] = "Reviewer Response"
    report["limits"] = list(report.get("limits", [])) + [
        "Reviewer Response CLI runs detection only and does not rewrite the response.",
        "Professional courtesy, legitimate disagreement, and completed revision descriptions must be preserved.",
        "This mode does not replace review-response tracking of comments, loci, evidence, and status.",
        "Read references/prompts/reviewer-response-prompt.md before any Agent rewrite.",
    ]
    return report


def run_verify(
    original: str,
    revised: str,
    root: Path | None = None,
) -> dict[str, Any]:
    """执行 Verify。

    Args:
        original: 原文。
        revised: 修订文本。
        root: Skill 根目录。

    Returns:
        验证报告。

    Raises:
        WorkflowError: 验证失败。
    """
    verify = _load_module("verify_meaning.py", "verify_meaning")
    try:
        report = verify.verify_texts(
            original,
            revised,
            verify.load_rulebook(root or skill_root()),
        )
    except Exception as exc:
        raise WorkflowError(f"verify_failed:{exc}") from exc
    report["mode"] = "Verify"
    return report


def main(argv: list[str] | None = None) -> int:
    """命令行入口。

    Args:
        argv: 可选参数。

    Returns:
        成功 0，失败非 0。
    """
    parser = argparse.ArgumentParser(description="Run Audit, Revise, or Verify")
    parser.add_argument(
        "--mode",
        choices=("Audit", "Revise", "Verify", "Reviewer Response"),
        required=True,
    )
    parser.add_argument("--input", type=Path, required=True, help="Original text file")
    parser.add_argument("--revised", type=Path, default=None, help="Revised text for Verify")
    parser.add_argument("--output", type=Path, default=None, help="New output file")
    parser.add_argument("--report", type=Path, default=None, help="Optional JSON report path")
    parser.add_argument("--markdown", type=Path, default=None, help="Optional Markdown report path")
    parser.add_argument(
        "--format",
        choices=("json", "markdown"),
        default="json",
        help="Stdout format. JSON remains the default contract.",
    )
    parser.add_argument("--root", type=Path, default=None, help="Skill root")
    parser.add_argument(
        "--semantic-mode",
        choices=("heuristic", "off"),
        default="heuristic",
    )
    args = parser.parse_args(argv)
    root = args.root.resolve() if args.root else skill_root()

    try:
        ensure_not_overwrite(args.input, args.output, args.report, args.markdown)
        original = read_text_file(args.input)
        if args.mode == "Audit":
            report = run_audit(original, root, args.semantic_mode)
            if args.output is not None:
                raise WorkflowError("audit_does_not_write_revised_document")
        elif args.mode == "Reviewer Response":
            report = run_reviewer_response(original, root, args.semantic_mode)
            if args.output is not None:
                raise WorkflowError("reviewer_response_does_not_write_revised_document")
        elif args.mode == "Revise":
            if args.output is None:
                raise WorkflowError("revise_requires_output")
            report = run_revise(original, root, args.semantic_mode)
            write_text_file(args.output, str(report["revised_document"]))
        else:
            if args.revised is None:
                raise WorkflowError("verify_requires_revised")
            report = run_verify(original, read_text_file(args.revised), root)
        payload = json.dumps(report, ensure_ascii=False, indent=2)
        markdown = render_markdown_report(report)
        if args.report is not None:
            write_text_file(args.report, payload)
        if args.markdown is not None:
            write_text_file(args.markdown, markdown)
        if args.report is None and args.markdown is None:
            print(markdown if args.format == "markdown" else payload)
        elif args.format == "markdown" and args.report is not None:
            print(markdown)
    except WorkflowError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0 if report.get("status") != "FAIL" else 2


if __name__ == "__main__":
    raise SystemExit(main())
