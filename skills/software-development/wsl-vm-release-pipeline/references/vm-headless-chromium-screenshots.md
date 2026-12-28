# VM-side headless Chromium screenshots (send visual proof to Telegram)

## When to use
Need to show the Owner a live page (WSL-hosted app exposed via Cloudflare/whoever) as a Telegram MEDIA attachment, from the VM.

## Why not the obvious paths
- `browser_exec` (browser-use) can fail with `chrome-not-running: no supported browser is running and none could be launched` — if Chrome isn't already running on the VM, don't loop; fall through to the direct Binary.
- Playwright/Chromium launched **inside WSL** writes screenshots to the **WSL filesystem** (`/home/user_06/.hermes/...`). The VM can't read those to attach them to Telegram, and transferring WSL→VM requires an extra hop (base64 splitting gets mangled for multi-MB files). Skip that entirely.

## Working method (write straight to the VM)
The VM usually already has Playwright's Chromium cached (used by browser tooling). Use it directly as a one-shot screenshotter; the file lands on the VM where MEDIA can attach it:
```bash
CHROME=/home/agentops/.cache/ms-playwright/chromium-1248/chrome-linux64/chrome   # list ~/.cache/ms-playwright to find the real number/path
mkdir -p ~/.hermes/cache/screenshots/<topic>
"$CHROME" --headless --no-sandbox --disable-gpu --hide-scrollbars \
  --window-size=1280,800 --virtual-time-budget=6000 \
  --screenshot=$HOME/.hermes/cache/screenshots/<topic>/home.png \
  https://dev.momominum.tech/
```
- Loop routes: `for p in "level1=/level1" ...; do n=${p%%=*}; u=${p#*=}; ...; done`
- Screenshots belong in `~/.hermes/cache/screenshots/<topic>/` (workspace-hygiene rule — never `~/screenshots`).
- Then attach with `MEDIA:/home/agentops/.hermes/cache/screenshots/<topic>/home.png` in the reply.

## Caveats
- `--virtual-time-budget` fast-forwards timers; bump to ~8000–10000 for media-heavy/runtime pages that need more settle time; otherwise the shot may catch a partially hydrated page.
- Webcam-dependent pages still need a real camera — a headless screenshot proves layout/boot, not camera behavior.
