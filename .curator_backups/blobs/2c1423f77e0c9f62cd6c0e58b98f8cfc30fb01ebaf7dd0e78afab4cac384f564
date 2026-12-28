# Gateway and custom-router session lessons

- Separate model identity from provider identity. A route such as `cgpt-web/gpt-5.6-sol-high` is a model ID sent through a `custom` provider; treating its prefix as the Hermes provider causes `Unknown provider` errors.
- Verify the exact live `/v1/models` IDs before adding aliases. Never invent route prefixes or model suffixes from a UI label.
- A config default, a persisted session override, an in-memory gateway override, and the model used by the current turn are separate states. Verify each independently.
- For Telegram, `/model` can be present in Hermes' registry while the autocomplete menu is stale or capped. Test typed dispatch separately and re-register/restart externally when required.
- If direct session persistence is needed, use the gateway session-store path and avoid writing the active SQLite row while the gateway holds a lock.
- For custom routers, distinguish installed, running, reachable, authenticated, catalog-visible, and upstream-completion-tested states.
- Keep user-facing reports concise and state exactly which layer is verified; do not ask the user to repeat a command when the underlying supported control path can be executed safely.
