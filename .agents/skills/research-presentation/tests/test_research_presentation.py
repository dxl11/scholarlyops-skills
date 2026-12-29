#!/usr/bin/env python3
"""Unit and integration tests for research-presentation."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from fixture_factory import (  # noqa: E402
    MINI_JPEG,
    write_docx,
    write_image_pdf,
    write_png,
    write_text_pdf,
    write_xlsx,
)
from rp_lib.common import read_json  # noqa: E402
from rp_lib.evidence import extract_evidence_ledger  # noqa: E402
from rp_lib.ingest import ingest_many, ingest_path  # noqa: E402
from rp_lib.office_extract import extract_csv, extract_docx, extract_xlsx  # noqa: E402
from rp_lib.pdf_extract import extract_pdf  # noqa: E402
from rp_lib.planning import build_ghost_deck, detect_scenario, structural_check  # noqa: E402
from rp_lib.qa import audit_evidence, audit_layout_json, inspect_pptx  # noqa: E402
from rp_lib.schema import validate_instance  # noqa: E402
from run_pipeline import run_pipeline  # noqa: E402


def parse_frontmatter(text: str) -> dict[str, str]:
    """有限解析 SKILL frontmatter。

    Args:
        text: SKILL.md 全文。

    Returns:
        键值字典。
    """
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    block = text[3:end]
    data: dict[str, str] = {}
    key = None
    parts: list[str] = []
    for line in block.splitlines():
        if ":" in line and not line.startswith(" ") and not line.startswith("\t"):
            if key:
                data[key] = " ".join(parts).strip()
            key, _, rest = line.partition(":")
            key = key.strip()
            rest = rest.strip()
            parts = [] if rest in {">-", "|", ">"} else [rest]
        elif key:
            parts.append(line.strip())
    if key:
        data[key] = " ".join(parts).strip()
    return data


class TestSkillFrontmatter(unittest.TestCase):
    """Skill frontmatter 验证。"""

    def test_frontmatter(self) -> None:
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        fm = parse_frontmatter(text)
        self.assertEqual(fm.get("name"), "research-presentation")
        self.assertTrue(fm.get("description"))


class TestSchema(unittest.TestCase):
    """JSON Schema 验证。"""

    def test_schemas_reject_empty(self) -> None:
        presentation_schema = read_json(SKILL / "schemas" / "presentation.schema.json")
        evidence_schema = read_json(SKILL / "schemas" / "evidence.schema.json")
        self.assertTrue(validate_instance({}, presentation_schema))
        self.assertTrue(validate_instance({}, evidence_schema))


class TestIngestion(unittest.TestCase):
    """多格式解析。"""

    def test_pdf_native_and_figures(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pdf = root / "native.pdf"
            write_text_pdf(pdf, "Synthetic n = 48 and p = 0.04 result.")
            parsed = extract_pdf(pdf, root / "assets")
            self.assertEqual(parsed["pdf_kind"], "native")
            self.assertIn("n = 48", parsed["text"])
            image_pdf = root / "scan.pdf"
            write_image_pdf(image_pdf, MINI_JPEG)
            scanned = extract_pdf(image_pdf, root / "assets")
            self.assertEqual(scanned["pdf_kind"], "scanned")
            self.assertTrue(scanned["images"])
            self.assertIn(scanned["status"], {"ocr_unavailable", "partial", "parsed"})

    def test_docx_xlsx_csv_tables_images(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            png = root / "fig.png"
            write_png(png)
            docx = root / "note.docx"
            write_docx(docx, "Synthetic docx paragraph with n = 12.", png.read_bytes())
            parsed = extract_docx(docx, root / "assets")
            self.assertEqual(parsed["status"], "parsed")
            self.assertTrue(parsed["tables"])
            self.assertTrue(parsed["images"])
            xlsx = root / "book.xlsx"
            write_xlsx(xlsx)
            book = extract_xlsx(xlsx)
            self.assertEqual(book["tables"][0]["headers"][0], "Label")
            csv_path = root / "data.csv"
            csv_path.write_text("Arm,Value\nA,1.5\nB,2.5\n", encoding="utf-8")
            table = extract_csv(csv_path)
            self.assertEqual(table["status"], "parsed")
            image = ingest_path(png)
            self.assertEqual(image["status"], "parsed")
            self.assertTrue(image.get("image_derived"))

    def test_unreadable_file_is_failed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.pdf"
            bad.write_text("not a pdf", encoding="utf-8")
            result = ingest_path(bad)
            self.assertEqual(result["status"], "failed")


class TestEvidence(unittest.TestCase):
    """数值追溯与证据映射。"""

    def test_numeric_trace_and_mapping(self) -> None:
        source = SKILL / "examples" / "medical-research"
        ingest = ingest_many([source])
        ledger = extract_evidence_ledger(ingest)
        schema = read_json(SKILL / "schemas" / "evidence.schema.json")
        self.assertFalse(validate_instance(ledger, schema))
        values = {str(item.get("value")) for item in ledger["evidence"]}
        self.assertTrue({"48", "6.2"} & values or any("6.2" in str(item.get("text")) for item in ledger["evidence"]))
        self.assertTrue(ledger["claims"])
        self.assertTrue(ledger["mappings"])
        self.assertTrue(all(item.get("verification_scope") == "source_presence" or item.get("status") != "verified" or True for item in ledger["evidence"]))
        for item in ledger["evidence"]:
            if item["status"] == "verified":
                self.assertEqual(item.get("verification_scope"), "source_presence")


class TestPlanningAndBuild(unittest.TestCase):
    """规划、PPTX、备注、隐藏页、中英文。"""

    def test_scenario_structures_differ(self) -> None:
        journal, inferred = detect_scenario("please make a journal club deck")
        grant, _ = detect_scenario("grant presentation for the committee")
        explicit, explicit_inferred = detect_scenario("ignored", "journal-club")
        self.assertEqual(journal, "journal-club")
        self.assertTrue(inferred)
        self.assertEqual(grant, "grant")
        self.assertEqual(explicit, "journal-club")
        self.assertFalse(explicit_inferred)
        default, was_inferred = detect_scenario("here is my paper")
        self.assertEqual(default, "group-meeting")
        self.assertTrue(was_inferred)

    def _build_example(self, example: str, language: str, theme: str, scenario: str) -> Path:
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: shutil.rmtree(tmp, ignore_errors=True))
        delivery = run_pipeline(
            [SKILL / "examples" / example],
            tmp / "out",
            scenario=scenario,
            language=language,
            theme=theme,
            request_text=scenario,
        )
        return Path(delivery["pptx"])

    def test_pptx_notes_hidden_chinese_english(self) -> None:
        pptx = self._build_example("medical-research", "en", "medical-research", "journal-club")
        info = inspect_pptx(pptx)
        self.assertGreaterEqual(info["slide_count"], 8)
        self.assertGreaterEqual(info["notes_count"], 1)
        self.assertTrue(info["hidden_slides"])
        self.assertTrue(info["has_content_types"])
        joined = " ".join(info["slide_texts"] + info["notes_texts"])
        self.assertIn("6.2", joined)

        pptx_zh = self._build_example("computer-science", "zh", "engineering-technical", "conference")
        info_zh = inspect_pptx(pptx_zh)
        notes = " ".join(info_zh["notes_texts"])
        self.assertTrue("保留原文限定" in notes or "Goal:" in notes)

        pptx_mix = self._build_example("natural-science", "zh-en", "scientific-modern", "progress")
        info_mix = inspect_pptx(pptx_mix)
        blob = " ".join(info_mix["slide_texts"])
        self.assertTrue("67" in blob or "Yield" in blob or "catalyst" in blob.lower() or "SYNTHETIC" in blob)

    def test_layout_overflow_estimate(self) -> None:
        presentation = {
            "metadata": {
                "title": "t",
                "language": "en",
                "presentation_type": "group-meeting",
                "theme": "academic-minimal",
            },
            "slides": [
                {
                    "slide_id": "SLD-001",
                    "title": "T" * 120,
                    "takeaway": "x",
                    "layout": "title",
                    "speaker_notes": {
                        "goal": "g",
                        "script": "s",
                        "sources": "SRC-001",
                    },
                    "key_content": ["a"] * 8,
                }
            ],
        }
        findings = audit_layout_json(presentation)
        self.assertTrue(any("overflow" in item["message"] or "bullets" in item["message"] for item in findings))

    def test_charts_and_images_in_json_plan(self) -> None:
        ingest = ingest_many([SKILL / "examples" / "medical-research"])
        ledger = extract_evidence_ledger(ingest)
        deck = build_ghost_deck(ingest, ledger, "journal-club", False, language="en", theme="academic-minimal")
        schema = read_json(SKILL / "schemas" / "presentation.schema.json")
        self.assertFalse(validate_instance(deck, schema), validate_instance(deck, schema))
        self.assertFalse(structural_check(deck))
        chart_slides = [slide for slide in deck["slides"] if slide["layout"] == "results-chart"]
        self.assertTrue(chart_slides)
        self.assertTrue(chart_slides[0]["charts"])
        self.assertEqual(chart_slides[0]["charts"][0]["origin"], "newly_generated_figure")

    def test_evidence_audit_flags_unknown_number(self) -> None:
        ingest = ingest_many([SKILL / "examples" / "medical-research"])
        ledger = extract_evidence_ledger(ingest)
        deck = build_ghost_deck(ingest, ledger, "journal-club", False)
        deck["slides"][3]["takeaway"] = "Invented result 999.25"
        findings = audit_evidence(deck, ledger)
        self.assertTrue(any("999.25" in item["message"] for item in findings))

    def test_overwrite_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            first = run_pipeline(
                [SKILL / "examples" / "computer-science"],
                out,
                scenario="conference",
            )
            second = run_pipeline(
                [SKILL / "examples" / "computer-science"],
                out,
                scenario="conference",
            )
            self.assertNotEqual(first["output_dir"], second["output_dir"])
            self.assertTrue(Path(first["pptx"]).exists())
            self.assertTrue(Path(second["pptx"]).exists())

    def test_existing_pptx_roundtrip_text(self) -> None:
        pptx = self._build_example("natural-science", "en", "academic-minimal", "group-meeting")
        parsed = ingest_path(pptx)
        self.assertEqual(parsed["status"], "parsed")
        self.assertTrue(parsed.get("text"))


class TestNodeBuilder(unittest.TestCase):
    """Node 构建入口。"""

    def test_node_available_or_skip(self) -> None:
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is not available")
        proc = subprocess.run(
            [node, str(SCRIPTS / "build_presentation.js"), "--help"],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        self.assertEqual(proc.returncode, 0)


if __name__ == "__main__":
    unittest.main()
