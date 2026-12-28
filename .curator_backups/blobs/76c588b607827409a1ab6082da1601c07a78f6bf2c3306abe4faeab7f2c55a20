# Branch and Worktree Tracking Across the Three Files

When work moves to an isolated git worktree or feature branch:

1. **`NOW/<id>.md`**:
   - Must explicitly record active branch name and base commit (e.g. `visual/react-stage-preview` base `2929a65`).
   - Must record remote tracking and push state (`pushed to origin/<branch>` vs `local only`).
   - Must record canonical/main checkout state (e.g. `level1-playable clean, untouched`).

2. **`INDEX.md`**:
   - Status column must include active branch name and remote push state so cross-project locator immediately reveals working branch context.

3. **`CHANGELOG.md`**:
   - Code changelog (`implementation/CHANGELOG.md`) records version bump (`0.0.x`) and feature branch summary.
   - Root decision changelog (PA/architecture) remains distinct if the repository uses dual changelogs.
