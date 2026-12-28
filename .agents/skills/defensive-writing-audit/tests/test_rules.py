#!/usr/bin/env python3
"""Skill-local tests for defensive-writing-audit rule files."""

from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "validate_rules.py"


def load_validator():
    """加载规则校验脚本。

    Returns:
        校验模块。

    Raises:
        FileNotFoundError: 脚本不存在。
    """
    spec = importlib.util.spec_from_file_location("validate_rules", SCRIPT)
    if spec is None or spec.loader is None:
        raise FileNotFoundError(SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestRuleValidation(unittest.TestCase):
    """规则库格式与覆盖率测试。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = load_validator()
        cls.report = cls.mod.validate_all(ROOT)

    def test_current_rules_pass(self) -> None:
        self.assertTrue(self.report["ok"], self.report["errors"])

    def test_category_coverage_complete(self) -> None:
        coverage = self.report["coverage"]
        self.assertEqual(coverage["categories_complete"], 9)
        self.assertEqual(coverage["categories_total"], 9)
        self.assertEqual(coverage["category_coverage"], 1.0)

    def test_rule_counts(self) -> None:
        counts = self.report["counts"]
        self.assertEqual(counts["categories"], 9)
        self.assertGreaterEqual(counts["english_expressions"], 140)
        self.assertGreaterEqual(counts["chinese_expressions"], 80)
        self.assertEqual(counts["combination_rules"], 10)
        self.assertEqual(counts["protection_groups"], 6)

    def test_banned_tokens_are_never_auto_deleted(self) -> None:
        taxonomy = json.loads(
            (ROOT / "references" / "rules" / "taxonomy.json").read_text(encoding="utf-8")
        )
        english = json.loads(
            (ROOT / "references" / "rules" / "english-lexicon.json").read_text(encoding="utf-8")
        )
        banned = {token.lower() for token in taxonomy["not_banned_single_tokens"]}
        self.assertIn("may", banned)
        self.assertIn("admittedly", banned)
        for items in english["entries"].values():
            for item in items:
                self.assertTrue(item["candidate_only"])
                self.assertNotEqual(item.get("auto_delete"), True)
                if item["expression"].strip().lower() in banned:
                    self.assertTrue(item["context_judgment"].strip())

    def test_missing_context_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp)
            rules = skill / "references" / "rules"
            rules.mkdir(parents=True)
            for name in (
                "taxonomy.json",
                "english-lexicon.json",
                "chinese-lexicon.json",
                "combination-rules.json",
                "protection-rules.json",
                "scoring-rules.json",
                "context-cues.json",
            ):
                src = ROOT / "references" / "rules" / name
                (rules / name).write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
            lexicon_path = rules / "english-lexicon.json"
            data = json.loads(lexicon_path.read_text(encoding="utf-8"))
            data["entries"]["D01"][0]["context_judgment"] = ""
            lexicon_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            report = self.mod.validate_all(skill)
            self.assertFalse(report["ok"])
            self.assertTrue(any("lexicon_missing_context" in item for item in report["errors"]))


if __name__ == "__main__":
    unittest.main()
