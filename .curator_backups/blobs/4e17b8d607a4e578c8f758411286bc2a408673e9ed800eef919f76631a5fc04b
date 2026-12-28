# WSL lifecycle hang: diagnostic path and verified recovery

Use only when Windows SSH is alive but `wsl.exe` commands stall or SSH port 2222 stops presenting a banner. Do not assume the LAN is down from a port-2222 timeout alone.

## Read-only diagnosis

1. Reach Windows through its existing SSH alias (`pa-windows`); confirm identity/privilege separately. A logged-in Windows user is not automatically elevated. When administrative changes are needed, verify the elevated token explicitly.
2. Through Windows PowerShell, collect timestamp, `wsl.exe --list --verbose`, `wsl.exe --status`, WSL service status, portproxy mapping, listeners on 22/2222, and active `wsl.exe`/`wslhost.exe`/`vmmemWSL` process command lines and start times.
3. Probe in layers: TCP connect; read SSH banner; issue a tiny bounded `wsl.exe ... /bin/echo PROBE`; authenticate to WSL SSH; then run a scoped read-only target command. These are different health checks.
4. Before reissuing any timed-out WSL command, inspect whether its process is still present. Several stalled invocations can accumulate and complicate diagnosis.
5. Check for long-running jobs (especially backup scripts) by exact command line. Do not kill broad process trees.

## Recovery gate

A WSL terminate/restart is a lifecycle action and can interrupt builds, backups, or other jobs. Load `remote-access-safety`; explain the interruption risk and request explicit Owner approval. Do not infer permission from “fix WSL” alone. If approved, use Windows SSH/PowerShell (not the WSL path being repaired) to terminate only the named distro, then start with a short harmless echo probe. Verify Windows SSH remains live, distro is Running, WSL command succeeds, and the expected WSL SSH banner/auth works. Do not claim an interrupted backup completed; verify its output/snapshot separately.

## PowerShell transport

For complex PowerShell over Windows SSH, use `powershell.exe -NoProfile -NonInteractive -EncodedCommand <base64 UTF-16LE PowerShell source>`. If PowerShell launches Python inside WSL, Base64-encode the Python source as UTF-8 inside the PowerShell script and invoke `wsl.exe -d Ubuntu -u user_06 -- python3 -c ...`. Bound timeouts and capture PowerShell and WSL exit codes; WSL command output may be UTF-16LE when invoked through `wsl.exe`.

## Incident observed 2026-11-03

On Windows 10.0.26200, WSL 3.0.3.0, Windows SSH/PowerShell worked and the Ubuntu distro appeared Running, but multiple `wsl.exe` commands (including echo and status probes) remained active for minutes without returning. Portproxy `0.0.0.0:2222 -> 172.18.178.233:22` existed, TCP accepted connections, but port 2222 sent no SSH banner. Windows SSH port 22 did send its banner. The Windows identity `USER06\\USER 06` had `TOKEN_ADMIN=True` on the checked session. The Owner explicitly approved restarting Ubuntu; `wsl.exe --terminate Ubuntu` was followed by successful `WSL_RESTART_OK`, and SSH 2222 then returned an Ubuntu OpenSSH banner. This proves the recovery sequence worked in that incident, not a definitive root cause. A `backup_wsl_prod.sh` process was present before restart and absent afterward; its completion/result remained unknown.

The detailed incident is a case study, not a universal fix: always redo live diagnosis and safety checks.