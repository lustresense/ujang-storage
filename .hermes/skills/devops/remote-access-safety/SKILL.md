---
name: remote-access-safety
description: Anti-lockout procedures for multi-host remote access (VM111, Windows, WSL). Load ONLY when an action risks cutting the last verified control path. Not for routine SSH, read-only, or build tasks.
version: 1.0.0
metadata:
  hermes:
    tags: [remote, ssh, safety, lockout, vm111, wsl, windows, firewall, networking]
---

# Remote Access Safety (Anti-Lockout)

## WHEN TO LOAD
Load this skill **only** before actions that can sever the last verified remote control path. Do NOT load for:
- Routine SSH questions, read-only inspection, Git status, log checks, build/test via SSH.
- Operations that don't modify SSHD, firewall, portproxy, NetBird, WSL lifecycle, VM networking, or active tunnel connectors.

**Trigger examples (load skill):**
- Restart/stop/disable/reconfigure SSHD (Windows OpenSSH or Linux sshd)
- Modify firewall rules, Windows portproxy, NetBird config, routing tables
- Shutdown/restart/migrate WSL distro (`wsl --shutdown`, `--terminate`, `--manage --move`, `--unregister`)
- Change Cloudflare tunnel connector that is the active control path
- Modify VM111 network, hostname, SSH keys, or user `agentops` access
- Any action where Windows SSH and WSL SSH share the same single point of failure (Windows host)

**Do NOT trigger (no load needed):**
- `ssh ... 'ls'`, `git status`, `duplicacy list`, `systemctl status`, `journalctl`, `curl` health checks
- Code/build/test via SSH that leaves services and network untouched
- Creating new tunnels or adding hostnames (non-destructive)

---

## CORE PRINCIPLE
**Never disable the last verified control path without an independent, tested recovery path.** Windows SSH (port 22) and WSL SSH (port 2222) both depend on the Windows host. They are NOT independent fallbacks. True independence requires a recovery mechanism that works even when Windows host networking/SSH is down (e.g., Proxmox console, VM serial console, out-of-band management, or a pre-verified rollback script that runs locally on the target host).

---

## ACTIVE CONTROL PATH INVENTORY (must verify before risky action)
Run this checklist and record evidence before any destructive change:

| Path | Host | Port | Auth | Status | Last Verified | Depends On |
|---|---|---|---|---|---|---|
| `pa-windows` (Windows SSH) | 10.252.173.211 | 22 | key `id_ed25519_ujang_wsl`, user `user 06` | ✅/❌ | timestamp | Windows host up, OpenSSH svc, firewall allow |
| WSL SSH (portproxy) | 10.252.173.211 | 2222 | key `id_ed25519_ujang_wsl`, user `user_06` | ✅/❌ | timestamp | Windows host up, portproxy, WSL running, sshd in WSL |
| VM111 local (self) | 10.252.173.70 | 22 (local) | `agentops` | ✅/❌ | always | VM111 up, sshd |
| Proxmox console / VM serial | — | — | — | ✅/❌ | timestamp | Proxmox host access |
| Cloudflare Tunnel (active connector) | WSL/VM | — | token | ✅/❌ | timestamp | Internet, cloudflared svc, token valid |

**Record command used + raw output for each check.** Store in skill working dir or session memory for rollback reference.

---

## DEPENDENCY MAP (must understand before risky action)
```
VM111 (agentops)
  └── SSH → Windows (10.252.173.211:22) → user 06
        └── Portproxy 2222 → WSL (127.0.0.1:22) → user_06
        └── wsl.exe admin (same Windows user 06)
Cloudflare Tunnel connectors:
  - WSL: cloudflared-khatmine, cloudflared-moments, cloudflared-sketchbook (systemd user services)
  - VM111: cloudflared-pa, cloudflared-airs, cloudflared-kanban, cloudflared-9router (systemd user services)
```
**Key insight:** Windows SSH and `wsl.exe` share the Windows host. If Windows loses network/SSH/firewall, **both** VM→Windows SSH and VM→WSL portproxy die together. 

**Windows PC recovery is SEPARATE from VM111 recovery.** Verified facts: the Windows PC is a physical machine; VM111 is a Linux VM managed through Proxmox. The Windows PC's relationship to the Proxmox hypervisor is **unknown**; do not call it the hypervisor host or assert it is separate from that host without evidence. Proxmox console/serial for VM111 accesses **VM111 only** and cannot be assumed to recover the Windows PC. Recovery of the Windows PC requires an independently verified access path to that physical machine (for example, its own out-of-band management or physical keyboard/monitor).

---

## PRE-ACTION PROCEDURE (run before any destructive change)

### 1. Identify the target change and its blast radius
- What exact command/config will change?
- Which control paths could it break? (mark in inventory table)

### 2. Verify at least ONE independent recovery path is LIVE
- Proxmox console/serial accessible? Test now.
- Local rollback script on target host (Windows/WSL/VM) that restores config without remote SSH? Test it read-only (dry-run) now.
- If NO independent recovery: **STOP**. Ask Owner for explicit approval to proceed with acknowledged risk.

### 3. Snapshot current working state (persist to disk on target host)
```bash
# On Windows (via pa-windows SSH):
# - Export OpenSSH config: `Get-Item C:\ProgramData\ssh\sshd_config | Copy-Item -Destination C:\ProgramData\ssh\sshd_config.backup.$(Get-Date -Format yyyyMMddHHmmss)`
# - Export firewall rules: `Get-NetFirewallRule -DisplayName "*OpenSSH*" | Export-Clixml firewall-ssh-backup.xml`
# - Export portproxy: `netsh interface portproxy show v4tov4 > portproxy-backup.txt`

# On WSL (via pa-windows wsl.exe):
# - Backup sshd_config: `sudo cp /etc/ssh/sshd_config /etc/ssh/sshd_config.backup.$(date +%Y%m%d%H%M%S)`
# - Backup cloudflared service files: `cp ~/.config/systemd/user/cloudflared-*.service ~/cloudflared-service-backup/`

# On VM111 (local):
# - Backup sshd_config: `sudo cp /etc/ssh/sshd_config /etc/ssh/sshd_config.backup.$(date +%Y%m%d%H%M%S)`
# - Backup user SSH keys: `cp ~/.ssh/authorized_keys ~/.ssh/authorized_keys.backup.$(date +%Y%m%d%H%M%S)`
```

### 4. Prepare rollback command (test it read-only first)
```bash
# Example rollback for Windows firewall change:
# `netsh advfirewall firewall set rule name="OpenSSH from VM111 only" new enable=yes`  (dry-run: just show current state)

# Example rollback for WSL migration:
# `wsl.exe --manage Ubuntu --move <original-path>`  (verify original path first)

# Example rollback for SSHD config:
# `sudo cp /etc/ssh/sshd_config.backup.YYYYMMDDHHMMSS /etc/ssh/sshd_config && sudo systemctl restart ssh`
```

### 5. Execute change with immediate verification
- Run the change.
- Immediately re-run inventory checks (Step 0).
- If any critical path shows ❌: execute rollback command immediately.
- Only proceed when ALL critical paths show ✅.

---

## SPECIFIC SCENARIO GUIDES

### A. Windows Firewall / Portproxy / NetBird Change
- **Risk:** Cuts both Windows SSH (22) and WSL portproxy (2222).
- **Required recovery:** Windows host out-of-band access (IPMI/iDRAC/iLO, physical console, or host management) + local rollback script on Windows (batch/PowerShell) that restores firewall/portproxy without SSH.
- **Test before change:** Run rollback script with `-WhatIf` or dry-run flag; verify it would restore the exact rule.
- **Note:** Proxmox console only reaches VM111, NOT Windows host.

### B. WSL Shutdown / Migration / Terminate
- **Risk:** Cuts WSL SSH (2222). Windows SSH (22) stays up if Windows host OK.
- **Required recovery:** Windows SSH (`pa-windows`) must be verified LIVE before starting. Use `wsl.exe` via Windows SSH for admin.
- **Never** run `wsl --shutdown` or `--terminate` from WSL SSH session. Always from Windows SSH.

### C. Windows OpenSSH Config / Service Change
- **Risk:** Cuts Windows SSH (22) AND WSL portproxy (2222) simultaneously.
- **Required recovery:** Proxmox console/serial + local rollback script on Windows that restores `sshd_config` and restarts `sshd` service.
- **Test before change:** `sshd -t` (test config), then verify rollback script works.

### C. VM111 Network / SSHD / User Change
- **Risk:** Cuts primary orchestration host.
- **Required recovery:** Proxmox console/serial (accesses VM111 Linux guest). Snapshot VM before change if possible.
- **Note:** Proxmox console recovers VM111 only, not Windows host.

### D. Cloudflare Tunnel Connector Change (active control path)
- **Risk:** Loses public HTTPS access to apps.
- **Required recovery:** Previous connector config retained; ability to restart previous service via local systemd (VM or WSL).
- **Test before change:** `systemctl --user stop <new> && systemctl --user start <old>` verify works.

---

## POST-CHANGE VERIFICATION
After any risky change, re-run **full inventory checklist** (Section "ACTIVE CONTROL PATH INVENTORY"). Every path that was ✅ before must be ✅ after. Any regression → immediate rollback.

---

## ROLLBACK EXECUTION RULES
1. Rollback runs **locally on the affected host** (Windows batch/PowerShell, WSL bash, VM bash) — never via the SSH path that might be broken.
2. If rollback requires Proxmox console, Owner must be available or procedure documented for unattended execution.
3. Rollback script must be idempotent and safe to run multiple times.
4. Log rollback execution with timestamp to skill working dir.

---

## INTEGRATION WITH EXISTING SKILLS
- `wsl-ssh-project-inspection`: Read-only, never triggers this skill.
- `wsl-vm-release-pipeline`: Already has "Failure handling" section referencing Windows SSH fallback. This skill adds pre-action verification for destructive steps within that pipeline.
- `cloudflare-tunnel-wsl`: Tunnel operations that modify active connectors trigger this skill.
- `pa-backup-manager`: Backup/restore operations that could affect SSH keys or service configs trigger this skill.

---

## USAGE IN PRACTICE
When Owner asks for a risky action, Ujang:
1. Loads `remote-access-safety` skill.
2. Runs inventory checklist, records evidence.
3. Confirms independent recovery exists and is tested.
4. Snapshots state, prepares rollback, tests rollback read-only.
5. Executes change + immediate verification.
6. Reports result with before/after inventory.

If at any step recovery is missing or unverified → **stop and report blocker to Owner**. Do not proceed on assumptions.

---

## REFERENCES
- `references/wsl-ssh-preflight.md` — canonical SSH command patterns
- `references/portproxy-resolution-playbook.md` — portproxy troubleshooting
- `references/ssh-portproxy-troubleshooting.md` — SSH/portproxy diagnostics
- `references/windows-uia-proxmox-inspection.md` — Proxmox console access
- `references/differential-port-probing.md` — distinguishing SSH paths