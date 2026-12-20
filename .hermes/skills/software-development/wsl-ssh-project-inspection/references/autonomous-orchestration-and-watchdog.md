# Autonomous Multi-Agent Orchestration, Supervision & Watchdog

## 1. Role Division & Invariants
- **Product Owner (PO)**: Owner holds product vision, scope, destructive action approval, and final acceptance.
- **Project Manager (PM) / Orchestrator**: Ujang designs contracts, assigns disjoint file leases, actively supervises workers, reconciles Git, and drives autonomous progress.
- **Workers**: Subagents spawned via `delegate_task` execute bounded implementation within strictly assigned leases. Workers never push to remote and never handle Git conflicts.

## 2. Permanent Parent-Only Exclusions
Child subagents must NEVER handle:
1. **Git Conflict Resolution & Ref Pushing**: Resolving merge/rebase conflicts, checking baseline ancestry, committing integration checkpoints, and pushing to canonical branches (e.g. `can`) must always be handled personally by Ujang.
2. **WSL Access Diagnosis & Recovery**: If WSL SSH hangs or fails, Ujang alone executes PowerShell checks via Windows SSH (`pa-windows`) under `remote-access-safety`. Workers must not reboot or reconfigure host services.

## 3. Concurrency & DAG Execution
- **Maximize Concurrency**: Scale up to configured limit (e.g. 8 workers) along independent DAG dependency branches.
- **Never Serialize Artificially**: If multiple tasks have disjoint leases and independent dependencies, dispatch them in parallel rather than one-by-one.
- **Strict 1 Writer Per Lease**: Never assign concurrent workers to write to the same file or shared build output directory.
- **Continuous Momentum**: Do not stop after a single worker finishes or a progress report is sent. Automatically advance to next ready tasks until the milestone is complete or blocked by an external approval/dependency.

## 4. 3-Tier Supervision & Watchdog Hierarchy
- **Tier 0 (Preflight & Isolation)**: Before dispatch, verify base SHA, create dedicated worktree/branch, pin environment, and establish verifiable done-criteria.
- **Tier 1 (Worker Self-Fix)**: Deterministic errors within lease (typos, syntax errors, import paths) are resolved by the worker itself (max 2 attempts per error signature).
- **Tier 2 (Orchestrator Steer)**: Drifting scope, repeated errors, or stalled progress trigger specific, actionable `steer` directives with new context. Observe behavioral change (ack).
- **Tier 3 (Takeover & Quarantine)**: Unverified PASS claims, rule breaches, destructive attempts, or persistent failures trigger worker termination, quiescence verification (level 3/4/5), non-destructive WIP preservation, and parent takeover or re-dispatch.

## 5. Quiescence Verification Before Re-dispatch
Never spawn a replacement worker merely due to a timeout. Verify:
1. Process tree is fully terminated (no orphan background processes holding ports/files).
2. Filesystem writes have ceased (no `.git/index.lock`, settled mtime).
3. External side effects are verified and recorded.
If state is uncertain, quarantine the worktree and do not re-dispatch blindly.

## 6. Verification Over Claims
- Worker claims are unverified evidence. Only artifacts validated by independent runners/tests outside worker control count as verified.
- Unit test PASS is not runtime acceptance. E2E gameplay acceptance requires fresh, uninterrupted video runs with ordinary input, telemetry, and outcome proofs.
