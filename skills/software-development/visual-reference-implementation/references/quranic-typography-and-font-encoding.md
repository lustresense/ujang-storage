# Quranic Typography and Font Encoding Patterns

## Visual Spacing vs. Technical Spacing
- **Technical Spacing Trap:** Blindly relying on browser layout engines with default CSS (`text-justify: inter-word`, arbitrary container paddings, card wrappers) produces unnatural white gaps between words.
- **Visual Spacing Principle:** In Quranic and complex Arabic typography, optical rhythm is paramount. Words must maintain tight, uniform inter-word spacing (`word-spacing: 0px`). Justification should never introduce gaping voids.
- **Full Viewport Utilization:** Mobile mushaf readers avoid bulky cards, borders, or shadows. Content spans edge-to-edge with minimal margin (4px–10px) to maximize readability on narrow smartphone viewports.
- **Vertical Line Metrics:** Arabic diacritics (tashkeel, tanwin, waqf signs) occupy substantial vertical space. Tighten `line-height` (typically ~1.95–2.15) so stacked marks nest harmoniously without floating across huge empty bands.

## PUA Glyph Encoding for Ayah Rosettes
- **The Problem:** Rendering verse markers via multi-element overlays (e.g., SVG flower background with absolute-positioned text digits) easily desyncs, misaligns across browser zoom levels, and breaks bidirectional text justification.
- **The Solution (QuranNumbers Pattern):** Dedicated Quranic fonts (like `QuranNumbers.ttf` in apps such as Azkar) encode each ayah marker (1 to 286) as a single composite glyph in the Unicode Private Use Area (PUA):
  $$\text{Codepoint} = \text{U+E900} + \text{VerseNumber}$$
  - Ayah 1 = `\uE901`
  - Ayah 6 = `\uE906`
  - Ayah 286 = `\uEA1D`
- **Advantage:** The ornate floral rosette and centered Arabic-Indic numeral are rendered together as an immutable, native font glyph that flows seamlessly inside the justified text stream.

## Quran Font Licensing Reality
- **PDMS Saleem Quran Font (`QuranFont.otf`):** Freeware restricted. Free for personal use, but redistributing/bundling in commercial applications is strictly prohibited by PDMS EULA.
- **KFGQPC Uthmanic Hafs / Uthman Taha Naskh:** Official font from King Fahd Glorious Quran Printing Complex (Madinah). Royalty-free for app bundling under KFGQPC license provided the font file remains unmodified.
- **Amiri Quran:** 100% open-source under SIL Open Font License 1.1 (OFL). Fully permissive for commercial use, bundling, and web embedding.
