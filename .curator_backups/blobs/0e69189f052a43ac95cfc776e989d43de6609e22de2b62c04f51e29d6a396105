# Front-Door PA & Heavy Project Profile Switching

## Core Invariant
Whenever the user in the `default` daily chat profile mentions:
- PA / Tugas Akhir
- Sketchbook Universe
- Substantial engineering implementation / refactor (Tier 2-3)
- `/goal` execution

**DO NOT** stay in the `default` profile trying to execute quick manual terminal fixes or code edits in the main thread.

## Required Immediate Action
1. **Switch Profile Immediately**:
   Run `hermes profile use paorchestrator` to switch sticky default profile.
2. **Orchestrator Role Invariant**:
   - In `paorchestrator`, the main thread agent is strictly an **Orchestrator**, never an inline code writer.
   - Code modification is guarded by `block-write.sh` (writes to non-operational files are hard-blocked).
   - Implementations MUST be delegated to subagents via `delegate_task`.
   - Spawning multiple concurrent worker subagents (up to concurrency limit) is encouraged to parallelize work cleanly.
   - Orchestrator verifies test suites (`npm run typecheck`, `npm test`, `npm run build`), inspects diffs independently, and updates `WORKING_STATE_UJANG.md` / Kanban.
