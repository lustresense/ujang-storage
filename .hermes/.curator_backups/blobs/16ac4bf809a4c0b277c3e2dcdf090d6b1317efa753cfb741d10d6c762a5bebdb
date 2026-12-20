# Changelog

## 0.0.4 - 2026-10-29

### Fixed
- Today's planned tasks (`timeline_start == today` or `timeline_end == today`) now correctly map to urgency rank 1 (`🟡 AGENDA HARI INI`) instead of being buried under `⚪ SEDANG JALAN / RENCANA AKTIF`.
- Message 23 in Topic 6 reconciled in-place with the actual requested simulation for Friday, 30 Okt 2026 (2 Comvis tasks from Notion), replacing the artificial 7-item dummy dump.

### Verified
- 86/86 test suite passed (64 regression + 7 rich-payload + 15 tree acceptance).
- Message 23 live Telegram receipt verified with 11 UTF-16 bold and italic entities.

## 0.0.3 - 2026-10-29

### Changed
- Adopted Opsi 1 Tree Bold + Emoji format based on Owner selection.
- Urgency groups now use status icons (🔴 LEWAT TENGGAT, 🟡 TENGGAT HARI INI, 🟡 MENDEKATI, ⚪ RENCANA AKTIF/LAMA).
- Relative deadline label parenthesized (e.g. `Tenggat 27 Okt (Telat 2 hari)`), location tagged with `📍 Di lokasi`.
- Message 23 in Daily Briefing updated live and verified (31 entities, 990 chars).

### Verified
- 86/86 test suite passed (64 regression + 7 rich-payload + 15 tree acceptance).
- Live dry-run Notion morning/evening operational.

## 0.0.2 - 2026-10-29

### Fixed
- Telegram delivery now includes real bold/italic entities with UTF-16 offsets per chunk, not literal Markdown or unformatted text.
- Priority/status, deadline, plan and location appear on separate metadata lines.
- Existing dummy message 23 edited in place; Telegram response verified 31 matching bold/italic entities, 982 characters.

### Verified
- 64 regression tests, 7 rich-payload acceptance tests and 15 Tree acceptance tests passed.
- Live Notion dry-run morning/evening: exit 0, 562/633 characters, empty stderr.
- Query/auth/parser/build_message, runner main, config, scheduler definitions and operational ledger/pending state unchanged.

### Rollback
Restore `render_briefing.py`, `da_run.py` and `test_da_run.py` from `/home/agentops/.hermes/state/da-rich-parent-before/`. No gateway restart required.

### Limits
- Telegram accepted actual formatting; iPhone visual appearance still requires Owner feedback. Cron activation not included.

## 0.0.1 - 2026-10-29

### Changed
- Morning/evening plain-text renderer uses urgency → Stack → task Tree hierarchy.
- Indonesian priorities, actual in-progress status, relative deadlines, WIB timestamps, Timeline ranges and On Site context.
- At most 5 unique active tasks, 1400-character budget and accurate overflow. Historical Done hidden; no inferred completion time, blockers or device requirements.
- Query/auth/task parsing/returned IDs, delivery runner, pending state, gateway configuration and scheduler definitions preserved.

### Verified
- 64 unit/regression tests plus 15 parent acceptance checks passed.
- Real Notion wrappers: morning 542 characters, evening 613 characters, exit 0, Tree output, empty stderr.
- Synthetic preview delivered to Daily Briefing Topic 6, message 23. Notion unmodified.

### Limits
- Tree is text, not interactive buttons or a persistent ordinal reply mapping.
- No new completion timestamps/dependency schema; no claim of completed-today or blocked status without evidence.
- Routine schedule activation is outside this change. iPhone viewport appearance has not been visually verified.

### Rollback
Restore render_briefing.py from `/home/agentops/.hermes/state/da-tree-before-20261029/`; restore parent-owned test_render_mobile.py from `/home/agentops/.hermes/state/da-tree-parent-baseline/`. No gateway restart required.
