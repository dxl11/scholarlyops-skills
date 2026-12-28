#!/usr/bin/env python3
"""Context-layer tests for defensive-writing-audit."""

from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DETECT = ROOT / "scripts" / "detect_defensive_writing.py"
SEMANTIC = ROOT / "scripts" / "semantic_analyzer.py"


def load_module(name: str, path: Path):
    """按路径加载模块。

    Args:
        name: 模块名。
        path: 脚本路径。

    Returns:
        已加载模块。

    Raises:
        FileNotFoundError: 脚本不存在或无法加载。
    """
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise FileNotFoundError(path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestContextLayer(unittest.TestCase):
    """上下文判断与降级路径测试。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = load_module("detect_defensive_writing", DETECT)
        cls.semantic = load_module("semantic_analyzer", SEMANTIC)
        cls.rules = cls.mod.load_rulebook(ROOT)

    def detect(self, text: str, **kwargs) -> dict:
        return self.mod.detect_text(text, self.rules, **kwargs)

    def test_validation_set_d01_is_retained(self) -> None:
        report = self.detect(
            "It is important to note that the validation set was used rather than the training set."
        )
        d01 = [item for item in report["findings"] if item["category"] == "D01"]
        self.assertTrue(d01)
        finding = d01[0]
        self.assertEqual(finding["recommendation"], "retain")
        self.assertEqual(finding["protection_status"], "Protected")
        self.assertIsNone(finding["revised_text"])
        self.assertTrue(finding["semantic_analysis"]["necessary"])

    def test_ordinary_d01_can_be_stated_directly(self) -> None:
        report = self.detect(
            "It is important to note that the proposed model achieved higher accuracy than the baseline model."
        )
        finding = report["findings"][0]
        self.assertEqual(finding["recommendation"], "delete_frame")
        self.assertTrue(finding["semantic_analysis"]["can_state_directly"])
        self.assertIn("achieved higher accuracy", finding["revised_text"])
        self.assertNotIn("It is important to note that", finding["revised_text"])
        self.assertFalse(report["revision_summary"]["applied"])

    def test_stacked_uncertainty_is_simplified_not_strengthened(self) -> None:
        report = self.detect(
            "The findings may potentially indicate that the intervention could possibly improve learning outcomes."
        )
        d02 = [item for item in report["findings"] if item["category"] == "D02"]
        self.assertTrue(d02)
        self.assertEqual(d02[0]["recommendation"], "simplify")
        self.assertIsNone(d02[0]["revised_text"])
        self.assertFalse(report["revision_summary"]["applied"])

    def test_protected_causal_boundary_is_retained(self) -> None:
        report = self.detect(
            "This finding should not be interpreted as evidence of causality because the study used a cross-sectional design."
        )
        d03 = [item for item in report["findings"] if item["category"] == "D03"][0]
        self.assertEqual(d03["recommendation"], "retain")
        self.assertEqual(d03["protection_status"], "Protected")
        self.assertLessEqual(d03["score"], 19)
        self.assertIsNone(d03["revised_text"])

    def test_default_path_declares_model_not_executed(self) -> None:
        report = self.detect(
            "It is important to note that the proposed model achieved higher accuracy than the baseline model."
        )
        status = report["semantic_status"]
        self.assertTrue(status["heuristic_executed"])
        self.assertFalse(status["model_executed"])
        self.assertTrue(
            any("model semantic judgment was not executed" in item for item in report["limits"])
        )

    def test_semantic_off_keeps_deterministic_review(self) -> None:
        report = self.detect(
            "It is important to note that the proposed model achieved higher accuracy than the baseline model.",
            semantic_mode="off",
        )
        finding = report["findings"][0]
        self.assertEqual(finding["recommendation"], "review")
        self.assertIsNone(finding["revised_text"])
        self.assertFalse(report["semantic_status"]["heuristic_executed"])
        self.assertTrue(any("Semantic context analysis was not executed" in item for item in report["limits"]))

    def test_unavailable_analyzer_falls_back_to_heuristic(self) -> None:
        analyzer = self.semantic.UnavailableSemanticAnalyzer()
        report = self.detect(
            "It is important to note that the proposed model achieved higher accuracy than the baseline model.",
            analyzer=analyzer,
        )
        self.assertTrue(report["semantic_status"]["degraded"])
        self.assertTrue(report["semantic_status"]["heuristic_executed"])
        self.assertFalse(report["semantic_status"]["model_executed"])
        self.assertEqual(report["findings"][0]["recommendation"], "delete_frame")

    def test_callable_failure_falls_back_to_heuristic(self) -> None:
        def boom(_payload: dict) -> dict:
            raise RuntimeError("host analyzer failed")

        analyzer = self.semantic.CallableSemanticAnalyzer(boom)
        report = self.detect(
            "It is important to note that the proposed model achieved higher accuracy than the baseline model.",
            analyzer=analyzer,
        )
        self.assertTrue(report["semantic_status"]["degraded"])
        self.assertEqual(
            report["semantic_status"]["reason"],
            "semantic_analyzer_failed_fell_back_to_heuristic",
        )
        self.assertEqual(report["findings"][0]["semantic_analysis"]["source"], "heuristic")
        self.assertFalse(report["revision_summary"]["applied"])

    def test_callable_success_is_recorded(self) -> None:
        def host(_payload: dict) -> dict:
            return {
                "necessary": True,
                "can_state_directly": False,
                "repeated": False,
                "functions": {
                    "limitation": False,
                    "statistical": False,
                    "methodological": True,
                    "evidence_qualification": False,
                    "scope": False,
                },
                "academic_function": "Host judged the frame necessary.",
                "recommendation": "retain",
                "suggested_text": None,
                "confidence": 0.8,
                "explanation": "Host semantic judgment.",
                "source": "callable",
            }

        analyzer = self.semantic.CallableSemanticAnalyzer(host)
        report = self.detect(
            "It is important to note that the proposed model achieved higher accuracy than the baseline model.",
            analyzer=analyzer,
        )
        self.assertTrue(report["semantic_status"]["model_executed"])
        self.assertEqual(report["findings"][0]["recommendation"], "retain")
        self.assertTrue(any("Host semantic analyzer was executed" in item for item in report["limits"]))

    def test_d08_does_not_invent_citation(self) -> None:
        report = self.detect("It is generally believed that the method is effective.")
        d08 = [item for item in report["findings"] if item["category"] == "D08"]
        self.assertTrue(d08)
        self.assertEqual(d08[0]["recommendation"], "review")
        self.assertIsNone(d08[0]["revised_text"])
        self.assertIn("citation", d08[0]["explanation"].lower())


if __name__ == "__main__":
    unittest.main()
