# Hermes Profile Routing Notes

This reference captures durable verification and routing lessons for the Hermes profile-routing class.

## Session provenance

A Hermes session is isolated by its session ID/history, but the active profile may inject global SOUL, memory, skills, and project rules. Searching prior sessions is a deliberate secondary lookup; it does not mean those transcripts were merged into the current session.

When apparent context leakage is reported:

1. inspect the active profile and current session ID;
2. inspect profile-scoped SOUL/memory separately;
3. search prior sessions only when useful, and label results as historical context;
4. do not infer transcript contamination merely because global memory or search results mention the same project.

## OmniRoute management-plane verification

The authenticated OpenAI-compatible `/v1/models` endpoint verifies model catalog availability only. It does not verify provider-account inventory, account order, quota, `maxConcurrent`, or which connection a request will select. Those are dashboard/management-plane facts requiring a management session or credential.

For multi-account routing, inspect the actual strategy and order:

- `Fill First`: accounts in configured priority order;
- `Round Robin`: cycle through accounts;
- `P2C`: choose two candidates and use the healthier one;
- `Random`: choose randomly;
- `Least Used`: favor the least recently used account.

For a newly added account, verify active/enabled state, priority, connection/model scope, concurrency, cooldown/lockout state, and a real routing event before claiming it is used. If management access is unavailable, report model catalog as verified and account order as unknown.
