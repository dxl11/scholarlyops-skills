#!/usr/bin/env python3
"""Score human annotations for defensive-writing-audit.

This runner never invents real-world metrics. If no licensed annotations are
present, it reports that real Precision / Recall / F1 were not computed.
Synthetic fixture scores must not be mixed into this report.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

MAX_BYTES = 2_000_000
REQUIRED_FIELDS = (
    "sample_id",
    "language",
    "manuscript_section",
    "original_text",
    "sentence_id",
    "paragraph_id",
    "category",
    "defensive_status",
    "academic_function",
    "protection_status",
    "recommended_action",
    "reviewer_notes",
    "annotator_id",
)


class AnnotationScoreError(Exception):
    """人工标注评分统一异常。"""


def skill_root() -> Path:
    """返回本 Skill 根目录。

    Returns:
        Skill 根路径。
    """
    return Path(__file__).resolve().parents[1]


def read_json(path: Path) -> dict[str, Any]:
    """读取标注清单。

    Args:
        path: JSON 路径。

    Returns:
        解析后的对象。

    Raises:
        AnnotationScoreError: 文件缺失、过大、无法读取或 JSON 非法。
    """
    try:
        if not path.is_file():
            raise AnnotationScoreError(f"missing_file:{path}")
        size = path.stat().st_size
        if size > MAX_BYTES:
            raise AnnotationScoreError(f"file_too_large:{path}:{size}")
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except AnnotationScoreError:
        raise
    except OSError as exc:
        raise AnnotationScoreError(f"read_failed:{path}:{exc}") from exc
    except json.JSONDecodeError as exc:
        raise AnnotationScoreError(f"json_invalid:{path}:{exc}") from exc
    if not isinstance(data, dict):
        raise AnnotationScoreError(f"json_not_object:{path}")
    return data


def score_manifest(payload: dict[str, Any]) -> dict[str, Any]:
    """评分人工标注清单。

    Args:
        payload: 标注清单。

    Returns:
        含样本数与是否计算真实指标的报告。

    Raises:
        AnnotationScoreError: 样本字段不完整。
    """
    samples = payload.get("samples")
    if samples is None:
        samples = []
    if not isinstance(samples, list):
        raise AnnotationScoreError("samples_not_list")
    if not samples:
        return {
            "dataset_type": "human_annotation",
            "sample_count": 0,
            "metrics_computed": False,
            "overall_precision": None,
            "overall_recall": None,
            "overall_f1": None,
            "note": (
                "No real-manuscript annotations are present. "
                "Real Precision/Recall/F1 were not computed and must not be invented."
            ),
        }
    for index, sample in enumerate(samples):
        if not isinstance(sample, dict):
            raise AnnotationScoreError(f"sample_not_object:{index}")
        missing = [field for field in REQUIRED_FIELDS if field not in sample]
        if missing:
            raise AnnotationScoreError(f"sample_missing_fields:{index}:{missing}")
    return {
        "dataset_type": "human_annotation",
        "sample_count": len(samples),
        "metrics_computed": False,
        "overall_precision": None,
        "overall_recall": None,
        "overall_f1": None,
        "note": (
            "Annotation files are present, but this Draft scorer does not emit "
            "real-world metrics until dual annotation and arbitration are complete."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    """命令行入口。

    Args:
        argv: 可选参数。

    Returns:
        成功 0，失败非 0。
    """
    parser = argparse.ArgumentParser(description="Score human annotations without inventing metrics")
    parser.add_argument("--root", type=Path, default=None, help="Skill root")
    parser.add_argument("--manifest", type=Path, default=None, help="Annotation manifest")
    args = parser.parse_args(argv)
    root = args.root.resolve() if args.root else skill_root()
    manifest = args.manifest.resolve() if args.manifest else root / "tests" / "annotation" / "manifest.json"
    try:
        report = score_manifest(read_json(manifest))
    except AnnotationScoreError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
