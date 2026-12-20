# Telegram custom-provider verification case

Use this checklist for a custom OpenAI-compatible aggregator when a valid model is missing from Telegram `/model` autocomplete or a session switch is uncertain.

## Verified behavior

- `/model` is a central `COMMAND_REGISTRY` entry and is gateway-available by default.
- Telegram's visible slash menu is populated asynchronously during Telegram adapter post-connect housekeeping via `set_my_commands`.
- The visible menu and command dispatch are separate: a command may be dispatchable when typed manually even when it is absent from autocomplete.
- OmniRoute's live catalog can advertise both `cgpt-web/gpt-5.6-sol-high` and `chatgpt-web/gpt-5.6-sol-high`; preserve the exact literal ID requested.

## Correct alias shape

```yaml
model_aliases:
  cgpt-sol:
    model: cgpt-web/gpt-5.6-sol-high
    provider: custom:omniroute
    base_url: http://100.115.156.202:20129/v1
```

Alternatively use the supported string alias form under `model.aliases` when provider-prefix resolution is intended. Do not assume a dotted `hermes config set model_aliases.foo ...` invocation creates a nested loader-readable mapping; inspect the resulting config through Hermes.

## Verification checklist

1. Inspect `COMMAND_REGISTRY`, `GATEWAY_KNOWN_COMMANDS`, and `resolve_command` to establish whether `/model` is registered and dispatchable.
2. Inspect `set_my_commands` and post-connect housekeeping to establish whether autocomplete is stale or filtered.
3. Query the live `/v1/models` endpoint without exposing credentials; preserve exact model IDs.
4. Inspect the effective config with the Hermes loader, not only raw YAML.
5. Re-register the Telegram menu or restart the gateway from an external shell.
6. Verify the session override and actual next-turn provider/model before claiming success.

## Pitfalls

- Do not directly mutate a live session database while the gateway owns the active session lock unless the operation is proven lock-safe.
- Do not claim a model switch succeeded merely because a config write returned exit code 0.
- Do not confuse Telegram autocomplete with the actual command handler.
- A gateway process cannot safely restart itself; a self-restart attempt may be blocked or time out.
