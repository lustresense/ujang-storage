# Private overlay bindings and oversized model catalogs

## Overlay-only Docker publishing

1. Audit the live overlay daemon, interface, IP/prefix, routes, every host address, current listeners, and unrelated tunnel/private-network PIDs.
2. Inspect the container's effective image, command/entrypoint, env, mounts, healthcheck, restart/stop policy, labels, user, ports, resource limits, capabilities, security options, shared memory, and cgroup mode.
3. Publish requested ports explicitly on the audited overlay IP. Add separate `127.0.0.1` mappings only when loopback must remain. Never use `0.0.0.0`; keep unrelated ports loopback-only.
4. Use a rollback-safe port swap because old and replacement containers cannot own the same host port: rename old, create replacement, stop old briefly, start replacement, restore old on any failure, and remove old only after successful verification.
5. When Docker access is unavailable, verify effective ceilings from the container process cgroup (`memory.max`, `cpu.max`) rather than guessing.
6. Verify health, resource/security invariants, overlay and loopback reachability, expected unauthenticated rejection, exact `ss` listeners, failed connections on every LAN/public/bridge address, and unchanged unrelated PIDs.

## Oversized `/v1/models` catalogs

Picker lag can be catalog/UI overhead even when the gateway has ample RAM:

1. Time authenticated `/v1/models`; record payload bytes and model count.
2. Time client picker construction cold and warm.
3. Inspect live discovery and persisted auto-discovery flags.
4. Verify curated IDs against the authenticated live catalog.
5. Use the client's supported static allowlist (roughly 10–20 useful chat/coding models) with `discover_models: false`.
6. Verify the provider remains selectable, only curated models appear, and direct typed selection of an unlisted live model still works when supported.

Do not increase RAM without cgroup/runtime evidence of memory pressure. Large catalogs, redundant provider-selection steps, and duplicate message edits are client/configuration costs, not automatically memory-sizing problems.
