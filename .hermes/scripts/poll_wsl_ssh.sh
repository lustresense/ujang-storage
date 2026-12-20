#!/usr/bin/env bash
TARGET_TIME=$(date -d "15:30" +%s)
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

echo "Batas waktu 15:30 WIB tercapai. SSH WSL (10.252.173.211:2222) masih belum terhubung."
exit 0
