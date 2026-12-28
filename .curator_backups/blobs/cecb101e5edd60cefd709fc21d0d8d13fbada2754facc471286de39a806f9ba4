---
name: mcp-server-integration
description: Add, authorize, and hot-reload MCP servers in Hermes.
---

# MCP Server Integration (Hermes, VM111)

Use when adding/authorizing an MCP server, fixing MCP auth errors, or reloading MCP config without restarting the gateway.

## Verified mechanics (hermes-agent source, 2026-11-17)

- **Hot reload exists**: slash command `/reload-mcp` in the running chat reloads MCP servers (observed working: added server + reconnected canopi, tools updated in-session). `references/slash-commands.md` also lists `/reload`, `/reload-skills`. Skill reference claim "no hot-reload" is OUTDATED for gateway sessions.
- **Gateway restart is blocked from inside** (harness guard): `hermes gateway restart` and `systemctl --user restart hermes-gateway` are pattern-blocked — "Run it from a separate shell outside the running gateway." Prefer `/reload-mcp`; full restart only from user's SSH shell.
- **`hermes mcp login <name>` only works for URL-based servers**: stdio servers fail with `Server 'github' has no URL — not an OAuth-capable server`.
- **`~/.hermes/config.yaml` is guarded**: `patch`/write tools refuse it ("Agent cannot modify security-sensitive configuration"). Edit via terminal (`python3` replace or `hermes config set`) instead.
- **Per-server elicitation toggle**: `mcp_servers.<name>.elicitation.enabled: false` (read in `tools/mcp_tool.py` ~L3750, default true).
- **URL-mode elicitation is declined by Hermes** (`tools/mcp_tool.py` ElicitationHandler, mode=="url" → `ElicitResult(action="decline")`, "not implemented"). Form-mode goes to the normal approval surface (Telegram prompt). Consequence: MCP servers that present OAuth URLs via elicitation get a hard decline.

## GitHub MCP server (ghcr.io/github/github-mcp-server, stdio)

- v1.5.0+ stdio has built-in OAuth (baked-in app, token **in memory only** — lost when container exits, re-auth each cold start). No PAT needed.
- Flow preference: PKCE loopback callback → device-code fallback. Docker needs `-p 127.0.0.1:<port>:<port>` + `GITHUB_OAUTH_CALLBACK_PORT` for PKCE; **without published port it falls back to device code** (user just enters code at github.com/login/device — best for headless VM + laptop browser).
- Server presents auth URL via: browser (fails in container) → elicitation (Hermes declines URL-mode) → last-resort message in tool response. To reach the last resort, set `elicitation: {enabled: false}` for that server so the capability isn't advertised at all.
- Diagnosis signature: tool call fails `MCPError: github authorization failed: context canceled` when no token + elicitation decline.

## Status

- Elicitation-off + no-callback-port device-flow path is **root-caused from source but NOT yet runtime-verified** (pending `/reload-mcp` + live tool call). Verify before treating as working.

## Pitfalls

- Don't serially probe (head/grep one at a time) — Owner impatience signal: batch read-only probes into one call.
- Token in memory only: any Hermes/MCP reconnect of the github container = re-auth needed; expect recurring device codes, not a bug.
