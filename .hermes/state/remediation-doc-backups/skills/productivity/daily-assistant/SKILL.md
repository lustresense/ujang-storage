---
name: daily-assistant
description: Personal daily manager: Notion-backed tasks, morning/evening briefings, pending check-in, Telegram Topic routing. Upgrades notion-telegram-tasks.
trigger: User discusses personal tasks, schedule, deadlines, progress, priorities, check-in, reminder, reschedule in DM or Daily Assistant Topic.
tools: [terminal, write_file, read_file, patch, search_files, cronjob, delegate_task]
---

# Daily Assistant

Personal daily manager cross-session using Notion as single source of truth and Telegram Topics for organized interaction.

## Architecture

- **Source of truth**: Notion Task Management DB (`29d27120-1743-814c-a5f7-ded3f4b62612`) + Stacks (`29d27120-1743-81bf-858c-000bfd8deb6e`)
- **Interaction**: Telegram group `-1004421355449` (supergroup, forum enabled) with three topics:
  - `Daily Assistant` — task commands, check-in, reschedule (user ↔ Ujang)
  - `Daily Briefing` — one-way notifications: morning agenda, evening review
  - `Task Reminders` — future: due/overdue alerts (deferred)
- **Scheduler**: Two native `no_agent` cron jobs (07:00 WIB morning, 20:00 WIB evening) — activate after acceptance tests
- **Cross-session**: Notion stores task truth. Pending check-in persistence is deferred until a supported storage mechanism and access policy are verified.
- **Separation**: Personal tasks only; engineering/Kanban/delegation/coding excluded via intent detection

## Notion Schema & Adapter

See `references/notion-schema.md` for property IDs, Stack mapping, and API patterns.

Key properties:
- `Name` (title)
- `Status` (status): To-do / In progress / Done
- `Priority` (select): 1. High / 2. Medium / 3. Low
- `Day to-do` (select): Senin–Minggu
- `Place` (multi_select): Flexible / On-site
- `Timeline` (date, `E%7DXp`): work schedule
- `Deadline` (date, `w%5DGj`): hard deadline
- `Stacks` (relation, `QklW`): Stack page ID

## Daily Planning & Evening Review

See `references/planning-review.md` for deterministic algorithms.

**Morning (07:00 WIB)** — fresh Notion query:
1. Today's agenda: tasks where `Day to-do` = today OR `Timeline.start` = today OR `Deadline` = today
2. Top 3: deterministic sort by Priority (High→Low), then Deadline (earliest), then Timeline (earliest), then creation time
3. Due/overdue: `Deadline` < today OR (`Timeline.end` < today AND Status ≠ Done)

**Evening (20:00 WIB)** — fresh Notion query:
1. Completed today: Status = Done AND `last_edited_time` date = today
2. In Progress: Status = In progress
3. To-do: Status = To-do AND (Day to-do = today OR Timeline.start = today OR Deadline = today)
4. Check-in question sent to Daily Assistant Topic (no auto-complete)

## Reminder & Reschedule Rules

See `references/reminder-reschedule.md`.

- Reminders: deferred (Task Reminders Topic not active yet)
- Reschedule: manual only via Daily Assistant Topic; no auto-reschedule
- No auto-complete, no stale fallback, no auto-update of Notion

## Telegram Topic Routing

See `references/topic-routing.md`.

- Topic binding via Hermes `telegram.group_topics` config
- `require_mention` bypass for Daily Assistant Topic via `free_response_topics`
- Setup in DM; group = one-way notification target
- Only Owner (ID 931592129) can modify Notion via bot

## Pending Check-In

See `references/pending-checkin.md`.

- Stored in Notion: custom property or dedicated page
- Resumed from any session (DM or Topic)
- Cleared after explicit check-in response

## Files

- `scripts/daily-briefing.sh` — morning briefing (no-agent cron)
- `scripts/evening-review.sh` — evening review (no-agent cron)
- `scripts/pending-checkin.sh` — check-in state (atomic, locked)
- `references/notion-schema.md` — property IDs, Stack mapping, API patterns
- `references/planning-review.md` — deterministic algorithms
- `references/reminder-reschedule.md` — rules
- `references/topic-routing.md` — Hermes config, thread IDs
- `references/pending-checkin.md` — storage format, resume logic

## Compatibility

`notion-telegram-tasks` marked as compatibility shim; both can coexist but only `daily-assistant` receives active development. `task-create.sh` unchanged (backward compatible).