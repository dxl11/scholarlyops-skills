"""DOCX, XLSX, PPTX, CSV, Markdown, text, and image ingestion."""

from __future__ import annotations

import csv
import io
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from .errors import ResearchPresentationError

NS_W = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
NS_A = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
NS_MAIN = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
NS_REL = {"r": "http://schemas.openxmlformats.org/package/2006/relationships"}


def _read_zip(path: Path) -> zipfile.ZipFile:
    """打开 Office ZIP 容器。

    Args:
        path: 文件路径。

    Returns:
        ZipFile 对象。

    Raises:
        ResearchPresentationError: 无法作为 ZIP 打开。
    """
    try:
        return zipfile.ZipFile(path, "r")
    except (OSError, zipfile.BadZipFile) as exc:
        raise ResearchPresentationError(
            f"Cannot open Office file as ZIP: {path}",
            code="OFFICE_ZIP_FAILED",
            details={"error": str(exc)},
        ) from exc


def extract_docx(path: Path, asset_dir: Path | None = None) -> dict:
    """提取 DOCX 段落、表格与嵌入图片。

    Args:
        path: DOCX 路径。
        asset_dir: 可选图片输出目录。

    Returns:
        解析结果字典。

    Raises:
        ResearchPresentationError: 文件不可读或结构缺失。
    """
    with _read_zip(path) as archive:
        names = set(archive.namelist())
        if "word/document.xml" not in names:
            raise ResearchPresentationError(
                f"DOCX missing word/document.xml: {path}",
                code="DOCX_INVALID",
            )
        try:
            xml = archive.read("word/document.xml")
            root = ET.fromstring(xml)
        except (KeyError, ET.ParseError) as exc:
            raise ResearchPresentationError(
                f"Cannot parse DOCX document.xml: {path}",
                code="DOCX_PARSE_FAILED",
                details={"error": str(exc)},
            ) from exc

        paragraphs: list[str] = []
        for para in root.findall(".//w:p", NS_W):
            texts = [node.text or "" for node in para.findall(".//w:t", NS_W)]
            line = "".join(texts).strip()
            if line:
                paragraphs.append(line)

        tables: list[dict] = []
        for t_index, table in enumerate(root.findall(".//w:tbl", NS_W), start=1):
            rows: list[list[str]] = []
            for row in table.findall("./w:tr", NS_W):
                cells: list[str] = []
                for cell in row.findall("./w:tc", NS_W):
                    cell_text = "".join(
                        node.text or "" for node in cell.findall(".//w:t", NS_W)
                    ).strip()
                    cells.append(cell_text)
                if cells:
                    rows.append(cells)
            if rows:
                headers = rows[0]
                body = rows[1:] if len(rows) > 1 else []
                tables.append(
                    {
                        "table_id": f"TBL-{t_index:03d}",
                        "headers": headers,
                        "rows": body,
                    }
                )

        images: list[dict] = []
        media = [name for name in names if name.startswith("word/media/")]
        if asset_dir is not None:
            asset_dir.mkdir(parents=True, exist_ok=True)
        for index, name in enumerate(sorted(media), start=1):
            blob = archive.read(name)
            suffix = Path(name).suffix or ".bin"
            record = {
                "figure_id": f"FIG-{index:03d}",
                "origin": "original_figure",
                "source_member": name,
                "bytes": len(blob),
            }
            if asset_dir is not None:
                out = asset_dir / f"{path.stem}_{Path(name).name}"
                if not out.exists():
                    out.write_bytes(blob)
                    record["status"] = "extracted"
                else:
                    record["status"] = "exists_not_overwritten"
                record["path"] = str(out)
            images.append(record)

    text = "\n".join(paragraphs)
    status = "parsed" if text or tables or images else "failed"
    return {
        "status": status,
        "text": text,
        "paragraphs": paragraphs,
        "tables": tables,
        "images": images,
        "message": "DOCX parsed" if status == "parsed" else "DOCX contained no extractable content",
    }


def _xlsx_shared_strings(archive: zipfile.ZipFile) -> list[str]:
    """读取 XLSX 共享字符串表。

    Args:
        archive: 已打开的工作簿。

    Returns:
        共享字符串列表。
    """
    if "xl/sharedStrings.xml" not in archive.namelist():
        return []
    root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
    values: list[str] = []
    for si in root.findall("m:si", NS_MAIN):
        texts = [node.text or "" for node in si.findall(".//m:t", NS_MAIN)]
        values.append("".join(texts))
    return values


def extract_xlsx(path: Path) -> dict:
    """提取 XLSX 工作表为表格。

    Args:
        path: XLSX 路径。

    Returns:
        含 tables 与 text 的字典。

    Raises:
        ResearchPresentationError: 文件无法解析。
    """
    with _read_zip(path) as archive:
        names = archive.namelist()
        sheet_names = sorted(
            name for name in names if re.match(r"xl/worksheets/sheet\d+\.xml$", name)
        )
        if not sheet_names:
            raise ResearchPresentationError(
                f"XLSX has no worksheets: {path}",
                code="XLSX_INVALID",
            )
        shared = _xlsx_shared_strings(archive)
        tables: list[dict] = []
        text_lines: list[str] = []
        for s_index, sheet_name in enumerate(sheet_names, start=1):
            try:
                root = ET.fromstring(archive.read(sheet_name))
            except ET.ParseError as exc:
                raise ResearchPresentationError(
                    f"Cannot parse worksheet {sheet_name}",
                    code="XLSX_PARSE_FAILED",
                    details={"error": str(exc)},
                ) from exc
            rows_out: list[list[str]] = []
            for row in root.findall(".//m:sheetData/m:row", NS_MAIN):
                cells: list[str] = []
                for cell in row.findall("m:c", NS_MAIN):
                    value_node = cell.find("m:v", NS_MAIN)
                    inline = cell.find("m:is/m:t", NS_MAIN)
                    raw = ""
                    if inline is not None and inline.text:
                        raw = inline.text
                    elif value_node is not None and value_node.text is not None:
                        raw = value_node.text
                        if cell.get("t") == "s":
                            try:
                                raw = shared[int(raw)]
                            except (ValueError, IndexError):
                                raw = value_node.text
                    cells.append(raw)
                if any(cells):
                    rows_out.append(cells)
                    text_lines.append("\t".join(cells))
            if rows_out:
                tables.append(
                    {
                        "table_id": f"TBL-{s_index:03d}",
                        "headers": rows_out[0],
                        "rows": rows_out[1:],
                        "sheet": sheet_name,
                    }
                )
    status = "parsed" if tables else "failed"
    return {
        "status": status,
        "text": "\n".join(text_lines),
        "tables": tables,
        "images": [],
        "message": "XLSX parsed" if tables else "XLSX contained no rows",
    }


def extract_pptx(path: Path) -> dict:
    """提取已有 PPTX 的幻灯片文本与备注。

    Args:
        path: PPTX 路径。

    Returns:
        解析结果。

    Raises:
        ResearchPresentationError: 文件无法解析。
    """
    with _read_zip(path) as archive:
        slides = sorted(
            name
            for name in archive.namelist()
            if re.match(r"ppt/slides/slide\d+\.xml$", name)
        )
        if not slides:
            raise ResearchPresentationError(
                f"PPTX has no slides: {path}",
                code="PPTX_INVALID",
            )
        texts: list[str] = []
        notes: list[str] = []
        for slide_name in slides:
            root = ET.fromstring(archive.read(slide_name))
            bits = [node.text or "" for node in root.findall(".//a:t", NS_A)]
            texts.append(" ".join(bit for bit in bits if bit).strip())
        for note_name in sorted(
            name
            for name in archive.namelist()
            if re.match(r"ppt/notesSlides/notesSlide\d+\.xml$", name)
        ):
            root = ET.fromstring(archive.read(note_name))
            bits = [node.text or "" for node in root.findall(".//a:t", NS_A)]
            notes.append(" ".join(bit for bit in bits if bit).strip())
    text = "\n".join(texts)
    return {
        "status": "parsed" if text else "partial",
        "text": text,
        "slides": texts,
        "notes": notes,
        "tables": [],
        "images": [],
        "message": "Existing PPTX text extracted",
    }


def extract_csv(path: Path) -> dict:
    """读取 CSV 为表格。

    Args:
        path: CSV 路径。

    Returns:
        解析结果。

    Raises:
        ResearchPresentationError: 文件不可读。
    """
    try:
        raw = path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise ResearchPresentationError(
            f"Cannot read CSV: {path}",
            code="CSV_READ_FAILED",
            details={"error": str(exc)},
        ) from exc
    except UnicodeDecodeError as exc:
        raise ResearchPresentationError(
            f"CSV is not valid UTF-8: {path}",
            code="CSV_ENCODING_FAILED",
            details={"error": str(exc)},
        ) from exc
    reader = csv.reader(io.StringIO(raw))
    rows = [row for row in reader if any(cell.strip() for cell in row)]
    if not rows:
        return {
            "status": "failed",
            "text": "",
            "tables": [],
            "images": [],
            "message": "CSV contained no rows",
        }
    table = {"table_id": "TBL-001", "headers": rows[0], "rows": rows[1:]}
    return {
        "status": "parsed",
        "text": raw,
        "tables": [table],
        "images": [],
        "message": "CSV parsed",
    }


def extract_text_file(path: Path) -> dict:
    """读取 Markdown 或纯文本，并识别 Markdown 表格。

    Args:
        path: 文本路径。

    Returns:
        解析结果。

    Raises:
        ResearchPresentationError: 文件不可读。
    """
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ResearchPresentationError(
            f"Cannot read text file: {path}",
            code="TEXT_READ_FAILED",
            details={"error": str(exc)},
        ) from exc
    except UnicodeDecodeError as exc:
        raise ResearchPresentationError(
            f"Text file is not valid UTF-8: {path}",
            code="TEXT_ENCODING_FAILED",
            details={"error": str(exc)},
        ) from exc
    tables = extract_markdown_tables(text)
    return {
        "status": "parsed" if text.strip() else "failed",
        "text": text,
        "tables": tables,
        "images": [],
        "message": "Text parsed" if text.strip() else "Text file was empty",
    }


def extract_markdown_tables(text: str) -> list[dict]:
    """从 Markdown 文本提取管道表格。

    Args:
        text: Markdown 全文。

    Returns:
        表格列表。
    """
    tables: list[dict] = []
    lines = text.splitlines()
    index = 0
    table_no = 1
    while index < len(lines) - 1:
        header = lines[index].strip()
        divider = lines[index + 1].strip()
        if "|" in header and re.match(r"^\|?\s*:?-{3,}", divider.replace("|", " | ")):
            headers = [cell.strip() for cell in header.strip("|").split("|")]
            rows: list[list[str]] = []
            cursor = index + 2
            while cursor < len(lines) and "|" in lines[cursor]:
                rows.append([cell.strip() for cell in lines[cursor].strip().strip("|").split("|")])
                cursor += 1
            tables.append(
                {"table_id": f"TBL-{table_no:03d}", "headers": headers, "rows": rows}
            )
            table_no += 1
            index = cursor
            continue
        index += 1
    return tables


def extract_image(path: Path) -> dict:
    """登记图像文件；不从像素估计精确数值。

    Args:
        path: 图像路径。

    Returns:
        解析结果。

    Raises:
        ResearchPresentationError: 文件不可读。
    """
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise ResearchPresentationError(
            f"Cannot read image: {path}",
            code="IMAGE_READ_FAILED",
            details={"error": str(exc)},
        ) from exc
    kind = "unknown"
    width = height = None
    if data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) >= 24:
        kind = "png"
        width = int.from_bytes(data[16:20], "big")
        height = int.from_bytes(data[20:24], "big")
    elif data.startswith(b"\xff\xd8"):
        kind = "jpeg"
    elif data.lstrip().startswith(b"<svg") or b"<svg" in data[:200].lower():
        kind = "svg"
    else:
        return {
            "status": "failed",
            "text": "",
            "tables": [],
            "images": [],
            "message": f"Unrecognized image header: {path.name}",
        }
    return {
        "status": "parsed",
        "text": "",
        "tables": [],
        "images": [
            {
                "figure_id": "FIG-001",
                "path": str(path),
                "origin": "original_figure",
                "kind": kind,
                "width": width,
                "height": height,
                "note": "Numeric values must not be estimated from pixels.",
            }
        ],
        "message": "Image registered; no numeric digitization was performed",
        "image_derived": True,
    }
