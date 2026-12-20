# 9Router Combos: Latency, Token Load, and Audit Diagnostics

## 1. The Combo Fallback Trap (HTTP 200 vs Latency)

In 9Router, model combos (e.g. `worker`, `advisor-or-reviewer`) sequentially try models listed in `combos` table (`~/.9router/db/data.sqlite`):
- Fallback ONLY triggers on HTTP errors (429, 500, 502, 503, 504) or hard connection timeouts.
- If the first model in the combo is a free-tier endpoint (e.g. `oc/mimo-v2.6-flash-free`) that returns HTTP 200 after 10–15 seconds of upstream queuing, 9Router considers it successful and **never falls back** to faster models down the list (such as `cx/gpt-6-luna`).
- To prevent slow turns on heavy workloads, ensure priority models in the combo array are high-throughput providers, or reorder the JSON array directly in SQLite or the 9Router dashboard.

## 2. Token Volume Churn vs Free-Tier Bottlenecks

A combo model can perform blazing fast on minimal prompts (e.g. 300–1000 tokens) but completely choke when prompt tokens blow up:
- Agent tool execution (command stdout, read_file dumps, raw diffs) accumulates quickly in session state, driving prompt tokens to 80,000–95,000+ per request.
- Free-tier models degrade non-linearly under 90k+ tokens, resulting in massive latency spikes (10s to 30s).
- In contrast, lightweight harnesses (e.g. Oh My Pi / OMP) running the same combo alias may feel instant because they maintain a lean context budget and stream the first token (TTFB < 1s).

## 3. Investigating What Actually Served (9Router SQLite)

Never guess or assume which provider/model handled a request based solely on config or high-level status. Query 9Router's internal ledger directly:

```python
import sqlite3

conn = sqlite3.connect('/home/agentops/.9router/db/data.sqlite')
conn.row_factory = sqlite3.Row
cur = conn.cursor()

# Check combo model sequence
cur.execute("SELECT name, models FROM combos WHERE name='worker'")
row = cur.fetchone()
print(f"Combo: {row['name']} -> {row['models']}")

# Inspect recent requests: actual model served and token load
cur.execute("""
    SELECT timestamp, provider, model, promptTokens, completionTokens, status 
    FROM usageHistory 
    ORDER BY rowid DESC LIMIT 10
""")
for r in cur.fetchall():
    print(dict(r))
conn.close()
```

## 4. Benchmark Pitfall: Trivial "Say OK" vs Real Agent Workloads

- Running a 5-token `"Say OK"` non-streaming probe only measures connection handshake and fixed provider overhead.
- It does NOT reflect agent latency with a 90k token prompt, full tool schemas, and multi-turn message arrays.
- Non-streaming batch requests (standard in Telegram gateway adapters) force the user to wait for total completion, amplifying perceived slowness compared to streaming CLI environments.

## 5. Linux Environment Guard (`XDG_RUNTIME_DIR`)

When auditing systemd user services (`9router.service`, `hermes-gateway.service`):
```bash
export XDG_RUNTIME_DIR=/run/user/$(id -u)
systemctl --user status 9router.service
```
Omitting `XDG_RUNTIME_DIR` in non-interactive/SSH shells often results in false `inactive` readings or DBus bus connection errors.
