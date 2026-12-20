---
name: reminder-scheduling-ux
description: Use when scheduling timed Telegram reminders for the owner.
---

# Reminder Scheduling UX (Owner, remote/Telegram)

Trigger: scheduling a timed reminder (meeting, deadline, prep) for Owner on Telegram, or wiring data (e.g. speedtest) into the 08:30 Daily Briefing.

## Rule 0 — check the runtime date first
Always run `date` before building reminder tooling. If the event date is in the past relative to the actual clock, do NOT build or schedule anything — report the mismatch and stop.

## Reminder UX pattern
Owner expects (when it fits the ask):
- **Inline OK button** + repeat: initial reminder at H−1h, then repeat every 5 min through a short window (e.g. 15:20/15:25/15:30) UNTIL acknowledged ("ok").
- **Newest-button-only validity:** after a newer reminder is sent, older reminder buttons must be inert (message_id latest-only guard, or edit old messages to drop the keyboard).
- **No-LLM:** reminders and callbacks must run without the LLM. Prefer no-agent cron scripts; reuse the existing zero-token `da:` gateway callback path where possible.
- **Verify ack-stop before enabling repeats.** If the mechanism to stop on ack isn't verified, do not claim it works and do not activate looping reminders.

## Speedtest-in-morning-briefing (requested flow)
- Pre-step at ~08:28 runs speedtest on VM111 and PC Windows; results land in the 08:30 agenda (numbers only, no screenshots).
- VM111 speedtest: `/home/agentops/.local/bin/speedtest` (Ookla). Parse JSON: `download.bandwidth*8/1e6` Mbps, `upload.bandwidth*8/1e6` Mbps, `ping.latency` ms.
- PC Windows (USER06, Win11): CLI speedtest NOT installed → `winget install Ookla.Speedtest.CLI` once; remote exec via `pa-windows` SSH (port 22, user "user 06"). Win11 SSH evaluates through PowerShell: `&`, `|`, `>` need quoting care (wrap whole command in `powershell -NoProfile -Command "..."`).
- Delivery: `da-morning.sh` → `da_run.py morning` → chat `-1004421355449`, thread 6, 08:30 (`30 8 * * *`). Speedtest must finish before 08:30.

## Session hygiene — parallel subagents
- Broad parallel fan-out on a small VM can cascade into runaway children while trying to stop stale ones. Use `delegate_task(action='list')` to monitor; `stop`/`steer` promptly. Prefer one narrow worker over wide fan-out for inspection tasks.
- When a user request references a date that has already passed, halt tooling work for it immediately and report; do not keep dispatching cleanup workers.
