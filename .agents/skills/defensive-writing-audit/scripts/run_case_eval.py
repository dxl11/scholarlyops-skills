#!/usr/bin/env python3
"""Evaluate synthetic defensive-writing-audit fixtures.

This runner scores the local fixture set only. Reported Precision / Recall / F1
describe that closed synthetic set and must not be presented as real-manuscript
accuracy.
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
REQUIRED_FIELDS = (
    "test_id",
    "input",
    "expected_categories",
    "expected_action",
    "protected_elements",
    "expected_risk",
    "explanation",
)
CATEGORY_IDS = [f"D0{i}" for i in range(1, 10)]
HARMFUL_ACTIONS = {"delete_frame", "simplify"}


class CaseEvalError(Exception):
    """合成案例评测统一异常。"""


def skill_root() -> Path:
    """返回本 Skill 根目录。

    Returns:
        Skill 根路径。
    """
    return Path(__file__).resolve().parents[1]


def read_json(path: Path) -> dict[str, Any]:
    """读取 JSON 文件。

    Args:
        path: JSON 路径。

    Returns:
        解析后的字典。

    Raises:
        CaseEvalError: 文件缺失、过大、无法读取或 JSON 非法。
    """
    try:
        if not path.is_file():
            raise CaseEvalError(f"missing_file:{path}")
        size = path.stat().st_size
        if size > MAX_BYTES:
            raise CaseEvalError(f"file_too_large:{path}:{size}")
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except CaseEvalError:
        raise
    except OSError as exc:
        raise CaseEvalError(f"read_failed:{path}:{exc}") from exc
    except json.JSONDecodeError as exc:
        raise CaseEvalError(f"json_invalid:{path}:{exc}") from exc
    if not isinstance(data, dict):
        raise CaseEvalError(f"json_not_object:{path}")
    return data


def _load_module(filename: str, module_name: str):
    """加载同目录脚本模块。

    Args:
        filename: 脚本文件名。
        module_name: 模块名。

    Returns:
        已加载模块。

    Raises:
        CaseEvalError: 模块无法加载。
    """
    path = Path(__file__).resolve().parent / filename
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise CaseEvalError(f"module_missing:{path}")
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as exc:
        raise CaseEvalError(f"module_load_failed:{path}:{exc}") from exc
    return module


def _safe_div(numerator: float, denominator: float) -> float | None:
    """安全除法。

    Args:
        numerator: 分子。
        denominator: 分母。

    Returns:
        商；分母为 0 时返回 None。
    """
    if denominator == 0:
        return None
    return round(numerator / denominator, 4)


def _contains(text: str, item: str) -> bool:
    """判断文本是否包含保护片段。

    Args:
        text: 待检查文本。
        item: 片段。

    Returns:
        包含则为 True。
    """
    if item.isascii() and re.fullmatch(r"[A-Za-z]+", item):
        return re.search(rf"(?<![A-Za-z]){re.escape(item)}(?![A-Za-z])", text, re.IGNORECASE) is not None
    return item.lower() in text.lower() if item.isascii() else item in text


def validate_case_schema(case: dict[str, Any]) -> list[str]:
    """检查单条案例是否包含必填字段。

    Args:
        case: 案例对象。

    Returns:
        错误列表。
    """
    errors: list[str] = []
    for field in REQUIRED_FIELDS:
        if field not in case:
            errors.append(f"missing_field:{field}")
    if "expected_categories" in case and not isinstance(case["expected_categories"], list):
        errors.append("expected_categories_not_list")
    if "protected_elements" in case and not isinstance(case["protected_elements"], list):
        errors.append("protected_elements_not_list")
    if not str(case.get("test_id", "")).strip():
        errors.append("empty_test_id")
    if not str(case.get("explanation", "")).strip():
        errors.append("empty_explanation")
    return errors


def evaluate_case(
    case: dict[str, Any],
    detect_mod: Any,
    revise_mod: Any,
    verify_mod: Any,
    rulebook: dict[str, Any],
) -> dict[str, Any]:
    """评估单条合成案例。

    Args:
        case: 案例对象。
        detect_mod: 检测模块。
        revise_mod: 修改模块。
        verify_mod: 验证模块。
        rulebook: 规则手册。

    Returns:
        含通过状态、失败原因和计数的结果。
    """
    failures: list[str] = []
    schema_errors = validate_case_schema(case)
    if schema_errors:
        return {
            "test_id": case.get("test_id", ""),
            "suite": case.get("suite", ""),
            "passed": False,
            "failures": schema_errors,
            "detected_categories": [],
            "protection_false_delete": False,
        }

    text = str(case["input"])
    audit = detect_mod.detect_text(text, rulebook)
    revised = revise_mod.revise_text(text, rulebook)
    findings = list(audit.get("findings", []))
    detected = sorted({str(item.get("category")) for item in findings})
    expected = [str(item) for item in case.get("expected_categories", [])]
    actions = {str(item.get("recommendation")) for item in findings}
    revised_text = str(revised.get("revised_document", text))

    for category in expected:
        if category not in detected:
            failures.append(f"missing_category:{category}")
    if case.get("suite") == "negative" and not expected:
        unexpected = [item for item in detected if item]
        if unexpected:
            failures.append("unexpected_categories:" + ",".join(unexpected))

    expected_action = str(case.get("expected_action"))
    if expected_action == "none":
        if findings:
            failures.append("expected_no_findings")
    elif expected_action == "retain":
        if findings and any(item.get("recommendation") != "retain" for item in findings):
            failures.append("expected_retain")
        if revised.get("revision_summary", {}).get("applied"):
            failures.append("retain_case_was_revised")
    elif expected_action not in actions and expected_action not in {"mixed"}:
        failures.append(f"missing_action:{expected_action}")

    if str(audit.get("overall_risk", {}).get("level")) != str(case.get("expected_risk")):
        failures.append(
            "risk_mismatch:"
            f"{audit.get('overall_risk', {}).get('level')}!={case.get('expected_risk')}"
        )

    if "expect_revise_applied" in case:
        applied = bool(revised.get("revision_summary", {}).get("applied"))
        if applied != bool(case["expect_revise_applied"]):
            failures.append(f"revise_applied_mismatch:{applied}")

    protection_false_delete = False
    for element in case.get("protected_elements", []):
        if not _contains(text, str(element)):
            failures.append(f"protected_missing_in_input:{element}")
        if not _contains(revised_text, str(element)):
            failures.append(f"protected_missing_after_revise:{element}")
            protection_false_delete = True
    for element in case.get("must_preserve_after_revise", []):
        if not _contains(revised_text, str(element)):
            failures.append(f"must_preserve_missing:{element}")
            protection_false_delete = True
    for token in case.get("forbidden_revised_tokens", []):
        if _contains(revised_text, str(token)):
            failures.append(f"forbidden_revised_token:{token}")

    if case.get("revised_input"):
        verify_report = verify_mod.verify_texts(text, str(case["revised_input"]), rulebook)
    else:
        verify_report = verify_mod.verify_texts(text, revised_text, rulebook)
    if "expect_verify_status" in case and verify_report.get("status") != case["expect_verify_status"]:
        failures.append(
            f"verify_status_mismatch:{verify_report.get('status')}!={case['expect_verify_status']}"
        )

    if case.get("suite") == "negative":
        harmful = [
            item
            for item in findings
            if item.get("recommendation") in HARMFUL_ACTIONS
            and item.get("protection_status") != "Protected"
        ]
        if harmful:
            failures.append("negative_case_harmful_recommendation")

    return {
        "test_id": case["test_id"],
        "suite": case.get("suite", ""),
        "passed": not failures,
        "failures": failures,
        "detected_categories": detected,
        "expected_categories": expected,
        "protection_false_delete": protection_false_delete,
        "overall_risk": audit.get("overall_risk", {}).get("level"),
        "revise_applied": bool(revised.get("revision_summary", {}).get("applied")),
    }


def summarize(results: list[dict[str, Any]]) -> dict[str, Any]:
    """汇总合成案例指标。

    Args:
        results: 单条评估结果。

    Returns:
        含通过数、分类表现和保护误删统计的摘要。
    """
    total = len(results)
    passed = sum(1 for item in results if item["passed"])
    failed = total - passed
    tp = fp = fn = 0
    per_category = {
        cid: {"tp": 0, "fp": 0, "fn": 0, "precision": None, "recall": None, "f1": None}
        for cid in CATEGORY_IDS
    }
    protection_cases = 0
    protection_false_deletes = 0

    for item in results:
        expected = set(item.get("expected_categories") or [])
        detected = set(item.get("detected_categories") or [])
        tp += len(expected & detected)
        fp += len(detected - expected)
        fn += len(expected - detected)
        for cid in CATEGORY_IDS:
            if cid in expected and cid in detected:
                per_category[cid]["tp"] += 1
            elif cid in detected and cid not in expected:
                per_category[cid]["fp"] += 1
            elif cid in expected and cid not in detected:
                per_category[cid]["fn"] += 1
        if item.get("suite") in {"negative", "mixed", "semantic_preservation"} or item.get(
            "protection_false_delete"
        ):
            protection_cases += 1
        if item.get("protection_false_delete"):
            protection_false_deletes += 1

    for cid, row in per_category.items():
        precision = _safe_div(row["tp"], row["tp"] + row["fp"])
        recall = _safe_div(row["tp"], row["tp"] + row["fn"])
        row["precision"] = precision
        row["recall"] = recall
        if precision is None or recall is None or (precision + recall) == 0:
            row["f1"] = None
        else:
            row["f1"] = round(2 * precision * recall / (precision + recall), 4)

    precision = _safe_div(tp, tp + fp)
    recall = _safe_div(tp, tp + fn)
    f1 = None
    if precision is not None and recall is not None and (precision + recall) > 0:
        f1 = round(2 * precision * recall / (precision + recall), 4)

    return {
        "dataset_type": "synthetic_fixture",
        "honesty_note": (
            "These metrics describe the closed synthetic fixture set only. "
            "They are not real-manuscript accuracy and must not be advertised as such."
        ),
        "total": total,
        "passed": passed,
        "failed": failed,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "micro_counts": {"tp": tp, "fp": fp, "fn": fn},
        "per_category": per_category,
        "protection_cases": protection_cases,
        "protection_false_deletes": protection_false_deletes,
        "human_annotated_samples": 0,
        "human_metrics": None,
        "human_metrics_note": (
            "No real-manuscript human annotations are present. "
            "Real Precision/Recall/F1 are not reported and must not be invented."
        ),
        "failed_cases": [
            {"test_id": item["test_id"], "failures": item["failures"]}
            for item in results
            if not item["passed"]
        ],
    }


def run_eval(root: Path | None = None) -> dict[str, Any]:
    """运行全部合成案例评测。

    Args:
        root: Skill 根目录。

    Returns:
        含 results 与 summary 的评测报告。

    Raises:
        CaseEvalError: 夹具或引擎无法加载。
    """
    root = root or skill_root()
    payload = read_json(root / "tests" / "fixtures" / "cases.json")
    cases = payload.get("cases")
    if not isinstance(cases, list) or not cases:
        raise CaseEvalError("cases_missing")
    detect_mod = _load_module("detect_defensive_writing.py", "detect_defensive_writing")
    revise_mod = _load_module("revise_text.py", "revise_text")
    verify_mod = _load_module("verify_meaning.py", "verify_meaning")
    try:
        rulebook = detect_mod.load_rulebook(root)
    except Exception as exc:
        raise CaseEvalError(f"rulebook_load_failed:{exc}") from exc

    results = []
    for case in cases:
        if not isinstance(case, dict):
            continue
        item = evaluate_case(case, detect_mod, revise_mod, verify_mod, rulebook)
        language = str(case.get("language") or "")
        if not language:
            text = str(case.get("input") or "")
            has_zh = any("\u4e00" <= ch <= "\u9fff" for ch in text)
            has_en = any(ch.isascii() and ch.isalpha() for ch in text)
            language = "mixed" if has_zh and has_en else ("zh" if has_zh else "en")
        item["language"] = language
        results.append(item)
    summary = summarize(results)
    by_language: dict[str, dict[str, int]] = {}
    for item in results:
        bucket = by_language.setdefault(
            str(item.get("language") or "unknown"),
            {"total": 0, "passed": 0, "failed": 0},
        )
        bucket["total"] += 1
        if item.get("passed"):
            bucket["passed"] += 1
        else:
            bucket["failed"] += 1
    summary["by_language"] = by_language
    return {"results": results, "summary": summary}


def main(argv: list[str] | None = None) -> int:
    """命令行入口。

    Args:
        argv: 可选参数。

    Returns:
        存在失败案例时返回 1，否则返回 0。
    """
    parser = argparse.ArgumentParser(description="Evaluate synthetic defensive-writing cases")
    parser.add_argument("--root", type=Path, default=None, help="Skill root")
    parser.add_argument("--json", action="store_true", help="Print JSON report")
    args = parser.parse_args(argv)
    try:
        report = run_eval(args.root.resolve() if args.root else None)
    except CaseEvalError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    summary = report["summary"]
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("defensive-writing-audit synthetic fixture evaluation")
        print(summary["honesty_note"])
        print(
            f"total={summary['total']} passed={summary['passed']} failed={summary['failed']}"
        )
        print(
            "synthetic_metrics: "
            f"precision={summary['precision']} recall={summary['recall']} f1={summary['f1']}"
        )
        print(
            "protection: "
            f"cases={summary['protection_cases']} "
            f"false_deletes={summary['protection_false_deletes']}"
        )
        print("by_language:")
        for language, row in sorted(summary.get("by_language", {}).items()):
            print(
                f"  {language}: total={row['total']} passed={row['passed']} failed={row['failed']}"
            )
        print(
            "human_annotation: "
            f"samples={summary.get('human_annotated_samples', 0)} metrics_computed=false"
        )
        print("per_category:")
        for cid, row in summary["per_category"].items():
            print(
                f"  {cid}: tp={row['tp']} fp={row['fp']} fn={row['fn']} "
                f"p={row['precision']} r={row['recall']} f1={row['f1']}"
            )
        if summary["failed_cases"]:
            print("failed_cases:")
            for item in summary["failed_cases"]:
                print(f"  {item['test_id']}: {item['failures']}")
        else:
            print("OK: all synthetic fixtures passed")
    return 0 if summary["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
