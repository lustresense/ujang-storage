---
name: messaging-gateway-ux
description: "Use when tuning messaging progress and model pickers."
version: 1.0.0
---

# Messaging Gateway UX

Diagnose and improve user-visible behavior on Telegram and similar messaging gateways: tool breadcrumbs, long-running feedback, model/provider pickers, callback handling, and safe activation of changes.

## Operating principle

Inspect the effective runtime configuration and real gateway logs before changing behavior. Separate four latency classes:

1. provider catalog discovery/network cost;
2. picker construction and catalog size;
3. platform message/edit round trips;
4. model inference latency after selection.

Do not infer memory pressure from a slow picker. Measure process/cgroup memory and API/picker timings independently.

## Visible progress

1. Read platform defaults; mobile adapters may intentionally default `tool_progress` to off even when the global setting is all.
2. Set explicit per-platform overrides when the user wants to see terminal/file/tool activity.
3. Choose grouping deliberately:
   - `separate`: durable per-tool breadcrumbs, best when the user explicitly wants to see every action;
   - `accumulate`: edit one progress bubble, best for a tidy chat.
4. Keep interim assistant updates and long-running heartbeats enabled unless the user asks for final-answer-only behavior.
5. Verify resolved effective values through the same resolver the gateway uses, not merely YAML presence.
6. Do not clean progress messages after success when the user wants an audit trail.

## Model picker latency

1. Time picker construction cold and warm.
2. Measure authenticated `/v1/models` latency, bytes, and model count without exposing credentials.
3. Inspect `discover_models`, auto-discovery markers, model-list shape, provider exclusions, and current default route.
4. Prefer a verified static allowlist of roughly 10–20 useful general chat/coding models for aggregator endpoints. Confirm every ID exists in the current live catalog.
5. Preserve direct typed model selection for valid unlisted models when the client supports it.
6. If one provider is intentionally exposed, open directly on its model list instead of requiring a redundant provider-selection tap.
7. Re-read effective config after mutation; discovery or provider setup flows can overwrite a curated catalog.
8. Preserve the current default model/provider, fallback chain, project-specific routing, endpoint, and secret reference unless explicitly scoped.

## Callback robustness

- Treat Telegram's exact `Message is not modified` response as a benign duplicate edit only in the relevant callback path.
- De-duplicate in-flight callbacks and acknowledge repeated taps.
- Never broadly swallow Telegram exceptions; parsing, auth, network, and state errors must remain visible.
- Add a focused regression test for duplicate edits and one for the single-provider direct-model flow.

## Activation and verification

1. Determine whether each config key is read live or captured at gateway startup.
2. Config reload success does not prove changed source code is active.
3. Source changes require a real gateway restart. If self-restart is blocked because the command runs inside the gateway process, report that limitation precisely; do not claim activation.
4. Verify syntax/tests, effective picker rows, provider display name, direct selection, gateway service health, and absence of new relevant log errors.
5. Keep resource limits unchanged unless metrics demonstrate pressure and the user explicitly authorizes resizing.

## User workflow preferences

For this user, execute low-risk reversible diagnostics/config changes autonomously and show tool activity in Telegram. Do not stop to ask permission for routine progress. Report verified outcomes concisely, distinguish config-active changes from restart-pending source changes, and never claim completion from intent or a reload alone.

## Reference

- `references/telegram-custom-provider-case.md` — condensed reproduction and verification checklist for a custom OpenAI-compatible aggregator with an oversized catalog.
