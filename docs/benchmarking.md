# Benchmarking

Agent Harness supports benchmark suites that compare agent environments across variants.

The default variants are:

- `baseline`: the workspace contains only the raw prompt.
- `harness`: the workspace contains a generated repo-local harness, feature list, worker packet, progress log, and verification scripts.

## What Is Being Scored

There are two benchmark modes.

## Scaffold-Readiness Mode

This is the default when no external agent command is supplied.

It answers:

- Did the task become a runnable, inspectable workspace?
- Are the generated features testable?
- Can a fresh worker agent resume from repo-local state?
- Are there traces and proof artifacts?

This mode does not claim the product was implemented.

## Behavioral Agent Mode

This mode is enabled with `--agent-command`.

It answers:

- Did the agent run successfully in the isolated workspace?
- Did the agent produce evidence?
- Did the workspace still validate after the agent ran?
- Did the harness improve measured outcomes against the baseline?

Example:

```bash
PYTHONPATH=src python3 -m agent_harness benchmark \
  --suite benchmark/suites/smoke.json \
  --out benchmark/results/smoke-agent \
  --agent-command "codex exec --cwd {workspace} --prompt-file {prompt_file}" \
  --force
```

## Proof Layout

Each trial has an isolated workspace and append-only trace:

```text
benchmark/results/<suite>/
  results.json
  scorecard.md
  leaderboard.csv
  runs/<task>/<variant>/trial-01/
    trace.jsonl
    workspace/
```

## Interpreting Scores

Scores are normalized between `0.0` and `1.0`.

For harness variants, the composite score is:

```
score = (artifact_validation × 0.7) + (testability_ratio × 0.2) + (passing_ratio × 0.1) + command_bonus
```

The weights reflect priority: artifact presence is the prerequisite for everything else, testability ensures features are verifiable, and passing-feature credit rewards actual implementation evidence. `command_bonus` is +0.1 for successful agent exit, -0.1 for failure, 0 when no agent is run.

For baseline variants, the score is the raw artifact validation result (typically 0 without agent work) plus command bonus.

## Stronger Evals To Add

The next useful benchmark layers are:

- repeated trials per task,
- task-specific validators,
- Playwright traces for web tasks,
- API request/response proof for backend tasks,
- evaluator-agent reports,
- ablations such as harness without evaluator versus full harness.
