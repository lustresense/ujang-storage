# Dalang Orchestration & Remote Worker Guardrails

## 1. Zero Solo Execution When Workers Are Ready
- When an engineering mandate is active in Dalang and tasks are in `READY` status, Ujang MUST delegate to workers via `delegate_task`.
- Direct manual coding/implementation by the orchestrator when workers are available is strictly prohibited by Owner policy.
- Violations trigger immediate escalation and user dissatisfaction.

## 2. Preventing Worker Budget Exhaustion
- Do NOT provide open-ended "investigate and implement" goals to leaf subagents on large monorepos.
- Workers will spend 30+ iterations running broad `git log`, `grep` across `node_modules`, and reading unrelated files, hitting `max_iterations` before writing code or committing.
- Orchestrator MUST provide surgical briefs:
  - Exact file paths to modify.
  - The precise logic/pattern to implement.
  - Target vitest/tsc commands to run.
  - Required commit trailer format: `WD-Lease: <task-id>/<generation>`.

## 3. Remote Acceptance Runner vs Local VM
- For tasks targeting code on WSL (`/home/user_06/...`), verification/acceptance commands must execute via the remote SSH runner.
- Running acceptance locally on VM 111 will fail with exit 127 (`npx: command not found`).
- For audit-only/read-only tasks, set `no_git = 1` in Dalang leases to bypass git diff checks that would otherwise reject verified audit tasks.

## 4. Live Steering During Execution
- Use `delegate_task(action='steer', subagent_id=..., message=...)` proactively when a worker drifts (e.g. grepping `node_modules`).
- Steer instructions append to the next tool execution boundary and redirect the worker directly to editing and verifying.
