# Worked example: VM 111 → WSL PC (this pair)

Concrete command templates that worked end-to-end. Swap host/user/port for other pairs.

## SSH one-liner (from VM → WSL)
```
SSH='ssh -i ~/.ssh/id_ed25519_ujang_wsl -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=8 -p 2222 user_06@10.252.173.211'
```
WSL SSH is reachable on Windows LAN `10.252.173.211:2222` via portproxy — NOT port 22.

## Copy source to WSL + extract (WSL lacks `unzip`)
```
scp -i ~/.ssh/id_ed25519_ujang_wsl -P 2222 -o IdentitiesOnly=yes <file>.zip \
    user_06@10.252.173.211:~/projects/<file>.zip
$SSH 'cd ~/projects && python3 -m zipfile -e <file>.zip . '
```

## node/npm PATH (non-login SSH shell does NOT load nvm)
```
$SSH "bash -lc 'which node'"   # -> /home/user_06/.nvm/versions/node/v20.20.2/bin/node
export PATH="/home/user_06/.nvm/versions/node/v20.20.2/bin:$PATH"
```

## Start server on WSL, surviving SSH exit
```
$SSH 'cd ~/projects/<app> && PATH="/home/user_06/.nvm/versions/node/v20.20.2/bin:$PATH" \
      setsid node server/index.js >/tmp/app.log 2>&1 </dev/null & disown'
# channel may time out (255/124); that's expected. Verify on a FRESH connection:
$SSH 'curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:4322/'
```

## SSH tunnel (local VM 4322 → WSL 4322)
Run as a tracked background process:
```
ssh -i ~/.ssh/id_ed25519_ujang_wsl -o BatchMode=yes -o IdentitiesOnly=yes \
    -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 -p 2222 -N \
    -L 127.0.0.1:4322:127.0.0.1:4322 user_06@10.252.173.211
```
Verify locally: `curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:4322/` → 200.

## Playwright chromium on the VM (no system Chromium; Firefox only)
```
cd ~ && uv venv ~/.pwvenv --python 3.11
source ~/.pwvenv/bin/activate
uv pip install playwright
playwright install chromium    # ~120MB -> ~/.cache/ms-playwright
```

## Probe the app's real controls before shooting
Module-scoped SPA — enumerate `data-action`/`data-value` instead of calling JS:
```
roles = await pg.eval_on_selector_all('[data-action="role"]',
          'els=>els.map(e=>e.dataset.value)')
navs  = await pg.eval_on_selector_all('[data-action="nav"]',
          'els=>els.map(e=>e.dataset.value)')
```
Then click: `await pg.click('[data-action="role"][data-value="eo"]')`.

## Shoot script shape (full_page, error hooks, reload-per-role)
```
pg.on("console", lambda m: errs.append(m.text) if m.type=="error" else None)
pg.on("pageerror", lambda e: errs.append(str(e)))
await pg.goto(BASE, wait_until="networkidle")
await pg.click('[data-action="role"][data-value="X"]'); await pg.wait_for_timeout(650)
await pg.screenshot(path=f"{OUT}/{name}.png", full_page=True)
```
Reload `goto(BASE)` between top-level roles to reset SPA state cheaply.

## Verify
- file size: `<3KB` PNG is likely blank.
- spot-check 1–2 with `vision_analyze` to confirm real rendered content.
- assert the error-hook list is empty.
