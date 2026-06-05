from __future__ import annotations

import csv
import shlex
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from agent_harness.bootstrap import bootstrap_project
from agent_harness.evals import load_task
from agent_harness.io import append_jsonl, read_json, utc_now, write_json, write_text
from agent_harness.runner import create_worker_packet
from agent_harness.validation import validate_project


@dataclass(frozen=True)
class BenchmarkConfig:
    suite_path: Path
    out_dir: Path
    force: bool = False
    trials: int = 1
    agent_command: str | None = None
    timeout_seconds: int = 3600


def run_benchmark(config: BenchmarkConfig) -> dict[str, Any]:
    suite_path = config.suite_path.resolve()
    out_dir = config.out_dir.resolve()
    suite = read_json(suite_path)

    if out_dir.exists() and config.force:
        shutil.rmtree(out_dir)
    if out_dir.exists() and any(out_dir.iterdir()):
        raise FileExistsError(f"{out_dir} is not empty. Re-run with --force to replace it.")
    out_dir.mkdir(parents=True, exist_ok=True)

    variants = suite.get("variants") or [
        {"id": "baseline", "mode": "baseline", "description": "Prompt-only baseline."},
        {"id": "harness", "mode": "harness", "description": "Self-bootstrapped harness."},
    ]

    trials: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    for task_ref in suite.get("tasks", []):
        task_path = _resolve_task_path(suite_path, task_ref)
        task = load_task(task_path)
        for variant in variants:
            for trial_index in range(1, config.trials + 1):
                try:
                    trials.append(
                        _run_trial(
                            suite=suite,
                            task=task,
                            task_path=task_path,
                            variant=variant,
                            trial_index=trial_index,
                            out_dir=out_dir,
                            agent_command=config.agent_command,
                            timeout_seconds=config.timeout_seconds,
                        )
                    )
                except Exception as exc:
                    errors.append({
                        "task": task.get("id", str(task_path)),
                        "variant": variant["id"],
                        "trial_index": trial_index,
                        "error": str(exc),
                    })

    leaderboard = _build_leaderboard(suite, trials)
    result: dict[str, Any] = {
        "schema_version": "0.1",
        "created_at": utc_now(),
        "suite": {
            "id": suite["id"],
            "name": suite.get("name", suite["id"]),
            "source": _portable_path(suite_path),
        },
        "config": {
            "trials": config.trials,
            "agent_command_provided": config.agent_command is not None,
            "timeout_seconds": config.timeout_seconds,
        },
        "leaderboard": leaderboard,
        "trials": trials,
    }
    if errors:
        result["errors"] = errors
    write_json(out_dir / "results.json", result)
    write_text(out_dir / "scorecard.md", render_benchmark_scorecard(result))
    _write_leaderboard_csv(out_dir / "leaderboard.csv", leaderboard)
    return result


def _run_trial(
    suite: dict[str, Any],
    task: dict[str, Any],
    task_path: Path,
    variant: dict[str, Any],
    trial_index: int,
    out_dir: Path,
    agent_command: str | None,
    timeout_seconds: int,
) -> dict[str, Any]:
    task_id = task["id"]
    variant_id = variant["id"]
    trial_id = f"{task_id}:{variant_id}:{trial_index:02d}"
    trial_dir = out_dir / "runs" / task_id / variant_id / f"trial-{trial_index:02d}"
    workspace = trial_dir / "workspace"
    trace_path = trial_dir / "trace.jsonl"
    workspace.mkdir(parents=True, exist_ok=True)

    append_jsonl(trace_path, {"at": utc_now(), "event": "trial_started", "trial_id": trial_id})
    mode = variant.get("mode", variant_id)
    prompt_file = workspace / "PROMPT.md"
    write_text(prompt_file, f"# Task\n\n{task['goal']}\n")

    worker_packet: str | None = None
    if mode == "baseline":
        append_jsonl(trace_path, {"at": utc_now(), "event": "baseline_prepared"})
    elif mode in {"harness", "harness_without_evaluator"}:
        bootstrap_project(
            target=workspace,
            goal=task["goal"],
            name=task.get("name"),
            task=task,
            force=True,
        )
        packet = create_worker_packet(workspace)
        worker_packet = str(packet.relative_to(workspace))
        append_jsonl(
            trace_path,
            {
                "at": utc_now(),
                "event": "harness_prepared",
                "worker_packet": worker_packet,
            },
        )
    else:
        raise ValueError(f"Unknown benchmark variant mode: {mode}")

    before_report = validate_project(workspace, run_verify=mode != "baseline")
    command_result = _run_agent_command(
        command_template=agent_command,
        workspace=workspace,
        prompt_file=prompt_file,
        suite=suite,
        task=task,
        variant=variant,
        trial_id=trial_id,
        timeout_seconds=timeout_seconds,
        trace_path=trace_path,
    )
    after_report = validate_project(workspace, run_verify=mode != "baseline")
    metrics = _score_trial(
        mode=mode,
        before_score=before_report.score,
        after_score=after_report.score,
        command_result=command_result,
        workspace=workspace,
    )
    append_jsonl(
        trace_path,
        {
            "at": utc_now(),
            "event": "trial_completed",
            "trial_id": trial_id,
            "score": metrics["score"],
        },
    )
    return {
        "trial_id": trial_id,
        "suite_id": suite["id"],
        "task": {
            "id": task_id,
            "name": task.get("name", task_id),
            "source": _portable_path(task_path),
        },
        "variant": {
            "id": variant_id,
            "mode": mode,
            "description": variant.get("description", ""),
        },
        "trial_index": trial_index,
        "workspace": _relative_to(workspace, out_dir),
        "trace": _relative_to(trace_path, out_dir),
        "worker_packet": worker_packet,
        "agent": command_result,
        "validation": {
            "before_score": round(before_report.score, 4),
            "after_score": round(after_report.score, 4),
            "before_passed": before_report.passed,
            "after_passed": after_report.passed,
        },
        "metrics": metrics,
    }


def _run_agent_command(
    command_template: str | None,
    workspace: Path,
    prompt_file: Path,
    suite: dict[str, Any],
    task: dict[str, Any],
    variant: dict[str, Any],
    trial_id: str,
    timeout_seconds: int,
    trace_path: Path,
) -> dict[str, Any]:
    if command_template is None:
        write_text(
            workspace / "AGENT_RUN_SKIPPED.md",
            "# Agent Run Skipped\n\nNo external agent command was provided for this benchmark trial.\n",
        )
        append_jsonl(trace_path, {"at": utc_now(), "event": "agent_skipped"})
        return {
            "executed": False,
            "success": None,
            "command": None,
            "stdout": None,
            "stderr": None,
            "returncode": None,
        }

    rendered = command_template.format(
        workspace=str(workspace),
        prompt_file=str(prompt_file),
        suite_id=suite["id"],
        task_id=task["id"],
        variant_id=variant["id"],
        trial_id=trial_id,
    )
    command = shlex.split(rendered)
    append_jsonl(
        trace_path,
        {
            "at": utc_now(),
            "event": "agent_started",
            "command": command,
        },
    )
    try:
        completed = subprocess.run(
            command,
            cwd=workspace,
            text=True,
            capture_output=True,
            timeout=timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        write_text(workspace / "agent.stdout.log", exc.stdout or "")
        write_text(workspace / "agent.stderr.log", exc.stderr or "")
        append_jsonl(
            trace_path,
            {
                "at": utc_now(),
                "event": "agent_timeout",
                "timeout_seconds": timeout_seconds,
            },
        )
        return {
            "executed": True,
            "success": False,
            "command": command,
            "stdout": "agent.stdout.log",
            "stderr": "agent.stderr.log",
            "returncode": None,
            "timeout": True,
        }
    write_text(workspace / "agent.stdout.log", completed.stdout)
    write_text(workspace / "agent.stderr.log", completed.stderr)
    append_jsonl(
        trace_path,
        {
            "at": utc_now(),
            "event": "agent_completed",
            "returncode": completed.returncode,
        },
    )
    return {
        "executed": True,
        "success": completed.returncode == 0,
        "command": command,
        "stdout": "agent.stdout.log",
        "stderr": "agent.stderr.log",
        "returncode": completed.returncode,
    }


def _score_trial(
    mode: str,
    before_score: float,
    after_score: float,
    command_result: dict[str, Any],
    workspace: Path,
) -> dict[str, Any]:
    """Score a single trial.

    Harness score weights:
      0.7 artifact validation — the prerequisite; without valid artifacts nothing else works.
      0.2 feature testability — ensures acceptance criteria and verification exist.
      0.1 passing features   — rewards actual implementation evidence.
    Baseline uses raw artifact score only (typically 0 without agent work).
    """
    features_payload = read_json(workspace / "features.json") if (workspace / "features.json").is_file() else {"features": []}
    features = features_payload.get("features", [])
    testable = [
        feature
        for feature in features
        if feature.get("acceptance_criteria") and feature.get("verification")
    ]
    passing = [feature for feature in features if feature.get("status") == "passing"]
    command_bonus = 0.0
    if command_result["executed"]:
        command_bonus = 0.1 if command_result["success"] else -0.1

    if mode == "baseline":
        score = max(0.0, min(1.0, after_score + command_bonus))
    else:
        score = max(0.0, min(1.0, (after_score * 0.7) + (_ratio(len(testable), len(features)) * 0.2) + (_ratio(len(passing), len(features)) * 0.1) + command_bonus))

    return {
        "score": round(score, 4),
        "artifact_score_before": round(before_score, 4),
        "artifact_score_after": round(after_score, 4),
        "feature_count": len(features),
        "testable_feature_count": len(testable),
        "passing_feature_count": len(passing),
        "agent_executed": command_result["executed"],
        "agent_success": command_result["success"],
    }


def _build_leaderboard(suite: dict[str, Any], trials: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for variant in suite.get("variants", []):
        variant_trials = [trial for trial in trials if trial["variant"]["id"] == variant["id"]]
        if not variant_trials:
            continue
        scores = [trial["metrics"]["score"] for trial in variant_trials]
        rows.append(
            {
                "variant": variant["id"],
                "mode": variant.get("mode", variant["id"]),
                "trials": len(variant_trials),
                "avg_score": round(sum(scores) / len(scores), 4),
                "min_score": round(min(scores), 4),
                "max_score": round(max(scores), 4),
                "agent_executed": any(trial["metrics"]["agent_executed"] for trial in variant_trials),
            }
        )
    return sorted(rows, key=lambda row: row["avg_score"], reverse=True)


def render_benchmark_scorecard(result: dict[str, Any]) -> str:
    rows = "\n".join(
        f"| {row['variant']} | {row['mode']} | {row['trials']} | {row['avg_score']} | {row['min_score']} | {row['max_score']} | {row['agent_executed']} |"
        for row in result["leaderboard"]
    )
    return f"""# Benchmark Scorecard

## Suite

- ID: `{result['suite']['id']}`
- Name: {result['suite']['name']}
- Trials per task and variant: {result['config']['trials']}
- External agent command provided: {result['config']['agent_command_provided']}

## Leaderboard

| Variant | Mode | Trials | Avg Score | Min | Max | Agent Executed |
| --- | --- | ---: | ---: | ---: | ---: | --- |
{rows}

## Interpretation

This benchmark records isolated workspaces, traces, validation scores, and optional agent command results.

When no external agent command is provided, the score measures benchmark readiness and harness scaffold quality. When an agent command is provided, the same structure captures behavioral evidence and command success for baseline-vs-harness comparison.
"""


def _write_leaderboard_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["variant", "mode", "trials", "avg_score", "min_score", "max_score", "agent_executed"],
        )
        writer.writeheader()
        writer.writerows(rows)


def _resolve_task_path(suite_path: Path, task_ref: str) -> Path:
    path = Path(task_ref)
    if path.is_absolute():
        return path
    if path.exists():
        return path.resolve()
    return (suite_path.parent / path).resolve()


def _relative_to(path: Path, base: Path) -> str:
    try:
        return str(path.resolve().relative_to(base.resolve()))
    except ValueError:
        return str(path)


def _portable_path(path: Path) -> str:
    path = path.resolve()
    try:
        return str(path.relative_to(Path.cwd()))
    except ValueError:
        return str(path)


def _ratio(numerator: int, denominator: int) -> float:
    if denominator == 0:
        return 0.0
    return numerator / denominator
