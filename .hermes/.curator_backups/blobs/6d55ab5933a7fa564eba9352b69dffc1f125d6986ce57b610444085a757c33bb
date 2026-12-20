# Windows Desktop Memory Measurement Standard (Tauri, Electron, Native)

Reference guide for evaluating Windows application memory footprints accurately and avoiding false bloat reports.

## 1. The Core Measurement Pitfall: Private Working Set vs Total Working Set
- **What Users/Task Manager See:** Windows Task Manager's default "Memory" column displays **Private Working Set** (private memory committed strictly to that process, not shared with others).
- **What `WorkingSet64` / `Get-Process.WS` Reports:** Total physical pages mapped into the process address space. This includes:
  - System DLLs mapped read-only (`ntdll.dll`, `kernel32.dll`, `user32.dll`, `d3d11.dll`, etc.) shared across every running app.
  - DirectX/GPU shared backbuffer allocations.
  - Multi-process IPC shared memory segments.
- **The Misdiagnosis:** If an agent reports `WorkingSet64` or sums the working sets of the host binary plus all `msedgewebview2.exe` helper processes, it reports **150–250 MB** for an app whose actual Task Manager footprint is only **4–15 MB**!

## 2. Accurate PowerShell Measurement Standard
To evaluate a process apples-to-apples with Windows Task Manager:
```powershell
Get-Process -Name "<process-name>" | Format-Table Id, ProcessName, `
    @{Name="PrivateMemory_MB"; Expression={[math]::Round($_.PM / 1MB, 2)}}, `
    @{Name="WorkingSet_MB"; Expression={[math]::Round($_.WS / 1MB, 2)}}
```
- **`PM` (Private Memory / Commit Charge):** The primary metric reflecting true memory cost.
- **`WS` (Working Set):** Secondary metric; includes shared system pages.

## 3. Head-to-Head Baseline Comparison Rule
When auditing desktop frameworks (Tauri v2, Electron, etc.):
1. Always measure baseline comparison apps on the exact same host using the identical command.
2. Example verified baseline on Windows 11 host:
   - `canopi-desktop.exe` (Tauri v2 IDE): PM = **4.14 MB**, WS = **36.66 MB**
   - `lumabar-open.exe` (Tauri v2 Dock): PM = **4.41 MB**, WS = **27.39 MB**
3. Both run comfortably in the lean ~4–20 MB Task Manager range.
