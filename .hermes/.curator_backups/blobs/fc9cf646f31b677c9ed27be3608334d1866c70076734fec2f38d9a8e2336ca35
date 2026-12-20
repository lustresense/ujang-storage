# OmniRoute forensic case reference

This reference captures a verified pattern from the OmniRoute audit that motivated the class skill.

## Observed source boundaries

- Request analytics route: `src/app/api/usage/analytics/route.ts` imports DB aggregation helpers such as `getUsageSummary`, `getModelUsageRows`, `getProviderUsageRows`, `getAccountUsageRows`, and call-log statistics.
- Call-log route: `src/app/api/usage/call-logs/route.ts` requires management auth and merges persisted logs with active/pending/completed in-memory details.
- Provider quota route: `src/app/api/usage/quota/route.ts` gets active provider connections, learned limits, and rate-limit status; it builds a normalized provider array.
- Provider-limits route: `src/app/api/usage/provider-limits/route.ts` returns sanitized cached provider-limit data without live refresh on GET; POST triggers a refresh and is mutation, so keep it out of a read-only audit.
- Codex request-usage adapter: `open-sse/services/usage/codex.ts` calls `https://chatgpt.com/backend-api/wham/usage`, passes the persisted `workspaceId` as `chatgpt-account-id`, and delegates parsing to `buildCodexUsageQuotas`.
- Codex preflight/monitor fetcher: `open-sse/services/codexQuotaFetcher.ts` has per-connection metadata, a 60-second in-memory cache, session + weekly windows, and fail-open `null` on missing credentials or non-2xx responses.
- Codex parser: `open-sse/services/codexUsageQuotas.ts` parses `used_percent`, reset windows, latent windows, additional limits, and banked reset credits defensively.

## Live probe interpretation

A management-protected 401 from `/api/usage`, `/api/usage/analytics`, `/api/usage/quota`, `/api/usage/history`, `/api/providers`, `/api/provider-connections`, or `/v1/models` proves authentication is enforced; it does not prove the underlying data is absent. `/api/monitoring/health` returning 200 only proves the health route responds.

## Main forensic hypothesis pattern

If a native provider adapter exists and can fetch Codex session/weekly quota, but the quota API builds rows only from learned limits and rate-status state, investigate that boundary first. A queue-pressure fallback such as `queued * 10 + running * 5 + executing * 3` is a synthetic signal and must never be shown as provider quota without an explicit source/status label.

## Safe output language

Say:

- “native provider quota adapter exists in source” when verified from source;
- “live provider quota result not verified” when authentication/upstream access was not exercised;
- “API boundary is the strongest current hypothesis” when the quota route bypasses the native adapter;
- “frontend mapping remains unverified” until the API response and UI consumer are compared.

Never print tokens, API keys, cookies, OAuth payloads, workspace IDs, or raw credential-bearing responses.
