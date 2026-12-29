#!/usr/bin/env python3
"""End-to-end research-presentation pipeline."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPTS.parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from rp_lib.common import allocate_output_dir, read_json, which_tool, write_json, write_text  # noqa: E402
from rp_lib.errors import ResearchPresentationError  # noqa: E402
from rp_lib.evidence import extract_evidence_ledger  # noqa: E402
from rp_lib.ingest import ingest_many  # noqa: E402
from rp_lib.planning import build_ghost_deck, detect_scenario, structural_check  # noqa: E402
from rp_lib.qa import (  # noqa: E402
    audit_content,
    audit_evidence,
    audit_layout_json,
    audit_structure,
    autofix_presentation,
    human_review_items,
    inspect_pptx,
)
from rp_lib.schema import assert_valid  # noqa: E402
from create_contact_sheet import build_contact_sheet  # noqa: E402
from render_presentation import render_pptx  # noqa: E402


def _node_bin() -> str:
    """定位 Node.js。

    Returns:
        node 可执行路径。

    Raises:
        ResearchPresentationError: Node 不可用。
    """
    found = which_tool(["node"])
    if not found:
        raise ResearchPresentationError(
            "Node.js 18+ is required to build PPTX files.",
            code="NODE_MISSING",
        )
    return found


def _build_pptx(presentation_path: Path, pptx_path: Path) -> dict:
    """调用 Node 渲染器生成 PPTX。

    Args:
        presentation_path: presentation JSON。
        pptx_path: 输出 PPTX。

    Returns:
        构建报告。

    Raises:
        ResearchPresentationError: 构建失败。
    """
    node = _node_bin()
    script = SCRIPTS / "build_presentation.js"
    try:
        proc = subprocess.run(
            [node, str(script), "--input", str(presentation_path), "--output", str(pptx_path)],
            capture_output=True,
            timeout=60,
            check=False,
            cwd=str(SKILL_ROOT),
        )
    except subprocess.TimeoutExpired as exc:
        raise ResearchPresentationError("PPTX build timed out", code="BUILD_TIMEOUT") from exc
    except OSError as exc:
        raise ResearchPresentationError(
            "PPTX build failed to start",
            code="BUILD_START_FAILED",
            details={"error": str(exc)},
        ) from exc
    stdout = proc.stdout.decode("utf-8", errors="replace")
    stderr = proc.stderr.decode("utf-8", errors="replace")
    if proc.returncode != 0:
        raise ResearchPresentationError(
            "PPTX build failed",
            code="BUILD_FAILED",
            details={"stdout": stdout[-2000:], "stderr": stderr[-2000:]},
        )
    try:
        return json.loads(stdout)
    except json.JSONDecodeError:
        return {"status": "ok", "raw": stdout}


def _outline_markdown(presentation: dict) -> str:
    """生成幻灯片大纲。

    Args:
        presentation: 演示文稿 JSON。

    Returns:
        Markdown 文本。
    """
    meta = presentation.get("metadata") or {}
    lines = [
        f"# {meta.get('title', 'Research presentation')}",
        "",
        f"- Scenario: `{meta.get('presentation_type')}`",
        f"- Inferred default: {meta.get('default_scenario_inferred')}",
        f"- Theme: `{meta.get('theme')}`",
        f"- Language: `{meta.get('language')}`",
        "",
    ]
    for slide in presentation.get("slides") or []:
        flag = "hidden backup" if slide.get("hidden") else "visible"
        lines.append(f"## {slide.get('slide_id')} · {slide.get('title')} ({flag})")
        lines.append(f"- Takeaway: {slide.get('takeaway')}")
        lines.append(f"- Layout: `{slide.get('layout')}`")
        lines.append(f"- Evidence: {', '.join(slide.get('evidence_ids') or []) or 'none'}")
        lines.append("")
    return "\n".join(lines)


def _notes_markdown(presentation: dict) -> str:
    """导出演讲者备注文本副本。备注同时写入 PPTX。

    Args:
        presentation: 演示文稿 JSON。

    Returns:
        Markdown 文本。
    """
    lines = ["# Speaker notes", ""]
    for slide in presentation.get("slides") or []:
        notes = slide.get("speaker_notes") or {}
        lines.append(f"## {slide.get('slide_id')} · {slide.get('title')}")
        if isinstance(notes, dict):
            for key in (
                "goal",
                "script",
                "caveats",
                "sources",
                "emphasize",
                "transition_prev",
                "transition_next",
            ):
                lines.append(f"- {key}: {notes.get(key, '')}")
        else:
            lines.append(str(notes))
        lines.append("")
    return "\n".join(lines)


def run_pipeline(
    inputs: list[Path],
    out_dir: Path,
    scenario: str | None = None,
    language: str = "en",
    theme: str = "academic-minimal",
    duration: float = 15,
    request_text: str = "",
    presentation_json: Path | None = None,
) -> dict:
    """执行摄取、证据、规划、生成、QA 与交付。

    Args:
        inputs: 输入文件或目录。
        out_dir: 请求的输出目录；若已存在会分配新版本目录。
        scenario: 可选场景。
        language: 语言。
        theme: 主题。
        duration: 时长（分钟）。
        request_text: 用户请求原文，用于场景推断。
        presentation_json: 可选的现成 presentation JSON。

    Returns:
        交付清单。

    Raises:
        ResearchPresentationError: 关键步骤失败。
    """
    actual_out = allocate_output_dir(out_dir)
    asset_dir = actual_out / "assets"
    ingest_result = ingest_many(inputs, asset_dir)
    write_json(actual_out / "source.json", ingest_result)
    if ingest_result.get("parsed_count", 0) == 0:
        raise ResearchPresentationError(
            "No input file could be parsed.",
            code="INGEST_FAILED",
            details=ingest_result,
        )

    ledger = extract_evidence_ledger(ingest_result)
    evidence_schema = read_json(SKILL_ROOT / "schemas" / "evidence.schema.json")
    assert_valid(ledger, evidence_schema)
    write_json(actual_out / "evidence_ledger.json", ledger)

    if presentation_json:
        presentation = read_json(presentation_json)
        inferred = False
        detected = presentation.get("metadata", {}).get("presentation_type", "group-meeting")
    else:
        blob = request_text + " " + json.dumps(ingest_result, ensure_ascii=False)[:3000]
        detected, inferred = detect_scenario(blob, scenario)
        presentation = build_ghost_deck(
            ingest_result,
            ledger,
            detected,
            inferred,
            language=language,
            theme=theme,
            duration_minutes=duration,
        )

    presentation_schema = read_json(SKILL_ROOT / "schemas" / "presentation.schema.json")
    assert_valid(presentation, presentation_schema)
    structure = structural_check(presentation)
    if structure:
        raise ResearchPresentationError(
            "Ghost deck failed structural check",
            code="STRUCTURE_FAILED",
            details={"findings": structure},
        )

    qa_rounds = []
    current = presentation
    for round_index in range(0, 3):
        findings = {
            "L1": audit_content(current),
            "L2": audit_evidence(current, ledger),
            "L3": audit_structure(current),
            "L4_estimate": audit_layout_json(current),
        }
        blocking = [
            item
            for layer in ("L1", "L3", "L4_estimate")
            for item in findings[layer]
            if item.get("severity") in {"Critical", "Major"}
        ]
        qa_rounds.append({"round": round_index, "findings": findings, "blocking": blocking})
        if not blocking or round_index == 2:
            break
        current = autofix_presentation(current, round_index + 1)
        assert_valid(current, presentation_schema)

    write_json(actual_out / "presentation.json", current)
    write_text(actual_out / "slide_outline.md", _outline_markdown(current))
    write_text(actual_out / "speaker_notes.md", _notes_markdown(current))

    pptx_path = actual_out / "presentation.pptx"
    build_report = _build_pptx(actual_out / "presentation.json", pptx_path)
    pptx_info = inspect_pptx(pptx_path)
    render_dir = actual_out / "render"
    render_report = render_pptx(pptx_path, render_dir)
    visual_executed = render_report.get("status") == "rendered_pdf"
    contact = build_contact_sheet(current, actual_out)

    qa_report = {
        "pptx_generated": True,
        "qa_pass_claimed": False,
        "reason": "PPTX generation is not a QA pass. Unexecuted visual checks stay unexecuted.",
        "rounds": qa_rounds,
        "autofix_rounds_used": min(2, max(0, len(qa_rounds) - 1)),
        "pptx_structure": pptx_info,
        "render": render_report,
        "visual_qa": "executed" if visual_executed else "not_executed",
        "L5_human_review": human_review_items(current, visual_executed),
        "unresolved": qa_rounds[-1]["blocking"] if qa_rounds else [],
    }
    write_json(actual_out / "qa_report.json", qa_report)

    delivery = {
        "output_dir": str(actual_out),
        "pptx": str(pptx_path),
        "outline": str(actual_out / "slide_outline.md"),
        "speaker_notes": str(actual_out / "speaker_notes.md"),
        "evidence_ledger": str(actual_out / "evidence_ledger.json"),
        "qa_report": str(actual_out / "qa_report.json"),
        "contact_sheet": contact,
        "source_json": str(actual_out / "source.json"),
        "pdf_preview": render_report.get("pdf"),
        "scenario": detected,
        "scenario_inferred": inferred,
        "build": build_report,
        "notes_in_pptx": pptx_info.get("notes_count", 0) > 0,
        "hidden_slides_in_pptx": pptx_info.get("hidden_slides", []),
    }
    write_json(actual_out / "delivery.json", delivery)
    return delivery


def main(argv: list[str] | None = None) -> int:
    """命令行入口。

    Args:
        argv: 参数列表。

    Returns:
        进程退出码。
    """
    parser = argparse.ArgumentParser(description="Run research-presentation pipeline")
    parser.add_argument("--input", nargs="+", required=True, type=Path)
    parser.add_argument("--outdir", required=True, type=Path)
    parser.add_argument("--scenario", default=None)
    parser.add_argument("--language", default="en", choices=["zh", "en", "zh-en"])
    parser.add_argument("--theme", default="academic-minimal")
    parser.add_argument("--duration", type=float, default=15)
    parser.add_argument("--request-text", default="")
    parser.add_argument("--presentation", type=Path, default=None)
    args = parser.parse_args(argv)
    try:
        delivery = run_pipeline(
            args.input,
            args.outdir,
            scenario=args.scenario,
            language=args.language,
            theme=args.theme,
            duration=args.duration,
            request_text=args.request_text,
            presentation_json=args.presentation,
        )
    except ResearchPresentationError as exc:
        print(json.dumps(exc.to_dict(), ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(delivery, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
