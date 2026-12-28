# Codex Luna-Max 503 Rejection & Gateway Fallback Cascade

## Incident Context (September 2026)

When using 9Router connected to a ChatGPT Codex personal account, attempting to route requests to `cx/gpt-5.6-luna-max` triggers an immediate upstream HTTP 400 from OpenAI/Codex:
```json
{"detail": "The 'gpt-5.6-luna-max' model is not supported when using Codex with a ChatGPT account."}
```
9Router translates this upstream error into an HTTP 503 Internal Server Error:
```text
openai.InternalServerError: Error code: 503 - {'error': {'message': '[codex/gpt-5.6-luna-max] [400]: {"detail":"The \'gpt-5.6-luna-max\' model is not supported when using Codex with a ChatGPT account."} (reset after 30s)'}}
```

## Gateway Fallback Behavior

Hermes Gateway detects the 503 failure and automatically triggers the configured `fallback_providers` (e.g., `ag/gemini-3.8-flash-high`):
- `fallback_active: true` is recorded in the session runtime config.
- The session continues operating under the fallback model.

## User Perception & Injected Switch Notes

1. Whenever a session model switch or fallback occurs, Hermes Gateway prepends an advisory notice to the prompt:
   ```text
   [Note: model was just switched from <modelA> to <modelB> via <provider>. Adjust your self-identification accordingly.]
   ```
2. If the user interacts with the Telegram model picker or if a stuck model override persists, this note is repeatedly displayed.
3. Users frequently misunderstand this note as the AI agent unilaterally deciding to switch its own model.

## Diagnostic & Remediation Steps

1. Inspect gateway service logs:
   ```bash
   journalctl --user -u hermes-gateway.service -n 50 --no-pager
   ```
2. Verify if the upstream gateway threw model-unsupported errors.
3. Inform the user clearly:
   - The LLM does not switch models autonomously.
   - The switch was triggered by gateway fallback following an upstream 503 error.
4. Provide immediate recovery syntax for Telegram:
   ```text
   /model cx/gpt-5.6-terra
   ```
