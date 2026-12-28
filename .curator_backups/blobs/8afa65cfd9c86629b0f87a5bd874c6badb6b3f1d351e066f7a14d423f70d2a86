# 9Router In-Place Update, Context Limit Hardcodes & Upstream Tool Signatures

## 1. Zero-Loss In-Place Update Procedure
Users often report that updating 9Router forces them through a first-time setup wizard, losing connected accounts and keys. This happens when the launcher command is executed without explicit environment variables, causing 9Router to miss the existing SQLite database.

To update without losing accounts (Google Antigravity, Codex, API keys) or reconfiguring tunnels:
1. **Backup SQLite Database**:
   ```bash
   cp ~/.9router/db/data.sqlite ~/.9router/db/data.sqlite.bak_$(date +%Y%m%d_%H%M%S)
   ```
2. **Install Global Package**:
   ```bash
   npm install -g 9router@latest
   ```
3. **Execute Postinstall Hooks (if needed)**:
   ```bash
   node ~/.local/lib/node_modules/9router/hooks/postinstall.js
   ```
4. **Restart via Systemd Unit**:
   ```bash
   systemctl --user restart 9router
   ```
   *Why this works:* The runner script (`~/.local/bin/9router-server`) explicitly defines `DATA_DIR="~/.9router"`, `PORT="20128"`, and loads `9router.env`. Restarting via systemd re-attaches to the existing database immediately (downtime < 2 seconds).

## 2. Context Window Discrepancy (272k vs 1M)
When a 1M model (such as GPT-6 Luna or GPT-5.6) reports or caps at ~200k–272k in client tools:
1. **Hermes Context Cache**: Hermes caches model context lengths in `~/.hermes/context_length_cache.yaml` (keyed as `model_id@base_url`). If an earlier run or metadata query recorded `272000`, Hermes will enforce that cap locally.
2. **9Router Compiled Bundle Hardcodes**: 9Router builds hardcoded fallback tables for model families inside its compiled server chunks (`chunks/8236.js` / `chunks/24.js`). Even if an entry in `kv` (`customModels`) specifies a higher limit, 9Router's internal model resolver can override it with the family default unless patched.

## 3. Antigravity Tool Calling & `thoughtSignature` Stall (v0.5.69 vs v0.5.80+)
In 9Router `<= 0.5.69`, tool calling with `ag/gemini-3.8-flash-high` under agentic workflows (e.g. Roo Code / Hermes) can stall indefinitely:
- **`mode: VALIDATED` Rejection**: 9Router injects `"toolConfig": {"functionCallingConfig": {"mode": "VALIDATED"}}`. If client schemas contain JSON Schema extensions (`additionalProperties`, `anyOf`), Google Antigravity rejects or aborts the call.
- **`thoughtSignature` Desynchronization**: Multi-turn history filtering in 9Router strips or invalidates Google's thought signatures when matching function calls, causing upstream stream halts without an SSE `[DONE]` marker.
- *Fix:* Upgrade to 9Router `>= 0.5.80` where thought signatures are scoped per model family and stream error propagation is handled cleanly.
