#!/usr/bin/env bash
# Quiet no-LLM WSL Duplicacy status poller. Emits only meaningful changes.
set -u
STATE=/home/agentops/scratch/wsl_backup_poll_state
SSH=(ssh -i /home/agentops/.ssh/id_ed25519_ujang_wsl -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=5 -o ServerAliveInterval=3 -o ServerAliveCountMax=1 -p 2222 user_06@10.252.173.211)
now=$(date '+%F %T %Z')
remote=$(timeout 10 "${SSH[@]}" 'p=$(pgrep -f "[/]duplicacy backup -threads 1 -stats" | head -n1 || true); r=$(pgrep -f "[/]scratch/run_backup_wsl_prod.sh" | head -n1 || true); printf "backup_pid=%s runner_pid=%s\\n" "${p:-none}" "${r:-none}"; if [ -f /home/user_06/scratch/backup_wsl_prod.log ]; then tail -n 1 /home/user_06/scratch/backup_wsl_prod.log; else echo LOG_MISSING; fi; df -h /home/user_06 | tail -n 1' 2>&1)
ssh_rc=$?
if [ "$ssh_rc" -eq 0 ]; then
  ssh_status=reachable
  backup_pid=$(printf '%s\n' "$remote" | sed -n 's/^backup_pid=\([^ ]*\).*/\1/p' | head -n1)
  runner_pid=$(printf '%s\n' "$remote" | sed -n 's/^backup_pid=[^ ]* runner_pid=\([^ ]*\).*/\1/p' | head -n1)
  progress=$(printf '%s\n' "$remote" | grep -E 'Uploaded chunk|Skipped chunk|Backup completed|backup completed|ERROR|Error' | tail -n1 || true)
else
  ssh_status=unreachable
  backup_pid=unknown
  runner_pid=unknown
  progress=$(printf '%s\n' "$remote" | tail -n1 | tr '\n' ' ')
fi

# Inspect only remote snapshot metadata; do not scan/check chunks on every poll.
probe=$(mktemp -d /home/agentops/scratch/poll-wsl-meta-XXXXXX) || exit 1
meta=''
meta_rc=1
if cd "$probe"; then
  export DUPLICACY_GCD_TOKEN=/home/agentops/gcd-token.json
  /home/agentops/bin/duplicacy init wsl-projects 'gcd://PA BACKUP/WSL' >/dev/null 2>&1 || true
  meta=$(/home/agentops/bin/duplicacy list 2>&1)
  meta_rc=$?
fi
rm -rf -- "$probe"
revision=$(printf '%s\n' "$meta" | sed -n 's/^Snapshot wsl-projects revision \([0-9][0-9]*\) created .*/\1/p' | head -n1)
if [ -n "$revision" ]; then remote_snapshot="revision-$revision"; elif [ "$meta_rc" -eq 0 ]; then remote_snapshot=none; else remote_snapshot=check-error; fi

current=$(printf 'ssh=%s|backup=%s|runner=%s|progress=%s|snapshot=%s' "$ssh_status" "$backup_pid" "$runner_pid" "$progress" "$remote_snapshot")
previous=$(cat "$STATE" 2>/dev/null || true)
if [ "$current" != "$previous" ]; then
  printf '%s\n' "$current" > "$STATE.tmp" && mv -f "$STATE.tmp" "$STATE"
  printf '[%s] WSL backup status changed: %s\n' "$now" "$current"
fi
exit 0
