---
name: background-auth-listeners
description: Use when building an authenticated background listener.
version: 1.0.0
author: Hermes Agent
metadata:
  hermes:
    tags: [background-services, authentication, polling, notifications, systemd]
---

# Background authenticated listeners

## When to use
Use when a user wants a daemon, scheduled job, or background script to monitor an account-bound web service and send notifications, especially when the user's existing login is on another device or host.

## Core model: account vs session vs process
An account identity is not a login session. Cookies and refresh credentials belong to a browser/device context and are not automatically shared with a separate process, WSL instance, or VM. Establish explicitly where the listener runs and where its credentials originate. Do not assume a session logged in on a phone or laptop is available to a server.

## Workflow
1. **Define scope and side effects.** Separate read-only polling/notifications from actions that submit, approve, purchase, or mark attendance. Keep the listener strictly notification-only unless the user explicitly asks for a state-changing action and that action is allowed.
2. **Inspect provider behavior.** Prefer first-party docs and the provider's current frontend/API source. Record exact API origin, methods, endpoints, credential mode, refresh cadence, XSRF behavior, and error handling. Frontend code demonstrates client behavior, not the server's cookie contract.
3. **Prove credential lifecycle.** Before implementing unattended refresh, establish from first-party documentation or an authorized live capture: login/refresh request shape; cookie names and scope; `Set-Cookie` rotation and expiry; XSRF requirements; refresh success/failure responses; revocation/reauth behavior. Never infer these server details from a refresh timer or Axios configuration alone.
4. **Protect credentials.** Never ask for raw cookies, bearer tokens, passwords, or bot tokens in chat. Use an out-of-band local entry path, secret manager, or OS credential store. Restrict file permissions, avoid argv/logs/traces, use private temporary files, and prevent secrets from entering Git or service logs. Treat a credential pasted into chat as compromised; recommend revocation/rotation when feasible.
5. **Build and test without real credentials first.** Use deterministic offline fixtures and a local mock HTTP server to test response parsing, cookie-jar updates, retries, throttling, deduplication, and auth-expiry handling. Mock success proves code behavior only; it does not prove the provider's real session semantics.
6. **Implement conservative polling.** Use bounded timeouts, a measured interval, backoff for network/server failures, no tight loops, dedupe by a stable event/session identifier, and stop notifications only when an authoritative state confirms completion. Avoid interpreting UI color/disabled state as the only completion signal.
7. **Separate deployment from implementation.** Validate script syntax/tests, service unit syntax, file ownership/permissions, sandboxing, and the real notification destination. Do not enable/start an unattended service until required credentials and destination are configured and validated. For systemd, check unit state and logs after any authorized start; linger may be needed for a user service.
8. **Define auth expiry behavior.** On expired/revoked credentials, stop polling or enter a bounded idle state and issue one actionable reauthentication alert. Do not restart-loop or silently claim continued monitoring. State clearly whether a fresh login requires re-provisioning credentials on the listener host.
9. **Report evidence precisely.** Distinguish source inspection, mock-tested behavior, live authenticated validation, installed-but-disabled service, and active verified service. Never call a scaffold operational.

## Pitfalls
- A 10–15 minute access-token lifetime does not imply the refresh session also expires at that interval.
- A browser's periodic refresh does not prove that a separate `curl` process can refresh; inspect an authorized refresh response or authoritative backend docs.
- `withCredentials`, an XSRF cookie name, and a refresh endpoint in a frontend bundle do not prove which cookies are rotated or how long they remain valid.
- A static access cookie in a daemon config is not a durable unattended-auth solution.
- Cookie jars preserve provider-set cookies only if the server actually returns applicable `Set-Cookie` headers. Prove this with an authorized response before relying on it.
- Do not reuse another bot's token or infer that a bot can message a user without verifying the bot identity and destination.
- Do not send progress narration instead of doing available read-only investigation. If the remaining proof requires user-only access, request the smallest redacted evidence needed and explicitly say never to share secret values.

## Acceptance checklist
- [ ] Listener host and credential source are explicit.
- [ ] Refresh lifecycle and reauth path are evidenced, not guessed.
- [ ] Secrets are kept out of chat, argv, logs, source, and world-readable files.
- [ ] Polling is read-only, bounded, deduplicated, and throttled.
- [ ] Mock tests cover positive, negative, expiry, and network-error cases.
- [ ] Notification destination is verified.
- [ ] Service is not enabled before prerequisites are met.
- [ ] Final report labels scaffold, tested, enabled, and active states accurately.
