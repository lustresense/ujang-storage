# Telegram Topic Routing — Daily Assistant

## Scope

- **Group**: `-1004421355449`
- **Owner**: `931592129` (mutations and state changes authorized solely for this ID; reject mutations from other users)
- **Members**: All present members authorized read access
- **Forum Topics**:
  - `Daily Assistant` (`thread_id: 5`): Two-way task interaction, interactive evening check-in, manual reschedule, task commands
  - `Daily Briefing` (`thread_id: 6`): One-way notifications: morning agenda briefing
  - `Task Reminders` (`thread_id: 7`): Active: one-way alarms with interactive inline keyboard buttons (Start, Snooze, Reschedule, Done), zero-token execution via gateway callback (`da:*`).

## Hermes Configuration

Config patch is staged ONLY; new-session auto-load/inbound pending owner restart permission.

```yaml
platforms:
  telegram:
    extra:
      group_topics:
        - chat_id: -1004421355449
          topics:
            - name: Daily Assistant
              thread_id: 5
              skill: daily-assistant
            - name: Daily Briefing
              thread_id: 6
            - name: Task Reminders
              thread_id: 7
      free_response_topics:
        - "-1004421355449:5"
```

## Routing & Authorization Rules

- **Mention Requirement**: Global `require_mention` preserved; thread 5 exempted via `free_response_topics`.
- **Notion Authority**: Only Telegram Owner ID `931592129` may create, update, or resolve tasks. Other users' mutations rejected.
- **Task Creation Constraint**: Requires explicit Stack (`Stacks` relation `QklW`); no generic fallback permitted.
- **Delivery Engine**: Single engine `render_briefing.py` via `da_run.py` via `~/.hermes/scripts/da-{morning,evening}.sh`.
- **Delivery Mechanism**: Bot API single delivery mechanism. Future native `no_agent` cron jobs must configure `deliver=local` to avoid duplicate delivery.
- **Topic Separation**:
  - Morning briefing tree routes to Topic 6 (`thread_id: 6`) at 07:00 WIB.
  - Evening check-in routes to Topic 5 (`thread_id: 5`) at 19:30 WIB with pending check-in.
  - Interactive evening escalation follow-up ("Gimana laporan hari ini?") routes to Topic 5 (`thread_id: 5`) at 19:45, 20:15, and auto wrap-up at 21:00.
  - Topic 6 is strictly one-way morning agenda; evening check-in never posts to Topic 6.
  - Topic 7 (`thread_id: 7`) active for timed task alarm notifications with interactive inline buttons.
- **Ledger Verification**: Ledger status `ambiguous` requires manual verification; no automatic forced resend.
- **Scheduler**: Native Hermes no-agent cron jobs active for morning briefing (07:00 WIB), evening review (19:30/20:00 WIB), and 5-minute task reminders (`da-task-reminders.sh`).
- **Unmapped Topics**: Silent fall-through.
