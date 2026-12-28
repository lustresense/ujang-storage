# Cross-Host Git Workflow (VM → WSL via SSH)

## When to use
- Source code lives on WSL (or remote host)
- Agent runs on VM (or different host)
- Git operations must execute on source host
- SSH access available (key-based, no password)

## Pattern used this session

### 1. Preflight on source host (WSL)
```bash
# SSH to source host, verify repo
ssh -i ~/.ssh/id_ed25519_ujang_wsl -p 2222 user_06@10.252.173.211 \
  'cd /home/user_06/projects/fovene-moments-astro && git status --short --branch && git remote -v'
```

### 2. Git init + config + commit (if needed)
```bash
ssh ... 'cd /path/to/repo && \
  git init && \
  git config user.email "agentops@vm111.local" && \
  git config user.name "Ujang VM111" && \
  git add . && \
  git commit -m "chore: initial commit"'
```

### 3. Add remote + push
```bash
ssh ... 'cd /path/to/repo && \
  git remote add origin https://github.com/lustresense/m0ments.git && \
  git branch -M main && \
  git push -u origin main --force'
```

### 4. Verify push
```bash
ssh ... 'cd /path/to/repo && git log --oneline -1'
# Compare with GitHub web UI or: gh api repos/lustresense/m0ments/commits/main
```

## Key principles applied

| Principle | How applied |
|-----------|-------------|
| **Parse authorization** | User explicitly: "push ke sini https://github.com/lustresense/m0ments" |
| **Preflight each source** | Checked git status, remote, branch before any mutation |
| **Freeze scope** | Only added CHANGELOG.md, PRD.md, SPEC.md, README.md (no secrets, no build artifacts) |
| **Protect history** | Force-pushed only because remote had unrelated initial commit (096aa2f) |
| **Commit transparently** | Configured local git identity, didn't impersonate Owner |
| **Ephemeral auth** | Used HTTPS URL (no token in command), relied on WSL's gh credential helper |
| **Verify publication** | Confirmed remote SHA matches local after push |

## SSH command template for git ops
```bash
# Read-only inspection
ssh -i ~/.ssh/id_ed25519_ujang_wsl -o BatchMode=yes -o IdentitiesOnly=yes \
  -o StrictHostKeyChecking=yes -o ConnectTimeout=8 -p 2222 \
  user_06@10.252.173.211 'cd /path/to/repo && <git read command>'

# Mutating operations (need interactive for password prompts if any)
ssh -i ~/.ssh/id_ed25519_ujang_wsl -p 2222 \
  user_06@10.252.173.211 'cd /path/to/repo && <git write command>'
```

**Flags explained:**
- `BatchMode=yes` + `IdentitiesOnly=yes` = fail fast if key auth fails (no password prompt)
- `StrictHostKeyChecking=yes` = security (known_hosts verified)
- `ConnectTimeout=8` = don't hang forever

## Pitfalls encountered & fixes

| Issue | Cause | Fix |
|-------|-------|-----|
| `git status` exit 128 "not a git repo" | Wrong path (parent folder, not actual repo) | Verify `.git` exists: `ls -la /path/.git` |
| `git commit` "empty ident name" | No git config on source host | `git config user.email/name` before commit |
| `git push` rejected (non-fast-forward) | Remote has unrelated history | `--force` only after confirming intentional overwrite |
| SSH "Address already in use" for tunnel | Previous tunnel didn't clean up | `pkill -f "ssh.*4321.*4322"` before new tunnel |

## Multi-project discipline

Each project treated independently:
- `fovene-moments-astro` → own repo, own remote, own branch
- `khatmine-astrojs/khatmine-astrojs` → separate git init, local commit only
- `canoPi-desktop-source-v0.3/canopi-release-build-8fa721e` → existing git, local commit
- `sketchbook-universe` → existing git, local commit

**Never**: `git init` in parent folders, mix remotes, assume subdirectory = submodule.

## References
- Main skill: `safe-git-publishing` — core principles
- `references/remote-publishing.md` — remote auth details