#!/usr/bin/env python3
"""Revise and Verify workflow tests for defensive-writing-audit."""

from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REVISE = ROOT / "scripts" / "revise_text.py"
VERIFY = ROOT / "scripts" / "verify_meaning.py"
WORKFLOW = ROOT / "scripts" / "run_workflow.py"
DETECT = ROOT / "scripts" / "detect_defensive_writing.py"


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


class TestReviseVerify(unittest.TestCase):
    """修改与语义验证测试。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls.revise = load_module("revise_text", REVISE)
        cls.verify = load_module("verify_meaning", VERIFY)
        cls.workflow = load_module("run_workflow", WORKFLOW)
        cls.detect = load_module("detect_defensive_writing", DETECT)
        cls.rules = cls.detect.load_rulebook(ROOT)

    def test_audit_does_not_modify_text(self) -> None:
        text = "It is important to note that the proposed model achieved higher accuracy than the baseline model."
        report = self.workflow.run_audit(text, ROOT)
        self.assertEqual(report["mode"], "Audit")
        self.assertFalse(report["revision_summary"]["applied"])
        self.assertEqual(report["revised_document"], text)

    def test_revise_applies_ordinary_d01_frame_deletion(self) -> None:
        text = "It is important to note that the proposed model achieved higher accuracy than the baseline model."
        report = self.revise.revise_text(text, self.rules)
        self.assertTrue(report["revision_summary"]["applied"])
        self.assertEqual(
            report["revised_document"],
            "The proposed model achieved higher accuracy than the baseline model.",
        )
        record = report["revision_records"][0]
        self.assertTrue(record["applied"])
        self.assertEqual(record["category"], "D01")
        self.assertIn("D01", record["rule_ids"])
        self.assertEqual(record["verification"]["rule_level_status"], "PASS")
        self.assertEqual(record["verification"]["status"], "NOT_VERIFIED")
        self.assertEqual(text, "It is important to note that the proposed model achieved higher accuracy than the baseline model.")

    def test_revise_keeps_validation_set_disclaimer(self) -> None:
        text = "It is important to note that the validation set was used rather than the training set."
        report = self.revise.revise_text(text, self.rules)
        self.assertFalse(report["revision_summary"]["applied"])
        self.assertEqual(report["revised_document"], text)

    def test_revise_keeps_causal_boundary(self) -> None:
        text = (
            "This finding should not be interpreted as evidence of causality "
            "because the study used a cross-sectional design."
        )
        report = self.revise.revise_text(text, self.rules)
        self.assertFalse(report["revision_summary"]["applied"])
        self.assertIn("evidence of causality", report["revised_document"])
        self.assertIn("cross-sectional", report["revised_document"])

    def test_revise_simplifies_stacked_uncertainty_without_strengthening(self) -> None:
        text = "The findings may potentially indicate that the intervention could possibly improve learning outcomes."
        report = self.revise.revise_text(text, self.rules)
        self.assertTrue(report["revision_summary"]["applied"])
        revised = report["revised_document"]
        self.assertIn("may indicate", revised)
        self.assertIn("could improve", revised)
        self.assertNotIn("potentially", revised)
        self.assertNotIn("possibly", revised)
        self.assertNotIn("demonstrate", revised.lower())
        self.assertEqual(report["verification"]["rule_level_status"], "PASS")
        self.assertEqual(report["verification"]["status"], "NOT_VERIFIED")
        self.assertEqual(report["verification"]["semantic_model_check"], "NOT_EXECUTED")

    def test_low_confidence_semantic_off_is_not_applied(self) -> None:
        text = "It is important to note that the proposed model achieved higher accuracy than the baseline model."
        report = self.revise.revise_text(text, self.rules, semantic_mode="off")
        self.assertFalse(report["revision_summary"]["applied"])
        self.assertEqual(report["revised_document"], text)

    def test_verify_pass_on_safe_frame_deletion(self) -> None:
        original = "It is important to note that the proposed model achieved higher accuracy than the baseline model."
        revised = "The proposed model achieved higher accuracy than the baseline model."
        report = self.verify.verify_texts(original, revised, self.rules)
        self.assertEqual(report["rule_level_status"], "PASS")
        self.assertEqual(report["status"], "NOT_VERIFIED")
        self.assertTrue(report["checks"]["meaning_preserved"])
        self.assertFalse(report["model_semantic_verification"])
        self.assertEqual(report["semantic_model_check"], "NOT_EXECUTED")

    def test_verify_fail_when_causal_boundary_removed(self) -> None:
        original = (
            "This finding should not be interpreted as evidence of causality "
            "because the study used a cross-sectional design."
        )
        revised = "This finding shows a causal effect of the study design."
        report = self.verify.verify_texts(original, revised, self.rules)
        self.assertEqual(report["status"], "FAIL")
        self.assertFalse(report["checks"]["causal_meaning_preserved"])

    def test_verify_fail_when_evidence_strength_increased(self) -> None:
        original = "The results may suggest an association between the variables."
        revised = "The results demonstrate that the variables cause one another."
        report = self.verify.verify_texts(original, revised, self.rules)
        self.assertEqual(report["status"], "FAIL")
        self.assertFalse(report["checks"]["evidence_strength_preserved"])

    def test_verify_fail_when_citation_removed(self) -> None:
        original = "The method is effective (Smith, 2020)."
        revised = "The method is effective."
        report = self.verify.verify_texts(original, revised, self.rules)
        self.assertEqual(report["status"], "FAIL")
        self.assertFalse(report["checks"]["citations_preserved"])

    def test_cli_refuses_to_overwrite_original(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "manuscript.md"
            source.write_text(
                "It is important to note that the proposed model achieved higher accuracy than the baseline model.",
                encoding="utf-8",
            )
            code = self.revise.main(["--input", str(source), "--output", str(source)])
            self.assertEqual(code, 1)
            self.assertIn("It is important to note that", source.read_text(encoding="utf-8-sig"))

    def test_revise_chinese_d01_and_keeps_protected_sentence(self) -> None:
        text = (
            "值得注意的是，所提模型的准确率高于基线模型。"
            "这一结果不应被解释为因果关系的证据，因为本研究采用横断面设计。"
        )
        report = self.revise.revise_text(text, self.rules)
        revised = report["revised_document"]
        self.assertTrue(revised.startswith("所提模型的准确率高于基线模型。"))
        self.assertIn("因果关系的证据", revised)
        self.assertIn("横断面", revised)
        self.assertEqual(report["verification"]["rule_level_status"], "PASS")
        self.assertEqual(report["verification"]["status"], "NOT_VERIFIED")
        self.assertEqual(report["verification"]["semantic_model_check"], "NOT_EXECUTED")

    def test_utf8_bom_input_still_capitalizes_direct_statement(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "bom.md"
            output = Path(tmp) / "revised.md"
            report_path = Path(tmp) / "report.json"
            source.write_text(
                "It is important to note that the proposed model achieved higher accuracy than the baseline model.",
                encoding="utf-8-sig",
            )
            code = self.revise.main(
                ["--input", str(source), "--output", str(output), "--report", str(report_path)]
            )
            self.assertEqual(code, 0)
            self.assertEqual(
                output.read_text(encoding="utf-8-sig"),
                "The proposed model achieved higher accuracy than the baseline model.",
            )

    def test_cli_writes_new_revised_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "manuscript.md"
            output = Path(tmp) / "defensive_writing_revised.md"
            report_path = Path(tmp) / "revision_report.json"
            original = "It is important to note that the proposed model achieved higher accuracy than the baseline model."
            source.write_text(original, encoding="utf-8")
            code = self.revise.main(
                ["--input", str(source), "--output", str(output), "--report", str(report_path)]
            )
            self.assertEqual(code, 0)
            self.assertEqual(source.read_text(encoding="utf-8-sig"), original)
            self.assertEqual(
                output.read_text(encoding="utf-8-sig"),
                "The proposed model achieved higher accuracy than the baseline model.",
            )
            self.assertTrue(report_path.is_file())


if __name__ == "__main__":
    unittest.main()
