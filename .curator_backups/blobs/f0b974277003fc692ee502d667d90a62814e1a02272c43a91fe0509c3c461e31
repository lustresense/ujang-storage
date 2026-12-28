# Antigravity Tool Calling & Stream Stall Failure Points (Roo Code, Gemini Flash, 9Router)

This reference documents the exact failure points when executing tool calls against Google Antigravity (`ag/gemini-3.8-flash-high`) via 9Router (v0.5.69):

---

## 1. Schema Validation Rejection (`mode: "VALIDATED"`)

### Mechanism
In 9Router's Antigravity adapter (`8499.js`), whenever tools are present in the request payload, 9Router injects:
```json
"toolConfig": {
  "functionCallingConfig": { "mode": "VALIDATED" }
}
```

### Failure Point
- IDE clients like Roo Code, Cline, or Cursor construct JSON Schema specifications following Draft 7 / Draft 2020-12 conventions.
- These schemas frequently include keywords such as `additionalProperties`, `anyOf`, `$schema`, or type unions (`type: ["string", "null"]`).
- Under `VALIDATED` mode, Google's Cloud Code / Antigravity upstream enforces strict OpenAPI 3.0 subset adherence.
- Unsupported schema constructs trigger an immediate upstream rejection (HTTP 400) or cause the upstream to discard the function declaration entirely.

---

## 2. Multi-turn `thoughtSignature` Desynchronization

### Mechanism
- Google Antigravity models (Gemini 3.8 Flash High) require cryptographic thought signatures (`thoughtSignature`) associated with internal reasoning blocks and preceding function calls.
- In 9Router v0.5.69, incoming history parts are filtered:
  ```javascript
  a.parts?.filter(a => (!a.thought || !a.functionCall) && (!a.thoughtSignature || !a.functionCall || !a.text))
  ```
- If a function call ID does not match the local in-memory session mapping (`(0, n.el)(b, g)`), the signature is replaced with a dummy fallback (`m.bf`) or stripped.

### Failure Point
- Upstream Google API verifies that `thoughtSignature` strictly matches the model family and original conversation context.
- When an IDE client submits multi-turn context where previous tool executions have modified or dummy signatures, Google's upstream drops the generation stream mid-flight.
- *Upstream Fix*: Resolved in 9Router v0.5.80 (commit `bc3be0c`: `fix(antigravity): scope cached thought signatures to the model family`).

---

## 3. Stream Stall (Infinite Spinning in IDE Client)

### Mechanism
- When upstream Google Antigravity encounters an unhandled tool schema error or signature drop, it terminates the SSE connection without completing the generation chunk.

### Failure Point
- 9Router v0.5.69 terminates the client HTTP connection without sending an in-band error frame or a terminal `data: [DONE]` SSE event.
- IDE clients (like Roo Code) remain suspended in their fetch promise listener, resulting in an indefinite UI loading spinner ("stream stall").
- Plain text chat completions succeed because they bypass `functionCallingConfig: { mode: "VALIDATED" }`, carry no tool parameter schemas, and do not trigger multi-turn function call signature checks.
