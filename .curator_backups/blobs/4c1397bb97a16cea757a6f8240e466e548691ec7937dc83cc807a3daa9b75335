---
name: cloudflare-tunnel-wsl
description: Run cloudflared on WSL where apps live; skip VM bridge.
trigger: Expose WSL-hosted apps via Cloudflare Tunnel from VM.
---

# Cloudflare Tunnel on WSL (orchestrated from VM)

## When to use
- Apps run on WSL/PC (dev servers, Astro, Node, etc.)
- VM manages infrastructure/ops but shouldn't be the tunnel endpoint
- Previous SSH tunnel bridge (VM `localhost:PORT` → WSL) proved fragile (drops, restart needed)

## Architecture principle
**Run cloudflared where the apps run.** Origin = `localhost:PORT` on WSL. No SSH tunnel bridge needed. Tunnel survives PC sleep/wake better than VM→WSL bridge.

## Prerequisites
- SSH access VM → WSL (key at `~/.ssh/id_ed25519_ujang_wsl`, port 2222)
- WSL has internet (outbound 443, 7844 UDP for QUIC; HTTP/2 fallback works if UDP blocked)
- Token from Cloudflare Zero Trust dashboard (Networks → Tunnels → token)

## Steps

### 1. Stop any VM-side cloudflared
```bash
# On VM
export XDG_RUNTIME_DIR=/run/user/$(id -u)
systemctl --user stop cloudflared-demo.service 2>/dev/null
systemctl --user disable cloudflared-demo.service 2>/dev/null
```

### 2. Install cloudflared on WSL
```bash
# On WSL (via SSH)
curl -fsSL https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 -o ~/cloudflared
chmod +x ~/cloudflared
~/cloudflared --version  # verify
```

### 3. Create token file on WSL (chmod 600)
```bash
# On WSL
mkdir -p ~/.config/cloudflared
umask 077
cat > ~/.config/cloudflared/demo.tunnel-token <<'EOF'
<PASTE_TOKEN_HERE>
EOF
chmod 600 ~/.config/cloudflared/demo.tunnel-token
```

### 4. Create systemd user service on WSL
```bash
# On WSL
cat > ~/.config/systemd/user/cloudflared-demo.service <<'EOF'
[Unit]
Description=Cloudflare Tunnel for <app-names>
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
# Use --token-file + --url flags (works on cloudflared 2026.10.1+)
ExecStart=/home/user_06/cloudflared tunnel run --token-file /home/user_06/.config/cloudflared/demo.tunnel-token --url http://localhost:4321 --url http://localhost:4322
Restart=always
RestartSec=5

[Install]
WantedBy=default.target
EOF
```

### 5. Enable and start
```bash
# On WSL
export XDG_RUNTIME_DIR=/run/user/$(id -u)
systemctl --user daemon-reload
systemctl --user enable cloudflared-demo.service
systemctl --user start cloudflared-demo.service
sleep 10
systemctl --user status cloudflared-demo.service --no-pager
```

### 6. Verify connection
Look for in logs:
- `Registered tunnel connection connIndex=0 ... protocol=http2` (or quic)
- `precheck complete ... suggested_protocol=http2`
- `Active: active (running)`

### 7. Configure routes in Cloudflare Dashboard
- Networks → Tunnels → click tunnel → Public Hostname → Add
- Subdomain `khatmine` → HTTP → `http://localhost:4321`
- Subdomain `fovene` → HTTP → `http://localhost:4322`

### 8. **CRITICAL: Regenerate token if exposed in chat**
Token was pasted in Telegram → must regenerate in dashboard:
```
# On WSL
echo "<NEW_TOKEN>" > ~/.config/cloudflared/demo.tunnel-token
chmod 600 ~/.config/cloudflared/demo.tunnel-token
export XDG_RUNTIME_DIR=/run/user/$(id -u)
systemctl --user restart cloudflared-demo.service
```

## Common pitfalls
| Issue | Cause | Fix |
|-------|-------|-----|
| `service install` permission denied | Needs `/etc/cloudflared` (root) | Use user service with `--token-file --url` instead |
| `--token-file` flag not defined | Old cloudflared version | Use `cloudflared tunnel run --token-file ...` (subcommand `run` has it) |
| `--config` + `--token-file` conflict | Both specify origins | Use `--token-file --url --url` only, no config.yml |
| QUIC failed, HTTP/2 works | UDP 7844 blocked | Acceptable; tunnel works over HTTP/2 |
| Service shows "activating (auto-restart)" | Flag conflict / help printed | Check `ExecStart` flags; test manual run first |
| Tunnel connected but routes 502 | App not running on WSL port | Verify `curl http://localhost:4321` on WSL returns 200 |

## Token security
- **Never paste token in chat** — use `nano ~/.config/cloudflared/demo.tunnel-token` on WSL
- If token exposed: regenerate immediately in dashboard, update file, restart service
- File perms: `chmod 600` (owner read/write only)

## References
- `references/cloudflared-flags-by-version.md` — flag differences across versions
- `references/token-regeneration.md` — steps to rotate token after exposure
- `references/gateway-supervised-tunnel-respawn.md` — hostname serves wrong app intermittently because the Hermes gateway respawns a rogue connector with a stale ingress; fix by repointing the gateway's config.yml so respawn is harmless.