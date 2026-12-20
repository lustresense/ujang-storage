# Windows Dock / Taskbar Replacement Placement & Parity

## 1. Taskbar vs System Monitor Parity
When building or testing a custom dock or taskbar replacement on Windows:
- A dock/taskbar replacement requires application launcher capabilities (app grid/menu), pinned applications (Explorer, Terminal, browser), and media/widget controls.
- Never present hardware telemetry alone (CPU/RAM/battery/clock stats) as a complete taskbar implementation. Owner expects full launcher/dock parity.

## 2. Screen Positioning & Auto-Hidden Taskbar
- Inspect `Shell_TrayWnd` geometry via `FindWindow("Shell_TrayWnd", $null)` and `GetWindowRect`.
- When the Windows taskbar is configured to auto-hide (e.g. `RECT: 0, 1078, 1920, 1126` on 1080p), the custom dock must be explicitly positioned in the visible bottom work area:
  ```powershell
  $w = 960; $h = 420; $screenW = 1920; $screenH = 1080
  $x = [int](($screenW - $w) / 2)
  $y = $screenH - $h - 10
  # SetWindowPos to ($x, $y) with HWND_TOPMOST (-1)
  ```
- Never leave custom docks at default OS cascade coordinates (`Left=104, Top=104` or `156, 156`), which leaves the actual bottom taskbar edge completely blank.

## 3. Production Build Hygiene
- Ensure all automated UI test cycles (`setInterval` loops auto-opening settings or widget pickers) are removed before launching binaries on the user's active host to prevent flickering modal panels.
