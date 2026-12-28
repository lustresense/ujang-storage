# Lumabar Pure Native Rust Architecture
Owner mandate, Telegram Projects Topic 1, active session 20261109_140503_19721a76.
Goal: Build pure native Rust implementation of Lumabar dock for Windows 10/11 without WebView2/Chromium runtime to achieve <15MB RAM footprint.
Reference: docs/REA-SPEC.md and extracted Lumabar Win32 API contracts.
Scope: crates/lumabar-native/*, Cargo.toml workspace configuration.
Acceptance check:
ssh -i /home/agentops/.ssh/id_ed25519_ujang_wsl -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=8 -p 2222 user_06@10.252.173.211 'test -f /home/user_06/projects/lumabar-open/crates/lumabar-native/Cargo.toml && test -f /home/user_06/projects/lumabar-open/crates/lumabar-native/src/main.rs'

Rules:
- Pure Rust, zero WebView2/Chromium dependencies.
- Win32 AppBar registration (top/bottom edge dock, reserve screen headroom).
- Layered transparent borderless window with Win32 message loop.
- DWM blur / Desktop Duplication API glass frame capture.
- Native widgets: clock, system stats (CPU/RAM), battery, app launcher.
- Commits with Dalang WD-Lease trailer.
- Background execution only, no user interruption on Windows host.
