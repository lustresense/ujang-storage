# NOW — canoPi-desktop

Diperbarui: 2026-11-02 03:00 WIB. Snapshot operasional, tanpa versioning/sejarah.

## Fokus
Penyelesaian penuh Wave 1–4 Modular Refactor dan validasi akseptansi native pada branch `feature/v3-workbench-cm6` (remote `origin/feature/v3-workbench-cm6` di commit `20243b1`). Evaluasi Gates A–D dinilai jujur sebagai PARTIAL (lingkungan headless SSH/WSL tanpa interactive Windows desktop session; build, unit tests, RPC contracts, dan static packaging 100% PASS). Aplikasi tetap versi `0.0.1`.

## Status Komponen & Refactor (Waves 1-4 Complete)
- **Wave 1 (`9d1d88a`)**: Ekstraksi 519 baris CSS inline ke `src/app/canopi-base.css`, deduplikasi `AgentCompanion.jsx`, modularisasi `ProviderSetupSection.jsx`.
- **Wave 2 (`ce446ed`)**: Ekstraksi 5 modul view (`KanbanBoard.jsx`, `ActivityDock.jsx`, `ConversationView.jsx`, `CommandPalette.jsx`, `SettingsDrawer.jsx`), memoization context state `A` via `useMemo`.
- **Wave 3 (`3db66ad`)**: Dekomposisi Rust `src-tauri/src/main.rs` menjadi modul `src-tauri/src/model_import.rs` (661 baris), `cargo check` PASS (15 warnings, 0 error).
- **Wave 4 (`7a493e6`)**: Code splitting & lazy loading via `React.lazy()` untuk `KanbanBoard`, `CommandPalette`, dan `SettingsDrawer`. Main JS bundle menyusut dari 1.267 kB ke 1.186 kB (-81 kB).
- **Dokumentasi Refactor (`20243b1`)**: Update benchmark sebelum/sesudah di `docs/MODULARITY_AUDIT_AND_REFACTOR.md`.

## Verifikasi & Benchmark Runtime
- **Vitest Unit Test Suite**: 179/179 PASS (exit 0).
- **Rust Toolchain**: `cargo.exe check` PASS (exit 0, 15 warnings, 0 error).
- **Vite Production Build**: 2.54s, clean 4 split chunks.
- **Engine Binary**: `cnp-engine.exe` (238 MB, SHA256 `63b867f...`, RPC framed protocol v2 verified).
- **LOC Reduksi**: `CanoPi.jsx` 2.800 -> 1.482 baris (-47,1%), `main.rs` 2.656 -> 2.005 baris (-24,5%).
- **Version**: `0.0.1` (Strictly maintained).

## Evaluasi Native Acceptance Gates
- **Gate A (Process Supervision & RPC)**: PARTIAL (Headless: process boots & emits frame; GUI lifecycle needs interactive Windows session).
- **Gate B (WebView2 Integration & Multi-window)**: PARTIAL (Unit tests pass; live browser popup loopback requires Windows desktop).
- **Gate C (OAuth Integration)**: PARTIAL (Protocol, PKCE flow, allowlist pass; browser prompt interaction requires Windows GUI).
- **Gate D (Terminal ConPTY)**: PARTIAL (ConPTY Rust bridge compiles cleanly; interactive xterm PTY keystrokes require interactive display).
- **Gate E (Visual Parity & Regression)**: PASS (179/179 tests pass, Vite build clean, 36 surfaces mapped, dark teal design intact).

## Blocker & Next Actions
- Tidak ada blocker kode. Seluruh 4 wave tuntas, terverifikasi, dan ter-push ke GitHub remote `canopi-dev`.
- Verifikasi interaktif Gates A–D dapat diuji saat Owner membuka aplikasi secara live di sesi desktop Windows native.
