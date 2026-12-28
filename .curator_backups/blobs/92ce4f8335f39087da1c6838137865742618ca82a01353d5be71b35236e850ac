# Telegram Topics, Session Registry, and Quiet Notifications

Guidelines for integrating Telegram forum topics, central session indexing in `INDEX.md`, and quiet notification modes in Hermes Agent.

## 1. Topic Key & Session Binding Architecture

- **Topic Key Identity:** Always structure topic routing keys as `(platform:chat_id:thread_id)` (e.g. `telegram:-1004325835124:2`). Forum topics on supergroups carry durable `thread_id` values that uniquely isolate session history.
- **Authoritative Source:** Native Hermes SQLite database (`state.db`) and its `gateway_routing` and `sessions` tables are the sole authoritative source of truth for session bindings. The `INDEX.md` file is a deterministic projection and cache, not an independent state store.
- **Monotonic Aliases:** Assign stable aliases per topic/project on discovery (e.g. `PRJ2-S01`, `DA-S01`, `KH-S01`). Never renumber older sessions when legacy sessions are backfilled.
- **Single NOW Invariant:** Each active topic key possesses at most ONE session with status `NOW` (the session currently bound in `gateway_routing`). All previous sessions on that topic transition to `ARSIP`.
- **Legacy & DM Sessions:** Unassigned 1-on-1 DM sessions (`chat_id: 931592129`) must be preserved in `### Unassigned / Legacy DM Sessions` as `ARSIP`. Never speculate or force DM sessions into group projects without verified metadata.

## 2. Multi-Writer Safety & Atomic Updates

Updating `INDEX.md` while the gateway is actively chatting requires concurrency protection:
1. **File Locking:** Acquire an exclusive non-blocking/blocking lock via `fcntl.flock` on `INDEX.md.lock`.
2. **Atomic Write:** Write the rendered Markdown to a temporary file (`.INDEX.md.tmp`) in the same directory.
3. **Atomic Replace:** Replace `INDEX.md` using POSIX atomic `os.replace` to prevent truncated reads.
4. **Section Preservation:** Ensure all pre-existing sections (`## Registry proyek`, `## Catatan otoritas / konflik sumber`, `## Aturan pemeliharaan`, `## Aturan Versioning & Dokumentasi Wajib`) remain intact during rewriting.

## 3. Automation Lifecycle Hooks

To record sessions automatically without user prompts:
- **Gateway Hooks:** Deploy `HOOK.yaml` + `handler.py` to `~/.hermes/hooks/session-registry/` listening for `session:reset`, `session:start`, `session:end`, `agent:start`, and `gateway:startup`.
- **Shell Hooks:** Add `on_session_start` and `on_session_reset` in `~/.hermes/config.yaml` pointing to `python3 ~/.hermes/scripts/session_registry_manager.py sync` with `hooks_auto_accept: true`.
- **Reconciliation CLI:** Provide an idempotent CLI script (`session_registry_manager.py current <chat_id> <thread_id>`) to immediately answer user queries like "session berapa sekarang?".

## 4. Telegram Quiet Notifications Configuration

When running complex agent workflows, prevent noisy tool-calling notifications and chat spam in Telegram:
- `display.platforms.telegram.notifications: important`: Suppresses push sound on tool-progress, streaming chunks, and status updates (`disable_notification=true`). Only final answers, approval prompts, and slash commands trigger push alerts.
- `display.platforms.telegram.tool_progress: 'off'`: Completely suppresses tool progress breadcrumb bubbles in chat.
- `display.platforms.telegram.interim_assistant_messages: false`: Prevents completed mid-turn updates from sending as separate messages.
- `display.show_commentary: false`: Disables commentary-channel narration.
- **Dynamic Reload:** In Hermes, `_load_gateway_config()` runs on every turn, allowing display configuration in `config.yaml` to take effect immediately on the next inbound message without restarting the gateway process.
- **Lifecycle Guard Note:** Do not attempt `systemctl restart hermes-gateway` from inside tool execution; the Hermes lifecycle guard blocks self-termination commands to prevent SIGTERM from abruptly killing running tool processes.

## 5. Promoting Legacy DM Sessions to Dedicated Project Topics

When a DM session (in `### Unassigned / Legacy DM Sessions`) is actually about an existing project and should have its own forum topic:

### Trigger
- User explicitly requests a dedicated topic for a project
- Session content clearly maps to a project in `## Registry proyek`
- Topic key `telegram:<chat_id>:<thread_id>` already exists but is unassigned

### Workflow (Session 2026-11-15: `DM-3865-S01` → `Projects / Lumabar Open (Topic 3865)`)

1. **Verify project exists in Registry** — read `INDEX.md` project table; confirm `lumabar-open` with path `/home/user_06/projects/lumabar-open`

2. **Update Active Topics Table (`### 1. Ringkasan Topik & Sesi Aktif`)**
   ```markdown
   || Projects / Lumabar Open (Topic 3865) | `telegram:-1004325835124:3865` | `PRJ-LMB-S01` | `20261115_075315_af5a931d` | 1 | Pure native Rust v0.0.2 done, HOLD PO review | 2026-11-15 07:53 WIB ||
   ```
   - Assign monotonic alias: `PRJ-LMB-S01` (project prefix + sequential)
   - Use existing native session ID from DM row
   - Clear 1-line summary reflecting current status

3. **Remove from Unassigned/Legacy DM Sessions** — delete the `DM-3865-S01` row from `### 3. Unassigned / Legacy DM Sessions`

4. **Update `NOW/<project>.md`** — add `Telegram Topic:` line with the topic key and session alias:
   ```
   - **Telegram Topic:** `telegram:-1004325835124:3865` (dedicated Lumabar topic, session `PRJ-LMB-S01`)
   ```

5. **Update Project Registry row timestamp/notes** — refresh `Cek lokasi terakhir` with current WIB timestamp and topic dedication note

6. **Atomic write** — use `INDEX.md.tmp` + `os.replace` with `fcntl.flock` lock (see §2)

### Pitfall
**Don't leave orphan DM row.** Always remove from Unassigned when promoting. The DM session remains in transcript history but is no longer "unassigned."
