# Telegram custom-provider verification case

Use this checklist for an OpenAI-compatible aggregator whose raw catalog makes Telegram `/model` slow.

## Reproduction

- Record the effective default model/provider/base URL without printing secrets.
- Time authenticated `/v1/models`: status, latency, bytes, and model count.
- Time `list_picker_providers` or the equivalent cold and warm.
- Enumerate provider rows and each displayed-model count.
- Measure the provider-button callback separately from initial picker creation.
- Inspect gateway logs for duplicate-edit errors.
- Read cgroup `memory.max`, `memory.current`, and `cpu.max` before proposing resource changes.

## Remediation

- Verify 10–20 curated IDs against the live catalog.
- Store them using the supported static-list shape and disable discovery.
- Remove persisted auto-discovery markers if the client distinguishes discovered and user-pinned catalogs.
- Exclude unrelated providers only when the user explicitly wants a single-provider picker.
- Normalize the provider display name without altering routing.
- For one provider, render the model list immediately.
- Handle only the exact duplicate-edit no-op and test it.

## Verification

- Config validation passes.
- Default route and fallback remain unchanged unless explicitly requested.
- Provider remains selectable and display name is exact.
- Picker exposes only curated models.
- Direct typed selection of a valid unlisted model succeeds.
- Cold/warm timing and UI callback timing are reported separately.
- Gateway service is healthy; no new relevant errors appear.
- Resource limits are unchanged.
- Clearly label source-code changes as restart-pending until a real gateway restart is observed.
