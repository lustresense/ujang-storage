# Milestone Branching Conventions

## Why Milestone Branching
On multi-stage projects, deliverables, or partner handoffs, remote branches in GitHub serve as immutable checkpoints and milestone baselines (e.g. baseline -> contract freeze -> E2E verified), NOT ephemeral scratch spaces.
Overwriting or continually appending to a single feature branch destroys reproducible references and makes rollback or partner verification brittle.

## Core Rules

1. **Milestones are Independent Branches**:
   - `feat/<project>-parallel` (initial parallel integration worktree)
   - `feat/<project>-p1-baseline` (browser E2E core loop verified)
   - `feat/<project>-p2-frozen` (partner contracts frozen)
   - `feat/<project>-e2e-verified` (full sequential journey verified pass)

2. **Branching Sequence Before Push**:
   - Ensure the working tree is green (unit tests pass, typecheck clean, E2E exit code 0).
   - Checkout the milestone branch:
     ```bash
     git checkout -b feat/<project>-<milestone>
     ```
   - Stage and commit with atomic conventional commits:
     ```bash
     git add -A && git commit -m "test(e2e): full sequential journey 18/18 verified pass"
     ```
   - Push to remote with upstream tracking:
     ```bash
     git push -u origin feat/<project>-<milestone>
     ```
   - Verify remote HEAD via `git ls-remote origin feat/<project>-<milestone>`.

3. **Subagent Execution Discipline**:
   - Never overwrite or force-push an established branch.
   - For remote environments (e.g. WSL via SSH), execute branching commands directly in the worktree.
