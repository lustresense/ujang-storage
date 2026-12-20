> LEGACY-NOTE-2026-10-26: SUPERSEDED by skill `daily-assistant`. Historical design notes only; do not implement.

# Daily Assistant Architecture (Session 2026-10-22)

## Overview
Morning/evening briefings via Telegram Group + Notion, with iOS Calendar sync via iCal feed.

## Architecture

| Component | Role |
|-----------|------|
| **DM Ujang** | Brain (LLM): generates briefing content, saves to file/Notion |
| **Telegram Group** | Channel: one-way notifications (07:00 & 20:00 WIB) |
| **Cron `no_agent: true`** | Delivery: bash only, reads file → `curl` POST to group |
| **Notion** | Source of truth: tasks, timeline, stack, daily briefing pages |

## Cron Jobs (via `cronjob` tool)

### Morning Briefing (07:00 WIB)
```json
{
  "action": "create",
  "name": "morning-brief",
  "schedule": "0 7 * * *",
  "script": "morning-brief.sh",
  "no_agent": true,
  "deliver": "local"
}
```

### Evening Review (20:00 WIB)
```json
{
  "action": "create",
  "name": "evening-review",
  "schedule": "0 20 * * *",
  "script": "evening-review.sh",
  "no_agent": true,
  "deliver": "local"
}
```

## Scripts (in `~/.hermes/scripts/`)

| Script | Function |
|--------|----------|
| `morning-brief.sh` | Reads `/tmp/morning-brief.txt` → POST to Telegram group |
| `evening-review.sh` | Reads `/tmp/evening-review.txt` → POST to Telegram group |
| `generate-briefings.sh` | (LLM, DM Ujang) queries Notion → generates both files |

## Group Setup

- **Group `chat_id`**: Forward message from group to DM Ujang to capture
- **Bot token**: `@agentsensebot` token or other bot active in group
- **Group muted**: No notification pile-up in DM

## Notion → iOS Calendar Sync (iCal Feed)

### Best Option: notiontocalendar.com (FotMob-like)

1. Connect Notion account at notiontocalendar.com
2. Grant access to "task management" database
3. Select `Timeline` property as date field
4. Get private `.ics` URL (e.g., `https://notiontocalendar.com/ical/xyz123.ics`)
5. iPhone: Calendar → Calendars → Add Calendar → Subscribe → paste URL → iCloud
6. Tasks with `Timeline` appear in iOS Calendar read-only, refresh ~6 hours

**Free tier:** 30 events, 6-hour cache. Paid: more events, faster refresh.

### Alternative: notion-caldav Cloudflare Worker (Near Real-time)

- Deploy Worker → Notion webhook → iCloud CalDAV
- Refresh ~1 minute, separate "Notion" calendar in iCloud
- Needs: iCloud CalDAV URL + Cloudflare account

**Recommendation:** Start with iCal feed (5 min setup). Upgrade to CalDAV bridge if 6-hour delay matters.

## Key Decisions from Session

- **No GCal needed** — Notion → iCal → iCloud → iOS chain is cleanest for visual calendar
- **Cron `no_agent: true`** saves LLM quota (bash only delivery)
- **Briefing generation stays in DM Ujang** (LLM) — separation of concerns
- **Notion as single source of truth** for tasks, timeline, stack, briefings