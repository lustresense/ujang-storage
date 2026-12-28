# 9Router Multi-Pool Rate Limit Architecture & Fallback Cascades

## 1. The 3 Independent Limit Pools in 9Router

Do not treat 9Router models as having individual independent rate limits. There are three (3) distinct shared quota/cooldown pools:

1. **Pool 1: Codex (ChatGPT Subscription)** — all `cx/*` models (e.g., `cx/gpt-5.6-terra`, `cx/gpt-5.6-luna`, `cx/gpt-5.5`).
   - Cooldown: Typically short (~10–15 minutes).
   - Failure signature: `HTTP 429: The usage limit has been reached` or `HTTP 503: Failed to convert streaming response to JSON`.
   - Behavior: When one `cx/*` model exhausts its limit, ALL `cx/*` models fail simultaneously.

2. **Pool 2: Claude Family via Antigravity** — all `ag/claude-*` models (e.g., `ag/claude-sonnet-4-6`, `ag/claude-opus-4-6-thinking`).
   - Cooldown: Moderate (~3–4 hours).
   - Failure signature: `HTTP 503: Unavailable (reset after Xh Ym Zs)`.

3. **Pool 3: Gemini Family via Antigravity** — all `ag/gemini-*` models (e.g., `ag/gemini-3.8-flash-high`, `ag/gemini-3.7-flash-high`, `ag/gemini-3.1-pro-low`).
   - Cooldown: Quota shared across all Gemini model versions.
   - Behavior: **All Gemini versions share a single quota pool.** Switching from 3.8 to 3.7 within Gemini when Gemini is limited is completely ineffective. Pick one primary representative (`ag/gemini-3.8-flash-high`).

---

## 2. Critical Anti-Pattern: Never Overwrite Defaults on Temporary Cooldown

**NEVER permanently overwrite default configs** (`model.default`, `delegation.model`, or controller `config.json`) just because a primary model hit a temporary cooldown.
Codex usage limits reset automatically within 10–15 minutes. Permanently repointing configs to a fallback model locks the system away from the intended primary model and breaks subsequent workflows.

Instead, configure an automated, ordered **fallback chain** that crosses the 3 pools.

---

## 3. Configuration Best Practice

### Hermes Multi-Pool Fallback Chain (`~/.hermes/config.yaml`)

```yaml
model:
  default: cx/gpt-5.6-terra
  provider: custom:9Router
  base_url: http://100.115.156.202:20128/v1
  api_key: ${HERMES_CUSTOM_100_115_156_202_20128_API_KEY}
  api_mode: chat_completions

fallback_providers:
  - provider: custom
    model: ag/claude-sonnet-4-6
    base_url: http://100.115.156.202:20128/v1
    key_env: HERMES_CUSTOM_100_115_156_202_20128_API_KEY
  - provider: custom
    model: ag/gemini-3.8-flash-high
    base_url: http://100.115.156.202:20128/v1
    key_env: HERMES_CUSTOM_100_115_156_202_20128_API_KEY

delegation:
  model: cx/gpt-5.6-luna
  max_iterations: 16
  max_concurrent_children: 3
```

### Delegation Fallback Chain Inheritance

In Hermes (`tools/delegate_tool.py`), subagents inherit the parent's `fallback_providers` chain **only when `delegation.provider` is omitted**.
- When `delegation.provider` is pinned explicitly (e.g. `provider: custom:9Router`), `delegate_tool.py` intentionally sets `parent_fallback = None`.
- When `delegation.provider` is omitted, the subagent inherits the parent's `custom:9Router` provider AND inherits the multi-pool `fallback_providers` chain!

### Background Controllers (e.g., Research Controller)

Ensure background controllers:
- Set `orchestrator_model` to primary Codex (`cx/gpt-5.6-luna` or `cx/gpt-5.6-terra`).
- Support an ordered cascade for `orchestrator_fallbacks`: `ag/claude-sonnet-4-6` then `ag/gemini-3.8-flash-high`.
- Catch capacity/rate-limit exceptions (`HTTP 429/503`) to immediately try the next pool in the cascade before pausing or raising.
