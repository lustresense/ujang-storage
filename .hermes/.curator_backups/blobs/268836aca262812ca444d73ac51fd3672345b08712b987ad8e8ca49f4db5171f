# Pending Check-In

Operational local JSON state at `~/.hermes/state/daily-assistant/pending-checkin.json`.

## Scope & Constraints

- **Storage Location**: Local state file `~/.hermes/state/daily-assistant/pending-checkin.json` (exclusive non-blocking lock at `pending-checkin.lock`). No custom properties or pages in Notion for pending state.
- **Privacy & Schema**: NO stored task titles or task content text. Only store task IDs, message IDs, question string, chat/thread IDs, owner ID, timestamp, and status.
- **Authorized Owner**: Filter by owner user ID `931592129`. No mutations or state changes by other users.
- **Cross-Session Testing Status**: Cross-session actual Telegram reply integration is **BELUM DIUJI** (tested only under subprocess persistence).
- **Single Source of Truth**: Notion remains the single source of truth for task status. Re-query actual Notion for task IDs on resume.
- **No Fabricated Progress**: Ambiguous pending state or unclear status replies require asking the owner for clarification; never invent task progress or auto-resolve.
- **Expiration Policy**: Open check-ins expire after 48 hours. Expired records are retained with status `expired`, never deleted, and never auto-change Notion task state.

## Operational Flow

1. **Evening Delivery (20:00 WIB)**:
   - `da_run.py evening` invokes `render_briefing.py` for evening review rendering.
   - Bot API delivers message to Topic 5 (`thread_id: 5`).
   - If delivery is successful, `da_run.py` calls `pending_checkin.create_pending(...)` to register an open check-in.
   - If ledger delivery status is `ambiguous`, require manual verification before resending; no automatic forced resend.
2. **Interactive Reply Handling**:
   - In any inbound session (DM or Topic), run `resolve-context` before acting on check-in replies.
   - Verify `owner_user_id == 931592129`.
   - If `state == "ambiguous"`, prompt Owner for clarification.
   - If `state == "single"`, fetch task details fresh from Notion using `task_ids`.
   - On explicit confirmation from Owner:
     - Update Notion task status via API / `ntn`.
     - Call `pending_checkin resolve <id> --status answered --resolution "<text>"`.
   - On user cancellation or explicit dismissal:
     - Call `pending_checkin resolve <id> --status cancelled`.

## CLI Reference (`pending_checkin.py`)

Implementation at `/home/agentops/.hermes/skills/productivity/daily-assistant/scripts/pending_checkin.py`:

```bash
# List pending check-ins (default: open)
python3 /home/agentops/.hermes/skills/productivity/daily-assistant/scripts/pending_checkin.py list [--status open|answered|cancelled|expired|superseded]

# Resolve context for incoming thread (applies 48h expiry sweep, returns JSON)
python3 /home/agentops/.hermes/skills/productivity/daily-assistant/scripts/pending_checkin.py resolve-context [--thread-id <thread_id>] [--now <iso8601>]
# Output: {"state": "none"|"single"|"ambiguous", "pending": <item>|null, "candidates": [<ids>]}
# Exit code: 0 on success, 2 on ambiguous state, 1 on error

# Mark resolved
python3 /home/agentops/.hermes/skills/productivity/daily-assistant/scripts/pending_checkin.py resolve <id> --status answered|cancelled [--resolution "<text>"]

# Create pending item (called by da_run.py)
python3 /home/agentops/.hermes/skills/productivity/daily-assistant/scripts/pending_checkin.py create --date YYYY-MM-DD --chat-id <chat_id> --thread-id <thread_id> --owner-user-id 931592129 [--task-ids id1,id2] [--question "<text>"] [--message-ids 1,2] [--kind evening]

# Explicit expiry sweep
python3 /home/agentops/.hermes/skills/productivity/daily-assistant/scripts/pending_checkin.py expire [--now <iso8601>]
```

## Schema & Item Structure

```json
{
  "id": "2026-10-26-evening-5",
  "date": "2026-10-26",
  "chat_id": "-1004421355449",
  "thread_id": "5",
  "owner_user_id": "931592129",
  "status": "open",
  "created_at": "2026-10-26T20:00:00+07:00",
  "updated_at": "2026-10-26T20:00:00+07:00",
  "task_ids": ["page-id-1", "page-id-2"],
  "question": "Evening check-in",
  "message_ids": [101, 102],
  "resolution": null,
  "status_reason": null,
  "kind": "evening"
}
```

Disallowed keys will fail validation. No task names, bodies, or notes are stored.
