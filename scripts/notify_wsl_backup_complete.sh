#!/usr/bin/env bash
set -u
SENTINEL=/home/agentops/scratch/wsl_projects_complete.notified
[ -e "$SENTINEL" ] && exit 0
OUT=$(ssh -i /home/agentops/.ssh/id_ed25519_ujang_wsl -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=5 -p 2222 user_06@10.252.173.211 'cd /home/user_06/projects && export DUPLICACY_GCD_TOKEN=/home/user_06/.config/duplicacy/gcd-token.json && /home/user_06/.local/bin/duplicacy list' 2>/dev/null) || exit 0
LINE=$(printf '%s\n' "$OUT" | grep -E 'Snapshot wsl-projects revision [0-9]+' | tail -n 1 || true)
[ -n "$LINE" ] || exit 0
mkdir -p /home/agentops/scratch
printf '%s\n' "$LINE" > "$SENTINEL"
printf 'Backup WSL wsl-projects selesai. Revision remote terverifikasi di Google Drive: %s. Waktu: %s.' "$LINE" "$(date '+%Y-%m-%d %H:%M:%S %Z')"
exit 0
# Token file is only passed by path to Duplicacy; never read by this script.