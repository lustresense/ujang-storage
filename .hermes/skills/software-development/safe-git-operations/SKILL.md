---
name: safe-git-operations
description: "Use for commits, pushes, and branch imports."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [git, push, commit, branch, remote, security]
    related_skills: [github-pr-workflow, github-repo-management, github-auth]
---

# Safe Git Operations

Use for direct Git operations where the user asks to push, commit, create a branch, or import a working directory into a remote repository. This skill complements the PR lifecycle and repository-management skills; it focuses on executing the requested ref update safely and autonomously.

## Operating rules

1. **Honor explicit authorization.** If the user explicitly says “push” and the target repo/branch and scope are clear from the current conversation, execute that scope. Do not ask the user to reconfirm the same push, offer unnecessary alternatives, or stop after narrating a plan. Clarify only a material ambiguity that cannot be resolved from repo state or conversation.
2. **Inspect actual state before writes.** Confirm the source path is a Git repo (or deliberately plan an import), current branch/HEAD, dirty and staged changes, upstream/remotes, target repo visibility/default branch, current target ref, and ancestry. Never infer these from prior summaries alone.
3. **Preserve unrelated work.** Do not reset, clean, stash, amend, rebase, or rewrite history unless explicitly authorized. Stage only the agreed paths; if the user explicitly chose all dirty tracked files, use a tracked-only stage operation and separately account for untracked files. Review staged paths/stat and scan for credentials before committing.
4. **Protect target history.** Use normal non-force pushes. Before pushing, recheck the remote ref against the inspected value. If it moved unexpectedly, stop and diagnose instead of overwriting. Creating a new branch from a named base means preserve that base as parent; import the requested source on top. Preserve remote-only files, and inspect path collisions rather than silently replacing or deleting them.
5. **Keep credentials ephemeral.** Never print or place tokens in command arguments, URLs, logs, Git config, or persistent credential stores. Use the supported authenticated Git method with credential helpers disabled for the one command and ephemeral askpass/in-memory input where needed. Check the relevant credential-store state remains unchanged.
6. **Handle approval gates as UI work, not a conversational loop.** If a tool requires explicit approval, invoke the normal approval-capable tool path so the user receives the prompt, then continue after approval. Do not claim “blocked” while a supported approval flow remains available; do not evade a refusal by disguising the same command. If the tool genuinely cannot surface approval, report that exact limitation once and wait.
7. **Verify completion from the remote.** Read back the target branch SHA and compare it to the pushed commit. For imported trees, verify parent/base, changed-file count, preserved remote-only paths, and excluded secret/generated paths. Report only verified results and clearly separate commit-created, push-attempted, pushed, and remotely verified.
8. **Be concise.** Avoid progress narration and repeated approval questions. Report the target ref, result SHA, scope/count, exclusions, and any actual blocker.

## WSL source projects

For code on the user's WSL machine, perform Git operations on WSL via the configured VM-to-WSL SSH route; do not create a shadow checkout on the VM. See `references/wsl-git-push.md` for the verified remote execution and zero-persistence authentication pattern. Never copy local `.env` secrets or private keys.

## Related guidance

- `github-pr-workflow` covers PR lifecycle and CI; `github-repo-management` covers clone/create/fork. Use this skill for direct push/import safety and user-authorized autonomy.
- `references/wsl-git-push.md` records the WSL-specific execution pattern and safety checks.
