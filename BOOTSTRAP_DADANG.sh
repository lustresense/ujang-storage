#!/usr/bin/env bash
set -euo pipefail

# Bootstrap Dadang (@dadangsensebot) di Linux InstaBox VM dari branch `dadang`
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HERMES_HOME="${HOME}/.hermes"
BACKUP_DIR="${HOME}/.hermes-backup-$(date +%Y%m%d-%H%M%S)"

echo "[Dadang Bootstrap] Repo: ${REPO_DIR}"
echo "[Dadang Bootstrap] Target: ${HERMES_HOME}"

if [ -d "${HERMES_HOME}" ]; then
  echo "[Dadang Bootstrap] Backup existing ~/.hermes -> ${BACKUP_DIR}"
  cp -a "${HERMES_HOME}" "${BACKUP_DIR}"
fi

mkdir -p "${HERMES_HOME}/memories" "${HERMES_HOME}/skills" "${HERMES_HOME}/scripts" "${HERMES_HOME}/cron"

# 1. Core identity & memories
cp "${REPO_DIR}/.hermes/SOUL.md" "${HERMES_HOME}/SOUL.md"
cp "${REPO_DIR}/.hermes/memories/USER.md" "${HERMES_HOME}/memories/USER.md"
cp "${REPO_DIR}/.hermes/memories/MEMORY.md" "${HERMES_HOME}/memories/MEMORY.md"

# 2. Config template (tidak menimpa config.yaml yang sudah disesuaikan user)
if [ ! -f "${HERMES_HOME}/config.yaml" ]; then
  cp "${REPO_DIR}/.hermes/config.dadang.yaml" "${HERMES_HOME}/config.yaml"
  echo "[Dadang Bootstrap] Created ~/.hermes/config.yaml from config.dadang.yaml"
else
  cp "${REPO_DIR}/.hermes/config.dadang.yaml" "${HERMES_HOME}/config.dadang.yaml"
  echo "[Dadang Bootstrap] Existing config.yaml preserved; template copied to config.dadang.yaml"
fi

# 3. Sync 20 Dadang skills
cp -a "${REPO_DIR}/.hermes/skills/." "${HERMES_HOME}/skills/"

# 4. Sync 8 Dadang scripts & rewrite legacy /home/agentops paths to $HOME
SCRIPTS=(
  "da-morning.sh"
  "da-evening.sh"
  "da-evening-escalation.py"
  "da-task-action.py"
  "da-task-reminders.sh"
  "notion-poll.sh"
  "task-create.sh"
  "reminder_freelance_tree.sh"
)
for s in "${SCRIPTS[@]}"; do
  if [ -f "${REPO_DIR}/.hermes/scripts/${s}" ]; then
    cp "${REPO_DIR}/.hermes/scripts/${s}" "${HERMES_HOME}/scripts/${s}"
    sed -i "s|/home/agentops|${HOME}|g" "${HERMES_HOME}/scripts/${s}"
    chmod +x "${HERMES_HOME}/scripts/${s}"
  fi
done

# 5. Env reminder
if [ ! -f "${HERMES_HOME}/.env" ]; then
  cp "${REPO_DIR}/.hermes/.env.example" "${HERMES_HOME}/.env"
  echo "[Dadang Bootstrap] Created ~/.hermes/.env from .env.example — WAJIB isi token/secret asli!"
else
  echo "[Dadang Bootstrap] Existing ~/.hermes/.env preserved. Pastikan TELEGRAM_GROUP_ALLOWED_CHATS=\"-1004421355449\"."
fi

echo "[Dadang Bootstrap] Selesai. Silakan verifikasi ~/.hermes/.env lalu restart service Hermes Dadang."
