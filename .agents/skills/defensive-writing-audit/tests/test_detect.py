#!/usr/bin/env python3
"""Layered detector tests for defensive-writing-audit."""

from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "detect_defensive_writing.py"


def load_detector():
    """加载检测引擎模块。

    Returns:
        检测模块。

    Raises:
        FileNotFoundError: 脚本不存在。
    """
    spec = importlib.util.spec_from_file_location("detect_defensive_writing", SCRIPT)
    if spec is None or spec.loader is None:
        raise FileNotFoundError(SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestDetectEngine(unittest.TestCase):
    """分层检测引擎测试。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = load_detector()
        cls.rules = cls.mod.load_rulebook(ROOT)

    def detect(self, text: str) -> dict:
        return self.mod.detect_text(text, self.rules)

    def categories(self, report: dict) -> set[str]:
        return {item["category"] for item in report["findings"]}

    def test_d01_english_disclaimer_is_candidate(self) -> None:
        report = self.detect(
            "It is important to note that the proposed model achieved higher accuracy than the baseline model."
        )
        self.assertIn("D01", self.categories(report))
        finding = report["findings"][0]
        self.assertEqual(finding["recommendation"], "delete_frame")
        self.assertIsNotNone(finding["revised_text"])
        self.assertEqual(
            finding["original_text"],
            "It is important to note that the proposed model achieved higher accuracy than the baseline model.",
        )
        self.assertEqual(finding["sentence_index"], 1)
        self.assertIn("D01", finding["rule_ids"])
        self.assertEqual(report["revision_summary"]["applied"], False)
        self.assertIn("semantic_analysis", finding)

    def test_d01_chinese_disclaimer_is_candidate(self) -> None:
        report = self.detect("值得注意的是，所提模型的准确率高于基线模型。")
        self.assertIn("D01", self.categories(report))

    def test_isolated_modals_are_not_findings(self) -> None:
        report = self.detect(
            "The findings may suggest an association between the two variables, although causal relationships cannot be established."
        )
        self.assertNotIn("D02", self.categories(report))
        self.assertFalse(any(item["matched_expression"].lower() == "may" for item in report["findings"]))

    def test_stacked_uncertainty_hits_d02_and_c02(self) -> None:
        report = self.detect(
            "The findings may potentially indicate that the intervention could possibly improve learning outcomes."
        )
        self.assertIn("D02", self.categories(report))
        d02 = [item for item in report["findings"] if item["category"] == "D02"]
        self.assertTrue(d02)
        self.assertTrue(any("C02" in item["rule_ids"] for item in d02))

    def test_case_and_punctuation_do_not_block_match(self) -> None:
        report = self.detect(
            "IT IS IMPORTANT TO NOTE THAT, the proposed model achieved higher accuracy."
        )
        self.assertIn("D01", self.categories(report))

    def test_protected_causal_boundary(self) -> None:
        report = self.detect(
            "This finding should not be interpreted as evidence of causality because the study used a cross-sectional design."
        )
        self.assertIn("D03", self.categories(report))
        d03 = [item for item in report["findings"] if item["category"] == "D03"][0]
        self.assertEqual(d03["protection_status"], "Protected")
        self.assertEqual(d03["recommendation"], "retain")
        self.assertLessEqual(d03["score"], 19)
        self.assertTrue(d03["protection_hits"])

    def test_confidence_interval_sentence_is_not_rewritten(self) -> None:
        report = self.detect(
            "The 95% confidence interval was wide, suggesting substantial uncertainty in the estimated effect."
        )
        self.assertEqual(report["revision_summary"]["applied"], False)
        self.assertTrue(all(item["revised_text"] is None for item in report["findings"]))

    def test_although_limitation_is_not_d07_by_itself(self) -> None:
        report = self.detect(
            "Although the sample was relatively small, the study provides evidence relevant to the target population."
        )
        self.assertNotIn("D07", self.categories(report))

    def test_repeated_disclaimers_trigger_c01(self) -> None:
        report = self.detect(
            "It is important to note that accuracy increased. It should be noted that the gain was 3 points."
        )
        self.assertTrue(any(item.get("rule_id") == "C01" for item in report["repeated_patterns"]))

    def test_unsegmentable_text_degrades_safely(self) -> None:
        report = self.detect("It is important to note that the model improved")
        self.assertTrue(report["segmentation_degraded"])
        self.assertIn("D01", self.categories(report))
        self.assertEqual(report["document_summary"]["total_sentences"], 1)

    def test_report_schema_keys_exist(self) -> None:
        report = self.detect("The proposed model achieved higher accuracy than the baseline model.")
        for key in (
            "document_summary",
            "category_summary",
            "overall_risk",
            "findings",
            "repeated_patterns",
            "protected_expressions",
            "revision_summary",
            "verification",
            "semantic_status",
            "pipeline",
        ):
            self.assertIn(key, report)
        self.assertIn("AI-generation", report["overall_risk"]["disclaimer"])
        self.assertFalse(report["revision_summary"]["applied"])

    def test_engine_does_not_hardcode_english_lexicon(self) -> None:
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertNotIn("It is important to note that", source)
        self.assertNotIn("值得注意的是", source)


if __name__ == "__main__":
    unittest.main()
