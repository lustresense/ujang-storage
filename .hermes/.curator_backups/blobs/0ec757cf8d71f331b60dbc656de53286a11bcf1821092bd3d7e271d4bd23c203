# Notion Database Schema Reference

## Task Management (Primary)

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

## Stacks (Relation Target)

| Property | API ID | Type |
|----------|--------|------|
| Name | title | title |
| Tasks | (back-ref) | relation |

## IDs

- Task DB (create): 29d27120-1743-814c-a5f7-ded3f4b62612
- Task DB (query): 29d27120-1743-812f-84ea-000b32c43c64
- Stacks DB (query): 29d27120-1743-81bf-858c-000bfd8deb6e

## Current Stack Map (in task-create.sh)

```bash
declare -A STACK_MAP=(
  ["computer vision"]="3cf27120-1743-8092-beb8-cddba2034417"  # Ws Computer Vision
)
```