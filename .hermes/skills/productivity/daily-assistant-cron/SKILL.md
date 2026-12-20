---
name: daily-assistant-cron
description: Compatibility shim — SUPERSEDED / DO NOT SCHEDULE. Single engine: skill `daily-assistant` (da_run.py via ~/.hermes/scripts/da-morning.sh, da-evening.sh).
version: "1.0.0"
author: Ujang
license: MIT
metadata:
  hermes:
    tags: [cron, no-agent, telegram, notion, daily-briefing, ical]
    related_skills: [daily-assistant, parsing-optimize]
---

> LEGACY-NOTE-2026-10-26: SUPERSEDED / DO NOT SCHEDULE. The `/tmp/*.txt` two-step pattern and chat id -5327996327 below are obsolete. Single engine: skill `daily-assistant` (da_run.py via ~/.hermes/scripts/da-morning.sh, da-evening.sh).

## When to Use
- Build a daily assistant that sends morning/evening briefings via Telegram group
- Use `no_agent: true` cron jobs to deliver content without LLM quota waste
- Separate LLM generation (interactive DM) from delivery (bash cron)
- Sync Notion database dates to iOS Calendar via iCal feed (FotMob-style)
- Mandatory Stack field in task syntax (parentheses = relation)

---

# Daily Assistant Cron Pattern

## Core Architecture: LLM Generates -> No-Agent Cron Delivers

### Problem
Cron jobs running every few minutes with full LLM agent waste quota. Most "daily assistant" tasks only need periodic delivery of pre-generated content.

### Solution: Split the Pipeline

```
LLM Agent (DM)                          VM Cron (no_agent: true)
1. Query Notion                         0 7 * * *  morning-brief.sh
2. Format markdown                      0 20 * * * evening-review.sh
3. Write to /tmp/*.txt                  Zero LLM tokens
                                        Bash only, reads /tmp/*.txt
                                        Fallback if file missing
```

### Cron Job Config (Hermes cronjob tool)
```json
{
  "action": "create",
  "name": "morning-brief",
  "schedule": "0 7 * * *",
  "script": "morning-brief.sh",
  "no_agent": true,
  "deliver": "local"
}
{
  "action": "create",
  "name": "evening-review",
  "schedule": "0 20 * * *",
  "script": "evening-review.sh",
  "no_agent": true,
  "deliver": "local"
}
```

### Script Template (~/.hermes/scripts/morning-brief.sh)
```bash
#!/usr/bin/env bash
# morning-brief.sh -- No-agent cron delivery
# Reads /tmp/morning-brief.txt -> POST to Telegram group

set -euo pipefail

BOT_TOKEN=$(grep TELEGRAM_BOT_TOKEN ~/.hermes/.env | cut -d= -f2-)
CHAT_ID="${TELEGRAM_DAILY_CHAT_ID:--5327996327}"

TEXT=$(cat /tmp/morning-brief.txt 2>/dev/null || echo "Belum ada briefing hari ini")

curl -s -X POST "https://api.telegram.org/bot$BOT_TOKEN/sendMessage" \
  -d chat_id="$CHAT_ID" \
  -d text="$TEXT" \
  -d parse_mode="Markdown" \
  -d disable_web_page_preview="true" >/dev/null
```

### Generate Briefing Prompt (DM Ujang)
```
Generate morning briefing:
1. Query Notion data_source_id 29d27120-1743-812f-84ea-000b32c43c64
2. Filter: Timeline=today, Status!=Done
3. Group by Stack (relation QklW), sort by Priority (f%7Dt%60)
4. Output to /tmp/morning-brief.txt with format:
   *Morning Briefing - $(date +%A, %d %B %Y)*
   
   *Computer Vision*
   - [High] laprak comvis -- Timeline: 2026-10-30 -- Place: Flexible
   
   *PA*
   - [Medium] fixkan PA -- Timeline: today -- Place: Rumah
```

---

## Notification Routing: Group vs DM

| Channel | Purpose | Bot |
|---------|---------|-----|
| Telegram Group (muted) | One-way daily briefings, no notification clutter | @agentsensebot |
| DM Ujang | Interactive: task-create, planning, STT parsing, generate briefing | @agentsensebot |
| Single Bot | No new bot setup needed | @agentsensebot |

**Rationale**: Owner deletes/ignores group notifications but checks DM. Group = archive, DM = action.

---

## iCal Sync for Notion -> iOS Calendar (FotMob-style)

### Native Limitation
Notion API has **no iCal feed for databases**. Notion Calendar app connects external calendars (Google/iCloud/Outlook) but doesn't expose database tasks as iCal.

### Option 1: notiontocalendar.com (Recommended, 5-min setup)
- Free tier: 30 events, 6-hour refresh (Apple schedule)
- Steps:
  1. Login notiontocalendar.com with Notion account
  2. Grant access to "task management" database
  3. Select Timeline (date property) as event date
  4. Copy private .ics URL
  5. iPhone: Calendar -> Calendars -> Add Calendar -> Subscribe -> paste URL -> iCloud
- Result: Tasks with Timeline appear in iOS Calendar read-only, auto-refresh

### Option 2: Cloudflare Worker + CalDAV (Near real-time)
- Architecture: Notion webhook -> Cloudflare Worker -> iCloud CalDAV
- Requires: iCloud CalDAV URL (iCloud.com -> Calendar -> Share -> CalDAV), Cloudflare account
- Result: Dedicated "Notion" calendar in iCloud, ~1 min sync, two-way not supported (iCloud edits overwritten)

### Option 3: 2sync / Make / n8n (Two-way, overkill for read-only)
- Use if need Google Calendar two-way sync

---

## Mandatory Stack Rule (User Preference)

### Syntax
```bash
task-create "nama task (stack)" [priority] [status] [day] [place] [deadline]
```

### Enforcement (in task-create.sh)
- Parentheses (stack) = Stack relation (required)
- Script exits 1 if no (stack) found, lists available stacks from STACK_MAP
- Auto-resolves stack name -> Stacks DB page ID via relation property QklW

### Current Stack Map
```bash
declare -A STACK_MAP=(
  ["computer vision"]="3cf27120-1743-8092-beb8-cddba2034417"  # Ws Computer Vision
)
```

### Adding New Stacks
1. Query Stacks DB: ntn api v1/data_sources/29d27120-1743-81bf-858c-000bfd8deb6e/query -X POST
2. Find stack name + page ID
3. Add to STACK_MAP in task-create.sh

---

## Notion Database Schema Reference

### Task Management (Primary)
| Property | API ID | Type | Values |
|----------|--------|------|--------|
| Name | title | title | -- |
| Status | qpaC | status | To-do, In Progress, Done |
| Priority | f%7Dt%60 | select | 1. High, 2. Medium, 3. Low |
| Day to-do | ukk%7B | select | Senin-Minggu |
| Place | %3F%3BBq | multi_select | Kampus, Rumah, Flexible |
| Assignee | bJZG | people | -- |
| Docs | %40MdL | files | -- |
| Stacks | QklW | relation | -> Stacks DB |
| Timeline | E%7DXp | date | YYYY-MM-DD |

### Stacks (Relation Target)
| Property | API ID | Type |
|----------|--------|------|
| Name | title | title |
| Tasks | (back-ref) | relation |

### IDs
- Task DB (create): 29d27120-1743-814c-a5f7-ded3f4b62612
- Task DB (query): 29d27120-1743-812f-84ea-000b32c43c64
- Stacks DB (query): 29d27120-1743-81bf-858c-000bfd8deb6e

---

## Parsing-Optimize Integration

This skill must be loaded with parsing-optimize for any user instruction in this domain.

- Owner: Indonesian santai (gw/lu), voice-to-text, messy input
- Parse silently, infer from context, max 2 clarifying questions
- Smallest coherent change, validate proportionally, report briefly
- Never override explicit user request with existing code patterns
- User corrections = first-class skill signals, embed in skill

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| ntn: command not found | npm install -g ntn (ensure ~/.local/bin in PATH) |
| API token invalid | Check NOTION_API_TOKEN exported, NOTION_KEYRING=0 |
| Day_x20_to-do not a property | Use API ID ukk%7B not display name |
| Telegram not sending | Check TELEGRAM_BOT_TOKEN in .env, chat_id correct |
| Cron not firing | Verify cronjob list, no_agent: true, script in ~/.hermes/scripts/ |
| iCal not updating | Apple refreshes ~6 hours; force refresh: Calendar -> Calendars -> info -> Refresh |

---

## Related Skills
- notion-telegram-tasks -- User-owned skill with full implementation details
- parsing-optimize -- Mandatory for all user instructions