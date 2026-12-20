---
name: research-quality-gates
description: "Use for semantic quality gates on durable research jobs."
version: 1.0.0
author: Ujang
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [research, quality-gate, lifecycle, evidence, regression-testing, idempotency]
    related_skills: [multi-service-acceptance, systematic-debugging, test-driven-development]
---

# Research Quality Gates

## Trigger

Use for autonomous or durable research engines where a job produces a report from a request document. Especially important when an earlier job was marked `DONE` despite weak or incomplete evidence.

## Core Invariant

`DONE` means semantic acceptance, not merely worker/task completion. Never implement `all current tasks completed => DONE` for deep research. A completed task is an input to review; it is not proof that the requested deliverable exists.

## Required Deep Lifecycle

Persist stage and artifacts through:

```text
PLANNING
→ RESEARCH_ROUND
→ NORMALIZE_EVIDENCE
→ CRITIC
→ GAP_FILLING or explicit NO_GAP decision
→ VERIFY_SOURCES_CLAIMS
→ SYNTHESIZE
→ FINAL_REVIEW
→ QUALITY_GATE
→ DONE
```

Use `WAITING_CAPACITY`, `RETRY_PENDING`, `NEEDS_RESEARCH`, and `QUALITY_REJECTED` as operational/quality outcomes. A quality failure must never emit a completion notification or silently retain `DONE` as the new verdict.

## Semantic Gate Procedure

1. Load the exact `request.md` tied to the job. Do not substitute a generic template or the query alone when the request document exists.
2. Derive mandatory deliverable sections from the request. Validate report sections semantically, not by job ID, fixture name, or stage labels.
3. Require a non-placeholder artifact for each deep stage. An artifact containing only `{"stage": "critic"}` is invalid.
4. Validate evidence:
   - claims are non-blank and substantive;
   - material claims have direct evidence links or explicit evidence references;
   - unsupported claims carry a substantive limitation/reason;
   - sources have canonical/direct `http(s)` URLs plus sufficient bibliographic metadata;
   - DOI is optional when URL and metadata are sufficient;
   - a source title copied into `url` is invalid.
5. Require synthesis and final review artifacts that inspect the actual request and deliverable. Stage names or boilerplate status strings do not count.
6. On failure, persist the verdict and reasons, route back to `GAP_FILLING`/`NEEDS_RESEARCH` or `QUALITY_REJECTED`, and retain the report as regression evidence.
7. On pass, persist `QUALITY_GATE` pass before changing the job to `DONE` and sending completion notification.

## TDD Regression Matrix

Before launching a new deep research job after changing the gate:

- **Negative path:** copy the historical invalid report fixture into an isolated test directory; assert rejection for blank claims, fake title-as-URL sources, missing synthesis, missing critic/gap/verify/final-review artifacts, or missing request sections.
- **Positive path:** create a synthetic report with substantive sections, direct URL source metadata, evidence-linked claims, valid artifacts for every mandatory stage, and an explicit gap decision; assert it reaches `DONE`.
- **Semantic independence:** change the positive fixture's job ID; it must still pass. Change the negative fixture's job ID; it must still fail.
- **No rerun:** regression tests inspect fixture/report data. They do not rerun the historical research job or create a new production gesture job.

Run the focused tests first, then the controller suite with the project import path explicitly set:

```bash
PYTHONPATH=/path/to/research-controller /path/to/.venv/bin/pytest -q tests/test_quality_gate.py tests/test_controller_quality_gate_integration.py
PYTHONPATH=/path/to/research-controller /path/to/.venv/bin/pytest -q tests
```

## Historical Job Handling

Legacy database rows marked `DONE` may be semantically invalid. Do not expose them as valid research results until they pass the current gate. Preserve them as evidence/regression fixtures. Never reuse their recommendations as evidence without fresh source verification.

## Missing Request File

If the user names a request file and it cannot be found/read, do not create a job with guessed content. Search the allowed workspace/cache, then report the exact missing path and wait for the file or an absolute path.

## Pitfalls

- Treating task completion as report completion.
- Checking only that stage names were recorded instead of validating artifact content.
- Making DOI mandatory even when a canonical URL and sufficient metadata exist.
- Validating only a historical fixture, creating an overfit gate.
- Starting a new research job before negative and positive gate tests pass.
- Reusing invalid legacy recommendations as evidence.
- Declaring readiness while a worker summary is the only evidence.

## Reference

See `references/semantic-quality-gate.md` for the compact checklist and failure messages.
