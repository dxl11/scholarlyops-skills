#!/usr/bin/env python3
"""CLI: validate presentation or evidence JSON against skill schemas."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from rp_lib.common import read_json  # noqa: E402
from rp_lib.errors import ResearchPresentationError  # noqa: E402
from rp_lib.schema import validate_instance  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    """命令行入口。

    Args:
        argv: 参数列表。

    Returns:
        进程退出码。
    """
    parser = argparse.ArgumentParser(description="Validate skill JSON")
    parser.add_argument("--schema", required=True, type=Path)
    parser.add_argument("--input", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        schema = read_json(args.schema)
        instance = read_json(args.input)
        errors = validate_instance(instance, schema)
    except ResearchPresentationError as exc:
        print(json.dumps(exc.to_dict(), ensure_ascii=False, indent=2))
        return 2
    payload = {"valid": not errors, "errors": errors}
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
