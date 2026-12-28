# Remote Publishing: Cross-Host GitHub Workflow

Use when the source checkout is on WSL or another machine and the current agent has GitHub authorization on a separate host.

## Preflight

- Inspect source repo root, branch, HEAD, upstream URL, staged/unstaged/untracked state, and commit ancestry.
- Inspect requested GitHub repository metadata, default branch, target branch existence/SHA, and `git ls-remote` refs. GitHub API access alone does not prove Git push auth from the source host.
- If local `origin` points to an unrelated local/Windows path, leave config unchanged; use the requested GitHub URL explicitly for this push.
- If source folder is not a Git checkout, do not `git init` or overwrite it. Clone the target repository to a separate temporary path, branch from its current default ref, and import only the approved source paths.

## Secret-safe auth from a remote host

A global credential helper can persist a token even when a one-off push is intended. Inspect helper configuration by name/path only. Use a transient askpass helper from `/dev/shm` on the executing host, disable all credential helpers for the single Git invocation, and avoid printing or putting the token in process arguments/logs.

For a VM driving WSL over SSH, do not assume env vars are forwarded. A proven safe design is to keep token acquisition on the VM, stream the value over SSH stdin to a remote shell script, create/use/delete the tmpfs askpass file within that one remote process. Never place token in the remote command string, shell history, repo file, or report. Capture a checksum of any existing credential-store file before and after; confirm unchanged and confirm temp askpass removed. Do not use a persistent store-based `gh auth` setup in the remote source account for this operation.

## Selecting and importing source files

- Stage explicit paths. `git add -u` is appropriate only after the user explicitly authorized all modified tracked files and there are no untracked files.
- For a directory import, exclude `.git`, `.env.local`, other secret `.env*` files except examples, dependency folders (`node_modules`), generated builds (`dist`, `.astro`, framework caches), logs, request/session dumps, and local editor/AI scratch configuration unless explicitly requested.
- Preserve files already on the destination branch. For collisions, compare content before replacement. Do not delete or replace unrelated destination project directories to make the imported source look identical.
- Run secret-pattern scans on the proposed staged diff, printing path/line evidence only, never matched credential values. Review staged names, diff summary, and full diff before committing.

## History and verification

- Recheck target ref immediately before pushing. Proceed only if the push is a fast-forward/new branch from the branch base the user approved.
- Never force push, amend, rebase, or silently overwrite a branch. Stop if the target branch appears or advances after preflight.
- After push, fetch/read the remote ref and compare the exact commit SHA. For a new import branch, verify its parent/base, expected file paths, excluded path patterns, and preservation of preexisting destination files.
- Report repository URL, branch, commit SHA, number/type of imported files, exclusions, credential-store checksum comparison, and tests actually run. Pushing code does not mean it builds or runs.

## Worked environment lessons (generalized)

- A WSL checkout may have an `origin` that points to a Windows path while GitHub remote repository exists separately. Do not retarget `origin` as a side effect; use explicit remote URL.
- Adjacent source folders may not be Git repositories. Verify `.git` and `git rev-parse`; do not infer Git metadata from files being present.
- A private target repository may contain unrelated app folders or committed dependency trees. Importing a separate source project into its new branch must preserve those existing files, not mirror/delete them.
