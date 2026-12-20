#!/usr/bin/env bash
# task-create.sh — create Notion task from short syntax
# Usage:
#   task-create "nama task (stack)" [priority] [status] [day] [place] [deadline]
#   task-create "nama task (stack)" --deadline YYYY-MM-DD
#   task-create "nama task (stack)" --timeline YYYY-MM-DD
# Backward compatibility: positional deadline maps to Timeline property.
# Named flag --deadline maps to Deadline property.
# Named flag --timeline maps to Timeline property.

set -euo pipefail

NOTION_API_KEY=$(grep NOTION_API_KEY /home/agentops/.hermes/.env | cut -d= -f2)
export NOTION_API_TOKEN=$NOTION_API_KEY
export NOTION_KEYRING=0

# Stack name -> Stack page ID mapping
declare -A STACK_MAP=(
  ["computer vision"]="3cf27120-1743-8092-beb8-cddba2034417"
  ["ws computer vision"]="3cf27120-1743-8092-beb8-cddba2034417"
  ["mpp gen ai"]="3e427120-1743-802f-8ee0-dc0ac6f480f5"
  ["mpp digital marketing"]="3cf27120-1743-8056-8fda-d7a7ac20affc"
  ["research team"]="3ba27120-1743-801b-acb4-c92edef789bd"
  ["personal"]="39527120-1743-8006-b113-f4f723d479f6"
  ["fovene"]="32327120-1743-8040-86c3-eb9db4350304"
  ["final task"]="32327120-1743-8063-a670-e75796bea5fb"
  ["diskominfo internship"]="32327120-1743-80b8-844d-ea8089b98b80"
)

# Extract flags first
DEADLINE_FLAG=""
TIMELINE_FLAG=""
DRY_RUN=0
POSITIONAL=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    --deadline)
      DEADLINE_FLAG="$2"
      shift 2
      ;;
    --deadline=*)
      DEADLINE_FLAG="${1#*=}"
      shift 1
      ;;
    --timeline)
      TIMELINE_FLAG="$2"
      shift 2
      ;;
    --timeline=*)
      TIMELINE_FLAG="${1#*=}"
      shift 1
      ;;
    --dry-run)
      DRY_RUN=1
      shift 1
      ;;
    --list-stacks)
      echo "Available stacks:"
      for k in "${!STACK_MAP[@]}"; do echo "  - $k"; done | sort
      exit 0
      ;;
    *)
      POSITIONAL+=("$1")
      shift 1
      ;;
  esac
done

if [[ ${#POSITIONAL[@]} -eq 0 ]]; then
  echo "Usage: task-create \"nama task (stack)\" [priority] [status] [day] [place] [deadline]"
  echo "Flags: --deadline YYYY-MM-DD, --timeline YYYY-MM-DD, --dry-run, --list-stacks"
  exit 1
fi

INPUT="${POSITIONAL[0]}"
PRIORITY="${POSITIONAL[1]:-2. Medium}"
STATUS="${POSITIONAL[2]:-To-do}"
DAY="${POSITIONAL[3]:-}"
PLACE="${POSITIONAL[4]:-Flexible}"
DEADLINE_POSITIONAL="${POSITIONAL[5]:-}"

TASK_NAME="$INPUT"
STACK_KEY=""

# Extract stack from parentheses using bash string manipulation
if [[ "$INPUT" == *"("*")"* ]]; then
  TASK_NAME="${INPUT% (*}"
  STACK_TEMP="${INPUT##*(}"
  STACK_KEY="${STACK_TEMP%)}"
  STACK_KEY="${STACK_KEY,,}"  # lowercase
  TASK_NAME=$(echo "$TASK_NAME" | xargs)  # trim
fi

# Map priority input to Notion select name
case "${PRIORITY,,}" in
  high|1) PRIORITY_NAME="1. High" ;;
  medium|2) PRIORITY_NAME="2. Medium" ;;
  low|3) PRIORITY_NAME="3. Low" ;;
  *) PRIORITY_NAME="$PRIORITY" ;;
esac

# Map status input
case "${STATUS,,}" in
  todo|to-do|open) STATUS_NAME="To-do" ;;
  progress|in-progress|doing) STATUS_NAME="In progress" ;;
  done|complete|closed) STATUS_NAME="Done" ;;
  *) STATUS_NAME="$STATUS" ;;
esac

# Map day input
case "${DAY,,}" in
  senin|mon) DAY_NAME="Senin" ;;
  selasa|tue) DAY_NAME="Selasa" ;;
  rabu|wed) DAY_NAME="Rabu" ;;
  kamis|thu) DAY_NAME="Kamis" ;;
  jumat|fri) DAY_NAME="Jumat" ;;
  sabtu|sat) DAY_NAME="Sabtu" ;;
  minggu|sun) DAY_NAME="Minggu" ;;
  "") DAY_NAME="" ;;
  *) DAY_NAME="$DAY" ;;
esac

# Validate ISO dates (YYYY-MM-DD) before any write
for _d in "$DEADLINE_FLAG" "$TIMELINE_FLAG" "$DEADLINE_POSITIONAL"; do
  if [[ -n "$_d" ]] && ! date -d "$_d" +%Y-%m-%d >/dev/null 2>&1 || [[ -n "$_d" && ! "$_d" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]]; then
    echo "Error: invalid date '$_d' (expected YYYY-MM-DD)" >&2
    exit 1
  fi
done

# Build ntn command
CMD=(ntn api v1/pages
  parent[database_id]=29d27120-1743-814c-a5f7-ded3f4b62612
  properties[Name][title][0][text][content]="$TASK_NAME"
  properties[qpaC][status][name]="$STATUS_NAME"
  properties[f%7Dt%60][select][name]="$PRIORITY_NAME"
)

# Optional Day to-do
if [[ -n "$DAY_NAME" ]]; then
  CMD+=(properties[ukk%7B][select][name]="$DAY_NAME")
fi

# Place (multi_select)
CMD+=(properties[%3F%3BBq][multi_select][0][name]="$PLACE")

# Stack relation (REQUIRED)
if [[ -z "$STACK_KEY" ]]; then
  echo "Error: Stack required. Format: \"task name (stack name)\""
  echo "Available stacks:"
  for k in "${!STACK_MAP[@]}"; do echo "  - $k"; done | sort
  exit 1
fi

if [[ -n "${STACK_MAP[$STACK_KEY]:-}" ]]; then
  STACK_ID="${STACK_MAP[$STACK_KEY]}"
  CMD+=(properties[QklW][relation][0][id]="$STACK_ID")
  echo "Stack matched: $STACK_KEY -> $STACK_ID"
else
  echo "Error: Stack '$STACK_KEY' not found in map."
  echo "Available stacks:"
  for k in "${!STACK_MAP[@]}"; do echo "  - $k"; done | sort
  exit 1
fi

# Deadline property (encoded ID: w%5DGj)
if [[ -n "$DEADLINE_FLAG" ]]; then
  CMD+=(properties[w%5DGj][date][start]="$DEADLINE_FLAG")
  CMD+=(properties[w%5DGj][date][end]="$DEADLINE_FLAG")
  echo "Deadline set: $DEADLINE_FLAG"
fi

# Timeline property (encoded ID: E%7DXp)
if [[ -n "$TIMELINE_FLAG" ]]; then
  CMD+=(properties[E%7DXp][date][start]="$TIMELINE_FLAG")
  CMD+=(properties[E%7DXp][date][end]="$TIMELINE_FLAG")
  echo "Timeline set: $TIMELINE_FLAG"
elif [[ -n "$DEADLINE_POSITIONAL" ]]; then
  # Backward-compatible: positional deadline -> Timeline property
  CMD+=(properties[E%7DXp][date][start]="$DEADLINE_POSITIONAL")
  CMD+=(properties[E%7DXp][date][end]="$DEADLINE_POSITIONAL")
  echo "Timeline set (positional): $DEADLINE_POSITIONAL"
fi

# Execute
if [[ "$DRY_RUN" == "1" ]]; then
  echo "DRY-RUN (no write). Command:"
  printf '  %q\n' "${CMD[@]}"
  exit 0
fi
"${CMD[@]}"