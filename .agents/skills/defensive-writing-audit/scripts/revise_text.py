#!/usr/bin/env python3
"""Apply only justified defensive-writing revisions.

Audit findings come from the layered detector. Automatic edits are limited to
high-confidence, protection-safe changes that pass meaning checks. The original
manuscript is never overwritten.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

MAX_BYTES = 2_000_000
MIN_AUTO_APPLY_CONFIDENCE = 0.65
AUTO_APPLY_ACTIONS = {"delete_frame", "simplify"}
ADVISORY_ONLY_CATEGORIES = {"D07", "D09"}
STACK_SIMPLIFICATIONS = (
    (re.compile(r"\bmay potentially\b", re.IGNORECASE), "may"),
    (re.compile(r"\bmight potentially\b", re.IGNORECASE), "might"),
    (re.compile(r"\bcould potentially\b", re.IGNORECASE), "could"),
    (re.compile(r"\bmay possibly\b", re.IGNORECASE), "may"),
    (re.compile(r"\bmight possibly\b", re.IGNORECASE), "might"),
    (re.compile(r"\bcould possibly\b", re.IGNORECASE), "could"),
    (re.compile(r"可能或许"), "可能"),
    (re.compile(r"或许可能"), "可能"),
    (re.compile(r"可能也许"), "可能"),
    (re.compile(r"也许可能"), "可能"),
)


class ReviseError(Exception):
    """修改工作流统一异常。"""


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
        ReviseError: 文件缺失、过大或无法读取。
    """
    try:
        if not path.is_file():
            raise ReviseError(f"missing_file:{path}")
        size = path.stat().st_size
        if size > MAX_BYTES:
            raise ReviseError(f"file_too_large:{path}:{size}")
        return path.read_text(encoding="utf-8-sig")
    except ReviseError:
        raise
    except OSError as exc:
        raise ReviseError(f"read_failed:{path}:{exc}") from exc


def write_text_file(path: Path, text: str) -> None:
    """写入新文本文件。

    Args:
        path: 输出路径。
        text: 待写入文本。

    Raises:
        ReviseError: 无法写入。
    """
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    except OSError as exc:
        raise ReviseError(f"write_failed:{path}:{exc}") from exc


def _load_module(filename: str, module_name: str):
    """加载同目录脚本模块。

    Args:
        filename: 脚本文件名。
        module_name: 模块名。

    Returns:
        已加载模块。

    Raises:
        ReviseError: 模块无法加载。
    """
    path = Path(__file__).resolve().parent / filename
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ReviseError(f"module_missing:{path}")
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as exc:
        raise ReviseError(f"module_load_failed:{path}:{exc}") from exc
    return module


def ensure_distinct_output(input_path: Path | None, output_path: Path | None) -> None:
    """拒绝覆盖原稿。

    Args:
        input_path: 原稿路径。
        output_path: 输出路径。

    Raises:
        ReviseError: 输出路径与原稿相同。
    """
    if input_path is None or output_path is None:
        return
    try:
        if input_path.resolve() == output_path.resolve():
            raise ReviseError("overwrite_forbidden")
    except ReviseError:
        raise
    except OSError as exc:
        raise ReviseError(f"path_resolve_failed:{exc}") from exc


def simplify_stacked_uncertainty(sentence: str) -> str | None:
    """在保留至少一个缓和词的前提下压缩叠加不确定性。

    Args:
        sentence: 原句。

    Returns:
        简化句；无需或无法简化时返回 None。
    """
    revised = sentence
    for pattern, replacement in STACK_SIMPLIFICATIONS:
        revised = pattern.sub(replacement, revised)
    if revised == sentence:
        return None
    return revised


def _sentence_key(finding: dict[str, Any]) -> tuple[int, int]:
    """返回发现对应的段落/句子键。

    Args:
        finding: 检测发现。

    Returns:
        (paragraph_index, sentence_index)。
    """
    return (int(finding.get("paragraph_index") or 0), int(finding.get("sentence_index") or 0))


def propose_revision(finding: dict[str, Any]) -> str | None:
    """为单条发现生成候选修订句。

    Args:
        finding: 检测发现。

    Returns:
        候选修订句；不能安全生成时返回 None。
    """
    action = str(finding.get("recommendation") or "")
    original = str(finding.get("original_text") or "")
    if action == "delete_frame":
        suggested = finding.get("revised_text")
        return str(suggested) if suggested else None
    if action == "simplify":
        return simplify_stacked_uncertainty(original)
    return None


def build_revision_record(
    finding: dict[str, Any],
    revised_text: str | None,
    applied: bool,
    verification: dict[str, Any] | None,
    reason: str,
) -> dict[str, Any]:
    """构造单条修改记录。

    Args:
        finding: 检测发现。
        revised_text: 修订句。
        applied: 是否已应用到新文本。
        verification: 单句验证结果。
        reason: 应用或搁置原因。

    Returns:
        修改记录。
    """
    return {
        "finding_id": finding.get("id"),
        "original_text": finding.get("original_text"),
        "revised_text": revised_text,
        "category": finding.get("category"),
        "reason": reason,
        "rule_ids": finding.get("rule_ids", []),
        "severity": finding.get("severity"),
        "confidence": finding.get("confidence"),
        "recommendation": finding.get("recommendation"),
        "applied": applied,
        "verification": verification,
    }


def revise_text(
    text: str,
    rulebook: dict[str, Any] | None = None,
    semantic_mode: str = "heuristic",
) -> dict[str, Any]:
    """对学术文本执行可追溯的保守修改。

    Args:
        text: 原文。
        rulebook: 可选规则手册。
        semantic_mode: 上下文层模式。

    Returns:
        含审计、修订文本与修改记录的结果。

    Raises:
        ReviseError: 输入非法或依赖模块失败。
    """
    if text is None:
        raise ReviseError("empty_input")
    text = text.lstrip("\ufeff")
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise ReviseError("input_too_large")

    detect = _load_module("detect_defensive_writing.py", "detect_defensive_writing")
    verify = _load_module("verify_meaning.py", "verify_meaning")
    try:
        rulebook = rulebook or detect.load_rulebook(skill_root())
        audit = detect.detect_text(text, rulebook, semantic_mode=semantic_mode)
    except Exception as exc:
        raise ReviseError(f"audit_failed:{exc}") from exc

    findings = list(audit.get("findings", []))
    sentence_groups: dict[tuple[int, int], list[dict[str, Any]]] = {}
    for finding in findings:
        sentence_groups.setdefault(_sentence_key(finding), []).append(finding)

    revised = text
    records: list[dict[str, Any]] = []
    applied_count = 0
    for finding in findings:
        original_sentence = str(finding.get("original_text") or "")
        group = sentence_groups.get(_sentence_key(finding), [])
        proposed = propose_revision(finding)
        verification = None
        applied = False
        reason = "kept_for_review"

        if finding.get("protection_status") == "Protected" or finding.get("recommendation") == "retain":
            reason = "protected_or_retain"
        elif any(item.get("protection_status") == "Protected" for item in group):
            reason = "sentence_contains_protected_finding"
        elif str(finding.get("category") or "") in ADVISORY_ONLY_CATEGORIES or any(
            str(item.get("category") or "") in ADVISORY_ONLY_CATEGORIES for item in group
        ):
            reason = "d07_d09_advisory_only"
        elif str(finding.get("recommendation") or "") not in AUTO_APPLY_ACTIONS:
            reason = "recommendation_not_auto_applicable"
        elif float(finding.get("confidence") or 0) < MIN_AUTO_APPLY_CONFIDENCE:
            reason = "low_confidence"
        elif not proposed:
            reason = "no_safe_revision_generated"
        elif original_sentence not in revised:
            reason = "original_sentence_not_unique_or_missing"
        elif revised.count(original_sentence) != 1:
            reason = "original_sentence_not_unique_or_missing"
        else:
            verification = verify.verify_texts(original_sentence, proposed, rulebook)
            if verification.get("status") == "FAIL" or verification.get("rule_level_status") == "FAIL":
                reason = "verification_failed"
            else:
                revised = revised.replace(original_sentence, proposed, 1)
                applied = True
                applied_count += 1
                reason = "applied_after_verification"
                finding["revised_text"] = proposed

        records.append(
            build_revision_record(finding, proposed, applied, verification, reason)
        )

    document_verification = verify.verify_texts(text, revised, rulebook)
    if document_verification.get("status") == "FAIL" or document_verification.get("rule_level_status") == "FAIL":
        revised = text
        applied_count = 0
        for record in records:
            if record["applied"]:
                record["applied"] = False
                record["reason"] = "reverted_after_document_verification_failed"
        document_verification = verify.verify_texts(text, revised, rulebook)

    audit["revised_document"] = revised
    audit["revision_records"] = records
    audit["revision_summary"] = {
        "applied": applied_count > 0,
        "applied_count": applied_count,
        "pending_count": sum(1 for item in records if not item["applied"]),
        "reason": (
            "Only justified, verified revisions were written to a new document."
            if applied_count
            else "No revision met the automatic application criteria."
        ),
        "original_overwritten": False,
    }
    audit["verification"] = {
        "meaning_preserved": document_verification["checks"]["meaning_preserved"],
        "evidence_strength_preserved": document_verification["checks"]["evidence_strength_preserved"],
        "limitations_preserved": document_verification["checks"]["limitations_preserved"],
        "citations_preserved": document_verification["checks"]["citations_preserved"],
        "status": document_verification["status"],
        "rule_level_status": document_verification.get("rule_level_status"),
        "semantic_model_check": document_verification.get("semantic_model_check", "NOT_EXECUTED"),
        "details": document_verification,
    }
    stale_limits = {
        "The original text was not modified.",
        "Suggested revisions are advisory only and were not applied.",
    }
    audit["limits"] = [
        item for item in audit.get("limits", []) if item not in stale_limits
    ] + [
        "Automatic revision applies only delete_frame or conservative simplify actions.",
        "D07 and D09 findings are advisory only and are never auto-applied from category labels.",
        "Low-confidence, protected, unverified, or ambiguous revisions were not applied.",
        "Revisions were written to a new document; the original manuscript was not overwritten.",
    ]
    return audit


def main(argv: list[str] | None = None) -> int:
    """命令行入口。

    Args:
        argv: 可选参数。

    Returns:
        成功 0，失败非 0。
    """
    parser = argparse.ArgumentParser(description="Revise defensive writing conservatively")
    parser.add_argument("--input", type=Path, required=True, help="Original text file")
    parser.add_argument("--output", type=Path, required=True, help="New revised text file")
    parser.add_argument("--report", type=Path, default=None, help="Optional JSON report path")
    parser.add_argument("--root", type=Path, default=None, help="Skill root")
    parser.add_argument(
        "--semantic-mode",
        choices=("heuristic", "off"),
        default="heuristic",
        help="Context layer mode.",
    )
    args = parser.parse_args(argv)
    try:
        ensure_distinct_output(args.input, args.output)
        if args.report is not None:
            ensure_distinct_output(args.input, args.report)
        original = read_text_file(args.input)
        detect = _load_module("detect_defensive_writing.py", "detect_defensive_writing")
        rulebook = detect.load_rulebook(args.root.resolve() if args.root else skill_root())
        report = revise_text(original, rulebook, semantic_mode=args.semantic_mode)
        write_text_file(args.output, str(report["revised_document"]))
        if args.report is not None:
            write_text_file(args.report, json.dumps(report, ensure_ascii=False, indent=2))
        else:
            print(json.dumps(report, ensure_ascii=False, indent=2))
    except ReviseError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
