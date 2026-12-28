---
name: authenticated-api-polling
description: Use when polling authenticated APIs for user notifications.
---

# Authenticated API Polling and Notifications

Use for long-running or scheduled pollers monitoring a user's account, especially when authentication lives in a browser on a different host than the poller.

## Workflow

1. **Map topology first.** Record where the authenticated browser/session lives, where the poller runs, and where notifications go. Browser cookies are scoped to that browser/client; another process or host does not inherit them automatically. This includes Windows-to-WSL and laptop-to-VM boundaries.
2. **Inspect evidence before designing auth.** Read supplied API captures and, where appropriate, public frontend code for endpoints, cookie handling, refresh calls, and cadence. A short access-token refresh interval does not prove refresh sessions last indefinitely.
3. **Keep credentials out of chat.** Never request pasted cookies, bearer/refresh tokens, or authenticated cURL. Treat credentials already shared as exposed; advise logout/revocation and fresh login. Store credentials locally with restrictive permissions, or keep authentication inside the already-authenticated browser and pass only non-secret status to the poller.
4. **Match deployment to session topology.** For a headless poller on another host, a valid session must be securely provisioned there and refresh semantics verified. For browser-mediated auth, the browser/session host must remain available and communicate status to the poller. Do not promise tab-free operation, one-time login, or durable refresh without evidence.
5. **Keep polling read-only by default.** Fetch only required account state. For session-based attendance, query active sessions and compare each session's unique key with the user's attendance history. Stop reminders when the matching key appears. A disabled/gray UI button is secondary evidence, not authoritative completion. Never submit attendance automatically.
6. **Handle auth errors explicitly.** On 401/403 or refresh failure, pause authenticated polling and send one reauthentication notice. Avoid retry spam or claiming monitoring continues. Resume only after a valid session is restored.
7. **Bound notifications.** Define interval, deduplication/state, stop condition, and destination. Repeated reminders need an explicit cadence and should stop on completion or session closure. Test with mock/non-sensitive state before enabling a live destination.
8. **Report verified vs unknown.** Distinguish discovered endpoints from tested auth flows, and implementation from proposal. State host placement and unresolved credential bridge plainly.

## Communication pitfalls

- When the user is confused or frustrated, acknowledge the exact topology in one sentence and answer directly. Do not switch between laptop, WSL, and VM without labeling hosts.
- Do not present a hypothetical flow as implemented. State the blocker and the one fact that remains unverified.
- Be terse by default; explain the complete data/auth flow when explicitly requested.

## Session-specific reference

See `references/ethol-presence-listener.md` for observations from one ETHOL investigation. Treat them as dated evidence, not a guaranteed service contract.
