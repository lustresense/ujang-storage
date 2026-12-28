# Semantic Quality Gate and Deep-Job Lifecycle

Session-derived supplement for multi-service research acceptance.

## Distinguish runtime states

`research-controller.service` being active means the daemon is alive, not that a research job is running. Always inspect the jobs DB for `job_id`, `status`, `stage`, `updated_at`, task states, and checkpoints. Also distinguish an active provider/worker call from a code-patch/TDD worker.

## Deep-job terminal contract

Do not map `all tasks completed` directly to `DONE`. A deep job must produce substantive, request-aware artifacts through:

```text
PLANNING → RESEARCH_ROUND → NORMALIZE_EVIDENCE → CRITIC
→ GAP_FILLING or explicit no-gap decision → VERIFY_SOURCES_CLAIMS
→ SYNTHESIZE → FINAL_REVIEW → QUALITY_GATE → DONE
```

Quality gate must validate the actual `request.md`, not only a known fixture. Reject blank claims, title-as-URL sources, missing metadata, missing evidence links for material claims, missing required sections, missing critic/gap/verify/synthesis/final-review artifacts, and stage-label-only JSON. DOI is optional when a canonical/direct URL plus sufficient bibliographic metadata exists. Unsupported claims need an explicit limitation/reason.

Use `NEEDS_RESEARCH` or `QUALITY_REJECTED` with persisted reasons when validation fails; do not emit completion notification. Preserve invalid legacy jobs as regression evidence and exclude them from valid-result views even if legacy DB status says `DONE`.

## Required regression paths

Before launching a new deep job:

1. Negative: historical invalid fixture is rejected without rerunning it.
2. Positive: synthetic complete fixture passes, proving the gate is not universally rejecting.
3. Full controller tests pass using explicit `PYTHONPATH` and project venv; avoid unrelated vendored provider tests unless configured.

## Attachment and job protocol

Search the Hermes document cache and request dumps when an attachment is not in the obvious directory. Read the exact attachment fully, copy it verbatim to the new job's `request.md`, create exactly one new job row, report only `job_id`, `mode`, `status`, and `request_path` at start, then monitor the existing job rather than creating replacements. Never reuse invalid historical recommendations as evidence without independent source verification.

## Messaging acceptance evidence

A real Telegram acceptance must prove inbound routing, exact-one durable job identity, controller processing, outbound notification, ordinary chat passthrough, single Telegram consumer, and post-test gateway/controller health. A local HTTP 200, bot outbound send, or healthy systemd unit alone is insufficient.
