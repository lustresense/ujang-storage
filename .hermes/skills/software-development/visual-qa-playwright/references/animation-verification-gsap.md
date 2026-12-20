# Animation Verification & Inline GSAP Pattern

Panduan verifikasi animasi (GSAP, SVG clip-path) dan timing Playwright untuk visual QA.

## 1. Playwright Animation Sequence Verification

Untuk memverifikasi animasi berbasis timeline (misal: IntroLoader, Splash screen, Transisi halaman):

### Script Capture Multi-Frame:
```python
import asyncio
from playwright.async_api import async_playwright

async def capture_sequence():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        # Gunakan viewport mobile (390x844) dan full_page=False
        # agar overlay fixed-position tidak tenggelam di scrollable body
        page = await browser.new_page(viewport={'width': 390, 'height': 844})
        
        await page.goto('http://localhost:4321', wait_until='domcontentloaded')
        
        # Capture di milestone timing
        await page.wait_for_timeout(200)   # T=200ms: Initial state / dots pulse
        await page.screenshot(path='anim_t200.png', full_page=False)
        
        await page.wait_for_timeout(600)   # T=800ms: Mid-state / flying dots
        await page.screenshot(path='anim_t800.png', full_page=False)
        
        await page.wait_for_timeout(1000)  # T=1800ms: Reveal letters / write-on
        await page.screenshot(path='anim_t1800.png', full_page=False)
        
        await page.wait_for_timeout(1000)  # T=2800ms: Full logo assembled
        await page.screenshot(path='anim_t2800.png', full_page=False)
        
        await page.wait_for_timeout(1200)  # T=4000ms: Fade out overlay dimulai
        await page.screenshot(path='anim_t4000.png', full_page=False)
        
        await page.wait_for_timeout(2000)  # T=6000ms: Overlay hilang total
        await page.screenshot(path='anim_t6000.png', full_page=False)
        
        await browser.close()

asyncio.run(capture_sequence())
```

### Vision Analyze Checklist:
- `T=200ms`: 3 dots pulse staggered di tengah layar krem
- `T=800ms`: Dots terbang ke posisi huruf
- `T=1800ms`: Huruf reveal RTL via clip-path
- `T=2800ms`: Full logo (3 ketupat + crescent moon) utuh
- `T=4000ms`: Fade out overlay mulai
- `T=6000ms`: Overlay hilang total, landing page interaktif penuh

---

## 2. Astro + React Hydration + GSAP Pattern

### Masalah:
- React hydration (`client:only` atau `client:load`) memakan waktu download bundle JS.
- Jika animasi loader menunggu React mount, layar akan blank/statis terlalu lama.
- Jika splash screen di-render static tapi CSS `opacity: 1`, splash tampil statis tanpa animasi.

### Solusi:
1. **Server-rendered HTML Splash**: Render SVG dan container splash langsung di `BaseLayout.astro`.
2. **Inline Script Execution**: Load GSAP via CDN di `<script is:inline>` dan jalankan timeline seketika saat HTML parse.
3. **Clip-path SVG Reveal**: Gunakan `rect` di dalam `<clipPath>` untuk animasi write-on RTL. Animasikan `rect.x` dan `rect.width` via GSAP `attr:{}`.
4. **React Hydration Handshake**: React component (`IntroLoader.tsx`) tidak me-render SVG ulang, melainkan hanya memanggil `window.__APP_READY__()` saat hydrate selesai untuk men-trigger fade out overlay.

```html
<!-- BaseLayout.astro -->
<div id="app-splash" class="splash-overlay">
  <svg viewBox="0 0 671 277">
    <defs>
      <clipPath id="clip-letter"><rect id="rect-letter" x="390" width="0" height="320" /></clipPath>
    </defs>
    <circle id="dot-1" ... />
    <path clip-path="url(#clip-letter)" ... />
  </svg>
</div>

<script is:inline>
  (function() {
    const script = document.createElement('script');
    script.src = 'https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js';
    script.onload = () => {
      // Jalankan GSAP timeline sebelum React load
    };
    document.head.appendChild(script);

    window.__APP_READY__ = () => {
      document.getElementById('app-splash')?.classList.add('hidden');
    };
  })();
</script>
```
