#!/usr/bin/env bash
set -euo pipefail

# Prune moved Deden skills/scripts and runtime lock/cache junk from the ujang-clean Git branch in 1 clean commit.
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$REPO_DIR"

echo "[Prune Ujang Repo] Cleaning moved skills, scripts, and runtime junk from git index..."

MOVED_PATHS=(
  ".hermes/skills/productivity/daily-assistant"
  ".hermes/skills/productivity/daily-assistant-cron"
  ".hermes/skills/productivity/notion"
  ".hermes/skills/productivity/notion-database-operations"
  ".hermes/skills/productivity/notion-task-automation"
  ".hermes/skills/productivity/notion-telegram-tasks"
  ".hermes/skills/operations/reminder-scheduling-ux"
  ".hermes/skills/devops/cron-polling-notifications"
  ".hermes/skills/productivity/laporan-progres"
  ".hermes/skills/productivity/google-workspace"
  ".hermes/skills/productivity/academic-report-writing"
  ".hermes/skills/productivity/academic-demo-readiness"
  ".hermes/skills/productivity/course-learning-copilot"
  ".hermes/skills/productivity/project-context-management"
  ".hermes/skills/productivity/project-documentation"
  ".hermes/skills/creative/humanizer"
  ".hermes/scripts/da-morning.sh"
  ".hermes/scripts/da-evening.sh"
  ".hermes/scripts/da-evening-escalation.py"
  ".hermes/scripts/da-task-action.py"
  ".hermes/scripts/da-task-reminders.sh"
  ".hermes/scripts/notion-poll.sh"
  ".hermes/scripts/task-create.sh"
  ".hermes/scripts/reminder_freelance_tree.sh"
  ".hermes/models_dev_cache.json"
  ".hermes/models_dev_cache.etag"
  ".hermes/provider_models_cache.json"
  ".hermes/ollama_cloud_models_cache.json"
  ".hermes/.skills_prompt_snapshot.json"
  ".hermes/.update_check"
  ".hermes/.scratch_tip_shown"
  ".hermes/.restart_last_processed.json"
  ".hermes/gateway.lock"
  ".hermes/gateway.pid"
  ".hermes/gateway-starts.log"
  ".hermes/gateway_state.json"
  ".hermes/auth.lock"
  ".hermes/.mcp-discovery.lock"
  ".hermes/processes.json"
  ".hermes/state.db"
  ".hermes/sessions.db"
  ".hermes/sessions.sqlite"
  ".hermes/logs"
  ".hermes/sessions"
  ".hermes/session-exports"
  ".hermes/terminal-sessions"
  ".hermes/pending_messages"
  ".hermes/backups"
  ".hermes/.curator_backups"
  ".hermes/dalang-backups"
  ".hermes/watchdog-backups"
  ".hermes/memories/MEMORY.md.lock"
  ".hermes/memories/USER.md.lock"
  ".hermes/kanban.db.dispatch.lock"
  ".hermes/kanban.db.init.lock"
  ".hermes/shell-hooks-allowlist.json.lock"
)

for p in "${MOVED_PATHS[@]}"; do
  if git ls-files --error-unmatch "$p" >/dev/null 2>&1 || [ -e "$p" ]; then
    git rm -rf --ignore-unmatch "$p" >/dev/null 2>&1 || true
  fi
done

# Remove all cron/.fire-*.lock files tracked in git
git ls-files '.hermes/cron/.fire-*.lock' | xargs -r git rm -f >/dev/null 2>&1 || true

# Also strip moved cron jobs from tracked .hermes/cron/jobs.json
if [ -f ".hermes/cron/jobs.json" ]; then
  python3 - ".hermes/cron/jobs.json" << 'PYEOF'
import json, sys
path = sys.argv[1]
with open(path, "r", encoding="utf-8") as f:
    data = json.load(f)
remove_kw = ("da-", "daily-assistant", "morning", "evening", "notion", "reminder", "laporan", "briefing", "freelance_tree")
def is_moved(j):
    b = json.dumps(j, ensure_ascii=False).lower()
    return any(k in b for k in remove_kw)
if isinstance(data, list):
    out = [j for j in data if not is_moved(j)]
elif isinstance(data, dict) and isinstance(data.get("jobs"), list):
    out = dict(data)
    out["jobs"] = [j for j in data["jobs"] if not is_moved(j)]
else:
    out = data
with open(path, "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2, ensure_ascii=False)
PYEOF
  git add .hermes/cron/jobs.json
fi

git status --short | head -n 40
echo ""
echo "[Prune Ujang Repo] Ready! Review changes above, then run:"
echo "  git commit -m 'chore(ujang): prune moved Deden skills, scripts, and runtime locks/caches'"
echo "  git push origin ujang-clean"
