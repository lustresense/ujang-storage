# VM-Side Named Tunnel with SSH Port Forwarding (Alternative Pattern)

## When to use
- VM has stable internet and cloudflared binary
- Quick setup without installing on WSL
- Owner prefers keeping WSL clean (no extra services)
- Works well with existing SSH LAN (VM→WSL already configured)

## Architecture
```
Internet → Cloudflare Edge → Named Tunnel (VM) → SSH Forward (VM:4321/4322) → WSL:4321/4322 (apps)
```

## Steps (from session)

### 1. On VM: Login & create named tunnel
```bash
cloudflared tunnel login  # browser auth
cloudflared tunnel create fovene-moments
```

### 2. Route DNS to tunnel
```bash
cloudflared tunnel route dns fovene-moments moments.lustresense.me
cloudflared tunnel route dns fovene-moments moments-api.lustresense.me
```

### 3. VM config: ingress to localhost ports
```yaml
# ~/.cloudflared/config.yml
tunnel: <tunnel-id>
credentials-file: ~/.cloudflared/<tunnel-id>.json
ingress:
  - hostname: moments.lustresense.me
    service: http://localhost:4321
  - hostname: moments-api.lustresense.me
    service: http://localhost:4322
  - service: http_status:404
```

### 4. SSH port forward VM→WSL (background)
```bash
ssh -i ~/.ssh/id_ed25519_ujang_wsl -L 4321:localhost:4321 -L 4322:localhost:4322 -N user_06@10.252.173.211 -p 2222
```

### 5. Run tunnel on VM
```bash
cloudflared tunnel run fovene-moments
```

### 6. Run apps on WSL (via SSH)
```bash
export PATH="/home/user_06/.nvm/versions/node/v20.20.2/bin:$PATH"
cd /home/user_06/projects/fovene-moments-astro
npm run dev
```

## Tradeoffs vs WSL-side tunnel

| Aspect | VM-side (this) | WSL-side (skill default) |
|--------|----------------|-------------------------|
| Setup speed | Faster (cloudflared already on VM) | Need install on WSL |
| Reliability | SSH tunnel can drop; need watchdog | Native on WSL, survives VM restarts |
| Config location | VM `~/.cloudflared` | WSL `~/.config/cloudflared` |
| Token exposure risk | Lower (no token in chat) | Same |
| PC sleep/wake | SSH tunnel breaks | Tunnel recovers automatically |
| Port conflicts | Use different local ports | Native localhost on WSL |

## Gotchas from session

1. **Vite dev server needs `allowedHosts`** in astro.config.mjs for named tunnel hostname
2. **Proxy `/api` to port 4322** via Vite proxy for single-domain setup
3. **DNS propagation** takes ~30-60s after `route dns`
4. **SSH tunnel exit code 255** = port conflict (another ssh process holding ports) — kill old first
5. **npm not in PATH** on WSL non-interactive — export PATH with nvm node bin

## Verification checklist
- [ ] `curl http://localhost:4321` on VM returns Astro HTML
- [ ] `curl http://localhost:4322/api/health` on VM returns JSON
- [ ] `curl https://moments.lustresense.me` returns page
- [ ] `curl https://moments.lustresense.me/api/health` returns JSON
- [ ] `dig moments.lustresense.me` resolves to Cloudflare IPs