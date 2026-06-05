# AGENTS.md

You are working in a self-bootstrapped agent harness for **API Scheduler**.

Goal:

> Build an API scheduler that stores HTTP jobs, dispatches due jobs, records attempts, and retries failed calls.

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
