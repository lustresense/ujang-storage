# SSH → WSL → Windows Binary Interop Limitations

**Session**: 2026-10-27 (VM 111 → WSL Ubuntu → Windows PowerShell/cmd)

## Problem
SSH from VM 111 to WSL (port 2222) works for Linux commands, but **fails consistently when invoking Windows binaries** (`powershell.exe`, `cmd.exe`) via absolute path `/mnt/c/Windows/System32/...`.

## Symptoms
- `Connection reset by peer` / `kex_exchange_identification: read: Connection reset`
- `/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe: Invalid argument`
- `/mnt/c/Windows/System32/cmd.exe: Invalid argument`
- Simple Linux commands (`echo`, `pwd`, `ls`, `cat`) work fine
- Failure occurs after ~1-2 seconds, suggesting WSL interop handshake timeout

## Root Cause (Hypothesis)
WSL interop (`/init` interpreter, `binfmt_misc` WSLInterop) requires a working Windows session context. SSH into WSL as `user_06` may not have access to the Windows desktop session (Session 1) where Chrome/Proxmox runs. The Windows binary launch fails because:
- No Windows desktop session attached to the SSH user context
- WSL interop bridge (`/init`) cannot hand off to Windows subsystem
- `powershell.exe` / `cmd.exe` are not on WSL `$PATH` (by design)

## Verified Working
- Linux commands in WSL: `ls`, `cat`, `ps`, `curl`, `ip`, `ssh`
- `tasklist.exe` via absolute path works (returns Windows process list)
- Proxmox API via `curl -k https://10.252.173.227:8006/api2/json/...` from VM directly

## Workarounds
1. **Proxmox API direct**: Use REST API from VM 111 with token (preferred, no GUI needed)
2. **Owner manual**: Open Chrome on Windows host → `https://10.252.173.227:8006`
3. **Windows-side scheduled task**: Trigger PowerShell script via Task Scheduler (runs in Session 1)
4. **RDP/WinRM**: If Windows host enables WinRM, use `Enter-PSSession` from VM
5. **noVNC/Spice**: Proxmox built-in console for VM GUI access

## Recommendation
**Do not rely on SSH→WSL→Windows binary for production automation.** Treat it as best-effort read-only. For Proxmox monitoring, use API. For Windows GUI automation, run the automation ON Windows (Task Scheduler, startup script, or dedicated agent).

## Related
- `wsl-ssh-project-inspection` — same SSH path, filesystem/git only (works)
- Proxmox API docs: https://pve.proxmox.com/wiki/Proxmox_VE_API