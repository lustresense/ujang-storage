---
name: notion-telegram-tasks
description: 'Compatibility shim. Daily Assistant workflow (briefing, check-in, Topic routing) is owned by skill `daily-assistant`. Canonical task-create: ~/.hermes/scripts/task-create.sh.'
version: "1.0.0"
author: Ujang
license: MIT
metadata:
  hermes:
    tags: [notion, telegram, tasks, cron, productivity]
    related_skills: [daily-assistant]
---

> LEGACY-NOTE-2026-10-26: Compatibility only. Daily Assistant workflow (briefing, check-in, Topic routing) is owned by skill `daily-assistant`. Do not schedule polling/briefing jobs from this skill; `task-create.sh` canonical copy: ~/.hermes/scripts/task-create.sh.

## When to Use
- Create Notion tasks from Telegram with short syntax `task-create "name (stack)" ...`
- Cron polling for new task notifications via Telegram (every 2 min)
- Free-tier Notion integration, no Workers required
- All config on VM 111 (agentops@pa-hitl-server)

# Notion to Telegram Task Management

## Overview
Free-tier Notion integration for personal task management:
- Create tasks from short syntax: task-create "name (stack)" [priority] [status] [day] [place] [deadline]
- Cron polling (every 2 min) detects new tasks -> sends Telegram notification
- All config on VM 111 (agentops@pa-hitl-server)

## Prerequisites (already done)
1. Notion integration created at https://notion.so/my-integrations
2. Database "task management" shared to integration
3. Token stored in /home/agentops/.hermes/.env:
   NOTION_API_KEY=ntn_...
   TELEGRAM_BOT_TOKEN=8606093946:...
4. ~/.bashrc exports:
   export NOTION_API_TOKEN=ntn_...
   export NOTION_KEYRING=0
5. ntn CLI installed: npm install -g ntn

## Database IDs
- Query data_source_id: 29d27120-1743-812f-84ea-000b32c43c64
- Create database_id: 29d27120-1743-814c-a5f7-ded3f4b62612
- Stacks data_source_id: 29d27120-1743-81bf-858c-000bfd8deb6e

## Property IDs (mapped)
| Property | API ID |
|----------|--------|
| Name | title |
| Status | qpaC |
| Priority | f%7Dt%60 |
| Day to-do | ukk%7B |
| Place | %3F%3BBq |
| Assignee | bJZG |
| Docs | %40MdL |
| Stacks (relation) | QklW |
| Timeline | E%7DXp |

## Stack Mapping (auto-resolved)
In task-create.sh STACK_MAP:
"computer vision" -> "3cf27120-1743-8092-beb8-cddba2034417"  # Ws Computer Vision
Add new stacks by querying Stacks DB and adding to map.

## Scripts

### 1. task-create.sh
Location: /home/agentops/.hermes/scripts/task-create.sh
Usage:
task-create "laprak comvis (computer vision)" high todo jumat flexible 2026-10-30
task-create --list-stacks
Features:
- Stack required (parentheses syntax: (stack name))
- Auto-links Stack relation via QklW
- Priority: high->1. High, medium->2. Medium, low->3. Low
- Status: todo/done/in progress/review
- Day: senin/selasa/rabu/kamis/jumat/sabtu/minggu
- Place: free text (multi-select)
- Deadline: YYYY-MM-DD -> Timeline date

### 2. notion-poll.sh
Location: /home/agentops/.hermes/scripts/notion-poll.sh
- Polls database every 2 min via cron
- Tracks last_edited_time per task in /home/agentops/.hermes/cache/notion-last-poll.json
- First run: saves baseline (no notifications)
- Subsequent runs: detects new tasks -> sends Telegram message
- Known limitation: Notion last_edited_time doesn't update on status-only PATCH -> update detection limited

Telegram message format:
NEW *New Task*
TASK test notif3
STATUS Status: To-do
LINK https://app.notion.com/p/...

### 3. Cron Job
Job ID: 5e94dd938482
Name: notion-poll-telegram
Schedule: */2 * * * *
Script: /home/agentops/.hermes/scripts/notion-poll.sh
Delivery: local (logs only, Telegram sent via bot)

## Aliases (in ~/.bashrc)
alias task-create='/home/agentops/.hermes/scripts/task-create.sh'

## Adding New Stacks
1. Query Stacks DB: ntn api v1/data_sources/29d27120-1743-81bf-858c-000bfd8deb6e/query -X POST
2. Find stack name + page ID
3. Add to STACK_MAP in task-create.sh

## Troubleshooting
- ntn: command not found -> npm install -g ntn (ensure ~/.local/bin in PATH)
- API token invalid -> check NOTION_API_TOKEN exported, NOTION_KEYRING=0
- Day_x20_to-do not a property -> use API ID ukk%7B not display name
- Telegram not sending -> check TELEGRAM_BOT_TOKEN in .env, chat_id=931592129

## Extending
- Add update detection: track full property hash, not just last_edited_time
- Add deadline reminders: query tasks with Timeline <= today
- Add /task Telegram command handler via Hermes gateway