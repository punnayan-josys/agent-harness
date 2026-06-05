# Benchmark Scorecard

## Suite

- ID: `smoke`
- Name: Smoke Agent Harness Benchmark
- Trials per task and variant: 1
- External agent command provided: False

## Leaderboard

| Variant | Mode | Trials | Avg Score | Min | Max | Agent Executed |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| harness | harness | 3 | 0.9 | 0.9 | 0.9 | False |
| baseline | baseline | 3 | 0.0 | 0.0 | 0.0 | False |

## Interpretation

This benchmark records isolated workspaces, traces, validation scores, and optional agent command results.

When no external agent command is provided, the score measures benchmark readiness and harness scaffold quality. When an agent command is provided, the same structure captures behavioral evidence and command success for baseline-vs-harness comparison.
