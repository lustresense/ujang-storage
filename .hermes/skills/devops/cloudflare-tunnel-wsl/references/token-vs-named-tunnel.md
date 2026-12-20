# Token-based (Quick) vs Named Tunnel — Critical Distinction

## Summary (2026-10-20 session)
User created token-based tunnel via `cloudflared service install <token>` → **Public Hostnames tab MISSING in dashboard** → frustrated. Root cause: token-based (Quick) tunnels do NOT expose Public Hostnames tab in Cloudflare Zero Trust dashboard.

## Comparison

| Aspect | Token-based (Quick Tunnel) | Named Tunnel |
|--------|---------------------------|--------------|
| Creation | `cloudflared service install <token>` or `tunnel run --token-file` | `cloudflared tunnel login` → `cloudflared tunnel create <name>` |
| Auth | Token string (base64) | Origin cert (`~/.cloudflared/cert.pem`) |
| Credentials | Token only | Credentials file (`~/.cloudflared/<tunnel-id>.json`) |
| **Public Hostnames tab** | **❌ NOT AVAILABLE** | **✅ AVAILABLE** |
| Dashboard route management | ❌ No — only via CLI `tunnel route dns` | ✅ Yes — UI + CLI |
| Edit origin URL/port/path in UI | ❌ No | ✅ Yes |
| DNS CNAME auto-create | Only via CLI `tunnel route dns` | UI (Public Hostnames) + CLI |
| Best for | Quick demos, ephemeral | Production, long-lived, UI management |

## Creating a Named Tunnel (WSL)

```bash
# 1. Login (opens browser, wait for "Successfully logged in")
cloudflared tunnel login

# 2. Create named tunnel
cloudflared tunnel create khatmine-tunnel

# 3. Route DNS (auto-creates CNAME + Public Hostname in dashboard)
cloudflared tunnel route dns khatmine-tunnel khatmine.lustresense.me --url http://localhost:4321

# 4. Install service with credentials file (not token)
cloudflared service install --credentials-file ~/.cloudflared/<TUNNEL_ID>.json
```

## Login Flow Critical Step

Run `cloudflared tunnel login` → opens URL in browser → **MUST WAIT for "Successfully logged in" / "You have successfully logged in"** before closing tab. Cert.pem saved to `~/.cloudflared/cert.pem`. If closed early, cert not saved → `cloudflared tunnel create` fails with "No file cert.pem".

## Dashboard Navigation (Mobile/Desktop)

**Zero Trust Dashboard:** `https://one.dash.cloudflare.com` (NOT `dash.cloudflare.com`)

- Networks → Tunnels → click tunnel → **Public Hostnames tab** (3rd tab: Overview | Settings | Public Hostnames | Routes | Live Logs)
- **Mobile Safari:** tab bar may be cut off → swipe left on tab bar, or tap `⋮`/`☰` → Public Hostnames, or enable Desktop Site mode
- **Direct URL:** `https://one.dash.cloudflare.com/tunnels/<tunnel-id>/public-hostnames`

## Common Confusion: Routes vs Public Hostnames

| Tab | Purpose | Creates DNS? |
|---|---|---|
| **Public Hostnames** (in Tunnel detail) | Maps subdomain → origin. Auto-creates CNAME in zone. | **YES** |
| **Routes** (Access / Published Applications) | Adds Zero Trust policy (login, allowlist) on existing Public Hostname. | NO |

User had created Route (Access) but not Public Hostname → DNS empty → "server not found".

## Session Lesson (2026-10-20)

User frustration from: token-based tunnel → no Public Hostnames tab → can't edit origin in UI → stuck with localhost. Solution: create Named Tunnel for UI management, or use CLI `tunnel route dns` for token-based.