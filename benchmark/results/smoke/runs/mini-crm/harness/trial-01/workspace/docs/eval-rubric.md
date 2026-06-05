# Evaluation Rubric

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
