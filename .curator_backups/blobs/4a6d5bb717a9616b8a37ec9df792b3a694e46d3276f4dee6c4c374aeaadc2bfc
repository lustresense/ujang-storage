---
name: dataset-consolidation-migration
description: Use when migrating datasets across Windows and WSL.
version: 1.0.0
---

# Dataset Consolidation and Migration

Use for multi-dataset migration tasks combining raw media, annotations, derived features, and training archives across Windows/WSL. Deliver a validated, documented canonical vault and portable package. Never treat model weights, code, builds, or run evidence as datasets by default.

## Safety boundary
- Migration does not authorize deletion. Preserve all source paths until the Owner explicitly approves a path-by-path cleanup list.
- Do not overwrite or mutate source data. Inventory first; stage in a new vault.
- Do not launch training or download data unless requested.
- Keep private datasets local unless license and intended distribution are verified.
- Distinguish planned, running, completed, verified, accepted, blocked. Process exit or partial archive size is not completion evidence.

## Phase 0 — plan and checkpoints
1. Identify canonical PC data roots and WSL project roots. Inspect Windows drives via approved Windows SSH/PowerShell and WSL via explicit SSH; do not search VM home as proxy for PC.
2. Write a plan MD before moving data. Include architecture, scope, exclusions, risks, approval boundary, and per-phase checkboxes.
3. Update the same plan in place after each verified milestone. After compaction, reopen it and resume unchecked items; do not rerun completed phases blindly.
4. Keep machine-readable inventory/catalog beside plan; keep canonical vault on data host.

## Phase A — inventory and provenance
1. Enumerate files under approved roots: absolute path, byte size, mtime, SHA-256. Record errors and exclude/flag temp files.
2. List archive members without extraction: path, format, count, top-level layout, uncompressed sizes if available, readability/errors.
3. Classify: raw source, annotation/label, landmark, derived feature, training-ready data, model weight, run artifact, code/build, evidence, temporary/partial, unknown.
4. Detect duplicates by SHA-256, not name. Record all source paths. Similar names do not prove semantic equivalence.
5. Reconcile manifests, split definitions, dataset IDs, source URLs, licenses, and actual files. Mark partial slices, absent media, ambiguous provenance, unresolved licensing.
6. Produce `files.csv` (path/size/hash/class), catalog, extraction mapping, license/provenance record, cleanup-candidate draft. Phase A completes only when inputs are classified or explicitly unknown.

## Phase B — canonical vault
1. Create a new vault with stable dataset IDs and folders: `datasets/<id>/{raw,annotations,landmarks,derived}`, `manifests/`, `provenance/`, `packages/`.
2. Map one canonical vault target per artifact. Exact duplicate sources may map to one canonical vault copy; retain originals.
3. Hardlinks only after testing filesystem support and explaining implications. They are same-inode aliases: writes through either path mutate both. Prefer read-only use; use physical copies where sources may be edited or portability is needed. Final archive must contain independent file bytes.
4. Copy/extract into staging without changing train/val/test membership. Reject archive path traversal and escaping symlinks. Record archive-to-output map, tool/version, exceptions.
5. Verify staged hashes against source. For hardlinks, verify inode and size, stating this proves aliasing, not independent copy. Validate extracted manifests/media samples. Never claim physical shrink from hardlinks alone.
6. Keep weights, code, node_modules, builds, logs, unrelated sandbox/evidence outside `datasets/` unless explicitly included.

## Phase C — package and acceptance
1. Prefer portable lossless format available on data host. If planned codec absent, inspect installed alternatives, select available format (e.g. tar.xz), and record deviation; do not install system packages without approval.
2. Exclude output package itself from archive input. Exclude machine-local temp files and old package copies.
3. Make in-progress output explicit (temporary name or live process/log). Size is progress, not success.
4. Verify archive integrity, expected file/member counts, hashes, included/omitted paths.
5. Re-extract completed package into fresh temporary directory and rerun manifest/hash checks. Validate key schemas, media readability, labels, split disjointness where feasible.
6. Acceptance requires package, sidecar SHA-256, fresh re-extraction verification, included/excluded/unknown list, license status, logical/physical size distinction.

## Phase D — cutover and cleanup
1. Change training paths only if requested; run targeted loader checks, not full training by default.
2. Preserve originals through agreed retention window. Do not delete partial archives or old sandboxes based on names alone.
3. Present candidates as exact paths with reason, bytes, canonical replacement, duplicate proof, restore evidence. Delete/move only after explicit approval.
4. After approved cleanup, verify canonical package extraction, update plan/report, report actual freed space.

## Long-running Windows/WSL operations
- Run large hashing/extraction/compression as one tracked background job with persistent logs. Before retry after timeout, inspect process, log, output size; do not launch duplicate jobs blindly.
- Send scripts over SSH stdin (`cat > file`) or bounded base64, not huge command arguments or nested quote-heavy one-liners.
- SSH may disconnect while jobs continue. Reconnect and inspect same job/output; session end proves neither success nor failure.
- `du` can count hardlink aliases as logical bytes; use inode-aware totals or filesystem allocation/free-space for physical usage.

## Communication and final report
- Report verified milestones and next concrete action only. Do not send internal notes such as “retrieve result now” as user-facing content.
- When asked to deliver a plan/report, attach or paste the actual document, not only its path.
- Final report: target tree, categories/paths, format and size, logical vs physical storage, verification commands/results, missing/partial/license risks, and a separate “cleanup candidates — not deleted, awaiting approval” list.
- Be concise and use Indonesian when Owner does. Acknowledge corrections briefly, then do the work.

## Supporting references
- `references/windows-wsl-large-dataset-migration.md`: operational patterns and pitfalls for inventories, archive listings, hardlinks, verification, and reporting.
