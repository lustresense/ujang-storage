---
name: cron-polling-notifications
description: "Poll API on cron, diff state, send Telegram alerts."
---

# Cron Polling + Telegram Notifications

## Overview
Generic pattern for polling an API on a schedule, comparing state to detect new/updated items, and sending formatted Telegram messages. Implemented via a shell script + cron job.

## Core Components

### 1. Polling Script Template
Location: `templates/poll-script.sh.template`

Key functions:
- Load API credentials from `~/.hermes/.env`
- Query API endpoint, extract relevant fields (id, name, status, edited_time, url)
- Compare with previous state stored in cache file (`~/.hermes/cache/<name>-last-poll.json`)
- Detect: new items (id not in prev), updated items (edited_time changed)
- Send Telegram notification via Bot API
- Save current state as new baseline

### 2. State Tracking
- Cache file: JSON object keyed by item ID
- Each entry: `{id, name, status, edited, url}`
- First run saves baseline, skips notifications
- Subsequent runs diff and notify

### 3. Telegram Delivery
- Bot token from `.env` (`TELEGRAM_BOT_TOKEN`)
- Chat ID hardcoded or from env
- Markdown formatting for readability
- Silent fail if token missing (logs only)

### 4. Cron Job
- Schedule via `cronjob` tool (e.g., `*/2 * * * *`)
- Delivery: `local` (logs only, notifications via bot)
- Skills: `["terminal"]`

## Notion-Specific Implementation (see references/notion-integration.md)

### Property ID Mapping
Required for any Notion database. Capture via:
```bash
ntn api v1/data_sources/<data_source_id>/query
```

Common property IDs (database-specific):
- Name: `title`
- Status: `qpaC` (status type)
- Priority: `f%7Dt%60` (select)
- Day to-do: `ukk%7B` (select)
- Place: `%3F%3BBq` (multi_select)
- Stacks: `QklW` (relation)
- Timeline: `E%7DXp` (date)
- Assignee: `bJZG` (people)
- Docs: `%40MdL` (relation)

### Stack Relation Auto-Link
- Maintain `STACK_MAP` in wrapper: lowercase key → Notion page ID
- Parse `(stackname)` from task title
- Inject relation on create

### Known Notion Quirks
- `last_edited_time` does NOT update on status-only PATCH
- Use full property query for reliable change detection
- Rate limit: ~3 req/sec
- API version: `2025-09-03` required

## Wrapper Script Pattern (see templates/task-create.sh.template)

Short syntax: `task-create "name (stack)" [priority] [status] [day] [place] [deadline]`

Features:
- Mandatory stack via parentheses
- Auto-resolves stack key to Notion page ID
- Defaults for optional fields
- Validates stack exists, lists available on error
- `--list-stacks` helper

## Setup Checklist
1. Create integration at notion.so/my-integrations
2. Share database/page to integration
3. Store token in `~/.hermes/.env` as `NOTION_API_KEY`
4. Export `NOTION_API_TOKEN` and `NOTION_KEYRING=0` in `~/.bashrc`
5. Install `ntn` CLI: `npm install -g ntn`
6. Map property IDs via query
7. Create poll script from template
8. Create wrapper script from template
9. Test manually, then deploy cron job

## Pitfalls
- `ntn` CLI expects filter args as `key=value`, not JSON body
- Empty POST body: omit entirely, don't send `'{}'`
- Telegram bot token in `.env` may have newline → strip with `tr -d '\n\r '`
- First cron run must be baseline (no notifications)
- Notion `data_source_id` vs `database_id`: query uses data_source, create uses database_id
- SSH LAN: VM → WSL for source edits only; tunnel independent

## Native Hermes Cron Wrapper

See `references/hermes-cron-wrapper.md` for disabling the default header/footer that breaks notification previews.