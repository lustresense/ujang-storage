# Full-directory backup publishing

Use when the owner explicitly asks to publish a whole application/home directory to a new private-repository branch, including a database but excluding caches and credentials.

1. Restate scope once and proceed; do not reconfirm inclusions the owner explicitly authorized. Verify target repo privacy/access and create a new branch from its remote default branch.
2. Inventory recursively by exact paths, sizes, and categories. Define exclusions by actual directory/path, not substring: `cache` inside a Cargo registry archive path is not automatically a cache directory to exclude. Preserve requested databases.
3. Scan every config and backup config, `.env*`, auth/token/credential/cookie/private-key files, request dumps; never print secret values. Exclude secret-bearing configs recursively. If a mixed-content config is necessary, sanitize only in an isolated staging copy and verify no values remain.
4. Do not `git add -A` before exclusions. Audit staged names for cache directories, config backups, credential files, request dumps, nested `.git` metadata. Route every >100 MB blob to Git LFS; ensure Git hooks can find the temporary Git LFS executable. Check repository LFS limits/quota when available.
5. Stage from an isolated copy; never modify the live source. For SQLite, use online backup and run `PRAGMA quick_check`; exclude WAL/SHM and stale DB backups unless requested.
6. Commit with an honest operator identity. Push only the authorized new branch, wait for LFS and Git push completion, then compare remote branch SHA with local commit SHA. Report exact branch, included/excluded scope, and large-file warnings.

A private repository does not override the explicit credential-exclusion rule. Conversely, do not repeatedly block a clear, explicit backup request. A database can include credentials pasted into chat: warn once, then honor the owner's explicit inclusion decision.
