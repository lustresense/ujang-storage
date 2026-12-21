#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HERMES_DIR="${HERMES_HOME:-$HOME/.hermes}"
TS="$(date +%Y%m%d-%H%M%S)"
BACKUP_DIR="$HERMES_DIR/backups/pre-dadang-split-$TS"

echo "[Ujang Cleanup] Source repo: $REPO_DIR"
echo "[Ujang Cleanup] Target Hermes: $HERMES_DIR"
echo "[Ujang Cleanup] Backup dir: $BACKUP_DIR"

mkdir -p "$BACKUP_DIR"

# 1. Backup critical files before touching anything
for f in SOUL.md memories/USER.md memories/MEMORY.md cron/jobs.json .skills_prompt_snapshot.json; do
  if [ -f "$HERMES_DIR/$f" ]; then
    mkdir -p "$BACKUP_DIR/$(dirname "$f")"
    cp -a "$HERMES_DIR/$f" "$BACKUP_DIR/$f"
  fi
done

if [ -f "$HERMES_DIR/state.db" ]; then
  echo "[Ujang Cleanup] Backing up state.db (this may take a few seconds if ~1.4GB)..."
  cp -a "$HERMES_DIR/state.db" "$BACKUP_DIR/state.db"
fi

# 2. Apply updated Ujang SOUL.md, USER.md, MEMORY.md
cp "$REPO_DIR/.hermes/SOUL.md" "$HERMES_DIR/SOUL.md"
cp "$REPO_DIR/.hermes/memories/USER.md" "$HERMES_DIR/memories/USER.md"
cp "$REPO_DIR/.hermes/memories/MEMORY.md" "$HERMES_DIR/memories/MEMORY.md"
echo "[Ujang Cleanup] Updated SOUL.md, memories/USER.md, and memories/MEMORY.md"

# 3. Remove 16 skills moved to Dadang (8 Reminder/Notion + 8 Laporan/Academic/Context)
MOVED_SKILLS=(
  "productivity/daily-assistant"
  "productivity/daily-assistant-cron"
  "productivity/notion"
  "productivity/notion-database-operations"
  "productivity/notion-task-automation"
  "productivity/notion-telegram-tasks"
  "operations/reminder-scheduling-ux"
  "devops/cron-polling-notifications"
  "productivity/laporan-progres"
  "productivity/google-workspace"
  "productivity/academic-report-writing"
  "productivity/academic-demo-readiness"
  "productivity/course-learning-copilot"
  "productivity/project-context-management"
  "productivity/project-documentation"
  "creative/humanizer"
)

removed_skills=0
for skill in "${MOVED_SKILLS[@]}"; do
  target="$HERMES_DIR/skills/$skill"
  if [ -e "$target" ]; then
    rm -rf "$target"
    removed_skills=$((removed_skills + 1))
  fi
done
echo "[Ujang Cleanup] Removed $removed_skills moved skill(s)"

# 4. Remove 8 Notion / Daily Assistant scripts moved to Dadang
MOVED_SCRIPTS=(
  "da-morning.sh"
  "da-evening.sh"
  "da-evening-escalation.py"
  "da-task-action.py"
  "da-task-reminders.sh"
  "notion-poll.sh"
  "task-create.sh"
  "reminder_freelance_tree.sh"
)

removed_scripts=0
for sc in "${MOVED_SCRIPTS[@]}"; do
  target="$HERMES_DIR/scripts/$sc"
  if [ -f "$target" ]; then
    rm -f "$target"
    removed_scripts=$((removed_scripts + 1))
  fi
done
echo "[Ujang Cleanup] Removed $removed_scripts moved script(s)"

# 5. Strip reminder/Notion/briefing/laporan jobs from cron/jobs.json
if [ -f "$HERMES_DIR/cron/jobs.json" ]; then
  python3 - "$HERMES_DIR/cron/jobs.json" << 'PYEOF'
import json, sys

path = sys.argv[1]
with open(path, "r", encoding="utf-8") as f:
    data = json.load(f)

remove_keywords = ("da-", "daily-assistant", "morning", "evening", "notion", "reminder", "laporan", "briefing", "freelance_tree")

def is_moved(job):
    blob = json.dumps(job, ensure_ascii=False).lower()
    return any(k in blob for k in remove_keywords)

if isinstance(data, list):
    kept = [j for j in data if not is_moved(j)]
    removed = len(data) - len(kept)
    out = kept
elif isinstance(data, dict) and isinstance(data.get("jobs"), list):
    kept = [j for j in data["jobs"] if not is_moved(j)]
    removed = len(data["jobs"]) - len(kept)
    out = dict(data)
    out["jobs"] = kept
else:
    removed = 0
    out = data

with open(path, "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2, ensure_ascii=False)
print(f"[Ujang Cleanup] Stripped {removed} moved cron job(s) from {path}")
PYEOF
fi

# 6. Clear stale skill prompt snapshot so Hermes regenerates clean cache on restart
rm -f "$HERMES_DIR/.skills_prompt_snapshot.json"
echo "[Ujang Cleanup] Cleared .skills_prompt_snapshot.json"
echo ""
echo "[Ujang Cleanup] Done! Next: run python3 purge_ujang_reminders_db.py --dry-run (then --execute) and restart hermes-gateway."
