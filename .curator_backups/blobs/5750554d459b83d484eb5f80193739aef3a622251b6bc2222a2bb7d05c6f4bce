# 9Router Multi-Pool Limits & Fallback Chain Architecture

## 3 Upstream Capacity Pools

In 9Router (port 20128), upstream providers are grouped into three distinct rate-limit / cooldown pools:

1. **Codex Pool** (`cx/*`):
   - Models: `cx/gpt-5.6-terra`, `cx/gpt-5.6-luna`.
   - Behavior: Fast recovery (~15 minute rolling window reset).
   - Use case: Primary chat (`cx/gpt-5.6-terra`) and primary orchestration/delegation worker (`cx/gpt-5.6-luna`).

2. **Claude Pool** (`ag/*`):
   - Models: `ag/claude-sonnet-4-6`.
   - Behavior: Long cooldown (~4 hours reset).
   - Use case: First fallback tier when Codex is temporarily exhausted.

3. **Gemini Pool** (`ag/*`):
   - Models: `ag/gemini-3.8-flash-high`.
   - Behavior: All Gemini variants share one unified capacity pool. Swapping between 3.7 and 3.8 does not bypass quota limits; use 3.8 Flash as the reliable high-throughput fallback.
   - Use case: Second fallback tier when Codex and Claude are exhausted.

## Invariant Rules for Model Routing

- **Never permanently overwrite default configs during transient rate limits**:
  When a primary model hits 429/503 cooldown, do NOT permanently change `model.default` or `delegation.model` in `config.yaml`. Doing so prevents automatic recovery once the reset window expires (~15 min for Codex).
- **Configure Ordered Multi-Pool Fallback**:
  Always structure `fallback_providers` so failover naturally traverses pools:
  Codex (`cx/*`) -> Claude (`ag/claude-sonnet-4-6`) -> Gemini (`ag/gemini-3.8-flash-high`).
- **Auxiliary Goal Judge Configuration**:
  Hermes `/goal` loop relies on `auxiliary.goal_judge`. By default, Hermes falls back to `deepseek:deepseek-v4-flash`, which fails with transport errors if no DeepSeek API key is present.
  Always explicitly configure `auxiliary.goal_judge` in `~/.hermes/config.yaml`:
  ```yaml
  auxiliary:
    goal_judge:
      provider: custom
      model: ag/gemini-3.8-flash-high
      base_url: http://100.115.156.202:20128/v1
      api_key: ${HERMES_CUSTOM_100_115_156_202_20128_API_KEY}
  ```
  This prevents the goal judge from pausing autonomous loops after 7 transport failure turns.
