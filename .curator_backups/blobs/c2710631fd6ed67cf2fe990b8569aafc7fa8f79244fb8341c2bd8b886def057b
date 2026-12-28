# Production Backup Execution, Filter Rules, and Scheduler Design

## 1. Owner Decision on Encryption
Owner explicitly authorized running Duplicacy without password encryption (`-e`), accepting that repository security depends on Google Drive account security, OAuth token protection, and device-level credentials.

## 2. Duplicacy Filter Pitfalls (Nested Directories)

### Pitfall with Wildcards:
Duplicacy wildcard filters (`-pattern`) match against the full relative path from repository root.
- `-node_modules/*` only matches `node_modules/` at the repository root.
- It fails to exclude nested `node_modules` like `projects/khatmine-astrojs/.../node_modules/` or Rust `target/` directories.

### Validated Regex Pattern for Any Depth:
Use regex syntax with `e:` prefix:
```text
# Exclude build targets, dependencies, and rebuildable caches at any depth
e:(^|.*/)node_modules/.*
e:(^|.*/)target/.*
e:(^|.*/)\.next/.*
e:(^|.*/)\.astro/.*
e:(^|.*/)dist/.*
e:(^|.*/)build/.*
e:(^|.*/)\.cache/.*
e:(^|.*/)\.venv/.*
e:(^|.*/)\.vercel/.*
```

### Verification Command:
Always test filters before running live backup:
```bash
duplicacy -d -log backup -enum-only
```
Check log for: `DEBUG PATTERN_EXCLUDE <path> is excluded by pattern e:...`.

## 3. Production Workload Metrics

### VM 111 (`vm111-prod`, Revision 1 & 2)
- **Staging Directory:** `/home/agentops/vm111_backup` (317 MB total).
- **SQLite Online Backup:** `hermes_state.sqlite` (260 MB) + `9router_data.sqlite` (44 MB) generated via Python SQLite Online Backup API with zero locks and verified via `PRAGMA integrity_check: ok`.
- **Backup Execution (1 Thread):**
  - Revision 1: 881 files, 320.5 MB uncompressed, 68 new chunks uploaded (142 MB compressed), 4m 29s.
  - Revision 2: Incremental delta, verified revision increment in automated runner.
- **Cross-Verification (Isolated Restore):**
  - Downloaded 303.5 MB in 2m 49s (Peak RSS: 202 MB).
  - Both SQLite snapshots verified with `PRAGMA integrity_check: ok`.
  - SHA256 matches original staging byte-for-byte.

### WSL PC (`wsl-projects`, Revision 1 Baseline)
- **Scope:** Complete `/home/user_06/projects` (10,419 files, 8.52 GB / 7.93 GiB uncompressed).
- **Upload Stats (revision 1, 2026-10-25):** 1,597 file chunks, 5 metadata chunks, runtime 1:00:13 (1 thread), source runner exit 0, peak RSS 412,688 KB, `.duplicacy/cache` 2.5 MB. Full workload was 8,124 MB according to the runner log.
- **Includes:** Source code, `.git` histories, uncommitted worktrees, assets, and large ZIP archives (canoPi 5.37 GB, Sketchbook 999 MB, Khatmine 245 MB).
### Restore Verification (Revision 1, 2026-10-25)
- Remote revision is present and source backup runner exited 0: 10,419 files, 8,124 MB; one run took 1:00:13; peak RSS 412,688 KB; `.duplicacy/cache` measured 2.5 MB.
- **Only a five-file sample restore completed and SHA256 matched**: `v9.0.0 -GPT SolxClaude.md` (`82417c9fda15be4340afd8bb7064ea5cd61889e87f54224bbe322219981c4d4e`), `.backup-scripts/backup_wsl_prod.sh` (`b4f2640db79f9bdecba6752a2700836ee19253dce20c944bd6c3a2f242e1d322`), canoPi `package.json` (`e050f0adaa84cd6ac2fafd0b4996b0e39082308130f51656d5fa6285ba22e875`), khatmine `package.json` (`2d49cc6191d11810325ae0b657806c0cf52c32a652ad20c05a9f7b09aba4ece9`), and `khatmine-nextjs.zip` (245 MB; `b0d848af3e7329475d1cf84aa278b222fd485e5c53b40b6e615b7bd64758bf59`).
- Full restore was attempted but slow and terminated at Owner's explicit instruction to skip it. **Do not claim full restore or all-file verification passed.** Two largest ZIPs are 5.38 GB canoPi archive and 999 MB Sketchbook archive; these were not yet restored/hashed against source.
- Source inventory included 4 Git repos (3 clean, 1 dirty with 3 modified + 1 untracked file). Remote snapshot metadata confirms `.git` data included; full restore verification remains outstanding.

## 4. Deterministic Scheduler Architecture (Zero LLM)

### VM 111 (Systemd User Timer - Every 60 Minutes)
- **Service:** `/home/agentops/.config/systemd/user/duplicacy-vm111.service`
- **Timer:** `/home/agentops/.config/systemd/user/duplicacy-vm111.timer`
  - Verified active/enabled 2026-10-25 with `OnCalendar=hourly`, `Persistent=true`; real timer-triggered job fired 12:00 WIB, exited 0, and published `vm111-prod` revision 2. The run took 5m34s, transferred 153,579K, systemd peak memory 966.7 MB.
  - `bash -n` and `systemd-analyze verify` passed after runner hardening. Keep runner's bounded retry/fail-closed source and fresh-revision checks.
- **Runner Script:** `/home/agentops/scripts/backup_vm111_prod.sh`
- **Guards:** `flock` on `/home/agentops/scratch/backup_vm111.lock`, preflight check verifying config existence and token path presence, automated SQLite online backup with integrity checks, bounded retry loop (3 attempts), and automated remote revision increment verification.

### WSL PC (Windows Task Scheduler - NOT YET VERIFIED)
- Intended task name `DuplicacyWSLBackup`, every 5 hours, action `wsl.exe -u user_06 -- /home/user_06/scripts/backup_wsl_prod.sh`.
- Last live inspection showed task was actually **daily and Interactive only**, with `LastTaskResult=267011`; do not claim 5-hour automation until verified.
- Owner reports export `D:\WSL\Rollback\Ubuntu-before-move.tar` completed at 2026-10-25 11:51:27 (exit 0, 23,025,428,480 bytes / 21.44 GiB). Do not export again. Checksum/integrity not independently verified.
- SSH banner began timing out after Windows `wsl.exe --export`; correlation only, cause unproven. Do not restart, shutdown, export, or move through the WSL SSH session. Host ping/TCP 2222 are reachable; SSH banner stalls; Windows 22/5985 unavailable from VM.
- Migration not verified or performed. Require independent Windows control, verified rollback TAR, and idle WSL before move.

## 5. WSL migration safety and observed state (2026-10-25)
- Host audit: WSL 3.0.3.0, Ubuntu WSL2, VHDX on C: (41.15 GB); C: 13.6 GB free; D: NTFS, 1.51 TB free. `wsl --manage Ubuntu --move <path>` is supported.
- Owner reports `D:\WSL\Rollback\Ubuntu-before-move.tar` export completed at 2026-10-25 11:51:27, exit 0, size 23,025,428,480 bytes (21.44 GiB). This is Owner-provided evidence only; archive checksum/integrity and stable-size verification remain outstanding. Never repeat export without explicit request; preserve TAR.
- Duplicacy `wsl-projects` revision 1 exists; source runner exited 0: 10,419 files, 8,124 MB, 1:00:13, peak RSS 412,688 KB, cache 2.5 MB. Five sample files including `khatmine-nextjs.zip` (245 MB) restored and SHA256 matched. Owner directed skipping full restore; do not claim full-snapshot restore validation. Largest 5.38 GB and 999 MB ZIPs remain unverified by restore/hash.
- A Windows Task Scheduler action invoked `wsl.exe --export`; SSH stopped responding around that operation. This correlation does not establish cause. Current evidence: host ping and TCP 2222 reachable, but SSH banner exchange times out; Windows ports 22/5985 time out from VM. Do not restart/shutdown/export/move via WSL SSH; never retry Windows operations just because SSH disconnected.
- Before any operation that can stop WSL, require an independent Windows-host control mechanism under the Windows user owning the distro registration, with command, timestamps, exit code, output, and recovery state persisted to D:. Verify the task result and artifacts after WSL returns. `0x00041301` means task is still running, not success.
- Migration to `D:\WSL\Ubuntu` has not been verified/performed. Require stable TAR, SHA256, archive integrity, adequate D: space, no active backup/work, a source inventory, independently controlled move, and tested rollback path. Use supported `wsl.exe --manage Ubuntu --move D:\WSL\Ubuntu`; never `wsl --unregister` or manually delete VHDX. Stop before move if control or rollback is unverified.
- Compare before/after: `wsl --list --verbose`, actual VHDX path, C:/D: free space, default Linux user, projects including hidden/WIP/Git/ZIP hashes, Duplicacy/filter/token operation (never read token contents), SSH service and portproxy. After move run incremental backup and sample restore.
- TAR recovery uses `wsl.exe --import <TemporaryDistroName> <D:\WSL\RecoveryLocation> D:\WSL\Rollback\Ubuntu-before-move.tar`; do not change default or overwrite Ubuntu. Preserve TAR after migration.
- Windows OpenSSH port 22 is not reachable from VM. Installing/configuring Windows OpenSSH and a firewall rule restricted to VM111/trusted subnet requires Windows elevation. Do not claim independent Windows control until tested end-to-end.
