# Hermes Native Cron Wrapper Configuration

## Problem

Hermes native cron (scheduler in `cron/scheduler.py`) wraps every delivered cron output with a header and footer by default:

```
Cronjob Response: <task_name>
(job_id: <job_id>)
-------------

<actual content>

To stop or manage this job, send me a new message (e.g. "stop reminder <task_name>").
```

This breaks iPhone/Telegram notification previews because the first line is metadata, not the task title.

## Solution

Disable wrapping globally via config:

```bash
hermes config set cron.wrap_response false
```

Or edit `~/.hermes/config.yaml`:

```yaml
cron:
  wrap_response: false
```

## Effect

- All cron deliveries become raw agent output
- First line = actual message content (task title, reminder text)
- No header/footer metadata
- Applies to **all** cron jobs (not per-job configurable)

## Source

- `cron/scheduler.py:2895–2917` — wrapper logic
- `cron.wrap_response` config option (default `true`)
- Discovered during freelance reminder job (`aa653b35b42a`) testing

## Related

- `cron-polling-notifications` skill for custom polling scripts
- Hermes cron docs: https://hermes-agent.nousresearch.com/docs/user-guide/features/cron#response-wrapping