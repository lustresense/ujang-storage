# Container Cold-Storage Decommissioning & Static Fallback Workflow

Use this workflow when retiring an active Docker service (e.g. an exhibition or temporary demo container) while preserving its full state and keeping its public tunnel ingress alive with a static landing page.

## 1. Zero-Loss Image Snapshot & Cold Storage
Before stopping or deleting any running container:
1. Commit any runtime modifications or bundled assets if container volumes hold critical runtime state:
   ```bash
   docker commit <container-name> <backup-tag>:latest
   ```
2. Export and compress the complete Docker image into a single self-contained tarball using parallel compression (`pigz`):
   ```bash
   docker save <backup-tag>:latest | pigz -1 > /path/to/archive/<app-name>-backup.tar.gz
   ```
3. Verify the archive on disk (`ls -lh`) and ensure filesystem integrity before proceeding. An image of ~9 GB uncompressed typically yields a ~2.9–3.0 GB tarball.
4. Restoration command for future sessions:
   ```bash
   docker load < /path/to/archive/<app-name>-backup.tar.gz
   ```

## 2. Ingress Continuity via Lightweight Static Server
If the service is exposed via an active Cloudflare named tunnel or reverse proxy, stopping the container causes 502 Bad Gateway errors on the public domain. To provide a seamless end-of-life or closing announcement:
1. Create a dedicated directory (e.g. `/srv/.../airs-demo/`) containing a self-contained `index.html` styled with the application's design tokens and clear closing/redirection copy.
2. Place the compressed image tarball alongside `index.html` for clean co-location.
3. Replace the Docker service on the target port (e.g. `8081`) with a native Python HTTP server managed by systemd:
   ```ini
   # ~/.config/systemd/user/<service-name>.service
   [Unit]
   Description=Static Landing Server for Retired Demo
   After=network.target

   [Service]
   Type=simple
   WorkingDirectory=/path/to/archive/
   ExecStart=/usr/bin/python3 -m http.server <port> --bind 127.0.0.1
   Restart=always
   RestartSec=3

   [Install]
   WantedBy=default.target
   ```
4. Enable and start the user service:
   ```bash
   systemctl --user daemon-reload
   systemctl --user enable --now <service-name>.service
   ```
5. Verify local binding (`curl -I http://127.0.0.1:<port>/`) and confirm that the existing tunnel service (e.g. `cloudflared`) routes public requests to HTTP 200 without config changes.

## 3. Container & Disk Space Reclamation
Once the static fallback is confirmed active and the tarball backup is verified:
1. Stop and remove the old container:
   ```bash
   docker stop <container-name> && docker rm <container-name>
   ```
2. Remove uncompressed Docker images from local Docker storage:
   ```bash
   docker rmi -f <image-ids...>
   ```
3. Remove ephemeral database backup files (`*.bak_*`) once service updates are stable to avoid cluttering gateway data directories.
4. Run `df -h /` and `docker system df` to confirm reclaimed space.
