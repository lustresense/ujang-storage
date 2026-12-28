# Mobile task interactions: design and acceptance

## Owner preferences
- Telegram on iPhone: concise actionable summaries, full detail in existing Notion. Avoid raw database dumps, historical Done lists, repeated Place/priority fields and ISO timestamps.
- Do not make Owner perform repeated QA or forward evidence accessible through Topic logs and native sessions. Define a finite acceptance path before requesting any human interaction.
- Reuse already-loaded skill content. No unnecessary parsing-optimize reloads, fabricated skill-name suffixes or retries of identical failed arguments. Inspect errors and fix the input rather than looping.

## Three interaction patterns (design proposals, not installed features)
1. Task picker: one task per row, bounded pagination; tap opens read-only card, then explicit status/reschedule/blocker actions. Flexible, more taps.
2. Guided check-in: one task at a time, with skip/end controls. Low cognitive load, slower for long lists.
3. Compact summary with shortcuts and free-text updates. Cleanest screen, requires language interpretation for ambiguous replies.
When asked for options, show concrete tap flows and trade-offs. Brainstorming is not permission to change gateway code.

## Callback implementation checklist
- Sending inline_keyboard markup does not establish that clicks work. Verify callback dispatch through the existing gateway consumer; do not introduce a second poller for the same bot.
- Authorize the actor server-side, bind opaque callback state to the intended chat/resource, reject expired state, re-query current task status.
- Opening a task does not mutate it. An explicit action must be acknowledged only after successful mutation/readback; repeated taps must not duplicate effects.
- Keep Timeline changes separate from Deadline changes. No automatic rescheduling or completion inferred from an unanswered prompt.
- Use deterministic handlers for navigation/status; reserve LLM interpretation for free text and planning.

## Evidence and readiness
Report separately: rendered output, actual delivery, inbound interaction, persistent continuation, and scheduled operation. Unit tests are not proof of deployed activation. Restart success is not proof a staged config was applied. Inspect active config before asking Owner to restart, then verify the new runtime.
Define a bounded real acceptance interaction only when technical tests cannot establish that path. Do not repeatedly ask Owner to run dummy tests or keep adding gates after declaring readiness.

## Research basis and limits
- NN/g: https://www.nngroup.com/articles/concise-scannable-and-objective-how-to-write-for-the-web/ and https://nngroup.com/articles/defer-secondary-content-for-mobile support scannable essentials first, secondary details deferred.
- Telegram: https://core.telegram.org/bots/api#inlinekeyboardmarkup and #inlinekeyboardbutton document keyboards and callback_data (1–64 bytes); #sendmessage documents text limits.
- A five-task / roughly 1,400-character summary is a product budget, not a universal one-screen measurement or Telegram recommendation. HTML is optional, not inherently superior to a verified plain-text pipeline.
- Inspect currently installed callback extension points; do not preserve a version-specific absence of a generic hook as a permanent capability limitation.
- Renderer/button implementations in this conversation were incomplete: no completed-code or working-button claims belong in this reference.
