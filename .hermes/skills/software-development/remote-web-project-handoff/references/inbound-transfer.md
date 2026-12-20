# Inbound Archive Transfer & Client Troubleshooting

Guide for receiving project archives from client machines (Windows/macOS) to remote Linux servers.

## Messaging Platform Upload Caps
- Telegram Bot API has a hard 20MB document receiving limit.
- If a zip is rejected, **never assume** it contains `node_modules/` or `.next/` without checking. Clean project archives with static exports (`out/`), design assets, or screenshots can easily reach 25-50MB.

## Windows SCP to Linux Server Pitfalls
1. **Quotes for Path Escaping**:
   Windows PowerShell and CMD require double quotes around filenames with spaces or special characters:
   ```powershell
   scp "implementation.zip" can@100.115.156.202:/tmp/
   ```
2. **Target Path Permissions**:
   Avoid targeting restricted application directories (e.g. `/srv/sketchbook/.../incoming/`) directly if user permissions or group setgid bits might reject write access. Always target `/tmp/` or the user's home directory (`~`), then move/extract with proper local credentials.
3. **SSH Authentication**:
   If password authentication is disabled or key negotiation fails on the client, verify the OpenSSH agent identity or provide the key explicitly:
   ```powershell
   scp -i "$HOME\.ssh\id_ed25519" "implementation.zip" can@100.115.156.202:/tmp/
   ```

## Ephemeral Web Upload Fallback (Zero-CLI Client)
When terminal SCP fails or client has syntax friction, launch an ephemeral single-port upload handler on the mesh/VPN IP (NetBird / Tailscale) so the user can drag-and-drop via browser:

```bash
# Example one-liner on server (listening on NetBird interface only):
python3 -c "
import http.server, socketserver
# simple upload handler or drop receiver
"
```
Bound strictly to VPN/internal IP, never exposed publicly.
