# Subagent Action-First Briefs & Turn-1 Execution

## Root Cause of Subagent Iteration Cap Exhaustion
Hermes subagents have a default limit of 35 turns (`max_iterations: 35`).
When assigned to work on a remote WSL/SSH repository without a turn-1 ready script:
1. Subagents default to local file tools (`search_files`, `read_file`, `write_file`) which fail or search `/home/agentops` on the VM.
2. Subagents then run exploratory `ssh` commands (`grep`, `find`, `cat`) line-by-line over 25-30 turns.
3. They hit the 35-turn budget without modifying files or verifying builds.

## Action-First Delegation Rules
1. **Explicit Remote Path Warning**: State in the brief: "DO NOT search or modify files in `/home/agentops`. The project is ONLY at `<remote_wsl_path>` via SSH."
2. **Turn-1 Script Delivery**: Provide the complete, self-contained Python script or heredoc in the context/goal so the subagent executes the file patch in turn 1.
3. **Turn-2 Immediate Verification**: Follow with immediate compilation/testing (`cargo check`, `npm test`) and commit.
4. **Master Contract Ingestion**: When Owner provides master contracts (`*_MASTER.md`, `*_START.md`), the parent orchestrator MUST read both files completely and parse silently with `parsing-optimize` before any dispatch. Never skip or skim contract files.
