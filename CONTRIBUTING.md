# Contributing

## Setup

```bash
git clone <repo-url>
cd harness_engineering
```

No external dependencies required — the project uses only the Python 3.10+ standard library.

## Running Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
```

Or with the package installed:

```bash
pip install -e .
python3 -m unittest discover -s tests
```

## Making Changes

1. Create a branch from `main`.
2. Write or update tests in `tests/` for any behavioral change.
3. Run the full test suite before opening a PR.
4. Keep commits focused — one logical change per commit.

## Code Style

- Type annotations on all public functions.
- No external runtime dependencies.
- Avoid comments that restate the code; comment only non-obvious intent or constraints.

## Adding Benchmark Tasks

Task files live in `benchmark/tasks/`. Each task is a JSON file with this shape:

```json
{
  "id": "task-slug",
  "name": "Human-Readable Name",
  "goal": "One-sentence description of what the agent should build.",
  "features": [
    {
      "id": "FEAT-001",
      "category": "product",
      "description": "What the feature does.",
      "acceptance_criteria": ["Concrete testable criterion."],
      "verification": ["Steps to prove the criterion is met."]
    }
  ]
}
```

After adding a task, reference it in a suite file under `benchmark/suites/` and run:

```bash
PYTHONPATH=src python3 -m agent_harness benchmark \
  --suite benchmark/suites/smoke.json \
  --out benchmark/results/smoke \
  --force
```

## Schemas

JSON schemas in `schemas/` define the contract for `features.json` and `.harness/manifest.json`. These are intended for external tooling (IDE validation, CI linters, documentation). Runtime validation is handled by `validation.py` which performs structural checks directly — this avoids adding a schema-validation dependency.
