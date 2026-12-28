# Development vs. Public Repository Separation Workflow

Verified in practice during canoPi repository reorganization (2026-10-28).

## Problem & Pattern
An active project repository contains dirty development history, internal notes, plans, research, and unfinished experiments that should not be published or wiped out. The user wants a clean, professional public repository (`<org>/<repo>`), while preserving the entire development history in a private repository (`<org>/<repo>-dev`).

## Core Rules

1. **Backup First (Non-Negotiable):**
   - Push all branches, tags, and commits to the private repository (`<repo>-dev`) before mutating any public repository refs.
   - Create a local verified Git bundle (`git bundle create backup.bundle --all` and `git bundle verify backup.bundle`).
   - Validate remote tree blob count matches local tree 1:1 via GitHub API before proceeding.

2. **Single Source of Truth (SSOT):**
   - The development repository remains the single source of truth where active work, coding, testing, and branch management take place.
   - Never maintain two parallel source trees manually. Code changes are never written directly in the public checkout.

3. **Committed-Source Allowlist Exporter:**
   - Public source is generated via an automated exporter script reading from a clean, named development commit (`f2353de...`) via Git object tree (`git ls-tree` / `git show`), NOT from dirty mutable worktree files.
   - All paths are governed by a strict allowlist (`config/publication-manifest.json`). Exclude `.git`, `.github` internal workflows, `.hermes`, internal plans/reports, `.env*`, credentials, session stores, and build artifacts.
   - The destination is placed in an ignored subfolder (`publish/<repo>/`) with its own independent `.git` directory (never tracked as a gitlink or submodule in the parent).
   - Generates deterministic source provenance (`SOURCE-MANIFEST.json`) containing dev commit SHA, export policy SHA256, and per-file SHA256 hashes and executable file modes.

4. **Document in `RELEASE.md`:**
   - Maintain a `RELEASE.md` in the development root detailing:
     - Exact dev and public remote URLs, branches, and commit SHAs.
     - 1:1 mapping of development inputs to public outputs.
     - Full tree inventory of exported files.
     - Local verification steps (`npm ci`, `npm test`, `npm run build` inside the exported checkout).
     - Recovery and rollback procedures.

5. **Atomic Public Publication:**
   - Initialize clean root commit in `publish/<repo>/`.
   - Run full test suite and build directly inside the exported checkout.
   - Push clean `main` to the public repository.
   - Set `main` as the default branch on GitHub (`gh api repos/<org>/<repo> -X PATCH -f default_branch=main`).
   - Delete old public branches (`dev`, `master`, checkpoints) ONLY AFTER the private backup and new public `main` are remotely verified.
