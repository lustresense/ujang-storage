# Full-Stack Verification: Tunnel, Frontend, and API Backend

## 1. Rule: "Done" Means User-Visible Through Public Tunnel
- Never report a web project or tunnel setup as complete until end-to-end functionality is confirmed through the actual public domain.
- Checking HTTP 200 on `/` via curl is **insufficient**:
  - The frontend may load its HTML shell but fail with runtime client-side errors (e.g. "Backend belum berjalan").
  - The frontend JavaScript may fail to reach `/api/...` due to:
    - 401/403 authorization failures on data hydration endpoints (`/api/state`).
    - Relative URL resolution mismatches between SSR and client-side code.
    - CORS or preflight blocks when frontend and API ports/domains differ.

## 2. End-to-End Verification Checklist
Before informing the user:
1. **DNS & Edge Reachability**:
   `curl -sIL https://<subdomain>.<domain>` -> HTTP 200, Cloudflare headers.
2. **Backend API Endpoints**:
   - Healthcheck: `curl -s https://<subdomain>.<domain>/api/health`
   - State/Hydration data: `curl -s https://<subdomain>.<domain>/api/state`
   - Ensure response payload contains expected JSON schema (e.g. `data: {...}`), not `{ "error": "UNAUTHORIZED" }` or HTML error pages.
3. **Headless Browser Render Verification**:
   - Use Playwright via `.pwvenv` on the VM to load the live public URL:
     ```python
     page.goto('https://<subdomain>.<domain>', wait_until='networkidle')
     content = page.content()
     assert 'Backend belum berjalan' not in content
     page.screenshot(path='...')
     ```
   - Inspect the captured screenshot or text content to verify UI components (roles, buttons, cards) render properly.

## 3. Backend Hardening vs Demo Mock Mode
- When testing prototypes or demo web apps (e.g. Fovene Moments, Khatmine), do not introduce breaking backend changes (such as strict session cookies or mandatory JWT auth) unless the frontend client is already updated to send those credentials.
- If backend changes break the client hydration flow, restore known working handlers immediately.
