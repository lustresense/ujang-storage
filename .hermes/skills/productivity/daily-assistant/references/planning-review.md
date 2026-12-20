# Daily planning and review

## Data and delivery invariants
- Notion remains the task source of truth. Query fresh through render_briefing.py, paginate fully, abort on API/schema errors; never substitute cached success.
- Asia/Jakarta (WIB). Morning target Topic 6 (Daily Briefing) at 07:00 WIB; evening check-in and interactive prompt target Topic 5 (Daily Assistant) at 19:30 WIB. Topic 6 never receives evening messages.
- One engine: render_briefing.py through da_run.py through ~/.hermes/scripts/da-{morning,evening}.sh. Bot API delivery with explicit text entities, not parallel native stdout delivery.

## Compact phone view
- Indonesian heading/date. Jabarkan seluruh task tanpa potongan "balas detail" / "ketik detail". Tree groups: elapsed Deadline, Deadline today, Deadline within3 days, active plan, stale plan, later/undated. Urutan Stack: Final Task → Matkul (MPP, WS, Digmar, dll) → Fovene → Personal → Lainnya. Di dalam stack: urut jam/waktu kronologis (earliest hour first, misal 09:00 sebelum 13:30); task tanpa jam urut prioritas High→Medium→Low, Deadline, nama.
- Around1400 characters maximum; this is a design budget, NOT a guarantee of one iPhone viewport.
- Telegram output must contain actual bold title/urgency/task labels and visually subordinate metadata, not literal Markdown or unformatted text. Use Telegram entities with UTF-16 offsets per delivered chunk. Separate priority/status, deadline and plan into readable lines; never concatenate every property into one long line. Acceptance includes returned Telegram entities, not just renderer/unit-test success.
- Extra task count shown when truncated. Complete task IDs still returned to pending/context; visible top5 is not an operational filter.
- Historical Done task names omitted. Status Done/last_edited_time does not prove completion today.
- Separate real Deadline from planned Timeline. Only an elapsed Deadline means a hard deadline is late; an old Timeline is a stale-plan review signal, never automatic rescheduling.
- Tree dipilih Owner: kelompok urgensi, lalu hierarki Stack (Final Task > Matkul > Fovene > Personal) dan task; di dalam stack urut jam kronologis (09:00 sebelum 13:30), prioritas/status singkat, Deadline relatif, Timeline terpisah. Urgensi Deadline mendahului prioritas. Jam WIB dan `Di lokasi` tampil hanya bila ada pada data; Flexible tidak berarti wajib laptop.
- **Urgency labels**: 🔴 LEWAT TENGGAT (Deadline < today), 🟡 AGENDA HARI INI (Timeline.start == today or Timeline.end == today), 🟡 MENDEKATI · H-1 s/d H-3 (Deadline within 3 days), ⚪ SEDANG JALAN / RENCANA AKTIF (active plans), ⚪ RENCANA LAMA · PERLU DITINJAU (stale Timeline), ⚪ NANTI / TANPA TANGGAL (no dates).
- Tanpa raw ISO timestamps, decorative emoji, invented links, tables atau HTML dependency. Cabang Tree adalah teks, bukan tombol. Jangan menjanjikan balasan nomor tanpa pemetaan task persisten.
- Detailed views remain in existing Notion or are requested conversationally. Do not truncate or pretend all historical tasks are today's obligations.

## Query semantics preserved
Morning: Status != Done AND (Day to-do matches weekday OR Timeline.start <= today OR Deadline <= today), plus existing overdue query. Rendering deduplicates overlapping lists.
Evening: existing Done+agenda query retained for operational context; In progress query plus To-do+agenda query supply active summary. Done list is NOT printed.
No automatic task patch, completion or schedule shift from a prompt left unanswered.

## Reply handling
Ask actual progress, blockers or intended next action. Natural replies are supported. Resolve pending from stored IDs, re-query current Notion, obey Owner-only authorization. If ambiguous ask one focused clarification, never infer which task completed.

## Compatibility and failures
- Timeline is the plan; old positional sixth date still maps to Timeline. --deadline is separate hard due date.
- Canonical ~/.hermes/scripts/task-create.sh; old skill copy retained as exec shim, not removed. Stack required.
- Dry-run does not send or mutate Notion. Failed API runs exit nonzero without stale output.
- Persistent ledger lock and write-ahead ambiguous status prevent automatic resend after uncertain delivery. Manual reconciliation required for ambiguous status; do not force resend silently.
- Pending atomic transaction locking persists context; a compact display must not drop IDs.
