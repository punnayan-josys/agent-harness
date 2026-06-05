# Worker Task Packet

Generated: 2026-06-05T18:03:32+00:00

## Selected Feature

`TODO-001` - Users can create, complete, and delete todos.

## Acceptance Criteria

- A todo has title, project, due date, and completion status.
- A user can create a todo.
- A user can complete and delete a todo.

## Verification Steps

- Create a todo.
- Mark it complete.
- Delete it and confirm it no longer appears.

## Required Protocol

1. Read `AGENTS.md`.
2. Run `scripts/init.sh`.
3. Run `scripts/verify.sh`.
4. Implement only this feature unless the user redirects.
5. Re-run verification.
6. Add evidence to `features.json` before marking the feature passing.
7. Append a completion event to `progress.jsonl`.
