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