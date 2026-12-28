# 9Router In-Place Upgrade Workflow (Zero Config Re-Setup)

## The Reconfiguration Trap
When upgrading an npm-installed 9Router gateway, running the bare interactive CLI command (`9router`) or restarting without environment variables can cause 9Router to lose track of the existing database. It interprets the run as a fresh first-time installation and launches the interactive setup wizard, prompting the user for a new admin password and wiping or disassociating configured provider accounts (Antigravity, Codex, custom models).

## Safe Upgrade Procedure

All persistent gateway state (connections, OAuth tokens, model catalogs, user passwords) lives in:
```
~/.9router/db/data.sqlite
```

The application files live in npm global directory (e.g. `~/.local/lib/node_modules/9router`). Updating the application does not overwrite the database if executed with locked paths.

### 1. Pre-Upgrade Database Snapshot
Always snapshot the SQLite database before invoking npm:
```bash
cp -v ~/.9router/db/data.sqlite ~/.9router/db/data.sqlite.bak_$(date +%Y%m%d_%H%M%S)
```

### 2. Update Application Package
Update via npm without interactive prompts:
```bash
npm install -g 9router@latest
```
Note: If npm skips postinstall scripts due to `--ignore-scripts` or `allowScripts` configuration:
```bash
node ~/.local/lib/node_modules/9router/hooks/postinstall.js
```
This ensures native SQLite engines and tray runtimes are unpacked before service start.

### 3. Service Restart via systemd
Never start 9Router directly from an interactive shell without environment variables.
Use the systemd user service wrapper (`~/.local/bin/9router-server`), which explicitly enforces:
- `DATA_DIR="/home/agentops/.9router"`
- `PORT="20128"`
- `HOSTNAME="0.0.0.0"`
- Source from `~/.config/9router/9router.env`

Restart command:
```bash
systemctl --user restart 9router
```

### 4. Verification Checklist
- Check listening port: `ss -ltnp | grep 20128` (should bind to `0.0.0.0:20128` within 1–2 seconds).
- Check authentication: `curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:20128/v1/models` (should return `401 Unauthorized` if auth is intact, proving API key protection is active without reset).
- Verify version: `node -e 'console.log(require("/home/agentops/.local/lib/node_modules/9router/package.json").version)'`.
- Verify external ingress: Cloudflare named tunnels (`cloudflared-9router.service`) forward to `127.0.0.1:20128` without modification.
