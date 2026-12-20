---
name: notion-database-operations
description: Compatibility shim — property reference only. Daily Assistant workflow is owned by skill `daily-assistant`.
version: 1.0.0
author: ujang
license: MIT
platforms: [linux]
prerequisites:
  env_vars: [NOTION_API_KEY]
  commands: [ntn]
metadata:
  hermes:
    tags: [Notion, Database, Tasks, CLI]
    related_skills: [daily-assistant]
---

> NOTE-2026-10-26: Property reference only. Daily Assistant workflow is owned by skill `daily-assistant`.

# Notion Database Operations

Class-level skill for operating on user's Notion Task Management database via `ntn` CLI. Covers property ID mapping, create/query/update patterns, and headless authentication.

## Target Database

- **Name:** Task Management
- **data_source_id:** `29d27120-1743-812f-84ea-000b32c43c64` (query)
- **database_id:** `29d27120-1743-814c-a5f7-ded3f4b62612` (create)
- **Integration:** ujang-task-bot

## Property ID Reference

See `references/property-id-mapping.md` for full property ID table and `ntn` syntax.

## Headless Auth (required)

```bash
export NOTION_API_TOKEN=$NOTION_API_KEY
export NOTION_KEYRING=0
# Persist in ~/.bashrc
```

## Common Operations

### Create Task (minimal)
```bash
ntn api v1/pages \
  parent[database_id]=29d27120-1743-814c-a5f7-ded3f4b62612 \
  properties[title][title][0][text][content]="Task Name" \
  properties[qpaC][status][name]="To-do" \
  properties[f%7Dt%60][select][name]="2. Medium"
```

### Create Task (full)
```bash
ntn api v1/pages \
  parent[database_id]=29d27120-1743-814c-a5f7-ded3f4b62612 \
  properties[title][title][0][text][content]="Task Name" \
  properties[qpaC][status][name]="To-do" \
  properties[f%7Dt%60][select][name]="1. High" \
  properties[ukk%7B][select][name]="Jumat" \
  properties[%3F%3BBq][multi_select][0][name]="Flexible" \
  properties[E%7DXp][date][start]="2026-10-30" \
  properties[E%7DXp][date][end]="2026-10-30"
```

### Query To-do tasks
```bash
ntn api v1/data_sources/29d27120-1743-812f-84ea-000b32c43c64/query -X POST \
  'filter[property]=Status filter[status][equals]=To-do'
```

### Query by Priority
```bash
ntn api v1/data_sources/29d27120-1743-812f-84ea-000b32c43c64/query -X POST \
  'filter[property]=Priority filter[select][equals]=1. High'
```

## Pitfalls

- **Property IDs are URL-encoded** — use exact IDs from reference (e.g., `f%7Dt%60` not `f}t`)
- **Status uses `status[name]`** not `select[name]`
- **Date requires both `start` and `end`** (can be identical)
- **Multi-select uses array index** `[0][name]`
- **Use `database_id` for create, `data_source_id` for query**
- **Token must be in `NOTION_API_TOKEN` env var** for `ntn` (not `NOTION_API_KEY` directly)

## Quick Wrapper Script

See `scripts/quick-task.sh` for a bash function that accepts natural language:
```bash
quick-task "laprak comvis" high todo jumat flexible 2026-10-30
```