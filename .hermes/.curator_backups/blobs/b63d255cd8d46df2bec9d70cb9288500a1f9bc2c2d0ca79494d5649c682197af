---
name: hermes-gateway-model-switching
description: "Use when switching models per Hermes gateway session."
version: 1.0.0
author: Ujang
license: MIT
metadata:
  hermes:
    tags: [hermes, gateway, telegram, model-switching, model-picker, omniroute]
---

# Hermes Gateway Model Switching

Use this skill when a user wants to switch the inference model for one messaging session, expose a model in the Telegram `/model` picker, configure a custom-provider alias, or diagnose why a model command/menu is missing.

## Core distinction

Always separate these layers:

1. **Command registration** — whether `/model` exists in Hermes' central command registry and is dispatchable.
2. **Telegram autocomplete menu** — whether Telegram's `set_my_commands` registration currently displays `/model`.
3. **Model catalog/picker rows** — whether the requested provider/model appears in the picker list.
4. **Session override** — the persisted or in-memory model selection for one conversation.
5. **Effective next-turn runtime** — the provider/model actually used by the next inference request.

A missing Telegram menu item does not by itself prove that the command handler is unavailable. A successful config write does not prove the gateway has reloaded it or that the next turn used the target model.

## Inspect → act → verify workflow

1. Identify the exact gateway session key and profile from the live session/routing state.
2. Inspect `hermes_cli.commands.COMMAND_REGISTRY`, `GATEWAY_KNOWN_COMMANDS`, and command resolution to determine whether `/model` is registered.
3. Inspect the Telegram adapter's post-connect `set_my_commands` housekeeping path. Menu registration is asynchronous and can be stale until re-registration or restart.
4. Query the live custom endpoint's `/v1/models` catalog without printing credentials. Preserve the exact returned model ID; provider aliases are not interchangeable.
5. Inspect the config loader's accepted alias shapes before writing anything.
6. For a custom direct alias, prefer the nested shape:

   ```yaml
   model_aliases:
     cgpt-sol:
       model: cgpt-web/gpt-5.6-sol-high
       provider: custom:omniroute
       base_url: http://100.115.156.202:20129/v1
   ```

   The supported string alias form is under `model.aliases`. Do not assume a dotted `hermes config set model_aliases.foo ...` command produces a nested, loader-readable mapping; inspect the resulting config and load it through Hermes.
7. For a session-only change, use the gateway's `/model <literal-model-id>` path when available. Do not add `--global` unless the user explicitly requests a global default.
8. If direct session persistence is needed, use the gateway's lock-safe session-store API/path. Do not mutate `state.db` directly while the live gateway owns the active session unless the database operation is proven lock-safe.
9. Re-register the Telegram menu or restart the gateway from an external shell when startup-captured state is involved. A gateway process cannot safely restart itself.
10. Verify all of: effective config, visible/dispatchable command, session override, gateway health, and the actual next-turn provider/model. Report any restart-pending or unverified layer explicitly.

## Literal model identity

For OmniRoute-style custom catalogs, preserve the exact ID returned by `/v1/models`. For example, `cgpt-web/gpt-5.6-sol-high` and `chatgpt-web/gpt-5.6-sol-high` are distinct strings. Do not silently normalize, substitute, or “repair” a model token that the user supplied.

## Telegram menu behavior

The Telegram menu is generated from the central command registry and registered during adapter post-connect housekeeping. The menu cap and priority can hide entries, but `/model` is intended to be a gateway command. If autocomplete is missing:

- test manual `/model` dispatch separately;
- inspect menu cap/priority and registration logs;
- refresh/re-register the menu or externally restart the gateway;
- only then conclude that menu exposure is still broken.

## Safety and reporting

- Preserve global default, fallback providers, endpoint, and secret references unless explicitly scoped.
- Do not expose API keys in diagnostics.
- Do not claim a model switch from intent, a config-write exit code, or a stale session row alone.
- For this user, keep updates concise and casual in Indonesian; report the exact verified layer and avoid speculative “done” claims.

## Reference

- `references/telegram-custom-provider-case.md` — verified Telegram/custom-provider observations and a compact verification checklist.
