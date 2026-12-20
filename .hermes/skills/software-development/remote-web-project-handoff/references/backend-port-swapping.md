# Backend Port Swapping Pattern for Remote Dev Previews

Use when an established Named Cloudflare Tunnel already maps `dev.domain.com` -> `localhost:PORT` (e.g. 5555) managed by a systemd user service (e.g. `sketchbook-dev.service`), and the Owner needs to immediately test a new sandbox build from Safari on mobile without friction.

## Core Rule
Never reconfigure the Cloudflare named tunnel (`config.yml`), DNS records, or firewall when a local port listener swap achieves the same result safely and reversibly.

## Workflow

1. **Stop canonical dev service cleanly:**
   ```bash
   systemctl --user stop <canonical-service>.service
   ```
   Verify the port is completely released:
   ```bash
   ss -tulpn | grep :PORT
   ```

2. **Run new build/export directly on the tunnel port:**
   For Next.js static exports (`out/`), use a python server with extensionless path routing:
   ```python
   import http.server
   from pathlib import Path
   from urllib.parse import urlsplit

   PORT = 5555

   class Handler(http.server.SimpleHTTPRequestHandler):
       def send_head(self):
           path = urlsplit(self.path).path
           if not Path('.' + path).is_file() and Path('.' + path.rstrip('/') + '.html').is_file():
               self.path = path.rstrip('/') + '.html'
           return super().send_head()
       def log_message(self, fmt, *args):
           pass

   http.server.ThreadingHTTPServer(('127.0.0.1', PORT), Handler).serve_forever()
   ```
   Overriding `send_head` ensures both GET and HEAD requests resolve `/route` to `/route.html`.

3. **Verify via Cloudflare Tunnel:**
   Automated HTTP probes over Cloudflare must include a realistic browser User-Agent header (e.g. Safari on iOS) to avoid Cloudflare 403 Bot Fight Mode.

4. **Restoration after review:**
   Terminate the temporary sandbox server and restart the canonical service:
   ```bash
   systemctl --user start <canonical-service>.service
   ```
