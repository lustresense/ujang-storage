# Telegram Tool Progress Hygiene: Suppressing Raw JSON Argument Previews

## Issue
Setting `tool_preview_length` to a positive integer (e.g. `80`) under `display.platforms.telegram` instructs the platform adapter (`gateway/platforms/base.py`) to serialize tool arguments into the progress edit bubble. For tools with dictionary inputs (`terminal`, `read_file`, `search_files`), this dumps raw JSON strings like `{"command": "..."}` or `{"path": "..."}` into the user's chat window.

## User Preference & Standard
- Users prefer clean, high-level action summaries (e.g., `⚙️ terminal...` or human-readable descriptions) rather than technical JSON fragments.
- Keep `tool_preview_length` omitted or set to `0` in `display.platforms.telegram`.
- When `tool_progress_grouping: accumulate` is used, updates remain silent in-place edits without JSON payload pollution.
