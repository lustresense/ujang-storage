# Gateway stream debugging — tested lessons

Use this checklist when an OpenAI-compatible IDE/CLI appears to hang against a self-hosted gateway.

## Separate the layers

1. Test authenticated catalog access, non-stream completion, then streaming completion separately. HTTP 200 and visible text prove reachability/auth/generation, not stream completion.
2. Consume the raw response through EOF. Inspect final SSE frames; for Chat Completions, verify one `data: [DONE]` after the final chunk. Test a plain answer and a forced tool-call response independently.
3. Correlate a single test with gateway request logs and its actual endpoint/model/format. Do not attribute other clients' interleaved logs to the IDE.
4. If a domain request from the server is rejected by WAF, do not treat that as evidence that the laptop's domain path fails; compare equivalent authenticated requests from the laptop and server.

## Inspecting compiled Next.js gateways

- Identify the installed version, active service entrypoint, and exact route bundle.
- Trace the route callsite into the stream translator. Follow source and target format parameters through the call chain; names in minified code are easy to reverse.
- Inspect both in-stream completion handling and `flush`/EOF behavior. A patch to the wrong format direction can pass syntax checks and leave live behavior unchanged.
- Back up the exact bundle before mutation. Make a minimal patch, syntax-check, restart only the target service, then repeat raw normal and tool-call stream tests against the live local listener.
- Keep checking expected terminal frame exactly once. Stop if it remains absent; do not claim a fix from intent, a successful restart, or HTTP 200 alone.
- Public tunnel behavior and IDE UI are separate verification layers. If public path cannot be independently tested, report that limit and don't ask the user to repeat a captured request without a new, specific diagnostic reason.

## Communication guardrails

- Distinguish confirmed facts from likely causes. Don't say a client hang is solved until the client itself is verified or the user confirms it.
- If a patch fails, say so immediately; don't keep describing it as active/fixed.
- Don't make the user re-enter valid base URL/API key when authenticated requests already work.
- If requesting user-side evidence is unavoidable, provide one exact, safe, complete command and say what each possible result means. Never use placeholders such as `***` in a command intended to be copied literally.

## Known 9Router SSE case

In 9Router 0.5.91, `POST /v1/chat/completions` routed through Codex Responses→OpenAI conversion returned `finish_reason` but omitted `[DONE]`. Initial bundle patches checked the wrong source/target orientation and had no effect. The corrected condition used the actual direction (`sourceFormat=OPENAI_RESPONSES`, `targetFormat=OPENAI`); after restart, local plain and forced-tool streaming both returned HTTP 200 and exactly one terminal `[DONE]`. Public Cloudflare path and Roo client behavior were not verified from the server. This case demonstrates why live EOF assertions are mandatory; don't generalize the implementation detail to other versions/routes without rechecking.