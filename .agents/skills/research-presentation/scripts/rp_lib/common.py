"""Path, JSON, hashing, and output-directory helpers."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

from .errors import ResearchPresentationError

SKILL_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = Path(__file__).resolve().parents[1]


def skill_root() -> Path:
    """返回本 Skill 安装根目录。

    Returns:
        Skill 根路径。
    """
    return SKILL_ROOT


def read_json(path: Path) -> Any:
    """读取 UTF-8 JSON 文件。

    Args:
        path: JSON 路径。

    Returns:
        解析后的对象。

    Raises:
        ResearchPresentationError: 文件不可读或 JSON 非法。
    """
    try:
        text = path.read_text(encoding="utf-8")
        return json.loads(text)
    except OSError as exc:
        raise ResearchPresentationError(
            f"Cannot read JSON: {path}",
            code="JSON_READ_FAILED",
            details={"path": str(path), "error": str(exc)},
        ) from exc
    except json.JSONDecodeError as exc:
        raise ResearchPresentationError(
            f"Invalid JSON: {path}",
            code="JSON_INVALID",
            details={"path": str(path), "error": str(exc)},
        ) from exc


def write_json(path: Path, data: Any) -> None:
    """写入 UTF-8 JSON；若目标已存在则拒绝覆盖。

    Args:
        path: 输出路径。
        data: 可序列化对象。

    Raises:
        ResearchPresentationError: 目标已存在或写入失败。
    """
    if path.exists():
        raise ResearchPresentationError(
            f"Refusing to overwrite existing file: {path}",
            code="OVERWRITE_REFUSED",
            details={"path": str(path)},
        )
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    except OSError as exc:
        raise ResearchPresentationError(
            f"Cannot write JSON: {path}",
            code="JSON_WRITE_FAILED",
            details={"path": str(path), "error": str(exc)},
        ) from exc


def write_text(path: Path, text: str) -> None:
    """写入 UTF-8 文本；若目标已存在则拒绝覆盖。

    Args:
        path: 输出路径。
        text: 文本内容。

    Raises:
        ResearchPresentationError: 目标已存在或写入失败。
    """
    if path.exists():
        raise ResearchPresentationError(
            f"Refusing to overwrite existing file: {path}",
            code="OVERWRITE_REFUSED",
            details={"path": str(path)},
        )
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    except OSError as exc:
        raise ResearchPresentationError(
            f"Cannot write text: {path}",
            code="TEXT_WRITE_FAILED",
            details={"path": str(path), "error": str(exc)},
        ) from exc


def sha256_file(path: Path) -> str:
    """计算文件 SHA-256。

    Args:
        path: 文件路径。

    Returns:
        十六进制摘要。

    Raises:
        ResearchPresentationError: 文件不可读。
    """
    digest = hashlib.sha256()
    try:
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(65536), b""):
                digest.update(chunk)
    except OSError as exc:
        raise ResearchPresentationError(
            f"Cannot hash file: {path}",
            code="HASH_FAILED",
            details={"path": str(path), "error": str(exc)},
        ) from exc
    return digest.hexdigest()


def allocate_output_dir(requested: Path) -> Path:
    """分配不覆盖既有目录的输出目录。

    Args:
        requested: 用户请求的输出目录。

    Returns:
        实际使用的新目录。

    Raises:
        ResearchPresentationError: 无法创建目录。
    """
    candidate = requested
    index = 2
    while candidate.exists():
        candidate = requested.parent / f"{requested.name}_v{index}"
        index += 1
        if index > 1000:
            raise ResearchPresentationError(
                "Unable to allocate a free output directory",
                code="OUTPUT_DIR_EXHAUSTED",
            )
    try:
        candidate.mkdir(parents=True, exist_ok=False)
    except OSError as exc:
        raise ResearchPresentationError(
            f"Cannot create output directory: {candidate}",
            code="OUTPUT_DIR_FAILED",
            details={"error": str(exc)},
        ) from exc
    return candidate


def which_tool(names: list[str]) -> str | None:
    """在 PATH 中查找第一个可用外部工具。

    Args:
        names: 可执行文件名列表。

    Returns:
        绝对路径；若均不存在则返回 None。
    """
    path_env = os.environ.get("PATH", "")
    extras: list[Path] = []
    if os.name == "nt":
        extras.extend(
            [
                Path(r"C:\Program Files\LibreOffice\program"),
                Path(r"C:\Program Files (x86)\LibreOffice\program"),
                Path(r"C:\Program Files\Tesseract-OCR"),
            ]
        )
    search_dirs = [Path(p) for p in path_env.split(os.pathsep) if p] + extras
    suffixes = [""]
    if os.name == "nt":
        suffixes.extend([".exe", ".bat", ".cmd"])
    for name in names:
        for directory in search_dirs:
            for suffix in suffixes:
                candidate = directory / f"{name}{suffix}"
                if candidate.is_file():
                    return str(candidate)
    return None


def posix_rel(path: Path, start: Path) -> str:
    """返回跨平台相对路径字符串。

    Args:
        path: 目标路径。
        start: 起点目录。

    Returns:
        使用正斜杠的相对路径。
    """
    try:
        rel = path.resolve().relative_to(start.resolve())
    except ValueError:
        rel = path
    return rel.as_posix()
