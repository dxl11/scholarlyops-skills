#!/usr/bin/env python3
"""CLI: detect scenario and build a ghost deck."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from rp_lib.common import read_json, write_json  # noqa: E402
from rp_lib.errors import ResearchPresentationError  # noqa: E402
from rp_lib.planning import build_ghost_deck, detect_scenario, structural_check  # noqa: E402
from rp_lib.schema import assert_valid  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    """命令行入口。

    Args:
        argv: 参数列表。

    Returns:
        进程退出码。
    """
    parser = argparse.ArgumentParser(description="Plan a research presentation")
    parser.add_argument("--ingest", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--scenario", default=None)
    parser.add_argument("--language", default="en", choices=["zh", "en", "zh-en"])
    parser.add_argument("--theme", default="academic-minimal")
    parser.add_argument("--duration", type=float, default=15)
    parser.add_argument("--request-text", default="")
    args = parser.parse_args(argv)
    try:
        ingest_result = read_json(args.ingest)
        ledger = read_json(args.evidence)
        blob = args.request_text + " " + json.dumps(ingest_result, ensure_ascii=False)[:2000]
        scenario, inferred = detect_scenario(blob, args.scenario)
        deck = build_ghost_deck(
            ingest_result,
            ledger,
            scenario,
            inferred,
            language=args.language,
            theme=args.theme,
            duration_minutes=args.duration,
        )
        schema = read_json(SCRIPTS.parent / "schemas" / "presentation.schema.json")
        assert_valid(deck, schema)
        findings = structural_check(deck)
        if findings:
            raise ResearchPresentationError(
                "Ghost deck failed structural check",
                code="STRUCTURE_FAILED",
                details={"findings": findings},
            )
        write_json(args.out, deck)
    except ResearchPresentationError as exc:
        print(json.dumps(exc.to_dict(), ensure_ascii=False, indent=2))
        return 2
    print(
        json.dumps(
            {
                "status": "ok",
                "scenario": deck["metadata"]["presentation_type"],
                "inferred": deck["metadata"]["default_scenario_inferred"],
                "slides": len(deck["slides"]),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
