# 9Router: Alias → Actual Model Inspection (verified 2026-11-15)

Use when user asks "model apa yang jalan di alias X?", "bukan nemotron?", or doubts a self-reported model.

1. **Hermes config** `~/.hermes/config.yaml`: `custom_providers[].models` only lists alias NAMES (`worker`, `nemotron`, `advisor-or-reviewer`, `xkiro/...`) — not their routing. `delegation.model: worker` = subagent model alias.
2. **Alias → model pool**: `~/.9router/db/data.sqlite`, table `combos` (cols: id, name, kind, models, createdAt, updatedAt). `models` = JSON array of `provider/model` IDs.
   - Example: `worker` = `["oc/mimo-v2.6-flash-free","ag/gemini-3.8-flash-medium","nvidia/nvidia/nemotron-3-ultra-550b-a55b","cx/gpt-6-luna","nvidia/openai/gpt-oss-20b",...]`.
   - A combo is a fallback POOL, not one model. Nemotron being in the pool ≠ nemotron serving.
3. **What actually served recent requests**: table `usageHistory` (cols: id, timestamp, provider, model, connectionId, apiKey, endpoint, promptTokens, completionTokens, cost, status, tokens, meta). Query `ORDER BY rowid DESC LIMIT 6`. The `apiKey` column comes partially masked (`sk-07f...6fe7`) — still never print it.
4. `requestDetails` table can be EMPTY (count 0) — do not rely on it.
5. `~/.9router/model-catalog.json` = capability catalog (vision/audio/pdf flags), NOT routing.
6. DB is live (WAL): open read-only: `sqlite3.connect('file:/home/agentops/.9router/db/data.sqlite?mode=ro', uri=True)`.

Never read/print `~/.9router/jwt-secret`, `~/.9router/auth`, or full API keys.

Quick verification loop:
```python
import sqlite3
con = sqlite3.connect('file:/home/agentops/.9router/db/data.sqlite?mode=ro', uri=True)
print(con.execute("SELECT name, models FROM combos WHERE name=?", (alias,)).fetchone())
for r in con.execute("SELECT timestamp, provider, model, status FROM usageHistory ORDER BY rowid DESC LIMIT 6"):
    print(r)
```
