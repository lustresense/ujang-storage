# IDE Client Integration & Cloudflare Tunnel Troubleshooting (Roo Code, Cursor, Cline)

This reference documents root causes and verified fixes when connecting IDE extensions (such as Roo Code or Cline in VS Code) to a local AI gateway (9Router/OmniRoute) exposed via a Cloudflare Named Tunnel.

---

## 1. Base URL Trailing Slash & Missing `/v1` ("Infinite Spinning" / Hangs)

### Symptoms
- In Roo Code or Cline, requests hang indefinitely ("muter-muter mulu"), never stream back tokens, or time out silently.

### Root Causes
1. **Trailing Slash (`/v1/`)**:
   - If the client's Base URL is configured with a trailing slash (`https://gateway.domain.tech/v1/`), standard OpenAI client implementations append `/chat/completions`, constructing `https://gateway.domain.tech/v1//chat/completions`.
   - The Next.js routing layer responds with `HTTP/2 308 Permanent Redirect` pointing to `/v1/chat/completions`.
   - Many Node/Electron fetch engines in VS Code extensions drop the POST payload or do not follow 308 redirects on streaming requests, causing an indefinite hang.
2. **Missing `/v1` Path**:
   - Setting Base URL to `https://gateway.domain.tech` causes client calls to target `${baseUrl}/chat/completions`.
   - This misses the API route entirely and hits the Next.js frontend router, returning a 404 HTML document instead of JSON.

### Correct Configuration
Always set the client Base URL without a trailing slash:
```text
https://<subdomain>.<domain>/v1
```

---

## 2. Model Namespace Prefixes in Multi-Account Gateways

### Symptoms
- Client receives `HTTP 404` with error:
  `{"error":{"message":"No active credentials for provider: openai","type":"invalid_request_error","code":"model_not_found"}}`

### Root Cause
- Multi-provider routers (9Router / OmniRoute) route models based on provider prefixes:
  - `cx/` -> Codex account pool
  - `ag/` -> Antigravity account pool
- Omitting the prefix (e.g., typing raw `gpt-5.6-terra`, `gpt-4o`, or `claude-3-5-sonnet`) routes requests to a non-existent direct `openai` provider.

### Correct Configuration
Specify the exact qualified identifier in the Model ID field:
- `cx/gpt-5.6-terra`
- `cx/gpt-5.6-sol`
- `cx/gpt-5.6-luna`
- `ag/gemini-3.8-flash-high`
- `ag/claude-sonnet-4-6`

---

## 3. Account Model Entitlements & 503 Cascades

### Symptoms
- Gateway logs `HTTP 503` service errors, locks accounts temporarily, or forces emergency fallbacks.

### Root Cause
- Attempting to call enterprise/preview-only model variants (e.g. `cx/gpt-5.6-luna-max` on standard ChatGPT Codex accounts) results in an upstream rejection:
  `[400]: {"detail":"The 'gpt-5.6-luna-max' model is not supported when using Codex with a ChatGPT account."}`
- The gateway locks the account for 30s upon receiving 400 errors from upstream to protect the session, cascading 503 errors to any attached clients.

### Rule
- Use verified base models supported by the connected subscription tiers (`gpt-5.6-terra`, `gpt-5.6-sol`, `gemini-3.8-flash-high`).

---

## 4. Remote API Key Enforcement

### Symptoms
- Client receives `HTTP 401 Unauthorized`:
  `{"error":"API key required for remote API access"}`

### Rule
- Ingress via Cloudflare Tunnel is classified as remote network traffic by the gateway. An API key generated in the gateway dashboard (`/dashboard/api-keys`) must be provided in the client's API Key input.
