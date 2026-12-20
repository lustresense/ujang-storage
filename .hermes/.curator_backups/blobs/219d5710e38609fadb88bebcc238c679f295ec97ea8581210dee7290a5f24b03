# Notion Integration Reference

## API Endpoints
- Search: `ntn api v1/search query=""`
- Query database: `ntn api v1/data_sources/<data_source_id>/query -X POST`
- Create page: `ntn api v1/pages -X POST ...`
- Update page: `ntn api v1/pages/<page_id> -X PATCH ...`

## Authentication
- Token format: `ntn_...` or `secret_...` (shown once at creation)
- Store in `~/.hermes/.env` as `NOTION_API_KEY`
- Export: `export NOTION_API_TOKEN=$NOTION_API_KEY` and `export NOTION_KEYRING=0`

## Property IDs (Database-Specific)
Capture via query endpoint. Example mapping:
| Property | API ID | Type |
|----------|--------|------|
| Name | `title` | title |
| Status | `qpaC` | status |
| Priority | `f%7Dt%60` | select |
| Day to-do | `ukk%7B` | select |
| Place | `%3F%3BBq` | multi_select |
| Stacks | `QklW` | relation |
| Timeline | `E%7DXp` | date |
| Assignee | `bJZG` | people |
| Docs | `%40MdL` | relation |

## Stack Mapping (Example)
```bash
declare -A STACK_MAP=(
  ["computer vision"]="3cf27120-1743-8092-beb8-cddba2034417"
  ["digimar"]="3cf27120-1743-8092-..."
)
```

## Known Quirks
- `last_edited_time` does NOT update on status-only PATCH
- Rate limit: ~3 req/sec
- API version: `2025-09-03` required
- `data_source_id` for query, `database_id` for create
- Empty POST body: omit entirely, don't send `'{}'`
- `ntn` expects `key=value` args, not JSON