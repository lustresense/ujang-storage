# WSL Project Backup & Git Bundle Verification Recipe

*Captured: 2026-10-29 — Verified procedure for WSL Duplicacy project backups*

## Purpose
Verify that scheduled Duplicacy runs on `gcd://PA BACKUP/WSL` (e.g. from Windows Task Scheduler `DuplicacyWSLBackup` every 5 hours) actually capture new Git bundles, evidence manifests, and release snapshots, and verify bundle integrity via isolated restore.

## Ironclad Safety Rules
- **NEVER** inspect, print, copy, or commit `/home/user_06/.config/duplicacy/gcd-token.json`. Pass strictly via `export DUPLICACY_GCD_TOKEN=/home/user_06/.config/duplicacy/gcd-token.json`.
- **NEVER** restore into the live worktree (`/home/user_06/projects` or sandboxes). Always restore to an isolated temporary scratch directory (`/home/user_06/scratch/restore_check_XXXXXX`).
- Always pass `-ignore-owner -overwrite -stats` when restoring.

## Step-by-Step Verification Procedure

### 1. Check Scheduled Task Timing & Current Revision
```bash
# Check NextRunTime from Windows Task Scheduler
/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe -NoProfile -Command \
  "Get-ScheduledTask -TaskName DuplicacyWSLBackup | Get-ScheduledTaskInfo | Select-Object LastRunTime, NextRunTime, LastTaskResult | Format-List"

# Check latest remote revisions
export DUPLICACY_GCD_TOKEN=/home/user_06/.config/duplicacy/gcd-token.json
cd /home/user_06/projects
/home/user_06/.local/bin/duplicacy list
```
*Note*: If the bundle was created after `LastRunTime`, remote storage does NOT yet have the bundle until `NextRunTime` finishes.

### 2. Inspect File Coverage in Revision
```bash
# Verify that the revision actually captured the target bundle and manifest
/home/user_06/.local/bin/duplicacy list -r <REVISION> -files | grep "backups/sketchbook-react-visual-first"
```
Must show:
- `visual-react-stage-preview-<SHA>-full.bundle`
- `visual-react-stage-preview-<SHA>.bundle`
- `EVIDENCE_MANIFEST.json`
- `evidence_<SHA>/`

### 3. Dry-Run Isolated Restore & Bundle Verification
```bash
RESTORE_DIR=$(mktemp -d /home/user_06/scratch/restore_check_XXXXXX)
cd "$RESTORE_DIR"

# Initialize repository to remote storage
/home/user_06/.local/bin/duplicacy init wsl-projects "gcd://PA BACKUP/WSL"

# Restore ONLY the backup folder
/home/user_06/.local/bin/duplicacy restore -r <REVISION> -ignore-owner -overwrite -stats "backups/sketchbook-react-visual-first/*"

# Verify bundle integrity
cd "$RESTORE_DIR/backups/sketchbook-react-visual-first"
git bundle verify visual-react-stage-preview-<SHA>-full.bundle
git bundle verify visual-react-stage-preview-<SHA>.bundle

# Match SHA256 against manifest
sha256sum EVIDENCE_MANIFEST.json visual-react-stage-preview-<SHA>.bundle

# Clean up scratch directory immediately
rm -rf "$RESTORE_DIR"
```

## Scheduled Autonomous Verification Pattern
When waiting for a future scheduled backup, create a one-shot Hermes cron job timed 5 minutes after `NextRunTime`:
```python
cronjob(
  action='create',
  name='verify-wsl-duplicacy-rev<N>',
  schedule='<ISO_TIMESTAMP_5M_AFTER_NEXT_RUN>',
  repeat=1,
  deliver='origin',
  prompt='Run isolated restore verification on new revision ...'
)
```
This ensures hands-off verification with zero busy-waiting loops.
