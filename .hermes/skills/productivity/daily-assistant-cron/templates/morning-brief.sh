#!/usr/bin/env bash
# LEGACY / DO NOT SCHEDULE (2026-10-26): superseded by da_run.py (entrypoints ~/.hermes/scripts/da-morning.sh, da-evening.sh).
# Kept only for rollback/compat. Refuses to run unless DA_ALLOW_LEGACY=1.
if [ "${DA_ALLOW_LEGACY:-0}" != "1" ]; then echo "LEGACY script disabled; use da-morning.sh/da-evening.sh" >&2; exit 3; fi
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