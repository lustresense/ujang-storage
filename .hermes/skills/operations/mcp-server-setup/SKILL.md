---
name: mcp-server-setup
description: "Use when adding an MCP server in Hermes."
version: 1.0.0
---

# MCP Server Setup (Hermes)

Use when adding or fixing an MCP server in Hermes (`~/.hermes/config.yaml` →
`mcp_servers:`). Complements the bundled `hermes-agent` skill's
`references/native-mcp.md` (config schema, transport types, tool naming
`mcp_{server}_{tool}`) — this skill carries the operational pitfalls proven on
VM111 (2026-11: GitHub MCP OAuth install).

## Add a server non-interactively

`hermes mcp add` prompts `Enable all N tools? [Y/n/select]` and **cancels
silently when stdin is not a TTY** (config never gets written). Pipe the answer:

```bash
printf 'Y\n' | hermes mcp add <name> --command <bin> --connect-timeout 120 \
  --args <arg1> <arg2> ...    # --args must be the LAST option
```

Verify: `hermes mcp list` (row + `✓ enabled`) and
`grep -A15 "^mcp_servers:" ~/.hermes/config.yaml`. Tools are discovered at add
time, so a working server can be added even before the running session reloads.

## Activate after config change

- `hermes gateway restart` from inside the gateway is **blocked by the harness**
  (also via `systemctl`/`systemd-run` wrappers — same pattern guard).
- Working path: the user types **`/reload-mcp`** in the chat session
  (slash command; also `/reload`, `/reload-skills`).
- A new session without reload also picks it up. Never claim tools are live
  before `hermes mcp list` shows the server AND a session actually sees
  `mcp_<name>_*`.

## OAuth on a headless VM (callback pattern)

For servers that do a loopback OAuth callback (e.g. official GitHub MCP Docker
image):

1. Container needs a **fixed published port**: `-p 127.0.0.1:8085:8085 -e
   GITHUB_OAUTH_CALLBACK_PORT=8085` (8085 = the baked-in app's registered
   callback URL — full recipe in `references/github-mcp-oauth.md`).
2. User opens the auth URL on their **laptop** through an SSH tunnel
   `ssh -L 8085:127.0.0.1:8085 <any-local-user>@<vm>` — any local account works;
   the service account running Hermes is not the SSH login.
3. If the callback is unreachable, the server usually falls back to a
   **device-code flow** (`github.com/login/device`) — no tunnel needed.
4. Tokens from these flows are often **memory-only**: lost on every restart →
   re-login. Check the server's docs before promising 24/7 autonomy.

## Pitfalls

- `docker pull ghcr.io/...` can transiently answer `not found` for a tag that
  exists — verify tags via the ghcr anonymous-token API, then retry once.
- Narrowing OAuth scopes both shrinks the grant AND filters tools (e.g.
  `repo,read:org` hides workflow/gist/notifications tools) — explain this when
  a user asks "where did tool X go".
- Never hand-edit `config.yaml` — use `hermes mcp add` / `hermes mcp remove`
  (indent errors break the live gateway).
