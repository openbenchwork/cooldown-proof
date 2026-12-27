from __future__ import annotations

import argparse
import json
import sys
from typing import Sequence

from . import __version__, scenarios
from .harness import Store, run_matrix
from .reporting import export_run, print_summary


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cooldown-proof",
        description="Release-age cooldown conformance harness for package managers.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    list_parser = sub.add_parser("list", help="List the deterministic test matrix.")
    list_parser.add_argument("--manager", choices=scenarios.MANAGERS)
    list_parser.add_argument("--include-known-bugs", action="store_true")
    list_parser.add_argument("--json", action="store_true", dest="as_json")

    run_parser = sub.add_parser("run", help="Run cases in isolated containers and store results.")
    run_parser.add_argument("--db", default="cooldown-proof.sqlite", help="SQLite result database.")
    run_parser.add_argument("--include-known-bugs", action="store_true")
    run_parser.add_argument("--resume", action="store_true", help="Resume an interrupted run.")
    run_parser.add_argument("--case", action="append", dest="case_ids", help="Run only this case id.")
    run_parser.add_argument("--manager", choices=scenarios.MANAGERS)
    run_parser.add_argument("--timeout", type=int, default=180, help="Per-command timeout in seconds.")
    run_parser.add_argument("--json-out", help="Write JSON report.")
    run_parser.add_argument("--csv-out", help="Write CSV report.")
    run_parser.add_argument("--md-out", help="Write Markdown matrix.")
    run_parser.add_argument("--quiet", action="store_true")

    report_parser = sub.add_parser("report", help="Export a stored run.")
    report_parser.add_argument("--db", default="cooldown-proof.sqlite")
    report_parser.add_argument("--run-id", type=int)
    report_parser.add_argument("--json-out")
    report_parser.add_argument("--csv-out")
    report_parser.add_argument("--md-out")
    report_parser.add_argument("--quiet", action="store_true")
    return parser


def _cmd_list(args: argparse.Namespace) -> int:
    cases = list(scenarios.cases_for_run(include_known_bugs=args.include_known_bugs))
    if args.manager:
        cases = [case for case in cases if case.manager == args.manager]
    if args.as_json:
        print(
            json.dumps(
                [
                    {
                        "id": case.id,
                        "manager": case.manager,
                        "title": case.title,
                        "dimension": case.dimension,
                        "fixture": case.fixture,
                        "setup": case.setup,
                        "runner": case.runner,
                        "classification": case.classification,
                        "historical": case.historical,
                        "doc_url": case.doc_url,
                        "note": case.note,
                    }
                    for case in cases
                ],
                indent=2,
            )
        )
    else:
        for case in cases:
            print(f"{case.id:40} {case.manager:4} {case.dimension:12} {case.title}")
        print(f"\n{len(cases)} cases")
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    progress = None if args.quiet else (lambda message: print(message, flush=True))
    try:
        run_id, _ = run_matrix(
            args.db,
            include_known_bugs=args.include_known_bugs,
            resume=args.resume,
            case_ids=args.case_ids,
            manager=args.manager,
            timeout=args.timeout,
            progress=progress,
        )
    except KeyboardInterrupt:
        print("interrupted; rerun with --resume to continue", file=sys.stderr)
        return 130
    store = Store(args.db)
    try:
        payload = export_run(
            store,
            run_id,
            json_path=args.json_out,
            csv_path=args.csv_out,
            md_path=args.md_out,
        )
    finally:
        store.close()
    if not args.quiet:
        print_summary(payload)
        for label, path in (
            ("JSON", args.json_out),
            ("CSV", args.csv_out),
            ("Markdown", args.md_out),
        ):
            if path:
                print(f"wrote {label}: {path}")
    return 0


def _cmd_report(args: argparse.Namespace) -> int:
    store = Store(args.db)
    try:
        run_id = args.run_id if args.run_id is not None else store.latest_run_id()
        if run_id is None:
            print(f"no runs found in {args.db}", file=sys.stderr)
            return 1
        payload = export_run(
            store,
            run_id,
            json_path=args.json_out,
            csv_path=args.csv_out,
            md_path=args.md_out,
        )
    finally:
        store.close()
    if not args.quiet:
        print_summary(payload)
        for label, path in (
            ("JSON", args.json_out),
            ("CSV", args.csv_out),
            ("Markdown", args.md_out),
        ):
            if path:
                print(f"wrote {label}: {path}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command == "list":
        return _cmd_list(args)
    if args.command == "run":
        return _cmd_run(args)
    if args.command == "report":
        return _cmd_report(args)
    parser.error(f"unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
