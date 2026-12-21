#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HERMES_DST="${HERMES_HOME:-$HOME/.hermes}"
WORKRUSH_DST="${WORKRUSH_HOME:-$HOME/workrush}"

echo "[Deden Bootstrap] Source: $REPO_DIR"
echo "[Deden Bootstrap] Target Hermes: $HERMES_DST"
echo "[Deden Bootstrap] Target Workrush: $WORKRUSH_DST"

mkdir -p "$HERMES_DST"/{memories,scripts,cron,cache,skills/productivity,skills/operations,skills/devops,skills/creative,skills/career}
mkdir -p "$WORKRUSH_DST"/{assets,history/applied,references,rules,scripts,skills}

# 1. Native Hermes identity, memory & config templates
# Intentionally skips Ujang's channel_directory.json, gateway_state.json, project-notes/, and 1.4GB state.db
cp "$REPO_DIR/.hermes/SOUL.md" "$HERMES_DST/SOUL.md"
cp "$REPO_DIR/.hermes/memories/USER.md" "$HERMES_DST/memories/USER.md"
cp "$REPO_DIR/.hermes/memories/MEMORY.md" "$HERMES_DST/memories/MEMORY.md"
cp "$REPO_DIR/.hermes/.env.example" "$HERMES_DST/.env.example"
cp "$REPO_DIR/.hermes/config.deden.yaml" "$HERMES_DST/config.deden.yaml"

if [ ! -f "$HERMES_DST/config.yaml" ]; then
  cp "$REPO_DIR/.hermes/config.deden.yaml" "$HERMES_DST/config.yaml"
  echo "[Deden Bootstrap] Created initial $HERMES_DST/config.yaml from config.deden.yaml"
else
  echo "[Deden Bootstrap] Preserved existing $HERMES_DST/config.yaml (preset saved as config.deden.yaml)"
fi

# 2. Deden Skills (8 Reminder/Notion + 8 Laporan/Academic/Context + 4 Workrush Layer 1)
DEDEN_SKILLS=(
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
  "career/workrush"
  "career/workrush-copy"
  "career/workrush-persona"
  "career/workrush-hunt"
)

for skill in "${DEDEN_SKILLS[@]}"; do
  src="$REPO_DIR/.hermes/skills/$skill"
  dst="$HERMES_DST/skills/$skill"
  if [ -d "$src" ]; then
    rm -rf "$dst"
    mkdir -p "$(dirname "$dst")"
    cp -r "$src" "$dst"
  else
    echo "[WARN] Missing skill in repo: $skill"
  fi
done

# 3. Deden Scripts (Notion & Daily Assistant only)
DEDEN_SCRIPTS=(
  "da-morning.sh"
  "da-evening.sh"
  "da-evening-escalation.py"
  "da-task-action.py"
  "da-task-reminders.sh"
  "notion-poll.sh"
  "task-create.sh"
  "reminder_freelance_tree.sh"
)

for sc in "${DEDEN_SCRIPTS[@]}"; do
  if [ -f "$REPO_DIR/.hermes/scripts/$sc" ]; then
    cp "$REPO_DIR/.hermes/scripts/$sc" "$HERMES_DST/scripts/$sc"
    chmod +x "$HERMES_DST/scripts/$sc"
  fi
done

# 4. Filtered cron/jobs.json (keep Deden/Notion/DA/Laporan jobs only, set enabled=false for safe initial boot)
if [ -f "$REPO_DIR/.hermes/cron/jobs.json" ]; then
  python3 - "$REPO_DIR/.hermes/cron/jobs.json" "$HERMES_DST/cron/jobs.json" << 'PYEOF'
import json, sys
src, dst = sys.argv[1], sys.argv[2]
with open(src, "r", encoding="utf-8") as f:
    data = json.load(f)

keep_keywords = ("da-", "daily", "morning", "evening", "notion", "reminder", "task", "laporan", "briefing")
drop_keywords = ("watchdog", "dalang", "kanban", "strix", "server", "deploy", "backup", "ujang")

def keep_job(job):
    blob = json.dumps(job, ensure_ascii=False).lower()
    if any(k in blob for k in drop_keywords):
        return False
    return any(k in blob for k in keep_keywords)

if isinstance(data, list):
    filtered = []
    for j in data:
        if keep_job(j):
            j = dict(j)
            j["enabled"] = False
            filtered.append(j)
    out = filtered
elif isinstance(data, dict) and isinstance(data.get("jobs"), list):
    filtered = []
    for j in data["jobs"]:
        if keep_job(j):
            j = dict(j)
            j["enabled"] = False
            filtered.append(j)
    out = dict(data)
    out["jobs"] = filtered
else:
    out = data

with open(dst, "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2, ensure_ascii=False)
print(f"[Deden Bootstrap] Wrote filtered cron jobs to {dst} (enabled=false)")
PYEOF
fi

# 5. Auto-rewrite hardcoded /home/agentops paths from Ujang VM 111 to current $HOME / $HERMES_DST
python3 - "$HERMES_DST" "$HOME" << 'PYEOF'
import os, sys

hermes_dst = sys.argv[1]
home_dir = sys.argv[2]
patched = []

scan_dirs = [
    os.path.join(hermes_dst, "scripts"),
    os.path.join(hermes_dst, "cron"),
    os.path.join(hermes_dst, "skills"),
]

text_exts = (".sh", ".py", ".json", ".md", ".yaml", ".yml", ".mjs", ".js", ".txt")

for base in scan_dirs:
    if not os.path.isdir(base):
        continue
    for root, _, files in os.walk(base):
        for fn in files:
            if not fn.endswith(text_exts):
                continue
            fp = os.path.join(root, fn)
            try:
                with open(fp, "r", encoding="utf-8") as f:
                    content = f.read()
            except Exception:
                continue
            if "/home/agentops" in content:
                updated = content.replace("/home/agentops/.hermes", hermes_dst).replace("/home/agentops", home_dir)
                if updated != content:
                    with open(fp, "w", encoding="utf-8") as f:
                        f.write(updated)
                    patched.append(fp)

print(f"[Deden Bootstrap] Rewrote /home/agentops paths in {len(patched)} file(s):")
for p in patched:
    print(f"  - {p}")
PYEOF

# 6. Workrush workspace (~/workrush)
cp -r "$REPO_DIR/workrush/references/." "$WORKRUSH_DST/references/"
cp -r "$REPO_DIR/workrush/rules/." "$WORKRUSH_DST/rules/"
cp -r "$REPO_DIR/workrush/scripts/." "$WORKRUSH_DST/scripts/"
cp -r "$REPO_DIR/workrush/skills/." "$WORKRUSH_DST/skills/"

# Clear any stale skill prompt snapshot so Hermes regenerates cleanly
rm -f "$HERMES_DST/.skills_prompt_snapshot.json"

echo ""
echo "[Deden Bootstrap] Done! Next steps:"
echo "  1. cp $HERMES_DST/.env.example $HERMES_DST/.env && chmod 600 $HERMES_DST/.env"
echo "  2. Edit $HERMES_DST/.env (TELEGRAM_BOT_TOKEN, TELEGRAM_ALLOWED_USERS, TELEGRAM_HOME_CHANNEL, NOTION_API_KEY, LLM key)"
echo "  3. Send /start to your Deden bot on Telegram (and disable Group Privacy in @BotFather if using groups)"
echo "  4. Upload CV PDF to $WORKRUSH_DST/assets/2026 Q3 Simple - Farchan Deano.pdf & auth Google Workspace locally"
echo "  5. Dry-run notion-poll.sh & da-morning.sh, then enable jobs in $HERMES_DST/cron/jobs.json and start: hermes gateway"
