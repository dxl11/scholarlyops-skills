#!/usr/bin/env python3
"""CLI: build an evidence ledger from ingested sources."""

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
from rp_lib.evidence import extract_evidence_ledger  # noqa: E402
from rp_lib.schema import assert_valid  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    """命令行入口。

    Args:
        argv: 参数列表。

    Returns:
        进程退出码。
    """
    parser = argparse.ArgumentParser(description="Build evidence ledger")
    parser.add_argument("--ingest", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument(
        "--schema",
        type=Path,
        default=SCRIPTS.parent / "schemas" / "evidence.schema.json",
    )
    args = parser.parse_args(argv)
    try:
        ingest_result = read_json(args.ingest)
        ledger = extract_evidence_ledger(ingest_result)
        schema = read_json(args.schema)
        assert_valid(ledger, schema)
        write_json(args.out, ledger)
    except ResearchPresentationError as exc:
        print(json.dumps(exc.to_dict(), ensure_ascii=False, indent=2))
        return 2
    print(json.dumps({"status": "ok", "out": str(args.out)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
