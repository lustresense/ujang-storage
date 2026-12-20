# Mobile Viewport & Immersive Reader Patterns

Reference guidelines for responsive mobile web, Capacitor webviews, and distraction-free reader applications.

## 1. Mobile Viewport Scale-Out Prevention (Anti-Overflow)

A common mobile rendering defect on iOS Safari and Android Chrome is the "scale-out bug": the webpage renders shrunk to the left half of the screen, leaving a wide empty dark margin on the right.

### Root Causes
- Fixed-width containers (`width: 600px` or `min-width: 480px` on a 390px mobile viewport).
- Wide typography lines: un-wrapped Arabic text, long single-word headings, or non-wrapping flex rows.
- Absolute or fixed positioned elements with unbounded `left`/`right` coordinates.
- Missing `box-sizing: border-box` causing padding to push elements beyond 100vw.

### Mandatory Fix Pattern
```css
html, body {
  width: 100%;
  max-width: 100vw;
  overflow-x: hidden;
  margin: 0;
  padding: 0;
}

*, *::before, *::after {
  box-sizing: border-box;
}

/* Prevent fixed bottom navigation from colliding with content */
body.has-bottom-nav {
  padding-bottom: calc(80px + env(safe-area-inset-bottom, 0px));
}

.bottom-bar {
  position: fixed;
  bottom: env(safe-area-inset-bottom, 12px);
  left: 50%;
  transform: translateX(-50%);
  width: calc(100% - 28px);
  max-width: 460px;
}
```

## 2. Immersive Reader Architecture (Distraction-Free)

For holy texts (Mushaf Al-Qur'an), e-readers, and reading trackers:

### Default Clean Layout
- **Pure Text Surface:** The primary reading area must display only the authentic source text (e.g. Arabic rasm Uthmani) with inline verse end markers (`۝` U+06DD + Eastern Arabic digits `۝١`, `۝٢`).
- **Zero Inline Distraction:** Do not interleave English/Indonesian translations or Romanized transliterations between holy verses by default. It breaks the visual flow of the Mushaf.
- **Paginated Mushaf Standard:** Divide text into standard 604-page Madinah Mushaf frames rather than an infinite vertical scroll. 1 screen = 1 page.

### Secondary Content Separation
- Place translations, footnotes, tafsir, and word-by-word meanings in a dedicated off-canvas sheet (Slide-up Bottom Sheet or Right Drawer).
- Trigger sheet on-demand when user taps a specific verse.

## 3. Floating AssistiveTouch Controller (iOS Style)

Instead of persistent top/bottom navigation bars taking up screen real estate during reading:
- **Collapsed State:** A small, unobtrusive floating button with high-blur glassmorphism background (`backdrop-filter: blur(12px); background: rgba(var(--bg-rgb), 0.75)`).
- **Expanded State (Pop-up Settings):** Clicking reveals a compact control modal with:
  1. Feature toggles (Translation drawer, Transliteration, Dark/Sepia theme).
  2. Quick navigation (Jump to page 1–604, Return to Library).
  3. Bookmark action (Save page to custom bookmarks).

## 4. Location & Sensor UX (Prayer & Qibla)
- **Zero-Friction Geolocation:** Offer a prominent "Auto-Detect via GPS" button that reads `navigator.geolocation` directly into astronomical calculation routines without requiring city selection.
- **Searchable City Sheet:** Replace rigid `<select>` dropdowns with a search-filtered list of all regional regencies/cities to handle extensive lists (e.g. 514 cities in Indonesia) without lag.
- **Offline Qibla Bearing:** Calculate Ka'bah direction using spherical trigonometry (`atan2`) directly on client coordinates, paired with `DeviceOrientationEvent` for native compass rotation without external API calls.
