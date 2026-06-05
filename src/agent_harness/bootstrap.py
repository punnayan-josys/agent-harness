from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from agent_harness.io import append_jsonl, utc_now, write_json, write_text
from agent_harness.models import Feature


REQUIRED_FILES = [
    "AGENTS.md",
    "docs/product-spec.md",
    "docs/architecture.md",
    "docs/eval-rubric.md",
    "features.json",
    "progress.jsonl",
    "scripts/init.sh",
    "scripts/verify.sh",
    ".harness/manifest.json",
]


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")
    return slug[:64] or "agent-project"


_LEADING_VERBS = {"build", "create", "make", "implement", "design", "develop", "write", "add", "set", "setup"}


def project_title(goal: str, explicit_name: str | None = None) -> str:
    if explicit_name:
        return explicit_name.strip()
    words = re.findall(r"[A-Za-z0-9]+", goal)
    # Strip leading imperative verbs and filler words.
    while words and words[0].lower() in (_LEADING_VERBS | {"a", "an", "the"}):
        words.pop(0)
    words = words[:5]
    # Preserve words that are already uppercase (acronyms like CRM, API).
    titled = [w if w.isupper() and len(w) > 1 else w.capitalize() for w in words]
    return " ".join(titled) or "Agent Project"


def default_features(goal: str) -> list[Feature]:
    subject = project_title(goal).lower()
    return [
        Feature(
            id="F-001",
            category="harness",
            description="The project can be started or inspected through a documented init command.",
            acceptance_criteria=[
                "`scripts/init.sh` exists and is executable.",
                "The init command explains the current project state without requiring hidden context.",
            ],
            verification=[
                "Run `scripts/init.sh` from the project root.",
                "Confirm the command exits successfully.",
            ],
        ),
        Feature(
            id="F-002",
            category="product",
            description=f"The core product scope for {subject} is captured as testable behavior.",
            acceptance_criteria=[
                "The feature list contains concrete user-visible behaviors.",
                "Each behavior has verification steps that a fresh agent can execute.",
            ],
            verification=[
                "Inspect `features.json`.",
                "Confirm every product feature has acceptance criteria and verification steps.",
            ],
        ),
        Feature(
            id="F-003",
            category="implementation",
            description="A primary end-to-end workflow can be implemented and proven with evidence.",
            acceptance_criteria=[
                "The worker agent picks one failing feature before editing code.",
                "The worker records the exact commands or browser/API checks used as evidence.",
            ],
            verification=[
                "Run `agent-harness run --target .` to create a worker task packet.",
                "After implementation, run `scripts/verify.sh` and attach output to the feature evidence.",
            ],
        ),
        Feature(
            id="F-004",
            category="quality",
            description="The project has an explicit evaluation rubric for correctness and quality.",
            acceptance_criteria=[
                "`docs/eval-rubric.md` describes pass/fail expectations.",
                "The rubric includes feature completion, reliability, maintainability, and evidence quality.",
            ],
            verification=[
                "Inspect `docs/eval-rubric.md`.",
                "Confirm an evaluator can grade without asking for missing criteria.",
            ],
        ),
        Feature(
            id="F-005",
            category="continuity",
            description="A fresh agent session can resume work from repo-local state.",
            acceptance_criteria=[
                "`progress.jsonl` records bootstrap and worker events.",
                "`AGENTS.md` tells the agent how to get current state and choose next work.",
            ],
            verification=[
                "Read `AGENTS.md` from a fresh session.",
                "Read the latest entries in `progress.jsonl`.",
            ],
        ),
    ]


def features_from_task(task: dict[str, Any] | None, goal: str) -> list[Feature]:
    if not task or not task.get("features"):
        return default_features(goal)

    features: list[Feature] = []
    for index, raw in enumerate(task["features"], start=1):
        feature_id = raw.get("id") or f"F-{index:03d}"
        features.append(
            Feature(
                id=feature_id,
                category=raw.get("category", "product"),
                description=raw["description"],
                acceptance_criteria=list(raw.get("acceptance_criteria", [])),
                verification=list(raw.get("verification", [])),
                status=raw.get("status", "failing"),
                evidence=list(raw.get("evidence", [])),
            )
        )
    return features


def build_manifest(goal: str, name: str, features: list[Feature]) -> dict[str, Any]:
    return {
        "schema_version": "0.1",
        "created_at": utc_now(),
        "project": {
            "name": name,
            "slug": slugify(name),
            "goal": goal,
        },
        "harness": {
            "builder": "agent-harness deterministic bootstrapper",
            "required_files": REQUIRED_FILES,
            "state_files": ["features.json", "progress.jsonl"],
            "feature_statuses": ["failing", "passing", "blocked"],
        },
        "commands": {
            "init": "scripts/init.sh",
            "verify": "scripts/verify.sh",
        },
        "quality_gates": [
            {
                "id": "artifact-presence",
                "description": "All required harness files exist.",
            },
            {
                "id": "feature-testability",
                "description": "Every feature has acceptance criteria and verification steps.",
            },
            {
                "id": "evidence-before-passing",
                "description": "No feature may be marked passing without evidence.",
            },
        ],
        "feature_count": len(features),
    }


def agents_md(goal: str, name: str) -> str:
    return f"""# AGENTS.md

You are working in a self-bootstrapped agent harness for **{name}**.

Goal:

> {goal}

## Startup Protocol

1. Read `.harness/manifest.json`.
2. Read `features.json`.
3. Read the latest entries in `progress.jsonl`.
4. Run `scripts/init.sh`.
5. Run `scripts/verify.sh` before and after code changes.
6. Pick exactly one feature with `"status": "failing"` unless the user asks otherwise.

## Work Protocol

- Do not start broad rewrites before choosing a feature.
- Do not mark a feature as passing without evidence.
- Evidence must be a command, test result, browser check, API check, screenshot path, or evaluator report.
- Keep the repo resumable for a fresh agent session.
- Append progress events to `progress.jsonl` after meaningful work.

## Completion Protocol

Before ending a run:

1. Run `scripts/verify.sh`.
2. Update only the feature status you actually verified.
3. Record evidence in `features.json`.
4. Append a progress event describing what changed and what remains.
5. Leave clear next steps for the next agent.
"""


def product_spec_md(goal: str, name: str, features: list[Feature]) -> str:
    feature_lines = "\n".join(
        f"- `{feature.id}`: {feature.description}" for feature in features
    )
    return f"""# Product Spec

## Product

{name}

## Goal

{goal}

## Scope

The first milestone is not a complete product. The first milestone is a working, testable harness that lets coding agents implement the product incrementally with proof.

## Feature Backlog

{feature_lines}

## Non-Goals For The First Harness

- No hidden external context.
- No feature may be considered complete without verification evidence.
- No implementation work should begin before the harness validates successfully.
"""


def architecture_md(name: str) -> str:
    return f"""# Architecture

{name} uses a repo-local harness model.

## Harness Layer

- `.harness/manifest.json` defines required files, commands, and quality gates.
- `AGENTS.md` is the short entry point for agents.
- `features.json` is the structured source of truth for feature status.
- `progress.jsonl` is the append-only handoff log.
- `scripts/init.sh` and `scripts/verify.sh` are executable checks.

## Agent Roles

- Harness Builder: creates and updates the harness.
- Worker Agent: implements one failing feature at a time.
- Evaluator Agent: independently checks the result against the rubric.

## Design Rule

Important knowledge must live in the repository. If an agent cannot inspect it during a run, it should not be treated as operational context.
"""


def eval_rubric_md() -> str:
    return """# Evaluation Rubric

Evaluators should grade the run on these dimensions.

## Feature Completion

- Passing: implemented behavior satisfies the acceptance criteria with evidence.
- Failing: behavior is missing, stubbed, or unverified.
- Blocked: behavior cannot be verified because an external dependency or user decision is missing.

## Reliability

- Startup commands are documented and repeatable.
- Verification commands are repeatable from a clean shell.
- Failures include actionable error messages.

## Maintainability

- Changes are scoped to the chosen feature.
- Repo-local docs reflect actual behavior.
- Future agents can resume from `features.json` and `progress.jsonl`.

## Evidence Quality

Strong evidence includes command output, test logs, screenshots, API traces, or evaluator reports.
Weak evidence includes claims without artifacts or unverified visual inspection.

## Pass Rule

A feature can only be marked passing when its evidence directly proves every acceptance criterion.
"""


def init_sh(name: str) -> str:
    return f"""#!/usr/bin/env bash
set -euo pipefail

echo "Project: {name}"
echo "Harness manifest: .harness/manifest.json"
echo "Feature state: features.json"
echo "Progress log: progress.jsonl"
echo
echo "Next step: run scripts/verify.sh"
"""


def verify_sh() -> str:
    return """#!/usr/bin/env bash
set -euo pipefail

required_files=(
  "AGENTS.md"
  "docs/product-spec.md"
  "docs/architecture.md"
  "docs/eval-rubric.md"
  "features.json"
  "progress.jsonl"
  "scripts/init.sh"
  "scripts/verify.sh"
  ".harness/manifest.json"
)

for path in "${required_files[@]}"; do
  test -f "$path"
done

python3 -m json.tool features.json >/dev/null
python3 -m json.tool .harness/manifest.json >/dev/null

echo "Harness verification passed."
"""


def bootstrap_project(
    target: Path,
    goal: str,
    name: str | None = None,
    task: dict[str, Any] | None = None,
    force: bool = False,
) -> dict[str, Any]:
    target = target.resolve()
    resolved_name = project_title(goal, name)
    features = features_from_task(task, goal)
    manifest = build_manifest(goal, resolved_name, features)

    if target.exists() and any(target.iterdir()) and not force:
        raise FileExistsError(f"{target} is not empty. Re-run with --force to write harness files.")

    write_text(target / "AGENTS.md", agents_md(goal, resolved_name))
    write_text(target / "docs/product-spec.md", product_spec_md(goal, resolved_name, features))
    write_text(target / "docs/architecture.md", architecture_md(resolved_name))
    write_text(target / "docs/eval-rubric.md", eval_rubric_md())
    write_json(target / "features.json", {"schema_version": "0.1", "features": [f.to_json() for f in features]})
    write_text(target / "scripts/init.sh", init_sh(resolved_name), executable=True)
    write_text(target / "scripts/verify.sh", verify_sh(), executable=True)
    write_json(target / ".harness/manifest.json", manifest)
    append_jsonl(
        target / "progress.jsonl",
        {
            "at": utc_now(),
            "event": "harness_bootstrapped",
            "message": "Initial self-bootstrapping harness artifacts created.",
            "feature_count": len(features),
        },
    )
    return manifest
