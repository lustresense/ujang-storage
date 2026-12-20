# 9Router Next.js SSE Stream Termination & IDE Client Hangs

## Overview
When connecting strict OpenAI SDK clients (e.g. Roo Code, Continue in VS Code) to 9Router v0.5.91 via Cloudflare Tunnel, requests may return `HTTP 200` with chunks streaming in, yet the client hangs permanently in buffering/spinning state ("API Request... 0%").

## Root Cause
In 9Router's compiled bundle (`.next-cli-build/server/chunks/8895.js`), the stream translation layer maps incoming upstream format `OPENAI_RESPONSES` (`c`) to outbound client format `OPENAI` (`o`) (`/v1/chat/completions`).

The SSE completion checks in both the stream transform handler and the EOF `flush` handler only checked conditions for pure passthrough or Responses→Responses streaming. When streaming Chat Completions converted from Responses, 9Router omitted the final terminal frame:
```text
data: [DONE]\n\n
```
Without `data: [DONE]`, clients relying on standard OpenAI SDK stream iterators await additional chunks indefinitely.

## Verified Patch in 9Router Bundle
In `.next-cli-build/server/chunks/8895.js`:

1. **Inner Stream Transform Gate**:
   - Original:
     ```javascript
     if(!N&&(s||o===e.h.OPENAI_RESPONSES&&c===e.h.OPENAI))
     ```
   - Corrected:
     ```javascript
     if(!N&&(s||r&&o===e.h.OPENAI))
     ```

2. **EOF Flush Gate**:
   - Original:
     ```javascript
     if((l||c===e.h.OPENAI&&o===e.h.OPENAI_RESPONSES)&&!N)
     ```
   - Corrected:
     ```javascript
     if((l||c===e.h.OPENAI_RESPONSES&&o===e.h.OPENAI)&&!N)
     ```

3. **Validation & Reload**:
   - Verify bundle syntax: `node --check .next-cli-build/server/chunks/8895.js`
   - Restart service: `systemctl --user restart 9router`
   - Verify with test script: both standard completions and tool-call completions must output `data: [DONE]\n\n` as the terminal chunk.

## Continue for VS Code Integration
- **Auto-Discovery**: Use `"model": "AUTODETECT"` in `config.json` with `"provider": "openai"` and `"apiBase": "https://<domain>/v1"` to pull all 40+ models automatically from `/v1/models`.
- **Anthropic Compatibility**: 9Router supports `POST /v1/messages`. Anthropic SDK clients can connect using the standard 9Router API key via header `x-api-key` and endpoint `https://<domain>/v1`.
