# Getting files out of WSL when WSL SSH is down (Windows relay)

Verified 2026-12-15 on VM111 → `pa-windows` → `wsl.exe`. WSL SSH port 2222 was dead
(`Connection timed out during banner exchange`), Windows SSH on port 22 was healthy.

## Symptoms seen

- `ssh ... -p 2222 user_06@10.252.173.211` → `Connection timed out during banner exchange`
- later retries → `ssh: connect to host ... port 2222: Connection timed out`
- `ping 10.252.173.211` → 0% loss (Windows host alive)
- `ssh pa-windows 'echo WINDOWS_OK'` → `WINDOWS_OK`
- `netsh interface portproxy show v4tov4` → rule still present, `0.0.0.0 2222 → 172.18.178.233 22`
- direct `ssh user_06@172.18.178.233:22` → `No route to host` (WSL vNIC IP is not routable from the VM; never treat this as evidence about WSL itself)
- `scp` over 2222 → `scp: Connection closed`
- `ssh pa-windows 'wsl.exe -l -v'` and `wsl.exe -- hostname -I` → hung past 40-60 s on one attempt, then worked on a later attempt

TCP open on 2222 (`/dev/tcp` probe) plus a banner timeout means the Windows listener exists but the
forwarded target is stale or WSL sshd is not answering. That is a portproxy/IP-rotation problem, not
a routing problem.

## Relay that worked

Read a file out of WSL through the Windows host, base64 so no newline/encoding mangling:

```bash
ssh -o BatchMode=yes -o ConnectTimeout=10 pa-windows \
  'wsl.exe -d Ubuntu -- base64 -w0 /home/user_06/path/to/file.md' 2>/dev/null \
  | tr -d '\000\r\n' | base64 -d > /home/agentops/.hermes/cache/out/file.md
```

Notes:

- `tr -d '\000\r\n'` is required: `wsl.exe` from a Windows SSH session emits NUL bytes and CRLF,
  which corrupt both the base64 stream and a plain text copy. Without it the redirect produces 0
  bytes (observed).
- `2>/dev/null` drops the WSL interop chatter so stdout stays pure base64. Always verify with
  `wc -c` against the size inside WSL (`wsl.exe ... -- stat -c %s <file>`), not against the source
  size you assume.
- Run it with `background=true, notify_on_complete=true` for multi-MB payloads; a 2.2 MB file went
  through fine but a foreground call risks the tool timeout.
- `wsl.exe` with no `-d` follows the default distro; pass `-d Ubuntu` explicitly and `-u user_06`
  when the default user differs.
- `wsl.exe` output is UTF-16LE in some invocations; if a plain `cat` looks double-spaced with NULs,
  that is this, and stripping NULs (as above) fixes it.

## Do not

- Do not write a "fix" to portproxy, sshd, firewall, or the WSL distro to restore the path without
  `remote-access-safety` + Owner approval. The relay above is read-only and needs none.
- Do not skip the base64 step by piping `wsl.exe cat` straight into a redirect — that is exactly
  the case that produced a 0-byte file.

## When the relay is the right tool

Any read-only extraction (build output, converted document, generated report) while WSL SSH is
down and Windows SSH is up. It is a transport workaround, not a repair; still report the dead
2222 path to the Owner as an open issue.
