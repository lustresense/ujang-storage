# Dalang Delegation & Session Guard Lessons

## Gateway Session Hijack Bug (Hermes Core #131578)
When a child subagent spawned via `delegate_task` starts a background process via `terminal(background=true)` with `notify_on_complete=true`, the completion notification entering the Telegram gateway can trigger `_resolve_async_delegation_session()` to switch the active Telegram session route to the child's session ID (`switch_session`).
Once the child task finishes, Dalang/Watchdog marks that session as `completed` / `stopped`. When the user subsequently chats on Telegram, their message is executed under that child session ID, immediately triggering `revoked_lease` / `zombie` incident blocks on all tool calls.

### Mitigation in Worker Briefs
In all worker goals/briefs:
1. Include explicit instruction: **`DILARANG memakai terminal(background=true) atau notify_on_complete! Selalu gunakan foreground terminal dengan timeout yang memadai.`**
2. Attach the lease token `[dalang-lease:<lease_id> gen:<N>]` at the beginning of the goal.
3. Keep 1 writer per file/scope to avoid merge collisions and `integrate_reject` errors.
