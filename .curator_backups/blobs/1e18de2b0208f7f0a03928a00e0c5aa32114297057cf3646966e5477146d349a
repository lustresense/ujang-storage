# Bun + Preact SPA Live Preview via WSL Cloudflare Tunnel

Use this recipe when a project migrated to a Bun monorepo + Preact/Vite client needs an immediate live preview through an existing Cloudflare Tunnel on WSL without reconfiguring tunnel credentials or DNS.

## Context & Architecture

- **Client:** Preact + Vite SPA building production assets to `apps/client/dist/`.
- **API:** Bun.serve HTTP backend running on loopback (e.g. port 4000).
- **Tunnel Ingress:** Existing Cloudflare Tunnel on WSL (e.g. `cloudflared-khatmine.service`) routing public hostname (e.g. `khatmine.lustresense.me`) directly to `http://localhost:4321`.
- **Legacy Service:** Existing systemd user service (`khatmine-web.service`) previously ran a legacy dev server (Astro/Next) on port 4321, which fails once legacy folders are removed.

## 1. Unified Bun Runner (`scripts/serve-web.ts`)

Create a lightweight, unified static file + API gateway script in the repo root:

```typescript
import { resolve, extname } from "path";
import { existsSync } from "fs";
// Auto-boots the Bun API server on its configured port (e.g. 4000)
import "../apps/api/src/index.ts";

const DIST_DIR = resolve(import.meta.dir, "../apps/client/dist");
const PORT = 4321;

console.log(`Serving Client on http://0.0.0.0:${PORT} from ${DIST_DIR}`);

Bun.serve({
  port: PORT,
  hostname: "0.0.0.0",
  async fetch(req) {
    const url = new URL(req.url);

    // 1. Proxy API routes and health check to Bun API on port 4000
    if (url.pathname.startsWith("/api/") || url.pathname === "/healthz") {
      try {
        const targetUrl = new URL(url.pathname + url.search, "http://127.0.0.1:4000");
        return await fetch(targetUrl.toString(), {
          method: req.method,
          headers: req.headers,
          body: req.body,
        });
      } catch (e) {
        return Response.json({ error: "Backend API connecting...", detail: String(e) }, { status: 502 });
      }
    }

    // 2. Static asset serving with path traversal guard
    let filePath = resolve(DIST_DIR, "." + url.pathname);
    if (!filePath.startsWith(DIST_DIR)) {
      return new Response("Forbidden", { status: 403 });
    }

    if (existsSync(filePath) && extname(filePath) !== "") {
      return new Response(Bun.file(filePath));
    }

    // 3. SPA Fallback: serve index.html for all client routes (/quran, /prayer, etc.)
    const indexPath = resolve(DIST_DIR, "index.html");
    return new Response(Bun.file(indexPath), {
      headers: { "Content-Type": "text/html; charset=utf-8" },
    });
  },
});
```

## 2. Update Systemd User Service on WSL

Update `~/.config/systemd/user/khatmine-web.service`:

```ini
[Unit]
Description=Khatmine Web & API Gateway (Bun)
After=network.target

[Service]
Type=simple
WorkingDirectory=/home/user_06/projects/khatmine-astrojs/khatmine-astrojs
Environment=PATH=/home/user_06/.nvm/versions/node/v20.20.2/bin:/usr/local/bin:/usr/bin:/bin
ExecStart=/home/user_06/.nvm/versions/node/v20.20.2/bin/bun run scripts/serve-web.ts
Restart=always
RestartSec=3s

[Install]
WantedBy=default.target
```

## 3. Reload and Verify

```bash
# Reload user daemon and restart service
systemctl --user daemon-reload
systemctl --user restart khatmine-web.service

# Verify local origin
curl -s -I http://localhost:4321/
curl -s http://localhost:4321/healthz

# Verify public Cloudflare Tunnel over HTTPS
curl -s -I https://khatmine.lustresense.me/
curl -s https://khatmine.lustresense.me/healthz
```

## Pitfalls

- **Stale Dev Server:** Legacy service remains running in systemd and logs `Missing pages directory` in loops if not reloaded.
- **Port Conflict:** If port 4321 is not released, check `systemctl --user status <service>` and kill stray processes before restart.
- **Path Traversal:** Ensure `filePath.startsWith(DIST_DIR)` check is in place before calling `Bun.file(filePath)`.
- **Large Dataset Bundles:** Full datasets (e.g. 114 Surahs ~5.7MB) bundled by Vite will trigger chunk size warnings. Ensure HTTP caching (`Cache-Control: max-age=14400` or Cloudflare edge caching) is active.
