#!/usr/bin/env bash
set -euo pipefail

# Prune files moved to Dadang (@dadangsensebot, branch `dadang`) and runtime caches from local Ujang working tree
echo "[Prune Ujang] Cleaning scripts/skills moved to Dadang and runtime caches..."

MOVED_SCRIPTS=(
  ".hermes/scripts/da-morning.sh"
  ".hermes/scripts/da-evening.sh"
  ".hermes/scripts/da-evening-escalation.py"
  ".hermes/scripts/da-task-action.py"
  ".hermes/scripts/da-task-reminders.sh"
  ".hermes/scripts/notion-poll.sh"
  ".hermes/scripts/task-create.sh"
  ".hermes/scripts/reminder_freelance_tree.sh"
)

MOVED_SKILLS=(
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
)

for p in "${MOVED_SCRIPTS[@]}" "${MOVED_SKILLS[@]}"; do
  if [ -e "${p}" ]; then
    rm -rf "${p}"
    echo "  removed ${p}"
  fi
done

echo "[Prune Ujang] Done. Ujang now focuses on coding, QA/audit, delegate_task, SSH LAN WSL, and VM 111 server guard."
