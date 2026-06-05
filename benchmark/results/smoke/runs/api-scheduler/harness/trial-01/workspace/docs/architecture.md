# Architecture

API Scheduler uses a repo-local harness model.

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
