# Desktop & WebView2 Hybrid Runtime Footprint Audit

Reference guide for evaluating and auditing desktop hybrid applications (Tauri v1/v2, Electron, Wails) when analyzing competitor/shipped software or designing lean desktop applications (such as canoPi, targeting <100 MB RAM).

## Why "Tauri/Rust" Apps Can Still Hit 200–350+ MB RAM

A common misconception is that building with Rust/Tauri guarantees a tiny ~30 MB RAM footprint. While the compiled native host binary is lean (~10–15 MB), the UI runs on the platform web engine (Windows Microsoft Edge WebView2 / Chromium). The runtime cost is dominated by how webviews, processes, and graphics contexts are orchestrated.

### 1. Multi-Webview Process Duplication (Eager Window Allocation)
- **The Pitfall:** In `tauri.conf.json`, defining multiple windows (e.g., separate windows for notch, dock, overlay, settings) with eager startup instantiation.
- **Under the Hood:** On Windows, Microsoft Edge WebView2 allocates separate Chromium renderer processes (`msedgewebview2.exe`) for distinct webviews. If an app runs 4 windows, it instantiates:
  - 1 Host Browser Coordinator
  - 1 Chromium GPU Process
  - 3–4 V8 Renderer Processes (each running its own JS heap, DOM, React/framework instances, and animations)
  - Network & Utility/Crashpad processes
- **Memory Impact:** ~35–50 MB base private working set *per active renderer*. 4 eager windows = ~160 MB in renderers alone.
- **Lean Architecture Remedy:** Lazy-load non-primary windows (e.g., Settings, popups) with `create: false`, initialize on demand off the UI thread (`spawn_blocking`), and destroy on close rather than merely hiding.

### 2. Large Layered Transparent Viewports & GPU Buffers
- **The Pitfall:** Transparent fullscreen or wide viewports (`transparent: true`, `alwaysOnTop: true`, DWM blur/acrylic/Mica via `window-vibrancy`).
- **Under the Hood:** Chromium GPU process must allocate and compose high-resolution 32-bit RGBA backbuffers for layered windows (e.g., 1920x1080 overlay + 1920x600 dock).
- **Memory Impact:** 60–100+ MB allocated inside the WebView2 GPU process and shared commit charge.
- **Lean Architecture Remedy:** Restrict window bounding boxes tightly to actual interactive bounds using OS window regions (`SetWindowRgn`) or dynamic sizing, rather than spanning full displays with transparent padding.

### 3. Backend Busy-Polling Loops Thrashing V8 GC
- **The Pitfall:** Rust backends running detached `std::thread::spawn` loops with tight sleeps (32ms, 64ms, 150ms) polling OS state (volume, active window, brightness) and broadcasting via Tauri IPC `emit()`.
- **Under the Hood:** Constant IPC events force V8 message pumps to wake up, process serialized JSON, trigger React re-renders, and prevent JavaScript garbage collection from entering deep idle.
- **Memory Impact:** Continuous 20–50 MB heap churn, background CPU wakeups, and high working-set retention.
- **Lean Architecture Remedy:** Pure event-driven OS listeners (e.g., Windows `IAudioEndpointVolumeCallback`, `WmiMonitorBrightnessEvent`, `WinEventProc`) that remain silent until state actually changes.

### 4. IPC Base64 Asset Ingestion
- **The Pitfall:** Passing executable icons, file previews, or thumbnails from native backend to frontend encoded as Base64 strings over JSON IPC.
- **Under the Hood:** 33% size inflation over wire, plus immutable string retention in JavaScript heap and React component state.
- **Lean Architecture Remedy:** Custom asset protocols (Tauri `register_uri_scheme_protocol` or stream responses) so WebView loads binary textures directly without keeping raw strings in JS memory.

### 5. Windows Antivirus Heuristics on Deep UI Mods
- **Credential Access Flags:** Global `WH_KEYBOARD_LL` hooks installed for dock hotkeys (e.g., `Win+1-9`) match keylogger behavior and trigger Defender `Behavior:Win32/CredentialAccess.A!ml`.
- **Mitigation:** Only install global hooks on-demand while the specific feature is enabled; remove hook immediately when disabled or in settings.
- **SmartScreen / Heuristic False Positives:** Open-source installers lacking paid EV code-signing certificates frequently trigger SmartScreen warnings and ML heuristics (`Trojan:Win32/*..A!ml`). Distinguish certificate-trust warnings from actual malicious payloads by verifying outbound network CSP and decompiled source.
