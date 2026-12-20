# Windows SSH → WSL Recovery Notes

Use this only for diagnosing remote access; do not treat it as authorization to alter networking or stop a distro.

## Verified path shape
VM can reach Windows OpenSSH via alias `pa-windows` on port 22, then invoke WSL with `wsl.exe -d Ubuntu -u user_06 -- COMMAND`. WSL's own SSH port-proxy at port 2222 is a separate hop and can fail while Windows SSH still works.

For complex scripts, encode a Python script as base64, then send a PowerShell `-EncodedCommand` (UTF-16LE) over Windows SSH. In PowerShell, decode the script text and pass it to `wsl.exe ... python3 -c ...`; capture `$LASTEXITCODE`, stdout and stderr. Verify with `/bin/echo` before running a long inventory. PowerShell may emit UTF-16LE output from `wsl.exe`; decode before interpreting logs.

## If WSL command hangs

1. Check Windows SSH banner separately from port 2222 banner. TCP connect alone is insufficient; read the SSH banner.
2. Over Windows SSH, inspect `wsl.exe --list --verbose`, WSL service status, portproxy mapping, target IP/port banner, and pending `wsl.exe` command lines. Use read-only commands first.
3. A pending `wsl.exe` process may be stuck inside a user command; do not spawn repeated probes or many checker agents. Record command line, start time, and whether it is a backup/build job.
4. `wsl.exe --terminate Ubuntu` stops all Ubuntu processes and can interrupt backups or builds. Before using it, load `remote-access-safety`, identify recovery options, tell the owner the affected job/risk, and get explicit authorization. Do not `wsl --shutdown` as a first diagnostic.
5. After authorization and restart, verify the distro runs, `/bin/echo` exits, target path and Git state are correct, then re-run inventory with before/after hashes. Treat any interrupted backup as unknown until verified.

Do not change portproxy, firewall, SSHD, or credentials during a read-only audit. Never infer that admin membership makes a disruptive action safe.

## Evidence fields to report

- Windows SSH host alias/port; WSL distro and username
- banner/TCP result for Windows and WSL endpoints separately
- pending process command lines/start times (redact unrelated sensitive command content)
- WSL service/distro state, portproxy destination, `/bin/echo` exit
- whether termination was authorized, which running commands may be interrupted
- post-restart target path, `git status --short --branch`, and before/after data hashes
