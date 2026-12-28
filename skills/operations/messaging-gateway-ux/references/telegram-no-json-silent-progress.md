# Telegram Tool Progress: Eliminating Raw JSON Leaks

## Problem Pattern
When Hermes runs tool actions (e.g. `terminal`, `read_file`, `web_search`), intermediate updates can leak raw JSON argument payloads into Telegram chat bubbles:
- `tool_progress: all` with `tool_preview_length` emits truncated or full argument JSON (such as `{"command": "...", "path": "..."}`).
- Users experience this as unsightly, intrusive debugging clutter ("kenapa lu selalu kirim json ke gw dah?").
- Even if grouping is set to `accumulate`, the preview text inside the message bubble still contains raw JSON snippets.

## Clean Chat Configuration: Total Suppression
For users who prefer a completely clean messaging experience without intermediate tool breadcrumbs or JSON argument leaks:

```yaml
display:
  tool_progress: 'off'
  platforms:
    telegram:
      tool_progress: 'off'
```

CLI command:
```bash
hermes config set display.tool_progress off
hermes config set display.platforms.telegram.tool_progress off
```

## Behavior Guarantee
- `tool_progress: 'off'`: Completely silences tool execution bubbles in Telegram.
- The agent executes tools in the background without modifying or sending status messages in chat.
- Only the final formulated response is delivered to the user once the turn completes.
- Avoid setting `tool_preview_length: 80` or similar values under `display.platforms.telegram`, as any positive length causes argument serialization into visible chat text.
