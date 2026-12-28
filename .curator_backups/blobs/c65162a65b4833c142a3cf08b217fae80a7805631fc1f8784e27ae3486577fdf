# Context Overflow & Compression Exhaustion Auto-Reset

## Symptom
User starts a turn in a seemingly new session or channel, but encounters or references an auto-reset message:
`🔄 Session auto-reset — the conversation exceeded the maximum context size and could not be compressed further. Your next message will start a fresh session.`
User confusion: "Why is context compaction happening when this is a brand new session?"

## Root Cause Mechanism
1. **Oversized Tool Payload in Preceding Session:**
   - In a previous turn or session, a tool returned a massive single output (e.g. `vision_analyze` returning 1.8M+ characters of base64 data, or unpaginated `session_search` / file dumps).
2. **Provider Limit Rejection:**
   - On the next turn of that session, total request tokens exceed the provider's max context window (e.g. 1,048,576 tokens on Gemini), triggering HTTP 400 (`The input token count exceeds the maximum number of tokens allowed`).
3. **Compression Failure (No Progress):**
   - The conversation loop initiates context compression. Because the huge payload is trapped in a single tool call or protected tail/head turn, the LLM compression prompt makes no progress or fails.
4. **Compression Exhaustion:**
   - After 3 failed compression attempts, `compression_exhausted` is flagged.
5. **Gateway Auto-Reset & Telegram Banner:**
   - The gateway intercepts `compression_exhausted`, calls `reset_session()`, points the channel/topic binding to a clean session, and appends the auto-reset message to the platform response.
6. **Fresh Turn Context:**
   - When the user subsequently sends a message, they are in the new session (`history=0`). The user reads the previous auto-reset message and mistakenly assumes the new session just compacted.

## Diagnostic Steps
1. **Verify Current Turn History:**
   - Check `~/.hermes/logs/agent.log` for the active turn context (`history=0` confirms the current session is fresh).
2. **Trace the Preceding Auto-Reset:**
   - Check `~/.hermes/logs/gateway.log` for `Auto-resetting session <SESSION_ID> after compression exhaustion.`
3. **Identify the Bloated Tool Call:**
   - Search the old session ID in `~/.hermes/logs/agent.log` for `tool <name> completed (...) chars` or HTTP 400 errors.
4. **Explain Concisely to User:**
   - State that the reset happened to the *preceding* session due to tool payload overflow, and that the current session is fresh with zero history.
