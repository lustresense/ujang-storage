---
name: wsl-windows-cross-development
description: Use when building or benchmarking Windows apps from WSL.
version: 1.0.0
metadata:
  hermes:
    tags: [windows, wsl, cargo, tauri, benchmarking, memory, powershell]
---

# WSL to Windows Cross-Development and Benchmarking

Use when developing, cross-compiling, or benchmarking Windows native/Tauri desktop applications from WSL via SSH to the Windows host.

## 1. Cargo Compilation across WSL UNC Mounts
When compiling Rust projects residing in WSL (`\\wsl.localhost\Ubuntu\...`) using Windows `cargo.exe`:
- **Locking Failure:** Windows Cargo fails to acquire lock files on 9P/ext4 UNC shares during incremental builds (`Incorrect function. os error -2147024895`).
- **Remedy:** Always place `.cargo/config.toml` in the crate or workspace pointing `target-dir` to native Windows NTFS:
  ```toml
  [build]
  target-dir = "C:/Users/<USER>/AppData/Local/Temp/<project>-target"
  incremental = false
  ```

## 2. Accurate Windows Process Memory Benchmarking
Never report raw `WorkingSet64` (WS) as the application's standalone RAM consumption:
- `WorkingSet64` accounts for shared operating system DLLs (`ntdll`, `user32`, `d3d11`, `dxgi`) and Chromium/WebView2 shared GPU buffer mappings. Summing WorkingSet of host + WebView2 processes produces an artificially inflated number (~140–150 MB) that causes false alarm.
- **Task Manager Metric:** Windows Task Manager displays **Private Working Set** / **Private Bytes** (`Process.PrivateMemorySize64` or `$proc.PM`).
- **PowerShell Benchmark Snippet:**
  ```powershell
  Get-Process -Name "<process>" | Select-Object Id, ProcessName,
      @{Name="PM_MB"; Expression={[math]::Round($_.PM / 1MB, 2)}},
      @{Name="WS_MB"; Expression={[math]::Round($_.WS / 1MB, 2)}}
  ```
- Always report **Private Memory (PM)** alongside Working Set so numbers match the Task Manager expectations of the Owner.

## 3. Background Testing on Active Windows Hosts
When testing or benchmarking on a Windows PC actively operated by a human:
- Launch binaries non-intrusively without stealing keyboard/mouse focus:
  ```powershell
  $p = Start-Process -FilePath "C:\path\to\app.exe" -WindowStyle Minimized -PassThru
  Start-Sleep -Seconds 5
  # Collect metrics...
  Stop-Process -Id $p.Id -Force
  # Clean up all child processes (WebView2 renderers, conhost, background workers)
  Get-CimInstance Win32_Process | Where-Object { $_.ParentProcessId -eq $p.Id } | ForEach-Object {
      Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
  }
  ```
- Verify that neither host nor renderer processes remain in the process list or taskbar after test completion.
