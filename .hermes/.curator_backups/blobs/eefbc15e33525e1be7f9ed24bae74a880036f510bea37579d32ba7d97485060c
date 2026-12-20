# Dalang Mandate Decomposition & WSL Multi-Worker Dispatch

Operational playbook for taking multi-item optical/technical specifications from `docs/plan/` and decomposing them into active Dalang mandates with parallel subagent execution.

## 1. Plan to Mandate Activation Workflow

When moving a project from review/HOLD to active implementation via Dalang:
1. **Update Project Locators:**
   - In `~/.hermes/project-notes/INDEX.md`, update the active topic row with the current native session ID (`NOW`) and a clear 1-line summary.
   - In `~/.hermes/project-notes/NOW/<project>.md`, update the session link, timestamp, and transition status to `IMPLEMENTASI MANDAT DALANG`.
2. **Draft Mandate File:**
   - Write `~/.hermes/mandates/<YYYY-MM-DD>-<topic>.md` capturing the Owner's goal, repo path, branch baseline, reference spec from `docs/plan/`, and itemized checklist.
3. **Start Dalang Mandate:**
   - Run `~/.hermes/dalang/dalang mandat start <mandate_path> --goal "<one sentence summary>"`.

## 2. Task Sizing & Dalang Policy Constraints

Dalang enforces strict constraints when tasks are added via `dalang task add`:
- **Scope Glob Cap:** Maximum 2 scope globs per task (unless `--force-big`).
- **File Count Cap:** Maximum 10 tracked files within the scope globs. Verify beforehand via SSH:
  ```bash
  ssh ... 'cd /path/to/repo && git ls-files -- <scope_pattern>'
  ```
- **Heavy Pattern Blocker on Acceptance:** Task acceptance commands MUST NOT match `heavy_patterns` (e.g. `npm run build`, `bun build`, `cargo build`). Task acceptance runs automatically on each worker completion; full builds belong only as final mandate acceptance (`dalang mandat start ... --acceptance "..."`) executed by Dalang once.
- **Acceptance Verification Commands:** Use lightweight single-test files (`/home/user_06/.local/bin/bun test path/to/test.tsx`) or file presence checks (`test -s path/to/artifact.css`). Trivial commands (`true`, `echo`, `|| true`) are rejected by Dalang.

## 3. Remote WSL Environment & Binary Resolution

Non-interactive SSH commands (`ssh user@host 'cmd'`) do NOT source `.bashrc` where environment variables and user paths are configured:
- Bare commands like `bun` fail with exit 127 (`command not found`).
- Always specify the absolute binary path in acceptance criteria and worker instructions:
  - Bun: `/home/user_06/.local/bin/bun`
  - Node/pnpm: check exact path via `which` or standard user bin directories.
- Dalang's `runner.py` automatically wraps acceptance commands in `remote.ssh` when configured in `config.json`, running `cd <repo> && <acceptance>` on the remote host.

## 4. Parallel Multi-Worker Dispatch (`delegate_task`)

For multi-step engineering tasks, dispatch parallel subagents (up to 8):
1. **Disjoint Scopes:** Ensure all parallel tasks have completely distinct write scopes to avoid concurrent write conflicts or git race conditions.
2. **Mandatory Dalang Lease Header:** The subagent `goal` MUST begin with the brief output from Dalang:
   ```text
   [dalang-lease:<task_id> gen:1]
   Repo/worktree: <repo_path>
   Scope tulis: <scope>
   ...
   ```
3. **Explicit Host Separation in Context:** Remind each child subagent:
   - The repository lives on WSL, not on the VM.
   - All file modifications and test runs must go through explicit SSH commands.
   - Never write scratch files or scripts to the VM home directory.
   - Call `~/.hermes/dalang/dalang task done <task_id>` upon completion.

## 5. Dalang v0.0.15 Task Completion Fix (Critical)

**Issue:** `dalang task done <task_id>` fails with exit code 3 after all acceptance tests pass. Root cause in `dlcore/tasks.py`: the `integrate_check` call uses hardcoded `"HEAD"` as ref instead of reading the actual commit SHA from the lease's `note` field.

**Location:** `/home/agentops/.hermes/plugins/dalang/dlcore/tasks.py` (around line 270-305)

**Fix applied (patch):**
```python
# Before (hardcoded HEAD):
ic = commands.integrate_check(tid)

# After (reads commit from lease note):
ic = commands.integrate_check(tid, ref=r["note"].get("commit") or "HEAD")
```

**Why it matters:** When workers commit locally via SSH, the commit SHA is stored in the lease's `note` JSON (e.g., `{"commit": "a4b0363..."}`). The verifier must check against that specific commit, not `HEAD` (which may differ on the remote or after subsequent commits).

**Workaround until upstream fix:** After each task commit, manually update the lease's `base_sha` in `dalang.db`:
```bash
python3 -c "
import sqlite3
c = sqlite3.connect('/home/agentops/.hermes/dalang/dalang.db')
c.execute('UPDATE leases SET base_sha = "<COMMIT_SHA>" WHERE id = "<task_id>"')
c.commit()
"
```
Then run `dalang integrate-check --ref <COMMIT_SHA> <task_id>` to verify, followed by `dalang task done <task_id>`.

## 6. Mandate HOLD & Completion Flow

- **HOLD persists after all tasks DONE:** A mandate-level HOLD (`scope: mandate`) remains active even after all tasks show `DONE` in the database. This is by design — it waits for Owner review.
- **Release HOLD:** Run `dalang hold release` (requires orchestrator scope) to clear the conversation-level HOLD. The mandate-level HOLD may still show in `dalang status` but `holds_elsewhere: 0` means no active block.
- **`dalang mandat done` limitation:** If the mandate was already marked complete internally (no active mandate in `mandates_active`), `dalang mandat done` returns `{"ok": false, "error": "tidak ada mandat aktif"}`. The mandate is considered done when all tasks are DONE + HOLD released.
- **Verification:** Check `dalang status` for `mandates_active: []` and `leases_active: 0` to confirm full completion.