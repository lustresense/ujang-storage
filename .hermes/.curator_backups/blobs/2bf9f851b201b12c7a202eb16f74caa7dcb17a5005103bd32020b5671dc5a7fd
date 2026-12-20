# Cron Script Templates

## morning-brief.sh

```bash
#!/usr/bin/env bash
# morning-brief.sh -- No-agent cron delivery
# Reads /tmp/morning-brief.txt -> POST to Telegram group
# Schedule: 0 7 * * * (WIB)

set -euo pipefail

BOT_TOKEN=$(grep TELEGRAM_BOT_TOKEN ~/.hermes/.env | cut -d= -f2-)
CHAT_ID="${TELEGRAM_DAILY_CHAT_ID:--5327996327}"

TEXT=$(cat /tmp/morning-brief.txt 2>/dev/null || echo "Belum ada briefing hari ini")

curl -s -X POST "https://api.telegram.org/bot$BOT_TOKEN/sendMessage" \
  -d chat_id="$CHAT_ID" \
  -d text="$TEXT" \
  -d parse_mode="Markdown" \
  -d disable_web_page_preview="true" >/dev/null
```

## evening-review.sh

```bash
#!/usr/bin/env bash
# evening-review.sh -- No-agent cron delivery
# Reads /tmp/evening-review.txt -> POST to Telegram group
# Schedule: 0 20 * * * (WIB)

set -euo pipefail

BOT_TOKEN=$(grep TELEGRAM_BOT_TOKEN ~/.hermes/.env | cut -d= -f2-)
CHAT_ID="${TELEGRAM_DAILY_CHAT_ID:--5327996327}"

TEXT=$(cat /tmp/evening-review.txt 2>/dev/null || echo "Belum ada review hari ini")

curl -s -X POST "https://api.telegram.org/bot$BOT_TOKEN/sendMessage" \
  -d chat_id="$CHAT_ID" \
  -d text="$TEXT" \
  -d parse_mode="Markdown" \
  -d disable_web_page_preview="true" >/dev/null
```

## Installation

```bash
# Save scripts to ~/.hermes/scripts/
chmod +x ~/.hermes/scripts/morning-brief.sh
chmod +x ~/.hermes/scripts/evening-review.sh

# Create cron jobs via Hermes cronjob tool
# morning-brief: 0 7 * * *
# evening-review: 0 20 * * *
# Both with no_agent: true, deliver: local
```

## Generate Briefing (DM Ujang - LLM)

### Morning Briefing Prompt
```
Generate morning briefing:
1. Query Notion data_source_id 29d27120-1743-812f-84ea-000b32c43c64
2. Filter: Timeline=today, Status!=Done
3. Group by Stack (relation QklW), sort by Priority (f%7Dt%60)
4. Output to /tmp/morning-brief.txt with format:
   *Morning Briefing - $(date +%A, %d %B %Y)*
   
   *Computer Vision*
   - [High] laprak comvis -- Timeline: 2026-10-30 -- Place: Flexible
   
   *PA*
   - [Medium] fixkan PA -- Timeline: today -- Place: Rumah
```

### Evening Review Prompt
```
Generate evening review:
1. Query Notion data_source_id 29d27120-1743-812f-84ea-000b32c43c64
2. Filter: Timeline=tomorrow
3. Group by Stack, sort by Priority
4. Output to /tmp/evening-review.txt with format:
   *Evening Review - $(date +%A, %d %B %Y)*
   
   *Besok (Thursday)*
   *Computer Vision*
   - [High] laprak comvis -- Timeline: 2026-10-30 -- Place: Flexible
   
   *PA*
   - [Medium] lanjut PA -- Timeline: tomorrow -- Place: Rumah
   
   ---
   *Tulis 3 prioritas utama besok di Notion (Daily Log / page baru)*
```

## Fallback Behavior

If `/tmp/morning-brief.txt` or `/tmp/evening-review.txt` doesn't exist:
- Script sends "Belum ada briefing hari ini" / "Belum ada review hari ini"
- No error, no crash
- Owner generates briefing on demand via DM Ujang