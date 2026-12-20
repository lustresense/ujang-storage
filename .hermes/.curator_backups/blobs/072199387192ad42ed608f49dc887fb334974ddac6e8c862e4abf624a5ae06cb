---
name: web-application-delivery
description: "Use when shipping web UI, routing, or performance changes."
version: 1.0.0
metadata:
  hermes:
    tags: [web, implementation, ui, routing, performance, deployment, verification]
---

# Web Application Delivery

Use for implementing or fixing web UI, client routing, API-backed flows, deployment, or user-visible performance. Pair with `dogfood` for exploratory QA and `systematic-debugging` for root-cause work; this skill governs delivery acceptance and evidence.

## Operating Rules

1. Convert every explicit user statement into acceptance criteria before editing. Keep exact route names, labels, states, and interaction sequence.
2. Inspect source and current live behavior before editing. Establish the smallest failing test or reproducible browser/API check.
3. Implement requested behavior, not a nearby alternative. Never convert explicit-submit consent into auto-submit, skip/remove a requested button, substitute routes with aliases, or claim an interaction works from source inspection alone.
4. Verify source tests, deployed assets/routes, and rendered interaction separately. A unit test passing or HTTP 200 is not proof of UI acceptance.
5. Report only measured facts. Distinguish source-level reasoning, test results, deployed state, browser-observed behavior, and user-perceived performance. Never invent timings, image size reductions, GPU utilization, or latency guarantees.
6. When the user says do nothing and answer only, make no tool calls or modifications.

## UI Acceptance Matrix

For any specified control, test every state and transition. Example consent gate:
- Unchecked: button visible, disabled, visibly gray.
- Checked: button remains visible, enabled, visibly white.
- Checkbox action alone: must not navigate or submit.
- Button click: must enter/submit exactly once.

For layout/color requirements, inspect actual rendered output at relevant viewport sizes. CSS declarations express intent, not proof of final appearance; account for cascade, specificity, disabled styles, inherited styles, and cached assets.

## Routing Acceptance Matrix

For each required path, separately verify:
- Direct-load URL resolves to intended page/view, not merely HTTP 200.
- In-app navigation changes path as specified (e.g. pushState), without a wrong-path alias standing in for it.
- Refresh/deep-link keeps the intended view.
- Browser Back/Forward restores view and URL consistently.

Test routes against production host when deployed routing is requested. Inspect framework route registrations and frontend initialization, not only server responses.

## Performance Measurement

Do not infer end-to-end speed from GPU model, provider availability, server log timestamps, or one successful inference. Measure a representative flow in stages:
- camera/liveness gate and frame capture;
- image resize/encode and payload bytes;
- network/upload and server decode;
- face detection/embedding inference and actual execution provider;
- database lookup/voting and response;
- full interaction latency as perceived in browser.

Use browser performance/network timings and correlated server instrumentation. Run repeated trials; report sample count and robust summary (e.g. median and p95), cold versus warm behavior, and test conditions. Multi-frame capture imposes a lower bound; do not promise sub-second registration or verification unless measured. If impossible under current constraints, state measured bottleneck and propose a tradeoff instead of silently weakening recognition/security constants.

## Deploy and Verify

- Confirm which source directory and container/image serve the domain.
- Build/deploy using the project's actual release path; copying files into a running container is not durable unless that is the intended release mechanism.
- Verify fresh served HTML/CSS/JS or asset hashes/content after deploy, plus health/API routes.
- Exercise actual browser flow when available; account for cache with versioned assets or hard reload.
- Preserve privacy and recognition/security parameters unless explicitly authorized.
- Final report: requested criteria, what changed, evidence per criterion, what remains unverified, and blockers. Never announce “complete” when only source edits or tests passed.

## References

- `references/field-lessons.md` — examples of acceptance failures and performance-measurement pitfalls.
