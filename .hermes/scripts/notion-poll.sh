#!/usr/bin/env bash
# LEGACY / DO NOT SCHEDULE (2026-10-26): superseded by da_run.py (entrypoints ~/.hermes/scripts/da-morning.sh, da-evening.sh).
# Kept only for rollback/compat. Refuses to run unless DA_ALLOW_LEGACY=1.
if [ "${DA_ALLOW_LEGACY:-0}" != "1" ]; then echo "LEGACY script disabled; use da-morning.sh/da-evening.sh" >&2; exit 3; fi
# notion-poll.sh — poll Notion database for changes, notify via Telegram
# Runs every 2 min via cron

set -euo pipefail

NOTION_API_KEY=$(grep NOTION_API_KEY /home/agentops/.hermes/.env | cut -d= -f2)
export NOTION_API_TOKEN=$NOTION_API_KEY
export NOTION_KEYRING=0

STATE_FILE="/home/agentops/.hermes/cache/notion-last-poll.json"
DB_DATA_SOURCE="29d27120-1743-812f-84ea-000b32c43c64"
TELEGRAM_CHAT_ID="931592129"  # DM with Farchan Deano

# Load previous state
if [[ -f "$STATE_FILE" ]]; then
  PREV_STATE=$(cat "$STATE_FILE")
  FIRST_RUN=false
else
  PREV_STATE="{}"
  FIRST_RUN=true
fi

# Query current state
CURRENT_JSON=$(ntn api v1/data_sources/$DB_DATA_SOURCE/query -X POST)
CURRENT_STATE=$(echo "$CURRENT_JSON" | jq '[.results[] | {key: .id, value: {id, name: .properties.Name.title[0].text.content, status: .properties.Status.status.name, edited: .last_edited_time, url}}] | from_entries')

# Compare and notify
CHANGES=$(jq -n --argjson prev "$PREV_STATE" --argjson curr "$CURRENT_STATE" '
  reduce ($curr | keys_unsorted[]) as $k ({};
    (($prev[$k] // null) as $p | ($curr[$k]) as $c |
      if $p == null then . + {($k): {type: "new", task: $c}}
      elif $p.edited != $c.edited then . + {($k): {type: "updated", task: $c, old_status: $p.status}}
      else .
      end
    )
  )
')

# Send notifications
if [[ "$FIRST_RUN" == "false" ]]; then
    echo "$CHANGES" | jq -r 'to_entries[] | @base64' | while read -r encoded; do
      change=$(echo "$encoded" | base64 -d)
      TYPE=$(echo "$change" | jq -r '.value.type')
      TASK=$(echo "$change" | jq -r '.value.task')
      NAME=$(echo "$TASK" | jq -r '.name')
      STATUS=$(echo "$TASK" | jq -r '.status')
      URL=$(echo "$TASK" | jq -r '.url')
  
      if [[ "$TYPE" == "new" ]]; then
        MSG="🆕 *New Task*\n📝 $NAME\n📊 Status: $STATUS\n🔗 $URL"
      else
        OLD_STATUS=$(echo "$change" | jq -r '.value.old_status')
        MSG="🔄 *Task Updated*\n📝 $NAME\n📊 $OLD_STATUS → $STATUS\n🔗 $URL"
      fi
  
      BOT_TOKEN=$(grep TELEGRAM_BOT_TOKEN /home/agentops/.hermes/.env 2>/dev/null | cut -d= -f2- | tr -d '\n\r ')
      if [[ -n "$BOT_TOKEN" ]]; then
        curl -s -X POST "https://api.telegram.org/bot$BOT_TOKEN/sendMessage" \
          -d chat_id="$TELEGRAM_CHAT_ID" \
          -d text="$MSG" \
          -d parse_mode="Markdown" >/dev/null
        echo "Sent: $TYPE - $NAME"
      else
        echo "TELEGRAM_BOT_TOKEN not set in .env, skipping send"
      fi
    done
  else
    echo "First run - skipping notifications, saving baseline state"
  fi

# Save current state
echo "$CURRENT_STATE" > "$STATE_FILE"
echo "Poll done. State saved."