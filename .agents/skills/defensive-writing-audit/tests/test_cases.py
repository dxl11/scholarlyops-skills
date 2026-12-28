#!/usr/bin/env python3
"""Synthetic fixture-suite tests for defensive-writing-audit."""

from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_case_eval.py"
CASES = ROOT / "tests" / "fixtures" / "cases.json"
REQUIRED_FIELDS = (
    "test_id",
    "input",
    "expected_categories",
    "expected_action",
    "protected_elements",
    "expected_risk",
    "explanation",
)
REQUIRED_SUITES = {
    "positive",
    "negative",
    "mixed",
    "regression",
    "bilingual",
    "semantic_preservation",
}


def load_eval():
    """加载合成案例评测脚本。

    Returns:
        评测模块。

    Raises:
        FileNotFoundError: 脚本不存在。
    """
    spec = importlib.util.spec_from_file_location("run_case_eval", SCRIPT)
    if spec is None or spec.loader is None:
        raise FileNotFoundError(SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestSyntheticCases(unittest.TestCase):
    """完整合成测试集。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = load_eval()
        cls.payload = json.loads(CASES.read_text(encoding="utf-8"))
        cls.report = cls.mod.run_eval(ROOT)

    def test_required_fields_and_suites_exist(self) -> None:
        cases = self.payload["cases"]
        self.assertGreaterEqual(len(cases), 30)
        suites = {item["suite"] for item in cases}
        self.assertTrue(REQUIRED_SUITES.issubset(suites))
        ids = [item["test_id"] for item in cases]
        self.assertEqual(len(ids), len(set(ids)))
        for case in cases:
            for field in REQUIRED_FIELDS:
                self.assertIn(field, case, case.get("test_id"))

    def test_all_synthetic_cases_pass(self) -> None:
        summary = self.report["summary"]
        self.assertEqual(summary["failed"], 0, summary["failed_cases"])
        self.assertEqual(summary["passed"], summary["total"])

    def test_metrics_are_labeled_synthetic_only(self) -> None:
        note = self.report["summary"]["honesty_note"].lower()
        self.assertIn("synthetic", note)
        self.assertIn("not real-manuscript accuracy", note)
        self.assertEqual(self.report["summary"]["protection_false_deletes"], 0)

    def test_negative_cases_do_not_auto_delete_protected_caution(self) -> None:
        negatives = [
            item
            for item in self.report["results"]
            if item["suite"] == "negative"
        ]
        self.assertTrue(negatives)
        for item in negatives:
            self.assertFalse(item["revise_applied"], item["test_id"])
            self.assertFalse(item["protection_false_delete"], item["test_id"])


if __name__ == "__main__":
    unittest.main()
