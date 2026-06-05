# Eval Methodology

## Layer 1: Harness Artifact Eval

Implemented. Checks whether a vague task goal can be converted into:

- repo-local instructions,
- structured feature state,
- progress logging,
- executable startup and verification scripts,
- a quality rubric,
- a manifest with required files and commands.

The command is:

```bash
PYTHONPATH=src python3 -m agent_harness eval \
  --task benchmark/tasks/mini_crm.json \
  --out benchmark/results/mini_crm
```

## Layer 2: Behavioral Implementation Eval

This is the next layer.

Run the same benchmark task in two workspaces:

- baseline: agent receives only the prompt,
- harness: agent receives the generated harness and must follow it.

Compare:

- verified feature completion,
- unresolved critical bugs,
- end-to-end test pass rate,
- number of evaluator-found regressions,
- runtime and token cost,
- amount of human intervention.

The command shape is:

```bash
PYTHONPATH=src python3 -m agent_harness benchmark \
  --suite benchmark/suites/smoke.json \
  --out benchmark/results/smoke \
  --force
```

To attach a real agent runner:

```bash
PYTHONPATH=src python3 -m agent_harness benchmark \
  --suite benchmark/suites/smoke.json \
  --out benchmark/results/smoke-agent \
  --agent-command "codex exec --cwd {workspace} --prompt-file {prompt_file}" \
  --force
```

## Layer 3: Ablation Eval

Run multiple variants:

- no harness,
- harness without evaluator,
- harness with evaluator,
- harness with evaluator and recurring cleanup.

This shows which harness components are load-bearing.

## Proof Artifacts

Every eval run should preserve:

- generated harness files,
- worker prompts or task packets,
- feature status changes,
- command logs,
- screenshots or videos for UI tasks,
- API request and response logs for backend tasks,
- evaluator reports,
- final scorecard.
