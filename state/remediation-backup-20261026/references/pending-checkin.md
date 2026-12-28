# Pending Check-In

## Scope & Constraints

- **Phase**: Conversational question only.
- **No Background Daemon**: No cron or reminder polling until acceptance.
- **No Automatic Mutations**: Never auto-modify or infer task updates in Notion without explicit instruction from Owner ID `931592129`.
- **Stack Requirement**: Tasks require an explicit Stack (`Stacks` relation `QklW`); no generic fallback allowed.

## Operational Flow

1. **Evening Review (20:00 WIB)**:
   - Summarizes daily tasks (Completed, In Progress, To-do).
   - Prompts check-in question in destination topic (Owner DM during pre-acceptance).
2. **Conversational Processing**:
   - Owner replies in DM or Daily Assistant (`thread_id: 5`).
   - Task completion: Updates Notion only upon explicit confirmation.
   - Reschedule: Prompts for confirmed Timeline/Deadline before writing Notion.
   - No reply: State remains untouched.

## Invariants

- Notion remains single source of truth.
- Unanswered check-ins remain pending conversationally without repetitive alerts.
