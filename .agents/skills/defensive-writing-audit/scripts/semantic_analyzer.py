#!/usr/bin/env python3
"""Context-analysis interface for defensive-writing-audit.

The default analyzer is a local heuristic. No LLM HTTP client is bundled.
A host Agent may inject a callable analyzer that follows the same contract.
"""

from __future__ import annotations

import re
from typing import Any, Callable, Protocol


class SemanticAnalysisError(Exception):
    """语义分析统一异常。"""


class SemanticAnalyzer(Protocol):
    """语义分析器协议。"""

    def available(self) -> bool:
        """返回分析器当前是否可用。

        Returns:
            可用则为 True。
        """

    def analyze(self, payload: dict[str, Any]) -> dict[str, Any]:
        """分析单条候选项的上下文。

        Args:
            payload: 含 finding、前后句、段落角色等字段。

        Returns:
            语义判断结果。

        Raises:
            SemanticAnalysisError: 分析失败。
        """


def _contains_any(text: str, cues: list[str]) -> bool:
    """判断文本是否包含任一提示语。

    Args:
        text: 待检查文本。
        cues: 提示语列表。

    Returns:
        命中任一提示语则为 True。
    """
    lowered = text.lower()
    for cue in cues:
        if re.search(r"[\u4e00-\u9fff]", cue):
            if cue in text:
                return True
        elif re.search(rf"(?<![A-Za-z]){re.escape(cue.lower())}(?![A-Za-z])", lowered):
            return True
        elif cue.lower() in lowered:
            return True
    return False


def infer_paragraph_role(paragraph_text: str, cues: dict[str, Any], heading: str = "") -> str:
    """根据标题或段首推断段落功能。

    Args:
        paragraph_text: 段落文本。
        cues: context-cues.json 内容。
        heading: 最近的章节标题。

    Returns:
        段落角色；无法判断时返回 unknown。
    """
    haystack = f"{heading} {paragraph_text[:80]}".lower()
    for role, labels in cues.get("paragraph_roles", {}).items():
        for label in labels:
            if label.lower() in haystack or label in f"{heading} {paragraph_text[:80]}":
                return str(role)
    return "unknown"


def remainder_after_match(sentence: str, matched_text: str) -> str:
    """提取命中表达之后的剩余句子。

    Args:
        sentence: 原句。
        matched_text: 实际命中文本。

    Returns:
        去掉提示框后的剩余文本。
    """
    pattern = re.compile(re.escape(matched_text), re.IGNORECASE)
    rest = pattern.sub("", sentence, count=1)
    return rest.lstrip(" ,:，、")


def suggest_direct_statement(sentence: str, matched_text: str) -> str | None:
    """在不改科学含义的前提下生成直接陈述建议。

    Args:
        sentence: 原句。
        matched_text: 命中的防御性框套。

    Returns:
        建议句；无法安全生成时返回 None。
    """
    rest = remainder_after_match(sentence, matched_text).lstrip("\ufeff").strip()
    if not rest:
        return None
    if rest[0].islower():
        rest = rest[0].upper() + rest[1:]
    return rest


class UnavailableSemanticAnalyzer:
    """明确表示模型语义分析不可用。"""

    def available(self) -> bool:
        """返回不可用。

        Returns:
            始终为 False。
        """
        return False

    def analyze(self, payload: dict[str, Any]) -> dict[str, Any]:
        """拒绝执行模型分析。

        Args:
            payload: 分析载荷。

        Returns:
            不会返回。

        Raises:
            SemanticAnalysisError: 分析器不可用。
        """
        raise SemanticAnalysisError("semantic_analyzer_unavailable")


class CallableSemanticAnalyzer:
    """把宿主提供的可调用对象包装为语义分析器。"""

    def __init__(self, callback: Callable[[dict[str, Any]], dict[str, Any]] | None) -> None:
        """保存宿主回调。

        Args:
            callback: 语义分析回调；为空则视为不可用。
        """
        self._callback = callback

    def available(self) -> bool:
        """判断回调是否存在。

        Returns:
            存在回调则为 True。
        """
        return self._callback is not None

    def analyze(self, payload: dict[str, Any]) -> dict[str, Any]:
        """调用宿主分析器。

        Args:
            payload: 分析载荷。

        Returns:
            宿主返回的判断结果。

        Raises:
            SemanticAnalysisError: 回调缺失、超时语义失败或返回值非法。
        """
        if self._callback is None:
            raise SemanticAnalysisError("semantic_callback_missing")
        try:
            result = self._callback(payload)
        except SemanticAnalysisError:
            raise
        except Exception as exc:  # noqa: BLE001 — wrap host failures
            raise SemanticAnalysisError(f"semantic_callback_failed:{exc}") from exc
        if not isinstance(result, dict):
            raise SemanticAnalysisError("semantic_callback_invalid_result")
        result.setdefault("source", "callable")
        return result


class HeuristicSemanticAnalyzer:
    """基于规则和上下文线索的默认可运行分析器。"""

    def __init__(self, cues: dict[str, Any], protection: dict[str, Any]) -> None:
        """加载语境线索与保护规则。

        Args:
            cues: context-cues.json。
            protection: protection-rules.json。
        """
        self.cues = cues
        self.protection = protection

    def available(self) -> bool:
        """启发式分析器始终可用。

        Returns:
            True。
        """
        return True

    def _protection_terms(self, group_ids: set[str]) -> list[str]:
        """收集指定保护组的中英文词条。

        Args:
            group_ids: 保护组编号。

        Returns:
            词条列表。
        """
        terms: list[str] = []
        for group in self.protection.get("groups", []):
            if group.get("group_id") in group_ids:
                terms.extend(str(x) for x in group.get("english_terms", []))
                terms.extend(str(x) for x in group.get("chinese_terms", []))
        return terms

    def analyze(self, payload: dict[str, Any]) -> dict[str, Any]:
        """对单条候选做启发式上下文判断。

        Args:
            payload: 分析载荷。

        Returns:
            语义判断结果。

        Raises:
            SemanticAnalysisError: 载荷缺少 finding。
        """
        finding = payload.get("finding")
        if not isinstance(finding, dict):
            raise SemanticAnalysisError("missing_finding")
        sentence = str(payload.get("sentence") or finding.get("original_text") or "")
        paragraph_role = str(payload.get("paragraph_role") or "unknown")
        prev_sentence = str(payload.get("prev_sentence") or "")
        next_sentence = str(payload.get("next_sentence") or "")
        protection_hits = list(payload.get("protection_hits") or finding.get("protection_hits") or [])
        matched = str(finding.get("matched_text") or finding.get("matched_expression") or "")
        category = str(finding.get("category") or "")
        remainder = remainder_after_match(sentence, matched) if matched else sentence

        functions = {
            "limitation": _contains_any(sentence, self._protection_terms({"limitations"})),
            "statistical": _contains_any(sentence, self._protection_terms({"statistical"})),
            "methodological": _contains_any(
                sentence, self._protection_terms({"research_design", "causal_boundary"})
            )
            or _contains_any(sentence, list(self.cues.get("methodological_cues", []))),
            "evidence_qualification": _contains_any(
                sentence, ["may", "might", "could", "suggest", "indicate", "可能", "提示", "表明"]
            )
            and _contains_any(
                sentence,
                ["association", "associated", "causal", "关联", "因果", "cannot", "不能"],
            ),
            "scope": _contains_any(sentence, self._protection_terms({"scope"})),
        }
        if protection_hits:
            for hit in protection_hits:
                group_id = str(hit.get("group_id", ""))
                if group_id == "limitations":
                    functions["limitation"] = True
                elif group_id == "statistical":
                    functions["statistical"] = True
                elif group_id in {"research_design", "causal_boundary"}:
                    functions["methodological"] = True
                elif group_id == "scope":
                    functions["scope"] = True

        repeated = False
        matched_expression = str(finding.get("matched_expression") or "").lower()
        neighbor = f"{prev_sentence} {next_sentence}".lower()
        if matched_expression and matched_expression in neighbor:
            repeated = True
        if finding.get("rule_ids") and any(
            rid in {"C01", "C05", "C06", "repetition"} for rid in finding.get("rule_ids", [])
        ):
            repeated = True

        necessary = any(functions.values()) or bool(protection_hits)
        if category == "D03" and functions["methodological"]:
            necessary = True
        if category == "D05" and functions["limitation"]:
            necessary = True
        if category == "D06" and (functions["scope"] or paragraph_role in {"methods", "introduction"}):
            necessary = True
        if category == "D01" and _contains_any(remainder, list(self.cues.get("methodological_cues", []))):
            necessary = True
            functions["methodological"] = True

        ordinary_claim = _contains_any(remainder or sentence, list(self.cues.get("ordinary_claim_cues", [])))
        blockers = _contains_any(remainder or sentence, list(self.cues.get("direct_statement_blockers", [])))
        can_state_directly = bool(ordinary_claim and not necessary and not blockers)

        recommendation = "review"
        suggested = None
        academic_function = "Context does not confirm that the expression is unnecessary."
        explanation = "Heuristic context analysis only; model semantic judgment was not used."
        confidence = 0.6

        if necessary:
            recommendation = "retain"
            academic_function = "The sentence contains a scientific, methodological, statistical, scope, or limitation qualification."
            explanation = "Necessary academic function detected from local context or protection cues."
            confidence = 0.78
        elif category == "D01" and can_state_directly:
            recommendation = "delete_frame"
            suggested = suggest_direct_statement(sentence, matched)
            academic_function = "The disclaimer frame adds no local methodological information."
            explanation = "The remaining clause is an ordinary claim and can be stated directly."
            confidence = 0.74
        elif category in {"D07", "D09"}:
            recommendation = "review"
            academic_function = (
                "D07/D09 findings are advisory only and require author review before any rewrite."
            )
            explanation = (
                "Category membership alone does not authorize automatic revision. "
                "Any later suggestion must preserve claim strength, causality, and necessary hedges."
            )
            confidence = 0.58
        elif category == "D02" and not necessary:
            scope_status = str((finding.get("uncertainty_scope") or {}).get("status") or "")
            if scope_status in {"uncertain", "independent"}:
                recommendation = "review"
                academic_function = "Hedge scope is unclear or hedges modify different propositions."
                explanation = "C02 is not applied from modal counts alone; human review is required."
                confidence = 0.52
            else:
                recommendation = "simplify"
                academic_function = "Stacked uncertainty is present without a local protection cue."
                explanation = "Simplification may be possible, but evidence strength must stay unchanged."
                confidence = 0.66
        elif category in {"D05", "D06"} and repeated and not necessary:
            recommendation = "merge"
            academic_function = "The same defensive pattern is repeated nearby."
            explanation = "Repeated generic limitation or scope wording may be merged after author review."
            confidence = 0.64
        elif category == "D08":
            recommendation = "review"
            academic_function = "Source attribution is unclear."
            explanation = "Do not invent a citation; ask whether an existing source can be named."
            confidence = 0.7
        elif repeated and not necessary:
            recommendation = "review"
            academic_function = "Nearby repetition was detected."
            explanation = "Repetition alone is not enough for automatic revision."
            confidence = 0.62

        if payload.get("document_limited") and recommendation in {"merge"}:
            recommendation = "review"
            explanation += " Document-level merge is limited because only a partial text was provided."
            confidence = min(confidence, 0.55)

        return {
            "necessary": necessary,
            "can_state_directly": can_state_directly,
            "repeated": repeated,
            "functions": functions,
            "academic_function": academic_function,
            "recommendation": recommendation,
            "suggested_text": suggested,
            "confidence": confidence,
            "explanation": explanation,
            "source": "heuristic",
            "paragraph_role": paragraph_role,
        }


def apply_semantic_result(finding: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    """把语义判断写回 finding。

    Args:
        finding: 候选结果。
        result: 分析器输出。

    Returns:
        更新后的 finding。
    """
    finding["semantic_analysis"] = result
    finding["academic_function"] = result.get("academic_function", finding.get("academic_function"))
    finding["explanation"] = result.get("explanation", finding.get("explanation"))
    finding["recommendation"] = result.get("recommendation", finding.get("recommendation"))
    finding["confidence"] = result.get("confidence", finding.get("confidence"))
    if result.get("necessary"):
        finding["protection_status"] = "Protected"
        finding["recommendation"] = "retain"
        finding["revised_text"] = None
    else:
        if finding.get("protection_status") != "Protected":
            finding["protection_status"] = "Needs Review"
        suggested = result.get("suggested_text")
        finding["revised_text"] = suggested if suggested else None
    return finding
