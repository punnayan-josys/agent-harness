from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from agent_harness.bootstrap import bootstrap_project
from agent_harness.io import read_json, utc_now, write_json, write_text
from agent_harness.validation import validate_project


def load_task(path: Path) -> dict[str, Any]:
    payload = read_json(path)
    required = ["id", "goal"]
    missing = [key for key in required if key not in payload]
    if missing:
        raise ValueError(f"Task file is missing required keys: {', '.join(missing)}")
    return payload


def run_eval(task_path: Path, out_dir: Path, force: bool = False) -> dict[str, Any]:
    task_path = task_path.resolve()
    out_dir = out_dir.resolve()
    task = load_task(task_path)

    if out_dir.exists() and force:
        shutil.rmtree(out_dir)
    if out_dir.exists() and any(out_dir.iterdir()):
        raise FileExistsError(f"{out_dir} is not empty. Re-run with --force to replace it.")

    baseline_dir = out_dir / "baseline"
    harness_dir = out_dir / "harness"
    baseline_dir.mkdir(parents=True, exist_ok=True)
    write_text(
        baseline_dir / "PROMPT.md",
        f"# Baseline Prompt\n\n{task['goal']}\n",
    )

    baseline_report = validate_project(baseline_dir)
    bootstrap_project(
        target=harness_dir,
        goal=task["goal"],
        name=task.get("name"),
        task=task,
        force=True,
    )
    harness_report = validate_project(harness_dir, run_verify=True)
    features = read_json(harness_dir / "features.json")["features"]
    testable_features = [
        feature
        for feature in features
        if feature.get("acceptance_criteria") and feature.get("verification")
    ]

    result = {
        "schema_version": "0.1",
        "created_at": utc_now(),
        "task": {
            "id": task["id"],
            "name": task.get("name", task["id"]),
            "goal": task["goal"],
            "source": _portable_path(task_path),
        },
        "baseline": _relativize_report(baseline_report.to_json(), out_dir),
        "harness": _relativize_report(harness_report.to_json(), out_dir),
        "metrics": {
            "baseline_score": round(baseline_report.score, 4),
            "harness_score": round(harness_report.score, 4),
            "score_delta": round(harness_report.score - baseline_report.score, 4),
            "generated_feature_count": len(features),
            "testable_feature_count": len(testable_features),
            "all_features_testable": len(features) == len(testable_features),
        },
        "proof_artifacts": [
            "baseline/PROMPT.md",
            "harness/AGENTS.md",
            "harness/features.json",
            "harness/progress.jsonl",
            "harness/scripts/verify.sh",
            "results.json",
            "scorecard.md",
        ],
    }
    write_json(out_dir / "results.json", result)
    write_text(out_dir / "scorecard.md", render_scorecard(result))
    return result


def _relativize_report(report: dict[str, Any], base: Path) -> dict[str, Any]:
    base = base.resolve()

    def relative(value: str) -> str:
        path = Path(value)
        if not path.is_absolute():
            return value
        try:
            return str(path.relative_to(base))
        except ValueError:
            return str(path)

    report["target"] = relative(report["target"])
    for check in report.get("checks", []):
        if "path" in check:
            check["path"] = relative(check["path"])
    return report


def _portable_path(path: Path) -> str:
    path = path.resolve()
    try:
        return str(path.relative_to(Path.cwd()))
    except ValueError:
        return str(path)


def render_scorecard(result: dict[str, Any]) -> str:
    metrics = result["metrics"]
    task = result["task"]
    return f"""# Eval Scorecard

## Task

- ID: `{task['id']}`
- Goal: {task['goal']}

## Scores

- Baseline artifact score: {metrics['baseline_score']}
- Harness artifact score: {metrics['harness_score']}
- Score delta: {metrics['score_delta']}
- Generated features: {metrics['generated_feature_count']}
- Testable features: {metrics['testable_feature_count']}
- All features testable: {metrics['all_features_testable']}

## Verdict

The baseline contains only the raw prompt. The harness run converts that prompt into repo-local instructions, structured feature state, progress logging, executable scripts, and a validation contract.

This eval proves harness bootstrapping and artifact quality. It does not yet prove downstream product implementation quality; that requires running a worker agent against the generated harness and attaching behavioral evidence.
"""
