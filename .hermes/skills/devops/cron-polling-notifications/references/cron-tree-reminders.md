# Cron Tree Reminders — No LLM, Push-Optimized

## Problem
Hermes native cron deliveries previously wrapped output with header/footer:
```
Cronjob Response: <name>
(job_id: xxx)
-------------

<content>

To stop or manage...
```
This broke iPhone/Telegram push preview (first line = metadata, not task title).

## Solution
1. **Global wrapper disabled**: `cron.wrap_response: false` in `~/.hermes/config.yaml` (or `hermes config set cron.wrap_response false`). Applies to ALL cron jobs.
2. **No-LLM reminder jobs**: Use `no_agent: true` + script that prints tree directly. Zero token cost, deterministic output.
3. **Tree format** (mirrors Daily Briefing Opsi 1):
   ```
   **🟡 AGENDA HARI INI**
   └─ **Stack Name**
      └─ **Task Title**
         *Prioritas Tinggi*
         *Rencana DD MMM*
   ```
   - Bold + emoji for visual hierarchy
   - First line = section title (or task title for single reminders)
   - Metadata on separate lines, italic

## Example Job
```json
{
  "name": "reminder-apply-freelance-ig-no-llm",
  "schedule": "once at 2026-10-30 21:00",
  "no_agent": true,
  "script": "reminder_freelance_tree.sh",
  "deliver": "telegram:-1004421355449:5"
}
```

Script `/home/agentops/.hermes/scripts/reminder_freelance_tree.sh`:
```bash
#!/usr/bin/env bash
cat <<'TREE'
**🟡 AGENDA HARI INI**
└─ **Freelance**
   └─ **Apply freelance jobs**
      *Prioritas Tinggi*
      *Rencana 30 Okt*
TREE
```

## Verification Checklist
- [ ] `cron.wrap_response: false` active (check `hermes config get cron.wrap_response`)
- [ ] Job has `no_agent: true`
- [ ] Script outputs tree format with first line = task title/section
- [ ] Delivery target = correct Topic (5 = Daily Assistant)
- [ ] iPhone push preview shows tree, not header

## Related
- `cron-polling-notifications` → `references/hermes-cron-wrapper.md` (global wrapper config)
- `daily-assistant` → `scripts/render_briefing.py` (tree rendering engine for briefings)