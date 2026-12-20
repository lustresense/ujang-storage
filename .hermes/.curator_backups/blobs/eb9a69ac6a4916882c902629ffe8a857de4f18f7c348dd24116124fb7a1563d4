# Duplicacy Pilot Runtime Reconciliation (VM 111 & WSL)

## Verified Pilot Facts (Oct 24, 2026)

### 1. Storage Storages & URLs
- VM 111: `gcd://PA BACKUP/VM111`
  - Snapshot ID: `pilot-vm111` (Revision 1)
  - Backup: 1 file, 66 bytes, 4 chunks, 285 bytes uploaded, elapsed 29.9s, peak RSS 94.5 MB.
  - Restore: 100% byte identical, elapsed 17.6s, peak RSS 43.6 MB.
- WSL: `gcd://PA BACKUP/WSL`
  - Snapshot ID: `pilot-wsl` (Revision 1)
  - Backup: 1 file (`dummy_wsl.txt`), 49 bytes, 4 chunks, 261 bytes uploaded.
  - Source SHA256: `ad3a6704d040aedf227ffb8f325f2dae569c3df1f032de3c870efbffee279b35`
  - Cross-host Restore to VM 111: Restored 49 bytes, elapsed 5.06s, peak RSS 60.7 MB, SHA256 matches 100%.

### 2. The "Missing Revision 1" Pitfall Explained
- **Symptom:** Duplicacy logs `Backup for ... at revision 1 completed` and chunks are visible in Google Drive (`chunks/`), but `duplicacy list` or `restore` on another host reports `Snapshot ... at revision 1 does not exist`.
- **Mechanism:** In Duplicacy, data chunks are uploaded to `chunks/` during the backup phase. The snapshot descriptor file (`snapshots/<snapshot_id>/<revision>`) is committed in the final step. If the connection drops or the process terminates right after chunks are processed, the snapshot revision file never reaches Google Drive.
- **Verification:** Always run `duplicacy list` and verify the revision number is explicitly returned by the remote storage before recording the backup as successful.

### 3. Non-Root Cross-Host Restore Pitfall
- When restoring files backed up by another Linux user (`user_06` uid 1000) onto VM 111 (`agentops` uid 1004), Duplicacy attempts `lchown` and exits with code 100 (`operation not permitted`).
- **Fix:** Always add `-ignore-owner` to restore commands across machines.
