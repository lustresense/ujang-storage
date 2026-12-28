# OpenAI-Compatible IDE Streaming Diagnostics

Use this when an IDE coding extension spins indefinitely against a custom OpenAI-compatible gateway.

## Diagnostic sequence

1. Do not assume the user's `/v1`, key, or billing is wrong after they confirm and demonstrate it. Separate local origin, public ingress/tunnel, auth, ordinary completion, and streaming.
2. Run probes from the same client machine/network whenever possible. Server-local tests prove only the server-local path.
3. Match the endpoint used by the client: Roo Code commonly uses `/chat/completions`; Codex custom providers may use `/responses`. Test these independently.
4. For SSE, read through EOF. Record HTTP status, text chunks, final finish reason, protocol completion event/terminator (`[DONE]` for Chat Completions), and whether the TCP/HTTP stream closes. HTTP 200 and visible answer text are insufficient to prove correct stream completion.
5. Distinguish evidence from hypothesis: a missing stream terminator is a compatibility lead, not a proven root cause until reproduced with the affected IDE client.
6. Keep one test per user message. Provide a complete command with correct variable interpolation; never put literal redaction placeholders like `***` into auth headers. For PowerShell, `"Authorization: Bearer $env:RKEY"` interpolates the stored key; do not ask the user to disclose it. If curl JSON quoting breaks, use a UTF-8-no-BOM temp request file.
7. When a user pastes raw output, interpret it directly. Do not ask them to locate markers you can see are absent. Own and correct command mistakes before requesting another test.

## Evidence record (2026-09-27, 9Router)

Observed on the server:
- 9Router local `/v1/models`, non-streaming `/chat/completions`, and `/responses` returned HTTP 200.
- Local streamed `/responses` emitted a completed response and `[DONE]`.
- Local streamed `/chat/completions` emitted a text chunk and a final `finish_reason: "stop"` chunk, then EOF without `data: [DONE]`.

Observed from the user's Windows laptop:
- Authenticated public-domain GET `/v1/models` returned HTTP 200.
- Non-streaming `/chat/completions` returned HTTP 200 and `OK`.
- PowerShell streaming `/chat/completions` returned HTTP 200 and `OK`; captured `$r.Content` ended after `finish_reason: "stop"`, with no visible `[DONE]`.

This is evidence of a stream-format difference worth investigating for Roo Code. It does not prove the Roo hang root cause. It does not diagnose Codex, which uses `/responses`; run a streaming `/responses` probe from the laptop and inspect Codex logs separately. Do not generalize from a probe on one endpoint to the other.

## Public reports worth checking

- Roo Code v3.37 release notes mention fixes for apparent stalls after tool calls with some OpenAI-compatible providers at the streamed tool-call boundary: https://roocodeinc.github.io/Roo-Code/update-notes/v3.37
- Roo Code v3.39.2 notes mention fixes to OpenAI-compatible tool calling: https://roocodeinc.github.io/Roo-Code/update-notes/v3.39.2
- Codex custom Responses endpoint succeeds with curl but fails in Codex: https://github.com/openai/codex/issues/24973
- Codex VS Code Responses streaming failures despite successful Postman test: https://github.com/openai/codex/issues/15840
- Codex custom provider request format mismatch at `/v1/responses`: https://github.com/openai/codex/issues/14743

Treat issue reports as analogous cases, not proof that this user's environment has the same bug.