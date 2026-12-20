# Khatmine Git Push Pattern (WSL via SSH)

## Context
Khatmine repo lives on Owner's WSL at `/home/user_06/projects/khatmine/`. All Git operations executed from VM 111 via SSH alias `wsl-khatmine`.

## SSH Alias
```bash
# ~/.ssh/config on VM 111
Host wsl-khatmine
    HostName 10.252.173.211
    Port 2222
    User user_06
    IdentityFile ~/.ssh/id_ed25519_ujang_wsl
    IdentitiesOnly yes
    BatchMode yes
    StrictHostKeyChecking yes
    ConnectTimeout 8
```

## Verified Remote Execution Pattern
```bash
# 1. Preflight (single call)
ssh wsl-khatmine 'cd /home/user_06/projects/khatmine && git status && git remote -v && git log --oneline -5'

# 2. Check ahead/behind
ssh wsl-khatmine 'cd /home/user_06/projects/khatmine && git log origin/can..can --oneline'

# 3. Dry-run
ssh wsl-khatmine 'cd /home/user_06/projects/khatmine && git push --dry-run origin can'

# 4. Actual push (non-force only)
ssh wsl-khatmine 'cd /home/user_06/projects/khatmine && git push origin can'

# 5. Verify remote sync
ssh wsl-khatmine 'cd /home/user_06/projects/khatmine && git status'
```

## Session History (this project)
| Date | Commit | Action | Notes |
|------|--------|--------|-------|
| 2026-11-12 | `f87e0fa` | `docs(repo): update documentation` | Root README, sub-app READMEs, CHANGELOG, package.json |
| 2026-11-12 | `2f9e5e1` | `docs(changelog): record 2026-11-12 live mobile UI audit fixes` | |
| 2026-11-12 | `596eb92` | `fix(quick-settings): use var(--text) for support-btn` | |
| 2026-11-12 | `adece09` | `fix(icons): quote book case string` | |
| 2026-11-12 | `cfafc0d` | `fix(reader): quote icon switch cases + safety timer` | |
| 2026-11-12 | `f2acf1f` | `fix(icons): add volume-2, volume-x, share-2` | |
| 2026-11-12 | `de3c809` | `fix(intro): sessionStorage guard splash lockout` | |
| 2026-11-12 | `dc5653f` | `fix(schedule): 3-segment pagination` | |
| 2026-11-12 | `8b84452` | `fix: prayer toggle 999px pill geometry` | |

## Safety Checks
- **Never force push** — Owner explicitly forbids `git push -f` or `reset --hard`
- **Never read secrets** — `.env.local`, SSH private keys stay on WSL
- **Branch:** Always `can` (tracking `origin/can`)
- **Working tree clean** required before push
- **Build passes** (`npm --prefix apps/client run build` exit 0) before deploy push

## Post-Push Hook
Update local tracking docs:
```bash
# NOW/khatmine.md
Branch: can (HEAD: <sha>, pushed to origin/can)

# INDEX.md  
- Khatmine: HEAD <sha>; Branch: can; Live: https://khatmine.lustresense.me/
```