# Cross-Profile Environment & Gateway Traps (9Router / OmniRoute)

## 1. Cross-Profile .env Key & Port Sync Trap

Hermes profiles are strictly isolated: each profile (`default`, `paorchestrator`, etc.) maintains its own `.env` and `config.yaml`.

### Symptom
An automatic gateway route (e.g. matching keywords like `orchestration`, `autonomous`, `V4.1`, or `PA`) transparently switches the active turn to `paorchestrator`. The user immediately receives:
```text
⚠️ Provider authentication failed. Check the configured credentials; raw provider details are in the gateway logs.
```
In `~/.hermes/logs/agent.log`:
```text
openai.AuthenticationError: Error code: 401 - {'error': 'API key required for remote API access'}
```

### Root Cause
When the 9Router port or API key changes (e.g., migration from port `20129` to `20128`), updating only the default profile leaves secondary profiles holding stale keys (e.g., `HERMES_CUSTOM_100_115_156_202_20129_API_KEY` instead of `..._20128_API_KEY`). When the secondary profile calls the endpoint, the key variable resolves to empty.

### Rule & Verification
Whenever updating 9Router/OmniRoute ports or credentials:
1. Audit all profile `.env` files: `~/.hermes/.env` and `~/.hermes/profiles/*/.env`.
2. Sync the updated `HERMES_CUSTOM_<HOST>_<PORT>_API_KEY` across all profile `.env` files.
3. Test an explicit authenticated request using each profile's `.env` environment.

---

## 2. Local Loopback vs VPN Mesh IP Binding

When Hermes and 9Router/OmniRoute reside on the same host or VM:
- **Always configure `http://127.0.0.1:<port>/v1`** (loopback).
- **Never bind local services to a VPN/mesh IP** (e.g., NetBird `100.115.156.202` or Tailscale `100.x.y.z`) unless remote machines must reach it.
- **Why:** Local loopback avoids tunnel overhead, survives VPN daemon restarts, and prevents 9Router from treating local agent calls as untrusted remote traffic.

---

## 3. Codex Model Suffix Quirk (`-max` Trap & Quota Burn)

### Symptom
Selecting `cx/gpt-5.6-luna-max` causes rapid consumption of secondary fallback quotas (e.g., `ag/gemini-3.8-flash-high`) without obvious error in chat.

### Upstream Rejection
In `agent.log`:
```text
ERROR: [codex/gpt-5.6-luna-max] [400]: {"detail":"The 'gpt-5.6-luna-max' model is not supported when using Codex with a ChatGPT account."}
WARNING: API call failed HTTP 503
INFO: Fallback activated: cx/gpt-5.6-luna-max → ag/gemini-3.8-flash-high
```

### Model Availability Rule
- On ChatGPT/Codex accounts, the `-max` variant is unsupported and fails fast with 400/503.
- Use **`cx/gpt-5.6-luna`** (clean, without `-max`) or **`cx/gpt-5.6-terra`**. Both are 100% supported and verified.
- Always verify live completions before setting an alias as primary orchestrator.

---

## 4. SSE Stream Handling on Gateway Endpoints

Certain 9Router upstream endpoints (notably Gemini routes) emit `content-type: text/event-stream` by default even on standard `/chat/completions` calls.
- Always include `"stream": false` explicitly in requests.
- Ensure custom adapters inspect response `Content-Type`: if `text/event-stream` is detected, stream-parse lines starting with `data: ` rather than calling raw `json.loads(response_text)`.
