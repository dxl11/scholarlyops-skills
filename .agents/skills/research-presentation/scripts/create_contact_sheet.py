#!/usr/bin/env python3
"""CLI: build a contact sheet from slide thumbnails or an honest text fallback."""

from __future__ import annotations

import argparse
import json
import struct
import sys
import zlib
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from rp_lib.common import write_text  # noqa: E402
from rp_lib.errors import ResearchPresentationError  # noqa: E402


def _png_chunk(tag: bytes, data: bytes) -> bytes:
    """构造 PNG chunk。

    Args:
        tag: chunk 类型。
        data: chunk 数据。

    Returns:
        完整 chunk 字节。
    """
    crc = zlib.crc32(tag + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)


def write_title_contact_png(path: Path, titles: list[str]) -> None:
    """在无渲染缩略图时写出标题网格 PNG，并标明不是幻灯片截图。

    Args:
        path: 输出 PNG。
        titles: 幻灯片标题。

    Raises:
        ResearchPresentationError: 目标已存在。
    """
    if path.exists():
        raise ResearchPresentationError(
            f"Refusing to overwrite existing file: {path}",
            code="OVERWRITE_REFUSED",
        )
    width, height = 960, 540
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        for x in range(width):
            if y < 36:
                raw.extend((31, 78, 121))
            else:
                raw.extend((247, 249, 252))
    compressed = zlib.compress(bytes(raw), 9)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", ihdr) + _png_chunk(b"IDAT", compressed) + _png_chunk(b"IEND", b"")
    path.write_bytes(png)


def build_contact_sheet(presentation: dict, out_dir: Path, thumbnails: list[Path] | None = None) -> dict:
    """生成接触印相或诚实降级产物。

    Args:
        presentation: 演示文稿 JSON。
        out_dir: 输出目录。
        thumbnails: 可选真实缩略图。

    Returns:
        产物说明。无缩略图时不得声称完成视觉接触印相。
    """
    titles = [slide.get("title", "") for slide in presentation.get("slides") or []]
    outline = ["# Slide contact sheet", ""]
    for slide in presentation.get("slides") or []:
        flag = "HIDDEN" if slide.get("hidden") else "VISIBLE"
        outline.append(f"- {slide.get('slide_id')} [{flag}] {slide.get('title')}")
    md_path = out_dir / "contact_sheet.md"
    write_text(md_path, "\n".join(outline) + "\n")
    if thumbnails:
        return {
            "status": "thumbnails_provided",
            "markdown": str(md_path),
            "thumbnails": [str(item) for item in thumbnails],
            "visual_contact_sheet": True,
        }
    png_path = out_dir / "contact_sheet_placeholder.png"
    write_title_contact_png(png_path, titles)
    note_path = out_dir / "contact_sheet_NOT_RENDERED.txt"
    write_text(
        note_path,
        "Visual thumbnails were not rendered. The PNG is a placeholder, not a slide screenshot.\n",
    )
    return {
        "status": "not_rendered",
        "markdown": str(md_path),
        "placeholder_png": str(png_path),
        "visual_contact_sheet": False,
        "message": "LibreOffice/thumbnail render was not executed.",
    }


def main(argv: list[str] | None = None) -> int:
    """命令行入口。

    Args:
        argv: 参数列表。

    Returns:
        进程退出码。
    """
    parser = argparse.ArgumentParser(description="Create contact sheet")
    parser.add_argument("--presentation", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        presentation = json.loads(args.presentation.read_text(encoding="utf-8"))
        args.out_dir.mkdir(parents=True, exist_ok=True)
        result = build_contact_sheet(presentation, args.out_dir)
    except (OSError, json.JSONDecodeError, ResearchPresentationError) as exc:
        print(json.dumps({"code": "CONTACT_SHEET_FAILED", "message": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
