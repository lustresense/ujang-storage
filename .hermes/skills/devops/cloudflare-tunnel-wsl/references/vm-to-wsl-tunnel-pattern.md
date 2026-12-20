# VM → WSL → Cloudflare Tunnel Pattern

## When to use
- Apps run on **remote VM** (not WSL)
- WSL has Cloudflare Tunnel credentials & internet access
- SSH VM → WSL works (reverse tunnel from WSL perspective)
- Want to avoid running cloudflared on the VM (simpler ops, single tunnel endpoint)

## Architecture
```
VM (apps: :4321, :4322) 
  ── SSH -R 4321:localhost:4321 -R 4322:localhost:4322 ──►
WSL (cloudflared --url http://localhost:4321 --url http://localhost:4322)
  ── Cloudflare Tunnel ──► Internet
```

## Setup (this session's working config)

### 1. On WSL: cloudflared with token + multiple --url flags
```bash
# ~/.config/systemd/user/cloudflared-moments.service
[Unit]
Description=Cloudflare Tunnel for Moments (VM→WSL)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
ExecStart=/home/user_06/cloudflared tunnel run \
  --token-file /home/user_06/.config/cloudflared/moments.tunnel-token \
  --url http://localhost:4321 \
  --url http://localhost:4322
Restart=always
RestartSec=5

[Install]
WantedBy=default.target
```

### 2. On WSL: SSH reverse tunnel FROM WSL to VM (persistent)
```bash
# Run on WSL (background)
ssh -i ~/.ssh/id_ed25519_ujang_wsl \
  -o ExitOnForwardFailure=yes \
  -o ServerAliveInterval=30 \
  -o ServerAliveCountMax=3 \
  -R 4321:localhost:4321 \
  -R 4322:localhost:4322 \
  -N user_06@10.252.173.211 -p 2222
```

**Key flags:**
- `-R` = reverse tunnel (VM port → WSL localhost)
- `ExitOnForwardFailure=yes` = fail fast if ports busy
- `ServerAliveInterval/CountMax` = keep alive, detect drops

### 3. On VM: Apps bind to 0.0.0.0 (not 127.0.0.1)
```bash
# Astro dev
astro dev --host 0.0.0.0 --port 4321

# Node API
node server/index.js  # must listen on 0.0.0.0:4322
```

## DNS Config (Cloudflare Dashboard)
| Subdomain | Protocol | Origin |
|-----------|----------|--------|
| moments.lustresense.me | HTTP | http://localhost:4321 |
| moments-api.lustresense.me | HTTP | http://localhost:4322 |

**Note**: We later consolidated to single domain `moments.lustresense.me` with Vite proxy `/api` → `http://localhost:4322` in `astro.config.mjs`. The second hostname (`moments-api`) is no longer needed but DNS record exists.

## Vite Proxy Config (single-domain approach)
```js
// astro.config.mjs
export default defineConfig({
  server: {
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:4322',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
});
```
**Critical**: `changeOrigin: true` + `rewrite` required. Without them, proxy fails with 502/connection refused.

## Pitfalls encountered

| Issue | Cause | Fix |
|-------|-------|-----|
| `curl localhost:4321/api/health` → connection refused | Vite proxy not rewriting path | Add `rewrite` to strip `/api` prefix |
| Public API returns 502 | `changeOrigin: false` (default) sends Host: localhost:4321 to API | Set `changeOrigin: true` |
| SSH tunnel "Address already in use" | Previous tunnel didn't clean up | `pkill -f "ssh.*4321.*4322"` before restart |
| Astro dev binds to 127.0.0.1 only | Default `--host` is localhost | Explicit `--host 0.0.0.0` |
| Node API binds to 127.0.0.1 only | Default `listen(4322)` binds localhost | `server.listen(4322, '0.0.0.0')` |

## Comparison: This pattern vs Standard WSL pattern

| Aspect | Standard (apps on WSL) | This session (apps on VM) |
|--------|------------------------|---------------------------|
| cloudflared runs on | WSL | WSL |
| Apps run on | WSL | VM |
| Tunnel direction | cloudflared → WSL localhost | cloudflared → WSL localhost (fed by SSH -R) |
| SSH tunnel | Not needed | WSL → VM (reverse) |
| Port exposure | Direct | Via SSH tunnel |
| Failure modes | cloudflared restart | SSH tunnel drop + cloudflared restart |
| Token security | On WSL | On WSL (better) |

## When to prefer each

**Standard (apps on WSL)**: Simpler, fewer moving parts. Use when apps can run on WSL.

**VM→WSL pattern**: Use when:
- Apps must run on VM (GPU, specific OS, existing infrastructure)
- VM has no direct internet / Cloudflare access
- WSL is the trusted tunnel endpoint
- Single tunnel for multiple VMs possible

## Related files
- `references/cloudflared-flags-by-version.md` — flag compatibility
- `references/token-regeneration.md` — rotate token if exposed
- Main skill: `cloudflare-tunnel-wsl` — standard pattern