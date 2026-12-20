---
name: forensic-usage-dashboard
description: Audit inaccurate AI gateway usage dashboards.
version: 1.0.0
---

# Forensic Usage Dashboard Audit

Use when a user reports that an AI gateway's usage/quota dashboard is missing providers, shows inaccurate numbers, or confuses provider quota with local request accounting. Perform an evidence-first, read-only forensic audit before proposing or applying changes.

## Core invariant

Never treat a dashboard number as provider truth until its source, freshness, and calculation path are identified. Keep these separate:

- **Request usage:** tokens, cost, latency, and status recorded for each request.
- **Provider-native quota:** upstream account/session/weekly limits fetched from the provider.
- **Learned limits/rate state:** locally learned capacity or limiter state.
- **Synthetic estimate:** queue pressure or heuristic; never label it as provider quota.
- **API normalization:** mapping and filtering between storage/fetchers and JSON responses.
- **Frontend rendering:** what the UI chooses to display, omit, relabel, or aggregate.

## Read-only procedure

1. **Freeze mutation scope.** Do not patch files, change config, refresh OAuth, create keys, restart services, or trigger POST refresh endpoints unless the user later explicitly approves.
2. **Inventory runtime.** Record process/version, bindings, health endpoint, auth boundaries, cgroup limits, data path candidates, and relevant service/container state. Never print secrets.
3. **Map the request path.** Trace client → API route → handler → executor → upstream response → usage recorder → SQLite/log tables → analytics API → UI fetch/render.
4. **Map the quota path separately.** Trace provider connection → provider-specific fetcher → upstream quota endpoint → parser → cache/learned limits → quota API → UI.
5. **Enumerate actual endpoints and source files.** For OmniRoute-like systems inspect usage analytics, quota, provider-limits, history, call-logs, request detail logs, provider connections, and provider-specific usage/quota modules.
6. **Probe safely.** Use GET/HEAD only. Record status, content type, payload size, and redacted structure. A 401 proves an auth boundary, not that data is absent. Do not bypass authentication or print bearer/API keys.
7. **Compare layers.** Determine whether the provider exists in connections, native adapter output, persisted records, API JSON, and frontend state. Identify the first layer where the provider disappears or changes value.
8. **Inspect failure semantics.** Look for `null`, omitted entries, token-expired messages, stale TTL caches, alias mismatches (`codex` vs `cx`), workspace/account binding, and silent fallback to synthetic queue pressure.
9. **Use repository history/issues/docs as corroboration, not as proof of this installation.** Prefer official source/docs and current issue reports; distinguish documented capability from live evidence.
10. **Report confidence.** Use HIGH only for directly observed source/runtime evidence; MEDIUM for a plausible but untested boundary; LOW for an unobserved UI/storage hypothesis.

## Evidence table contract

Return a table with:

| Layer | Endpoint/file/database | Observation | Status | Interpretation |

Include a separate list of checked endpoints, source files, and database entities. State explicitly what could not be read because of authentication or container boundaries.

## Root-cause patterns

- **Adapter defect:** native provider endpoint is wrong, auth/workspace binding fails, parser rejects current payload, or errors collapse to null.
- **Storage defect:** request records are absent, provider/model attribution is lost, retention/cleanup removes rows, or writes fail.
- **API defect:** quota route never invokes provider adapter, aliases are not normalized, provider rows are filtered, or synthetic values are returned as real quota.
- **Frontend defect:** API contains correct data but UI filters/renames/aggregates it incorrectly.

## Minimal-fix recommendation format

Recommend the smallest change only after locating the first failing layer. Prefer:

1. preserve provider rows with explicit `unavailable` state;
2. expose `source`, `freshness`, and `status` metadata;
3. never present queue pressure/heuristics as provider billing quota;
4. normalize provider IDs and connection IDs;
5. add regression tests for one provider, multiple providers, quota failure, and multi-account attribution;
6. keep routing and resource limits unchanged unless evidence demonstrates pressure.

Do not claim a fix, active runtime behavior, or a database finding without a real verification command. For follow-up source excerpts and current OmniRoute endpoints, see `references/omniroute-forensic-case.md`.
