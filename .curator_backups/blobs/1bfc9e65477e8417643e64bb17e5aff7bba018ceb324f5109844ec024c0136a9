# 9Router Custom Node Caveman Injection & Model Combos

## 1. Caveman Token-Saver Bypass on Passthrough / Custom Nodes

### Symptom
When switching to custom nodes (e.g. `xkiro/qwen/qwen3.8-max:free` or OpenAI-compatible custom endpoints) via 9Router, the model outputs verbose, formal, and lengthy text, ignoring 9Router's configured `cavemanEnabled: true` / `cavemanLevel: "ultra"`. In contrast, Codex (`cx/`) and Antigravity (`ag/`) pool models adhere strictly to terse caveman instructions.

### Root Cause
In 9Router's internal request pipeline:
- `⚙ CAVEMAN:ultra` injection is coupled to protocol transformation layers (e.g., Anthropic/Responses $\leftrightarrow$ OpenAI translations).
- Direct `openai-compatible` custom nodes use a 1:1 passthrough format (`openai -> openai`). 9Router skips the token-saver prompt mutation for passthrough requests unless explicitly triggered.
- Models like Qwen 3.8 Max or deep-reasoning models default to verbose, analytical explanations when no explicit system prompt overrides their default demeanor.

### Remediation
1. **Client-Level Enforcement:** Never rely solely on 9Router gateway transforms for custom third-party endpoints. Ensure the agent's `SOUL.md` or client prompt explicitly contains strict conciseness and caveman rules.
2. **Dashboard Configuration:** In 9Router dashboard (`/dashboard/settings` / Token Saver), ensure Caveman Mode is set to `ultra`, and verify the client does not send `x-9router-token-saver: off`.
3. **Fallback Drift Guard:** When custom endpoints return HTTP 429 (rate-limit), 9Router falls back to secondary models (e.g. Gemini Flash). If the preceding turn was bloated due to missed caveman injection, the fallback model will carry over the verbose pattern. Prompt re-anchoring at the agent level prevents this cascade drift.

---

## 2. 9Router In-Place Upgrade Procedure (Zero Config Loss)

To upgrade 9Router without triggering setup wizards or losing OAuth sessions, SQLite records, and tunnel bindings:

```bash
# 1. Snapshot database
cp -v ~/.9router/db/data.sqlite ~/.9router/db/data.sqlite.bak_$(date +%Y%m%d_%H%M%S)

# 2. Update npm package
npm install -g 9router@latest

# 3. CRITICAL: Execute postinstall hook manually
# (npm allow-scripts often skips postinstall, leaving sqlite engine missing)
node $(npm root -g)/9router/hooks/postinstall.js

# 4. Restart user service
systemctl --user restart 9router
sleep 2

# 5. Verify integrity
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:20128/v1/models
# Expected: 401 Unauthorized (proves database, keys, and machine-id are intact)
```

---

## 3. 9Router Combos vs Semantic Cascade Routing

### What 9Router Combos Support
Under `/dashboard/combos`, 9Router allows grouping multiple models under a virtual alias:
- **`fallback` (Cascade on Error):** Tries models sequentially. If Model 1 fails (HTTP 429, 500, 503, timeout), requests automatically failover to Model 2, then Model 3.
- **`round-robin`:** Distributes requests evenly across listed models to spread rate limits.
- **`fusion`:** Fans out queries concurrently to all models and synthesizes a consensus response via a judge model.
- **`capacityAdapter`:** Directs vision, audio, and PDF requests to multimodal-capable models.

### What 9Router Does NOT Support (Semantic / Task-Complexity Routing)
9Router is an HTTP gateway proxy, not an intelligent semantic router. It cannot analyze prompt complexity (e.g. "route simple greetings to Gemini Flash, route complex architecture tasks to GPT-6 Luna").

### Architecture for Complexity Routing
Handle task classification at the **Agent level (Hermes)**, not the gateway:
- **Tier 0/1 (Simple / Bounded):** Agent executes inline on lightweight/fast model (`ag/gemini-3.8-flash-high`).
- **Tier 2/3 (Complex / Substantial):** Agent invokes `delegate_task` to reasoning model (`cx/gpt-5.6-luna`).
