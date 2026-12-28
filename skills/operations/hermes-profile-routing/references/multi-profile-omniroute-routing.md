# Multi-profile OmniRoute routing verification

Use this reference when separating a daily Hermes profile from an orchestration profile while sharing one messaging gateway.

## Safe shape

- Keep `default` as the daily profile and `paorchestrator` as the heavy profile.
- Configure each profile's `model` and `fallback_providers` independently, using the same custom OmniRoute base URL only when explicitly intended.
- Validate every model ID against the live `/v1/models` catalog before writing it.
- Put behavioral settings in `config.yaml`; keep credentials in each profile's `.env`.
- If one shared gateway multiplexes profiles, serve both profiles through the allowlist and route before session-key derivation so the profile runtime and session namespace agree.
- Do not configure the same Telegram bot token in both profiles. The gateway will reject the secondary adapter as a duplicate. If the primary adapter is intended to receive all messages, remove Telegram credentials from the secondary profile and restart externally.

## Automatic routing boundary

- A deterministic, conservative ingress heuristic can route explicit `/goal`, PA/domain markers, and high-confidence complex implementation prompts without an extra model call.
- Never use a second LLM request as a classifier at ingress unless the gateway has an explicit handoff protocol; otherwise it adds latency and can risk duplicate execution.
- Treat heuristics as high-confidence signals, not semantic truth. Keep ordinary chat in `default` and preserve an explicit override such as `/route <prompt>` only if it has a real dispatch implementation.
- Acknowledgement-only `/route` commands are not a handoff: do not claim automatic switching unless the original prompt is actually dispatched once to the target profile.

## Activation checklist

1. Back up both profile configs and any changed secret-file structure without printing secret values.
2. Write the default daily chain and orchestration chain with supported config commands.
3. Confirm effective config through the same profile-aware loader used by the gateway.
4. Confirm the served profile set and platform credential ownership.
5. Run focused routing/config tests and compile checks.
6. Restart the gateway from an external shell; in-process restart attempts are expected to be blocked.
7. Compare `MainPID` and `ActiveEnterTimestamp`, then inspect fresh logs for duplicate-credential, profile-load, and adapter startup errors.
8. Only report the feature live after the new process has loaded the source and the target-profile path has been exercised.
