# 9Router Provider-Failure Diagnosis (accounts, bans, credential loss)

Use when the user reports a provider "kenapa2" (Antigravity/Claude/Codex etc. failing,
alias falling back, accounts locked). Companion to `9router-latency-forensics.md` —
that one answers "why slow", this one answers "why dead". Evidence-first, read-only.

## Two evidence sources — know which answers what

1. **`usageHistory` (SQLite) records successes only** on this install: every row has
   `status='ok'`. Absence of error rows is NOT proof requests succeeded.
2. **`journalctl --user` is the failure source.** The gateway logs there, not in files
   (`~/.9router/logs/` only has an old first-start log).

```bash
export XDG_RUNTIME_DIR=/run/user/$(id -u)
# unit shows as identifier "9router-server[<pid>]" but -u 9router-server may return
# nothing — grep the full user journal instead:
journalctl --user --since "YYYY-MM-DD HH:MM" --until "..." --no-pager \
  | grep "9router-server" | grep -iE "<pattern>"
```

Installed version: `grep -m1 '"version"' ~/.local/lib/node_modules/9router/package.json`
(this install: 0.5.116, 2026-11).

## DB access without locking the live gateway

```python
sqlite3.connect('file:/home/agentops/.9router/db/data.sqlite?mode=ro', uri=True)
```

Key tables: `combos` (alias → model pool), `providerConnections` (accounts; columns
`provider, name, email, isActive`), `usageHistory` (per-request accounting incl.
`provider, model, timestamp`), `requestDetails` (often empty — not a failure signal).

## Log signature → meaning

| Journal line | Meaning |
|---|---|
| `[AUTH] No credentials for provider: X` | All connections for X gone/inactive in DB |
| `403 ... "disabled in this account for violation of Terms of Service"` + `"reason": "TOS_VIOLATION"` + `appeal_url` | Upstream banned the account(s). Official appeal URL comes inside the error payload — cite it, never invent one |
| `[AUTH] all N accounts locked for <model> (reset after Xh) \| lastError=undefined` | Per-model quota lock across the whole pool; not a ban |
| `[AG_QUOTA] <conn-id> \| CACHE_BLOCK <model> — skip upstream until <ts>` | Locally learned quota skip; healthy, self-expiring |
| `[FALLBACK] ACC:<email> UNAVAILABLE (403) → NEXT ACCOUNT` | Rotation cascade — count occurrences to see how many accounts died |
| `[BG_TOKEN_REFRESH] Connection refresh finished {email, provider}` | Credential healthy at time T — use last occurrence to bound when death happened |
| `ERROR 429 ... FreeUsageLimitError` | opencode free tier exhausted (unrelated to other providers) |
| `stream stall timeout` | Upstream/network stall, not auth |

## Timeline recipe (worked example, Antigravity ban 2026-11-15)

1. **When did usage stop?** `SELECT substr(timestamp,1,10), COUNT(*) FROM usageHistory
   WHERE provider='antigravity' GROUP BY 1 ORDER BY 1 DESC;` → last day with rows.
2. **What killed it?** journalctl grep non-refresh antigravity lines in the gap window:
   quota lock (00:22) → 403 TOS_VIOLATION cascade across all 6 accounts (01:17,
   86 occurrences) → `No credentials` (03:45).
3. **Who was hit?** `grep -oE "ACC:[a-z0-9.@]+"` over the window, `sort | uniq -c`.
4. **Is it gone from config?** `SELECT provider, email FROM providerConnections` →
   zero rows for the provider. Connection deletion is NOT logged — you cannot
   attribute auto-purge vs manual delete without more evidence; say so.
5. **Health before death:** last `[BG_TOKEN_REFRESH] ... finished` for that provider.

## Interpretation guardrails

- A ban after ~2 months of heavy multi-account rotation is a **server-side ToS
  enforcement**, not a router fingerprint bug. Do not recommend router swaps as a fix.
- Distinguish clearly: per-model quota lock (auto-resets, hours) vs account ban
  (needs appeal, days/never).
- Policy: report facts + the upstream's own appeal URL. Never help recreate/rotate
  accounts or mask traffic to evade enforcement — that is the same violation.
- Other providers keep working while one dies; check combo `models` (JSON array) to
  see what the alias still routes to before declaring the gateway down.
