"""Five-layer QA helpers for research presentations."""

from __future__ import annotations

import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from .errors import ResearchPresentationError

NS_A = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
NS_P = {"p": "http://schemas.openxmlformats.org/presentationml/2006/main"}
NUMBER_RE = re.compile(r"\d+(?:\.\d+)?")


def _finding(audit_id: str, layer: str, severity: str, message: str, slide_id: str = "") -> dict:
    """构造一条审计发现。

    Args:
        audit_id: AUD 编号。
        layer: L1-L5。
        severity: 严重程度。
        message: 说明。
        slide_id: 可选幻灯片 ID。

    Returns:
        发现字典。
    """
    return {
        "audit_id": audit_id,
        "layer": layer,
        "severity": severity,
        "message": message,
        "slide_id": slide_id,
    }


def audit_content(presentation: dict) -> list[dict]:
    """L1 内容 QA。

    Args:
        presentation: 演示文稿 JSON。

    Returns:
        发现列表。拼写检查仅为启发式，不是完整语法引擎。
    """
    findings: list[dict] = []
    n = 1
    titles = []
    for slide in presentation.get("slides") or []:
        title = (slide.get("title") or "").strip()
        takeaway = (slide.get("takeaway") or "").strip()
        titles.append(title)
        if title and takeaway and title == takeaway and slide.get("layout") not in {"title", "qa"}:
            findings.append(
                _finding(
                    f"AUD-{n:03d}",
                    "L1",
                    "Minor",
                    "Title and takeaway are identical; consider a conclusion-style title.",
                    slide.get("slide_id", ""),
                )
            )
            n += 1
        body = " ".join(slide.get("key_content") or [])
        if len(body) > 700:
            findings.append(
                _finding(
                    f"AUD-{n:03d}",
                    "L1",
                    "Major",
                    "Slide text is dense and may overflow or bury the takeaway.",
                    slide.get("slide_id", ""),
                )
            )
            n += 1
        if not title:
            findings.append(
                _finding(
                    f"AUD-{n:03d}",
                    "L1",
                    "Major",
                    "Slide title is missing.",
                    slide.get("slide_id", ""),
                )
            )
            n += 1
    visible_titles = [
        slide.get("title")
        for slide in presentation.get("slides") or []
        if not slide.get("hidden")
    ]
    if len(visible_titles) != len(set(visible_titles)):
        findings.append(
            _finding(f"AUD-{n:03d}", "L1", "Minor", "Repeated visible slide titles detected.")
        )
    return findings


def audit_evidence(presentation: dict, ledger: dict) -> list[dict]:
    """L2 科学证据 QA。

    Args:
        presentation: 演示文稿 JSON。
        ledger: 证据台账。

    Returns:
        发现列表。定位成功不等于独立验证。
    """
    findings: list[dict] = []
    n = 1
    evidence_ids = {item.get("evidence_id") for item in ledger.get("evidence") or []}
    source_text = " ".join(
        str(item.get("text") or "") + " " + str(item.get("value") or "")
        for item in ledger.get("evidence") or []
    )
    for slide in presentation.get("slides") or []:
        for evidence_id in slide.get("evidence_ids") or []:
            if evidence_id not in evidence_ids:
                findings.append(
                    _finding(
                        f"AUD-{n:03d}",
                        "L2",
                        "Major",
                        f"Slide cites missing evidence id {evidence_id}.",
                        slide.get("slide_id", ""),
                    )
                )
                n += 1
        blob = " ".join(
            [
                slide.get("title") or "",
                slide.get("takeaway") or "",
                " ".join(slide.get("key_content") or []),
            ]
        )
        if re.search(r"\b(prove[sd]?|causes|导致|证明)\b", blob, re.I):
            findings.append(
                _finding(
                    f"AUD-{n:03d}",
                    "L2",
                    "Needs Review",
                    "Causal or proof language detected; confirm the source supports it.",
                    slide.get("slide_id", ""),
                )
            )
            n += 1
        for number in NUMBER_RE.findall(blob):
            if number in {"16", "9"}:
                continue
            if number not in source_text and slide.get("layout") not in {"title", "qa", "section-divider"}:
                findings.append(
                    _finding(
                        f"AUD-{n:03d}",
                        "L2",
                        "Needs Review",
                        f"Number {number} on the slide was not located in the evidence ledger.",
                        slide.get("slide_id", ""),
                    )
                )
                n += 1
                break
        for chart in slide.get("charts") or []:
            if chart.get("origin") == "image_derived" and chart.get("series"):
                findings.append(
                    _finding(
                        f"AUD-{n:03d}",
                        "L2",
                        "Major",
                        "Image-derived chart must not pretend to contain digitized source values.",
                        slide.get("slide_id", ""),
                    )
                )
                n += 1
    return findings


def audit_structure(presentation: dict) -> list[dict]:
    """L3 结构 QA。

    Args:
        presentation: 演示文稿 JSON。

    Returns:
        发现列表。
    """
    findings: list[dict] = []
    n = 1
    slides = presentation.get("slides") or []
    if not slides:
        return [_finding("AUD-001", "L3", "Critical", "Presentation has no slides.")]
    if slides[0].get("layout") != "title":
        findings.append(_finding(f"AUD-{n:03d}", "L3", "Major", "Deck does not start with a title slide."))
        n += 1
    for slide in slides:
        if not slide.get("speaker_notes"):
            findings.append(
                _finding(
                    f"AUD-{n:03d}",
                    "L3",
                    "Major",
                    "Speaker notes missing.",
                    slide.get("slide_id", ""),
                )
            )
            n += 1
        if not slide.get("layout"):
            findings.append(
                _finding(
                    f"AUD-{n:03d}",
                    "L3",
                    "Major",
                    "Layout type missing.",
                    slide.get("slide_id", ""),
                )
            )
            n += 1
        if slide.get("layout") not in {"title", "qa", "section-divider"} and not slide.get("source_refs"):
            findings.append(
                _finding(
                    f"AUD-{n:03d}",
                    "L3",
                    "Minor",
                    "Source mapping missing.",
                    slide.get("slide_id", ""),
                )
            )
            n += 1
    hidden_flags = [bool(slide.get("hidden")) for slide in slides]
    if True in hidden_flags:
        first_hidden = hidden_flags.index(True)
        if any(flag is False for flag in hidden_flags[first_hidden:]):
            findings.append(
                _finding(
                    f"AUD-{n:03d}",
                    "L3",
                    "Major",
                    "A visible slide appears after hidden backup slides.",
                )
            )
    return findings


def audit_layout_json(presentation: dict) -> list[dict]:
    """根据 JSON 内容估计版式溢出风险。

    Args:
        presentation: 演示文稿 JSON。

    Returns:
        发现列表。这不是像素级渲染检查。
    """
    findings: list[dict] = []
    n = 1
    for slide in presentation.get("slides") or []:
        title = slide.get("title") or ""
        if len(title) > 90:
            findings.append(
                _finding(
                    f"AUD-{n:03d}",
                    "L4",
                    "Major",
                    "Title is long enough to risk overflow.",
                    slide.get("slide_id", ""),
                )
            )
            n += 1
        bullets = slide.get("key_content") or []
        if len(bullets) > 6:
            findings.append(
                _finding(
                    f"AUD-{n:03d}",
                    "L4",
                    "Major",
                    "Too many bullets for the layout capacity.",
                    slide.get("slide_id", ""),
                )
            )
            n += 1
        for image in slide.get("images") or []:
            path = Path(image.get("path") or "")
            if image.get("path") and not path.exists():
                findings.append(
                    _finding(
                        f"AUD-{n:03d}",
                        "L4",
                        "Major",
                        f"Image path does not exist: {image.get('path')}",
                        slide.get("slide_id", ""),
                    )
                )
                n += 1
    return findings


def inspect_pptx(pptx_path: Path) -> dict:
    """检查 PPTX 包结构、备注与隐藏页标记。

    Args:
        pptx_path: PPTX 路径。

    Returns:
        结构检查结果。

    Raises:
        ResearchPresentationError: 文件无法作为 PPTX 打开。
    """
    try:
        archive = zipfile.ZipFile(pptx_path, "r")
    except (OSError, zipfile.BadZipFile) as exc:
        raise ResearchPresentationError(
            f"Cannot open PPTX: {pptx_path}",
            code="PPTX_OPEN_FAILED",
            details={"error": str(exc)},
        ) from exc
    with archive:
        names = archive.namelist()
        slides = sorted(name for name in names if re.match(r"ppt/slides/slide\d+\.xml$", name))
        notes = sorted(
            name for name in names if re.match(r"ppt/notesSlides/notesSlide\d+\.xml$", name)
        )
        hidden = []
        texts = []
        for slide_name in slides:
            xml = archive.read(slide_name)
            root = ET.fromstring(xml)
            show = root.get("show")
            if show in {"0", "false"}:
                hidden.append(slide_name)
            bits = [node.text or "" for node in root.findall(".//a:t", NS_A)]
            texts.append(" ".join(bits))
        notes_text = []
        for note_name in notes:
            root = ET.fromstring(archive.read(note_name))
            bits = [node.text or "" for node in root.findall(".//a:t", NS_A)]
            notes_text.append(" ".join(bits))
    return {
        "slide_count": len(slides),
        "notes_count": len(notes),
        "hidden_slides": hidden,
        "slide_texts": texts,
        "notes_texts": notes_text,
        "has_content_types": "[Content_Types].xml" in names,
    }


def autofix_presentation(presentation: dict, round_index: int) -> dict:
    """对可自动处理的溢出做保守修复。

    Args:
        presentation: 演示文稿 JSON。
        round_index: 修复轮次，从 1 起。

    Returns:
        修复后的新对象。不改科学数值。
    """
    import copy

    fixed = copy.deepcopy(presentation)
    for slide in fixed.get("slides") or []:
        title = slide.get("title") or ""
        if len(title) > 90:
            slide["title"] = title[:87] + "..."
        content = list(slide.get("key_content") or [])
        if len(content) > 6:
            overflow = content[6:]
            slide["key_content"] = content[:6]
            notes = slide.get("speaker_notes") or {}
            extra = " Overflow moved to notes: " + " | ".join(overflow)
            notes["script"] = (notes.get("script") or "") + extra
            slide["speaker_notes"] = notes
        if round_index >= 2:
            slide["key_content"] = [item[:220] for item in slide.get("key_content") or []]
    return fixed


def human_review_items(presentation: dict, visual_executed: bool) -> list[dict]:
    """生成 L5 人工确认清单。

    Args:
        presentation: 演示文稿 JSON。
        visual_executed: 是否实际做了视觉渲染检查。

    Returns:
        人工问题列表。主观视觉评价不得写成客观通过。
    """
    items = [
        {
            "audit_id": "AUD-H01",
            "layer": "L5",
            "message": "Confirm that slide claims still match the source after visual editing.",
        },
        {
            "audit_id": "AUD-H02",
            "layer": "L5",
            "message": "Confirm that author interpretation was not rewritten as fact.",
        },
        {
            "audit_id": "AUD-H03",
            "layer": "L5",
            "message": "Confirm figure crops did not remove axes, legends, or uncertainty marks.",
        },
    ]
    if not visual_executed:
        items.append(
            {
                "audit_id": "AUD-H04",
                "layer": "L5",
                "message": "Visual QA was not executed. Do not treat layout estimates as a rendered pass.",
            }
        )
    if any(slide.get("hidden") for slide in presentation.get("slides") or []):
        items.append(
            {
                "audit_id": "AUD-H05",
                "layer": "L5",
                "message": "Review hidden backup slides before Q&A; they are not part of the timed talk.",
            }
        )
    return items
