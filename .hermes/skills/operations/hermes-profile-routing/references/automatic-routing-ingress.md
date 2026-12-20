# Automatic profile-routing implementation note

## Safe ingress point

When a gateway should route a prompt from the daily profile to an orchestration profile, stamp the target profile **before** the adapter derives the session key and before the agent/session lease is claimed. Routing after those steps can split the session guard from the profile runtime or execute the same user prompt twice.

## Deterministic first-pass policy

Do not call a second LLM classifier at ingress: it adds latency and introduces duplicate-execution risk. Use a conservative heuristic instead:

- route strong PA/domain markers immediately: `/goal`, `lanjut PA`, Sketchbook Universe, KAPLAY, MediaPipe, HITL, Momo, Kanban;
- for generic work, require multiple independent signals, such as `build` + `deploy`, or `implement` + `multi-step`;
- leave ordinary questions and small reversible tasks in the daily profile;
- preserve already profile-stamped secondary events unchanged;
- fail closed to the default profile if the orchestration profile is not served.

Treat the heuristic as high-confidence routing, not semantic truth. Keep an explicit manual routing command as an override/fallback.

## Verification

Test both the pure classifier and the real adapter ingress path. Assert that a daily prompt remains unprofiled, a strong PA prompt receives `paorchestrator`, and the session key is derived only after the profile stamp. Verify no duplicate adapter dispatch is created. Restart the gateway and confirm the running PID/start timestamp changed before claiming the source change is live.
