# Cloudflare Dashboard: Public Hostnames vs Routes

## Common Confusion Point

**Two different tabs in Tunnel detail — do not mix up:**

| Tab | Purpose | Creates DNS? |
|---|---|---|
| **Public Hostnames** (in Tunnel detail) | Maps subdomain → origin (localhost:PORT). **Auto-creates/updates CNAME** in zone DNS pointing to `<tunnel-id>.cfargotunnel.com`. | **YES** — this is what you need for public access |
| **Routes** (Access / Published Applications) | Adds Zero Trust policy (login, email allowlist, etc.) on top of an existing Public Hostname. | NO — only protects, doesn't create DNS |

## Mobile Dashboard Navigation

On mobile browser (HP):
1. Open `https://one.dash.cloudflare.com`
2. Networks → Tunnels → tap tunnel
3. **Tab bar at top** (Overview | Settings | **Public Hostnames** | Routes | Live Logs) — **swipe left** if tabs cut off
4. Or tap `⋮` / `☰` / **More** (top right) → select **Public Hostnames**
5. **Direct URL** (desktop site mode): `https://one.dash.cloudflare.com/accounts/<account-id>/tunnels/<tunnel-id>/public-hostnames`

## Quick Test After Adding Public Hostname

```bash
# Should return CNAME to <tunnel-id>.cfargotunnel.com
dig +short khatmine.lustresense.me

# Should return HTTP 200 (via tunnel)
curl -I https://khatmine.lustresense.me
```

## Session Note (2026-10-20)
User had created Route (Access) but not Public Hostname → DNS empty → "server not found". Added both Public Hostnames → DNS resolved → worked.