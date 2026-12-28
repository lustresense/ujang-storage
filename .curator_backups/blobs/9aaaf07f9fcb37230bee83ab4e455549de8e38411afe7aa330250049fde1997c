---
name: workspace-hygiene
description: Use to organize files, manage cache, and save screenshots.
version: 1.0.0
author: Ujang & Owner
license: MIT
metadata:
  hermes:
    tags: [workspace, hygiene, filesystem, cleanup, screenshots, cache, vm111]
---

# Workspace Hygiene & File Organization

## When to Use
- Before running exploratory/scratch scripts or capturing intermediate QA screenshots.
- When generating test evidence, video, or multi-frame captures.
- When performing filesystem cleanup or auditing `$HOME` (`/home/agentops`).

---

## CORE DIRECTORY STRUCTURE

| Path | Purpose | Persistence | Policy |
|---|---|---|---|
| `~/.hermes/cache/<topic>/` | Ephemeral scratch, temporary test scripts, RAF JSON frames, diffs | Auto-purgeable | Default target for working scripts & intermediate artifacts. Safe to wipe anytime. |
| `~/.hermes/cache/screenshots/<topic>/` | Screenshots, contact sheets, and QA video recordings | Auto-purgeable / Cache | All media output lands here, grouped by topic (e.g. `canopi/`, `gameplay/`, `momo/`). No `~/screenshots` folder in `$HOME`. |
| `$HOME` (`/home/agentops`) | System dotfiles, persistent services, backup anchors | Protected | **Zero loose files and zero media folders allowed.** Only system configs/services. |

---

## WORKSPACE RULES (MANDATORY)

1. **Zero Loose Files and No Media Folders in `$HOME`:**
   - Any script executed via terminal/Python must reside in `~/.hermes/cache/<topic>/` or run via `python3 - <<'PY' ... PY` stdin.
   - Do NOT output files to `.` when CWD is `/home/agentops`.
   - Never create or use `~/screenshots/` in `$HOME`.

2. **Screenshots & Media Storage:**
   - ALL screenshots, recordings, and media artifacts must be saved under `~/.hermes/cache/screenshots/<topic>/` or `~/.hermes/cache/<topic>/`.
   - Owner knows all artifacts in `~/.hermes/cache/` are disposable and safe to purge.

3. **Subagent Execution Isolation:**
   - When delegating to subagents via `delegate_task`, explicitly specify the working cache directory (e.g., `/home/agentops/.hermes/cache/<topic>/`) to prevent child workers dumping files in `~`.

---

## AUDIT & MAINTENANCE COMMANDS

### Audit loose files in `$HOME`:
```bash
# Detect non-hidden files in root $HOME:
find /home/agentops -maxdepth 1 -type f ! -name ".*" ! -name "gcd-token.json"
```

### Routine Sweep (Move loose files to cache):
```bash
# Sweep loose PNGs into cache:
mkdir -p /home/agentops/.hermes/cache/screenshots/archive-loose
find /home/agentops -maxdepth 1 -name "*.png" -exec mv {} /home/agentops/.hermes/cache/screenshots/archive-loose/ \;

# Sweep loose scratch scripts into cache:
mkdir -p /home/agentops/.hermes/cache/scratch-sweep
find /home/agentops -maxdepth 1 -type f \( -name "*.py" -o -name "*.tsx" -o -name "*.js" -o -name "*.mjs" \) -exec mv {} /home/agentops/.hermes/cache/scratch-sweep/ \;
```
