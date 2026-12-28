# Browser speedtest on VM111/WSL via Xvfb+Playwright (headful)

Verified 2026-12-18. VM111 has `firefox` but NO `xmllint`-heavy browser defaults
for automation; the fast path is Chromium via Playwright under Xvfb.

## VM111 quick check
- `$DISPLAY` is EMPTY → `--headless=False` Chromium fails (`Missing X server or $DISPLAY`,
  `platform failed to initialize`). Fix: start `Xvfb :99 -screen 0 1360x900x24` once, then
  `DISPLAY=:99 python`.
- Playwright + Chromium already installed for `agentops`: `~/.cache/ms-playwright/chromium*`
  and `python3 -c "import playwright"` works. No install needed.
- Default search hit is Google; **Google serves `/sorry` CAPTCHA from a datacenter IP** —
  do not rely on `google.com/search` screenshots. Land directly on the test site.

## Fast.com (not Ookla) — direct, no CAPTCHA
```python
from playwright.sync_api import sync_playwright
import pathlib, time, sys
out = pathlib.Path.home()/'.hermes/cache/screenshots/speedtest'
label = sys.argv[1] if len(sys.argv)>1 else 'vm111-fast'
with sync_playwright() as p:
    b = p.chromium.launch(headless=False, args=['--no-sandbox'])
    pg = b.new_page(viewport={'width':1280,'height':900})
    pg.goto('https://fast.com', timeout=45000)
    try: pg.wait_for_load_state('networkidle', timeout=25000)
    except Exception: pass
    time.sleep(25)                      # test takes ~10-20s; 25s is a safe settle
    pg.screenshot(path=str(out/f'{label}.png'))
    try:
        v = pg.query_selector('#speed-value')
        print("SPEED:", v.inner_text() if v else "n/a")
    except Exception as e: print("err", e)
    b.close()
```
- Run under `DISPLAY=:99 python3 …` with `background=true, notify_on_complete=true` —
  the 25 s sleep plus load easily exceeds a foreground tool timeout.
- Read the number from DOM (`#speed-value`) AND from the screenshot
  (`vision_analyze`) — the DOM is authoritative, the screenshot is evidence for Owner.
- Fast.com shows download only; upload needs “Show more info”. State that plainly if
  Owner wants upload.

## Speed numbers (2026-12-18, Fast.com download)
- VM111 (Chromium/Xvfb): **82 Mbps**
- PC Windows (Chrome, via Windows hook): **86 Mbps**
- curl-based Cloudflare probe earlier: ~64 Mbps — different methodology, only indicative.

## Do not
- Don't try Ookla's site via automation as the default pick — Owner asked for the
  first result (“bukan ookla”). Fast.com is the frictionless one.
- Don't parse a screenshot as the only source; confirm with DOM text.
- On the Windows host, `Start-Process chrome` from an SSH PowerShell session does NOT
  reliably touch the desktop session — see `windows-desktop-interactive-screenshot.md`
  for the scheduled-task hook that works.
