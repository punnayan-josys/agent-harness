from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from agent_harness.benchmarking import BenchmarkConfig, run_benchmark
from agent_harness.bootstrap import bootstrap_project
from agent_harness.evals import run_eval
from agent_harness.runner import create_worker_packet, mark_feature
from agent_harness.validation import validate_project


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agent-harness",
        description="Self-bootstrapping harness framework for long-running coding agents.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    bootstrap = subparsers.add_parser("bootstrap", help="Create harness artifacts for a target project.")
    bootstrap.add_argument("--goal", required=True, help="High-level product or repo goal.")
    bootstrap.add_argument("--target", default=".", help="Directory to write the harness into.")
    bootstrap.add_argument("--name", help="Project name. Defaults to a title derived from the goal.")
    bootstrap.add_argument("--force", action="store_true", help="Allow writing into a non-empty target.")

    validate = subparsers.add_parser("validate", help="Validate a generated harness.")
    validate.add_argument("--target", default=".", help="Directory containing the harness.")
    validate.add_argument("--run-verify", action="store_true", help="Run scripts/verify.sh as part of validation.")
    validate.add_argument("--json", action="store_true", help="Print machine-readable JSON.")

    run = subparsers.add_parser("run", help="Create a worker task packet for the next failing feature.")
    run.add_argument("--target", default=".", help="Directory containing the harness.")
    run.add_argument("--feature-id", help="Specific feature id to work on.")

    mark = subparsers.add_parser("mark", help="Update a feature status with evidence.")
    mark.add_argument("--target", default=".", help="Directory containing the harness.")
    mark.add_argument("--feature-id", required=True)
    mark.add_argument("--status", required=True, choices=["failing", "passing", "blocked"])
    mark.add_argument("--evidence", action="append", default=[], help="Evidence string. Repeat for multiple entries.")

    eval_cmd = subparsers.add_parser("eval", help="Generate a reproducible harness eval proof bundle.")
    eval_cmd.add_argument("--task", required=True, help="Benchmark task JSON file.")
    eval_cmd.add_argument("--out", required=True, help="Output directory for proof bundle.")
    eval_cmd.add_argument("--force", action="store_true", help="Replace an existing output directory.")

    benchmark = subparsers.add_parser("benchmark", help="Run an agent-style benchmark suite.")
    benchmark.add_argument("--suite", required=True, help="Benchmark suite JSON file.")
    benchmark.add_argument("--out", required=True, help="Output directory for benchmark results.")
    benchmark.add_argument("--trials", type=int, default=1, help="Trials per task and variant.")
    benchmark.add_argument("--agent-command", help="Optional command template to run in each workspace.")
    benchmark.add_argument("--timeout-seconds", type=int, default=3600, help="Timeout for each agent command.")
    benchmark.add_argument("--force", action="store_true", help="Replace an existing output directory.")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "bootstrap":
            manifest = bootstrap_project(
                target=Path(args.target),
                goal=args.goal,
                name=args.name,
                force=args.force,
            )
            print(f"Bootstrapped harness at {Path(args.target).resolve()}")
            print(f"Project: {manifest['project']['name']}")
            return 0

        if args.command == "validate":
            report = validate_project(Path(args.target), run_verify=args.run_verify)
            if args.json:
                print(json.dumps(report.to_json(), indent=2, sort_keys=True))
            else:
                status = "passed" if report.passed else "failed"
                print(f"Validation {status}: score={report.score:.2f}")
                for check in report.checks:
                    marker = "PASS" if check.passed else "FAIL"
                    print(f"{marker} {check.id}: {check.message}")
            return 0 if report.passed else 1

        if args.command == "run":
            packet = create_worker_packet(Path(args.target), feature_id=args.feature_id)
            print(f"Created worker packet: {packet}")
            return 0

        if args.command == "mark":
            mark_feature(
                target=Path(args.target),
                feature_id=args.feature_id,
                status=args.status,
                evidence=args.evidence,
            )
            print(f"Updated {args.feature_id} to {args.status}")
            return 0

        if args.command == "eval":
            result = run_eval(Path(args.task), Path(args.out), force=args.force)
            print(f"Eval proof bundle: {Path(args.out).resolve()}")
            print(f"Harness score: {result['metrics']['harness_score']}")
            print(f"Score delta: {result['metrics']['score_delta']}")
            return 0

        if args.command == "benchmark":
            result = run_benchmark(
                BenchmarkConfig(
                    suite_path=Path(args.suite),
                    out_dir=Path(args.out),
                    force=args.force,
                    trials=args.trials,
                    agent_command=args.agent_command,
                    timeout_seconds=args.timeout_seconds,
                )
            )
            print(f"Benchmark results: {Path(args.out).resolve()}")
            for row in result["leaderboard"]:
                print(f"{row['variant']}: avg_score={row['avg_score']} trials={row['trials']}")
            return 0

    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    parser.print_help()
    return 1
