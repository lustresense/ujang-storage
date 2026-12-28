---
name: wsl-ssh-project-inspection
description: Inspect project source on Owner's WSL PC via SSH from VM.
version: 1.0
author: Ujang
---

# WSL/SSH Project Inspection

## WHEN TO USE
Any read-only inspection (audit, status check, structure review) of project source that lives on the Owner's WSL PC, executed from VM 111. Also when the Owner names a project ambiguously ("kanopi", "yang v0.3", "yang build").

## SSH PREFLIGHT
Canonical one-way command (VM 10.252.173.70 → Windows 10.252.173.211:2222 → WSL, user `user_06`):

```
ssh -i ~/.ssh/id_ed25519_ujang_wsl -o BatchMode=yes -o IdentitiesOnly=yes \
    -o StrictHostKeyChecking=yes -o ConnectTimeout=8 -p 2222 user_06@10.252.173.211 'COMMAND'
```

Always batch the full preflight in ONE ssh call: `ls -la <path>`, `test -d <path>/.git && echo HAS || echo NO .git`, `git log --oneline -5`, `git status --short --branch`, `git remote -v`. Read-only only.

## WSL ACCESS FAILURE: OWNER-MANDATED POWERSHELL FALLBACK

If WSL SSH fails or hangs, Ujang personally checks Windows via PowerShell immediately; do not delegate this diagnosis or recovery to a worker. Use the existing `pa-windows` SSH alias with `BatchMode=yes`, `ConnectTimeout=8`, and a bounded `timeout`; Windows user is `user 06`, distinct from WSL `user_06`. Check `wsl.exe --list --verbose`, `netsh interface portproxy show v4tov4`, and, when relevant, `Test-NetConnection <observed-target-IP> -Port 22`; invoke `wsl.exe -d Ubuntu -u user_06 -- <command>` with an independent timeout to test execution inside WSL. Respect the Windows SSH default shell when quoting PowerShell commands; avoid exposing secrets. Distinguish TCP success from an SSH banner and from successful WSL execution. Record raw outputs, timestamps and exit codes; do not assert a root cause without evidence. Once access is restored, delegate project work as appropriate.

Before any action risking SSH, firewall, portproxy, WSL lifecycle, or connector access, load `remote-access-safety`, inventory active access, verify independent recovery, snapshot state, prepare rollback, and obtain Owner's explicit approval where required. Never automatically restart WSL, SSHD, Windows, networking, or global connector.

## PITFALLS

1. **One project ≠ one folder.** Extracted zip bundles create a wrapper folder with the same name nested inside, often EMPTY. Never judge by folder name — find the real project by locating `.git` (e.g. `find <path> -maxdepth 3 -name .git -type d`). A folder named `X-build-<sha>` may contain the full dev repo, not just build output.
2. **`git status` fatal → not a repo, period.** Do not treat a folder with source files as a Git repo; never `git init`/clone to "fix" it (Khatmine case: no `.git` at all).
3. **`git remote -v` reveals provenance.** A remote path like `D:/dadang/Codes/...` (a Windows local path, no host) means the repo was authored on another PC and copied over — there is NO pushable upstream. Do not propose push/PR workflows for such repos without asking.
4. **Dirty-tree report:** count and categorize modified files before suggesting commits; Owner decides commit strategy.
5. **Big artifacts live next to repos** (multi-GB zip, Zone.Identifier files from Windows downloads). Note them, never delete without explicit permission.

## OWNER'S NAMING VOCABULARY (durable — he gets angry when confused)
- **"kanopi"/"canopi" project** = the canoPi desktop source on WSL (`~/projects/canoPi-desktop-source-v0.3/canopi-release-build-8fa721e/`), a Tauri + Vite desktop app, branch `dev`. It is **NOT** the CanoPi MCP kanban tool. When he says "kanopi project", never open `mcp__canopi__*` tools first — confirm via SSH paths instead.
- "yang v0.3" / "yang build" in that context = the SAME repo; the wrapper vs inner folder of one zip extract. See references/wsl-projects.md for the current project inventory and paths.

## REPORT SHAPE
Terse, Indonesian, bukti/dugaan/blokir dipisah. Paths + raw command output for repo status. Full inventory: references/wsl-projects.md.
