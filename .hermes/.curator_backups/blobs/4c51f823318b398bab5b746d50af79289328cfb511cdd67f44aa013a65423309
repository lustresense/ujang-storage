#!/usr/bin/env bash
# Usage: ./poll_wsl_ssh.sh [HH:MM]
TARGET_TIME_STR="${1:-15:30}"
TARGET_TIME=$(date -d "$TARGET_TIME_STR" +%s)
KEY="$HOME/.ssh/id_ed25519_ujang_wsl"
HOST="10.252.173.211"
PORT="2222"
USER="user_06"

while [ $(date +%s) -lt $TARGET_TIME ]; do
    if ssh -i "$KEY" -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=5 -p "$PORT" "$USER@$HOST" 'uptime' >/dev/null 2>&1; then
        echo "SSH WSL TERHUBUNG:"
        ssh -i "$KEY" -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=5 -p "$PORT" "$USER@$HOST" 'whoami; hostname; uptime'
        exit 0
    fi
    sleep 120
done

echo "Batas waktu $TARGET_TIME_STR WIB tercapai. SSH WSL ($HOST:$PORT) masih belum terhubung."
exit 0
