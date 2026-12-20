# OpenRouter Fallback Drift & Custom Catalog Synchronization

## Overview
When using a dedicated custom OpenAI-compatible router (like 9Router or OmniRoute), switching models in a messaging gateway (like Telegram via `/model`) can unexpectedly fall back to OpenRouter and stick there permanently.

## Failure Mechanism
1. **Configured Provider Matching**:
   In `hermes_cli/model_switch.py`, `_configured_provider_matches()` checks whether a typed model (e.g. `cx/gpt-6-luna(high)`) belongs to any custom provider configured under `custom_providers`.
2. **Partial Model Lists in `config.yaml`**:
   If `custom_providers[].models` only contains a subset (e.g. 15 models out of 39 supported by 9Router) and `discover_models: false` is set:
   - Any unlisted model fails `_configured_provider_matches()`.
   - Hermes falls through to `detect_provider_for_model()` as a last resort.
3. **OpenRouter Discovery & Sticky Override**:
   - If `OPENROUTER_API_KEY` is present in `~/.hermes/.env` or `auth.json`, Hermes discovers OpenRouter as an active provider.
   - It probes `https://openrouter.ai/api/v1/models`, fails to find the model, emits a warning (`Note: <model> was not found in this custom endpoint's model listing (https://openrouter.ai/api/v1/models)`), and sets `provider: custom` with `base_url: https://openrouter.ai/api/v1`.
   - The gateway writes `base_url: https://openrouter.ai/api/v1` into `self._session_model_overrides` and `state.db` (`gateway_routing`).
   - Every subsequent `/model` switch in that session inherits `https://openrouter.ai/api/v1` unless explicitly overridden.

## Hardening Steps
1. **Keep `custom_providers[].models` in Full Sync**:
   Always populate `models` with every model returned by the custom router's `/v1/models` endpoint.
2. **Purge Stale Upstream Keys**:
   When using a private gateway exclusively, remove or comment out `OPENROUTER_API_KEY` from `~/.hermes/.env` and delete stale entries in `~/.hermes/auth.json`.
3. **Exclude OpenRouter in Model Catalog**:
   Add `openrouter` to `model_catalog.excluded_providers` in `config.yaml`:
   ```yaml
   model_catalog:
     excluded_providers:
       - openrouter
   ```
4. **Purge Sticky Overrides**:
   If a session was infected, remove `model_override` from the session's entry in `state.db` (`gateway_routing`) and restart the gateway service so the in-memory cache clears.
