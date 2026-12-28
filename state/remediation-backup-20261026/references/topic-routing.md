# Telegram Topic Routing — Daily Assistant

## Scope

- **Group**: `-1004421355449`
- **Owner**: `931592129` (mutations authorized solely for this ID)
- **Members**: All present members authorized read access
- **Forum Topics**:
  - `Daily Assistant` (`thread_id: 5`): Two-way task interaction
  - `Daily Briefing` (`thread_id: 6`): One-way notifications
  - `Task Reminders` (`thread_id: 7`): Deferred

## Hermes Configuration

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

- **Mention Requirement**: Global `require_mention` preserved; thread 8 exempted via `free_response_topics`.
- **Notion Authority**: Only Telegram Owner ID `931592129` may create or update tasks.
- **Task Creation Constraint**: Requires explicit Stack (`Stacks` relation `QklW`); no generic fallback permitted.
- **Delivery Pre-acceptance**: Scheduled messages route to Owner DM until acceptance tests pass; no cron polling to threads.
- **Unmapped Topics**: Silent fall-through.
