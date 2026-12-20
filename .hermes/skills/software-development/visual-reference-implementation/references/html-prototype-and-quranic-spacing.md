# HTML Prototype to Framework Fidelity and Quranic Spacing

Guidelines and lessons learned when migrating standalone HTML/CSS prototypes (e.g. Khatmine v7.2) into production component frameworks (Preact/React/Capacitor) with live Islamic datasets.

## 1. Strict 1:1 Prototype DOM & CSS Fidelity
- **Do Not Invent Divergent Markup:** When a user supplies an approved standalone HTML reference (e.g. `Khatmine_App_v7.2_AutoTheme_GlassNav.html`) with accompanying CSS, adopt the exact HTML structure, CSS class names, and layout containers directly into framework components.
- **Avoid Premature Re-architecting:** Do not replace the reference's container hierarchy with legacy wrapper classes (e.g. `.k-page`, `.k-card`, `.k-hero-focus`) or ad-hoc custom cards that alter margins, elevation, and responsiveness.
- **Wire Real Data into Reference Nodes:** Replace prototype mock strings and placeholders with real domain selectors (e.g. Tanzil Quran dataset, Kemenag translation, Adhan.js calculation, active reading plan progress) while keeping the prototype's exact DOM tree intact.

## 2. Quranic Arabic Typography & Line Headroom
- **Never Crush Line-Height Below 2.35–2.5:** In Quranic Arabic typography, characters carry stacked diacritical marks (tashkeel, tanwin, fathatan, kasratan, superscript alif khanjariyyah, and waqf stop symbols). Attempting to "tighten" spacing by dropping `line-height` below 2.0 (e.g. 1.82) causes diacritics on adjacent lines to collide, making the text suffocatingly cramped ("terlalu mepet") and exhausting to read.
- **Standard Mushaf Spacing Metrics:**
  - `font-family`: Dedicated Uthmani font (`QuranFont`, `UthmanicHafs`, `AmiriQuran`, serif)
  - `font-size`: `clamp(24px, 4.5vw, 32px)`
  - `line-height`: `2.45`
  - `text-align`: `justify`
  - `text-justify`: `inter-word`
  - `word-spacing`: `1.5px – 2px`
- **Ayah Rosettes & Numeral Embedding:**
  - Wrap verse numbers in a dedicated inline element (`<span class="ayah-number">`) using PUA glyphs (such as `QuranNumbers.ttf` with `\uE900 + verseNum`) or isolated badge containers.
  - Ensure the ayah marker does not break bidirectional text justification flow across lines.

## 3. In-Flow Translation vs. Obtrusive Drawers
- **In-Flow Layout:** Instead of spawning full-screen popups or blocking bottom sheets that cover the mushaf canvas during reading, position the translation/transliteration container (`.reader-translation`) directly below the mushaf paper card in normal page flow.
- **Interactive State:** When an ayah is tapped, highlight the ayah in place (`.ayah.marked`) and scroll to/update the translation card below without interrupting the reading experience.
- **Fallback Hint:** When translation or transliteration is toggled off in reading preferences, render a quiet dashed container indicating where settings can be toggled.

## 4. Persistent Dock in Mobile Reading Mode
- When the prototype specification preserves the 4-tab floating dock in reader mode (`body.reader-mode .bottom-nav { display: grid }`), keep the bottom navigation dock visible.
- Dedicated Scroll Shell: Give `#app.app-shell` a non-overlapping viewport height:
  ```css
  #app.app-shell, body.reader-mode #app.app-shell {
    height: calc(100dvh - 88px - env(safe-area-inset-bottom, 0px));
    overflow-y: auto;
    overscroll-behavior-y: contain;
  }
  ```
- Do not hide the dock or replace it with floating assistive buttons unless explicitly requested by the user.
