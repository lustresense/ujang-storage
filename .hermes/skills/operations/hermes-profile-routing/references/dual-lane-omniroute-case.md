# Dual-lane OmniRoute case study

## Verified pattern

Hermes profiles are isolated routing lanes. Each profile has its own
`config.yaml`, sessions, memory, skills, logs, and gateway state. A profile can
therefore hold one primary model, one ordered `fallback_providers` chain, and
one `delegation.model/provider` override without contaminating another profile.

## Daily profile recipe

Keep daily chat economical: LunaMax primary, then a Sonnet-class model, a fast
Gemini model, a fast DeepSeek model, and a lightweight CX route. Do not place
Opus, Sol High, Gemini Pro, or DeepSeek Pro Think in this chain unless the user
explicitly asks for expensive daily fallback behavior.

## Orchestration profile recipe

Use OmniRoute's custom endpoint with a stronger primary such as
`cgpt-web/gpt-5.6-sol-high`, then route by capability:

```text
agy/claude-opus-4-6-thinking
agy/gpt-oss-120b-medium
agy/gemini-3.1-pro-high
agy/gemini-3.7-flash-high
deepseek-web/deepseek-v4-pro-think
deepseek-web/deepseek-v4-pro
deepseek-web/deepseek-v4-flash
cx/gpt-5.6-terra-high
```

Use a cheaper capable model for delegation rather than the orchestration
primary. All IDs must be checked against the authenticated OmniRoute `/v1/models`
response immediately before configuration; catalog availability can change.

## Important Hermes semantics

- `fallback_providers` is one ordered chain per profile, not a global multi-lane
  router when profiles are isolated.
- Main-model fallback is turn-scoped: the primary is generally retried on the
  next user turn unless reset-aware cooldown state says otherwise.
- `401`/`403`, clear `429` quota responses, `503` capacity/admission errors, and
  expired-cookie/session failures should not burn a long retry budget.
- `agent.api_max_retries` is profile-wide, not model-specific. Treat precise
  per-route retry behavior as a source change requiring tests.
- A profile switch does not automatically preserve the active conversation;
  cross-profile handoff needs an explicit, tested bridge.

## OmniRoute naming

`agy/...`, `codex/...`, `deepseek-web/...`, and `cx/...` are model route IDs sent
to OmniRoute when Hermes uses `provider: custom`; they do not launch the AGY
CLI or imply a separate AGY Hermes runtime.
