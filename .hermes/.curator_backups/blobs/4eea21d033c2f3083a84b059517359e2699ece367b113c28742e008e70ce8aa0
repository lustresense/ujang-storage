# 9Router Combos & Cascading / Fallback Routing Guide

9Router implements multi-model cascading, load-balancing, and ensemble synthesis under its native **Combos** engine. This reference documents configuration, strategies, database schema, and client invocation semantics.

---

## 1. What are Combos?

A **Combo** in 9Router groups multiple upstream models (whether from Codex, Antigravity, Claude, or custom OpenAI-compatible nodes) under a single unified alias. When a client requests the combo's name as its `"model"`, 9Router executes the selected routing strategy across the model list.

---

## 2. Supported Combo Strategies

In the 9Router web dashboard (`/dashboard/combos`) or database settings, three strategies are supported per combo:

### A. Fallback (Cascade / Failover)
- **Behavior:** Tries models sequentially in the exact ordered list defined in the combo.
- **Failover Triggers:** If model $N$ returns HTTP 429 (rate-limited / cooldown), 500, 502, 503, or connection timeouts, 9Router immediately fails over to model $N+1$.
- **Best For:** High-availability coding agents (e.g. Codex luna/terra primary $\rightarrow$ fallback to Claude Sonnet $\rightarrow$ fallback to Gemini Flash).
- **Client Configuration:** Request the combo alias (e.g. `"model": "cascade-coder"`).

### B. Round Robin (Load-Balancing)
- **Behavior:** Rotates requests evenly across the models in the combo on every inbound prompt.
- **Best For:** Distributing request quotas and TPM across multiple accounts or pools of the same model class.

### C. Fusion (Ensemble Synthesis)
- **Behavior:** Fires requests to all models in the combo concurrently in parallel. A configured evaluator/judge model synthesizes the returned completions into a single unified answer.
- **Best For:** Complex analytical evaluations, reasoning cross-checks, or consensus generation.

---

## 3. Database Schema & Persistence

Combos and their strategies persist in `~/.9router/db/data.sqlite`:

1. **Table `combos`**:
   - `id`: UUID
   - `name`: String alias exposed to clients (e.g. `visicon-code`, `my-cascade`)
   - `description`: Optional text
   - `models`: JSON array of model identifiers in priority order:
     ```json
     ["cx/gpt-5.6-terra", "cx/gpt-5.6-luna", "ag/gemini-3.8-flash-high"]
     ```
   - `createdAt`, `updatedAt`: Timestamps

2. **Table `settings` (JSON blob in column `data`)**:
   - `comboStrategies`: Maps combo names to their execution strategy:
     ```json
     {
       "comboStrategies": {
         "my-cascade": {
           "fallbackStrategy": "fallback"
         },
         "visicon-code": {
           "fallbackStrategy": "round-robin"
         }
       }
     }
     ```
   - Values for `fallbackStrategy`: `"fallback"`, `"round-robin"`, `"fusion"`.

---

## 4. Client Integration Examples

Clients (Hermes, Roo Code, Continue.dev, Claude Code) interact with a combo exactly like any standard model.

### Hermes (`config.yaml` / Profile)
```yaml
model:
  default: my-cascade
  provider: custom:9Router
  base_url: http://127.0.0.1:20128/v1
  api_key: ${HERMES_CUSTOM_KEY}
```

### Continue.dev (`config.json`)
```json
{
  "models": [
    {
      "title": "Auto-Cascade 9Router",
      "provider": "openai",
      "model": "my-cascade",
      "apiBase": "https://9router.momominum.tech/v1",
      "apiKey": "sk-..."
    }
  ]
}
```

### Roo Code / OpenAI SDK
```json
{
  "model": "my-cascade",
  "messages": [{"role": "user", "content": "Hello"}]
}
```

---

## 5. Operational Notes & Troubleshooting

- **Prefixes in Combos:** Always retain upstream routing prefixes (`cx/`, `ag/`, `xkiro/`) inside the combo's model list so 9Router knows which account pool to dispatch to.
- **Cooldown Coordination:** If a combo contains models from the same underlying provider pool (e.g. Codex), a pool-wide exhaustion may fail over rapidly through all members of that pool before hitting a cross-provider fallback (e.g. Antigravity or Gemini). For robust cascade, ensure the combo spans multiple independent pools.
