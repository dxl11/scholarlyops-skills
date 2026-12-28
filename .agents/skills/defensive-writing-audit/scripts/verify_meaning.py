#!/usr/bin/env python3
"""Deterministic meaning-preservation checks for defensive-writing-audit.

Compares original and revised academic text for dropped qualifications,
citation loss, numeric drift, and evidence-strength upgrades. This is a
heuristic verifier, not a language-model judgment.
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
NUMBER_RE = re.compile(r"\d+(?:\.\d+)?%?")
TOKEN_RE = re.compile(r"[A-Za-z0-9]+(?:'[A-Za-z]+)?|[\u4e00-\u9fff]")
UNCERTAINTY_TOKENS = {
    "may",
    "might",
    "could",
    "suggest",
    "suggests",
    "indicate",
    "indicates",
    "associated",
    "association",
    "possibly",
    "potentially",
    "perhaps",
    "可能",
    "或许",
    "也许",
    "提示",
    "表明",
    "关联",
}
STRONG_EVIDENCE = {
    "demonstrate",
    "demonstrates",
    "establish",
    "establishes",
    "confirm",
    "confirms",
    "prove",
    "proves",
    "cause",
    "causes",
    "证明",
    "确立",
    "证实",
    "导致",
}
CAUSAL_UPGRADE = {"cause", "causes", "causal", "causation", "导致", "引起", "因果"}
ASSOCIATION_MARKERS = {"associated", "association", "相关", "关联"}
ALLOWED_STACK_DROPS = {"potentially", "possibly", "perhaps", "或许", "也许"}


class VerifyError(Exception):
    """语义验证统一异常。"""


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
        VerifyError: 文件缺失、过大或无法读取。
    """
    try:
        if not path.is_file():
            raise VerifyError(f"missing_file:{path}")
        size = path.stat().st_size
        if size > MAX_BYTES:
            raise VerifyError(f"file_too_large:{path}:{size}")
        return path.read_text(encoding="utf-8-sig")
    except VerifyError:
        raise
    except OSError as exc:
        raise VerifyError(f"read_failed:{path}:{exc}") from exc


def _load_detect_module():
    """加载同目录检测引擎。

    Returns:
        detect_defensive_writing 模块。

    Raises:
        VerifyError: 模块无法加载。
    """
    path = Path(__file__).resolve().parent / "detect_defensive_writing.py"
    spec = importlib.util.spec_from_file_location("detect_defensive_writing", path)
    if spec is None or spec.loader is None:
        raise VerifyError(f"detect_module_missing:{path}")
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as exc:
        raise VerifyError(f"detect_module_load_failed:{path}:{exc}") from exc
    return module


def load_rulebook(root: Path | None = None) -> dict[str, Any]:
    """加载验证所需规则。

    Args:
        root: Skill 根目录。

    Returns:
        规则手册。

    Raises:
        VerifyError: 规则无法加载。
    """
    detect = _load_detect_module()
    try:
        return detect.load_rulebook(root or skill_root())
    except Exception as exc:
        raise VerifyError(f"rulebook_load_failed:{exc}") from exc


def _normalize(text: str) -> str:
    """规范化空白。

    Args:
        text: 原始文本。

    Returns:
        压缩空白后的文本。
    """
    return re.sub(r"\s+", " ", text.replace("\r\n", "\n")).strip()


def _tokens(text: str) -> list[str]:
    """切分中英文词元。

    Args:
        text: 输入文本。

    Returns:
        小写词元列表。
    """
    return [item.lower() for item in TOKEN_RE.findall(text)]


def _contains_term(text: str, term: str) -> bool:
    """判断文本是否包含词条。

    Args:
        text: 待检查文本。
        term: 词条。

    Returns:
        命中则为 True。
    """
    if re.search(r"[\u4e00-\u9fff]", term):
        return term in text
    return re.search(rf"(?<![A-Za-z]){re.escape(term.lower())}(?![A-Za-z])", text.lower()) is not None


def extract_citations(text: str, citation_re: re.Pattern[str]) -> list[str]:
    """提取引用标记。

    Args:
        text: 输入文本。
        citation_re: 引用正则。

    Returns:
        引用字符串列表。
    """
    return [match.group(0) for match in citation_re.finditer(text)]


def extract_numbers(text: str) -> list[str]:
    """提取数值。

    Args:
        text: 输入文本。

    Returns:
        数值字符串列表。
    """
    return NUMBER_RE.findall(text)


def collect_protection_terms(rulebook: dict[str, Any]) -> list[tuple[str, str]]:
    """收集需要保留的保护词条。

    Args:
        rulebook: 规则手册。

    Returns:
        (group_id, term) 列表。
    """
    terms: list[tuple[str, str]] = []
    for group in rulebook.get("protection", {}).get("groups", []):
        group_id = str(group.get("group_id", ""))
        if group_id in {"evidence_strength", "citation"}:
            continue
        for term in list(group.get("english_terms", [])) + list(group.get("chinese_terms", [])):
            terms.append((group_id, str(term)))
    return terms


def collect_disclaimer_frames(rulebook: dict[str, Any]) -> list[str]:
    """收集可删除的 D01 提示框。

    Args:
        rulebook: 规则手册。

    Returns:
        提示框列表。
    """
    frames: list[str] = []
    for language_key in ("english", "chinese"):
        entries = rulebook.get(language_key, {}).get("entries", {}).get("D01", [])
        for item in entries:
            expression = str(item.get("expression", "")).strip()
            if expression:
                frames.append(expression)
    frames.sort(key=len, reverse=True)
    return frames


def _strip_allowed_drops(text: str, frames: list[str]) -> str:
    """去掉允许删除的提示框和叠加缓和词。

    Args:
        text: 原句或修订句。
        frames: D01 提示框。

    Returns:
        去掉允许删除成分后的文本。
    """
    result = text
    for frame in frames:
        result = re.sub(re.escape(frame), " ", result, flags=re.IGNORECASE)
    for token in sorted(ALLOWED_STACK_DROPS, key=len, reverse=True):
        if re.search(r"[\u4e00-\u9fff]", token):
            result = result.replace(token, " ")
        else:
            result = re.sub(rf"(?<![A-Za-z]){re.escape(token)}(?![A-Za-z])", " ", result, flags=re.IGNORECASE)
    return _normalize(result)


def verify_texts(
    original: str,
    revised: str,
    rulebook: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """检查修订文本是否保持原有科学含义。

    Args:
        original: 原文。
        revised: 修订文本。
        rulebook: 可选规则手册。

    Returns:
        验证报告。

    Raises:
        VerifyError: 输入非法或规则无法加载。
    """
    if original is None or revised is None:
        raise VerifyError("empty_input")
    original = original.lstrip("\ufeff")
    revised = revised.lstrip("\ufeff")
    if len(original.encode("utf-8")) > MAX_BYTES or len(revised.encode("utf-8")) > MAX_BYTES:
        raise VerifyError("input_too_large")
    rulebook = rulebook or load_rulebook()
    detect = _load_detect_module()
    citation_re = detect.CITATION_RE
    issues: list[dict[str, str]] = []
    warnings: list[str] = []

    original_citations = extract_citations(original, citation_re)
    revised_citations = extract_citations(revised, citation_re)
    for citation in original_citations:
        if citation not in revised:
            issues.append({"code": "citation_removed", "detail": citation})
    for citation in revised_citations:
        if citation not in original:
            issues.append({"code": "citation_invented", "detail": citation})

    original_numbers = extract_numbers(original)
    revised_numbers = extract_numbers(revised)
    for number in original_numbers:
        if number not in revised_numbers:
            issues.append({"code": "number_removed", "detail": number})
    for number in revised_numbers:
        if number not in original_numbers:
            issues.append({"code": "number_added", "detail": number})

    preserved = {
        "statistical": True,
        "methodological": True,
        "causal_boundary": True,
        "scope": True,
        "limitations": True,
        "research_design": True,
    }
    group_to_field = {
        "statistical": "statistical",
        "research_design": "methodological",
        "causal_boundary": "causal_boundary",
        "scope": "scope",
        "limitations": "limitations",
    }
    original_hits = detect.find_protection_hits(original, rulebook)
    revised_hit_keys = {
        (str(hit.get("group_id")), str(hit.get("term")))
        for hit in detect.find_protection_hits(revised, rulebook)
    }
    for hit in original_hits:
        key = (str(hit.get("group_id")), str(hit.get("term")))
        if key not in revised_hit_keys:
            group_id = str(hit.get("group_id"))
            field = group_to_field.get(group_id, group_id)
            if field in preserved:
                preserved[field] = False
            issues.append({"code": "qualification_removed", "detail": f"{group_id}:{hit.get('term')}"})

    original_tokens = set(_tokens(original))
    revised_tokens = set(_tokens(revised))
    original_uncertain = bool(original_tokens & UNCERTAINTY_TOKENS) or any(
        marker in original for marker in ("可能", "或许", "也许", "提示", "表明", "关联")
    )
    revised_uncertain = bool(revised_tokens & UNCERTAINTY_TOKENS) or any(
        marker in revised for marker in ("可能", "或许", "也许", "提示", "表明", "关联")
    )
    if original_uncertain and not revised_uncertain:
        issues.append({"code": "uncertainty_eliminated", "detail": "hedge_or_evidence_verb_removed"})

    original_strong = (original_tokens & STRONG_EVIDENCE) | {
        term for term in STRONG_EVIDENCE if term in original
    }
    revised_strong = (revised_tokens & STRONG_EVIDENCE) | {
        term for term in STRONG_EVIDENCE if term in revised
    }
    if revised_strong - original_strong:
        issues.append(
            {
                "code": "evidence_strength_increased",
                "detail": ",".join(sorted(revised_strong - original_strong)),
            }
        )

    original_assoc = bool(original_tokens & ASSOCIATION_MARKERS) or any(
        marker in original for marker in ("相关", "关联")
    )
    revised_causal = bool(revised_tokens & CAUSAL_UPGRADE) or any(
        marker in revised for marker in ("导致", "引起")
    )
    original_causal = bool(original_tokens & CAUSAL_UPGRADE) or any(
        marker in original for marker in ("导致", "引起")
    )
    if original_assoc and revised_causal and not original_causal:
        issues.append({"code": "association_upgraded_to_cause", "detail": "causal_upgrade"})

    frames = collect_disclaimer_frames(rulebook)
    original_core = _strip_allowed_drops(original, frames)
    revised_core = _strip_allowed_drops(revised, frames)
    missing_tokens = [
        token
        for token in _tokens(original_core)
        if token not in set(_tokens(revised_core)) and token not in ALLOWED_STACK_DROPS
    ]
    # Keep short function words from blocking a safe frame deletion.
    missing_content = [token for token in missing_tokens if len(token) > 1 or "\u4e00" <= token <= "\u9fff"]
    if missing_content:
        issues.append({"code": "content_token_removed", "detail": ",".join(missing_content[:12])})

    added_tokens = [
        token
        for token in _tokens(revised_core)
        if token not in set(_tokens(original_core)) and token not in {"the", "a", "an"}
    ]
    added_content = [token for token in added_tokens if len(token) > 2 or "\u4e00" <= token <= "\u9fff"]
    if added_content:
        warnings.append("revised_text_added_tokens:" + ",".join(added_content[:12]))

    checks = {
        "meaning_preserved": not any(item["code"] == "content_token_removed" for item in issues),
        "evidence_strength_preserved": not any(
            item["code"] in {"evidence_strength_increased", "association_upgraded_to_cause", "uncertainty_eliminated"}
            for item in issues
        ),
        "causal_meaning_preserved": preserved["causal_boundary"]
        and not any(item["code"] == "association_upgraded_to_cause" for item in issues),
        "scope_preserved": preserved["scope"],
        "statistical_qualifications_preserved": preserved["statistical"],
        "methodological_qualifications_preserved": preserved["methodological"] and preserved["research_design"],
        "limitations_preserved": preserved["limitations"],
        "citations_preserved": not any(
            item["code"] in {"citation_removed", "citation_invented"} for item in issues
        ),
        "numbers_preserved": not any(item["code"] in {"number_removed", "number_added"} for item in issues),
        "no_new_claims": not any(
            item["code"] in {"citation_invented", "number_added", "evidence_strength_increased"}
            for item in issues
        ),
    }

    if issues:
        rule_level_status = "FAIL"
    elif warnings:
        rule_level_status = "PASS_WITH_WARNINGS"
    else:
        rule_level_status = "PASS"

    def _dimension(
        name: str,
        status: str,
        evidence: list[str],
        explanation: str,
        confidence: float,
        method: str,
    ) -> dict[str, Any]:
        return {
            "dimension": name,
            "status": status,
            "evidence": evidence,
            "explanation": explanation,
            "confidence": confidence,
            "verification_method": method,
        }

    issue_codes = {item["code"] for item in issues}
    dimensions = [
        _dimension(
            "claim_preservation",
            "NOT_VERIFIED",
            [],
            "Claim equivalence requires semantic judgment; the model check was not executed.",
            0.0,
            "not_executed",
        ),
        _dimension(
            "evidence_strength_preservation",
            "FAIL" if not checks["evidence_strength_preserved"] else "PASS",
            [item["detail"] for item in issues if item["code"] in {"evidence_strength_increased", "uncertainty_eliminated"}],
            "Rule-level check of hedge and evidence-verb strength.",
            0.7,
            "rule_heuristic",
        ),
        _dimension(
            "causal_boundary_preservation",
            "FAIL" if not checks["causal_meaning_preserved"] else "PASS",
            [item["detail"] for item in issues if item["code"] in {"association_upgraded_to_cause", "qualification_removed"} and "causal" in item["detail"]],
            "Rule-level check of causal-boundary terms and association-to-cause upgrades.",
            0.7,
            "rule_heuristic",
        ),
        _dimension(
            "scope_preservation",
            "FAIL" if not checks["scope_preserved"] else "PASS",
            [item["detail"] for item in issues if item["detail"].startswith("scope:")],
            "Rule-level check of scope-protection terms.",
            0.65,
            "rule_heuristic",
        ),
        _dimension(
            "limitation_preservation",
            "FAIL" if not checks["limitations_preserved"] else "PASS",
            [item["detail"] for item in issues if item["detail"].startswith("limitations:")],
            "Rule-level check of limitation terms and syntactic variants.",
            0.7,
            "rule_heuristic",
        ),
        _dimension(
            "statistical_qualification_preservation",
            "FAIL" if not checks["statistical_qualifications_preserved"] else "PASS",
            [item["detail"] for item in issues if item["detail"].startswith("statistical:")],
            "Rule-level check of statistical qualification terms.",
            0.7,
            "rule_heuristic",
        ),
        _dimension(
            "citation_preservation",
            "FAIL" if not checks["citations_preserved"] else "PASS",
            [item["detail"] for item in issues if item["code"] in {"citation_removed", "citation_invented"}],
            "Citation markers present in the original must remain; new markers must not be invented.",
            0.85,
            "rule_heuristic",
        ),
        _dimension(
            "technical_terminology_preservation",
            "NOT_VERIFIED",
            [],
            "Technical terminology equivalence requires semantic judgment; the model check was not executed.",
            0.0,
            "not_executed",
        ),
        _dimension(
            "new_claim_detection",
            "FAIL" if not checks["no_new_claims"] else "PASS",
            [item["detail"] for item in issues if item["code"] in {"citation_invented", "number_added", "evidence_strength_increased"}],
            "Rule-level check for invented citations, added numbers, or stronger evidence verbs.",
            0.7,
            "rule_heuristic",
        ),
        _dimension(
            "unsupported_certainty_detection",
            "FAIL" if "uncertainty_eliminated" in issue_codes or "evidence_strength_increased" in issue_codes else "PASS",
            [item["detail"] for item in issues if item["code"] in {"uncertainty_eliminated", "evidence_strength_increased"}],
            "Rule-level check that hedged claims are not rewritten as unsupported certainty.",
            0.7,
            "rule_heuristic",
        ),
    ]
    unverified_required = [
        item["dimension"] for item in dimensions if item["status"] == "NOT_VERIFIED"
    ]
    if rule_level_status == "FAIL":
        status = "FAIL"
    else:
        # Rule-level success is not full semantic equivalence.
        status = "NOT_VERIFIED"

    return {
        "status": status,
        "rule_level_status": rule_level_status,
        "original_unchanged": _normalize(original) == _normalize(revised),
        "checks": checks,
        "dimensions": dimensions,
        "unverified_dimensions": unverified_required,
        "issues": issues,
        "warnings": warnings,
        "model_semantic_verification": False,
        "semantic_model_check": "NOT_EXECUTED",
        "limits": [
            "Heuristic meaning checks only; model semantic verification was not executed.",
            "A rule-level PASS does not prove full academic equivalence.",
            "Unexecuted model checks are not marked as passed.",
            "Overall status remains NOT_VERIFIED until a semantic model check is executed.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    """命令行入口。

    Args:
        argv: 可选参数。

    Returns:
        成功 0，失败非 0。
    """
    parser = argparse.ArgumentParser(description="Verify meaning preservation")
    parser.add_argument("--original", type=Path, required=True, help="Original text file")
    parser.add_argument("--revised", type=Path, required=True, help="Revised text file")
    parser.add_argument("--root", type=Path, default=None, help="Skill root")
    parser.add_argument("--json", action="store_true", help="Print JSON report")
    args = parser.parse_args(argv)
    try:
        report = verify_texts(
            read_text_file(args.original),
            read_text_file(args.revised),
            load_rulebook(args.root.resolve() if args.root else None),
        )
    except VerifyError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] != "FAIL" else 2


if __name__ == "__main__":
    raise SystemExit(main())
