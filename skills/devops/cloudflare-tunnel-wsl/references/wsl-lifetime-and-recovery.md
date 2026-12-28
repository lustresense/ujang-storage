# WSL lifetime: diagnose before declaring tunnel recovery

## Trigger
Canonical WSL-hosted URL reports Cloudflare1033; SSH port may accept TCP but never supply a banner; a short startup makes the app work, then it disappears again. Diagnose this pattern, not every1033 as idle shutdown.

## Evidence-led sequence
1. Fetch exact public URL. Inspect Windows `wsl --list --verbose` without starting a distro. Record whether subsequent `wsl --exec` is a startup mutation.
2. If authorized, start the existing distro through available Windows access. Do not ask Owner to execute commands the agent can safely execute itself. Preserve source, route, credentials and network configuration.
3. Read WSL boot ID/uptime and shutdown journal. Distinguish clean poweroff, OOM, kernel failure, WSLg crash. A weston segfault preceding shutdown is correlation, not causation.
4. Verify installed WSL version and actual configuration. Microsoft documents systemd services do NOT keep WSL alive; `active`, `Restart=always`, and `Linger=yes` are insufficient lifetime evidence.
5. In official source tag3.0.3, `src/windows/common/WslCoreConfig.h` defaults `InstanceIdleTimeout` to15000ms. `src/windows/service/exe/LxssUserSession.cpp`2774–2791 registers idle termination against calling-process lifetime. Recheck for the installed version.
6. `wsl.exe -d <distro> -u <user> --exec /bin/true` exits immediately: it can restore access, not establish durable availability. A long-lived Windows-launched WSL client is a tested alternative: `wsl.exe -d <distro> -u <user> --exec /bin/sleep infinity`.
7. For authorized durable recovery, use the existing Windows account, non-admin Scheduled Task, AtLogOn plus periodic retry, IgnoreNew, no execution time limit. Verify account/distro, task Running, process command and ancestry independent of orchestration SSH. Interactive logon means logged-in account required; do not claim cold-boot-before-login support.
8. Confirm permanent client first, then remove only the specifically identified temporary client. Never terminate the whole distro for handoff. Stopping the last keepalive can reintroduce idle shutdown.
9. Validate beyond idle timeout with Windows-only state queries (avoid a new WSL exec on every sample), repeated canonical HTTP responses, unchanged boot ID, origin and service status, then a real mobile browser render. Do not force shutdown/logoff to test a live host without approval.

## Tested observation, not universal diagnosis
A short-lived startup was followed by clean poweroff approximately15seconds later. With a long-lived client,7public samples stayed200. After handoff to a Windows task and removal of temporary client,4additional samples stayed200; boot ID unchanged; mobile browser rendered without page errors. This establishes recovery of the observed recurring idle-stop mechanism, NOT the original shutdown caller or immunity to host sleep/crashes.

## Audit and reporting
- Audit real executed tool arguments/results, including delegated work. Exclude quoted docs, grep expressions and audit self-matches.
- State coverage/count/window; iteration-capped worker is partial. No shutdown command found is not proof none existed elsewhere.
- Keep separate: initial cause unknown; recurring failure explained; mitigation applied; runtime verified; remaining login/reboot/crash limitations.
- Local sandbox acceptance is not deployment. Owner needs native screenshot/file attachments, clearly labeled artifact versus canonical URL. Never call a local-only artifact100% ready for public use.

## Config alternative
Microsoft documents `[general] instanceIdleTimeout=-1` in Windows `.wslconfig`. It affects distro idle termination; `vmIdleTimeout` is a separate VM timer. Configuration changes/restarts need their own scope and anti-lockout authorization; do not auto-run `wsl --shutdown`. This alternative was researched, not applied/tested in this incident.

## Primary sources
- https://learn.microsoft.com/en-us/windows/wsl/systemd
- https://learn.microsoft.com/en-us/windows/wsl/wsl-config
- https://github.com/microsoft/WSL/blob/3.0.3/src/windows/common/WslCoreConfig.h
- https://github.com/microsoft/WSL/blob/3.0.3/src/windows/service/exe/LxssUserSession.cpp#L2774-L2791
