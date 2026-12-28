#!/usr/bin/env python3
"""Validate defensive-writing-audit rule files.

Uses the Python standard library only. Checks structure, required fields,
bilingual coverage, banned-token policy, and cross-file consistency.
This validator does not score manuscripts.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

MAX_BYTES = 2_000_000
CATEGORY_IDS = [f"D0{i}" for i in range(1, 10)]
COMBINATION_IDS = [f"C{i:02d}" for i in range(1, 11)]
PROTECTION_GROUPS = [
    "research_design",
    "statistical",
    "evidence_strength",
    "limitations",
    "scope",
    "citation",
]
CATEGORY_REQUIRED_FIELDS = [
    "category_id",
    "category_name",
    "definition",
    "english_expressions",
    "chinese_expressions",
    "positive_examples",
    "negative_examples",
    "contextual_conditions",
    "protection_conditions",
    "recommended_actions",
    "severity_guidance",
]
COMBINATION_REQUIRED_FIELDS = [
    "rule_id",
    "name",
    "description",
    "related_categories",
    "contextual_conditions",
    "protection_conditions",
    "positive_examples",
    "negative_examples",
    "recommended_actions",
    "severity_guidance",
]


class RuleValidationError(Exception):
    """规则库校验的统一异常。"""


def skill_root() -> Path:
    """返回本 Skill 根目录。

    Returns:
        Skill 根路径。
    """
    return Path(__file__).resolve().parents[1]


def read_json(path: Path) -> dict[str, Any]:
    """读取并解析 JSON 规则文件。

    Args:
        path: JSON 路径。

    Returns:
        解析后的字典。

    Raises:
        RuleValidationError: 文件缺失、过大、无法读取或 JSON 非法。
    """
    try:
        if not path.is_file():
            raise RuleValidationError(f"missing_file:{path}")
        size = path.stat().st_size
        if size > MAX_BYTES:
            raise RuleValidationError(f"file_too_large:{path}:{size}")
        text = path.read_text(encoding="utf-8")
        data = json.loads(text)
    except RuleValidationError:
        raise
    except OSError as exc:
        raise RuleValidationError(f"read_failed:{path}:{exc}") from exc
    except json.JSONDecodeError as exc:
        raise RuleValidationError(f"json_invalid:{path}:{exc}") from exc
    if not isinstance(data, dict):
        raise RuleValidationError(f"json_not_object:{path}")
    return data


def _nonempty_list(value: Any) -> bool:
    """判断值是否为非空列表。

    Args:
        value: 待检查对象。

    Returns:
        非空列表时返回 True。
    """
    return isinstance(value, list) and len(value) > 0


def _lexicon_expressions(lexicon: dict[str, Any], category_id: str) -> list[str]:
    """提取某分类下的词库表达。

    Args:
        lexicon: 词库对象。
        category_id: 分类编号。

    Returns:
        表达字符串列表。

    Raises:
        RuleValidationError: 条目结构非法。
    """
    entries = lexicon.get("entries", {})
    items = entries.get(category_id)
    if not isinstance(items, list) or not items:
        raise RuleValidationError(f"lexicon_missing_category:{category_id}")
    expressions: list[str] = []
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            raise RuleValidationError(f"lexicon_item_not_object:{category_id}:{index}")
        expression = str(item.get("expression", "")).strip()
        judgment = str(item.get("context_judgment", "")).strip()
        if not expression:
            raise RuleValidationError(f"lexicon_empty_expression:{category_id}:{index}")
        if not judgment:
            raise RuleValidationError(f"lexicon_missing_context:{category_id}:{expression}")
        if item.get("candidate_only") is not True:
            raise RuleValidationError(f"lexicon_not_candidate_only:{category_id}:{expression}")
        if item.get("auto_delete") is True:
            raise RuleValidationError(f"lexicon_auto_delete_forbidden:{category_id}:{expression}")
        expressions.append(expression)
    return expressions


def validate_taxonomy(taxonomy: dict[str, Any], errors: list[str]) -> dict[str, Any]:
    """校验分类规则。

    Args:
        taxonomy: taxonomy.json 内容。
        errors: 错误收集列表。

    Returns:
        覆盖率统计。
    """
    banned = [str(x).strip().lower() for x in taxonomy.get("not_banned_single_tokens", [])]
    banned_zh = [str(x).strip() for x in taxonomy.get("not_banned_single_tokens_zh", [])]
    if not banned:
        errors.append("taxonomy_missing_not_banned_single_tokens")
    if not banned_zh:
        errors.append("taxonomy_missing_not_banned_single_tokens_zh")

    categories = taxonomy.get("categories")
    if not isinstance(categories, list):
        errors.append("taxonomy_categories_not_list")
        return {"complete_categories": 0, "category_total": 9}

    found_ids = [str(item.get("category_id", "")) for item in categories if isinstance(item, dict)]
    for cid in CATEGORY_IDS:
        if cid not in found_ids:
            errors.append(f"taxonomy_missing_category:{cid}")

    complete = 0
    for item in categories:
        if not isinstance(item, dict):
            errors.append("taxonomy_category_not_object")
            continue
        cid = str(item.get("category_id", ""))
        missing = [field for field in CATEGORY_REQUIRED_FIELDS if field not in item]
        if missing:
            errors.append(f"taxonomy_missing_fields:{cid}:{missing}")
            continue
        ok = True
        for field in (
            "english_expressions",
            "chinese_expressions",
            "positive_examples",
            "negative_examples",
            "contextual_conditions",
            "protection_conditions",
            "recommended_actions",
        ):
            if not _nonempty_list(item.get(field)):
                errors.append(f"taxonomy_empty_field:{cid}:{field}")
                ok = False
        if not str(item.get("definition", "")).strip():
            errors.append(f"taxonomy_empty_definition:{cid}")
            ok = False
        if not item.get("severity_guidance"):
            errors.append(f"taxonomy_empty_severity:{cid}")
            ok = False
        if ok and not missing:
            complete += 1
    return {"complete_categories": complete, "category_total": len(CATEGORY_IDS)}


def validate_lexicon_against_taxonomy(
    taxonomy: dict[str, Any],
    lexicon: dict[str, Any],
    language: str,
    expression_key: str,
    errors: list[str],
) -> int:
    """校验词库与分类表达一致，且每条都有语境说明。

    Args:
        taxonomy: 分类规则。
        lexicon: 词库。
        language: en 或 zh。
        expression_key: taxonomy 中的表达字段名。
        errors: 错误收集列表。

    Returns:
        词条总数。
    """
    if lexicon.get("language") != language:
        errors.append(f"lexicon_language_mismatch:{language}")
    total = 0
    categories = {
        str(item.get("category_id")): item
        for item in taxonomy.get("categories", [])
        if isinstance(item, dict)
    }
    for cid in CATEGORY_IDS:
        try:
            expressions = _lexicon_expressions(lexicon, cid)
        except RuleValidationError as exc:
            errors.append(str(exc))
            continue
        expected = [str(x) for x in categories.get(cid, {}).get(expression_key, [])]
        if expressions != expected:
            errors.append(f"lexicon_taxonomy_mismatch:{language}:{cid}")
        total += len(expressions)
        banned = (
            [str(x).strip().lower() for x in taxonomy.get("not_banned_single_tokens", [])]
            if language == "en"
            else [str(x).strip() for x in taxonomy.get("not_banned_single_tokens_zh", [])]
        )
        lexicon_items = lexicon.get("entries", {}).get(cid, [])
        for item in lexicon_items:
            expr = str(item.get("expression", "")).strip()
            token = expr.lower() if language == "en" else expr
            if token in banned and item.get("candidate_only") is not True:
                errors.append(f"banned_token_not_candidate_only:{language}:{expr}")
            if token in banned and item.get("auto_delete") is True:
                errors.append(f"banned_token_auto_delete:{language}:{expr}")
    return total


def validate_combination_rules(data: dict[str, Any], errors: list[str]) -> int:
    """校验组合规则 C01-C10。

    Args:
        data: combination-rules.json 内容。
        errors: 错误收集列表。

    Returns:
        组合规则数量。
    """
    rules = data.get("rules")
    if not isinstance(rules, list):
        errors.append("combination_rules_not_list")
        return 0
    found = []
    for item in rules:
        if not isinstance(item, dict):
            errors.append("combination_rule_not_object")
            continue
        rid = str(item.get("rule_id", ""))
        found.append(rid)
        missing = [field for field in COMBINATION_REQUIRED_FIELDS if field not in item]
        if missing:
            errors.append(f"combination_missing_fields:{rid}:{missing}")
            continue
        for field in (
            "related_categories",
            "contextual_conditions",
            "protection_conditions",
            "positive_examples",
            "negative_examples",
            "recommended_actions",
        ):
            if not _nonempty_list(item.get(field)):
                errors.append(f"combination_empty_field:{rid}:{field}")
        if not str(item.get("severity_guidance", "")).strip():
            errors.append(f"combination_empty_severity:{rid}")
        for cid in item.get("related_categories", []):
            if cid not in CATEGORY_IDS:
                errors.append(f"combination_unknown_category:{rid}:{cid}")
    for rid in COMBINATION_IDS:
        if rid not in found:
            errors.append(f"combination_missing_rule:{rid}")
    return len(found)


def validate_protection_rules(data: dict[str, Any], errors: list[str]) -> dict[str, int]:
    """校验保护词库。

    Args:
        data: protection-rules.json 内容。
        errors: 错误收集列表。

    Returns:
        中英文保护词条数量。
    """
    groups = data.get("groups")
    if not isinstance(groups, list):
        errors.append("protection_groups_not_list")
        return {"english_terms": 0, "chinese_terms": 0}
    found = []
    en_count = 0
    zh_count = 0
    for item in groups:
        if not isinstance(item, dict):
            errors.append("protection_group_not_object")
            continue
        gid = str(item.get("group_id", ""))
        found.append(gid)
        if not _nonempty_list(item.get("english_terms")):
            errors.append(f"protection_missing_english:{gid}")
        else:
            en_count += len(item["english_terms"])
        if not _nonempty_list(item.get("chinese_terms")):
            errors.append(f"protection_missing_chinese:{gid}")
        else:
            zh_count += len(item["chinese_terms"])
        if not str(item.get("context_judgment", "")).strip():
            errors.append(f"protection_missing_context:{gid}")
        if item.get("must_preserve") is not True:
            errors.append(f"protection_must_preserve_false:{gid}")
    for gid in PROTECTION_GROUPS:
        if gid not in found:
            errors.append(f"protection_missing_group:{gid}")
    if not _nonempty_list(data.get("evidence_strength_constraints")):
        errors.append("protection_missing_evidence_strength_constraints")
    return {"english_terms": en_count, "chinese_terms": zh_count}


def validate_context_cues(data: dict[str, Any], errors: list[str]) -> None:
    """校验上下文线索文件。

    Args:
        data: context-cues.json 内容。
        errors: 错误收集列表。
    """
    roles = data.get("paragraph_roles")
    if not isinstance(roles, dict) or not roles:
        errors.append("context_cues_missing_paragraph_roles")
    for key in ("methodological_cues", "ordinary_claim_cues", "direct_statement_blockers"):
        if not _nonempty_list(data.get(key)):
            errors.append(f"context_cues_missing_{key}")


def validate_scoring_rules(data: dict[str, Any], errors: list[str]) -> None:
    """校验评分规则。

    Args:
        data: scoring-rules.json 内容。
        errors: 错误收集列表。
    """
    dimensions = data.get("dimensions")
    if not isinstance(dimensions, list) or len(dimensions) != 6:
        errors.append("scoring_dimensions_invalid")
        return
    total = 0
    for item in dimensions:
        if not isinstance(item, dict) or "max" not in item:
            errors.append("scoring_dimension_invalid")
            continue
        total += int(item["max"])
    if total != 100:
        errors.append(f"scoring_dimension_sum:{total}")
    disclaimer = str(data.get("disclaimer", ""))
    if "AI-generation probability" not in disclaimer:
        errors.append("scoring_disclaimer_incomplete")
    bands = data.get("severity_bands")
    if not isinstance(bands, list) or len(bands) != 5:
        errors.append("scoring_bands_invalid")


def validate_all(root: Path | None = None) -> dict[str, Any]:
    """校验本 Skill 的全部规则文件。

    Args:
        root: Skill 根目录；默认自动检测。

    Returns:
        含 errors 与 coverage 的结果字典。

    Raises:
        RuleValidationError: 关键文件无法读取。
    """
    root = root or skill_root()
    rules_dir = root / "references" / "rules"
    taxonomy = read_json(rules_dir / "taxonomy.json")
    english = read_json(rules_dir / "english-lexicon.json")
    chinese = read_json(rules_dir / "chinese-lexicon.json")
    combination = read_json(rules_dir / "combination-rules.json")
    protection = read_json(rules_dir / "protection-rules.json")
    scoring = read_json(rules_dir / "scoring-rules.json")
    context_cues = read_json(rules_dir / "context-cues.json")

    errors: list[str] = []
    coverage = validate_taxonomy(taxonomy, errors)
    en_count = validate_lexicon_against_taxonomy(
        taxonomy, english, "en", "english_expressions", errors
    )
    zh_count = validate_lexicon_against_taxonomy(
        taxonomy, chinese, "zh", "chinese_expressions", errors
    )
    combo_count = validate_combination_rules(combination, errors)
    protection_counts = validate_protection_rules(protection, errors)
    validate_scoring_rules(scoring, errors)
    validate_context_cues(context_cues, errors)

    complete = coverage["complete_categories"]
    total = coverage["category_total"]
    report = {
        "ok": not errors,
        "errors": errors,
        "coverage": {
            "categories_complete": complete,
            "categories_total": total,
            "category_coverage": round(complete / total, 4) if total else 0.0,
        },
        "counts": {
            "categories": total,
            "english_expressions": en_count,
            "chinese_expressions": zh_count,
            "combination_rules": combo_count,
            "protection_groups": len(PROTECTION_GROUPS),
            "protection_english_terms": protection_counts["english_terms"],
            "protection_chinese_terms": protection_counts["chinese_terms"],
            "not_banned_single_tokens": len(taxonomy.get("not_banned_single_tokens", [])),
            "not_banned_single_tokens_zh": len(taxonomy.get("not_banned_single_tokens_zh", [])),
        },
    }
    return report


def main(argv: list[str] | None = None) -> int:
    """命令行入口。

    Args:
        argv: 可选参数列表。

    Returns:
        校验失败返回 1，成功返回 0。
    """
    parser = argparse.ArgumentParser(description="Validate defensive-writing-audit rules")
    parser.add_argument("--root", type=Path, default=None, help="Skill root directory")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        report = validate_all(args.root.resolve() if args.root else None)
    except RuleValidationError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        coverage = report["coverage"]
        counts = report["counts"]
        print("defensive-writing-audit rule validation")
        print(
            "coverage: "
            f"{coverage['categories_complete']}/{coverage['categories_total']} "
            f"({coverage['category_coverage']:.0%})"
        )
        print(
            "counts: "
            f"en={counts['english_expressions']} "
            f"zh={counts['chinese_expressions']} "
            f"combination={counts['combination_rules']} "
            f"protection_en={counts['protection_english_terms']} "
            f"protection_zh={counts['protection_chinese_terms']}"
        )
        if report["errors"]:
            for item in report["errors"]:
                print(f"[ERROR] {item}")
        else:
            print("OK: rule files passed format checks")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
