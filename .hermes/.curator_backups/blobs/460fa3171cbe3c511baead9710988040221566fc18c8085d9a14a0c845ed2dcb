# Agent Memory & Storage Engine Adaptation for Desktop Architectures

Guidance for evaluating, auditing, and adapting embedded memory engines (such as `memvid`, SQLite, Tantivy, or flat markdown stores) into native desktop agent runtimes (such as canoPi / Tauri).

## 1. The "Beyond the README" Audit Rule
When evaluating an external library or storage engine to replace fragmented agent files (`MEMORY.md`, `USER.md`, `state.db`), never rely on high-level README marketing claims (e.g., "serverless", "single file", "instant RAG"). Audit the internal `src/` code for:
- **Locking & Concurrency:** Check `FileLock` / OS-level file descriptor locks. Engines with strict exclusive write locks (like `memvid-core` or exclusive SQLite WAL) will error or panic if multiple subagents or background workers write simultaneously.
- **Dependency Weight & C++ Bloat:** Check `Cargo.toml` features. Embeddings modules (ONNX Runtime, LibTorch) bring massive binary inflation and memory overhead. For lean desktop runtimes (<100 MB target), strip default features and use pure-Rust flags (e.g. `features = ["lex", "temporal_track"]`).
- **Semantic Representation vs Raw Chunks:** Inspect the schema structs (e.g. `MemoryCard`). A viable memory layer must support atomic slots, entities, polarities (positive/negative preference), and versioning relations (`Sets`, `Updates`, `Extends`, `Retracts`) rather than merely dumping text chunks into a vector index.

## 2. Zero-Lock Contention Actor Architecture
To safely use single-file embedded engines with strict OS locks in multi-agent desktop runtimes:
```
[UI / Worker 1 / Subagent 2]
         │ (Tauri IPC commands: async)
         ▼
[tokio::sync::mpsc::channel (MemoryCommand)]
         │ (Queue FIFO: PutCard, AppendTurn, Search)
         ▼
[Dedicated Actor Thread: Single Mutex<Engine>]
   ├── Write: Append WAL memory buffer (in-memory, sub-millisecond)
   ├── Read: Served via in-memory Track / Read-Only snapshot
   └── Flush: Micro-batch commit ke disk (.mv2) per tick (500ms / akhir turn)
```
- Never open multiple writable handles across threads or processes.
- Route all mutations through a single FIFO Actor channel.
- Separate concerns into 2 physical files:
  1. `~/.app/user_profile.mv2`: Global user facts, preferences, persona across workspaces.
  2. `<project>/.app/workspace.mv2`: Session transcript, project facts, git decisions.

## 3. Dual-Layer Persona & Behavior UX (Novice vs Expert Parity)
Avoid fragmenting the user base between "code-first prompt engineers" and "casual users". Both should produce identical structured memory representations:
- **Novice Layer (Visual Controls):**
  - Archetypes (Reviewer, Builder, Architect).
  - Autonomy levels (Autonomous with verification vs Ask on write).
  - Fact extraction box: User enters natural language facts; backend extracts into `MemoryCard` slots (`entity: "user"`, `slot: "affiliation"`, `value: "PENS"`).
- **Expert Layer (Raw Editing):**
  - Live CodeMirror editor for raw SOUL / Markdown rules.
  - Active Memory Card inspector to manually retract or update specific entity slots.
- **Unified Compiler:**
  - Both layers compile into the same structured `MemoryCard` records.
  - System prompt generation queries `get_preferences()` and `get_entity_memories()`, ensuring consistent LLM behavior regardless of setup method.

## 4. Built-in Token Saver & Response Density Tiers
In desktop agents where LLM output tokens represent the highest cost and context window churn:
- **Built-in Density Slider:**
  - *Tier 1 (Normal):* Natural dialogue, full explanations (100% tokens).
  - *Tier 2 (Terse):* Direct technical answers, zero greetings/filler (~70% tokens).
  - *Tier 3 (Caveman/Telegraphic):* Conjunction-stripped telegraphic style, pattern `[thing] [action] [reason] [next step]` (~35% tokens, 60-70% savings).
  - *Tier 4 (Headless/Worker):* Pure diffs, shell commands, and exit codes (~15% tokens).
- **Dynamic Auto-Clarity:**
  - The runtime automatically suspends compressed/telegraphic mode for security warnings, destructive file operations, and complex multi-step sequences to prevent ambiguity misreads, then seamlessly resumes.
- **Visual Feedback:**
  - Display live tokens saved / cost reduced in the application statusbar to reinforce the value of compressed modes.
