# Fallback Authentication, Provider Namespacing, and Progress Hygiene

## 1. Fallback & Alias API Key Propagation on Remote Custom Routers
When Hermes routes to a local aggregator or router (e.g. 9Router) via an IP address other than loopback `127.0.0.1` (such as a Tailscale interface `100.x.x.x`):
- The router treats incoming requests as remote API access and strictly requires an `Authorization: Bearer <token>` header (`HTTP 401: {"error":"API key required for remote API access"}`).
- **Failure Mode**: If `config.yaml` has `api_key` configured for the primary `model:` block but omits it in entries under `fallbacks:` or `model_aliases:`, any failover invocation immediately triggers an unauthenticated 401 error. Hermes surfaces this as `⚠️ Provider authentication failed`.
- **Rule**: Every entry under `fallbacks:` and `model_aliases:` that routes through an authenticated custom endpoint must explicitly include:
  ```yaml
  api_key: "${HERMES_CUSTOM_100_115_156_202_20128_API_KEY}"
  provider: custom:9Router
  base_url: http://100.115.156.202:20128/v1
  ```

## 2. Stale Thread Model Overrides in `state.db`
- In messaging gateways (Telegram), running `/model <model-name>` sets a thread-level `model_override` stored in `state.db` under the `gateway_routing` table for that specific conversation `session_key`.
- If an earlier switch pointed to an external provider (e.g. `https://openrouter.ai/api/v1`) and the model ID is later changed or retired, the thread remains pinned to the stale base URL. Subsequent calls fail with `HTTP 400: <model> is not a valid model ID`, triggering failovers or auth warnings.
- **Remediation**: Inspect and update or clear the `model_override` object inside `entry_json` in `gateway_routing` table for the affected `session_key`.

## 3. Telegram Tool Progress Argument Leaks
- Setting `tool_preview_length` to a positive integer (e.g. 80) under `display.platforms.telegram` causes the Telegram gateway adapter to format raw JSON parameter dictionaries into live edit bubbles.
- To maintain clean chat ergonomics without leaking technical JSON payloads to the user, ensure `tool_preview_length` is omitted or set to `0`.
