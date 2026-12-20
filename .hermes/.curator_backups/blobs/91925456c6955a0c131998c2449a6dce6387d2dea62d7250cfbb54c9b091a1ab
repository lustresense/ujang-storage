# AGY CLI Patterns for PA Orchestration (Session-Validated)

## Standard AGY Invocation for Implementation Tasks

```bash
cd /srv/sketchbook/Sketchbook-Universe-v2/implementation
agy -p "$(cat <AGY_PROMPT.md>)" \
  --model claude-sonnet-4-6 \
  --mode accept-edits \
  --dangerously-skip-permissions \
  --print-timeout 45m
```

## Flags Explained

| Flag | Purpose |
|------|---------|
| `--model claude-sonnet-4-6` | Primary model for PA (per governance) |
| `--mode accept-edits` | Auto-approve file edits (no interactive prompts) |
| `--dangerously-skip-permissions` | Skip all tool permission prompts |
| `--print-timeout 45m` | Generous timeout for complex multi-file tasks |
| `-p / --print` | Non-interactive single-prompt mode |

## Prompt File Pattern

Save exact prompt to `.ops/results/<TASK_ID>/RUN-<N>/AGY_PROMPT.md` before launch. The prompt must contain:
- ROLE
- WORKSPACE
- CURRENT VERIFIED STATE
- OBJECTIVE
- RELEVANT PATHS
- CONSTRAINTS
- VERIFICATION
- WORKER ARTIFACT CONTRACT
- DONE CRITERIA

## Worker Artifacts Required

AGY **must** create in `.ops/results/<TASK_ID>/`:
- `WORKER_LOG.md` — chronological evidence
- `WORKER_CHANGELOG.md` — file/behavior/dep changes with rationale
- `REPORT.md` — final handoff with validation results

## Verification (Orchestrator Only)

After AGY completes, orchestrator runs independently:
```bash
cd /srv/sketchbook/Sketchbook-Universe-v2/implementation
npm run typecheck
npm run test
npm run build
# E2E when applicable
```

## Known Working Configuration

- AGY binary: `/home/agentops/.local/bin/agy`
- Model: `claude-sonnet-4-6` (primary), fallback not yet tested
- Working directory: `/srv/sketchbook/Sketchbook-Universe-v2/implementation`
- Kanban board: `Sketchbook-Universe-v2` (external assignee `agy`)