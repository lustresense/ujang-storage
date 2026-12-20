# Duplicacy Filters & Runtime Pitfalls (VM111 & WSL)

## 1. Deep / Nested Directory Filter Syntax
In Duplicacy, wildcard patterns without leading/trailing path anchors match from the repository root:
- `-node_modules/` only matches `node_modules` directly in repository root. It does NOT match nested directories like `projects/khatmine/node_modules/`.
- Wildcard solution: `-*/node_modules/*`
- Regular expression solution (recommended for precision):
  ```text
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
- Always validate filters before backup: `duplicacy backup -enum-only`.

## 2. Snapshot Upload Lifecycle & Revision Invalidation
Duplicacy writes chunk data first, then commits the snapshot revision metadata file (`snapshots/<snapshot-id>/<revision>`) at the very end:
- If a backup process is killed or interrupted mid-stream, chunks exist in `chunks/`, but `duplicacy list` reports `0 revisions` and restore fails with `Snapshot <id> at revision <rev> does not exist`.
- Never trust the text output `Backup for ... completed` until confirmed by `duplicacy list` against remote storage.

## 3. Cross-UID Permissions on Restore
Restoring files backed up on one host (e.g. `user_06` UID 1000 on WSL) into a different user environment (e.g. `agentops` UID 1004 on VM111) causes non-root `lchown` errors (Exit status 100):
```text
Failed to change uid or gid: lchown ...: operation not permitted
```
Always specify `-ignore-owner` during restore:
```bash
duplicacy restore -r <revision> -ignore-owner -overwrite -stats
```

## 4. Consistent SQLite Database Online Snapshots
Backing up active SQLite databases (`state.db`, `data.sqlite`) using file copies risks corrupted snapshots due to active WAL journals.
Use Python's built-in `sqlite3` Online Backup API:
```python
import sqlite3
src = sqlite3.connect("file:/path/to/source.db?mode=ro", uri=True)
dst = sqlite3.connect("/path/to/snapshot.sqlite")
with dst:
    src.backup(dst, pages=1000)
dst.close()
src.close()

# Verify integrity
conn = sqlite3.connect("/path/to/snapshot.sqlite")
res = conn.execute("PRAGMA integrity_check").fetchone()[0]
conn.close()
assert res == "ok"
```
