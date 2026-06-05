# Eval Scorecard

## Task

- ID: `mini-crm`
- Goal: Build a small CRM where users can manage contacts, companies, notes, and search across records.

## Scores

- Baseline artifact score: 0.0
- Harness artifact score: 1.0
- Score delta: 1.0
- Generated features: 3
- Testable features: 3
- All features testable: True

## Verdict

The baseline contains only the raw prompt. The harness run converts that prompt into repo-local instructions, structured feature state, progress logging, executable scripts, and a validation contract.

This eval proves harness bootstrapping and artifact quality. It does not yet prove downstream product implementation quality; that requires running a worker agent against the generated harness and attaching behavioral evidence.
