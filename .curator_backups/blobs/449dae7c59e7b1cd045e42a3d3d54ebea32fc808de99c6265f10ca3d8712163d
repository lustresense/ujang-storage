# Telegram Forum Topic Guarding

Guidelines for enforcing strict project scope per Telegram forum topic / thread in supergroups.

## Background & Problem
In Telegram supergroups with forum topics enabled, each thread is assigned a specific project (e.g. Topic 8 for Khatmine, Topic 2 for PA, Topic 5 for Daily Assistant). When switching contexts, users frequently paste handoff notes, session IDs, or prompts from another project into the wrong thread.

If the agent blindly follows off-topic instructions:
- State, session history, and task tracking get mixed up across different projects.
- Registry tables in `INDEX.md` map irrelevant sessions to the topic.
- Unrelated code, tests, or SSH commands run on the wrong repository.

## Operational Protocol

1. **Verify Topic Mapping First:**
   - On every inbound turn in a forum topic (`platform:telegram:chat_id:thread_id`), verify the thread's designated project from `INDEX.md` or `session_registry_manager.py` / `TOPIC_CONFIG_MAP`.
   
2. **Detect Cross-Topic Drift:**
   - Check if the user's message/request mentions or quotes a completely different project (e.g. PA Sketchbook keywords while in Topic 8 Khatmine).
   - Recognize accidental copy-pastes (quotes starting with `'Session ID ini: ...'`, handoff summaries, or foreign project paths).

3. **Immediate Interruption & Re-steering:**
   - Do NOT execute heavy tool calls, plans, or code changes for the foreign project.
   - Restate the thread's assigned project in one concise sentence.
   - Alert the Owner of the detected topic mismatch:
     *Example:* "Topic 8 khusus proyek Khatmine. Pembahasan ini terkait PA Sketchbook. Mau lanjut PA di Topic 2, atau tetap bahas Khatmine di sini?"
   - Await Owner confirmation or immediately steer back to the thread's assigned project.

4. **Synchronize Registry Metadata:**
   - Keep `INDEX.md` and `TOPIC_CONFIG_MAP` updated so the thread title accurately reflects the project name (e.g. `Projects / Khatmine (Topic 8)` instead of generic `Topic 8`).
