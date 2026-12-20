#!/usr/bin/env bash
set -euo pipefail

# BOOTSTRAP_DEDEN.sh
# Merakit ~/.hermes dan ~/workrush bersih khusus Deden di VM Linux (InstaBox)
# dari branch `deden` repo lustresense/ujang-storage tanpa membawa aset server Ujang.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC_HERMES="$SCRIPT_DIR/.hermes"
SRC_WORKRUSH="$SCRIPT_DIR/workrush"
DST_HERMES="${HERMES_HOME:-$HOME/.hermes}"
DST_WORKRUSH="${WORKRUSH_HOME:-$HOME/workrush}"

if [[ ! -d "$SRC_HERMES" ]]; then
  echo "ERROR: Folder .hermes tidak ditemukan di $SCRIPT_DIR" >&2
  exit 1
fi

if [[ -d "$DST_HERMES" ]]; then
  BACKUP_DIR="${DST_HERMES}.bak.$(date +%Y%m%d-%H%M%S)"
  echo "[1/6] Mem-backup $DST_HERMES lama ke $BACKUP_DIR"
  mv "$DST_HERMES" "$BACKUP_DIR"
fi

echo "[2/6] Membuat struktur bersih $DST_HERMES"
mkdir -p \
  "$DST_HERMES/skills/productivity" \
  "$DST_HERMES/skills/operations" \
  "$DST_HERMES/skills/devops" \
  "$DST_HERMES/skills/creative" \
  "$DST_HERMES/skills/workrush" \
  "$DST_HERMES/scripts" \
  "$DST_HERMES/memories" \
  "$DST_HERMES/cron/output"

cp "$SCRIPT_DIR/DEDEN_SOUL.md" "$DST_HERMES/SOUL.md"

if [[ -f "$SRC_HERMES/memories/USER.md" ]]; then
  cp "$SRC_HERMES/memories/USER.md" "$DST_HERMES/memories/USER.md"
fi

cat <<'EOF' > "$DST_HERMES/memories/MEMORY.md"
# MEMORY.md - Deden (Instabox)

- Peran aktif: asisten pribadi, reminder & Notion tasks, laporan progres & akademik, serta career/job-hunt (`workrush`).
- Implementasi kode dan penjagaan server dikerjakan terpisah oleh Ujang.
- Diinisialisasi bersih dari branch `deden`.
EOF

echo "[3/6] Menyalin skill Deden (Notion, Reminder, Laporan, Akademik)"
PRODUCTIVITY_SKILLS=(
  "daily-assistant"
  "daily-assistant-cron"
  "notion"
  "notion-database-operations"
  "notion-task-automation"
  "notion-telegram-tasks"
  "laporan-progres"
  "google-workspace"
  "academic-report-writing"
  "academic-demo-readiness"
  "course-learning-copilot"
  "project-context-management"
  "project-documentation"
)

for skill in "${PRODUCTIVITY_SKILLS[@]}"; do
  if [[ -d "$SRC_HERMES/skills/productivity/$skill" ]]; then
    cp -r "$SRC_HERMES/skills/productivity/$skill" "$DST_HERMES/skills/productivity/"
  fi
done

[[ -d "$SRC_HERMES/skills/operations/reminder-scheduling-ux" ]] && \
  cp -r "$SRC_HERMES/skills/operations/reminder-scheduling-ux" "$DST_HERMES/skills/operations/"

[[ -d "$SRC_HERMES/skills/devops/cron-polling-notifications" ]] && \
  cp -r "$SRC_HERMES/skills/devops/cron-polling-notifications" "$DST_HERMES/skills/devops/"

[[ -d "$SRC_HERMES/skills/creative/humanizer" ]] && \
  cp -r "$SRC_HERMES/skills/creative/humanizer" "$DST_HERMES/skills/creative/"

echo "[4/6] Menyalin skrip reminder & Notion Deden"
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
  if [[ -f "$SRC_HERMES/scripts/$sc" ]]; then
    cp "$SRC_HERMES/scripts/$sc" "$DST_HERMES/scripts/"
    chmod +x "$DST_HERMES/scripts/$sc" || true
  fi
done

echo "[5/6] Memasang suite workrush versi Linux ke $DST_WORKRUSH"
if [[ -d "$SRC_WORKRUSH" ]]; then
  mkdir -p "$DST_WORKRUSH/assets" "$DST_WORKRUSH/history" "$DST_WORKRUSH/.runtime"
  cp -r "$SRC_WORKRUSH/"* "$DST_WORKRUSH/"
  if [[ -d "$DST_WORKRUSH/skills" ]]; then
    cp -r "$DST_WORKRUSH/skills/"* "$DST_HERMES/skills/workrush/"
  fi
fi

echo "[6/6] Memfilter cron/jobs.json (hanya job reminder, Notion, & laporan)"
if [[ -f "$SRC_HERMES/cron/jobs.json" ]]; then
  cp "$SRC_HERMES/cron/jobs.json" "$DST_HERMES/cron/jobs.backup-from-ujang.json"
  python3 - "$SRC_HERMES/cron/jobs.json" "$DST_HERMES/cron/jobs.json" <<'PYEOF'
import json, sys

src, dst = sys.argv[1], sys.argv[2]
keywords = ("da-", "da_", "daily", "evening", "morning", "notion", "reminder", "task", "laporan")

with open(src, "r", encoding="utf-8") as f:
    data = json.load(f)

def is_deden_job(job):
    blob = json.dumps(job, ensure_ascii=False).lower()
    return any(k in blob for k in keywords)

if isinstance(data, list):
    filtered = [j for j in data if is_deden_job(j)]
    for j in filtered:
        if isinstance(j, dict) and "enabled" in j:
            j["enabled"] = False
elif isinstance(data, dict) and isinstance(data.get("jobs"), list):
    filtered_jobs = [j for j in data["jobs"] if is_deden_job(j)]
    for j in filtered_jobs:
        if isinstance(j, dict) and "enabled" in j:
            j["enabled"] = False
    filtered = dict(data)
    filtered["jobs"] = filtered_jobs
else:
    filtered = data

with open(dst, "w", encoding="utf-8") as f:
    json.dump(filtered, f, indent=2, ensure_ascii=False)

count = len(filtered) if isinstance(filtered, list) else len(filtered.get("jobs", [])) if isinstance(filtered, dict) else 0
print(f"Filtered Deden cron jobs: {count} (diset enabled=false sampai .env siap)")
PYEOF
fi

echo ""
echo "Selesai! Langkah berikutnya:"
echo "1. Isi token Bot Telegram Deden & NOTION_API_KEY di $DST_HERMES/.env"
echo "2. Upload CV PDF ke $DST_WORKRUSH/assets/2026 Q3 Simple - Farchan Deano.pdf"
echo "3. Jalankan tes: python3 $DST_HERMES/skills/productivity/daily-assistant/scripts/test_da_run.py"
echo "4. Aktifkan job di $DST_HERMES/cron/jobs.json setelah dry-run lulus dan InstaBox always-on dipastikan."
