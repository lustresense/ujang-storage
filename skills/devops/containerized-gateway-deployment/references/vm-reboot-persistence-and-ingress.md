# VM Reboot Persistence and Multi-Subdomain Tunnel Ingress

## Headless Persistence on Academic / Shared VMs

Shared academic VMs (such as university department / prodi servers) are frequently powered down, rebooted, or restarted without warning. For critical background services (like local LLM API gateways such as 9router):

1. **Systemd User Linger**:
   Verify or enable lingering for the service user so user-level units run without an active interactive login:
   ```bash
   loginctl show-user <username> | grep Linger
   # If Linger=no:
   sudo loginctl enable-linger <username>
   ```

2. **User Systemd Service Unit**:
   Place unit file in `~/.config/systemd/user/<service>.service` (e.g. `9router.service`):
   ```ini
   [Unit]
   Description=9Router Local AI Gateway
   After=network-online.target
   Wants=network-online.target

   [Service]
   Type=simple
   ExecStart=/path/to/server-entrypoint
   WorkingDirectory=/home/<username>
   Restart=always
   RestartSec=3
   StandardOutput=journal
   StandardError=journal

   [Install]
   WantedBy=default.target
   ```
   Enable and start:
   ```bash
   systemctl --user daemon-reload
   systemctl --user enable --now <service>.service
   ```

## Multiplexed Named Cloudflare Tunnel

Do not deploy separate `cloudflared` daemons for each service. A single named tunnel process (~45–90 MB RAM, 0.03% CPU) can route multiple public subdomains via ingress rules:
- `gateway.domain.tld` -> `http://localhost:20128`
- `app.domain.tld` -> `http://localhost:3000`

Cloudflare Named Tunnel natively supports Server-Sent Events (SSE) required for LLM token streaming, unlike ephemeral Quick Tunnels.
