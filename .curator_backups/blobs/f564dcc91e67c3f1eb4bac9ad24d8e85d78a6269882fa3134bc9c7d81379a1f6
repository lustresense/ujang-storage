# Telegram Tool Preview & Gateway Namespacing Lessons

## 1. Raw JSON Leakage via `tool_preview_length`
- **Symptom**: Telegram progress messages show raw JSON payloads (`{"command": ...}`, `{"path": ...}`) during tool execution.
- **Cause**: Setting `display.platforms.telegram.tool_preview_length` to non-zero (e.g. 80).
- **Rule**: Keep `tool_preview_length: 0` (or omitted) for users who prefer clean, human-readable tool status lines rather than raw JSON arguments.

## 2. Provider Display Name ("Custom endpoint" Fallback)
- **Symptom**: `/model` confirmation replies with `Provider: Custom endpoint` instead of the expected provider name (e.g. `9Router`).
- **Cause**: Using bare `provider: custom` in `model_aliases` or `model.provider`.
- **Fix**: Namespace custom providers explicitly:
  - In `custom_providers`: `name: 9Router`
  - In `model_aliases`: `provider: custom:9Router`
  - In `model.provider`: `custom:9Router`

## 3. Mid-Session Model Downgrade & Message Bursting
- **Symptom**: Switching from high-context cloud models (272K/1M) to small-context local models (32K/64K) mid-conversation causes the agent to freeze, and incoming Telegram replies arrive all at once as a burst of batched consecutive messages.
- **Cause**: Hermes triggers emergency compaction at `threshold_tokens = context_length * 0.75`. If the session has accumulated >24K tokens, switching to a 32K model immediately trips compaction. The agent loop freezes while summarizing, buffering incoming Telegram messages until compaction finishes.
- **Rule**: Keep long, exploratory conversations on high-context endpoints (>200K tokens) to avoid compaction stalls and message queueing.
