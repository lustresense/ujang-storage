# 9Router & Hermes Full Migration & Backup Guide

This reference details how to perform a 100% stateful migration of both 9Router and Hermes Agent from a temporary host (e.g. lab/server) to a permanent home server or new machine without losing OAuth credentials, usage history, models, or configurations.

---

## 1. 9Router Full State Backup & Migration

All persistent gateway state in 9Router is decoupled from the npm package code and resides in user data directories.

### Critical Artifacts to Preserve
1. **Application Data Directory (`~/.9router/`)**:
   - `db/data.sqlite` (plus `-wal` and `-shm` sidecars): Stores all SQLite tables:
     - `providerConnections`: OAuth refresh tokens and credentials (Codex, Antigravity, Claude, etc.).
     - `usageHistory` & `usageDaily`: Token consumption and request records.
     - `apiKeys`: Generated remote client access keys (`sk-...`).
     - `settings`: Ingress policies, token-saver, caveman mode.
     - `kv`, `combos`, `providerNodes`: Custom models, fallback sequences.
   - `machine-id`: 64-byte machine identifier used as a seed for HMAC key derivation. If lost, existing generated client API keys may fail validation.
   - `jwt-secret`: Session signing secret for web dashboard sessions.
   - `model-catalog.json`: Cached provider model capability map.
2. **Configuration & Service Environment**:
   - `~/.config/9router/9router.env`: Port (`PORT=20128`), bind address (`HOSTNAME=0.0.0.0`), data path overrides.
   - `~/.config/systemd/user/9router.service`: Unit definition and PATH wrappers.

### Backup Procedure (Source Machine)
Stop the service cleanly to flush the SQLite write-ahead log (WAL) before archiving:
```bash
systemctl --user stop 9router
tar -czvf ~/9router-full-backup-$(date +%Y%m%d).tar.gz \
  -C ~ .9router .config/9router
systemctl --user start 9router
```
*Security Note: The resulting archive contains plaintext OAuth refresh tokens and API secrets. Do not commit to git. Transfer via encrypted channels (SCP, age/GPG, or private network).*

### Restore Procedure (Target Machine)
1. Install Node.js (v18+) and global 9Router package:
   ```bash
   npm install -g 9router@latest
   # If npm postinstall scripts are restricted:
   node ~/.local/lib/node_modules/9router/hooks/postinstall.js
   ```
2. Unpack backup into target user home:
   ```bash
   tar -xzvf 9router-full-backup-*.tar.gz -C ~
   ```
3. Set up the systemd user service (`~/.config/systemd/user/9router.service`):
   ```ini
   [Unit]
   Description=9router Gateway Service
   After=network-online.target

   [Service]
   Type=simple
   ExecStart=/usr/local/bin/9router-server # Or ~/.local/bin/9router-server
   WorkingDirectory=%h
   Environment="DATA_DIR=%h/.9router"
   Restart=always
   RestartSec=5

   [Install]
   WantedBy=default.target
   ```
4. Enable and start:
   ```bash
   systemctl --user daemon-reload
   systemctl --user enable --now 9router
   ```
5. Verification:
   - Check listening port: `ss -ltnp | grep 20128`
   - Test authenticated models: `curl -H "Authorization: Bearer <KEY>" http://127.0.0.1:20128/v1/models`

---

## 2. Hermes Agent Migration

Hermes provides built-in machine-level backup and restore commands.

### Backup (Source Machine)
```bash
hermes backup
```
- Creates a complete zip archive (`~/hermes-backup-<timestamp>.zip`) of `~/.hermes/`.
- Includes:
  - Global `config.yaml`
  - `.env` (API keys and credentials)
  - `auth.json` (OAuth tokens)
  - `state.db` (session histories, messages, FTS5 index)
  - `memories/` (`MEMORY.md`, `USER.md`)
  - `skills/` (all installed/custom skills)
  - All isolated profiles (`profiles/*`)

### Restore (Target Machine)
1. Install Hermes Agent via the official shell installer:
   ```bash
   curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash
   ```
2. Import the backup archive:
   ```bash
   hermes import ~/hermes-backup-<timestamp>.zip
   ```
3. Verify profiles and models:
   ```bash
   hermes profile list
   hermes config
   hermes chat -q "ping"
   ```

---

## 3. Cloudflare Tunnel Ingress Re-Pointing

When moving to a home server, existing public domains (`https://9router.domain.tech`) can be preserved without reconfiguring client IDEs:
1. Install `cloudflared` on the new home server.
2. Transfer tunnel credentials (`~/.cloudflared/<tunnel-id>.json`) or log in via `cloudflared tunnel login`.
3. Route the hostname to the local port:
   ```bash
   cloudflared tunnel run --url http://127.0.0.1:20128 <tunnel-name>
   ```
4. Clients (Roo Code, Continue, CLI tools) continue using the exact same Base URL and API key without modification.
