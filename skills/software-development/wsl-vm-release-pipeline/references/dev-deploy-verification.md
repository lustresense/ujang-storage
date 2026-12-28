# Dev deployment verification notes

## Live intent vs release gates
- “Livekan ke dev” authorizes only the named dev target, never production promotion.
- A request to deploy does not convert a failed or pending project-mandated gate into a pass. Read the current handoff; preserve gate statuses as PASS/FAIL/BLOCKED/NOT TESTED.
- Do not stop a known-good origin to attempt an unverified candidate. Preserve a rollback path; if candidate gates fail, keep or restore the known-good dev origin and state clearly that the requested SHA is not deployed.

## Verify state, not command submission
1. Record source checkout branch, SHA, dirty state, and untracked paths; backup/preserve local work before pulling.
2. Inspect the service's effective systemd unit/drop-ins (`systemctl --user cat` and `show`), working directory, and origin port. Confirm it serves the intended checkout/artifact.
3. After start/restart, verify `ActiveState=active`, process/listener, service readiness log, and direct local origin response.
4. Verify the named Cloudflare connector is active, then query every required public route over HTTPS separately.
5. Treat HTTP 200 as transport/route smoke evidence only. It is not proof of the right commit, direct-refresh behavior in a browser, visual health, camera permissions, or physical webcam behavior.
6. `start`/`restart` command success is not service readiness. Always read back live state before reporting.

## Reporting style
- Lead with the state: deployed SHA or not deployed.
- Give concise gate PASS/FAIL/BLOCKED results, exact URL/status, and untested browser/device cases.
- Absorb transient retries; do not narrate tool-call churn. Reconcile late background results with current live state before changing the conclusion.

## WSL Windows-shell quoting pitfall
A Windows PowerShell SSH command can misinterpret multi-command payloads containing pipes/compound shell syntax. Prefer one simple command per SSH invocation; for multiple independent reads, issue separate calls. Avoid repeating an identical quoting failure; simplify the command and verify the result.