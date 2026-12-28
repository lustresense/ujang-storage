# Daily Assistant mobile rendering brief

Scope: renderer output only, no Notion writes, no scheduler/routing/gateway changes. Owner authorized autonomous implementation following rejection of raw evening database dump.

## Source-backed principles
- NN/g, Concise, SCANNABLE, and Objective: users scan, concise factual content with visible structure improves usability. https://www.nngroup.com/articles/concise-scannable-and-objective-how-to-write-for-the-web/ (parent extraction successful).
- Telegram sendMessage text supports 1–4096 characters after entity parsing; message_thread_id selects Topic. https://core.telegram.org/bots/api#sendmessage (parent source read).
- The current delivery path intentionally uses plain text, strips asterisks and does not set parse_mode. Keep that invariant to avoid new escaping/HTML risks. HTML is optional, not inherently superior for this scoped change.

## Product choices (not external benchmark facts)
- Summary max5 unique active tasks, around1400 characters, not a claim of exactly one phone viewport.
- Indonesian dates and headings; no decorative emoji, raw ISO, repeated Place/priority.
- Hide historical Done list; no invented completion timestamps.
- Separate actual deadline from plan; old plan is a review signal, not automatic rescheduling or proven missed hard deadline.
- Detail remains in existing Notion or conversational request; no new dashboard or invented links.
- All query task IDs retained for pending/context; display truncation must never discard operational task references.

## Acceptance
- Both actual wrapper live read-only renders exit0; compare chars/line counts without logging private content.
- Unit regressions for old Done hidden, overflow and dedup, date localization, long names, unknown Stack, deadline vs plan, deterministic ordering, complete task IDs.
- Existing delivery/recovery/pending tests remain green, including real local fake-server chunking test for long messages (separate from compact default rendering).
- Protected config/cron/wrapper/runner/state files hash-identical before/after.
- Report example in Owner chat, no unscheduled extra group broadcast.
