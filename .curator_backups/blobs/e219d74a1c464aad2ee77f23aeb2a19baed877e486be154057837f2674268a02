# Multi-Agent Orchestration: Delegation vs Profile Workers & Single-Poller Migration

## 1. `delegate_task` Limitation (Hermes Core)

`delegate_task(goal=..., tasks=...)` in Hermes:
- **Spawns anonymous, ephemeral subagents only:** Children inherit parent's execution model and environment. They do NOT load `~/.hermes/profiles/<name>/SOUL.md`, persona, or profile-specific memory/skills.
- **Cannot target named worker profiles:** There is no `profile='udin'` parameter in `delegate_task`.
- **Proper invocation for true worker profiles on a single machine:**
  ```bash
  hermes -p udin run --workdir /path/to/repo "Task prompt..."
  ```
  This preserves the specialized system prompt (`SOUL.md`), distinct tools, and isolated context window.

## 2. Telegram Bot-to-Bot Mechanics & Silent Drops

- **Telegram Server-Side Filtering:** By default, Telegram Bot API drops bot-to-bot updates in groups to prevent infinite loops. BotFather Bot-to-Bot mode must be explicitly configured.
- **Hermes Gateway Guard (`gateway/authz_mixin.py:509`):**
  Even if Telegram delivers the update, Hermes gateway inspects `source.is_bot`. Unless `TELEGRAM_ALLOW_BOTS` in `~/.hermes/.env` is set to `"mentions"` or `"all"`, the incoming bot message is dropped silently without error. Default is `"none"`.

## 3. Telegram Gateway Cutover (Server to Local Machine)

Telegram permits only **one active polling connection (`getUpdates`) per bot token**. Running gateways on two hosts simultaneously triggers HTTP 409 Conflict / continuous reconnect loops.

### Cutover Procedure (VM 111 → WSL PC)
1. **Stop & disable source gateway on VM 111:**
   ```bash
   systemctl --user stop hermes-gateway.service
   systemctl --user disable hermes-gateway.service
   ```
2. **Verify source gateway is inactive:**
   ```bash
   systemctl --user is-active hermes-gateway.service  # expected: inactive
   ```
3. **Start gateway on target machine (WSL PC):**
   ```bash
   hermes gateway start
   ```

### Rollback Procedure
If target gateway fails:
1. Target: `hermes gateway stop`
2. Source (VM 111): `systemctl --user enable --now hermes-gateway.service`

## 4. canoPi-kanban Task Lifecycle via API

Tasks move through a strict state machine:
- `TODO` → `READY`: `POST /api/tasks/{id}/publish` with `{"actor": "orchestrator"}`
- `READY` → `RUNNING`: `POST /api/tasks/{id}/claim` with `{"worker": "name", "actor": "name"}` (generates run_id & epoch lease)
- `RUNNING` heartbeat: `POST /api/tasks/{id}/heartbeat` with `{"worker": "name", "epoch": N}`
- `RUNNING` → `REVIEW`: `POST /api/tasks/{id}/reports` with `{"actor": "name", "summary_md": "..."}`
- `REVIEW` → `DONE`: `POST /api/tasks/{id}/reviews` with `{"actor": "reviewer", "report_id": "...", "decision": "approve"}`
- `REVIEW` → `TODO`: `decision: "request_changes"` returns the task to revisi queue.
