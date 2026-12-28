# Dev Named Tunnel Workflow (config-file based)

## When to use
- Dev/staging environments where you want UI management (Public Hostnames tab) but don't need full production token tunnel
- Quick setup without Cloudflare dashboard login for every new dev hostname
- Team workflows where credentials file can be shared (not tokens)

## Pattern used in 2026-10-27 session

### 1. Create named tunnel (one-time, needs `cloudflared tunnel login` done)
```bash
cloudflared tunnel create sketchbook-dev
# → credentials file at ~/.cloudflared/<tunnel-id>.json
```

### 2. Create config.yml with ingress rules
```yaml
# ~/.cloudflared/config-dev.yml
tunnel: <tunnel-id>
credentials-file: /home/user_06/.cloudflared/<tunnel-id>.json

ingress:
  - hostname: dev.momominum.tech
    service: http://localhost:5555
  - service: http_status:404
```

### 3. Create systemd user service
```ini
# ~/.config/systemd/user/cloudflared-dev.service
[Unit]
Description=Cloudflare Named Tunnel for Sketchbook Universe Dev (dev.momominum.tech)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
ExecStart=/home/user_06/.cloudflared/cloudflared tunnel --config /home/user_06/.cloudflared/config-dev.yml run sketchbook-dev
Restart=always
RestartSec=5s

[Install]
WantedBy=default.target
```

### 4. Enable and start
```bash
export XDG_RUNTIME_DIR=/run/user/$(id -u)
systemctl --user daemon-reload
systemctl --user enable --now cloudflared-dev.service
systemctl --user status cloudflared-dev.service
```

### 5. Add DNS record (manual in Cloudflare Dashboard — one-time)
**This is the only manual step needed.**
- Cloudflare Dashboard → DNS Records → Add
- Type: **CNAME**
- Name: `dev`
- Target: `<tunnel-id>.cfargotunnel.com` (e.g., `b3cb9905-110d-4e31-bbd6-b4b34edcc370.cfargotunnel.com`)
- Proxy: **Proxied** (orange cloud)
- TTL: Auto

**Why `tunnel route dns` failed:** It requires authenticated access to the DNS zone (account must own `momominum.tech` zone). Service token used for production tunnel doesn't have DNS admin scope for this zone. Manual dashboard add is faster for one-off dev hostnames.

## Comparison: Three Tunnel Types

| Type | Auth | Dashboard UI | DNS Management | Use Case |
|------|------|--------------|----------------|----------|
| Quick (token) | Tunnel token | ❌ No Public Hostnames | CLI only (`route dns`) | Ephemeral demos |
| **Named (config-file)** | Origin cert + credentials file | ✅ Full Public Hostnames | Dashboard + CLI | **Dev/staging, long-lived** |
| Named (service install) | Credentials file via `service install` | ✅ | Dashboard + CLI | Production WSL services |

## Key learnings from 2026-10-27
- `cloudflared tunnel route dns` fails with "Authentication error" when the logged-in account doesn't own the DNS zone — manual dashboard add works
- Config-file approach (`--config config.yml run <name>`) is more transparent than `service install` for debugging
- Multiple named tunnels can run simultaneously (different ports, different hostnames) via separate systemd services
- Token-based production tunnel (`PA PA PA`) and named dev tunnel (`sketchbook-dev`) coexist on same machine