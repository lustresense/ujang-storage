# Cloudflare Tunnel Multi-Subdomain & Zero-Downtime Gateway Setup

This guide documents the proven end-to-end workflow for connecting a local AI gateway (like 9Router or OmniRoute) and auxiliary web services to a custom domain (e.g. from get.tech, Namecheap, etc.) via a single Cloudflare Named Tunnel, alongside zero-disruption systemd autostart rules.

---

## 1. Domain Registrar to Cloudflare Nameserver Delegation (e.g. get.tech)

When configuring a custom domain managed via an external registrar:
1. **Add Site in Cloudflare**:
   - In Cloudflare Dashboard, click **Add a domain** / **Add Site**, enter the root domain, and select the **Free** tier ($0/month).
   - Retrieve the two assigned Cloudflare nameservers (e.g. `*.ns.cloudflare.com`).
2. **Update Registrar Nameservers**:
   - In registrar panel (e.g. `manage.get.tech/login`), navigate to **Manage Nameservers** for the domain.
   - Switch from default registrar DNS to **Custom Nameservers** and paste the Cloudflare NS pairs.
   - Wait for DNS propagation (~5–15 minutes until status turns *Active* in Cloudflare).

---

## 2. Multiplexing Multiple Services on One Tunnel (Zero Extra Resource)

A single `cloudflared` daemon process handles multiple domains/subdomains without running multiple containers:
- **Resource Footprint**: Memory usage remains lightweight (~45–90 MB RAM, <0.1% CPU) regardless of whether 1 or 10 subdomains are mapped.
- **Protocol**: Traffic is multiplexed over an outbound QUIC/HTTP2 tunnel connection to Cloudflare edge.
- **Zero Local Reconfiguration**: Using the **Cloudflare Zero Trust Web Dashboard** (Networks -> Tunnels -> Public Hostnames), additional routes can be added instantly without touching server configuration or restarting the tunnel daemon:
  - `9router.yourdomain.tech` -> `http://localhost:20128` (LLM API & Web UI)
  - `app.yourdomain.tech` -> `http://localhost:3000` (Web application)
  - `api.yourdomain.tech` -> `http://localhost:8080` (Backend service)

---

## 3. Server-Side Tunnel Connector Installation

Once a tunnel is created in Zero Trust Dashboard:
1. Obtain the runner token (the base64 string following `--token`).
2. Run or deploy the connector via Docker or systemd:
   ```bash
   # Docker deployment (persistent, auto-restarting)
   docker run -d --name cloudflared-tunnel \
     --restart unless-stopped \
     --net host \
     cloudflare/cloudflared:latest tunnel --no-autoupdate run --token <TUNNEL_TOKEN>
   ```
3. Verify connection in Cloudflare Zero Trust: status will show **HEALTHY**.

---

## 4. Host Gateway Autostart & The "Self-Severing" Pitfall

When deploying a local gateway (such as 9Router on port 20128) on shared academic/prodi VMs subject to abrupt reboots:

### Systemd User Linger
Ensure user-level systemd daemons start at host boot without interactive login:
```bash
loginctl show-user <username> | grep Linger
# Must report Linger=yes
```

### Unit Configuration (`~/.config/systemd/user/9router.service`)
```ini
[Unit]
Description=9router Gateway Service
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
ExecStart=/home/<username>/.local/bin/9router-server
WorkingDirectory=/home/<username>
Environment="DATA_DIR=/home/<username>/.9router"
Environment="PATH=/home/<username>/.local/bin:/usr/local/bin:/usr/bin:/bin"
Restart=always
RestartSec=5
KillMode=mixed
KillSignal=SIGTERM
TimeoutStopSec=30
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=default.target
```

### Critical Pitfall: Never `pkill` the Live Serving Gateway
- **Symptom**: Executing `pkill -f "9router"` or killing `next-server` while Hermes Agent is using that gateway results in an immediate signal 15 / SIGTERM disconnect, aborting the active agent turn.
- **Rule**: When enabling systemd units for an already-running gateway process:
  1. Use `systemctl --user enable <service>.service` (without `--now`).
  2. Let the existing process finish or schedule process takeover when no agent turns are executing.
  3. Verify enablement with `systemctl --user is-enabled <service>.service`.
