# Telegram Silent Progress & Notification Tuning

## Problem Pattern
When an agent performs multi-step tasks involving tools (terminal commands, file operations, web extractions), Telegram users often desire visibility into what tools are running without being bombarded with audio/vibration push notifications on every step.

However, two common misconfigurations occur:
1. Setting `tool_progress: off` completely hides tool executions, making it impossible to see what the agent did or diagnose failures.
2. Setting `notifications: important` under `display.platforms.telegram.notifications` unintentionally mutes the **final agent response** as well. In the Telegram adapter (`plugins/platforms/telegram/adapter.py`), `important` mode applies `disable_notification: True` to all sends unless the caller explicitly attaches `metadata["notify"] = True`. Regular agent turn completions do not reliably carry this flag, causing the final answer to arrive silently.

## Recommended Solution: In-Place Accumulate + Standard Notifications

Telegram client applications do not trigger push notifications, banners, or sound when an existing message is edited via `editMessageText`.

Configure Telegram display settings as follows:

```bash
hermes config set display.platforms.telegram.tool_progress all
hermes config set display.platforms.telegram.tool_progress_grouping accumulate
hermes config set display.platforms.telegram.cleanup_progress false
hermes config set display.platforms.telegram.notifications all
```

### Why this works
- `tool_progress: all`: Emits full tool execution status and details.
- `tool_progress_grouping: accumulate`: Creates a single status bubble and edits it in-place as tools execute. Because edits are silent in Telegram, progress remains completely quiet without audio or notification popups.
- `cleanup_progress: false`: Preserves the progress bubble after turn completion so the user can audit actions taken.
- `notifications: all`: Ensures that when the final response is delivered as a new message chunk, it triggers the standard single push notification / ring.

## Config Guard Notice
Direct file edits (via `patch` or `write_file`) to `~/.hermes/config.yaml` are blocked by runtime mutation guards. Always use `hermes config set` to update these keys across `default` and target profiles.
