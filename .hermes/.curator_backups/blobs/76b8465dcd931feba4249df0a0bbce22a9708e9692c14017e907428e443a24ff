# PC Offline → Tunnel + SSH Failure

## Scenarios

### A. Sleep/Hibernate (Idle Timeout)
Windows PC enters **sleep/hibernate** (default power plan after idle). WSL processes suspend, network stack down, portproxy inactive. Tunnels die because `cloudflared` runs inside WSL user session.

### B. Power Outage (Campus Power Loss) — 2026-11-16
Complete power loss → PC powers off. BIOS/UEFI "Restore on AC Power Loss" = Power On → PC auto-boots when power restored. WSL auto-starts via Windows startup → systemd user instance starts → services auto-start in parallel.

## Symptom (Both Scenarios)
- VM cannot reach PC at `10.252.173.211` on **both** port 22 (Windows SSH) and port 2222 (WSL portproxy)
- `ping` → `Destination Host Unreachable`, `ip neigh` → `FAILED` (ARP failure)
- Cloudflare tunnels (`cloudflared-dev.service`, `cloudflared-sketchbook.service`) stop because they run as WSL systemd user services
- SSH connections return `No route to host`

## Root Cause
Windows host offline = **single point of failure** for both control paths. Windows SSH (port 22) and WSL portproxy (port 2222) both depend on Windows host networking. Proxmox console for VM111 cannot recover Windows host — they are separate physical machines.

## Evidence from Session (2026-11-16) — Power Outage
- **Last success**: 2026-11-15 21:31 WIB — `sketchbook-dev.service` restarted manually, tunnels healthy
- **Failure detected**: 2026-11-16 05:14 WIB — ARP FAILED, both SSH ports unreachable
- **Power outage ~22:00 Nov 15** → PC offline ~8 hours
- **Power restore 08:43 Nov 16** → PC auto-boot → all services auto-started (systemd user services enabled with `WantedBy=default.target`)
- **Verified 08:45**: All 4 services active, both tunnels HTTP 200

## Verification Steps
1. `ping 10.252.173.211` from VM — confirms L3 reachability
2. `ip neigh show 10.252.173.211` — `FAILED` = ARP not resolving (L2 down)
3. `ssh pa-windows 'echo test'` — tests Windows SSH (port 22)
4. `ssh -p 2222 user_06@10.252.173.211 'echo test'` — tests WSL portproxy (port 2222)
5. Both fail together → PC offline, not SSH config issue

## Recovery
- **Sleep**: Wake PC physically (keyboard/mouse/WoL) → tunnels auto-restart via systemd (`Restart=on-failure`)
- **Power outage**: PC auto-boots on AC restore (BIOS setting) → WSL auto-starts → systemd user services auto-start
- Verify: `systemctl --user is-active cloudflared-dev.service cloudflared-sketchbook.service sketchbook-dev.service sketchbook-app.service`
- Verify tunnels: `curl -s -o /dev/null -w "%{http_code}" https://dev.momominum.tech && curl -s -o /dev/null -w "%{http_code}" https://app.momominum.tech`

## Prevention
- Windows Power Options → **Never sleep** (when 24/7 tunnel needed)
- BIOS/UEFI → "Restore on AC Power Loss" = **Power On** (for auto-boot after outage)
- Or configure **Wake-on-LAN** from VM (`etherwake` / `wol` if NIC supports)
- Monitor with cron job that pings PC and alerts on failure

## Note
This is **not** a VM/network config issue. Do not troubleshoot SSH keys, portproxy rules, or firewall when both ports fail simultaneously with ARP failure. Check PC power state first.

## Key Insight for remote-access-safety
**Verified evidence**: Windows host power loss kills BOTH control paths simultaneously (Windows SSH + WSL portproxy). Confirms dependency map in `remote-access-safety` skill: Windows SSH and WSL portproxy share the Windows host as single point of failure. Proxmox console for VM111 cannot recover Windows host — they are separate physical machines.