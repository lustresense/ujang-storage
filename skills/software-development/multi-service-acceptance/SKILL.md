---
name: multi-service-acceptance
description: "Use for real inbound-gateway to job-engine acceptance tests."
version: 1.0.0
author: Ujang
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [integration-testing, acceptance-testing, telegram, systemd, idempotency, recovery, routing]
    related_skills: [systematic-debugging, pa-orchestrator]
---

# Multi-Service Acceptance

## Trigger

Use for systems spanning an existing messaging gateway, a separate durable job engine, and outbound notifications. Especially relevant when adding `/command` routing to Hermes/Telegram without replacing the existing consumer.

## Non-Negotiable Architecture

- Identify the current inbound consumer before adding transport code.
- If Hermes already consumes Telegram updates, do **not** create another `getUpdates` call, Telegram long-poller, or bot-token consumer.
- Route `/riset` and `/research` from Hermes into the controller. The controller is a service/job engine plus outbound notifier, not a second Telegram consumer.
- Keep ordinary chat on the normal Hermes path.
- Keep stateless workers free of native search/crawl tools. Controller performs search/fetch, then sends workers only rendered source context.

## Execution Sequence

1. Inspect current process/service topology, routing hooks, listener ports, and configuration.
2. Inspect the controller for Telegram polling code. A controller acceptance check must fail if it contains `getUpdates`, polling, or an inbound Telegram loop.
3. Implement routing at the existing gateway boundary. Prefer a supported Hermes `pre_gateway_dispatch` plugin hook that:
   - matches only Telegram messages whose first command token is `/riset` or `/research`, including optional bot suffix;
   - forwards a structured payload to a loopback controller endpoint;
   - returns `skip` only after the controller accepts the job;
   - returns `allow` on controller unavailability so normal Hermes behavior is not swallowed;
   - never calls the Telegram API itself.
4. Make the controller durable with a user-level systemd unit. Verify:
   ```bash
   loginctl show-user <user> -p Linger
   systemctl --user status <controller-unit>
   curl -fsS http://127.0.0.1:<port>/health
   ```
   Do not silently modify privileged settings or run `sudo`. If Linger is not enabled and enabling it requires privilege, pause and ask.
5. Add deterministic recovery tests before live acceptance:
   - quota path: `WAITING_CAPACITY` → process restart → auto-resume → only pending tasks run;
   - crash window: persist worker output → crash before `COMPLETE` → restart → materialize once; sources, claims, and evidence stay deduplicated;
   - worker context: verify search/fetch happened in controller and worker received text context, not tool handles.
6. Run the tests with the project import path explicitly set when needed. Exclude vendored upstream tests that instantiate their own providers unless they are separately configured:
   ```bash
   PYTHONPATH=/path/to/project /path/to/venv/bin/pytest -q tests
   ```
7. Perform real Telegram acceptance, not a mock:
   - send `/riset cepat <smoke topic>` from the real Telegram chat;
   - verify Hermes does not produce a normal chat answer;
   - verify exactly one durable job exists for the command/message identity;
   - verify the controller processes it;
   - verify a notification returns to Telegram;
   - send an ordinary chat message and verify normal Hermes handling;
   - verify only one Telegram consumer/update stream exists;
   - verify Hermes gateway and controller remain healthy after the test.
8. Report each criterion as PASS/FAIL with evidence. Output `AUTONOMOUS RESEARCH STACK READY` only when every criterion passes. A healthy restart, local unit tests, or an outbound bot message alone is insufficient.

## Evidence Discipline

- Distinguish local deterministic tests from real Telegram acceptance.
- Do not infer exact-one job creation from a single HTTP 200; inspect durable job rows and message/job identity.
- Do not infer no duplicate poller from the controller being healthy; inspect process/source/config evidence.
- Do not declare READY when any criterion is untested, blocked, or only claimed by a worker.
- Preserve the user's language in reports. For this user, use concise Indonesian casual prose; keep exact technical identifiers in English.

## Common Pitfalls

- Starting a second Telegram poller because the controller needs inbound messages.
- Returning `skip` before the controller has durably accepted the job, causing message loss.
- Treating a process restart as proof of reboot/logout survival without checking Linger and user-unit enablement.
- Re-running completed tasks after quota recovery or crash recovery.
- Inserting sources/claims/evidence without stable unique keys or idempotent upserts.
- Running the whole repository test tree and misreading vendored provider setup errors as controller regressions.
- Reporting a simulated Telegram test as if it were a real Telegram acceptance test.

## Reference

See `references/multi-service-acceptance.md` for the compact evidence matrix and command checklist.
