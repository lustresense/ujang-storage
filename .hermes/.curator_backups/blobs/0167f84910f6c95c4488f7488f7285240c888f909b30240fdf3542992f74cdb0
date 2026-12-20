# Topic activation: evidence, sequencing, and mobile verification

Use for Telegram forum routing changes and acceptance tests. This is a verification method, not a record of current service status.

## Four separate states

- Prepared: a candidate exists or passes parsing in an isolated home.
- Applied: approved keys are written to the active profile's config.
- Loaded: the running gateway has consumed those keys, through the mechanism supported by the installed version.
- Accepted: a real message exercises the intended route and response.

Never collapse these states into “done.” Before asking the Owner to restart, apply and validate the approved config, preserve rollback, and verify that only scoped keys changed. A successful restart before the config write loads the old behavior. If that happens, acknowledge the sequencing mistake instead of implying the Owner failed to restart.

## Inspect an already-completed mobile test

When the Owner says “I tested and you replied,” do not require a forwarded message just to establish what local evidence can prove.

1. Inspect narrowly scoped gateway logs and the native routing index first.
2. Resolve actual numeric chat/thread IDs; names such as Daily Briefing and Daily Assistant may refer to different Topics.
3. Match the Owner's inbound test, session identity, and outbound response. If necessary, read only the matching native session messages.
4. Report the proven Topic and round trip. Do not expose private task titles or full transcripts in logs/replies.
5. If a separate Topic or cross-session pending-resume path remains untested, request only that missing action. A response in Topic A is not proof of Topic B's inbound skill binding.

Local logs/session records are evidence of processing; they are not proof the user read a delivered message. Do not poll Telegram getUpdates alongside the live gateway to reconstruct history.

## Restart boundary

Inspect installed behavior before choosing the activation path. If a safety guard refuses restarting from within the gateway process, respect the refusal rather than trying another signal, service API, or detached workaround. Where supported, Owner-issued `/restart` is a separate safe entrypoint. Verify new PID/start time and effective keys after restart; permission alone is not evidence of execution.

## Independent gates

Keep these tests separate:
- outbound target/chat/thread validation;
- inbound dispatch and owner authorization;
- no-mention exception scoped to the intended Topic;
- skill auto-load in a fresh session;
- pending check-in persistence and actual continuation across sessions;
- routine scheduler activation.

Do not activate routine jobs just because rendering tests or an unrelated Topic round trip passed. Preserve the task's explicit acceptance contract.

## Delayed completion messages

Worker summaries may arrive after the parent has already reviewed and tested their final artifacts. Compare against verified evidence; absorb unchanged outcomes silently. Do not replay mutations, restart a completed investigation, treat notifications as user approval, or repeat progress reports.
