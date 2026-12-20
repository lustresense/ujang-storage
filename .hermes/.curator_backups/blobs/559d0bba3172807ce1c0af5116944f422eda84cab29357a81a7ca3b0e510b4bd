# Mobile Dense Typography and Visual Reference Matching

## Context and Failure Mode
When matching a mobile visual reference (e.g., reading apps, Quranic/Arabic mushaf, dense content readers like Azkar):
1. **The Padding Trap:** Developers reflexively wrap text in generic cards with heavy borders, shadows, and wide margins (`16px-24px`). In real mobile content readers, the content is nearly edge-to-edge: total horizontal padding is minimal (`4px-8px`), maximizing readability on narrow mobile viewports (~390px).
2. **The Line-Height & Word-Spacing Trap:** Defaulting to generous `line-height: 2.4-2.5` and positive word spacing creates jarring, empty horizontal and vertical gaps when combined with `text-align: justify`. Native reading references keep line-height snug (`1.80-1.95`) and `word-spacing: 0` so the text block stays cohesive and diacritics connect naturally.
3. **Complex Script Scale Deficit:** In scripts with extensive vertical diacritics/tashkeel (Arabic, Nastaliq, Thai), a 22px-24px font renders optically tiny because diacritics consume half the vertical bounding box. To match a reference's perceived legibility, base font sizes on mobile must be upscaled significantly (e.g. `clamp(1.85rem, 6.2vw, 2.35rem)` or ~30px-36px).
4. **Embedded In-line Badge/Rosette Proportions:** Inline markers (verse numbers, section badges) cannot stay at static ~10px-12px sizes. They must scale to match the increased line height (e.g. ~32px-36px rosette diameter) and feature bold, high-contrast numerals (`14px-17px`, font-weight 800) to remain legible on retina mobile screens.

## Checkpoints for Matching Dense Mobile References
- **Viewport Utilization:** Eliminate outer card containers and heavy padding. Set container margins to zero or minimal (`4px-8px`).
- **Typography Density:**
  - `text-align: justify` with `text-justify: inter-word`.
  - `word-spacing: 0px` to avoid awkward justification stretching.
  - `line-height: 1.82 - 1.95` for dense scripts.
- **Font Licensing & OpenType Ligature Audit:**
  - Before bundling fonts found in scraped/decompiled assets, inspect metadata with `fc-scan` or `strings`. Many popular app fonts (like PDMS Saleem) are freeware with strict redistribution prohibitions.
  - Substitute verified 100% legal, royalty-free or SIL Open Font License (OFL 1.1) equivalents (e.g. KFGQPC Uthmanic Hafs or Amiri Quran) that provide the required OpenType ligature features (`cv01`, `cv02`, `liga`, `calt`).
