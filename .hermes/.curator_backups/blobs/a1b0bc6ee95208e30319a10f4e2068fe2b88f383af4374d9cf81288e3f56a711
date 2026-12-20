# Quran Reader Dark Mode and Waqf Marks Preservation

## 1. Dark Mode Reader Paper (`anti-blind` Invariant)
- **The Failure**: Applying dark mode to the overall application (`:root[data-theme="dark"]`, background `#121A15`), but leaving the central mushaf reading paper with hardcoded cream/white background (`#FFFDF2`) and dark ink (`#243026`).
- **The Impact**: In dark viewing conditions, a huge white rectangle in the middle of a dark shell severely blinds the user and destroys visual cohesion.
- **The Solution**:
  ```css
  :root[data-theme="dark"] .reader-paper {
    background: var(--bg-panel); /* e.g. #1B261F */
    color: var(--text);          /* e.g. #EEF2DC */
    border-color: var(--border);
    box-shadow: 0 12px 44px rgba(0, 0, 0, 0.45);
  }
  :root[data-theme="dark"] .reader-paper .ayahs {
    color: var(--text);
  }
  :root[data-theme="dark"] .reader-paper .ayah-number {
    border-color: var(--accent);
    color: var(--accent);
  }
  :root[data-theme="dark"] .reader-paper .bismillah {
    color: var(--text);
  }
  :root[data-theme="dark"] .reader-paper h2 {
    color: var(--accent);
  }
  ```

## 2. Waqf Signs (Hukum Bacaan) Dataset Binding
- **The Failure**: Utilizing "clean" or "minimal" Quran datasets (such as Tanzil clean Uthmani) that intentionally strip Arabic stop marks.
- **Missing Rules**: Readers lose critical recitation guidance:
  - Qaf-Lam (`ۗ` - Al-Waqfu Awla / better to stop)
  - Sad-Lam (`ۖ` - Al-Waslu Awla / better to continue)
  - Jim (`ۚ` - Waqf Ja'iz / permissible to stop)
  - Lam-Alif (`ۙ` - La Taqaf / do not stop)
  - Mim (`ۘ` - Waqf Lazim / mandatory stop)
  - Saktah (`ۜ` - short pause without breathing)
- **The Solution**: Bind the mushaf renderer to official datasets that preserve standard Unicode waqf marks (such as Kemenag RI or DigitalKhatt), ensuring the digital mushaf functions as a true native reciting tool.

## 3. Optical Spacing & Ligatures in Arabic Cursive
- **The Failure**: Applying generic web text rules (`word-spacing: 2px; text-justify: inter-word`) to Arabic mushaf text.
- **The Result**: Arabic words are separated by wide artificial gaps that disrupt kashida connections and optical rhythm.
- **The Solution**: Rely on native Quranic font metrics (KFGQPC Uthmanic Script Hafs or PDMS Saleem) with `word-spacing: 0`, edge-to-edge container fitting, and generous `line-height` (2.35–2.45) to prevent vertical collision of multi-level tashkeel and upper waqf marks.
