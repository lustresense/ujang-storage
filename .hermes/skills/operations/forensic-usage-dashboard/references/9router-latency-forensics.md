# 9Router Latency / Routing Forensics

9Router is the OpenAI-compatible gateway this Hermes install routes through (`base_url` in
`~/.hermes/config.yaml`, e.g. `http://100.115.156.202:20128/v1`). When the user reports "the model
is slow" or "why does tool X feel faster than Hermes on the same router", the gateway's own SQLite
accounting DB is ground truth. Read it before theorizing about model/provider speed.

## Locate the gateway + DB (read-only)

```bash
# Find the running Next.js process and its working dir
ps aux | grep -E '[n]ext-server'
ls -la /proc/<pid>/cwd   # -> ~/.local/lib/node_modules/9router/app

# The accounting DB (live)
~/.9router/db/data.sqlite
# Older/in-container copies may live under the app dir:
# ~/.local/lib/node_modules/9router/app/cli/.build-home/.9router/db/data.sqlite
```

Backups of the schema live in `~/.9router/db/backups/`. Never write to the live DB during an audit
unless the user explicitly approves a mutation.

## Tables that matter

| Table | What it answers |
|---|---|
| `combos` | Alias → ordered fallback chain of concrete `provider/model` IDs (JSON array in `models`). |
| `providerConnections` | Which upstream accounts are active, their `provider`, `name`, `priority`, `isActive`. |
| `usageHistory` | Per-request accounting: `provider`, `model`, `promptTokens`, `completionTokens`, `cost`, `status`, `timestamp`, `meta`. |
| `requestDetails` | Optional per-request payload echo (`data`). Often empty; `usageHistory` is the reliable source. |
| `settings` / `kv` | Gateway-level config. |

Read combos:

```sql
SELECT name, kind, models FROM combos;
SELECT id, provider, name, priority, isActive FROM providerConnections;
```

## The prompt_tokens tell (the actual diagnosis)

A combo alias routes to a *chain*; which concrete model served a given request is recorded in
`usageHistory.model`, not in the alias. The single most diagnostic column is `promptTokens`:

```sql
SELECT timestamp, provider, model, promptTokens, completionTokens, status
FROM usageHistory ORDER BY rowid DESC LIMIT 20;

SELECT model, COUNT(*) c, SUM(promptTokens) pt, SUM(completionTokens) ct
FROM usageHistory GROUP BY model ORDER BY c DESC LIMIT 20;
```

Interpretation:

- **Huge `promptTokens` (tens of thousands)** on a request the user perceives as trivial means the
  *client* is shipping a giant system prompt (SOUL.md + MEMORY.md + skills + tools) — the model
  isn't slow, the context is. This session saw Hermes send **90k–93k** prompt tokens per turn.
- **Small `promptTokens` (hundreds)** on the same alias from a leaner client (e.g. Oh My Pi / OMP,
  or a bare `curl` "Say OK") means the same upstream model answers fast with small context. Example:
  386–388 tokens from `antigravity/gemini-3.8-flash-high` and `codex/gpt-6-luna[1m]`.
- So "same combo, different perceived speed" is almost always **context bloat or client harness
  overhead**, not the model being slow. A free-tier model drowning in 90k tokens of prompt will be
  slow; the same model with 400 tokens is fast.

## Measure the request path (curl)

```bash
K="$HERMES_CUSTOM_100_115_156_202_20128_API_KEY"
B="http://127.0.0.1:20128/v1/chat/completions"

# non-stream total
curl -s -o /tmp/a.json -w "HTTP %{http_code} total=%{time_total}s\n" "$B" \
  -H "Authorization: Bearer $K" -H "Content-Type: application/json" \
  -d '{"model":"worker","messages":[{"role":"user","content":"Say OK"}],"max_tokens":5}'

# streaming TTFB (first data: line)
curl -sN "$B" -H "Authorization: Bearer $K" -H "Content-Type: application/json" \
  -d '{"model":"worker","messages":[{"role":"user","content":"Say OK"}],"max_tokens":5,"stream":true}' \
  | while IFS= read -r line; do t=$(date +%s%N); \
    [ -n "$line" ] && [ "$line" != "data: [DONE]" ] && { echo "TTFB=$(( (t-s)/1000000 ))ms"; break; }; done
```

Compare: non-stream `time_total` (waits for every token) vs stream TTFB (first token). A client that
streams feels fast even on a slow model; a client that buffers the full response feels slow.

Also check `usage.prompt_tokens` and `usage.prompt_tokens_details.cached_tokens` in the JSON — a big
`cached_tokens` value confirms a large repeated system prompt is being re-sent each turn.

## Common pitfalls

- **Don't blame the model from a repeated curl alone.** Repeatedly timing a "Say OK" call and
  concluding "model X is slow" ignores that the alias may route to a different concrete model per
  request, and ignores prompt-size effects. Check `usageHistory` first.
- **Don't assume two clients hit the same concrete model** just because they use the same alias.
  The alias is a fallback chain; `usageHistory.model` is what actually answered.
- **Don't guess at provider speed without reading `providerConnections`.** An inactive or
  low-priority connection may never be selected; a free-tier connection may be rate-limited.
- **Never print or log bearer/API keys.** Redact; reference by env-var name only.

## Reference data points (this install, 2026-10-16)

- Combo `worker` fallback chain (front → back):
  `oc/mimo-v2.6-flash-free`, `mmf/mimo-auto`, `oc/nemotron-3-ultra-free`,
  `openrouter/nvidia/nemotron-3-ultra-550b-a55b:free`, `nvidia/nvidia/nemotron-3-ultra-550b-a55b`,
  `nvidia/openai/gpt-oss-20b`, `ollama/nemotron-3-nano:30b`, `cx/gpt-6-luna`.
- Active `providerConnections`: 4× `antigravity` (Gemini), plus `openai-compatible-chat`,
  `openrouter`, `ollama`, `nvidia`, `codex`.
- Hermes requests on `worker` carried 80k–93k prompt tokens; lean clients on the same router
  carried ~386–388. Alias/provider prefix meanings: `oc/`=opencode, `cx/`=codex, `ag/`=antigravity.
