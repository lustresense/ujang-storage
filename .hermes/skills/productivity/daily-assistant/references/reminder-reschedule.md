# Reminders and rescheduling

Timed reminders are active through the native Hermes poller (`task_reminders.py` via `da-task-reminders.sh`) scheduled every 5 minutes. It sends due Timeline (work plan) and Deadline (hard due date) alerts to Task Reminders Topic 7 with interactive Telegram inline keyboard buttons, deduped per task/property/timestamp. Date-only values are not timed alerts. Notion's own reminder toggle is not exposed by its documented API.

## Interactive Alarm UI & Zero-Token Callback Flow

- **Destination**: Topic 7 (`thread_id: 7`), formatted via `parse_mode: HTML`.
- **Buttons Layout**:
  - Row 1: `[ ▶️ Mulai (In Progress) ]` | `[ ⏳ Snooze 15m ]` (or `[ 🚫 Snooze Dikunci (<2 Jam) ]` if deadline $\le$ 2 hours).
  - Row 2: `[ 📅 Geser Nanti ]` | `[ ✅ Selesai ]`.
- **Hard Deadline Guard**: When `time_to_deadline <= 2.0 hours`, Snooze is locked to prevent missing critical hard deadlines.
- **Zero-Token Callback Handling**:
  - Gateway catches callback query pattern `da:<verb>:<task_id>` (authorized for Owner ID `931592129`).
  - Dispatches to executable `/home/agentops/.hermes/scripts/da-task-action.py <task_id> <verb>`.
  - Directly mutates Notion REST API without invoking LLM models (0 tokens).
  - Edits the Telegram message in-place with updated state (`In progress`, `Done`, `Snoozed`, `Rescheduled`) and contextual follow-up buttons (`[ ✅ Tandai Selesai ]`, `[ ⏸️ Jeda ]`).
- **Unanswered Alarm Fallback**:
  - Tasks unacknowledged during the day do not spam indefinitely; they are logged and evaluated during Evening Review (20:00 WIB, Topic 5) and listed under `⚪ RENCANA LAMA · PERLU DITINJAU` or `🔴 LEWAT TENGGAT` in Morning Briefing.

## Manual Reschedule Rules

When Owner asks to move a task, clarify the new work schedule (Timeline), hard deadline (Deadline), or both. Update only the requested property after confirming task identity and Owner identity. Date-only values remain date-only. Do not silently move deadlines, auto-reschedule, auto-complete, or infer a date from Day to-do. Confirm successful Notion write by reading the task back; on failure, report no change.