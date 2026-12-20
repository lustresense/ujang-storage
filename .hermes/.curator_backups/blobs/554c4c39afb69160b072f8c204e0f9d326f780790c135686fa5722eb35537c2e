# Windows GUI Verification from WSL — Lessons Learned

## Problem
WSL (via SSH from VM) cannot capture Windows desktop screenshots or verify Windows GUI applications because:
- `CopyFromScreen` fails with "The handle is invalid" — WSL has no access to Windows display buffer
- Windows binaries launched via WSL SSH run in WSL context, not Windows desktop session
- AppBar registration fails in WSL (needs real Windows shell)

## Working Pattern: Use Windows SSH (Port 22) for GUI Operations

**Windows SSH alias:** `pa-windows` (port 22, user `user 06`) — NOT WSL portproxy (port 2222)

```bash
# From VM, SSH directly to Windows OpenSSH:
ssh -i ~/.ssh/id_ed25519_ujang_wsl -o BatchMode=yes -p 22 "user 06@10.252.173.211" 'powershell -Command "..."'
```

This works because:
- Windows OpenSSH runs as Windows service, has access to Windows desktop session
- PowerShell commands execute in Windows user session, can access `System.Windows.Forms.Screen`
- No WSL translation layer breaking complex PowerShell escaping

## Failed Pattern: WSL SSH (Port 2222) for GUI Operations

```bash
# This FAILS for GUI/screenshot operations:
ssh -i ~/.ssh/id_ed25519_ujang_wsl -p 2222 user_06@10.252.173.211 'powershell ...'
```

Fails because:
- Commands run in WSL context, not Windows desktop session
- Multiple escaping layers (bash → SSH → cmd → PowerShell) corrupt complex commands
- `CopyFromScreen` returns "The handle is invalid"

## Screenshot Capture Recipe (Run on Windows Host)

```powershell
# Run DIRECTLY on Windows (PowerShell as admin), NOT via SSH from WSL
Start-Process "C:\path\to\app.exe"
Start-Sleep -Seconds 3
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
$bmp = New-Object System.Drawing.Bitmap($b.Width, $b.Height)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($b.X, $b.Y, 0, 0, $b.Size)
$bmp.Save("C:\screenshot.png")
```

## Verification Checklist for Windows Native Apps from WSL

| Check | Method | Expected |
|-------|--------|----------|
| Binary compiles | `cargo check` via WSL SSH | ✅ |
| Binary runs | Launch via Windows SSH `pa-windows` | ✅ |
| AppBar registers | Only works on real Windows desktop | ❌ in WSL |
| Screenshot capture | Only works via Windows SSH or local PowerShell | ❌ via WSL SSH |
| Memory benchmark | `Get-Process -Name "app" | Select PM, WS` via Windows SSH | ✅ |

## Key Insight
**WSL is for compilation. Windows is for runtime verification.**
- Build: `cargo build --release` in WSL (target-dir on Windows NTFS)
- Run/verify: Windows SSH (`pa-windows`) or direct Windows PowerShell
- Never expect WSL to show Windows GUI state

## Related: SSH Config Patterns

```ssh
# Windows OpenSSH (for GUI, screenshots, benchmarks)
Host pa-windows
    HostName 10.252.173.211
    Port 22
    User "user 06"
    IdentityFile ~/.ssh/id_ed25519_ujang_wsl

# WSL via portproxy (for cargo, git, file ops)
Host wsl-pc0907
    HostName 10.252.173.211
    Port 2222
    User user_06
    IdentityFile ~/.ssh/id_ed25519_ujang_wsl
```

Use `pa-windows` for anything touching Windows GUI/display. Use `wsl-pc0907` for compilation, file operations, git.