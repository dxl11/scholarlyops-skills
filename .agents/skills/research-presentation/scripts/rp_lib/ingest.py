"""Unified source ingestion for research-presentation."""

from __future__ import annotations

from pathlib import Path

from .errors import ResearchPresentationError
from .office_extract import (
    extract_csv,
    extract_docx,
    extract_image,
    extract_pptx,
    extract_text_file,
    extract_xlsx,
)
from .pdf_extract import extract_pdf

SUPPORTED = {
    ".pdf",
    ".docx",
    ".md",
    ".markdown",
    ".txt",
    ".xlsx",
    ".csv",
    ".png",
    ".jpg",
    ".jpeg",
    ".svg",
    ".pptx",
}


def ingest_path(path: Path, asset_dir: Path | None = None) -> dict:
    """解析单个科研材料文件。

    Args:
        path: 输入路径。
        asset_dir: 可选资源输出目录。

    Returns:
        带来源元数据的解析结果。失败时 status 为 failed，不假装成功。

    Raises:
        ResearchPresentationError: 路径不存在。
    """
    if not path.exists():
        raise ResearchPresentationError(
            f"Input does not exist: {path}",
            code="INPUT_MISSING",
        )
    suffix = path.suffix.lower()
    record = {
        "path": str(path),
        "name": path.name,
        "media_type": suffix.lstrip("."),
        "pdf_kind": "not_pdf",
    }
    if suffix not in SUPPORTED:
        record.update(
            {
                "status": "failed",
                "text": "",
                "tables": [],
                "images": [],
                "message": f"Unsupported file type: {suffix}",
            }
        )
        return record
    try:
        if suffix == ".pdf":
            parsed = extract_pdf(path, asset_dir)
            record["pdf_kind"] = parsed.get("pdf_kind", "unknown")
        elif suffix == ".docx":
            parsed = extract_docx(path, asset_dir)
        elif suffix == ".xlsx":
            parsed = extract_xlsx(path)
        elif suffix == ".csv":
            parsed = extract_csv(path)
        elif suffix in {".md", ".markdown", ".txt"}:
            parsed = extract_text_file(path)
        elif suffix == ".pptx":
            parsed = extract_pptx(path)
        else:
            parsed = extract_image(path)
    except ResearchPresentationError as exc:
        record.update(
            {
                "status": "failed",
                "text": "",
                "tables": [],
                "images": [],
                "message": exc.message,
                "error": exc.to_dict(),
            }
        )
        return record
    record.update(parsed)
    return record


def ingest_many(paths: list[Path], asset_dir: Path | None = None) -> dict:
    """解析多个输入文件或目录。

    Args:
        paths: 文件或目录列表。
        asset_dir: 可选资源目录。

    Returns:
        含 sources 列表的汇总结果。
    """
    files: list[Path] = []
    for path in paths:
        if path.is_dir():
            for child in sorted(path.rglob("*")):
                if child.is_file() and child.suffix.lower() in SUPPORTED:
                    files.append(child)
        else:
            files.append(path)
    sources = []
    for index, file_path in enumerate(files, start=1):
        item = ingest_path(file_path, asset_dir)
        item["source_id"] = f"SRC-{index:03d}"
        sources.append(item)
    failed = [s for s in sources if s.get("status") == "failed"]
    return {
        "sources": sources,
        "failed_count": len(failed),
        "parsed_count": len(sources) - len(failed),
    }
