# Latency Audit: OMP vs Hermes vs 9Router Combos

## 1. Context & Prompt Token Disparity

When testing latency between different agent harnesses hitting the same 9Router model/combo (e.g. `worker`):
- **Lean Harnesses (Oh My Pi / OMP)**: Keep system prompts minimal and strip unneeded multi-turn history. Total prompt tokens are typically 300–1,500 tokens.
- **Heavy Session Harnesses (Hermes)**: Multi-turn tool execution (terminal stdout, large file dumps, diffs) accumulates rapidly in session state, frequently exceeding 80,000–95,000 prompt tokens.
- **Impact on Free-Tier Models**: Upstream free providers (e.g. `oc/mimo-v2.6-flash-free`) degrade severely under 90k+ tokens (taking 15–30s or timing out), while responding in under 1.5s for 1k token prompts.

## 2. Streaming vs Batch Completion (Perceived vs Real Latency)

- **OMP (CLI / Terminal)**: Employs Server-Sent Events (SSE) streaming. Time-To-First-Token (TTFB) is often under 500ms–1s, giving the user immediate visual feedback as tokens render.
- **Hermes (Telegram Gateway)**: Non-streaming batch mode waits for the entire generation (and reasoning tokens) to finish before sending the message over Telegram. A 5-second total response feels like a system freeze, whereas streaming the first token in 1s feels fast.

## 3. Disciplinary Rules for Latency Investigations

1. **User Experience is Primary Fact**: If the user reports OMP is fast on `worker`, do not dispute it or claim `worker` is inherently broken based on a synthetic non-streaming test. Find the missing variables (prompt token size, streaming mode, exact endpoint).
2. **Never Rely on Trivial "Say OK" Tests**: Testing `"Say OK"` with 5 tokens measures only raw connection overhead. It fails to test the 90k token context processing where real-world degradation occurs.
3. **Inspect the True Model Served**: Check 9Router's internal SQLite database (`~/.9router/db/data.sqlite`) table `usageHistory` to confirm which provider/model actually answered the request and what token count was billed.
