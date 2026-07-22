from __future__ import annotations

import argparse
import json
from pathlib import Path

from .evaluation import load_cases, run_evaluation, write_report
from .service import PROJECT_ROOT, build_service


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Editorial AI quality workbench")
    subparsers = parser.add_subparsers(dest="command", required=True)

    search = subparsers.add_parser("search", help="search the synthetic editorial archive")
    search.add_argument("query")
    search.add_argument("--top-k", type=int, default=3)
    search.add_argument("--language", choices=("sv", "en"))

    summarize = subparsers.add_parser("summarize", help="produce a grounded extractive answer")
    summarize.add_argument("question")
    summarize.add_argument("--top-k", type=int, default=3)
    summarize.add_argument("--language", choices=("sv", "en"))

    evaluate = subparsers.add_parser("eval", help="run the deterministic quality gate")
    evaluate.add_argument("--cases", type=Path, default=PROJECT_ROOT / "evals" / "cases.json")
    evaluate.add_argument("--report-dir", type=Path, default=PROJECT_ROOT / "reports")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    service = build_service()
    if args.command == "search":
        hits = service.search(args.query, top_k=args.top_k, language=args.language)
        print(json.dumps([hit.model_dump(mode="json") for hit in hits], indent=2))
        return
    if args.command == "summarize":
        response = service.summarize(args.question, top_k=args.top_k, language=args.language)
        print(response.model_dump_json(indent=2))
        return
    report = run_evaluation(service, load_cases(args.cases))
    write_report(report, args.report_dir)
    print(report.model_dump_json(indent=2))
    if report.quality_gate != "pass":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
