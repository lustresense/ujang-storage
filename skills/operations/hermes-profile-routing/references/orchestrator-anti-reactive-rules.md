# Orchestrator Anti-Reactive Rules & Worker Delegation

## Core Mandates from CAN
1. **Never Code in the Main Thread (Anti-Reactive Trap)**:
   - When user reports quick bugs, styling mismatches, or file path discrepancies, the orchestrator must NOT dive into direct file edits or terminal compilation directly.
   - Always formulate a narrow, bounded subtask and spawn a worker subagent via `delegate_task`.
   - The main thread exists solely for parsing, context retrieval, dispatching workers, independent verification, and reporting.

2. **Aggressive Parallel Worker Spawning**:
   - The user has explicitly authorized spawning multiple concurrent/parallel workers: "spawn worker ini yang buanyak pun oke asal workflownya bener".
   - Break tasks into independent slices (e.g. audit, CSS token reconciliation, unit test fixes, route wiring) and dispatch simultaneously up to concurrency limits.

3. **Check Active `/goal` Before Prompting**:
   - If a standing `/goal` exists (check session/state DB or `WORKING_STATE_UJANG.md`), do not ask the user what task to do.
   - Inspect the standing goal, extract the next unblocked item, and execute.

4. **Strict Document Format (No Unprompted DOCX)**:
   - Progress reports and deliverables are maintained strictly in Markdown (`.md`).
   - Never generate, patch, or touch `.docx` files unless explicitly commanded by the user ("gausah ubah docx cok pls").
