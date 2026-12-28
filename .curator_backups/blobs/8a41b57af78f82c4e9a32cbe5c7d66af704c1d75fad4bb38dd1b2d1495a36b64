---
name: academic-demo-readiness
description: Use before academic demos. Verify runtime and claims.
version: 1.0.0
created_by: agent
---

# Academic Demo Readiness

Use when preparing a research prototype, dashboard, progress review, bimbingan session, sidang demo, or supervisor-facing presentation under time pressure.

## Core invariant

**A demo is not ready because source exists or tests passed. It is ready only when the exact audience-facing URL works, the presented claims are evidence-backed, and the presentation route has been rehearsed.**

Never call a phase “proofing” or “ready for presentation” while the audience-facing runtime has not been read back successfully.

## Readiness gates

Complete these gates in order.

### 1. Runtime gate

- Stop stale or conflicting development/preview processes.
- Build the canonical production artifact from a clean framework cache when symptoms indicate mixed/stale chunks.
- Serve the production artifact using a stable local origin.
- Verify every presentation route locally with explicit HTTP status checks.
- If using a tunnel, verify the same routes through the public URL after the origin is healthy.
- Keep the production server and tunnel alive for the presentation window.

For the validated Next.js static-export recovery pattern, read `references/nextjs-static-preview-recovery.md`.

### 2. Claim-truth gate

Classify every visible claim:

- **VERIFIED ENGINEERING** — backed by current real test/build/browser output.
- **SYNTHETIC TEST** — exercised through mocks, fixtures, or injected hardware signals.
- **DEMO / SEED DATA** — present for UI demonstration, not a research result.
- **HUMAN QA REQUIRED** — requires physical hardware, real users, or manual conditions.
- **EMPIRICAL RESULT** — allowed only with traceable dataset, method, sample, and result artifact.

Do not display seeded accuracy, latency, sample counts, completion percentages, camera status, user-testing outcomes, or model quality as real research progress. If they must remain visible, label them prominently as `DEMO / SEED`.

Use `references/academic-claim-gate.md` as the audit checklist.

### 3. Design gate

When the user supplies `DESIGN.md`:

1. Preserve the exact supplied file as the source of truth.
2. Run `npx -y @google/design.md lint DESIGN.md`.
3. Apply it to the requested surface, not unrelated product screens.
4. Verify typography, color, spacing, components, desktop, and mobile against the source tokens.
5. Do not claim the design has been applied merely because the file was copied or linted; inspect the resulting UI.

### 4. Evidence gate

Prepare audience-ready evidence:

- Exact current commands and PASS/FAIL totals.
- Screenshots of the principal flow and known limitation states.
- Source-to-proposal mapping for the features being shown.
- A short “implemented / simulated / not yet validated” table.
- A fallback artifact (screenshots or static export) if the live tunnel fails.

Old reports are historical evidence, not current proof. Rerun critical checks before presenting totals.

### 5. Rehearsal gate

Open and verify the exact sequence the presenter will use:

1. Problem and research objective.
2. Proposal-aligned system flow.
3. Working prototype flow.
4. Verified engineering progress.
5. Known limitations.
6. Immediate next validation.

Keep the narrative narrow. Do not lead with internal project-management machinery unless the supervisor asks.

## Urgent orchestration rules

- Create or update the Kanban card before substantial work.
- Delegate implementation, but inspect the live transcript promptly.
- A worker is not meaningfully `running` until it shows real inspection or implementation activity.
- Preflight the chosen model/provider entitlement for urgent workers. If rejected, route immediately to an allowed alternative.
- Do not mark implementation complete from a spawn acknowledgement or worker summary.
- Independently verify source, routes, tests, build, and screenshots before reporting completion.
- Under a hard deadline, prioritize in this order: runtime recovery → truthful primary page → bimbingan/proposal pages → visual polish → secondary modules.

## Report format

Report concise, decision-useful status:

- **Working now:** URLs and routes personally verified.
- **Safe to present:** evidence-backed claims.
- **Must qualify:** synthetic/demo-only items.
- **Do not claim:** unsupported empirical or hardware statements.
- **Remaining blocker:** exact missing artifact or validation.

Never soften an incomplete redesign into “ready.” Runtime recovery, design implementation, and academic truthfulness are separate completion criteria.

## Related references

- `references/nextjs-static-preview-recovery.md` — stale chunk recovery and verified static preview sequence.
- `references/academic-claim-gate.md` — claim classification matrix for research dashboards and demos.
