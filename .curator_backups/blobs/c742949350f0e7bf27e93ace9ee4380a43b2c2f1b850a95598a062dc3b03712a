# Windows auth/login gateway replacement: verification lessons

Session-derived notes; do not treat them as a general product contract. Verify current source/config/runtime on each use.

## Core correction
The actual request was to import/adapt 9Router's login flow and make unauthenticated requests land at `/login`. A generic replacement first-claim portal is not equivalent. Upstream 9Router's login page uses `GET /api/auth/status`, `POST /api/auth/login` with JSON `{ password }`, then redirects to `/dashboard`; its login route depends on 9Router settings, bcrypt, cookie/JWT session code, and lockout behavior. The API/status/session route source, not a guessed HTML form or route name, defines compatibility. Do not copy 9Router's default password or any secret into another service.

## Lessons from observed Windows deployment
- A staging listener on `127.0.0.1:17898` was verified, but that proved only that staging app. It did not establish requested upstream UI/contract compatibility.
- The real tunnel config routed `codeserver.lustresense.me` to `127.0.0.1:17897`. `cloudflared tunnel ingress rule` showed effective rule, while public fetch showed live response. Config file edits alone did not prove the already-running connector process had reloaded it.
- A Scheduled Task can report `Running` despite its child process retaining old config; inspect the `cloudflared.exe` process and its effective ingress rule. If connector restart is needed, verify a recovery path and preserve exact config backup first.
- Do not infer success from HTTP status alone: `/login` returning 200 could serve the wrong portal. Inspect response form action/body and redirect semantics, plus POST contract and cookie/session behavior. A dummy login POST is not proof of a real credential flow.
- Keep existing gateway available until new gateway passes end-to-end acceptance; rollback by restoring exact ingress config and reloading the active connector, then test public routes.

## Acceptance checklist
1. Confirm target app/repo and requested scope. Read exact upstream login/status/API/session implementation, relevant tests, and deployed local source.
2. Map old/new routes, request format, success/error response, session cookie properties, route guard, `next` preservation, and downstream app's own auth. Preserve downstream app's session expectations; do not put gateway auth where it changes the protected app's semantics.
3. Stage on loopback; test unauthenticated `/` → `/login?next=...`; `/login` returns the intended upstream-derived UI; status API reflects auth state; malformed/incorrect login denied; valid test credentials yield session and intended redirect; session survives only as designed; websocket/app proxy works if required.
4. For public cutover, snapshot existing ingress bytes, modify only the exact hostname rule, validate config using installed tunnel binary, reload the actual connector (not just scheduled-task state), then verify public body/form action, redirects, status/login routes and authorized access.
5. Keep prior gateway and config backup until acceptance. Never claim a successful login unless a permitted test account flow was actually exercised; never ask for or handle the owner's real password.

## Report
Separate staged/local from public/live; state exact route and response evidence. Call out whether true login was tested, and avoid saying “fixed” when only GET smoke checks passed.

Source checked in the session: `https://github.com/decolua/9router` (login UI, `/api/auth/status`, `/api/auth/login`, dashboard session implementation). Upstream changes; re-read current official source before relying on details.