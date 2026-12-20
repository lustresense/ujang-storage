# LLM-Free Status Polling and Change-Gated Continuation

Use this pattern when an owner asks to monitor an active long-running task without recurring LLM calls.

## Deterministic polling
1. Use a `no_agent: true` cron job for fixed checks; write a deterministic script with no LLM/API reasoning dependency.
2. Poll the authoritative remote completion marker first (for Duplicacy, the published snapshot revision), not just local process output. A chunk count or progress line is progress evidence, not proof that the snapshot committed.
3. Query process/log state over SSH as a separate source when reachable. Distinguish `SSH unreachable`, process active, process ended, and remote revision absent/present. Never infer process state from a stale progress report.
4. Keep output silent unless state meaningfully changes. In no-agent jobs, stdout is delivered verbatim; empty output is silent.
5. Place scripts under `~/.hermes/scripts/` because the scheduler resolves script names there. Verify executable permissions and `bash -n`, then run the actual cron job once and inspect its recorded outcome. Direct invocation alone does not verify scheduler path/configuration.
6. Persist a compact previous-state fingerprint atomically (temp file then rename) to deduplicate reports. Do not include timestamps or changing chunk counters in a `monitor_script` fingerprint unless each change should wake an LLM.

## Change-gated continuation
Use `monitor_script` for sparse transitions that require later reasoning (e.g., once a remote revision appears, trigger restore validation). The first monitor tick always invokes the agent, so the prompt MUST first inspect the current monitor result and explicitly return WAITING unless the success condition is already true. Subsequent agent runs are gated on changed monitor output. Stop/pause monitoring when the owner asks or when the target condition is reached.

## Safety
- Never start another backup while the baseline process is active.
- Do not equate a successful runner log/exit with a published remote revision; independently list the snapshot.
- Once the revision is present, verify by isolated restore and hashes before migration, uninstall, or scheduler activation.
- Separate user-directed profanity from directed abuse: acknowledge frustration briefly and correct course; do not mirror profanity in a way that sounds aimed at the user.
- When an owner says “check only,” perform read-only checks; do not restart services, begin a second backup, or alter state.

## Proven telemetry example
A successful no-agent poll produced a meaningful transition: SSH reachable, Duplicacy backup PID `1564`, runner PID `1560`, log `82.1%`, remote snapshot still absent. This is only an example of output shape, not a reusable status claim.

## Pitfalls
- `cronjob(action='run')` returns asynchronously; verify the re-entered cron result, not just the dispatch acknowledgement.
- A registered job can fail because its named script is absent from `~/.hermes/scripts/`; verify the filesystem path.
- A monitor that fingerprints every chunk/progress update may invoke the LLM too often. For completion-triggered follow-up, fingerprint only revision presence/number and stable errors.