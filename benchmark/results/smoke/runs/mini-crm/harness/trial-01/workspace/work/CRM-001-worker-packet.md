# Worker Task Packet

Generated: 2026-06-05T18:03:32+00:00

## Selected Feature

`CRM-001` - Users can create, edit, and list contacts.

## Acceptance Criteria

- A contact has a name, email, company, and notes field.
- A user can create a contact and see it in the contact list.
- A user can edit an existing contact.

## Verification Steps

- Create a contact through the app or API.
- Reload or re-query and confirm the contact persists.
- Edit the contact and confirm the updated values are shown.

## Required Protocol

1. Read `AGENTS.md`.
2. Run `scripts/init.sh`.
3. Run `scripts/verify.sh`.
4. Implement only this feature unless the user redirects.
5. Re-run verification.
6. Add evidence to `features.json` before marking the feature passing.
7. Append a completion event to `progress.jsonl`.
