# Product Spec

## Product

API Scheduler

## Goal

Build an API scheduler that stores HTTP jobs, dispatches due jobs, records attempts, and retries failed calls.

## Scope

The first milestone is not a complete product. The first milestone is a working, testable harness that lets coding agents implement the product incrementally with proof.

## Feature Backlog

- `SCH-001`: Users can create scheduled HTTP jobs through an API.
- `SCH-002`: Due jobs are dispatched and attempts are recorded.
- `SCH-003`: Failed jobs are retried according to policy.

## Non-Goals For The First Harness

- No hidden external context.
- No feature may be considered complete without verification evidence.
- No implementation work should begin before the harness validates successfully.
