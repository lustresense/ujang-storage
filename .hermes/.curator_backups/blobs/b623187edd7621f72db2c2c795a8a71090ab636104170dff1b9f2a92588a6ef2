# Git Bundle Snapshot & Verification Procedure

Use when creating local snapshots, offline backups, or pre-migration bundles of a branch/commit on a local or remote (WSL) host.

## Rules & Commands

1. **Clean Worktree & Active Workers**:
   - Ensure all subagents/workers are stopped or reconciled before creating a snapshot.
   - Inspect `git status -s` to ensure the worktree is in the intended state (committed or clean).
   - Only a single orchestrator should hold the Git index and make snapshot commits.

2. **Explicit Ref Names in Bundle Creation**:
   - `git bundle create <bundle-path> <rev-list-args>` requires explicit named refs (branch or tag name), NOT bare SHA ranges like `shaA..shaB`.
   - Incremental bundle syntax:
     ```bash
     git bundle create <path>/snapshot-incremental.bundle <branch-or-tag> ^<base-sha-or-tag>
     ```
     *Pitfall*: Passing `shaA..shaB` without a ref name causes `fatal: Refusing to create empty bundle.`
   - Full bundle syntax:
     ```bash
     git bundle create <path>/snapshot-full.bundle <branch-or-tag>
     ```

3. **Mandatory Verification**:
   - Always run `git bundle verify` immediately after creation:
     ```bash
     git bundle verify <path>/snapshot-incremental.bundle
     git bundle verify <path>/snapshot-full.bundle
     ```
   - Assert exit code 0 and stdout reports `is okay`.

4. **Evidence Manifest Pairing**:
   - Always pair the bundle with an updated `EVIDENCE_MANIFEST.json` referencing the exact commit SHA, timestamp, quality gate pass rates, and sha256 checksums of test reports/telemetry/video files.
   - Do not claim prior turn artifacts prove a new commit SHA.

5. **Remote Backup Check**:
   - When external snapshot tools (e.g. Duplicacy) run on cron, check `duplicacy list` to report the actual latest remote revision and whether it captures the newly generated bundle.
   - Never claim remote backup is complete if the remote revision timestamp predates the bundle creation.
