# Hosted smoke and build lineage

Use this when a user asks to connect a WSL source/build to a `dev` hostname and verify it end-to-end.

## Separate the three identities

Record independently:
1. Source checkout: exact path, branch, SHA, tracked dirty state, untracked paths.
2. Build artifact: output path, build command and exit, build timestamp/hash, source that produced it.
3. Live route: hostname → tunnel ingress → proxy/reverse-proxy effective config → listener/origin → filesystem root/artifact.

Do not infer that the newest build is live. A similarly named service or checkout may be unrelated. Follow effective config and inspect the content/hash returned by the actual origin.

## Candidate verification

- Inspect effective service unit/drop-ins, process/listener, proxy root, tunnel ingress, connector logs, DNS, and direct/public responses before any change.
- Build only after establishing the candidate origin's actual artifact source. A build success does not prove the running service serves that output.
- Keep production isolated. Do not change DNS, ingress, tunnel routes, credentials, or production services without explicit scope and rollback.
- Verify the actual intended artifact via unique static asset hashes/content, not only HTTP 200. Test representative deep links, static assets, expected API methods/payload contract, browser console/page errors, and meaningful interactions.
- Treat browserless HTTP smoke as transport/route evidence, not visual or interaction acceptance. Do not claim webcam or physical-device behavior without testing those devices.

## Failure classification

- Distinguish candidate origin failure (e.g. local 5xx) from Cloudflare tunnel failures (e.g. 1033/530), DNS issues, and source/test failures.
- Active systemd state alone does not prove a tunnel has registered healthy connections. Read recent connector logs and probe the public hostname after local origin checks.
- For APIs, inspect route methods and schemas from source/OpenAPI; `GET` on a POST-only route is not an API-health test. Send one minimally valid contract payload. Avoid repeatedly probing with guessed shapes.
- If a full test run stalls or remote SSH drops, inspect the existing process and persistent log after reconnecting. Do not start a duplicate suite. Capture partial counts and named failure causes, label incomplete runs as partial, and stop runaway CPU workers only after recording state.
- Separate baseline/environment failures from regressions by running the same bounded test set against a clean baseline when feasible. Never claim pre-existing solely from one run or a child report.

## Reporting

Lead with whether the exact requested SHA is served. Report build status, local origin, public route, representative browser/API checks, test summary and incomplete gates, plus commit/push/deploy state. Do not call a candidate “live” if public verification fails.

Related main skill: `wsl-vm-release-pipeline`. For route/operator checks also consult `references/dev-deploy-verification.md` and the installed Cloudflare tunnel workflow.