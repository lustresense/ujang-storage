# Gateway Session Override Inheritance & Fallback Authentication

## Sticky Session Override Traps

When switching models in Hermes via messaging gateways (e.g., `/model cx/gpt-6-luna(high)`):
1. **Memory State Inheritance**: The gateway tracks active sessions in `self._session_model_overrides[session_key]` and in `gateway_routing` (`state.db`).
2. **Missing Provider / Base URL in Command**: If the user provides a literal model string rather than a registered alias or `--provider` flag, `slash_commands.py` falls back to `current_base_url` and `current_provider` from the active session override.
3. **OpenRouter / Generic Custom Sticky Trap**:
   - If a previous session turn had an override pointing to `https://openrouter.ai/api/v1` or generic `custom`, the new model request inherits `https://openrouter.ai/api/v1` as the probing and dispatch URL.
   - The gateway probes `https://openrouter.ai/api/v1/models` to validate the model. If not found, it warns `Note: <model> was not found in this custom endpoint's model listing (https://openrouter.ai/api/v1/models)` and labels the provider as `Custom endpoint`.
   - Subsequent calls send model requests to OpenRouter, returning HTTP 400 (`<model> is not a valid model ID`).

## Fallback 401 Cascades

When primary model execution fails (e.g., HTTP 400 from OpenRouter or upstream timeout):
1. Hermes automatically executes the fallback chain specified in `config.yaml` (`fallbacks: [...]`).
2. If the fallback target is a custom provider requiring authentication (such as a 9Router gateway accessed over Tailscale/network IP) but lacks an explicit `api_key` in the fallback entry, the fallback request is sent without authorization headers.
3. The custom gateway rejects the unauthenticated request with `HTTP 401: API key required for remote API access`.
4. Hermes catches the 401 and posts an error banner to the user:
   `⚠️ Provider authentication failed. Check the configured credentials; raw provider details are in the gateway logs.`

## Resolution & Prevention

1. **Explicit Aliases**:
   Ensure all custom models in `model_aliases` specify:
   ```yaml
   model_aliases:
     terra:
       model: cx/gpt-5.6-terra
       provider: custom:9Router
       base_url: http://100.115.156.202:20128/v1
       api_key: ${HERMES_CUSTOM_100_115_156_202_20128_API_KEY}
   ```
2. **Fallback Credentials**:
   Always attach credentials to fallback definitions:
   ```yaml
   fallbacks:
     - model: ag/gemini-3.8-flash-high
       provider: custom:9Router
       base_url: http://100.115.156.202:20128/v1
       api_key: ${HERMES_CUSTOM_100_115_156_202_20128_API_KEY}
   ```
3. **Breaking Sticky Overrides**:
   - Instruct the user to switch using an alias with `--global` (e.g., `/model terra --global`) to re-anchor the session to the intended provider and base URL.
   - Or remove/clean `model_override` from `gateway_routing` in `state.db`.
