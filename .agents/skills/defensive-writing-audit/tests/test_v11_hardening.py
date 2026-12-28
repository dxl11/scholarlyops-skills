#!/usr/bin/env python3
"""V1.1 hardening tests for D07/D09, C02, protection, Verify, and CLI."""

from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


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


class TestV11Hardening(unittest.TestCase):
    """V1.1 稳定性与语义保真测试。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls.detect = load_module("detect_defensive_writing", ROOT / "scripts" / "detect_defensive_writing.py")
        cls.revise = load_module("revise_text", ROOT / "scripts" / "revise_text.py")
        cls.verify = load_module("verify_meaning", ROOT / "scripts" / "verify_meaning.py")
        cls.workflow = load_module("run_workflow", ROOT / "scripts" / "run_workflow.py")
        cls.rules = cls.detect.load_rulebook(ROOT)

    def test_d09_legitimate_may_is_not_auto_revised(self) -> None:
        text = "These results may inform later confirmatory trials."
        report = self.revise.revise_text(text, self.rules)
        self.assertFalse(report["revision_summary"]["applied"])
        self.assertEqual(report["revised_document"], text)

    def test_d09_stacked_contribution_is_advisory_only(self) -> None:
        text = (
            "This study may potentially contribute to and perhaps offers "
            "an understanding of the observed pattern."
        )
        audit = self.detect.detect_text(text, self.rules)
        self.assertTrue(any(item["category"] == "D09" for item in audit["findings"]))
        self.assertTrue(
            all(
                item["recommendation"] in {"review", "retain"}
                for item in audit["findings"]
                if item["category"] == "D09"
            )
        )
        revised = self.revise.revise_text(text, self.rules)
        self.assertFalse(revised["revision_summary"]["applied"])
        self.assertIn("may potentially contribute", revised["revised_document"])

    def test_c02_positive_same_proposition_stack(self) -> None:
        text = "The intervention may potentially improve learning outcomes."
        scope = self.detect.classify_uncertainty_scope(text)
        self.assertEqual(scope["status"], "stacked")
        report = self.detect.detect_text(text, self.rules)
        self.assertTrue(any("C02" in item["rule_ids"] for item in report["findings"]))

    def test_c02_negative_independent_modals(self) -> None:
        text = "The intervention may improve learning outcomes and could reduce implementation costs."
        scope = self.detect.classify_uncertainty_scope(text)
        self.assertEqual(scope["status"], "independent")
        report = self.detect.detect_text(text, self.rules)
        self.assertFalse(report["findings"])

    def test_c02_negative_causal_boundary(self) -> None:
        text = "The results suggest an association, although causal inference remains limited."
        report = self.detect.detect_text(text, self.rules)
        self.assertNotIn("D02", {item["category"] for item in report["findings"]})

    def test_protection_detects_syntactic_sample_limitations(self) -> None:
        for text in (
            "The sample was relatively small.",
            "A relatively small number of participants were recruited.",
        ):
            hits = self.detect.find_protection_hits(text, self.rules)
            self.assertTrue(any(item["group_id"] == "limitations" for item in hits), text)

    def test_verify_without_model_is_not_verified(self) -> None:
        original = "It is important to note that the proposed model achieved higher accuracy than the baseline model."
        revised = "The proposed model achieved higher accuracy than the baseline model."
        report = self.verify.verify_texts(original, revised, self.rules)
        self.assertEqual(report["rule_level_status"], "PASS")
        self.assertEqual(report["status"], "NOT_VERIFIED")
        self.assertEqual(report["semantic_model_check"], "NOT_EXECUTED")
        names = {item["dimension"] for item in report["dimensions"]}
        self.assertEqual(
            names,
            {
                "claim_preservation",
                "evidence_strength_preservation",
                "causal_boundary_preservation",
                "scope_preservation",
                "limitation_preservation",
                "statistical_qualification_preservation",
                "citation_preservation",
                "technical_terminology_preservation",
                "new_claim_detection",
                "unsupported_certainty_detection",
            },
        )
        for item in report["dimensions"]:
            for field in ("status", "evidence", "explanation", "confidence", "verification_method"):
                self.assertIn(field, item)

    def test_verify_limitation_paraphrase_fails_rule_level(self) -> None:
        report = self.verify.verify_texts(
            "The sample was relatively small.",
            "The sample supports general conclusions.",
            self.rules,
        )
        self.assertEqual(report["status"], "FAIL")
        self.assertFalse(report["checks"]["limitations_preserved"])

    def test_cli_reviewer_response_and_markdown(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "response.md"
            markdown = Path(tmp) / "report.md"
            report_path = Path(tmp) / "report.json"
            source.write_text(
                "We do not intend to suggest that the reviewer is wrong.",
                encoding="utf-8",
            )
            code = self.workflow.main(
                [
                    "--mode",
                    "Reviewer Response",
                    "--input",
                    str(source),
                    "--report",
                    str(report_path),
                    "--markdown",
                    str(markdown),
                ]
            )
            self.assertEqual(code, 0)
            payload = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["mode"], "Reviewer Response")
            self.assertFalse(payload["revision_summary"]["applied"])
            self.assertIn("Reviewer Response", markdown.read_text(encoding="utf-8"))
            self.assertEqual(
                source.read_text(encoding="utf-8"),
                "We do not intend to suggest that the reviewer is wrong.",
            )

    def test_cli_json_default_unchanged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "manuscript.md"
            report_path = Path(tmp) / "audit.json"
            source.write_text("The proposed model achieved higher accuracy.", encoding="utf-8")
            code = self.workflow.main(
                ["--mode", "Audit", "--input", str(source), "--report", str(report_path)]
            )
            self.assertEqual(code, 0)
            payload = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["mode"], "Audit")
            self.assertIn("findings", payload)


if __name__ == "__main__":
    unittest.main()
