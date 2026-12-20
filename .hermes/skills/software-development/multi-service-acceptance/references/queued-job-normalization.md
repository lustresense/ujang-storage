# Queued-job and worker-output normalization

## Durable scheduler gate

A successful inbound route only proves the controller accepted a job. The daemon must consume `QUEUED` jobs on its maintenance loop. Verify every accepted job advances from `QUEUED/PENDING` to `DONE`, `WAITING_CAPACITY`, or an explicit failure. A long-lived `QUEUED` row with `PENDING` tasks means the scheduler is not wired to the create state.

## Persistence boundary

Worker adapters may return structurally different but semantically valid JSON. Normalize before materialization:

- `sources`: accept objects and URL strings; convert strings to `{url, title}`.
- `claims`: accept objects with `claim_text`, or `{claim, source_url}`; convert to canonical claim text and source linkage.
- Keep the worker stateless. Search and fetch remain controller responsibilities.

Use stable job-scoped keys for source URL/DOI, normalized claim text, and evidence tuple. Re-run recovery after a crash or normalized-output replay; counts for sources, claims, and evidence must remain unchanged.