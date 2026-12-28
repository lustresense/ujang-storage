# Privacy-Preserving Window Screenshot & Video Capture on Active Windows Hosts

## Problem Context
When benchmarking or visually verifying GUI apps on an active Windows PC via WSL/SSH while another user is operating the machine:
1. Copying the full screen via `CopyFromScreen` leaks the active user's open windows, breaking privacy and task scope.
2. Direct `PrintWindow(hwnd, hdc, PW_RENDERFULLCONTENT)` on `WS_EX_LAYERED` windows painted via `SetDIBitsToDevice` returns a blank/black bitmap.
3. Windows `cargo.exe` running across WSL 9P UNC mounts fails with `os error -2147024895` unless `target-dir` points to local NTFS.

## Procedure

### 1. Cargo Local NTFS Target Setup
In crate or workspace `.cargo/config.toml`:
```toml
[build]
target-dir = "C:/Users/<USER>/AppData/Local/Temp/<project>-target"
incremental = false
```

### 2. Window-Specific Bounded Capture (PowerShell)
Isolate window by PID and Window Class name, avoiding any desktop leakage:
```powershell
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class WinSearch {
    public delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);
    [DllImport("user32.dll")] public static extern bool EnumWindows(EnumWindowsProc proc, IntPtr lp);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint pid);
    [DllImport("user32.dll", CharSet = CharSet.Auto)] public static extern int GetClassName(IntPtr hWnd, System.Text.StringBuilder name, int max);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT rect);
    [StructLayout(LayoutKind.Sequential)]
    public struct RECT { public int Left, Top, Right, Bottom; }
}
"@
Add-Type -AssemblyName System.Drawing

# Locate HWND
$rect = New-Object WinSearch+RECT
[WinSearch]::GetWindowRect($hwnd, [ref]$rect)
$w = $rect.Right - $rect.Left
$h = $rect.Bottom - $rect.Top

# Copy strictly the window bounds
$bmp = New-Object System.Drawing.Bitmap $w, $h
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($rect.Left, $rect.Top, 0, 0, (New-Object System.Drawing.Size $w, $h))
$bmp.Save("C:\Users\<USER>\AppData\Local\Temp\dock_frame.png")
$g.Dispose(); $bmp.Dispose()
```

### 3. Multi-Frame Inline Video Recording
Capture sequence of frames (1s interval) on Windows, copy to `~/.hermes/cache/screenshots/`, and encode with ffmpeg on Linux VM:
```bash
ffmpeg -y -framerate 1 -i /path/to/frame_%d.png -c:v libx264 -pix_fmt yuv420p -vf "pad=ceil(iw/2)*2:ceil(ih/2)*2" output.mp4
```
Deliver in Telegram using native platform syntax: `MEDIA:/path/to/output.mp4`.
