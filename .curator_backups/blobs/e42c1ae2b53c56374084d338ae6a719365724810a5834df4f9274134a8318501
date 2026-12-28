# Serving Next.js Static Exports (`output: "export"`) via Systemd User Units Behind Cloudflare Tunnels

When deploying a Next.js application built with static export (`output: "export"` in `next.config.mjs`) as an autonomous, persistent local service routed through a Cloudflare Named Tunnel:

---

## 1. Static Export Serving Constraints

- **`next start` Incompatibility**:
  Running `npm run start` or `next start` on an exported build throws:
  ```
  Error: "next start" does not work with "output: 'export'".
  Please use a third-party server such as "npx serve out" instead.
  ```
- **SPA Client-Side Routing Fallback (`-s`)**:
  Next.js single-page applications using dynamic/client-side navigation (e.g. `pushState` for `/verif`, `/admin`) require an HTTP server that rewrites unknown file routes back to `/index.html`.
  Command:
  ```bash
  npx --yes serve -s out -l <port>
  ```
  The `-s` flag is mandatory. Without `-s`, direct loads or browser refreshes on sub-routes return `404 Not Found`.

---

## 2. Systemd User Service Environment Trap

### Problem
Systemd user services (`~/.config/systemd/user/<service>.service`) run in a minimal shell environment where `PATH` typically defaults to only `/usr/local/bin:/usr/bin`. If the service executes `npx` or relies on Node binaries located in `~/.local/bin` or a hermetic Node installation (e.g. `~/.hermes/node/bin`), the unit fails immediately with:
- `code=exited, status=127` (`command not found`), or
- `/usr/bin/env: 'node': No such file or directory`.

### Solution: Explicit `Environment="PATH=..."`
Always declare the complete execution `PATH` in the `[Service]` stanza:

```ini
[Unit]
Description=PA Static Web App Service
After=network.target

[Service]
Type=simple
WorkingDirectory=/srv/sketchbook/Sketchbook-Universe-v2/implementation
Environment="PATH=/home/agentops/.hermes/node/bin:/home/agentops/.local/bin:/usr/local/bin:/usr/bin"
ExecStart=/home/agentops/.local/bin/npx --yes serve -s out -l 3000
Restart=always
RestartSec=3

[Install]
WantedBy=default.target
```

---

## 3. Dedicated Cloudflare Named Tunnel Multi-Service Setup

When attaching multiple distinct subdomains across different Cloudflare accounts/zones (e.g. 9Router on `9router.momominum.tech`, static exhibition demo on `airs-demo.lustresense.me`, and a new PA demo on a third tunnel):

1. **Permission-Locked Token Storage**:
   Never embed raw tunnel tokens inside command-line flags or unit definitions. Store them in `0600` files:
   ```bash
   mkdir -p ~/.config/cloudflared
   echo "<TOKEN>" > ~/.config/cloudflared/<service>.tunnel-token
   chmod 600 ~/.config/cloudflared/<service>.tunnel-token
   ```

2. **Dedicated Tunnel Unit (`cloudflared-<service>.service`)**:
   ```ini
   [Unit]
   Description=Cloudflare Named Tunnel for <Service>
   After=network-online.target
   Wants=network-online.target

   [Service]
   Type=simple
   ExecStart=/home/agentops/.hermes/bin/cloudflared tunnel --no-autoupdate run --token-file /home/agentops/.config/cloudflared/<service>.tunnel-token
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

3. **Lifecycle Verification**:
   - `systemctl --user daemon-reload && systemctl --user enable --now cloudflared-<service>.service`
   - Verify QUIC protocol negotiation in journal:
     `journalctl --user -u cloudflared-<service> -n 20 --no-pager`
     Look for `Registered tunnel connection ... protocol=quic`.
   - Test local target: `curl -I http://127.0.0.1:<port>/` (must return `HTTP 200 OK`).
   - Test client routing fallback: `curl -I http://127.0.0.1:<port>/verif` (must return `HTTP 200 OK` and serve `index.html`).
