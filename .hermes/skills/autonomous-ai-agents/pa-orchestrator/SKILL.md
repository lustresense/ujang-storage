---
name: pa-orchestrator
description: Orchestrate substantial engineering and PA with Kanban and Hermes subagents.
---

# Project & PA Orchestrator Skill

Use when orchestrating substantial multi-step initiatives, architectural changes, or explicit PA / Sketchbook Universe work.

## Core Invariant

**Orchestrator coordinates through Kanban. Native Hermes `delegate_task` subagents implement. Orchestrator independently verifies.**

Kanban is mandatory for durable progress, task tracking, dependency gating, and reconciliation.
`agyrunner` and the Antigravity CLI (`agy`) are **RETIRED / LEGACY**. Do not invoke `agy`.

## Execution Discipline & Work Tiers

Operate with internal Parsing Optimize execution contracts:
- **Tier 0 (Conceptual / Chat)**: Direct discussion, no tools or Kanban.
- **Tier 1 (Bounded Inspection / Reversible Action)**: Quick check / 1-3 tool calls, no Kanban.
- **Tier 2 (Durable Substantial Work)**: Feature / refactor / deep bugfix. Kanban card mandatory. Delegate substantial implementation via `delegate_task`.
- **Tier 3 (Campaign / Multi-Phase)**: Complex dependencies. Parent card + child phase cards.

The orchestrator retains responsibility for:
1. Parsing, planning, and targeted context retrieval;
2. Kanban card creation and lifecycle tracking;
3. Subagent prompt synthesis and dispatch;
4. Reconciliation and independent verification (diffs, tests, builds);
5. Status reporting to CAN.

## Anti-Loop Soft Rules

- **Hypothesis-Driven**: Every exploratory tool call must state a clear objective or hypothesis.
- **3-Strike Stop**: Stop exploration after 3 consecutive tool calls without new evidence or hypothesis elimination.
- **No Redundant Reads**: Do not re-fetch unchanged files or re-run identical searches without state changes.
- **Compaction Recovery**: On context compression, reload active Execution Contract, Kanban state, and remaining DoD.
- **Bounded Budget**: Approaching turn budgets triggers synthesis, checkpointing, or blocking—not runaway execution.

## Model Routing

Select subagent model classes deliberately:
- **Visual / UI / UX / Browser QA**: Strong multimodal Gemini-class model.
- **Logic / Backend / Architecture / Code Reasoning**: Strong GPT/Codex or Claude Sonnet-class model.
- **Fast Inspection / Mechanical Inventory**: Fast/flash model.
- **Review / Verification**: Different model family from implementer when practical.

*Note*: Hermes `delegate_task` applies delegation overrides globally. For mixed workloads, serialize batches by model class or use the strongest general inherited model. Never claim unsupported per-child routing.

## Worker Brief Contract

Every delegated implementation card requires:
- `ROLE`
- `KANBAN CARD ID`
- `WORKSPACE`
- `CURRENT VERIFIED STATE`
- `OBJECTIVE`
- `RELEVANT PATHS`
- `CONSTRAINTS`
- `FIRST ACTIONS`
- `VERIFICATION`
- `OUTPUT CONTRACT`
- `DONE CRITERIA`

Worker summaries are evidence, not accepted fact. The orchestrator must inspect changes and rerun appropriate tests before marking work complete.

## Incident Hardening: State-Gated Execution

Use this protocol after any routing, preview, delegation, or verification incident. It is mandatory for PA / substantial work.

### 1. State gate before every new action
Before spawning a worker, opening a tunnel, changing a service, rerunning a test, or reporting progress, inspect only the minimum live state needed:
- current `git status`/diff plus live repo, service, tunnel, and runtime evidence;
- current child list (`delegate_task(action='list')`);
- existing project service, listener, and public endpoint when runtime/preview is involved;
- current profile/session provenance when the task is PA.

Write down the single canonical endpoint/service/model route from that evidence. Do not create a parallel one "just to test".

### 2. Single-flight change rule
- One verified gap = one narrowly scoped implementation card.
- Never spawn a replacement or a second worker until the first worker's actual diff/result is reconciled.
- No log-tail polling. `delegate_task` completion is delivered automatically; use `list` only to discover a live worker when state is genuinely unknown.
- Parallel workers are permitted only for fully read-only, non-overlapping reviews. Their output cannot promote a change by itself.

### 3. Claim gate
A status claim needs evidence from this turn:
- code change: inspect exact diff;
- test/build: exact successful command output after the relevant change;
- runtime: origin + canonical public endpoint/interaction evidence;
- config/service: read-back or status after mutation.

Never convert a worker summary, a previous-turn result, a file's existence, or a stale screenshot into "done". If a tool limit interrupts a run, report only what was independently evidenced before interruption.

### 4. Canonical preview rule
For PA, inspect the named tunnel, systemd service, origin listener, live repository diff, and current runtime before any preview action. Quick Tunnels / `trycloudflare` are forbidden for PA. Use only the pre-existing named canonical route; do not create an alternate tunnel or preview path. Match origin/public response fingerprints after a deployment.

### 5. Scope freeze after green gates
After the core flow is green, do not start aesthetic churn, speculative refactors, new routes, or new tunnel work. A visual change needs a concrete user screenshot/report or a reproducible runtime defect. Fix one batch, rerun affected gates once, then reconcile.

### 6. Stop conditions
Pause project execution and report a concrete operational blocker if profile/session provenance is split, the required runtime cannot be verified, or a service restart is required but blocked by the runtime. Do not work around a safety block by creating side tunnels, duplicate servers, or duplicate sessions.

## Conditional PA Governance

When working on PA / Sketchbook Universe (`/srv/sketchbook/Sketchbook-Universe-v2`):
- Source authority order: latest CAN instruction > live repository/runtime state and current-turn evidence > `academic/proposal/current/` > formal governance docs > archives. `WORKING_STATE*` and `WORKING_CONTEXT*` are never execution authority.
- Operational tasks are managed autonomously. Official project `CHANGELOG.md`, proposal documents, and canonical decisions remain **proposed patches** until explicit CAN sign-off.
- Do not apply PA governance to other repositories or projects.
