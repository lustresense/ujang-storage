# Bun Standalone Binary Unpacking & Agentic Architecture Patterns

Reference for static analysis and reverse engineering of Bun-compiled agentic binaries (e.g. Claude Code CLI, OMP / Oh-My-Pi, and similar tools).

## 1. Bun Standalone Executable Binary Layout

Bun compiles JavaScript/TypeScript into a standalone executable (PE on Windows, ELF on Linux, Mach-O on macOS) by appending a module graph and trailer to the Bun base binary.

### Trailer & Offsets Specification
- **Trailer Magic:** `\n---- Bun! ----\n` (16 bytes, ASCII).
- **Trailer Location:** Scan from end of file backwards for `b"\n---- Bun! ----\n"`.
- **Offsets Struct:** Exactly 32 bytes preceding the trailer (`trailer_offset - 32`):
  ```python
  # struct unpack: '<QIIIIII' (little-endian)
  (byte_count, modules_ptr_offset, modules_ptr_length, entry_point_id, argv_ptr_offset, argv_ptr_length, flags) = struct.unpack_from('<QIIIIII', binary_bytes, trailer_offset - 32)
  ```
- **Graph Base Offset:** `graph_start = (trailer_offset - 32) - byte_count`.

### Module Record Structure (`CompiledModuleGraphFile`)
- Record size is typically **52 bytes** (or 56 bytes depending on padding).
- Total records: `modules_ptr_length // record_size`.
- Fields per record:
  - `name`: StringPointer (`u32 offset, u32 length`)
  - `contents`: StringPointer (`u32 offset, u32 length`)
  - `sourcemap`: StringPointer (`u32 offset, u32 length`)
  - `bytecode`: StringPointer (`u32 offset, u32 length`)
  - `module_info`: StringPointer (`u32 offset, u32 length`)
  - `bytecode_origin_path`: StringPointer (`u32 offset, u32 length`)
  - `encoding`: `u8` at offset +48 (0 = binary/utf8, 1 = Latin-1, 2 = UTF-16LE)
  - `loader`: `u8` at offset +49
  - `module_format`: `u8` at offset +50 (0 = None, 1 = ESM, 2 = CJS)
  - `side`: `u8` at offset +51 (0 = Server, 1 = Client)

### Decoding & Decompression Pitfall
- Embedded modules with `.zst` extensions or starting with magic bytes `28 b5 2f fd` are Zstandard-compressed frames.
- Standard UTF-8 decode will fail with `UnicodeDecodeError`.
- **Decompression:** Use `libzstd` via `ctypes` (`ZSTD_getFrameContentSize`, `ZSTD_decompress`) before decoding to UTF-8.

---

## 2. Core Agentic Architecture Patterns

### Pattern A: Static Breakpoint KV-Caching (Claude Code)
- **Mechanism:** Delimiter `__SYSTEM_PROMPT_STATIC_BREAKPOINT__` splits static system instructions from dynamic turn context.
- **Goal:** Maximizes prompt caching hit rates across multi-turn sessions by guaranteeing the prefix tokens remain byte-identical regardless of session date, cwd, or git branch.

### Pattern B: Deferred Tool Catalog (`defer_loading` + `ToolSearch`)
- **Mechanism:** MCP and extension tools are registered with `defer_loading: true`. The LLM only receives tool names/descriptions in a lightweight catalog.
- **Dynamic Fetch:** When a tool is needed, the model calls `ToolSearch` to fetch the complete parameter JSON schema just-in-time into the subsequent turn context.
- **Benefit:** Prevents context window explosion and token wastage when workspaces have dozens or hundreds of MCP tools.

### Pattern C: Dynamic Model Handoff (`prewalk`) (OMP)
- **Mechanism:** Dual-model orchestration within a single session.
- **Trigger:** Sesi starts with an expensive reasoning/planning model (`--plan` or `--slow`). The loop tracks tool results; once a plan/todo list exists and the first mutation tool (`edit` or `write`) is called, `advanceAtTurnEnd` hot-swaps the active model to a fast/cheap executor (`--smol`).
- **Safety:** Steers the model with checklist context (`prewalk-checklist`) to prevent drift during handoff.

### Pattern D: Eager Todo Tracking & Mid-Run Nudging
- **Prelude:** Forces the agent to initialize a structured todo before executing deep file changes.
- **Threshold Nudge:** If $N \ge 12$ consecutive tool calls occur without updating the todo status, an internal nudge (`mid-run-todo-nudge`) is injected into the conversation.
- **Completion Guard:** Rejects agent completion while items remain in `pending` or `in_progress`, prompting continuation unless the assistant is waiting on user input.

### Pattern E: RPC-UI Bridge for GUI Workbenches
- **Mode:** Dedicated `--mode rpc-ui` exposing bidirectional JSON-RPC over `stdio`.
- **Decoupling:** Emits structured events (`session_event`, `diff`, `plan_proposal`, `tool_activity`) rather than raw terminal ANSI escape sequences, allowing clean embedding in Tauri/Electron frontends.
