---
name: notion-task-automation
description: Compatibility shim. Daily Assistant workflow (briefing, check-in, Topic routing) is owned by skill `daily-assistant`. Canonical task-create: ~/.hermes/scripts/task-create.sh.
trigger: User wants to create Notion tasks from chat without manual UI clicks.
tools: [terminal, write_file, patch, skill_manage]
---

> LEGACY-NOTE-2026-10-26: Compatibility only. Daily Assistant workflow (briefing, check-in, Topic routing) is owned by skill `daily-assistant`. Do not schedule polling/briefing jobs from this skill; `task-create.sh` canonical copy: ~/.hermes/scripts/task-create.sh.

# Notion Task Automation

Automates task creation in a Notion database from short chat syntax. Handles property ID mapping, Stack (relation) linking, and date/deadline fields.

## Setup (one-time)

1. **Create Notion integration** at `notion.so/my-integrations` → copy Internal Integration Secret (`ntn_...`)
2. **Share target database** with the integration (menu `...` → Connect to)
3. **Store token in VM** (`~/.hermes/.env`):
   ```bash
   echo "NOTION_API_KEY=ntn_xxx" >> ~/.hermes/.env
   ```
4. **Install `ntn` CLI** (Linux):
   ```bash
   npm install -g ntn
   ```
5. **Set env for `ntn`** (add to `~/.bashrc`):
   ```bash
   export NOTION_API_TOKEN=$NOTION_API_KEY
   export NOTION_KEYRING=0
   ```

## Wrapper Script

Location: `~/.hermes/scripts/task-create.sh` (see `scripts/task-create.sh`)

Usage:
```bash
task-create "nama task (stack)" [priority] [status] [day] [place] [deadline]
```

Examples:
```bash
task-create "laprak comvis (computer vision)" high todo jumat flexible 2026-10-30
task-create "review PR (mpp gen ai)" medium progress
task-create "bikin deck (personal)" low done sabtu on-site
```

### Syntax Rules

| Part | Format | Maps to Notion Property |
|------|--------|------------------------|
| Task name | Free text before `(` | `Name` (title) |
| Stack | Inside `(...)` | `Stacks` (relation) |
| Priority | `high`/`1`, `medium`/`2`, `low`/`3` | `Priority` (select) |
| Status | `todo`, `progress`, `done` | `Status` (status) |
| Day | `senin`–`minggu` / `mon`–`sun` | `Day to-do` (select) |
| Place | `flexible`, `on-site` | `Place` (multi_select) |
| Deadline | `YYYY-MM-DD` | `Timeline` (date) |

All args optional after task name. Defaults: priority=Medium, status=To-do, place=Flexible.

## Property ID Mapping (Reference)

Notion API uses URL-encoded property IDs, not names. Current database mapping:

| Property | API ID (URL-encoded) | Type |
|----------|---------------------|------|
| Name | `title` | title |
| Status | `qpaC` | status |
| Priority | `f%7Dt%60` | select |
| Day to-do | `ukk%7B` | select |
| Place | `%3F%3BBq` | multi_select |
| Assignee | `bJZG` | people |
| Docs | `%40MdL` | relation |
| Stacks | `QklW` | relation |
| Timeline | `E%7DXp` | date |

Database IDs:
- `data_source_id` (query): `29d27120-1743-812f-84ea-000b32c43c64`
- `database_id` (create): `29d27120-1743-814c-a5f7-ded3f4b62612`

See `references/notion-property-ids.md` for full reference.

## Stack Mapping (Reference)

Stack display name → Stack page ID (in Stacks database `29d27120-1743-81bf-858c-000bfd8deb6e`):

| Stack Name | Page ID |
|------------|---------|
| Computer Vision / Ws Computer Vision | `3cf27120-1743-8092-beb8-cddba2034417` |
| MPP Gen AI | `3e427120-1743-802f-8ee0-dc0ac6f480f5` |
| MPP Digital Marketing | `3cf27120-1743-8056-8fda-d7a7ac20affc` |
| Research Team | `3ba27120-1743-801b-acb4-c92edef789bd` |
| Personal | `39527120-1743-8006-b113-f4f723d479f6` |
| Fovene | `32327120-1743-8040-86c3-eb9db4350304` |
| Final Task | `32327120-1743-8063-a670-e75796bea5fb` |
| Diskominfo Internship | `32327120-1743-80b8-844d-ea8089b98b80` |

See `references/stack-mapping.md`. Add new stacks by querying the Stacks database.

## Notion `ntn` CLI Patterns

### Query database
```bash
NOTION_API_TOKEN=$NOTION_API_KEY NOTION_KEYRING=0 ntn api v1/data_sources/{DATA_SOURCE_ID}/query -X POST
```

### Create page (task)
```bash
NOTION_API_TOKEN=$NOTION_API_KEY NOTION_KEYRING=0 ntn api v1/pages \
  parent[database_id]={DATABASE_ID} \
  properties[Name][title][0][text][content]="{name}" \
  properties[{STATUS_ID}][status][name]="{status}" \
  properties[{PRIORITY_ID}][select][name]="{priority}" \
  properties[{DAY_ID}][select][name]="{day}" \
  properties[{PLACE_ID}][multi_select][0][name]="{place}" \
  properties[{STACKS_ID}][relation][0][id]="{stack_page_id}" \
  properties[{TIMELINE_ID}][date][start]="{date}" \
  properties[{TIMELINE_ID}][date][end]="{date}"
```

### Update page (patch relation)
```bash
NOTION_API_TOKEN=$NOTION_API_KEY NOTION_KEYRING=0 ntn api v1/pages/{PAGE_ID} -X PATCH \
  properties[{STACKS_ID}][relation][0][id]="{stack_page_id}"
```

## Cron Polling for Notifications (Planned)

Future: cron job polling `/query` every 2–5 min, tracking `last_edited_time` hashes, sending Telegram `send_message` on new/changed tasks.

## Pitfalls

- **Property IDs are URL-encoded** — use `qpaC` not `Status`, `f%7Dt%60` not `Priority`
- **Stack relation needs page ID from Stacks database** — not the Tasks database
- **`ntn` CLI requires `NOTION_API_TOKEN` and `NOTION_KEYRING=0`** for headless VM
- **Multi-select takes array** — `properties[PLACE_ID][multi_select][0][name]`
- **Date property needs both start and end** for single-day deadline
- **Parentheses in task name = Stack** — wrapper strips `(...)` and uses as stack key
- **Integration must be shared to database** — else 404 on query/create
- **Rate limit ~3 req/sec** — fine for personal use, batch if scaling

## Files in This Skill

- `scripts/task-create.sh` — wrapper script (copy to `~/.hermes/scripts/`)
- `references/notion-property-ids.md` — property ID reference
- `references/stack-mapping.md` — stack name → page ID mapping