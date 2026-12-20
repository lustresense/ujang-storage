# Interactive Video Demo Recording with Playwright

Use when the user or project demands interactive verification ("ga percaya, cobain sendiri", "video demo harus interaktif") instead of static screenshots.

## Architecture

Headless Playwright native video recording captures user journeys as `.webm`. Since `.webm` (VP9) often fails to preview or stream inline in mobile chat clients (e.g. Telegram), the video is transcoded via `ffmpeg` into H.264 Baseline MP4 with `+faststart` and delivered as a native media attachment.

## Workflow

### 1. Workspace Hygiene
All temporary recordings and final artifacts MUST live under `~/.hermes/cache/` (e.g. `~/.hermes/cache/<topic>/video_raw/`), NEVER directly in `$HOME` or `~/screenshots`.

### 2. Playwright Script Template (Python)

```python
import asyncio
import os
import glob
from playwright.async_api import async_playwright

async def record_demo():
    raw_dir = '/home/agentops/.hermes/cache/demo_raw'
    os.makedirs(raw_dir, exist_ok=True)
    for f in glob.glob(f'{raw_dir}/*'):
        os.remove(f)

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        context = await browser.new_context(
            viewport={'width': 390, 'height': 844},
            user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Mobile/15E148 Safari/604.1',
            is_mobile=True,
            has_touch=True,
            record_video_dir=raw_dir,
            record_video_size={'width': 390, 'height': 844}
        )
        page = await context.new_page()

        # Step 1: Landing
        await page.goto('https://target-url.com/')
        await page.wait_for_timeout(2000)

        # Step 2: Interactive user flows with deliberate pauses (1-2s) for human readability
        await page.evaluate("window.scrollTo({ top: document.body.scrollHeight, behavior: 'smooth' })")
        await page.wait_for_timeout(1500)

        # Step 3: Trigger modal/drawer & close with explicit, scoped selector
        await page.click('button.avatar')
        await page.wait_for_timeout(2000)
        await page.click('.header-close-btn')
        await page.wait_for_timeout(1000)

        # Step 4: Finalize video (MANDATORY: close page & context to flush video to disk)
        await page.close()
        await context.close()
        await browser.close()

asyncio.run(record_demo())
```

### 3. Transcoding to Faststart MP4

Transcode the raw `.webm` into compatible MP4:
```bash
ffmpeg -y -i /home/agentops/.hermes/cache/demo_raw/page*.webm \
  -c:v libx264 -pix_fmt yuv420p -profile:v baseline -level 3.0 -movflags +faststart \
  /home/agentops/.hermes/cache/<topic>/demo.mp4
```

### 4. Telegram Delivery
Deliver using platform native media syntax:
```text
MEDIA:/home/agentops/.hermes/cache/<topic>/demo.mp4
```

## Pitfalls & Safeguards
- **Unclosed Context Trap**: If `context.close()` is not called before script exit, Playwright does not flush the video file header and the output `.webm` remains corrupt or 0 bytes.
- **Selector Timeout**: Avoid loose selectors like `.backdrop button` which may match multiple elements or hang. Use scoped IDs or semantic selectors (`#bottomNav a[href="/schedule"]`).
- **Pacing**: Interactive demos must have `wait_for_timeout(1200-2000)` between actions so the viewer can visually track state changes and animations.
