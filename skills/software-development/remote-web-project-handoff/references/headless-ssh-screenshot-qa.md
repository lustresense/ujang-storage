# Headless Screenshot QA over an SSH Tunnel (agent on VM → app on WSL)

When the app runs on the Owner's WSL PC and the agent runs on a separate VM,
do NOT install a browser on WSL and do NOT copy the repo to the VM. Keep the
code on WSL, tunnel the port, and screenshot from the VM. Only pixels travel.

This is distinct from the Cloudflare quick-tunnel flow in the parent SKILL.md:
that one exposes a preview URL to a human on a phone; this one is for the agent
driving headless Chromium against a loopback-forwarded port.

## 1. Start the app detached on WSL

WSL's non-login SSH PATH hides nvm/node — use the absolute nvm path. Detach so
the server outlives the SSH call:

```bash
ssh <wsl> 'cd <proj> && PATH="$HOME/.nvm/versions/node/<ver>/bin:$PATH" \
     setsid node server/index.js >/tmp/app.log 2>&1 </dev/null & disown'
```

The launching SSH call may hang until its timeout — that is expected; the
process survives. Verify from a NEW ssh call, never the same one:

```bash
ssh <wsl> 'curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:<port>/'
```

If the port is already occupied (a dev server left running), reuse it — just
confirm the process identity with `ss -tlnp | grep <port>` first.

## 2. Tunnel from the VM

**Include `-p <sshport>`.** Omitting it makes ssh dial port 22 and the forward
silently never binds; `curl` then returns `000` with no other error.

```bash
ssh -i <key> -p <sshport> -N -L 127.0.0.1:<localport>:127.0.0.1:<port> user@host &
curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:<localport>/   # expect 200
```

`ExitOnForwardFailure=yes` surfaces a bind conflict instead of hanging.

## 3. Install Playwright Chromium once on the VM

The `browser-use` CLI requires an installed Chrome, which a headless VM lacks.
Playwright ships its own Chromium and runs headless:

```bash
uv venv ~/.pwvenv --python 3.11
source ~/.pwvenv/bin/activate && uv pip install playwright
playwright install chromium     # ~120MB, one-time
```

## 4. One script, many screens

Drive the app through its real UI and write numbered PNGs. Wrap each step in
try/except so one missing element logs `skip` instead of killing the batch.
Subscribe to `console` + `pageerror` and print them at the end — zero errors is
real evidence the render path is healthy.

```python
errors = []
page.on("pageerror", lambda e: errors.append(str(e)))
page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)

for role in roles:
    try:
        await page.goto(BASE, wait_until="networkidle")
        await page.click(f'[data-action="role"][data-value="{role}"]')
        await page.screenshot(path=f"{OUT}/{role}.png", full_page=True)
    except Exception as e:
        print(role, "skip", e)
print("ERRORS:", errors or "(none)")
```

## Pitfalls that produce silently-wrong screenshots

- **SPA state is not in the URL.** Multi-role apps dispatch on in-memory state
  (`ui.role`, `ui.page`), not the path. For ES-module bundles, app functions are
  NOT on `window` — `page.evaluate('startRole("x")')` throws
  `is not a function`. Enumerate real elements instead:
  `page.$$eval('[data-action="role"]', els => els.map(e => e.dataset.value))`.
  A fresh `goto(BASE)` between roles is the cleanest reset.
- **Verify before delivering.** A "successful" capture can still be blank.
  Check each PNG's size (`ls -la`, flag anything <3KB) and eyeball a sample with
  `vision_analyze` ("rendered content or blank?"). Never send unverified shots.

For the animation/toolbar gotchas that blank out sections of an otherwise
healthy page, see `visual-qa-playwright` → "Screenshot Automation Gotchas".
