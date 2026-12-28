# Monorepo Path Drift in Systemd Service for Cloudflare Tunnel

When a project moves from single-repo to monorepo structure (e.g. `implementation/` moved to `frontend/implementation/`), existing background systemd user services on WSL may continue running from the old working directory or crash on restart with `ENOENT: scandir .../app` (HTTP 500 through Cloudflare Tunnel).

## Diagnosis
1. Inspect tunnel target HTTP response:
   ```bash
   curl -I http://127.0.0.1:<PORT>
   # Returns HTTP 500 Internal Server Error
   ```
2. Check systemd service status and logs:
   ```bash
   export XDG_RUNTIME_DIR=/run/user/$(id -u)
   systemctl --user status <app-service>.service
   journalctl --user -u <app-service>.service -n 20 --no-pager
   # Shows ENOENT on old directory path
   ```

## Remediation Steps
1. Update `WorkingDirectory` in `~/.config/systemd/user/<app-service>.service`:
   ```bash
   sed -i "s|projects/<repo>/implementation|projects/<repo>/frontend/implementation|g" ~/.config/systemd/user/<app-service>.service
   ```
2. Create a backward-compatibility symlink at the old location to prevent any other scripts or tools from breaking:
   ```bash
   cd /home/user_06/projects/<repo>
   ln -s frontend/implementation implementation
   ```
3. Reload systemd daemon and restart the app service:
   ```bash
   export XDG_RUNTIME_DIR=/run/user/$(id -u)
   systemctl --user daemon-reload
   systemctl --user restart <app-service>.service
   sleep 3
   systemctl --user status <app-service>.service
   ```
4. Verify the tunnel endpoint returns HTTP 200 OK locally and through Cloudflare:
   ```bash
   curl -I http://127.0.0.1:<PORT>
   curl -I https://<subdomain>.momominum.tech
   ```
