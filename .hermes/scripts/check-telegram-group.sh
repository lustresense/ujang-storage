#!/usr/bin/env bash
set -euo pipefail

# Load token from .env
BOT_TOKEN=$(grep '^TELEGRAM_BOT_TOKEN=' /home/agentops/.hermes/.env | cut -d= -f2- | tr -d '\n\r ')
CHAT_ID="${DA_CHAT_ID:--1004421355449}"  # supergroup (old basic-group id -5327996327 migrated)

if [[ -z "$BOT_TOKEN" ]]; then
    echo "ERROR: TELEGRAM_BOT_TOKEN not found in .env"
    exit 1
fi

echo "=== Chat Info ==="
curl -s "https://api.telegram.org/bot${BOT_TOKEN}/getChat" \
    -d chat_id="${CHAT_ID}" | jq .

echo ""
echo "=== Chat Administrators ==="
curl -s "https://api.telegram.org/bot${BOT_TOKEN}/getChatAdministrators" \
    -d chat_id="${CHAT_ID}" | jq .

echo ""
echo "=== Chat Member (bot) ==="
curl -s "https://api.telegram.org/bot${BOT_TOKEN}/getChatMember" \
    -d chat_id="${CHAT_ID}" \
    -d user_id=$(curl -s "https://api.telegram.org/bot${BOT_TOKEN}/getMe" | jq -r .result.id) | jq .