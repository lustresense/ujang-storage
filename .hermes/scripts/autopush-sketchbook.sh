#!/usr/bin/env bash
# autopush-sketchbook.sh — thin wrapper: run autopush ON WSL (canonical repo lives there now)
# vm111 no longer hosts the repo; /srv/sketchbook removed 2026-10-21.
set -uo pipefail

SSH_OPTS=(-i "$HOME/.ssh/id_ed25519_ujang_wsl" -o BatchMode=yes -o IdentitiesOnly=yes -o ConnectTimeout=8 -p 2222)

OUT=$(ssh "${SSH_OPTS[@]}" user_06@10.252.173.211 '~/bin/autopush-sketchbook.sh' 2>&1)
RC=$?

if [ $RC -ne 0 ]; then
    echo "AUTOPUSH_FAILED(rc=$RC): $OUT" >&2
    exit 1
fi

# silent when empty (no changes on WSL)
[ -n "$OUT" ] && echo "$OUT"
exit 0
