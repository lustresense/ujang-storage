# WSL Remote Delegation & Runtime Operations

## 1. Subagent Delegation Across Hosts (VM111 -> WSL)
When delegating subtasks (`delegate_task`) from orchestrator on VM111 to work on WSL project repos:
- Subagents inherit local VM filesystem context by default.
- Child context must explicitly state:
  - Repository lives on WSL PC: `/home/user_06/projects/...`
  - All inspections, reads, edits, and tests must run via SSH:
    `ssh -i ~/.ssh/id_ed25519_ujang_wsl -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=8 -p 2222 user_06@10.252.173.211 'cd <repo> && ...'`
  - Do NOT call local VM file tools (`search_files`, `read_file`, `write_file`).

## 2. Non-Interactive SSH Environment & Runtime
- Non-interactive SSH does not load `~/.bashrc` or nvm.
- Always prepend:
  `export NVM_DIR="$HOME/.nvm" && [ -s "$NVM_DIR/nvm.sh" ] && \. "$NVM_DIR/nvm.sh"`
- In fresh checkouts, binaries in `node_modules/.bin` may lack executable permissions, leading to `sh: 1: <binary>: Permission denied`. Fix: `chmod +x node_modules/.bin/*`.

## 3. Technical Handover Briefing Format
When asked to summarize project state for an external AI planner/architect with strict scope (e.g. backend/architecture only):
- Never narrate visual UI/layout details when asked for backend.
- Group strictly into:
  1. Verified REA & provenance facts.
  2. User-Facing Functional capabilities.
  3. Non User-Facing System Architecture / Under-The-Hood plumbing (worktree isolation, auto-repair fuzzy match, direct auth, compaction, IPC).
