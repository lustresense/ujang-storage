---
name: pa-backup-manager
description: Manage Duplicacy backups and recovery on VM111 and WSL.
tags: [backup, duplicacy, google-drive, wsl, recovery, devops]
---

# PA Backup Manager (Duplicacy VM111 & WSL)

## Overview & Architecture

Centralized backup management orchestrated by Ujang from VM 111:
- **VM 111 Host:** `pa-hitl-server` (user `agentops`).
- **WSL Host:** `user_06@USER06` accessed via SSH LAN through Windows portproxy (`10.252.173.211:2222` -> WSL port `22`, key `~/.ssh/id_ed25519_ujang_wsl`).
- **Cloud Storage:** Google Drive (unencrypted, created without `-e`):
  - `gcd://PA BACKUP/VM111` (Hermes configs, sessions, memories, skills, 9Router DB)
  - `gcd://PA BACKUP/WSL` (WSL project codebases)
- **Execution Model:**
  - VM111 backup runs locally as `agentops`.
  - WSL backup runs locally inside WSL as `user_06`, coordinated remotely by Ujang via SSH (avoiding SSHFS overhead/timeouts).

## Token Security & Rules (CRITICAL)

- **Token Paths:**
  - VM 111: `/home/agentops/gcd-token.json`
  - WSL: `/home/user_06/.config/duplicacy/gcd-token.json`
- **IRONCLAD SAFETY RULE:**
  - NEVER view, open, read (`cat`, `head`, `tail`, `jq`, `sed`, Python), print, copy, or commit the token file.
  - Token contents must NEVER appear in terminal logs, transcripts, prompts, or chat.
  - Pass strictly by path using environment variable: `export DUPLICACY_GCD_TOKEN="/path/to/token.json"`.
  - Only the Duplicacy executable is authorized to read the file internally.

## Verified CLI Commands

### 1. VM 111 Backup & Restore
```bash
# In repository directory:
export DUPLICACY_GCD_TOKEN=/home/agentops/gcd-token.json

# Check snapshots
duplicacy list

# Run backup (1 thread, stats enabled)
/usr/bin/time -v duplicacy backup -threads 1 -stats

# Restore to clean isolated directory (always use -ignore-owner across different user accounts)
duplicacy restore -r <revision> -ignore-owner -overwrite -stats
```

### 2. WSL Remote Backup Execution (from VM 111)
```bash
ssh -i ~/.ssh/id_ed25519_ujang_wsl -o BatchMode=yes -o StrictHostKeyChecking=yes -p 2222 user_06@10.252.173.211 '
export DUPLICACY_GCD_TOKEN=/home/user_06/.config/duplicacy/gcd-token.json
cd /path/to/repo
duplicacy backup -threads 1 -stats
duplicacy list
'
```

### WSL Windows Task Scheduler (runtime verified 2026-10-25)
- Task `DuplicacyWSLBackup` runs as `USER06\\user 06` (Interactive, Limited) and executes `D:\\WSL\\RollbackTest\\wsl_backup_task.ps1`, which launches the WSL runner as `user_06`.
- Cadence: completion-relative 5 hours, self-rescheduled as one-shot after each run; `StartWhenAvailable=true`, `MultipleInstances=IgnoreNew`, 6h execution limit. This avoids daily-trigger midnight interval resets and supports catch-up.
- Logs/status: `D:\\WSL\\BackupLogs`; WSL lock `/home/user_06/scratch/backup_wsl.lock`, source log `/home/user_06/scratch/backup_wsl_cron.log`.
- Actual scheduled jobs: revision 2 uploaded (10,419 files, 8,124 MB, 25s, 1,117K uploaded); revision 3 verified remotely (10,419 files, 8,124 MB, 6s, no new bytes). Revision 3 job status SUCCESS, task exit 0. One earlier wrapper failure was a revision-parser issue, fixed by revision-specific checks.
- Restore remains sample-only; no full restore proof.

### 3. Cross-Host Restore (Verifying WSL Backup from VM 111)
```bash
RESTORE_DIR=$(mktemp -d /home/agentops/scratch/restore_wsl_XXXXXX)
cd "$RESTORE_DIR"
export DUPLICACY_GCD_TOKEN=/home/agentops/gcd-token.json

# Initialize connection to WSL storage
duplicacy init <snapshot-id> "gcd://PA BACKUP/WSL"

# Restore with -ignore-owner (avoids lchown non-root exit 100)
duplicacy restore -r <revision> -ignore-owner -overwrite -stats

# Verify SHA256 checksum against source
sha256sum <restored_file>
```

## Troubleshooting & Pitfalls

1. **Snapshot Missing after "Backup completed":**
   Duplicacy uploads chunks first, then uploads the snapshot revision file (`snapshots/<id>/<revision>`) at the very end. If interrupted, chunks exist in `chunks/` but `duplicacy list` shows 0 revisions. Always verify with `duplicacy list` and confirm the revision is registered on remote storage before concluding success.
2. **Restore Exits with Code 100 (`lchown operation not permitted`):**
   Occurs when restoring files created by another user/host (e.g. `user_06` uid 1000 restored by `agentops` uid 1004). Solution: Always pass `-ignore-owner`.
3. **SSH Banner Exchange Timeout / Connection Reset:**
   - Cause: WSL 2 suspended on PC, IP changed, or SSH service stopped.
   - Diagnosis: Test ping `10.252.173.211` and port 445/2222.
   - Fix: On PC, restart SSH (`wsl.exe -u root -- service ssh restart`), confirm IP with `wsl hostname -I`, and refresh Windows portproxy (`Restart-Service iphlpsvc`).
4. **Campus Power Outage / Machine Reconnect:**
   When PC campus returns online, do not blindly fire backup scripts. Preflight: test ICMP ping -> test port 2222 -> test `echo SSH_OK` over SSH -> only run backup after connectivity is confirmed.
5. **Resource Profiling:**
   - Peak RSS RAM: 44 MB - 95 MB per thread.
   - Cache size: ~48 KB for metadata-only test runs, stored in `.duplicacy/cache/`.
   - Always run with single upload thread (`-threads 1`) during resource-constrained periods.
6. **Remote Integrity ≠ `duplicacy list` + log.** Proof requires **selective restore to isolated dir + SHA256 match**. See `references/verification-recipe-20261026.md` for minimal runnable procedure and verified hashes (Rev 28–32).

## Authority & Operational Boundaries

- **Production Backup & Scheduler Status:**
  - Pilot Status: PROVEN & VERIFIED (dummy test & representative workload).
  - VM111 Full Backup (`vm111-prod`): PROVEN & VERIFIED (Revision 1 on Google Drive, SQLite online backup validated with integrity_check ok, isolated restore confirmed byte-identical).
  - WSL Full Backup (`wsl-projects`): IN-PROGRESS / BASELINE UPLOADING via WSL background detached process.
  - Production Scheduler (Systemd Timers / Windows Task Scheduler): DESIGNED & ARTIFACTS STAGED / NOT ACTIVATED (pending final approval).
- **Read-Only / Diagnostics:** Allowed autonomously (listing snapshots, checking chunk hashes, dry-runs).
- **Destructive Operations (FORBIDDEN without explicit Owner approval):**
  - NO `duplicacy prune`
  - NO deleting snapshots, chunks, or storage folders
  - NO resetting credentials or re-initializing with password encryption (`-e`)
- **Automation / Scheduler:**
  - Do NOT activate background cron or systemd timer without explicit Owner review and approval.
