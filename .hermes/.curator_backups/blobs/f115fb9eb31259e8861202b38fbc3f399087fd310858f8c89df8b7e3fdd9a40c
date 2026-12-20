# Local Python Service Deployment, Permission Recovery, and Named Tunnel Routing

## 1. Recovering User Ownership from Root-Owned Extractions (Without Sudo)

When archives or repos are unzipped via GUI file managers running as root (e.g., `admin:///home/<user>/...`), files are owned by `root:root` (mode 755). Running Python services under the regular user will fail with `PermissionError` when creating databases, `.venv`, or logs.

If the user does not have passwordless `sudo`:
- Because the parent directory (e.g., `/home/<user>/tools/`) is owned by the regular user, the user has directory write permissions.
- You can clone/copy the tree to an unprivileged directory:
  ```bash
  mkdir -p /home/<user>/tools/<app>-user
  cp -a /home/<user>/tools/<app>/. /home/<user>/tools/<app>-user/
  mv /home/<user>/tools/<app> /home/<user>/tools/<app>.root-bak
  mv /home/<user>/tools/<app>-user /home/<user>/tools/<app>
  ```
- The resulting directory is 100% user-owned, and the root backup is preserved non-destructively.

## 2. Fast Isolated Python Environment via Standalone `uv`

Avoid relying on global `/usr/bin/python3` which may lack ASGI packages (like `uvicorn` or `fastapi`), and avoid coupling to Hermes's internal agent venv:
```bash
# Using hermes-bundled uv or standalone uv:
~/.hermes/bin/uv venv .venv
~/.hermes/bin/uv pip install --python .venv -r requirements.txt
```
This isolates dependencies in seconds without system package conflicts.

## 3. Persistent Loopback Service via Systemd User Units

Create `~/.config/systemd/user/<app>.service`:
```ini
[Unit]
Description=<App Name> Web Service
After=network.target

[Service]
Type=simple
WorkingDirectory=/home/<user>/tools/<app>
Environment="PATH=/home/<user>/tools/<app>/.venv/bin:/home/<user>/.local/bin:/usr/local/bin:/usr/bin"
Environment="PYTHONUNBUFFERED=1"
ExecStart=/home/<user>/tools/<app>/.venv/bin/python3 run.py
Restart=always
RestartSec=3

[Install]
WantedBy=default.target
```
Enable and start:
```bash
export XDG_RUNTIME_DIR=/run/user/$(id -u)
systemctl --user daemon-reload
systemctl --user enable --now <app>.service
```

## 4. Cloudflare Named Tunnel Public Hostname Redirection

For tunnels running via `--token-file` (remote-managed tunnels):
- The ingress mapping is managed in the Cloudflare Zero Trust Dashboard under **Networks → Tunnels → [Tunnel Name] → Public Hostname**.
- Switching the destination port (e.g., from legacy service port 9200 to new service port 9300) takes effect instantly on the Cloudflare edge without restarting the local `cloudflared` daemon on the server.
