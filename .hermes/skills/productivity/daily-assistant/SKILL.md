---
name: daily-assistant
description: Use for personal agenda management via Notion-backed tasks, morning/evening briefings, pending check-in, and Telegram Topic routing.
trigger: User discusses personal tasks, schedule, deadlines, progress, priorities, check-in, reminder, reschedule in DM or Daily Assistant Topic.
tools: [terminal, write_file, read_file, patch, search_files, cronjob, delegate_task]
---

# Daily Assistant

Personal daily manager cross-session using Notion as single source of truth and Telegram Topics for organized interaction.

## Architecture

- **Source of truth**: Notion Task Management DB (`29d27120-1743-814c-a5f7-ded3f4b62612`) + Stacks (`29d27120-1743-81bf-858c-000bfd8deb6e`)
- **Interaction**: Telegram group `-1004421355449` (supergroup, forum enabled) with three topics:
  - `Daily Assistant` (`thread_id: 5`) — two-way task interaction, check-in, reschedule (user ↔ Ujang)
  - `Daily Briefing` (`thread_id: 6`) — one-way morning agenda only; evening check-in goes to Topic 5
  - `Task Reminders` (`thread_id: 7`) — active: one-way alarm cards with interactive inline keyboard buttons (`▶️ Mulai`, `⏳ Snooze 15m`, `📅 Geser Nanti`, `✅ Selesai`), zero-token execution via gateway callback (`da:*`).
- **Scheduler**: Native Hermes cron jobs active for morning briefing (07:00 WIB, `da-morning.sh`), evening check-in (19:30/20:00 WIB, `da-evening.sh`), and 5-minute task reminders (`da-task-reminders.sh`). All run `deliver=local` to avoid duplicate delivery.
- **Cross-session**: Pending check-in stored locally in JSON at `~/.hermes/state/daily-assistant/pending-checkin.json` (not in Notion). List/resolve-context before acting on check-in replies in any session; filter by owner user ID `931592129`, no mutations by other users. Re-query actual Notion for task IDs on resume.
- **Separation**: Personal tasks only; engineering/Kanban/delegation/coding excluded via intent detection

## Notion Schema & Adapter

See `references/notion-schema.md` for property IDs, Stack mapping, and API patterns.

Key properties:
- `Name` (title)
- `Status` (status): To-do / In progress / Done
- `Priority` (select): 1. High / 2. Medium / 3. Low
- `Day to-do` (select): Senin–Minggu
- `Place` (multi_select): Flexible / On-site
- `Timeline` (date, `E%7DXp`): work schedule (positional sixth date in task-create syntax)
- `Deadline` (date, `w%5DGj`): hard deadline
- `Stacks` (relation, `QklW`): Stack page ID

## Daily Planning & Evening Review

See `references/planning-review.md` for deterministic algorithms.

**Morning (07:00 WIB)** — fresh Notion query, Topic 6 (Daily Briefing):
1. Agenda: Status ≠ Done AND (`Day to-do` = today OR `Timeline.start` ≤ today OR `Deadline` ≤ today).
2. Tree task lengkap: kelompok urgensi Deadline/rencana, lalu urutan hierarki Stack (`Final Task` > Matkul > `Fovene` > `Personal` > lainnya). Di dalam stack, task wajib urut jam/waktu kronologis (earliest hour first, misal 09:00 sebelum 13:30); task tanpa jam urut prioritas High→Medium→Low, Deadline, nama. Jabarkan seluruh task tanpa catatan "balas detail" / "ketik detail".
3. Tenggat terlewat hanya dari `Deadline` < today. Timeline lama ditandai sebagai rencana yang perlu ditinjau, bukan hard deadline.
4. Tanggal Indonesia/WIB. Telegram bold untuk judul/kelompok/task, metadata italic pada baris terpisah melalui entities UTF-16, bukan teks Markdown literal.

**Evening (19:30 WIB)** — fresh Notion query, Topic 5 (Daily Assistant):
1. **Check-in ke Topic 5**: Ringkasan aktif (task In progress dan To-do) dikirim langsung ke Topic 5 beserta pertanyaan progres dan dicatat pending check-in. Topic 6 sama sekali tidak menerima pesan malam.
2. **Eskalasi Bertahap (Auto-Snooze No-LLM)**:
   - 19:45 WIB (+15m): Jika belum ada jawaban, ping ulang singkat `"Gimana laporan hari ini?"` di Topic 5.
   - 20:15 WIB (+30m): Jika belum ada jawaban, ping ulang singkat `"Gimana laporan hari ini?"` di Topic 5.
   - 21:00 WIB (jam 9 malam): Jika tetap belum ada respons, simpulkan otomatis (native no-LLM) & tutup laporan hari ini, task aktif dilanjutkan ke agenda besok.
3. Bahasa Indonesia, tanggal lokal WIB, tanpa ISO/Place berulang. Jangan mengarang completion atau memalsukan progres.

**Timeline vs Deadline**: `Timeline` (date property `E%7DXp`) is the work plan schedule — positional sixth date in canonical `task-create` syntax. `Deadline` (date property `w%5DGj`) is the hard due date. They are distinct; do not conflate.

**Ask for scheduling detail when creating or changing a personal task**: capture the work-plan date and, when useful, start time separately from the hard deadline date/time. If time is unspecified, keep date-only; never invent a time. Ask whether the owner wants a native Notion reminder and its lead time (at due time, earlier, or none) when reminders matter. Notion Date properties support a time via the official API, but reminder/alert configuration is not exposed by the documented public API; do not claim an API write enabled a reminder. When reminder setting is requested, explain it must be toggled in Notion UI for that Date property unless a supported official mechanism is verified. Use Asia/Jakarta for requested local times unless the owner specifies another timezone.

## Reminder & Reschedule Rules

See `references/reminder-reschedule.md`.

- Time-specific reminders use the native Hermes 5-minute poller (`da-task-reminders.sh` → `task_reminders.py`) delivering HTML alarm cards with inline buttons to Topic 7.
- Interactive buttons: `▶️ Mulai (In Progress)`, `⏳ Snooze 15m`, `📅 Geser Nanti`, `✅ Selesai`.
- Deadline Guard: When time to hard deadline $\le$ 2h, Snooze button is locked (`🚫 Snooze Dikunci (<2 Jam)`).
- Zero-token execution: Gateway routes callback queries (`da:*`) directly to `da-task-action.py` for immediate Notion REST API update without burning LLM tokens. Message updates in-place with follow-up actions (`✅ Tandai Selesai`, `⏸️ Jeda`).
- Unanswered alarm policy: Maximum 2 alarms sent; if unacknowledged, marked MISSED and evaluated at evening review (Topic 5).
- Reschedule: manual via Daily Assistant Topic or inline button; no automatic silent date shifting.

## Telegram Topic Routing

See `references/topic-routing.md`.

- Topic skill binding via Hermes `platforms.telegram.extra.group_topics` config; outbound delivery does not depend on inbound binding.
- `require_mention` bypass for Daily Assistant Topic via `free_response_topics`
- DM supports planning; Topic 5 supports two-way replies, Topic 6 is morning output only.
- Only Owner (ID 931592129) can modify Notion via bot

## Pending Check-In

See `references/pending-checkin.md`.

- Stored locally at `~/.hermes/state/daily-assistant/pending-checkin.json` (atomic, locked, file-locked)
- CLI (any cwd): `python3 /home/agentops/.hermes/skills/productivity/daily-assistant/scripts/pending_checkin.py {create,list,resolve-context,resolve,expire}`
- `resolve-context` before acting on check-in replies in any session; filter by owner user ID 931592129
- Balasan “detail” berarti query ulang task aktif yang relevan, tampilkan bertahap. Jangan mencetak seluruh pending.task_ids sebagai daftar terbuka karena konteks ID dapat mencakup Done historis.
- Ambiguous pending or status reply => ask clarification; no fabricated progress
- 48h expired retained with status `expired`, never auto-change task status
- Cross-session actual Telegram still **BELUM DIUJI**, subprocess persistence tested only
- NO stored task titles/text — only IDs and metadata
- Ledger ambiguous => manual verification, no automatic forced resend

## Files

- `~/.hermes/scripts/da-morning.sh` — morning briefing wrapper (`da_run.py morning`)
- `~/.hermes/scripts/da-evening.sh` — evening review wrapper (`da_run.py evening`)
- `~/.hermes/scripts/da-task-reminders.sh` — 5-minute task reminder poller wrapper (`task_reminders.py`)
- `~/.hermes/scripts/da-task-action.py` — zero-token Notion callback action handler for inline buttons
- `scripts/task_reminders.py` — reminder poller & interactive HTML alarm generator
- `scripts/pending_checkin.py` — pending state CLI (atomic, file-locked JSON)
- `scripts/da_run.py` — single authoritative entrypoint (morning/evening, ledger, Bot API delivery, pending hook)
- `scripts/render_briefing.py` — single engine: read-only Notion query + deterministic rendering
- `references/notion-schema.md` — property IDs, Stack mapping, API patterns
- `references/planning-review.md` — deterministic algorithms
- `references/reminder-reschedule.md` — rules
- `references/topic-routing.md` — Hermes config, thread IDs
- `references/pending-checkin.md` — storage format, resume logic, CLI reference

## Compatibility

`notion-telegram-tasks`, `notion-task-automation`, `notion-database-operations`, `daily-assistant-cron` marked as compatibility shims; all reference main `daily-assistant` for active workflow. `task-create.sh` canonical at `~/.hermes/scripts/task-create.sh` is backward compatible; `--dry-run` added. Old skill copy is retained as an exec shim, not deleted.

## Config

Config patch is staged ONLY; new-session auto-load/inbound pending owner restart permission. SOUL unchanged, generic Notion unchanged, parsing-optimize unchanged.