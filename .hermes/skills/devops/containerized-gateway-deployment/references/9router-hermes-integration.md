# 9router + Hermes integration notes

## Verified model namespace

The live 9router `/v1/models` catalog used provider-prefixed IDs. At the time of setup it exposed 36 IDs, including:

- `cx/gpt-5.6-terra`
- `cx/gpt-6-astra`
- `cx/gpt-6-astra(high)`
- `ag/gemini-3.8-flash-high`
- `ag/gemini-3.8-flash-medium`
- `ag/gemini-3.8-flash-low`
- `ag/gemini-3.8-flash`

Do not translate these to guessed `chatgpt-web/...` or `cgpt-web/...` names. The prefix is part of the model ID and must be copied exactly from the authenticated catalog.

## Hermes client configuration pattern

For a custom OpenAI-compatible 9router endpoint:

```yaml
model:
  default: cx/gpt-5.6-terra
  provider: custom
  base_url: http://<private-9router-host>:20128/v1
  api_key: ${HERMES_CUSTOM_<endpoint>_API_KEY}
  api_mode: chat_completions
```

Keep the picker inventory separate from the fallback policy. `custom_providers[].models` should contain the complete intended catalog, while `fallback_providers` should contain only backup targets. A correct two-stage policy is:

```yaml
fallback_providers:
  - provider: custom
    model: ag/gemini-3.8-flash-high
    base_url: http://<private-9router-host>:20128/v1
    key_env: HERMES_CUSTOM_<endpoint>_API_KEY
```

Do not put the primary model in the fallback list as a duplicate.

## Session migration checklist

A session-scoped `/model` override can mask the new global default. When replacing OmniRoute with 9router:

1. Set the global `model.default`, provider, base URL, API mode, and key environment.
2. Replace the custom provider entry with the 9router endpoint and the full live model catalog.
3. Replace the fallback chain with only the requested 9router backup model(s).
4. Add aliases only after the exact live IDs are known, for example `terra`, `flash38`, `astra`, and `astra-high`.
5. Clear persisted gateway/session model overrides that still point to the old endpoint or old provider.
6. Re-read the session rows and routing index, then verify a new turn or a new session uses the new endpoint.

## Auth and verification

The 9router API can require a separate API key even when the dashboard is reachable. An unauthenticated `/v1/models` response returning `401 API key required` is expected when auth is enabled; load the key from the local secrets file and verify the authenticated request instead. Dashboard password and API key are different credentials.

The dashboard may redirect `/dashboard` to `/login`. A fresh installation may reject the default password on remote access until a custom password is set locally. Never guess or print credentials; use a local `INITIAL_PASSWORD` or the dashboard's password-change flow.

## Runtime/deployment lessons

- The npm CLI launcher may behave differently in a non-TTY shell. If it exits after creating the data directory, inspect the packaged server entrypoint and start the actual Next server only as a diagnostic workaround; prefer a real systemd/Docker service for persistence.
- Runtime memory must be limited twice: Node heap (`--max-old-space-size`) and service/container cgroup (`MemoryMax`/Docker `--memory`). Keep native/framework overhead below the cgroup limit.
- A package installed under one Unix user does not update a running container or process owned by another user.
- Verify process, listening port, dashboard redirect, authenticated model catalog, and one provider-backed completion separately.
