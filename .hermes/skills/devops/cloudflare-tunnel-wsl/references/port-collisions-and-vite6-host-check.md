# Cloudflare Tunnel on WSL: Port Collisions and Vite 6 Security

## 1. Multi-App Port Collision (Astro / Vite)
- **Problem**: Astro and Vite default to port 4321 or next available port.
- When multiple projects (e.g. `khatmine-astrojs` and `fovene-moments-astro`) run concurrently on WSL, one project can bind to 4321 while the other is shadowed or fails.
- When external tunnel traffic hits `subdomain.domain.com:4321`, the wrong app responds (e.g. Fovene responds with `Blocked request` because its `allowedHosts` does not recognize `khatmine.lustresense.me`).
- **Remedy**:
  1. Always set explicit distinct ports in each app's config (`server.port: 4321`, `server.port: 4322`).
  2. Set `strictPort: true` in Vite/Astro so dev server fails visibly instead of silently falling back to another port.
  3. Verify with `ss -tulpn | grep PORT` and `lsof -i :PORT` to inspect the listening PID.
  4. Run production/persistent services via systemd user services (`~/.config/systemd/user/<app>.service`) with `Restart=always` instead of ad-hoc `nohup` or background shell subshells.

## 2. Cloudflare Tunnel Route DNS Authentication Error (Code 10000)
- When executing `cloudflared tunnel route dns <tunnel-name> <hostname>` with an origin certificate created via `cloudflared tunnel login`, Cloudflare API may return:
  `Failed to add route: code: 10000, reason: Authentication error`
- **Cause**: The generated origin cert token may lack direct DNS record creation permissions on the specific zone.
- **Fix**:
  1. Do not get stuck retrying CLI routing.
  2. Go directly to Cloudflare Dashboard -> Domain -> DNS -> Records.
  3. Create/update a CNAME record: `subdomain` -> `<tunnel-id>.cfargotunnel.com` (Proxy enabled).
  4. Ensure `~/.cloudflared/config.yml` on WSL defines the ingress rule matching the hostname to `http://localhost:<port>`.

## 3. Vite 6 `server.allowedHosts`
- In Vite 6+, external hostnames are blocked by default for security:
  `Blocked request. This host ("subdomain.domain.com") is not allowed.`
- **Fix A (App-level)**: Add `vite: { server: { allowedHosts: ["subdomain.domain.com", ".domain.com"] } }` in `astro.config.mjs` or `vite.config.js`.
- **Fix B (Tunnel-level)**: In `~/.cloudflared/config.yml`, set:
  ```yaml
  ingress:
    - hostname: subdomain.domain.com
      service: http://localhost:PORT
      originRequest:
        httpHostHeader: localhost
  ```
  This rewrites the Host header to `localhost`, avoiding Vite host check failures without modifying project source code.
