#!/usr/bin/env bash
# Stable gate: only unlock follow-up after full isolated restore succeeded.
set -u
LOG=/home/agentops/scratch/restore_wsl_full_rev1_retry.log
if grep -q '^restore_exit=0$' "$LOG" 2>/dev/null && grep -q 'Restored .* to revision 1' "$LOG" 2>/dev/null; then
  printf 'FULL_RESTORE_VERIFIED_REV1\n'
else
  printf 'FULL_RESTORE_PENDING\n'
fi
exit 0
