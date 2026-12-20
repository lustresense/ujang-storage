# Vite 6 and Cloudflare Tunnel Pitfalls

## 1. Vite 6 Host Check
When exposing Vite 6 / Astro dev servers via Cloudflare Tunnel on custom domain:
Vite blocks with `Blocked request. This host ("subdomain.domain.com") is not allowed.`

### Fixes:
1. **In `astro.config.mjs`**:
   ```javascript
   export default defineConfig({
     vite: {
       server: {
         allowedHosts: ['subdomain.domain.com', '.domain.com'],
       },
     },
   });
   ```
2. **In cloudflared ingress (`~/.cloudflared/config.yml`)**:
   ```yaml
   ingress:
     - hostname: subdomain.domain.com
       service: http://localhost:PORT
       originRequest:
         httpHostHeader: localhost
   ```

## 2. Token-Based vs Named Tunnel Dashboard Discrepancy
- **Token-based tunnels** (Quick Tunnel): `Public Hostnames` tab is absent in Zero Trust dashboard.
- **Named Tunnels**: Created via `cloudflared tunnel login` + `cloudflared tunnel create <name>`. Managed via local `config.yml` or Zero Trust UI with full Public Hostname editing.
