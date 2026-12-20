# Notion Property ID Reference

Property IDs are URL-encoded as used in `ntn` CLI commands.

## Tasks Database (data_source_id: `29d27120-1743-812f-84ea-000b32c43c64`, database_id: `29d27120-1743-814c-a5f7-ded3f4b62612`)

| Property | Display Name | API ID (URL-encoded) | Type |
|----------|-------------|---------------------|------|
| Name | Name | `title` | title |
| Status | Status | `qpaC` | status |
| Priority | Priority | `f%7Dt%60` | select |
| Day to-do | Day to-do | `ukk%7B` | select |
| Place | Place | `%3F%3BBq` | multi_select |
| Assignee | Assignee | `bJZG` | people |
| Docs | Docs | `%40MdL` | relation |
| Stacks | Stacks | `QklW` | relation |
| Timeline | Timeline | `E%7DXp` | date |
| Created by | Created by | `%7CBwq` | created_by |

## Stacks Database (data_source_id: `29d27120-1743-81bf-858c-000bfd8deb6e`)

| Property | Display Name | API ID (URL-encoded) | Type |
|----------|-------------|---------------------|------|
| Stacks | Stacks | `title` | title |
| Category | Category | `cZmq` | select |
| Day | Day | `fDAN` | multi_select |
| Status | Status | `yQ%40%40` | status |
| Progress | Progress | `oB%7B~` | rollup |
| Progress bar | Progress bar | `uLz%3C` | formula |
| Resources | Resources | `LzKV` | url |
| Schedule | Schedule | `E%5Bjh` | rich_text |
| CRM Peeps | CRM Peeps | `uFYp` | relation |
| Notes | Notes | `lJ%3Fo` | relation |
| Tasks | Tasks | `%7Dc%3F%5B` | relation |

## Usage in ntn CLI

Always use the URL-encoded API ID:
```bash
# Correct
properties[qpaC][status][name]="To-do"
properties[f%7Dt%60][select][name]="1. High"

# Wrong - will fail
properties[Status][status][name]="To-do"
properties[Priority][select][name]="1. High"
```