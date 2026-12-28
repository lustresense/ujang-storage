# IDE OpenAI-Compatible Gateway Debugging Checklist

Use for Roo Code, Codex, Cline, Cursor, or similar clients stuck waiting on a custom OpenAI-compatible gateway.

## Do not jump to a cause

A screenshot showing `API Request...` or 0% proves only that the IDE is waiting. A successful model-list request proves reachability and auth, not chat compatibility. A successful non-streaming completion does not prove streaming compatibility. A missing `data: [DONE]` in one response is an anomaly to investigate, not automatically the cause of an IDE hang. A server-to-own-public-domain 403 can be Cloudflare hairpin/security behavior and does not prove the laptop is blocked.

## Evidence sequence

1. On the affected laptop/network, use the same domain, key, and model as the IDE.
2. Test `/v1/models`, non-streaming completion, and streaming completion independently.
3. Test the exact route used by the client: Roo often uses `/chat/completions`; Codex custom providers may use `/responses`. Never transfer a result from one endpoint to another.
4. For streaming, capture the body through EOF; note HTTP status, text chunks, `finish_reason`, final SSE event/terminator, and whether the call returns or is cancelled.
5. Correlate request timestamp, route, model, and completion/cancellation with gateway/tunnel logs. Busy logs may contain unrelated traffic; do not attribute a nearby request without a distinctive match.
6. Inspect the actual active source-to-target format converter and all terminal-event branches before patching. Some branches synthesize `[DONE]`, others may rely on upstream EOF or pass-through behavior.
7. Compare against IDE extension output/network traces. If no uniquely matched request reaches the gateway, focus on client URL/proxy/DNS/network. If gateway completes the matched request but IDE hangs, inspect stream framing, headers, and client parser.
8. If the user refuses another manual retry until root cause is established, continue with read-only source/log correlation; do not ask them to repeat generic probes.

## Safe PowerShell habits

- Use `Invoke-WebRequest -UseBasicParsing` in Windows PowerShell for basic HTTP probes to avoid legacy HTML parser prompts.
- Keep keys in an environment variable such as `$env:RKEY`; interpolate with `"Authorization: Bearer $env:RKEY"` or `@{ Authorization = "Bearer $env:RKEY" }`.
- Never put `***` in a runnable header; it is a literal placeholder, not magic redaction. Never ask the user to paste a key into chat or command history.
- For `curl.exe` JSON body quoting problems, write JSON UTF-8 without BOM to a temporary file and pass `--data-binary "@file"`.
- Interpret pasted response output directly; do not ask the user to find a terminator if their pasted output visibly ends before it.

## Known 9Router evidence example (2026-09-27)

Observed from the laptop: authenticated `/v1/models` returned HTTP 200; non-streaming `/chat/completions` returned HTTP 200 and `OK`; streaming `/chat/completions` returned HTTP 200 and text `OK`, then a `finish_reason: "stop"` chunk and EOF with no visible `data: [DONE]`. This establishes a stream-framing anomaly for that response, not the cause of Roo's indefinite wait. The Codex `/responses` route requires its own laptop-side streaming test.

Observed from the server: local streaming `/chat/completions` likewise returned HTTP 200 with no `[DONE]`; server-to-public-domain request received Cloudflare HTTP 403/code 1010 while the laptop's authenticated domain request succeeded. The server-side public-domain failure is not evidence of laptop failure. Logs were busy with unrelated clients, and no Roo request was uniquely matched; root cause remained unresolved. Do not present the anomaly as confirmed root cause or patch without tighter correlation.

## Reporting

State confirmed facts, hypotheses, and unknowns separately. If root cause is not isolated, say what evidence is still missing and do not imply a patch or fix. Do not restart or patch a gateway as a speculative experiment; preserve backups and validate the identical failing route if a justified patch is eventually made.
