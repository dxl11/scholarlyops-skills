#!/usr/bin/env python3
"""Layered defensive-writing candidate detector.

Loads lexicons and rules from references/rules/. Phrase hits are candidates,
not final academic judgments. The default context layer is a local heuristic.
This script does not bundle an LLM client and does not rewrite the input text.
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
ENGINE_NAME = "layered_candidate_detector"
CITATION_RE = re.compile(
    r"\(([A-Z][A-Za-z\-]+(?:\s+et al\.)?,\s*\d{4}[a-z]?)\)"
    r"|（[^）]{1,40}，?\s*\d{4}）"
    r"|\[\d{1,3}\]"
)
HEADING_RE = re.compile(r"^#{1,6}\s+\S+")
SENTENCE_SPLIT_RE = re.compile(
    r"(?<=[。！？!?])\s*|(?<=\.)\s+(?=[A-Z0-9\"“(\[])"
)


class DetectError(Exception):
    """检测引擎统一异常。"""


def _load_semantic_module():
    """加载同目录语义分析模块。

    Returns:
        semantic_analyzer 模块。

    Raises:
        DetectError: 模块无法加载。
    """
    path = Path(__file__).resolve().parent / "semantic_analyzer.py"
    spec = importlib.util.spec_from_file_location("semantic_analyzer", path)
    if spec is None or spec.loader is None:
        raise DetectError(f"semantic_module_missing:{path}")
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as exc:
        raise DetectError(f"semantic_module_load_failed:{path}:{exc}") from exc
    return module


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
        DetectError: 文件缺失、过大或无法读取。
    """
    try:
        if not path.is_file():
            raise DetectError(f"missing_file:{path}")
        size = path.stat().st_size
        if size > MAX_BYTES:
            raise DetectError(f"file_too_large:{path}:{size}")
        return path.read_text(encoding="utf-8-sig")
    except DetectError:
        raise
    except OSError as exc:
        raise DetectError(f"read_failed:{path}:{exc}") from exc


def read_json(path: Path) -> dict[str, Any]:
    """读取 JSON 规则文件。

    Args:
        path: JSON 路径。

    Returns:
        解析后的字典。

    Raises:
        DetectError: 读取或解析失败。
    """
    try:
        data = json.loads(read_text_file(path))
    except json.JSONDecodeError as exc:
        raise DetectError(f"json_invalid:{path}:{exc}") from exc
    if not isinstance(data, dict):
        raise DetectError(f"json_not_object:{path}")
    return data


def load_rulebook(root: Path | None = None) -> dict[str, Any]:
    """加载检测所需的全部规则文件。

    Args:
        root: Skill 根目录；默认自动检测。

    Returns:
        规则手册。

    Raises:
        DetectError: 规则文件缺失或非法。
    """
    root = root or skill_root()
    rules_dir = root / "references" / "rules"
    return {
        "taxonomy": read_json(rules_dir / "taxonomy.json"),
        "english": read_json(rules_dir / "english-lexicon.json"),
        "chinese": read_json(rules_dir / "chinese-lexicon.json"),
        "combination": read_json(rules_dir / "combination-rules.json"),
        "protection": read_json(rules_dir / "protection-rules.json"),
        "scoring": read_json(rules_dir / "scoring-rules.json"),
        "context_cues": read_json(rules_dir / "context-cues.json"),
    }


def split_paragraphs(text: str) -> list[dict[str, Any]]:
    """按空行和 Markdown 标题切分段落。

    Args:
        text: 原始文本。

    Returns:
        含 paragraph_index、text、start_char 的段落列表。
    """
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    paragraphs: list[dict[str, Any]] = []
    cursor = 0
    chunks = re.split(r"\n\s*\n+", normalized)
    search_from = 0
    for chunk in chunks:
        raw = chunk.strip("\n")
        if not raw.strip():
            search_from += len(chunk) + 2
            continue
        start = normalized.find(raw, search_from)
        if start < 0:
            start = cursor
        lines = raw.split("\n")
        buffer: list[str] = []
        buffer_start = start
        offset = start
        for line in lines:
            if HEADING_RE.match(line.strip()):
                if buffer:
                    para_text = "\n".join(buffer).strip()
                    if para_text:
                        paragraphs.append(
                            {
                                "paragraph_index": len(paragraphs) + 1,
                                "text": para_text,
                                "start_char": buffer_start,
                            }
                        )
                    buffer = []
                paragraphs.append(
                    {
                        "paragraph_index": len(paragraphs) + 1,
                        "text": line.strip(),
                        "start_char": offset,
                    }
                )
            else:
                if not buffer:
                    buffer_start = offset
                buffer.append(line)
            offset += len(line) + 1
        if buffer:
            para_text = "\n".join(buffer).strip()
            if para_text:
                paragraphs.append(
                    {
                        "paragraph_index": len(paragraphs) + 1,
                        "text": para_text,
                        "start_char": buffer_start,
                    }
                )
        search_from = start + len(raw)
        cursor = search_from
    if not paragraphs and normalized.strip():
        paragraphs.append(
            {
                "paragraph_index": 1,
                "text": normalized.strip(),
                "start_char": 0,
            }
        )
    return paragraphs


def split_sentences(paragraph: str) -> tuple[list[str], bool]:
    """切分句子；无法可靠切分时整段降级为单句。

    Args:
        paragraph: 段落文本。

    Returns:
        (句子列表, 是否降级)。
    """
    text = paragraph.strip()
    if not text:
        return [], False
    if not re.search(r"[.!?。！？]", text):
        return [text], True
    parts = [part.strip() for part in SENTENCE_SPLIT_RE.split(text) if part.strip()]
    if not parts:
        return [text], True
    return parts, False


def _compile_phrase(expression: str) -> re.Pattern[str]:
    """把词库表达编译为可匹配标点与大小写差异的模式。

    Args:
        expression: 词库表达。

    Returns:
        编译后的正则。
    """
    expr = expression.strip()
    if re.search(r"[\u4e00-\u9fff]", expr):
        chars = [re.escape(ch) for ch in expr if not ch.isspace()]
        return re.compile(r"\s*".join(chars))
    tokens = [re.escape(tok) for tok in expr.split() if tok]
    body = r"[\s,;:]+".join(tokens)
    if len(tokens) == 1:
        return re.compile(rf"(?<![A-Za-z]){body}(?![A-Za-z])", re.IGNORECASE)
    return re.compile(body, re.IGNORECASE)


def iter_lexicon_items(rulebook: dict[str, Any]) -> list[dict[str, Any]]:
    """展开中英文词库条目，并按表达长度降序排列。

    Args:
        rulebook: 规则手册。

    Returns:
        词库条目列表。
    """
    items: list[dict[str, Any]] = []
    for language, key in (("en", "english"), ("zh", "chinese")):
        entries = rulebook[key].get("entries", {})
        for category_id, expressions in entries.items():
            for item in expressions:
                items.append(
                    {
                        "language": language,
                        "category_id": category_id,
                        "expression": item["expression"],
                        "context_judgment": item.get("context_judgment", ""),
                        "pattern": _compile_phrase(item["expression"]),
                    }
                )
    items.sort(key=lambda row: len(row["expression"]), reverse=True)
    return items


def find_protection_hits(sentence: str, rulebook: dict[str, Any]) -> list[dict[str, str]]:
    """检测句子中的保护词条。

    Args:
        sentence: 原句。
        rulebook: 规则手册。

    Returns:
        保护命中列表。
    """
    hits: list[dict[str, str]] = []
    for group in rulebook["protection"].get("groups", []):
        group_id = str(group.get("group_id", ""))
        if group_id in {"evidence_strength", "citation"}:
            continue
        for term in list(group.get("english_terms", [])) + list(group.get("chinese_terms", [])):
            pattern = _compile_phrase(str(term))
            if pattern.search(sentence):
                hits.append({"group_id": group_id, "term": str(term), "match_type": "term"})
        for raw_pattern in list(group.get("english_patterns", [])) + list(group.get("chinese_patterns", [])):
            try:
                if re.search(str(raw_pattern), sentence, re.IGNORECASE):
                    hits.append(
                        {
                            "group_id": group_id,
                            "term": str(raw_pattern),
                            "match_type": "pattern",
                        }
                    )
            except re.error:
                continue
    if CITATION_RE.search(sentence):
        hits.append({"group_id": "citation", "term": "citation_marker", "match_type": "citation"})
    return hits


def _severity_for_score(score: float, scoring: dict[str, Any]) -> str:
    """把分数映射为风险等级。

    Args:
        score: 0-100 分。
        scoring: 评分规则。

    Returns:
        风险等级名称。
    """
    for band in scoring.get("severity_bands", []):
        if band["min"] <= score <= band["max"]:
            return str(band["level"])
    return "Very Low"


def _clip_dimension(value: int, maximum: int) -> int:
    """限制评分维度不超过上限。

    Args:
        value: 原始分。
        maximum: 维度上限。

    Returns:
        截断后的分值。
    """
    return max(0, min(int(value), int(maximum)))


def score_finding(
    category_id: str,
    combination_ids: list[str],
    protected: bool,
    scoring: dict[str, Any],
) -> tuple[int, str, dict[str, int]]:
    """按规则库计算候选风险分。

    Args:
        category_id: 分类编号。
        combination_ids: 命中的组合规则。
        protected: 是否受保护。
        scoring: 评分规则。

    Returns:
        (总分, 等级, 维度分)。
    """
    seeds = dict(scoring.get("category_seeds", {}).get(category_id, {}))
    dims_max = {item["id"]: item["max"] for item in scoring.get("dimensions", [])}
    dimensions = {
        key: _clip_dimension(int(seeds.get(key, 0)), int(dims_max.get(key, 0)))
        for key in (
            "redundancy",
            "uncertainty",
            "self_undermining",
            "repetition",
            "evasion",
            "information_redundancy",
        )
    }
    bonus = 0
    combo_bonus = scoring.get("combination_bonus", {})
    for rule_id in combination_ids:
        bonus += int(combo_bonus.get(rule_id, 0))
    if bonus:
        dimensions["repetition"] = _clip_dimension(
            dimensions["repetition"] + min(bonus, 8),
            int(dims_max.get("repetition", 15)),
        )
        dimensions["information_redundancy"] = _clip_dimension(
            dimensions["information_redundancy"] + min(max(bonus - 8, 0), 4),
            int(dims_max.get("information_redundancy", 10)),
        )
    score = sum(dimensions.values())
    if protected:
        score = min(score, int(scoring.get("protected_score_cap", 19)))
    score = max(0, min(100, score))
    # Deterministic hits must not be labeled Critical from keywords alone.
    if score >= 80:
        score = 79
    return score, _severity_for_score(score, scoring), dimensions


def _category_name(rulebook: dict[str, Any], category_id: str) -> str:
    """返回分类英文名。

    Args:
        rulebook: 规则手册。
        category_id: 分类编号。

    Returns:
        分类名。
    """
    for item in rulebook["taxonomy"].get("categories", []):
        if item.get("category_id") == category_id:
            return str(item.get("category_name", category_id))
    return category_id


def collect_sentence_hits(
    sentence: str,
    lexicon_items: list[dict[str, Any]],
    banned_en: set[str],
    banned_zh: set[str],
) -> list[dict[str, Any]]:
    """在单句中收集词库候选命中。

    Args:
        sentence: 原句。
        lexicon_items: 已排序词库。
        banned_en: 英文不可单独禁用词。
        banned_zh: 中文不可单独禁用词。

    Returns:
        命中列表。
    """
    hits: list[dict[str, Any]] = []
    occupied: list[tuple[int, int]] = []
    # Isolated caution tokens from the rule file are never standalone findings.
    # "admittedly" remains a D07 candidate phrase and is not auto-deleted.
    skip_en = set(banned_en) - {"admittedly"}
    skip_zh = set(banned_zh)
    for item in lexicon_items:
        expression = item["expression"]
        token = expression.strip().lower()
        if token in skip_en or expression.strip() in skip_zh:
            continue
        patterns = [item["pattern"]]
        core = _core_phrase(expression)
        if core and core != expression:
            patterns.append(_compile_phrase(core))
        found_matches: list[re.Match[str]] = []
        for pattern in patterns:
            found_matches = list(pattern.finditer(sentence))
            if found_matches:
                break
        for matched in found_matches:
            span = (matched.start(), matched.end())
            if any(not (span[1] <= start or span[0] >= end) for start, end in occupied):
                continue
            occupied.append(span)
            hits.append(
                {
                    "category_id": item["category_id"],
                    "expression": expression,
                    "matched_text": matched.group(0),
                    "language": item["language"],
                    "context_judgment": item["context_judgment"],
                    "start": matched.start(),
                    "end": matched.end(),
                }
            )
    return hits


def _core_phrase(expression: str) -> str | None:
    """为 This/We/It 开头的多词表达生成可匹配插入语的核心片段。

    Args:
        expression: 原始词库表达。

    Returns:
        核心片段；若不适用则返回 None。
    """
    tokens = expression.split()
    if len(tokens) < 4:
        return None
    if tokens[0].lower() not in {"this", "we", "it", "the"}:
        return None
    return " ".join(tokens[1:])


def count_stack_tokens(sentence: str, tokens: list[str], language: str) -> int:
    """统计不确定性叠加标记。

    Args:
        sentence: 原句。
        tokens: 标记列表。
        language: en 或 zh。

    Returns:
        出现次数。单次 may/可能 不构成叠加。
    """
    count = 0
    for token in tokens:
        if language == "en":
            count += len(re.findall(rf"(?<![A-Za-z]){re.escape(token)}(?![A-Za-z])", sentence, re.I))
        else:
            count += sentence.count(token)
    return count


CLAUSE_SPLIT_RE = re.compile(
    r"\s+(?:and|or|but|while|whereas)\s+"
    r"|\s*,\s*(?:and|or|but|while|although)\s+"
    r"|;\s*|；|，而|并且|同时",
    re.IGNORECASE,
)
STACKED_HEDGE_RE = re.compile(
    r"(?<![A-Za-z])(?:may|might|could)\s+(?:potentially|possibly|perhaps)(?![A-Za-z])"
    r"|(?<![A-Za-z])(?:potentially|possibly)\s+(?:possible|potentially)(?![A-Za-z])"
    r"|可能或许|或许可能|可能也许|也许可能|可能有可能|可能在一定程度上",
    re.IGNORECASE,
)
SCOPE_MODALS_EN = ("may", "might", "could", "potentially", "possibly", "perhaps")
SCOPE_MODALS_ZH = ("可能", "或许", "也许")


def _modal_count(text: str) -> int:
    """统计一段文本中的缓和标记数量。

    Args:
        text: 子句或整句。

    Returns:
        缓和标记次数。
    """
    count = 0
    for token in SCOPE_MODALS_EN:
        count += len(re.findall(rf"(?<![A-Za-z]){re.escape(token)}(?![A-Za-z])", text, re.I))
    for token in SCOPE_MODALS_ZH:
        count += text.count(token)
    return count


def classify_uncertainty_scope(sentence: str) -> dict[str, Any]:
    """判断句中缓和标记是否叠加在同一命题上。

    Args:
        sentence: 原句。

    Returns:
        含 status、clauses 与 stacked_clauses 的范围判断。
        status 取值：stacked / independent / uncertain / none。
    """
    text = sentence.strip()
    clauses = [part.strip(" ,，") for part in CLAUSE_SPLIT_RE.split(text) if part.strip(" ,，")]
    if not clauses:
        clauses = [text] if text else []
    stacked_clauses: list[str] = []
    independent_clauses = 0
    for clause in clauses:
        stacked = bool(STACKED_HEDGE_RE.search(clause))
        modal_count = _modal_count(clause)
        if stacked or modal_count >= 2:
            stacked_clauses.append(clause)
        elif modal_count == 1:
            independent_clauses += 1
    total_modals = _modal_count(text)
    if stacked_clauses:
        status = "stacked"
    elif total_modals >= 2 and independent_clauses >= 2 and len(clauses) >= 2:
        status = "independent"
    elif total_modals >= 2:
        status = "uncertain"
    else:
        status = "none"
    return {
        "status": status,
        "clauses": clauses,
        "stacked_clauses": stacked_clauses,
        "modal_count": total_modals,
    }


def apply_combination_rules(
    paragraphs: list[dict[str, Any]],
    findings: list[dict[str, Any]],
    rulebook: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """应用 C01-C10 组合规则并记录重复模式。

    Args:
        paragraphs: 段落列表。
        findings: 候选发现。
        rulebook: 规则手册。

    Returns:
        (更新后的 findings, repeated_patterns)。
    """
    combo = rulebook["combination"]
    min_stack = int(combo.get("uncertainty_stack_min_count", 2))
    repeated_patterns: list[dict[str, Any]] = []

    by_paragraph: dict[int, list[dict[str, Any]]] = {}
    by_sentence: dict[tuple[int, int], list[dict[str, Any]]] = {}
    expression_locations: dict[str, list[str]] = {}
    for finding in findings:
        by_paragraph.setdefault(finding["paragraph_index"], []).append(finding)
        by_sentence.setdefault(
            (finding["paragraph_index"], finding["sentence_index"]), []
        ).append(finding)
        expression_locations.setdefault(finding["matched_expression"].lower(), []).append(
            finding["id"]
        )

    for paragraph in paragraphs:
        para_findings = by_paragraph.get(paragraph["paragraph_index"], [])
        d01_count = sum(1 for item in para_findings if item["category"] == "D01")
        if d01_count >= 2:
            repeated_patterns.append(
                {
                    "rule_id": "C01",
                    "paragraph_index": paragraph["paragraph_index"],
                    "count": d01_count,
                }
            )
            for item in para_findings:
                if item["category"] == "D01":
                    item["rule_ids"].append("C01")

        d06_count = sum(1 for item in para_findings if item["category"] == "D06")
        if d06_count >= 2:
            repeated_patterns.append(
                {
                    "rule_id": "C06",
                    "paragraph_index": paragraph["paragraph_index"],
                    "count": d06_count,
                }
            )
            for item in para_findings:
                if item["category"] == "D06":
                    item["rule_ids"].append("C06")

        sentences = paragraph.get("sentences", [])
        concession_run = 0
        for sentence in sentences:
            sent_findings = by_sentence.get(
                (paragraph["paragraph_index"], sentence["sentence_index"]), []
            )
            cats = {item["category"] for item in sent_findings}
            if "D07" in cats:
                concession_run += 1
            else:
                concession_run = 0
            if concession_run >= 2:
                for item in sent_findings:
                    if item["category"] == "D07" and "C09" not in item["rule_ids"]:
                        item["rule_ids"].append("C09")

            scope = classify_uncertainty_scope(sentence["text"])
            sentence["uncertainty_scope"] = scope
            if scope["status"] == "stacked":
                for item in sent_findings:
                    if item["category"] == "D02" and "C02" not in item["rule_ids"]:
                        item["rule_ids"].append("C02")
                    item["uncertainty_scope"] = scope
                if not any(item["category"] == "D02" for item in sent_findings):
                    findings.append(
                        {
                            "_pending_stack": True,
                            "paragraph_index": paragraph["paragraph_index"],
                            "sentence_index": sentence["sentence_index"],
                            "original_text": sentence["text"],
                            "matched_expression": "stacked_uncertainty",
                            "category": "D02",
                            "start_char": sentence["start_char"],
                            "uncertainty_scope": scope,
                        }
                    )
            elif scope["status"] == "uncertain" and not any(
                item["category"] == "D02" for item in sent_findings
            ):
                findings.append(
                    {
                        "_pending_uncertain_scope": True,
                        "paragraph_index": paragraph["paragraph_index"],
                        "sentence_index": sentence["sentence_index"],
                        "original_text": sentence["text"],
                        "matched_expression": "uncertainty_scope_unclear",
                        "category": "D02",
                        "start_char": sentence["start_char"],
                        "uncertainty_scope": scope,
                    }
                )

            if "D01" in cats and "D04" in cats:
                for item in sent_findings:
                    if "C03" not in item["rule_ids"]:
                        item["rule_ids"].append("C03")
            if "D09" in cats and (
                "D04" in cats
                or sum(1 for item in sent_findings if item["category"] == "D09") >= 2
            ):
                for item in sent_findings:
                    if item["category"] in {"D09", "D04"} and "C07" not in item["rule_ids"]:
                        item["rule_ids"].append("C07")
            for item in sent_findings:
                if item["category"] == "D03" and sentence["text"].lower().startswith(
                    item["matched_expression"].lower()[:12]
                ):
                    if "C04" not in item["rule_ids"]:
                        item["rule_ids"].append("C04")
                if item["category"] == "D08":
                    opener = item["matched_expression"].lower()
                    if sentence["text"].lower().startswith(opener[:16]) or sentence["text"].startswith(
                        item["matched_expression"]
                    ):
                        if "C08" not in item["rule_ids"]:
                            item["rule_ids"].append("C08")

        if len(para_findings) >= 3:
            repeated_patterns.append(
                {
                    "rule_id": "C10",
                    "paragraph_index": paragraph["paragraph_index"],
                    "count": len(para_findings),
                    "paragraph_length": len(paragraph["text"]),
                    "note": "Density is a supporting signal only.",
                }
            )
            for item in para_findings:
                if "C10" not in item["rule_ids"]:
                    item["rule_ids"].append("C10")

    d05_ids = [item["id"] for item in findings if item.get("category") == "D05" and item.get("id")]
    if len(d05_ids) >= 2:
        repeated_patterns.append({"rule_id": "C05", "finding_ids": d05_ids, "count": len(d05_ids)})
        for item in findings:
            if item.get("category") == "D05" and "C05" not in item.get("rule_ids", []):
                item.setdefault("rule_ids", []).append("C05")

    for expression, ids in expression_locations.items():
        if len(ids) >= 2:
            repeated_patterns.append(
                {
                    "rule_id": "repetition",
                    "expression": expression,
                    "finding_ids": ids,
                    "count": len(ids),
                }
            )
            for item in findings:
                if item.get("id") in ids and "repetition" not in item.get("rule_ids", []):
                    item.setdefault("rule_ids", []).append("repetition")

    return findings, repeated_patterns


def _sentence_lookup(paragraphs: list[dict[str, Any]]) -> dict[tuple[int, int], dict[str, Any]]:
    """建立段落/句子索引。

    Args:
        paragraphs: 已切分段落。

    Returns:
        (paragraph_index, sentence_index) 到句子记录的映射。
    """
    lookup: dict[tuple[int, int], dict[str, Any]] = {}
    for paragraph in paragraphs:
        for sentence in paragraph.get("sentences", []):
            lookup[(paragraph["paragraph_index"], sentence["sentence_index"])] = sentence
    return lookup


def _neighbor_sentences(
    lookup: dict[tuple[int, int], dict[str, Any]],
    paragraph_index: int,
    sentence_index: int,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """读取当前句的前后句，必要时跨段。

    Args:
        lookup: 句子索引。
        paragraph_index: 当前段号。
        sentence_index: 当前句号。

    Returns:
        (前句记录, 后句记录)；缺失时为空字典。
    """
    prev_sentence = lookup.get((paragraph_index, sentence_index - 1), {})
    if not prev_sentence:
        prev_keys = [key for key in lookup if key[0] == paragraph_index - 1]
        if prev_keys:
            prev_sentence = lookup[(paragraph_index - 1, max(key[1] for key in prev_keys))]
    next_sentence = lookup.get((paragraph_index, sentence_index + 1), {})
    if not next_sentence:
        next_sentence = lookup.get((paragraph_index + 1, 1), {})
    return prev_sentence, next_sentence


def apply_context_layer(
    findings: list[dict[str, Any]],
    paragraphs: list[dict[str, Any]],
    rulebook: dict[str, Any],
    analyzer: Any | None = None,
    semantic_mode: str = "heuristic",
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """执行第三层上下文判断。

    Args:
        findings: 候选发现。
        paragraphs: 段落与句子。
        rulebook: 规则手册。
        analyzer: 可选宿主语义分析器。
        semantic_mode: heuristic 或 off。

    Returns:
        (更新后的 findings, 语义层状态)。
    """
    if semantic_mode not in {"heuristic", "off"}:
        raise DetectError(f"unsupported_semantic_mode:{semantic_mode}")
    semantic = _load_semantic_module()
    status = {
        "mode": semantic_mode,
        "heuristic_executed": False,
        "model_executed": False,
        "degraded": False,
        "reason": "",
    }
    if semantic_mode == "off":
        status["reason"] = "semantic_layer_disabled"
        return findings, status

    heuristic = semantic.HeuristicSemanticAnalyzer(
        rulebook.get("context_cues", {}),
        rulebook.get("protection", {}),
    )
    active = analyzer if analyzer is not None else heuristic
    lookup = _sentence_lookup(paragraphs)
    heading = ""
    roles: dict[int, str] = {}
    for paragraph in paragraphs:
        if HEADING_RE.match(paragraph["text"]):
            heading = paragraph["text"]
        roles[paragraph["paragraph_index"]] = semantic.infer_paragraph_role(
            paragraph["text"], rulebook.get("context_cues", {}), heading
        )

    document_limited = sum(len(p.get("sentences", [])) for p in paragraphs) <= 2
    for finding in findings:
        paragraph_index = int(finding["paragraph_index"])
        sentence_index = int(finding["sentence_index"])
        current = lookup.get(
            (paragraph_index, sentence_index),
            {"text": finding.get("original_text", "")},
        )
        prev_sentence, next_sentence = _neighbor_sentences(
            lookup, paragraph_index, sentence_index
        )
        payload = {
            "finding": finding,
            "sentence": current.get("text", finding.get("original_text", "")),
            "prev_sentence": prev_sentence.get("text", ""),
            "next_sentence": next_sentence.get("text", ""),
            "paragraph_text": next(
                (p["text"] for p in paragraphs if p["paragraph_index"] == finding["paragraph_index"]),
                "",
            ),
            "paragraph_role": roles.get(finding["paragraph_index"], "unknown"),
            "protection_hits": finding.get("protection_hits", []),
            "document_limited": document_limited,
        }
        result: dict[str, Any] | None = None
        try:
            if active is not heuristic and getattr(active, "available", lambda: False)():
                result = active.analyze(payload)
                status["model_executed"] = True
            else:
                result = heuristic.analyze(payload)
                status["heuristic_executed"] = True
                if active is not heuristic:
                    status["degraded"] = True
                    status["reason"] = "model_unavailable_fell_back_to_heuristic"
        except Exception:
            try:
                result = heuristic.analyze(payload)
                status["heuristic_executed"] = True
                status["degraded"] = True
                status["reason"] = "semantic_analyzer_failed_fell_back_to_heuristic"
            except Exception:
                status["degraded"] = True
                status["reason"] = "semantic_layer_failed_kept_deterministic_result"
                finding["semantic_analysis"] = {
                    "necessary": finding.get("protection_status") == "Protected",
                    "recommendation": finding.get("recommendation", "review"),
                    "source": "unavailable",
                    "explanation": "Semantic analysis failed; deterministic candidate retained.",
                }
                continue
        if not isinstance(result, dict):
            try:
                result = heuristic.analyze(payload)
            except Exception:
                status["degraded"] = True
                status["reason"] = "semantic_layer_failed_kept_deterministic_result"
                finding["semantic_analysis"] = {
                    "necessary": finding.get("protection_status") == "Protected",
                    "recommendation": finding.get("recommendation", "review"),
                    "source": "unavailable",
                    "explanation": "Semantic analysis failed; deterministic candidate retained.",
                }
                continue
            status["heuristic_executed"] = True
            status["degraded"] = True
            status["reason"] = "semantic_result_invalid_fell_back_to_heuristic"
        try:
            semantic.apply_semantic_result(finding, result)
        except Exception:
            status["degraded"] = True
            status["reason"] = "semantic_layer_failed_kept_deterministic_result"
            finding["semantic_analysis"] = {
                "necessary": finding.get("protection_status") == "Protected",
                "recommendation": finding.get("recommendation", "review"),
                "source": "unavailable",
                "explanation": "Semantic result could not be applied; deterministic candidate retained.",
            }
    if not findings:
        status["heuristic_executed"] = True
    if not status["reason"]:
        status["reason"] = (
            "callable_semantic_executed" if status["model_executed"] else "heuristic_only"
        )
    return findings, status


def detect_text(
    text: str,
    rulebook: dict[str, Any] | None = None,
    analyzer: Any | None = None,
    semantic_mode: str = "heuristic",
) -> dict[str, Any]:
    """对学术文本做分层候选检测。

    Args:
        text: 输入文本。
        rulebook: 可选预加载规则；默认从磁盘读取。
        analyzer: 可选宿主语义分析器。
        semantic_mode: heuristic 或 off。

    Returns:
        符合报告 Schema 的结构化结果。

    Raises:
        DetectError: 输入非法或规则无法加载。
    """
    if text is None:
        raise DetectError("empty_input")
    text = text.lstrip("\ufeff")
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise DetectError("input_too_large")
    rulebook = rulebook or load_rulebook()
    lexicon_items = iter_lexicon_items(rulebook)
    banned_en = {str(x).strip().lower() for x in rulebook["taxonomy"].get("not_banned_single_tokens", [])}
    banned_zh = {str(x).strip() for x in rulebook["taxonomy"].get("not_banned_single_tokens_zh", [])}

    paragraphs = split_paragraphs(text)
    degraded = False
    sentence_total = 0
    raw_findings: list[dict[str, Any]] = []
    finding_no = 1

    for paragraph in paragraphs:
        sentences, para_degraded = split_sentences(paragraph["text"])
        degraded = degraded or para_degraded
        sentence_records = []
        local_cursor = paragraph["start_char"]
        for sent_idx, sentence in enumerate(sentences, start=1):
            sentence_total += 1
            start_char = text.replace("\r\n", "\n").find(sentence, local_cursor)
            if start_char < 0:
                start_char = local_cursor
            local_cursor = start_char + len(sentence)
            sentence_records.append(
                {
                    "sentence_index": sent_idx,
                    "text": sentence,
                    "start_char": start_char,
                }
            )
            hits = collect_sentence_hits(sentence, lexicon_items, banned_en, banned_zh)
            protection_hits = find_protection_hits(sentence, rulebook)
            for hit in hits:
                protected = bool(protection_hits)
                finding_id = f"DWA-{finding_no:03d}"
                finding_no += 1
                raw_findings.append(
                    {
                        "id": finding_id,
                        "category": hit["category_id"],
                        "category_name": _category_name(rulebook, hit["category_id"]),
                        "original_text": sentence,
                        "matched_expression": hit["expression"],
                        "matched_text": hit["matched_text"],
                        "context": f"paragraph {paragraph['paragraph_index']}, sentence {sent_idx}",
                        "paragraph_index": paragraph["paragraph_index"],
                        "sentence_index": sent_idx,
                        "start_char": start_char + hit["start"],
                        "end_char": start_char + hit["end"],
                        "language": hit["language"],
                        "rule_ids": [hit["category_id"]],
                        "protection_hits": protection_hits,
                        "protection_status": "Protected" if protected else "Needs Review",
                        "academic_function": (
                            "Possible scientific qualification detected by protection rules."
                            if protected
                            else "Deterministic candidate only; academic function not confirmed."
                        ),
                        "explanation": hit["context_judgment"],
                        "recommendation": "retain" if protected else "review",
                        "revised_text": None,
                        "confidence": 0.62 if protected else 0.55,
                    }
                )
        paragraph["sentences"] = sentence_records

    raw_findings, repeated_patterns = apply_combination_rules(
        paragraphs, raw_findings, rulebook
    )

    findings: list[dict[str, Any]] = []
    for item in raw_findings:
        if item.get("_pending_stack") or item.get("_pending_uncertain_scope"):
            sentence = item["original_text"]
            protection_hits = find_protection_hits(sentence, rulebook)
            protected = bool(protection_hits)
            uncertain = bool(item.get("_pending_uncertain_scope"))
            finding_id = f"DWA-{finding_no:03d}"
            finding_no += 1
            item = {
                "id": finding_id,
                "category": "D02",
                "category_name": _category_name(rulebook, "D02"),
                "original_text": sentence,
                "matched_expression": (
                    "uncertainty_scope_unclear" if uncertain else "stacked_uncertainty"
                ),
                "matched_text": (
                    "uncertainty_scope_unclear" if uncertain else "stacked_uncertainty"
                ),
                "context": (
                    f"paragraph {item['paragraph_index']}, sentence {item['sentence_index']}"
                ),
                "paragraph_index": item["paragraph_index"],
                "sentence_index": item["sentence_index"],
                "start_char": item["start_char"],
                "end_char": item["start_char"] + len(sentence),
                "language": "mixed",
                "rule_ids": ["D02"] if uncertain else ["D02", "C02"],
                "protection_hits": protection_hits,
                "protection_status": "Protected" if protected else "Needs Review",
                "academic_function": (
                    "Hedge scope could not be determined; human review is required."
                    if uncertain
                    else "Deterministic stacked-uncertainty candidate on the same proposition."
                ),
                "explanation": (
                    "Multiple hedges were found, but their scope could not be assigned reliably."
                    if uncertain
                    else "Multiple uncertainty markers modify the same proposition."
                ),
                "recommendation": "retain" if protected else "review",
                "revised_text": None,
                "confidence": 0.5 if uncertain else 0.58,
                "uncertainty_scope": item.get("uncertainty_scope"),
            }
        findings.append(item)

    findings, semantic_status = apply_context_layer(
        findings,
        paragraphs,
        rulebook,
        analyzer=analyzer,
        semantic_mode=semantic_mode,
    )

    for item in findings:
        score, severity, dimensions = score_finding(
            item["category"],
            [rid for rid in item.get("rule_ids", []) if rid.startswith("C")],
            item.get("protection_status") == "Protected",
            rulebook["scoring"],
        )
        item["score"] = score
        item["severity"] = severity
        item["score_dimensions"] = dimensions
        item["rule_ids"] = sorted(set(item.get("rule_ids", [])))

    protected_findings = [item for item in findings if item["protection_status"] == "Protected"]
    high_risk = sum(1 for item in findings if item["severity"] in {"High", "Critical"})
    moderate_risk = sum(1 for item in findings if item["severity"] == "Moderate")
    low_risk = sum(1 for item in findings if item["severity"] in {"Low", "Very Low"})
    category_summary: dict[str, Any] = {}
    for category_id in [f"D0{i}" for i in range(1, 10)]:
        cat_items = [item for item in findings if item["category"] == category_id]
        category_summary[category_id] = {
            "findings": len(cat_items),
            "protected": sum(1 for item in cat_items if item["protection_status"] == "Protected"),
        }

    overall_score = 0
    if findings:
        overall_score = int(round(sum(item["score"] for item in findings) / len(findings)))
    overall_level = _severity_for_score(overall_score, rulebook["scoring"])

    limits = [
        "Keyword hits are candidates, not final revision decisions.",
        "Scores are writing-review aids, not paper-quality, integrity, or AI-generation scores.",
        "The original text was not modified.",
        "Suggested revisions are advisory only and were not applied.",
    ]
    if semantic_status.get("model_executed"):
        limits.append("Host semantic analyzer was executed for context judgment.")
    elif semantic_status.get("heuristic_executed"):
        limits.append(
            "Heuristic context analysis was executed; model semantic judgment was not executed."
        )
    else:
        limits.append("Semantic context analysis was not executed.")
    if semantic_status.get("degraded"):
        limits.append(f"Semantic layer degraded: {semantic_status.get('reason')}")
    if degraded:
        limits.append("Sentence segmentation degraded: at least one paragraph lacked reliable boundaries.")
    if sentence_total <= 1:
        limits.append("Document-level repetition checks are limited for very short inputs.")

    return {
        "engine": ENGINE_NAME,
        "maturity": "Draft",
        "document_summary": {
            "total_sentences": sentence_total,
            "total_paragraphs": len(paragraphs),
            "total_findings": len(findings),
            "high_risk": high_risk,
            "moderate_risk": moderate_risk,
            "low_risk": low_risk,
            "protected_findings": len(protected_findings),
        },
        "category_summary": category_summary,
        "overall_risk": {
            "score": overall_score,
            "level": overall_level,
            "disclaimer": rulebook["scoring"].get("disclaimer", ""),
        },
        "findings": findings,
        "repeated_patterns": repeated_patterns,
        "protected_expressions": [
            {
                "id": item["id"],
                "matched_expression": item["matched_expression"],
                "original_text": item["original_text"],
                "protection_hits": item["protection_hits"],
            }
            for item in protected_findings
        ],
        "revision_summary": {
            "applied": False,
            "reason": "The engine reports candidates and advisory suggestions only; it does not rewrite text.",
        },
        "semantic_status": semantic_status,
        "pipeline": [
            "deterministic_detection",
            "protection_filter",
            "context_analysis",
            "risk_scoring",
            "revision_suggestion",
        ],
        "verification": {
            "meaning_preserved": None,
            "evidence_strength_preserved": None,
            "limitations_preserved": None,
            "citations_preserved": None,
            "status": "not_run",
        },
        "limits": limits,
        "segmentation_degraded": degraded,
    }


def main(argv: list[str] | None = None) -> int:
    """命令行入口。

    Args:
        argv: 可选参数。

    Returns:
        成功 0，失败非 0。
    """
    parser = argparse.ArgumentParser(description="Detect defensive-writing candidates")
    parser.add_argument("--input", type=Path, default=None, help="Input text file")
    parser.add_argument("--text", type=str, default=None, help="Raw input text")
    parser.add_argument("--root", type=Path, default=None, help="Skill root")
    parser.add_argument("--json", action="store_true", help="Print JSON report")
    parser.add_argument(
        "--semantic-mode",
        choices=("heuristic", "off"),
        default="heuristic",
        help="Context layer mode. No bundled LLM client is available.",
    )
    args = parser.parse_args(argv)

    try:
        if args.text is not None:
            text = args.text
        elif args.input is not None:
            text = read_text_file(args.input)
        else:
            text = sys.stdin.read()
        report = detect_text(
            text,
            load_rulebook(args.root.resolve() if args.root else None),
            semantic_mode=args.semantic_mode,
        )
    except DetectError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
