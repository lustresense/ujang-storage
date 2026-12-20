# 9Router Migration, Dual-Model Fallback & Custom Model Injection (2026-09-05)

## Problem & Context
The user migrated from OmniRoute (`:20129`) to self-hosted 9Router (`:20128`). During setup and model switching in Hermes Telegram sessions:
1. Speculative model IDs (`cgpt-web/gpt-6-astra-max`) were invented from web UI labels without checking the live router catalog. This resulted in broken routes.
2. The user requested fallback models (`cx/gpt-5.6-terra`, `ag/gemini-3.8-flash-high`) and expected all live router models to appear in `/model`. Instead, the configuration was wrongly reduced to only the two fallback models in `models: [...]`.
3. 9Router out of the box only had `cx/gpt-5.6-luna` (and review variants), not `cx/gpt-5.6-luna-max` or custom IDs like `cx/gpt-6-astra`.

## Verified Mechanics & Solutions

### 1. 9Router Custom Model Injection via SQLite
When a model exists upstream (e.g. in Codex or Antigravity) but is not exposed in 9Router's default `/v1/models`, inject it into 9Router's internal SQLite database:
- **DB path:** `~/.9router/db/data.sqlite`
- **Table:** `kv` with `scope="customModels"`
- **Key format:** `<providerAlias>|<modelId>|<type>` (e.g., `cx|gpt-5.6-luna-max|llm`)
- **JSON Value:**
  ```json
  {
    "providerAlias": "cx",
    "id": "gpt-5.6-luna-max",
    "type": "llm",
    "name": "gpt-5.6-luna-max",
    "caps": { "vision": true, "reasoning": true }
  }
  ```
- After inserting/replacing into `kv`, 9Router serves the model dynamically at `GET /v1/models` under that exact `id`.

### 2. Hermes Custom Provider `models` List vs. `fallback_providers`
- **Do not conflate the catalog with fallback:**
  - `custom_providers[].models`: Put **all** valid models from the router's `/v1/models` so the user can see and pick them in `/model`.
  - `fallback_providers`: Specify **only** the backup chain. If the user says "fallback 1: terra, fallback 2: flash", put:
    ```yaml
    fallback_providers:
      - provider: custom
        model: ag/gemini-3.8-flash-high
        base_url: http://100.115.156.202:20128/v1
        key_env: HERMES_CUSTOM_100_115_156_202_20128_API_KEY
    ```
    (Note: if Primary is `cx/gpt-5.6-terra`, the fallback list should only contain the *next* models, not a duplicate of primary).

### 3. Session-Level Model Override in Hermes Gateway
When changing models for an active Telegram session without waiting for a manual user slash-command:
1. Update `gateway_routing` entry (`model_override` object with `model`, `provider`, and `base_url`).
2. Update `sessions` table (`model` column and `model_config` JSON).
3. Do not assume in-memory gateway runner state updates instantly without a new turn or rehydration. The next user turn will pick up the rehydrated override if both DB tables are updated cleanly with a lock-safe transaction (`BEGIN IMMEDIATE` + `PRAGMA busy_timeout`).
