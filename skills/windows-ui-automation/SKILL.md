---
name: windows-ui-automation
description: Read Windows host GUI apps from headless VM via SSH+UIA.
version: 1.0
author: Ujang
---

# Windows UI Automation (read-only, from headless VM)

## WHEN TO USE
When the target app runs as a GUI on the Owner's Windows host (Chrome with a web UI such as Proxmox, dashboards, admin panels) and the agent lives on a headless Linux VM/WSL with no display. Pipeline: VM → SSH → WSL → Windows PowerShell + UIAutomationClient reads the live window tree. Strictly read-only unless the Owner explicitly approves a navigation click.

Related umbrella: `wsl-ssh-project-inspection` (same SSH path; this skill covers GUI/UI reading instead of filesystem/git). Session detail: its `references/windows-uia-proxmox-inspection.md`.

## HARD RULE (Owner, 2026-10-21)
Owner: "JANGAN SAMPE MELAKUKAN HAL BURUKK... LU CUMA AUDIT STORAGE DAN RAM AJA". For audit tasks: NO clicks except view/tab navigation needed to READ data. Never touch Start/Shutdown/Console/delete/create. Never enter credentials. If a critical finding (e.g. RAM 99.82%) appears, report it — do not "fix" it.

## PREREQS / CANONICAL PATHS
- SSH (VM → WSL): `ssh -i ~/.ssh/id_ed25519_ujang_wsl -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=8 -p 2222 user_06@10.252.173.211 'COMMAND'`
- PowerShell is NOT on WSL PATH → absolute: `/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe`
- Windows binaries: `/mnt/c/Windows/System32/tasklist.exe`
- Run a .ps1: write it locally, `scp` to `/tmp/x.ps1` on WSL, then `-File "\\\\wsl.localhost\\Ubuntu\\tmp\\x.ps1"` (heredoc+sed mangling of PS scripts inside ssh is a proven failure — avoid inline editing).

## FLOW
1. **Find the window**: `Get-Process chrome | Where-Object {$_.MainWindowTitle} | Select-Object Id,MainWindowTitle` → e.g. `pve - Proxmox Virtual Environment - Google Chrome`. Filter on `*Proxmox*` etc.
2. **Read the URL**: UIA `ValuePattern` on the Edit element with `ClassName -eq "OmniboxViewViews"`.
3. **Dump the Document subtree** (UIAutomationClient): enumerate `AutomationElement` descendants of the `ControlType::Document` node; each element's `.Current.Name` carries visible text (labels, metrics, table cells). First connect may be sparse — Chromium enables accessibility lazily; wait 2–3 s and re-dump.
4. **Switch Proxmox tabs** (only when needed for more data): ListItem/TreeItem usually expose NO Invoke/Selection pattern → coordinate click: `BoundingRectangle` center → move `System.Windows.Forms.Cursor` → `user32.dll mouse_event` down(0x0002)+up(0x0004). View switching = navigation only.
5. Re-dump, filter names, report raw numbers.

## PITFALLS
- **Emoji in UIA names** (`?? pve`, `?? Summary`) breaks `-eq` exact match → use `-like "*pve*"` / `-match 'Summary'`.
- `GetCurrentPattern(...InvokePattern...)` throws `Unsupported Pattern` on Proxmox tree/list items → fall back to coordinate click (wrap in try/catch and print the rect).
- One window only: `MainWindowTitle` match; multiple Chrome windows → pick by PID/title.
- Tree shows only loaded DOM: collapsed nodes absent → expand parent first.
- Do NOT summarize away raw output for status tables — Owner wants bukti/dugaan/blokir separated with raw numbers.

## PROXMOX RESULT SHAPE (verified 2026-10-21, node `pve` @ https://10.252.173.227:8006)
- VM 111 (pa-hitl-farchandias): RAM 12.00 GiB, 11.31 used (94.4%), 4 vCPU, bootdisk 128 GiB, host RAM share 24.2%, uptime 1d10h.
- Host pve: RAM 46.77 GiB, 46.69 used (**99.82% — CRITICAL**), CPU 64× Xeon Silver 4314, root disk 93.93 GiB / 21.75 used (23.16%), swap 8 GiB (32.07%), uptime 29d, pve-manager 8.4.1, kernel 6.8.12-9-pve.
- Storage pools in tree (detail NOT yet read): local, local-lvm, proxpool, localnetwork, Ceph.
- Full scripts: `read_pve3.ps1` (document dump), `click_summary.ps1` (coordinate click) — see `wsl-ssh-project-inspection/references/windows-uia-proxmox-inspection.md`.

## REPORT
Terse Indonesian, raw metrics table, CRITICAL findings flagged up front.