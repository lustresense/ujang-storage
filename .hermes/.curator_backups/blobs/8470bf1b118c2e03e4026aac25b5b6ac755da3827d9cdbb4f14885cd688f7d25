# Token Regeneration After Exposure

## Why Regenerate
Token pasted in chat (Telegram, logs, etc.) = **compromised**. Anyone with token can run tunnel on your account.

## Steps to Regenerate

### 1. Cloudflare Dashboard
1. Go to **Zero Trust → Networks → Tunnels**
2. Click your tunnel (`0272f087-bbcc-4a92-8983-071c81d8c482`)
3. Click `...` (three dots) → **Regenerate token**
4. Copy new token (starts with `eyJ...`)

### 2. Update WSL File
```bash
ssh user_06@10.252.173.211 -p 2222
# On WSL:
echo "<NEW_TOKEN>" > ~/.config/cloudflared/demo.tunnel-token
chmod 600 ~/.config/cloudflared/demo.tunnel-token
```

### 3. Restart Service
```bash
# On WSL:
export XDG_RUNTIME_DIR=/run/user/$(id -u)
systemctl --user restart cloudflared-demo.service
sleep 5
systemctl --user status cloudflared-demo.service --no-pager
```

### 4. Verify
- Logs show `Registered tunnel connection` with new connector ID
- Routes still work (dashboard routes unchanged)

## Prevention
- **Never paste token in chat** — use `nano ~/.config/cloudflared/demo.tunnel-token` on WSL
- If sharing with team: use password manager or secure file transfer
- Rotate tokens periodically (e.g., quarterly)

## Token Anatomy (for reference)
```
eyJhIjoiYmE2MjkzYmQ1NmViNGQyNDkyYmNmZTA2MGI0YzQwYTQiLCJ0IjoiMDI3MmYwODctYmJjYy00YTkyLTg5ODMtMDcxYzgxZDhjNDgyIiwicyI6Ik1XVmhZakE1TnpjdE1USXdNQzAwTjJOa0xUa3paakV0WkdReE5USXdNV1kzWldFMCJ9
```
Decodes to:
- `a` (account tag): `ba6293bd56eb4d2492bcf...`
- `t` (tunnel ID): `0272f087-bbcc-4a92-8983-071c81d8c482`
- `s` (secret): base64 secret key

**Only the tunnel ID (`t`) is safe to share.** Account tag and secret must stay private.