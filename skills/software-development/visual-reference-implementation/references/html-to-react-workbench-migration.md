# HTML Prototype to React/Tauri Workbench Migration Checklist

Detailed technical lessons, layout pitfalls, and verification patterns when migrating an approved HTML/CSS visual reference into a production React and Tauri desktop application.

## 1. Source of Truth & Audit Protocol
- **HTML is the Visual & UX Source of Truth:** When a user or designer provides an approved HTML reference (e.g. `canoPi-workbench-providers-v3.html`), the deliverable is replacing the frontend shell with that exact visual and interactive architecture, not grafting isolated modes into legacy markup.
- **Pre-Migration Audit (MATCH / MISMATCH / MISSING):** Before writing code, audit every view and component:
  - MATCH: elements already aligned in typography, DOM structure, and semantics.
  - MISMATCH: existing elements using legacy wrapper classes, redundant extra titlebars, or conflicting CSS tokens.
  - MISSING: views, overlays, inspector tabs, and subcomponents present in the HTML that are absent in React.
- **Zero Iframe / Zero Mock Scripts:** Port CSS tokens and components cleanly into React state and modular CSS. Do not embed raw HTML in iframes or rely on demo JavaScript in production.

## 2. Flexbox Nesting & CodeMirror Expansion Pitfall
- **Intermediate Flex Wrapper Collapse:** In a multi-level layout (`#stage` -> `#stageBody` -> `<main className="work">` -> `<div className="workarea">` -> `.duopane`), if any intermediate element retains default `flex: 0 1 auto`, child elements will fail to expand horizontally and collapse into narrow columns, leaving an empty blank area on the right.
- **Fix:** Explicitly set `#stageBody > .work { flex: 1; width: 100%; height: 100%; min-width: 0; min-height: 0; display: flex; flex-direction: column; }` and ensure `.duopane` and `.editor-surface` have `flex: 1; min-width: 0;`.
- **Side Panel Anchoring:** Fixed-width sidebars or companion panels (e.g. `.agent-companion`) should use `flex: 0 0 300px; width: 300px; max-width: 35%; min-width: 260px;` so the primary code editor occupies the majority of the horizontal viewport (e.g. 700px+ on 1440px displays).

## 3. React Refs vs State Store Collisions
- **Ref Reuse Hazard:** Never attach a cache/state ref (e.g. `scrollRef = useRef({})` storing `{ [key]: scrollPosition }`) as a JSX DOM element ref (`<div ref={scrollRef}>`).
- **Failure Mode:** React overwrites `.current` with the DOM node upon render and sets `.current = null` upon unmount, causing unmount handlers like `() => { scrollRef.current[key] = el.scrollTop; }` to throw `TypeError: Cannot set properties of null` or `Cannot read properties of null`.
- **Fix:** Separate DOM element refs from data storage refs.

## 4. Multi-Buffer Dirty State Preservation Across View Toggles
- **Independent Buffer Dictionaries:** Store `editorBuffers` (working copy), `baselineBuffers` (original clean copy), and `dirtyBuffers` (set of modified keys) in top-level state.
- **State Preservation Lifecycle:**
  1. Editing in CodeMirror updates `editorBuffers[file]`.
  2. Toggling Diff View renders `CodeMirrorDiff` comparing `baselineBuffers[file]` vs `editorBuffers[file]`.
  3. Switching active tabs or returning to Editor View reads directly from `editorBuffers[file]`.
  4. Dirty indicators (`●`), selection, and edits persist across all layout and mode switches without data loss.

## 5. Headless VM to Windows Host Tauri Compilation & Execution
- **Cargo 9P Lockfile Error:** Running Windows `cargo.exe` inside WSL on shared `\\wsl.localhost` drives fails with `os error -2147024895 (Incorrect function)`.
  - *Fix:* Create `.cargo/config.toml` in `src-tauri` setting `target-dir = "C:/Users/.../AppData/Local/Temp/canopi-target"` on native NTFS and `incremental = false`.
- **Session 0 Non-Interactive WebView2 Crash:** Launching Windows GUI/Tauri apps from headless SSH fails with `WebView2 error: Invalid window handle (HRESULT 0x80070578)`.
  - *Fix:* Use Windows Task Scheduler (`schtasks.exe /Create /TN "RunApp" /TR "..." /SC ONCE /ST 00:00 /IT /F` followed by `schtasks.exe /Run /TN "RunApp"`) to attach to the active interactive user Console Session 1 (`WinSta0\Default`). Capture the live desktop window via a secondary Session 1 task.
