#!/usr/bin/env bash
set -u
SSH=(ssh -i /home/agentops/.ssh/id_ed25519_ujang_wsl -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=5 -p 2222 user_06@10.252.173.211)
REMOTE=$(cat <<'REMOTE_EOF'
set -u
PROJECTS=/home/user_06/projects
BIN=/home/user_06/.local/bin/duplicacy
TOKEN=/home/user_06/.config/duplicacy/gcd-token.json
RUNNER=/home/user_06/scratch/run_backup_wsl_prod.sh
LOG=/home/user_06/scratch/backup_wsl_prod.log
[ -d "$PROJECTS" ] && [ -x "$BIN" ] && [ -f "$TOKEN" ] && [ -x "$RUNNER" ] || exit 21
cd "$PROJECTS" || exit 22
export DUPLICACY_GCD_TOKEN="$TOKEN"
LIST=$("$BIN" list 2>&1) || exit 23
if printf '%s\n' "$LIST" | grep -Eq 'Snapshot wsl-projects revision [0-9]+'; then
  printf 'WSL_BASELINE_REMOTE_REVISION_CONFIRMED\n%s\n' "$LIST"
  exit 0
fi
PIDS=$(pgrep -u user_06 -f '^/home/user_06/.local/bin/duplicacy backup([[:space:]]|$)' || true)
if [ -n "$PIDS" ]; then
  if [ -f "$LOG" ]; then AGE=$(( $(date +%s) - $(stat -c %Y "$LOG") )); else AGE=999999; fi
  # Resume healthy work; if log silent for 15m, stop only that exact Duplicacy process.
  if [ "$AGE" -lt 900 ]; then exit 0; fi
  while IFS= read -r pid; do kill -TERM "$pid" 2>/dev/null || true; done <<< "$PIDS"
  for _ in $(seq 1 20); do
    pgrep -u user_06 -f '^/home/user_06/.local/bin/duplicacy backup([[:space:]]|$)' >/dev/null || break
    sleep 1
  done
  if pgrep -u user_06 -f '^/home/user_06/.local/bin/duplicacy backup([[:space:]]|$)' >/dev/null; then
    printf 'WSL_BACKUP_STALE_PROCESS_WOULD_NOT_STOP\n'
    exit 0
  fi
  printf 'WSL_BACKUP_STALE_TERMINATED_AFTER_LOG_SILENCE_%ss; restarting\n' "$AGE"
fi
nohup "$RUNNER" >/dev/null 2>&1 </dev/null &
printf 'WSL_BASELINE_RESTARTED_FROM_EXISTING_REPOSITORY_CACHE pid=%s\n' "$!"
REMOTE_EOF
)
OUT=$("${SSH[@]}" "$REMOTE" 2>/dev/null) || exit 0
[ -n "$OUT" ] && printf '%s\n' "$OUT"
exit 0
# Duplicacy alone reads the token file internally; this script never prints it.
