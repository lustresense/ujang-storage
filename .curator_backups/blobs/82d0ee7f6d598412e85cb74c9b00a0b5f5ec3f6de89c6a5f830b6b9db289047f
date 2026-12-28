# 9Router In-Place Upgrade Protocol (Zero Reconfig & Zero Loss)

## Problem Pattern
When upgrading 9Router via npm, users may fear that updating the package wipes credentials, custom models, and triggers the first-time setup wizard. 
This happens ONLY if `9router` is launched directly without the environment variable `DATA_DIR="$HOME/.9router"`, causing it to initialize an empty database at a default path.

## Verified Safe In-Place Upgrade

In this environment, 9Router runs as a systemd user service (`9router.service`) wrapping `/home/agentops/.local/bin/9router-server`, which hardcodes:
- `DATA_DIR="/home/agentops/.9router"`
- `PORT="20128"`
- `source /home/agentops/.config/9router/9router.env`

All provider connections (Antigravity Google OAuth, Codex tokens, custom models, API keys) live strictly inside SQLite:
`~/.9router/db/data.sqlite`

### Step-by-Step Upgrade Procedure

```bash
# 1. Snapshot database backup (takes < 1 second)
cp -v ~/.9router/db/data.sqlite ~/.9router/db/data.sqlite.bak_$(date +%Y%m%d_%H%M%S)

# 2. Pull the latest npm package globally
npm install -g 9router@latest

# 3. Trigger sqlite/tray runtime warm-up if prompted by postinstall
node ~/.local/lib/node_modules/9router/hooks/postinstall.js 2>/dev/null || true

# 4. Restart the user service (downtime is ~1-2 seconds)
systemctl --user restart 9router

# 5. Verify service health and port listening
systemctl --user status 9router --no-pager
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:20128/v1/models
# (Should return 401 Unauthorized without auth key, confirming API is actively protecting endpoints)
```

### Invariants Preserved
- Upstream credentials & OAuth tokens remain valid and active.
- Cloudflare Named Tunnel (`cloudflared-9router.service`) continues routing to `127.0.0.1:20128` without modification.
- Custom models injected in SQLite `kv` table persist.
