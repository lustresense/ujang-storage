---
name: modular-refactoring-wsl-ssh
description: Turnkey React/Tauri refactoring on WSL via SSH.
---

# Modular Refactoring on WSL via SSH

Use when performing multi-wave modular refactoring of a React/Tauri codebase hosted on WSL, executed remotely from a VM via SSH, with automated test validation and contract preservation.

## Core Patterns

### Turnkey SSH Python Script Execution
- Single heredoc Python script reads source, performs regex/AST-based extractions, writes module files, updates imports, adapts test readers, and verifies in one shot.
- Avoids iteration cap exhaustion from repeated SSH round-trips.
- Pattern: extract → write modules → update CanoPi.jsx imports → add wrapper delegates → memoize context → run `npm test` + `npm run build` → commit.

### Test Contract Preservation
Tests read source directly (`readFileSync('src/app/CanoPi.jsx')`) to assert function/component existence.
When extracting components:
1. Keep wrapper delegates in `CanoPi.jsx`: `function Board() { return <KanbanBoard />; }` for each extracted component tests reference.
2. Update test readers to concatenate new modular files: `readFileSync('src/app/CanoPi.jsx') + readFileSync('src/app/Module.jsx')`.
3. Run `npm test` immediately after extraction before committing.

### CSS Modularization with Theme Selector Integrity
When extracting inline CSS (`const CSS = \`...\``):
1. Write full CSS text to `src/app/canopi-base.css`.
2. Add `import './canopi-base.css';` at top of component.
3. Remove `<style>{CSS}</style>` and `const CSS` declaration.
4. **Critical**: Light theme selectors must wrap theme-specific variables in extracted file: `.cp[data-theme="light"]{... --border:#DAE8EB...}` — otherwise esbuild emits `Expected identifier but found "#DAE8EB"` warnings.
5. Run `npm run build` to catch CSS syntax errors.

### Context Memoization for High-Frequency Streams
For React context exposing 100+ properties (model tokens, PTY output, keystrokes, resize):
1. Add `useMemo` to context value with explicit dependency array covering all state fields.
2. Wrap extracted leaf components in `React.memo` where props are stable.
3. Verify with React Profiler that token streaming no longer triggers full-app re-render.

### Wave Decomposition Strategy
- Wave 1: CSS extraction, dead code removal, duplicate deduplication.
- Wave 2: Subcomponent extraction (5-6 view modules) + context memoization.
- Wave 3: Rust backend decomposition (`main.rs` → `model_import.rs`, `supervisor.rs`).
- Wave 4: Code splitting, lazy loading, startup optimization (only if profiling shows benefit).

## Delegation Contract
- Each wave delegated via `delegate_task` with explicit file leases.
- Worker model: `worker` (9Router) for logic/Rust/React/backend.
- Visual QA: `ag/gemini-3.8-flash-high` for CSS/screenshot parity.
- Parent verifies: `npm test` (179/179), `npm run build` (clean), `cargo check` (0 errors), git diff stat.

## Pitfalls
- SSH escaping: use heredoc Python script, not inline shell commands with nested quotes.
- Test readers must be updated before `npm test` runs, or tests will fail.
- `ProviderSetupSection` test assertions reference `function ProviderSetupSection(` — keep wrapper or update test.
- CSS extraction may split `.cp[data-theme="light"]` block; must re-wrap in output file.
- Context memoization dependency array must be exhaustive or stale closures will cause bugs.