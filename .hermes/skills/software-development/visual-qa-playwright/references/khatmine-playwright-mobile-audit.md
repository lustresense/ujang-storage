# Khatmine Playwright Mobile Audit Pattern

## Context
Live visual QA audit of Khatmine (Preact + Capacitor + Bun) at `https://khatmine.lustresense.me/` using Playwright mobile viewport 390x844 (iPhone 12/13/14 emulation). Conducted from VM 111 via `browser_use` CLI or native Playwright.

## Verified Flow Matrix (13 items)

| # | Flow | Viewport | Key Assertions |
|---|------|----------|----------------|
| 1 | Dashboard Hero | 390x844 | Hero buttons "Lanjut Membaca" & "Jadwal" outline pill 999px parity; scroll padding `calc(124px + safe-area)` prevents dock overlap |
| 2 | Dashboard Scroll | 390x844 | "Terakhir dibuka" card & "Buka mushaf" CTA visible below fold |
| 3 | Quick Settings Drawer | 390x844 | Avatar tap → drawer; "Sedekah kolak" button `var(--text, #1E2B22)` contrast on cream |
| 4 | Jadwal Pagination | 390x844 | 3-segment `< Hari X dari 30 >` zero-wrap, symmetric, sticky bottom |
| 5 | Mushaf Reader | 390x844 | Unicode escapes cleaned; single-ring ayah marker; AyahActionSheet icons `volume-2`, `volume-x`, `share-2`, `book` |
| 6 | Prayer Tab | 390x844 | Pill toggle 999px Salat vs Kiblat |
| 7 | Qibla Compass | 390x844 | Compass disc rotates to Ka'bah bearing; sensor gate button high contrast |

## Script Template (VM 111)
```python
# ~/.hermes/cache/khatmine-test/run_interactive_test.py
import asyncio
from playwright.async_api import async_playwright

async def run_khatmine_audit():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)  # visible for video
        context = await browser.new_context(
            viewport={"width": 390, "height": 844},
            device_scale_factor=3,
            is_mobile=True,
            has_touch=True,
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15"
        )
        # Enable video recording
        context = await browser.new_context(record_video_dir="video_raw/")
        
        page = await context.new_page()
        await page.goto("https://khatmine.lustresense.me/", wait_until="networkidle")
        
        # Sequence of interactions with screenshots
        flows = [
            ("01_dashboard", lambda: page.screenshot(path="screenshots/01_dashboard.png")),
            ("02_dashboard_scrolled", lambda: (page.evaluate("window.scrollTo(0, document.body.scrollHeight)"), page.screenshot(path="screenshots/02_dashboard_scrolled.png"))),
            ("03_quick_settings", lambda: (page.click('[aria-label="Quick settings"]'), page.screenshot(path="screenshots/03_quick_settings.png"))),
            ("04_jadwal", lambda: (page.goto("https://khatmine.lustresense.me/jadwal"), page.screenshot(path="screenshots/04_jadwal.png"))),
            ("05_reader", lambda: (page.goto("https://khatmine.lustresense.me/mushaf/1"), page.click('.ayah:first-child'), page.screenshot(path="screenshots/05_reader.png"))),
            ("06_prayer_qibla", lambda: (page.goto("https://khatmine.lustresense.me/prayer"), page.screenshot(path="screenshots/06_prayer_qibla.png"))),
        ]
        
        for name, action in flows:
            await action()
            await asyncio.sleep(1)  # settle animations
        
        await context.close()
        await browser.close()

asyncio.run(run_khatmine_audit())
```

## Video Post-Processing (ffmpeg)
```bash
# Concatenate raw webm segments → MP4 (Telegram compatible)
ffmpeg -y -i "video_raw/page*.webm" \
  -c:v libx264 -pix_fmt yuv420p -profile:v baseline -level 3.0 -movflags +faststart \
  khatmine_mobile_demo.mp4
```

## Vision Analysis Checklist (per screenshot)
- [ ] No horizontal overflow (`document.documentElement.scrollWidth <= window.innerWidth`)
- [ ] Safe-area insets respected (iOS notch/home indicator)
- [ ] Touch targets ≥ 44×44px
- [ ] No clipping by bottom dock (`.bottom-nav` / floating nav)
- [ ] Text contrast WCAG AA (dark mode `#EEF2DC` on dark, `#1E2B22` on light)
- [ ] Animations smooth (GSAP timelines complete without jank)
- [ ] SVG icons render crisp (no missing `volume-2`, `share-2`, etc.)

## Artifacts Location
```
~/.hermes/cache/khatmine-test/
├── screenshots/           # 8+ PNG files per audit
├── video_raw/             # Raw webm segments
└── khatmine_mobile_demo.mp4  # Final MP4 for Telegram
```

## Known Pitfalls (this project)
1. **IntroLoader lockout** — `sessionStorage.getItem('khatmine_intro_done')` guard required; otherwise splash blocks reader on revisit
2. **Unicode escapes in JSX** — `\u2019`, `\u0633...`, `\u2705` render as literal strings; must replace with actual chars
3. **Icon component switch cases** — string literals need quotes: `case 'volume-2':` not `case volume-2:`
4. **Bottom dock padding** — `.app-shell` needs `padding-bottom: calc(124px + env(safe-area-inset-bottom, 0px)) !important`
5. **ReaderPage floating controls** — new immersive controls replace app tabs; verify z-index and touch passthrough