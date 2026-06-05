# Worker Task Packet

Generated: 2026-06-05T18:03:32+00:00

## Selected Feature

`SCH-001` - Users can create scheduled HTTP jobs through an API.

## Acceptance Criteria

- A job has URL, method, optional body, scheduled time, and retry policy.
- The create endpoint validates required fields.
- The response includes a durable job id.

## Verification Steps

- Send a valid create-job request.
- Send an invalid create-job request.
- Confirm the valid response has an id and invalid response has validation errors.

## Required Protocol

1. Read `AGENTS.md`.
2. Run `scripts/init.sh`.
3. Run `scripts/verify.sh`.
4. Implement only this feature unless the user redirects.
5. Re-run verification.
6. Add evidence to `features.json` before marking the feature passing.
7. Append a completion event to `progress.jsonl`.
