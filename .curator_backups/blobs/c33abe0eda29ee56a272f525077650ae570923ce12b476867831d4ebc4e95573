# Service Relocation, Tunnel Hostname Hardening, and Dynamic Endpoints

## 1. Non-Breaking Relocation of Hardcoded Service Directories (Symlink Pattern)

When cleaning or organizing disk storage by moving dotfiles/services (e.g., moving `~/.9router` into `~/tools/9router`):
- Services like 9Router often have `DATA_DIR` hardcoded in multiple places:
  1. Systemd unit files (`Environment="DATA_DIR=/home/<user>/.9router"`)
  2. Wrapper binaries (`export DATA_DIR="/home/<user>/.9router"` in `9router-server`)
  3. Internal package fallbacks (`path.join(os.homedir(), ".9router")`)
- Moving the folder directly breaks the daemon immediately.
- **Safe Relocation Technique:** Move the physical directory to the desired folder, then create a symbolic link at the canonical path:
  ```bash
  mv ~/.9router ~/tools/9router
  ln -s ~/tools/9router ~/.9router
  ```
- This keeps home storage tidy while maintaining 100% path compatibility across all service runners and CLI commands.

## 2. Cloudflare Named Tunnel & Host Header Hardening

When deploying FastAPI/Starlette applications behind a Cloudflare Tunnel:
- **TrustedHostMiddleware:** If the app uses `TrustedHostMiddleware`, requests arriving from Cloudflare carry the tunnel domain in the `Host` header (e.g., `Host: kanban.momominum.tech`). Unless explicitly listed in allowed hosts, Starlette returns `400 Bad Request`.
  - Fix: Pass allowed hosts via environment variable, e.g., `Environment="CANOPI_ALLOWED_HOSTS=kanban.momominum.tech,127.0.0.1,localhost"` in the systemd unit.
- **Secure Cookies over Tunnel:** Set `Environment="CANOPI_SECURE_COOKIE=1"` when services require HTTPS cookies through the tunnel.
- **Dynamic Frontend Endpoints:** Ensure client-side UI uses `window.location.origin` and `window.location.host` instead of hardcoded `127.0.0.1` so copy buttons and WebSocket connections dynamically adapt to the public tunnel hostname.
