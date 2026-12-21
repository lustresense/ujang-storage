#!/usr/bin/env bash
set -euo pipefail

# Prune all Ujang-only directories, skills, scripts, and runtime locks/caches from the deden Git branch in 1 clean commit.
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$REPO_DIR"

echo "[Prune Deden Repo] Removing Ujang-only files/dirs from .hermes/ in git index..."

# 1. Remove Ujang-only top-level dirs & files inside .hermes/
UJANG_ONLY_TOP=(
  ".hermes/.curator_backups"
  ".hermes/agy-telegram-toolchain"
  ".hermes/agy-tg"
  ".hermes/backups"
  ".hermes/bin"
  ".hermes/dalang"
  ".hermes/dalang-backups"
  ".hermes/gateway"
  ".hermes/go-toolchain"
  ".hermes/hermes-agent"
  ".hermes/hooks"
  ".hermes/kanban"
  ".hermes/logs"
  ".hermes/lsp"
  ".hermes/mandates"
  ".hermes/node"
  ".hermes/pending_messages"
  ".hermes/plans"
  ".hermes/plugins"
  ".hermes/profiles"
  ".hermes/project-notes"
  ".hermes/session-exports"
  ".hermes/sessions"
  ".hermes/state"
  ".hermes/terminal-sessions"
  ".hermes/watchdog"
  ".hermes/watchdog-backups"
  ".hermes/PRD-canoPirev.md"
  ".hermes/WORKFLOW.md"
  ".hermes/active_profile"
  ".hermes/auth.lock"
  ".hermes/channel_directory.json"
  ".hermes/dalang.db"
  ".hermes/gateway-starts.log"
  ".hermes/gateway.lock"
  ".hermes/gateway.pid"
  ".hermes/gateway_state.json"
  ".hermes/kanban.db"
  ".hermes/kanban.db.dispatch.lock"
  ".hermes/kanban.db.init.lock"
  ".hermes/models_dev_cache.etag"
  ".hermes/models_dev_cache.json"
  ".hermes/ollama_cloud_models_cache.json"
  ".hermes/processes.json"
  ".hermes/provider_models_cache.json"
  ".hermes/sessions.db"
  ".hermes/sessions.sqlite"
  ".hermes/shell-hooks-allowlist.json"
  ".hermes/shell-hooks-allowlist.json.lock"
  ".hermes/state.db"
  ".hermes/verification_evidence.db"
  ".hermes/.mcp-discovery.lock"
  ".hermes/.restart_last_processed.json"
  ".hermes/.scratch_tip_shown"
  ".hermes/.skills_prompt_snapshot.json"
  ".hermes/.update_check"
  ".hermes/memories/MEMORY.md.lock"
  ".hermes/memories/USER.md.lock"
)

for p in "${UJANG_ONLY_TOP[@]}"; do
  git rm -rf --ignore-unmatch "$p" >/dev/null 2>&1 || true
done

# 2. Remove all cron/.fire-*.lock files
git ls-files '.hermes/cron/.fire-*.lock' | xargs -r git rm -f >/dev/null 2>&1 || true

# 3. Keep ONLY Deden's 20 skills inside .hermes/skills/
python3 - << 'PYEOF'
import os, subprocess

keep_skills = {
    "productivity/daily-assistant",
    "productivity/daily-assistant-cron",
    "productivity/notion",
    "productivity/notion-database-operations",
    "productivity/notion-task-automation",
    "productivity/notion-telegram-tasks",
    "operations/reminder-scheduling-ux",
    "devops/cron-polling-notifications",
    "productivity/laporan-progres",
    "productivity/google-workspace",
    "productivity/academic-report-writing",
    "productivity/academic-demo-readiness",
    "productivity/course-learning-copilot",
    "productivity/project-context-management",
    "productivity/project-documentation",
    "creative/humanizer",
    "career/workrush",
    "career/workrush-copy",
    "career/workrush-persona",
    "career/workrush-hunt",
}

keep_scripts = {
    "da-morning.sh",
    "da-evening.sh",
    "da-evening-escalation.py",
    "da-task-action.py",
    "da-task-reminders.sh",
    "notion-poll.sh",
    "task-create.sh",
    "reminder_freelance_tree.sh",
}

tracked = subprocess.check_output(["git", "ls-files", ".hermes/skills", ".hermes/scripts"], text=True).splitlines()
to_remove = []
for f in tracked:
    if f.startswith(".hermes/skills/"):
        rel = f[len(".hermes/skills/"):]
        parts = rel.split("/")
        skill_key = "/".join(parts[:2]) if len(parts) >= 2 else rel
        if skill_key not in keep_skills:
            to_remove.append(f)
    elif f.startswith(".hermes/scripts/"):
        fn = os.path.basename(f)
        if fn not in keep_scripts:
            to_remove.append(f)

if to_remove:
    for i in range(0, len(to_remove), 100):
        subprocess.run(["git", "rm", "-f", "--ignore-unmatch"] + to_remove[i:i+100], check=False, stdout=subprocess.DEVNULL)
print(f"[Prune Deden Repo] Removed {len(to_remove)} non-Deden skill/script file(s)")
PYEOF

# 4. Filter .hermes/cron/jobs.json in place (enabled=false)
if [ -f ".hermes/cron/jobs.json" ]; then
  python3 - ".hermes/cron/jobs.json" << 'PYEOF'
import json, sys
path = sys.argv[1]
with open(path, "r", encoding="utf-8") as f:
    data = json.load(f)
keep_kw = ("da-", "daily", "morning", "evening", "notion", "reminder", "task", "laporan", "briefing")
drop_kw = ("watchdog", "dalang", "kanban", "strix", "server", "deploy", "backup", "ujang")
def keep_job(j):
    b = json.dumps(j, ensure_ascii=False).lower()
    return not any(k in b for k in drop_kw) and any(k in b for k in keep_kw)
if isinstance(data, list):
    out = [dict(j, enabled=False) for j in data if keep_job(j)]
elif isinstance(data, dict) and isinstance(data.get("jobs"), list):
    out = dict(data)
    out["jobs"] = [dict(j, enabled=False) for j in data["jobs"] if keep_job(j)]
else:
    out = data
with open(path, "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2, ensure_ascii=False)
PYEOF
  git add .hermes/cron/jobs.json
fi

git status --short | head -n 40
echo ""
echo "[Prune Deden Repo] Ready! Review changes above, then run:"
echo "  git commit -m 'chore(deden): prune Ujang-only files, skills, scripts, and runtime locks/caches'"
echo "  git push origin deden"
