# Reliable WSL Command Execution Pattern (Verified 2026-11-16)

## Problem
WSL SSH via port 2222 (`wsl-khatmine` / `wsl-pc0907` aliases) frequently fails with:
- "Connection reset by peer"
- "Connection timed out during banner exchange"
- "kex_exchange_identification: read: Connection reset by peer"

This is caused by the Windows portproxy (2222 → WSL 22) being unstable, especially after PC sleep/wake or network changes.

## Solution: Windows SSH + `wsl -e bash -c`

Use the `pa-windows` SSH alias (port 22, Windows OpenSSH) to execute commands directly inside WSL:

```bash
ssh pa-windows 'wsl -e bash -c "cd /path/to/project && COMMAND"'
```

## Critical: Node.js Version Management

npm/bun tools require the correct Node.js version set via nvm inside the WSL command:

```bash
ssh pa-windows 'wsl -e bash -c "export NVM_DIR=/home/user_06/.nvm && source /home/user_06/.nvm/nvm.sh && nvm use v20.20.2 && cd /path/to/project && npm COMMAND"'
```

## Verified Working Examples (2026-11-16)

### Version Check
```bash
ssh pa-windows 'wsl -e bash -c "export NVM_DIR=/home/user_06/.nvm && source /home/user_06/.nvm/nvm.sh && nvm use v20.20.2 && cd /home/user_06/projects/sketchbook-ujang-claude-base/frontend/implementation && python3 ../../scripts/bump_version.py --check"'
# Output: ok 0.19.0-alpha
```

### Clean npm install
```bash
ssh pa-windows 'wsl -e bash -c "export NVM_DIR=/home/user_06/.nvm && source /home/user_06/.nvm/nvm.sh && nvm use v20.20.2 && cd /home/user_06/projects/sketchbook-ujang-claude-base/frontend/implementation && rm -rf node_modules package-lock.json && npm install"'
# Output: added 433 packages in 29s
```

### Typecheck
```bash
ssh pa-windows 'wsl -e bash -c "export NVM_DIR=/home/user_06/.nvm && source /home/user_06/.nvm/nvm.sh && nvm use v20.20.2 && cd /home/user_06/projects/sketchbook-ujang-claude-base/frontend/implementation && npx tsc --noEmit"'
# Output: Clean exit 0
```

### Lint
```bash
ssh pa-windows 'wsl -e bash -c "export NVM_DIR=/home/user_06/.nvm && source /home/user_06/.nvm/nvm.sh && nvm use v20.20.2 && cd /home/user_06/projects/sketchbook-ujang-claude-base/frontend/implementation && npx next lint"'
# Output: 1 warning (pre-existing: GestureRing.tsx missing drainImmediate dep)
```

## Why This Works

1. **Windows SSH (port 22)** is stable - uses Windows OpenSSH directly, no portproxy
2. **`wsl -e bash -c`** executes the command inside the WSL Ubuntu distro as `user_06`
3. **nvm inside the command** ensures the correct Node.js version for npm/npx
4. **Single SSH round-trip** avoids banner exchange issues on port 2222

## When to Use

- Any time WSL SSH (port 2222) fails or hangs
- For all npm/bun/node commands that need specific Node version
- For CI pipelines (typecheck, lint, test, build) on WSL projects
- When PC may be in sleep/wake cycle

## Pitfall: PowerShell Quoting

When using `ssh pa-windows` (PowerShell default shell), wrap the entire `wsl -e bash -c "..."` in single quotes, and use double quotes inside for the bash command. Escape nested quotes as needed.