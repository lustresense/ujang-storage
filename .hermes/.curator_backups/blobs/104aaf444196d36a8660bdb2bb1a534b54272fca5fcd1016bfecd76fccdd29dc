# GitHub MCP Server on Hermes (OAuth, no PAT on disk)

Goal: Hermes calls GitHub tools (`mcp_github_*`) as the user's real account,
without writing a PAT/password to the VM. The official image ships its own
OAuth app — no GitHub App/client secret to create.
Source of truth: `github/github-mcp-server` repo → `docs/oauth-login.md` + README.

## Status check first (install may be mid-setup)

```bash
hermes mcp list                    # github row present? ✓ enabled?
grep -A15 "^mcp_servers:" ~/.hermes/config.yaml
```
Tools only appear in a session after MCP (re)load — see SKILL.md pitfalls.

## Install (verified commands)

```bash
docker pull ghcr.io/github/github-mcp-server:latest
# ghcr can transiently answer "not found" for an existing tag — retry;
# list tags: anonymous token from
# ghcr.io/token?scope=repository:github/github-mcp-server:pull then
# GET ghcr.io/v2/github/github-mcp-server/tags/list

# --args MUST be last option; prompt "Enable all N tools?" needs stdin:
printf 'Y\n' | hermes mcp add github --command docker --connect-timeout 120 \
  --args run -i --rm \
    -p 127.0.0.1:8085:8085 \
    -e GITHUB_OAUTH_CALLBACK_PORT=8085 \
    -e GITHUB_OAUTH_SCOPES=repo,read:org \
    ghcr.io/github/github-mcp-server:latest
```

Docker OAuth requires fixed port **8085** (matches the baked-in app's registered
callback URL). Narrow `GITHUB_OAUTH_SCOPES` both narrows the grant AND filters
tools: `repo,read:org` hides workflow/gist/notifications/delete_repo tools — by
design, not a bug.

## Activation after config change

- `hermes gateway restart` is **blocked from inside the gateway process**
  (harness refuses it, including systemd-run/systemctl workarounds).
- Working path: user types `/reload-mcp` in the chat session.
- Verify: `hermes mcp list` + session sees `mcp_github_*` tools.

## OAuth login (headless VM)

1. Server prefers PKCE loopback flow → auth URL surfaces in the first tool
   response (no browser on VM). User opens it on their laptop.
2. Callback hits `127.0.0.1:8085` **on the laptop** → SSH tunnel from laptop:
   `ssh -L 8085:127.0.0.1:8085 <local-user>@<vm-ip>`. Any local VM account
   works (port >1024, unprivileged) — the Hermes service account does NOT need
   to be the SSH login.
3. If callback unreachable, server falls back to **device-code flow**
   (`https://github.com/login/device`) — no tunnel needed.
4. Token lives **in memory only** → lost on every MCP/Hermes restart →
   re-login each restart. Fine interactively; for 24/7 autonomous agents
   consider GitHub App auth (`docs/github-app-auth.md`) instead.

## Identity caveats

- OAuth identity = who authorized the API call; commit author/committer still
  governed by repo `user.name`/`user.email` for local git operations.
- API-created commits have **no Verified badge** (web-flow/SSH signature
  territory). Verify actor via the commit's API fields on a scratch repo first.
