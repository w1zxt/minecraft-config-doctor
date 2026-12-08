from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .validator import scan_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mc-config-doctor",
        description="Find common YAML problems in Minecraft plugin configs.",
    )
    parser.add_argument("path", help="A .yml/.yaml file or a directory to scan recursively")
    parser.add_argument("--json", dest="json_path", help="Write a JSON report to this path")
    parser.add_argument("--strict", action="store_true", help="Return failure when warnings are found")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        report = scan_path(args.path)
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    for file in report.files:
        if not file.issues:
            print(f"OK      {file.path}")
        for issue in file.issues:
            location = f":{issue.line}" if issue.line else ""
            print(f"{issue.severity:<7} {issue.code:<16} {file.path}{location}  {issue.message}")

    print(
        f"SUMMARY  {len(report.files)} files scanned · "
        f"{report.errors} errors · {report.warnings} warnings"
    )
    if args.json_path:
        destination = Path(args.json_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(report.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"JSON report: {destination}")

    if report.errors or (args.strict and report.warnings):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
