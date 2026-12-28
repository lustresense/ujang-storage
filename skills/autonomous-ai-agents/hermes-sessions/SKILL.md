---
name: hermes-sessions
description: "Manage Hermes sessions: list, switch, delete, prune, resume."
version: 1.0.0
author: Ujang
category: "autonomous-ai-agents"
---

# Hermes Session Management

This skill covers managing Hermes sessions via the CLI, including listing, switching, deleting, pruning, and resuming sessions.

## Listing Sessions
- `hermes sessions list` — shows recent sessions with title, preview, last active, and session ID.
- For more details: `hermes sessions list --full` or `--all`.

## Switching Sessions
- `hermes --new` — start a new session without resetting the current one.
- `hermes --continue` — resume the most recent session.
- `hermes --resume <SESSION_ID>` — resume a specific session by ID.

## Deleting Sessions
- `hermes sessions delete <SESSION_ID>` — delete a specific session (prompts for confirmation).
- `hermes sessions delete --yes <SESSION_ID>` — skip confirmation.

## Pruning Old Sessions
- `hermes sessions prune --older-than <AGE>` — delete sessions older than AGE (e.g., `5h`, `2d`, `1w`, or bare number = days).
- Use `--dry-run` to preview before deletion.
- Use `--yes` to skip confirmation.
- **Important:** By default, prune excludes archived and pinned sessions. Use `--include-archived` and `--include-pinned` to include them.
- If you specify any filter, it matches all sessions regardless of age; without any filter, it defaults to 90 days.
- The session you are currently in cannot be deleted; switch to another first.

## Additional Commands
- `hermes sessions stats` — show session statistics.
- `hermes sessions rename <SESSION_ID> <NEW_TITLE>` — rename a session.
- `hermes sessions pin <SESSION_ID>` — pin a session to keep it from being pruned.

## Common Workflows
1. **Delete all sessions except current:** Use `hermes sessions prune --older-than 1m` (current session is active and not older). Verify with `--dry-run` first.
2. **Resume a specific session:** Use `hermes sessions list` to get IDs, then `hermes --resume <ID>`.

## Pitfalls
- `hermes list` is not a valid command; use `hermes sessions list`.
- Prune with filters: If you specify e.g., `--model sonnet`, it will match sessions with that model regardless of age (no default age limit). Always pair with `--older-than` if you want age-based pruning.
- Active sessions cannot be deleted; you must switch away first.
- Pinned sessions are excluded from prune by default — use `--include-pinned` only if you really want to delete them.

## See Also
- Official docs: https://hermes-agent.nousresearch.com/docs/
- `hermes sessions --help` for all subcommands.