# NOW — Lumabar Open (`lumabar-open`)

Snapshot status operasional terkini (tanpa versioning, in-place update).
Terakhir diperbarui: 2026-11-15 08:27 WIB

## Status
- **Fase:** Pure Native Rust Implementation Terverifikasi (v0.0.2).
- **Host / Lokasi:** WSL `/home/user_06/projects/lumabar-open` (target Windows 10/11 x64).
- **Binary Windows Native:** `C:\Users\USER 06\AppData\Local\Temp\lumabar-native-target\debug\lumabar-native.exe` (212 KB).
- **Git Commit:** `7b041b2` (branch `main`).
- **Dalang Mandat:** `m20261110-054702` (3/3 task DONE, status HOLD for PO review).
- **Telegram Topic:** `telegram:-1004325835124:3865` (dedicated Lumabar topic, session `PRJ-LMB-S01`).

## Hasil Pengukuran RAM Riil (Windows 11 Runtime)
* **Binary Size:** `212 KB` (vs Tauri 13 MB)
* **Private Memory (Task Manager):** `1.29 MB` (vs Tauri 4.41 MB)
* **Working Set Total:** `7.75 MB` (vs Tauri 147.4 MB)
* **Child Processes / WebView2:** **0** (Pure Win32 native, zero Chromium)

## Komponen Terverifikasi
1. `crates/lumabar-native/src/appbar.rs`: Win32 `SHAppBarMessage` edge dock snap & headroom reservation.
2. `crates/lumabar-native/src/window.rs`: Layered borderless window (`WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_TOPMOST`) + DWM acrylic.
3. `crates/lumabar-native/src/glass.rs`: DXGI Output Duplication + GDI fallback + sleep-on-idle policy (`glass_backdrop_can_sleep`).
4. `crates/lumabar-native/src/widgets/`: Native widgets (CPU via `GetSystemTimes`, RAM via `GlobalMemoryStatusEx`, Clock, Battery).

## Next Action
1. Review Owner (`/dalang unhold`).
2. Implementasi renderer ikon aplikasi pinned dan tray icon.
