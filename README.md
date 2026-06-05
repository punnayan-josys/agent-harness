# Agent Harness

Agent Harness is a model-neutral framework for preparing coding agents to work on long-running software tasks.

Instead of sending an agent directly into a vague product request, Agent Harness first creates the repository-local operating context the agent needs: instructions, feature state, progress logs, startup scripts, verification scripts, and evaluation rubrics. The result is a workspace that a fresh agent session can inspect, validate, and continue without relying on chat history or hidden human context.

The project is built around a practical rule: if an agent is expected to use a fact, a constraint, or a quality gate, that information should live in the repository and be mechanically checkable where possible.

## What This Solves

Long-running coding agents often fail for ordinary engineering reasons:

- the task is not decomposed into testable work,
- the agent starts implementing before it understands what "done" means,
- later sessions cannot recover what earlier sessions changed,
- features are marked complete without evidence,
- quality depends on memory, taste, or undocumented expectations,
- benchmarks compare final impressions instead of preserving repeatable proof.

Agent Harness makes those concerns explicit. It turns a high-level goal into a structured harness that future agents and evaluators can use consistently.

## How People Can Use This Harness

There are three main ways to use the project.

### 1. Bootstrap A New Agent Workspace

Use this when you have a product or engineering goal and want an agent-ready repository before implementation begins.

```bash
PYTHONPATH=src python3 -m agent_harness bootstrap \
  --goal "Build a small CRM with contacts, companies, notes, and search" \
  --target tmp/mini-crm
```

This creates:

```text
AGENTS.md
docs/product-spec.md
docs/architecture.md
docs/eval-rubric.md
features.json
progress.jsonl
scripts/init.sh
scripts/verify.sh
.harness/manifest.json
```

Then validate the generated harness:

```bash
PYTHONPATH=src python3 -m agent_harness validate \
  --target tmp/mini-crm \
  --run-verify
```

At this point the target directory is ready for a coding agent. The agent should start from `AGENTS.md`, read `features.json`, run the scripts, choose one failing feature, and record evidence before marking anything complete.

### 2. Hand A Worker Packet To An Agent

Use this when you want a concrete unit of work for Codex, Claude Code, or another coding agent.

```bash
PYTHONPATH=src python3 -m agent_harness run \
  --target tmp/mini-crm
```

The command creates a worker packet under:

```text
tmp/mini-crm/work/<feature-id>-worker-packet.md
```

That packet contains the selected feature, acceptance criteria, verification steps, and required completion protocol. You can hand it to any agent runner, or use it as the prompt body for a manual run.

The intended worker loop is:

1. Read `AGENTS.md`.
2. Read `.harness/manifest.json`.
3. Read `features.json` and `progress.jsonl`.
4. Run `scripts/init.sh`.
5. Run `scripts/verify.sh`.
6. Implement one failing feature.
7. Re-run verification.
8. Add evidence to `features.json`.
9. Append a progress event to `progress.jsonl`.

### 3. Benchmark Baseline Versus Harnessed Runs

Use this when you need proof that the harness changes the agent environment in a measurable way.

```bash
PYTHONPATH=src python3 -m agent_harness benchmark \
  --suite benchmark/suites/smoke.json \
  --out benchmark/results/smoke \
  --force
```

The benchmark creates isolated workspaces for each task and variant:

```text
benchmark/results/<suite>/
  results.json
  scorecard.md
  leaderboard.csv
  runs/<task>/<variant>/trial-01/
    trace.jsonl
    workspace/
```

The default variants are:

- `baseline`: prompt-only workspace.
- `harness`: generated harness workspace with worker packet, validation, and trace files.

Without an external agent command, the benchmark measures scaffold readiness: whether the task became an inspectable, testable, resumable workspace. With an external agent command, the same benchmark structure can run an actual coding agent in each workspace.

```bash
PYTHONPATH=src python3 -m agent_harness benchmark \
  --suite benchmark/suites/smoke.json \
  --out benchmark/results/smoke-agent \
  --agent-command "codex exec --cwd {workspace} --prompt-file {prompt_file}" \
  --force
```

Command templates support:

```text
{workspace}
{prompt_file}
{suite_id}
{task_id}
{variant_id}
{trial_id}
```

This makes the benchmark runner independent of any one provider. Codex, Claude Code, local scripts, or custom agent runners can all be attached through the same command interface.

## Installation

The project currently uses only the Python standard library.

For local development:

```bash
git clone <repo-url>
cd agent-harness
PYTHONPATH=src python3 -m agent_harness --help
```

For editable installation:

```bash
pip install -e .
agent-harness --help
```

## Command Reference

### `bootstrap`

Create a harness in a target directory.

```bash
PYTHONPATH=src python3 -m agent_harness bootstrap \
  --goal "Build an API scheduler" \
  --target tmp/api-scheduler
```

Useful options:

- `--goal`: high-level product or engineering goal.
- `--target`: directory where harness files should be written.
- `--name`: explicit project name.
- `--force`: allow writing into a non-empty target.

### `validate`

Validate required files, JSON structure, feature testability, script executability, and optional verification script output.

```bash
PYTHONPATH=src python3 -m agent_harness validate \
  --target tmp/api-scheduler \
  --run-verify
```

Use `--json` for machine-readable output.

### `run`

Create a worker packet for the next failing feature.

```bash
PYTHONPATH=src python3 -m agent_harness run \
  --target tmp/api-scheduler
```

Use `--feature-id` to select a specific feature.

### `mark`

Update feature status with evidence.

```bash
PYTHONPATH=src python3 -m agent_harness mark \
  --target tmp/api-scheduler \
  --feature-id SCH-001 \
  --status passing \
  --evidence "scripts/verify.sh passed"
```

A feature cannot be marked `passing` without evidence.

### `eval`

Generate a proof bundle for a single task.

```bash
PYTHONPATH=src python3 -m agent_harness eval \
  --task benchmark/tasks/mini_crm.json \
  --out benchmark/results/mini_crm \
  --force
```

This compares a prompt-only baseline against a generated harness workspace and writes `results.json` plus `scorecard.md`.

### `benchmark`

Run a suite across variants and trials.

```bash
PYTHONPATH=src python3 -m agent_harness benchmark \
  --suite benchmark/suites/smoke.json \
  --out benchmark/results/smoke \
  --trials 3 \
  --force
```

Use `--agent-command` to attach a real agent runner.

## Harness Contract

Agent Harness treats the generated files as an operational contract.

| File | Purpose |
| --- | --- |
| `AGENTS.md` | Short entry point for future agent sessions. |
| `.harness/manifest.json` | Machine-readable harness contract and quality gates. |
| `features.json` | Structured feature backlog with status, criteria, verification, and evidence. |
| `progress.jsonl` | Append-only handoff log across runs. |
| `scripts/init.sh` | Startup or inspection command for fresh sessions. |
| `scripts/verify.sh` | Repeatable verification command. |
| `docs/product-spec.md` | Product scope expressed in human-readable form. |
| `docs/architecture.md` | Repository and harness architecture notes. |
| `docs/eval-rubric.md` | Evaluation criteria for workers and reviewers. |

This contract is intentionally simple. The aim is not to hide complexity behind a framework, but to make the agent's working environment explicit enough to inspect, version, and benchmark.

## Benchmarking Philosophy

The benchmark layer is designed to preserve evidence, not just print a score.

Each run records:

- the task,
- the variant,
- the isolated workspace,
- the trace file,
- validation scores before and after the run,
- optional external agent command results,
- leaderboard rows for comparison.

Current benchmark scores should be interpreted carefully:

- Scaffold-readiness benchmarks prove that the harness creates a structured, testable workspace.
- Behavioral benchmarks require `--agent-command` and should be used to evaluate actual agent performance.
- Product-quality claims should be based on task-specific validators, test logs, browser traces, API traces, or evaluator reports.

See [docs/benchmarking.md](docs/benchmarking.md) and [docs/eval-methodology.md](docs/eval-methodology.md).

## Agent Role Prompts

Prompt templates live in `prompts/`:

```text
prompts/harness-builder.md
prompts/worker-agent.md
prompts/evaluator-agent.md
```

They are provided as starting points for model-backed runs. The deterministic CLI writes the same artifact contract, so teams can use the framework before committing to a specific model provider.

## Design Decisions

### Repository-Local Knowledge

The harness keeps operational knowledge in files that agents can inspect. This avoids relying on previous chat context, private notes, or unstated reviewer expectations.

### JSON For Mutable State

Feature status lives in `features.json` instead of prose. That makes the state easier to validate and harder to silently rewrite into a less testable shape.

### JSONL For Progress

`progress.jsonl` is append-only. A later run can recover the sequence of events without parsing a narrative summary.

### Scripts As Quality Gates

`scripts/init.sh` and `scripts/verify.sh` give agents repeatable commands. The scripts may be simple at first, but they establish the habit that claims should be backed by executable checks.

### Model-Neutral Runner Boundary

The benchmark runner accepts an external command template instead of baking in one vendor. This keeps the harness useful for Codex, Claude Code, local agents, and future runners.

## Current Limitations

- The default bootstrapper is deterministic. It does not yet call a model to synthesize richer project-specific harnesses.
- The benchmark runner can execute an external agent command, but provider-specific adapters are not included yet.
- The default score is scaffold-oriented unless a real agent command and task-specific validators are supplied.
- Browser traces, API traces, and evaluator-agent reports are planned but not yet first-class result types.
- The generated `scripts/verify.sh` validates harness structure. Product-specific verification must be added by the worker or a future adapter.

These limitations are deliberate boundaries for the first version. The project should make its claims from preserved artifacts, not from optimistic interpretation.

## Development

Run the test suite:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
```

Run the smoke benchmark:

```bash
PYTHONPATH=src python3 -m agent_harness benchmark \
  --suite benchmark/suites/smoke.json \
  --out benchmark/results/smoke \
  --force
```

## Roadmap

- Provider adapters for Codex, Claude Code, and local command runners.
- Task-specific validators for benchmark suites.
- Playwright proof capture for browser applications.
- API request and response proof capture for backend services.
- Evaluator-agent reports as first-class artifacts.
- Ablation suites: no harness, harness without evaluator, full harness.
- CI-ready benchmark publishing.

## Contributing

Contributions should improve one of three things:

- the harness contract,
- the benchmark evidence,
- the adapters that let real agents work inside the contract.

Before opening a pull request, run the tests and include the relevant command output. For benchmark-related changes, include the generated `scorecard.md` or explain why a benchmark run was not applicable.
