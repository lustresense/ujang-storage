# Tunnel Ingress: Host Header Validation and Dynamic Endpoints

When exposing a local-first web service or API gateway (such as canoPi or a dashboard) through a named Cloudflare Tunnel or reverse proxy:

## 1. Host Header Whitelisting (Starlette / FastAPI)
If the backend employs `TrustedHostMiddleware`, incoming requests forwarded by Cloudflare will carry the public hostname (e.g. `kanban.example.com`).
- By default, services often bind to `127.0.0.1` and only whitelist `['localhost', '127.0.0.1']`.
- External requests will fail with `400 Bad Request: Invalid host header`.
- **Fix:** Ensure environment configuration passes the public domain into the allowed hosts list (e.g. `CANOPI_ALLOWED_HOSTS=kanban.example.com,127.0.0.1,localhost`).

## 2. Dynamic Endpoints in Dashboard UIs
Web dashboards displaying REST/WebSocket endpoints for agent integration often hardcode `http://127.0.0.1:<port>` in template HTML.
- When accessed externally via HTTPS tunnel, users copying these URLs get unreachable loopback addresses.
- **Fix:** Detect `window.location.origin` and `window.location.protocol` dynamically in the client-side JavaScript (`live.js`), switching protocol to `wss:` if `location.protocol === 'https:'`.

## 3. HTTPS Secure Cookie Handling Behind SSL Termination
When Cloudflare terminates TLS and proxies to a local HTTP service:
- The local app receives plain HTTP on `127.0.0.1`.
- If `Secure` cookies are conditionally set based strictly on `request.url.scheme == 'https'`, the cookie might be sent without the `Secure` flag or rejected by modern browsers expecting partitioned/strict HTTPS cookies.
- **Fix:** Check `X-Forwarded-Proto: https` or enforce an explicit flag (e.g. `SECURE_COOKIE=1`) when running behind a TLS tunnel.
