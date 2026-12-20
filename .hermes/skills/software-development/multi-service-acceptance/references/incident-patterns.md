# Durable Incident Patterns

## Existing-job continuation

When a real inbound command already produced a `job_id`, acceptance continues that exact job. Never create a replacement smoke job after a restart or partial failure. Audit `jobs`, `tasks`, `task_results`, and `events` before acting.

## Parent aggregation gate

A worker task can be `COMPLETED` while the parent remains `RESEARCHING`. Treat this as an aggregation bug: if no pending task remains, materialize the final report and transition the parent to `DONE`. Verify the report path and completion notification.

## Queue-drain gate

A healthy HTTP endpoint does not prove autonomous processing. The maintenance loop must drain newly `QUEUED` jobs, not only retry/capacity states. A queued job with `attempt_count=0` is a failed acceptance until the runtime picks it up.

## Runtime notifier gate

A notifier module existing on disk is insufficient. Instantiate the real outbound notifier in the production service, while Hermes remains the only Telegram inbound consumer. Verify the actual Telegram delivery separately from local unit tests.

## Evidence format

Record exact job ID, job/task statuses, attempt count, report path, source/claim/evidence counts, service health, Linger, process/poller evidence, and Telegram/gateway delivery evidence. Do not emit `AUTONOMOUS RESEARCH STACK READY` with any unverified gate.
