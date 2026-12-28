# Session-Scoped Model Switching on Hermes Gateway

## Purpose

Use this recipe when a user asks to change the model for only the current
Telegram/Discord/gateway conversation. The scope is the active conversation,
not the profile default and not the fallback chain.

## Exact-ID rule

First obtain the authenticated OmniRoute `/v1/models` catalog and copy the
model ID literally. Do not invent or repair route prefixes. For example, these
are distinct IDs and must not be conflated:

- `chatgpt-web/gpt-5.6-sol-high`
- `cgpt-web/gpt-5.6-sol-high`
- `codex/gpt-5.6-sol-high`
- `cx/gpt-5.6-sol-high`

If the user says “gpt-web/sol” but that literal ID is absent, report the exact
available candidate and ask/use the closest intended literal only when the
request clearly implies it; never silently change the global default.

## Safe action

Use the in-session command:

```text
/model <exact-model-id>
```

Do not add `--global` for a session-only request. If provider selection is
ambiguous, use the explicit provider option supported by the current Hermes
slash-command parser.

## Targeting and verification

Gateway model overrides are keyed by the normalized conversation session key.
A Telegram DM topic/thread (for example, a thread ID) is a different target
from the same user's other Telegram sessions. After switching:

1. Verify the active session's model metadata/status, not just `config.yaml`.
2. Confirm the persisted gateway session override contains the exact model ID
   and correct conversation key.
3. Confirm the profile/global default is unchanged unless the user explicitly
   requested a global change.
4. If the target session cannot be resolved or the command was not actually
   applied, say so plainly—do not claim success from an unverified acknowledgement.

## Failure boundary

A catalog lookup, session listing, or source inspection does not itself apply a
model switch. Separate “candidate found” from “override written” and from
“next turn ran on that model.”
