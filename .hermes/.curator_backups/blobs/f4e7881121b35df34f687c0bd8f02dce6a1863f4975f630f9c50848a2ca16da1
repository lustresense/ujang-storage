# Workload Feasibility, SQLite Online Backup, and Encryption Audit

## 1. Representative Workload Feasibility Test (Oct 24, 2026)

- **Source:** `/home/user_06/scratch/rep_workload_wsl` (41 real files from `fovene-moments-astro`, 826 KB, excluding `node_modules`, `.astro`, `dist`, `.git`).
- **Snapshot ID:** `test-wsl-workload` (Revision 1) on `gcd://PA BACKUP/WSL`.
- **Backup Metrics (WSL):**
  - Files processed: 41 files (826 KB).
  - Chunks generated: 4 chunks (832 KB chunked, 343 KB uploaded, ~60% compression).
  - Peak RSS RAM: 98.4 MB (98,448 kB).
  - Wall-clock time: 26.9s (runtime 23s, 1 upload thread).
- **Cross-Host Restore (VM 111):**
  - Restored to isolated directory: `/home/agentops/scratch/restore_workload_VM111_uY2HAI`.
  - Command: `duplicacy restore -r 1 -ignore-owner -overwrite -stats`
  - Restored files: 41 files, 827 KB, in 11s (Peak RSS: 62.8 MB, exit code: 0).
- **Integrity Verification (Bit-for-Bit SHA256 Match):**
  - `package.json`: `168b2fa39b67bc733722af4593786525ca0f3d3337b5812e5e0639087ab90e77`
  - `README.md`: `57e08b150a8d165b08e0967db06004af2106cbb6eaf6551c23c087508d00be79`
  - `PRD.md`: `d9db6ecfdc5f0ffd7063c177d9c70ebc87f641964fe108700af0ab43b0d0a098`

## 2. Consistent SQLite Online Backup (VM 111)

Active databases (`state.db` ~272 MB, `data.sqlite` ~45 MB) cannot be simply copied with `cp` due to active WAL files (`-wal` / `-shm`) and concurrent write risks.

### Verified Scriptless Online Backup Method (Python 3 stdlib):
```python
import sqlite3

def snapshot_sqlite(src_path, dst_path, pages=1000):
    src = sqlite3.connect(f"file:{src_path}?mode=ro", uri=True)
    dst = sqlite3.connect(dst_path)
    with dst:
        src.backup(dst, pages=pages)
    dst.close()
    src.close()
    
    # Verify integrity of snapshot without inspecting rows
    check = sqlite3.connect(dst_path)
    res = check.execute("PRAGMA integrity_check").fetchone()[0]
    check.close()
    assert res == "ok", f"Integrity check failed: {res}"
```
- **Performance:** Takes < 1.0 second for 272 MB database on local SSD.
- **Safety:** Completely non-locking, zero row reads, incorporates WAL cleanly, `PRAGMA integrity_check` verified `ok`.

## 3. Storage Security Blocker: Unencrypted Cloud Storage

Both Google Drive storages was initialized **without `-e` (password encryption)**:
- `gcd://PA BACKUP/VM111`
- `gcd://PA BACKUP/WSL`

### Danger:
Uploading production databases (`state.db`, `data.sqlite`) and local environment files (`.env.local`) to an unencrypted storage directly exposes credentials (API keys, OAuth tokens, JWT secrets, database connection strings) in plaintext inside Google Drive.

### Recommended Production Rules:
1. Production backup of databases and secrets must NEVER go to unencrypted storage.
2. Either re-initialize storage with Duplicacy password encryption (`-e`), or encrypt database dumps via client-side tool (GPG/Age) before passing to Duplicacy.
3. Keep `.env` and `.env.local` strictly in `.duplicacy/filters` exclude list until encrypted storage is available.
