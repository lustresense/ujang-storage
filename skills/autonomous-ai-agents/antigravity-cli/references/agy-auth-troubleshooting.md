# AGY Auth: Account Reverts After Re-login (Token Clobber)

Symptom: user logs out/in with a new Google account, `agy` keeps running as the OLD account; headless runs fail with `RESOURCE_EXHAUSTED (code 429): Individual quota reached`.

## Root cause (verified 2026-12-09, VM111)

A long-running interactive `agy` process (started weeks earlier, e.g. inside tmux) holds the OLD account's OAuth token in memory and **refreshes it hourly, writing it back to the token file** — silently overwriting every new login.

Evidence pattern that proves it (match to the millisecond):
- Token file mtime: `stat -c '%y' ~/.gemini/antigravity-cli/antigravity-oauth-token`
- Old process log line: `token refreshed, new expiry=...` at the exact same timestamp
- New runs then log: `applyAuthResult: email=<old account>` + the 429.

## Diagnosis (read-only)

```bash
# 1. Which account is each run actually using?
grep -o "applyAuthResult: email=[^,]*" ~/.gemini/antigravity-cli/log/*.log | tail

# 2. Who last wrote the token file? Compare mtime vs refresh lines
stat -c '%y' ~/.gemini/antigravity-cli/antigravity-oauth-token
grep -n "token refreshed" ~/.gemini/antigravity-cli/log/cli-<oldstart>.log | tail

# 3. Find stale holders
ps -eo pid,lstart,cmd | grep -E "agy|antigravity" | grep -v grep
tmux ls; tmux list-panes -a -F '#{session_name} pid=#{pane_pid} cmd=#{pane_current_command}'
lsof ~/.gemini/antigravity-cli/antigravity-oauth-token
```

Log of a long-lived process = the log file named with its START time (e.g. `cli-20261126_142943.log`), still appended to long after start.

## Fix

1. Inventory tmux panes BEFORE killing — confirm only idle shells, no service backend (`agy-tg` runs under systemd, not tmux).
2. `kill <pid>` (graceful; verify exit) then `tmux kill-server` if the session only held that shell.
3. Owner re-logs in via SSH: `agy /login` (OAuth needs the owner's browser — agent cannot do this).
4. Verify:
   ```bash
   grep -o "applyAuthResult: email=[^,]*" $(ls -t ~/.gemini/antigravity-cli/log/*.log | head -1)
   timeout 90 agy -p /usage --output-format json   # must NOT return 429
   ```
5. Watch token file mtime over the next refresh window (~1h) to confirm no other writer.

## Notes

- Token file: `~/.gemini/antigravity-cli/antigravity-oauth-token` (never read/print its contents).
- Each HOME has its own token file: a login done in WSL (`user_06`) does not affect VM111 (`agentops`) and vice versa.
- `agy-tg serve-socket` (Telegram router) spawns `agy` fresh per request — it reads whatever the token file currently holds, so it is NOT the clobberer; it just surfaces the symptom.
- Quota check without spending tokens: `agy -p /usage --output-format json` returns weekly/5h remaining per model group.
