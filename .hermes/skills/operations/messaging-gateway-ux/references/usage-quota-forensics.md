# Usage/Quota Dashboard Forensics

Use this reference when a provider is missing or inaccurate in a gateway Usage/Quota dashboard.

## Evidence-first procedure

1. Inventory the actual frontend pages/components for Usage, Quota, Provider Limits, Provider Connections, Analytics, and Call Logs. Record the exact fetch/client function and endpoint. If the component tree is not present in the inspected checkout, mark frontend attribution **UNKNOWN**; do not infer it from route names or changelog entries.
2. For every endpoint confirmed as used by the UI, trace the route handler into its service and data source: SQLite usage tables, provider connections, learned limits, rate-limit cache, persisted provider-limit cache, and provider-specific quota fetchers.
3. Keep data classes separate:
   - request analytics: `usage_history`, `daily_usage_summary`, `call_logs`;
   - native provider quota: session/weekly windows from the provider API;
   - learned limits/rate state;
   - synthetic queue-pressure estimates.
   Synthetic queue pressure is never provider quota and must be labeled as synthetic.
4. Build the provider call graph. For Codex, check both:
   - `getUsageForProvider` → `getCodexUsage` → native `/wham/usage` → `buildCodexUsageQuotas`;
   - `codexQuotaFetcher` registration/cache → quota preflight/monitor paths.
   A route that does not call the adapter directly is not proof that the adapter is unused globally.
5. Use authenticated runtime payloads only when authorized. Otherwise report the exact 401/403 boundary and leave live payload/database contents unverified. Never print secrets.

## Root-cause classification

- Provider absent before API response: backend connection/sync/cache or provider adapter.
- Provider present in API but absent in UI: frontend mapping/filter/visibility.
- Provider present as `unavailable` with a clear reason: normalization/UI presentation issue, not necessarily missing data.
- Only queue-derived percentages are present: API semantics issue; do not report them as account usage.

## Required report table

| Layer | File/endpoint | Read path | Evidence | Status |
|---|---|---|---|---|
| Frontend | page/component | fetch/client function | exact endpoint | verified/unknown |
| API | route handler | imports/calls | response contract | verified/unknown |
| Service | usage/quota service | function call graph | adapter/cache use | verified/unknown |
| Storage | DB/cache | table/key/query | row/entry shape | verified/unknown |
| Provider | native adapter | upstream URL/parser | authenticated result | verified/unknown |

## No-modification boundary

A forensic audit is read-only: do not patch, restart, trigger manual quota refresh, mutate config, or alter database state before the user reviews the evidence and explicitly approves a fix. A recommendation must identify the smallest proven boundary and preserve provider attribution, multi-account separation, and explicit `unavailable` states.