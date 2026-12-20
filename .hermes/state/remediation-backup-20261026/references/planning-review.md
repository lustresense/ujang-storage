# Daily planning and review

Use `Asia/Jakarta` local date. Query Notion fresh for each run. Abort on query, pagination, parse, or schema errors; never present stale cached results as current.

## Morning 07:00

1. Fetch all relevant open tasks (paginate to `has_more=false`).
2. Today's agenda if `Day to-do` matches weekday OR Timeline start date equals today OR Deadline start date equals today.
3. Due/overdue: Deadline before today; also Timeline end before today only as stale-schedule warning, never label as hard deadline.
4. Top three open tasks sorted deterministically: Priority High, Medium, Low; Deadline ascending (missing last); Timeline ascending (missing last); created_time ascending; stable page ID tiebreaker.
5. Render compact list with status and separate schedule/deadline labels. Empty agenda is valid; do not invent tasks.

## Evening 20:00

Fetch fresh/paginated tasks. Present status counts and today's relevant tasks grouped Done, In progress, To-do. `last_edited_time` alone does not prove completion happened today: do not claim completed today unless a completion timestamp/property supports it. Ask Owner what was completed, what remains, and whether priorities changed. Never patch Notion from an unanswered prompt or infer completion.

## Output and failure

Dry-run prints exact rendered message to stdout and performs no Telegram sends or Notion writes. API errors exit nonzero with no success-shaped output. Idempotency should use the local date + briefing type only after successful delivery; retry must not silently suppress a failed/uncertain send. State updates atomic and lock-protected.