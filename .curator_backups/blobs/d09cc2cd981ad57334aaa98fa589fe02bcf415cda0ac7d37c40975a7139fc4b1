# PC Recovery Pattern: Campus Power Outage

## Scenario
- Campus power outage → Windows PC loses power → both SSH paths fail simultaneously
- Windows SSH (port 22, alias `pa-windows`) → down
- WSL portproxy (port 2222) → down (depends on Windows host networking)
- RustDesk remote access → down
- ARP from VM111 to PC → FAILED (NIC powered off)

## Auto-Recovery on Power Restore
Windows PC configured to **auto-boot on power restore** (BIOS/UEFI "Restore on AC Power Loss" = Power On).

systemd user services in WSL have `[Install] WantedBy=default.target` and are enabled:
- `cloudflared-dev.service` — Cloudflare tunnel for `dev.momominum.tech`
- `cloudflared-sketchbook.service` — Cloudflare tunnel for `app.momominum.tech`
- `sketchbook-dev.service` — Next.js dev server (port 5555)
- `sketchbook-app.service` — Static server (port 3000)

On boot: WSL auto-starts (via Windows startup) → systemd user instance starts → services auto-start in parallel.

## Verification from VM111
After PC back online (pingable):
1. `ssh pa-windows 'wsl.exe -d Ubuntu -u user_06 -- systemctl --user is-active cloudflared-dev.service cloudflared-sketchbook.service sketchbook-dev.service sketchbook-app.service'`
2. `curl -s -o /dev/null -w "%{http_code}" https://dev.momominum.tech && echo " dev" && curl -s -o /dev/null -w "%{http_code}" https://app.momominum.tech && echo " app"`
3. `ssh -i ~/.ssh/id_ed25519_ujang_wsl -p 2222 user_06@10.252.173.211 'systemctl --user is-active ...'`

All four services active within ~1 minute of PC boot. Tunnels healthy (QUIC precheck pass). Both HTTPS endpoints HTTP 200.

## Timeline (This Session)
- **21:31 Nov 15** — VM reboot, services restarted manually, PC online
- **~22:00 Nov 15** — Campus power outage → PC offline
- **08:43 Nov 16** — Power restored → PC auto-boot → all services auto-started
- **08:45 Nov 16** — Verified from VM111: all active, tunnels HTTP 200

## Key Insight for Remote-Access-Safety
**Verified evidence**: Windows host power loss kills BOTH control paths simultaneously (Windows SSH + WSL portproxy). Confirms dependency map in `remote-access-safety` skill: Windows SSH and WSL portproxy share the Windows host as single point of failure. Proxmox console for VM111 cannot recover Windows host — they are separate physical machines.

## Documentation Update
When this occurs:
- Update `INDEX.md` row for project with recovery timestamp and status
- Update `NOW/<project>.md` with recovery event details
- No CHANGELOG entry needed (infrastructure recovery, not user-visible change)