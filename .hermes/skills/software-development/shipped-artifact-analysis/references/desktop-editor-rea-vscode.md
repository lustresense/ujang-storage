# Desktop Editor Reverse Engineering & Architecture: VS Code on Windows

Verified in practice during canoPi UI and code-editor architectural analysis (2026-10-28).

## Host Inspection Pattern (VM/WSL to Windows)
- Path: `C:\Users\<user>\AppData\Local\Programs\Microsoft VS Code`
- Access via WSL mount: `/mnt/c/Users/<user>/AppData/Local/Programs/Microsoft VS Code/`
- Direct Python file reads on `/mnt/c/...` are sub-second; avoid slow PowerShell regex operations on multi-megabyte minified JS/CSS bundles.

## Measured Footprint & Bloat Points
- `Code.exe`: **227.21 MB** binary.
- Total installation directory: **1,039.67 MB (~1.04 GB)**.
- Bundled UI: `out/vs/workbench/workbench.desktop.main.js` (**20.33 MB**), CSS (**1.78 MB**).
- Multi-Process Sprawl: 5–8 OS processes per window (Main, Renderer, GPU, Shared, Extension Host, Pty Host), consuming **300 MB–800 MB+ RAM** idle.

## Code Editing Architecture (Monaco Core)
1. **Buffer Data Structure (Piece-Tree):**
   - Implemented in `vs/editor/common/model/pieceTreeBase`.
   - Combines a Red-Black tree with a Piece Table (Original buffer + Add buffer).
   - Insert/delete operations run in **O(log N)** time without copying large strings or re-indexing array lines.
2. **Virtualized Line Rendering (`.view-lines`):**
   - DOM renders only lines visible in the viewport (~30–50 lines) plus slight overscan.
   - Elements are recycled on scroll (`top: ...px`), preventing DOM explosion in large files.
3. **Syntax Highlighting & Tokenization:**
   - Incremental line-by-line tokenization via `vscode-textmate` (`9.3.2`) + `vscode-oniguruma` (`1.7.0` WASM) and `@vscode/tree-sitter-wasm`.
4. **Diff Engine:**
   - Myers/LCS diff via `@vscode/diff` supporting side-by-side and inline diff with synchronized viewports.

## Lessons for Lightweight Desktop AI Coding Workspaces (Tauri/Rust)
1. **Layout Ergonomics:**
   - VS Code feels uncluttered because all auxiliary panels can be completely collapsed (`Ctrl+B` for sidebar, `Ctrl+J` for bottom panel).
   - Use a zoned grid: Activity Bar (thin 48px rail) + Collapsible Sidebar + Dual-Pane Center (Chat AI + Code/Diff) + Collapsible Dock + Status Bar.
2. **Editor Choice (CodeMirror 6 vs. Monaco):**
   - Monaco brings ~3.5 MB+ minified bundle and worker initialization overhead.
   - **CodeMirror 6** offers ~350 KB modular bundle, instant startup (<20ms), modern virtual DOM line rendering, and clean `@codemirror/merge` for AI diff acceptance, making it the ideal fit for Tauri's <200 MB RAM target.
