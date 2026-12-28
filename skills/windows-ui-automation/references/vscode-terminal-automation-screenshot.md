# VS Code Terminal Automation & Desktop Screenshot from Headless VM

## CONTEXT & PROBLEM
When driving Windows GUI applications from a headless Linux VM over SSH (VM -> SSH -> WSL -> Windows PowerShell):
1. **Interactive Desktop Capture**: Running `[System.Drawing.Graphics]::CopyFromScreen` directly via SSH/WinRM fails with:
   `Exception calling "CopyFromScreen" with "3" argument(s): "The handle is invalid"`
   Reason: SSH sessions run in a headless, non-interactive Windows session (Session 0 or non-interactive logon type), which has no desktop surface handle.
2. **VS Code Terminal Control**: Toggling the terminal using `Ctrl + \`` is dangerous because if the terminal is already open, it closes the panel, redirecting subsequent keystrokes straight into the open editor buffer.
3. **Small Terminal Viewport**: By default, the bottom panel in VS Code is only ~150-200px tall. Multi-line execution outputs scroll off-screen, leading to truncated screenshots.

---

## PROVEN WORKAROUNDS

### 1. Interactive Screen Capture via Task Scheduler (`schtasks`)
Pre-configure a scheduled task on Windows (e.g. `\TakeScreenshot`) set to run as the interactive logged-in user (`Logon Mode: Interactive only`).
From the VM/WSL SSH session:
1. Write the payload PowerShell script to a known path:
   `C:\Users\<User>\AppData\Local\Temp\take_shot.ps1`
2. Trigger the scheduled task via:
   `/mnt/c/Windows/System32/schtasks.exe /run /tn "TakeScreenshot"`
3. The task runs inside the user's active GUI session (Session 1), captures `CopyFromScreen` without handle errors, and saves the PNG to disk.
4. Retrieve the PNG back to the VM via `scp`.

### 2. Reliable VS Code Terminal Focusing & Execution
Do not use `Ctrl + \``. Instead, drive VS Code via the Command Palette:
```powershell
$wshell = New-Object -ComObject WScript.Shell
$procs = Get-Process -Name "Code" -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowTitle -like "*Visual Studio Code*" }
if ($procs) {
    [void]$wshell.AppActivate($procs[0].Id)
    Start-Sleep -Milliseconds 800

    # Maximize panel so output is fully visible without scrolling
    $wshell.SendKeys("^+p")
    Start-Sleep -Milliseconds 500
    $wshell.SendKeys("View: Toggle Maximized Panel{ENTER}")
    Start-Sleep -Milliseconds 800

    # Explicitly focus or create terminal
    $wshell.SendKeys("^+p")
    Start-Sleep -Milliseconds 500
    $wshell.SendKeys("Terminal: Focus Terminal{ENTER}")
    Start-Sleep -Milliseconds 800

    # Clear terminal buffer and run target command
    $wshell.SendKeys("cls{ENTER}")
    Start-Sleep -Milliseconds 500
    $wshell.SendKeys("python app.py{ENTER}")
    Start-Sleep -Seconds 3
}
```

### 3. High-Quality 1:1 Terminal Crop
After capturing the full 1920x1080 screenshot, crop the terminal region cleanly (using Python PIL or .NET System.Drawing):
- `crop_box = (48, 35, 1920, 1032)` (or normalized coordinates) to retain the VS Code panel header, terminal buffer, prompt, and bottom status bar while excluding the Windows taskbar and desktop background.
