# Windows staged authentication-gateway migration

Use this when replacing an auth gateway on Windows, especially from an uploaded ZIP.

## Inspect first

- Check ZIP integrity, reject absolute/traversal paths and symlinks, list members, read README and scripts, verify any checksum manifest.
- Verify actual Windows host, PowerShell version, Node version/path, existing scheduled task names/actions/state, listening ports/PIDs, upstream health, and current public ingress target. Never dump task secrets or credential-bearing config.
- Compare package assumptions to the live host. A package can be compatible through native PowerShell/Task Scheduler support even if an earlier release assumed Linux/systemd.

## Stage without replacement

- Install under a fresh per-user private directory; do not overwrite existing files.
- Use a distinct free port bound only to `127.0.0.1`; preserve the legacy task, code-server upstream, firewall, tunnel, and ingress.
- Prefer supplied install/start/status scripts after review. Verify any generated task runs as the intended user, uses an explicit supported Node executable, has an appropriate trigger/restart policy, and does not run as SYSTEM unnecessarily.
- Keep staged bootstrap credentials local to the host terminal. Do not put passwords, one-time codes, hashes, cookies, SSH keys, or tunnel tokens into chat, logs, or the ZIP.

## Verify in layers

1. Run included tests on the target OS. Distinguish application failures from assumptions that do not port (such as POSIX `stat.mode` on NTFS or tests that expect the original ZIP root after installation).
2. Do not modify supplied tests only to obtain green. Report exact failures; continue with direct safe smoke tests.
3. Verify new task state and process, listener address/port, setup/login HTTP status with correct Host, redirect destination, upstream health, and legacy service still healthy.
4. A locally staged route is not proof the public domain uses it. Verify actual tunnel ingress target before browser cutover. Do not switch a live ingress until rollback is clear; staging success and public cutover are separate states.
5. Avoid bootstrap/password creation when not required for staging verification; do not claim full login tested unless a controlled end-to-end login was completed.

## Report

State install path, task name/status, exact bind, route test results, test-suite pass/fail with environment, legacy service state, public ingress status, credentials not handled, and explicit next blocker. Keep terse; never equate a local staging route with live public deployment.

## Observed package-test portability cases

- A Windows run of a Node test asserting POSIX file mode `0600` may report the Windows mode value (e.g. `438`) rather than `384`; this does not itself prove the NTFS ACL is unsafe. Verify the actual ACL via Windows security APIs.
- A package contract test that expects `config.env` absent from the pristine ZIP root can fail after the installer has generated `config.env` in that same installed root. Determine whether the test is intended for the archive or post-install tree before interpreting it.

These are diagnostic examples, not blanket waivers: security ACLs and package behavior still require direct verification.
