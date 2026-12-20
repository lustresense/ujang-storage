# Notion schema and adapter

Task Management DB: `29d27120-1743-814c-a5f7-ded3f4b62612`; query via data source `29d27120-1743-812f-84ea-000b32c43c64`. Stacks data source: `29d27120-1743-81bf-858c-000bfd8deb6e`.

| Property | API id | Type | Semantics |
|---|---|---|---|
| Name | `title` | title | Task label |
| Status | `qpaC` | status | To-do / In progress / Done |
| Priority | `f%7Dt%60` | select | 1. High / 2. Medium / 3. Low |
| Day to-do | `ukk%7B` | select | Day label; not a timestamp |
| Place | `%3F%3BBq` | multi_select | Flexible / On-site |
| Timeline | `E%7DXp` | date | Work schedule |
| Deadline | `w%5DGj` | date | Hard due date |
| Stacks | `QklW` | relation | Stack page relation |

Query only the existing data source. `ntn api v1/data_sources/{id}/query -X POST`; headless env: `NOTION_API_TOKEN` sourced from configured environment and `NOTION_KEYRING=0`. Never print credentials. On API failure, report failure; never use cached results as fresh data.

Create pages using database ID as parent. Named `--timeline` writes Timeline; `--deadline` writes Deadline. Legacy sixth positional date remains Timeline for compatibility. Do not bulk reinterpret or migrate existing dates. Validate dates as ISO `YYYY-MM-DD` and verify Stack relation resolves before creation; require explicit Stack in chat task syntax.

Date-only properties are all-day/date values; do not infer time or timezone from them. Use current local date from `Asia/Jakarta` for daily selection.

Notion integration access controls apply through the authenticated API; this workflow must reject mutations from identities other than Telegram Owner ID `931592129`. Do not reveal task details in logs beyond the configured destination.