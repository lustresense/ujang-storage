---
name: remote-web-visual-qa
description: Screenshot a web app on a remote host via SSH tunnel.
---

# Remote Web Visual QA (SSH tunnel + Playwright)

Do this when the target web app's source AND runtime live on a **remote host**
reachable by SSH from the machine you drive the browser on (here: WSL PC ← VM),
and the owner wants real screenshots / visual QA of every screen.

Do NOT clone the repo onto the driving machine just to screenshot it — keep the
build+run on the host that owns the source, tunnel a port across, and shoot.

## Architecture

```
[remote host: server runs here]  --ssh -L-->  [local VM: Playwright chromium]  -->  screenshots
   e.g. WSL PC, node on 127.0.0.1:PORT          headless, ~/.pwvenv
```

Server binds loopback on the remote host; SSH `-L` forwards a local port to it;
Playwright (installed on the local/VM side) navigates to `http://127.0.0.1:<port>`.

## Steps

1. **Get the source onto the remote host.** If it arrived as an upload, `scp` it
   over the same SSH key, then extract **on the remote host** (that host may lack
   `unzip` — fall back to `python3 -m zipfile -e`). Extract into a real project
   folder under the host's `~/projects/...`, not `/tmp`.

2. **Install deps + run tests on the remote host.** Non-login SSH shells often
   do NOT load the version manager's PATH. Resolve the runtime binary's absolute
   path first (see pitfalls), export it, then `npm install` / `npm test`.

3. **Serve the app on the remote host, surviving the SSH exit.** Start the server
   detached; it will NOT outlive the SSH session unless you redirect all three
   fds and disown. Verify from a FRESH ssh connection that the port answers
   (`curl -s -o /dev/null -w '%{http_code}'`) before tunneling.

4. **Open an SSH tunnel from the local machine.** `ssh -N -L 127.0.0.1:LOCAL:127.0.0.1:REMOTE user@host`
   run as a tracked background process. Re-check the port it must forward to —
   a wrong `-p` silently yields `HTTP 000`. Confirm with a local `curl`.

5. **Install Playwright chromium on the local side** (if no Chromium present):
   `uv venv ~/.pwvenv && source ~/.pwvenv/bin/activate && uv pip install playwright && playwright install chromium`.

6. **Shoot every screen by CLICKING REAL UI ELEMENTS**, not by calling app JS.
   SPA app functions are module-scoped — `window.startRole` etc. are undefined in
   `page.evaluate`. Enumerate the actual `data-action`/`data-value` attributes
   first (probe script), then drive clicks. Reload the page per top-level role to
   reset state cheaply. Use `full_page=True`.

7. **Verify before delivering:** check file sizes (a `<3KB` png is likely blank),
   spot-check 1–2 with `vision_analyze` to confirm real rendered content, and
   count console/page errors captured by the `page.on("console"/"pageerror")` hooks.

## Pitfalls (all hit and solved this session)

- **Non-login SSH PATH:** `node`/`npm` missing. Fix: `export PATH="/home/user_06/.nvm/versions/node/<ver>/bin:$PATH"` (resolve via `bash -lc 'which node'` on the host).
- **Detached server over SSH:** `setsid node app &` still hangs the channel. Fix: `... node app.js >/tmp/app.log 2>&1 </dev/null & disown` then accept the channel timeout and verify from a NEW connection.
- **Tunnel forwards to wrong port:** symptom `curl -> HTTP 000`. The WSL SSH here is on `-p 2222` (Windows portproxy), NOT 22. Always carry `-p 2222`.
- **`unzip` missing on host:** use `python3 -m zipfile -e archive.zip dest/`.
- **Module-scoped app globals:** `window.<fn> is not a function` → click the DOM (`[data-action="x"][data-value="y"]`) instead of invoking internals.
- **No browser on a headless VM:** only Firefox present; install Playwright chromium (above) rather than trying `browser-use`, which needs an already-running Chrome.

See `references/wsl-vm-worked-example.md` for the exact command templates used on
this VM↔WSL pair (node path, server start, tunnel, probe, shoot script).
