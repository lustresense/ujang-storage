#!/usr/bin/env bash
# LEGACY / DO NOT SCHEDULE (2026-10-26): superseded by da_run.py (entrypoints ~/.hermes/scripts/da-morning.sh, da-evening.sh).
# Kept only for rollback/compat. Refuses to run unless DA_ALLOW_LEGACY=1.
if [ "${DA_ALLOW_LEGACY:-0}" != "1" ]; then echo "LEGACY script disabled; use da-morning.sh/da-evening.sh" >&2; exit 3; fi
# evening-review.sh — generate evening review from Notion
# Usage: evening-review.sh [--dry-run] [--date YYYY-MM-DD]
#   --dry-run  : print to stdout instead of writing /tmp/evening-review.txt
#   --date     : override date (default: today WIB)

set -euo pipefail

DRY_RUN=false
OVERRIDE_DATE=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run) DRY_RUN=true; shift ;;
    --date) OVERRIDE_DATE="$2"; shift 2 ;;
    --date=*) OVERRIDE_DATE="${1#*=}"; shift ;;
    *) echo "Unknown option: $1" >&2; exit 1 ;;
  esac
done

# Lock file for atomic/idempotent execution
LOCK_FILE="/tmp/evening-review.lock"
exec 9>"$LOCK_FILE"
if ! flock -n 9; then
  echo "Another instance is running. Exiting." >&2
  exit 1
fi

# Load Notion token from environment or .env safely without printing
if [[ -z "${NOTION_API_KEY:-}" && -z "${NOTION_API_TOKEN:-}" ]]; then
  if [[ -f /home/agentops/.hermes/.env ]]; then
    NOTION_API_KEY=$(grep -E '^(NOTION_API_KEY|NOTION_API_TOKEN)=' /home/agentops/.hermes/.env 2>/dev/null | head -1 | cut -d= -f2- | tr -d '\r\n')
  fi
fi

NOTION_API_KEY="${NOTION_API_KEY:-${NOTION_API_TOKEN:-}}"
if [[ -z "$NOTION_API_KEY" ]]; then
  echo "Error: Notion credentials not found in NOTION_API_KEY, NOTION_API_TOKEN, or ~/.hermes/.env" >&2
  exit 1
fi

export NOTION_API_TOKEN="$NOTION_API_KEY"
export NOTION_KEYRING=0

# Date handling (WIB = UTC+7)
if [[ -n "$OVERRIDE_DATE" ]]; then
  TODAY="$OVERRIDE_DATE"
  TODAY_DAY_NAME=$(date -d "$TODAY" +%A 2>/dev/null | tr '[:lower:]' '[:upper:]' || date -j -f "%Y-%m-%d" "$TODAY" +%A 2>/dev/null | tr '[:lower:]' '[:upper:]')
else
  # WIB date
  TODAY=$(TZ=Asia/Jakarta date +%Y-%m-%d)
  TODAY_DAY_NAME=$(TZ=Asia/Jakarta date +%A | tr '[:lower:]' '[:upper:]')
fi

# Day to-do mapping (Indonesian)
case "$TODAY_DAY_NAME" in
  MONDAY) DAY_TODO="Senin" ;;
  TUESDAY) DAY_TODO="Selasa" ;;
  WEDNESDAY) DAY_TODO="Rabu" ;;
  THURSDAY) DAY_TODO="Kamis" ;;
  FRIDAY) DAY_TODO="Jumat" ;;
  SATURDAY) DAY_TODO="Sabtu" ;;
  SUNDAY) DAY_TODO="Minggu" ;;
  *) DAY_TODO="" ;;
esac

# Notion Data Source endpoint and API version (notion skill / Notion-Version: 2025-09-03)
DATA_SOURCE_ID="${NOTION_DATA_SOURCE_ID:-29d27120-1743-812f-84ea-000b32c43c64}"
API_VERSION="2025-09-03"

# Query Notion data source with pagination
query_data_source_all() {
  local filter_json="$1"
  local accumulated_results="[]"
  local has_more=true
  local start_cursor=""

  while [[ "$has_more" == "true" ]]; do
    local req_payload
    if [[ -n "$start_cursor" ]]; then
      req_payload=$(echo "$filter_json" | jq -c --arg cursor "$start_cursor" '. + {start_cursor: $cursor}')
    else
      req_payload="$filter_json"
    fi

    local resp
    resp=$(curl -s -X POST "https://api.notion.com/v1/data_sources/${DATA_SOURCE_ID}/query" \
      -H "Authorization: Bearer ${NOTION_API_KEY}" \
      -H "Notion-Version: ${API_VERSION}" \
      -H "Content-Type: application/json" \
      -d "$req_payload")

    if ! echo "$resp" | jq -e '.object == "list"' >/dev/null 2>&1; then
      local err_msg
      err_msg=$(echo "$resp" | jq -r '.message // "Unknown API error"' 2>/dev/null || echo "Non-JSON response")
      echo "Notion API error: $err_msg" >&2
      return 1
    fi

    local page_results
    page_results=$(echo "$resp" | jq -c '.results // []')
    accumulated_results=$(jq -c -n --argjson acc "$accumulated_results" --argjson page "$page_results" '$acc + $page')

    has_more=$(echo "$resp" | jq -r '.has_more // false')
    if [[ "$has_more" == "true" ]]; then
      start_cursor=$(echo "$resp" | jq -r '.next_cursor // empty')
      if [[ -z "$start_cursor" ]]; then
        break
      fi
    else
      break
    fi
  done

  echo "$accumulated_results"
}

# ============ SECTION 1: Completed today ============
# Filter: Status = Done AND last_edited_time date = today
COMPLETED_FILTER='{
  "filter": {
    "and": [
      {"property": "qpaC", "status": {"equals": "Done"}},
      {"property": "last_edited_time", "date": {"on_or_after": "'$TODAY'"}}
    ]
  },
  "page_size": 100,
  "sorts": [{"property": "last_edited_time", "direction": "descending"}]
}'

COMPLETED_JSON=$(query_data_source_all "$COMPLETED_FILTER")

# ============ SECTION 2: In Progress ============
# Filter: Status = In progress
IN_PROGRESS_FILTER='{
  "filter": {"property": "qpaC", "status": {"equals": "In progress"}},
  "page_size": 100,
  "sorts": [
    {"property": "f%7Dt%60", "direction": "ascending"},
    {"property": "E%7DXp", "direction": "ascending"}
  ]
}'

IN_PROGRESS_JSON=$(query_data_source_all "$IN_PROGRESS_FILTER")

# ============ SECTION 3: To-do for today ============
# Filter: Status = To-do AND (Day to-do = today OR Timeline.start = today OR Deadline = today)
TODO_FILTER='{
  "filter": {
    "and": [
      {"property": "qpaC", "status": {"equals": "To-do"}},
      {"or": [
        {"property": "ukk%7B", "select": {"equals": "'$DAY_TODO'"}},
        {"property": "E%7DXp", "date": {"on_or_before": "'$TODAY'"}},
        {"property": "w%5DGj", "date": {"on_or_before": "'$TODAY'"}}
      ]}
    ]
  },
  "page_size": 100,
  "sorts": [
    {"property": "f%7Dt%60", "direction": "ascending"},
    {"property": "w%5DGj", "direction": "ascending"},
    {"property": "E%7DXp", "direction": "ascending"}
  ]
}'

TODO_JSON=$(query_data_source_all "$TODO_FILTER")

# ============ Build Output ============
OUTPUT=""
OUTPUT+="*Evening Review - $(date -d "$TODAY" +"%A, %d %B %Y" 2>/dev/null || date -j -f "%Y-%m-%d" "$TODAY" +"%A, %d %B %Y" 2>/dev/null)*"
OUTPUT+=$'\n\n'

# Helper: format task line
format_task() {
  local task="$1"
  local NAME=$(echo "$task" | jq -r '.properties.Name.title[0].plain_text // "Untitled"')
  local PRIORITY=$(echo "$task" | jq -r '.properties.Priority.select.name // "2. Medium"')
  local PLACE=$(echo "$task" | jq -r '.properties.Place.multi_select[0].name // "Flexible"')
  local TIMELINE_START=$(echo "$task" | jq -r '.properties.Timeline.date.start // ""')
  local TIMELINE_END=$(echo "$task" | jq -r '.properties.Timeline.date.end // ""')
  local DEADLINE_START=$(echo "$task" | jq -r '.properties.Deadline.date.start // ""')
  local STACK_IDS=$(echo "$task" | jq -r '.properties.Stacks.relation[].id // empty')
  local FIRST_STACK_ID=$(echo "$STACK_IDS" | head -1)
  
  local STACK_NAME="Uncategorized"
  if [[ -n "$FIRST_STACK_ID" && "$FIRST_STACK_ID" != "null" ]]; then
    case "$FIRST_STACK_ID" in
      3cf27120-1743-8092-beb8-cddba2034417) STACK_NAME="Computer Vision" ;;
      3e427120-1743-802f-8ee0-dc0ac6f480f5) STACK_NAME="MPP Gen AI" ;;
      3cf27120-1743-8056-8fda-d7a7ac20affc) STACK_NAME="MPP Digital Marketing" ;;
      3ba27120-1743-801b-acb4-c92edef789bd) STACK_NAME="Research Team" ;;
      39527120-1743-8006-b113-f4f723d479f6) STACK_NAME="Personal" ;;
      32327120-1743-8040-86c3-eb9db4350304) STACK_NAME="Fovene" ;;
      32327120-1743-8063-a670-e75796bea5fb) STACK_NAME="Final Task" ;;
      32327120-1743-80b8-844d-ea8089b98b80) STACK_NAME="Diskominfo Internship" ;;
      *) STACK_NAME="Unknown" ;;
    esac
  fi
  
  local DISPLAY_TIMELINE=""
  if [[ -n "$TIMELINE_START" && "$TIMELINE_START" != "null" ]]; then
    DISPLAY_TIMELINE="$TIMELINE_START"
    if [[ -n "$TIMELINE_END" && "$TIMELINE_END" != "null" && "$TIMELINE_END" != "$TIMELINE_START" ]]; then
      DISPLAY_TIMELINE+=" to $TIMELINE_END"
    fi
  elif [[ -n "$DEADLINE_START" && "$DEADLINE_START" != "null" ]]; then
    DISPLAY_TIMELINE="Deadline: $DEADLINE_START"
  fi
  
  local PRIORITY_SHORT="Medium"
  case "$PRIORITY" in
    "1. High") PRIORITY_SHORT="High" ;;
    "2. Medium") PRIORITY_SHORT="Medium" ;;
    "3. Low") PRIORITY_SHORT="Low" ;;
  esac
  
  local TASK_LINE="- [$PRIORITY_SHORT] $NAME"
  if [[ -n "$DISPLAY_TIMELINE" ]]; then
    TASK_LINE+=" -- Timeline: $DISPLAY_TIMELINE"
  fi
  TASK_LINE+=" -- Place: $PLACE"
  
  echo "$STACK_NAME|$TASK_LINE"
}

# ---- Completed ----
OUTPUT+="*✅ Completed Today*"$'\n'
COMPLETED_COUNT=$(echo "$COMPLETED_JSON" | jq 'length')
if [[ "$COMPLETED_COUNT" -eq 0 ]]; then
  OUTPUT+="  (none)"$'\n'
else
  declare -A COMPLETED_BY_STACK
  while IFS= read -r task; do
    IFS='|' read -r STACK LINE <<< "$(format_task "$task")"
    COMPLETED_BY_STACK["$STACK"]+="$LINE"$'\n'
  done < <(echo "$COMPLETED_JSON" | jq -c '.[]')
  
  for STACK in "Computer Vision" "MPP Gen AI" "MPP Digital Marketing" "Research Team" "Final Task" "Personal" "Fovene" "Diskominfo Internship" "Uncategorized" "Unknown"; do
    if [[ -n "${COMPLETED_BY_STACK[$STACK]:-}" ]]; then
      OUTPUT+="  *$STACK*"$'\n'
      OUTPUT+="${COMPLETED_BY_STACK[$STACK]}"
    fi
  done
fi
OUTPUT+=$'\n'

# ---- In Progress ----
OUTPUT+="*🔄 In Progress*"$'\n'
IN_PROGRESS_COUNT=$(echo "$IN_PROGRESS_JSON" | jq 'length')
if [[ "$IN_PROGRESS_COUNT" -eq 0 ]]; then
  OUTPUT+="  (none)"$'\n'
else
  declare -A IN_PROGRESS_BY_STACK
  while IFS= read -r task; do
    IFS='|' read -r STACK LINE <<< "$(format_task "$task")"
    IN_PROGRESS_BY_STACK["$STACK"]+="$LINE"$'\n'
  done < <(echo "$IN_PROGRESS_JSON" | jq -c '.[]')
  
  for STACK in "Computer Vision" "MPP Gen AI" "MPP Digital Marketing" "Research Team" "Final Task" "Personal" "Fovene" "Diskominfo Internship" "Uncategorized" "Unknown"; do
    if [[ -n "${IN_PROGRESS_BY_STACK[$STACK]:-}" ]]; then
      OUTPUT+="  *$STACK*"$'\n'
      OUTPUT+="${IN_PROGRESS_BY_STACK[$STACK]}"
    fi
  done
fi
OUTPUT+=$'\n'

# ---- To-do for today ----
OUTPUT+="*📋 To-Do Today*"$'\n'
TODO_COUNT=$(echo "$TODO_JSON" | jq 'length')
if [[ "$TODO_COUNT" -eq 0 ]]; then
  OUTPUT+="  (none)"$'\n'
else
  declare -A TODO_BY_STACK
  while IFS= read -r task; do
    IFS='|' read -r STACK LINE <<< "$(format_task "$task")"
    TODO_BY_STACK["$STACK"]+="$LINE"$'\n'
  done < <(echo "$TODO_JSON" | jq -c '.[]')
  
  for STACK in "Computer Vision" "MPP Gen AI" "MPP Digital Marketing" "Research Team" "Final Task" "Personal" "Fovene" "Diskominfo Internship" "Uncategorized" "Unknown"; do
    if [[ -n "${TODO_BY_STACK[$STACK]:-}" ]]; then
      OUTPUT+="  *$STACK*"$'\n'
      OUTPUT+="${TODO_BY_STACK[$STACK]}"
    fi
  done
fi
OUTPUT+=$'\n'

# ---- Check-in prompt ----
OUTPUT+="---\n*Check-in:* What did you finish? What blocked you? What's tomorrow's focus?"

# Write or print
if [[ "$DRY_RUN" == "true" ]]; then
  echo -n "$OUTPUT"
else
  echo -n "$OUTPUT" > /tmp/evening-review.txt
  echo "Written to /tmp/evening-review.txt"
fi

# Release lock
flock -u 9