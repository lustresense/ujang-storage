# Session-specific reference: lessons from the 2026-09-03 Telegram/OmniRoute incident

## What was actually verified

- The active Telegram topic session was `agent:main:telegram:dm:931592129:7083`.
- The session retained a persisted override for `codex/gpt-5.6-luna-high` even after the global primary was changed to `cgpt-web/gpt-5.6-sol-high`.
- OmniRoute advertised `cgpt-web/gpt-5.6-sol-high` as a model ID, but Hermes must resolve it through the configured custom provider, not treat `cgpt-web` as a provider.
- The safe runtime identity for this endpoint was `provider: custom:omniroute` with the OmniRoute base URL.
- The final direct session repair updated both the `gateway_routing.model_override` and the `sessions.model`/`model_config`, and a read-back showed `cgpt-web/gpt-5.6-sol-high` consistently.
- Fallback ordering was successfully changed with `hermes config set fallback_providers ...`; `hermes fallback list` verified primary plus ordered entries without a gateway restart.

## Reproduction/diagnosis sequence

1. Run `hermes fallback list` to separate global primary/fallback state from the active conversation state.
2. Query the exact session row and `gateway_routing` entry for the Telegram topic. Inspect `model`, `model_config`, and `model_override`.
3. If the session has `model_override`, it wins over the global primary. Changing `model.default` alone will not change that session.
4. For slash-containing custom model IDs, use the actual custom runtime provider and exact model literal. An error saying `Unknown provider 'cgpt-web'` means the switch path parsed the model prefix as a provider instead of applying the custom endpoint.
5. After a direct repair, read back both routing and session rows. Do not claim success from a write exit code alone.

## Failed approach to avoid

- A dotted `hermes config set model_aliases.cgpt-sol ...` wrote a scalar entry that was not loader-readable as the intended dict alias.
- `model.aliases` string aliases are supported, but a slash-containing value can still be misinterpreted by the provider resolver in this custom-provider setup. For this OmniRoute case, prefer a dict alias with `provider: custom:omniroute` and explicit `base_url`, or use the gateway's fully-resolved switch path.
- Restarting the gateway from inside the gateway process is blocked and can time out. Restart only from an external shell.

## User interaction lesson

The user expects Ujang to execute a requested session-scoped model change directly when explicitly asked, not bounce the command back to them. Keep the response concise, distinguish global config from session override, and state exactly which layer was verified.