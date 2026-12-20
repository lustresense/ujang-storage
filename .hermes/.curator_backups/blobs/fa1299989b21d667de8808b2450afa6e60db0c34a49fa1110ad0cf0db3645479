# Watchdog Orchestrator Guardrails & Troubleshooting

## 1. Watchdog Command Boundaries
- **PO-Only Commands via Telegram `/wd`**:
  `wdctl ack <id>`, `wdctl unhold`, `wdctl disarm`, `wdctl root`
  These commands are in `_PO_ONLY_RX` regex in `engine.py`. If executed by the agent via terminal, watchdog will actively block them with `[watchdog:hard_limits] Perintah ini hanya untuk PO (lewat /wd di Telegram).`
- **Agent/Orchestrator Permitted Commands**:
  - `wdctl status` — inspect watchdog state, active leases, running children, open incidents.
  - `wdctl lease create <id> --repo <path> --scope '<glob>' --goal '<goal>'` — creates formal worker lease.
  - `wdctl brief <id>` — generates brief with `[wd-lease:<id> gen:<gen>]` to be pasted into worker goal.
  - `wdctl lease list`, `wdctl lease show <id>`, `wdctl lease revoke <id>`, `wdctl lease release <id>`, `wdctl lease reissue <id>`.
  - `wdctl verify <id>`, `wdctl integrate-check <id>`.
  - `wdctl incidents` (read-only inspection of open alerts).
  - `wdctl events --limit <n>`.

## 2. Gateway Async Delegation Session Hijack Trap
- **Symptom**: Top-level orchestrator session is suddenly blocked by watchdog with `[watchdog:revoked_lease]` or `zombie` error: "Worker ini sudah dinyatakan selesai/berhenti. Tidak boleh memanggil tool lagi."
- **Root Cause**: When a background process finishes inside an async delegation child, gateway's `_resolve_async_delegation_session` (`gateway/run.py:16362`) may erroneously switch the Telegram routing key (`agent:main:telegram:group:...`) to point to the child subagent's session ID (`2026...`).
- **Diagnosis**:
  1. Check `state.db`: query `sessions` table for the current chat's `session_key`.
  2. Check `watchdog.db`: query `children` table for that `session_id`. If `status='completed'`, watchdog treats the session as a stopped worker.
- **Remedy**:
  1. Switch or reset the Telegram session to a fresh top-level session.
  2. Verify in `sessions.json` that `session_key` points to a clean session ID that is NOT registered as a child in `watchdog.db`.

## 3. Remote Tooling & Shell Deny Rules
- `approvals.deny` blocks `*curl*|*sh*` patterns.
- When installing runtime tools (e.g. Bun on WSL), do NOT use `curl -fsSL https://bun.sh/install | bash`. Use `npm install -g bun` via the active Node/NVM toolchain instead.
