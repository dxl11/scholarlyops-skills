"""Scenario detection, ghost-deck planning, and structural checks."""

from __future__ import annotations

import re
from typing import Any

SCENARIO_KEYWORDS = {
    "journal-club": [
        "journal club",
        "文献汇报",
        "文献阅读",
        "critical appraisal",
        "paper club",
    ],
    "group-meeting": ["group meeting", "组会", "lab meeting", "课题组"],
    "conference": ["conference", "会议报告", "oral presentation", "poster talk"],
    "proposal": ["proposal", "开题", "开题报告", "thesis proposal"],
    "progress": ["progress", "进展汇报", "中期", "progress report"],
    "thesis-defense": ["defense", "答辩", "thesis defense", "学位论文答辩"],
    "grant": ["grant", "基金", "项目申请", "nsfc", "申请汇报"],
}

SCENARIO_LAYOUTS = {
    "journal-club": [
        ("title", "title"),
        ("section-divider", "Paper identity"),
        ("research-background", "Why this paper matters"),
        ("research-question", "Question and design"),
        ("study-design", "Study design and appraisal"),
        ("results-chart", "Primary result"),
        ("figure-analysis", "Key figure"),
        ("discussion", "Critical appraisal"),
        ("limitations", "Limitations and bias"),
        ("conclusion", "Take-home for the club"),
        ("references", "References"),
        ("qa", "Discussion"),
    ],
    "group-meeting": [
        ("title", "title"),
        ("research-background", "Where the project stands"),
        ("workflow", "This week's work"),
        ("results-table", "New results"),
        ("results-chart", "Result figure"),
        ("discussion", "Interpretation"),
        ("limitations", "Open issues"),
        ("conclusion", "Next actions"),
        ("qa", "Questions"),
    ],
    "conference": [
        ("title", "title"),
        ("research-gap", "The gap"),
        ("research-question", "Question"),
        ("methodology", "Approach"),
        ("results-chart", "Main finding"),
        ("figure-analysis", "Key figure"),
        ("conclusion", "Contribution"),
        ("references", "Selected references"),
        ("qa", "Q&A"),
    ],
    "proposal": [
        ("title", "title"),
        ("research-background", "Background"),
        ("research-gap", "Gap"),
        ("research-question", "Aims and hypotheses"),
        ("study-design", "Design"),
        ("methodology", "Methods"),
        ("workflow", "Timeline"),
        ("limitations", "Risks"),
        ("conclusion", "Expected contribution"),
        ("qa", "Questions"),
    ],
    "progress": [
        ("title", "title"),
        ("section-divider", "Progress"),
        ("research-question", "Aims recap"),
        ("results-chart", "Completed results"),
        ("results-table", "Numbers"),
        ("discussion", "What the results support"),
        ("limitations", "Deviations and limits"),
        ("workflow", "Remaining work"),
        ("conclusion", "Next milestone"),
        ("qa", "Questions"),
    ],
    "thesis-defense": [
        ("title", "title"),
        ("research-background", "Background"),
        ("research-gap", "Gap and question"),
        ("methodology", "Methods"),
        ("results-chart", "Chapter results"),
        ("results-table", "Supporting table"),
        ("discussion", "Discussion"),
        ("limitations", "Limitations"),
        ("conclusion", "Contributions"),
        ("references", "References"),
        ("qa", "Defense questions"),
    ],
    "grant": [
        ("title", "title"),
        ("research-gap", "Unmet need"),
        ("research-question", "Hypothesis and aims"),
        ("study-design", "Innovation and design"),
        ("methodology", "Feasibility"),
        ("workflow", "Work packages"),
        ("results-chart", "Preliminary data"),
        ("limitations", "Risks and alternatives"),
        ("conclusion", "Expected impact"),
        ("qa", "Questions"),
    ],
}

BACKUP_SLIDES = [
    ("results-table", "Backup: full statistics"),
    ("methodology", "Backup: detailed methods"),
    ("limitations", "Backup: additional limitations"),
    ("qa", "Backup: anticipated questions"),
]


def detect_scenario(text: str, explicit: str | None = None) -> tuple[str, bool]:
    """判断演示场景。

    Args:
        text: 用户请求与材料摘要。
        explicit: 用户明确指定的场景。

    Returns:
        (场景标识, 是否由系统推断)。
    """
    if explicit:
        key = explicit.strip().lower().replace("_", "-")
        aliases = {
            "journal": "journal-club",
            "jc": "journal-club",
            "group": "group-meeting",
            "lab-meeting": "group-meeting",
            "defense": "thesis-defense",
            "thesis": "thesis-defense",
        }
        key = aliases.get(key, key)
        if key in SCENARIO_LAYOUTS:
            return key, False
    lowered = text.lower()
    scores = {
        name: sum(1 for word in words if word in lowered)
        for name, words in SCENARIO_KEYWORDS.items()
    }
    best = max(scores, key=scores.get)
    if scores[best] == 0:
        return "group-meeting", True
    return best, True


def _first_claim(ledger: dict) -> str:
    """取第一条主张文本。

    Args:
        ledger: 证据台账。

    Returns:
        主张或占位说明。
    """
    claims = ledger.get("claims") or []
    if claims:
        return claims[0].get("text", "")[:180]
    return "Source materials did not yield a numbered claim; do not invent one."


def _notes(goal: str, script: str, sources: str, language: str) -> dict:
    """构造演讲者备注。

    Args:
        goal: 本页目标。
        script: 讲稿。
        sources: 来源说明。
        language: zh / en / zh-en。

    Returns:
        speaker_notes 对象。
    """
    if language == "zh":
        return {
            "goal": goal,
            "script": script,
            "caveats": "保留原文限定；相关不等于因果；作者解释不等于客观事实。",
            "sources": sources,
            "emphasize": "只陈述证据台账中已定位的内容。",
            "transition_prev": "承接上一页已建立的问题或证据。",
            "transition_next": "下一页继续给出证据或边界。",
        }
    return {
        "goal": goal,
        "script": script,
        "caveats": "Keep hedges. Association is not causation. Author interpretation is not a verified fact.",
        "sources": sources,
        "emphasize": "State only what the evidence ledger located in the source.",
        "transition_prev": "Continue from the previous slide's question or evidence.",
        "transition_next": "The next slide adds evidence or limits.",
    }


def _chart_from_tables(ingest_result: dict) -> dict | None:
    """若表格含数值列，生成柱状图数据。

    Args:
        ingest_result: 解析结果。

    Returns:
        chart 对象或 None。不从图片估数。
    """
    for source in ingest_result.get("sources", []):
        for table in source.get("tables") or []:
            headers = table.get("headers") or []
            rows = table.get("rows") or []
            if len(headers) < 2 or not rows:
                continue
            categories = []
            values = []
            ok = True
            for row in rows[:8]:
                if len(row) < 2:
                    ok = False
                    break
                try:
                    values.append(float(str(row[1]).replace("%", "")))
                except ValueError:
                    ok = False
                    break
                categories.append(str(row[0]))
            if ok and values:
                return {
                    "chart_type": "bar",
                    "origin": "newly_generated_figure",
                    "title": headers[1],
                    "categories": categories,
                    "series": [{"name": headers[1], "values": values}],
                    "note": "Chart rebuilt from source table values; not digitized from a picture.",
                }
    return None


def build_ghost_deck(
    ingest_result: dict,
    ledger: dict,
    scenario: str,
    inferred: bool,
    language: str = "en",
    theme: str = "academic-minimal",
    duration_minutes: float = 15,
    title: str | None = None,
) -> dict:
    """生成逐页文字版 Ghost Deck。

    Args:
        ingest_result: 解析结果。
        ledger: 证据台账。
        scenario: 场景。
        inferred: 是否默认推断。
        language: 语言。
        theme: 主题。
        duration_minutes: 时长。
        title: 可选标题。

    Returns:
        presentation JSON。
    """
    combined = " ".join(
        (source.get("text") or "")[:400] for source in ingest_result.get("sources", [])
    )
    deck_title = title or (combined.splitlines()[0][:80] if combined.strip() else "Research presentation")
    layouts = SCENARIO_LAYOUTS[scenario]
    chart = _chart_from_tables(ingest_result)
    first_table = None
    first_image = None
    for source in ingest_result.get("sources", []):
        if not first_table and source.get("tables"):
            first_table = source["tables"][0]
        if not first_image and source.get("images"):
            first_image = source["images"][0]
    evidence_ids = [item["evidence_id"] for item in (ledger.get("evidence") or [])[:6]]
    source_ids = [item["source_id"] for item in (ledger.get("sources") or [])]
    claim = _first_claim(ledger)
    slides: list[dict[str, Any]] = []

    def add_slide(layout: str, heading: str, hidden: bool = False) -> None:
        slide_id = f"SLD-{len(slides) + 1:03d}"
        takeaway = claim if layout not in {"title", "qa", "references"} else heading
        key_content = [claim] if claim else [heading]
        slide: dict[str, Any] = {
            "slide_id": slide_id,
            "title": deck_title if layout == "title" else heading,
            "takeaway": takeaway[:180],
            "objective": heading,
            "layout": layout,
            "hidden": hidden,
            "key_content": key_content,
            "text_blocks": [{"text": item, "role": "bullet"} for item in key_content],
            "charts": [],
            "tables": [],
            "images": [],
            "diagrams": [],
            "formulas": [],
            "evidence_ids": evidence_ids if layout not in {"title", "qa"} else [],
            "source_refs": source_ids,
            "speaker_notes": _notes(
                heading,
                f"{heading}. {claim}",
                ", ".join(source_ids) or "No source id",
                language,
            ),
        }
        if layout == "results-chart" and chart:
            slide["charts"] = [chart]
        if layout == "results-table" and first_table:
            slide["tables"] = [
                {
                    "headers": first_table.get("headers", []),
                    "rows": first_table.get("rows", [])[:8],
                    "caption": first_table.get("table_id", ""),
                }
            ]
        if layout in {"figure-analysis", "image-comparison"} and first_image and first_image.get("path"):
            slide["images"] = [
                {
                    "path": first_image["path"],
                    "origin": first_image.get("origin", "original_figure"),
                    "caption": first_image.get("figure_id", "Original figure"),
                }
            ]
        if layout == "workflow":
            slide["diagrams"] = [
                {
                    "diagram_type": "workflow",
                    "nodes": ["Question", "Design", "Data", "Analysis", "Claim"],
                    "edges": [[0, 1], [1, 2], [2, 3], [3, 4]],
                }
            ]
        if layout == "literature-comparison" and first_table:
            slide["tables"] = [
                {
                    "headers": first_table.get("headers", []),
                    "rows": first_table.get("rows", [])[:6],
                    "caption": "Source comparison table",
                }
            ]
        slides.append(slide)

    for layout, heading in layouts:
        add_slide(layout, heading, hidden=False)
    for layout, heading in BACKUP_SLIDES:
        add_slide(layout, heading, hidden=True)

    return {
        "metadata": {
            "title": deck_title,
            "language": language,
            "audience": scenario,
            "presentation_type": scenario,
            "duration_minutes": duration_minutes,
            "theme": theme,
            "default_scenario_inferred": inferred,
            "synthetic": any(
                "synthetic" in ((s.get("text") or "").lower())
                for s in ingest_result.get("sources", [])
            ),
        },
        "slides": slides,
    }


def structural_check(presentation: dict) -> list[dict]:
    """对 Ghost Deck 做结构检查。

    Args:
        presentation: 演示文稿 JSON。

    Returns:
        问题列表。
    """
    findings: list[dict] = []
    slides = presentation.get("slides") or []
    if not slides:
        findings.append({"code": "NO_SLIDES", "message": "Deck has no slides"})
        return findings
    ids = [slide.get("slide_id") for slide in slides]
    if len(ids) != len(set(ids)):
        findings.append({"code": "DUPLICATE_SLIDE_ID", "message": "Slide IDs are not unique"})
    visible = [slide for slide in slides if not slide.get("hidden")]
    hidden = [slide for slide in slides if slide.get("hidden")]
    if not visible:
        findings.append({"code": "NO_VISIBLE_SLIDES", "message": "All slides are hidden"})
    if visible and visible[0].get("layout") != "title":
        findings.append({"code": "MISSING_TITLE", "message": "First visible slide should use title layout"})
    for slide in slides:
        if not slide.get("speaker_notes"):
            findings.append(
                {
                    "code": "MISSING_NOTES",
                    "message": f"{slide.get('slide_id')} has no speaker notes",
                }
            )
        if slide.get("layout") not in {
            "title",
            "section-divider",
            "qa",
            "references",
        } and not slide.get("takeaway"):
            findings.append(
                {
                    "code": "MISSING_TAKEAWAY",
                    "message": f"{slide.get('slide_id')} has no takeaway",
                }
            )
    if hidden and any(not slide.get("hidden") for slide in slides[-len(hidden) :]):
        findings.append(
            {
                "code": "HIDDEN_MIXED",
                "message": "Hidden backup slides should be grouped after visible slides",
            }
        )
    titles = [slide.get("title") for slide in visible]
    if len(titles) != len(set(titles)) and len(visible) > 3:
        findings.append(
            {
                "code": "REPEATED_TITLES",
                "message": "Visible slides contain repeated titles",
            }
        )
    return findings
