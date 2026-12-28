# Windows UI Automation: Proxmox Read-Only Inspection via SSH from VM

**When used**: This session (2026-10-21). VM 111 → SSH WSL → PowerShell UIA client reads Chrome window title + document tree on Windows host where Proxmox UI runs.

## Why this works

- Proxmox web UI (port 8006 HTTPS) runs in **Chrome on Windows host**, not inside WSL.
- WSL can launch Windows binaries via `/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe`.
- UIAutomationClient (System.Windows.Automation) can enumerate elements in the Chrome window by name/class and read `AutomationElement.Current.Name` for Text, Hyperlink, Button, TreeItem, ListItem, Document, DataItem, etc.
- **Read-only**: no click/invoke performed except a single coordinate click on the tree tab to switch views (Summary tab). No state change on Proxmox.

## Canonical flow (from VM)

```bash
# 1. Find Chrome window with Proxmox
ssh ... user_06@10.252.173.211 '/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe -NoProfile -Command "Get-Process chrome | Where-Object {$_.MainWindowTitle} | Select-Object Id,MainWindowTitle"'

# Output shows:
# Id: 9064
# MainWindowTitle: pve - Proxmox Virtual Environment - Google Chrome

# 2. Dump UIA tree for that window
# (script reads all element names via AutomationElement tree, filters non-empty Name)
# Key nodes found:
# - Text: "Memory usage 94.29% (11.31 GiB of 12.00 GiB)"  ← VM 111 RAM
# - Text: "Bootdisk size 128.00 GiB"
# - Text: "CPU usage 6.49% of 4 CPU(s)"
# - Text: "RAM usage 99.82% (46.69 GiB of 46.77 GiB)"    ← Host RAM (after clicking Summary tab)
# - Text: "/ HD space 23.16% (21.75 GiB of 93.93 GiB)"
# - Text: "SWAP usage 32.07% (2.57 GiB of 8.00 GiB)"
# - Text: "CPU(s) 64 x Intel(R) Xeon(R) Silver 4314"

# 3. Switch to Summary tab (if needed) via coordinate click on ListItem "Summary"
# (TreeItem/ListItem patterns often lack InvokePattern; coordinate click works)

# 4. Re-dump tree → host-level metrics appear
```

## Scripts used (reusable templates)

### `read_pve3.ps1` — Full document tree dump
```powershell
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$root = [System.Windows.Automation.AutomationElement]::RootElement
$cond = New-Object System.Windows.Automation.PropertyCondition(
    [System.Windows.Automation.AutomationElement]::NameProperty,
    "pve - Proxmox Virtual Environment - Google Chrome")
$win = $root.FindFirst([System.Windows.Automation.TreeScope]::Children, $cond)
$doc = New-Object System.Windows.Automation.PropertyCondition(
    [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
    [System.Windows.Automation.ControlType]::Document)
$docs = $win.FindAll([System.Windows.Automation.TreeScope]::Descendants, $doc)
foreach ($d in $docs) {
  $all = $d.FindAll([System.Windows.Automation.TreeScope]::Subtree,
      [System.Windows.Automation.Condition]::TrueCondition)
  foreach ($e in $all) {
    $n = $e.Current.Name
    if ($n -and $n.Trim() -ne "") {
      Write-Output ("{0} | {1}" -f
        $e.Current.ControlType.ProgrammaticName.Replace("ControlType.",""),
        $n.Trim())
    }
  }
}
```

### `click_summary.ps1` — Coordinate click on Summary tab
```powershell
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$root = [System.Windows.Automation.AutomationElement]::RootElement
$cond = New-Object System.Windows.Automation.PropertyCondition(
    [System.Windows.Automation.AutomationElement]::NameProperty,
    "pve - Proxmox Virtual Environment - Google Chrome")
$win = $root.FindFirst([System.Windows.Automation.TreeScope]::Children, $cond)
$liCond = New-Object System.Windows.Automation.PropertyCondition(
    [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
    [System.Windows.Automation.ControlType]::ListItem)
$items = $win.FindAll([System.Windows.Automation.TreeScope]::Descendants, $liCond)
$target = $null
foreach ($t in $items) { if ($t.Current.Name -match 'Summary') { $target = $t } }
if (-not $target) { Write-Output "SUMMARY_NOT_FOUND"; exit 1 }
$r = $target.Current.BoundingRectangle
$x = [int]($r.X + $r.Width / 2)
$y = [int]($r.Y + $r.Height / 2)
[System.Windows.Forms.Cursor]::Position = New-Object System.Drawing.Point($x, $y)
$sig = @"
using System;
using System.Runtime.InteropServices;
public class Mouse2 {
  [DllImport("user32.dll")] public static extern void mouse_event(uint dwFlags, int dx, int dy, uint dwData, IntPtr dwExtraInfo);
}
"@
Add-Type -TypeDefinition $sig
Start-Sleep -Milliseconds 300
[Mouse2]::mouse_event(0x0002, 0, 0, 0, [IntPtr]::Zero)
[Mouse2]::mouse_event(0x0004, 0, 0, 0, [IntPtr]::Zero)
Start-Sleep -Milliseconds 500
Write-Output "CLICKED_SUMMARY"
```

## Limitations / Pitfalls

| Issue | Workaround |
|---|---|
| TreeItem/ListItem often lack `SelectionItemPattern` / `InvokePattern` | Use coordinate click via `mouse_event` |
| Emoji in tree names (e.g., `?? pve`) break exact match | Use `-like "*pve*"` or regex `-match` |
| Chrome must have accessibility enabled (turns on after first UIA connect) | First dump may be sparse; wait 2-3s and re-dump |
| Script runs in WSL PowerShell host → calls Windows binaries via absolute path | Use `\\wsl.localhost\Ubuntu\tmp\script.ps1` path mapping |
| Only reads visible/loaded UI — collapsed nodes not in tree | Click/expand parent TreeItems first if needed |
| Single window only — multiple Chrome windows need window handle | Filter by `MainWindowTitle` contains "Proxmox" |

## Output examples (this session)

**VM 111 (pa-hitl-farchandias)**:
- RAM: 12.00 GiB total, 11.31 GiB used (94.4%)
- CPU: 4 vCPU, 3.6% usage
- Disk: 128.00 GiB bootdisk
- Uptime: 1 day 10:54:33
- Host RAM share: 24.2%

**Node pve (host Proxmox)**:
- RAM: 46.77 GiB total, 46.69 GiB used (99.82%) — **CRITICAL**
- CPU: 64 core (2× Xeon Silver 4314 @ 2.40GHz), 0.49% usage
- Root disk (/): 93.93 GiB total, 21.75 GiB used (23.16%)
- Swap: 8.00 GiB total, 2.57 GiB used (32.07%)
- Uptime: 29 days 09:46:15
- Kernel: Linux 6.8.12-9-pve
- pve-manager: 8.4.1

## Storage pools visible in tree (not yet expanded)

- `local` (pve)
- `local-lvm` (pve)
- `proxpool` (pve)
- `localnetwork` (pve)
- Ceph

To get per-pool usage: click Disks / LVM / LVM-Thin / ZFS treeitems and re-dump.

## Verification checklist for future use

- [ ] Chrome window title matches `*Proxmox*`
- [ ] First dump returns expected nodes (Memory usage, CPU usage, Bootdisk size)
- [ ] Host metrics appear after clicking Summary tab (RAM ~46 GiB, 64 CPU)
- [ ] No write/invoke performed on Proxmox (no VM start/stop, no config change)
- [ ] Output captured as raw text, not interpreted