#!/usr/bin/env bash
set -u
LOG=/home/agentops/scratch/restore_wsl_full_rev1_retry.log
DIR=/home/agentops/scratch/restore_wsl_full_rev1_retry
STATE=/home/agentops/scratch/restore_wsl_full_state
if pgrep -f '[d]uplicacy restore -r 1 -ignore-owner -overwrite -stats' >/dev/null; then
  latest=$(grep -E '^Downloaded chunk |^Downloaded file |Restored .* to revision' "$LOG" 2>/dev/null | tail -n1 || true)
  if [ -n "$latest" ] && [ "$latest" != "$(cat "$STATE" 2>/dev/null || true)" ]; then printf '%s\n' "$latest" > "$STATE.tmp"; mv -f "$STATE.tmp" "$STATE"; printf '[%s] WSL full restore progress: %s; %s\n' "$(date '+%F %T %Z')" "$latest" "$(du -sh "$DIR" 2>/dev/null | cut -f1) restored"; fi
  exit 0
fi
rc=$(sed -n 's/^restore_exit=//p' "$LOG" | tail -n1)
if [ -n "$rc" ] && [ "$rc" != "0" ]; then status="restore-failed-$rc"; elif [ -f "$LOG" ] && grep -q 'Restored .* to revision 1' "$LOG"; then status=restore-complete-rev1; else status=restore-stopped-incomplete; fi
if [ "$status" != "$(cat "$STATE" 2>/dev/null || true)" ]; then printf '%s\n' "$status" > "$STATE.tmp"; mv -f "$STATE.tmp" "$STATE"; printf '[%s] WSL full restore status: %s; %s\n' "$(date '+%F %T %Z')" "$status" "$(du -sh "$DIR" 2>/dev/null | cut -f1) restored"; fi
exit 0
