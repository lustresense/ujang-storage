# Azkar-Style Mushaf & Mobile Touch Architecture

Lessons learned from auditing mobile viewport defects, "gabisa dipencet" touch issues, and Azkar/Mushaf Makkah native rendering patterns.

## 1. Why Pure HTML Text-Flow Fails for Fixed-Layout Mushaf
- **Font Rendering Variance:** Different mobile engines (iOS WebKit vs Android Blink) render complex Arabic ligatures and waqf marks with varying line widths and heights.
- **Line-Breaking Glitches:** Standard Mushaf Al-Madinah follows a strict 15-line page layout. Pure CSS text justification breaks line boundaries, leading to awkward line wrapping and layout spillover.
- **Touch Hitbox Gaps:** Inline `<span>` elements inside justified text frequently lose touch/click hitboxes on mobile Safari when wrapped across lines.

## 2. The Hybrid Vector SVG + Percentage Hotspot Architecture (Azkar Pattern)
- **Canvas Baseline:** Standardize on the fixed page dimensions of the Madinah Mushaf: `1352 x 2170` px (`aspect-ratio: 1352 / 2170`).
- **Vector Artwork Layer:** Render authentic King Fahd Complex (KFQC) SVG pages (`1.svg`–`604.svg`). Vector graphics remain pin-sharp at any device pixel ratio (Retina, OLED) without memory bloat.
- **Interactive Hotspot Overlay Layer:**
  - Place a coordinate overlay over the SVG using percentage-based bounding boxes:
    ```
    top = (y1 / 2170) * 100%
    left = (x1 / 1352) * 100%
    width = ((x2 - x1) / 1352) * 100%
    height = ((y2 - y1) / 2170) * 100%
    ```
  - Coordinates are stored in compact JSON per page (`text_highlights: [{x1, y1, x2, y2, sura, aya}]`).
  - Tapping any hotspot highlights the ayah and triggers a bottom sheet drawer containing the Indonesian translation (e.g. Kemenag) and Tafsir Al-Muyassar.

## 3. Strict Anti-Slop UI & Native Mobile Touch Guidelines
- **Zero Emoji as UI Icons:** Never use emojis (`📍`, `🔍`, `📖`, `★`, `☆`, `🕋`, `✕`) for interface controls or status indicators. Use standardized vector SVG icons (e.g. Lucide) with consistent stroke widths (`strokeWidth={2}`) and `currentColor`.
- **44x44px Minimum Touch Targets:** All interactive buttons, floating toggles, and modal dismiss actions must satisfy Apple Human Interface Guidelines (`min-height: 44px; min-width: 44px; display: inline-flex; align-items: center; justify-content: center;`).
- **Touch Manipulation:** Apply `touch-action: manipulation` and `-webkit-tap-highlight-color: rgba(...)` to prevent 300ms click delays and provide immediate visual feedback.
- **Immersive Reader Viewport Isolation:** On reader pages, unmount or hide global navigation shells (`AppHeader`, `BottomTabBar`, footers). Provide access to secondary features via a floating AssistiveTouch button (52px circular glassmorphism FAB) that opens a dedicated settings popover.

## 4. Voice Note Transcription without External API
- When receiving voice messages (`.ogg`) in Telegram and the user asks to "baca pake LLM" while native STT is inactive, use local `faster-whisper`:
  ```python
  from faster_whisper import WhisperModel
  model = WhisperModel('base', device='cpu', compute_type='int8')
  segments, _ = model.transcribe(audio_path, language='id')
  transcription = ' '.join(s.text for s in segments).strip()
  ```
  Runs in under 2 seconds on local CPU, zero cost, and zero external network dependencies.
