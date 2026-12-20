"""Command line: pipeline-doctor diagnose <log> and pipeline-doctor eval."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__, diagnose, evals, logs
from .memory import FixMemory


def _cmd_diagnose(args: argparse.Namespace) -> int:
    lines = logs.read(args.log)
    result = diagnose.run(lines, provider=args.provider, memory=FixMemory.from_cases(args.memory))
    if args.format == "json":
        print(result.model_dump_json(indent=2))
    else:
        print(f"Category:   {result.category.value} (confidence {result.confidence})")
        print(f"Root cause: {result.root_cause}")
        if result.files:
            print(f"Files:      {', '.join(result.files)}")
        print("Evidence:")
        for e in result.evidence[:8]:
            print(f"  {e.line:>4}: {e.text}")
        print(f"Fix:        {result.suggested_fix}")
        if result.similar:
            print("Similar past failures:")
            for s in result.similar:
                print(f"  {s.case_id} (score {s.score}): {s.summary}")
        for w in result.warnings:
            print(f"Warning:    {w}")
    return 0


def _cmd_eval(args: argparse.Namespace) -> int:
    memory = FixMemory.from_cases(args.memory)
    summary, results = evals.run_suite(Path(args.cases), lambda lines: diagnose.run(lines, provider=args.provider, memory=memory))
    report = evals.to_markdown(summary, results, f"{args.provider}, {Path(args.cases).name}")
    if args.report:
        Path(args.report).write_text(report, encoding="utf-8")
    if args.json:
        Path(args.json).write_text(evals.results_json(summary, results) + "\n", encoding="utf-8")
    print(report)
    if args.thresholds:
        thresholds = json.loads(Path(args.thresholds).read_text(encoding="utf-8"))
        if args.section:
            thresholds = thresholds[args.section]
        failures = evals.check_gate(summary, thresholds)
        if failures:
            print("Eval gate FAILED:\n  " + "\n  ".join(failures), file=sys.stderr)
            return 1
        print("Eval gate passed.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pipeline-doctor", description="Diagnose failed CI runs.")
    parser.add_argument("--version", action="version", version=f"pipeline-doctor {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    d = sub.add_parser("diagnose", help="diagnose one CI log file")
    d.add_argument("log", help="path to a CI log file")
    d.add_argument("--provider", choices=["baseline", "bedrock"], default="baseline")
    d.add_argument("--format", choices=["text", "json"], default="text")
    d.add_argument("--memory", default="failure-zoo/cases", help="folder of past cases with fix.json")
    d.set_defaults(func=_cmd_diagnose)

    e = sub.add_parser("eval", help="score a diagnoser on the labeled cases")
    e.add_argument("--cases", default="failure-zoo/cases")
    e.add_argument("--provider", choices=["baseline", "bedrock"], default="baseline")
    e.add_argument("--memory", default="failure-zoo/cases", help="folder of past cases with fix.json")
    e.add_argument("--thresholds", help="JSON file with min/max metric limits; fail if any is missed")
    e.add_argument("--section", help="which section of the thresholds file to use, e.g. dev or holdout")
    e.add_argument("--report", help="write the markdown report here")
    e.add_argument("--json", help="write per-case results as JSON here")
    e.set_defaults(func=_cmd_eval)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
