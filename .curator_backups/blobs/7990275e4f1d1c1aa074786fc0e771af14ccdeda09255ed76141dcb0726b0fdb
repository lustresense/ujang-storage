# Windows Desktop Interactive Screenshots & GUI Automation via Scheduled Task

## THE PROBLEM: NON-INTERACTIVE SSH & GDI BITBLT
When connecting from headless VM/WSL to Windows host via SSH, the process runs in an isolated non-interactive session (Session 0 or non-interactive logon token).
- GDI `CopyFromScreen` throws: `ERROR: Exception calling "CopyFromScreen" with "3" argument(s): "The handle is invalid"`.
- `[System.Windows.Forms.SendKeys]` or UI interaction fails to target the physical user desktop.

## THE SOLUTION: INTERACTIVE SCHEDULED TASK HOOK
Windows Task Scheduler tasks configured with `Logon Mode: Interactive only` run directly in the active console user session (Session 1).
- Existing pre-configured task: `\TakeScreenshot`.
- Runs: `powershell.exe -ExecutionPolicy Bypass -File "C:\Users\USER 06\AppData\Local\Temp\take_shot.ps1"`
- Triggered on-demand from SSH via: `/mnt/c/Windows/System32/schtasks.exe /run /tn "TakeScreenshot"`

## SAFE WORKFLOW FOR VS CODE AUTOMATION & CAPTURE
1. **Backup hook**: Always copy `take_shot.ps1` to `take_shot.ps1.bak` before altering.
2. **Drive VS Code via PowerShell**:
   - Launch: `Start-Process "C:\...\code.cmd" -ArgumentList "`"$dir`"", "`"$file`""`
   - Wait & Focus: `[Win32]::ShowWindow($proc.MainWindowHandle, 3)` + `SetForegroundWindow`
   - Focus terminal: Do NOT use `Ctrl + \`` blindly (it toggles; if already open, it closes terminal and sends subsequent keystrokes directly into editor source code). Use Command Palette: `Ctrl + Shift + P` -> `Terminal: Focus Terminal` or `Terminal: Create New Terminal`.
   - Maximize panel for full buffer: Command Palette -> `View: Toggle Maximized Panel` to avoid small (65px) panel scrolling output out of view.
   - Run script: `$wshell.SendKeys("cls{ENTER}"); Start-Sleep -Milliseconds 500; $wshell.SendKeys("python app.py{ENTER}")`.
3. **Capture & Crop**:
   - Capture full desktop: `[System.Drawing.Graphics]::CopyFromScreen(...)`
   - Crop via Python `PIL.Image.crop((x1, y1, x2, y2))` on VM after scp for pixel-perfect lossless terminal extraction.
4. **Restore hook**: Copy `take_shot.ps1.bak` back to `take_shot.ps1`.
