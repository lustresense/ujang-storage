# Push over SSH hop — python-stdin driver (verified 2026-10-21)

Scenario: orchestrator VM holds a valid `gh` token; target repo lives on a remote
host reached via `ssh -i KEY -p 2222 user@host` and must be pushed there without the
token appearing in argv, logs, or any file outside tmpfs.

## Why not the usual idioms

- `printf '<b64>' | base64 -d | sh`-style payloads: rejected by the approval layer
  ("pipe decoded content to shell (possible command obfuscation)") → exits 1/127/126.
- Token in argv / `-c http.extraHeader="Authorization: Basic ..."`: visible in the
  remote command string; fine for local read-only calls, not for cross-host push.

## Proven driver

Python heredoc on the orchestrator; token enters on Python's stdin, script travels to
the remote on SSH stdin, remote script reads the token from its own stdin:

```bash
python3 - <<'PY'
import subprocess, sys
script = r'''set -eu
IFS= read -r GH_TOKEN          # token arrives via stdin, not argv
ASK=$(mktemp /dev/shm/gh-askpass.XXXXXX)
trap 'rm -f "$ASK"' EXIT
printf '#!/bin/sh\necho "$GH_TOKEN"\n' > "$ASK"; chmod 400 "$ASK"
GIT_ASKPASS="$ASK" GIT_TERMINAL_PROMPT=0 \
  git -c credential.helper= -c credential.https://github.com.helper= \
  push origin HEAD:BRANCH
'''
p = subprocess.run(['ssh','-i',KEY,'-p','2222',USER_HOST,'bash','-s'],
                   input=script, text=True, capture_output=True)
print(p.stdout, p.stderr); sys.exit(p.returncode)
PY
```

Token path: local stdin → python memory → ssh stdin → shell variable →
`/dev/shm` askpass (trap-removed). `-c credential.helper=` remains the load-bearing
flag (see `references/ephemeral-credential.md`).

## Import-into-new-branch variant (non-force)

Used to seed a remote branch `can` from remote `main` without touching existing paths:

1. `gh api repos/OWNER/REPO/branches/main --jq .commit.sha` (record parent SHA).
2. On the remote host: `git clone`/`git fetch` target repo into `mktemp -d`,
   `git worktree add` or `git checkout -b can origin/main`.
3. Copy source with explicit excludes (`.env*` except `.env.example`, `.git`,
   `node_modules`, `dist`, caches, `*.local`, `*.log`), keeping remote-only paths
   (README) renamed rather than deleted (`README-upstream-main.md`).
4. Commit, push `can` non-force via the driver above.
5. Verify: `gh api repos/OWNER/REPO/compare/main...can` → expected `ahead_by`,
   and a tree scan for excluded patterns returning empty.

## Verification discipline

- Success line from git: `<oldsha>..<newsha> HEAD -> <branch>`.
- Cross-check outside the push: local `git rev-parse HEAD` vs
  `gh api repos/OWNER/REPO/branches/BRANCH --jq .commit.sha`.
- Scope gotcha: pushing `.github/workflows/*` requires the `workflow` scope →
  `gh auth refresh --scopes workflow` (device flow), re-verify scope, retry.
- Iterate script errors (`exit 21` = bad script, not auth) before touching auth.
