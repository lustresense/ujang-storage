# Ghost Tunnels and Multi-Host Routing Pitfalls

## The Problem
When running Cloudflare Tunnels across multiple hosts (e.g. VM111 and WSL on PC):
- Multiple daemon instances can register the same tunnel or different tunnels claiming the same public hostnames (e.g., `moments.lustresense.me`).
- If an older tunnel daemon remains running on the VM (e.g. in a background session, user scope, or systemd unit) pointing to an outdated origin or SSH forwarding port (`localhost:4321`), incoming edge traffic may route to the VM tunnel instead of the newer WSL tunnel.
- Symptoms:
  - Changes to WSL tunnel `config.yml` have no effect on external traffic.
  - A domain designated for App B (e.g., Fovene) continues to serve App A (e.g., Khatmine) because the zombie VM tunnel forwards to the old port.
  - Stopping services on WSL causes 502/530 errors via one path while another path unexpectedly keeps serving cached/wrong content.

## Diagnostic Steps
1. **Inspect Cloudflare processes on ALL related hosts**:
   - On VM: `ps aux | grep cloudflared`
   - On WSL: `ps aux | grep cloudflared`
2. **Inspect systemd user units & scopes**:
   - On VM: `systemctl --user list-units | grep -i cloudflared`
   - Check lingering worker scopes: `systemctl --user list-units | grep -i hermes-worker`
3. **Verify active Tunnel IDs and ingress mapping**:
   - Check which tunnel ID owns the DNS CNAME in Cloudflare DNS.
   - Match with `~/.cloudflared/config.yml` or token on the active host.

## Prevention & Resolution
1. **Kill all zombie tunnel runners on the VM before migrating to WSL**:
   ```bash
   pkill -f cloudflared 2>/dev/null || true
   export XDG_RUNTIME_DIR=/run/user/$(id -u)
   systemctl --user stop cloudflared*.service 2>/dev/null
   systemctl --user disable cloudflared*.service 2>/dev/null
   ```
2. **Single Source of Truth**:
   - Run cloudflared strictly on the host where the backend and frontend services execute.
   - Do not maintain concurrent active tunnel configurations with overlapping hostnames across different hosts.
