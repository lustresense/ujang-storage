# 9Router SSE Stream Termination & Missing `[DONE]` Bug

## Problem & Symptoms
When routing OpenAI-compatible client requests (such as Roo Code, Codex IDE extensions, Continue, or Cline) through 9Router with upstream Codex or Responses-based models (`cx/gpt-5.6-terra`, `cx/gpt-6-luna`), the client stream hangs indefinitely ("API Request...", spinner at 0%, or endless buffering) even though:
1. Base URL (`https://<domain>/v1`) and API key return `HTTP 200`.
2. Model generates tokens successfully and logs show `DONE`.
3. Non-streaming requests work fine.

## Root Cause
In 9Router (`.next-cli-build/server/chunks/8895.js`), 9Router receives upstream events in `OPENAI_RESPONSES` format and transforms them into `OPENAI` (`/v1/chat/completions`) chunk format (`chat.completion.chunk`).

When upstream sends the EOF or `done` signal, 9Router's internal streaming gate checked:
```javascript
// Variable definitions:
// c = sourceFormat (e.g. OPENAI_RESPONSES)
// o = targetFormat (e.g. OPENAI)
// r = c === OPENAI_RESPONSES
// s = r && o === OPENAI_RESPONSES (only true if target is ALSO Responses!)

// Buggy condition in chunk processing:
if (!N && (s || o === e.h.OPENAI_RESPONSES && c === e.h.OPENAI)) {
  let a = "data: [DONE]\n\n";
  ...
}

// Buggy condition in flush():
let l = c === e.h.OPENAI_RESPONSES && o === e.h.OPENAI_RESPONSES;
if (l && !M && !N) {
  let b = "data: [DONE]\n\n";
  ...
}
```

Because `s` and `l` require `targetFormat === OPENAI_RESPONSES`, requests hitting `/v1/chat/completions` (where `targetFormat === OPENAI`) completely bypassed enqueuing `data: [DONE]\n\n`. The HTTP chunked stream closed cleanly, but strict OpenAI SDK clients waiting specifically for the standard `data: [DONE]` SSE delimiter remained stuck buffering.

## Remediation & Patch

In 9Router's compiled bundle (`.next-cli-build/server/chunks/8895.js`):
1. Locate the stream chunk done check and add `(s || (r && o === e.h.OPENAI))`:
   ```javascript
   if (!N && (s || (r && o === e.h.OPENAI))) {
     let a = "data: [DONE]\n\n";
     q?.appendConvertedChunk?.(a), f.enqueue(k.encode(a));
   }
   ```
2. Locate the `flush(a)` handler and ensure EOF sends `[DONE]` when translating `OPENAI_RESPONSES` to `OPENAI`:
   ```javascript
   if ((l || (c === e.h.OPENAI_RESPONSES && o === e.h.OPENAI)) && !N) {
     let b = "data: [DONE]\n\n";
     q?.appendConvertedChunk?.(b), a.enqueue(k.encode(b)), M = !0, N = !0;
   }
   ```
3. Validate syntax:
   ```bash
   node --check /path/to/8895.js
   ```
4. Restart service:
   ```bash
   systemctl --user restart 9router
   ```
5. Verify with a streaming test:
   Ensure the response body ends with `data: [DONE]\n\n`.
