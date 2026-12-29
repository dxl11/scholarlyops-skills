"""Stdlib PDF ingestion: text, images, and native/scanned/mixed classification."""

from __future__ import annotations

import re
import zlib
from pathlib import Path

from .common import which_tool
from .errors import ResearchPresentationError

STREAM_RE = re.compile(rb"stream\r?\n(.*?)\r?\nendstream", re.S)
TJ_RE = re.compile(rb"\((?:\\.|[^\\)])*\)\s*Tj")
TJ_ARRAY_RE = re.compile(rb"\[(.*?)\]\s*TJ", re.S)
STRING_RE = re.compile(rb"\((?:\\.|[^\\)])*\)")
PAGE_RE = re.compile(rb"/Type\s*/Page(?!s)")


def _unescape_pdf_string(raw: bytes) -> str:
    """解码 PDF 字面字符串。

    Args:
        raw: 含括号的 PDF 字符串字节。

    Returns:
        解码后的文本。
    """
    inner = raw[1:-1]
    out = bytearray()
    i = 0
    while i < len(inner):
        if inner[i] == 0x5C and i + 1 < len(inner):
            nxt = inner[i + 1]
            mapping = {0x6E: 10, 0x72: 13, 0x74: 9, 0x62: 8, 0x66: 12}
            if nxt in mapping:
                out.append(mapping[nxt])
                i += 2
                continue
            if nxt in (0x28, 0x29, 0x5C):
                out.append(nxt)
                i += 2
                continue
            if 48 <= nxt <= 55:
                octal = bytes([nxt])
                i += 2
                for _ in range(2):
                    if i < len(inner) and 48 <= inner[i] <= 55:
                        octal += bytes([inner[i]])
                        i += 1
                    else:
                        break
                out.append(int(octal, 8) & 0xFF)
                continue
            out.append(nxt)
            i += 2
            continue
        out.append(inner[i])
        i += 1
    for encoding in ("utf-8", "latin-1"):
        try:
            return out.decode(encoding)
        except UnicodeDecodeError:
            continue
    return out.decode("latin-1", errors="replace")


def _inflate(payload: bytes) -> bytes:
    """尝试 zlib 解压；失败则返回原文。

    Args:
        payload: 流字节。

    Returns:
        解压后或原始字节。
    """
    for wbits in (zlib.MAX_WBITS, -zlib.MAX_WBITS):
        try:
            return zlib.decompress(payload, wbits)
        except zlib.error:
            continue
    return payload


def _extract_text_from_content(content: bytes) -> str:
    """从内容流提取可见文本。

    Args:
        content: 已解码内容流。

    Returns:
        拼接文本。
    """
    parts: list[str] = []
    for match in TJ_RE.finditer(content):
        token = match.group(0)
        string_match = STRING_RE.search(token)
        if string_match:
            parts.append(_unescape_pdf_string(string_match.group(0)))
    for match in TJ_ARRAY_RE.finditer(content):
        for string_match in STRING_RE.finditer(match.group(1)):
            parts.append(_unescape_pdf_string(string_match.group(0)))
    return "\n".join(p for p in parts if p.strip())


def _extract_jpegs(data: bytes) -> list[bytes]:
    """从 PDF 字节中提取 JPEG 图像。

    Args:
        data: PDF 全文。

    Returns:
        JPEG 字节列表。
    """
    images: list[bytes] = []
    start = 0
    while True:
        soi = data.find(b"\xff\xd8\xff", start)
        if soi < 0:
            break
        eoi = data.find(b"\xff\xd9", soi + 3)
        if eoi < 0:
            break
        blob = data[soi : eoi + 2]
        if len(blob) > 20:
            images.append(blob)
        start = eoi + 2
    return images


def _extract_pngs(data: bytes) -> list[bytes]:
    """从 PDF 字节中提取 PNG 图像。

    Args:
        data: PDF 全文。

    Returns:
        PNG 字节列表。
    """
    images: list[bytes] = []
    start = 0
    signature = b"\x89PNG\r\n\x1a\n"
    while True:
        soi = data.find(signature, start)
        if soi < 0:
            break
        iend = data.find(b"IEND", soi)
        if iend < 0:
            break
        blob = data[soi : iend + 8]
        images.append(blob)
        start = iend + 8
    return images


def _ocr_images(image_paths: list[Path]) -> tuple[str, str]:
    """在可用时对扫描图像执行 OCR。

    Args:
        image_paths: 已提取图像路径。

    Returns:
        (文本, 状态说明)。状态为 ok / ocr_unavailable / ocr_failed。
    """
    tesseract = which_tool(["tesseract"])
    if not tesseract:
        return "", "ocr_unavailable"
    import subprocess

    texts: list[str] = []
    for image in image_paths:
        try:
            proc = subprocess.run(
                [tesseract, str(image), "stdout"],
                capture_output=True,
                timeout=30,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            return "", f"ocr_failed:{exc}"
        if proc.returncode != 0:
            return "", "ocr_failed"
        texts.append(proc.stdout.decode("utf-8", errors="replace"))
    return "\n".join(texts).strip(), "ok"


def extract_pdf(path: Path, asset_dir: Path | None = None) -> dict:
    """解析 PDF 并区分原生文本、扫描与混合文档。

    Args:
        path: PDF 路径。
        asset_dir: 可选图像输出目录。

    Returns:
        含 status、pdf_kind、text、images、pages 的字典。

    Raises:
        ResearchPresentationError: 文件无法读取或不是 PDF。
    """
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise ResearchPresentationError(
            f"Cannot read PDF: {path}",
            code="PDF_READ_FAILED",
            details={"error": str(exc)},
        ) from exc
    if not data.startswith(b"%PDF"):
        raise ResearchPresentationError(
            f"Not a PDF file: {path}",
            code="PDF_INVALID",
        )

    texts: list[str] = []
    for match in STREAM_RE.finditer(data):
        inflated = _inflate(match.group(1))
        extracted = _extract_text_from_content(inflated)
        if extracted:
            texts.append(extracted)
        elif inflated is match.group(1):
            extracted = _extract_text_from_content(match.group(1))
            if extracted:
                texts.append(extracted)

    # Also scan uncompressed file body for simple generators.
    body_text = _extract_text_from_content(data)
    if body_text and body_text not in texts:
        texts.append(body_text)

    images_bin = _extract_jpegs(data) + _extract_pngs(data)
    image_records: list[dict] = []
    saved_paths: list[Path] = []
    if asset_dir is not None:
        asset_dir.mkdir(parents=True, exist_ok=True)
    for index, blob in enumerate(images_bin, start=1):
        suffix = ".jpg" if blob.startswith(b"\xff\xd8") else ".png"
        record = {
            "figure_id": f"FIG-{index:03d}",
            "origin": "original_figure",
            "bytes": len(blob),
            "suffix": suffix,
        }
        if asset_dir is not None:
            out = asset_dir / f"{path.stem}_fig{index:03d}{suffix}"
            if out.exists():
                record["path"] = str(out)
                record["status"] = "exists_not_overwritten"
            else:
                out.write_bytes(blob)
                record["path"] = str(out)
                saved_paths.append(out)
                record["status"] = "extracted"
        image_records.append(record)

    text = "\n\n".join(texts).strip()
    page_count = len(PAGE_RE.findall(data)) or 1
    has_text = len(text) >= 20
    has_images = bool(images_bin)
    if has_text and has_images and len(text) < 80:
        pdf_kind = "mixed"
    elif has_text:
        pdf_kind = "native"
    elif has_images:
        pdf_kind = "scanned"
    else:
        pdf_kind = "unknown"

    ocr_status = "not_needed"
    if pdf_kind in {"scanned", "unknown"} and not has_text:
        ocr_text, ocr_status = _ocr_images(saved_paths)
        if ocr_status == "ok" and ocr_text:
            text = ocr_text
            has_text = True
        elif ocr_status == "ocr_unavailable":
            return {
                "status": "ocr_unavailable",
                "pdf_kind": pdf_kind,
                "text": "",
                "pages": page_count,
                "images": image_records,
                "ocr_status": ocr_status,
                "message": (
                    "PDF appears scanned or has no extractable text. "
                    "Tesseract is not available, so OCR was not executed."
                ),
            }

    if not has_text and not image_records:
        status = "failed"
        message = "No extractable text or images were found in the PDF."
    elif not has_text:
        status = "partial"
        message = "Images were extracted, but text extraction failed or was empty."
    elif pdf_kind == "mixed":
        status = "partial"
        message = "Mixed PDF: some text was extracted; layout and scanned pages may be incomplete."
    else:
        status = "parsed"
        message = "Native text extraction completed with the stdlib parser."

    return {
        "status": status,
        "pdf_kind": pdf_kind,
        "text": text,
        "pages": page_count,
        "images": image_records,
        "ocr_status": ocr_status,
        "message": message,
        "parser": "stdlib-content-stream",
        "limitations": [
            "Complex CID fonts, multi-column reading order, and vector figures may be incomplete.",
            "This parser does not claim full academic PDF layout reconstruction.",
        ],
    }
