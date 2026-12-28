---
name: safe-git-publishing
description: Use when pushing project changes to Git remotes.
version: 1.0.0
metadata:
  hermes:
    tags: [git, github, publishing, remote, security]
---

# Safe Git Publishing

Use for user-authorized commits and pushes, especially when a working tree is dirty, the checkout is on another host, the Git remote is misconfigured, or multiple projects/branches are involved.

## Operating sequence

1. **Parse authorization precisely.** Record project/repository, branch/ref, which changes to include, whether commit is authorized, and whether multiple repositories are involved. Never infer that “push my files” means stage every untracked, ignored, generated, or secret file.
2. **Preflight each source independently.** Verify repository root, branch, HEAD, upstream/remote URL, staged/unstaged/untracked counts, commit ancestry vs target ref, and whether the target branch already exists. For a non-repo source, do not `git init` or overwrite another checkout; create an isolated import checkout from the target remote branch.
3. **Freeze scope before mutation.** Enumerate exact paths to stage and exclusions (`.env*` except safe examples, credentials, session dumps, logs, caches, dependency trees, build output). If broad worktree changes are intended, show counts/categories and inspect the complete source diff for secrets before staging. Preserve preexisting destination-only paths when importing another project.
4. **Protect existing history.** Confirm target ref has not advanced since preflight. Push only a new commit or fast-forward; never force-push, amend, rebase, or overwrite destination history unless separately authorized. Do not change a configured remote as a shortcut if it points elsewhere; use an explicit URL unless remote repair is explicitly requested.
5. **Commit transparently.** Stage only approved paths (for an explicitly authorized full tracked worktree, `git add -u` may be appropriate after confirming zero untracked files). Inspect staged names, diff, and secret scan before commit. Use configured author identity; never impersonate the account owner or silently modify global identity.
6. **Use ephemeral GitHub auth on shared/remote hosts.** Prefer in-memory/zero-persistence auth; disable credential helpers for that one command and verify any preexisting credential-store checksum is unchanged. Never pass tokens in command arguments, logs, or reports. See `references/remote-publishing.md` for safe remote-auth and source-import details.
7. **Verify publication.** Read back the remote branch SHA and compare with the pushed commit. For imported projects, verify branch base, expected source paths, exclusions, and preserved remote-only files. Report branch/URL and exactly what was not tested; a successful push is not a test/build result.

## Multi-project and delegation discipline

- Treat each project as an independent source of truth; adjacent directories are not necessarily Git repositories or related checkouts.
- Before delegating, establish authoritative host/path, files, authorized side effects, acceptance checks, and credential handling.
- A shared checkout gets one implementation worker. Do not launch duplicate/replacement/no-op workers or ask workers to manage each other. Parent controls delegation directly and independently verifies final diff/ref.
- A single task uses `delegate_task(goal=..., context=...)`; batch mode is only for at least two independent tasks.

## Pitfalls

- A configured `origin` may be a local Windows path, not the requested GitHub remote. Do not change it implicitly.
- A non-repository source folder can contain valid files but no trustworthy branch/history; import via a fresh remote-based branch, not `git init`.
- GitHub API authentication proves access, not that a push from another host is safe or authenticated.
- Large dirty diffs may contain meaningful preexisting work. Publish them only after explicit user scope selection and staged secret/generated-file review.
- If a remote branch is created/advanced after preflight, stop and re-check ancestry. Ask before resolving conflicts that could discard or rewrite history.

## Overlap

Complements `github-pr-workflow` and `github-repo-management`: use those for PR lifecycle and repository administration; use this skill for safe commit/push of dirty or cross-host source trees.
