---
name: hermes-profile-routing
description: "Use for Hermes daily vs orchestration profile routing."
version: 1.0.0
author: Ujang
license: MIT
metadata:
  hermes:
    tags: [hermes, profiles, model-routing, fallback, delegation, omniroute, orchestration]
    related_skills: [hermes-agent, pa-orchestrator, messaging-gateway-ux]
---

# Hermes Profile-Based Model Routing

Use this skill when a Hermes installation needs different model policies for
ordinary chat versus long-running orchestration, PA work, coding projects,
research, or other high-complexity tasks.

## Core design

Treat a Hermes profile as a complete routing lane, not merely a label. A
profile owns its own `config.yaml`, `.env`, sessions, memory, skills, logs, and
gateway state. Therefore:

- the **daily profile** should contain an economical primary and an economical
  fallback chain;
- the **orchestration profile** should contain a stronger primary, a separate
  fallback chain, and a cheaper delegation model;
- do not put the orchestration chain into the daily profile, because ordinary
  conversations would unexpectedly fall through to expensive models;
- do not assume a profile switch preserves the same live conversation unless
  the routing path explicitly supports that handoff.

Profiles are the safest native approximation of multiple fallback lanes. The
native `fallback_providers` setting is one ordered chain per profile, while
`delegation.model` and `delegation.provider` are profile-level overrides for
children spawned by `delegate_task`.

## Required inspection before changing anything

1. Inspect `hermes profile list` and `hermes profile show <name>`.
2. Read the effective `model`, `fallback_providers`, and `delegation` sections
   for the default and orchestration profiles. Redact secrets.
3. Verify the requested model IDs against the active OpenAI-compatible
   endpoint's authenticated `/v1/models` response. Never invent a suffix such
   as `-high` when the endpoint does not expose it.
4. Check the authoritative Hermes docs for profile isolation, fallback
   semantics, and delegation overrides:
   - https://hermes-agent.nousresearch.com/docs/user-guide/profiles
   - https://hermes-agent.nousresearch.com/docs/user-guide/features/fallback-providers
   - https://hermes-agent.nousresearch.com/docs/user-guide/features/delegation
5. Preserve existing endpoints, secret references, resource limits, and the
   fast model-picker configuration unless the request explicitly changes them.

A compact case study and verification recipe lives in
`references/dual-lane-omniroute-case.md`.

## Policy template

### Daily profile

Use a low-cost/fast model as primary. Its fallback chain should contain only
reasonable daily-chat models, for example a Sonnet-class model, a fast Gemini
model, a fast DeepSeek model, and a lightweight CX/GitHub route. Exclude Opus,
Sol High, Pro Think, and other orchestration-only models from this lane unless
the user explicitly wants them for daily chat.

### Orchestration profile

Use a stronger primary route, then order fallbacks by capability and
availability. A common shape is:

```text
ChatGPT-web/Codex Sol High
→ Claude Opus
→ GPT-OSS 120B or equivalent worker-capable model
→ Gemini Pro high tier
→ Gemini Flash high tier
→ DeepSeek Pro Think
→ DeepSeek Pro
→ DeepSeek Flash
→ CX/GitHub Terra High
```

The exact IDs are endpoint-dependent and must be checked live. A fallback
entry is a `provider:model` route; when all routes use one custom OmniRoute
endpoint, the provider field can remain `custom` while the model ID selects the
upstream family.

Set orchestration delegation to a cheaper capable worker model. Do not make
all workers use the orchestration primary by default; the point of the profile
split is to reserve expensive reasoning for the orchestrator and use lighter
children for implementation, inspection, and parallel work.

## Retry and quota behavior

Hermes fallback is turn-scoped: it tries the primary again on a later turn
unless the provider exposes a reset-aware cooldown. It is not a permanent
migration of the profile's primary model.

For quota/cookie/capacity routes, classify the response before tuning retries:

- `401`/`403`: fail over immediately;
- `429`: fail over without wasting repeated retries when it clearly means
  quota/rate limit;
- `503` with capacity/admission-busy wording: fail over promptly;
- Cloudflare, expired-cookie, or invalid-session errors: fail over promptly;
- ambiguous transient network errors: retain a small bounded retry budget.

A global `agent.api_max_retries` change affects every model in that profile.
Do not claim per-model retry behavior from a global setting. If precise
per-route behavior is required, treat it as a separate Hermes source change
and test it; otherwise use a conservative profile-level retry budget.

## Orchestration detection boundary

Hermes profiles do not natively provide a general router that automatically
moves an active conversation from the daily profile to another profile based
on prompt complexity. `/goal` creates a persistent goal loop, but it does not
by itself guarantee a profile switch.

Therefore:

- explicitly route PA and high-complexity work to the orchestration profile;
- use the orchestration profile for non-PA projects when they need planning,
  delegation, dependencies, verification, or browser/runtime QA;
- keep simple questions and reversible small tasks in the daily profile;
- only build an automatic cross-profile bridge as a separate, tested feature;
- never imply that a profile-only configuration provides automatic detection
  when it does not.

## OmniRoute versus AGY CLI

When Hermes is configured with `provider: custom` and an OmniRoute base URL,
model IDs such as `agy/...`, `codex/...`, `deepseek-web/...`, or `cx/...` are
routes sent to OmniRoute. They do **not** mean the `agy` executable or a
separate AGY Hermes profile is being launched. Keep this distinction explicit
in diagnostics and user reports.

## Change protocol

For material routing changes:

1. inspect the current profiles and live model catalog;
2. present the proposed daily and orchestration policy before implementation
   when the user requested a plan-first workflow;
3. after approval, update only the intended profile configs using supported
   Hermes config/profile commands or safe config APIs;
4. re-read both configs and print a redacted effective summary;
5. validate every model ID, fallback order, and delegation assignment;
6. restart only the affected gateway/profile when required and verify service
   health;
7. report verified facts separately from assumptions and limitations.

Do not silently overwrite a user's existing profile, endpoint, auth, or
fallback policy. Do not create a third lane merely because a provider name is
ambiguous.

## PA and reporting preference

For PA/Sketchbook work, Kanban remains mandatory and Hermes subagents remain
the implementation route; this routing skill does not replace the PA
orchestrator workflow. Project progress reports are maintained as Markdown
(`.md`) unless the user explicitly requests another format. Do not generate a
DOCX merely because a report update is requested.

## Verification checklist

- `hermes profile list` shows the intended profiles and gateway state.
- Daily and orchestration profiles have distinct primary/fallback policies.
- The orchestration profile points to the intended OmniRoute endpoint.
- All model IDs exist in the live catalog or are explicitly documented as
  unavailable.
- `delegation.model/provider` is present and resolves to the intended cheaper
  worker route.
- The fast model picker remains intact when its code/config is in scope.
- A representative 429/503 or mocked failover path reaches the next entry.
- No secret is printed, and resource limits are unchanged.
- Any unsupported automatic cross-profile detection is clearly disclosed.
